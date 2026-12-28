"""Unit tests for JsonParser."""

import pytest

from config_parser import ConfigParseError
from config_parser.json_parser import JsonParser


def test_parse_valid_json_file(tmp_path):
    cfg = tmp_path / "app.json"
    cfg.write_text('{"app": {"name": "svc", "port": 8080, "debug": false}}', encoding="utf-8")

    parsed = JsonParser.parse(cfg)
    assert parsed["app"]["name"] == "svc"
    assert parsed["app"]["port"] == 8080
    assert parsed["app"]["debug"] is False


def test_parse_json_top_level_array():
    parsed = JsonParser.parse_content('[{"service": "auth"}]', source_name="list.json")
    assert parsed == {"items": [{"service": "auth"}]}


def test_parse_invalid_json_raises():
    with pytest.raises(ConfigParseError):
        JsonParser.parse_content('{"broken": ', source_name="bad.json")


def test_parse_empty_json_raises():
    with pytest.raises(ConfigParseError):
        JsonParser.parse_content("   ", source_name="empty.json")


def test_json_non_object_root_rejected():
    import pytest
    from config_parser import ConfigParseError
    from config_parser.json_parser import JsonParser

    with pytest.raises(ConfigParseError):
        JsonParser.parse_content('"scalar_string"')
