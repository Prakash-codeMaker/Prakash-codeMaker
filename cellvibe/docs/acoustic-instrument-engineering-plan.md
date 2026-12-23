# CellVibe acoustic instrument — engineering readiness and build plan

**Status:** engineering planning document; not a validated design, operating procedure, or exposure protocol.  
**Scope:** non-clinical benchtop research instrumentation. This document does not authorize biological exposure, human/animal use, or therapeutic claims.

## 1. Mission and near-term product definition

CellVibe's first deliverable should be a **measurable, repeatable acoustic-exposure research instrument**, not a treatment device and not an uncalibrated signal generator attached to a transducer.

The first engineering objective is to make the following question answerable for every run:

> What acoustic field was delivered at the intended sample position, under what geometry and medium conditions, with what measurement uncertainty and temperature history?

The first release should prioritize:
- controlled and logged electrical drive;
- a mechanically repeatable transducer/sample fixture;
- acoustic field measurement at the sample plane using a suitably calibrated sensor;
- temperature monitoring during the run;
- interlocks, an emergency stop and a defined safe shutdown state;
- immutable raw measurement records, metadata and checksums;
- a clear separation between commanded settings and measured delivered output.

It should **not** initially promise a cellular mechanical-integrity score, a biological response predictor, a cancer-treatment effect, a clinical application, or a validated acoustic dose.

## 2. What the public evidence currently supports

### 2.1 Public U251 LIFU study

Li et al. reported a U251/LN229 glioma study in *Cancers* on 30 April 2026 (DOI: [10.3390/cancers18091445](https://doi.org/10.3390/cancers18091445)). The paper reports a LIFU system with average SPTA intensity of 1 W/cm², a 2 cm diameter transducer, 12.5 mm ± 15% focal length, 50% duty cycle and ultrasound coupling gel. Its accessible Methods section does not specify the operating frequency. The authors report downstream viability and molecular measurements; those are the authors' results, not CellVibe results.

Public expression data are available as [GSE314685](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314685). The six samples are described as three sham controls and three LIFU-exposed U251 samples. The current repository audit flags a metadata inconsistency: GEO sample records state "mm10", whereas the organism is Homo sapiens and the feature identifiers are human-style ENSG identifiers. The reference build needs author clarification before formal re-analysis.

**Engineering decision:** do not copy the reported 1 W/cm² / 40 s setting as a CellVibe operating point. The frequency is not specified in the accessible Methods, and intensity/duration alone are not a complete acoustic-field description. The paper is a literature and data reference only; it does not validate an equivalent CellVibe transducer, coupling arrangement, vessel, field, exposure or biological effect.

### 2.2 Relevant measurement standards

Use standards as engineering references and have a competent acoustics/metrology specialist determine which parts apply to the eventual operating band and apparatus. Do not claim certification or compliance merely because the design cites a standard.

- [IEC 62127-1:2022](https://webstore.iec.ch/en/publication/60227) covers use of calibrated hydrophones to measure and characterize medical ultrasonic fields in liquids. The IEC page lists a corrected version dated August 2026.
- [IEC 62127-2:2025](https://webstore.iec.ch/en/publication/68572) covers absolute and comparative hydrophone calibration for ultrasonic fields in water, in the stated 50 kHz–100 MHz range.
- [IEC 62127-3:2022 + AMD1:2026](https://webstore.iec.ch/en/publication/112380) covers relevant properties of hydrophones used for pulsed and continuous ultrasonic fields.
- [IEC 60565-1:2020](https://webstore.iec.ch/en/publication/32074) describes free-field hydrophone calibration methods up to 1 MHz; [IEC 60565-2:2019](https://webstore.iec.ch/en/publication/33276) covers low-frequency pressure calibration methods.
- [IEC 62555:2013](https://webstore.iec.ch/en/publication/7196) is specifically for high-intensity therapeutic ultrasound (HITU) power measurement. Do not treat it as automatically applicable to CellVibe; its scope and frequency limitations must be reviewed against the actual system.

The selected sensor, calibration range, measurement-chain bandwidth and uncertainty must match the actual waveform and target frequency. A nominal transducer centre frequency or a driver voltage is not a substitute for a calibrated acoustic measurement.

## 3. Proposed system architecture

Build a modular system with these independently testable blocks:

1. **Control and waveform source** — creates a commanded waveform and records the exact digital/analogue settings, software version and command timestamp.
2. **Drive electronics** — a commercially supported, appropriately rated driver/amplifier and matching network selected only after the transducer's electrical requirements are known. Log drive voltage/current or another suitable electrical monitor. Include current limiting and a hardware disable path.
3. **Transducer module** — identified by manufacturer, model, serial/lot, nominal bandwidth, electrical impedance data and mounting requirements. Do not assume the catalogue centre frequency is the in-situ acoustic output.
4. **Mechanical fixture and coupling** — fixes transducer, vessel and sample position with documented dimensions, material, orientation and coupling procedure. Design to minimize trapped air and run-to-run repositioning.
5. **Acoustic measurement chain** — a hydrophone or other method selected for the actual frequency/content and geometry, with traceable calibration, preamplifier, attenuator (if needed), digitizer and documented end-to-end frequency response. Record sensor active-element dimensions and location.
6. **Temperature measurement** — a sensor arrangement that measures the relevant medium/sample-adjacent temperature without materially changing the acoustic field. Record sensor position, response time and calibration status.
7. **Safety and interlocks** — enclosure, guarded moving/energized parts, emergency stop, hardware output inhibit, over-temperature shutdown and a clear power-off state. Use certified bench power equipment and qualified electrical review; do not improvise mains wiring.
8. **Acquisition and provenance** — synchronized capture of commanded drive, electrical monitor, acoustic sensor, temperature, trigger and run metadata. Preserve raw data; analysis products must be separate and versioned.

Keep the signal generator, driver, transducer, acoustic sensor and temperature sensor as separately replaceable modules. That makes it possible to isolate a failed component rather than rebuilding the whole instrument.

## 4. Stage-gated development

A stage may proceed only when its exit evidence is recorded. A failed gate is a valid result: fix the engineering issue before moving on.

### Gate 0 — freeze the requirements before buying components

Write and approve a one-page requirements sheet covering:
- scientific question and intended non-clinical use;
- candidate operating-frequency band and why it is relevant;
- intended waveform families and what parameters must be controllable;
- vessel/sample geometry and medium;
- measurement endpoints required at the sample position;
- acceptable temperature drift/rise and how it will be measured (limits to be set with the host lab and measurement specialist);
- target repeatability and measurement uncertainty (numerical acceptance limits to be set before testing);
- electrical, acoustic, thermal and mechanical safety requirements;
- data fields, retention, access and privacy controls.

**Exit evidence:** signed-off requirements, block diagram, interface table, preliminary risk assessment, measurement plan and supplier-quote list. No acoustic hardware purchase should be made before the operating band and calibration approach are selected.

### Gate 1 — electrical-only subsystem verification

Test the controller, waveform source, driver and logging with a suitable dummy electrical load or manufacturer-approved test arrangement. No acoustic transducer emission is needed at this gate.

Verify:
- commanded versus recorded waveform settings;
- amplitude/frequency/timing accuracy within declared instrument specifications;
- drive output stability under the intended electrical load envelope;
- electrical monitoring and data synchronization;
- hardware disable, emergency stop and fault-state behaviour;
- enclosure, grounding, current limiting and thermal management.

**Exit evidence:** electrical test report, scope captures, calibration status of electrical instruments, fault-injection checklist and passing interlock results.

### Gate 2 — acoustic measurement-chain qualification

Only after the intended frequency band, transducer and geometry are selected, commission a calibrated measurement chain with a qualified acoustics laboratory or metrology provider.

Verify:
- hydrophone calibration validity over the relevant frequency range;
- sensor active-element size and suitability relative to the field/focal region;
- complete measurement-chain frequency response and gain;
- digitizer bandwidth, sampling, dynamic range and anti-aliasing;
- sensor alignment and position registration;
- measurement repeatability and uncertainty;
- reflected-field and fixture effects in the actual test geometry.

A water-tank characterization is a useful controlled starting point but does not by itself prove the field in the final vessel, coupling layer or culture medium. Re-characterize the actual assembly and record differences.

**Exit evidence:** calibration certificates, measurement-chain response, field-map dataset, uncertainty budget, geometry drawings and a repeatability report.

### Gate 3 — non-biological fixture and thermal validation

Use a non-biological test medium/phantom selected with the host laboratory and a relevant acoustics specialist. Do not use cells at this stage.

Verify:
- assembly repeatability after removal/reinstallation;
- spatial field variation over the intended sample area;
- run-to-run acoustic-output stability;
- temperature time series at the sample-relevant location;
- coupling consistency and visible bubble/air-gap checks;
- drift, sensor perturbation and shutdown response;
- raw-data integrity and automatic report generation.

Set numerical tolerances from the requirements, calibration uncertainty and intended experimental endpoint; do not choose thresholds after seeing results.

**Exit evidence:** repeated independent setup/run records, pass/fail table against frozen requirements, thermal report, deviation log and updated risk assessment.

### Gate 4 — independent technical review and biological-study readiness

Before any cell exposure:
- obtain a written technical review from an experienced ultrasound/acoustics or biomedical-instrumentation investigator;
- have a qualified cell-biology collaborator define the biological question, controls, randomization/blinding, independent biological replicates and analysis plan;
- determine all institutional biosafety, ethics, facility and cell-line provenance requirements;
- pre-register the primary endpoint, exclusion rules and analysis plan internally before collecting outcome data;
- document how sham handling and temperature-matched controls will be implemented;
- approve the complete protocol through the host institution's applicable process.

CellVibe must not set an exposure regimen by copying a literature number. The host investigators must select scientifically justified conditions after the instrument is characterized and the exact biological protocol is reviewed.

**Exit evidence:** written approvals/permissions where required, approved protocol, trained operator record and signed technical/biological readiness checklist.

### Gate 5 — limited, institution-hosted pilot

Any biological pilot should be conducted only by or under the responsibility of the qualified host laboratory, using its approved protocol and facilities. Preserve independent biological replicates and sham controls; report all attempted runs and exclusions. Keep engineering failures separate from biological outcomes.

**Exit evidence:** complete provenance package, engineering run QC, biological assay QC, statistical report consistent with the prespecified design, and an independent interpretation. A null or adverse result must be reported rather than optimized away.

## 5. Data model — every run must be reconstructable

Extend the existing recording_metadata.template.json and experiment workspace only when needed; do not create a second competing metadata system.

Each run should reference:
- immutable run ID, blinded sample/phantom code and study ID;
- operator, date/time, instrument/software/firmware versions;
- transducer ID and its datasheet/inspection record;
- drive waveform command and measured electrical monitor;
- acoustic sensor ID, calibration file/date/range and preamplifier/digitizer chain;
- measured acoustic signal in native units and any conversion/calibration applied;
- geometry, fixture revision, vessel, medium/couplant and sample-position coordinates;
- temperature sensor ID/location/calibration and full temperature time series;
- trigger alignment, sample rates, dropouts, fault states and run deviations;
- raw-file SHA-256 checksums, configuration hash, analysis version and report checksum.

Never overwrite raw acquisition files. Do not infer pressure, intensity, dose, cavitation or biological response from a voltage trace without the required calibration and physical assumptions. Store commanded settings and measured values as different fields.

## 6. Risk register

| Risk | Why it matters | Required control/evidence |
|---|---|---|
| Unknown operating frequency or bandwidth | Sensor, transducer and sampling chain may be unsuitable | Freeze frequency requirements; verify actual output with calibrated measurement |
| Hydrophone mismatch or calibration gap | Acoustic values can be biased or invalid | Calibration appropriate to frequency/content; document bandwidth, active-element size and uncertainty |
| Reflections/standing waves | Sample-position field can differ from nominal/focal assumptions | Characterize actual vessel/medium/fixture; map spatial variation |
| Heating | Biological effects can be thermal rather than the intended mechanical stimulus | Log temperature at relevant positions; predefine a thermal acceptance envelope with host |
| Coupling bubbles/air gaps | Large run-to-run differences in transmission | Controlled fixture/coupling method; inspection and repeatability tests |
| Transducer/driver overheating | Drift or hardware failure | Manufacturer operating envelope, thermal monitoring, fault shutdown |
| Fixture repositioning error | Changes sample exposure geometry | Mechanical datums, documented coordinates, repeated assembly test |
| Calibration/metadata loss | Results cannot be reproduced or audited | Immutable raw files, checksums, calibration records and versioned reports |
| Premature biological claims | Misrepresents evidence and damages credibility | Strict gates, sham controls, independent biological review and calibrated public claims |

## 7. Procurement sequence — quote first, purchase only after Gate 0

Request comparable written quotes for categories, not random components:

1. waveform source/controller with external reference/trigger and documented output characteristics;
2. driver/amplifier compatible with the selected transducer and an approved dummy-load test method;
3. candidate transducers with datasheets, impedance response, mounting and thermal limits;
4. calibrated hydrophone and preamplifier with calibration covering the selected band, or a qualified external measurement service;
5. digitizer/oscilloscope with sufficient bandwidth and documented input range;
6. temperature measurement system with suitable response and calibration;
7. precision sample fixture, positioning stage and vessel/coupling consumables;
8. enclosure, emergency stop, interlock and certified power components.

The lowest purchase price is not the correct optimization target. Compare total cost of ownership, calibration traceability, serviceability, integration support, lead time and whether a vendor can provide the evidence needed at Gate 2. Use a qualified lab's measurement service before buying expensive calibration equipment if that gives a faster and more reliable first result.

No component model, frequency, drive voltage, pressure, intensity or acoustic dose is selected in this document. Those values depend on the frozen requirements, transducer and calibrated measurement chain.

## 8. Immediate execution checklist

1. Produce the Gate 0 requirements sheet and a measured-versus-commanded parameter table.
2. Ask the existing scientific contacts for a technical reviewer specifically in ultrasound/acoustics measurement, not only a general cell-biology mentor.
3. Obtain the actual instrument-export header and acquisition metadata for the five selected CellVibe U251 pilot recordings; keep raw files unchanged and private.
4. Request a written clarification from the GSE314685 corresponding author on operating frequency and the GEO reference-assembly annotation before treating that study as a reproducible benchmark.
5. Obtain at least two comparable quotes for the calibration/measurement route and one external-lab service option before any spend.
6. Implement the run metadata fields and validation tests in CellVibe software only after the engineering requirements define them.

## 9. Decision rule

**Build the evidence chain before building the biological claim.** The first success is not that the transducer emits sound. It is that CellVibe can show, with traceable measurements and known uncertainty, what it delivered at a repeatable sample position, how temperature behaved, and whether the result repeated after the apparatus was reassembled.

If the project cannot measure its acoustic output, it is not ready for biological claims. If it cannot repeat its field and temperature profile, it is not ready for biological experiments. If the biological result is null, adverse or ambiguous, it must be reported honestly.

---

## References

1. Li M, et al. *Piezo1-ATF3-PPP1r15a Axis Transduces Mechanical Stress into Apoptosis in Glioma Under Low-Intensity Focused Ultrasound*. Cancers. 2026;18(9):1445. [doi:10.3390/cancers18091445](https://doi.org/10.3390/cancers18091445).
2. NCBI GEO. [GSE314685](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314685).
3. IEC. [IEC 62127-1:2022](https://webstore.iec.ch/en/publication/60227).
4. IEC. [IEC 62127-2:2025](https://webstore.iec.ch/en/publication/68572).
5. IEC. [IEC 62127-3:2022 + AMD1:2026](https://webstore.iec.ch/en/publication/112380).
6. IEC. [IEC 60565-1:2020](https://webstore.iec.ch/en/publication/32074) and [IEC 60565-2:2019](https://webstore.iec.ch/en/publication/33276).
7. IEC. [IEC 62555:2013](https://webstore.iec.ch/en/publication/7196).
