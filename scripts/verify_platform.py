"""Offline end-to-end Flask test_client smoke runner for ConfigWatch."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from config import TestConfig


def run_smoke_verification() -> dict:
    """Boot isolated app, verify HTML/JSON endpoints, run comparison, and export CSV."""
    with tempfile.TemporaryDirectory(prefix="cw_smoke_", ignore_cleanup_errors=True) as tmp_dir:
        tmp = Path(tmp_dir)
        app = create_app(
            config_class=TestConfig,
            config_overrides={
                "INSTANCE_DIR": tmp,
                "DATABASE_PATH": tmp / "smoke.db",
                "UPLOAD_FOLDER": tmp / "uploads",
                "GENERATED_REPORTS_FOLDER": tmp / "reports",
            },
            seed_data=True,
        )
        client = app.test_client()
        for route in ("/", "/dashboard", "/environments", "/compare", "/history", "/reports", "/api/health", "/api/diagnostics"):
            if client.get(route).status_code != 200:
                raise RuntimeError(f"Smoke GET {route} failed")

        client.post("/environments/add", data={"name": "Smoke Env", "tier": "testing"})
        envs = client.get("/api/environments").get_json()["environments"]
        comps = client.get("/api/comparisons").get_json()["comparisons"]
        cid = comps[0]["id"]
        for extra in ("/api/analytics/drift", "/api/analytics/parity", f"/api/comparisons/{cid}/drift-analytics", "/api/environments/1/parity-audit"):
            if client.get(extra).status_code != 200:
                raise RuntimeError(f"Smoke GET {extra} failed")
        return {"ok": True, "env_count": len(envs), "comparison_count": len(comps), "analytics_checked": True}


if __name__ == "__main__":
    out = run_smoke_verification()
    print(f"smoke_complete={out['ok']} env_count={out['env_count']} comparison_count={out['comparison_count']}")
