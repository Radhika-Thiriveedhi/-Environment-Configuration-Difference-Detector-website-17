"""Unit tests for MissingKeyDetector and ExtraKeyDetector."""

from comparator.extra_key_detector import ExtraKeyDetector
from comparator.missing_key_detector import MissingKeyDetector


def test_detect_missing_and_extra_keys():
    base_flat = {
        "database.host": "localhost",
        "database.pool_timeout": 15,
        "features.beta": True,
    }
    target_flat = {
        "database.host": "prod-db",
        "monitoring.sentry_dsn": "${SENTRY_DSN}",
    }

    missing = MissingKeyDetector.detect(base_flat, target_flat, "Dev", "Prod")
    extra = ExtraKeyDetector.detect(base_flat, target_flat, "Dev", "Prod")

    assert [item["key_path"] for item in missing] == ["database.pool_timeout", "features.beta"]
    assert all(item["status"] == "missing" for item in missing)
    assert [item["key_path"] for item in extra] == ["monitoring.sentry_dsn"]
    assert extra[0]["status"] == "extra"


def test_missing_key_detector_disjoint_sets():
    from comparator.missing_key_detector import MissingKeyDetector

    items = MissingKeyDetector.detect({"a.key": 1, "b.key": 2}, {"b.key": 2}, "Dev", "Prod")
    assert len(items) == 1 and items[0]["key_path"] == "a.key" and items[0]["target_type"] == "missing"


def test_missing_key_detector_identical_empty():
    from comparator.missing_key_detector import MissingKeyDetector

    assert MissingKeyDetector.detect({"x": 1}, {"x": 2}) == []
