"""Detects configuration keys missing in the target environment."""

from __future__ import annotations

from typing import Any

from comparator.config_normalizer import canonical_type_name


class MissingKeyDetector:
    """Identifies settings present in the base configuration that are absent in the target."""

    @staticmethod
    def detect(
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
        base_label: str = "base",
        target_label: str = "target",
    ) -> list[dict[str, Any]]:
        """Return missing key findings ordered alphabetically by key_path."""
        missing_keys = sorted(set(base_flat.keys()) - set(target_flat.keys()))
        findings: list[dict[str, Any]] = []
        for key_path in missing_keys:
            base_val = base_flat[key_path]
            findings.append(
                {
                    "key_path": key_path,
                    "section": key_path.split(".", 1)[0],
                    "base_value": base_val,
                    "target_value": None,
                    "base_type": canonical_type_name(base_val),
                    "target_type": "missing",
                    "status": "missing",
                    "message": f"Setting '{key_path}' exists in {base_label} but is missing from {target_label}.",
                }
            )
        return findings
