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


def test_nested_section_breakdown_totals():
    from comparator.config_comparator import ConfigComparator

    res = ConfigComparator.compare({"db": {"host": "a"}, "api": {"rate": 10}}, {"db": {"host": "b"}})
    assert res["section_breakdown"]["db"]["changed"] == 1
    assert res["section_breakdown"]["api"]["missing"] == 1


def test_normalizer_key_transforms():
    from comparator.config_normalizer import ConfigNormalizer

    out = ConfigNormalizer.normalize({"AppConfig": {"maxRetries": 3, "api-url": " https://cw.local "}}, normalize_keys=True, trim_strings=True)
    assert out["app_config"]["max_retries"] == 3
    assert out["app_config"]["api_url"] == "https://cw.local"


def test_canonical_type_bool_vs_int():
    from comparator.config_normalizer import canonical_type_name

    assert canonical_type_name(True) == "bool"
    assert canonical_type_name(1) == "int"
    assert canonical_type_name(None) == "null"


def test_nested_config_comparator_direct():
    from comparator.nested_config_comparator import NestedConfigComparator

    res = NestedConfigComparator.compare({"auth": {"ttl": 60}}, {"auth": {"ttl": 120}})
    assert res["engine"] == "deepdiff"


def test_section_breakdown_zero_on_match():
    from comparator.nested_config_comparator import NestedConfigComparator

    assert NestedConfigComparator.build_section_breakdown([], [], [], []) == {}


def test_flattener_preserves_lists_and_bools():
    flat = ConfigFlattener.flatten({"cors": {"origins": ["https://cw.local"], "enabled": False}, "empty": None})
    assert flat["cors.origins"] == ["https://cw.local"]
    assert flat["cors.enabled"] is False
    assert flat["empty"] is None


def test_comparator_labels_preserved():
    from comparator.config_comparator import ConfigComparator

    res = ConfigComparator.compare({"a": 1}, {"a": 2}, base_label="Alpha", target_label="Beta")
    assert res["base_label"] == "Alpha" and res["target_label"] == "Beta"
