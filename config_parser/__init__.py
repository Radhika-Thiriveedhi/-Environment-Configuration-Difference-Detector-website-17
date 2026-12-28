"""Configuration parsers for JSON, YAML, INI/CFG, and TOML files."""


class ConfigParseError(ValueError):
    """Raised when a configuration file or payload cannot be parsed safely."""
