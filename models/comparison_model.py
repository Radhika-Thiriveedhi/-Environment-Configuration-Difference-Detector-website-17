"""Comparison history and findings persistence model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from database.db import get_connection
from utils.helpers import utc_now_iso


class ComparisonModel:
    """Stores comparison runs, summary metrics, and normalized findings."""

    @staticmethod
    def create(
        record: dict[str, Any],
        findings: list[dict[str, Any]],
        db_path: str | Path | None = None,
    ) -> int:
        """Persist a completed comparison and its associated findings."""
        now = utc_now_iso()
        serialized_result = json.dumps(record["result_payload"], ensure_ascii=False)

        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO comparisons (
                    title, base_env_id, target_env_id, base_config_id, target_config_id,
                    base_label, target_label, base_format, target_format,
                    total_base_keys, total_target_keys, unchanged_count,
                    missing_count, changed_count, extra_count, type_change_count,
                    security_findings_count, critical_count, high_count, medium_count, low_count,
                    risk_score, drift_score, risk_level, verdict, result_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["title"],
                    record.get("base_env_id"),
                    record.get("target_env_id"),
                    record.get("base_config_id"),
                    record.get("target_config_id"),
                    record["base_label"],
                    record["target_label"],
                    record["base_format"],
                    record["target_format"],
                    record["total_base_keys"],
                    record["total_target_keys"],
                    record["unchanged_count"],
                    record["missing_count"],
                    record["changed_count"],
                    record["extra_count"],
                    record["type_change_count"],
                    record["security_findings_count"],
                    record["critical_count"],
                    record["high_count"],
                    record["medium_count"],
                    record["low_count"],
                    record["risk_score"],
                    record["drift_score"],
                    record["risk_level"],
                    record["verdict"],
                    serialized_result,
                    now,
                ),
            )
            comparison_id = int(cursor.lastrowid)

            if findings:
                conn.executemany(
                    """
                    INSERT INTO comparison_findings (
                        comparison_id, finding_category, key_path, base_value, target_value,
                        severity, title, impact, recommendation, is_sensitive, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            comparison_id,
                            f["finding_category"],
                            f["key_path"],
                            f.get("base_value", ""),
                            f.get("target_value", ""),
                            f["severity"],
                            f["title"],
                            f.get("impact", ""),
                            f.get("recommendation", ""),
                            1 if f.get("is_sensitive") else 0,
                            now,
                        )
                        for f in findings
                    ],
                )

            return comparison_id

    @staticmethod
    def get_by_id(comparison_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Retrieve a comparison record along with its deserialized analysis payload."""
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT * FROM comparisons WHERE id = ?", (comparison_id,)
            ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["result"] = json.loads(item["result_json"])
        return item

    @staticmethod
    def get_latest(db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Return the most recently created comparison."""
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT * FROM comparisons ORDER BY id DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["result"] = json.loads(item["result_json"])
        return item

    @staticmethod
    def list_all(
        search: str | None = None,
        risk_level: str | None = None,
        env_id: int | None = None,
        limit: int = 100,
        db_path: str | Path | None = None,
    ) -> list[dict[str, Any]]:
        """List saved comparisons with optional search, risk, and environment filters."""
        clauses: list[str] = []
        params: list[Any] = []

        if search and search.strip():
            like = f"%{search.strip()}%"
            clauses.append("(title LIKE ? OR base_label LIKE ? OR target_label LIKE ? OR verdict LIKE ?)")
            params.extend([like, like, like, like])

        if risk_level and risk_level.strip().lower() != "all":
            clauses.append("LOWER(risk_level) = LOWER(?)")
            params.append(risk_level.strip())

        if env_id is not None:
            clauses.append("(base_env_id = ? OR target_env_id = ?)")
            params.extend([env_id, env_id])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT
                id, title, base_env_id, target_env_id, base_config_id, target_config_id,
                base_label, target_label, base_format, target_format,
                total_base_keys, total_target_keys, unchanged_count,
                missing_count, changed_count, extra_count, type_change_count,
                security_findings_count, critical_count, high_count, medium_count, low_count,
                risk_score, drift_score, risk_level, verdict, created_at
            FROM comparisons
            {where_sql}
            ORDER BY id DESC
            LIMIT ?
        """
        params.append(limit)

        with get_connection(db_path) as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def list_findings(
        comparison_id: int | None = None,
        category: str | None = None,
        severity: str | None = None,
        db_path: str | Path | None = None,
    ) -> list[dict[str, Any]]:
        """Query comparison_findings filtered by comparison, category, or severity."""
        clauses: list[str] = []
        params: list[Any] = []

        if comparison_id is not None:
            clauses.append("cf.comparison_id = ?")
            params.append(comparison_id)
        if category:
            clauses.append("cf.finding_category = ?")
            params.append(category)
        if severity and severity.lower() != "all":
            clauses.append("LOWER(cf.severity) = LOWER(?)")
            params.append(severity)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT cf.*, c.title AS comparison_title, c.base_label, c.target_label
            FROM comparison_findings cf
            JOIN comparisons c ON c.id = cf.comparison_id
            {where_sql}
            ORDER BY
                CASE LOWER(cf.severity)
                    WHEN 'critical' THEN 4
                    WHEN 'high' THEN 3
                    WHEN 'medium' THEN 2
                    WHEN 'low' THEN 1
                    ELSE 0
                END DESC,
                cf.id ASC
        """
        with get_connection(db_path) as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_dashboard_stats(db_path: str | Path | None = None) -> dict[str, Any]:
        """Compute aggregate KPIs for the ConfigWatch dashboard."""
        with get_connection(db_path) as conn:
            env_count = conn.execute("SELECT COUNT(*) FROM environments").fetchone()[0]
            config_count = conn.execute("SELECT COUNT(*) FROM configurations").fetchone()[0]
            comp_row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_comparisons,
                    COALESCE(SUM(missing_count + changed_count + extra_count + type_change_count), 0) AS total_differences,
                    COALESCE(SUM(missing_count), 0) AS total_missing,
                    COALESCE(SUM(changed_count), 0) AS total_changed,
                    COALESCE(SUM(extra_count), 0) AS total_extra,
                    COALESCE(SUM(type_change_count), 0) AS total_type_changes,
                    COALESCE(SUM(critical_count + high_count), 0) AS high_risk_findings,
                    COALESCE(SUM(security_findings_count), 0) AS total_security_findings,
                    COALESCE(ROUND(AVG(risk_score), 1), 0.0) AS avg_risk_score,
                    COALESCE(ROUND(AVG(drift_score), 1), 0.0) AS avg_drift_score
                FROM comparisons
                """
            ).fetchone()
            report_count = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]

        stats = dict(comp_row)
        stats["environment_count"] = env_count
        stats["config_count"] = config_count
        stats["report_count"] = report_count
        return stats

    @staticmethod
    def delete(comparison_id: int, db_path: str | Path | None = None) -> bool:
        """Delete a comparison record and its cascaded findings/reports."""
        with get_connection(db_path) as conn:
            cursor = conn.execute("DELETE FROM comparisons WHERE id = ?", (comparison_id,))
            return cursor.rowcount > 0
