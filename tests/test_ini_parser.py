"""Unit tests for IniParser and TomlParser via ParserFactory."""

import pytest

from config_parser import ConfigParseError
from config_parser.ini_parser import IniParser
from config_parser.parser_factory import ParserFactory


def test_parse_ini_preserves_casing_and_coerces_types(tmp_path):
    cfg = tmp_path / "prod.ini"
    cfg.write_text(
        "[app]\ndebug = false\nPort = 8080\nbuildCode = 0042\n[database]\nhost = db.internal\n",
        encoding="utf-8",
    )
    parsed = IniParser.parse(cfg)
    assert parsed["app"]["debug"] is False
    assert parsed["app"]["Port"] == 8080
    assert parsed["app"]["buildCode"] == "0042"
    assert parsed["database"]["host"] == "db.internal"


def test_parse_cfg_and_toml_through_factory(tmp_path):
    cfg_file = tmp_path / "worker.cfg"
    cfg_file.write_text("[worker]\nthreads = 8\n", encoding="utf-8")
    assert ParserFactory.parse_file(cfg_file) == {"worker": {"threads": 8}}

    toml_file = tmp_path / "service.toml"
    toml_file.write_text('[server]\nhost = "10.0.0.12"\nport = 9000\ntls = true\n', encoding="utf-8")
    parsed_toml = ParserFactory.parse_file(toml_file)
    assert parsed_toml == {"server": {"host": "10.0.0.12", "port": 9000, "tls": True}}


def test_invalid_ini_missing_section_raises():
    with pytest.raises(ConfigParseError):
        IniParser.parse_content("key_without_section = 1\n")


def test_unsupported_extension_raises():
    with pytest.raises(ConfigParseError):
        ParserFactory.get_parser("settings.xml")


def test_ini_boolean_and_int_coercion():
    from config_parser.ini_parser import IniParser

    parsed = IniParser.parse_content("[server]\nport = 9000\nssl = true\n")
    assert parsed["server"]["port"] == 9000 and parsed["server"]["ssl"] is True
