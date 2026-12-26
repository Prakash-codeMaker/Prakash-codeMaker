from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path
from typing import Any


TRAIN_SPLITS = {
    "train",
    "train_audio_only",
    "train_audio_only_no_transcript",
}
BLOCKED_EVALUATION_COMPONENTS = {
    "lahaja",
    "svarah",
}


def read_manifest(path: Path) -> list[dict[str, Any]]:
    rows = []
    seen_ids: set[str] = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"Line {line_number} is not a JSON object")
        sample_id = str(row.get("sample_id") or "").strip()
        if not sample_id:
            raise ValueError(f"Line {line_number} has no sample_id")
        if sample_id in seen_ids:
            raise ValueError(f"Duplicate sample_id: {sample_id}")
        seen_ids.add(sample_id)
        rows.append(row)
    if not rows:
        raise ValueError("Manifest is empty")
    return rows


def canonical(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).lower()


def is_real_speaker_id(row: dict[str, Any]) -> bool:
    speaker = str(row.get("speaker_id") or "").strip()
    source = canonical(row.get("speaker_id_source"))
    if not speaker or not source:
        return False
    if "sentinel" in source or "no_row_level" in source or "unknown" in source:
        return False
    return True


def audit_rows(
    rows: list[dict[str, Any]],
    *,
    allowed_sources: set[str],
    allowed_licenses: set[str],
    require_human_labels: bool,
    min_teacher_agreement: float = 0.88,
    blocked_components: set[str] | None = None,
) -> dict[str, Any]:
    blocked = blocked_components or BLOCKED_EVALUATION_COMPONENTS
    failures: list[dict[str, str]] = []
    source_counts: collections.Counter[str] = collections.Counter()
    license_counts: collections.Counter[str] = collections.Counter()
    split_counts: collections.Counter[str] = collections.Counter()
    hashes: dict[str, str] = {}
    speaker_known = 0
    label_sources: collections.Counter[str] = collections.Counter()

    def reject(row: dict[str, Any], reason: str) -> None:
        failures.append({"sample_id": str(row.get("sample_id") or ""), "reason": reason})

    for row in rows:
        sid = str(row["sample_id"])
        source = canonical(row.get("source_dataset"))
        component = canonical(row.get("source_component") or row.get("source_subdataset"))
        license_id = canonical(row.get("source_license") or row.get("dataset_license"))
        split = canonical(row.get("source_split") or row.get("split"))
        audio_hash = canonical(row.get("audio_sha256"))
        label_source = canonical(row.get("label_source") or "human")

        source_counts[source or "<missing>"] += 1
        license_counts[license_id or "<missing>"] += 1
        split_counts[split or "<missing>"] += 1
        label_sources[label_source] += 1

        if not source:
            reject(row, "missing source_dataset")
        elif source not in allowed_sources:
            reject(row, f"source not explicitly allow-listed: {source}")
        if not component:
            reject(row, "missing source_component; mixed-corpus origin cannot be audited")

        if not license_id:
            reject(row, "missing source license")
        elif license_id not in allowed_licenses:
            reject(row, f"license not explicitly allow-listed: {license_id}")
        if canonical(row.get("rights_review_status")) != "approved":
            reject(row, "rights_review_status is not approved")
        if not str(row.get("rights_review_reference") or "").strip():
            reject(row, "missing rights_review_reference")
        if not str(row.get("source_revision") or "").strip():
            reject(row, "missing immutable source_revision")

        if split not in TRAIN_SPLITS:
            reject(row, f"non-training or unknown split: {split or '<missing>'}")
        source_leaf = source.rsplit("/", 1)[-1]
        if source_leaf in blocked or component in blocked:
            reject(row, f"evaluation-contaminated source/component: {source}/{component}")

        if not audio_hash:
            reject(row, "missing audio_sha256")
        elif audio_hash in hashes:
            reject(row, f"duplicate audio hash also used by {hashes[audio_hash]}")
        else:
            hashes[audio_hash] = sid

        if is_real_speaker_id(row):
            speaker_known += 1

        transcript = str(row.get("text") or "").strip()
        if not transcript:
            reject(row, "training row has an empty transcript")
        elif label_source == "human":
            if not str(row.get("reference_provenance") or row.get("human_label_provenance") or "").strip():
                if require_human_labels:
                    reject(row, "human label provenance must be retained")
        elif label_source == "teacher_pseudo":
            reject(row, "single-teacher pseudo-label is not admitted by this auditor")
        elif label_source == "teacher_consensus":
            if require_human_labels:
                reject(row, "human-only mode does not admit teacher pseudo-labels")
            families = set(row.get("teacher_families") or [])
            required = {
                "whisper_seq2seq",
                "indicconformer_ctc",
                "sravaani_fastconformer_tdt",
            }
            if not required.issubset(families):
                reject(row, "three-teacher provenance is incomplete")
            try:
                agreement = float(row.get("teacher_agreement_score") or 0.0)
            except (TypeError, ValueError):
                agreement = 0.0
            if not min_teacher_agreement <= agreement <= 1.0:
                reject(
                    row,
                    f"teacher_agreement_score is below {min_teacher_agreement:.2f} or outside [0, 1]",
                )
        else:
            reject(row, f"unknown label_source: {label_source or '<missing>'}")

    unique_failures = []
    seen_failure_keys = set()
    for failure in failures:
        key = (failure["sample_id"], failure["reason"])
        if key not in seen_failure_keys:
            unique_failures.append(failure)
            seen_failure_keys.add(key)

    return {
        "records": len(rows),
        "accepted_records": len(rows) if not unique_failures else 0,
        "rejected_records": len({item["sample_id"] for item in unique_failures}),
        "failure_count": len(unique_failures),
        "failures": unique_failures[:100],
        "source_counts": dict(source_counts),
        "license_counts": dict(license_counts),
        "split_counts": dict(split_counts),
        "label_source_counts": dict(label_sources),
        "audio_hash_coverage_complete": all(bool(canonical(row.get("audio_sha256"))) for row in rows),
        "audio_hash_unique_count": len(hashes),
        "speaker_identity_complete": speaker_known == len(rows),
        "speaker_identity_known_records": speaker_known,
        "speaker_independence_claim_allowed": False,
        "blocked_evaluation_components": sorted(blocked),
        "allow_list": {
            "sources": sorted(allowed_sources),
            "licenses": sorted(allowed_licenses),
        },
        "interpretation": (
            "A clean result only means the manifest satisfies supplied allow-lists and metadata checks. "
            "It is not a legal opinion or proof that the upstream rights attestation is correct."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fail-closed rights, provenance and split auditor for Hindi ASR training manifests."
    )
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--allow-source", action="append", default=[])
    parser.add_argument("--allow-license", action="append", default=[])
    parser.add_argument("--require-human-labels", action="store_true")
    parser.add_argument("--min-teacher-agreement", type=float, default=0.88)
    parser.add_argument("--allow-evaluation-component", action="append", default=[])
    args = parser.parse_args()

    allowed_sources = {canonical(value) for value in args.allow_source if canonical(value)}
    allowed_licenses = {canonical(value) for value in args.allow_license if canonical(value)}
    if not allowed_sources or not allowed_licenses:
        parser.error("at least one --allow-source and one --allow-license are required")

    rows = read_manifest(Path(args.manifest))
    blocked = BLOCKED_EVALUATION_COMPONENTS - {
        canonical(value) for value in args.allow_evaluation_component
    }
    report = audit_rows(
        rows,
        allowed_sources=allowed_sources,
        allowed_licenses=allowed_licenses,
        require_human_labels=args.require_human_labels,
        min_teacher_agreement=args.min_teacher_agreement,
        blocked_components=blocked,
    )
    report["input_manifest"] = str(Path(args.manifest))
    output = Path(args.report)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["failure_count"]:
        raise SystemExit(
            f"Refusing training: {report['rejected_records']} records failed "
            f"{report['failure_count']} rights/provenance/split checks."
        )


if __name__ == "__main__":
    main()
