# Validation and evidence levels

Every CellVibe component should declare its maturity and evidence scope.

| Level | Meaning |
|---|---|
| L0 — Implemented | Code exists; basic checks may be present. |
| L1 — Software verified | Synthetic fixtures, edge cases and repeatability tested. |
| L2 — Reference verified | Compared with traceable physical reference data or documented instrument exports. |
| L3 — Experimentally validated | Tested on documented biological experiments with suitable replication and controls. |
| L4 — Independently reproduced | Reproduced by independent laboratories. |
| L5 — Translationally evaluated | Evaluated for an explicit practical or clinical use case. |

A parser can be L2 while a biological classifier remains L0. Do not assign one maturity label to an entire project.

## Validation expectations

As appropriate to the method, document:
- calibration and uncertainty;
- noise and drift characterization;
- null and surrogate controls;
- blinded evaluation and prespecified exclusions;
- experimental units and replicate structure;
- dataset provenance and licensing;
- versioned parameters and exact software environment;
- independent replication status.

Passing software tests does not establish biological validity.
