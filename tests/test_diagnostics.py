"""Unit and API tests for ConfigWatch engine diagnostics helpers."""

from analyzer.diagnostics import summarize_drift_totals, summarize_engine_capabilities


def test_engine_capabilities_summary(app_factory):
    app = app_factory("diag", seed_data=False)
    cap = summarize_engine_capabilities(app.config)
    assert {"json", "yaml", "ini", "toml"}.issubset(set(cap["supported_formats"]))
    assert "production" in cap["environment_tiers"]
    assert cap["max_upload_mb"] == 5.0


def test_api_diagnostics_endpoint(app_factory):
    client = app_factory("diagapi", seed_data=True).test_client()
    data = client.get("/api/diagnostics").get_json()
    assert data["ok"] is True
    assert "supported_formats" in data["capabilities"]
    assert data["latest_drift"]["affected_section_count"] >= 0


def test_diagnostics_empty_summary():
    out = summarize_drift_totals({})
    assert out["total_differences"] == 0 and out["affected_section_count"] == 0


def test_api_health_security_keys(app_factory):
    h = app_factory("hsec", seed_data=False).test_client().get("/api/health").get_json()
    assert h["security"]["httponly_cookie"] is True and h["security"]["samesite"] == "Lax"


def test_diagnostics_api_sections_nonempty(app_factory):
    data = app_factory("diagsec", seed_data=True).test_client().get("/api/diagnostics").get_json()
    assert isinstance(data["latest_drift"]["affected_sections"], list)
    assert data["latest_drift"]["total_differences"] > 0


def test_diagnostics_api_unseeded_zero(app_factory):
    data = app_factory("diagun", seed_data=False).test_client().get("/api/diagnostics").get_json()
    assert data["latest_drift"]["total_differences"] == 0
