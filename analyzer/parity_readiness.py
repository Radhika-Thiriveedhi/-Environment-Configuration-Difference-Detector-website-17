"""Environment promotion readiness, secret exposure ratio, and parity gate analytics."""

from __future__ import annotations

from typing import Any

from analyzer.sensitive_value_detector import SensitiveValueDetector


def evaluate_secret_compliance(flat_cfg: dict[str, Any], env_label: str) -> dict[str, Any]:
    """Compute percentage of sensitive keys safely backed by placeholders rather than literals."""
    inventory = SensitiveValueDetector.scan(flat_cfg or {}, environment_label=env_label)
    total_sens = len(inventory)
    if total_sens == 0:
        return {"sensitive_keys": 0, "exposed_literals": 0, "compliance_pct": 100.0, "compliant": True}

    exposed = sum(1 for item in inventory if item.get("exposure_status") == "exposed_literal")
    compliance_pct = round(((total_sens - exposed) / total_sens) * 100.0, 1)
    return {
        "sensitive_keys": total_sens,
        "exposed_literals": exposed,
        "compliance_pct": compliance_pct,
        "compliant": exposed == 0,
    }


def format_promotion_gate_badge(compliance_pct: float, exposed_literals: int, is_protected: bool) -> dict[str, str]:
    """Determine release promotion gate badge from secret compliance and tier protection."""
    if exposed_literals > 0 and is_protected:
        return {"label": "Blocked", "tone": "crimson"}
    if float(compliance_pct) >= 100.0 and exposed_literals == 0:
        return {"label": "Promotion Ready", "tone": "sage"}
    return {"label": "Needs Hardening", "tone": "amber"}


def summarize_section_key_density(flat_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Count configuration settings per top-level section sorted descending."""
    buckets: dict[str, int] = {}
    for key_path in flat_cfg or {}:
        sec = key_path.split(".", 1)[0]
        buckets[sec] = buckets.get(sec, 0) + 1
    rows = [{"section": k, "key_count": v} for k, v in buckets.items()]
    return sorted(rows, key=lambda r: (-r["key_count"], r["section"]))
