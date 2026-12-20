# CellVibe public U251 GEO exploratory report

**Dataset source:** official NCBI GEO supplementary files retrieved by the CellVibe public-data validation workflow.  
**Analysis status:** exploratory sample QC and descriptive summaries only. No differential-expression tests, p-values, multiple-testing correction, pathway analysis or treatment-effect claims were generated.

- Real-data workflow: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50585711573
- Latest deterministic tests: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50585826098 (63 passed)
- Workflow artifacts: use the real-data workflow link above to download the JSON QC reports, download provenance and exploratory outputs.
- Analysis script: https://github.com/Prakash-codeMaker/Prakash-codeMaker/blob/main/cellvibe/scripts/explore_public_geo.py

## 1. GSE261187 — U251 bulk RNA-seq

The downloaded matrix contains 39,636 genes and 20 total sample columns; six U251 columns were selected using explicit matrix-title-to-GSM mappings. The associated paper states that the normalized gene-expression values were log2 counts per million (log2 CPM), so negative values are compatible with this scale.

**Source file:** `GSE261187_CPM.txt.gz`  
**SHA-256:** `09acbba07bf14e42e396b3dff625b03db05c682be2cac740cbad800b75c37e66`

| GSM | Matrix title | Group | Median log2 CPM | Mean log2 CPM | Negative fraction |
|---|---|---|---:|---:|---:|
| GSM8137104 | U251.DAC.2d | DAC, 2 days | -2.3270 | -0.0338 | 64.40% |
| GSM8137105 | U251.DAC.4d.3 | DAC, 4 days | -1.4384 | 0.1485 | 59.71% |
| GSM8137106 | U251.DAC.4d.2 | DAC, 4 days | -1.4918 | 0.1301 | 61.39% |
| GSM8137107 | U251.DAC.4d.1 | DAC, 4 days | -2.3270 | -0.0356 | 62.57% |
| GSM8137108 | U251.DMSO.2 | DMSO, 4 days | -2.3270 | 0.0133 | 63.69% |
| GSM8137109 | U251.DMSO.1 | DMSO, 4 days | -2.3270 | -0.0209 | 63.62% |

Group sizes are DAC 2-day n=1, DAC 4-day n=3 and DMSO 4-day n=2. The 2-day DAC sample has no listed matched 2-day DMSO sample.

### Sample correlations

Pearson correlations across 39,636 log2-CPM features range from **0.9095 to 0.9708**.

| GSM | 8137104 | 8137105 | 8137106 | 8137107 | 8137108 | 8137109 |
|---|---:|---:|---:|---:|---:|---:|
| GSM8137104 | 1.000 | 0.952 | 0.958 | 0.938 | 0.958 | 0.945 |
| GSM8137105 | 0.952 | 1.000 | 0.971 | 0.931 | 0.958 | 0.936 |
| GSM8137106 | 0.958 | 0.971 | 1.000 | 0.938 | 0.962 | 0.943 |
| GSM8137107 | 0.938 | 0.931 | 0.938 | 1.000 | 0.930 | 0.909 |
| GSM8137108 | 0.958 | 0.958 | 0.962 | 0.930 | 1.000 | 0.961 |
| GSM8137109 | 0.945 | 0.936 | 0.943 | 0.909 | 0.961 | 1.000 |

### PCA

PCA was computed using SVD of the sample-by-gene matrix after centering each gene across the six samples, without scaling genes to unit variance.

| Component | Explained variance |
|---|---:|
| PC1 | 35.59% |
| PC2 | 25.22% |
| PC3 | 16.82% |
| PC4 | 12.12% |
| PC5 | 10.25% |

The first two components account for **60.80%** of observed sample variation. This is a descriptive projection only; six samples with unbalanced groups do not support a robust treatment-separation claim.

Top variable features across the six samples include LNMICC, A2M-AS1, UMPS, MAGEB17 and TSIX. These are not called differentially expressed genes.

## 2. GSE290025 — baseline U-251 miRNA-seq

The downloaded matrix contains 746 miRNA features and four DMSO samples.

**Source file:** `GSE290025_miRseq_raw_read_counts.tsv.gz`  
**SHA-256:** `a8d385bc8756960b541655f51c48869db04ff61371c102432c4f0e417bb0d378`

| GSM | Matrix column | Observed features | Missing features | Fractional values |
|---|---|---:|---:|---:|
| GSM8804001 | M_Ctl_1 | 456 | 290 | 24 |
| GSM8804002 | M_Ctl_2 | 456 | 290 | 21 |
| GSM8804003 | M_Ctl_3 | 449 | 297 | 19 |
| GSM8804004 | M_Ctl_4 | 413 | 333 | 15 |

There are 1,210 missing cells out of 2,984 possible (40.55%). They were left missing, not changed to zero. There are 79 fractional values among 1,774 observed entries (4.45%).

The supplementary file says raw read counts, but the paper's Methods state that raw mature-miRNA counts were imported into edgeR and upper-quartile normalized. The public documentation does not establish whether the deposited table is before or after normalization or explain the fractional values; CellVibe therefore keeps the numeric scale unverified.

Pairwise-complete Spearman correlations range from **0.9755 to 0.9842**, using between 346 and 375 common observed features per pair.

Highest median observed numeric values (descriptive ranking only):

| Feature | Median observed matrix value | Samples observed |
|---|---:|---:|
| hsa-let-7a-5p | 2,900,781.833 | 4 |
| hsa-let-7b-5p | 2,512,035.500 | 4 |
| hsa-let-7i-5p | 1,140,789.500 | 4 |
| hsa-miR-125b-5p | 464,800.750 | 4 |
| hsa-let-7e-5p | 350,313.000 | 4 |
| hsa-let-7c-5p | 344,037.000 | 4 |
| hsa-miR-16-5p | 327,859.500 | 4 |
| hsa-let-7f-5p | 314,477.000 | 4 |
| hsa-miR-21-5p | 296,097.000 | 4 |
| hsa-miR-125a-5p | 282,211.500 | 4 |

These are rankings of the deposited numeric values, not asserted normalized abundance estimates. The top ten by median observed matrix value contain six Let-7 family features, matching in count the associated paper's statement that six of its ten most abundant U-251 miRNAs were Let-7 family members. Because the downloaded matrix's exact processing state remains unresolved, this is only a qualitative consistency check—not independent biological validation. The associated paper describes these as basal U-251 miRNA-seq samples; its radiation-response experiments use separate qRT-PCR and AGO2-RIP endpoints. No irradiated sequencing group appears in the currently visible GEO sample list.

## 3. Interpretation boundaries

- No differential-expression test or p-value was calculated for either dataset.
- GSE261187's 2-day group has one sample and no matched vehicle sample; 4-day groups are small.
- GSE290025 contains four baseline DMSO samples in the current GEO listing; it cannot provide an irradiated-versus-control sequencing contrast.
- These public RNA-seq results do not validate CellVibe acoustic, AFM or microscopy measurements and do not substitute for the five selected CellVibe U251 pilot recordings.
- No biological effect has been demonstrated by CellVibe.
