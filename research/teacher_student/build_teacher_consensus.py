from __future__ import annotations

import argparse
import json
import statistics
import unicodedata
from collections import Counter
from pathlib import Path

import regex


def read_jsonl(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [str(row.get("sample_id") or "") for row in rows]
    if any(not sample_id for sample_id in ids):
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
        description=(
            "Keep Hindi pseudo-labels only when a medoid transcript is supported "
            "by at least two of three independent teacher families."
        )
    )
    parser.add_argument("--base-manifest", required=True)
    parser.add_argument("--whisper-manifest", required=True)
    parser.add_argument("--indicconformer-manifest", required=True)
    parser.add_argument("--sravaani-manifest", required=True)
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
    parser.add_argument("--sravaani-id", required=True)
    parser.add_argument("--sravaani-revision", required=True)
    parser.add_argument("--sravaani-source-revision", required=True)
    parser.add_argument("--sravaani-license", required=True)
    args = parser.parse_args()

    if args.whisper_license.lower() != "apache-2.0":
        raise RuntimeError("Whisper source model card no longer declares the reviewed Apache-2.0 license")
    if args.indicconformer_license.lower() != "mit":
        raise RuntimeError("IndicConformer source model card no longer declares the reviewed MIT license")
    if args.sravaani_license.lower() != "mit":
        raise RuntimeError("SraVaani GGUF source model card no longer declares the reviewed MIT license")
    if not 0.5 <= args.min_agreement <= 1 or not 0 <= args.min_whisper_confidence <= 1:
        raise ValueError("Invalid agreement/confidence threshold")

    base_rows = read_jsonl(Path(args.base_manifest))
    teacher_rows = {
        "whisper_seq2seq": read_jsonl(Path(args.whisper_manifest)),
        "indicconformer_ctc": read_jsonl(Path(args.indicconformer_manifest)),
        "sravaani_fastconformer_tdt": read_jsonl(Path(args.sravaani_manifest)),
    }
    base = {row["sample_id"]: row for row in base_rows}
    indexed = {
        family: {row["sample_id"]: row for row in rows}
        for family, rows in teacher_rows.items()
    }
    base_ids = set(base)
    if set(indexed["indicconformer_ctc"]) != base_ids:
        raise ValueError("IndicConformer predictions must align exactly with the train-only base manifest")
    if set(indexed["sravaani_fastconformer_tdt"]) != base_ids:
        raise ValueError("SraVaani predictions must align exactly with the train-only base manifest")
    if set(indexed["whisper_seq2seq"]) - base_ids:
        raise ValueError("Whisper prediction IDs contain rows outside the train-only base manifest")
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

    for family, rows in indexed.items():
        for sid, teacher_row in rows.items():
            source_hash = base[sid].get("audio_sha256")
            teacher_hash = teacher_row.get("audio_sha256")
            if not source_hash or not teacher_hash:
                raise ValueError(f"Missing audio SHA-256 in base/teacher manifest for {family}:{sid}")
            if teacher_hash != source_hash:
                raise ValueError(f"{family} audio hash mismatch for {sid}")

    rejected = {
        "missing_whisper": 0,
        "empty_output": 0,
        "low_two_of_three_agreement": 0,
        "low_whisper_confidence": 0,
        "low_devanagari_ratio": 0,
    }
    accepted: list[dict] = []
    selected_similarity_values: list[float] = []
    pairwise_similarity_values = {
        "whisper_indicconformer": [],
        "whisper_sravaani": [],
        "indicconformer_sravaani": [],
    }
    selected_ratio_values: list[float] = []
    selected_families: Counter[str] = Counter()
    support_counts: Counter[int] = Counter()

    model_info = {
        "whisper_seq2seq": {
            "model_id": args.whisper_id,
            "revision": args.whisper_revision,
            "license": args.whisper_license,
        },
        "indicconformer_ctc": {
            "model_id": args.indicconformer_id,
            "revision": args.indicconformer_revision,
            "license": args.indicconformer_license,
        },
        "sravaani_fastconformer_tdt": {
            "model_id": args.sravaani_id,
            "revision": args.sravaani_revision,
            "source_model_revision": args.sravaani_source_revision,
            "license": args.sravaani_license,
        },
    }

    for base_row in base_rows:
        sid = base_row["sample_id"]
        whisper_row = indexed["whisper_seq2seq"].get(sid)
        if whisper_row is None:
            rejected["missing_whisper"] += 1
            continue

        texts = {
            "whisper_seq2seq": str(whisper_row.get("pseudo_text") or "").strip(),
            "indicconformer_ctc": str(indexed["indicconformer_ctc"][sid].get("prediction") or "").strip(),
            "sravaani_fastconformer_tdt": str(indexed["sravaani_fastconformer_tdt"][sid].get("prediction") or "").strip(),
        }
        if any(not value for value in texts.values()):
            rejected["empty_output"] += 1
            continue

        families = list(texts)
        pairwise = {}
        for i, family_a in enumerate(families):
            for family_b in families[i + 1:]:
                pairwise[(family_a, family_b)] = similarity(texts[family_a], texts[family_b])

        pairwise_similarity_values["whisper_indicconformer"].append(
            pairwise[("whisper_seq2seq", "indicconformer_ctc")]
        )
        pairwise_similarity_values["whisper_sravaani"].append(
            pairwise[("whisper_seq2seq", "sravaani_fastconformer_tdt")]
        )
        pairwise_similarity_values["indicconformer_sravaani"].append(
            pairwise[("indicconformer_ctc", "sravaani_fastconformer_tdt")]
        )

        support = {
            family: sum(
                score >= args.min_agreement
                for (left, right), score in pairwise.items()
                if family in {left, right}
            )
            for family in families
        }
        if max(support.values()) < 1:
            rejected["low_two_of_three_agreement"] += 1
            continue

        # Medoid: the transcript most similar to the other two. Stable family order
        # breaks ties in favor of SraVaani, then IndicConformer, then Whisper.
        preference = ["sravaani_fastconformer_tdt", "indicconformer_ctc", "whisper_seq2seq"]
        medoid = max(
            preference,
            key=lambda family: sum(
                similarity(texts[family], texts[other])
                for other in families if other != family
            ),
        )
        medoid_similarities = [
            similarity(texts[medoid], texts[other])
            for other in families if other != medoid
        ]
        selected_score = statistics.mean(medoid_similarities)
        if support[medoid] < 1 or selected_score < args.min_agreement:
            rejected["low_two_of_three_agreement"] += 1
            continue
        whisper_conf = float(whisper_row.get("teacher_confidence") or 0.0)
        if whisper_conf < args.min_whisper_confidence:
            rejected["low_whisper_confidence"] += 1
            continue

        selected_text = texts[medoid]
        script_ratio = devanagari_letter_ratio(selected_text)
        if script_ratio < args.min_devanagari_ratio:
            rejected["low_devanagari_ratio"] += 1
            continue

        selected_similarity_values.append(selected_score)
        selected_ratio_values.append(script_ratio)
        selected_families[medoid] += 1
        support_counts[support[medoid]] += 1
        accepted.append({
            "sample_id": sid,
            "pseudo_text": selected_text,
            "label_source": "teacher_consensus",
            "teacher_ids": [model_info[family]["model_id"] for family in families],
            "teacher_families": families,
            "model_revision": ";".join(
                f"{family}@{model_info[family]['revision']}" for family in families
            ),
            "model_license": ";".join(model_info[family]["license"] for family in families),
            "teacher_confidence": round(selected_score, 5),
            "teacher_agreement_score": round(selected_score, 5),
            "confidence_details": {
                "agreement_metric": "mean normalized grapheme similarity from selected medoid to the other two teacher transcripts",
                "selected_medoid_family": medoid,
                "selected_medoid_support_count": support[medoid],
                "pairwise_similarity": {
                    f"{left}__{right}": round(score, 5)
                    for (left, right), score in pairwise.items()
                },
                "whisper_model_confidence": round(whisper_conf, 5),
                "selected_transcript_devanagari_letter_ratio": round(script_ratio, 5),
                "score_is_calibrated_probability": False,
            },
            "whisper_text": texts["whisper_seq2seq"],
            "indicconformer_text": texts["indicconformer_ctc"],
            "sravaani_text": texts["sravaani_fastconformer_tdt"],
            "human_reference_overwritten": False,
            "audio_sha256": base_row.get("audio_sha256"),
        })

    if len(accepted) < args.min_accepted:
        raise SystemExit(
            f"Only {len(accepted)} three-teacher consensus labels passed (minimum {args.min_accepted}); "
            "refusing to train on a negligible pool."
        )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in accepted),
        encoding="utf-8",
    )
    report = {
        "base_train_only_audio_records": len(base_rows),
        "whisper_filtered_records": len(teacher_rows["whisper_seq2seq"]),
        "indicconformer_prediction_records": len(teacher_rows["indicconformer_ctc"]),
        "sravaani_prediction_records": len(teacher_rows["sravaani_fastconformer_tdt"]),
        "consensus_accepted_records": len(accepted),
        "acceptance_rate_over_base": len(accepted) / max(1, len(base_rows)),
        "rejected_by_reason": rejected,
        "pairwise_similarity_distribution": {
            name: distribution(values) for name, values in pairwise_similarity_values.items()
        },
        "selected_medoid_similarity_distribution": distribution(selected_similarity_values),
        "selected_devanagari_letter_ratio_distribution": distribution(selected_ratio_values),
        "selected_medoid_family_counts": dict(selected_families),
        "selected_medoid_support_counts": dict(support_counts),
        "minimum_two_of_three_agreement": args.min_agreement,
        "minimum_whisper_confidence": args.min_whisper_confidence,
        "minimum_devanagari_letter_ratio": args.min_devanagari_ratio,
        "teachers": model_info,
        "training_input_only": True,
        "test_references_read": False,
        "human_references_overwritten": 0,
        "score_interpretation": "Three-teacher medoid and two-of-three agreement heuristic only; not a calibrated probability and not proof of transcript correctness.",
        "warning": "Consensus labels remain pseudo-labels. Shared teacher errors are possible. The student is evaluated separately; test sets are never used for pseudo-labelling.",
    }
    output.with_suffix(".report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
