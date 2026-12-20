# CellVibe local experiment workspace

**Status:** an early-stage local record system for study setup, blinded sample registration, acquisition metadata and reproducible descriptive-QC runs. It is not a validated electronic lab notebook, LIMS, regulated electronic-record system or biological analysis pipeline.

## Storage and privacy

The workspace is served by the Python process on the researcher's own computer. By default, the SQLite database is:

- Windows: %USERPROFILE%\.cellvibe\workbench.sqlite3
- macOS / Linux: ~/.cellvibe/workbench.sqlite3

Set CELLVIBE_HOME to choose another local directory, or pass --database PATH to cellvibe-serve.

The selected recording is sent from the browser to 127.0.0.1 on that computer, processed by the existing Python package, and written to a temporary local file while the analysis runs. That temporary file is deleted after the response. The SQLite database stores the original filename, size, SHA-256 digest, acquisition metadata, analysis report and run linkage; it does **not** store the raw recording.

The bridge prints a one-process access token to its terminal at startup. Paste it into the Workbench to read or change the experiment registry. The token changes when the bridge restarts. Keep it private. The browser holds the token only in page memory; it is not written to local storage by the Workbench.

The local database is not encrypted by CellVibe. Use a trusted operating-system account, appropriate local disk permissions and an approved backup location. Do not enter patient, staff or other directly identifying information. Do not use institution-restricted data unless its data owner and institutional policies permit this local processing.

## Study setup

1. Create an experiment with a unique study code, title, objective, cell model and protocol version.
2. Register each sample using a blinded sample code. Optionally add a blinded group code, sample role, biological replicate code, technical replicate number, run order, passage and preparation protocol ID.
3. The initial configuration is explicitly marked as a draft placeholder. Before locking the study, create a study-specific configuration with the intended method and predeclared QC/review rules. Create additional configuration versions when the predeclared method changes. Each version records the method statement, review rules, notes, change reason, and whether a NanoTracker spectrum was requested.
4. Record the acquisition details that are explicitly documented: instrument, manufacturer/model, software/version, configured sampling rate, export time unit, signal unit, calibration reference and notes.
5. After writing a study-specific objective and replacing the draft starter configuration with a study-specific analysis method and predeclared QC rules, optionally lock the experiment design. Locking prevents the API from adding more samples or configuration versions. Existing records remain readable and new analysis runs may still be added against a selected configuration version.
6. Select a blinded sample and configuration version, then run Python analysis and choose to save the result to that experiment.

## Blinding and condition key

The workspace records only blinded sample codes and optional blinded group codes. It intentionally has no field for treatment names, control/exposed labels or an unblinding key. Keep the condition key separately under the study's approved access controls. Do not paste the condition key into sample notes, group codes, configuration notes or acquisition metadata. Unblinding should follow a predeclared study procedure after the relevant analysis decisions are fixed.

## Immutable run records and audit trail

Each successful saved analysis creates:

- a recording metadata record linked to experiment, blinded sample and configuration version;
- a numbered analysis run with its JSON report, source file digest and report digest;
- a versioned configuration reference;
- an audit event whose hash includes the preceding event hash.

The browser/API has no edit or delete operation for these run records. The audit chain can detect changed or reordered events when verified, but it is **not a digital signature, trusted timestamp or tamper-proof archive**. A person with direct write access to the local SQLite file could alter it. The tool does not implement electronic signatures, per-user permissions, multi-user collaboration, regulatory compliance controls or an independent unblinding workflow.

## Current analysis contract

The generic CSV route uses the existing time_s,signal validation and descriptive QC implementation. The JPK NanoTracker route uses the streaming JPK TEXT EXPORT parser and preserves the export's declared channel names and units. Optional single-recording X-force spectrum uses the existing SciPy periodogram and requires time in seconds and xSignal1 in newtons.

The recorded QC policy is flag_only_no_automatic_exclusion. Configuration text is recorded to preserve what was planned; the workspace does not yet implement arbitrary user-defined exclusion rules or execute free-text analysis plans. Review parser warnings manually. A run record is not evidence of a biological effect, mechanical-integrity score, treatment response or cohort comparison.

The current interface does not analyse proprietary binary .jpk-force files, perform AFM curve fitting, segment microscopy, run transcriptomics differential-expression tests, or perform cohort-level biological inference. The five CellVibe U251 pilot recordings remain unanalyzed until their real export headers, units and acquisition metadata are confirmed.

## Local start command

Install the package and the scientific extra from the cellvibe directory, then run:

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[scientific,dev]"
cellvibe-serve
~~~

For macOS / Linux, activate the environment with source .venv/bin/activate instead. Keep the terminal open while the browser Workbench is in use. Use Ctrl+C to stop the service.
