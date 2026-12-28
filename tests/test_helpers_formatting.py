"""Unit tests for formatting helpers and severity ranking utilities."""

from utils.helpers import format_bytes, format_timestamp, format_value_preview, severity_rank, slugify, truncate_text


def test_formatting_utilities():
    assert format_bytes(None) == "0 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_timestamp("") == "—"
    assert "UTC" in format_timestamp("2026-12-28T10:00:00Z")
    assert slugify("  Prod Cluster 1! ") == "prod-cluster-1"
