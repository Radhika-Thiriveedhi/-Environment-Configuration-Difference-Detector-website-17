"""Integration tests for /compare presets, environments, and comparison detail JSON."""


def test_preset_and_environment_comparisons(app_factory):
    client = app_factory("cmproute", seed_data=True).test_client()
    p_resp = client.post("/compare", data={"action": "preset", "preset": "staging_vs_prod"}, follow_redirects=True)
    assert p_resp.status_code == 200 and b"Staging (YAML) vs Production (YAML)" in p_resp.data
    e_resp = client.post("/compare", data={"action": "environments", "base_env_id": "1", "target_env_id": "4"}, follow_redirects=True)
    assert e_resp.status_code == 200 and b"Side-by-Side Diff" in e_resp.data


def test_comparison_detail_json_and_404(app_factory):
    client = app_factory("cmpjson", seed_data=True).test_client()
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    j = client.get(f"/api/comparison/{cid}").get_json()
    assert j["id"] == cid and "summary" in j
    assert client.get("/comparison/9999", follow_redirects=True).status_code == 200


def test_ini_sample_preset_comparison(app_factory):
    client = app_factory("inipres", seed_data=True).test_client()
    resp = client.post("/compare", data={"action": "preset", "preset": "ini_dev_vs_prod"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Development (INI) vs Production (INI)" in resp.data


def test_comparison_service_missing_ids(app_factory):
    import pytest
    from services.comparison_service import ComparisonService

    app = app_factory("cmpguard", seed_data=False)
    with app.app_context():
        with pytest.raises(ValueError):
            ComparisonService.compare_saved_configs(99, 100)


def test_quick_compare_same_env_rejected(app_factory):
    client = app_factory("cmpsame", seed_data=True).test_client()
    resp = client.post("/environments/quick-compare", data={"base_env_id": "1", "target_env_id": "1"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Choose two different environments" in resp.data


def test_compare_page_renders_presets(app_factory):
    html = app_factory("cmppage", seed_data=True).test_client().get("/compare").get_data(as_text=True)
    assert "Side-by-Side" in html or "Compare" in html


def test_compare_same_saved_config_rejected(app_factory):
    client = app_factory("cmpsamecfg", seed_data=True).test_client()
    resp = client.post("/compare", data={"action": "saved", "base_config_id": "1", "target_config_id": "1"}, follow_redirects=True)
    assert resp.status_code == 200 and b"two distinct configurations" in resp.data


def test_compare_invalid_preset_handled(app_factory):
    client = app_factory("cmpbadp", seed_data=True).test_client()
    resp = client.post("/compare", data={"action": "preset", "preset": "unknown_preset"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Unknown sample preset" in resp.data


def test_index_renders_sample_presets(app_factory):
    html = app_factory("idxpr", seed_data=True).test_client().get("/").get_data(as_text=True)
    assert "ConfigWatch" in html and "Development" in html


def test_comparison_json_404_on_missing(app_factory):
    assert app_factory("cjson404", seed_data=False).test_client().get("/api/comparison/9999").status_code == 404
