"""Local SQLite records for blinded, reproducible CellVibe experiments.

Raw recordings are never stored in this database. Only study/sample metadata,
acquisition declarations, immutable QC reports, configuration versions and a
hash-chained audit trail are persisted on the researcher's machine.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def default_database_path() -> Path:
    root = Path(os.environ.get("CELLVIBE_HOME", Path.home() / ".cellvibe"))
    root.mkdir(parents=True, exist_ok=True)
    return root / "workbench.sqlite3"


def _require_text(value: Any, field: str, *, max_length: int = 500, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ValueError(f"{field} is required.")
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text.")
    text = value.strip()
    if required and not text:
        raise ValueError(f"{field} is required.")
    if len(text) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters.")
    return text or None


def _safe_code(value: Any, field: str, *, required: bool = True) -> str | None:
    text = _require_text(value, field, max_length=64, required=required)
    if text and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", text):
        raise ValueError(f"{field} may contain letters, numbers, dot, underscore and hyphen only.")
    return text


def _json_object(value: Any, field: str, *, max_bytes: int = 16_384) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be a JSON object.")
    encoded = canonical_json(value)
    if len(encoded.encode("utf-8")) > max_bytes:
        raise ValueError(f"{field} is too large.")
    return value


class WorkspaceStore:
    """A small local database with append-only analysis records."""

    def __init__(self, database_path: str | Path | None = None) -> None:
        self.database_path = Path(database_path) if database_path else default_database_path()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=20)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 20000")
        return connection

    def _initialise(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS experiments (
                    id TEXT PRIMARY KEY,
                    study_code TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    objective TEXT,
                    cell_model TEXT,
                    protocol_version TEXT,
                    notes TEXT,
                    blinding_status TEXT NOT NULL DEFAULT 'blinded',
                    design_locked INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS samples (
                    id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES experiments(id),
                    blinded_sample_code TEXT NOT NULL,
                    blind_group_code TEXT,
                    sample_role TEXT NOT NULL,
                    biological_replicate_code TEXT,
                    technical_replicate_number INTEGER,
                    run_order INTEGER,
                    cell_model TEXT,
                    passage TEXT,
                    preparation_protocol_id TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(experiment_id, blinded_sample_code)
                );

                CREATE TABLE IF NOT EXISTS analysis_configs (
                    id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES experiments(id),
                    version INTEGER NOT NULL,
                    analysis_method TEXT NOT NULL,
                    predeclared_qc_rules TEXT,
                    review_notes TEXT,
                    change_reason TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    config_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(experiment_id, version),
                    UNIQUE(experiment_id, config_sha256)
                );

                CREATE TABLE IF NOT EXISTS recordings (
                    id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES experiments(id),
                    sample_id TEXT NOT NULL REFERENCES samples(id),
                    config_id TEXT NOT NULL REFERENCES analysis_configs(id),
                    original_filename TEXT NOT NULL,
                    file_format TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    acquisition_metadata_json TEXT NOT NULL,
                    raw_file_stored INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS analysis_runs (
                    id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES experiments(id),
                    sample_id TEXT NOT NULL REFERENCES samples(id),
                    recording_id TEXT NOT NULL REFERENCES recordings(id),
                    config_id TEXT NOT NULL REFERENCES analysis_configs(id),
                    run_number INTEGER NOT NULL,
                    pipeline TEXT NOT NULL,
                    status TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    report_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(experiment_id, run_number)
                );

                CREATE TABLE IF NOT EXISTS audit_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    experiment_id TEXT NOT NULL REFERENCES experiments(id),
                    event_id TEXT NOT NULL UNIQUE,
                    event_type TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_samples_experiment
                    ON samples(experiment_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_runs_experiment
                    ON analysis_runs(experiment_id, run_number);
                CREATE INDEX IF NOT EXISTS idx_recordings_experiment
                    ON recordings(experiment_id, created_at);
                """
            )

    @staticmethod
    def _audit(
        db: sqlite3.Connection,
        experiment_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        event: dict[str, Any],
    ) -> None:
        previous = db.execute(
            "SELECT event_hash FROM audit_events WHERE experiment_id=? ORDER BY sequence DESC LIMIT 1",
            (experiment_id,),
        ).fetchone()
        previous_hash = previous["event_hash"] if previous else "GENESIS"
        created_at = utc_now()
        event_json = canonical_json(event)
        event_id = str(uuid.uuid4())
        digest_payload = canonical_json(
            {
                "event_id": event_id,
                "experiment_id": experiment_id,
                "event_type": event_type,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "event": event,
                "previous_hash": previous_hash,
                "created_at": created_at,
            }
        )
        event_hash = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()
        db.execute(
            """
            INSERT INTO audit_events
            (experiment_id,event_id,event_type,entity_type,entity_id,event_json,
             previous_hash,event_hash,created_at)
            VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                experiment_id,
                event_id,
                event_type,
                entity_type,
                entity_id,
                event_json,
                previous_hash,
                event_hash,
                created_at,
            ),
        )

    def create_experiment(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Experiment details must be a JSON object.")
        study_code = _safe_code(payload.get("study_code"), "study_code")
        title = _require_text(payload.get("title"), "title", max_length=160, required=True)
        objective = _require_text(payload.get("objective"), "objective", max_length=2_000)
        cell_model = _require_text(payload.get("cell_model"), "cell_model", max_length=120)
        protocol_version = _require_text(payload.get("protocol_version"), "protocol_version", max_length=120)
        notes = _require_text(payload.get("notes"), "notes", max_length=2_000)
        experiment_id = str(uuid.uuid4())
        now = utc_now()
        default_config = {
            "analysis_method": "DRAFT PLACEHOLDER — define the study-specific analysis method before locking the design.",
            "predeclared_qc_rules": "DRAFT PLACEHOLDER — define review and exclusion rules before locking; no automatic sample exclusion.",
            "review_notes": "",
            "qc_policy": "flag_only_no_automatic_exclusion",
            "spectrum_requested": False,
            "is_placeholder": True,
        }
        config_json = canonical_json(default_config)
        config_hash = hashlib.sha256(config_json.encode("utf-8")).hexdigest()
        config_id = str(uuid.uuid4())
        try:
            with self._connect() as db:
                db.execute(
                    """
                    INSERT INTO experiments
                    (id,study_code,title,objective,cell_model,protocol_version,notes,
                     blinding_status,design_locked,created_at,updated_at)
                    VALUES (?,?,?,?,?,?,?,'blinded',0,?,?)
                    """,
                    (
                        experiment_id,
                        study_code,
                        title,
                        objective,
                        cell_model,
                        protocol_version,
                        notes,
                        now,
                        now,
                    ),
                )
                db.execute(
                    """
                    INSERT INTO analysis_configs
                    (id,experiment_id,version,analysis_method,predeclared_qc_rules,
                     review_notes,change_reason,config_json,config_sha256,created_at)
                    VALUES (?,?,1,?,?,?,?,?,?,?)
                    """,
                    (
                        config_id,
                        experiment_id,
                        default_config["analysis_method"],
                        default_config["predeclared_qc_rules"],
                        "",
                        "Initial experiment configuration",
                        config_json,
                        config_hash,
                        now,
                    ),
                )
                self._audit(
                    db,
                    experiment_id,
                    "experiment_created",
                    "experiment",
                    experiment_id,
                    {"study_code": study_code, "blinding_status": "blinded"},
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError("That study_code is already in use in this local workspace.") from exc
        return self.get_experiment(experiment_id)

    def list_experiments(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT e.*,
                  (SELECT COUNT(*) FROM samples s WHERE s.experiment_id=e.id) AS sample_count,
                  (SELECT COUNT(*) FROM analysis_runs r WHERE r.experiment_id=e.id) AS run_count
                FROM experiments e ORDER BY e.created_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_experiment(self, experiment_id: str) -> dict[str, Any]:
        with self._connect() as db:
            experiment = db.execute(
                "SELECT * FROM experiments WHERE id=?", (experiment_id,)
            ).fetchone()
            if experiment is None:
                raise ValueError("Experiment was not found.")
            samples = db.execute(
                "SELECT * FROM samples WHERE experiment_id=? ORDER BY created_at, blinded_sample_code",
                (experiment_id,),
            ).fetchall()
            configs = db.execute(
                """
                SELECT id,version,analysis_method,predeclared_qc_rules,review_notes,
                       change_reason,config_json,config_sha256,created_at
                FROM analysis_configs WHERE experiment_id=? ORDER BY version
                """,
                (experiment_id,),
            ).fetchall()
            recordings = db.execute(
                """
                SELECT r.id,r.sample_id,s.blinded_sample_code,r.original_filename,
                       r.file_format,r.size_bytes,r.sha256,r.acquisition_metadata_json,
                       r.raw_file_stored,r.created_at,c.version AS config_version
                FROM recordings r JOIN samples s ON s.id=r.sample_id
                JOIN analysis_configs c ON c.id=r.config_id
                WHERE r.experiment_id=? ORDER BY r.created_at
                """,
                (experiment_id,),
            ).fetchall()
            runs = db.execute(
                """
                SELECT r.id,r.sample_id,s.blinded_sample_code,r.recording_id,
                       r.run_number,r.pipeline,r.status,r.report_sha256,r.created_at,
                       c.version AS config_version
                FROM analysis_runs r JOIN samples s ON s.id=r.sample_id
                JOIN analysis_configs c ON c.id=r.config_id
                WHERE r.experiment_id=? ORDER BY r.run_number DESC
                """,
                (experiment_id,),
            ).fetchall()
            audits = db.execute(
                """
                SELECT sequence,event_type,entity_type,entity_id,event_json,
                       previous_hash,event_hash,created_at
                FROM audit_events WHERE experiment_id=? ORDER BY sequence
                """,
                (experiment_id,),
            ).fetchall()

        result = dict(experiment)
        result["design_locked"] = bool(result["design_locked"])
        result["samples"] = [dict(x) for x in samples]
        result["configs"] = []
        for row in configs:
            item = dict(row)
            item["config"] = json.loads(item.pop("config_json"))
            result["configs"].append(item)
        result["recordings"] = []
        for row in recordings:
            item = dict(row)
            item["acquisition_metadata"] = json.loads(item.pop("acquisition_metadata_json"))
            item["raw_file_stored"] = bool(item["raw_file_stored"])
            result["recordings"].append(item)
        result["runs"] = [dict(x) for x in runs]
        result["audit_events"] = []
        for row in audits:
            item = dict(row)
            item["event"] = json.loads(item.pop("event_json"))
            result["audit_events"].append(item)
        result["audit_chain_valid"] = self.verify_audit_chain(experiment_id)
        return result

    def add_sample(self, experiment_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Sample details must be a JSON object.")
        sample_code = _safe_code(payload.get("blinded_sample_code"), "blinded_sample_code")
        blind_group = _safe_code(payload.get("blind_group_code"), "blind_group_code", required=False)
        role = _require_text(payload.get("sample_role", "biological"), "sample_role", max_length=32, required=True)
        if role not in {"biological", "technical", "reference", "blank"}:
            raise ValueError("sample_role must be biological, technical, reference or blank.")
        bio_rep = _safe_code(payload.get("biological_replicate_code"), "biological_replicate_code", required=False)
        tech_rep = payload.get("technical_replicate_number")
        run_order = payload.get("run_order")
        for value, field in ((tech_rep, "technical_replicate_number"), (run_order, "run_order")):
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
                raise ValueError(f"{field} must be a positive integer when supplied.")
        cell_model = _require_text(payload.get("cell_model"), "cell_model", max_length=120)
        passage = _require_text(payload.get("passage"), "passage", max_length=80)
        prep = _require_text(payload.get("preparation_protocol_id"), "preparation_protocol_id", max_length=120)
        notes = _require_text(payload.get("notes"), "notes", max_length=2_000)
        sample_id = str(uuid.uuid4())
        now = utc_now()
        with self._connect() as db:
            experiment = db.execute(
                "SELECT study_code,design_locked FROM experiments WHERE id=?", (experiment_id,)
            ).fetchone()
            if experiment is None:
                raise ValueError("Experiment was not found.")
            if experiment["design_locked"]:
                raise ValueError("The design is locked; new samples cannot be added.")
            try:
                db.execute(
                    """
                    INSERT INTO samples
                    (id,experiment_id,blinded_sample_code,blind_group_code,sample_role,
                     biological_replicate_code,technical_replicate_number,run_order,
                     cell_model,passage,preparation_protocol_id,notes,created_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        sample_id, experiment_id, sample_code, blind_group, role, bio_rep,
                        tech_rep, run_order, cell_model, passage, prep, notes, now,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("That blinded sample code is already in this experiment.") from exc
            db.execute("UPDATE experiments SET updated_at=? WHERE id=?", (now, experiment_id))
            self._audit(
                db,
                experiment_id,
                "sample_registered",
                "sample",
                sample_id,
                {
                    "blinded_sample_code": sample_code,
                    "blind_group_code": blind_group,
                    "sample_role": role,
                    "biological_replicate_code": bio_rep,
                    "technical_replicate_number": tech_rep,
                },
            )
        return self.get_experiment(experiment_id)

    def add_config(self, experiment_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Analysis configuration must be a JSON object.")
        analysis_method = _require_text(payload.get("analysis_method"), "analysis_method", max_length=1_000, required=True)
        qc_rules = _require_text(payload.get("predeclared_qc_rules"), "predeclared_qc_rules", max_length=2_000, required=True)
        review_notes = _require_text(payload.get("review_notes"), "review_notes", max_length=2_000)
        reason = _require_text(payload.get("change_reason"), "change_reason", max_length=500, required=True)
        if analysis_method.upper().startswith("DRAFT PLACEHOLDER") or qc_rules.upper().startswith("DRAFT PLACEHOLDER"):
            raise ValueError("Replace the draft placeholder with a study-specific analysis method and predeclared QC rules.")
        spectrum_requested = payload.get("spectrum_requested", False)
        if not isinstance(spectrum_requested, bool):
            raise ValueError("spectrum_requested must be true or false.")
        now = utc_now()
        config_id = str(uuid.uuid4())
        with self._connect() as db:
            experiment = db.execute(
                "SELECT design_locked FROM experiments WHERE id=?", (experiment_id,)
            ).fetchone()
            if experiment is None:
                raise ValueError("Experiment was not found.")
            if experiment["design_locked"]:
                raise ValueError("The design is locked; analysis configuration cannot be changed.")
            row = db.execute(
                "SELECT COALESCE(MAX(version),0) AS version FROM analysis_configs WHERE experiment_id=?",
                (experiment_id,),
            ).fetchone()
            version = int(row["version"]) + 1
            config = {
                "analysis_method": analysis_method,
                "predeclared_qc_rules": qc_rules,
                "review_notes": review_notes,
                "qc_policy": "flag_only_no_automatic_exclusion",
                "spectrum_requested": spectrum_requested,
                "is_placeholder": False,
            }
            config_json = canonical_json(config)
            config_hash = hashlib.sha256(config_json.encode("utf-8")).hexdigest()
            db.execute(
                """
                INSERT INTO analysis_configs
                (id,experiment_id,version,analysis_method,predeclared_qc_rules,
                 review_notes,change_reason,config_json,config_sha256,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    config_id, experiment_id, version, analysis_method, qc_rules,
                    review_notes, reason, config_json, config_hash, now,
                ),
            )
            self._audit(
                db,
                experiment_id,
                "analysis_config_created",
                "analysis_config",
                config_id,
                {"version": version, "config_sha256": config_hash, "change_reason": reason},
            )
        return self.get_experiment(experiment_id)

    def lock_design(self, experiment_id: str, reason: str) -> dict[str, Any]:
        reason = _require_text(reason, "lock_reason", max_length=500, required=True)
        now = utc_now()
        with self._connect() as db:
            experiment = db.execute(
                "SELECT design_locked,objective FROM experiments WHERE id=?", (experiment_id,)
            ).fetchone()
            if experiment is None:
                raise ValueError("Experiment was not found.")
            if experiment["design_locked"]:
                raise ValueError("The experiment design is already locked.")
            if not (experiment["objective"] or "").strip():
                raise ValueError("Add a study-specific objective before locking the design.")
            latest_config = db.execute(
                "SELECT config_json FROM analysis_configs WHERE experiment_id=? ORDER BY version DESC LIMIT 1",
                (experiment_id,),
            ).fetchone()
            if latest_config is None:
                raise ValueError("Create a study-specific analysis configuration before locking.")
            config = json.loads(latest_config["config_json"])
            if config.get("is_placeholder") or not config.get("analysis_method") or not config.get("predeclared_qc_rules"):
                raise ValueError("Replace the draft configuration with a study-specific analysis method and predeclared QC rules before locking.")
            sample_count = db.execute(
                "SELECT COUNT(*) AS count FROM samples WHERE experiment_id=?", (experiment_id,)
            ).fetchone()["count"]
            if sample_count == 0:
                raise ValueError("Add at least one blinded sample before locking the design.")
            db.execute(
                "UPDATE experiments SET design_locked=1,updated_at=? WHERE id=?",
                (now, experiment_id),
            )
            self._audit(
                db,
                experiment_id,
                "design_locked",
                "experiment",
                experiment_id,
                {"reason": reason, "sample_count": sample_count},
            )
        return self.get_experiment(experiment_id)

    def save_recording_run(
        self,
        *,
        experiment_id: str,
        sample_id: str,
        filename: str,
        file_format: str,
        size_bytes: int,
        sha256: str,
        acquisition_metadata: dict[str, Any],
        config_version: int,
        pipeline: str,
        report: dict[str, Any],
    ) -> dict[str, Any]:
        acquisition = _json_object(acquisition_metadata, "acquisition_metadata")
        if isinstance(size_bytes, bool) or not isinstance(size_bytes, int) or size_bytes < 0:
            raise ValueError("size_bytes must be a non-negative integer.")
        if not re.fullmatch(r"[a-fA-F0-9]{64}", sha256 or ""):
            raise ValueError("A valid SHA-256 digest is required.")
        filename = _require_text(filename, "filename", max_length=255, required=True)
        if isinstance(config_version, bool) or not isinstance(config_version, int) or config_version < 1:
            raise ValueError("config_version must be a positive integer.")
        recording_id, run_id = str(uuid.uuid4()), str(uuid.uuid4())
        created_at = utc_now()
        with self._connect() as db:
            experiment = db.execute(
                "SELECT study_code,design_locked FROM experiments WHERE id=?", (experiment_id,)
            ).fetchone()
            if experiment is None:
                raise ValueError("Experiment was not found.")
            sample = db.execute(
                "SELECT blinded_sample_code,blind_group_code FROM samples WHERE id=? AND experiment_id=?",
                (sample_id, experiment_id),
            ).fetchone()
            if sample is None:
                raise ValueError("The selected sample does not belong to this experiment.")
            config = db.execute(
                "SELECT id,version,config_sha256 FROM analysis_configs WHERE experiment_id=? AND version=?",
                (experiment_id, config_version),
            ).fetchone()
            if config is None:
                raise ValueError("The selected analysis configuration version does not exist.")
            run_number = int(
                db.execute(
                    "SELECT COALESCE(MAX(run_number),0)+1 AS number FROM analysis_runs WHERE experiment_id=?",
                    (experiment_id,),
                ).fetchone()["number"]
            )
            enriched_report = dict(report)
            enriched_report["experiment_record"] = {
                "experiment_id": experiment_id,
                "study_code": experiment["study_code"],
                "recording_id": recording_id,
                "analysis_run_id": run_id,
                "run_number": run_number,
                "blinded_sample_code": sample["blinded_sample_code"],
                "blind_group_code": sample["blind_group_code"],
                "analysis_config_version": config["version"],
                "analysis_config_sha256": config["config_sha256"],
                "raw_recording_stored": False,
                "acquisition_metadata_stored_separately": True,
            }
            report_json = canonical_json(enriched_report)
            report_hash = hashlib.sha256(report_json.encode("utf-8")).hexdigest()
            db.execute(
                """
                INSERT INTO recordings
                (id,experiment_id,sample_id,config_id,original_filename,file_format,
                 size_bytes,sha256,acquisition_metadata_json,raw_file_stored,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,0,?)
                """,
                (
                    recording_id, experiment_id, sample_id, config["id"], filename,
                    file_format, size_bytes, sha256.lower(), canonical_json(acquisition), created_at,
                ),
            )
            db.execute(
                """
                INSERT INTO analysis_runs
                (id,experiment_id,sample_id,recording_id,config_id,run_number,pipeline,
                 status,report_json,report_sha256,created_at)
                VALUES (?,?,?,?,?,?,?,'completed',?,?,?)
                """,
                (
                    run_id, experiment_id, sample_id, recording_id, config["id"],
                    run_number, pipeline, report_json, report_hash, created_at,
                ),
            )
            db.execute("UPDATE experiments SET updated_at=? WHERE id=?", (created_at, experiment_id))
            self._audit(
                db,
                experiment_id,
                "analysis_run_completed",
                "analysis_run",
                run_id,
                {
                    "recording_id": recording_id,
                    "sample_id": sample_id,
                    "run_number": run_number,
                    "report_sha256": report_hash,
                    "input_sha256": sha256.lower(),
                    "config_version": config_version,
                },
            )
        return {
            "recording_id": recording_id,
            "analysis_run_id": run_id,
            "run_number": run_number,
            "report_sha256": report_hash,
            "created_at": created_at,
            "raw_file_stored": False,
            "report": enriched_report,
        }

    def get_run(self, run_id: str, *, experiment_id: str | None = None) -> dict[str, Any]:
        with self._connect() as db:
            query = """
                SELECT r.*,s.blinded_sample_code,c.version AS config_version,
                       c.config_sha256 AS config_sha256
                FROM analysis_runs r JOIN samples s ON s.id=r.sample_id
                JOIN analysis_configs c ON c.id=r.config_id WHERE r.id=?
            """
            params: tuple[Any, ...] = (run_id,)
            if experiment_id:
                query += " AND r.experiment_id=?"
                params = (run_id, experiment_id)
            row = db.execute(query, params).fetchone()
            if row is None:
                raise ValueError("Analysis run was not found.")
        result = dict(row)
        result["report"] = json.loads(result.pop("report_json"))
        return result

    def verify_audit_chain(self, experiment_id: str) -> bool:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM audit_events WHERE experiment_id=? ORDER BY sequence",
                (experiment_id,),
            ).fetchall()
        previous_hash = "GENESIS"
        for row in rows:
            event = json.loads(row["event_json"])
            digest_payload = canonical_json(
                {
                    "event_id": row["event_id"],
                    "experiment_id": row["experiment_id"],
                    "event_type": row["event_type"],
                    "entity_type": row["entity_type"],
                    "entity_id": row["entity_id"],
                    "event": event,
                    "previous_hash": previous_hash,
                    "created_at": row["created_at"],
                }
            )
            expected = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()
            if row["previous_hash"] != previous_hash or row["event_hash"] != expected:
                return False
            previous_hash = expected
        return True
