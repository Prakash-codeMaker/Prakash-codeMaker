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

## 3. U251 live-cell AFM biomechanics — Durand et al. (2021)

- Article: Durand et al., *The detrimental invasiveness of glioma cells controlled by gadolinium chelate-coated gold nanoparticles*, **Nanoscale**, first published 2021-04-13.
- DOI: https://doi.org/10.1039/D0NR08936B
- Open article: https://pubs.rsc.org/en/content/articlelanding/2021/nr/d0nr08936b
- Public supplementary information: https://www.rsc.org/suppdata/d0/nr/d0nr08936b/d0nr08936b1.pdf
- This study measured live U251 cell mechanical properties using a Bruker BioScope Catalyst AFM mounted on an inverted microscope, operated in PeakForce QNM mode. The methods describe force curves extracted from PFQNM images using NanoScope software. The reported acquisition setup includes a PFQNM-LC-A-CAL probe, nominal spring constant 0.1 N/m, nominal resonance frequency about 45 kHz, and PeakForce frequency 0.25 kHz.
- Young's modulus was estimated using the Sneddon model, with cell-height and indentation-depth criteria intended to limit substrate influence.
- The supplementary PDF available from the article does **not** provide the raw AFM force curves. It contains other supporting material (for example flow-cytometry results and microscopy figures). I did not find a public raw U251 AFM export linked from the article page.

This is the closest public U251 live-cell mechanical-measurement methods reference found in this search. Its treatment was gold nanoparticles, not acoustic exposure; its reported methods therefore cannot be copied as CellVibe acquisition settings.

## 4. U251 tumour stiffness measured with haptic forceps — Ezaki et al. (2024)

- Article: Ezaki et al., *Development of microsurgical forceps equipped with haptic technology for in situ differentiation of brain tumors during microsurgery*, **Scientific Reports** 14, 21430, published 2024-09-13.
- DOI: https://doi.org/10.1038/s41598-024-72326-x
- Article: https://www.nature.com/articles/s41598-024-72326-x
- The study reports measurements of U251-FmC tumour tissue in a mouse model, not isolated cultured U251 cells. It reports median tumour stiffness of 215.71 N/m for the U251-FmC group (n=5 tumours).
- Data availability statement: datasets used and/or analysed are available from the corresponding author on reasonable request. The article does not provide a direct downloadable raw-data archive.

This is contextual evidence about tumour-tissue mechanics, not a direct calibration target or comparison group for CellVibe cell recordings.

## 5. Public AFM force-curve files from other live-cell types — format reference only

- Dataset: [Force curves raw data, Figshare](https://figshare.com/articles/dataset/Force_curves_raw_data/10732415), DOI https://doi.org/10.6084/m9.figshare.10732415.v1.
- The catalogue describes live-cell measurements on microglia and fibroblasts, plus PAA beads, made with a JPK CellHesion200 AFM. Raw force curves are described as available in native JPK format and text format; the dataset is CC BY 4.0.
- This dataset is **not U251 data** and is not connected to acoustic exposure. It may be useful for future testing of a generic force-curve parser only after the actual file contents and column definitions are inspected.

## Search conclusion

As of 2026-12-20, I found public U251 ultrasound-associated transcriptomics, published U251 AFM methods and results, and a U251 microscopy catalogue entry. I did **not** find a publicly downloadable U251 acoustic waveform, hydrophone trace, raw live-cell AFM force-curve export, or the five CellVibe pilot recordings. The only U251 tumour-tissue stiffness paper found in this search offers underlying data by reasonable request rather than direct download.

Do not substitute unrelated AFM, clinical ultrasound, RNA-seq, or simulated waveforms for the CellVibe pilot recordings. They can support method development only when the modality and scope are clearly labelled.
