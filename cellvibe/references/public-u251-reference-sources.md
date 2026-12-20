# Public U251 reference sources (not CellVibe pilot data)

Checked: 2026-12-20.

This note records public research sources that are relevant to U251 cells, ultrasound exposure, or cell-mechanics imaging. They are **external reference material**. They are not the five CellVibe pilot recordings and must not be represented as CellVibe experimental results.

## 1. U251 low-intensity focused ultrasound study — GEO GSE314685

- Article: Li et al., *The Piezo1-ATF3-PPP1r15a Axis Transduces Mechanical Stress into Apoptosis in Glioma Under Low-Intensity Focused Ultrasound*, Cancers, published 2026-04-30.
- DOI: https://doi.org/10.3390/cancers18091445
- GEO series: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314685
- GEO status: public 2025-12-25.
- GEO series lists six U251 RNA-seq samples: three controls (GSM9409358–GSM9409360) and three ultrasound samples (GSM9409361–GSM9409363).
- GEO describes the U251 ultrasound condition as 1 W/cm² for 40 seconds. The study reports sham-exposed controls.
- The article's methods describe a LIFU system from the Institute of Ultrasound, Chongqing Medical University; SPTA intensity 1 W/cm²; transducer diameter 2 cm; focal length 12.5 mm ±15%; 50% duty cycle; ultrasound coupling gel.
- The article reports RNA sequencing after exposure, not a continuous mechanical sensor or acoustic waveform recording. GEO provides gene-count and FPKM matrices, with raw sequencing reads in SRA. These are transcriptomic data and are **not** valid inputs to `cellvibe.cli`.

### Metadata that must not be guessed

The sources above do not establish the parameters of the CellVibe pilot setup. In particular, do not copy this paper's acoustic settings into CellVibe metadata unless the CellVibe experiment actually used that setup. The reference does not supply a confirmed CellVibe instrument model, waveform-export schema, time column, signal column, sample rate, measured pressure trace, or calibration record.

### Source-quality cautions

The GEO records contain fields that should be reconciled against the primary article and raw data before quantitative reuse:

- GEO sample records name an Illumina NovaSeq 6000, while the article's RNA-sequencing methods name an Illumina NovaSeq X Plus.
- A GEO sample-level processing description refers to two biological replicates per condition, while the series page lists three samples in each group.
- A sample-level record says the reference assembly is mm10 despite identifying the organism as *Homo sapiens*.

These may be annotation or submission errors. Do not silently resolve them or base a biological conclusion on the GEO annotation alone. Verify against the raw SRA runs, the article and, where necessary, the submitter.

## 2. U251 cell stiffness and migration microscopy — Synapse syn9639600

- Catalogue entry: https://cancercomplexity.synapse.org/Explore/Datasets/syn9639600/
- Description: widefield fluorescence microscopy of EGFP-actin in U251 cells on collagen-coated polyacrylamide gels reported as 80 kPa.
- Acquisition described by the catalogue: images at 1-second intervals for 3 minutes, exposure time 300 ms.
- Availability at the time this note was checked: the catalogue reports the dataset as not available for download.

This is relevant as a possible microscopy/time-lapse reference, but it is not an ultrasound-exposure dataset. Because the files are currently unavailable, no images or measurements have been ingested or analysed.

## What this means for the CellVibe code

1. Keep the current CSV QC utility scoped to numeric instrument-export time series.
2. Do not treat RNA-seq count/FPKM tables, microscopy image sequences, or supplementary videos as sensor traces.
3. Do not create an instrument-specific parser until the actual instrument export format is known.
4. Keep the five pilot recordings unanalysed until their real file headers, units, acquisition metadata and provenance are available.
5. Use the public studies to inform literature review and a metadata checklist only; do not claim they validate a CellVibe metric or demonstrate a CellVibe effect.

## Next technically valid step

Once a CellVibe recording becomes accessible, add a format-specific adapter only after checking its native headers, units, sampling/timestamp conventions and acquisition metadata. Retain the original file unchanged and record a checksum before processing.
