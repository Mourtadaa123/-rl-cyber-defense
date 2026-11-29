"""Benchmark PPO training throughput on MiniCAGE for a fixed step budget."""

from __future__ import annotations

import argparse
import csv
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

from src.utils.config import load_config
from src.utils.seeding import set_global_seed


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the PPO speed benchmark."""
    parser = argparse.ArgumentParser(description="Benchmark PPO speed on MiniCAGE.")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/base.yaml",
        help="Path to base YAML configuration file.",
    )
    parser.add_argument(
        "--override",
        type=str,
        default=None,
        help="Optional YAML override file.",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=None,
        help="Requested timesteps to benchmark (defaults to ppo.benchmark_timesteps).",
    )
    parser.add_argument(
        "--n-envs",
        type=int,
        default=None,
        help="Optional override for number of vectorized environments (defaults to ppo.n_envs).",
    )
    parser.add_argument(
        "--n-steps",
        type=int,
        default=None,
        help="Optional override for PPO rollout steps per env (defaults to ppo.n_steps).",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Optional PyTorch device override ('cpu', 'cuda', or 'auto').",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for the benchmark run.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/raw/speed_benchmark.csv",
        help="Output CSV path for benchmark measurements.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration and CLI arguments without running MiniCAGE.",
    )
    return parser.parse_args()


def run_benchmark(args: argparse.Namespace) -> None:
    """Execute or dry-run the PPO throughput benchmark."""
    cfg = load_config(args.config, args.override)
    requested_steps = int(args.steps or cfg["ppo"]["benchmark_timesteps"])
    n_envs = int(args.n_envs or cfg["ppo"]["n_envs"])
    n_steps = int(args.n_steps or cfg["ppo"]["n_steps"])
    device = str(args.device or cfg["ppo"]["device"])
    set_global_seed(args.seed)

    if args.dry_run:
        print(
            "[DRY-RUN] Speed benchmark config verified | "
            f"scenario={cfg['env']['scenario']} | red={cfg['env']['red_agent']} | "
            f"restore_cost={cfg['env']['restore_cost']} | steps={requested_steps} | "
            f"n_envs={n_envs} | device={device} | seed={args.seed} | "
            f"platform={platform.system()} {platform.python_version()}"
        )
        return

    from stable_baselines3 import PPO
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common.vec_env import DummyVecEnv

    from src.env.minicage_wrapper import make_minicage_env

    def _make_seeded_env(env_rank: int):
        def _init() -> Monitor:
            env = make_minicage_env(
                red_agent=cfg["env"]["red_agent"],
                restore_cost=float(cfg["env"]["restore_cost"]),
                episode_length=int(cfg["env"]["episode_length"]),
                remove_bugs=bool(cfg["env"]["remove_bugs"]),
                seed=args.seed + env_rank,
            )
            env.reset(seed=args.seed + env_rank)
            return Monitor(env)

        return _init

    vec_env = DummyVecEnv([_make_seeded_env(i) for i in range(n_envs)])
    model = PPO(
        policy=cfg["ppo"]["policy"],
        env=vec_env,
        learning_rate=float(cfg["ppo"]["learning_rate"]),
        n_steps=n_steps,
        batch_size=int(cfg["ppo"]["batch_size"]),
        n_epochs=int(cfg["ppo"]["n_epochs"]),
        gamma=float(cfg["ppo"]["gamma"]),
        gae_lambda=float(cfg["ppo"]["gae_lambda"]),
        clip_range=float(cfg["ppo"]["clip_range"]),
        ent_coef=float(cfg["ppo"]["ent_coef"]),
        seed=args.seed,
        device=device,
        verbose=0,
    )
    resolved_device = str(model.device)

    t0 = time.perf_counter()
    model.learn(total_timesteps=requested_steps)
    elapsed_sec = time.perf_counter() - t0
    actual_steps = int(model.num_timesteps)
    vec_env.close()

    steps_per_sec = actual_steps / max(elapsed_sec, 1e-9)
    cpu_count = os.cpu_count() or 1
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not out_path.exists()
    with out_path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if write_header:
            writer.writerow(
                [
                    "timestamp_utc",
                    "platform",
                    "python",
                    "cpu_count",
                    "device",
                    "seed",
                    "requested_steps",
                    "actual_steps",
                    "n_envs",
                    "elapsed_sec",
                    "steps_per_sec",
                ]
            )
        writer.writerow(
            [
                datetime.now(timezone.utc).isoformat(),
                platform.platform(),
                platform.python_version(),
                cpu_count,
                resolved_device,
                args.seed,
                requested_steps,
                actual_steps,
                n_envs,
                f"{elapsed_sec:.4f}",
                f"{steps_per_sec:.2f}",
            ]
        )

    print(
        f"Benchmark completed: requested={requested_steps}, actual={actual_steps} steps "
        f"in {elapsed_sec:.2f}s ({steps_per_sec:.1f} steps/s) | "
        f"n_envs={n_envs} | device={resolved_device} | cpus={cpu_count} -> {out_path}"
    )
    for target in (100_000, 200_000, 500_000):
        est_one = target / max(steps_per_sec, 1e-9)
        est_five = 5 * est_one
        print(
            f"  Projection ({target:,} steps): ~{est_one / 60:.2f} min/seed | "
            f"~{est_five / 60:.2f} min for 5 seeds"
        )


if __name__ == "__main__":
    run_benchmark(parse_args())
