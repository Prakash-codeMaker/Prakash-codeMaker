# CellVibe 2025 CVP engine — implementation and validation boundary

**Status:** independent research implementation v0.1. It is not the authors' Vibration Scanner Analysis Suite (VSAS), not an exact replication, and not a validated biological-integrity metric.

## Run it

Install the project scientific and development extras, then:

\`\`\`powershell
cellvibe-cvp-2025 path\to\recording.txt --output reports\cvp_report.json --features-output reports\features.csv --peaks-output reports\peaks.csv
\`\`\`

For a generic CSV with elapsed seconds and a signal column:

\`\`\`powershell
cellvibe-cvp-2025 path\to\recording.csv --format csv --time-column time_s --signal-column signal --signal-unit N --output reports\cvp_report.json
\`\`\`

The default 2025 profile requires 20,000 samples/second and creates contiguous, non-overlapping 5-second segments of 100,000 samples. It rejects a 100-kHz NanoTracker recording rather than silently resampling it. Each incomplete trailing segment is reported and discarded, never padded.

## Implemented paper-defined steps

- 20-kHz sampling profile.
- Five-second segments.
- Hanning/Hann window.
- Power spectrum \(PS = |FFT(windowed\ segment)|^2/N\).
- 1–5,000-Hz analysis band.
- Peak-apex clustering within ±25 Hz.
- Minimum 30% segment prevalence.
- Unit-variance scaling across segment-level frequency features.

## Explicit approximations and unresolved settings

The paper describes a modified Coombes simple peak-finding/baseline correction algorithm together with a van Brakel Z-score detector, and reports AUC peak intensity. The full VSAS implementation and all tuning parameters are not provided in the accessible methods. CellVibe therefore implements a clearly labelled independent approximation: median-filter baseline subtraction, local prominence detection with a robust MAD-derived Z-score, and AUC integration over the estimated peak prominence width.

The following are operational defaults, not parameters claimed to have been copied from VSAS: 50-Hz baseline window, Z threshold 5, 5-Hz minimum peak spacing, and using complete non-overlapping 5-second windows. They are exposed in the CLI/configuration and recorded in every report. Do not compare the peak table to the paper as if it were a bit-for-bit reproduction until the original supplementary peak table and data/code are retrieved and the conventions reconciled.

Missing peak values in the feature matrix are zero-filled solely to preserve segment × frequency shape; the report records this policy. The software does not choose treatment regions of interest or automatically exclude noise/treatment windows. Those are manual, predeclared decisions in the paper.

## What to compare

The 2025 paper reports U251-associated frequencies of 402.6, 1254.6, 1909.0, 2169.4 and 3462.8 Hz. A five-second window at 20 kHz has 0.2-Hz FFT-bin spacing and a 10-kHz Nyquist limit. These frequencies are reference landmarks only; their presence in a synthetic test is not evidence of biological replication.

The paper reports five continuous U251 cell recordings and five bead recordings, not hundreds of independent cells. Five-second segments are nested within each continuous recording. Preserve recording identity for any subsequent statistical analysis; do not treat segment rows as biological replicates.

## Reproducibility boundary

- The supplementary model workbook, detected-peaks CSV, and RMS code/data ZIP are listed by the article. Their contents have not yet been ingested into CellVibe in this implementation pass.
- The continuous raw traces from the 2025 five-cell study have not been located in the public supplementary package.
- The 2026 100-kHz / 15-second / 403-file cohort is a separate method profile and cannot be run through this 20-kHz configuration.
- The five private CellVibe pilot recordings are a third, separate dataset and remain unanalyzed.
- No PCA, Welch test, PLS-DA, group inference, cell-state classification, or acoustic-exposure effect is estimated by this command.

The primary article is [Al-Khaz'Aly et al., Biophysical Journal (2025)](https://doi.org/10.1016/j.bpj.2024.11.003). Its methods specify the window/FFT power formula, frequency band, peak aggregation and prevalence rules; supplementary files are listed in the [PMC record](https://pmc.ncbi.nlm.nih.gov/articles/PMC11739874/).
