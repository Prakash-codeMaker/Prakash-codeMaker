# CellVibe Workbench

A privacy-first, static browser workspace for descriptive time-series signal QC.

## What it does

- Reads CSV files locally in the browser; no file upload endpoint exists.
- Requires `time_s` and `signal` columns, finite numeric values, strictly increasing timestamps, and at least 3 valid samples.
- Calculates the same core descriptive QC fields as `cellvibe.analysis.summarise_samples`: sample count, duration, median interval, estimated sampling rate, interval CV, mean, population standard deviation, minimum, maximum, and peak-to-peak.
- Computes a bounded exploratory browser FFT preview (up to the first 131,072 samples) using a periodic Hann window, mean removal, a one-sided PSD, integrated band powers, and a Parseval consistency check.
- Downloads a JSON provenance/QC report and a spectrum-preview CSV.

## Run locally

Open `index.html` in a modern browser or serve this directory over HTTPS/localhost. Web Crypto is used for SHA-256 when available.

## CSV format

```csv
time_s,signal
0.000,0.10
0.001,0.12
0.002,0.08
```

## Important limitations

- The workbench does not filter, normalize, calibrate, classify, or biologically interpret signals.
- The source classification and signal unit in the report are user declarations, not inferred metadata.
- The spectrum is a browser preview over at most the first 131,072 samples. It is not a replacement for the SciPy/NanoTracker Python implementation and can differ in frequency resolution from a full-recording periodogram.
- The application does not establish a cellular phenotype, mechanical-integrity metric, treatment response, or biological effect.
- This static app does not transmit the selected file. Browser memory is used only while the page is open.

## Reference implementation

The Python package and its tests are in the sibling `../` CellVibe package tree:

- `src/cellvibe/analysis.py`
- `src/cellvibe/cli.py`
- `src/cellvibe/modalities/nanotracker_spectrum.py`
- `docs/analysis-contracts.md`

Project: https://github.com/Prakash-codeMaker/Prakash-codeMaker/tree/main/cellvibe
