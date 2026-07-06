from __future__ import annotations

from copy import deepcopy
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from .constants import DEFAULT_CONFIG


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(source: str | Path | Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Load config from YAML or an in-memory mapping over the built-in defaults."""
    if source is None:
        return deepcopy(DEFAULT_CONFIG)

    if isinstance(source, Mapping):
        return _deep_merge(DEFAULT_CONFIG, dict(source))

    config_path = Path(source)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file does not exist: {config_path}")

    with config_path.open("r", encoding="utf-8") as fp:
        data = yaml.safe_load(fp) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config file must contain a YAML mapping: {config_path}")
    return _deep_merge(DEFAULT_CONFIG, data)
