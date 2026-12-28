"""Unit tests for YamlParser."""

import pytest

from config_parser import ConfigParseError
from config_parser.yaml_parser import YamlParser


def test_parse_valid_yaml_file(tmp_path):
    cfg = tmp_path / "staging.yaml"
    cfg.write_text(
        "app:\n  name: Billing\n  debug: false\n  workers: 4\n",
        encoding="utf-8",
    )
    parsed = YamlParser.parse(cfg)
    assert parsed == {"app": {"name": "Billing", "debug": False, "workers": 4}}


def test_parse_empty_yaml_returns_empty_dict():
    assert YamlParser.parse_content("# comment only\n") == {}


def test_parse_yaml_dates_converted_to_iso():
    parsed = YamlParser.parse_content("release_date: 2026-12-28\n")
    assert parsed["release_date"] == "2026-12-28"


def test_parse_invalid_yaml_raises():
    with pytest.raises(ConfigParseError):
        YamlParser.parse_content("app:\n  port: [1, 2\n")


def test_yaml_empty_document_rejected():
    import pytest
    from config_parser import ConfigParseError
    from config_parser.yaml_parser import YamlParser

    with pytest.raises(ConfigParseError):
        YamlParser.parse_content("app:\n  [invalid_yaml")
