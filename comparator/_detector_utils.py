"""Shared helper builders eliminating duplicated key iteration across diff detectors."""

from __future__ import annotations

from typing import Any

from comparator.config_normalizer import canonical_type_name


def iter_shared_key_pairs(
    base_flat: dict[str, Any],
    target_flat: dict[str, Any],
) -> list[tuple[str, Any, Any, str, str]]:
    """Return sorted tuples of shared keys with values and canonical types."""
    shared_keys = sorted(set(base_flat.keys()) & set(target_flat.keys()))
    rows: list[tuple[str, Any, Any, str, str]] = []
    for key_path in shared_keys:
        base_val = base_flat[key_path]
        target_val = target_flat[key_path]
        rows.append(
            (
                key_path,
                base_val,
                target_val,
                canonical_type_name(base_val),
                canonical_type_name(target_val),
            )
        )
    return rows


def build_key_presence_findings(
    base_flat: dict[str, Any],
    target_flat: dict[str, Any],
    status: str,
    base_label: str,
    target_label: str,
) -> list[dict[str, Any]]:
    """Build sorted missing or extra key finding records consistently."""
    if status == "missing":
        keys = sorted(set(base_flat.keys()) - set(target_flat.keys()))
    else:
        keys = sorted(set(target_flat.keys()) - set(base_flat.keys()))

    findings: list[dict[str, Any]] = []
    for key_path in keys:
        if status == "missing":
            base_val = base_flat[key_path]
            target_val = None
            base_type = canonical_type_name(base_val)
            target_type = "missing"
            msg = f"Setting '{key_path}' exists in {base_label} but is missing from {target_label}."
        else:
            base_val = None
            target_val = target_flat[key_path]
            base_type = "missing"
            target_type = canonical_type_name(target_val)
            msg = f"Setting '{key_path}' is present in {target_label} but absent from {base_label}."

        findings.append(
            {
                "key_path": key_path,
                "section": key_path.split(".", 1)[0],
                "base_value": base_val,
                "target_value": target_val,
                "base_type": base_type,
                "target_type": target_type,
                "status": status,
                "message": msg,
            }
        )
    return findings


class _BaseKeyPresenceDetector:
    """Shared base detector for missing or unexpected keys across flat config maps."""

    presence_status: str = "missing"

    @classmethod
    def detect(
        cls,
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
        base_label: str = "base",
        target_label: str = "target",
    ) -> list[dict[str, Any]]:
        """Return ordered missing or extra key findings."""
        return build_key_presence_findings(base_flat, target_flat, cls.presence_status, base_label, target_label)
