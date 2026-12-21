# ADR-0001: CellVibe scope and modular architecture

- **Status:** Proposed
- **Decision:** Adopt a modular research-software ecosystem around explicit data contracts, instrument adapters, QC, analysis methods, provenance and validation.

## Context

CellVibe began with specific signal-analysis and U251 data-audit work. The long-term research problem is broader: cellular mechanical measurements differ across instruments, modalities, units, calibration and experimental context. A single parser or analysis script cannot solve interoperability and reproducibility across laboratories.

## Decision

Keep instrument readers and scientific methods modular. Establish a shared metadata and provenance layer. Reuse existing standards through explicit adapters. Make scientific evidence level and component maturity visible.

## Consequences

- Existing work is migrated selectively and reviewed, not copied wholesale into a monolith.
- No universal binary format is introduced at the outset.
- External plugins can be supported after stable interfaces and tests exist.
- Biological validity remains separate from software reliability.
