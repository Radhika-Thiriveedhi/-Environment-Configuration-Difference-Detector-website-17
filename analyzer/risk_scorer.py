"""Computes severity counts, numerical risk score, and deployment verdict."""

from __future__ import annotations

from typing import Any


SEVERITY_WEIGHTS = {
    "critical": 25.0,
    "high": 12.0,
    "medium": 5.0,
    "low": 2.0,
    "info": 0.0,
}


class RiskScorer:
    """Calculates risk scores and release readiness verdicts from findings and diffs."""

    @classmethod
    def score(
        cls,
        security_findings: list[dict[str, Any]],
        environment_findings: list[dict[str, Any]],
        missing_count: int = 0,
        type_change_count: int = 0,
        drift_score: float = 0.0,
    ) -> dict[str, Any]:
        """Compute bounded 0-100 risk score, severity breakdown, and deployment verdict."""
        all_findings = [*security_findings, *environment_findings]
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}

        raw_points = 0.0
        for finding in all_findings:
            sev = str(finding.get("severity", "low")).lower()
            if sev not in counts:
                sev = "low"
            counts[sev] += 1
            raw_points += SEVERITY_WEIGHTS[sev]

        # Add modest structural drift pressure for missing/type changes not already double-counted
        raw_points += min(15.0, missing_count * 1.5 + type_change_count * 2.5 + drift_score * 0.1)
        risk_score = round(min(100.0, raw_points), 1)

        if counts["critical"] > 0 or risk_score >= 70.0:
            risk_level = "Critical"
            verdict = "Block Deployment"
        elif counts["high"] > 0 or risk_score >= 40.0:
            risk_level = "High"
            verdict = "Review Required"
        elif counts["medium"] > 0 or risk_score >= 15.0:
            risk_level = "Medium"
            verdict = "Safe with Minor Drift"
        else:
            risk_level = "Low"
            verdict = "Aligned & Verified"

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "verdict": verdict,
            "severity_counts": counts,
            "total_findings": len(all_findings),
        }
