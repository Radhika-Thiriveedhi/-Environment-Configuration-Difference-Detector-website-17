"""Cross-environment parity threshold and alignment auditor."""

from __future__ import annotations

from typing import Any


def audit_comparison_parity(comparison: dict[str, Any], max_drift_pct: float = 25.0) -> dict[str, Any]:
    """Evaluate whether a comparison satisfies target promotion drift and severity gates."""
    critical = int(comparison.get("critical_count", 0))
    high = int(comparison.get("high_count", 0))
    drift = float(comparison.get("drift_score", 0.0))
    blockers: list[str] = []
    if critical > 0:
        blockers.append(f"{critical} critical security/environment finding(s)")
    if drift > max_drift_pct:
        blockers.append(f"Drift {drift}% exceeds {max_drift_pct}% threshold")
    return {
        "comparison_id": comparison.get("id"),
        "aligned": len(blockers) == 0,
        "critical_count": critical,
        "high_count": high,
        "drift_score": drift,
        "blockers": blockers,
    }


def rank_drifting_comparisons(comparisons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order comparisons by highest risk score then drift percentage."""
    return sorted(
        comparisons,
        key=lambda c: (-float(c.get("risk_score", 0.0)), -float(c.get("drift_score", 0.0)), str(c.get("title", ""))),
    )
