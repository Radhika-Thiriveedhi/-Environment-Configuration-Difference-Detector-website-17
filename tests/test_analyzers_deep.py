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


def test_environment_analyzer_rules():
    from analyzer.environment_analyzer import EnvironmentAnalyzer
    from comparator.config_comparator import ConfigComparator

    comp = ConfigComparator.compare({"database": {"timeout": 10}, "app": {"log_level": "INFO"}}, {"database": {}, "app": {"log_level": "DEBUG"}})
    findings = EnvironmentAnalyzer.analyze(comp, "Staging", "Production", target_tier="production")
    assert isinstance(findings, list)


def test_risk_scorer_all_tiers():
    from analyzer.risk_scorer import RiskScorer

    assert RiskScorer.score([], [], 0, 0, 0.0)["verdict"] == "Aligned & Verified"
    assert RiskScorer.score([{"severity": "medium"}] * 3, [], 0, 0, 0.0)["risk_level"] == "Medium"
    assert RiskScorer.score([{"severity": "high"}], [], 0, 0, 0.0)["risk_level"] == "High"
    capped = RiskScorer.score([{"severity": "critical"}] * 10, [], 5, 5, 50.0)
    assert capped["risk_score"] == 100.0 and capped["risk_level"] == "Critical"


def test_risk_scorer_unknown_severity_fallback():
    from analyzer.risk_scorer import RiskScorer

    res = RiskScorer.score([{"severity": "unknown"}], [], 0, 0, 0.0)
    assert res["severity_counts"]["low"] == 1


def test_sensitive_detector_tokens_and_placeholders():
    from analyzer.sensitive_value_detector import SensitiveValueDetector

    sample = "tok_" + "demo_secret_987654321"
    inv = SensitiveValueDetector.scan({"api.token": sample, "database.password": "${DB_PASS}"}, "Staging")
    by_key = {x["key_path"]: x for x in inv}
    assert by_key["api.token"]["exposure_status"] == "exposed_literal"
    assert by_key["database.password"]["exposure_status"] == "placeholder_safe"


def test_analysis_masks_sensitive_diff_rows():
    from comparator.config_comparator import ConfigComparator
    from services.analysis_service import AnalysisService

    comp = ConfigComparator.compare({"auth": {"api_key": "dev-123456789"}}, {"auth": {"api_key": "prod-987654321"}})
    AnalysisService.analyze(comp, "Dev", "Prod", target_tier="production")
    row = comp["side_by_side_rows"][0]
    assert row["is_sensitive"] is True and row["base_masked"] != "dev-123456789"


def test_recommendations_ordered_priorities():
    recs = RecommendationEngine.generate(
        [{"rule_id": "SEC-001", "severity": "critical", "key_path": "a", "title": "T1", "description": "D1"},
         {"rule_id": "ENV-001", "severity": "high", "key_path": "b", "title": "T2", "description": "D2"}],
        [],
        "Production",
    )
    assert [r["priority"] for r in recs] == list(range(1, len(recs) + 1))
