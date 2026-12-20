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

- GSE261187's supplementary file is named `GSE261187_CPM.txt.gz`; GEO sample annotations describe CPM, and the associated bulk RNA-seq paper's methods explicitly state that log₂ counts per million were used as normalized gene-expression values. The downloaded values include negatives (minimum about -2.327), consistent with that log₂ scale. CellVibe ingests it as `normalized_expression` with an explicit `log2 counts per million` normalization-method field. The actual file has a `Gene` column and matrix sample titles rather than GSM accessions; these are mapped explicitly. The six U251 records include DAC at 2 days (one sample), DAC at 4 days (three samples) and DMSO at 4 days (two samples). The one-sample 2-day group has no listed matched DMSO comparator; the 4-day groups are small.
- GSE290025's supplementary file is named `GSE290025_miRseq_raw_read_counts.tsv.gz`, but the actual downloaded table has a blank first-column heading, matrix columns `M_Ctl_1` through `M_Ctl_4`, fractional values (for example 2,990,787.333) and some blank data cells. The four GSM sample records map to those matrix title columns. The associated paper describes sequencing of basal U-251 miRNA expression, and its methods say raw mature-miRNA counts were imported into edgeR and upper-quartile normalized; it does not make clear whether the GEO supplementary file is the pre- or post-normalization matrix. CellVibe therefore keeps its downloadable numeric scale as `unverified_expression`; blanks are skipped and reported, not converted to zero. The currently displayed sample list contains four DMSO-treated U251 samples, although the overall-design description says four samples per group. The paper's irradiation-response experiments were evaluated separately by qRT-PCR and AGO2-RIP, not through a listed irradiated GEO sequencing group. Do not invent a missing treatment group.
- GSE338105 is a U251N orthotopic xenograft study in rats. It has distinct in-vitro reference, in-vivo control, primary and recurrent samples, and the study separates human graft and rat host reads. These are not interchangeable with cultured U251MG samples; check organism-specific count files and sample characteristics before use.



The committed example manifests are source-derived annotations, not results generated by CellVibe. For GSE290025, the manifest contains only the four DMSO-treated samples currently visible in GEO; it must not be interpreted as a treatment-vs-control experiment. Verify downloaded matrix sample-column labels against the manifest rather than assuming accession-based column names.


### Actual supplementary-file QC result

The NCBI supplementary files were downloaded in GitHub Actions and inspected. GSE261187's sample-title mapping is confirmed against the six GSM sample records. GSE290025's matrix-title mapping and first-column structure are also confirmed; its blank cells remain missing under the explicit `skip` policy, and its numeric scale remains unverified. The integration job records the source-file SHA-256 checksums and emits JSON reports. These results validate matrix ingestion, not a biological contrast.
