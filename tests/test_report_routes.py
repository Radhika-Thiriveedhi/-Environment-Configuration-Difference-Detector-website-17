"""Integration tests for report generation, safe download, and deletion routes."""


def test_report_generate_download_and_delete(app_factory):
    client = app_factory("reprt", seed_data=True).test_client()
    cid = client.get("/api/comparisons").get_json()["comparisons"][0]["id"]
    assert client.post("/reports/generate", data={"comparison_id": str(cid), "report_type": "json", "mask_secrets": "1"}, follow_redirects=True).status_code == 200
    with client.get("/reports/download/1") as dl:
        assert dl.status_code == 200 and b"differences" in dl.data
    assert client.post("/reports/1/delete", follow_redirects=True).status_code == 200


def test_unsupported_report_type_rejected(app_factory):
    client = app_factory("repbad", seed_data=True).test_client()
    resp = client.post("/reports/generate", data={"comparison_id": "1", "report_type": "xml"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Unsupported report type" in resp.data


def test_missing_report_download_redirects(app_factory):
    resp = app_factory("repmis", seed_data=True).test_client().get("/reports/download/9999", follow_redirects=True)
    assert resp.status_code == 200 and b"Report not found" in resp.data


def test_reports_generate_missing_id_warns(app_factory):
    resp = app_factory("repmisid", seed_data=False).test_client().post("/reports/generate", data={"report_type": "pdf"}, follow_redirects=True)
    assert resp.status_code == 200 and b"Select a comparison run" in resp.data
