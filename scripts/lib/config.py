"""Helpers for normalizing the documented nested configuration schema."""

from typing import Any, Dict


_CONFIG_SECTIONS = ("search", "download", "rate_limiting", "filtering", "output")
_KEY_ALIASES = {
    "default_server": "server",
    "delay_seconds": "rate_limit_delay",
    "top_n_results": "top_n",
}


def normalize_script_config(config: Any) -> Dict[str, Any]:
    """Flatten known config sections without mutating the source mapping."""
    if not isinstance(config, dict):
        return {}

    normalized = {
        key: value for key, value in config.items() if not isinstance(value, dict)
    }
    for section in _CONFIG_SECTIONS:
        values = config.get(section)
        if not isinstance(values, dict):
            continue
        for key, value in values.items():
            normalized.setdefault(_KEY_ALIASES.get(key, key), value)

    return normalized
