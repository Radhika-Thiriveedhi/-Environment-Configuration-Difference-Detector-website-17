"""Unit tests for ConfigNormalizer and ConfigFlattener."""

from comparator.config_flattener import ConfigFlattener
from comparator.config_normalizer import ConfigNormalizer


def test_normalizer_sorts_keys_and_normalizes_camel_case():
    raw = {
        "DatabaseConfig": {"poolSize": 20, "HostName": "db.internal"},
        "appMode": " production ",
    }
    norm = ConfigNormalizer.normalize(raw, normalize_keys=True, trim_strings=True)
    assert list(norm.keys()) == ["app_mode", "database_config"]
    assert norm["app_mode"] == "production"
    assert norm["database_config"] == {"host_name": "db.internal", "pool_size": 20}


def test_flattener_and_unflattener_round_trip():
    nested = {"app": {"port": 8080, "debug": False}, "security": {"cors": ["*"]}}
    flat = ConfigFlattener.flatten(nested)
    assert flat == {"app.port": 8080, "app.debug": False, "security.cors": ["*"]}
    assert ConfigFlattener.unflatten(flat) == nested


def test_normalizer_rejects_list_root():
    import pytest
    from comparator.config_normalizer import ConfigNormalizer

    with pytest.raises(TypeError):
        ConfigNormalizer.normalize([1, 2])
