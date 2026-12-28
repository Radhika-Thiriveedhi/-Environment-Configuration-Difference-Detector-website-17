"""Factory that selects the appropriate configuration parser by format or extension."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from config_parser import ConfigParseError
from config_parser.ini_parser import IniParser
from config_parser.json_parser import JsonParser
from config_parser.toml_parser import TomlParser
from config_parser.yaml_parser import YamlParser


def _count_leaf_keys(obj: Any) -> int:
    """Count leaf scalar/array values in a nested configuration dictionary."""
    if isinstance(obj, dict):
        if not obj:
            return 0
        return sum(_count_leaf_keys(v) for v in obj.values())
    return 1


class ParserFactory:
    """Selects and runs the right parser for JSON, YAML, INI/CFG, and TOML configurations."""

    _PARSERS = {
        "json": JsonParser,
        "yaml": YamlParser,
        "yml": YamlParser,
        "ini": IniParser,
        "cfg": IniParser,
        "toml": TomlParser,
    }

    @classmethod
    def supported_formats(cls) -> tuple[str, ...]:
        """Return supported file extensions without leading dots."""
        return tuple(cls._PARSERS.keys())

    @classmethod
    def detect_format(cls, file_path_or_ext: str | Path) -> str:
        """Normalize a filename or format extension to a parser key."""
        raw = str(file_path_or_ext).strip().lower()
        if "." in raw:
            ext = Path(raw).suffix.lstrip(".").lower()
        else:
            ext = raw.lstrip(".")
        if ext not in cls._PARSERS:
            raise ConfigParseError(
                f"Unsupported configuration format '.{ext}'. Supported formats: {', '.join(cls.supported_formats())}."
            )
        return ext

    @classmethod
    def get_parser(cls, file_path_or_ext: str | Path):
        """Return the parser class matching the given file extension or format."""
        fmt = cls.detect_format(file_path_or_ext)
        return cls._PARSERS[fmt]

    @classmethod
    def parse_file(cls, file_path: str | Path) -> dict[str, Any]:
        """Parse a configuration file from disk into a Python dictionary."""
        parser = cls.get_parser(file_path)
        return parser.parse(file_path)

    @classmethod
    def parse_text(cls, content: str, file_format: str, source_name: str | None = None) -> dict[str, Any]:
        """Parse raw configuration text according to the specified format."""
        parser = cls.get_parser(file_format)
        label = source_name or f"pasted.{cls.detect_format(file_format)}"
        return parser.parse_content(content, source_name=label)

    @classmethod
    def parse_with_metadata(cls, file_path: str | Path) -> dict[str, Any]:
        """Parse a file and include canonical format, key count, and section count."""
        path = Path(file_path)
        parser = cls.get_parser(path)
        data = parser.parse(path)
        return {
            "format": parser.format_name,
            "extension": path.suffix.lstrip(".").lower(),
            "data": data,
            "key_count": _count_leaf_keys(data),
            "section_count": len(data) if isinstance(data, dict) else 0,
        }
