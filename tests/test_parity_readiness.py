"""Unit and API tests for environment promotion readiness and secret parity audits."""

from analyzer.parity_readiness import (
    audit_environment_readiness,
    evaluate_secret_compliance,
    format_parity_headline,
    format_promotion_gate_badge,
    summarize_section_key_density,
    summarize_workspace_parity_readiness,
)


def test_secret_compliance_and_gate_badges():
    clean = evaluate_secret_compliance({"database.password": "${DB_PASS}", "app.port": 8080}, "Production")
    assert clean["compliant"] is True and clean["compliance_pct"] == 100.0
    assert format_promotion_gate_badge(100.0, 0, True)["label"] == "Promotion Ready"
    assert format_promotion_gate_badge(50.0, 1, True)["label"] == "Blocked"
    assert format_promotion_gate_badge(50.0, 1, False)["label"] == "Needs Hardening"
