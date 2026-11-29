"""Unit and integration tests for SleepAgent, RuleBasedAgent, and baseline evaluation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.agents.rule_based_agent import DECOY_OFFSET, NUM_HOSTS, RESTORE_OFFSET, RuleBasedAgent
from src.agents.sleep_agent import SleepAgent
from src.evaluation.evaluate import evaluate_agent, format_markdown_table, summarize_results

MINICAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "third_party"
    / "CybORG_plus_plus"
    / "mini_CAGE"
    / "minimal.py"
)


def test_sleep_agent_always_returns_zero() -> None:
    agent = SleepAgent()
    agent.reset(seed=1)
    obs = np.ones(78, dtype=np.float32)
    assert agent.get_action(obs) == 0


def test_rule_based_agent_never_restores_user0_and_prioritizes_opserv() -> None:
    agent = RuleBasedAgent(strategy="react_restore")
    obs = np.zeros(78, dtype=np.float32)

    # Flag user0 (index 8) -> must never emit restore_user0 (48)
    host_view = obs[: 4 * NUM_HOSTS].reshape(NUM_HOSTS, 4)
    host_view[8, 3] = 1.0
    assert agent.get_action(obs) == 0

    # Flag both ent0 (1) and opserv (7) -> must prioritize opserv first
    agent.reset()
    obs = np.zeros(78, dtype=np.float32)
    host_view = obs[: 4 * NUM_HOSTS].reshape(NUM_HOSTS, 4)
    host_view[1, 3] = 1.0
    host_view[7, 3] = 1.0
    assert agent.get_action(obs) == RESTORE_OFFSET + 7
    assert agent.get_action(np.zeros(78, dtype=np.float32)) == RESTORE_OFFSET + 1
    assert agent.get_action(np.zeros(78, dtype=np.float32)) == 0


def test_rule_based_react_decoy_respects_available_decoys() -> None:
    agent = RuleBasedAgent(strategy="react_decoy")
    obs = np.zeros(78, dtype=np.float32)
    # Give decoy budget only to opserv (7) and ent2 (3)
    obs[5 * NUM_HOSTS + 3] = 1.0
    obs[5 * NUM_HOSTS + 7] = 1.0

    first_action = agent.get_action(obs)
    second_action = agent.get_action(obs)
    assert {first_action, second_action} == {DECOY_OFFSET + 3, DECOY_OFFSET + 7}

    # Once remaining decoys are zero, falls back to sleep
    obs[5 * NUM_HOSTS : 6 * NUM_HOSTS] = 0.0
    assert agent.get_action(obs) == 0


def test_rule_based_rejects_invalid_strategy() -> None:
    with pytest.raises(ValueError, match="Unknown RuleBasedAgent strategy"):
        RuleBasedAgent(strategy="invalid")


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_baseline_evaluation_end_to_end() -> None:
    sleep_df = evaluate_agent(
        agent_name="sleep",
        agent_factory=SleepAgent,
        red_agent="bline",
        restore_cost=1.0,
        episode_length=100,
        remove_bugs=True,
        n_episodes=5,
        eval_seed=9999,
    )
    react_df = evaluate_agent(
        agent_name="rule_react_restore",
        agent_factory=lambda: RuleBasedAgent(strategy="react_restore"),
        red_agent="bline",
        restore_cost=1.0,
        episode_length=100,
        remove_bugs=True,
        n_episodes=5,
        eval_seed=9999,
    )

    combined = pd.concat([sleep_df, react_df], ignore_index=True)
    action_cols = [
        "action_sleep_frac",
        "action_analyse_frac",
        "action_decoy_frac",
        "action_remove_frac",
        "action_restore_frac",
    ]
    assert np.allclose(combined[action_cols].sum(axis=1), 1.0)
    assert react_df["cumulative_reward"].mean() > sleep_df["cumulative_reward"].mean()

    summary = summarize_results(combined, n_resamples=200, seed=42)
    md = format_markdown_table(summary)
    assert "| bline | sleep |" in md
    assert "| bline | rule_react_restore |" in md
