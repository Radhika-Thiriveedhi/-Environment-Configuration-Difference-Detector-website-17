"""Security tests covering headers, redirect validation, path traversal, and CSV escaping."""

import pytest

from utils.security import (
    audit_runtime_config,
    compute_sha256,
    is_safe_redirect_url,
    safe_resolve_path,
    sanitize_csv_cell,
)


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/dashboard", True),
        ("/comparison/1", True),
        ("//evil.example/hijack", False),
        ("https://external.example/phish", False),
        ("/\\bad", False),
        ("", False),
    ],
)
def test_is_safe_redirect_url(target, expected):
    assert is_safe_redirect_url(target) is expected


def test_runtime_config_audit_flags_default_secret(app_factory):
    app = app_factory("cfg", seed_data=False)
    rep = audit_runtime_config(app.config)
    assert rep["httponly_cookie"] is True
    assert rep["samesite"] == "Lax"
    assert rep["weak_secret_warning"] is True


def test_security_response_headers_present(app_factory):
    client = app_factory("hdr", seed_data=False).test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_csv_formula_and_hash_helpers(tmp_path):
    for dangerous in ("=CMD()", "+1+1", "-2+3", "@SUM"):
        assert sanitize_csv_cell(dangerous).startswith("'")
    assert sanitize_csv_cell("app.port") == "app.port"
    assert sanitize_csv_cell(42) == 42
    assert len(compute_sha256(b"configwatch")) == 64
    safe = safe_resolve_path(tmp_path, "../../evil/dev.json")
    assert safe.parent == tmp_path.resolve() and safe.name == "dev.json"


def test_branded_404_error_page(app_factory):
    resp = app_factory("e404", seed_data=False).test_client().get("/nonexistent-route-cw")
    assert resp.status_code == 404 and b"Page Not Found" in resp.data


def test_api_endpoints_security_headers(app_factory):
    client = app_factory("apihd", seed_data=True).test_client()
    for path in ("/api/health", "/api/environments", "/api/comparisons", "/api/diagnostics"):
        r = client.get(path)
        assert r.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
        assert r.headers.get("X-Content-Type-Options") == "nosniff"


def test_referrer_policy_header_set(app_factory):
    r = app_factory("refp", seed_data=False).test_client().get("/dashboard")
    assert r.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_safe_resolve_strips_dirs(tmp_path):
    resolved = safe_resolve_path(tmp_path, "sub/folder/prod.yaml")
    assert resolved.parent == tmp_path.resolve() and resolved.name == "prod.yaml"


def test_csv_export_neutralizes_formulas(app_factory, tmp_path):
    from services.comparison_service import ComparisonService
    from services.report_service import ReportService

    app = app_factory("csvinj", seed_data=False)
    with app.app_context():
        comp = ComparisonService._execute_and_persist({"app": {"formula": "=CMD|'/C calc'!A0"}}, {"app": {"formula": "+SUM(1,2)"}}, "A", "B", "json", "json", "CSV Check")
        rep = ReportService.generate_csv(comp["id"], reports_dir=tmp_path, mask_secrets=False)
        csv_text = open(rep["file_path"], encoding="utf-8").read()
        assert "'=CMD" in csv_text and "'+SUM" in csv_text


def test_audit_runtime_config_strong_secret():
    rep = audit_runtime_config({"SECRET_KEY": "x" * 32, "SESSION_COOKIE_HTTPONLY": True, "SESSION_COOKIE_SAMESITE": "Lax", "MAX_CONTENT_LENGTH": 5242880})
    assert rep["weak_secret_warning"] is False and rep["max_content_mb"] == 5.0
