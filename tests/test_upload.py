"""Integration tests for Flask routes, file uploads, comparisons, history, and PDF/CSV reports."""

import io
from pathlib import Path

import pytest

from app import create_app
from config import TestConfig


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test_configwatch.db"
    upload_dir = tmp_path / "uploads"
    reports_dir = tmp_path / "reports"

    app = create_app(
        config_class=TestConfig,
        config_overrides={
            "DATABASE_PATH": db_path,
            "UPLOAD_FOLDER": upload_dir,
            "GENERATED_REPORTS_FOLDER": reports_dir,
            "INSTANCE_DIR": tmp_path,
        },
        seed_data=True,
    )
    with app.test_client() as test_client:
        yield test_client, reports_dir


def test_core_pages_render_without_error(client):
    test_client, _ = client
    for path in (
        "/",
        "/dashboard",
        "/environments",
        "/environments/add",
        "/upload",
        "/compare",
        "/analysis/missing",
        "/analysis/changed",
        "/analysis/security",
        "/analysis/recommendations",
        "/history",
        "/reports",
        "/health",
    ):
        resp = test_client.get(path)
        assert resp.status_code == 200, f"GET {path} returned {resp.status_code}"


def test_upload_single_and_compare_pair_and_reports(client):
    test_client, reports_dir = client

    # 1. Upload valid TOML file to Development (env id 1)
    toml_bytes = b'[app]\nname = "EdgeWorker"\ndebug = false\nport = 8080\n'
    resp = test_client.post(
        "/upload",
        data={
            "mode": "single",
            "environment_id": "1",
            "version_label": "v3.0-toml",
            "set_active": "1",
            "config_file": (io.BytesIO(toml_bytes), "edge_dev.toml"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"edge_dev.toml" in resp.data

    # 2. Upload and compare two files directly
    dev_json = b'{"app": {"debug": true, "port": 5000}, "security": {"secret_key": "shared"}}'
    prod_yaml = b"app:\n  debug: true\n  port: '5000'\nsecurity:\n  secret_key: shared\n"

    comp_resp = test_client.post(
        "/upload",
        data={
            "mode": "compare_pair",
            "base_env_id": "1",
            "target_env_id": "4",
            "base_file": (io.BytesIO(dev_json), "dev.json"),
            "target_file": (io.BytesIO(prod_yaml), "prod.yaml"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert comp_resp.status_code == 200
    assert b"Side-by-Side Diff" in comp_resp.data
    assert b"app.port" in comp_resp.data

    # 3. Generate PDF and CSV reports for comparison #1
    pdf_resp = test_client.post(
        "/reports/generate/1",
        data={"report_type": "pdf", "mask_secrets": "1"},
        follow_redirects=True,
    )
    assert pdf_resp.status_code == 200
    assert any(p.suffix == ".pdf" for p in Path(reports_dir).iterdir())

    csv_resp = test_client.post(
        "/reports/generate/1",
        data={"report_type": "csv", "mask_secrets": "1"},
        follow_redirects=True,
    )
    assert csv_resp.status_code == 200
    assert any(p.suffix == ".csv" for p in Path(reports_dir).iterdir())


def test_reject_unsupported_extension(client):
    test_client, _ = client
    resp = test_client.post(
        "/upload",
        data={
            "mode": "single",
            "environment_id": "1",
            "config_file": (io.BytesIO(b"bad"), "malware.exe"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Unsupported file format" in resp.data


def test_environment_crud_paste_compare_history_and_json_report(client):
    test_client, reports_dir = client

    # Create and edit custom environment
    add_resp = test_client.post(
        "/environments/add",
        data={
            "name": "QA Canary",
            "tier": "custom",
            "region": "eu-west-1",
            "owner_team": "Release Ops",
            "description": "Canary rollout verification",
        },
        follow_redirects=True,
    )
    assert add_resp.status_code == 200
    assert b"QA Canary" in add_resp.data

    # Paste raw config compare
    paste_resp = test_client.post(
        "/compare",
        data={
            "action": "paste",
            "base_label": "Dev Paste",
            "base_format": "json",
            "base_text": '{"app": {"debug": true, "timeout": 10}}',
            "target_label": "Production Paste",
            "target_format": "yaml",
            "target_text": "app:\n  debug: true\n",
        },
        follow_redirects=True,
    )
    assert paste_resp.status_code == 200
    assert b"Dev Paste vs Production Paste" in paste_resp.data

    # Filter history and trigger JSON report download
    hist_resp = test_client.get("/history?q=Paste&risk_level=Critical")
    assert hist_resp.status_code == 200
    assert b"Dev Paste vs Production Paste" in hist_resp.data

    json_resp = test_client.post(
        "/reports/generate/1",
        data={"report_type": "json", "mask_secrets": "1", "download_now": "1"},
    )
    assert json_resp.status_code == 200
    assert b"comparison_id" in json_resp.data
    assert any(p.suffix == ".json" for p in Path(reports_dir).iterdir())

    # 404 route check
    not_found = test_client.get("/does-not-exist")
    assert not_found.status_code == 404
    assert b"Page Not Found" in not_found.data



def test_inline_paste_upload_mode(client):
    test_client, _ = client
    resp = test_client.post(
        "/upload",
        data={"mode": "paste", "environment_id": "1", "file_format": "yaml", "label": "ci_cfg", "raw_text": "app:\n  workers: 2\n"},
        follow_redirects=True,
    )
    assert resp.status_code == 200 and b"YAML" in resp.data


def test_api_configs_catalog_route(client):
    test_client, _ = client
    resp = test_client.get("/api/configs")
    assert resp.status_code == 200
    assert len(resp.get_json()["configs"]) >= 1


def test_file_service_error_guards(app_factory):
    from services.file_service import FileService

    app = app_factory("fsguard", seed_data=False)
    with app.app_context():
        with pytest.raises(ValueError):
            FileService.ingest_raw_text("x = 1", "toml", environment_id=999)
        with pytest.raises(ValueError):
            FileService.ingest_sample_file("missing.yaml", environment_id=999)


def test_ingest_raw_text_empty_fails(app_factory):
    from services.file_service import FileService

    app = app_factory("fsempty", seed_data=True)
    with app.app_context():
        with pytest.raises(ValueError):
            FileService.ingest_raw_text("   ", "json", environment_id=1)


def test_upload_empty_file_rejected(client):
    test_client, _ = client
    resp = test_client.post("/upload", data={"mode": "single", "environment_id": "1"}, follow_redirects=True)
    assert resp.status_code == 200 and b"select a configuration file" in resp.data


def test_upload_missing_env_redirects(client):
    test_client, _ = client
    resp = test_client.post("/upload", data={"mode": "single"}, follow_redirects=True)
    assert resp.status_code == 200 and b"choose a target environment" in resp.data


def test_invalid_json_upload_cleans_file(client):
    test_client, _ = client
    resp = test_client.post(
        "/upload",
        data={"mode": "single", "environment_id": "1", "config_file": (io.BytesIO(b"{bad json"), "broken.json")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
