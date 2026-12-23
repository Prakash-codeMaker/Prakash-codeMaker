# Harvard Dataverse U251 NanoTracker: time-spaced sample audit

**Audit date:** 2026-12-20  
**Dataset:** [Optical Tweezers Force Spectroscopy Dataset of A549 and U251 Cells Across Chamber, Viscosity, and Cell-Cycle Conditions](https://doi.org/10.7910/DVN/G7ZSG7)  
**Dataset version:** 1  
**Initial audit workflow:** [GitHub Actions run 50662229841](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50662229841)  
**Repeat audit:** [GitHub Actions run 50662587486](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50662587486)  
**Audit artifact:** `cellvibe-u251-dataverse-sample-audit` (JSON QC summary; raw recordings are not included)

## Result

CellVibe downloaded, checksum-verified and parsed **10 additional public U251 NanoTracker exports** selected across the timestamp-sorted manifest. All 10 files passed the Dataverse byte-count and MD5 checks, all 10 parsed to exactly 1,500,000 numeric samples, and the parser emitted no warnings.

This increases the number of individually content-validated public U251 files from three to **13**. A second run of the capped validator selected the same ten IDs and reproduced the same per-file SHA-256 hashes and QC outcomes, providing a repeatability check. It is not a complete audit of the 403-file U251 collection.

| Check | Result |
|---|---:|
| Public U251 entries in manifest | 403 |
| Previously individually checked and excluded | 3 |
| Eligible entries after exclusions | 400 |
| New files selected | 10 |
| Total bytes downloaded in this batch | 1,582,907,620 (about 1.47 GiB) |
| Exact byte-count checks passed | 10 / 10 |
| Dataverse MD5 checks passed | 10 / 10 |
| Files parsed without warnings | 10 / 10 |
| Declared-versus-actual point-count mismatches | 0 |
| Failed files | 0 |

## Selection and validation method

1. Read the version-1 TSV manifest and retained only rows marked public (`restricted=false`).
2. Excluded file IDs `13106613`, `13106148` and `13106474`, which had already been individually examined.
3. Sorted the remaining 400 rows by filename, which contains an acquisition timestamp.
4. Selected 10 equally spaced positions from the first to the last row. This is a deterministic engineering-coverage sample, **not a randomized probability sample**.
5. Downloaded one file at a time. For each file, CellVibe verified the exact manifest byte count and Dataverse MD5 before parsing.
6. Streamed each verified file through `read_jpk_nanotracker_text`, recorded the local SHA-256, compared declared and actual point counts, and captured timing diagnostics and parser warnings.
7. Deleted each temporary raw download after its QC report was generated. Only the JSON report was uploaded as a GitHub Actions artifact.

## Per-file provenance and QC

All selected files contained 1,500,000 parsed rows, spanned 14.99999 seconds, had an estimated sampling rate of approximately 100 kHz, and produced no parser warnings.

| File ID | Filename | Bytes | Dataverse MD5 | CellVibe SHA-256 |
|---|---|---:|---|---|
| 13106266 | `force-save-2025.01.14-15.50.32.850.txt` | 147,195,542 | `720ac39d0efa0ce65e7ccb27025e40e1` | `e053b5aab0c3329281005af837011de51ae6489950bfdefca944bf9d473d1d88` |
| 13106346 | `force-save-2025.01.14-16.22.39.922.txt` | 146,974,080 | `6f050e7f3e17c754f07d58978cf61592` | `15c09838452ac1aebfffc567a071bdd8c89413f089000b2c509626e6a7d8d857` |
| 13106398 | `force-save-2025.01.14-17.10.30.822.txt` | 149,918,590 | `a2e3e455ba405698da7ee8abe17157b9` | `31ccd775008a585326da8e41c4c8326d79a80aef7de6f829d032d294d733cd77` |
| 13106537 | `force-save-2025.01.15-13.08.29.714.txt` | 149,155,803 | `5cf0f49677ca63045a17e4ef5a8306b3` | `97b7e40939dba9a89fd9a931ebf24098346d617e62d0cb92aa1cfa68b3e0d5d2` |
| 13106205 | `force-save-2025.01.15-15.15.24.143.txt` | 160,679,222 | `b638e5334742ac166b339ec2940eda90` | `8543992dfc7a9f762d669a2bba02f24d194fb2551ca515b0222ac8f976480347` |
| 13106930 | `force-save-2025.01.31-14.37.30.196.txt` | 166,370,103 | `118b17dba9234517ef0f4499c086acd3` | `77114ae1a3768db53a8dc39a79469d1abff1ac1762d617ba3a89581883b648c0` |
| 13106852 | `force-save-2025.01.31-18.16.01.576.txt` | 167,317,975 | `cf83227b6b7859ded8b48dd63090b618` | `622598c9fc1e03027dd37fc9391eae3637f4e73e108dfcaf322f85dbe68f9f61` |
| 13106838 | `force-save-2025.01.31-18.57.40.520.txt` | 165,265,802 | `6b9b84bcde478369fd33b8b67e3a2c3e` | `9d5e9cb89f3f1b44ef3823bc57a75131026b598e480b28e554a67f91270860fd` |
| 13106279 | `force-save-2025.01.31-19.44.17.866.txt` | 165,772,993 | `784b20fa034f3f5ccd42209b5bc7504b` | `68595357b6c78f4588927c279f1e27fc9a8dd53a5e932fbd23be1cd2411a09b4` |
| 13106653 | `force-save-2025.01.31-20.27.48.203.txt` | 164,257,510 | `444860061c9749ca4ebc3ea75cd0fcde` | `b9e939968ac41493296640274b2719fee1f2431496a8ad9c2f743fb2c2495d35` |

The timestamp names provide an engineering coverage axis only. They do not identify independent cells, biological replicates, acquisition sessions or experimental conditions.

## Scientific interpretation boundary

This audit establishes that the selected public files match the manifest checksums and byte counts and are structurally readable by the current CellVibe NanoTracker parser. It does **not**:

- validate the remaining 390 public U251 files;
- estimate how frequently truncated or malformed files occur in the collection;
- recover per-file biological replicate, cell, session, chamber or condition mappings;
- reproduce the 2026 paper's population-median spectrum or PLS-DA workflow;
- establish a cellular phenotype, a mechanical-integrity metric, an acoustic effect or a treatment response.

The 2026 public Dataverse cohort remains separate from the 2025 five-cell CVP study and from the private CellVibe pilot recordings. The 2025 original continuous force-time traces and matched bead controls are still required for a raw-signal reproduction of that study.

## Next validation milestone

Extend this process in bounded batches with a predeclared selection plan and author-provided sample/session mapping. Only after those mappings are available should CellVibe attempt group-aware cohort summaries or model reproduction.
