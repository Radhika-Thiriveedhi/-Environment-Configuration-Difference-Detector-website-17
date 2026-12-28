"""Service layer for exporting PDF (ReportLab), CSV (Pandas), and JSON comparison reports."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from flask import current_app, has_app_context
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import Config
from models.comparison_model import ComparisonModel
from models.report_model import ReportModel
from utils.helpers import format_timestamp, slugify, truncate_text
from utils.security import safe_resolve_path, sanitize_csv_cell


def _resolve_reports_dir(reports_dir: str | Path | None) -> Path:
    if reports_dir is not None:
        path = Path(reports_dir)
    elif has_app_context() and current_app.config.get("GENERATED_REPORTS_FOLDER"):
        path = Path(current_app.config["GENERATED_REPORTS_FOLDER"])
    else:
        path = Path(Config.GENERATED_REPORTS_FOLDER)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _report_table_style(header_bg, stone_bg, border_col) -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), header_bg),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, stone_bg]),
            ("GRID", (0, 0), (-1, -1), 0.4, border_col),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
    )


def _save_report_metadata(
    comparison_id: int,
    report_type: str,
    filename: str,
    out_path: Path,
    mask_secrets: bool,
    db_path: str | Path | None,
) -> dict[str, Any]:
    report_id = ReportModel.create(
        comparison_id=comparison_id,
        report_type=report_type,
        filename=filename,
        file_path=str(out_path),
        file_size=out_path.stat().st_size,
        masked_secrets=mask_secrets,
        db_path=db_path,
    )
    return ReportModel.get_by_id(report_id, db_path=db_path) or {"id": report_id, "file_path": str(out_path)}


class ReportService:
    """Generates downloadable PDF, CSV, and JSON reports for any stored comparison."""

    @classmethod
    def generate_pdf(
        cls,
        comparison_id: int,
        reports_dir: str | Path | None = None,
        mask_secrets: bool = True,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Build a multi-section PDF audit report with ReportLab and save metadata."""
        comp = ComparisonModel.get_by_id(comparison_id, db_path=db_path)
        if not comp:
            raise ValueError("Comparison not found.")

        out_dir = _resolve_reports_dir(reports_dir)
        slug = slugify(comp["title"])[:36]
        filename = f"configwatch_{slug}_{comparison_id}_{uuid.uuid4().hex[:6]}.pdf"
        out_path = safe_resolve_path(out_dir, filename)

        result = comp["result"]
        summary = result["summary"]
        analysis = result["analysis"]
        risk = analysis["risk"]

        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=letter,
            leftMargin=0.55 * inch,
            rightMargin=0.55 * inch,
            topMargin=0.55 * inch,
            bottomMargin=0.55 * inch,
            title=f"ConfigWatch Report - {comp['title']}",
        )

        styles = getSampleStyleSheet()
        charcoal = colors.HexColor("#1C1B19")
        terracotta = colors.HexColor("#C2410C")
        stone_bg = colors.HexColor("#F5F2EB")
        border_col = colors.HexColor("#D6D1C7")
        muted = colors.HexColor("#57534E")

        title_style = ParagraphStyle(
            "CWTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            textColor=charcoal,
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "CWSub",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            textColor=muted,
            spaceAfter=12,
        )
        section_style = ParagraphStyle(
            "CWSection",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            textColor=terracotta,
            spaceBefore=12,
            spaceAfter=6,
        )
        cell_style = ParagraphStyle(
            "CWCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.3,
            leading=10.5,
            textColor=charcoal,
        )
        head_cell_style = ParagraphStyle(
            "CWHeadCell",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=10.5,
            textColor=colors.white,
        )

        def p(text: Any, head: bool = False) -> Paragraph:
            return Paragraph(escape(str(text if text is not None else "—")), head_cell_style if head else cell_style)

        elements: list[Any] = [
            Paragraph("ConfigWatch Configuration Audit Report", title_style),
            Paragraph(
                f"{escape(comp['title'])} &nbsp;|&nbsp; Generated: {escape(format_timestamp(comp['created_at']))} &nbsp;|&nbsp; "
                f"Secrets: {'Masked' if mask_secrets else 'Unmasked'}",
                sub_style,
            ),
        ]

        # Executive Summary Table
        exec_rows = [
            [p("Metric", True), p("Value", True), p("Metric", True), p("Value", True)],
            [p("Base Environment"), p(comp["base_label"]), p("Target Environment"), p(comp["target_label"])],
            [p("Risk Level / Score"), p(f"{risk['risk_level']} ({risk['risk_score']}/100)"), p("Verdict"), p(risk["verdict"])],
            [p("Drift Percentage"), p(f"{summary['drift_score']}%"), p("Total Differences"), p(summary["total_differences"])],
            [p("Missing Keys"), p(summary["missing_count"]), p("Changed Values"), p(summary["changed_count"])],
            [p("Extra Keys"), p(summary["extra_count"]), p("Type Changes"), p(summary["type_change_count"])],
            [p("Security Findings"), p(len(analysis["security_findings"])), p("Unchanged Keys"), p(summary["unchanged_count"])],
        ]
        exec_table = Table(exec_rows, colWidths=[1.45 * inch, 2.2 * inch, 1.45 * inch, 2.2 * inch])
        exec_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), charcoal),
                    ("BACKGROUND", (0, 1), (0, -1), stone_bg),
                    ("BACKGROUND", (2, 1), (2, -1), stone_bg),
                    ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.extend([exec_table, Spacer(1, 10)])

        # Security Findings Section
        sec_findings = analysis.get("security_findings", [])
        elements.append(Paragraph(f"Security & Exposure Findings ({len(sec_findings)})", section_style))
        if sec_findings:
            sec_rows = [[p("Rule", True), p("Severity", True), p("Key Path", True), p("Detail & Impact", True)]]
            for f in sec_findings[:30]:
                sec_rows.append(
                    [
                        p(f.get("rule_id", "SEC")),
                        p(str(f.get("severity", "medium")).upper()),
                        p(f.get("key_path", "")),
                        p(f"{f.get('title', '')}: {f.get('description', '')}"),
                    ]
                )
            sec_table = Table(sec_rows, colWidths=[0.7 * inch, 0.8 * inch, 1.8 * inch, 4.0 * inch], repeatRows=1)
            sec_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), terracotta),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, stone_bg]),
                        ("GRID", (0, 0), (-1, -1), 0.4, border_col),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(sec_table)
        else:
            elements.append(Paragraph("No security issues detected.", cell_style))

        # Configuration Differences Section
        diff_rows_data = [
            row for row in result.get("side_by_side_rows", []) if row.get("status") != "unchanged"
        ]
        elements.append(Paragraph(f"Configuration Differences ({len(diff_rows_data)})", section_style))
        if diff_rows_data:
            diff_rows = [[p("Status", True), p("Key Path", True), p("Base Value", True), p("Target Value", True)]]
            for row in diff_rows_data[:80]:
                base_val = row["base_masked"] if mask_secrets else row["base_raw"]
                target_val = row["target_masked"] if mask_secrets else row["target_raw"]
                diff_rows.append(
                    [
                        p(row["status"].replace("_", " ").upper()),
                        p(row["key_path"]),
                        p(truncate_text(base_val, 90)),
                        p(truncate_text(target_val, 90)),
                    ]
                )
            diff_table = Table(diff_rows, colWidths=[0.95 * inch, 2.05 * inch, 2.15 * inch, 2.15 * inch], repeatRows=1)
            diff_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), charcoal),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, stone_bg]),
                        ("GRID", (0, 0), (-1, -1), 0.4, border_col),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(diff_table)
        else:
            elements.append(Paragraph("Configurations match identically.", cell_style))

        # Recommendations Section
        recs = analysis.get("recommendations", [])
        elements.append(Paragraph(f"Prioritized Recommendations ({len(recs)})", section_style))
        if recs:
            rec_rows = [[p("#", True), p("Severity", True), p("Action", True), p("Suggested Setting", True)]]
            for rec in recs[:25]:
                rec_rows.append(
                    [
                        p(rec.get("priority", "")),
                        p(str(rec.get("severity", "medium")).upper()),
                        p(f"{rec.get('title', '')} — {rec.get('summary', '')}"),
                        p(rec.get("snippet", "")),
                    ]
                )
            rec_table = Table(rec_rows, colWidths=[0.4 * inch, 0.8 * inch, 3.7 * inch, 2.4 * inch], repeatRows=1)
            rec_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), charcoal),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, stone_bg]),
                        ("GRID", (0, 0), (-1, -1), 0.4, border_col),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(rec_table)

        doc.build(elements)
        file_size = out_path.stat().st_size
        report_id = ReportModel.create(
            comparison_id=comparison_id,
            report_type="pdf",
            filename=filename,
            file_path=str(out_path),
            file_size=file_size,
            masked_secrets=mask_secrets,
            db_path=db_path,
        )
        return ReportModel.get_by_id(report_id, db_path=db_path) or {"id": report_id, "file_path": str(out_path)}

    @classmethod
    def generate_csv(
        cls,
        comparison_id: int,
        reports_dir: str | Path | None = None,
        mask_secrets: bool = True,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Export configuration differences and findings as a CSV via Pandas."""
        comp = ComparisonModel.get_by_id(comparison_id, db_path=db_path)
        if not comp:
            raise ValueError("Comparison not found.")

        out_dir = _resolve_reports_dir(reports_dir)
        slug = slugify(comp["title"])[:36]
        filename = f"configwatch_{slug}_{comparison_id}_{uuid.uuid4().hex[:6]}.csv"
        out_path = safe_resolve_path(out_dir, filename)

        result = comp["result"]
        records: list[dict[str, Any]] = []

        for row in result.get("side_by_side_rows", []):
            base_val = row["base_masked"] if mask_secrets else row["base_raw"]
            target_val = row["target_masked"] if mask_secrets else row["target_raw"]
            records.append(
                {
                    "record_type": "diff",
                    "status_or_rule": row["status"],
                    "section": row["section"],
                    "key_path": sanitize_csv_cell(row["key_path"]),
                    "base_value": sanitize_csv_cell(base_val),
                    "target_value": sanitize_csv_cell(target_val),
                    "base_type": row["base_type"],
                    "target_type": row["target_type"],
                    "sensitive": row["is_sensitive"],
                    "details": "",
                }
            )

        for finding in [
            *result["analysis"].get("security_findings", []),
            *result["analysis"].get("environment_findings", []),
        ]:
            records.append(
                {
                    "record_type": finding["category"],
                    "status_or_rule": f"{finding.get('rule_id', '')} ({finding.get('severity', '')})",
                    "section": finding["key_path"].split(".", 1)[0],
                    "key_path": sanitize_csv_cell(finding["key_path"]),
                    "base_value": sanitize_csv_cell(finding.get("base_value", "")),
                    "target_value": sanitize_csv_cell(finding.get("target_value", "")),
                    "base_type": "",
                    "target_type": "",
                    "sensitive": bool(finding.get("is_sensitive", False)),
                    "details": sanitize_csv_cell(f"{finding.get('title', '')}: {finding.get('description', '')}"),
                }
            )

        df = pd.DataFrame(records)
        df.to_csv(out_path, index=False, encoding="utf-8")

        file_size = out_path.stat().st_size
        report_id = ReportModel.create(
            comparison_id=comparison_id,
            report_type="csv",
            filename=filename,
            file_path=str(out_path),
            file_size=file_size,
            masked_secrets=mask_secrets,
            db_path=db_path,
        )
        return ReportModel.get_by_id(report_id, db_path=db_path) or {"id": report_id, "file_path": str(out_path)}

    @classmethod
    def generate_json(
        cls,
        comparison_id: int,
        reports_dir: str | Path | None = None,
        mask_secrets: bool = True,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Export structured comparison analysis as a JSON file."""
        comp = ComparisonModel.get_by_id(comparison_id, db_path=db_path)
        if not comp:
            raise ValueError("Comparison not found.")

        out_dir = _resolve_reports_dir(reports_dir)
        slug = slugify(comp["title"])[:36]
        filename = f"configwatch_{slug}_{comparison_id}_{uuid.uuid4().hex[:6]}.json"
        out_path = safe_resolve_path(out_dir, filename)

        result = comp["result"]
        export_payload = {
            "comparison_id": comp["id"],
            "title": comp["title"],
            "base_label": comp["base_label"],
            "target_label": comp["target_label"],
            "created_at": comp["created_at"],
            "risk": result["analysis"]["risk"],
            "summary": result["summary"],
            "section_breakdown": result["section_breakdown"],
            "differences": [
                {
                    "key_path": row["key_path"],
                    "status": row["status"],
                    "base_value": row["base_masked"] if mask_secrets else row["base_raw"],
                    "target_value": row["target_masked"] if mask_secrets else row["target_raw"],
                    "is_sensitive": row["is_sensitive"],
                }
                for row in result.get("side_by_side_rows", [])
                if row["status"] != "unchanged"
            ],
            "security_findings": result["analysis"]["security_findings"],
            "environment_findings": result["analysis"]["environment_findings"],
            "recommendations": result["analysis"]["recommendations"],
        }
        out_path.write_text(json.dumps(export_payload, indent=2, ensure_ascii=False), encoding="utf-8")

        file_size = out_path.stat().st_size
        report_id = ReportModel.create(
            comparison_id=comparison_id,
            report_type="json",
            filename=filename,
            file_path=str(out_path),
            file_size=file_size,
            masked_secrets=mask_secrets,
            db_path=db_path,
        )
        return ReportModel.get_by_id(report_id, db_path=db_path) or {"id": report_id, "file_path": str(out_path)}
