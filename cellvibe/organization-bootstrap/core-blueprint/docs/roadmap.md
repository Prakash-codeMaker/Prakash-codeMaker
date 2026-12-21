# CellVibe roadmap

This is a capability roadmap, not a promise of release dates.

## M0 — Public foundation
Publish the organization profile, community policies, flagship repository, license after provenance review, citation metadata and CI.

**Exit:** clean installation, tested CI, documented scope and scientific evidence boundary.

## M1 — Data contract
Define study, sample, experimental unit, replicate, condition, acquisition, channel, calibration, data asset and analysis-run entities. Add a schema validator and synthetic examples.

**Exit:** valid examples pass; ambiguous and incomplete inputs produce explicit diagnostics.

## M2 — Core QC and importers
Review existing readers, define modality contracts and add reference fixtures.

**Exit:** supported instrument exports pass documented parser and regression tests.

## M3 — Analysis interfaces and workbench
Stabilize method registration, parameters, result schemas and reproducible export manifests.

**Exit:** a clean environment reproduces a documented analysis example.

## M4 — Benchmarks and external validation
Curate licensed reference data, noise/drift/null/surrogate controls, and obtain authoritative experimental mappings.

**Exit:** benchmark reports disclose scope, uncertainty, exclusions and replication status.

## M5 — Extensible ecosystem
Publish plugin APIs, HPC workflow templates, interoperability adapters and community-maintained extensions.

**Exit:** independent contributors can ship compatible, reviewed modules.
