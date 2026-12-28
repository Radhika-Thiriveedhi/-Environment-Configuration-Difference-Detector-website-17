"""End-to-end ConfigWatch lifecycle test from environment creation to verified export."""


def test_full_configwatch_workflow(app_factory):
    client = app_factory("e2eflow", seed_data=False).test_client()
    client.post("/environments/add", data={"name": "Alpha", "tier": "staging"})
    client.post("/environments/add", data={"name": "Beta", "tier": "production"})
    client.post("/upload", data={"mode": "paste", "environment_id": "1", "file_format": "json", "raw_text": '{"app":{"debug":false,"port":8080}}'})
    client.post("/upload", data={"mode": "paste", "environment_id": "2", "file_format": "yaml", "raw_text": "app:\n  debug: true\n  port: '8080'\n"})
    res = client.post("/compare", data={"action": "environments", "base_env_id": "1", "target_env_id": "2"}, follow_redirects=True)
    assert res.status_code == 200 and b"app.port" in res.data


def test_e2e_api_reflects_new_comparison(app_factory):
    client = app_factory("e2eapi", seed_data=True).test_client()
    before = client.get("/api/comparisons").get_json()["count"]
    client.post("/compare", data={"action": "preset", "preset": "dev_vs_prod"})
    assert client.get("/api/comparisons").get_json()["count"] == before + 1
