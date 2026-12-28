"""Unit tests for formatting helpers and severity ranking utilities."""

from utils.helpers import format_bytes, format_timestamp, format_value_preview, severity_rank, slugify, truncate_text


def test_formatting_utilities():
    assert format_bytes(None) == "0 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_timestamp("") == "—"
    assert "UTC" in format_timestamp("2026-12-28T10:00:00Z")
    assert slugify("  Prod Cluster 1! ") == "prod-cluster-1"


def test_value_preview_and_severity_rank():
    assert format_value_preview(None) == "null"
    assert format_value_preview(True) == "true"
    assert truncate_text("abcdefghij", max_len=5).endswith("…")
    assert severity_rank("critical") > severity_rank("high") > severity_rank("medium")


def test_save_text_as_config_file(tmp_path):
    from utils.file_handler import save_text_as_config_file

    saved = save_text_as_config_file("app:\n  debug: false\n", "yaml", "stage-test", tmp_path)
    assert saved["file_size"] > 0 and len(saved["checksum"]) == 64


def test_format_bytes_large_units():
    assert format_bytes(2 * 1024 * 1024) == "2.0 MB"
    assert format_bytes(3 * 1024 * 1024 * 1024) == "3.0 GB"
