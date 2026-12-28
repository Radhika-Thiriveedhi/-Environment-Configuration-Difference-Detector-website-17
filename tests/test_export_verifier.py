"""Tests verifying PDF, CSV, and JSON report artifact integrity."""

from services.export_verifier import verify_export_file
from services.report_service import ReportService


def test_generated_reports_pass_export_verifier(app_factory, tmp_path):
    app = app_factory("expver", seed_data=True)
    with app.app_context():
        rep_dir = tmp_path / "exports_check"
        for fn in (ReportService.generate_pdf, ReportService.generate_csv, ReportService.generate_json):
            rep = fn(1, reports_dir=rep_dir, mask_secrets=True)
            check = verify_export_file(rep["file_path"])
            assert check["exists"] is True and check["valid"] is True and check["size_bytes"] > 0


def test_missing_export_file_returns_invalid(tmp_path):
    res = verify_export_file(tmp_path / "missing.pdf")
    assert res["exists"] is False and res["valid"] is False
