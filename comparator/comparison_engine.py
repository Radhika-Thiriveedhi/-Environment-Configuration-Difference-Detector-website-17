"""High-level comparison engine combining parsing, normalization, and multi-detector diffing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from comparator.config_comparator import ConfigComparator
from config_parser.parser_factory import ParserFactory


class ComparisonEngine:
    """Entry point for running end-to-end configuration comparisons from files or dicts."""

    @staticmethod
    def compare_dicts(
        base_config: dict[str, Any],
        target_config: dict[str, Any],
        base_label: str = "Development",
        target_label: str = "Production",
        base_format: str = "json",
        target_format: str = "yaml",
        normalize_keys: bool = False,
        trim_strings: bool = False,
    ) -> dict[str, Any]:
        """Compare two parsed configuration dictionaries."""
        result = ConfigComparator.compare(
            base_config=base_config,
            target_config=target_config,
            base_label=base_label,
            target_label=target_label,
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
        )
        result["base_format"] = base_format
        result["target_format"] = target_format
        return result

    @classmethod
    def compare_files(
        cls,
        base_path: str | Path,
        target_path: str | Path,
        base_label: str | None = None,
        target_label: str | None = None,
        normalize_keys: bool = False,
        trim_strings: bool = False,
    ) -> dict[str, Any]:
        """Parse two configuration files on disk and run full comparison."""
        base_meta = ParserFactory.parse_with_metadata(base_path)
        target_meta = ParserFactory.parse_with_metadata(target_path)

        return cls.compare_dicts(
            base_config=base_meta["data"],
            target_config=target_meta["data"],
            base_label=base_label or Path(base_path).stem,
            target_label=target_label or Path(target_path).stem,
            base_format=base_meta["format"],
            target_format=target_meta["format"],
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
        )
