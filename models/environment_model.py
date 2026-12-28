"""Environment persistence model."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from database.db import get_connection
from utils.helpers import utc_now_iso


class EnvironmentModel:
    """CRUD operations for deployment environments in SQLite."""

    @staticmethod
    def list_all(db_path: str | Path | None = None) -> list[dict[str, Any]]:
        """List all environments with config snapshot counts and active filename."""
        with get_connection(db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    e.*,
                    COUNT(c.id) AS config_count,
                    MAX(CASE WHEN c.is_active = 1 THEN c.id END) AS active_config_id,
                    MAX(CASE WHEN c.is_active = 1 THEN c.original_filename END) AS active_filename,
                    MAX(CASE WHEN c.is_active = 1 THEN c.file_format END) AS active_format,
                    MAX(CASE WHEN c.is_active = 1 THEN c.key_count END) AS active_key_count,
                    MAX(c.uploaded_at) AS last_uploaded_at
                FROM environments e
                LEFT JOIN configurations c ON c.environment_id = e.id
                GROUP BY e.id
                ORDER BY
                    CASE e.tier
                        WHEN 'development' THEN 1
                        WHEN 'testing' THEN 2
                        WHEN 'staging' THEN 3
                        WHEN 'production' THEN 4
                        ELSE 5
                    END,
                    e.name ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(env_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Return a single environment row by primary key."""
        with get_connection(db_path) as conn:
            row = conn.execute("SELECT * FROM environments WHERE id = ?", (env_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_slug(slug: str, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Return a single environment row by slug."""
        with get_connection(db_path) as conn:
            row = conn.execute("SELECT * FROM environments WHERE slug = ?", (slug,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(
        name: str,
        slug: str,
        tier: str,
        description: str = "",
        owner_team: str = "Platform Engineering",
        region: str = "local-cluster",
        is_protected: int = 0,
        db_path: str | Path | None = None,
    ) -> int:
        """Insert a new environment and return its ID."""
        now = utc_now_iso()
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO environments (name, slug, tier, description, owner_team, region, is_protected, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (name, slug, tier, description, owner_team, region, is_protected, now, now),
            )
            return int(cursor.lastrowid)

    @staticmethod
    def update(env_id: int, data: dict[str, Any], db_path: str | Path | None = None) -> bool:
        """Update environment metadata."""
        now = utc_now_iso()
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                UPDATE environments
                SET name = ?, slug = ?, tier = ?, description = ?, owner_team = ?, region = ?, is_protected = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    data["name"],
                    data["slug"],
                    data["tier"],
                    data.get("description", ""),
                    data.get("owner_team", "Platform Engineering"),
                    data.get("region", "local-cluster"),
                    int(data.get("is_protected", 0)),
                    now,
                    env_id,
                ),
            )
            return cursor.rowcount > 0

    @staticmethod
    def delete(env_id: int, db_path: str | Path | None = None) -> bool:
        """Delete an environment and cascade its configurations."""
        with get_connection(db_path) as conn:
            cursor = conn.execute("DELETE FROM environments WHERE id = ?", (env_id,))
            return cursor.rowcount > 0
