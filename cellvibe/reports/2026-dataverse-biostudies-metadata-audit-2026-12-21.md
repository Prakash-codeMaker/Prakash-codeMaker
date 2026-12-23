# Harvard Dataverse U251 metadata and BioStudies supplement audit

**Audit date:** 2026-12-21  
**Dataset:** [Harvard Dataverse DVN/G7ZSG7](https://doi.org/10.7910/DVN/G7ZSG7), version 1  
**Associated 2026 paper:** Topham et al., *Single-cell vibration analysis for potential diagnostic applications*, DOI [10.1016/j.bpr.2026.100252](https://doi.org/10.1016/j.bpr.2026.100252)  
**Associated 2025 paper:** Al-Khaz’Aly et al., *A comprehensive method to analyze single-cell vibrations*, DOI [10.1016/j.bpj.2024.11.003](https://doi.org/10.1016/j.bpj.2024.11.003)

## 1. Dataverse API file metadata checked

The official Dataverse version-1 file-list API was retrieved:

`https://dataverse.harvard.edu/api/datasets/13097400/versions/1.0/files`

The API reports 894 dataset file entries. For the individual file records inspected in the response, the available fields include:
- filename / label;
- high-level directory label;
- file ID;
- byte size and MD5 checksum;
- whether the file is restricted;
- content type and a tabular-data flag;
- file description.

The entries use empty file descriptions, and the file listing exposes no per-file biological sample ID, cell ID, biological replicate, acquisition session/batch, or condition key. It therefore does not resolve the mapping needed for group-aware analysis.

This conclusion is deliberately scoped to the public dataset and file-list metadata inspected. It does not establish that no mapping exists in a separate author-held file, thesis appendix, institutional record, or unreleased deposit.

## 2. BioStudies package linked to the 2026 paper

The Europe PMC-linked BioStudies record is [S-EPMC12915227](https://www.ebi.ac.uk/biostudies/studies/S-EPMC12915227).

The official BioStudies API record and file listing report exactly two supporting files:
- `mmc1.pdf` — 753,825 bytes;
- `mmc2.pdf` — 3,390,744 bytes.

The record does not list a separate CSV/TSV sample manifest or per-record metadata file. The 2026 paper's data-availability statement points to the Harvard Dataverse dataset above. The BioStudies package is supplementary PDF material, not a second raw-recording repository.

## 3. Consequence for CellVibe

The 2026 cohort can continue to support file integrity checks and parser QC. It cannot yet support reliable biological-replicate-aware modelling from filename timestamps or directory labels alone.

CellVibe must not infer:
- that each file is a different biological cell or biological replicate;
- the number of independent sessions or experimental batches;
- per-file chamber, viscosity, cell-cycle, or treatment labels;
- cross-file cell identity from timestamp order.

The 2026 public cohort also remains separate from the 2025 five-cell U251/bead CVP study and from the private CellVibe pilot recordings.

## 4. Data-owner mapping template

A blank, data-owner-completable template is provided at [`references/harvard_dataverse_u251_context.template.tsv`](../references/harvard_dataverse_u251_context.template.tsv).

The template is intentionally header-only. It contains no inferred or fabricated labels. The author/data custodian should populate it from the laboratory acquisition log, sample sheet or original experiment records. Unknown values should remain blank or be explicitly marked as unknown by the data owner.

Minimum fields needed before cohort-level validation:
- one row per Dataverse file ID;
- biological sample / cell identity;
- biological replicate identity;
- acquisition session or batch;
- original condition label;
- the source record from which each mapping was derived.

## 5. Existing requests and current status

As of 2026-12-21, the existing requests already sent include:
- Ali Al-Khaz’Aly: per-file sample/cell/replicate/session/condition mapping for the 2026 Dataverse deposit, plus reconciliation of directory-count differences and short exports;
- Jared Topham: original 2025 U251 continuous force-time trace and corresponding bead-control trace;
- Matthias Amrein and Farshad Farshidfar: original 2025 Cell 1 force-time export and matching bead-control trace, or the correct institutional/repository access route;
- UCalgary PRISM Data: search for Topham's 2021 thesis, the 2025 raw-data deposit and any related restricted/embargoed repository record;
- UCalgary Open Scholarship: locate the 2021 CVP thesis record and lawful access status.

No substantive reply to these data-access requests was present in the mailbox check on 2026-12-21. These requests were sent recently; do not issue duplicate follow-ups immediately.

## 6. Exact next milestone

When the data owner or library responds:
1. obtain permanent repository identifiers and access status for both cited theses;
2. retrieve the mapping template populated by the custodian, or the original authoritative mapping file;
3. verify that every mapped Dataverse file ID exists in version 1 of DVN/G7ZSG7;
4. reconcile row counts and condition labels against the source paper and acquisition records;
5. only then design group-aware train/test splits or sample-level statistics.

Until then, continue only file-level QC and reproducible signal-processing tests. Do not claim biological replication or cohort validation.
