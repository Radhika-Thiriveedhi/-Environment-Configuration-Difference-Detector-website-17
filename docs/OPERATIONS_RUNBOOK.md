# Operations Runbook

ConfigWatch runs offline without external dependencies. Runtime SQLite data resides in `instance/configwatch.db`, uploaded configs in `uploads/`, and generated reports in `generated_reports/`.

## Health Checks

Query `GET /health` or `GET /api/health` after upgrades to validate SQLite accessibility and active environment counts.
