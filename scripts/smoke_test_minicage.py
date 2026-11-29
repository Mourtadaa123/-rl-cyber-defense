"""Step 1 smoke test: run RandomAgent in MiniCAGE and verify observations & rewards."""

from __future__ import annotations

import argparse

import numpy as np

from src.agents.random_agent import RandomAgent
from src.env.minicage_wrapper import make_minicage_env
from src.env.scenario_loader import resolve_episode_length
from src.utils.config import load_config
from src.utils.seeding import set_global_seed


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the MiniCAGE random-agent smoke test."""
    parser = argparse.ArgumentParser(description="Run a MiniCAGE random-agent smoke test.")
    parser.add_argument("--config", type=str, default="configs/base.yaml")
    parser.add_argument("--scenario", type=str, default="tiny", choices=["tiny", "cage2"])
    parser.add_argument("--red", type=str, default="bline", choices=["bline", "meander", "random"])
    parser.add_argument("--episodes", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    """Run short-horizon smoke episodes and validate observations, rewards, and termination."""
    args = parse_args()
    cfg = load_config(args.config)
    set_global_seed(args.seed)

    episode_length = resolve_episode_length(args.scenario, cfg["env"])
    env = make_minicage_env(
        red_agent=args.red,
        restore_cost=float(cfg["env"]["restore_cost"]),
        episode_length=episode_length,
        remove_bugs=bool(cfg["env"]["remove_bugs"]),
        seed=args.seed,
    )
    agent = RandomAgent(action_space=env.action_space, seed=args.seed)

    print(
        f"MiniCAGE smoke test | scenario={args.scenario} (horizon={episode_length}) "
        f"| red={args.red} | episodes={args.episodes}"
    )

    for ep in range(1, args.episodes + 1):
        obs, _ = env.reset(seed=args.seed + ep)
        agent.reset()
        assert obs.shape == env.observation_space.shape
        assert np.all(np.isfinite(obs))

        ep_return = 0.0
        steps = 0
        avail_sum = 0.0
        terminated = False
        truncated = False
        last_info: dict[str, object] = {}

        while not (terminated or truncated):
            action = agent.get_action(obs)
            obs, reward, terminated, truncated, last_info = env.step(action)
            assert obs.shape == env.observation_space.shape
            assert np.all(np.isfinite(obs))
            assert np.isfinite(reward)
            ep_return += reward
            avail_sum += float(last_info["service_availability"])
            steps += 1

        assert steps == episode_length
        print(
            f"  Episode {ep}/{args.episodes} | steps={steps} | return={ep_return:.2f} "
            f"| compromised={last_info['compromised_hosts']} "
            f"| availability={avail_sum / steps:.2f} "
            f"| restores={last_info['restore_count']} "
            f"| first_compromise={last_info['first_compromise_step']}"
        )

    env.close()
    print("Smoke test completed successfully.")


if __name__ == "__main__":
    main()
