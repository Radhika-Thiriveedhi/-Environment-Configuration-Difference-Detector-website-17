"""Unit tests for SecurityAnalyzer, SensitiveValueDetector, and RiskScorer."""

from analyzer.risk_scorer import RiskScorer
from analyzer.security_analyzer import SecurityAnalyzer
from analyzer.sensitive_value_detector import SensitiveValueDetector
from utils.masking import mask_secret_value


def test_security_analyzer_flags_prod_risks_and_secret_reuse():
    base_flat = {
        "app.debug": True,
        "security.secret_key": "shared-dev-secret",
        "database.password": "dev-pass",
    }
    sample_token = "sk_" + "live_51TestSecretValue998877"
    target_flat = {
        "app.debug": True,
        "security.secret_key": "shared-dev-secret",
        "security.cors_origins": ["*"],
        "security.ssl_verify": False,
        "integrations.payment_webhook_url": "http://hooks.example.com/pay",
        "integrations.payment_api_key": sample_token,
        "database.password": "${PROD_DB_PASSWORD}",
    }

    findings = SecurityAnalyzer.analyze(
        base_flat=base_flat,
        target_flat=target_flat,
        base_label="Development",
        target_label="Production",
        target_tier="production",
    )
    rules = {f["rule_id"] for f in findings}
    assert {"SEC-001", "SEC-003", "SEC-004", "SEC-005", "SEC-006", "SEC-007"}.issubset(rules)

    # Placeholders should be recognized as safe, literals as exposed
    inventory = SensitiveValueDetector.scan(target_flat, "Production")
    by_key = {item["key_path"]: item for item in inventory}
    assert by_key["database.password"]["exposure_status"] == "placeholder_safe"
    assert by_key["integrations.payment_api_key"]["exposure_status"] == "exposed_literal"
    assert mask_secret_value(sample_token).startswith("sk_")

    score = RiskScorer.score(findings, [], missing_count=1, type_change_count=1, drift_score=30.0)
    assert score["risk_level"] == "Critical"
    assert score["verdict"] == "Block Deployment"
    assert score["risk_score"] >= 70.0


def test_security_flags_prod_debug():
    findings = SecurityAnalyzer.analyze({"app.debug": True}, {"app.debug": True}, "Dev", "Production", "production")
    assert any(f["key_path"] == "app.debug" for f in findings)


def test_aligned_secure_config_has_zero_criticals():
    findings = SecurityAnalyzer.analyze(
        {"app.debug": False, "security.ssl_verify": True},
        {"app.debug": False, "security.ssl_verify": True},
        "Staging",
        "Production",
        "production",
    )
    assert all(f["severity"] != "critical" for f in findings)
