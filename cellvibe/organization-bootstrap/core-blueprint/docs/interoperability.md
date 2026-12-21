# Interoperability strategy

CellVibe should reuse established standards where they fit rather than invent a universal file format immediately.

## Standards to evaluate

- **ISA:** investigation, study, assay and experimental metadata.
- **OME / OME-TIFF:** microscopy metadata, image dimensions, channels and acquisition context.
- **NWB:** selected time-series and neurophysiology use cases where its data model is appropriate.
- **RO-Crate:** packaging research data, workflows, software and provenance.
- **BIDS:** a model for community-driven specifications, schemas, validators and compatibility rules.
- **AnnData / MuData:** selected high-dimensional and multimodal matrix representations.

These standards have different scopes and are not interchangeable. CellVibe should provide explicit, tested mappings and adapters rather than claim that one standard covers all modalities.

## Adapter requirements

Each reader should declare supported instrument/export versions, channel mapping, native units, timestamp semantics, calibration requirements, known limitations and test fixtures. Unknown fields remain unknown; the reader must not guess.
