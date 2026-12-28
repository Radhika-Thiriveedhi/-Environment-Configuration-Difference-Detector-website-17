"""SQLite connection management, schema initialization, and sample data seeding."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from flask import has_app_context, current_app

from config import Config


def get_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve the SQLite database path from argument, Flask config, or defaults."""
    if db_path is not None:
        return Path(db_path)
    if has_app_context() and current_app.config.get("DATABASE_PATH"):
        return Path(current_app.config["DATABASE_PATH"])
    return Path(Config.DATABASE_PATH)


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign-key enforcement and Row factory."""
    resolved = get_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str | Path | None = None) -> Path:
    """Create all ConfigWatch SQLite tables and indexes if they do not exist."""
    resolved = get_db_path(db_path)
    with get_connection(resolved) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS environments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                slug TEXT NOT NULL UNIQUE,
                tier TEXT NOT NULL,
                description TEXT DEFAULT '',
                owner_team TEXT DEFAULT 'Platform Engineering',
                region TEXT DEFAULT 'local-cluster',
                is_protected INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                environment_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_format TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                checksum TEXT NOT NULL,
                version_label TEXT DEFAULT 'v1.0',
                key_count INTEGER DEFAULT 0,
                parsed_json TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (environment_id) REFERENCES environments(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                base_env_id INTEGER,
                target_env_id INTEGER,
                base_config_id INTEGER,
                target_config_id INTEGER,
                base_label TEXT NOT NULL,
                target_label TEXT NOT NULL,
                base_format TEXT NOT NULL,
                target_format TEXT NOT NULL,
                total_base_keys INTEGER DEFAULT 0,
                total_target_keys INTEGER DEFAULT 0,
                unchanged_count INTEGER DEFAULT 0,
                missing_count INTEGER DEFAULT 0,
                changed_count INTEGER DEFAULT 0,
                extra_count INTEGER DEFAULT 0,
                type_change_count INTEGER DEFAULT 0,
                security_findings_count INTEGER DEFAULT 0,
                critical_count INTEGER DEFAULT 0,
                high_count INTEGER DEFAULT 0,
                medium_count INTEGER DEFAULT 0,
                low_count INTEGER DEFAULT 0,
                risk_score REAL DEFAULT 0.0,
                drift_score REAL DEFAULT 0.0,
                risk_level TEXT NOT NULL,
                verdict TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (base_env_id) REFERENCES environments(id) ON DELETE SET NULL,
                FOREIGN KEY (target_env_id) REFERENCES environments(id) ON DELETE SET NULL,
                FOREIGN KEY (base_config_id) REFERENCES configurations(id) ON DELETE SET NULL,
                FOREIGN KEY (target_config_id) REFERENCES configurations(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS comparison_findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comparison_id INTEGER NOT NULL,
                finding_category TEXT NOT NULL,
                key_path TEXT NOT NULL,
                base_value TEXT DEFAULT '',
                target_value TEXT DEFAULT '',
                severity TEXT NOT NULL,
                title TEXT NOT NULL,
                impact TEXT DEFAULT '',
                recommendation TEXT DEFAULT '',
                is_sensitive INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comparison_id INTEGER NOT NULL,
                report_type TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                masked_secrets INTEGER DEFAULT 1,
                generated_at TEXT NOT NULL,
                FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_configs_env ON configurations(environment_id);
            CREATE INDEX IF NOT EXISTS idx_findings_comp ON comparison_findings(comparison_id);
            CREATE INDEX IF NOT EXISTS idx_findings_cat ON comparison_findings(finding_category);
            CREATE INDEX IF NOT EXISTS idx_reports_comp ON reports(comparison_id);
            """
        )
    return resolved


def seed_default_data(
    db_path: str | Path | None = None,
    sample_dir: str | Path | None = None,
    upload_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Populate initial environments, sample configs, and baseline comparisons if DB is empty."""
    from models.environment_model import EnvironmentModel
    from services.file_service import FileService
    from services.comparison_service import ComparisonService

    resolved_db = get_db_path(db_path)
    existing = EnvironmentModel.list_all(db_path=resolved_db)
    if existing:
        return {"seeded": False, "environments": len(existing)}

    default_envs = [
        {
            "name": "Development",
            "slug": "development",
            "tier": "development",
            "description": "Local developer workstation and feature-branch sandbox.",
            "owner_team": "Core App Engineering",
            "region": "local-dev",
            "is_protected": 0,
        },
        {
            "name": "Testing",
            "slug": "testing",
            "tier": "testing",
            "description": "Automated CI integration and QA regression environment.",
            "owner_team": "Quality Engineering",
            "region": "ci-runner-eu",
            "is_protected": 0,
        },
        {
            "name": "Staging",
            "slug": "staging",
            "tier": "staging",
            "description": "Pre-production release verification cluster.",
            "owner_team": "Release Engineering",
            "region": "us-east-staging",
            "is_protected": 1,
        },
        {
            "name": "Production",
            "slug": "production",
            "tier": "production",
            "description": "Customer-facing live workload environment.",
            "owner_team": "Site Reliability",
            "region": "us-east-prod",
            "is_protected": 1,
        },
    ]

    env_ids: dict[str, int] = {}
    for env in default_envs:
        env_ids[env["slug"]] = EnvironmentModel.create(**env, db_path=resolved_db)

    samples_root = Path(sample_dir or Config.SAMPLE_DATA_FOLDER)
    uploads_root = Path(upload_dir or Config.UPLOAD_FOLDER)

    sample_mappings = [
        ("development.json", "development", "v2.4-dev", True),
        ("testing.json", "testing", "v2.4-qa", True),
        ("staging.yaml", "staging", "v2.4-rc1", True),
        ("production.yaml", "production", "v2.4-live", True),
        ("development.ini", "development", "v1.8-worker-dev", False),
        ("production.ini", "production", "v1.8-worker-prod", False),
    ]

    seeded_configs: dict[str, int] = {}
    for fname, env_slug, version, set_active in sample_mappings:
        candidate = samples_root / fname
        if candidate.is_file():
            cfg = FileService.ingest_sample_file(
                sample_filename=fname,
                environment_id=env_ids[env_slug],
                version_label=version,
                set_active=set_active,
                sample_dir=samples_root,
                upload_dir=uploads_root,
                db_path=resolved_db,
            )
            seeded_configs[fname] = cfg["id"]

    # Seed two realistic baseline comparisons so Dashboard & History start rich
    if "staging.yaml" in seeded_configs and "production.yaml" in seeded_configs:
        ComparisonService.compare_saved_configs(
            base_config_id=seeded_configs["staging.yaml"],
            target_config_id=seeded_configs["production.yaml"],
            title="Staging (YAML) vs Production (YAML)",
            db_path=resolved_db,
        )

    if "development.json" in seeded_configs and "production.yaml" in seeded_configs:
        ComparisonService.compare_saved_configs(
            base_config_id=seeded_configs["development.json"],
            target_config_id=seeded_configs["production.yaml"],
            title="Development (JSON) vs Production (YAML)",
            db_path=resolved_db,
        )

    return {"seeded": True, "environments": len(env_ids), "configs": len(seeded_configs)}
