from __future__ import annotations

import argparse
import json
import statistics
import unicodedata
from pathlib import Path

import regex


def read_jsonl(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [str(row.get("sample_id") or "") for row in rows]
    if any(not x for x in ids):
        raise ValueError(f"Missing sample_id in {path}")
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate sample_id values in {path}")
    return rows


def normalize_for_agreement(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text or "")).casefold()
    out = []
    for char in text:
        category = unicodedata.category(char)
        out.append(" " if category.startswith(("P", "S")) else char)
    return " ".join("".join(out).split())


def grapheme_distance(a: list[str], b: list[str]) -> int:
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, start=1):
        current = [i]
        for j, right in enumerate(b, start=1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (left != right),
            ))
        previous = current
    return previous[-1]


def similarity(a: str, b: str) -> float:
    left = regex.findall(r"\X", normalize_for_agreement(a))
    right = regex.findall(r"\X", normalize_for_agreement(b))
    if not left or not right:
        return 0.0
    return max(0.0, 1.0 - grapheme_distance(left, right) / max(len(left), len(right)))


def devanagari_letter_ratio(text: str) -> float:
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return 0.0
    return sum(0x0900 <= ord(char) <= 0x097F for char in letters) / len(letters)


def distribution(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "min": None, "p10": None, "median": None, "p90": None, "max": None, "mean": None}
    values = sorted(values)
    last = len(values) - 1
    return {
        "count": len(values),
        "min": round(values[0], 5),
        "p10": round(values[int(last * 0.10)], 5),
        "median": round(statistics.median(values), 5),
        "p90": round(values[int(last * 0.90)], 5),
        "max": round(values[-1], 5),
        "mean": round(statistics.mean(values), 5),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Keep only train-only Hindi pseudo-labels where independent Whisper and IndicConformer texts agree."
    )
    parser.add_argument("--base-manifest", required=True)
    parser.add_argument("--whisper-manifest", required=True)
    parser.add_argument("--indicconformer-manifest", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--min-agreement", type=float, default=0.88)
    parser.add_argument("--min-whisper-confidence", type=float, default=0.60)
    parser.add_argument("--min-devanagari-ratio", type=float, default=0.45)
    parser.add_argument("--min-accepted", type=int, default=30)
    parser.add_argument("--whisper-id", required=True)
    parser.add_argument("--whisper-revision", required=True)
    parser.add_argument("--whisper-license", required=True)
    parser.add_argument("--indicconformer-id", required=True)
    parser.add_argument("--indicconformer-revision", required=True)
    parser.add_argument("--indicconformer-license", required=True)
    args = parser.parse_args()

    if args.whisper_license.lower() != "apache-2.0":
        raise RuntimeError("Whisper source model card no longer declares the reviewed Apache-2.0 license")
    if args.indicconformer_license.lower() != "mit":
        raise RuntimeError("IndicConformer source model card no longer declares the reviewed MIT license")
    if not 0.5 <= args.min_agreement <= 1 or not 0 <= args.min_whisper_confidence <= 1:
        raise ValueError("Invalid agreement/confidence threshold")

    base_rows = read_jsonl(Path(args.base_manifest))
    whisper_rows = read_jsonl(Path(args.whisper_manifest))
    indic_rows = read_jsonl(Path(args.indicconformer_manifest))
    base = {row["sample_id"]: row for row in base_rows}
    whisper = {row["sample_id"]: row for row in whisper_rows}
    indic = {row["sample_id"]: row for row in indic_rows}
    base_ids = set(base)
    if set(whisper) - base_ids or set(indic) != base_ids:
        raise ValueError("Teacher outputs do not align exactly with the train-only base manifest")
    if any(str(row.get("text") or "").strip() for row in base_rows):
        raise ValueError("Base manifest contains human text; refusing pseudo-label merge")
    allowed_splits = {"train_audio_only_no_transcript", "train_audio_only"}
    unexpected_splits = sorted({
        str(row.get("source_split") or "")
        for row in base_rows
        if str(row.get("source_split") or "") not in allowed_splits
    })
    if unexpected_splits:
        raise ValueError(f"Pseudo-label input is not restricted to train-only audio: {unexpected_splits}")
    for sid, teacher_row in whisper.items():
        source_hash = base[sid].get("audio_sha256")
        teacher_hash = teacher_row.get("audio_sha256")
        if teacher_hash and source_hash and teacher_hash != source_hash:
            raise ValueError(f"Whisper audio hash mismatch for {sid}")
    for sid, teacher_row in indic.items():
        source_hash = base[sid].get("audio_sha256")
        teacher_hash = teacher_row.get("audio_sha256")
        if teacher_hash and source_hash and teacher_hash != source_hash:
            raise ValueError(f"IndicConformer audio hash mismatch for {sid}")

    rejected = {"missing_whisper": 0, "empty_output": 0, "low_agreement": 0, "low_whisper_confidence": 0, "low_devanagari_ratio": 0}
    accepted = []
    agreement_values: list[float] = []
    selected_ratio_values: list[float] = []
    for row in base_rows:
        sid = row["sample_id"]
        w = whisper.get(sid)
        i = indic.get(sid)
        if w is None:
            rejected["missing_whisper"] += 1
            continue
        w_text = str(w.get("pseudo_text") or "").strip()
        i_text = str(i.get("prediction") or "").strip()
        if not w_text or not i_text:
            rejected["empty_output"] += 1
            continue
        agreement = similarity(w_text, i_text)
        whisper_conf = float(w.get("teacher_confidence") or 0.0)
        script_ratio = devanagari_letter_ratio(i_text)
        if agreement < args.min_agreement:
            rejected["low_agreement"] += 1
            continue
        if whisper_conf < args.min_whisper_confidence:
            rejected["low_whisper_confidence"] += 1
            continue
        if script_ratio < args.min_devanagari_ratio:
            rejected["low_devanagari_ratio"] += 1
            continue
        agreement_values.append(agreement)
        selected_ratio_values.append(script_ratio)
        accepted.append({
            "sample_id": sid,
            "pseudo_text": i_text,
            "label_source": "teacher_consensus",
            "teacher_ids": [args.indicconformer_id, args.whisper_id],
            "teacher_families": ["indicconformer_ctc", "whisper_seq2seq"],
            "model_revision": f"{args.indicconformer_id}@{args.indicconformer_revision};{args.whisper_id}@{args.whisper_revision}",
            "model_license": f"{args.indicconformer_license};{args.whisper_license}",
            "teacher_confidence": round(agreement, 5),
            "teacher_agreement_score": round(agreement, 5),
            "confidence_details": {
                "agreement_metric": "1 - normalized grapheme edit distance on NFC punctuation-stripped transcripts",
                "agreement_score": round(agreement, 5),
                "whisper_model_confidence": round(whisper_conf, 5),
                "indicconformer_devanagari_letter_ratio": round(script_ratio, 5),
                "selected_transcript_source": "IndicConformer",
                "score_is_calibrated_probability": False,
            },
            "whisper_text": w_text,
            "indicconformer_text": i_text,
            "human_reference_overwritten": False,
            "audio_sha256": row.get("audio_sha256"),
        })

    if len(accepted) < args.min_accepted:
        raise SystemExit(
            f"Only {len(accepted)} consensus labels passed (minimum {args.min_accepted}); "
            "refusing to train on a negligible or misconfigured pool."
        )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in accepted),
        encoding="utf-8",
    )
    report = {
        "base_train_only_audio_records": len(base_rows),
        "whisper_filtered_records": len(whisper_rows),
        "indicconformer_prediction_records": len(indic_rows),
        "consensus_accepted_records": len(accepted),
        "acceptance_rate_over_base": len(accepted) / max(1, len(base_rows)),
        "rejected_by_reason": rejected,
        "agreement_score_distribution": distribution(agreement_values),
        "selected_indicconformer_devanagari_letter_ratio_distribution": distribution(selected_ratio_values),
        "minimum_agreement": args.min_agreement,
        "minimum_whisper_confidence": args.min_whisper_confidence,
        "minimum_devanagari_letter_ratio": args.min_devanagari_ratio,
        "whisper": {
            "model_id": args.whisper_id,
            "revision": args.whisper_revision,
            "license_declared": args.whisper_license,
        },
        "indicconformer": {
            "model_id": args.indicconformer_id,
            "revision": args.indicconformer_revision,
            "license_declared": args.indicconformer_license,
        },
        "selected_transcript_source": "IndicConformer",
        "training_input_only": True,
        "test_references_read": False,
        "human_references_overwritten": 0,
        "score_interpretation": "Agreement heuristic only; not a calibrated probability and not proof of transcript correctness.",
        "warning": "Consensus labels remain pseudo-labels. The student is trained and evaluated separately; test sets are never used for pseudo-labelling.",
    }
    output.with_suffix(".report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
