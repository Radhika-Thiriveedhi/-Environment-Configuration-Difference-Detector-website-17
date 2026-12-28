"""INI and CFG configuration parser."""

from __future__ import annotations

import configparser
from pathlib import Path
from typing import Any

from config_parser import ConfigParseError


def _coerce_scalar(raw_value: str) -> Any:
    """Convert obvious INI scalar strings into bool/int/float while preserving identifiers."""
    stripped = raw_value.strip()
    lowered = stripped.lower()

    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered in {"null", "none"}:
        return None

    # Preserve quoted strings cleanly if author explicitly quoted them
    if (len(stripped) >= 2) and (
        (stripped[0] == '"' and stripped[-1] == '"')
        or (stripped[0] == "'" and stripped[-1] == "'")
    ):
        return stripped[1:-1]

    # Parse integers while preserving leading-zero identifiers like "0042"
    if stripped.isdigit() or (stripped.startswith("-") and stripped[1:].isdigit()):
        digits = stripped[1:] if stripped.startswith("-") else stripped
        if len(digits) > 1 and digits.startswith("0"):
            return stripped
        try:
            return int(stripped)
        except ValueError:
            return stripped

    # Parse floats cleanly
    if "." in stripped:
        try:
            return float(stripped)
        except ValueError:
            return stripped

    return stripped


class IniParser:
    """Reads INI and CFG files into nested section dictionaries."""

    format_name = "ini"

    @classmethod
    def parse(cls, file_path: str | Path, coerce_types: bool = True) -> dict[str, Any]:
        """Parse an INI or CFG file from disk into a nested dictionary."""
        path = Path(file_path)
        if not path.is_file():
            raise ConfigParseError(f"INI/CFG file not found: {path}")
        try:
            content = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ConfigParseError(f"Unable to read INI/CFG file {path.name}: {exc}") from exc
        return cls.parse_content(content, source_name=path.name, coerce_types=coerce_types)

    @classmethod
    def parse_content(
        cls,
        content: str,
        source_name: str = "input.ini",
        coerce_types: bool = True,
    ) -> dict[str, Any]:
        """Parse raw INI/CFG text into a nested dictionary."""
        if not content or not content.strip():
            return {}

        parser = configparser.ConfigParser(interpolation=None)
        parser.optionxform = str  # preserve exact key casing

        try:
            parser.read_string(content)
        except configparser.Error as exc:
            raise ConfigParseError(f"Invalid INI/CFG in '{source_name}': {exc}") from exc

        result: dict[str, Any] = {}
        defaults = parser.defaults()
        if defaults:
            result["DEFAULT"] = {
                key: _coerce_scalar(val) if coerce_types else val
                for key, val in defaults.items()
            }

        for section in parser.sections():
            # Access raw section dict so DEFAULT keys aren't duplicated into every section
            section_items = parser._sections.get(section, {})
            result[section] = {
                key: _coerce_scalar(val) if coerce_types else val
                for key, val in section_items.items()
            }

        return result
