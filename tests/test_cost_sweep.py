"""Unit and smoke tests for restore-cost sweep and trade-off plotting."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.evaluation.cost_sweep import cost_tag, run_cost_sweep
from src.utils.config import load_config
from src.viz.plot_cost_tradeoff import generate_cost_tradeoff_plot

MINICAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "third_party"
    / "CybORG_plus_plus"
    / "mini_CAGE"
    / "minimal.py"
)


def test_cost_tag_formatting() -> None:
    assert cost_tag(0.0) == "0p00"
    assert cost_tag(0.25) == "0p25"
    assert cost_tag(1.0) == "1p00"
    assert cost_tag(4.0) == "4p00"


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_mini_cost_sweep_and_tradeoff_plot(tmp_path: Path) -> None:
    cfg = load_config(Path(__file__).resolve().parent.parent / "configs" / "base.yaml")
    cfg["env"]["episode_length"] = 20
    cfg["ppo"]["n_envs"] = 2
    cfg["ppo"]["n_steps"] = 64
    cfg["ppo"]["batch_size"] = 32
    cfg["ppo"]["n_epochs"] = 2
    cfg["ppo"]["total_timesteps"] = 128

    raw_df = run_cost_sweep(
        cfg=cfg,
        sweep_costs=[0.5, 2.0],
        sweep_seeds=[42],
        eval_seed=9999,
        n_episodes=2,
        checkpoint_dir=tmp_path / "checkpoints",
        reuse_baseline_at_one=False,
        verbose=0,
    )
    assert set(raw_df["restore_cost"].unique()) == {0.5, 2.0}
    assert set(raw_df["agent"].unique()) == {
        "ppo",
        "rule_react_restore",
        "rule_react_decoy",
    }

    raw_csv = tmp_path / "cost_sweep_smoke.csv"
    raw_df.to_csv(raw_csv, index=False)
    png_path, pdf_path = generate_cost_tradeoff_plot(
        raw_csv=raw_csv,
        out_dir=tmp_path / "figures",
        stem="tradeoff_smoke",
    )
    assert png_path.exists() and png_path.stat().st_size > 0
    assert pdf_path.exists() and pdf_path.stat().st_size > 0
