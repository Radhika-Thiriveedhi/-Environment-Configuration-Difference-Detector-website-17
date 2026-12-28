"""Unit tests for TOML, INI/CFG, YAML, and ParserFactory dispatching."""

import pytest

from config_parser import ConfigParseError
from config_parser.parser_factory import ParserFactory
from config_parser.toml_parser import TomlParser


def test_toml_and_factory_text_parsing():
    toml_data = TomlParser.parse_content('[database]\nhost = "db.internal"\nport = 5432\nssl = true\n')
    assert toml_data["database"]["port"] == 5432 and toml_data["database"]["ssl"] is True
    ini_data = ParserFactory.parse_text("[app]\ndebug = false\nworkers = 4\n", "cfg")
    assert ini_data["app"]["workers"] == 4


def test_malformed_config_raises_error():
    with pytest.raises(ConfigParseError):
        ParserFactory.parse_text("{invalid_json::", "json")
    with pytest.raises(ConfigParseError):
        ParserFactory.parse_text("[broken", "toml")


def test_all_sample_data_files_parse():
    from pathlib import Path

    sample_dir = Path(__file__).resolve().parent.parent / "sample_data"
    files = sorted(p for p in sample_dir.iterdir() if p.is_file())
    assert len(files) >= 6
    for fp in files:
        meta = ParserFactory.parse_with_metadata(fp)
        assert meta["key_count"] > 0 and isinstance(meta["data"], dict)
