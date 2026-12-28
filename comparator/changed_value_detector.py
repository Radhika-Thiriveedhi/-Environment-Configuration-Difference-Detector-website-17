"""Detects modified values for shared configuration keys."""

from __future__ import annotations

from typing import Any

from comparator._detector_utils import iter_shared_key_pairs


class ChangedValueDetector:
    """Identifies settings present in both environments whose values differ."""

    @staticmethod
    def detect(
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
        include_type_changes: bool = False,
    ) -> list[dict[str, Any]]:
        """Return changed value findings ordered alphabetically by key_path."""
        findings: list[dict[str, Any]] = []
        for key_path, base_val, target_val, base_type, target_type in iter_shared_key_pairs(base_flat, target_flat):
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
