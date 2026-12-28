"""Detects data-type mismatches for shared configuration keys."""

from __future__ import annotations

from typing import Any

from comparator.config_normalizer import canonical_type_name


class TypeChangeDetector:
    """Identifies keys whose underlying value type differs between environments."""

    @staticmethod
    def detect(
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Return type mismatch findings for keys present in both environments."""
        shared_keys = sorted(set(base_flat.keys()) & set(target_flat.keys()))
        findings: list[dict[str, Any]] = []
        for key_path in shared_keys:
            base_val = base_flat[key_path]
            target_val = target_flat[key_path]
            base_type = canonical_type_name(base_val)
            target_type = canonical_type_name(target_val)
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
