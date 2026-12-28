"""Detects modified values for shared configuration keys."""

from __future__ import annotations

from typing import Any

from comparator.config_normalizer import canonical_type_name


class ChangedValueDetector:
    """Identifies settings present in both environments whose values differ."""

    @staticmethod
    def detect(
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
        include_type_changes: bool = False,
    ) -> list[dict[str, Any]]:
        """Return changed value findings ordered alphabetically by key_path."""
        shared_keys = sorted(set(base_flat.keys()) & set(target_flat.keys()))
        findings: list[dict[str, Any]] = []
        for key_path in shared_keys:
            base_val = base_flat[key_path]
            target_val = target_flat[key_path]
            base_type = canonical_type_name(base_val)
            target_type = canonical_type_name(target_val)

            if base_type != target_type and not include_type_changes:
                continue

            if base_val != target_val or base_type != target_type:
                findings.append(
                    {
                        "key_path": key_path,
                        "section": key_path.split(".", 1)[0],
                        "base_value": base_val,
                        "target_value": target_val,
                        "base_type": base_type,
                        "target_type": target_type,
                        "status": "changed",
                        "message": f"Value for '{key_path}' changed between environments.",
                    }
                )
        return findings
