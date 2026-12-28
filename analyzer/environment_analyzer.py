"""Analyzes environment-specific operational readiness and drift risks."""

from __future__ import annotations

from typing import Any


RESILIENCE_KEYS = ("timeout", "pool_timeout", "request_timeout", "pool_size", "rate_limit", "ttl_seconds")


class EnvironmentAnalyzer:
    """Evaluates environment-level invariants such as worker sizing, timeouts, and docs exposure."""

    @staticmethod
    def analyze(
        comparison_result: dict[str, Any],
        base_label: str = "Development",
        target_label: str = "Production",
        target_tier: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return operational environment findings for the compared target configuration."""
        findings: list[dict[str, Any]] = []
        target_flat = comparison_result.get("target_flat", {})
        missing = comparison_result.get("missing", [])
        type_changes = comparison_result.get("type_changes", [])
        extra = comparison_result.get("extra", [])

        ref = (target_tier or target_label).lower()
        is_prod = "prod" in ref
        is_staging = "stag" in ref

        # 1. Missing timeout / resilience keys
        for item in missing:
            key_lower = item["key_path"].lower()
            if any(token in key_lower for token in RESILIENCE_KEYS):
                findings.append(
                    {
                        "rule_id": "ENV-001",
                        "category": "environment",
                        "key_path": item["key_path"],
                        "severity": "high" if is_prod else "medium",
                        "title": "Operational Resilience Setting Missing",
                        "base_value": str(item.get("base_value")),
                        "target_value": "missing",
                        "description": (
                            f"Resilience setting '{item['key_path']}' defined in {base_label} is missing from {target_label}."
                        ),
                        "is_sensitive": False,
                    }
                )

        # 2. Type mismatches across environments
        for item in type_changes:
            findings.append(
                {
                    "rule_id": "ENV-002",
                    "category": "environment",
                    "key_path": item["key_path"],
                    "severity": "high" if is_prod else "medium",
                    "title": f"Data Type Mismatch ({item['base_type']} -> {item['target_type']})",
                    "base_value": str(item.get("base_value")),
                    "target_value": str(item.get("target_value")),
                    "description": (
                        f"'{item['key_path']}' changed type from {item['base_type']} in {base_label} "
                        f"to {item['target_type']} in {target_label}."
                    ),
                    "is_sensitive": False,
                }
            )

        # 3. Single-worker configuration in Production
        if is_prod:
            for key_path, val in target_flat.items():
                if key_path.lower().endswith("workers") and isinstance(val, int) and val <= 1:
                    findings.append(
                        {
                            "rule_id": "ENV-003",
                            "category": "environment",
                            "key_path": key_path,
                            "severity": "medium",
                            "title": "Single Worker Process Configured in Production",
                            "base_value": str(comparison_result.get("base_flat", {}).get(key_path, "—")),
                            "target_value": str(val),
                            "description": f"'{key_path}' is set to {val} in Production, limiting concurrency and failover.",
                            "is_sensitive": False,
                        }
                    )

        # 4. Swagger / developer API docs exposed in Production
        if is_prod:
            for key_path, val in target_flat.items():
                if "swagger" in key_path.lower() and val is True:
                    findings.append(
                        {
                            "rule_id": "ENV-004",
                            "category": "environment",
                            "key_path": key_path,
                            "severity": "medium",
                            "title": "Interactive API Documentation Exposed in Production",
                            "base_value": str(comparison_result.get("base_flat", {}).get(key_path, "—")),
                            "target_value": str(val),
                            "description": f"'{key_path}' is enabled in Production, exposing internal endpoint schemas.",
                            "is_sensitive": False,
                        }
                    )

        # 5. Undocumented extra settings in Production/Staging
        if (is_prod or is_staging) and extra:
            for item in extra:
                findings.append(
                    {
                        "rule_id": "ENV-005",
                        "category": "environment",
                        "key_path": item["key_path"],
                        "severity": "low",
                        "title": "Extra Target-Only Setting Outside Baseline",
                        "base_value": "missing",
                        "target_value": str(item.get("target_value")),
                        "description": (
                            f"'{item['key_path']}' exists in {target_label} but is undocumented in {base_label}."
                        ),
                        "is_sensitive": False,
                    }
                )

        return findings
