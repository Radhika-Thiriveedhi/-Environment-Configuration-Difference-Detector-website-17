"""Coordinates all difference detectors to compare two normalized configurations."""

from __future__ import annotations

from typing import Any

from comparator.changed_value_detector import ChangedValueDetector
from comparator.config_flattener import ConfigFlattener
from comparator.config_normalizer import ConfigNormalizer, canonical_type_name
from comparator.extra_key_detector import ExtraKeyDetector
from comparator.missing_key_detector import MissingKeyDetector
from comparator.nested_config_comparator import NestedConfigComparator
from comparator.type_change_detector import TypeChangeDetector
from utils.helpers import format_value_preview
from utils.masking import mask_value_if_sensitive


class ConfigComparator:
    """Compares two configuration dictionaries across flat keys and nested objects."""

    @classmethod
    def compare(
        cls,
        base_config: dict[str, Any],
        target_config: dict[str, Any],
        base_label: str = "base",
        target_label: str = "target",
        normalize_keys: bool = False,
        trim_strings: bool = False,
    ) -> dict[str, Any]:
        """Compare base_config against target_config and return detailed diff artifacts."""
        norm_base = ConfigNormalizer.normalize(
            base_config, normalize_keys=normalize_keys, trim_strings=trim_strings
        )
        norm_target = ConfigNormalizer.normalize(
            target_config, normalize_keys=normalize_keys, trim_strings=trim_strings
        )

        base_flat = ConfigFlattener.flatten(norm_base)
        target_flat = ConfigFlattener.flatten(norm_target)

        missing = MissingKeyDetector.detect(
            base_flat, target_flat, base_label=base_label, target_label=target_label
        )
        extra = ExtraKeyDetector.detect(
            base_flat, target_flat, base_label=base_label, target_label=target_label
        )
        type_changes = TypeChangeDetector.detect(base_flat, target_flat)
        changed = ChangedValueDetector.detect(base_flat, target_flat, include_type_changes=False)
        nested_diff = NestedConfigComparator.compare(norm_base, norm_target)
        section_breakdown = NestedConfigComparator.build_section_breakdown(
            missing=missing,
            changed=changed,
            extra=extra,
            type_changes=type_changes,
        )

        unchanged_keys = sorted(
            key
            for key in (set(base_flat.keys()) & set(target_flat.keys()))
            if canonical_type_name(base_flat[key]) == canonical_type_name(target_flat[key])
            and base_flat[key] == target_flat[key]
        )

        unchanged = [
            {
                "key_path": key,
                "section": key.split(".", 1)[0],
                "base_value": base_flat[key],
                "target_value": target_flat[key],
                "base_type": canonical_type_name(base_flat[key]),
                "target_type": canonical_type_name(target_flat[key]),
                "status": "unchanged",
            }
            for key in unchanged_keys
        ]

        side_by_side_rows = cls._build_side_by_side_rows(
            missing=missing,
            changed=changed,
            extra=extra,
            type_changes=type_changes,
            unchanged=unchanged,
        )

        total_unique = len(set(base_flat.keys()) | set(target_flat.keys()))
        total_differences = len(missing) + len(changed) + len(extra) + len(type_changes)
        drift_score = round((total_differences / total_unique) * 100.0, 1) if total_unique else 0.0

        summary = {
            "total_base_keys": len(base_flat),
            "total_target_keys": len(target_flat),
            "total_unique_keys": total_unique,
            "unchanged_count": len(unchanged),
            "missing_count": len(missing),
            "changed_count": len(changed),
            "extra_count": len(extra),
            "type_change_count": len(type_changes),
            "total_differences": total_differences,
            "drift_score": drift_score,
        }

        return {
            "base_label": base_label,
            "target_label": target_label,
            "normalized_base": norm_base,
            "normalized_target": norm_target,
            "base_flat": base_flat,
            "target_flat": target_flat,
            "missing": missing,
            "changed": changed,
            "extra": extra,
            "type_changes": type_changes,
            "unchanged": unchanged,
            "side_by_side_rows": side_by_side_rows,
            "nested_diff": nested_diff,
            "section_breakdown": section_breakdown,
            "summary": summary,
        }

    @staticmethod
    def _build_side_by_side_rows(
        missing: list[dict[str, Any]],
        changed: list[dict[str, Any]],
        extra: list[dict[str, Any]],
        type_changes: list[dict[str, Any]],
        unchanged: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Assemble unified side-by-side comparison rows with masked and raw previews."""
        combined = [*missing, *type_changes, *changed, *extra, *unchanged]
        status_rank = {
            "missing": 0,
            "type_change": 1,
            "changed": 2,
            "extra": 3,
            "unchanged": 4,
        }
        combined.sort(key=lambda row: (status_rank.get(row["status"], 9), row["key_path"]))

        rows: list[dict[str, Any]] = []
        for item in combined:
            key_path = item["key_path"]
            base_raw = item.get("base_value")
            target_raw = item.get("target_value")

            base_masked, base_sensitive = (
                (None, False)
                if item["status"] == "extra"
                else mask_value_if_sensitive(key_path, base_raw)
            )
            target_masked, target_sensitive = (
                (None, False)
                if item["status"] == "missing"
                else mask_value_if_sensitive(key_path, target_raw)
            )

            rows.append(
                {
                    "key_path": key_path,
                    "section": item.get("section", "general"),
                    "status": item["status"],
                    "base_type": item.get("base_type", "—"),
                    "target_type": item.get("target_type", "—"),
                    "base_raw": "—" if item["status"] == "extra" else format_value_preview(base_raw),
                    "target_raw": "—" if item["status"] == "missing" else format_value_preview(target_raw),
                    "base_masked": "—" if item["status"] == "extra" else format_value_preview(base_masked),
                    "target_masked": "—" if item["status"] == "missing" else format_value_preview(target_masked),
                    "is_sensitive": bool(base_sensitive or target_sensitive),
                    "base_value": base_raw,
                    "target_value": target_raw,
                }
            )
        return rows
