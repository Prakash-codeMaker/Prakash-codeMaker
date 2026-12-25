# CellVibe AER Pilot Protocol v0.1

**Beyond acoustic frequency: a staged feasibility study for measuring acoustic mechanical exposure in 3D hydrogel matrices before introducing biological endpoints.**

**Status:** Discussion protocol for adaptation and approval by a qualified host laboratory. It is not a validated SOP, clinical protocol, safe-exposure prescription, or proof that CellVibe can control cell fate.

## 1. Research question

Can a reproducible measurement chain distinguish local mechanical responses inside a defined 3D hydrogel geometry under different acoustic inputs and/or matrix properties? The longer-term hypothesis is that measured local mechanical exposure may explain cellular responses better than nominal generator settings alone. The biological hypothesis remains untested.

## 2. Scope and evidence boundaries

- Phase A is deliberately cell-free: acoustic boundary characterization, matrix mechanics, internal deformation and uncertainty.
- Do not treat hydrophone pressure measured in water as a direct measurement of force at a cell. Boundary pressure, internal displacement, inferred strain, model-derived force and biological response are distinct evidence layers.
- Do not claim therapeutic efficacy, clinical use, cell-fate programming, a universal acoustic dose or a validated biological control protocol.
- All exposure conditions, equipment settings, sample preparation and safety decisions must be selected and approved by the host PI and facility staff.

## 3. Phase A design

| Factor | Proposed levels | Notes |
|---|---|---|
| Matrix | Two host-lab formulations, e.g. collagen-based and fibrin-based mimics | Use existing reproducible recipes and QC workflows. |
| Acoustic condition | Sham, condition A, condition B | Numerical settings chosen by the host PI after characterization and safety review; this document does not prescribe settings. |
| Independent replication | At least 3 independently prepared batches per matrix-condition cell for feasibility | Repeats and scan points are nested measurements, not independent replicates. Revise sample numbers after pilot variance estimates. |
| Geometry | One fixed sample geometry and holder | Record dimensions, orientation, coupling medium and interfaces. |
| Order | Randomized exposure order where practical | Record operator, run order, transducer position and deviations. |

Reduce the number of conditions rather than treating repeated observations from one gel as independent replicates if resources are constrained.

## 4. Measurement chain

| Layer | Measurement class | Required record | Interpretation limit |
|---|---|---|---|
| Drive signal | Waveform generator, amplifier and transducer telemetry | Frequency spectrum, waveform, drive telemetry, pulse structure, duty cycle, duration, transducer and coupling configuration | Commanded input is not the field inside the matrix. |
| Boundary acoustic field | Calibrated hydrophone suited to bandwidth and field, positioning/scanning system and digitizer | Raw waveform, calibration certificate, effective element size, bandwidth, coordinates, orientation, corrections and uncertainty | IEC 62127-1 covers hydrophone measurements in liquids; it does not directly establish cell-scale force inside a gel. |
| Transmission/reflection | Suitable receiver/hydrophone arrangement or validated through-transmission method | Incident/transmitted signals, sample path, alignment, coupling and processing | Do not infer internal pressure or attenuation without a validated model and uncertainty. |
| Thermal monitoring | Sensor appropriate to exposure duration and geometry | Pre/post and, where possible, time-resolved temperature; sensor location and calibration | A bulk reading can miss local gradients. |
| Cavitation monitoring | Passive cavitation detection or other validated indicator, where applicable | Detector bandwidth, position, baseline, emissions summary and detection limits | No detected emission is not proof that cavitation did not occur. |
| Matrix mechanics | Rheometer or validated equivalent | Storage/loss moduli, sweep conditions, temperature, sample age and batch | Bulk rheology is not identical to a cell-scale microenvironment. |
| Internal deformation | Frequency-appropriate phase-sensitive ultrasound, optical vibrometry, stroboscopic/tracer microscopy or other validated method | Raw signals/images, spatial calibration, tracking method, displacement/strain maps, resolution and uncertainty | Select a method only after resolution and sample-perturbation feasibility checks. |
| Environment | Environmental log and calibrated sensors | Temperature, degassing/coupling conditions and other relevant variables | Confounders should be comparable between conditions. |

## 5. Recommended sequence

1. Agree the research question, sample geometry, matrix recipes, transducer modality and available methods with the host PI. Review prior art and safety before selecting exposure levels or buying equipment.
2. Characterize the transducer and acoustic field in the relevant liquid setup using a calibrated hydrophone whose calibration and bandwidth suit the signal. Document corrections and uncertainty in line with applicable standards.
3. Characterize each matrix formulation using the host lab's established rheology and sample QC workflow. Record composition, vendor/lot, dimensions, preparation time and storage history.
4. Conduct a non-cellular thermal and coupling shakedown. Select sham and two exposure conditions only after the host PI reviews measured outputs, thermal behaviour and cavitation indicators.
5. Randomize and execute the Phase A design. Preserve raw signals and calibration files, not only processed plots.
6. Process deformation data with a pre-specified pipeline. Version code, parameters, exclusions and uncertainty propagation.
7. Compare repeatability and matrix/condition discrimination. Decide whether the physical measurement chain is stable enough to justify a biological phase.

## 6. Primary endpoints and analysis

- Acoustic-field reproducibility: between-run variation in pressure waveform/field descriptors at the sample boundary, including hydrophone corrections and uncertainty.
- Internal-deformation reproducibility: between-batch and between-run variation in validated displacement/strain descriptors within predefined regions.
- Matrix dependence: difference in deformation descriptors between formulations under matched recorded boundary conditions.
- Thermal/cavitation confounding: temperature traces and cavitation indicators with documented detection limits.
- Uncertainty budget: calibration, positioning, bandwidth, spatial resolution, batch variation and model uncertainty.

Use independent batch/run as the replication unit. Treat scan points and image tracks as nested observations. A mixed-effects model may include nominal condition, matrix and measured field/deformation descriptors with batch/day as random effects. Report effect estimates and confidence intervals rather than relying on a binary p-value.

For a later predictive phase, compare a nominal-settings-only baseline with exposure-aware predictors. Hold out independent preparation batches, experimental days and ultimately an independent laboratory. Report MAE/RMSE, calibration, uncertainty coverage and performance against simple baselines. Prevent data leakage between frames/cells from the same gel or run.

## 7. Phase B gate: one biological model only after Phase A passes

The host biology group should select one model based on its validated expertise. Human mesenchymal stromal cells may be relevant but are not a default; donor variability, culture conditions and prior art must be addressed.

Possible readouts to agree with the biology PI:
- Primary acute readout: single-cell calcium-response fraction and/or a pre-specified calcium-signal metric if supported by the chosen model and assay.
- Secondary readouts: viability and morphology; a focused molecular panel only if justified and resourced.
- Controls: sham exposure, heat-matched control and validated assay-positive control where appropriate.
- Record baseline cell state, passage/donor/lot and batch.
- Obtain institutional ethics/biosafety approvals and settle cell-source, consent/biobank, data-sharing and IP terms before experiments.

**Go/no-go:** Do not begin cell experiments unless Phase A is repeatable, the uncertainty budget is defensible, thermal/cavitation confounders are measured or bounded, and the host PI approves the model, assay, controls and sample-size plan.

## 8. Data and benchmark release

Release machine-readable run records where permitted: raw waveform and metadata, calibration references, sample geometry, matrix composition/rheology, boundary conditions, temperature, cavitation indicators, deformation maps, analysis code and quality flags. Keep raw measurements distinct from corrected measurements, model-derived quantities and inferred cell-scale estimates. Link each derived value to its method, version, assumptions and uncertainty. Publish negative and failed runs with reason codes where legally and ethically possible. Never replace missing measurements with synthetic observations.

## 9. Provisional milestones

| Stage | Indicative window after host agreement | Deliverable |
|---|---|---|
| Protocol lock and facility audit | Weeks 0-4 | Signed-off protocol, instrument plan, risk review, data dictionary and quotations |
| Cell-free shakedown | Weeks 5-8 | Stable holder and boundary measurement; documented uncertainty |
| Phase A pilot | Weeks 9-16 | Replicated cell-free field/deformation dataset |
| Analysis and independent review | Weeks 17-20 | Reproducibility report and decision on biological phase |
| Conditional Phase B | Months 6-12 | One-model exploratory dataset with controls, only if Phase A passes |
| Benchmark/manuscript | Months 12-18 | Open benchmark where permitted, draft manuscript and external validation plan |

These are planning estimates, not commitments. The host institution should revise them based on instrument access, personnel, approvals and funding.

## 10. Roles needed

- Host PI (acoustics/biomedical engineering): experimental design, instrument choice, safety, facilities and scientific accountability.
- Soft-matter/biomaterials collaborator: matrix formulation, rheology, sample reproducibility and interpretation.
- Mechanobiology collaborator: model, assays, controls, ethics and biological interpretation.
- Computational collaborator: forward/inverse models, uncertainty propagation, benchmark and grouped validation.
- CellVibe project lead: research question, schema, reproducibility documentation, benchmark repository and coordination; not a substitute for institutional PI or wet-lab oversight.

## 11. Questions for the host laboratory

1. Which transducer modality can be characterized with a calibrated hydrophone whose bandwidth and active element size match the signal?
2. Which displacement/strain method can resolve motion in the proposed geometry, and what are its spatial/temporal resolution and uncertainty?
3. Which hydrogel formulation is already reproducible in the lab, and what rheology/QC data exist?
4. Can temperature and, where relevant, passive cavitation emissions be monitored?
5. What is a realistic pilot, and which measurements should be dropped rather than approximated?
6. Who would be the institutional PI, what facility charges apply, and what student/IP/data terms are feasible?

## References

- IEC 62127-1:2022, *Ultrasonics - Hydrophones - Part 1: Measurement and characterization of medical ultrasonic fields*: https://webstore.iec.ch/en/publication/60227
- *Overview of therapeutic ultrasound applications and safety considerations: 2024 update*: https://pmc.ncbi.nlm.nih.gov/articles/mid/NIHMS2040122/
- CellVibe prior-art boundary and CEP materials: https://github.com/Prakash-codeMaker/Prakash-codeMaker/tree/main/cellvibe-cep-v0.1

Prepared for prospective academic partners. Must be adapted and approved by the host PI before experimental use.
