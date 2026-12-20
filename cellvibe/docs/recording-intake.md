# CellVibe recording intake and format confirmation

**Status:** the instrument-native export format has not yet been inspected. The current time_s,signal CSV in examples/ is a synthetic demonstration format only. It is not evidence that the pilot recordings use those headers or units.

## What is needed to map the real data

For one representative recording, preserve and provide:

1. An anonymised export containing the original header row and a small sample of rows. Do not rename columns or resample it before sharing.
2. The instrument manufacturer and model, acquisition software and version.
3. The export setting or manual that defines each column, channel, unit and timestamp.
4. Configured sampling rate, time base, trigger/start-time meaning, channel/gain settings and any acquisition filters.
5. A blinded sample code, cell line, passage and relevant preparation/protocol identifier.
6. For an acoustic exposure: the recorded condition code and the parameters actually logged by the lab (for example, waveform, frequency, pressure or intensity with units, duty cycle, duration, transducer/coupling details, calibration reference and temperature). Leave parameters blank when they were not measured or recorded.
7. For image sequences: modality, microscope/camera, objective, pixel calibration, frame interval, exposure and channel/illumination settings.

Use recording_metadata.template.json as a checklist. It is intentionally full of null fields; these are not defaults. They must remain unknown until supported by source records.

## Data handling

- Keep the original acquisition export immutable. Work only on a copy.
- Do not put patient, staff or other directly identifying information in a public repository.
- Do not upload confidential or institution-restricted recordings. A small anonymised excerpt may be used only when the relevant data owner permits it.
- Preserve the original filename and compute a SHA-256 digest before any conversion.
- If the export is proprietary binary, first provide its file extension, instrument details and vendor export documentation. Do not guess a parser.

## Mapping decision

After inspecting the real header and vendor documentation, choose and test one explicit mapping:

- time column + documented time unit; or
- sample index + documented configured sampling rate; or
- a vendor-specific parser that preserves all channels and acquisition metadata.

The importer must fail closed on unknown units, missing columns, non-finite values, duplicate/reversed timestamps and unexplained channel ambiguity. It must never silently convert, interpolate, smooth, filter or overwrite raw data.

## Analysis gate

This intake step is only for file integrity and data provenance. It does not define a cellular mechanical-integrity metric and does not establish a biological response.

Before comparing exposed and control recordings, document a blinded sample/condition key, predeclared quality-control and exclusion rules, the signal/image measurement definition, calibration and repeatability checks, and the analysis plan. Do not choose these after inspecting group outcomes.

## Current pilot boundary

Five U251 pilot recordings have been selected but have not yet been analysed. No biological effect has been demonstrated. The public repository currently contains only a synthetic example and a generic CSV QC starter.
