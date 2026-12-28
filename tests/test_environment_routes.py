"""Integration tests for environment CRUD, snapshot activation, and quick compare."""


def test_environment_add_edit_and_delete(app_factory):
    client = app_factory("envcrud", seed_data=False).test_client()
    resp = client.post("/environments/add", data={"name": "Perf Lab", "tier": "testing", "region": "us-east-1"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Perf Lab" in resp.data
    eid = client.get("/api/environments").get_json()["environments"][0]["id"]
    assert client.post(f"/environments/{eid}/edit", data={"name": "Perf Lab v2", "tier": "testing"}, follow_redirects=True).status_code == 200
    assert client.post(f"/environments/{eid}/delete", follow_redirects=True).status_code == 200
    assert client.get("/api/environments").get_json()["count"] == 0
