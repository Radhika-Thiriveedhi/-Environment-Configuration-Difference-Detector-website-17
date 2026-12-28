"""Unit tests for ConfigComparator, TypeChangeDetector, and ComparisonEngine."""

from pathlib import Path

from comparator.comparison_engine import ComparisonEngine
from comparator.config_comparator import ConfigComparator


def test_comparator_detects_all_diff_categories():
    base = {
        "app": {"debug": True, "port": 5000, "name": "OrderFlow"},
        "database": {"host": "localhost", "pool_timeout": 15},
    }
    target = {
        "app": {"debug": False, "port": "5000", "name": "OrderFlow"},
        "database": {"host": "prod-db.internal"},
        "monitoring": {"enabled": True},
    }

    result = ConfigComparator.compare(base, target, base_label="Dev", target_label="Prod")
    summary = result["summary"]

    assert summary["missing_count"] == 1
    assert summary["changed_count"] == 2
    assert summary["extra_count"] == 1
    assert summary["type_change_count"] == 1
    assert summary["unchanged_count"] == 1
    assert result["type_changes"][0]["key_path"] == "app.port"
    assert result["type_changes"][0]["base_type"] == "int"
    assert result["type_changes"][0]["target_type"] == "str"
    assert result["nested_diff"]["engine"] == "deepdiff"


def test_cross_format_sample_comparison():
    samples_dir = Path(__file__).resolve().parent.parent / "sample_data"
    result = ComparisonEngine.compare_files(
        samples_dir / "development.json",
        samples_dir / "production.yaml",
    )
    assert result["base_format"] == "json"
    assert result["target_format"] == "yaml"
    assert result["summary"]["total_differences"] > 0
    assert "security" in result["section_breakdown"]
