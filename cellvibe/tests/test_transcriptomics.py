from __future__ import annotations

import gzip
import json

import pytest

from cellvibe.transcriptomics.matrix import (
    TranscriptomicsValidationError,
    inspect_expression_matrix,
)


def write_tsv(path, text):
    path.write_text(text, encoding="utf-8")


def test_inspects_normalized_expression_matrix_with_sample_subset(tmp_path):
    matrix = tmp_path / "expression.tsv"
    write_tsv(
        matrix,
        "gene_id\tGSM1\tGSM2\tGSM3\n"
        "ENSG000001\t1.2\t0\t2.4\n"
        "ENSG000002\t5.0\t3.0\t1.0\n",
    )
    metadata = tmp_path / "samples.tsv"
    write_tsv(
        metadata,
        "sample_id\tgroup\tcell_line\n"
        "GSM1\tcontrol\tU-251MG\n"
        "GSM2\ttreated\tU-251MG\n",
    )

    report = inspect_expression_matrix(
        matrix,
        data_kind="normalized_expression",
        sample_metadata_path=metadata,
        series_accession="GSE_TEST",
        organism="Homo sapiens",
    )

    assert report["matrix"]["feature_count"] == 2
    assert report["matrix"]["matrix_sample_count"] == 3
    assert report["matrix"]["selected_sample_count"] == 2
    assert report["matrix"]["selected_sample_ids"] == ["GSM1", "GSM2"]
    assert report["matrix"]["unannotated_matrix_samples"] == ["GSM3"]
    assert report["sample_metadata"]["group_counts"] == {"control": 1, "treated": 1}
    assert report["input"]["series_accession"] == "GSE_TEST"
    assert report["scope"]["differential_expression_performed"] is False
    assert any("fewer than two samples" in item for item in report["warnings"])


def test_supports_gzip_compressed_raw_integer_counts(tmp_path):
    matrix = tmp_path / "counts.tsv.gz"
    with gzip.open(matrix, "wt", encoding="utf-8", newline="") as handle:
        handle.write("gene_id\tS1\tS2\nG1\t0\t2\nG2\t4\t6\n")

    report = inspect_expression_matrix(matrix, data_kind="raw_counts")

    assert report["matrix"]["feature_count"] == 2
    assert report["matrix"]["sample_totals"] == {"S1": 4.0, "S2": 8.0}


def test_supports_geo_series_matrix_table_markers(tmp_path):
    matrix = tmp_path / "series_matrix.txt"
    write_tsv(
        matrix,
        "!Series_title = Example GEO matrix\n"
        "!series_matrix_table_begin\n"
        "ID_REF\tGSM10\tGSM11\n"
        "geneA\t1.0\t2.0\n"
        "geneB\t3.0\t4.0\n"
        "!series_matrix_table_end\n",
    )

    report = inspect_expression_matrix(matrix, data_kind="normalized_expression")

    assert report["matrix"]["feature_id_column"] == "ID_REF"
    assert report["matrix"]["selected_sample_ids"] == ["GSM10", "GSM11"]
    assert report["matrix"]["feature_count"] == 2


def test_raw_counts_reject_fractional_values(tmp_path):
    matrix = tmp_path / "bad_counts.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t1.5\n")

    with pytest.raises(TranscriptomicsValidationError, match="integer-valued"):
        inspect_expression_matrix(matrix, data_kind="raw_counts")


def test_estimated_counts_allow_fractional_values(tmp_path):
    matrix = tmp_path / "estimated.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t1.5\n")

    report = inspect_expression_matrix(matrix, data_kind="estimated_counts")

    assert report["matrix"]["maximum_value"] == pytest.approx(1.5)
    assert any("Estimated counts may be fractional" in item for item in report["warnings"])


def test_missing_metadata_sample_is_rejected(tmp_path):
    matrix = tmp_path / "matrix.tsv"
    metadata = tmp_path / "metadata.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t2\n")
    write_tsv(metadata, "sample_id\tgroup\nS2\tcontrol\n")

    with pytest.raises(TranscriptomicsValidationError, match="absent from the matrix"):
        inspect_expression_matrix(
            matrix,
            data_kind="normalized_expression",
            sample_metadata_path=metadata,
        )


def test_duplicate_gene_ids_are_rejected(tmp_path):
    matrix = tmp_path / "matrix.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t2\nG1\t3\n")

    with pytest.raises(TranscriptomicsValidationError, match="duplicate feature ID"):
        inspect_expression_matrix(matrix, data_kind="normalized_expression")


def test_duplicate_metadata_sample_ids_are_rejected(tmp_path):
    matrix = tmp_path / "matrix.tsv"
    metadata = tmp_path / "metadata.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t2\n")
    write_tsv(metadata, "sample_id\tgroup\nS1\ta\nS1\tb\n")

    with pytest.raises(TranscriptomicsValidationError, match="Duplicate sample_id"):
        inspect_expression_matrix(
            matrix,
            data_kind="normalized_expression",
            sample_metadata_path=metadata,
        )


def test_negative_values_are_allowed_only_for_non_count_expression_scales(tmp_path):
    matrix = tmp_path / "negative.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t-1.25\n")

    report = inspect_expression_matrix(matrix, data_kind="normalized_expression")
    assert report["matrix"]["negative_value_count"] == 1
    assert any("Negative values were observed" in item for item in report["warnings"])

    with pytest.raises(TranscriptomicsValidationError, match="non-negative"):
        inspect_expression_matrix(matrix, data_kind="raw_counts")

    with pytest.raises(TranscriptomicsValidationError, match="non-negative"):
        inspect_expression_matrix(matrix, data_kind="estimated_counts")

    matrix.write_text("gene_id\tS1\nG1\tNaN\n", encoding="utf-8")
    with pytest.raises(TranscriptomicsValidationError, match="finite"):
        inspect_expression_matrix(matrix, data_kind="normalized_expression")


def test_unverified_expression_preserves_fractional_and_negative_values(tmp_path):
    matrix = tmp_path / "unknown_scale.tsv"
    write_tsv(matrix, "feature_id\tS1\nmiR-1\t-0.25\nmiR-2\t1.333\n")

    report = inspect_expression_matrix(matrix, data_kind="unverified_expression")

    assert report["matrix"]["negative_value_count"] == 1
    assert report["matrix"]["fractional_value_count"] == 2
    assert report["matrix"]["minimum_value"] == pytest.approx(-0.25)
    assert any("scale is unverified" in item for item in report["warnings"])


def test_blank_first_header_is_labelled_feature_id_with_warning(tmp_path):
    matrix = tmp_path / "blank_feature_header.tsv"
    write_tsv(matrix, "\tS1\nfeature_A\t3\n")

    report = inspect_expression_matrix(matrix, data_kind="raw_counts")

    assert report["matrix"]["feature_id_column"] == "feature_id"
    assert any("blank header" in item for item in report["warnings"])


def test_metadata_requires_sample_id(tmp_path):
    matrix = tmp_path / "matrix.tsv"
    metadata = tmp_path / "metadata.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t2\n")
    write_tsv(metadata, "accession\tgroup\nS1\tcontrol\n")

    with pytest.raises(TranscriptomicsValidationError, match="sample_id"):
        inspect_expression_matrix(
            matrix,
            data_kind="normalized_expression",
            sample_metadata_path=metadata,
        )


def test_requires_explicit_matrix_data_kind(tmp_path):
    matrix = tmp_path / "matrix.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t2\n")

    with pytest.raises(TranscriptomicsValidationError, match="data_kind"):
        inspect_expression_matrix(matrix, data_kind="unknown")


def test_expression_report_is_json_serialisable(tmp_path):
    matrix = tmp_path / "matrix.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t0.5\n")

    report = inspect_expression_matrix(matrix, data_kind="normalized_expression")
    json.dumps(report)


def test_explicit_matrix_column_mapping_preserves_sample_accession(tmp_path):
    matrix = tmp_path / "expression.tsv"
    write_tsv(
        matrix,
        "gene_id\tU251.DAC.2d\tU251.DMSO.1\n"
        "ENSG000001\t1.2\t0.8\n",
    )
    metadata = tmp_path / "samples.tsv"
    write_tsv(
        metadata,
        "sample_id\tmatrix_column\tgroup\n"
        "GSM8137104\tU251.DAC.2d\tDAC\n"
        "GSM8137109\tU251.DMSO.1\tDMSO\n",
    )

    report = inspect_expression_matrix(
        matrix,
        data_kind="normalized_expression",
        sample_metadata_path=metadata,
    )

    assert report["matrix"]["selected_sample_ids"] == [
        "GSM8137104",
        "GSM8137109",
    ]
    assert report["matrix"]["selected_matrix_columns"] == {
        "GSM8137104": "U251.DAC.2d",
        "GSM8137109": "U251.DMSO.1",
    }


def test_blank_value_skip_policy_reports_missing_without_zero_imputation(tmp_path):
    matrix = tmp_path / "sparse.tsv"
    write_tsv(matrix, "feature_id\tS1\tS2\nmiR-1\t10\t\nmiR-2\t\t5\n")

    report = inspect_expression_matrix(
        matrix,
        data_kind="unverified_expression",
        blank_value_policy="skip",
    )

    assert report["matrix"]["missing_value_count"] == 2
    assert report["matrix"]["imputed_zero_count"] == 0
    assert report["matrix"]["blank_value_policy"] == "skip"
    assert report["matrix"]["sample_totals"] == {"S1": 10.0, "S2": 5.0}
    assert report["matrix"]["per_sample_qc"]["S1"]["observed_value_count"] == 1
    assert report["matrix"]["per_sample_qc"]["S1"]["missing_value_count"] == 1
    assert report["matrix"]["per_sample_qc"]["S2"]["observed_value_count"] == 1
    assert report["matrix"]["sample_totals_semantics"].startswith("Descriptive sums")
    assert any("were skipped, not treated as zero" in item for item in report["warnings"])


def test_blank_value_zero_policy_is_explicit_and_reported(tmp_path):
    matrix = tmp_path / "sparse.tsv"
    write_tsv(matrix, "feature_id\tS1\nmiR-1\t\n")

    report = inspect_expression_matrix(
        matrix,
        data_kind="unverified_expression",
        blank_value_policy="zero",
    )

    assert report["matrix"]["missing_value_count"] == 1
    assert report["matrix"]["imputed_zero_count"] == 1
    assert report["matrix"]["sample_totals"] == {"S1": 0.0}
    assert report["matrix"]["per_sample_qc"]["S1"]["missing_value_count"] == 1
    assert report["matrix"]["per_sample_qc"]["S1"]["imputed_zero_count"] == 1
    assert any("explicitly filled with zero" in item for item in report["warnings"])


def test_documented_log2_cpm_allows_negative_values_with_scale_warning(tmp_path):
    matrix = tmp_path / "log2_cpm.tsv"
    write_tsv(matrix, "gene_id\tS1\tS2\nG1\t-2.3\t1.7\n")

    report = inspect_expression_matrix(
        matrix,
        data_kind="normalized_expression",
        normalization_method="log2 counts per million (log2 CPM)",
    )

    assert report["matrix"]["minimum_value"] == pytest.approx(-2.3)
    assert report["matrix"]["normalization_method"] == "log2 counts per million (log2 CPM)"
    assert any("Negative values are compatible with a documented log2-transformed" in item for item in report["warnings"])
    assert not any("verify that the documented normalized scale permits negative values" in item for item in report["warnings"])


def test_normalization_method_is_restricted_to_normalized_expression(tmp_path):
    matrix = tmp_path / "counts.tsv"
    write_tsv(matrix, "gene_id\tS1\nG1\t5\n")

    with pytest.raises(TranscriptomicsValidationError, match="only when data_kind"):
        inspect_expression_matrix(
            matrix,
            data_kind="raw_counts",
            normalization_method="log2 CPM",
        )
