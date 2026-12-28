"""TOML configuration parser."""

from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from config_parser import ConfigParseError

try:  # Python 3.11+ standard library
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover
    import toml as tomllib  # type: ignore[no-redef]


def _sanitize_toml_types(value: Any) -> Any:
    """Convert TOML date/time objects to ISO-8601 strings for JSON compatibility."""
    if isinstance(value, dict):
        return {str(k): _sanitize_toml_types(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_toml_types(item) for item in value]
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return value


class TomlParser:
    """Reads TOML configuration files into Python dictionaries."""

    format_name = "toml"

    @classmethod
    def parse(cls, file_path: str | Path) -> dict[str, Any]:
        """Parse a TOML file from disk into a dictionary."""
        path = Path(file_path)
        if not path.is_file():
            raise ConfigParseError(f"TOML file not found: {path}")
        try:
            content = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ConfigParseError(f"Unable to read TOML file {path.name}: {exc}") from exc
        return cls.parse_content(content, source_name=path.name)

    @classmethod
    def parse_content(cls, content: str, source_name: str = "input.toml") -> dict[str, Any]:
        """Parse raw TOML text into a dictionary."""
        if not content or not content.strip():
            return {}
        try:
            parsed = tomllib.loads(content)
        except Exception as exc:
            raise ConfigParseError(f"Invalid TOML in '{source_name}': {exc}") from exc
        return _sanitize_toml_types(parsed)
