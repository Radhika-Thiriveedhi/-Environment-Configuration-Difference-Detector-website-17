# ConfigWatch Architecture

ConfigWatch separates file ingestion (`config_parser/`), canonical diffing (`comparator/`), security/risk intelligence (`analyzer/`), SQLite models (`models/`), business orchestration (`services/`), and HTML/JSON Flask blueprints (`routes/`).

## SQLite Schema

Core tables: `environments`, `configurations`, `comparisons`, `comparison_findings`, and `reports` managed cleanly in `database/db.py`.
