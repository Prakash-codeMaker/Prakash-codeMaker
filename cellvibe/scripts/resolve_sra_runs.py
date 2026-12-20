"""Resolve public U251 GEO sample IDs to SRA runs and FASTQ metadata.

This is a metadata-only discovery step. It does not download FASTQ files,
run aligners or modify source data.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


USER_AGENT = "CellVibe-public-data-research/0.1 (reproducible SRA metadata resolver)"
ENA_FIELDS = ",".join(
    [
        "run_accession",
        "experiment_accession",
        "sample_accession",
        "fastq_ftp",
        "fastq_md5",
        "fastq_bytes",
        "submitted_ftp",
        "submitted_md5",
        "submitted_bytes",
        "library_strategy",
        "library_layout",
        "scientific_name",
        "base_count",
        "read_count",
    ]
)


class ResolutionError(RuntimeError):
    pass


def fetch_text(url: str, *, attempts: int = 4) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/plain,*/*"},
    )
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return response.read().decode("utf-8", errors="replace")
        except Exception as exc:  # network/API errors should include their cause
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(2 ** attempt)
    raise ResolutionError(f"Could not retrieve {url}: {last_error}") from last_error


def parse_srx_accessions(geo_soft: str) -> list[str]:
    values = re.findall(r"\bSRX\d+\b", geo_soft)
    return list(dict.fromkeys(values))


def fetch_geo_sample(gsm: str) -> tuple[str, list[str]]:
    # GEO's native SOFT endpoint exposes the SRA relation directly. E-utilities
    # does not expose a supported "geo" database on all NCBI mirrors.
    urls = [
        "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?"
        + urllib.parse.urlencode(
            {"targ": "self", "acc": gsm, "form": "text", "view": "full"}
        ),
        "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?"
        + urllib.parse.urlencode(
            {"acc": gsm, "targ": "self", "form": "text", "view": "full"}
        ),
    ]
    errors = []
    for url in urls:
        try:
            text = fetch_text(url)
            accessions = parse_srx_accessions(text)
            if accessions:
                return text, accessions
            errors.append(f"{url}: no SRX accessions found")
        except Exception as exc:
            errors.append(f"{url}: {exc}")

    # Last fallback: SRA E-utilities search by linked GEO sample accession.
    params = urllib.parse.urlencode(
        {"db": "sra", "term": gsm, "retmode": "json"}
    )
    search_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{params}"
    try:
        payload = json.loads(fetch_text(search_url))
        ids = payload.get("esearchresult", {}).get("idlist", [])
        if ids:
            summary_params = urllib.parse.urlencode(
                {"db": "sra", "id": ",".join(ids), "retmode": "json"}
            )
            summary_url = (
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?"
                + summary_params
            )
            summary = json.loads(fetch_text(summary_url))
            result = summary.get("result", {})
            accessions = []
            for uid in ids:
                item = result.get(uid, {})
                for key in ("accession", "expaccession", "expxml"):
                    value = item.get(key, "")
                    accessions.extend(parse_srx_accessions(str(value)))
            accessions = list(dict.fromkeys(accessions))
            if accessions:
                return json.dumps(summary), accessions
    except Exception as exc:
        errors.append(f"SRA E-utilities fallback: {exc}")

    raise ResolutionError(
        f"Could not resolve {gsm} to an SRA experiment accession. "
        + " | ".join(errors)
    )


def fetch_ena_runs(srx: str) -> list[dict[str, str]]:
    params = urllib.parse.urlencode(
        {
            "accession": srx,
            "result": "read_run",
            "fields": ENA_FIELDS,
            "format": "tsv",
        }
    )
    url = f"https://www.ebi.ac.uk/ena/portal/api/filereport?{params}"
    body = fetch_text(url)
    reader = csv.DictReader(io.StringIO(body), delimiter="\t")
    rows = list(reader)
    if not rows or not reader.fieldnames or "run_accession" not in reader.fieldnames:
        raise ResolutionError(f"ENA returned no run rows for {srx}: {body[:500]}")
    return rows


def split_semicolon_values(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(";") if item.strip()]


def integer_size(value: str | None) -> int:
    if not value:
        return 0
    total = 0
    for part in split_semicolon_values(value):
        try:
            total += int(part)
        except ValueError:
            continue
    return total


def resolve(manifest_path: Path, output_dir: Path) -> dict[str, Any]:
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as handle:
        samples = list(csv.DictReader(handle, delimiter="\t"))
    if not samples:
        raise ResolutionError(f"Sample manifest is empty: {manifest_path}")

    all_runs: list[dict[str, str]] = []
    sample_results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for index, sample in enumerate(samples):
        gsm = sample["sample_id"].strip()
        print(f"[{index + 1}/{len(samples)}] Resolving {gsm} ...", flush=True)
        try:
            soft_text, srx_accessions = fetch_geo_sample(gsm)
            if not srx_accessions:
                raise ResolutionError("No SRX experiment accession found in GEO sample record")
            run_count = 0
            sample_bytes = 0
            for srx in srx_accessions:
                run_rows = fetch_ena_runs(srx)
                for run in run_rows:
                    run = {key: (value or "").strip() for key, value in run.items()}
                    run["gsm_sample_id"] = gsm
                    run["series_accession"] = sample.get("series_accession", "")
                    run["condition"] = sample.get("condition", "")
                    run["treatment"] = sample.get("treatment", "")
                    run["time_value"] = sample.get("time_value", "")
                    run["time_unit"] = sample.get("time_unit", "")
                    run["sra_experiment_accession"] = srx
                    run["fastq_files"] = ";".join(split_semicolon_values(run.get("fastq_ftp")))
                    run["fastq_total_bytes"] = str(integer_size(run.get("fastq_bytes")))
                    run["submitted_files"] = ";".join(split_semicolon_values(run.get("submitted_ftp")))
                    run["submitted_total_bytes"] = str(integer_size(run.get("submitted_bytes")))
                    all_runs.append(run)
                    run_count += 1
                    sample_bytes += integer_size(run.get("fastq_bytes"))
            sample_results.append(
                {
                    "sample_id": gsm,
                    "series_accession": sample.get("series_accession", ""),
                    "sra_experiment_accessions": srx_accessions,
                    "run_count": run_count,
                    "fastq_bytes": sample_bytes,
                    "resolution": "resolved",
                }
            )
        except Exception as exc:
            errors.append({"sample_id": gsm, "error": str(exc)})
            sample_results.append(
                {
                    "sample_id": gsm,
                    "series_accession": sample.get("series_accession", ""),
                    "sra_experiment_accessions": [],
                    "run_count": 0,
                    "fastq_bytes": 0,
                    "resolution": "unresolved",
                    "error": str(exc),
                }
            )

    output_dir.mkdir(parents=True, exist_ok=True)
    run_fields = [
        "gsm_sample_id",
        "series_accession",
        "condition",
        "treatment",
        "time_value",
        "time_unit",
        "sra_experiment_accession",
        "run_accession",
        "sample_accession",
        "library_strategy",
        "library_layout",
        "scientific_name",
        "base_count",
        "read_count",
        "fastq_files",
        "fastq_md5",
        "fastq_total_bytes",
        "submitted_files",
        "submitted_md5",
        "submitted_total_bytes",
    ]
    with (output_dir / "u251_sra_run_manifest.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=run_fields, delimiter="\t", extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(all_runs)

    total_bytes = sum(int(item.get("fastq_total_bytes") or 0) for item in all_runs)
    report = {
        "source": "NCBI GEO sample records + European Nucleotide Archive run metadata",
        "manifest": manifest_path.name,
        "sample_count": len(samples),
        "resolved_sample_count": sum(x["resolution"] == "resolved" for x in sample_results),
        "unresolved_sample_count": sum(x["resolution"] == "unresolved" for x in sample_results),
        "run_count": len(all_runs),
        "fastq_total_bytes": total_bytes,
        "fastq_total_gib": round(total_bytes / (1024 ** 3), 3),
        "fastq_file_count": sum(
            len(split_semicolon_values(run.get("fastq_ftp"))) for run in all_runs
        ),
        "sample_results": sample_results,
        "errors": errors,
        "downloaded_fastq": False,
        "scope_note": (
            "Metadata discovery only. FASTQ files have not been downloaded. "
            "Run sizes and layout should be reviewed before allocating compute. "
            "Experiment-level accessions may expand to multiple sequencing runs."
        ),
    }
    (output_dir / "u251_sra_discovery.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    if errors:
        print(
            f"WARNING: {len(errors)} of {len(samples)} GEO samples did not resolve.",
            flush=True,
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = resolve(args.manifest, args.output_dir)
    return 0 if report["resolved_sample_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
