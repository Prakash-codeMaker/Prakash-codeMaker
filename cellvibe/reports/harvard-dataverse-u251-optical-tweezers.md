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

All 403 U251 folder files are timestamp-named JPK text exports. The folder-level inventory has no per-file condition identifiers in its directory labels, descriptions or filenames beyond acquisition timestamps. The published article identifies the complete 403-record U251 set as a control/reference cell-line cohort reused in several comparisons against A549 recordings. This establishes the cohort-level role, but not each U251 file's biological replicate or acquisition subcondition. Do not infer experimental groups from filename timestamps or file order.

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


## Published experimental-design mapping (article-level, not per-file)

The associated article, *Single-cell vibration analysis for potential diagnostic applications* (Topham et al., 2026; DOI: https://doi.org/10.1016/j.bpr.2026.100252), describes the 403 U251 recordings as a **U251 control/reference cohort**. The same 403-record cohort is used in separate cell-line classification comparisons against A549 recordings acquired in:
- microfluidic chambers (A549 n=173);
- open dished chambers (A549 n=129);
- cell-cycle synchronization experiments (A549 n=105);
- agarose-adjusted viscosity groups (A549 n=29, 30 and 27).

This is a cohort-level experimental-design label, not evidence that the 403 U251 recordings themselves were each assigned to all those A549 conditions. Do not duplicate U251 records as independent U251 observations or assign U251 file-level chamber, cycle or viscosity labels from these comparator groups. The paper's figures and classification models reuse the same U251 reference cohort. Article: https://pmc.ncbi.nlm.nih.gov/articles/PMC12915227/

## Dataverse metadata audit

The public dataset API lists 894 text files in five folders: A549 Microfluidics (174), A549 Dished (126), A549 Synchronized (105), A549 Viscosity (86), and U251 Glioblastoma Recordings (403). The API's file-level metadata for each inspected U251 record contains only its file label, directory label, empty description and access status. All 403 U251 files have empty descriptions in the dataset file listing; no separate sample-key/condition-map file is present among the 894 deposited file records.

The dataset-level description says that recordings have accompanying sample identifiers and experimental-condition identifiers, but the current public file listing does not expose a file-to-sample key. Therefore the biological replicate, acquisition batch and per-record chamber/medium/cell-cycle context remain unresolved from the public API inventory. This is a documented metadata gap, not proof that such a key does not exist outside the published file listing. Do not manufacture a mapping.

## File-size screen

A read-only inventory scan of all 403 U251 manifest entries gives:
- minimum file size: 10,852,892 bytes (10.35 MiB);
- 5th percentile: 147,193,641 bytes;
- median: 161,056,679 bytes (153.60 MiB);
- 95th percentile: 168,288,500 bytes;
- maximum: 169,867,110 bytes;
- exactly two exports are smaller than 50 MiB: Dataverse file IDs 13106613 (10.35 MiB) and 13106474 (23.15 MiB).

The first small file (13106613) was checksum-verified and parsed: it contains 97,485 of 1,500,000 declared points and is correctly flagged as short. The second small-size candidate (13106474; 24,275,178 bytes; MD5 0ac76d188ed4423ee2c4a439160663e1) is being added to the same checksum-first parser workflow. A small file size is a screening flag only; it must not be called truncated until its header and actual rows are checked.

## Scope and scientific interpretation

The published cohort supports testing the NanoTracker import and signal-QC code against genuine U251 optical-tweezers exports. It is not the CellVibe acoustic-exposure pilot, not an ultrasound/sham study, and not a CellVibe treatment-effect result. Cohort-level paper labels are not per-file labels. Any future multi-recording spectrum or classifier must wait until the file-to-sample key, calibration metadata, preprocessing choices and grouping structure can be recovered.
