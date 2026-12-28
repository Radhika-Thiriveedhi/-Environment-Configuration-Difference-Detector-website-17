"""Assigns business, operational, and security impact narratives to findings."""

from __future__ import annotations

from typing import Any


class ImpactAnalyzer:
    """Annotates configuration diffs and security findings with clear impact statements."""

    @staticmethod
    def describe_security_impact(finding: dict[str, Any]) -> str:
        """Return concrete security/runtime impact text for a security or environment finding."""
        rule_id = finding.get("rule_id", "")
        key_path = finding.get("key_path", "configuration key")

        impact_map = {
            "SEC-001": (
                f"Storing plaintext credentials at '{key_path}' in versioned configuration files increases "
                "exposure risk across repositories, logs, and container images."
            ),
            "SEC-002": (
                f"Predictable or dev-labeled secrets at '{key_path}' can be guessed or reused by attackers "
                "to forge sessions, tokens, or administrative requests."
            ),
            "SEC-003": (
                f"Sharing credentials at '{key_path}' across environments means a compromise in lower "
                "environments directly unlocks Production systems."
            ),
            "SEC-004": (
                "Active debug mode exposes interactive tracebacks, internal file paths, and runtime "
                "environment variables to external callers."
            ),
            "SEC-005": (
                "Disabling TLS/SSL verification exposes database traffic, authentication cookies, or API calls "
                "to interception and man-in-the-middle tampering."
            ),
            "SEC-006": (
                "Plaintext HTTP endpoints transmit webhook signatures, customer metadata, and API payloads "
                "unencrypted across networks."
            ),
            "SEC-007": (
                "Wildcard CORS ('*') permits untrusted browser origins to issue cross-origin API requests "
                "against authenticated endpoints."
            ),
            "SEC-008": (
                f"Disabling '{key_path}' removes defense-in-depth protections and weakens compliance auditability."
            ),
            "SEC-009": (
                f"Pointing '{key_path}' at a local or development host causes connection failures or accidental "
                "routing into non-isolated endpoints."
            ),
            "SEC-010": (
                "Verbose DEBUG/TRACE logging increases disk I/O and risks persisting sensitive request payloads."
            ),
            "ENV-001": (
                f"Omitting '{key_path}' falls back to library defaults, risking hanging connections or thread "
                "exhaustion under peak load."
            ),
            "ENV-002": (
                f"A data-type change on '{key_path}' can trigger startup exceptions or subtle boolean/integer "
                "parsing bugs in strict application schemas."
            ),
            "ENV-003": (
                "Running a single worker creates a throughput bottleneck and single-point stall during blocking I/O."
            ),
            "ENV-004": (
                "Publicly accessible API docs reveal internal routes and schema structures to automated scanners."
            ),
            "ENV-005": (
                f"Undocumented setting '{key_path}' creates environment parity drift between Staging and Production."
            ),
        }
        return impact_map.get(
            rule_id,
            f"Configuration drift at '{key_path}' may cause unexpected runtime divergence between environments.",
        )

    @classmethod
    def classify_diff_severity(cls, key_path: str, status: str) -> str:
        """Assign severity to a structural diff item based on key domain and change kind."""
        lower = key_path.lower()
        if status == "type_change":
            return "high"
        if status == "missing":
            if any(tok in lower for tok in ("secret", "ssl", "tls", "auth", "csrf", "password", "token")):
                return "critical"
            if any(tok in lower for tok in ("timeout", "pool", "rate_limit", "host", "port", "database")):
                return "high"
            return "medium"
        if status == "changed":
            if any(tok in lower for tok in ("debug", "ssl", "tls", "secret", "cors", "csrf")):
                return "high"
            if any(tok in lower for tok in ("host", "port", "pool", "rate_limit", "workers", "log_level")):
                return "medium"
            return "low"
        if status == "extra":
            return "low"
        return "info"

    @classmethod
    def describe_diff_impact(cls, item: dict[str, Any], base_label: str, target_label: str) -> str:
        """Return impact explanation for a missing, changed, extra, or type-changed setting."""
        status = item.get("status", "changed")
        key_path = item.get("key_path", "")

        if status == "missing":
            return (
                f"'{key_path}' is configured in {base_label} but absent in {target_label}; the service "
                "may crash on startup or silently rely on unsafe defaults."
            )
        if status == "type_change":
            return (
                f"'{key_path}' changed from {item.get('base_type')} to {item.get('target_type')}, which "
                "can break strict type checks, port bindings, or boolean flags."
            )
        if status == "extra":
            return (
                f"'{key_path}' exists only in {target_label}; verify whether {base_label} templates "
                "need updating to stay aligned."
            )
        return (
            f"Value divergence at '{key_path}' alters runtime behavior between {base_label} and {target_label}."
        )
