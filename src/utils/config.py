"""YAML configuration loading, recursive merging, and schema validation."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

VALID_RED_AGENTS = frozenset({"bline", "meander", "ppo_attacker", "random"})


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file and return a dictionary."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")
    with file_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Configuration root must be a mapping in {file_path}")
    return data


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge an override dictionary into a copy of base."""
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def validate_config(cfg: dict[str, Any]) -> None:
    """Validate required sections and value ranges in a merged configuration."""
    for section in ("experiment", "env", "ppo", "evaluation"):
        if section not in cfg or not isinstance(cfg[section], dict):
            raise ValueError(f"Missing or invalid config section: '{section}'")

    env_cfg = cfg["env"]
    if env_cfg.get("red_agent") not in VALID_RED_AGENTS:
        raise ValueError(
            f"Unsupported env.red_agent '{env_cfg.get('red_agent')}'. "
            f"Expected one of {sorted(VALID_RED_AGENTS)}."
        )
    if float(env_cfg.get("restore_cost", -1.0)) < 0.0:
        raise ValueError("env.restore_cost must be non-negative.")
    if int(env_cfg.get("episode_length", 0)) <= 0:
        raise ValueError("env.episode_length must be positive.")

    ppo_cfg = cfg["ppo"]
    if int(ppo_cfg.get("total_timesteps", 0)) <= 0:
        raise ValueError("ppo.total_timesteps must be positive.")
    if int(ppo_cfg.get("n_envs", 0)) <= 0:
        raise ValueError("ppo.n_envs must be positive.")


def load_config(
    base_path: str | Path,
    override_path: str | Path | None = None,
) -> dict[str, Any]:
    """Load base YAML config, optionally merge an override YAML, and validate."""
    cfg = load_yaml(base_path)
    if override_path is not None:
        cfg = deep_merge(cfg, load_yaml(override_path))
    validate_config(cfg)
    return cfg
