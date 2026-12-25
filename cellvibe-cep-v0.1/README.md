# CellVibe Research 001 — A Frequency Is Not a Cell Dose

**Public research proposal · CEP v0.1 · 25 December 2026**

A device setting is not a complete description of the mechanical exposure experienced by cells inside a three-dimensional construct.

**Existing public CellVibe research site:** [cellvibe-open-research.vercel.app](https://cellvibe-open-research.vercel.app). That site currently documents the U251/optical-tweezers integrity programme and its calibration limits. This CEP proposal is a separate proposed measurement/reporting layer; it has not yet been integrated into the live site.

CellVibe proposes the **Cellular Exposure Passport (CEP)**: a modality-aware reporting framework that links four evidence layers:

1. **Signal command** — what the controller asks the actuator to produce.
2. **Measured sample-boundary input** — what reaches the loaded specimen, with units, sensor location, calibration and uncertainty.
3. **Construct-scale field** — what is measured or modelled inside the 3D sample, with spatial resolution, validation and limitations.
4. **Biological response** — what the cells do, with donor, biological replicate, controls, assay timing and viability.

## Why this matters

A nominal frequency does not specify the displacement, acceleration, pressure, strain or other mechanical field inside a loaded 3D construct. Delivery hardware, coupling, sample loading, interfaces, geometry and matrix state can affect the transfer. Even comparable mechanical fields need not produce identical biological responses across donor-derived cell populations.

Published studies already establish acoustic assembly and stimulation, acoustic characterization of cell-laden hydrogels, calibrated vibration/strain modelling, geometry-dependent acoustic patterning and donor-variable responses. In addition, an active Heidelberg research programme (2026–2029) explicitly targets inverse design of acoustic force fields in collagen/fibrin ECM mimics to prescribe forces on cell-sized inclusions. This is a close overlap; CEP does **not** claim originality for cell-scale acoustic force-field design in viscoelastic ECM mimics. See [the novelty-boundary note](NOVELTY_BOUNDARY.md).

## What this is — and is not

CEP v0.1 is a **proposed open reporting template**, not a consensus standard, validated dosimetry method, or clinical protocol. The accompanying example visualisation uses arbitrary dimensionless transfer factors; it is not a physical or biological simulation.

This release reports **no new CellVibe wet-lab data**. It does not establish a validated CellVibe dose, causal mechanism, cell-fate programming capability, or therapeutic effect.

## Files in this release

- PUBLIC_BRIEF.md — rationale, proposed reporting layers, falsifiable test and open challenge.
- CEP.schema.json — JSON Schema Draft 2020-12 for validating records.
- cep_template.json — example record with intentionally unfilled values.
- cep_data_template.csv — sample-level flat table header.
- NOVELTY_BOUNDARY.md — explicit prior-art and active-project overlap assessment.
- INDEPENDENT_REVIEW.md — request for external technical critique.
- SOCIAL_LAUNCH_COPY.md — proposed announcement copy.
- LICENSE.md — licence for original framework material.

The updated seven-page PDF and editable Word brief, plus interactive HTML explainer source, are included in the downloadable release bundle linked from the conversation. The HTML source is not yet hosted as a separate interactive site.

## Open challenge

For acoustic or vibration studies in 3D cell constructs, publish the commanded signal, the measured input at the loaded sample boundary, the measured or modelled internal construct field, and the donor-aware biological response. Mark every value as commanded, measured, modelled, inferred or not collected. Report uncertainty and failed/null results.

Researchers in acoustics, quantitative ultrasound, soft-matter mechanics, mechanobiology and 3D cell culture are invited to critique the fields, identify omissions, and test whether CEP improves cross-study reproducibility. Please use [the independent review request](INDEPENDENT_REVIEW.md) to send structured feedback.

## Suggested citation

CellVibe Research 001. *A Frequency Is Not a Cell Dose: The Cellular Exposure Gap in Acoustic and Vibrational Stimulation of 3D Cell Constructs.* The CellVibe Cellular Exposure Passport (CEP), version 0.1 — proposed reporting framework. Public research proposal, 25 December 2026.

## References

1. Della Bella E, Daou F, Cianciosi A, et al. Control of human mesenchymal stromal cell gene expression levels by sound-guided assembly and stimulation. BMC Methods. 2026;3:15. DOI: https://doi.org/10.1186/s44330-026-00070-x
2. Xu Z, Li W, Xue X, et al. Acoustic cell patterning reveals geometry- and substrate-dependent vasculogenesis and human embryo model development. Nature Communications. 2026. DOI: https://doi.org/10.1038/s41467-026-76976-5
3. Regner AM, DeLeon M, Gibbons KD, et al. Increased deformations are dispensable for encapsulated cell mechanoresponse in engineered bone analogs mimicking aging bone marrow. Mechanobiology in Medicine. 2025;3:100097. DOI: https://doi.org/10.1016/j.mbm.2024.100097
4. Maldonado VV, Patel NH, Barnes CL, Samsonraj RM. Effects of low magnitude vibration on mesenchymal stem cell osteogenic potential and phenotype. Biochimie. Published online 23 September 2026. DOI: https://doi.org/10.1016/j.biochi.2026.09.013
5. Sebastian JA, Strohm EM, Chérin E, et al. High-frequency quantitative ultrasound for the assessment of the acoustic properties of engineered tissues in vitro. Acta Biomaterialia. 2023;157:288–296. DOI: https://doi.org/10.1016/j.actbio.2022.12.014
6. Johnson-Love O, Salmeron-Sanchez M, Reid S, et al. Vibration-based cell engineering. Nature Reviews Bioengineering. 2025;3:408–429. DOI: https://doi.org/10.1038/s44222-025-00273-x
7. Herzog R, Fischer P, Schwarz U. Inverse Design of Acoustic Force Fields in Visco-Elastic ECM Mimics. Heidelberg University / 3D Matter to Made Order, project description, September 2026–August 2029. https://scoop.iwr.uni-heidelberg.de/projects/acoustic-force-fields/

## Evidence boundary

This is a focused public research proposal, not an exhaustive systematic review. The proposed ACSC test remains falsifiable: if the internal field does not change after coupling, loading, geometry and boundary input are appropriately controlled, or if it does not explain response variation beyond donor and matrix context, the hypothesis must be weakened or rejected.
