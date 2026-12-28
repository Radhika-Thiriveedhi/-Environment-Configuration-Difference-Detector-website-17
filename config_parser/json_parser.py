"""JSON configuration parser."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config_parser import ConfigParseError


class JsonParser:
    """Reads JSON configuration files and strings into Python dictionaries."""

    format_name = "json"

    @classmethod
    def parse(cls, file_path: str | Path) -> dict[str, Any]:
        """Parse a JSON file from disk into a dictionary."""
        path = Path(file_path)
        if not path.is_file():
            raise ConfigParseError(f"JSON file not found: {path}")
        try:
            content = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ConfigParseError(f"Unable to read JSON file {path.name}: {exc}") from exc
        return cls.parse_content(content, source_name=path.name)

    @classmethod
    def parse_content(cls, content: str, source_name: str = "input.json") -> dict[str, Any]:
        """Parse raw JSON text into a dictionary."""
        if not content or not content.strip():
            raise ConfigParseError(f"JSON configuration '{source_name}' is empty.")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ConfigParseError(
                f"Invalid JSON in '{source_name}' at line {exc.lineno}, column {exc.colno}: {exc.msg}"
            ) from exc

        if isinstance(parsed, dict):
            return parsed
        if isinstance(parsed, list):
            return {"items": parsed}
        raise ConfigParseError(
            f"JSON configuration '{source_name}' must have an object or array at top level."
        )
