"""YAML configuration parser."""

from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import yaml

from config_parser import ConfigParseError


def _sanitize_yaml_types(value: Any) -> Any:
    """Convert YAML-native date/non-string keys into JSON-safe Python types."""
    if isinstance(value, dict):
        return {str(k): _sanitize_yaml_types(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_yaml_types(item) for item in value]
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return value


class YamlParser:
    """Reads YAML (.yaml / .yml) configuration files into Python dictionaries."""

    format_name = "yaml"

    @classmethod
    def parse(cls, file_path: str | Path) -> dict[str, Any]:
        """Parse a YAML file from disk into a dictionary."""
        path = Path(file_path)
        if not path.is_file():
            raise ConfigParseError(f"YAML file not found: {path}")
        try:
            content = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ConfigParseError(f"Unable to read YAML file {path.name}: {exc}") from exc
        return cls.parse_content(content, source_name=path.name)

    @classmethod
    def parse_content(cls, content: str, source_name: str = "input.yaml") -> dict[str, Any]:
        """Parse raw YAML text into a dictionary."""
        if content is None or not content.strip():
            return {}
        try:
            parsed = yaml.safe_load(content)
        except yaml.YAMLError as exc:
            raise ConfigParseError(f"Invalid YAML in '{source_name}': {exc}") from exc

        if parsed is None:
            return {}
        if isinstance(parsed, dict):
            return _sanitize_yaml_types(parsed)
        if isinstance(parsed, list):
            return {"items": _sanitize_yaml_types(parsed)}
        raise ConfigParseError(
            f"YAML configuration '{source_name}' must contain a mapping or sequence at top level."
        )
