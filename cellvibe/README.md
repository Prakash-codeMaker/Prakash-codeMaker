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

These paths have different units, calibration requirements and endpoints. A shared file inspector does not make their data interchangeable. See [scientific analysis contracts](docs/analysis-contracts.md) before adapting an instrument-specific parser.

## Transcriptomics matrix inspection

A separate, conservative RNA-seq ingestion path validates gene/feature-by-sample TSV matrices and sample metadata. It supports plain TSV, gzip-compressed TSV and the data-table section of GEO Series Matrix files.

The matrix scale must be declared explicitly:

- `raw_counts`: integer-valued counts only.
- `estimated_counts`: non-negative fractional or integer estimated counts.
- `normalized_expression`: processed values such as CPM/TPM/FPKM; the normalization method must be recorded from the source.

Example using the U251 sample manifest included for GEO GSE261187:

~~~bash
cellvibe-rnaseq-inspect path/to/GSE261187_CPM.txt.gz \
  --data-kind normalized_expression \
  --metadata examples/geo/GSE261187_U251_sample_metadata.tsv \
  --series-accession GSE261187 \
  --organism "Homo sapiens" \
  --output reports/GSE261187_U251_matrix_qc.json
~~~

The manifest lists six U251 samples from GSE261187. The GEO file is explicitly described as CPM, not raw integer counts. Its listed U251 groups are DAC at 2 days (one sample), DAC at 4 days (three samples) and DMSO at 4 days (two samples). The 2-day group has no matched DMSO sample in the listed U251 records; do not infer a treatment contrast from it. The 4-day groups are small. The tool checks matrix structure and metadata alignment only; it does not perform differential expression or infer treatment effects.

For GSE290025, GEO's overall-design text says four samples per group, but the currently displayed sample list shows four DMSO-treated U251 samples and no listed comparator group. Resolve this discrepancy with the submitter or fuller study records before attempting a group comparison.

A DMSO-only manifest is also included for [GSE290025](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE290025):
```bash
cellvibe-rnaseq-inspect path/to/GSE290025_miRseq_raw_read_counts.tsv.gz \
  --data-kind raw_counts \
  --metadata examples/geo/GSE290025_U251_DMSO_sample_metadata.tsv \
  --series-accession GSE290025 \
  --organism "Homo sapiens" \
  --output reports/GSE290025_miRNA_qc.json
```
The four visible samples are all DMSO-treated. This example supports raw-count matrix QC only; it does not provide a listed treatment/control contrast. Confirm the downloaded TSV's sample column headers match the GSM IDs in the manifest before running.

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
