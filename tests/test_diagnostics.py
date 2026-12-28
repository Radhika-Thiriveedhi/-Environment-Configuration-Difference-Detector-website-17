"""Unit and API tests for ConfigWatch engine diagnostics helpers."""

from analyzer.diagnostics import summarize_drift_totals, summarize_engine_capabilities


def test_engine_capabilities_summary(app_factory):
    app = app_factory("diag", seed_data=False)
    cap = summarize_engine_capabilities(app.config)
    assert {"json", "yaml", "ini", "toml"}.issubset(set(cap["supported_formats"]))
    assert "production" in cap["environment_tiers"]
    assert cap["max_upload_mb"] == 5.0
