"""Smoke and integration tests for MiniCAGERedEnv, PPOAttackerAgent, and heatmap viz."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from gymnasium.utils.env_checker import check_env

from src.agents.ppo_attacker import PPOAttackerAgent
from src.agents.rule_based_agent import RuleBasedAgent
from src.env.minicage_wrapper import make_minicage_env, make_minicage_red_env
from src.training.train_attacker import train_attacker
from src.utils.config import load_yaml
from src.viz.plot_generalization_heatmap import generate_generalization_heatmap

MINICAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "third_party"
    / "CybORG_plus_plus"
    / "mini_CAGE"
    / "minimal.py"
)


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_red_env_passes_gymnasium_checker() -> None:
    env = make_minicage_red_env(
        blue_agent=RuleBasedAgent(strategy="react_restore"),
        episode_length=20,
    )
    check_env(env, skip_render_check=True)
    env.close()


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_attacker_smoke_train_load_and_blue_eval(tmp_path: Path) -> None:
    cfg = load_yaml(Path(__file__).resolve().parent.parent / "configs" / "attacker.yaml")
    cfg["experiment"]["name"] = "ppo_attacker_smoke"
    cfg["env"]["episode_length"] = 20
    cfg["env"]["defender_checkpoint"] = "rule_react_decoy"
    cfg["ppo"]["n_envs"] = 2
    cfg["ppo"]["n_steps"] = 64
    cfg["ppo"]["batch_size"] = 32
    cfg["ppo"]["n_epochs"] = 2
    cfg["ppo"]["total_timesteps"] = 256
    cfg["evaluation"]["eval_freq"] = 128
    cfg["evaluation"]["n_episodes"] = 2

    curve_csv = tmp_path / "attacker_curve.csv"
    ckpt_dir = tmp_path / "checkpoints"

    ckpt_path = train_attacker(
        cfg=cfg,
        seed=42,
        eval_seed=9999,
        checkpoint_dir=ckpt_dir,
        curve_csv=curve_csv,
        verbose=0,
    )
    assert ckpt_path.exists()
    assert curve_csv.exists()

    attacker = PPOAttackerAgent.load(ckpt_path, device="cpu")
    blue_env = make_minicage_env(
        red_agent="ppo_attacker",
        episode_length=20,
        attacker_checkpoint=ckpt_path,
    )
    obs, _ = blue_env.reset(seed=42)
    action = attacker.get_action(blue_env._red_obs)
    assert action.shape == (1, 1)
    _, reward, terminated, _, _ = blue_env.step(0)
    assert not terminated
    assert isinstance(reward, float)
    blue_env.close()


def test_generalization_heatmap_plot(tmp_path: Path) -> None:
    rows = [
        ("ppo", "bline", -236.7, 0.998),
        ("ppo", "meander", -300.0, 0.950),
        ("ppo", "bline_legacy", -250.0, 0.990),
        ("ppo", "ppo_attacker", -450.0, 0.850),
        ("rule_react_decoy", "bline", -78.4, 1.0),
        ("rule_react_decoy", "meander", -163.1, 1.0),
        ("rule_react_decoy", "bline_legacy", -80.0, 1.0),
        ("rule_react_decoy", "ppo_attacker", -300.0, 0.900),
    ]
    df = pd.DataFrame(
        [
            {
                "agent": a,
                "red_agent": r,
                "cumulative_reward_mean": rew,
                "service_availability_mean": avail,
            }
            for a, r, rew, avail in rows
        ]
    )
    csv_path = tmp_path / "gen_summary.csv"
    df.to_csv(csv_path, index=False)
    png_path, pdf_path = generate_generalization_heatmap(
        summary_csv=csv_path,
        out_dir=tmp_path / "figures",
    )
    assert png_path.exists() and png_path.stat().st_size > 0
    assert pdf_path.exists() and pdf_path.stat().st_size > 0
