# REST API Reference

- `GET /api/health` — Engine status, table counts, and security posture.
- `GET /api/diagnostics` — Supported extensions, tiers, and latest drift breakdown.
- `GET /api/environments` — Registered deployment environments (filterable via `?tier=`).
- `GET /api/environments/<id>/summary` — Single environment metadata and snapshots.
