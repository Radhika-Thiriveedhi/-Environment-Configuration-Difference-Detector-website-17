"""Configuration snapshot persistence model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from database.db import get_connection
from utils.helpers import utc_now_iso


class ConfigurationModel:
    """Stores uploaded and parsed configuration snapshots per environment."""

    _JOINED_SELECT = """
        SELECT
            c.*,
            e.name AS environment_name,
            e.slug AS environment_slug,
            e.tier AS environment_tier
        FROM configurations c
        JOIN environments e ON e.id = c.environment_id
    """

    @classmethod
    def _query_joined(
        cls,
        clause: str = "",
        params: tuple[Any, ...] = (),
        db_path: str | Path | None = None,
    ) -> list[dict[str, Any]]:
        with get_connection(db_path) as conn:
            rows = conn.execute(f"{cls._JOINED_SELECT} {clause}", params).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["parsed_data"] = json.loads(item["parsed_json"])
            results.append(item)
        return results

    @staticmethod
    def create(
        environment_id: int,
        filename: str,
        original_filename: str,
        file_format: str,
        stored_path: str,
        file_size: int,
        checksum: str,
        parsed_data: dict[str, Any],
        key_count: int,
        version_label: str = "v1.0",
        is_active: bool = True,
        db_path: str | Path | None = None,
    ) -> int:
        """Store a parsed configuration snapshot and optionally set it active."""
        now = utc_now_iso()
        serialized = json.dumps(parsed_data, ensure_ascii=False)
        with get_connection(db_path) as conn:
            if is_active:
                conn.execute(
                    "UPDATE configurations SET is_active = 0 WHERE environment_id = ?",
                    (environment_id,),
                )
            cursor = conn.execute(
                """
                INSERT INTO configurations (
                    environment_id, filename, original_filename, file_format, stored_path,
                    file_size, checksum, version_label, key_count, parsed_json, is_active, uploaded_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    environment_id,
                    filename,
                    original_filename,
                    file_format,
                    stored_path,
                    file_size,
                    checksum,
                    version_label,
                    key_count,
                    serialized,
                    1 if is_active else 0,
                    now,
                ),
            )
            return int(cursor.lastrowid)

    @staticmethod
    def list_all(
        environment_id: int | None = None,
        db_path: str | Path | None = None,
    ) -> list[dict[str, Any]]:
        """List configuration snapshots joined with environment details."""
        query = """
            SELECT
                c.*,
                e.name AS environment_name,
                e.slug AS environment_slug,
                e.tier AS environment_tier
            FROM configurations c
            JOIN environments e ON e.id = c.environment_id
        """
        params: tuple[Any, ...] = ()
        if environment_id is not None:
            query += " WHERE c.environment_id = ?"
            params = (environment_id,)
        query += " ORDER BY c.is_active DESC, c.uploaded_at DESC, c.id DESC"

        with get_connection(db_path) as conn:
            rows = conn.execute(query, params).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["parsed_data"] = json.loads(item["parsed_json"])
            results.append(item)
        return results

    @staticmethod
    def get_by_id(config_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Fetch a single configuration snapshot including environment metadata."""
        with get_connection(db_path) as conn:
            row = conn.execute(
                """
                SELECT
                    c.*,
                    e.name AS environment_name,
                    e.slug AS environment_slug,
                    e.tier AS environment_tier
                FROM configurations c
                JOIN environments e ON e.id = c.environment_id
                WHERE c.id = ?
                """,
                (config_id,),
            ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["parsed_data"] = json.loads(item["parsed_json"])
        return item

    @staticmethod
    def get_active_for_environment(
        environment_id: int,
        db_path: str | Path | None = None,
    ) -> dict[str, Any] | None:
        """Return the active (or most recent) configuration snapshot for an environment."""
        with get_connection(db_path) as conn:
            row = conn.execute(
                """
                SELECT
                    c.*,
                    e.name AS environment_name,
                    e.slug AS environment_slug,
                    e.tier AS environment_tier
                FROM configurations c
                JOIN environments e ON e.id = c.environment_id
                WHERE c.environment_id = ?
                ORDER BY c.is_active DESC, c.uploaded_at DESC, c.id DESC
                LIMIT 1
                """,
                (environment_id,),
            ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["parsed_data"] = json.loads(item["parsed_json"])
        return item

    @staticmethod
    def set_active(config_id: int, db_path: str | Path | None = None) -> bool:
        """Activate a specific configuration snapshot within its environment."""
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT environment_id FROM configurations WHERE id = ?", (config_id,)
            ).fetchone()
            if not row:
                return False
            env_id = row["environment_id"]
            conn.execute("UPDATE configurations SET is_active = 0 WHERE environment_id = ?", (env_id,))
            conn.execute("UPDATE configurations SET is_active = 1 WHERE id = ?", (config_id,))
            return True

    @staticmethod
    def delete(config_id: int, db_path: str | Path | None = None) -> bool:
        """Delete a configuration snapshot."""
        with get_connection(db_path) as conn:
            cursor = conn.execute("DELETE FROM configurations WHERE id = ?", (config_id,))
            return cursor.rowcount > 0
