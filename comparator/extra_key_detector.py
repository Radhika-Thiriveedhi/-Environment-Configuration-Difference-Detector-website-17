"""Detects unexpected or additional keys present only in the target configuration."""

from __future__ import annotations

from typing import Any

from comparator.config_normalizer import canonical_type_name


class ExtraKeyDetector:
    """Identifies settings added in the target environment that do not exist in the base."""

    @staticmethod
    def detect(
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
        base_label: str = "base",
        target_label: str = "target",
    ) -> list[dict[str, Any]]:
        """Return extra/unexpected key findings ordered alphabetically by key_path."""
        extra_keys = sorted(set(target_flat.keys()) - set(base_flat.keys()))
        findings: list[dict[str, Any]] = []
        for key_path in extra_keys:
            target_val = target_flat[key_path]
            findings.append(
                {
                    "key_path": key_path,
                    "section": key_path.split(".", 1)[0],
                    "base_value": None,
                    "target_value": target_val,
                    "base_type": "missing",
                    "target_type": canonical_type_name(target_val),
                    "status": "extra",
                    "message": f"Setting '{key_path}' is present in {target_label} but absent from {base_label}.",
                }
            )
        return findings
