"""Identifies sensitive keys, exposed tokens, and credential references in configs."""

from __future__ import annotations

from typing import Any

from utils.masking import (
    is_placeholder_value,
    is_sensitive_key,
    looks_like_secret_value,
    mask_secret_value,
)


class SensitiveValueDetector:
    """Scans flattened configuration dictionaries for secrets and credential hygiene."""

    @classmethod
    def scan(
        cls,
        flat_config: dict[str, Any],
        environment_label: str = "target",
    ) -> list[dict[str, Any]]:
        """Detect sensitive configuration keys and classify whether values are hardcoded or safe."""
        findings: list[dict[str, Any]] = []
        env_lower = environment_label.lower()
        is_higher_env = any(token in env_lower for token in ("prod", "staging", "stage"))

        for key_path, value in sorted(flat_config.items()):
            key_sensitive = is_sensitive_key(key_path)
            value_looks_secret = looks_like_secret_value(value)

            if not key_sensitive and not value_looks_secret:
                continue

            if value is None or (isinstance(value, str) and not value.strip()):
                findings.append(
                    {
                        "key_path": key_path,
                        "environment": environment_label,
                        "exposure_status": "empty_secret",
                        "is_hardcoded": False,
                        "masked_preview": "(empty)",
                        "severity": "medium" if is_higher_env else "low",
                        "reason": f"Sensitive setting '{key_path}' is empty or null in {environment_label}.",
                    }
                )
                continue

            if is_placeholder_value(value):
                findings.append(
                    {
                        "key_path": key_path,
                        "environment": environment_label,
                        "exposure_status": "placeholder_safe",
                        "is_hardcoded": False,
                        "masked_preview": str(value),
                        "severity": "info",
                        "reason": f"'{key_path}' safely references an external secret placeholder.",
                    }
                )
                continue

            # Literal hardcoded secret
            if value_looks_secret or is_higher_env:
                severity = "critical" if is_higher_env or "sk_live_" in str(value) else "high"
            else:
                severity = "medium"

            findings.append(
                {
                    "key_path": key_path,
                    "environment": environment_label,
                    "exposure_status": "exposed_literal",
                    "is_hardcoded": True,
                    "masked_preview": mask_secret_value(value),
                    "severity": severity,
                    "reason": (
                        f"Hardcoded literal credential or key detected at '{key_path}' in {environment_label}."
                    ),
                }
            )

        return findings
