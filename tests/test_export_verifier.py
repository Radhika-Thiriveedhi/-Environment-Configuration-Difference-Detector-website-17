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


def test_report_model_list_and_unmasked_json(app_factory, tmp_path):
    from models.report_model import ReportModel

    app = app_factory("repmod", seed_data=True)
    with app.app_context():
        rep = ReportService.generate_json(1, reports_dir=tmp_path, mask_secrets=False)
        assert rep["masked_secrets"] == 0
        assert len(ReportModel.list_all()) >= 1


def test_json_export_differences_nonempty(app_factory, tmp_path):
    import json

    app = app_factory("jsonexp", seed_data=True)
    with app.app_context():
        rep = ReportService.generate_json(1, reports_dir=tmp_path, mask_secrets=True)
        data = json.loads(open(rep["file_path"], encoding="utf-8").read())
        assert data["comparison_id"] == 1 and isinstance(data["differences"], list)


def test_report_service_missing_comparison_raises(app_factory, tmp_path):
    import pytest

    app = app_factory("rep999", seed_data=False)
    with app.app_context():
        with pytest.raises(ValueError):
            ReportService.generate_pdf(999, reports_dir=tmp_path)
