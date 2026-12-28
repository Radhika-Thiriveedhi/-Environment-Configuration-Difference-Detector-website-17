"""Standardizes parsed configuration structures across file formats."""

from __future__ import annotations

import re
from typing import Any


def canonical_type_name(value: Any) -> str:
    """Return canonical type label, distinguishing bool from int accurately."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dict"
    return type(value).__name__


class ConfigNormalizer:
    """Normalizes parsed dictionaries from JSON, YAML, INI, and TOML into one canonical structure."""

    @staticmethod
    def normalize_key(key: str) -> str:
        """Convert camelCase, space-separated, or hyphenated keys to lowercase snake_case."""
        text = str(key).strip()
        text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
        text = re.sub(r"[\s\-]+", "_", text)
        return text.lower()

    @classmethod
    def normalize(
        cls,
        config: dict[str, Any],
        normalize_keys: bool = False,
        trim_strings: bool = False,
    ) -> dict[str, Any]:
        """Return a deterministically ordered, canonical Python dictionary."""
        if not isinstance(config, dict):
            raise TypeError("Configuration root must be a dictionary.")
        return cls._normalize_node(config, normalize_keys=normalize_keys, trim_strings=trim_strings)

    @classmethod
    def _normalize_node(
        cls,
        node: Any,
        normalize_keys: bool,
        trim_strings: bool,
    ) -> Any:
        if isinstance(node, dict):
            items: list[tuple[str, Any]] = []
            for raw_k, raw_v in node.items():
                key = str(raw_k).strip()
                if normalize_keys:
                    key = cls.normalize_key(key)
                items.append((key, cls._normalize_node(raw_v, normalize_keys, trim_strings)))
            items.sort(key=lambda pair: pair[0])
            return {k: v for k, v in items}

        if isinstance(node, (list, tuple)):
            return [cls._normalize_node(item, normalize_keys, trim_strings) for item in node]

        if isinstance(node, set):
            normalized_items = [cls._normalize_node(item, normalize_keys, trim_strings) for item in node]
            return sorted(normalized_items, key=lambda x: str(x))

        if isinstance(node, str) and trim_strings:
            return node.strip()

        return node
