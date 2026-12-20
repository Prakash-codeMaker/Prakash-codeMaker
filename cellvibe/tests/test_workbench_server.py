from __future__ import annotations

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


def test_loopback_http_health_cors_and_csv_analysis() -> None:
    allowed_origin = "https://cellvibe-workbench.vercel.app"
    server = _WorkbenchServer(
        ("127.0.0.1", 0),
        WorkbenchRequestHandler,
        allowed_origins={allowed_origin},
        max_upload_bytes=1024 * 1024,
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

        preflight_request = Request(
            base + "/api/analyze?mode=csv",
            method="OPTIONS",
            headers={
                "Origin": allowed_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-cellvibe-filename",
                "Access-Control-Request-Private-Network": "true",
            },
        )
        with urlopen(preflight_request, timeout=5) as response:
            assert response.status == 204
            assert response.headers["Access-Control-Allow-Private-Network"] == "true"

        content = b"time_s,signal\n0,1\n0.1,2\n0.2,3\n"
        post_request = Request(
            base + "/api/analyze?mode=csv&spectrum=0",
            data=content,
            method="POST",
            headers={
                "Origin": allowed_origin,
                "Content-Type": "application/octet-stream",
                "X-CellVibe-Filename": "browser-upload.csv",
            },
        )
        with urlopen(post_request, timeout=5) as response:
            report = json.loads(response.read().decode("utf-8"))
            assert response.status == 200
            assert report["input"]["filename"] == "browser-upload.csv"
            assert report["input"]["size_bytes"] == len(content)
            assert report["execution"]["processing_location"] == "researcher_local_machine"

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
