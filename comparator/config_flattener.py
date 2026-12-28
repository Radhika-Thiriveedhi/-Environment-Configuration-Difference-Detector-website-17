"""Flattens nested configuration dictionaries into comparable dotted key paths."""

from __future__ import annotations

from typing import Any

from comparator.config_normalizer import canonical_type_name


class ConfigFlattener:
    """Converts nested configuration structures into flat key-path mappings and back."""

    @classmethod
    def flatten(
        cls,
        config: dict[str, Any],
        parent_key: str = "",
        sep: str = ".",
        expand_lists: bool = False,
    ) -> dict[str, Any]:
        """Flatten nested dicts into dotted key paths (e.g. 'database.host')."""
        items: dict[str, Any] = {}
        if not isinstance(config, dict):
            return items

        for key, value in config.items():
            full_key = f"{parent_key}{sep}{key}" if parent_key else str(key)
            if isinstance(value, dict):
                if not value:
                    items[full_key] = {}
                else:
                    items.update(
                        cls.flatten(value, parent_key=full_key, sep=sep, expand_lists=expand_lists)
                    )
            elif expand_lists and isinstance(value, list):
                if not value:
                    items[full_key] = []
                else:
                    for idx, elem in enumerate(value):
                        elem_key = f"{full_key}[{idx}]"
                        if isinstance(elem, dict):
                            items.update(
                                cls.flatten(elem, parent_key=elem_key, sep=sep, expand_lists=expand_lists)
                            )
                        else:
                            items[elem_key] = elem
            else:
                items[full_key] = value
        return items

    @classmethod
    def flatten_with_metadata(cls, config: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Flatten configuration and attach type and top-level section metadata per path."""
        flat = cls.flatten(config)
        enriched: dict[str, dict[str, Any]] = {}
        for key_path, value in flat.items():
            section = key_path.split(".", 1)[0]
            enriched[key_path] = {
                "value": value,
                "type": canonical_type_name(value),
                "section": section,
            }
        return enriched

    @staticmethod
    def unflatten(flat_config: dict[str, Any], sep: str = ".") -> dict[str, Any]:
        """Rebuild a nested dictionary from a flattened key-path dictionary."""
        root: dict[str, Any] = {}
        for flat_key, value in flat_config.items():
            parts = flat_key.split(sep)
            cursor = root
            for part in parts[:-1]:
                if part not in cursor or not isinstance(cursor[part], dict):
                    cursor[part] = {}
                cursor = cursor[part]
            cursor[parts[-1]] = value
        return root
