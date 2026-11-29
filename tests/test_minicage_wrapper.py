"""Integration tests for MiniCAGEBlueEnv, scenario loader, and RandomAgent."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from src.agents.random_agent import RandomAgent
from src.env.minicage_wrapper import MiniCAGEBlueEnv, decode_blue_action, make_minicage_env
from src.env.scenario_loader import resolve_episode_length

MINICAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "third_party"
    / "CybORG_plus_plus"
    / "mini_CAGE"
    / "minimal.py"
)

pytestmark = pytest.mark.skipif(
    not MINICAGE_PATH.exists(),
    reason="MiniCAGE not cloned yet (run scripts/setup_minicage).",
)


def test_gymnasium_env_checker() -> None:
    env = make_minicage_env(red_agent="bline", episode_length=20)
    check_env(env, skip_render_check=True)
    env.close()


@pytest.mark.parametrize("red_agent", ["bline", "meander", "random"])
def test_tiny_episode_completes_for_all_attackers(red_agent: str) -> None:
    horizon = resolve_episode_length("tiny", {"smoke_episode_length": 20})
    env = make_minicage_env(red_agent=red_agent, episode_length=horizon, seed=42)
    agent = RandomAgent(action_space=env.action_space, seed=42)

    obs, info = env.reset(seed=42)
    assert obs.shape == (78,)
    assert obs.dtype == np.float32
    assert info["compromised_hosts"] == 0

    steps = 0
    terminated = False
    while not terminated:
        action = agent.get_action(obs)
        obs, reward, terminated, truncated, info = env.step(action)
        assert not truncated
        assert obs.shape == (78,)
        assert np.all(np.isfinite(obs))
        assert np.isfinite(reward)
        steps += 1

    assert steps == 20
    env.close()


def test_restore_cost_recalculation_exactness() -> None:
    env_low = MiniCAGEBlueEnv(red_agent="bline", restore_cost=0.25, episode_length=10)
    env_high = MiniCAGEBlueEnv(red_agent="bline", restore_cost=3.0, episode_length=10)

    restore_ent0_idx = env_low.blue_action_map.index("restore_ent0")
    restore_user0_idx = env_low.blue_action_map.index("restore_user0")
    assert decode_blue_action(restore_ent0_idx, env_low.blue_action_map) == ("restore", "ent0")

    env_low.reset(seed=123)
    _, reward_low, _, _, info_low = env_low.step(restore_ent0_idx)

    env_high.reset(seed=123)
    _, reward_high, _, _, info_high = env_high.step(restore_ent0_idx)

    assert info_low["blue_success"] == 1
    assert info_low["restore_executed"] is True
    assert info_low["raw_reward"] == pytest.approx(info_high["raw_reward"])
    assert (reward_low - reward_high) == pytest.approx(2.75)

    # user0 restore is masked by SimplifiedCAGE (blue_success == -1) -> no cost adjustment
    env_low.reset(seed=123)
    _, masked_low, _, _, masked_info_low = env_low.step(restore_user0_idx)
    env_high.reset(seed=123)
    _, masked_high, _, _, masked_info_high = env_high.step(restore_user0_idx)

    assert masked_info_low["blue_success"] == -1
    assert masked_info_low["restore_executed"] is False
    assert masked_low == pytest.approx(masked_high)

    env_low.close()
    env_high.close()


def test_random_agent_is_deterministic_per_seed() -> None:
    agent_a = RandomAgent(seed=7)
    agent_b = RandomAgent(seed=7)
    dummy_obs = np.zeros(78, dtype=np.float32)

    seq_a = [agent_a.get_action(dummy_obs) for _ in range(10)]
    seq_b = [agent_b.get_action(dummy_obs) for _ in range(10)]
    assert seq_a == seq_b
