# Phase 1 Changelog

- Extracted `_detector_utils.py`, `ConfigurationModel._query_joined`, `FileService._persist_snapshot`, and ReportLab helpers (`0` code dupes).
- Created `templates/_macros.html` adopting shared `audit_header_card` across analysis templates (`0` HTML dupes).
- Removed all `.innerHTML` DOM sinks from `static/js/charts.js`.

## REST APIs & Verification

- Added `/api/health`, `/api/environments*`, `/api/comparisons*`, and `/api/diagnostics`.
- Added `analyzer/parity_checker.py` and `services/export_verifier.py`.

55 PR Baseline Ready.
