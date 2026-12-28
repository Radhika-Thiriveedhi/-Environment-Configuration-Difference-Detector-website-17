"""Service layer coordinating security, impact, risk scoring, and recommendations."""

from __future__ import annotations

from typing import Any

from analyzer.environment_analyzer import EnvironmentAnalyzer
from analyzer.impact_analyzer import ImpactAnalyzer
from analyzer.recommendation_engine import RecommendationEngine
from analyzer.risk_scorer import RiskScorer
from analyzer.security_analyzer import SecurityAnalyzer
from analyzer.sensitive_value_detector import SensitiveValueDetector
from utils.helpers import format_value_preview, severity_rank
from utils.masking import mask_value_if_sensitive


class AnalysisService:
    """Runs risk, security, environment, and remediation intelligence over a comparison result."""

    @classmethod
    def analyze(
        cls,
        comparison_result: dict[str, Any],
        base_label: str,
        target_label: str,
        target_tier: str | None = None,
    ) -> dict[str, Any]:
        """Enrich comparison diffs with security, impact, risk score, and recommendations."""
        base_flat = comparison_result.get("base_flat", {})
        target_flat = comparison_result.get("target_flat", {})

        # 1. Enrich diff lists with severity & impact
        for group_key in ("missing", "changed", "extra", "type_changes"):
            for item in comparison_result.get(group_key, []):
                sev = ImpactAnalyzer.classify_diff_severity(item["key_path"], item["status"])
                item["severity"] = sev
                item["impact"] = ImpactAnalyzer.describe_diff_impact(item, base_label, target_label)

                base_masked, base_sens = mask_value_if_sensitive(item["key_path"], item.get("base_value"))
                target_masked, target_sens = mask_value_if_sensitive(item["key_path"], item.get("target_value"))
                item["is_sensitive"] = bool(base_sens or target_sens)
                item["base_preview"] = "—" if item["status"] == "extra" else format_value_preview(base_masked)
                item["target_preview"] = "—" if item["status"] == "missing" else format_value_preview(target_masked)

        # 2. Sensitive value scans (target + base)
        target_sensitive = SensitiveValueDetector.scan(target_flat, environment_label=target_label)
        base_sensitive = SensitiveValueDetector.scan(base_flat, environment_label=base_label)

        # 3. Security & Environment rules
        security_findings = SecurityAnalyzer.analyze(
            base_flat=base_flat,
            target_flat=target_flat,
            base_label=base_label,
            target_label=target_label,
            target_tier=target_tier,
        )
        environment_findings = EnvironmentAnalyzer.analyze(
            comparison_result=comparison_result,
            base_label=base_label,
            target_label=target_label,
            target_tier=target_tier,
        )

        # 4. Impact statements on findings
        for finding in [*security_findings, *environment_findings]:
            finding["impact"] = ImpactAnalyzer.describe_security_impact(finding)

        security_findings.sort(key=lambda f: (-severity_rank(f["severity"]), f["key_path"]))
        environment_findings.sort(key=lambda f: (-severity_rank(f["severity"]), f["key_path"]))

        # 5. Risk Scoring
        risk_summary = RiskScorer.score(
            security_findings=security_findings,
            environment_findings=environment_findings,
            missing_count=len(comparison_result.get("missing", [])),
            type_change_count=len(comparison_result.get("type_changes", [])),
            drift_score=comparison_result.get("summary", {}).get("drift_score", 0.0),
        )

        # 6. Actionable Recommendations
        all_findings = [*security_findings, *environment_findings]
        recommendations = RecommendationEngine.generate(
            findings=all_findings,
            missing_items=comparison_result.get("missing", []),
            target_label=target_label,
        )

        return {
            "security_findings": security_findings,
            "environment_findings": environment_findings,
            "sensitive_inventory": {
                "target": target_sensitive,
                "base": base_sensitive,
            },
            "risk": risk_summary,
            "recommendations": recommendations,
        }
