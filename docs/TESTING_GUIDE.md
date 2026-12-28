# Testing & QA Guide

Run the automated verification suite locally:

```bash
python scripts/check_quality.py
python scripts/verify_platform.py
pytest -v
```

## Fixture Isolation

`tests/conftest.py` provides `app_factory(tmp_path)` so every test runs on an isolated temporary SQLite database and export directory.

## Zero-Duplication Guard

`tests/test_scripts_smoke.py` verifies `collect_quality_report()` maintains zero code and HTML duplicate windows.
