"""Generated report metadata persistence model."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from database.db import get_connection
from utils.helpers import utc_now_iso


class ReportModel:
    """Tracks generated PDF, CSV, and JSON audit reports."""

    @staticmethod
    def create(
        comparison_id: int,
        report_type: str,
        filename: str,
        file_path: str,
        file_size: int,
        masked_secrets: bool = True,
        db_path: str | Path | None = None,
    ) -> int:
        """Insert a generated report metadata row."""
        now = utc_now_iso()
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO reports (
                    comparison_id, report_type, filename, file_path, file_size, masked_secrets, generated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    comparison_id,
                    report_type.lower(),
                    filename,
                    file_path,
                    file_size,
                    1 if masked_secrets else 0,
                    now,
                ),
            )
            return int(cursor.lastrowid)

    @staticmethod
    def list_all(
        comparison_id: int | None = None,
        db_path: str | Path | None = None,
    ) -> list[dict[str, Any]]:
        """List generated reports joined with comparison titles and risk badges."""
        query = """
            SELECT
                r.*,
                c.title AS comparison_title,
                c.base_label,
                c.target_label,
                c.risk_level,
                c.risk_score
            FROM reports r
            JOIN comparisons c ON c.id = r.comparison_id
        """
        params: tuple[Any, ...] = ()
        if comparison_id is not None:
            query += " WHERE r.comparison_id = ?"
            params = (comparison_id,)
        query += " ORDER BY r.id DESC"

        with get_connection(db_path) as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(report_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Retrieve a single report metadata row."""
        with get_connection(db_path) as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def delete(report_id: int, db_path: str | Path | None = None) -> bool:
        """Delete a report metadata row."""
        with get_connection(db_path) as conn:
            cursor = conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
            return cursor.rowcount > 0
