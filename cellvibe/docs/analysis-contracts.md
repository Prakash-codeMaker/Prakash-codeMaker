# CellVibe scientific analysis contracts

**Status:** design and validation scaffolds; not a validated biological analysis pipeline.

CellVibe explores cellular mechanical behaviour alongside controlled acoustic exposure. The same project may eventually contain acoustic acquisition traces, mechanical measurements and microscopy. These are separate measurement modalities. Their numeric columns, units, calibration and scientific endpoints must not be mixed.

## 1. Acoustic waveform contract

### Input contract

Before loading an acoustic trace, identify and record:

- acquisition device, manufacturer, model, software and firmware;
- source filename, checksum, acquisition date/time and export settings;
- exact time/index column and its unit;
- exact signal column, channel and native unit (for example V or mV);
- declared sampling rate, clock source, trigger and any known dropped-sample behaviour;
- transducer model, nominal centre frequency, drive waveform, burst cycles, PRF, duty cycle and exposure duration;
- hydrophone model, active-element dimensions, calibration date, frequency-dependent sensitivity and amplifier/attenuator gain, when a hydrophone was used;
- medium, coupling, geometry, temperature and calibration/field-mapping evidence.

### Current code

`cellvibe.modalities.acoustic.summarize_acoustic_trace` checks paired arrays, explicit time/signal units, finite values, strictly increasing timestamps, interval regularity, duration, timestamp-derived sampling rate and disagreement with a supplied sample-rate declaration.

It preserves signal values in their native units. It does **not** infer acoustic pressure, intensity, power, mechanical index, dose or biological response. A hydrophone voltage-to-pressure conversion is not implemented: such conversion requires the hydrophone's applicable calibrated sensitivity and full measurement-chain gain/frequency response, not just a nominal voltage column.

## 2. AFM / cell-mechanics contract

### Input contract

For each force curve, preserve or document:

- instrument manufacturer/model and software/export version;
- native file and exported text file checksums;
- probe/cantilever model, geometry, nominal spring constant and calibrated spring constant;
- deflection sensitivity and calibration method, calibration medium and date;
- approach/retract segment identity, loading rate, setpoint/trigger and acquisition mode;
- temperature, buffer, cell substrate, coating, cell state and measurement location;
- contact-point method, baseline correction, indentation range, tip geometry and selected contact model;
- Poisson ratio assumption, substrate-thickness/height correction and exclusion criteria;
- whether the reported endpoint is force, indentation, apparent Young's modulus, storage/loss modulus or another defined quantity.

### Current code

`cellvibe.modalities.afm.read_jpk_four_column_text` reads only a documented four-column JPK NanoWizard text-export example: cantilever height [m], cantilever vertical deflection [N] (as labelled in the cited example), series time [s], and segment time [s]. It skips lines beginning with `#`, validates numeric rows, and leaves the values unchanged.

The parser is **not** a generic JPK parser and does not parse native `.jpk-force` binary files. Do not assume the four-column mapping applies to another instrument/software export.

`summarise_jpk_text_curve` reports descriptive ranges only. It does not detect contact, calibrate a cantilever, calculate indentation, fit Hertz/Sneddon models, correct substrate effects or estimate Young's modulus.

## 3. Microscopy / image-stack contract

### Input contract

For every image stack, record:

- microscope, camera, objective, numerical aperture and acquisition software/version;
- source filename/checksum and original file structure;
- image axes and dimensions (X, Y, Z, C, T), channel names and illumination;
- physical pixel size in X/Y, z-spacing and units;
- frame interval/time increment, exposure time, gain and time origin;
- temperature, environmental conditions, plate/well/sample identifiers and treatment timing;
- dark/flat-field/background correction, deconvolution and any other preprocessing;
- segmentation/tracking model and version, parameters, manual edits and quality review.

### Current code

`cellvibe.modalities.microscopy.inspect_tiff_metadata` inventories TIFF/OME-TIFF series axes, dimensions, dtype, channel names, physical pixel sizes and frame interval when recorded in OME metadata. It does not load image pixels or perform segmentation, tracking, intensity extraction or phenotype inference.

The current implementation does not parse OME-Zarr, proprietary microscopy formats or all vendor-specific TIFF metadata. Missing OME fields must not be filled by guessing.

## 4. Cross-modality rules

1. An acoustic voltage trace, AFM force curve, microscope image and RNA-seq table are not interchangeable just because they contain numbers.
2. Preserve original raw files as immutable inputs. Store checksums, processing versions and report configuration.
3. Record units and calibrations at acquisition time. Do not infer them from column names alone.
4. Do not convert hydrophone voltage into pressure without calibration; do not derive stiffness from AFM values without calibrated probe/contact mechanics; do not infer physical distances from images without pixel calibration.
5. Separate technical replicates, biological replicates, cells, image fields and independent experiments. Do not treat individual frames or force-curve points as independent biological samples.
6. Set inclusion/exclusion criteria and primary endpoints before examining treatment outcomes.
7. Public reference datasets from other cell lines or measurement systems may test software plumbing only. They do not validate a U251 biological endpoint or a CellVibe treatment effect.
8. Do not publish private, institution-restricted or identifiable experimental data without data-owner approval.

## 5. Public examples used to ground format support

- Acoustic/MAT/HDF5: the P4-1 transducer-characterization dataset (Zenodo 17095585) includes hydrophone scan, transmit and receive MATLAB files. It is an ultrasound transducer-characterization dataset, not a cell experiment.
- AFM text: the INSIGNEO AFM_glycocalyx repository documents a JPK NanoWizard 3 text export with four columns and `#` comment lines. It is a format example, not a universal vendor standard.
- Microscopy: OME-TIFF sample data are published by the Open Microscopy Environment for software development and schema testing. The T98G glioblastoma phase-contrast time-lapse example on Hugging Face contains 37 TIFF frames and ground-truth masks; it is a segmentation/tracking reference, not U251 or acoustic-exposure data.

## 6. CellVibe pilot status

Five U251 pilot recordings have been selected, but their native export format and acquisition settings have not been verified in the project workspace. No biological effect has been demonstrated. The modality modules are intentionally validation scaffolds until the actual acquisition metadata and files can be checked.


## 4. Transcriptomics contract

### Input contract

A gene/feature-by-sample matrix must have:
- one explicitly identified feature-ID column;
- one column per sample, with stable identifiers such as GEO GSM accessions;
- non-empty unique feature IDs and sample IDs;
- numeric, finite values; non-negativity and integer requirements depend on the declared scale;
- a declared matrix scale: raw integer counts, estimated counts, normalized expression, or unverified expression;
- a sample metadata TSV with one unique `sample_id` row for each sample selected for analysis.

For reproducibility, record the genome build, quantifier and version, feature annotation/version, gene-ID namespace, strandedness, library preparation, normalization method, filtering and any transcript-to-gene aggregation. Do not infer CPM/TPM/FPKM/raw counts from the magnitude or decimal appearance of values. A `matrix_column` field may map a stable sample accession (such as GSM) to the exact column title in a supplementary matrix; the accession remains the sample identity.

### Current code

`cellvibe.transcriptomics.inspect_expression_matrix` inventories a plain or gzip-compressed TSV matrix and can read the tabular section of a GEO Series Matrix file. It validates unique feature IDs, sample columns, numeric values and optional sample metadata mapping. It can select a subset of columns using the metadata manifest.

The module checks non-negative integer values only when the caller explicitly declares `raw_counts`; `estimated_counts` permits non-negative fractional values. `normalized_expression` permits negative values but warns that the transform must be verified. `unverified_expression` preserves finite numeric values without assuming count or normalization semantics. A blank first feature-column heading is labelled `feature_id` for structural inspection, with a warning. Blank data cells error by default; callers may explicitly select `skip` (remain missing and be reported) or `zero` (impute zero and report that decision). The module does not normalize, filter, model, test, calculate differential expression, correct p-values, enrich pathways or interpret genes biologically.

A GEO accession or sample title is not by itself a complete experimental design. Replicate identity, biological versus technical replication, treatment dose/time, cell model, batch and matched controls must be checked from the source sample records and paper. Small groups or missing matched controls must be flagged rather than silently pooled.

### Public U251 examples and caveats

- GSE261187's supplementary file is named `GSE261187_CPM.txt.gz`; GEO sample annotations describe CPM, and the associated bulk RNA-seq paper's Methods explicitly state that normalized gene-expression values were calculated as log₂ counts per million. The downloaded negative values (minimum about -2.327) are compatible with this log₂ scale. CellVibe ingests it as `normalized_expression` with `normalization_method="log2 counts per million (log2 CPM)"`. The matrix contains a `Gene` feature column and sample-title columns rather than GSM accessions, so the six GSM IDs map explicitly. Group sizes are DAC 2d = 1, DAC 4d = 3, DMSO 4d = 2; there is no listed matched 2-day DMSO sample.
- GSE290025's supplementary file is named `GSE290025_miRseq_raw_read_counts.tsv.gz`. The actual table has a blank first-column heading, matrix columns `M_Ctl_1` through `M_Ctl_4`, fractional values and blank cells. The associated paper describes a basal U-251 miRNA profile; its Methods say raw mature-miRNA counts were imported into edgeR and upper-quartile normalized, but the public documentation does not establish whether the GEO file is pre- or post-normalization or why the stored values are fractional. CellVibe retains `unverified_expression`; blanks are skipped and reported, not converted to zero. The displayed GEO sample list contains four DMSO-treated U251 samples, with no irradiation-sequencing group; the paper's radiation-response experiments used separate qRT-PCR and AGO2-RIP assays. Do not invent a missing group.
- GSE338105 is a U251N orthotopic xenograft study in rats. It has distinct in-vitro reference, in-vivo control, primary and recurrent samples, and the study separates human graft and rat host reads. These are not interchangeable with cultured U251MG samples; check organism-specific count files and sample characteristics before use.

### Actual supplementary-file QC result

The NCBI supplementary files were downloaded in GitHub Actions and inspected. GSE261187's sample-title mapping is confirmed against the six GSM sample records. GSE290025's matrix-title mapping and first-column structure are also confirmed; its blank cells remain missing under the explicit `skip` policy, and its numeric scale remains unverified. The integration job records the source-file SHA-256 checksums and emits JSON reports. These results validate matrix ingestion, not a biological contrast.


### Exploratory public GEO summaries

The integration workflow computes sample-level Pearson correlations and PCA for GSE261187's six log2-CPM U251 bulk-RNA samples; PCA centers genes across samples but does not variance-scale genes. It also computes pairwise-complete Spearman correlations and descriptive median-observed-value rankings for GSE290025's four baseline miRNA samples. No differential-expression tests, p-values, pathway analysis or treatment-effect claims are generated.


## 6. Optical tweezers / JPK NanoTracker contract

### Input contract

For each NanoTracker text export, preserve or document:

- source file ID, filename, byte size and checksum from the repository/Dataverse inventory;
- instrument identifier, NanoTracker software version and acquisition date/time;
- trap power, laser configuration, detector type and calibration state;
- cell line, sample ID, biological replicate, chamber geometry, medium, viscosity, cell-cycle state and time since treatment;
- the exact measured axis and whether it is a force, detector-displacement or voltage channel;
- calibration sensitivity, calibration method, calibration date and the detector/force conversion applied by the acquisition software;
- time column, time unit, sample rate, segment duration, number of points and any missing/dropped samples;
- temperature and other environmental conditions.

### Current code

`cellvibe.modalities.jpk_nanotracker.read_jpk_nanotracker_text` streams the commented JPK TEXT EXPORT header and numeric table. It checks column/unit alignment, native time units, finite numeric values, row lengths, strictly increasing time, actual versus declared point count and duration, sample-rate regularity and channel summaries. It supports UTF-8 and UTF-16 exports. It records the source SHA-256 digest.

The representative public export has xSignal1, ySignal1 and zSignal1 force channels (N), x/y trap outputs (m), time and seriesTime (s), distance, trapDistance and xPiezoOutput. Its calibration slots label the three signal channels as force. CellVibe preserves the units as exported and does not apply an additional conversion. The instrument also writes detection sensitivity fields in m/V; those are retained as metadata and are not re-applied to channels already exported in N.

The parser reports per-channel mean, population standard deviation, raw RMS, minimum, maximum and peak-to-peak range. These are descriptive statistics, not force-amplitude endpoints with biological interpretation. No detrending, spectral transform, QPD calibration, Brownian correction, stiffness estimate, indentation calculation, modulus fit or treatment comparison is performed.

### Public U251 reference dataset and boundaries

The Harvard Dataverse dataset `10.7910/DVN/G7ZSG7` contains 403 timestamp-named U251 exports (59.154 GiB). The associated paper reports 15-second recordings at 100 kHz using a 500-mW optical trap and QPD detection, with samples maintained at 37°C. It also describes force calibration using the optical-tweezers measurement chain; calibration is detector- and axis-specific. The paper says its U251 recordings were the reference/control class used in PLS-DA models against A549 recordings under altered chamber, synchronization and viscosity conditions.

The published paper identifies the 403 U251 files as one control/reference cell-line cohort reused against A549 samples from separate chamber, cell-cycle and viscosity experiments. These are cohort-level labels only: they do not assign the U251 recordings to those A549 experimental arms. The Dataverse API exposes no per-file sample key or context description for the 403 U251 exports; the mapping of each timestamp-named recording to biological replicate, acquisition batch and subcondition remains unresolved. Do not infer these labels from file order or timestamp. The inventory in `references/harvard_dataverse_u251_optical_tweezers_manifest.tsv` records all source file IDs, byte sizes and MD5 checksums; it does not claim the full raw signals were downloaded.

### Modality separation

Optical-tweezers force fluctuations, AFM indentation force curves and acoustic/hydrophone traces are different physical measurements. Their native units, sensors, calibration chains, sample conditions and scientific endpoints must be kept separate. A force-time reference dataset can inform signal-processing design, but it does not calibrate or validate CellVibe's own acoustic setup and does not replace the five CellVibe pilot recordings.


### Real-file validation

The validation workflow downloads selected small and typical-size U251 recordings from Harvard Dataverse and checks each file's MD5 before parsing. A full-folder size scan found two files under 50 MiB; file size alone is not treated as evidence of truncation. One file is flagged because it contains only 97,485 of 1,500,000 declared points and spans 0.975 seconds; the typical-size file contains all 1.5 million points over 14.99999 seconds. This confirms that the parser can distinguish a short source export from a complete declared segment, but it does not establish the completeness of the remaining 401 files.



### Optional single-recording spectral description

`cellvibe.modalities.nanotracker_spectrum.compute_x_force_periodogram` calculates a one-sided Hann-windowed periodogram for one explicitly selected force channel. It checks the timebase for monotonicity and near-uniform intervals, returns the sampling rate, Nyquist frequency, frequency resolution, local peaks and broad-band integrated power, and verifies spectral power against the Hann-windowed time-domain mean-square value. The PSD units are the squared native force unit per hertz. It does not compare recordings, infer cell mechanics, perform a cohort classifier, or reproduce the article's full signal-processing/PLS-DA pipeline.

A 15-second, 100-kHz public U251 trace has 0.0667-Hz resolution. In one verified file, the integrated PSD matched the Hann-windowed signal power to 2.73 × 10⁻¹⁴ relative difference. Its strongest peak was at the first non-zero bin; that can represent slow drift/motion and is not interpreted biologically. Single-recording frequency results are not cohort evidence.
