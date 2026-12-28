"""Integration tests for environment CRUD, snapshot activation, and quick compare."""


def test_environment_add_edit_and_delete(app_factory):
    client = app_factory("envcrud", seed_data=False).test_client()
    resp = client.post("/environments/add", data={"name": "Perf Lab", "tier": "testing", "region": "us-east-1"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Perf Lab" in resp.data
    eid = client.get("/api/environments").get_json()["environments"][0]["id"]
    assert client.post(f"/environments/{eid}/edit", data={"name": "Perf Lab v2", "tier": "testing"}, follow_redirects=True).status_code == 200
    assert client.post(f"/environments/{eid}/delete", follow_redirects=True).status_code == 200
    assert client.get("/api/environments").get_json()["count"] == 0


def test_activate_and_quick_compare(app_factory):
    client = app_factory("envcmp", seed_data=True).test_client()
    assert client.post("/environments/config/1/activate", data={"environment_id": "1"}, follow_redirects=True).status_code == 200
    assert client.post("/environments/quick-compare", data={"base_env_id": "1", "target_env_id": "4"}, follow_redirects=True).status_code == 200
    assert client.get("/environments/9999/edit", follow_redirects=True).status_code == 200


def test_short_env_name_rejected(app_factory):
    resp = app_factory("shortenv", seed_data=False).test_client().post("/environments/add", data={"name": "A", "tier": "custom"}, follow_redirects=True)
    assert resp.status_code == 200 and b"between 2 and 50 characters" in resp.data
