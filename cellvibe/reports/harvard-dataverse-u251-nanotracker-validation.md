# Harvard Dataverse U251 NanoTracker sample validation

**Source dataset:** [Optical Tweezers Force Spectroscopy Dataset of A549 and U251 Cells Across Chamber, Viscosity, and Cell-Cycle Conditions](https://doi.org/10.7910/DVN/G7ZSG7)  
**License:** CC0 1.0  
**Instrument:** Bruker/JPK NanoTracker 2, JPK10039  
**Parser:** `cellvibe-nanotracker-inspect`  
**Validation workflow:** https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50589668653

This report records two complete file downloads from the public U251 folder. Both Dataverse MD5 checksums were verified before parsing. The complete folder contains 403 timestamp-named files totalling 59.154 GiB; the full folder has not been downloaded.

## 1. Small file: structurally short recording

- Dataverse file ID: 13106613
- Filename: `force-save-2025.01.31-18.12.11.610.txt`
- File size: 10,852,892 bytes
- Dataverse MD5: `26373c8598172fb4fe14e38101b6a78a` — verified
- SHA-256 after download: `4bb6e6e657b070a8e4ecefd96382df8edc4b0bc0aa2ecb2fbb787fca4cebf2a4`
- Declared header duration/points: 15.0 s / 1,500,000
- Parsed rows: **97,485**
- Observed time span: **0.97484 s**
- Derived sampling rate: **99,999.99999994 Hz**
- Warnings: row count and elapsed time disagree with the header.

This source file contains only 6.50% of its declared rows. CellVibe preserves the file and records the mismatch; it does not pad or interpolate missing samples.

## 2. Typical-size file: complete declared segment

- Dataverse file ID: 13106148
- Filename: `force-save-2025.01.14-15.59.51.052.txt`
- File size: 146,961,274 bytes
- Dataverse MD5: `a4902baff45996f9312433f38fc455ab` — verified
- SHA-256 after download: `e0f84819d2504573c2fbf9ffb04c21eeff51d7c4b0fbe45bafbbc9354be00645`
- Declared header duration/points: 15.0 s / 1,500,000
- Parsed rows: **1,500,000**
- Observed time span: **14.99999 s**
- Derived sampling rate: **99,999.99999754 Hz**
- Sample-interval CV: **5.64 × 10⁻¹¹**
- Warnings: none.

### Native force-channel summaries

The export labels xSignal1, ySignal1 and zSignal1 as force channels in newtons. These are direct descriptive statistics on the stored values; no recalibration, detrending or cell-mechanics inference is applied.

| Channel | Mean (N) | Population SD (N) | Peak-to-peak (N) |
|---|---:|---:|---:|
| xSignal1 | 2.5344 × 10⁻¹⁰ | 1.6450 × 10⁻¹² | 9.2097 × 10⁻¹² |
| ySignal1 | 7.6776 × 10⁻¹¹ | 1.3573 × 10⁻¹² | 6.0997 × 10⁻¹² |
| zSignal1 | 5.0011 × 10⁻¹⁰ | 2.0837 × 10⁻¹² | 1.3165 × 10⁻¹¹ |

## 3. What this establishes

- The parser reads the actual JPK NanoTracker export schema and its native unit declarations.
- The elapsed-time column independently confirms a 100 kHz sampling rate in both files.
- A real source file with a severe declared-versus-observed row mismatch is flagged.
- A typical-size real source file matches the declared 1.5-million-point, 15-second segment.
- Source file MD5 hashes are verified against Dataverse and SHA-256 hashes are recorded by CellVibe.

## 4. What it does not establish

- It does not validate all 403 U251 files or quantify the prevalence of short/truncated recordings.
- It does not map timestamp-named files to individual biological replicate, chamber or other metadata beyond the published cohort description.
- It does not reproduce the article's full frequency-spectrum or PLS-DA pipeline.
- It does not calibrate or reinterpret the force signal, infer stiffness, or demonstrate a CellVibe biological effect.
- It does not analyse the five CellVibe pilot recordings.

The associated publication uses the 403 U251 recordings as the control/reference class against which A549 recordings are compared under altered chamber, cell-cycle and viscosity conditions. The U251 folder should therefore not be split into inferred treatment groups from filenames alone.
