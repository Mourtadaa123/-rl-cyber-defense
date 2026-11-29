"""Validation tests for YAML configurations and override merging."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.utils.config import deep_merge, load_config, load_yaml, validate_config

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_base_config_loads_and_matches_calibrated_budget() -> None:
    cfg = load_config(REPO_ROOT / "configs" / "base.yaml")
    assert cfg["env"]["backend"] == "minicage"
    assert cfg["env"]["red_agent"] == "bline"
    assert cfg["env"]["restore_cost"] == 1.0
    assert cfg["ppo"]["benchmark_timesteps"] == 50000
    assert cfg["ppo"]["total_timesteps"] == 100000
    assert cfg["ppo"]["n_envs"] == 8
    assert cfg["ppo"]["n_steps"] == 256
    assert cfg["ppo"]["total_timesteps"] >= cfg["ppo"]["benchmark_timesteps"]


def test_cost_overrides_merge_cleanly() -> None:
    low = load_config(
        REPO_ROOT / "configs" / "base.yaml",
        REPO_ROOT / "configs" / "cost_low.yaml",
    )
    high = load_config(
        REPO_ROOT / "configs" / "base.yaml",
        REPO_ROOT / "configs" / "cost_high.yaml",
    )
    assert low["env"]["restore_cost"] == 0.25
    assert high["env"]["restore_cost"] == 3.0
    assert low["ppo"]["learning_rate"] == high["ppo"]["learning_rate"]


def test_cost_sweep_and_seeds_yaml() -> None:
    sweep = load_yaml(REPO_ROOT / "configs" / "cost_sweep.yaml")
    seeds = load_yaml(REPO_ROOT / "configs" / "seeds.yaml")

    values = sweep["sweep"]["values"]
    assert values == sorted(values)
    assert 1.0 in values
    assert len(seeds["seeds"]["train_seeds"]) >= 5


def test_invalid_config_rejected() -> None:
    base = load_yaml(REPO_ROOT / "configs" / "base.yaml")
    bad_cost = deep_merge(base, {"env": {"restore_cost": -0.5}})
    with pytest.raises(ValueError, match="non-negative"):
        validate_config(bad_cost)

    bad_red = deep_merge(base, {"env": {"red_agent": "unknown_red"}})
    with pytest.raises(ValueError, match="Unsupported env.red_agent"):
        validate_config(bad_red)
