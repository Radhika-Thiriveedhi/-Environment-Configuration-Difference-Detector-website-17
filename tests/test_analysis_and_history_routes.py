"""Integration tests for diagnostic drill-downs and history rerun/delete routes."""


def test_analysis_drilldown_views_by_id(app_factory):
    client = app_factory("anahist", seed_data=True).test_client()
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    for sub in ("missing", "changed", "security", "recommendations"):
        assert client.get(f"/comparison/{cid}/{sub}").status_code == 200
    assert client.get(f"/comparison/{cid}/security?severity=high").status_code == 200


def test_history_rerun_and_delete(app_factory):
    client = app_factory("histrun", seed_data=True).test_client()
    before = client.get("/api/comparisons").get_json()["count"]
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    assert client.post(f"/history/{cid}/rerun", follow_redirects=True).status_code == 200
    assert client.get("/api/comparisons").get_json()["count"] == before + 1
    assert client.post(f"/history/{cid}/delete", follow_redirects=True).status_code == 200
    assert client.get("/api/comparisons").get_json()["count"] == before


def test_analysis_missing_comparison_redirects(app_factory):
    client = app_factory("anamiss", seed_data=True).test_client()
    for sub in ("missing", "changed", "security", "recommendations"):
        resp = client.get(f"/comparison/9999/{sub}", follow_redirects=True)
        assert resp.status_code == 200 and b"Comparison not found" in resp.data


def test_analysis_empty_workspace_renders(app_factory):
    client = app_factory("anaemp", seed_data=False).test_client()
    for path in ("/analysis/missing", "/analysis/changed", "/analysis/security", "/analysis/recommendations"):
        assert client.get(path).status_code == 200 and b"No comparison selected" in client.get(path).data


def test_audit_run_selector_renders(app_factory):
    client = app_factory("audsel", seed_data=True).test_client()
    for path in ("/analysis/missing", "/analysis/changed", "/analysis/recommendations", "/analysis/security"):
        html = client.get(path).get_data(as_text=True)
        assert "Audit Run:" in html


def test_history_risk_filter(app_factory):
    client = app_factory("hflt", seed_data=True).test_client()
    assert client.get("/history?risk_level=Critical").status_code == 200
    assert client.get("/history?q=UnknownXYZ&risk_level=all").status_code == 200


def test_history_delete_missing_safe(app_factory):
    resp = app_factory("hdelm", seed_data=False).test_client().post("/history/9999/delete", follow_redirects=True)
    assert resp.status_code == 200 and b"not found" in resp.data


def test_history_rerun_preset_comparison(app_factory):
    client = app_factory("histpre", seed_data=True).test_client()
    client.post("/compare", data={"action": "preset", "preset": "ini_dev_vs_prod"})
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    assert client.post(f"/history/{cid}/rerun", follow_redirects=True).status_code == 200


def test_history_rerun_missing_safe(app_factory):
    resp = app_factory("hrunmis", seed_data=False).test_client().post("/history/9999/rerun", follow_redirects=True)
    assert resp.status_code == 200 and b"not found" in resp.data
