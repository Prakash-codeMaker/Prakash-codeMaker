from __future__ import annotations

import base64
import json
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from cellvibe.workbench_server import (
    WorkbenchRequestHandler,
    _WorkbenchServer,
    analyse_file,
)
from cellvibe.workspace_store import WorkspaceStore


def test_csv_bridge_uses_existing_descriptive_qc(tmp_path: Path) -> None:
    source = tmp_path / "simple.csv"
    source.write_text(
        "time_s,signal\n0.0,1.0\n0.1,2.0\n0.2,3.0\n",
        encoding="utf-8",
    )

    report = analyse_file(source, mode="csv")

    assert report["tool"] == "cellvibe-python-workbench"
    assert report["summary"]["sample_count"] == 3
    assert report["input"]["size_bytes"] == source.stat().st_size
    assert report["summary"]["estimated_sampling_rate_hz"] == pytest.approx(10.0)
    assert report["execution"]["processing_location"] == "researcher_local_machine"
    assert report["scope"]["biological_effect_demonstrated"] is False


def test_nanotracker_bridge_uses_streaming_instrument_parser(tmp_path: Path) -> None:
    source = tmp_path / "nanotracker.txt"
    header = """# TEXT EXPORT
# data-description.instrument: JPK10039
# data-description.source-software: 6.1.201
# settings.segment.0.duration: 0.00019
# settings.segment.0.num-points: 20
# columns: xSignal1 ySignal1 time
# fancyNames: "X Signal 1" "Y Signal 1" "Time"
# calibrationSlots: force force elapsed
# units: N N s
"""
    rows = "".join(
        f"{1e-12 + i * 1e-14} {2e-12 + i * 1e-14} {i * 1e-5}\n"
        for i in range(20)
    )
    source.write_text(header + rows, encoding="utf-8")

    report = analyse_file(source, mode="nanotracker", include_spectrum=True)

    assert report["analysis_type"] == "jpk_nanotracker_text_export_quality_control"
    assert report["summary"]["instrument"] == "JPK10039"
    assert report["summary"]["actual_point_count"] == 20
    assert report["summary"]["units"] == ["N", "N", "s"]
    assert report["spectrum"]["status"] == "computed"
    assert report["spectrum"]["periodogram"]["scope"]["single_recording_only"] is True
    assert report["scope"]["biological_interpretation_performed"] is False


def test_bridge_rejects_unknown_mode(tmp_path: Path) -> None:
    source = tmp_path / "file.csv"
    source.write_text("time_s,signal\n0,0\n1,1\n2,2\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported analysis mode"):
        analyse_file(source, mode="unsupported")


def test_workspace_store_versions_and_preserves_blinded_records(tmp_path: Path) -> None:
    store = WorkspaceStore(tmp_path / "workspace.sqlite3")
    experiment = store.create_experiment(
        {
            "study_code": "CV-001",
            "title": "Pilot measurement QC",
            "objective": "Assess recording quality and repeatability.",
            "cell_model": "U251",
            "protocol_version": "protocol-v1",
        }
    )
    experiment_id = experiment["id"]
    sample_view = store.add_sample(
        experiment_id,
        {
            "blinded_sample_code": "BLIND-001",
            "blind_group_code": "GROUP-A",
            "sample_role": "biological",
            "biological_replicate_code": "BIO-01",
            "technical_replicate_number": 1,
            "run_order": 1,
        },
    )
    sample_id = sample_view["samples"][0]["id"]
    with pytest.raises(ValueError, match="study-specific analysis method"):
        store.lock_design(experiment_id, "Premature lock attempt.")
    with pytest.raises(ValueError, match="Replace the draft placeholder"):
        store.add_config(
            experiment_id,
            {
                "analysis_method": "DRAFT PLACEHOLDER — define the method",
                "predeclared_qc_rules": "DRAFT PLACEHOLDER — define the rules",
                "change_reason": "Attempt to preserve draft",
            },
        )
    versioned = store.add_config(
        experiment_id,
        {
            "analysis_method": "Descriptive CSV QC; review raw timing diagnostics.",
            "predeclared_qc_rules": "Flag interval CV > 1%; no automatic deletion.",
            "review_notes": "Use the original signal values.",
            "change_reason": "Pre-run protocol amendment 1",
            "spectrum_requested": False,
        },
    )
    assert [c["version"] for c in versioned["configs"]] == [1, 2]

    locked = store.lock_design(experiment_id, "Sample manifest and analysis plan checked before review.")
    assert locked["design_locked"] is True
    with pytest.raises(ValueError, match="design is locked"):
        store.add_sample(experiment_id, {"blinded_sample_code": "BLIND-002"})

    report = {
        "tool": "cellvibe-python-workbench",
        "input": {"filename": "recording.csv"},
        "summary": {"sample_count": 3},
        "scope": {"biological_interpretation_performed": False},
    }
    saved = store.save_recording_run(
        experiment_id=experiment_id,
        sample_id=sample_id,
        filename="recording.csv",
        file_format="csv",
        size_bytes=25,
        sha256="a" * 64,
        acquisition_metadata={"instrument": "not recorded", "time_unit": "s"},
        config_version=2,
        pipeline="csv",
        report=report,
    )
    full = store.get_experiment(experiment_id)
    assert saved["raw_file_stored"] is False
    assert full["runs"][0]["config_version"] == 2
    assert full["recordings"][0]["raw_file_stored"] is False
    assert full["runs"][0]["blinded_sample_code"] == "BLIND-001"
    assert "condition_name" not in json.dumps(full).lower()
    assert full["audit_chain_valid"] is True
    assert len(full["audit_events"]) == 5
    run = store.get_run(saved["analysis_run_id"])
    assert run["report"]["experiment_record"]["analysis_config_version"] == 2


def test_workspace_refuses_duplicate_or_unsafe_blinded_codes(tmp_path: Path) -> None:
    store = WorkspaceStore(tmp_path / "workspace.sqlite3")
    experiment = store.create_experiment({"study_code": "CV-002", "title": "QC cohort"})
    experiment_id = experiment["id"]
    store.add_sample(experiment_id, {"blinded_sample_code": "SAMPLE-01"})
    with pytest.raises(ValueError, match="already in this experiment"):
        store.add_sample(experiment_id, {"blinded_sample_code": "SAMPLE-01"})
    with pytest.raises(ValueError, match="letters, numbers"):
        store.add_sample(experiment_id, {"blinded_sample_code": "Sample One"})
    with pytest.raises(ValueError, match="sample_role must be"):
        store.add_sample(experiment_id, {"blinded_sample_code": "BLIND-002", "sample_role": "control"})


def test_loopback_http_health_cors_and_csv_analysis(tmp_path: Path) -> None:
    allowed_origin = "https://cellvibe-workbench.vercel.app"
    access_token = "test-local-workspace-token"
    server = _WorkbenchServer(
        ("127.0.0.1", 0),
        WorkbenchRequestHandler,
        allowed_origins={allowed_origin},
        max_upload_bytes=1024 * 1024,
        auth_token=access_token,
        workspace_store=WorkspaceStore(tmp_path / "http-workspace.sqlite3"),
    )
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    try:
        health_request = Request(
            base + "/health",
            headers={"Origin": allowed_origin},
        )
        with urlopen(health_request, timeout=5) as response:
            health = json.loads(response.read().decode("utf-8"))
            assert response.status == 200
            assert response.headers["Access-Control-Allow-Origin"] == allowed_origin
            assert health["service"] == "cellvibe-local-python-bridge"
            assert health["workspace_requires_token"] is True

        preflight_request = Request(
            base + "/api/analyze?mode=csv",
            method="OPTIONS",
            headers={
                "Origin": allowed_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-cellvibe-filename,x-cellvibe-token",
                "Access-Control-Request-Private-Network": "true",
            },
        )
        with urlopen(preflight_request, timeout=5) as response:
            assert response.status == 204
            assert response.headers["Access-Control-Allow-Private-Network"] == "true"
            assert "X-CellVibe-Token" in response.headers["Access-Control-Allow-Headers"]

        private_request = Request(base + "/api/workspace", headers={"Origin": allowed_origin})
        with pytest.raises(HTTPError) as unauthorized:
            urlopen(private_request, timeout=5)
        assert unauthorized.value.code == 401

        workspace_request = Request(
            base + "/api/workspace",
            headers={"Origin": allowed_origin, "X-CellVibe-Token": access_token},
        )
        with urlopen(workspace_request, timeout=5) as response:
            assert json.loads(response.read().decode("utf-8"))["experiments"] == []

        experiment_body = json.dumps(
            {"study_code": "HTTP-01", "title": "Local HTTP study"}
        ).encode("utf-8")
        create_request = Request(
            base + "/api/experiments",
            data=experiment_body,
            method="POST",
            headers={
                "Origin": allowed_origin,
                "Content-Type": "application/json",
                "X-CellVibe-Token": access_token,
            },
        )
        with urlopen(create_request, timeout=5) as response:
            experiment = json.loads(response.read().decode("utf-8"))
            assert response.status == 201

        sample_body = json.dumps(
            {"blinded_sample_code": "HTTP-BLIND-01", "sample_role": "biological"}
        ).encode("utf-8")
        sample_request = Request(
            base + f"/api/experiments/{experiment['id']}/samples",
            data=sample_body,
            method="POST",
            headers={
                "Origin": allowed_origin,
                "Content-Type": "application/json",
                "X-CellVibe-Token": access_token,
            },
        )
        with urlopen(sample_request, timeout=5) as response:
            with_sample = json.loads(response.read().decode("utf-8"))
            sample_id = with_sample["samples"][0]["id"]

        content = b"time_s,signal\n0,1\n0.1,2\n0.2,3\n"
        acquisition = base64.urlsafe_b64encode(
            json.dumps({"instrument": "instrument log", "time_unit": "s"}).encode("utf-8")
        ).decode("ascii").rstrip("=")
        post_request = Request(
            base + f"/api/experiments/{experiment['id']}/recordings?mode=csv&sample_id={sample_id}",
            data=content,
            method="POST",
            headers={
                "Origin": allowed_origin,
                "Content-Type": "application/octet-stream",
                "X-CellVibe-Filename": "browser-upload.csv",
                "X-CellVibe-Token": access_token,
                "X-CellVibe-Config-Version": "1",
                "X-CellVibe-Acquisition-Metadata": acquisition,
            },
        )
        with urlopen(post_request, timeout=5) as response:
            saved = json.loads(response.read().decode("utf-8"))
            assert response.status == 201
            assert saved["raw_file_stored"] is False
            assert saved["report"]["experiment_record"]["blinded_sample_code"] == "HTTP-BLIND-01"

        blocked_request = Request(
            base + "/health",
            headers={"Origin": "https://not-cellvibe.example"},
        )
        with pytest.raises(HTTPError) as error:
            urlopen(blocked_request, timeout=5)
        assert error.value.code == 403
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
