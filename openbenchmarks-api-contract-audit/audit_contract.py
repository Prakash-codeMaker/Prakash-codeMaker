#!/usr/bin/env python3
"""Audit Openbenchmarks' public benchmark index against its OpenAPI slug enum.

Uses only the Python standard library. Online mode performs read-only GETs to
Openbenchmarks' documented no-auth public API.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

INDEX_URL = "https://openbenchmarks.com/api/benchmarks"
OPENAPI_URL = "https://openbenchmarks.com/openapi.json"
DETAIL_URL = "https://openbenchmarks.com/api/benchmarks/{slug}"


class ContractShapeError(ValueError):
    """Raised when an input document does not match the expected public schema."""


def load_json_source(source: str, timeout: float = 20.0) -> dict[str, Any]:
    if source.startswith(("https://", "http://")):
        request = Request(
            source,
            headers={
                "Accept": "application/json",
                "User-Agent": "openbenchmarks-contract-audit/1.0",
            },
        )
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed, public read-only URLs
            if response.status != 200:
                raise RuntimeError(f"GET {source} returned HTTP {response.status}")
            raw = response.read().decode("utf-8")
    else:
        raw = Path(source).read_text(encoding="utf-8")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ContractShapeError(f"Expected a JSON object from {source}")
    return payload


def index_slugs(index: dict[str, Any]) -> set[str]:
    rows = index.get("benchmarks")
    if not isinstance(rows, list):
        raise ContractShapeError("index.benchmarks must be a list")
    slugs: set[str] = set()
    for position, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("slug"), str) or not row["slug"].strip():
            raise ContractShapeError(f"index.benchmarks[{position}].slug must be a non-empty string")
        slugs.add(row["slug"])
    return slugs


def openapi_slugs(spec: dict[str, Any]) -> set[str]:
    try:
        parameters = spec["paths"]["/api/benchmarks/{slug}"]["get"]["parameters"]
    except (KeyError, TypeError) as exc:
        raise ContractShapeError("Missing GET /api/benchmarks/{slug} path parameters") from exc
    if not isinstance(parameters, list):
        raise ContractShapeError("Detail endpoint parameters must be a list")
    for parameter in parameters:
        if isinstance(parameter, dict) and parameter.get("name") == "slug" and parameter.get("in") == "path":
            enum = parameter.get("schema", {}).get("enum")
            if not isinstance(enum, list) or not all(isinstance(value, str) and value for value in enum):
                raise ContractShapeError("The slug path parameter must expose a string enum")
            return set(enum)
    raise ContractShapeError("Could not find the slug path parameter")


@dataclass(frozen=True)
class AuditResult:
    index_count: int
    schema_count: int
    index_slugs: list[str]
    schema_slugs: list[str]
    missing_from_schema: list[str]
    stale_in_schema: list[str]

    @property
    def consistent(self) -> bool:
        return not self.missing_from_schema and not self.stale_in_schema


def audit(index: dict[str, Any], spec: dict[str, Any]) -> AuditResult:
    actual = index_slugs(index)
    declared = openapi_slugs(spec)
    return AuditResult(
        index_count=len(actual),
        schema_count=len(declared),
        index_slugs=sorted(actual),
        schema_slugs=sorted(declared),
        missing_from_schema=sorted(actual - declared),
        stale_in_schema=sorted(declared - actual),
    )


def check_detail_endpoints(slugs: list[str], getter: Callable[[str], int]) -> dict[str, int | str]:
    """Run a caller-supplied GET for each slug and retain status/error per slug."""
    results: dict[str, int | str] = {}
    for slug in slugs:
        try:
            results[slug] = getter(slug)
        except Exception as exc:  # Report one failure without hiding the remaining checks.
            results[slug] = f"ERROR: {type(exc).__name__}: {exc}"
    return results


def detail_status(slug: str, timeout: float = 20.0) -> int:
    url = DETAIL_URL.format(slug=slug)
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "openbenchmarks-contract-audit/1.0",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 - slug is sourced from public index
            body = json.loads(response.read().decode("utf-8"))
            if not isinstance(body, dict) or body.get("slug") != slug:
                raise RuntimeError("response body did not identify the requested slug")
            return response.status
    except HTTPError as exc:
        return exc.code
    except URLError as exc:
        raise RuntimeError(f"network error: {exc.reason}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", help="local benchmark index JSON; omit to fetch public API")
    parser.add_argument("--openapi", help="local OpenAPI JSON; omit to fetch public spec")
    parser.add_argument("--check-details", action="store_true", help="GET each index slug to verify the detail endpoint")
    args = parser.parse_args(argv)

    try:
        index = load_json_source(args.index) if args.index else load_json_source(INDEX_URL)
        spec = load_json_source(args.openapi) if args.openapi else load_json_source(OPENAPI_URL)
        result = audit(index, spec)
        output: dict[str, Any] = {"audit": asdict(result), "consistent": result.consistent}
        if args.check_details:
            output["detail_endpoint_http_status"] = check_detail_endpoints(result.index_slugs, detail_status)
        print(json.dumps(output, indent=2))
        return 0 if result.consistent else 1
    except (OSError, RuntimeError, ValueError, ContractShapeError, json.JSONDecodeError) as exc:
        print(f"audit failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
