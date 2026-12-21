# CellVibe architecture

## Design goal

Provide a modular software layer for quantitative cellular-mechanics research that preserves measurement provenance and works with existing instrument formats and scientific ecosystems.

## Layers

- **Acquisition adapters:** instrument-specific readers; preserve raw data and native units.
- **Metadata model:** study, sample, experimental unit, replicate, condition, acquisition, channel, calibration and data asset.
- **Validation and QC:** schema checks, integrity, timebase, sampling, missing values, unit/calibration completeness and warnings.
- **Analysis engine:** independent method modules with versioned parameter models and typed outputs.
- **Workbench and orchestration:** interactive inspection, reproducible runs, comparison, visualization and export.
- **Validation lab:** fixtures, reference signals, null/surrogate controls and benchmark reports.

## Rules

- No silent modification of raw files.
- No guessing units or calibration.
- No inference of biological sample identity from filenames or timestamps.
- No mixing of technical and biological replicates.
- Each analysis run records software version, configuration and exact input asset identifiers.
- Instrument modalities remain distinct unless a validated mapping defines their relationship.

## Extension model

Readers and analysis methods should use stable registration interfaces. Optional dependencies must remain optional. Plugins should declare supported formats, units, schema versions, dependencies, evidence level and tests.
