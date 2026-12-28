"""Report generation, listing, download, and deletion routes."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for

from models.comparison_model import ComparisonModel
from models.report_model import ReportModel
from services.report_service import ReportService
from utils.security import safe_resolve_path

report_bp = Blueprint("reports", __name__)


@report_bp.route("/reports")
def list_reports():
    """Render the audit reports archive and generator form."""
    reports = ReportModel.list_all()
    comparisons = ComparisonModel.list_all(limit=50)
    return render_template(
        "reports.html",
        reports=reports,
        comparisons=comparisons,
    )


@report_bp.route("/reports/generate", methods=["POST"])
@report_bp.route("/reports/generate/<int:comparison_id>", methods=["POST"])
def generate_report(comparison_id: int | None = None):
    """Generate a PDF, CSV, or JSON report for a comparison and optionally download immediately."""
    target_comp_id = comparison_id or request.form.get("comparison_id", type=int)
    report_type = request.form.get("report_type", "pdf").strip().lower()
    mask_secrets = request.form.get("mask_secrets", "1") in {"1", "true", "on", "yes"}
    download_now = request.form.get("download_now") in {"1", "true", "on", "yes"}

    if not target_comp_id:
        flash("Select a comparison run before generating a report.", "warning")
        return redirect(url_for("reports.list_reports"))

    try:
        if report_type == "pdf":
            report = ReportService.generate_pdf(target_comp_id, mask_secrets=mask_secrets)
        elif report_type == "csv":
            report = ReportService.generate_csv(target_comp_id, mask_secrets=mask_secrets)
        elif report_type == "json":
            report = ReportService.generate_json(target_comp_id, mask_secrets=mask_secrets)
        else:
            flash("Unsupported report type. Choose PDF, CSV, or JSON.", "danger")
            return redirect(url_for("reports.list_reports"))
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("reports.list_reports"))

    if download_now:
        return send_file(
            report["file_path"],
            as_attachment=True,
            download_name=report["filename"],
        )

    flash(f"Generated {report_type.upper()} report '{report['filename']}'.", "success")
    return redirect(url_for("reports.list_reports"))


@report_bp.route("/reports/download/<int:report_id>")
def download_report(report_id: int):
    """Serve a generated report file safely as an attachment."""
    report = ReportModel.get_by_id(report_id)
    if not report:
        flash("Report not found.", "warning")
        return redirect(url_for("reports.list_reports"))

    reports_dir = Path(current_app.config["GENERATED_REPORTS_FOLDER"])
    try:
        resolved = safe_resolve_path(reports_dir, report["filename"])
    except ValueError:
        flash("Invalid report path.", "danger")
        return redirect(url_for("reports.list_reports"))

    if not resolved.is_file():
        flash("Report file is no longer on disk.", "warning")
        return redirect(url_for("reports.list_reports"))

    return send_file(resolved, as_attachment=True, download_name=report["filename"])


@report_bp.route("/reports/<int:report_id>/delete", methods=["POST"])
def delete_report(report_id: int):
    """Delete a generated report file and its database record."""
    report = ReportModel.get_by_id(report_id)
    if report:
        reports_dir = Path(current_app.config["GENERATED_REPORTS_FOLDER"])
        try:
            resolved = safe_resolve_path(reports_dir, report["filename"])
            resolved.unlink(missing_ok=True)
        except ValueError:
            pass
        ReportModel.delete(report_id)
        flash("Report deleted.", "success")
    else:
        flash("Report not found.", "warning")
    return redirect(url_for("reports.list_reports"))
