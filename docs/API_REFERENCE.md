# REST API Reference

- `GET /api/health` — Engine status, table counts, and security posture.
- `GET /api/diagnostics` — Supported extensions, tiers, and latest drift breakdown.
- `GET /api/environments` — Registered deployment environments (filterable via `?tier=`).
- `GET /api/environments/<id>/summary` — Single environment metadata and snapshots.

## Comparison Endpoints

- `GET /api/comparisons` — Paginated run list (`?risk_level=`, `?q=`).
- `GET /api/comparisons/<id>/findings` — Security and environment findings (`?severity=`).

## Drift Analytics Endpoints

- `GET /api/analytics/drift` — Cross-run weighted drift index summary.
- `GET /api/comparisons/<id>/drift-analytics` — Ranked section hotspots for a comparison.

## Parity Readiness Endpoints

- `GET /api/analytics/parity` — Cross-environment promotion gate summary.
- `GET /api/environments/<id>/parity-audit` — Single-environment secret compliance & gate status.
