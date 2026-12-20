# 2025 single-cell vibration supplementary-data audit

**Audit date:** 2026-12-20  
**Paper:** Al-Khaz'Aly et al., “A comprehensive method to analyze single-cell vibrations,” *Biophysical Journal* 124 (2025), DOI: [10.1016/j.bpj.2024.11.003](https://doi.org/10.1016/j.bpj.2024.11.003).  
**Article:** https://pmc.ncbi.nlm.nih.gov/articles/PMC11739874/

## Result

The publisher-hosted supplements are reachable through Elsevier's asset host. The detected-peaks CSV has been downloaded and inspected; the PCA workbook has been parsed from the publisher's spreadsheet representation; the RMS ZIP archive's entry names have been inspected.

This is a **processed-reference benchmark**, not a raw-signal reproduction. The 2025 paper describes five continuous U251 recordings and five bead controls, sampled at 20 kHz. The supplements below do not expose those original continuous force–time traces in a directly usable form.

## Supplementary assets

| Asset | Publisher URL | What was verified |
|---|---|---|
| Data S1 / PCA model (mmc2.xlsx) | https://ars.els-cdn.com/content/image/1-s2.0-S0006349524007124-mmc2.xlsx | One worksheet represented as a 33-column table: 171 cell-1 segment score rows (PC1–PC13), 9 pre-treatment and 162 post-treatment; a 13-frequency × 13-component loading table is embedded alongside it. |
| Data S2 / detected peaks (mmc3.csv) | https://ars.els-cdn.com/content/image/1-s2.0-S0006349524007124-mmc3.csv | Downloaded file, 19,018 bytes; SHA-256: e431d9da9d3d0640917a165533abdd63de6edde4eef96ec4f810e710a3fe91ce. Contains 13 frequency columns and 171 populated 5-second segment rows across the five cell-1 regions of interest. |
| Data S3 / RMS code and sheets (mmc4.zip) | https://ars.els-cdn.com/content/image/1-s2.0-S0006349524007124-mmc4.zip | Archive stream exposes entries: Bead-RMS.xlsx, Cell 1-RMS.xlsx, Cell 2-RMS.xlsx, Cell 3-RMS.xlsx, Cell 4-RMS.xlsx, 76.R, 8.r, and x.R. The ZIP was not expanded into local workbook/script files in this audit. |

## Detected-peaks CSV structure

The 13 frequency columns (Hz) are:

402.6, 523, 1045.8, 1254.6, 1489, 1764.8, 1909, 1934.8, 2169.4, 2568.94, 3462.8, 3829.6, 4839.8.

The paper identifies the following five frequencies as significant U251-associated vibrations in its analysis: **402.6, 1254.6, 1909.0, 2169.4, and 3462.8 Hz**. It separately discusses 523 and 1045.8 Hz as noise and 1489 Hz as an artifact/track-like feature. The remaining CSV columns must be retained as reported references rather than silently reclassified.

The populated interval counts in the CSV are:

| Cell-1 region | CSV state label | Populated 5-s intervals |
|---|---|---:|
| 1–46 s | Non-treated / pre-treatment | 9 |
| 390–680 s | Treated / post-treatment | 57 |
| 687–967 s | Post-treatment | 55 |
| 974–1169 s | Post-treatment | 38 |
| 1200–1260 s | Post-treatment | 12 |
| **Total** | | **171** |

The final ROI is labelled from 1201 s in the CSV, while the article describes the ROI as 1200–1260 s. The source CSV contains one trailing interval label with no numerical peak values; it is excluded from the 171 populated rows.

There are 2,223 possible segment-frequency cells (171 × 13), of which 1,457 are numeric and the remaining cells are NA (65.54% numeric coverage). Do not impute those missing values as zero.

## What can be compared now

- **Reference frequency coverage:** the five literature-highlighted frequencies are present as explicit columns in the processed peak table.
- **Segment alignment target:** the 171 published cell-1 intervals provide time-window labels for a future raw-trace comparison.
- **PCA target:** the workbook gives 171 segment score vectors over 13 PCs and 13 loading vectors.
- **RMS target discovery:** the RMS archive includes bead and cell RMS workbooks plus R scripts, but the files were not expanded and evaluated in this audit.

## What cannot be claimed yet

- No original 2025 continuous force–time trace was obtained, so the CellVibe 2025 engine has **not** been run on the original paper recordings.
- The published peak table is already processed output; it cannot substitute for raw force data or validate the engine's FFT and peak detector from first principles.
- The exact VSAS peak detector, scaling/centering details, PCA fitting configuration, and all tuning parameters are not fully specified in the paper. CellVibe remains an independent operational approximation, not an exact VSAS reimplementation.
- The 171 time segments are nested within one cell-1 recording, not 171 biological replicates. Do not use them as independent biological n.
- Do not merge this 2025 20-kHz experiment with the separate 2026 100-kHz Dataverse cohort or the private CellVibe pilot recordings.

## Next valid benchmark

Obtain the original cell-1 force–time export (and, ideally, the matching bead trace) from the authors or an openly hosted source. Then run the 20-kHz, 5-second, Hann-window pipeline; align its 171 ROI windows; compare the power values at the 13 reported frequencies and the five highlighted frequencies; and report missingness, frequency-bin mismatch, and per-segment error. Independently extract the RMS workbooks and R code from Data S3 before making an RMS comparison.

## Method context

The paper reports NanoTracker 2 force acquisition at 20 kHz, five-second segmentation, a Hanning window, Fourier transformation, and analysis of waterfall plots and PCA. It reports cell-1 pre/post regions and PCA interpretation in the article and figures. See the linked article and its supplementary assets for the authoritative source.

## Follow-up: RMS code and spreadsheet audit (Data S3)

The publisher-hosted Data S3 ZIP has now been fetched and inspected. It contains seven Excel workbooks (bead; Cell 1–5; combined) and four Python files (`FFT-Segments-RMS.py`, `FFT.py`, `fileRead.py`, `utils.py`). **It contains no raw force-time .dat recordings.** An earlier automated scan of the binary ZIP stream incorrectly suggested that there were three R scripts; inspection of the actual ZIP central directory corrected that false positive.

Verified archive SHA-256: `c9d32945f4fcfcffd095631b027630f2d2de9c069a8d7790342b071075362b29` (843,615 bytes).

The RMS workbooks each contain 200 frequency rows from 0–25 Hz through 4975–5000 Hz. The selected 5-second windows are intended to be sampled at 25-second intervals. The archived main configuration explicitly sets `frequencySeparation = 25`, despite a helper default/docstring of 50 Hz.

The archived implementation is a distinct processing path:
- `numpy.hanning(N)` then `rfft`.
- `PSD = abs(FFT)**2` with DC removed and Nyquist excluded for even N. This RMS path does not divide by N.
- Per-band statistic: `sqrt(mean(PSD_slice**2))`. Because PSD is already squared Fourier magnitude, this is RMS across PSD ordinates, not standard time-domain signal RMS.
- The slice `psd[indexes[0]:indexes[-1]]` omits the final index in each frequency bin because the stop index is exclusive.
- The time loop chooses the nearest available 5-second FFT segment for each 25-second target. Repeated interval labels occur in exported Cell 2, 3, 4, and 5 sheets; these repeated columns must not be treated as independent observations.

Workbook dimensions and repeated-time-label audit:
| Workbook | Worksheet dimensions | Time-window columns | Repeated columns |
|---|---:|---:|---:|
| Bead-RMS.xlsx | A1:AP202 | 38 | 0 |
| Cell 1-RMS.xlsx | A1:AO202 | 37 | 0 |
| Cell 2-RMS.xlsx | A1:AQ202 | 39 | 19 |
| Cell 3-RMS.xlsx | A1:AN202 | 36 | 14 |
| Cell 4-RMS.xlsx | A1:AT202 | 42 | 1 |
| Cell 5-RMS.xlsx | A1:BX202 | 72 | 11 |
| combined.xlsx | A1:G201 | 6 group columns | n/a |

The CellVibe 2025 CVP engine's paper-defined `|FFT|²/N` spectrum must not be conflated with this archived RMS code path. A proper benchmark needs the original `.dat` traces; the RMS workbook is derived output and cannot validate the FFT from raw input on its own. Full notes and the archive manifest are in `cellvibe_2025_supplementary_reference_pack_v2.zip`.
