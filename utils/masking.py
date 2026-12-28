"""Masking utilities for sensitive configuration values."""

from __future__ import annotations

import re
from typing import Any


SENSITIVE_KEY_TOKENS = (
    "password",
    "passwd",
    "pwd",
    "secret",
    "api_key",
    "apikey",
    "token",
    "private_key",
    "access_key",
    "client_secret",
    "jwt",
    "auth_key",
    "webhook_secret",
    "encryption_key",
    "signing_key",
    "sentry_dsn",
    "connection_string",
    "dsn",
    "credential",
)

PLACEHOLDER_PATTERNS = (
    re.compile(r"^\$\{[A-Za-z0-9_.-]+\}$"),
    re.compile(r"^\{\{[A-Za-z0-9_.-]+\}\}$"),
    re.compile(r"^<[A-Za-z0-9_.-]+>$"),
    re.compile(r"^\$[A-Z][A-Z0-9_]{2,}$"),
    re.compile(r"^ENV\[.+\]$", re.IGNORECASE),
)

SECRET_VALUE_PATTERNS = (
    re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{10,}\b"),
    re.compile(r"\bpk_(?:live|test)_[A-Za-z0-9]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}\b"),
    re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----"),
    re.compile(r"[a-zA-Z]+://[^:\s]+:[^@\s]+@[^\s]+"),
)


def is_sensitive_key(key_path: str) -> bool:
    """Return True when the configuration key name likely holds a secret."""
    normalized = key_path.lower().replace("-", "_")
    segments = normalized.split(".")
    leaf = segments[-1]
    if any(token in leaf for token in SENSITIVE_KEY_TOKENS):
        return True
    return any(token in normalized for token in ("password", "secret", "private_key", "api_key", "token"))


def is_placeholder_value(value: Any) -> bool:
    """Return True when value is an environment-variable placeholder rather than a literal secret."""
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text:
        return False
    return any(pattern.match(text) for pattern in PLACEHOLDER_PATTERNS)


def looks_like_secret_value(value: Any) -> bool:
    """Return True if a literal value matches common API key, token, or DSN patterns."""
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text or is_placeholder_value(text):
        return False
    return any(pattern.search(text) for pattern in SECRET_VALUE_PATTERNS)


def mask_secret_value(value: Any) -> str:
    """Return a masked representation of a secret without exposing full credentials."""
    if value is None:
        return "null"
    text = str(value)
    if not text:
        return "(empty)"
    if is_placeholder_value(text):
        return text
    if "://" in text and "@" in text:
        scheme, rest = text.split("://", 1)
        creds, host = rest.split("@", 1)
        user = creds.split(":", 1)[0]
        return f"{scheme}://{user}:••••@{host}"
    if len(text) <= 4:
        return "••••"
    if len(text) <= 8:
        return f"{text[0]}••••{text[-1]}"
    return f"{text[:3]}••••{text[-3:]}"


def mask_value_if_sensitive(key_path: str, value: Any) -> tuple[Any, bool]:
    """Return (masked_or_original_value, is_sensitive_flag)."""
    sensitive = is_sensitive_key(key_path) or looks_like_secret_value(value)
    if not sensitive:
        return value, False
    if is_placeholder_value(value):
        return value, True
    if isinstance(value, (dict, list)):
        return mask_config_dict(value) if isinstance(value, dict) else [mask_secret_value(v) for v in value], True
    return mask_secret_value(value), True


def mask_config_dict(config: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Recursively mask sensitive entries in a configuration dictionary."""
    masked: dict[str, Any] = {}
    for key, val in config.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(val, dict):
            masked[key] = mask_config_dict(val, prefix=path)
        elif isinstance(val, list):
            if is_sensitive_key(path):
                masked[key] = [mask_secret_value(item) if not is_placeholder_value(item) else item for item in val]
            else:
                masked[key] = [
                    mask_config_dict(item, prefix=path)
                    if isinstance(item, dict)
                    else (mask_secret_value(item) if looks_like_secret_value(item) else item)
                    for item in val
                ]
        else:
            masked_val, _ = mask_value_if_sensitive(path, val)
            masked[key] = masked_val
    return masked
