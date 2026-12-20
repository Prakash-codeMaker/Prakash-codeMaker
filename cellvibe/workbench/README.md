# CellVibe Workbench

A browser preview plus an optional loopback-only Python bridge for descriptive signal QC and JPK NanoTracker text-export analysis.

## Browser preview

- Reads small CSV files locally in the browser; no cloud upload endpoint exists.
- Requires time_s and signal columns, finite numeric values, strictly increasing timestamps, and at least 3 valid samples.
- Calculates descriptive QC fields corresponding to cellvibe.analysis.summarise_samples.
- Computes a bounded exploratory browser FFT preview (up to the first 131,072 samples) using a periodic Hann window, mean removal, a one-sided PSD, integrated band powers, and a Parseval consistency check.
- Downloads a browser-preview JSON report and spectrum-preview CSV.

## Local Python bridge

The optional Python bridge makes the hosted UI a thin interface to the existing Python package. Start it on the researcher's computer from the cellvibe package root:

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[scientific,dev]"
cellvibe-serve
~~~

Then open https://cellvibe-workbench.vercel.app, choose a file, click Connect local Python, and run the Python analysis. The service binds only to 127.0.0.1:8765, allows the official CellVibe origins, accepts up to 512 MB by default, and deletes its temporary input after processing. It is not a public network API.

Supported routes:

- Generic CSV: reuses cellvibe.cli.build_report and the existing time_s,signal contract.
- JPK NanoTracker 2 TEXT EXPORT: reuses the streaming read_jpk_nanotracker_text parser and preserves declared channel units, metadata, point counts and timing warnings.
- Optional JPK X-force spectrum: reuses the NumPy/SciPy periodogram implementation. This requires time in seconds and xSignal1 in newtons. If the format does not meet those constraints, the QC report can still succeed while the spectrum is marked not computed.

A companion README with Windows/macOS/Linux setup and scope is in the parent cellvibe package.

## Scientific limitations

- No filtering, normalization, instrument calibration or biological interpretation is performed.
- A source classification and signal unit are declarations, not inferred metadata.
- The browser FFT is a preview and is not a replacement for the Python/SciPy periodogram.
- NanoTracker spectral analysis is single-recording only; it does not reproduce cohort-level PLS-DA or establish a biological effect.
- Proprietary binary .jpk-force files, AFM curve fitting, microscopy segmentation, differential expression, cohort inference and a biological-integrity score are not supported by this workbench.

## CSV schema

~~~csv
time_s,signal
0.000,0.10
0.001,0.12
0.002,0.08
~~~

## Reference implementation

- src/cellvibe/analysis.py
- src/cellvibe/cli.py
- src/cellvibe/modalities/jpk_nanotracker.py
- src/cellvibe/modalities/nanotracker_spectrum.py
- src/cellvibe/workbench_server.py
- docs/analysis-contracts.md

Project: https://github.com/Prakash-codeMaker/Prakash-codeMaker/tree/main/cellvibe


## Experiment workspace

The hosted interface can keep study and analysis-run metadata in the local SQLite bridge. Use the Study record panel to create an experiment, register blinded samples, version the analysis plan, record acquisition details and optionally lock the design. Save a Python result against a selected sample/configuration to create a numbered immutable run record. The database does not retain raw files or the actual condition key. See ../docs/experiment-workspace.md.
