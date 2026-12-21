# CellVibe — reproducible signal QC starter

CellVibe is an early-stage project exploring measurable cellular mechanical behaviour alongside controlled acoustic exposure. This directory contains a small, inspectable Python starter for **signal-file validation and descriptive quality-control reporting**.

## Status and evidence boundary

- The Python workflow described in the project brief has been tested with synthetic signals.
- Five U251 pilot recordings have been selected but have **not yet been analysed**.
- No biological effect has been demonstrated.
- This starter is not a validated cellular mechanical-integrity metric and does not infer a biological response.
- The included example is synthetic and is not an experimental recording.

The code here is a documented QC foundation. It should not be described as the complete or validated CellVibe analysis pipeline.

## What this starter does

1. Reads a CSV containing time_s and signal columns.
2. Rejects missing, non-numeric, non-finite or non-monotonic samples.
3. Calculates descriptive signal statistics and sampling-interval diagnostics.
4. Writes a JSON report that records the input filename, SHA-256 digest, software version and scope limitations.

It deliberately does **not** smooth, filter, normalize, classify or interpret the signal biologically. Those decisions require documented acquisition details and a prespecified analysis plan.

## Quick start

Python 3.10 or later is required.

~~~bash
cd cellvibe
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

python -m pip install -e ".[dev,excel,scientific,imaging]"
pytest
python -m cellvibe.cli examples/synthetic_signal.csv --output reports/synthetic_qc.json
~~~

The example command produces a report for the included synthetic waveform only.

## Inspecting an unknown instrument export

Before adapting the importer to a real acquisition file, inspect its structure without changing it:

~~~bash
cellvibe-inspect path/to/recording.csv --output reports/file_inspection.json
cellvibe-inspect path/to/recording.xlsx --output reports/file_inspection.json --header-row 4
cellvibe-inspect path/to/ScanData.mat --output reports/mat_structure.json
cellvibe-inspect path/to/channel_data.h5 --output reports/hdf5_structure.json
cellvibe-inspect path/to/timelapse.ome.tif --output reports/microscopy_metadata.json
# Optional: include up to five raw rows in the report (may expose sensitive values)
cellvibe-inspect path/to/recording.xlsx --output reports/file_inspection.json --header-row 4 --include-preview
~~~

The inspector supports UTF-8 comma-, tab-, semicolon- or pipe-delimited text, `.xlsx` / `.xlsm` workbooks, `.tif` / `.tiff` microscopy images, classic MATLAB `.mat`, MATLAB v7.3/HDF5 `.mat`, and `.h5` / `.hdf5` containers. For MATLAB/HDF5 files it lists variable/dataset names, shapes, dtypes and storage metadata without reading array payloads into memory. For Excel it reports worksheet names, headers, row shape, missing/numeric/non-numeric/formula counts and numeric ranges. Use `--header-row` when an Excel export has metadata rows before the actual column headings; formulas are counted but never evaluated. Header-name matches are only candidate hints; the inspector does not select a time or signal column, infer units, resample, transform or biologically interpret data. Raw delimited/Excel preview values are omitted unless `--include-preview` is explicitly supplied.

Excel support uses optional `openpyxl`; MATLAB/HDF5 support uses optional `scipy` and `h5py`; TIFF/OME-TIFF support uses optional `tifffile`. Install all inspection extras with `python -m pip install -e ".[excel,scientific,imaging]"`. The inspector does not support proprietary binary exports, legacy `.xls`, vendor-specific `.jpk` binary files, or OME-Zarr stores. Keep the original acquisition file unchanged; the inspector is not a substitute for the instrument manual or acquisition metadata.

## Separate modality contracts

The `cellvibe.modalities` package intentionally separates three measurement types:

- `acoustic.py`: validates explicitly mapped time/value arrays, checks timestamp spacing against a declared sample rate and preserves signal values in native units. It never converts hydrophone voltage to pressure or intensity.
- `afm.py`: reads the documented four-column JPK NanoWizard text-export example (height, vertical deflection, series time and segment time). It does not calibrate the cantilever, detect contact, calculate indentation or fit Young’s modulus. Native `.jpk-force` binary files are not parsed.
- `microscopy.py`: inventories TIFF/OME-TIFF axes, image dimensions, channel names, pixel sizes and frame interval from metadata without loading image pixels or performing segmentation/tracking.
- `jpk_nanotracker.py`: streams JPK NanoTracker 2 optical-tweezers TEXT EXPORT files, preserves force/displacement channels and native units, checks sample timing and records channel-level descriptive statistics. It is not the AFM parser.

These paths have different units, calibration requirements and endpoints. A shared file inspector does not make their data interchangeable. See [scientific analysis contracts](docs/analysis-contracts.md) before adapting an instrument-specific parser.

## Transcriptomics matrix inspection

A separate RNA-seq ingestion path validates gene/feature-by-sample TSV matrices and sample metadata. It supports plain TSV, gzip-compressed TSV and GEO Series Matrix table sections.

Declared matrix scales:

- `raw_counts`: non-negative integer counts only.
- `estimated_counts`: non-negative fractional or integer estimated counts.
- `normalized_expression`: processed expression values. Record the source normalization method; negative values are compatible with documented log-transformed scales such as log2 CPM.
- `unverified_expression`: finite numeric values whose source scale or processing stage has not been established. Do not use this type for count-model or normalized-expression inference.

The validator supports explicit `matrix_column` mappings from stable sample IDs (such as GSM accessions) to the exact titles used in supplementary matrices. A blank first feature-column heading is labelled `feature_id` for structural inspection only.

Blank cells are errors by default. The caller may explicitly choose `--blank-value-policy skip` to leave them missing and report their number, or `zero` to fill them with zero. CellVibe never silently imputes missing expression values.

### Real public GEO data checks

The official NCBI supplementary files have been downloaded and inspected:

- **GSE261187:** GEO labels the supplementary matrix CPM, and the associated bulk RNA-seq paper explicitly states that the normalized gene-expression values were log2 counts per million. Negative values in the downloaded matrix are therefore consistent with log2 CPM. CellVibe records it as `normalized_expression` with the `log2 counts per million (log2 CPM)` method. Six U251 sample-title columns are explicitly mapped to their GSM accessions.
- **GSE290025:** the file uses columns `M_Ctl_1` to `M_Ctl_4`, has a blank first feature-column header, fractional values and missing cells. The associated paper describes basal U-251 miRNA sequencing; it says raw mature-miRNA counts were imported into edgeR and upper-quartile normalized, but the public record does not establish whether the deposited file is pre- or post-normalization. CellVibe retains `unverified_expression` and skips/reports blank cells without treating them as zero.

GSE261187 has one DAC 2-day sample, three DAC 4-day samples and two DMSO 4-day samples; the 2-day DAC sample has no matched 2-day DMSO sample. GSE290025 has four visible DMSO baseline samples only. The radiation-response experiments in its associated paper were conducted separately using qRT-PCR and AGO2-RIP; no irradiated sequencing group appears in the visible GEO sample list. Neither dataset is used to claim a treatment effect.

### Commands

For GSE261187:

~~~bash
cellvibe-rnaseq-inspect path/to/GSE261187_CPM.txt.gz \
  --data-kind normalized_expression \
  --normalization-method "log2 counts per million (log2 CPM)" \
  --metadata examples/geo/GSE261187_U251_sample_metadata.tsv \
  --series-accession GSE261187 \
  --organism "Homo sapiens" \
  --output reports/GSE261187_qc.json
~~~

For GSE290025:

~~~bash
cellvibe-rnaseq-inspect path/to/GSE290025_miRseq_raw_read_counts.tsv.gz \
  --data-kind unverified_expression \
  --metadata examples/geo/GSE290025_U251_DMSO_sample_metadata.tsv \
  --series-accession GSE290025 \
  --organism "Homo sapiens" \
  --blank-value-policy skip \
  --output reports/GSE290025_qc.json
~~~

The public-data workflow downloads both matrices, checks their sample mappings and group counts, writes checksums and QC reports, and generates exploratory sample-level PCA/correlation and missingness-aware miRNA summaries. These outputs are descriptive only; no differential expression or p-values are calculated.

[Run the public GEO validation workflow](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/workflows/cellvibe-public-geo-validation.yml)

[Read the actual public U251 GEO exploratory results](reports/public-geo-exploratory-summary.md)

See [transcriptomics analysis contract](docs/analysis-contracts.md#4-transcriptomics-contract) and the [public GEO dataset notes](references/public-u251-reference-sources.md).

## CSV format

The following is the **starter's synthetic demonstration schema only**. It has not been verified against the instrument-native U251 recording export.

~~~csv
time_s,signal
0.00,0.12
0.01,0.18
0.02,0.25
~~~

- time_s: elapsed time in seconds.
- signal: numeric recorded value in the acquisition's native units. This starter does not assume or assign a physical unit.

Timestamps must be strictly increasing. The reader requires at least three valid samples. Do not overwrite raw acquisition files with processed outputs. Do not run this importer on pilot recordings until the actual export headers, time units and signal units have been confirmed. See [recording intake and format confirmation](docs/recording-intake.md) and the [metadata template](recording_metadata.template.json).

## Output interpretation

The report contains sample count, elapsed duration, median sample interval, estimated sampling rate, interval coefficient of variation, mean, population standard deviation, minimum, maximum and peak-to-peak range.

These are descriptive file-level statistics. They are not a measure of cellular integrity, viability, stiffness, response magnitude or treatment effect.

## Before analysing pilot recordings

Before applying this starter to any U251 recording, document at least:

- the acquisition device and export settings;
- the meaning and unit of the signal column;
- sampling frequency and any known dropped-sample behaviour;
- the experimental condition identifiers and a blinded sample-key procedure;
- inclusion, exclusion and quality-control criteria chosen before inspecting outcomes;
- the analysis version and exact configuration used for each recording.

Do not upload identifiable, confidential or institution-restricted experimental data to this public repository. Keep raw files under the relevant data-governance rules and publish only data that is explicitly cleared for sharing.

## Public U251 references

I located public U251 research relevant to ultrasound exposure and cell-mechanics imaging. These are literature/data references, **not the five CellVibe pilot recordings**, and they are not interchangeable with numeric sensor traces. See [public U251 reference sources and data-quality cautions](references/public-u251-reference-sources.md).

## Repository structure

~~~text
cellvibe/
├── examples/
│   ├── synthetic_signal.csv
│   └── geo/
│       ├── GSE261187_U251_sample_metadata.tsv
│       └── GSE290025_U251_DMSO_sample_metadata.tsv
├── docs/
│   ├── analysis-contracts.md
│   └── recording-intake.md
├── references/
│   └── public-u251-reference-sources.md
├── src/
│   └── cellvibe/
│       ├── modalities/
│       │   ├── __init__.py
│       │   ├── acoustic.py
│       │   ├── afm.py
│       │   └── microscopy.py
│       ├── __init__.py
│       ├── analysis.py
│       ├── cli.py
│       ├── inspect.py
│       ├── inspect_cli.py
│       └── transcriptomics/
│           ├── __init__.py
│           ├── matrix.py
│           └── cli.py
├── tests/
│   ├── test_analysis.py
│   ├── test_inspect.py
│   ├── test_inspect_excel.py
│   ├── test_inspect_scientific.py
│   ├── test_modalities.py
│   ├── test_microscopy.py
│   └── test_transcriptomics.py
└── pyproject.toml
~~~

See [scientific analysis contracts](docs/analysis-contracts.md) for modality-specific inputs, calibration prerequisites and evidence boundaries.

## Research status

See the [public CellVibe project brief](https://pcj-portfolio.vercel.app/cellvibe.html) for the current question, progress and limitations.

## License

No license has been added yet. All rights remain with the repository owner until a license is selected.


## JPK NanoTracker 2 optical-tweezers reference data

CellVibe now has a separate streaming parser for the JPK NanoTracker 2 TEXT EXPORT format found in the Harvard Dataverse U251 optical-tweezers deposit:

- Dataset: [Optical Tweezers Force Spectroscopy Dataset of A549 and U251 Cells Across Chamber, Viscosity, and Cell-Cycle Conditions](https://doi.org/10.7910/DVN/G7ZSG7), CC0 1.0.
- The U251 folder contains **403** timestamp-named text exports totalling **59.154 GiB**. The repository includes a full manifest of Dataverse file IDs, original file sizes, MD5 checksums and stable download endpoints at `references/harvard_dataverse_u251_optical_tweezers_manifest.tsv`.
- The article describes 15-second single-cell recordings at 100 kHz on a Bruker/JPK NanoTracker 2 using optical tweezers and a quadrant photodetector. It reports the 403 U251 recordings as a control/reference class in classification models that compare A549 cells under changed chamber, cell-cycle and viscosity conditions. They are not 403 separate U251 treatment conditions.
- A representative native export header contains ten columns: three force-signal channels (xSignal1, ySignal1, zSignal1; units N), two trap-output channels (m), two elapsed-time channels (s), displacement, trap distance and piezo position. The data export declares 1,500,000 points over 15 s.
- The Dataverse API exposes no per-file sample-key or context descriptions for the 403 U251 records, despite the dataset-level description mentioning accompanying sample/condition identifiers. The cohort-level U251 control role is established by the paper, but individual biological replicate, batch and per-record experimental context remain unresolved. CellVibe records only the cohort label and never infers individual labels from timestamps or file order.
- The parser preserves original units and values. It does not redo QPD/force calibration, infer cell stiffness, calculate Young's modulus, correct Brownian motion, compute a power spectrum or make biological claims.

Inspect an export:

~~~bash
cellvibe-nanotracker-inspect path/to/force-save.txt \
  --output reports/nanotracker_qc.json
~~~

A five-row public header/data excerpt used in regression tests is included at `examples/public-data/harvard_u251_nanotracker_excerpt.txt`. It is explicitly a partial excerpt, not a complete recording. No complete 59-GiB U251 folder was downloaded or analysed in CellVibe.

See [the Harvard Dataverse inventory report](reports/harvard-dataverse-u251-optical-tweezers.md) and [the scientific analysis contract](docs/analysis-contracts.md#6-optical-tweezers--jpk-nanotracker-contract).


### Real-file validation: Harvard U251 optical-tweezers recordings

CellVibe has now downloaded and checksum-verified three individual public files from the Harvard Dataverse U251 folder without downloading the entire 59.154-GiB set. Two small exports are confirmed short despite 1.5-million-point/15-second headers: one contains 97,485 rows over 0.97484 seconds and another contains 227,661 rows over 2.2766 seconds. A typical 146.96-MB export contains all 1,500,000 rows, spans 14.99999 seconds and measures 99,999.9999975 Hz, with no warnings. Both short exports passed their Dataverse MD5 checks before parsing. Both files use the JPK NanoTracker 2 native export layout. [Read the real U251 NanoTracker validation report](reports/harvard-dataverse-u251-nanotracker-validation.md).


### Single-recording force spectrum

The optional `cellvibe-nanotracker-spectrum` command calculates a Hann-windowed periodogram for the native `xSignal1` channel of one JPK NanoTracker export. It reports the Nyquist limit, frequency resolution, local spectral peaks, and integrated power by broad frequency band. The periodogram includes a Parseval consistency check against the Hann-windowed time-domain power. This is a single-recording descriptive method only; it does not compare the 403-file cohort, reproduce the article's pooled PLS-DA pipeline, or infer a cell response.

~~~bash
cellvibe-nanotracker-spectrum path/to/complete-force-save.txt \\
  --output reports/nanotracker_xforce_spectrum.json
~~~

In one full public U251 recording, the sample rate was approximately 100 kHz, the frequency resolution was 0.0667 Hz, and integrated PSD matched Hann-windowed signal power to a relative difference of 2.73 × 10⁻¹⁴. Its largest local peak was at the first non-zero bin (0.0667 Hz), with the strongest local peak at or above 1 Hz near 1.513 kHz. These values describe one recording only and are not a biological signature.


[Latest full-file plus spectrum validation run](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50602916850) — MD5 verification, row-count assertions, spectrum-peak field and Parseval threshold all passed.

The 403-record U251 cohort's role and the Dataverse metadata gap are documented in [the updated inventory audit](reports/harvard-dataverse-u251-optical-tweezers.md). A size screen found two files under 50 MiB (IDs 13106613 and 13106474); each must be validated by checksum and actual parsed point count before any integrity judgment.

The extended workflow now validates the second sub-50-MiB candidate (Dataverse ID 13106474). It passed MD5 verification and contains 227,661 of 1,500,000 declared samples over 2.2766 seconds. Together, the two size-screened short files show why all raw exports need point-count and duration checks rather than relying on file size.


## Browser Workbench + local Python bridge

The hosted CellVibe Workbench can connect to a small Python service on your own computer. The browser sends the selected file to 127.0.0.1; it is **not** sent to Vercel or stored in a cloud database. The bridge writes a temporary local file, runs the existing CellVibe Python functions, returns a JSON report, and deletes the temporary file.

### Windows setup

First clone the repository and enter the package directory:

~~~powershell
git clone https://github.com/Prakash-codeMaker/Prakash-codeMaker.git
cd Prakash-codeMaker/cellvibe
~~~

Then create the environment and install the scientific extras:

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[scientific,dev]"
cellvibe-serve
~~~

Keep that terminal open while using the Workbench. Then open the hosted Workbench, select Connect local Python, and upload a file.

### macOS / Linux setup

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[scientific,dev]"
cellvibe-serve
~~~

The bridge listens only on 127.0.0.1:8765, allows the official CellVibe Workbench and project-page origins by default, and accepts up to 512 MB per request. It is not exposed as a public network service. To stop it, press Ctrl+C.

### Supported Python-backed routes

- **Generic CSV**: reuses the existing cellvibe.cli.build_report function and the time_s,signal validation contract.
- **JPK NanoTracker 2 TEXT EXPORT**: reuses the streaming read_jpk_nanotracker_text parser, retaining declared columns, native units, header metadata, point-count checks and timing warnings.
- **Optional NanoTracker spectrum**: reuses the existing NumPy/SciPy single-recording X-force periodogram. It requires the established time (seconds) and xSignal1 (newtons) columns. If those requirements are not met, the parser report can still succeed while the spectrum is explicitly reported as not computed.

The bridge does not yet support proprietary binary .jpk-force files, AFM curve fitting, microscopy segmentation, transcriptomics differential expression, cohort inference or a biological-integrity score. The full Python package remains the source of truth; the browser FFT is only a preview.


## Local experiment workspace

The Workbench includes a local experiment registry for blinded sample codes, biological/technical replicate metadata, acquisition records, immutable analysis configuration versions and numbered result reports. Start cellvibe-serve, paste its terminal token into the Workbench, and use the Study record panel. The SQLite database is local; raw files are temporary and are not retained. Read the experiment workspace guide at docs/experiment-workspace.md for storage, blinding, audit-chain and scope limitations.


## CVP reproducibility references

CellVibe now keeps the 2025 five-cell/bead CVP study separate from the 2026 403-file U251 reference cohort. Read [the CVP reproducibility protocol registry](docs/cvp-reproducibility-protocols.md) and inspect the machine-readable [method profiles](references/cvp_method_profiles.json) before reproducing spectra or fitting models. These profiles document source-reported parameters and unresolved choices; they are not a claim of exact VSAS or PLS-DA reproduction.


## Independent 2025 CVP processing engine

An experimental cellvibe-cvp-2025 command is now available for the original five-cell U251 / polystyrene-bead CVP method profile. It streams CSV or JPK NanoTracker TEXT EXPORT input, requires the 20-kHz profile, forms contiguous 5-second windows, applies a Hann window, and computes the paper-defined |FFT|^2 / N power spectrum over 1–5,000 Hz. It also exposes per-segment peak features, ±25-Hz frequency clustering, a 30% segment-prevalence filter and unit-variance feature scaling.

**Important:** the article identifies Coombes-style baseline correction plus van Brakel Z-score peak detection, but the exact VSAS implementation/tuning is not public in the methods. CellVibe's median-baseline/prominence detector is therefore an explicitly labelled independent approximation. This tool does not claim exact reproduction, fit PCA, perform Welch tests, or infer biology. See the 2025 engine implementation notes in docs/cvp-engine-2025.md.

Run a JPK NanoTracker text export:

~~~powershell
cellvibe-cvp-2025 path\to\recording.txt --output reports\cvp_report.json --features-output reports\features.csv --peaks-output reports\peaks.csv
~~~

Run a CSV with explicit elapsed seconds and signal units:

~~~powershell
cellvibe-cvp-2025 path\to\recording.csv --format csv --time-column time_s --signal-column signal --signal-unit N
~~~

The engine rejects data that do not match the 20-kHz profile; in particular, do not pass the 100-kHz 2026 Dataverse cohort to this 2025 workflow. The 2025 supplementary files have not yet been ingested, and the private CellVibe pilot recordings remain unanalyzed.

## 2025 supplementary benchmark audit

The publisher's 2025 supplementary peak table has been downloaded and audited, and the PCA workbook representation has been inspected. See [the audit](docs/2025-supplementary-benchmark-audit.md) for verified segment/frequency counts, checksums, source URLs, and the boundary between processed reference data and unavailable raw force-time traces.


### 2025 RMS supplementary audit

The publisher's Data S3 RMS code and workbooks have now been inspected. The archive includes 5-second Hann-window FFTs, 25-Hz frequency bins, a nominal 25-second time cadence, and a band statistic distinct from standard time-domain RMS. It does not include raw force-time .dat recordings. See [the full supplementary audit](docs/2025-supplementary-benchmark-audit.md), the [RMS method reference](references/2025_rms_method_reference.json), and the [workbook inventory](references/2025_rms_workbook_inventory.csv).


## 2026 public U251 file-level and metadata audit

The 2026 Harvard Dataverse deposit is a separate 100-kHz cohort and must not be mixed with the 2025 five-cell / bead CVP study. The public Dataverse version-1 API lists **894 files across five dataset folders**; the U251 folder contains **403 file entries** (about **63.52 GB**). These are file counts, not counts of independent biological replicates.

A bounded, deterministic time-spaced audit checked ten additional U251 exports, excluding three files inspected earlier:

- All ten matched the exact Dataverse byte-size and MD5 values before parsing.
- All ten parsed to 1,500,000 rows, covered 14.99999 seconds and had approximately 100-kHz timing.
- No declared-versus-actual point-count mismatches or parser warnings were recorded.
- A second independent workflow run reproduced the same ten file IDs and SHA-256 values.

Together with the three previously inspected files, **13 individual exports have been checked**. The earlier three are not all complete: two were shorter than their declared 1,500,000-point / 15-second headers. The ten-file time-spaced sample is an engineering audit, not a randomized probability sample; it cannot estimate the prevalence of incomplete files across all 403 entries.

### File-to-sample metadata remains unresolved

The public Dataverse file-list API exposes no per-file sample-key, biological-replicate, acquisition-session, batch or condition mapping in the inspected fields; per-file description fields are empty. The linked BioStudies record `S-EPMC12915227` lists two PDF supplements and no separate sample-mapping CSV/TSV. Therefore CellVibe does not infer sample identity or experimental condition from timestamps, filenames or file order.

- [Read the ten-file time-spaced checksum and parser audit](reports/harvard-dataverse-u251-time-spaced-sample-audit-2026-12-20.md).
- [Read the Dataverse and BioStudies metadata audit](reports/2026-dataverse-biostudies-metadata-audit-2026-12-21.md).
- [Use the blank 26-field data-owner context template](references/harvard_dataverse_u251_context.template.tsv).

The template is intentionally blank. It must be populated from an authoritative data-owner mapping or source record before any file-level biological grouping or inferential analysis. These file checks establish export integrity and parser behaviour only; they do not validate a biological phenotype, diagnostic performance or an AMI score.


### Full file-inventory coverage in bounded batches

The manual GitHub Actions workflow also supports a non-overlapping enumeration mode. To cover all remaining eligible public U251 manifest entries, run it with:

- `selection_mode = contiguous_batch`
- `sample_size = 20`
- `batch_index = 0, 1, 2, ...` (zero-based)

The current manifest has 400 eligible entries after excluding the three files already examined individually, so 20 batches of 20 cover those 400 entries exactly once; the first three excluded files retain their separate prior reports. Each run records its manifest-row interval and selected Dataverse file IDs. The final batch can be smaller if the manifest changes.

This is a file-level inventory plan, not a biological-replicate count or a probability sample. Run batches deliberately and retain every JSON artifact so the full coverage can be reconciled by Dataverse file ID. The total remaining download volume is substantial (about 59.15 GiB); the workflow processes files one at a time, rejects any file over 512 MiB, and caps a single run at 4 GiB. Raw recordings are not uploaded.

Each batch report includes a SHA-256 fingerprint of the exact manifest snapshot. After downloading the JSON artifacts from all batch runs into one local folder, reconcile them against the same manifest:

~~~bash
python scripts/summarize_dataverse_u251_batch_reports.py \
  --reports reports/batch-*.json \
  --output reports/u251_contiguous_batch_qc_summary.json
~~~

Each Actions artifact is retained for 30 days and uses a unique run/batch filename; preserve the downloaded JSON files. The reconciler rejects mixed manifest snapshots, duplicated batches, unexpected file IDs, missing SHA-256 hashes, and filename/size/MD5 mismatches. Its output distinguishes complete file-inventory coverage from file-level QC success; neither result establishes biological replication or biological validity.

