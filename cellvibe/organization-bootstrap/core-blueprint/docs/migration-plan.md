# Migration plan for the CellVibe flagship repository

## Source

The existing implementation is maintained in `Prakash-codeMaker/Prakash-codeMaker`, primarily under `cellvibe/`, with active development on `cellvibe/u251-stratified-validation-batch` and PR #9.

## Preserve history

Do not replace the implementation with a new scaffold or a copy-only import. Once the destination repository is available:

1. Clone the source repository and fetch the intended branch.
2. Inventory tracked files, generated outputs, tests, CI and large-file references.
3. Review provenance, ownership, licenses and third-party notices.
4. Extract the `cellvibe/` directory history using `git filter-repo` or an equivalent reviewed history-preserving process.
5. Confirm the destination is empty before pushing the filtered history.
6. Apply new organization policies and foundation files by reconciling them with existing files.
7. Run the complete test suite and destination CI.
8. Preserve the original repository and PR as an auditable development record.

## Scientific safeguards

- Do not migrate restricted raw data, secrets, personal data or unlicensed files.
- Keep 2025 and 2026 research cohorts separate.
- Do not infer biological replicate/sample mappings from filenames or timestamps.
- Preserve checksum and parser reports with their stated scope.
- Do not claim biological or clinical validation from synthetic tests or file-integrity checks.

## Intended repositories

- `cell-vibe/.github`: organization profile and shared community health files.
- `cell-vibe/cellvibe`: flagship research software and documentation.

The GitHub App must have access to the organization before the connector can publish to these destinations.
