"""Unit tests for input validation, form cleaning, and secret value masking."""

from utils.masking import is_placeholder_value, is_sensitive_key, mask_secret_value
from utils.validators import allowed_extension, validate_compare_selection, validate_environment_form


def test_validators_and_form_sanitization():
    assert allowed_extension("app.yaml", {"yaml", "json"}) is True
    assert allowed_extension("bad.zip", {"yaml", "json"}) is False
    ok, errs, cleaned = validate_environment_form({"name": "Prod EU", "tier": "production"})
    assert ok is True and not errs and cleaned["is_protected"] == 1
    assert validate_compare_selection(1, 1)[0] is False
    assert validate_compare_selection(1, 2)[0] is True


def test_secret_masking_rules():
    assert is_sensitive_key("database.password") is True
    assert is_sensitive_key("app.port") is False
    assert is_placeholder_value("${DB_PASS}") is True
    assert "•" in mask_secret_value("super-secret-token-value")


def test_mask_config_dict_non_mutating():
    from utils.masking import mask_config_dict

    src = {"database": {"password": "real-secret-value", "host": "db.internal"}}
    masked = mask_config_dict(src)
    assert masked["database"]["password"] != "real-secret-value"
    assert src["database"]["password"] == "real-secret-value"


def test_production_tier_is_protected():
    ok, _errs, cleaned = validate_environment_form({"name": "US Prod", "tier": "production", "is_protected": "0"})
    assert ok is True and cleaned["is_protected"] == 1


def test_short_secret_redaction():
    assert mask_secret_value("abc") == "••••"
    assert mask_secret_value("") == "(empty)"


def test_validate_file_upload_none_fails():
    from utils.validators import validate_file_upload

    ok, err = validate_file_upload(None, {"json", "yaml"})
    assert ok is False and "select a configuration file" in (err or "")
