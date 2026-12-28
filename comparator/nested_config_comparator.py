"""Deep structural comparison for nested configuration objects and sections."""

from __future__ import annotations

import re
from typing import Any

try:
    from deepdiff import DeepDiff  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    DeepDiff = None


_BRACKET_PART = re.compile(r"\[(?:'([^']+)'|\"([^\"]+)\"|(\d+))\]")


def deepdiff_path_to_dotted(raw_path: str) -> str:
    """Convert DeepDiff's root['a']['b'][0] path syntax into readable 'a.b[0]' notation."""
    if not raw_path.startswith("root"):
        return raw_path
    remainder = raw_path[4:]
    if not remainder:
        return "root"
    segments: list[str] = []
    for match in _BRACKET_PART.finditer(remainder):
        str_key = match.group(1) or match.group(2)
        idx = match.group(3)
        if str_key is not None:
            segments.append(f".{str_key}" if segments else str_key)
        elif idx is not None:
            segments.append(f"[{idx}]")
    return "".join(segments) or raw_path


class NestedConfigComparator:
    """Uses DeepDiff to inspect nested mappings, lists, and section-level drift."""

    @classmethod
    def compare(cls, base_config: dict[str, Any], target_config: dict[str, Any]) -> dict[str, Any]:
        """Run structural comparison between two normalized nested dictionaries."""
        if DeepDiff is None:  # pragma: no cover
            return cls._fallback_compare(base_config, target_config)

        diff = DeepDiff(base_config, target_config, ignore_order=False, verbose_level=2)
        summary: dict[str, Any] = {
            "engine": "deepdiff",
            "values_changed": [],
            "type_changes": [],
            "dictionary_item_added": [],
            "dictionary_item_removed": [],
            "iterable_item_added": [],
            "iterable_item_removed": [],
            "raw_categories": sorted(list(diff.keys())),
        }

        for path, detail in diff.get("values_changed", {}).items():
            summary["values_changed"].append(
                {
                    "key_path": deepdiff_path_to_dotted(path),
                    "old_value": detail.get("old_value"),
                    "new_value": detail.get("new_value"),
                }
            )

        for path, detail in diff.get("type_changes", {}).items():
            summary["type_changes"].append(
                {
                    "key_path": deepdiff_path_to_dotted(path),
                    "old_value": detail.get("old_value"),
                    "new_value": detail.get("new_value"),
                    "old_type": getattr(detail.get("old_type"), "__name__", str(detail.get("old_type"))),
                    "new_type": getattr(detail.get("new_type"), "__name__", str(detail.get("new_type"))),
                }
            )

        for path in diff.get("dictionary_item_added", {}):
            summary["dictionary_item_added"].append(deepdiff_path_to_dotted(str(path)))

        for path in diff.get("dictionary_item_removed", {}):
            summary["dictionary_item_removed"].append(deepdiff_path_to_dotted(str(path)))

        for path, val in diff.get("iterable_item_added", {}).items():
            summary["iterable_item_added"].append(
                {"key_path": deepdiff_path_to_dotted(str(path)), "value": val}
            )

        for path, val in diff.get("iterable_item_removed", {}).items():
            summary["iterable_item_removed"].append(
                {"key_path": deepdiff_path_to_dotted(str(path)), "value": val}
            )

        return summary

    @staticmethod
    def build_section_breakdown(
        missing: list[dict[str, Any]],
        changed: list[dict[str, Any]],
        extra: list[dict[str, Any]],
        type_changes: list[dict[str, Any]],
    ) -> dict[str, dict[str, int]]:
        """Group difference counts by top-level configuration section."""
        breakdown: dict[str, dict[str, int]] = {}

        def _ensure(section: str) -> dict[str, int]:
            if section not in breakdown:
                breakdown[section] = {
                    "missing": 0,
                    "changed": 0,
                    "extra": 0,
                    "type_change": 0,
                    "total": 0,
                }
            return breakdown[section]

        for item in missing:
            bucket = _ensure(item.get("section", "general"))
            bucket["missing"] += 1
            bucket["total"] += 1
        for item in changed:
            bucket = _ensure(item.get("section", "general"))
            bucket["changed"] += 1
            bucket["total"] += 1
        for item in extra:
            bucket = _ensure(item.get("section", "general"))
            bucket["extra"] += 1
            bucket["total"] += 1
        for item in type_changes:
            bucket = _ensure(item.get("section", "general"))
            bucket["type_change"] += 1
            bucket["total"] += 1

        return dict(sorted(breakdown.items(), key=lambda kv: (-kv[1]["total"], kv[0])))

    @staticmethod
    def _fallback_compare(base_config: dict[str, Any], target_config: dict[str, Any]) -> dict[str, Any]:
        return {
            "engine": "native-fallback",
            "values_changed": [],
            "type_changes": [],
            "dictionary_item_added": [],
            "dictionary_item_removed": [],
            "iterable_item_added": [],
            "iterable_item_removed": [],
            "raw_categories": [],
            "base_keys": sorted(base_config.keys()),
            "target_keys": sorted(target_config.keys()),
        }
