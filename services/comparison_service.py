"""Service layer orchestrating configuration comparisons and database persistence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from comparator.comparison_engine import ComparisonEngine
from config_parser.parser_factory import ParserFactory
from models.comparison_model import ComparisonModel
from models.configuration_model import ConfigurationModel
from models.environment_model import EnvironmentModel
from services.analysis_service import AnalysisService
from services.file_service import FileService
from utils.helpers import format_value_preview
from utils.masking import mask_config_dict, mask_value_if_sensitive


class ComparisonService:
    """Runs configuration comparisons from saved configs, environments, uploads, or pasted text."""

    @classmethod
    def compare_saved_configs(
        cls,
        base_config_id: int,
        target_config_id: int,
        title: str | None = None,
        normalize_keys: bool = False,
        trim_strings: bool = False,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Compare two saved configuration snapshots and store the full comparison run."""
        base_cfg = ConfigurationModel.get_by_id(base_config_id, db_path=db_path)
        target_cfg = ConfigurationModel.get_by_id(target_config_id, db_path=db_path)
        if not base_cfg or not target_cfg:
            raise ValueError("One or both selected configurations could not be found.")

        base_label = f"{base_cfg['environment_name']} ({base_cfg['original_filename']})"
        target_label = f"{target_cfg['environment_name']} ({target_cfg['original_filename']})"
        run_title = title or f"{base_cfg['environment_name']} vs {target_cfg['environment_name']}"

        return cls._execute_and_persist(
            base_data=base_cfg["parsed_data"],
            target_data=target_cfg["parsed_data"],
            base_label=base_label,
            target_label=target_label,
            base_format=base_cfg["file_format"],
            target_format=target_cfg["file_format"],
            title=run_title,
            base_env_id=base_cfg["environment_id"],
            target_env_id=target_cfg["environment_id"],
            base_config_id=base_cfg["id"],
            target_config_id=target_cfg["id"],
            target_tier=target_cfg.get("environment_tier"),
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
            db_path=db_path,
        )

    @classmethod
    def compare_environments(
        cls,
        base_env_id: int,
        target_env_id: int,
        normalize_keys: bool = False,
        trim_strings: bool = False,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Compare the active configuration snapshots of two environments."""
        base_cfg = ConfigurationModel.get_active_for_environment(base_env_id, db_path=db_path)
        target_cfg = ConfigurationModel.get_active_for_environment(target_env_id, db_path=db_path)
        if not base_cfg:
            raise ValueError("Base environment does not have an uploaded configuration yet.")
        if not target_cfg:
            raise ValueError("Target environment does not have an uploaded configuration yet.")

        return cls.compare_saved_configs(
            base_config_id=base_cfg["id"],
            target_config_id=target_cfg["id"],
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
            db_path=db_path,
        )

    @classmethod
    def compare_uploaded_files(
        cls,
        base_file: Any,
        target_file: Any,
        base_env_id: int | None = None,
        target_env_id: int | None = None,
        normalize_keys: bool = False,
        trim_strings: bool = False,
        upload_dir: str | Path | None = None,
        allowed_extensions: set[str] | None = None,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Save two uploaded files as snapshots under selected environments and run comparison."""
        envs = EnvironmentModel.list_all(db_path=db_path)
        if base_env_id is None or target_env_id is None:
            if not envs:
                raise ValueError("No environments found. Create an environment first.")
            dev_env = next((e for e in envs if e["tier"] == "development"), envs[0])
            prod_env = next((e for e in envs if e["tier"] == "production"), envs[-1])
            base_env_id = base_env_id or dev_env["id"]
            target_env_id = target_env_id or prod_env["id"]

        base_cfg = FileService.ingest_uploaded_file(
            file_storage=base_file,
            environment_id=int(base_env_id),
            version_label="upload-compare",
            set_active=True,
            upload_dir=upload_dir,
            allowed_extensions=allowed_extensions,
            db_path=db_path,
        )
        target_cfg = FileService.ingest_uploaded_file(
            file_storage=target_file,
            environment_id=int(target_env_id),
            version_label="upload-compare",
            set_active=True,
            upload_dir=upload_dir,
            allowed_extensions=allowed_extensions,
            db_path=db_path,
        )
        return cls.compare_saved_configs(
            base_config_id=base_cfg["id"],
            target_config_id=target_cfg["id"],
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
            db_path=db_path,
        )

    @classmethod
    def compare_raw_texts(
        cls,
        base_text: str,
        base_format: str,
        target_text: str,
        target_format: str,
        base_label: str = "Development (Snippet)",
        target_label: str = "Production (Snippet)",
        target_tier: str | None = None,
        normalize_keys: bool = False,
        trim_strings: bool = False,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Parse two pasted configuration snippets, compare, analyze, and persist history."""
        base_data = ParserFactory.parse_text(base_text, base_format, source_name=f"base.{base_format}")
        target_data = ParserFactory.parse_text(target_text, target_format, source_name=f"target.{target_format}")
        return cls._execute_and_persist(
            base_data=base_data,
            target_data=target_data,
            base_label=base_label,
            target_label=target_label,
            base_format=ParserFactory.detect_format(base_format),
            target_format=ParserFactory.detect_format(target_format),
            title=f"{base_label} vs {target_label}",
            target_tier=target_tier or ("production" if "prod" in target_label.lower() else None),
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
            db_path=db_path,
        )

    @classmethod
    def _execute_and_persist(
        cls,
        base_data: dict[str, Any],
        target_data: dict[str, Any],
        base_label: str,
        target_label: str,
        base_format: str,
        target_format: str,
        title: str,
        base_env_id: int | None = None,
        target_env_id: int | None = None,
        base_config_id: int | None = None,
        target_config_id: int | None = None,
        target_tier: str | None = None,
        normalize_keys: bool = False,
        trim_strings: bool = False,
        db_path: str | Path | None = None,
    ) -> dict[str, Any]:
        comp_result = ComparisonEngine.compare_dicts(
            base_config=base_data,
            target_config=target_data,
            base_label=base_label,
            target_label=target_label,
            base_format=base_format,
            target_format=target_format,
            normalize_keys=normalize_keys,
            trim_strings=trim_strings,
        )

        analysis = AnalysisService.analyze(
            comparison_result=comp_result,
            base_label=base_label,
            target_label=target_label,
            target_tier=target_tier,
        )

        summary = comp_result["summary"]
        risk = analysis["risk"]
        sev_counts = risk["severity_counts"]

        # Store masked snapshots for clean JSON tree inspection
        payload = {
            "summary": summary,
            "missing": comp_result["missing"],
            "changed": comp_result["changed"],
            "extra": comp_result["extra"],
            "type_changes": comp_result["type_changes"],
            "unchanged": comp_result["unchanged"],
            "side_by_side_rows": comp_result["side_by_side_rows"],
            "nested_diff": comp_result["nested_diff"],
            "section_breakdown": comp_result["section_breakdown"],
            "masked_base": mask_config_dict(comp_result["normalized_base"]),
            "masked_target": mask_config_dict(comp_result["normalized_target"]),
            "analysis": analysis,
        }

        findings_rows = cls._build_finding_rows(comp_result, analysis)

        record = {
            "title": title,
            "base_env_id": base_env_id,
            "target_env_id": target_env_id,
            "base_config_id": base_config_id,
            "target_config_id": target_config_id,
            "base_label": base_label,
            "target_label": target_label,
            "base_format": base_format,
            "target_format": target_format,
            "total_base_keys": summary["total_base_keys"],
            "total_target_keys": summary["total_target_keys"],
            "unchanged_count": summary["unchanged_count"],
            "missing_count": summary["missing_count"],
            "changed_count": summary["changed_count"],
            "extra_count": summary["extra_count"],
            "type_change_count": summary["type_change_count"],
            "security_findings_count": len(analysis["security_findings"]),
            "critical_count": sev_counts["critical"],
            "high_count": sev_counts["high"],
            "medium_count": sev_counts["medium"],
            "low_count": sev_counts["low"],
            "risk_score": risk["risk_score"],
            "drift_score": summary["drift_score"],
            "risk_level": risk["risk_level"],
            "verdict": risk["verdict"],
            "result_payload": payload,
        }

        comparison_id = ComparisonModel.create(record, findings_rows, db_path=db_path)
        stored = ComparisonModel.get_by_id(comparison_id, db_path=db_path)
        return stored or {"id": comparison_id, **record}

    @staticmethod
    def _build_finding_rows(comp_result: dict[str, Any], analysis: dict[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        rec_by_key = {rec["key_path"]: rec["title"] for rec in analysis.get("recommendations", [])}

        for item in comp_result.get("missing", []):
            rows.append(
                {
                    "finding_category": "missing",
                    "key_path": item["key_path"],
                    "base_value": item.get("base_preview", ""),
                    "target_value": "—",
                    "severity": item.get("severity", "medium"),
                    "title": f"Missing setting '{item['key_path']}'",
                    "impact": item.get("impact", ""),
                    "recommendation": rec_by_key.get(item["key_path"], "Add setting to target environment."),
                    "is_sensitive": item.get("is_sensitive", False),
                }
            )

        for item in comp_result.get("changed", []):
            rows.append(
                {
                    "finding_category": "changed",
                    "key_path": item["key_path"],
                    "base_value": item.get("base_preview", ""),
                    "target_value": item.get("target_preview", ""),
                    "severity": item.get("severity", "low"),
                    "title": f"Changed value at '{item['key_path']}'",
                    "impact": item.get("impact", ""),
                    "recommendation": rec_by_key.get(item["key_path"], "Verify intentional divergence."),
                    "is_sensitive": item.get("is_sensitive", False),
                }
            )

        for item in comp_result.get("extra", []):
            rows.append(
                {
                    "finding_category": "extra",
                    "key_path": item["key_path"],
                    "base_value": "—",
                    "target_value": item.get("target_preview", ""),
                    "severity": item.get("severity", "low"),
                    "title": f"Extra target setting '{item['key_path']}'",
                    "impact": item.get("impact", ""),
                    "recommendation": "Document or backport to baseline if shared across tiers.",
                    "is_sensitive": item.get("is_sensitive", False),
                }
            )

        for item in comp_result.get("type_changes", []):
            rows.append(
                {
                    "finding_category": "type_change",
                    "key_path": item["key_path"],
                    "base_value": f"{item.get('base_preview', '')} ({item.get('base_type')})",
                    "target_value": f"{item.get('target_preview', '')} ({item.get('target_type')})",
                    "severity": item.get("severity", "high"),
                    "title": f"Type mismatch on '{item['key_path']}'",
                    "impact": item.get("impact", ""),
                    "recommendation": rec_by_key.get(item["key_path"], "Align primitive value type across files."),
                    "is_sensitive": item.get("is_sensitive", False),
                }
            )

        for finding in [*analysis.get("security_findings", []), *analysis.get("environment_findings", [])]:
            base_preview, _ = mask_value_if_sensitive(finding["key_path"], finding.get("base_value", ""))
            target_preview, _ = mask_value_if_sensitive(finding["key_path"], finding.get("target_value", ""))
            rows.append(
                {
                    "finding_category": finding["category"],
                    "key_path": finding["key_path"],
                    "base_value": format_value_preview(base_preview),
                    "target_value": format_value_preview(target_preview),
                    "severity": finding["severity"],
                    "title": finding["title"],
                    "impact": finding.get("impact", ""),
                    "recommendation": rec_by_key.get(finding["key_path"], finding.get("description", "")),
                    "is_sensitive": finding.get("is_sensitive", False),
                }
            )

        return rows

    @staticmethod
    def get_comparison(comparison_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
        """Fetch a comparison run by ID."""
        return ComparisonModel.get_by_id(comparison_id, db_path=db_path)
