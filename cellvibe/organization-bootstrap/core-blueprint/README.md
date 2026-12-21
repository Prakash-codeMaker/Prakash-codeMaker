# CellVibe core blueprint

This folder describes the intended architecture and governance of the future `cell-vibe/cellvibe` flagship repository. It is a design baseline, not a replacement for the existing implementation.

The first migration must preserve the current code's Git history, review all dependencies and licenses, retain provenance reports, and reconcile files rather than overwrite them with a scaffold.

## Intended capability layers

1. **Data contracts** — studies, samples, experimental units, replicates, conditions, acquisitions, channels, calibrations and data assets.
2. **Interoperability** — format-specific readers that preserve original values, units and metadata.
3. **Quality control** — integrity, timestamp, sampling, missingness, unit and metadata checks.
4. **Analysis methods** — versioned algorithms with explicit assumptions and outputs.
5. **Workbench and workflows** — inspect, configure, execute, compare, visualize and export.
6. **Validation** — synthetic fixtures, physical reference measurements, curated benchmarks and independent replication.

## Evidence boundary

Software checks establish software properties. They do not establish a biological response, a valid phenotype, diagnostic accuracy or clinical utility. Those claims require their own study design and evidence.
