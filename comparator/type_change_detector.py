"""Detects data-type mismatches for shared configuration keys."""

from __future__ import annotations

from typing import Any

from comparator._detector_utils import iter_shared_key_pairs


class TypeChangeDetector:
    """Identifies keys whose underlying value type differs between environments."""

    @staticmethod
    def detect(
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Return type mismatch findings for keys present in both environments."""
        findings: list[dict[str, Any]] = []
        for key_path, base_val, target_val, base_type, target_type in iter_shared_key_pairs(base_flat, target_flat):
            if base_type != target_type:
                findings.append(
                    {
                        "key_path": key_path,
                        "section": key_path.split(".", 1)[0],
                        "base_value": base_val,
                        "target_value": target_val,
                        "base_type": base_type,
                        "target_type": target_type,
                        "status": "type_change",
                        "message": f"Type changed for '{key_path}' from {base_type} to {target_type}.",
                    }
                )
        return findings
