# A Frequency Is Not a Cell Dose
## The Cellular Exposure Gap in Acoustic and Vibrational Stimulation of 3D Cell Constructs

**CellVibe Research 001 · Public research proposal · 25 December 2026**

### Abstract

Acoustic and vibrational systems can organize multicellular constructs or apply non-contact mechanical inputs. Yet actuator settings alone do not describe the mechanical environment experienced by cells inside a loaded three-dimensional sample. The relevant chain includes the actuator and fixture, the coupling path, the measured sample-boundary input, the internal field shaped by construct geometry and matrix state, and the response of donor-derived cells. Recent work already establishes important components of this picture. CellVibe therefore proposes a practical open reporting framework — the Cellular Exposure Passport (CEP) — rather than claiming a new biological effect. CEP separates commanded values from measured values, modelled fields and biological inferences. The central challenge is simple: can studies report what the specimen actually received, what field developed inside it, and which cells responded?

### 1. The exposure gap

Reporting a stimulus as 100 Hz, 1 g, a pressure amplitude or a transducer voltage is incomplete unless the quantity is tied to a defined location, method, calibration and loading condition. These quantities are not interchangeable. A frequency does not define displacement; acceleration does not define strain; acoustic pressure is not a substitute for local matrix deformation; and none of these is identical to a cellular response.

The delivery apparatus matters. Fixture compliance, mounting, coupling medium, sample position and sample loading can change the boundary condition. The construct matters. Geometry, matrix properties, interfaces, cell density and construct state can shape a spatially heterogeneous internal field. The biological system matters. Donor-derived populations may respond differently to comparable mechanical conditions.

A useful report must therefore link the stages rather than collapse them into one nominal “dose.”

### 2. Existing evidence and the novelty boundary

Several published advances already cover adjacent parts of this problem:

- Della Bella et al. (2026) reported sound-guided assembly of human bone-marrow mesenchymal stromal cell spheroids in fibrin followed by acoustic stimulation and gene-expression analysis. The assembly-plus-stimulation sequence is prior art.
- Sebastian et al. (2023) quantified acoustic properties of engineered tissues, including cell-seeded fibrin hydrogels, and considered thickness and interface effects.
- Regner et al. (2025) combined low-intensity vibration with experimentally calibrated finite-element modelling in engineered bone-marrow analogues. This establishes that vibration-related strain modelling in 3D scaffold systems is not new.
- Xu et al. (2026) reported geometry- and substrate-dependent biological outcomes in acoustic cell patterning. Geometry/substrate dependence is not a new CellVibe claim.
- Maldonado et al. (2026) reported donor-derived BM-MSC groups with different low-magnitude-vibration response profiles. A universal donor response should not be assumed.
- Johnson-Love et al. (2025) reviewed vibration-based cell engineering and the remaining difficulty of connecting stimulation parameters to mechanotransduction and cell outcomes.

**Important ongoing overlap:** the Heidelberg University / 3D Matter to Made Order project, [Inverse Design of Acoustic Force Fields in Visco-Elastic ECM Mimics](https://scoop.iwr.uni-heidelberg.de/projects/acoustic-force-fields/), runs from September 2026 to August 2029 and lists Roland Herzog, Peer Fischer and Ulrich Schwarz as PIs. Its public project description explicitly asks how to design an acoustic pressure field in collagen or fibrin hydrogel mimics to produce prescribed forces on an embedded cell-sized elastic inclusion. This closely overlaps the physical problem motivating CellVibe. It is an ongoing research programme, not published outcome data. **CellVibe does not claim originality for designing cell-scale acoustic force fields in viscoelastic ECM mimics.**

CEP's possible contribution is narrower: the proposed reporting integration linking the command, measured loaded-sample boundary, internal field with validation/uncertainty, and donor-aware biology in a single record. Whether this integration is sufficiently distinct or useful is an open question for independent reviewers.

### 3. The Cellular Exposure Passport

CEP v0.1 proposes four linked evidence layers:

| Layer | Minimum record |
|---|---|
| Signal command | Modality, waveform, frequency, commanded amplitude, duty cycle, exposure duration and schedule. |
| Delivery and boundary | Actuator, amplifier, fixture, coupling path, sample position and loading; the measured boundary quantity with sensor location, calibration and uncertainty. |
| Construct field | Geometry, matrix, cell density and interfaces; measured or modelled internal field quantity, spatial resolution, model validation and uncertainty. |
| Cell response | Cell type, donor pseudonym, biological and technical replicate identifiers, sham/control structure, assay, timing, viability and outcomes. |

Every quantitative field should be marked as one of: **commanded**, **measured**, **modelled**, **inferred**, or **not collected**. Empty fields must not be silently interpreted as zero or as measured.

CEP must remain modality-aware. For low-frequency vibration, loaded-sample displacement and acceleration may be relevant boundary observables. For ultrasound, pressure/intensity and interface transmission may be central. The appropriate internal field quantity depends on the physical question and the measurement method.

### 4. A falsifiable CellVibe-specific hypothesis

The narrowed Acoustic Construct-State Coupling hypothesis asks whether the sound-guided assembly transition used for hBMSC spheroids changes the cell-region mechanical field generated by a later input after device/fixture coupling, sample loading and measured sample-boundary input are controlled.

A rigorous test would compare construct states under sham and stimulation conditions, preserve the same loaded fixture and coupling path, measure the boundary input on the actual specimen, and map an appropriate internal field. Geometry-matched controls are essential. Any modelled field should be validated against independent deformation or field measurements. Acute mechanotransduction and later phenotype should be measured separately. Donor-stratified biological replication, viability and temperature checks, and transparent replicate mapping are required.

The hypothesis is weakened if the apparent effect disappears after better boundary measurement or geometry-matched controls. It should be rejected or revised if the internal field does not change reproducibly, or if the field does not explain response variation beyond matrix and donor context.

### 5. The open challenge

For acoustic or vibration studies in 3D cell constructs, publish four linked layers:

1. what the device was commanded to do;
2. what reached the loaded specimen boundary;
3. what was measured or modelled inside the construct; and
4. what donor-derived cells did, with independent replicate structure.

Publish raw measurements, calibration references, model files, analysis code, metadata, exclusions and null results. Use explicit units and uncertainty. Distinguish constructs, technical replicates, sequencing libraries and biological donors.

Researchers in acoustics, quantitative ultrasound, soft-matter mechanics, mechanobiology and 3D cell culture are invited to critique CEP v0.1 and test whether it makes cross-study comparisons more reliable.

### 6. Scope and limitations

CEP v0.1 is a proposed reporting template, not a consensus standard, validated dosimetry method, experimental protocol or clinical tool. This release reports no new CellVibe wet-lab measurements. It does not establish a validated CellVibe cell-scale dose, a causal molecular pathway, cell-fate programming or therapeutic efficacy. The interactive teaching example uses arbitrary dimensionless values and is not a physical simulation.

### References

1. https://doi.org/10.1186/s44330-026-00070-x
2. https://doi.org/10.1038/s41467-026-76976-5
3. https://doi.org/10.1016/j.mbm.2024.100097
4. https://doi.org/10.1016/j.biochi.2026.09.013
5. https://doi.org/10.1016/j.actbio.2022.12.014
6. https://doi.org/10.1038/s44222-025-00273-x

**Suggested citation:** CellVibe Research 001. *A Frequency Is Not a Cell Dose: The Cellular Exposure Gap in Acoustic and Vibrational Stimulation of 3D Cell Constructs.* The CellVibe Cellular Exposure Passport (CEP), version 0.1 — proposed reporting framework. Public research proposal, 25 December 2026.
