"""Direct unit tests for flattener, extra/missing/changed/type detectors."""

from comparator.changed_value_detector import ChangedValueDetector
from comparator.config_flattener import ConfigFlattener
from comparator.extra_key_detector import ExtraKeyDetector
from comparator.type_change_detector import TypeChangeDetector


def test_flattener_and_extra_key_detector():
    flat_a = ConfigFlattener.flatten({"app": {"name": "CW", "port": 8080}})
    flat_b = ConfigFlattener.flatten({"app": {"name": "CW", "port": "8080", "metrics": True}})
    assert flat_a["app.port"] == 8080
    extras = ExtraKeyDetector.detect(flat_a, flat_b, "Dev", "Prod")
    assert len(extras) == 1 and extras[0]["key_path"] == "app.metrics"


def test_changed_vs_type_change_split():
    a = {"app.port": 8080, "app.mode": "dev"}
    b = {"app.port": "8080", "app.mode": "prod"}
    assert len(ChangedValueDetector.detect(a, b, include_type_changes=False)) == 1
    assert len(TypeChangeDetector.detect(a, b)) == 1
