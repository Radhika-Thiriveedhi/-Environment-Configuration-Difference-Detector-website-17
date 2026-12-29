# ConfigWatch v1.0.0 Release Notes

- Consolidated comparator detectors, SQLite snapshot queries, FileService writers, and ReportLab table styles (`0` Python code duplicates).
- Unified analysis headers via `templates/_macros.html` (`0` HTML duplicates) and rebuilt `charts.js` without `.innerHTML`.
- Hardened HTTP headers (`COOP`, `XFO`, `nosniff`), redirect checks, and CSV formula sanitization.

## Analytics & QA

- Integrated `drift_analytics.py` and `parity_readiness.py` with JSON endpoints.
- Automated pytest, AST/duplication scans, and offline smoke checks in CI.

## Release Status: Verified

All unit/integration tests, static quality checks, and smoke verifications pass.
