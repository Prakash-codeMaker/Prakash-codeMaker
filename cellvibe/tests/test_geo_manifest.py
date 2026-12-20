from __future__ import annotations

from pathlib import Path

from cellvibe.transcriptomics.matrix import inspect_expression_matrix


def test_committed_gse261187_u251_manifest_matches_expected_groups(tmp_path):
    manifest = (
        Path(__file__).resolve().parents[1]
        / "examples"
        / "geo"
        / "GSE261187_U251_sample_metadata.tsv"
    )
    assert manifest.is_file()

    rows = manifest.read_text(encoding="utf-8").splitlines()
    header_fields = rows[0].split("\t")
    sample_rows = [dict(zip(header_fields, row.split("\t"))) for row in rows[1:]]
    sample_ids = [row["sample_id"] for row in sample_rows]
    matrix_columns = [row["matrix_column"] for row in sample_rows]
    header = "gene_id\t" + "\t".join(matrix_columns)
    values = "ENSG00000000001\t" + "\t".join("1.0" for _ in sample_ids)
    matrix = tmp_path / "synthetic_cpm.tsv"
    matrix.write_text(header + "\n" + values + "\n", encoding="utf-8")

    report = inspect_expression_matrix(
        matrix,
        data_kind="normalized_expression",
        sample_metadata_path=manifest,
        series_accession="GSE261187",
        organism="Homo sapiens",
        normalization_method="log2 counts per million (log2 CPM), as documented in the paper methods",
    )

    assert report["matrix"]["selected_sample_count"] == 6
    assert report["matrix"]["data_kind"] == "normalized_expression"
    assert report["matrix"]["normalization_method"].startswith("log2 counts per million")
    assert report["matrix"]["selected_sample_ids"] == sample_ids
    assert report["matrix"]["selected_matrix_columns"] == dict(
        zip(sample_ids, matrix_columns)
    )
    assert report["sample_metadata"]["group_counts"] == {
        "U251_DAC_2d": 1,
        "U251_DAC_4d": 3,
        "U251_DMSO_4d": 2,
    }
    assert len(report["input"]["sha256"]) == 64
    assert len(report["sample_metadata"]["sha256"]) == 64
    assert any("fewer than two samples" in item for item in report["warnings"])
    assert any("only two samples" in item for item in report["warnings"])


def test_committed_gse290025_manifest_is_dms0_only_raw_count_example(tmp_path):
    manifest = (
        Path(__file__).resolve().parents[1]
        / "examples"
        / "geo"
        / "GSE290025_U251_DMSO_sample_metadata.tsv"
    )
    assert manifest.is_file()

    rows = manifest.read_text(encoding="utf-8").splitlines()
    header_fields = rows[0].split("\t")
    sample_rows = [dict(zip(header_fields, row.split("\t"))) for row in rows[1:]]
    sample_ids = [row["sample_id"] for row in sample_rows]
    matrix_columns = [row["matrix_column"] for row in sample_rows]
    matrix = tmp_path / "synthetic_mirna_counts.tsv"
    matrix.write_text(
        "\t" + "\t".join(matrix_columns) + "\n"
        "hsa-miR-1\t10.333\t12.5\t9.25\t11.75\n",
        encoding="utf-8",
    )

    report = inspect_expression_matrix(
        matrix,
        data_kind="unverified_expression",
        sample_metadata_path=manifest,
        series_accession="GSE290025",
        organism="Homo sapiens",
    )

    assert report["matrix"]["selected_sample_count"] == 4
    assert report["sample_metadata"]["group_counts"] == {"U251_DMSO_only": 4}
    assert report["matrix"]["data_kind"] == "unverified_expression"
    assert report["matrix"]["fractional_value_count"] == 4
    assert report["matrix"]["selected_matrix_columns"] == dict(zip(sample_ids, matrix_columns))
    assert any("scale is unverified" in item for item in report["warnings"])
    assert any("blank header" in item for item in report["warnings"])
