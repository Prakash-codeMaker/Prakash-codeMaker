# CellVibe Workbench — Software Landscape & Strategy (v0.1)

**Research cut-off: 25 December 2026**

## Executive decision

Build CellVibe Workbench as a vendor-neutral research data and reproducibility layer for ultrasound-driven 3D mechanobiology. Its first job is to make an experiment auditable: connect commanded acoustic input, instrument/calibration records, matrix and sample properties, measured boundary field, internal deformation data, biological readouts, analysis versions and uncertainty into one traceable report.

Do not begin by building an ultrasound simulator, beamformer, microscopy-analysis engine, complete electronic lab notebook (ELN), or AI model that predicts cell fate. Mature tools already cover many of those functions. Integrate with them, preserve source outputs, validate metadata and make comparisons across runs and laboratories easier.

The product opportunity remains a hypothesis. This scan did not identify a clearly established off-the-shelf vendor-neutral product that combines every CellVibe layer. That is not proof of an empty market. Interviews and real partner-lab datasets are required before claiming a defensible gap.

## 1. Software landscape

| Layer | Existing tools | Current capability | CellVibe decision |
|---|---|---|---|
| Acoustic/multiphysics simulation | k-Wave, Field II, COMSOL Acoustics | Time-domain acoustic simulation; linear ultrasound field simulation; coupled acoustics/structural/piezoelectric modelling | Integrate model outputs and record solver/version/assumptions; do not recreate solvers. |
| Ultrasound acquisition/processing | Verasonics Vantage, USTB, PLUS Toolkit | Programmable acquisition and raw channel-data access; ultrasound beamforming/processing; data acquisition, preprocessing, calibration and sensor streaming | Build file adapters first; no device control in MVP. |
| Image deformation/motion | PIVlab, TrackMate, napari | Image-based particle velocimetry; object tracking; multidimensional image viewing/annotation | Import validated external outputs; record coordinate systems, method, calibration and QC. |
| Cell phenotype/microscopy | CellProfiler, Imaris, Fiji/ImageJ | Quantitative biological image analysis, 3D/4D visualization and segmentation/tracking | Integrate output tables, masks and provenance; do not rebuild image-analysis workstations. |
| Image formats/repositories | Bio-Formats, OMERO, OME-TIFF, OME-Zarr | Proprietary microscopy format reading/writing, image repository and standardized multidimensional image storage | Support open formats and link to OMERO; do not become a universal image archive. |
| ELN/R&D platforms | Benchling, SciNote, LabArchives, eLabNext | Existing experiment record platforms with APIs/integration offerings | Integrate rather than replace. Benchling v3 REST API became GA in Oct 2026. |
| Provenance/data standards | RO-Crate, W3C PROV, ISA, REMBI, UCUM | Research data packaging, provenance, assay metadata, microscopy metadata, machine-readable units | Adopt existing standards; create CellVibe profile only for missing acoustic-domain fields. |
| ML/data versioning | DVC, MLflow | Dataset/pipeline versioning; experiment/model tracking and lineage | Defer until validated benchmark data and baselines exist. |

## 2. Strongest software wedge: the Run Passport

A researcher creates a project/run, records protocol version and sample details, imports raw files, records instrument and calibration information, attaches matrix/rheology and image-analysis outputs, and receives a validated, auditable report.

The product should answer five questions:
1. What did we command?
2. What did we measure at the sample boundary?
3. What did we directly measure inside the sample?
4. What was model-derived or inferred?
5. Which biological observations were obtained under which controls?

Four evidence classes must be explicit everywhere: **measured, corrected, model-derived, inferred**. A hydrophone pressure measurement in a liquid field is not automatically a direct measurement of cell-scale force inside a viscoelastic hydrogel.

The first user is likely an academic PI, postdoctoral researcher or core-facility scientist running repeated ultrasound/3D-matrix experiments. Later possibilities include CRO/biopharma teams and ultrasound/hydrophone OEMs. These buyer hypotheses require validation.

## 3. Proposed software architecture

| Component | Recommended start |
|---|---|
| UI | React + TypeScript; minimal runs table, upload, validation, plots and report |
| API/core | Python + FastAPI + Pydantic; separate API from analysis code |
| Local metadata | SQLite first; PostgreSQL if shared multi-user deployment is needed |
| Raw files | Preserve originals on local/network storage; SHA-256 checksums |
| Numerical arrays | HDF5 or Zarr as appropriate; CSV for simple interchange; Parquet for large tables; xarray for labelled multidimensional arrays |
| Bioimages | OME-TIFF / OME-Zarr; Bio-Formats for supported vendor formats |
| Provenance | RO-Crate, W3C PROV concepts, schema versions and UCUM units |
| Analysis adapters | k-Wave, USTB, COMSOL exports, Verasonics, PIVlab, TrackMate, CellProfiler |
| Viewer | napari or OMERO integration rather than custom 3D viewer |
| ML later | DVC + MLflow after a validated dataset exists |

OME-Zarr evolves; pin and validate a specific released version. Keep raw originals and record all transformations.

## 4. Build vs integrate

- **Integrate:** acoustic simulation (k-Wave/COMSOL/Field II), beamforming and ultrasound acquisition (USTB/Verasonics), image deformation (PIVlab/TrackMate), cell segmentation (CellProfiler/Fiji/Imaris), ELN (Benchling/SciNote/LabArchives).
- **Build small:** instrument/calibration registry recording certificate, frequency range, calibration date, active element size, corrections and uncertainty notes. Do not act as a calibration authority.
- **Build core:** run registry, versioned protocol, raw-file manifest, checksum, metadata validator, evidence typing, uncertainty, quality flags, comparison and report.
- **Defer:** autonomous instrument control, real-time safety functions, full simulator, ELN/LIMS, automatic cell-fate prediction, large cloud platform and predictive AI.

## 5. MVP: CellVibe Workbench 0.1

1. Project/run registry with immutable run IDs and protocol versions.
2. Original file upload, SHA-256 hash, file manifest and source-file relationship.
3. Instrument and calibration record.
4. Typed measurement record: value, UCUM unit, evidence class, method, source and uncertainty.
5. Matrix/sample metadata: composition, source lot, geometry, preparation age and rheology attachment.
6. Limited CSV/JSON plus partner-supplied instrument formats; OME-TIFF/OME-Zarr image references.
7. Transparent QC flags: missing calibration, incompatible unit, missing spatial reference, file mismatch, outdated calibration, missing temperature trace and unknown processing version.
8. Run comparison that distinguishes independent batches from technical repeats.
9. PDF/HTML report and RO-Crate export.
10. Local-first operation with explicit backup/export; no mandatory cloud upload.

### Explicit non-goals

No transducer control, universal instrument format support, clinical or therapeutic use, automatic cell fate prediction, replacement of COMSOL/k-Wave, generic cell segmentation engine, or regulated electronic-records claim.

## 6. Commercial model

Start service-led: an audit/report for one experiment using partner-lab instruments and established analysis tools. Only productize repeated workflow needs.

Potential buyers:
- Academic PI/research lab: reproducibility and method reporting; likely budget constraints.
- Core facility: standardized characterization/report as a billable service.
- CRO/biopharma: auditability and cross-site transfer; longer procurement and validation.
- Ultrasound/hydrophone OEM: interoperability and application reporting; possible integration partner.
- Microscopy/3D-model vendor: possible ecosystem integration, not presumed customer.

Pricing ranges in the associated research report are interview anchors only, not verified market prices.

## 7. Validate before building

Interview 20–30 people: 8–10 academic users, 4–6 core-facility staff, 4–6 CRO/biopharma users and 4–6 instrument/software vendors. Ask for a walkthrough of one real past experiment: raw data files, calibration certificates, spreadsheets, analysis scripts, missing metadata, time spent, reporting workflow, buyer and budget.

Before a large product build, target:
- 3 design-partner expressions of interest;
- 2 labs willing to contribute permissioned, de-identified datasets;
- 1 costed host-lab pilot;
- 1 paid or institution-funded pilot commitment.

Kill or redesign if existing MATLAB/Fiji/ELN/manual workflows solve the problem adequately, if raw data cannot be accessed, or if the report does not produce measurable time/cost/reproducibility value.

## 8. 90-day roadmap

| Period | Work | Exit criterion |
|---|---|---|
| Days 1–15 | Interview users; obtain anonymized file structures; choose one workflow | One real use case and one sample dataset |
| Days 16–30 | Define JSON Schema and UCUM; run registry, file hashes and calibration record | Schema validates and preserves originals |
| Days 31–45 | CSV/JSON import, metadata validator and report | Run Passport from one partner dataset |
| Days 46–60 | One ultrasound adapter and one image/deformation adapter | Reproduce metrics from source outputs |
| Days 61–75 | Comparison, uncertainty display and RO-Crate export | Validate against second independent dataset |
| Days 76–90 | User testing, security review, documentation, paid-pilot proposal | Design partners and pilot commitment—or stop/re-scope |

## 9. Risks and safeguards

- Scientific overclaim: simulation is not measurement; boundary pressure is not cell-scale force; bulk rheology is not a local cellular microenvironment.
- Format fragmentation: vendor formats vary; build one adapter only after obtaining real customer files.
- Standards drift: pin versions, run validators and migration tests.
- Data rights: use permissioned/de-identified data and customer-controlled storage.
- Cybersecurity: access controls, backups and audit logs; do not claim regulated compliance without a formal programme.
- IP: obtain specialist patentability and freedom-to-operate advice before exclusivity claims.

## Official documentation and sources

- k-Wave: https://www.k-wave.org/
- k-Wave release notes: https://www.k-wave.org/releasenotes.php
- Field II: https://www.field-ii.eu/
- COMSOL Acoustics Module: https://www.comsol.com/acoustics-module
- COMSOL 6.4 Acoustic-Piezoelectric Interaction: https://doc.comsol.com/6.4/doc/com.comsol.help.aco/aco_ug_acousticstructure.07.05.html
- USTB: https://unioslo.github.io/USTB/
- USTB GitHub v3.0: https://github.com/unioslo/USTB
- Verasonics software capabilities: https://verasonics.com/software-capabilities/
- Verasonics Acquisition SDK: https://verasonics.com/acquisition-sdk-programming-model/
- PLUS Toolkit: https://plustoolkit.github.io/
- PIVlab: https://www.pivlab.de/
- TrackMate: https://imagej.net/plugins/trackmate/
- CellProfiler: https://cellprofiler.org/getting-started
- napari: https://napari.org/
- Imaris Tracking: https://imaris.oxinst.com/products/imaris-for-tracking
- Bio-Formats: https://www.openmicroscopy.org/bio-formats/
- OMERO: https://www.openmicroscopy.org/omero/
- OME-NGFF: https://ngff.openmicroscopy.org/specifications/index.html
- BioImage Archive: https://www.ebi.ac.uk/bioimage-archive/submit/
- REMBI: https://www.nature.com/articles/s41592-021-01166-8
- RO-Crate: https://www.researchobject.org/ro-crate/specification
- W3C PROV: https://www.w3.org/TR/prov-overview/
- ISA Tools: https://isa-tools.org/
- UCUM v2.3 (8 Dec 2026): https://ucum.org/ucum
- HDF5: https://www.hdfgroup.org/solutions/hdf5/
- DVC: https://doc.dvc.org/user-guide
- MLflow: https://mlflow.org/docs/latest/tracking/
- Benchling v3 API GA (15 Oct 2026): https://docs.benchling.com/docs/changelog/2026/10/20
- Benchling developer platform: https://www.benchling.com/developer-platform
- SciNote API: https://www.scinote.net/product/integrations-and-api/

**Evidence note:** This is a software landscape scan, not proof of product-market fit, not a full patent/FTO search, and not evidence of validated CellVibe software or biology.
