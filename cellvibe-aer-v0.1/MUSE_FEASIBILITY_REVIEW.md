# MUSE Laboratory fit review for CellVibe AER (25 December 2026)

## Why MUSE is the strongest first feasibility host to approach

The IIT Gandhinagar Medical Ultrasound Engineering (MUSE) Laboratory publishes a combination of acoustic instrumentation and shared institutional facilities that maps unusually well to CellVibe AER's **Phase A cell-free exposure-characterization pilot**.

This is a fit assessment based on publicly listed facilities, not confirmation of instrument availability, access approval, or a collaboration agreement.

## Publicly listed resources

| Resource | Publicly listed details | Possible relevance | Must confirm with the lab |
|---|---|---|---|
| High-frequency pulser/receiver | JSR Ultrasonic DPR 300; 0.1–50 MHz (-3 dB) bandwidth; pulse and gain ranges listed | Characterization of signals and receive chain | Current configuration, calibration, suitable drive/receive use, facility access |
| Research ultrasound platform | Verasonics Vantage-compatible linear array C5-2v; 128 elements; 0.508 mm pitch | Imaging / raw RF data for a suitable validated measurement method | System configuration, available software, frequency range, raw-data access |
| PVDF transducers | Precision Acoustics TS797, 20 MHz, 6 mm active element | Potential sensing/transducer component | Exact role, calibration, bandwidth and suitability for the intended measurement |
| Fibre-optic calibrated hydrophone | Precision Acoustics FOH_V2; 1–30 MHz; public page says “arriving soon” | Potential calibrated acoustic field measurement | **Critical:** whether now delivered, calibrated, certificate valid, measurement chain operational |
| Shared cell culture | Mammalian and microbiology cell-culture facilities | Later Phase B if agreed with biology PI | Approvals, availability, cell models and staff |
| Shared mechanical testing | Dynamic mechanical analyser (DMA) | Potential matrix mechanical characterization | Fixture compatibility, frequency/strain/temperature ranges; whether a rheometer is separately available |
| Shared HPC | High-performance computing facility | Later acoustic/viscoelastic forward modelling | Access rules, software and compute allocation |
| Fabrication | 3D printer, laser cutting and machine-shop facilities | Sample holder / phantom fixtures | Technical staff, permitted materials and turnaround |

Official facility source: https://labs.iitgn.ac.in/muselaboratory/?page_id=872

## Important equipment interpretation

- A listed 20 MHz PVDF transducer is not automatically a calibrated hydrophone. Do not use it as a traceable pressure sensor unless the lab confirms calibration, frequency response, active element characteristics and the applicable measurement procedure.
- The fibre-optic hydrophone is explicitly described on the public facilities page as “arriving soon”. Its current status must be confirmed directly.
- The DMA is not automatically equivalent to a rheometer for the intended hydrogel characterization. The lab should advise whether its fixtures and frequency/strain range are suitable, or identify a partner facility.
- Public availability of a facility listing does not guarantee access for an external student or independent project.

## Suggested Phase A feasibility meeting

Keep the first meeting to a cell-free sample and phantom workflow. Ask the lab to decide which measurements are realistic with its actual equipment:

1. Is the FOH_V2 fibre-optic hydrophone now on site, calibrated and available? Could a relevant calibration certificate and effective bandwidth be reviewed?
2. Which instrument and procedure would the lab use to measure the acoustic field at the sample boundary in the proposed geometry?
3. Can the Vantage system provide raw RF data suitable for a validated internal displacement or wave-field measurement, or would optical tracer/particle tracking be more realistic?
4. Does the lab have passive cavitation monitoring and calibrated temperature monitoring appropriate to the planned field and sample?
5. Can its DMA characterize the chosen collagen/fibrin gel, or is access to a rheometer / collaborating soft-matter laboratory needed?
6. Which sample holder, coupling geometry and phantom preparation workflow should be used?
7. What are the facility charges, staff time, safety review and access conditions for a feasibility pilot?

## Recommended scope if the lab is interested

**Stage 0 — instrument audit:** no biological samples and no new equipment purchases. Confirm calibration, field geometry, data acquisition and safety.

**Stage 1 — cell-free shakedown:** use one stable tissue-mimicking phantom or hydrogel geometry, then a small number of reproducible matrix batches. Record raw data, calibration references, temperature, relevant cavitation indicators, matrix mechanics and an appropriate displacement/deformation measure.

**Stage 2 — replication decision:** quantify repeatability and uncertainty across independent preparations and days. Only proceed if the measurement chain supports defensible comparisons.

**Stage 3 — biological extension:** only after Stage 2 and with a separate mechanobiology collaborator / host approval. One cell model, pre-specified readouts, sham and heat-matched controls.

## Potential complementary scientific roles

- MUSE / IIT Gandhinagar: first approach for biomedical ultrasound metrology and instrument feasibility.
- IISc Mechanobiologics Lab (Ajay Tijore): potential later biological/mechanostimulation discussion. Its group publicly lists current projects on ultrasound mechanostimulation, including stem-cell osteogenesis and acoustic modification of collagen hydrogel, making careful prior-art differentiation essential. https://tijorelab.com/people/
- IIT Bombay Biomechanical Elastography Lab (Tuhin Roy): potential modelling / inverse-problem collaborator; group works on ultrasound elastography, viscoelastic inversion and physics-informed biomechanics. https://www.bio.iitb.ac.in/~tuhinroy/

## Status and claims

No collaboration is agreed. No listed instrument is assumed available until confirmed in writing by the facility. CellVibe has not yet produced a validated acoustic dose metric, biological control protocol, cell-response result or predictive model. The proposed contribution remains an independently validated, uncertainty-aware exposure-to-response measurement and benchmarking workflow, if the experiments demonstrate value.

Prepared for technical scoping only. The institutional PI and facility staff must approve any experimental SOP, exposure settings, safety review and access.
