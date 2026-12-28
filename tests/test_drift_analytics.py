"""Unit and API tests for weighted configuration drift analytics."""

from analyzer.drift_analytics import (
    classify_drift_exposure_band,
    compute_weighted_drift_index,
    rank_drifting_sections,
    summarize_workspace_drift,
)


def test_weighted_drift_and_exposure_bands():
    empty = compute_weighted_drift_index({"total_unique_keys": 0})
    assert empty["weighted_index"] == 0.0 and empty["drift_band"] == "Aligned"
    heavy = compute_weighted_drift_index({"missing_count": 4, "type_change_count": 2, "changed_count": 2, "extra_count": 0, "total_unique_keys": 8})
    assert heavy["weighted_index"] >= 50.0 and heavy["drift_band"] == "Critical"
    assert classify_drift_exposure_band(10.0, 0)["band"] == "Aligned"


def test_rank_drifting_sections_order():
    ranked = rank_drifting_sections(
        {
            "ui": {"missing": 0, "changed": 1, "extra": 0, "type_change": 0, "total": 1},
            "security": {"missing": 2, "changed": 1, "extra": 0, "type_change": 1, "total": 4},
        }
    )
    assert ranked[0]["section"] == "security" and ranked[0]["pressure"] > ranked[1]["pressure"]


def test_drift_analytics_api_endpoints(app_factory):
    client = app_factory("driftapi", seed_data=True).test_client()
    ws = client.get("/api/analytics/drift").get_json()
    assert ws["ok"] is True and ws["analytics"]["evaluated_runs"] >= 1
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    single = client.get(f"/api/comparisons/{cid}/drift-analytics").get_json()
    assert single["ok"] is True and single["analytics"]["comparison_id"] == cid


def test_drift_analytics_missing_404(app_factory):
    assert app_factory("dr404", seed_data=False).test_client().get("/api/comparisons/9999/drift-analytics").status_code == 404


def test_empty_workspace_drift_summary():
    assert summarize_workspace_drift([]) == {"evaluated_runs": 0, "average_weighted_index": 0.0, "high_exposure_runs": 0}


def test_moderate_exposure_band():
    assert classify_drift_exposure_band(25.0, 0)["band"] == "Moderate Drift"


def test_format_hotspot_headline():
    from analyzer.drift_analytics import format_hotspot_headline

    assert "Zero drifting" in format_hotspot_headline([])
    assert "security (3 diffs)" in format_hotspot_headline([{"section": "security", "total": 3}])


def test_drift_api_security_headers(app_factory):
    resp = app_factory("drhdr", seed_data=False).test_client().get("/api/analytics/drift")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_summarize_empty_comparison_safe():
    from analyzer.drift_analytics import summarize_comparison_drift_analytics

    out = summarize_comparison_drift_analytics({"id": 7, "title": "Empty", "result": {}})
    assert out["comparison_id"] == 7 and out["weighted_drift"]["drift_band"] == "Aligned"


def test_weighted_drift_index_capped():
    res = compute_weighted_drift_index({"missing_count": 100, "total_unique_keys": 5})
    assert res["weighted_index"] == 100.0
