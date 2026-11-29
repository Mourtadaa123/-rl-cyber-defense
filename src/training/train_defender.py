"""Train PPO Blue defender against scripted attackers across multiple seeds."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

from src.agents.ppo_defender import PPODefenderAgent
from src.env.minicage_wrapper import make_minicage_env
from src.env.scenario_loader import resolve_episode_length
from src.evaluation.evaluate import evaluate_agent
from src.evaluation.metrics import BLUE_ACTION_CATEGORIES
from src.utils.config import load_config, load_yaml
from src.utils.seeding import set_global_seed

LEARNING_CURVE_COLUMNS = [
    "seed",
    "timesteps",
    "n_eval_episodes",
    "mean_reward",
    "std_reward",
    "mean_compromised_hosts",
    "service_availability",
    "restore_count",
    "first_compromise_step",
    *[f"action_{cat}_frac" for cat in BLUE_ACTION_CATEGORIES],
]


class PeriodicEvalCallback(BaseCallback):
    """Periodically evaluate a training PPO policy and append metrics to CSV."""

    def __init__(
        self,
        seed: int,
        eval_freq: int,
        n_eval_episodes: int,
        eval_seed: int,
        red_agent: str,
        restore_cost: float,
        episode_length: int,
        remove_bugs: bool,
        csv_path: Path,
        verbose: int = 1,
    ) -> None:
        super().__init__(verbose=verbose)
        self.seed = seed
        self.eval_freq = max(1, int(eval_freq))
        self.n_eval_episodes = int(n_eval_episodes)
        self.eval_seed = int(eval_seed)
        self.red_agent = red_agent
        self.restore_cost = float(restore_cost)
        self.episode_length = int(episode_length)
        self.remove_bugs = bool(remove_bugs)
        self.csv_path = csv_path
        self._last_eval_step = -1

    def _run_eval_and_log(self) -> None:
        step = int(self.num_timesteps)
        if step == self._last_eval_step:
            return
        self._last_eval_step = step

        # Preserve global RNG state around MiniCAGE evaluation so training rollouts stay clean.
        np_rng_state = np.random.get_state()
        try:
            df = evaluate_agent(
                agent_name="ppo",
                agent_factory=lambda: PPODefenderAgent(self.model, deterministic=True),
                red_agent=self.red_agent,
                restore_cost=self.restore_cost,
                episode_length=self.episode_length,
                remove_bugs=self.remove_bugs,
                n_episodes=self.n_eval_episodes,
                eval_seed=self.eval_seed,
            )
        finally:
            np.random.set_state(np_rng_state)

        row = [
            self.seed,
            step,
            len(df),
            f"{df['cumulative_reward'].mean():.4f}",
            f"{df['cumulative_reward'].std(ddof=1) if len(df) > 1 else 0.0:.4f}",
            f"{df['mean_compromised_hosts'].mean():.4f}",
            f"{df['service_availability'].mean():.4f}",
            f"{df['restore_count'].mean():.4f}",
            f"{df['first_compromise_step'].mean():.4f}",
            *[f"{df[f'action_{cat}_frac'].mean():.4f}" for cat in BLUE_ACTION_CATEGORIES],
        ]
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.csv_path.exists()
        with self.csv_path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if write_header:
                writer.writerow(LEARNING_CURVE_COLUMNS)
            writer.writerow(row)

        if self.verbose > 0:
            print(
                f"  [Eval seed={self.seed} step={step}] "
                f"reward={df['cumulative_reward'].mean():.2f} "
                f"± {df['cumulative_reward'].std(ddof=1) if len(df) > 1 else 0.0:.2f} | "
                f"avail={df['service_availability'].mean():.3f} | "
                f"restores={df['restore_count'].mean():.1f}",
                flush=True,
            )

    def _on_training_start(self) -> None:
        self._run_eval_and_log()

    def _on_step(self) -> bool:
        if self.num_timesteps - self._last_eval_step >= self.eval_freq:
            self._run_eval_and_log()
        return True

    def _on_training_end(self) -> None:
        if int(self.num_timesteps) - self._last_eval_step >= self.eval_freq // 2:
            self._run_eval_and_log()


def build_vec_env(
    cfg: dict[str, Any],
    seed: int,
    episode_length: int,
) -> DummyVecEnv:
    """Construct a seeded DummyVecEnv of monitored MiniCAGEBlueEnv instances."""
    n_envs = int(cfg["ppo"]["n_envs"])
    env_cfg = cfg["env"]

    def _make_worker(rank: int):
        def _init() -> Monitor:
            env = make_minicage_env(
                red_agent=str(env_cfg["red_agent"]),
                restore_cost=float(env_cfg["restore_cost"]),
                episode_length=episode_length,
                remove_bugs=bool(env_cfg["remove_bugs"]),
                seed=seed + rank,
            )
            env.reset(seed=seed + rank)
            return Monitor(env)

        return _init

    return DummyVecEnv([_make_worker(i) for i in range(n_envs)])


def train_single_seed(
    cfg: dict[str, Any],
    seed: int,
    eval_seed: int,
    eval_freq: int = 10000,
    n_eval_episodes: int = 20,
    checkpoint_dir: Path | None = None,
    learning_curve_csv: Path | None = None,
    skip_existing: bool = False,
    verbose: int = 1,
) -> Path:
    """Train one PPO defender seed and return the saved checkpoint path."""
    exp_name = str(cfg["experiment"]["name"])
    ckpt_root = checkpoint_dir or Path(cfg["experiment"]["checkpoint_dir"])
    ckpt_path = ckpt_root / f"{exp_name}_seed{seed}.zip"

    if skip_existing and ckpt_path.exists():
        print(f"[Skip] Checkpoint already exists: {ckpt_path}")
        return ckpt_path

    raw_dir = Path(cfg["experiment"]["output_dir"])
    curve_csv = learning_curve_csv or (raw_dir / f"learning_curves_{cfg['env']['red_agent']}.csv")
    episode_length = resolve_episode_length(str(cfg["env"]["scenario"]), cfg["env"])

    set_global_seed(seed)
    base_vec_env = build_vec_env(cfg, seed=seed, episode_length=episode_length)
    ppo_cfg = cfg["ppo"]
    vec_env: DummyVecEnv | VecNormalize = (
        VecNormalize(
            base_vec_env,
            training=True,
            norm_obs=False,
            norm_reward=True,
            clip_reward=10.0,
        )
        if bool(ppo_cfg.get("normalize_reward", True))
        else base_vec_env
    )

    model = PPO(
        policy=str(ppo_cfg["policy"]),
        env=vec_env,
        learning_rate=float(ppo_cfg["learning_rate"]),
        n_steps=int(ppo_cfg["n_steps"]),
        batch_size=int(ppo_cfg["batch_size"]),
        n_epochs=int(ppo_cfg["n_epochs"]),
        gamma=float(ppo_cfg["gamma"]),
        gae_lambda=float(ppo_cfg["gae_lambda"]),
        clip_range=float(ppo_cfg["clip_range"]),
        ent_coef=float(ppo_cfg["ent_coef"]),
        seed=seed,
        device=str(ppo_cfg["device"]),
        verbose=0,
    )

    callback = (
        PeriodicEvalCallback(
            seed=seed,
            eval_freq=eval_freq,
            n_eval_episodes=n_eval_episodes,
            eval_seed=eval_seed,
            red_agent=str(cfg["env"]["red_agent"]),
            restore_cost=float(cfg["env"]["restore_cost"]),
            episode_length=episode_length,
            remove_bugs=bool(cfg["env"]["remove_bugs"]),
            csv_path=curve_csv,
            verbose=verbose,
        )
        if eval_freq > 0
        else None
    )

    try:
        print(
            f"Training PPO | exp={exp_name} | seed={seed} | red={cfg['env']['red_agent']} "
            f"| restore_cost={cfg['env']['restore_cost']} | steps={ppo_cfg['total_timesteps']}",
            flush=True,
        )
        model.learn(total_timesteps=int(ppo_cfg["total_timesteps"]), callback=callback)
        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
        model.save(str(ckpt_path))
        print(f"Saved checkpoint -> {ckpt_path}", flush=True)
    finally:
        vec_env.close()

    return ckpt_path


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for PPO defender training."""
    parser = argparse.ArgumentParser(description="Train PPO Blue defender on MiniCAGE.")
    parser.add_argument("--config", type=str, default="configs/base.yaml")
    parser.add_argument("--override", type=str, default=None)
    parser.add_argument("--seeds-config", type=str, default="configs/seeds.yaml")
    parser.add_argument("--seed", type=int, default=None, help="Train a single seed only.")
    parser.add_argument("--total-timesteps", type=int, default=None)
    parser.add_argument("--eval-freq", type=int, default=10000)
    parser.add_argument("--eval-episodes", type=int, default=10)
    parser.add_argument("--curve-csv", type=str, default=None)
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--overwrite-curves", action="store_true")
    return parser.parse_args()


def main() -> None:
    """Entrypoint for single-seed or multi-seed PPO defender training."""
    args = parse_args()
    cfg = load_config(args.config, args.override)
    if args.total_timesteps is not None:
        cfg["ppo"]["total_timesteps"] = int(args.total_timesteps)

    seeds_cfg = load_yaml(args.seeds_config)
    eval_seed = int(seeds_cfg["seeds"]["eval_seed"])
    train_seeds = [int(args.seed)] if args.seed is not None else [
        int(s) for s in seeds_cfg["seeds"]["train_seeds"]
    ]

    curve_csv = (
        Path(args.curve_csv)
        if args.curve_csv is not None
        else Path(cfg["experiment"]["output_dir"])
        / f"learning_curves_{cfg['env']['red_agent']}.csv"
    )
    if args.overwrite_curves and curve_csv.exists():
        curve_csv.unlink()

    for seed in train_seeds:
        train_single_seed(
            cfg=cfg,
            seed=seed,
            eval_seed=eval_seed,
            eval_freq=args.eval_freq,
            n_eval_episodes=args.eval_episodes,
            learning_curve_csv=curve_csv,
            skip_existing=args.skip_existing,
        )


if __name__ == "__main__":
    main()
