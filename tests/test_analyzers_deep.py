"""Unit tests for ImpactAnalyzer and RecommendationEngine rules."""

from analyzer.impact_analyzer import ImpactAnalyzer
from analyzer.recommendation_engine import RecommendationEngine


def test_impact_classifier_and_recommendations():
    sev = ImpactAnalyzer.classify_diff_severity("security.secret_key", "changed")
    assert sev in {"critical", "high"}
    recs = RecommendationEngine.generate(
        findings=[{"rule_id": "SEC-001", "severity": "critical", "key_path": "security.secret_key", "title": "Secret", "description": "Hardcoded"}],
        missing_items=[{"key_path": "database.ssl_mode", "base_value": "require"}],
        target_label="Production",
    )
    assert len(recs) >= 1 and recs[0]["priority"] == 1
