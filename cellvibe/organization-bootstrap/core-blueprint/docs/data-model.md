# CellVibe data model (initial design)

## Purpose

Connect experimental meaning to immutable source files and derived measurements. This model is a metadata layer, not a replacement for raw instrument formats.

## Core entities

- **Investigation:** overarching project and research question.
- **Study:** a bounded experimental study, protocol version and governance context.
- **Sample:** biological material with a stable, preferably pseudonymous identifier.
- **Experimental unit:** the independently assigned unit defined by the study design.
- **Replicate:** explicitly typed biological or technical repeat.
- **Condition:** treatment, control or environmental condition with dose, duration and timing when applicable.
- **Acquisition:** instrument session or acquisition event with time, settings, software and calibration references.
- **Channel:** measured quantity, source, channel mapping and native unit.
- **Calibration:** instrument, method, date, range, coefficients, uncertainty and source evidence.
- **Data asset:** immutable source or derived file with URI/accession, checksum, format, license and role.
- **Analysis run:** method/version, environment, parameters, input assets, output assets and provenance.

## Required behavior

- Stable identifiers within a study.
- Explicit missing/unknown values.
- Explicit time and signal units.
- Explicit source of sampling-rate information.
- Explicit distinction between biological and technical replication.
- Source checksums for immutable files where feasible.
- Source evidence for sample/condition mappings.

Multiple files may belong to one cell, sample, session or experiment. File count is never assumed to equal replicate count.
