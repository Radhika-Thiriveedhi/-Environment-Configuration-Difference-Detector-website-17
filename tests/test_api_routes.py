"""Integration tests for ConfigWatch JSON REST API endpoints."""


def test_api_health_and_environments_seeded(app_factory):
    client = app_factory("apienv", seed_data=True).test_client()
    h = client.get("/api/health").get_json()
    assert h["ok"] is True and h["environment_count"] >= 4 and h["comparison_count"] >= 1
    envs = client.get("/api/environments").get_json()
    assert envs["ok"] is True and envs["count"] >= 4
    prod = client.get("/api/environments?tier=production").get_json()
    assert prod["count"] == 1 and prod["environments"][0]["tier"] == "production"
