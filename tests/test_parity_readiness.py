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


def test_section_density_and_headline():
    density = summarize_section_key_density({"db.host": "a", "db.port": 5432, "app.name": "cw"})
    assert density[0] == {"section": "db", "key_count": 2}
    assert "Zero protected" in format_parity_headline([])


def test_parity_api_endpoints(app_factory):
    client = app_factory("parapi", seed_data=True).test_client()
    ws = client.get("/api/analytics/parity").get_json()
    assert ws["ok"] is True and ws["parity"]["evaluated_environments"] >= 4
    single = client.get("/api/environments/4/parity-audit").get_json()
    assert single["ok"] is True and single["audit"]["environment_id"] == 4


def test_missing_environment_parity_404(app_factory):
    assert app_factory("par404", seed_data=False).test_client().get("/api/environments/9999/parity-audit").status_code == 404


def test_hardening_unblocks_protected_tier(app_factory):
    client = app_factory("parfix", seed_data=False).test_client()
    client.post("/environments/add", data={"name": "Secure Prod", "tier": "production"})
    client.post("/upload", data={"mode": "paste", "environment_id": "1", "file_format": "json", "raw_text": '{"security":{"secret_key":"dev-plain-literal"}}'})
    assert client.get("/api/environments/1/parity-audit").get_json()["audit"]["promotion_gate"]["label"] == "Blocked"
    client.post("/upload", data={"mode": "paste", "environment_id": "1", "file_format": "json", "raw_text": '{"security":{"secret_key":"${PROD_SECRET}"}}'})
    assert client.get("/api/environments/1/parity-audit").get_json()["audit"]["promotion_gate"]["label"] == "Promotion Ready"


def test_empty_workspace_parity_grade_a():
    assert summarize_workspace_parity_readiness([]) == {"evaluated_environments": 0, "ready_count": 0, "blocked_count": 0, "grade": "A"}


def test_parity_endpoint_headers(app_factory):
    resp = app_factory("parhdr", seed_data=False).test_client().get("/api/analytics/parity")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_audit_environment_without_config():
    res = audit_environment_readiness({"id": 2, "name": "Empty", "tier": "testing", "is_protected": 0}, None)
    assert res["has_active_config"] is False and res["total_keys"] == 0 and res["compliance"]["compliant"] is True


def test_workspace_parity_grade_b_and_c():
    b_res = summarize_workspace_parity_readiness([{"promotion_gate": {"label": "Needs Hardening"}}])
    assert b_res["grade"] == "B" and b_res["blocked_count"] == 0
    c_res = summarize_workspace_parity_readiness([{"promotion_gate": {"label": "Blocked"}, "environment_name": "Prod", "compliance": {"exposed_literals": 2}}])
    assert c_res["grade"] == "C" and c_res["blocked_count"] == 1


def test_headline_lists_blocked_env():
    msg = format_parity_headline([{"environment_name": "Prod-EU", "promotion_gate": {"label": "Blocked"}, "compliance": {"exposed_literals": 3}}])
    assert "Prod-EU (3 exposed)" in msg
