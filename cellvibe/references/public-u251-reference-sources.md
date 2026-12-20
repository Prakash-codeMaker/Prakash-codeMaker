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

## 6. Direct U251 AFM force-mapping study — Teer et al. (2026)

- Article: Teer et al., *Mesenchymal transitions reduce lamin A expression and nuclear stiffness to enhance confined migration in glioblastoma*, Scientific Reports 16, 25233.
- Published: 2026-06-03; version of record: 2026-08-13.
- DOI: https://doi.org/10.1038/s41598-026-56141-0
- Open article: https://www.nature.com/articles/s41598-026-56141-0
- Cell lines: U251 and U87.
- Treatment: TGF-β1-induced mesenchymal transition; this is not an acoustic-exposure experiment.
- Instrument: Bruker NanoWizard 4XP Bio-AFM; MLCT-BIO cantilevers calibrated in air and liquid.
- Acquisition: 2 µm × 2 µm regions, 12 × 12 force-map grid, 1.0 µm indentation depth, 1 Hz ramp rate; at least three maps per region and at least five cells per group.
- Processing: Bruker JPK Data Processing SPM; Hertz/Sneddon fit with triangular-pyramid tip geometry (35° angle) and Poisson ratio 0.5. The authors describe removing curves with irregular sinusoidal outputs indicating failed contact maintenance and identifying outliers with the ROUT method.
- Reported U251 results: untreated cytoskeletal stiffness about 1,700 Pa and nuclear stiffness about 1,278–1,300 Pa; after TGF-β1, cytoskeletal stiffness about 1,300 Pa and nuclear stiffness about 682.6 Pa. These are published study-level results, not CellVibe data.
- Data availability: the authors state that supporting data are within the article and/or supplementary materials. The article does not point to a separate repository of instrument-native raw AFM force-curve files. Do not treat digitized plot values as raw force curves.

This is the strongest direct U251 AFM methods reference found in this search. It can inform a future AFM-specific metadata template and manual QC checklist only if CellVibe's actual measurement modality is AFM. It cannot establish CellVibe acoustic settings or validate a CellVibe metric.

## 7. Public glioblastoma mechanical-property workbook dataset — Jagiellonian University Dataverse (2026)

- Dataset: Bienia et al., *3D microenvironment drives glioma matrisome remodeling and invasive phenotypes - replication data*.
- DOI: https://doi.org/10.57903/UJ/3LOV6Q
- Dataset landing page: https://uj.rodbuk.pl/dataset.xhtml?persistentId=doi:10.57903/UJ/3LOV6Q
- Published: 2026-08-31; CC0 1.0 listed on the dataset landing page.
- Cell lines: LN229 and U87, not U251.
- Dataset inventory includes:
  - `AFM - 2D - Young's modulus.xlsx`: numerical Young's modulus measurements in kPa for LN229 and U87.
  - `LN229 Spheroid Compression - Displacement and Force.xlsx`: spheroid displacement (µm) and force (µN).
  - `LN229 Spheroid Compression - Time and Displacement.xlsx`: compression time (s) and displacement (µm).
  - Additional morphology, migration, PCR, proteomic and spheroid-mechanics files.
- The catalogue lists these files as public. Individual Dataverse file pages provide API access URLs (for example file IDs 41787, 41806 and 41803), but the binary download could not be independently verified in this environment.

This is useful as a *different-cell-line* reference for workbook layouts and mechanical measurement concepts. The Young's-modulus workbook is derived measurement output rather than instrument-native AFM force curves; the spheroid compression workbooks are a distinct assay. Do not merge these values with U251 or CellVibe measurements.

## 8. Public AFM force-curve data for software-format reference (not U251)

### 8a. JPK CellHesion200 live-cell force curves — FranzeLab Figshare

- Dataset: [Force curves raw data](https://figshare.com/articles/dataset/Force_curves_raw_data/10732415), DOI https://doi.org/10.6084/m9.figshare.10732415.v1.
- License: CC BY 4.0.
- Description: force curves from live microglia, fibroblasts and PAA beads on elastic substrates; acquired using a JPK CellHesion200 AFM.
- Formats: native JPK files and text files.
- This is a useful example for planning a JPK text-file adapter. It is not U251 and is not an acoustic-exposure experiment.

### 8b. AFM raw text format and processing examples — INSIGNEO

- Raw-data processing repository: https://github.com/INSIGNEO/AFM_glycocalyx
- Young's-modulus fitting repository: https://github.com/INSIGNEO/AFM_Youngs_modulus_fit
- The documented JPK NanoWizard 3 text export described by the first repository has four columns: cantilever height [m], cantilever vertical deflection [N], series time [s], and segment time [s]; comment lines begin with `#`.
- This is a published example format, not confirmation of the CellVibe instrument or export schema. The model, calibration and unit conversions must be checked against the actual instrument and manual before implementing any parser or modulus calculation.

### 8c. AFM force-indentation data in HDF5 — zebrafish spinal cord

- Dataset: [Atomic force microscopy indentation data of zebrafish spinal cord sections](https://zenodo.org/records/1551200), DOI https://doi.org/10.6084/m9.figshare.7297202.v1.
- Description: 1,132 raw AFM force-indentation curves in HDF5, with preprocessed curves and fits, intended partly for AFM data-quality assessment.
- This is tissue data from zebrafish, not glioma cells. It may serve as a separate HDF5 software test resource; it is not a biological comparator for U251.

### 8d. AFM force curves in plain text for cancer-cell nuclei — MCF7

- Dataset: [Viscoelastic differences between isolated and live MCF7 cancer cell nuclei resolved with AFM microrheology](https://zenodo.org/records/15050478), published 2025-03-19.
- Description lists AFM force curves in `.txt`, confocal image files and MATLAB code.
- This is breast-cancer nuclear data, not glioma or U251. It is a possible plain-text parser test source only.

## 9. Public acoustic-measurement references (not cell-pilot data)

### 9a. Repeatability and reproducibility of hydrophone measurements

- Dataset: [Repeatability and reproducibility of hydrophone measurements of medical ultrasound fields](https://rdr.ucl.ac.uk/articles/dataset/Repeatability_and_reproducibility_of_hydrophone_measurements_of_medical_ultrasound_fields/14217044), DOI https://doi.org/10.5522/04/14217044.v1.
- Repository record: UCL Research Data Repository / Figshare; CC BY 4.0.
- Describes independent measurements made with two probe hydrophones (0.2 mm and 40 μm) and two membrane hydrophones (0.4 mm and 0.2 mm differential), comparing repeatability across ultrasound fields and driving conditions.
- A reported repeatability setup uses a Sonic Concepts H151 single-element focusing bowl transducer at 1.1 MHz, with five independent measurements under a 4-cycle burst and quasi-steady-state conditions.
- This is useful for understanding acoustic measurement repeatability and hydrophone choice. It is not U251 data or a CellVibe calibration.

### 9b. Hydrophone mapping through skull phantoms

- Dataset: [Sensitivity of simulated transcranial ultrasound fields to acoustic medium property maps](https://rdr.ucl.ac.uk/articles/dataset/Sensitivity_of_simulated_transcranial_ultrasound_fields_to_acoustic_medium_property_maps/14200220), DOI https://doi.org/10.5522/04/14200220.v2.
- Repository record: UCL Research Data Repository / Figshare; CC BY 4.0.
- Uses a 1 MHz single-element spherically focused PA332 transducer and a 0.2 mm PVDF needle hydrophone; source measurements include short 3-cycle bursts and planar scans before and after skull phantoms.
- The record describes five hydrophone scan datasets plus supplementary HDF5 medium maps (sound speed, attenuation and density) and an STL skull-phantom geometry.
- This is a useful acoustic-field metrology and file-format reference, but it is not cell-culture exposure data and must not establish CellVibe conditions.

### 9c. Holographic P4-1 medical-transducer characterization dataset

- Dataset: [Characterization data P4-1 transducer](https://doi.org/10.5281/zenodo.17095585), DOI https://doi.org/10.5281/zenodo.17095585, published 2025-09.
- Open-source methods repository: https://github.com/PROTEUS-SIM/transducer-characterization
- The dataset lists MATLAB files: `ScanData.mat` for hydrophone scans (including scan grid, propagation medium and oscilloscope voltage in mV); `TransmitData.mat` for transducer properties and electronic transmit waveform; and `ReceiveData.mat` for receive voltage data. It also includes PROTEUS-I validation data.
- The code repository describes hydrophone scan arrays with dimensions Nx × Ny × Nsamples, where the final axis is time-domain hydrophone voltage.
- This is a medical-imaging transducer characterization dataset, not cell-exposure data. It may inform acoustic measurement file schemas and metadata design, but cannot supply CellVibe pressure values or pilot recordings.

### 9d. Rapid spatial mapping of focused ultrasound fields

- Dataset: [Rapid Spatial Mapping of Focused Ultrasound Fields Using a Planar Fabry–Pérot Sensor](https://doi.org/10.5522/04/14217200.v1), DOI https://doi.org/10.5522/04/14217200.v1.
- The catalogue describes focal-plane and axial planar scans across multiple drive levels, repeated acquisitions, and a hydrophone scan used to define a source boundary condition.
- This is a useful field-mapping reference, not U251 cell data. Do not use its drive-level measurements as CellVibe exposure parameters.

### 9e. Clinical focused-ultrasound sonication parameters

- Dataset: [Sonication-level parameters from focused ultrasound treatments in human patients](https://datadryad.org/dataset/doi:10.5061/dryad.qjq2bvqs7), DOI https://doi.org/10.5061/dryad.qjq2bvqs7.
- The dataset describes per-sonication parameters including delivered/measured acoustic energy, maximum average temperature, target coordinates and sonication mode.
- This is clinical treatment metadata, not cell-culture exposure or an acoustic waveform. It may inform general provenance fields but must not be used as CellVibe experiment settings.

## Updated search conclusion

As of 2026-12-20:

- Direct U251 AFM stiffness measurements and detailed acquisition methodology are published in the 2026 Teer et al. paper, but a separate download of raw AFM curves was not identified.
- Public U251 ultrasound-associated transcriptomics are available through GEO GSE314685; they are not acoustic waveform data.
- A public catalogue lists numerical AFM and spheroid-compression workbooks for LN229/U87; these are other glioma lines and distinct measurement types.
- Public non-U251 AFM datasets provide JPK text/native, plain text and HDF5 examples useful for software testing only.
- A public hydrophone mapping dataset and a clinical sonication-parameter dataset provide acoustic-metrology context, not CellVibe cell-culture data.
- No public source found in this search contained the five CellVibe pilot recordings or a verified export from the actual CellVibe acquisition system.

Do not pool these datasets, claim cross-study validation, infer CellVibe-specific metadata from them, or use published group means as a substitute for raw pilot measurements.

## 10. Public cell-deformability time-series and microfluidic datasets (not U251)

### 10a. Armistead et al. (2019), inertial/shear microfluidic cell behaviour

- Dataset DOI: https://doi.org/10.5518/397
- Repository: https://archive.researchdata.leeds.ac.uk/487/
- Related paper: Armistead et al., *Cells Under Stress: An Inertial-Shear Microfluidic Determination of Cell Behavior*, Biophysical Journal 116(6), 1127–1135 (2019), DOI https://doi.org/10.1016/j.bpj.2019.01.034.
- CC BY 4.0; the repository explicitly exposes CSV files for Figure 2–6 and Supporting Figures 1–13.
- Experimental models: leukemia HL60 cells and colorectal cancer SW480 cells, including SW480 treated with latrunculin A; no U251.
- The paper describes deformation traces as a function of time and discusses maximal strain, elastic modulus and relaxation times. It compares shear-dominant and inertial-dominant microfluidic flow regimes.
- Repository README says each CSV contains raw data for one figure; analysis/fitting functions and extracted parameters are described in the paper or supplement. The CSVs are figure-level raw values, not necessarily original camera-level trajectories or instrument-native signals.

This is a practical open CSV resource for testing column inspection, missing-value checks and generic time/deformation analysis after each CSV's own headers and definitions are read. Do not map its columns to CellVibe time_s/signal or treat the cell lines as U251.

### 10b. Armistead et al. (2020), colorectal-cancer microfluidic mechanophenotyping

- Dataset DOI: https://doi.org/10.5518/702
- Repository: https://archive.researchdata.leeds.ac.uk/645/
- CC BY 4.0.
- Models: SW480, HT29 and SW620 colorectal cancer cell lines plus HL60 comparator cells; no U251.
- Public CSV files include Figure 2–5 and Supporting Figures 1–4, 6 and 7. The paper uses shear- and inertia-dominant microfluidic regimes and discusses cell deformation and relaxation dynamics.
- This is a second open dataset family for cell-deformability software testing, not an acoustic exposure or glioma dataset.

## 11. Glioblastoma membrane-vesicle AFM and spectroscopy dataset (not intact U251 cells)

- Dataset: Pogoda et al., *Spectroscopic datasets for the panel of glioblastoma cells and their plasma membrane vesicles*, RODBUK / Polish Academy of Sciences, DOI https://doi.org/10.48733/IFJPAN/BZ75CT.
- Landing page: https://ifj.rodbuk.pl/dataset.xhtml?persistentId=doi:10.48733/IFJPAN/BZ75CT
- Published 2026-09-25; the dataset record lists CC0 1.0.
- Contains FT-IR spectra and AFM force-spectroscopy data of giant plasma-membrane vesicles (GPMVs) isolated from HMC3 microglia and glioblastoma cell lines A172, T98G, LN18 and LN229. No U251.
- The catalogue offers original Excel format, tab-delimited archival format and RData as download options; the dataset package is listed as 702.4 KB (original) and 65.9 KB (archival).
- The data are from isolated membrane vesicles, not intact living cells, and therefore do not provide whole-cell elasticity or cellular integrity measurements. The AFM force-spectroscopy endpoint must not be combined with intact-cell AFM modulus values without a separately justified model.

## 12. U251 ultrasound-exposure literature — parameter precedent, not CellVibe settings

### 12a. Ultrasound with UiO-66-NH2 drug carrier in U251/SHG44 glioma models

- Article: *Accurately Controlled Delivery of Temozolomide by Biocompatible UiO-66-NH2 Through Ultrasound to Enhance the Antitumor Efficacy and Attenuate the Toxicity for Treatment of Malignant Glioma*.
- Open article: https://pmc.ncbi.nlm.nih.gov/articles/PMC8517532/
- The article describes U251 and SHG44 cells receiving a 1-minute ultrasound exposure in a drug-carrier experiment. The reported physical parameters are 1 MHz pulsed ultrasound, 100 Hz pulse-repetition frequency, 1:5 duty ratio and 1.0 MPa peak rarefactional pressure.
- This is a specific drug-delivery/sonosensitizer context and not an isolated test of cellular mechanical integrity. These settings are literature context only. Do not copy them into CellVibe's metadata unless the actual CellVibe setup used those exact conditions and calibration.

### 12b. Sonodynamic therapy study including U251

- Article: *Elevated cellular PpIX potentiates sonodynamic therapy in a mouse glioma stem cell-bearing glioma model by downregulating the Akt/NF-κB/MDR1 pathway*, https://pmc.ncbi.nlm.nih.gov/articles/PMC8302615/.
- Reports U251 imaging of PpIX fluorescence after 5-ALA and describes a 1 MHz, 2 W/cm², 2-minute ultrasound condition for the sonodynamic protocol. The viability experiment described in the search-accessible figure is in mouse glioma stem cells; do not misstate those GSC outcomes as U251-cell effects.
- This is another treatment-context reference, not a CellVibe mechanical-response dataset.

## 13. Endpoint compatibility guide

These public resources show why CellVibe must keep measurement types distinct:

| Measurement type | Example source | What is measured | Suitable software input |
|---|---|---|---|
| Acoustic field / hydrophone trace | P4-1 transducer characterization and UCL hydrophone datasets | Hydrophone voltage versus time and spatial position; transmit/receive metadata | MATLAB/HDF5 structure inspection first; calibrated hydrophone conversion only with sensitivity metadata |
| AFM force curve | JPK/CellHesion200 datasets and U251 AFM papers | Cantilever displacement/deflection versus time or piezo position | Instrument-specific curve parser; calibration and probe geometry required |
| Young's modulus table | LN229/U87 AFM workbook | Derived modulus in kPa | Tabular statistics with cell-line/condition grouping; not raw force data |
| Microfluidic cell deformation | Leeds datasets | Cell strain/deformation and relaxation over time or applied flow condition | Image/trajectory or figure-table parser; definitions and units must be confirmed |
| Membrane-vesicle spectroscopy / AFM | Pogoda et al. | FTIR spectra and mechanics of isolated GPMVs | Spectral/force-spectroscopy-specific parser; not whole-cell stiffness |
| RNA sequencing | GEO GSE314685 | Gene counts / FPKM | Transcriptomics pipeline; never pass to a waveform importer |
| Time-lapse microscopy | U251 Cell Stiffness and Migration catalogue | Image sequences of EGFP-actin | Image-sequence pipeline with pixel-size and frame-time metadata |

A common CSV/Excel inspector can list structure and numeric ranges across several formats, but it does not make these endpoints scientifically equivalent. A signal importer, modulus estimator and biological endpoint need separately defined schemas, calibration and validation.

## 14. Downloadable T98G glioblastoma live-cell microscopy time-lapse (not U251)

- Dataset: [spaCR example data — T98G cells in an electric field](https://huggingface.co/datasets/einarolafsson/spacr-example-timelapse-mammalian).
- License: CC BY 4.0 (as stated on the Hugging Face dataset card).
- Cell line: T98G glioblastoma cells, not U251.
- Modality: phase-contrast time-lapse microscopy.
- Contents: 37 TIFF image frames (`t98g_t000.tif` to `t98g_t036.tif`), per-frame ground-truth instance masks, and published lineage information; the dataset card describes roughly 70 cells per frame, images of 1022 × 1024 pixels and 101 tracked cells.
- Context: cells migrate under a direct-current electric field. This is not an ultrasound exposure study.
- The Hub's generated dataset viewer currently reports a dataset-generation error, but the repository card and file tree still list the source TAR and individual TIFF/mask entries. Verify direct file access and revision before automated download or reproducibility claims.

This is a useful real glioblastoma TIFF/segmentation test fixture candidate for microscopy metadata and image-stack workflow development. It is not U251 and should not be used as a biological comparator for CellVibe pilot cells.

## 15. OME-TIFF development fixtures and image repository

- Official sample files: [OME-TIFF sample data](https://ome-model.readthedocs.io/en/latest/ome-tiff/data.html).
- The Open Microscopy Environment publishes developer-focused OME-TIFF test datasets, including Tubhiswt 2D, 3D and 4D sample bundles; the documentation lists example dimensions of 512 × 512 × 1 × 2 × 1, 512 × 512 × 1 × 2 × 20, and 512 × 512 × 10 × 2 × 43 in XYZCT order.
- The sample data are available under CC BY 4.0 unless a specific sample is marked otherwise.
- [Image Data Resource (IDR)](https://idr.openmicroscopy.org/) is an open image repository with access through OMERO APIs. Its current guidance says it is transitioning toward OME-Zarr; non-Zarr images remain downloadable for local viewing.

These sources can exercise OME metadata handling and dimensionality reporting. They are not glioblastoma-specific nor CellVibe experiments.

## 16. Additional open ultrasound signal datasets (non-cellular)

### 16a. CHORUS multi-receiver ultrasonic waveform corpus (2026)

- Dataset: [CHORUS Ultrasonic 1TX-4RX Localization Corpora](https://zenodo.org/records/22133687), published 2026-08-27.
- Contents: raw four-channel air-coupled pulse-echo waveforms from a 54 kHz transmitter and a 2 × 2 MEMS microphone array, sampled at 1.2 MSPS with signed 8-bit streaming; the record describes about 15,000 frames across 166 poses and includes 3D ground truth.
- This is a non-biological acoustic localisation dataset, not focused-ultrasound cell exposure. It is useful for testing multi-channel waveform container handling and timing metadata only.

### 16b. Ultrasound plane-wave raw channel data (2023)

- Dataset: [Ultrasound Plane Wave Raw Data 75 Angles](https://zenodo.org/records/7986407), published 2023-06-19.
- Contents: 220 breast-mimicking phantom samples plus calibration phantom data, acquired on a Verasonics Vantage T256 R256 system with an L12-5 linear array at 7.8 MHz; 75 steering angles from -16° to +16°; acquisition scripts are provided.
- This is phantom imaging data, not U251 or a hydrophone pressure trace. It is suitable for channel-data and MATLAB-array schema tests if the actual archive is retrieved and its dimensions verified.

### 16c. Open access raw ultrasound signals for breast lesions

- Dataset: [Open access database of raw ultrasonic signals acquired from malignant and benign breast lesions](https://zenodo.org/records/545928), published 2017.
- Public file: `OASBUD.mat`, listed at approximately 296.8 MB.
- This is clinical breast-ultrasound data, not cell-culture exposure or hydrophone calibration. It is a potential MATLAB file-inventory and large-array metadata test case, not a source of CellVibe physical parameters.

### 16d. Focused-ultrasound bubble-drive waveform dataset (restricted)

- Dataset: [Source data for “Shell viscosity estimation of lipid-coated microbubbles”](https://zenodo.org/records/21265764), published 2026-07-08.
- The record describes experimental ultrasound waveforms used to drive lipid-coated microbubbles and corresponding radius-time curves, with 100 ns interframe time for the video-derived series.
- Zenodo currently labels this dataset **Restricted**. It is not openly downloadable without permission, and it is not cell-culture data.

## Search boundary update

The accessible public sources now include a real glioblastoma (T98G) microscopy example, official OME-TIFF developer fixtures, AFM text/native-format examples from non-U251 live cells, and several non-cellular raw ultrasound datasets. These are suitable only for validating parsers, array inventory and metadata handling within their own modalities. The current search still has not located a downloadable native U251 acoustic waveform or the five CellVibe pilot recordings.

## 17. Additional public U251 transcriptomic datasets (biological context only)

These datasets expand the publicly available U251 molecular-response literature. They are RNA-sequencing/miRNA-sequencing data, not acoustic traces, AFM curves or microscopy images.

### 17a. GSE338105 — U251 in vitro, in vivo and post-LITT samples (2026)

- GEO series: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE338105
- Submitted: 2026-07-09; last updated: 2026-07-17.
- GEO lists 10 samples, including U251 in-vitro culture reference, U251 in-vivo controls, primary (pre-LITT) samples and recurrent (post-LITT) samples.
- Supplementary file: `GSE338105_salmon.merged.gene_counts.tsv.gz`, approximately 939.3 KB; raw data are also available through SRA.
- This is relevant to glioblastoma treatment context, but the listed sample mix includes in-vitro and tumour-derived samples. Do not regard those as matched cultured-cell experiments without reviewing the complete sample metadata and study design.

### 17b. GSE290025 — U251 microRNA sequencing

- GEO series: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE290025
- Public on 2025-09-17; miRNA-sequencing of U251 cells, four samples per group as described in the series design.
- Supplementary count table: `GSE290025_miRseq_raw_read_counts.tsv.gz`, approximately 6.3 KB; raw reads are available in SRA.
- This is a compact tabular dataset for testing a distinct transcriptomic table workflow, not a signal-processing or mechanical-property dataset.

### 17c. GSE261187 / GSE261191 — U-251MG decitabine response

- GEO sample examples: GSM8137104 (U251.DAC.2d) and GSM8137105 (U251.DAC.4d.3).
- Both describe U-251MG with 1.0 µM decitabine; the reported timepoints are 2 days and 4 days.
- The sample records describe gene-level counts and a combined CPM matrix on the series record, with raw data in SRA.
- This is a drug-response transcriptomics experiment, not ultrasound or mechanics.

### 17d. GSE200902 — U251 PRMT3 / HIF1A-related study

- GEO sample example: GSM6046157, U251 pGreen control sample; the associated series describes PRMT3 and glioblastoma progression.
- The sample describes RNA-seq and gene-read-count processing; raw data are available through SRA and processed data on the series record.
- This is molecular context only.

### 17e. GSE117543 / GSE117544 — U251 tumour spheres

- GEO sample example: GSM3302836, U251 tumour spheres, biological replicate 3.
- The sample record describes transcriptomic data for U251 glioblastoma tumour spheres and processed normalized counts; raw reads are available in SRA.
- Tumour-sphere state differs from routine adherent cultured U251 cells and must be retained in sample metadata.

### 17f. GSE338105 and public U251 LOXL3-KD samples — data-quality note

- GEO search results for samples GSM8759621 and GSM8759623 describe U251 parental and empty-vector CRISPR-Cas9 biological replicates associated with LOXL3 knockdown experiments, with raw counts in `raw_counts_U251_Samples.txt`.
- The accessible sample snippets show inconsistent assembly metadata in some records; inspect series-level annotations and raw-data metadata before quantitative reuse.

These datasets can inform a separate molecular-context literature review and a transcriptomic data-ingestion path if needed. None validates CellVibe's acoustic measurement, AFM endpoint, microscopy analysis or pilot results.

## 18. Transcriptomics ingestion example and dataset-design cautions

### GSE261187 — U251 bulk RNA-seq, processed CPM

- GEO series: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE261187
- GEO lists a supplementary file `GSE261187_CPM.txt.gz` (~1.9 MB) and states that it is a combined matrix containing CPM. It is a **normalized expression matrix**, not raw integer counts. <https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE261187>
- The U251 sample records visible on GEO are:
  - GSM8137104: U251.DAC.2d (1.0 µM decitabine, 2 days)
  - GSM8137105: U251.DAC.4d.3 (1.0 µM decitabine, 4 days)
  - GSM8137106: U251.DAC.4d.2 (1.0 µM decitabine, 4 days)
  - GSM8137107: U251.DAC.4d.1 (1.0 µM decitabine, 4 days)
  - GSM8137108: U251.DMSO.2 (vehicle, 4 days)
  - GSM8137109: U251.DMSO.1 (vehicle, 4 days)
- The six-sample manifest is included at `examples/geo/GSE261187_U251_sample_metadata.tsv`.
- Group sizes from these visible records: DAC 2d = 1; DAC 4d = 3; DMSO 4d = 2. The visible 2-day U251 record has no matched 2-day DMSO sample. The four-day contrast has small groups. Do not claim that this provides a robust general treatment-response result.
- The raw FASTQ runs are available through SRA, but no raw-read reprocessing has been performed in this project.
- The GEO matrix download itself was not retrieved or parsed in this project session; the new parser has been validated with synthetic fixtures and its sample manifest is based on the GEO sample records. Confirm actual downloaded matrix column headers match GSM accessions before running.

### GSE290025 — U251 miRNA-seq

- GEO series: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE290025
- GEO's overall-design text says "4 samples per group"; however, the currently displayed public sample list lists only four U251+DMSO biological replicates (GSM8804001–GSM8804004). <https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE290025>
- A small supplementary raw read-count TSV is listed, but a treatment/control contrast must not be inferred until the missing group or full sample design is reconciled.

### GSE338105 — U251N xenograft RNA-seq following LITT

- GEO series: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE338105
- The study describes U251N orthotopic xenografts in rats; human graft and rat host reads are separated. The listed 10 samples include one in-vitro culture reference, three in-vivo controls, three primary/pre-LITT tumours and three recurrent/post-LITT tumours. <https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE338105>
- The supplementary file name is `GSE338105_salmon.merged.gene_counts.tsv.gz`. Confirm which organism-specific output it contains and exact sample columns before treating it as a matrix. These xenograft samples are not routine cultured U251MG replicates.



The repository includes `examples/geo/GSE290025_U251_DMSO_sample_metadata.tsv` as a manifest for the four currently visible DMSO samples. It is suitable for raw-count matrix QC if and only if the downloaded supplementary table's column labels match those GSM accessions (or an explicit sample-ID mapping is supplied). It does not create a missing comparator group.


## 19. Actual downloaded GEO supplementary-file observations

The CellVibe public-data integration workflow retrieves the two official NCBI GEO supplementary files on a GitHub Actions runner and validates them against the committed manifests. The first real downloads uncovered source-format details that are not obvious from the GEO landing pages.

### GSE261187_CPM.txt.gz

- Actual header: `Gene`, followed by 20 matrix-title columns; the six U251 columns are `U251.DAC.2d`, `U251.DAC.4d.3`, `U251.DAC.4d.2`, `U251.DAC.4d.1`, `U251.DMSO.2`, `U251.DMSO.1`.
- The six GSM accessions are mapped in `examples/geo/GSE261187_U251_sample_metadata.tsv` using the exact sample titles from the GEO records.
- The first observed gene rows include negative numbers (e.g. `TNMD` values around -2.327). The associated 2024 paper's Bulk RNA Sequencing Methods explicitly states that log₂ counts per million were used as normalized gene-expression values. This explains why the supplementary matrix contains negative values while GEO sample annotations label it CPM. <https://pmc.ncbi.nlm.nih.gov/articles/PMC11275559/>
- CellVibe therefore records this file as `normalized_expression` with the supplied method `log2 counts per million (log2 CPM)`. It does not re-normalize, exponentiate or infer treatment effects.

### GSE290025_miRseq_raw_read_counts.tsv.gz

- Actual header has five fields: an empty first field followed by `M_Ctl_1`, `M_Ctl_2`, `M_Ctl_3`, `M_Ctl_4`.
- The empty first field is treated as a structural feature-ID heading only and flagged. The GSM accessions are mapped to matrix column labels in `examples/geo/GSE290025_U251_DMSO_sample_metadata.tsv`.
- The actual table contains fractional values (for example `hsa-let-7a-5p` has `2990787.333` in `M_Ctl_1`) and blank cells. The associated 2025 paper describes the sequencing as a basal U-251 miRNA profile. Its Methods say raw mature-miRNA counts were imported into edgeR and upper-quartile normalized, but the accessible records do not establish whether the deposited GEO table is pre- or post-normalization or explain the fractional values. <https://pmc.ncbi.nlm.nih.gov/articles/PMC12429687/>
- CellVibe therefore records the downloadable table as `unverified_expression`. For the public integration QC, blank cells are handled using the explicit `skip` policy: they are counted as missing and excluded from observed-value sample sums, not replaced with zero. The four visible GEO samples are DMSO baseline samples; the paper's radiation-response assays (qRT-PCR and AGO2-RIP) are separate from this sequencing matrix.

These two matrix files are now suitable as real-format regression fixtures for the transcriptomics parser, once the QC report artifacts are retained. They are **not** evidence for a treatment effect. GSE261187 has an unbalanced and very small U251 design, and GSE290025's currently displayed sample list remains DMSO-only.


## 20. Paper-level processing methods verified for the two U251 GEO series

### GSE261187 — log2 CPM confirmed by the associated bulk RNA-seq paper

The associated paper is [Epigenetic Induction of Cancer-Testis Antigens and Endogenous Retroviruses at Single-Cell Level Enhances Immune Recognition and Response in Glioma](https://pmc.ncbi.nlm.nih.gov/articles/PMC11275559/) (PMID 38856710). Its bulk RNA-seq Methods section states that gene-level counts were generated with HTSeq-count and that **log2 counts per million** were used as normalized gene-expression values. GEO sample records label the supplementary file as a combined CPM matrix. The actual negative values in `GSE261187_CPM.txt.gz` are consistent with a log2-CPM scale, rather than raw CPM. CellVibe's manifest and real-data workflow now classify it as normalized expression with the stated log2-CPM method.

### GSE290025 — baseline U-251 miRNA sequencing, with normalization-file ambiguity retained

The associated paper is [Radiation Modifies Let-7 miRNA Binding to AGO2 Independent of Changes in Transcription to Influence Tumor Cell Radiosensitivity](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429687/) (PMID 40943404). The Results section says miRNA-seq was performed to determine the **basal** U-251 miRNA profile; the subsequent radiation response was investigated using RT-qPCR and AGO2-RIP assays. The Methods say raw mature-miRNA counts were imported into edgeR and upper-quartile normalized. The GEO supplementary file is named `miRseq_raw_read_counts.tsv.gz`, but the retrieved matrix contains fractional values and blank cells. The accessible public documentation does not establish whether the downloadable table is before or after upper-quartile normalization or explain the fractional values; CellVibe therefore retains `unverified_expression` rather than claiming it is a conventional integer raw-count matrix. The currently visible GEO sample list contains four DMSO U-251 samples only.


## 21. Exploratory summaries from the real public GEO files

The public-data integration now runs `scripts/explore_public_geo.py` after structural QC:

- GSE261187: sample-level log2-CPM summaries, Pearson sample correlations, PCA scores/explained variance and top variable genes. PCA centers each gene across the six selected samples but does not scale genes to unit variance. It is descriptive only because group sizes are 1, 3 and 2 and the two-day DAC sample lacks a matched control.
- GSE290025: per-sample observed/missing/fractional counts, pairwise-complete Spearman correlations and a descriptive ranking of features by median observed matrix value. Missing cells remain missing. Because the numeric scale of the deposited table remains unresolved, these rankings are not presented as normalized miRNA abundance.

The script writes JSON and Markdown summaries into the workflow artifact alongside matrix QC and provenance reports.


## 22. U251 optical-tweezers / vibration-force reference dataset

### Harvard Dataverse: 10.7910/DVN/G7ZSG7

- Dataset: [Optical Tweezers Force Spectroscopy Dataset of A549 and U251 Cells Across Chamber, Viscosity, and Cell-Cycle Conditions](https://doi.org/10.7910/DVN/G7ZSG7). Version 1, published 2025-11-01; dataset-level license CC0 1.0.
- U251 Glioblastoma Recordings folder: **403** JPK text exports, **63,515,973,683 bytes (59.154 GiB)**. The manifest is `references/harvard_dataverse_u251_optical_tweezers_manifest.tsv`; it contains each Dataverse file ID, original label, size and MD5 digest.
- Dataset description says each record is a 15-second single-cell measurement at 100 kHz on a Bruker NanoTracker 2 optical-tweezers system. The 2026 paper's Methods describe 500-mW optical trapping, QPD detection and samples maintained at 37°C. The paper explains that raw photodetector signals are calibrated through a measurement-chain/detector-specific procedure; the X dimension was examined in this study. <https://pmc.ncbi.nlm.nih.gov/articles/PMC12915227/>
- The paper uses 403 U251 cell recordings as the control/reference class when evaluating A549 measurements under alternative chamber geometry, cell-cycle synchronization and medium-viscosity conditions. It does not treat the 403 U251 recordings as 403 different U251 treatment groups.
- A representative JPK export header includes 10 channels: xSignal1/ySignal1/zSignal1 (N), xLaserOutput1/yLaserOutput1 (m), time/seriesTime (s), distance, trapDistance and xPiezoOutput (m). Calibration-slot metadata labels the first three channels force. A 15-second, 1,500,000-point segment implies 100 kHz; the inspected first time increments are 10 microseconds.
- The U251 folder's 403 file labels are timestamp-like names and descriptions are blank. The folder-level file inventory does not expose condition/replicate labels for each file. Preserve the paper's published U251 control-cohort role but do not split individual recordings by inferred condition, replicate or timestamp.
- Two full public U251 files were downloaded and MD5-verified in GitHub Actions. File 13106613 (10.85 MB) contains 97,485 rows despite declaring 1,500,000 points/15 s; its observed span is 0.97484 s and CellVibe flags it as short. File 13106148 (146.96 MB) contains 1,500,000 rows over 14.99999 s at approximately 100 kHz, with no parser warnings. This validates the parser on both a short source export and a typical full-length recording. The other 401 files and the 59.154-GiB folder have not been downloaded or analysed.

### Scientific relevance and limits

This deposit is a close external reference for single-cell force/vibration signals from U251 glioblastoma cells. It is not an AFM indentation dataset and not an acoustic-exposure dataset: the cell is held in an optical trap and its force fluctuations are detected through a QPD. It may help develop time-domain, noise and frequency-analysis methods, but its acquisition physics and calibration chain are distinct from CellVibe's planned acoustic and AFM endpoints.

The parser added for this source is `cellvibe.modalities.jpk_nanotracker`. It streams native exports and records units, column metadata, sample timing, channel statistics and checksums without recalibrating the signal or assigning biological meaning.


## 23. Real-file parser validation for the U251 optical-tweezers deposit

The CellVibe workflow verified two actual Harvard Dataverse files by MD5 before parsing. File 13106613 (`force-save-2025.01.31-18.12.11.610.txt`) is 10,852,892 bytes and contains 97,485 data rows despite a header declaring 1,500,000 points over 15 seconds; its time span is 0.97484 seconds at 100 kHz. CellVibe flags this mismatch. File 13106148 (`force-save-2025.01.14-15.59.51.052.txt`) is 146,961,274 bytes and contains 1,500,000 rows spanning 14.99999 seconds at approximately 100 kHz, with no warnings. Both source MD5 checksums matched Dataverse. Detailed descriptive force-channel summaries are recorded in [the validation report](../reports/harvard-dataverse-u251-nanotracker-validation.md).



### Single-recording spectrum validation

The complete 1,500,000-point U251 reference recording (Dataverse file ID 13106148) was used for a one-trace Hann-windowed periodogram of the native xSignal1 channel. At approximately 100 kHz, the spectrum has 0.0666667-Hz bin spacing and a 50-kHz Nyquist limit. Integrated PSD (7.870183338259317 × 10⁻²⁵ N²) matched the Hann-windowed time-domain mean-square power (7.8701833382595315 × 10⁻²⁵ N²) to a 2.73 × 10⁻¹⁴ relative difference. The first non-zero frequency bin was the largest local peak; the strongest peak at or above 1 Hz was approximately 1,512.93 Hz. The power distribution was 81.93% below 100 Hz, 0.95% from 100–1,000 Hz, 9.20% from 1–15 kHz and 7.92% from 15–50 kHz. These are single-file descriptive values, not a U251 cohort signature, treatment response or validated biological feature. The workflow and parser source are linked in the validation report.


## 10. U251 optical-tweezers single-cell vibration dataset — Topham et al. (2026)

- Article: Topham et al., *Single-cell vibration analysis for potential diagnostic applications*, **Biophysical Reports** 6(1), 100252 (2026).
- DOI: https://doi.org/10.1016/j.bpr.2026.100252
- Open article: https://pmc.ncbi.nlm.nih.gov/articles/PMC12915227/
- Public data: Harvard Dataverse, [Optical Tweezers Force Spectroscopy Dataset of A549 and U251 Cells Across Chamber, Viscosity, and Cell-Cycle Conditions](https://doi.org/10.7910/DVN/G7ZSG7), CC0 1.0, version 1 published 2025-11-01.
- Instrument and modality: Bruker/JPK NanoTracker 2 optical tweezers with quadrant photodetector; these are force-time recordings, not AFM indentation curves, hydrophone traces or acoustic-exposure recordings.
- The U251 folder contains 403 recordings in a single directory. The paper explicitly reuses these as a U251 control/reference cell-line cohort when comparing A549 recordings from microfluidic, dished, synchronized and viscosity-adjusted experiments.
- This is not evidence that U251 files themselves represent those A549 conditions. The Dataverse API's current file listing exposes no per-file U251 sample key and each U251 file description is blank. The dataset-level description refers to accompanying sample/condition identifiers, but a filename-to-sample/condition map was not found among the 894 public file records. Per-file replicate and acquisition context therefore remain unresolved.
- The repository's manifest records file IDs, sizes, checksums and API URLs. Two U251 files are unusually small relative to the cohort and both were validated: after Dataverse MD5 verification, one contained 97,485 of 1,500,000 declared points and another contained 227,661 of 1,500,000 points. Their short durations (0.97484 s and 2.2766 s) confirm incomplete exports. The other 401 records have not been tested for completeness.

**Use boundary:** this is a valuable real U251 optical-tweezers reference for importer and signal-QC development. It is not CellVibe's own pilot experiment and does not establish an acoustic response or a CellVibe biological effect.
