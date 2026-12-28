# ConfigWatch Architecture

ConfigWatch separates file ingestion (`config_parser/`), canonical diffing (`comparator/`), security/risk intelligence (`analyzer/`), SQLite models (`models/`), business orchestration (`services/`), and HTML/JSON Flask blueprints (`routes/`).
