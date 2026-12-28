"""Integration tests for /compare presets, environments, and comparison detail JSON."""


def test_preset_and_environment_comparisons(app_factory):
    client = app_factory("cmproute", seed_data=True).test_client()
    p_resp = client.post("/compare", data={"action": "preset", "preset": "staging_vs_prod"}, follow_redirects=True)
    assert p_resp.status_code == 200 and b"Staging (YAML) vs Production (YAML)" in p_resp.data
    e_resp = client.post("/compare", data={"action": "environments", "base_env_id": "1", "target_env_id": "4"}, follow_redirects=True)
    assert e_resp.status_code == 200 and b"Side-by-Side Diff" in e_resp.data
