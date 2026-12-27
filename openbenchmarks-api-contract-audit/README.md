# Openbenchmarks public API contract audit

A small, read-only audit of the public benchmark index against the published OpenAPI schema for `GET /api/benchmarks/{slug}`.

## Finding (observed 27 December 2026)

The public index at `https://openbenchmarks.com/api/benchmarks` reports six benchmark slugs. The path parameter enum in `https://openbenchmarks.com/openapi.json` lists only four. The two index slugs absent from the schema are:

- `company-funding`
- `inference`

Both corresponding detail URLs returned JSON benchmark documents when checked:

- `https://openbenchmarks.com/api/benchmarks/company-funding`
- `https://openbenchmarks.com/api/benchmarks/inference`

This is a schema/index consistency issue, not evidence that either benchmark endpoint is unavailable. The OpenAPI document may be incomplete even though the runtime endpoints are present. Clients that validate or generate SDKs from the OpenAPI enum may reject valid slugs or fail to expose those endpoints.

## Reproduce

Run the included fixture test (no network required):

```bash
python -m unittest discover -s tests -v
python audit_contract.py --index fixtures/index.json --openapi fixtures/openapi.json
```

Run against the current public, read-only, no-auth API:

```bash
python audit_contract.py --check-details
```

The live run fetches only the public index, the public OpenAPI JSON, and one detail GET per slug. It makes no provider API calls, uses no API keys, and does not submit or change data.

Exit codes: `0` consistent; `1` index/spec mismatch; `2` fetch or shape error.

## Suggested fix

Either update the `slug` enum from the same source that produces `/api/benchmarks`, or remove the static enum if the index is intended to be the authoritative discovery mechanism. Add a contract test that requires the index and OpenAPI enum to agree so new benchmark slugs cannot silently drift out of the public specification.

## Evidence and limitations

- Index timestamp observed: `2026-12-27T12:00:00.000Z`.
- OpenAPI document version observed: `0.2.0`.
- Detail response bodies observed for the two omitted slugs identify their matching `slug` values.
- The fixtures preserve only the relevant fields needed to reproduce the mismatch; they are not complete snapshots of either large API response.
- This is an independent external audit/sample, not an upstream fix, a security vulnerability claim, or a claim that the Openbenchmarks team has reviewed it.
