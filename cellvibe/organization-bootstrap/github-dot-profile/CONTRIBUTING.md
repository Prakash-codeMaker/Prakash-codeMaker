# Contributing to CellVibe

Thank you for helping improve open infrastructure for quantitative cell mechanics. Contributions are welcome from software developers, experimental scientists, instrument specialists and data stewards.

## Ways to contribute

- Report reproducible bugs or confusing documentation.
- Document instrument export formats and metadata requirements.
- Add synthetic fixtures and parser regression tests.
- Improve data schemas and interoperability mappings.
- Review scientific assumptions, calibration requirements and validation plans.
- Implement readers, analysis methods, visualizations or workflows.

## Before opening a pull request

1. Search existing issues and discussions for related work.
2. For substantial changes, open an issue or CVEP proposal first.
3. Keep changes focused and explain the problem they solve.
4. Include tests for code changes and examples for schema or documentation changes.
5. Preserve original files and units; do not silently transform raw data.
6. State assumptions, limitations and any change to scientific interpretation.
7. Do not include secrets, identifiable data, restricted data or data without publication permission.

## Scientific integrity

- Distinguish technical replicates from biological replicates and experimental units.
- Never infer cell/sample mappings from filenames or timestamps without authoritative source evidence.
- Synthetic test results demonstrate software behavior, not biological validity.
- Avoid claims of diagnosis, phenotype classification or treatment effect without appropriate validation.
- Record sources and licenses for all data, code and reference materials.

## Review expectations

Maintainers may ask for additional tests, provenance, calibration details or domain review. A pull request may be declined when its scientific assumptions cannot be evaluated or when data rights are unclear.

By participating, you agree to follow the Code of Conduct.
