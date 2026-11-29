"""Smoke tests for PPO training, checkpoint save/load, evaluation, and plotting."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.agents.ppo_defender import PPODefenderAgent
from src.evaluation.evaluate import evaluate_agent
from src.training.train_defender import train_single_seed
from src.utils.config import load_config
from src.viz.plot_learning_curves import generate_learning_curves_plot

MINICAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "third_party"
    / "CybORG_plus_plus"
    / "mini_CAGE"
    / "minimal.py"
)


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_ppo_smoke_train_eval_and_plot(tmp_path: Path) -> None:
    cfg = load_config(Path(__file__).resolve().parent.parent / "configs" / "base.yaml")
    cfg["experiment"]["name"] = "ppo_smoke"
    cfg["env"]["episode_length"] = 20
    cfg["ppo"]["n_envs"] = 2
    cfg["ppo"]["n_steps"] = 64
    cfg["ppo"]["batch_size"] = 32
    cfg["ppo"]["n_epochs"] = 2
    cfg["ppo"]["total_timesteps"] = 256

    curve_csv = tmp_path / "learning_curves.csv"
    ckpt_dir = tmp_path / "checkpoints"

    ckpt_path = train_single_seed(
        cfg=cfg,
        seed=42,
        eval_seed=9999,
        eval_freq=128,
        n_eval_episodes=2,
        checkpoint_dir=ckpt_dir,
        learning_curve_csv=curve_csv,
        verbose=0,
    )
    assert ckpt_path.exists()
    assert curve_csv.exists()

    df_curve = pd.read_csv(curve_csv)
    assert len(df_curve) >= 2
    assert set(["seed", "timesteps", "mean_reward", "service_availability"]).issubset(
        df_curve.columns
    )

    eval_df = evaluate_agent(
        agent_name="ppo",
        agent_factory=lambda: PPODefenderAgent.load(ckpt_path, device="cpu"),
        red_agent="bline",
        restore_cost=1.0,
        episode_length=20,
        remove_bugs=True,
        n_episodes=3,
        eval_seed=9999,
    )
    assert len(eval_df) == 3

    png_path, pdf_path = generate_learning_curves_plot(
        curves_csv=curve_csv,
        baselines_csv=None,
        red_agent="bline",
        out_dir=tmp_path / "figures",
        stem="smoke_curve",
    )
    assert png_path.exists() and png_path.stat().st_size > 0
    assert pdf_path.exists() and pdf_path.stat().st_size > 0
