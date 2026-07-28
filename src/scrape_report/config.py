"""YAML config loader."""

from pathlib import Path
import yaml


def load_config(path: str | Path) -> dict:
    """Load and validate a YAML scrape config.

    Expected top-level keys:
        name: str           — human label
        urls: list[str]     — start URLs
        selectors: dict     — field → CSS selector
        schedule: str       — cron expression (optional)
        email: dict         — SMTP settings (optional)
    """
    with open(path) as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ValueError(f"Config must be a YAML mapping, got {type(cfg).__name__}")
    required = ("name", "urls", "selectors")
    missing = [k for k in required if k not in cfg]
    if missing:
        raise ValueError(f"Config missing required keys: {missing}")
    if not cfg["urls"]:
        raise ValueError("Config 'urls' must not be empty")
    if not cfg["selectors"]:
        raise ValueError("Config 'selectors' must not be empty")
    return cfg
