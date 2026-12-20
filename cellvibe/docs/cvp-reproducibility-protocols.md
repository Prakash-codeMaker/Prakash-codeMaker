# CellVibe CVP reproducibility protocol registry

**Status:** reference protocol and audit guide. This is not a completed exact reproduction of either publication and is not a biological validation of CellVibe.

## Why there are two profiles

CellVibe now tracks two independent published CVP experiments. They use different acquisition rates, window lengths, sample counts, analysis paths and experimental designs. They must not be combined into one training set or treated as a continuous cohort.

The machine-readable definitions are in [`references/cvp_method_profiles.json`](../references/cvp_method_profiles.json).

## Profile A — 2025 foundational five-cell study

**Paper:** Al-Khaz’Aly et al., *A comprehensive method to analyze single-cell vibrations*, Biophysical Journal 124 (2025), DOI [10.1016/j.bpj.2024.11.003](https://doi.org/10.1016/j.bpj.2024.11.003).

The paper reports five continuous U251 cell recordings and five 8–10 µm polystyrene-bead recordings, acquired with a Bruker/JPK NanoTracker 2 at 20 kHz. It describes 5-second segments, a Hann window, FFT-derived power spectra, AUC peak parameterization, peak aggregation within ±25 Hz, a 30% segment-prevalence threshold, unit-variance scaling and PCA. It reports U251-associated frequencies of 402.6, 1254.6, 1909.0, 2169.4 and 3462.8 Hz. The public article lists a single-cell model workbook, a detected-peaks CSV and an RMS code/data ZIP as supplementary material. The existence of those derived/supporting files does not by itself establish that the original continuous force-time traces are publicly downloadable. See the [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11739874/) and its supplementary-material listing.

### Sampling arithmetic that must be kept correct

At 20,000 samples/s, a 5-second segment contains 100,000 samples. Its Fourier-bin spacing is:

\[
\Delta f = \frac{1}{T} = \frac{1}{5\;\mathrm{s}} = 0.2\;\mathrm{Hz}
\]

The Nyquist limit is:

\[
f_N = \frac{f_s}{2} = \frac{20,000}{2} = 10,000\;\mathrm{Hz}
\]

The paper also describes focusing interpretation on 1–5,000 Hz. Its use of “10,000 Hz” as a frequency-resolution phrase should not be copied into CellVibe as the FFT-bin spacing; 10 kHz is the Nyquist limit. This distinction matters when comparing reported frequencies or reproducing spectral arrays.

### What remains unresolved for exact reproduction

The accessible methods text does not fully settle the segment stride/overlap convention, every peak-detector threshold, or all implementation details of the in-house Vibration Scanner Analysis Suite. The supplementary workbook, detected-peaks CSV and RMS ZIP are listed in the article, but CellVibe has not yet ingested their contents. Until these are obtained and checked, label any implementation as an independent method approximation, not a VSAS reproduction.

The paper reports Welch tests across 801 cell and 945 bead power-spectrum segments, while the acquisition design describes five cell and five bead recordings. These segments are nested within recordings. A reproduction should preserve recording identity and include cell/bead-level or hierarchical sensitivity checks; segment count must not automatically be treated as biological replicate count.

## Profile B — 2026 larger cohort study

**Paper:** Topham et al., *Single-cell vibration analysis for potential diagnostic applications*, Biophysical Reports 6 (2026), DOI [10.1016/j.bpr.2026.100252](https://doi.org/10.1016/j.bpr.2026.100252). Publication record: [PubMed](https://pubmed.ncbi.nlm.nih.gov/41548874/).

The study describes 15-second NanoTracker 2 recordings at 100 kHz. A complete nominal recording therefore contains 1,500,000 samples, has a 50 kHz Nyquist limit, and has 0.0666667 Hz Fourier-bin spacing. The paper describes 100 Hz peak aggregation and PLS-DA with a stratified 70/30 train/test split, 10-fold cross-validation, unit-variance autoscaling, RMSEP-based component selection and precision-recall-based decision thresholds.

The linked [Harvard Dataverse dataset](https://doi.org/10.7910/DVN/G7ZSG7) contains 403 timestamp-named U251 exports. The paper treats these as a shared U251 reference/control cohort used in comparisons with separate A549 experimental groups. They are not 403 U251 treatment conditions.

### CellVibe's current file-level checks

CellVibe has downloaded and checksum-verified three individual public U251 exports:
- one with 97,485 rows against 1,500,000 declared points (0.97484 seconds);
- one with 227,661 rows against 1,500,000 declared points (2.2766 seconds);
- one with 1,500,000 rows over 14.99999 seconds and no parser warnings.

All three show sample intervals consistent with approximately 100 kHz. The two short files remain flagged. The complete file also passed a single-recording X-force periodogram consistency check. This validates the parser on three real files; it does not validate the full 403-file cohort or reproduce the publication's full PLS-DA models.

The public file listing inspected by CellVibe does not expose a verified per-record mapping to cell identity, biological replicate, acquisition session or detailed condition. Do not infer those fields from timestamp filenames, file order, or the instrument's bead identifier. The remaining 400 files have not been content-validated.

## Required order of work

1. **Provenance first.** Obtain the authors' file-to-sample mapping, cell/replicate identifiers, acquisition sessions and complete condition key under appropriate access controls.
2. **Validate files.** Download with stable Dataverse IDs; verify repository checksums; compare declared and actual row counts, duration, units, monotonicity and sampling intervals.
3. **Reproduce descriptive signal processing.** Keep the 2025 and 2026 parameter profiles separate. Record each analysis configuration and report every unspecified choice.
4. **Reconcile published supplementary outputs.** Compare against the 2025 model workbook/peak CSV/RMS material and 2026 supplementary plots/code only after the underlying files have been retrieved and their data meanings confirmed.
5. **Validate statistical independence.** Use biological-sample/acquisition-session groups for data splitting where metadata permits. Report any limitation where a true group-aware split cannot be reconstructed.
6. **Only then attempt model reproduction.** Do not train PLS-DA or present cross-validation as leakage-resistant while sample identities and grouping remain unresolved.

## CellVibe-specific boundary

The private five CellVibe U251 pilot recordings remain a different dataset. They are not included in either public paper's dataset and have not been analysed. The public optical-tweezers recordings test parser and method-development capabilities only; they do not establish an acoustic-exposure effect, a validated cellular mechanical-integrity metric, or any result from the CellVibe pilot.

## References

- Al-Khaz’Aly et al. (2025): [DOI](https://doi.org/10.1016/j.bpj.2024.11.003) · [PMC full text and supplementary listing](https://pmc.ncbi.nlm.nih.gov/articles/PMC11739874/)
- Topham et al. (2026): [DOI](https://doi.org/10.1016/j.bpr.2026.100252) · [PubMed record](https://pubmed.ncbi.nlm.nih.gov/41548874/)
- Harvard Dataverse: [DVN/G7ZSG7](https://doi.org/10.7910/DVN/G7ZSG7)


## Engine implementation status

CellVibe now includes an initial independent 2025-profile processor and CLI: [engine implementation notes](cvp-engine-2025.md). The command is registered as cellvibe-cvp-2025. It uses the source-specified sampling/window/FFT formula, frequency band, peak aggregation tolerance, prevalence threshold and per-feature scaling. The exact VSAS peak detector is not fully specified in the available methods; the implemented baseline/prominence/MAD detector is an explicit approximation with exposed defaults. It must not be described as the authors' software or as an exact reproduction.

CI test runs on the implementation commit:
- [Full Python test suite](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50628531751)
- [CellVibe QC test workflow](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50628531706)
