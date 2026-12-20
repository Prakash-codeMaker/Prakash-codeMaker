# Harvard Dataverse U251 optical-tweezers file inventory

- Dataset: Optical Tweezers Force Spectroscopy Dataset of A549 and U251 Cells Across Chamber, Viscosity, and Cell-Cycle Conditions
- DOI: https://doi.org/10.7910/DVN/G7ZSG7
- Version: 1; published 2025-11-01
- License: CC0 1.0
- U251 folder files: 403
- Total U251 file size: 63,515,973,683 bytes (59.154 GiB)
- Median file size: 153.60 MiB
- File types: txt

## Acquisition description

The deposit description states that each record is a 15-second single-cell measurement at 100 kHz, acquired using a Bruker NanoTracker 2 optical-tweezers system. It describes U251 glioblastoma and A549 lung-carcinoma recordings across environmental and biological contexts.

## Inventory interpretation

All 403 U251 folder files are timestamp-named JPK text exports. The folder-level inventory has no per-file condition identifiers in its directory labels, descriptions or filenames beyond acquisition timestamps. The per-record mapping to chamber, cell-cycle or viscosity condition is therefore not established by this file inventory; do not infer experimental groups from the filename timestamp.

The dataset-level license is CC0 1.0, while the Dataverse version also reports file-access-request settings. Confirm the access path and terms shown by Dataverse before any bulk retrieval.

Each TSV row includes the stable Dataverse file ID, original filename, original size, MD5 checksum and stable API URL. The downloaded flag is false for every entry; CellVibe has not bulk-downloaded these recordings.

## A representative export header inspected

One small U251 file (Dataverse file ID 13106613; 10,852,892 bytes; MD5 26373c8598172fb4fe14e38101b6a78a) was inspected through Dataverse's file-access endpoint. The first text-export segment reports:

- Instrument: JPK10039.
- Source software: 6.1.201.
- Segment duration: 15.0 s.
- Declared points: 1,500,000.
- Columns: xSignal1, ySignal1, zSignal1, xLaserOutput1, yLaserOutput1, time, seriesTime, distance, trapDistance, xPiezoOutput.
- Units: N, N, N, m, m, s, s, m, m, m.
- Calibration slots: force for the three signal channels; distance for trap/position outputs; elapsed for the two time columns.
- First observed time steps are 10 microseconds, consistent with 100 kHz.

This was a partial header/sample inspection only. The browser returned a truncated content window for the file; the complete 1.5-million-point recording was not downloaded or analysed.

## CellVibe boundaries

The new JPK NanoTracker importer reads the actual native header schema, checks declared and observed point counts, explicit units, monotonic time and sample-rate regularity, and computes descriptive per-channel summaries. It does not infer cell stiffness, Young's modulus, viability or treatment response.
