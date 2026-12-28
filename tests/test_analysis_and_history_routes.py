"""Integration tests for diagnostic drill-downs and history rerun/delete routes."""


def test_analysis_drilldown_views_by_id(app_factory):
    client = app_factory("anahist", seed_data=True).test_client()
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    for sub in ("missing", "changed", "security", "recommendations"):
        assert client.get(f"/comparison/{cid}/{sub}").status_code == 200
    assert client.get(f"/comparison/{cid}/security?severity=high").status_code == 200
