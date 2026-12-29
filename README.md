# ConfigWatch — Environment Configuration Difference Detector

ConfigWatch is a local-first Python & Flask engineering workbench for comparing configuration files across **Development**, **Testing**, **Staging**, and **Production** environments. It parses `.json`, `.yaml`, `.yml`, `.ini`, `.cfg`, and `.toml` configurations into a canonical structure, detects drift and data-type mismatches with DeepDiff, audits security exposures, and exports masked **PDF** (ReportLab), **CSV** (Pandas), and **JSON** audit reports without external APIs or API keys.

## Key Capabilities

- **Multi-Format Cross-Environment Parsing**: Compare a `development.json` directly against `staging.yaml`, `production.ini`, or `.toml` files.
- **Structural & Key-Path Drift Detection**:
  - Missing settings in target environments
  - Changed scalar or collection values
  - Unexpected target-only keys
  - Data type shifts (such as integer `8080` vs string `"8080"`, or boolean vs string)
  - Nested section breakdowns powered by **DeepDiff**
- **Security & Readiness Analyzer**:
  - Flags hardcoded secrets, API tokens, and credential reuse between Dev and Prod
  - Detects `debug=true` in Production/Staging, plaintext `http://` endpoints, disabled TLS verification, wildcard CORS (`*`), localhost hostnames, and missing timeout guards
  - Masks sensitive credential previews across UI views and exported reports (with local browser reveal toggle in the diff workbench)
- **Audit History & Exportable Reports**:
  - Persists environments, uploaded configuration snapshots, comparisons, findings, and report records in SQLite (`instance/configwatch.db`)
  - Exports structured **PDF** reports via **ReportLab**, **CSV** diff tables via **Pandas**, and **JSON** audit bundles

## Project Structure

```text
ConfigWatch/
├── app.py                     # Flask application factory & local entrypoint
├── config.py                  # Paths, allowed formats, and app settings
├── requirements.txt           # Python dependencies
├── database/                  # SQLite schema initialization & sample seeding
├── config_parser/             # JSON, YAML, INI/CFG, TOML parsers + ParserFactory
├── comparator/                # Normalizer, flattener, detectors, DeepDiff engine
├── analyzer/                  # Security, sensitive value, environment, impact & risk engines
├── models/                    # SQLite models for environments, configs, comparisons, reports
├── services/                  # Business logic & ReportLab / Pandas report builders
├── routes/                    # Flask blueprints for UI pages and JSON endpoints
├── utils/                     # File handling, validation, security & secret masking
├── templates/                 # Bootstrap 5 + Jinja2 templates
├── static/                    # Custom warm-stone/terracotta CSS, JS, SVG charts & logo
├── sample_data/               # Ready-to-test Dev, Testing, Staging & Prod configs
└── tests/                     # Pytest test suite
```

## Quick Start

```bash
cd ConfigWatch
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. On first startup, ConfigWatch initializes `instance/configwatch.db`, registers the four standard environments (`Development`, `Testing`, `Staging`, `Production`), loads the sample configs from `sample_data/`, and runs baseline comparisons so you can inspect the workbench immediately.

## Running Tests

```bash
cd ConfigWatch
pytest -v
```

## Documentation & REST APIs

- [Architecture Overview](docs/ARCHITECTURE.md) | [Security Posture](docs/SECURITY.md)
- [REST API Reference](docs/API_REFERENCE.md) | [Testing Guide](docs/TESTING_GUIDE.md)
- [Scoring Model](docs/SCORING_MODEL.md) | [Drift Pipeline](docs/DRIFT_PIPELINE.md)

```bash
python scripts/check_quality.py
python scripts/verify_platform.py
```

## Analytics & Governance APIs

- Weighted Drift Analytics (`GET /api/analytics/drift`) — [docs/DRIFT_ANALYTICS.md](docs/DRIFT_ANALYTICS.md)
- Promotion & Parity Readiness (`GET /api/analytics/parity`) — [docs/PARITY_READINESS.md](docs/PARITY_READINESS.md)
- [Contributors Roster](docs/CONTRIBUTORS.md) & [Contribution Guide](docs/CONTRIBUTING_GUIDE.md)

## Release Baseline

Version `1.0.0` — Offline-verified Environment Configuration Difference Detector.
