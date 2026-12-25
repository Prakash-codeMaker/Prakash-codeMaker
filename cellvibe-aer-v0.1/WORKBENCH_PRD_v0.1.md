# CellVibe Workbench 0.1 — Product Requirements (Draft)

## Product statement
A local-first research data workbench that converts an ultrasound/3D-matrix experiment folder into a versioned, traceable Run Passport showing source files, instrument/calibration records, sample metadata, measurement evidence class, uncertainty, analysis provenance and QA flags.

## Primary user
A researcher or core-facility scientist who runs repeated ultrasound/mechanobiology experiments and currently reconciles files, spreadsheets, scripts and microscopy tools manually.

## Problem to validate
Experiment metadata and raw outputs may be distributed across instrument computers, calibration certificates, spreadsheets, image-analysis tools and ELNs. This may make run-to-run and lab-to-lab comparisons slow or incomplete. This is a hypothesis; validate by observing real past experiments.

## Must-have features
1. Projects, protocol versions and immutable run IDs.
2. File upload, SHA-256 hashes and raw-file manifest.
3. Instrument and calibration records.
4. Sample/matrix geometry, formulation, batch and rheology metadata.
5. Measurement record with value, UCUM unit, evidence class (measured/corrected/model-derived/inferred), method, source file and uncertainty.
6. JSON Schema validation and visible quality flags.
7. Comparison of independent batches and technical repeats.
8. PDF/HTML Run Passport and RO-Crate export.
9. Local-first storage and explicit export/delete controls.

## Non-goals
No transducer control, real-time safety functions, general-purpose ultrasound simulation, complete ELN/LIMS, universal proprietary-file support, automatic cell-fate prediction, clinical or therapeutic functionality.

## MVP acceptance tests
- A run cannot be marked complete when mandatory calibration or sample fields are missing; missing fields remain visible.
- Every imported file retains its original bytes and a verifiable checksum.
- Units are machine-readable and conversions are logged.
- Derived values link to source files, tool/version, parameters and code version.
- Reports separate measured, corrected, model-derived and inferred values.
- A second analyst can reproduce a report from the exported package and documented environment.
- Export package validates against its declared schema and includes provenance.

## Pilot success metrics
- Time to assemble a report versus the lab's current workflow.
- Percentage of required metadata captured at run creation.
- Percentage of derived outputs with traceable lineage.
- Number and severity of missing/invalid metadata fields found.
- Independent analyst reproduction success.
- User willingness to run a second protocol and pay for a pilot.

## Go/no-go
Proceed beyond prototype only if two labs provide permissioned real datasets and at least one host lab or core facility commits time or funding to a pilot. Stop or redesign if current tools already solve the problem adequately or source data cannot be obtained.
