"""Evaluates configuration files and diffs for security misconfigurations and risks."""

from __future__ import annotations

from typing import Any

from analyzer.sensitive_value_detector import SensitiveValueDetector
from utils.masking import is_placeholder_value, is_sensitive_key, mask_secret_value


WEAK_SECRET_LITERALS = {
    "secret",
    "changeme",
    "password",
    "123456",
    "admin",
    "root",
    "test",
    "dev",
    "default",
}

LOCAL_DEV_MARKERS = ("localhost", "127.0.0.1", "0.0.0.0:5000", "sqlite:///", "mailhog", ".local")


def _is_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val == 1
    if isinstance(val, str):
        return val.strip().lower() in {"true", "1", "yes", "on"}
    return False


def _is_falsy(val: Any) -> bool:
    if isinstance(val, bool):
        return not val
    if isinstance(val, (int, float)):
        return val == 0
    if isinstance(val, str):
        return val.strip().lower() in {"false", "0", "no", "off", "disable", "disabled"}
    return False


def _tier_flags(env_label: str, env_tier: str | None = None) -> tuple[bool, bool]:
    ref = (env_tier or env_label).lower()
    is_prod = "prod" in ref
    is_staging = "stag" in ref
    return is_prod, is_staging


class SecurityAnalyzer:
    """Checks parsed target configs and environment transitions for security flaws."""

    @classmethod
    def analyze(
        cls,
        base_flat: dict[str, Any],
        target_flat: dict[str, Any],
        base_label: str = "Development",
        target_label: str = "Production",
        target_tier: str | None = None,
    ) -> list[dict[str, Any]]:
        """Run security checks across target settings and base->target secret reuse."""
        findings: list[dict[str, Any]] = []
        is_prod, is_staging = _tier_flags(target_label, target_tier)
        is_restricted = is_prod or is_staging

        # 1. Hardcoded & literal secrets
        for sec in SensitiveValueDetector.scan(target_flat, environment_label=target_label):
            if sec["exposure_status"] == "exposed_literal":
                findings.append(
                    {
                        "rule_id": "SEC-001",
                        "category": "security",
                        "key_path": sec["key_path"],
                        "severity": sec["severity"],
                        "title": "Hardcoded Secret or Credential Detected",
                        "base_value": mask_secret_value(base_flat.get(sec["key_path"]))
                        if sec["key_path"] in base_flat
                        else "—",
                        "target_value": sec["masked_preview"],
                        "description": sec["reason"],
                        "is_sensitive": True,
                    }
                )

                raw_val = str(target_flat.get(sec["key_path"], "")).strip().lower()
                if raw_val in WEAK_SECRET_LITERALS or "do-not-use" in raw_val or "dev-" in raw_val:
                    findings.append(
                        {
                            "rule_id": "SEC-002",
                            "category": "security",
                            "key_path": sec["key_path"],
                            "severity": "critical" if is_restricted else "high",
                            "title": "Weak or Development-Grade Secret Value",
                            "base_value": mask_secret_value(base_flat.get(sec["key_path"]))
                            if sec["key_path"] in base_flat
                            else "—",
                            "target_value": sec["masked_preview"],
                            "description": (
                                f"Setting '{sec['key_path']}' uses a predictable or development-labeled secret in {target_label}."
                            ),
                            "is_sensitive": True,
                        }
                    )

        # 2. Secret reuse across environments
        if is_restricted:
            for key_path in sorted(set(base_flat.keys()) & set(target_flat.keys())):
                if not is_sensitive_key(key_path):
                    continue
                b_val = base_flat[key_path]
                t_val = target_flat[key_path]
                if (
                    isinstance(t_val, str)
                    and t_val.strip()
                    and not is_placeholder_value(t_val)
                    and b_val == t_val
                ):
                    findings.append(
                        {
                            "rule_id": "SEC-003",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "critical",
                            "title": "Identical Credential Reused Across Environments",
                            "base_value": mask_secret_value(b_val),
                            "target_value": mask_secret_value(t_val),
                            "description": (
                                f"'{key_path}' shares the exact same literal credential in {base_label} and {target_label}."
                            ),
                            "is_sensitive": True,
                        }
                    )

        # 3. Per-key security posture checks in target
        for key_path, value in sorted(target_flat.items()):
            leaf = key_path.lower().split(".")[-1]
            full_lower = key_path.lower()

            # Debug mode enabled
            if leaf in {"debug", "flask_debug", "app_debug", "debug_mode"} and _is_truthy(value):
                if is_restricted:
                    findings.append(
                        {
                            "rule_id": "SEC-004",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "critical" if is_prod else "high",
                            "title": f"Debug Mode Enabled in {target_label}",
                            "base_value": str(base_flat.get(key_path, "—")),
                            "target_value": str(value),
                            "description": (
                                f"'{key_path}' is enabled in {target_label}, risking stack-trace and secret disclosure."
                            ),
                            "is_sensitive": False,
                        }
                    )

            # Insecure SSL / TLS / HTTP flags
            if any(tok in full_lower for tok in ("ssl_verify", "verify_ssl", "ssl_mode", "tls_enabled", "cookie_secure", "allow_http")):
                if ("allow_http" in leaf and _is_truthy(value)) or (
                    "allow_http" not in leaf and _is_falsy(value)
                ):
                    if is_restricted:
                        findings.append(
                            {
                                "rule_id": "SEC-005",
                                "category": "security",
                                "key_path": key_path,
                                "severity": "high" if is_prod else "medium",
                                "title": "Transport Encryption / TLS Verification Disabled",
                                "base_value": str(base_flat.get(key_path, "—")),
                                "target_value": str(value),
                                "description": (
                                    f"'{key_path}' weakens TLS/HTTPS enforcement in {target_label} ({value})."
                                ),
                                "is_sensitive": False,
                            }
                        )

            # Plaintext HTTP URLs for webhooks/APIs in restricted envs
            if isinstance(value, str) and value.strip().lower().startswith("http://"):
                lower_val = value.strip().lower()
                is_local = any(m in lower_val for m in ("localhost", "127.0.0.1"))
                if is_restricted and (not is_local or is_prod):
                    findings.append(
                        {
                            "rule_id": "SEC-006",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "high",
                            "title": "Unencrypted HTTP Endpoint in Protected Environment",
                            "base_value": str(base_flat.get(key_path, "—")),
                            "target_value": value,
                            "description": (
                                f"Endpoint '{key_path}' uses plaintext HTTP instead of HTTPS in {target_label}."
                            ),
                            "is_sensitive": False,
                        }
                    )

            # Wildcard CORS
            if "cors" in full_lower:
                has_wildcard = value == "*" or (isinstance(value, list) and "*" in value)
                if has_wildcard and is_restricted:
                    findings.append(
                        {
                            "rule_id": "SEC-007",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "high" if is_prod else "medium",
                            "title": "Overly Permissive Wildcard CORS Policy",
                            "base_value": str(base_flat.get(key_path, "—")),
                            "target_value": str(value),
                            "description": (
                                f"'{key_path}' allows wildcard '*' origin in {target_label}, exposing APIs to arbitrary sites."
                            ),
                            "is_sensitive": False,
                        }
                    )

            # CSRF / Auth / Audit disabled in restricted envs
            if leaf in {"csrf_enabled", "auth_enabled", "audit_logging", "audit_trail"} and _is_falsy(value):
                if is_restricted:
                    findings.append(
                        {
                            "rule_id": "SEC-008",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "high" if is_prod else "medium",
                            "title": f"Security Control Disabled ({leaf})",
                            "base_value": str(base_flat.get(key_path, "—")),
                            "target_value": str(value),
                            "description": f"Security control '{key_path}' is turned off in {target_label}.",
                            "is_sensitive": False,
                        }
                    )

            # Localhost / dev host leakage into staging or prod
            if is_restricted and isinstance(value, str):
                lower_val = value.lower()
                if ("host" in leaf or "dsn" in leaf or "url" in leaf) and any(
                    marker in lower_val for marker in ("localhost", "127.0.0.1", "sqlite:///")
                ):
                    findings.append(
                        {
                            "rule_id": "SEC-009",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "high" if is_prod else "medium",
                            "title": "Localhost or Development Resource Referenced",
                            "base_value": str(base_flat.get(key_path, "—")),
                            "target_value": value,
                            "description": (
                                f"'{key_path}' points to local/development target '{value}' inside {target_label}."
                            ),
                            "is_sensitive": False,
                        }
                    )

            # Verbose DEBUG logging in Production
            if leaf == "log_level" and isinstance(value, str) and value.strip().upper() in {"DEBUG", "TRACE"}:
                if is_prod:
                    findings.append(
                        {
                            "rule_id": "SEC-010",
                            "category": "security",
                            "key_path": key_path,
                            "severity": "medium",
                            "title": "Verbose Debug Logging Enabled in Production",
                            "base_value": str(base_flat.get(key_path, "—")),
                            "target_value": value,
                            "description": (
                                f"'{key_path}' is set to '{value}' in {target_label}, which may log sensitive payloads."
                            ),
                            "is_sensitive": False,
                        }
                    )

        return findings
