# U251 public SRA run discovery

Source: NCBI GEO sample records resolved to SRA experiments, then to ENA read-run records.
Discovery workflow: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/50587129961

## Scope

- 16 GEO samples resolved to 16 SRA experiments and 16 run accessions.
- 28 FASTQ files are listed in ENA metadata.
- Estimated compressed FASTQ payload: **71,520,565,167 bytes (66.609 GiB)**.
- No FASTQ files were downloaded by this discovery workflow.

| Series | Experiment | Samples | Compressed FASTQ |
|---|---|---:|---:|
| GSE261187 | U251 decitabine / vehicle bulk RNA-seq | 6 | 47.246 GiB |
| GSE290025 | Baseline U251 miRNA-seq | 4 | 3.090 GiB |
| GSE314685 | U251 sham / LIFU RNA-seq | 6 | 16.274 GiB |
| **Total** | | **16** | **66.609 GiB** |

## Run layout

- GSE261187: six paired-end RNA-Seq runs.
- GSE290025: four single-end miRNA-Seq runs.
- GSE314685: six paired-end RNA-Seq runs.

The TSV includes SRX, SRR, BioSample, scientific name, library layout, base/read counts, FASTQ URLs, MD5 checksums and FASTQ byte sizes. The fastq_total_gib field is computed from ENA fastq_bytes.

## Raw-read processing boundaries

1. GSE261187 sample records specify GRCh38, HISAT2, Picard duplicate removal and HTSeq gene-level counts. Reproducing its published matrix still requires exact reference FASTA/GTF versions, alignment parameters, duplicate-removal settings and normalization steps.
2. GSE290025 has a manageable raw-read footprint (about 3.09 GiB compressed), but the article describes Trimmomatic, miRDeep2/Bowtie and edgeR upper-quartile normalization. The deposited matrix's exact processing state remains unresolved.
3. GSE314685 reports human U251 cells and ENA scientific name Homo sapiens, but GEO sample pages also list Assembly: mm10. This is a species/reference-build inconsistency that must be resolved before interpreting the counts as human gene-level expression. The run table alone does not resolve it.

The complete FASTQ set is too large for a typical ephemeral CI runner. Downloads should be run on storage-backed compute with checksum validation. No CellVibe pilot recording was part of this SRA retrieval.
