"""Integration tests for ConfigWatch JSON REST API endpoints."""


def test_api_health_and_environments_seeded(app_factory):
    client = app_factory("apienv", seed_data=True).test_client()
    h = client.get("/api/health").get_json()
    assert h["ok"] is True and h["environment_count"] >= 4 and h["comparison_count"] >= 1
    envs = client.get("/api/environments").get_json()
    assert envs["ok"] is True and envs["count"] >= 4
    prod = client.get("/api/environments?tier=production").get_json()
    assert prod["count"] == 1 and prod["environments"][0]["tier"] == "production"


def test_api_comparisons_and_404s(app_factory):
    client = app_factory("apicomp", seed_data=True).test_client()
    comps = client.get("/api/comparisons").get_json()
    assert comps["ok"] is True and comps["count"] >= 1
    cid = comps["comparisons"][0]["id"]
    findings = client.get(f"/api/comparisons/{cid}/findings?severity=critical").get_json()
    assert findings["ok"] is True and findings["comparison_id"] == cid
    assert client.get("/api/environments/9999/summary").status_code == 404
    assert client.get("/api/comparisons/9999/findings").status_code == 404


def test_dashboard_stats_and_html(app_factory):
    client = app_factory("dashst", seed_data=True).test_client()
    assert client.get("/api/dashboard-stats").status_code == 200
    dash = client.get("/dashboard")
    assert dash.status_code == 200 and b"cwChartPayload" in dash.data


def test_api_unknown_tier_empty(app_factory):
    res = app_factory("unktr", seed_data=True).test_client().get("/api/environments?tier=nonexistent").get_json()
    assert res["ok"] is True and res["count"] == 0


def test_api_env_summary_strips_raw_json(app_factory):
    res = app_factory("stripjs", seed_data=True).test_client().get("/api/environments/1/summary").get_json()
    assert res["ok"] is True and res["config_count"] >= 1
    assert "parsed_json" not in res["configs"][0]


def test_api_comparisons_search(app_factory):
    client = app_factory("apicmpq", seed_data=True).test_client()
    empty = client.get("/api/comparisons?q=nomatch_cw_999").get_json()
    assert empty["ok"] is True and empty["count"] == 0


def test_api_findings_unknown_severity_empty(app_factory):
    client = app_factory("apisvf", seed_data=True).test_client()
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    res = client.get(f"/api/comparisons/{cid}/findings?severity=nonexistent").get_json()
    assert res["security_findings"] == [] and res["environment_findings"] == []


def test_api_env_summary_keys(app_factory):
    res = app_factory("envsum", seed_data=True).test_client().get("/api/environments/1/summary").get_json()
    assert res["environment"]["tier"] == "development"
    assert res["configs"][0]["key_count"] > 0


def test_api_comparisons_nonempty_fields(app_factory):
    items = app_factory("cmpflds", seed_data=True).test_client().get("/api/comparisons").get_json()["comparisons"]
    assert all("risk_level" in c and "drift_score" in c for c in items)


def test_legacy_health_probe_ok(app_factory):
    h = app_factory("hlth", seed_data=False).test_client().get("/health").get_json()
    assert h["status"] == "ok" and h["service"] == "ConfigWatch"
