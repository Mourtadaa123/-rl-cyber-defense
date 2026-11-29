"""Train best-response PPO Red attacker against a frozen Blue defender."""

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

from src.agents.ppo_attacker import PPOAttackerAgent
from src.agents.ppo_defender import PPODefenderAgent
from src.agents.rule_based_agent import RuleBasedAgent
from src.env.minicage_wrapper import make_minicage_red_env
from src.env.scenario_loader import resolve_episode_length
from src.utils.config import load_yaml
from src.utils.seeding import set_global_seed

ATTACKER_CURVE_COLUMNS = [
    "seed",
    "timesteps",
    "n_eval_episodes",
    "mean_red_reward",
    "std_red_reward",
    "mean_blue_reward",
    "mean_compromised_hosts",
    "opserver_impact_rate",
    "valid_action_frac",
]


def build_frozen_blue_agent(spec: str, device: str = "cpu") -> Any:
    """Instantiate a frozen Blue opponent from a checkpoint path or heuristic name."""
    if spec == "rule_react_restore":
        return RuleBasedAgent(strategy="react_restore")
    if spec == "rule_react_decoy":
        return RuleBasedAgent(strategy="react_decoy")
    return PPODefenderAgent.load(spec, device=device, deterministic=True)


class AttackerEvalCallback(BaseCallback):
    """Periodically evaluate the training Red attacker against the frozen Blue policy."""

    def __init__(
        self,
        seed: int,
        eval_freq: int,
        n_eval_episodes: int,
        eval_seed: int,
        defender_spec: str,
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
        self.defender_spec = defender_spec
        self.episode_length = int(episode_length)
        self.remove_bugs = bool(remove_bugs)
        self.csv_path = csv_path
        self._last_eval_step = -1

    def _run_eval_and_log(self) -> None:
        step = int(self.num_timesteps)
        if step == self._last_eval_step:
            return
        self._last_eval_step = step

        np_rng_state = np.random.get_state()
        blue_agent = build_frozen_blue_agent(self.defender_spec, device="cpu")
        env = make_minicage_red_env(
            blue_agent=blue_agent,
            episode_length=self.episode_length,
            remove_bugs=self.remove_bugs,
            invalid_action_penalty=0.0,
        )
        red_agent = PPOAttackerAgent(self.model, deterministic=True)

        red_rewards: list[float] = []
        blue_rewards: list[float] = []
        comp_means: list[float] = []
        impact_rates: list[float] = []
        valid_fracs: list[float] = []

        try:
            for ep_idx in range(self.n_eval_episodes):
                obs, _ = env.reset(seed=self.eval_seed + ep_idx)
                red_rew = 0.0
                blue_rew = 0.0
                comp_sum = 0.0
                impact_sum = 0.0
                valid_sum = 0.0
                steps = 0
                terminated = False
                while not terminated:
                    action = int(red_agent.get_action(obs)[0, 0])
                    obs, _, terminated, _, info = env.step(action)
                    red_rew += float(info["raw_red_reward"])
                    blue_rew += float(info["raw_blue_reward"])
                    comp_sum += float(info["compromised_hosts"])
                    impact_sum += 1.0 if info["opserver_impacted"] else 0.0
                    valid_sum += 1.0 if info["valid_red_action"] else 0.0
                    steps += 1
                red_rewards.append(red_rew)
                blue_rewards.append(blue_rew)
                comp_means.append(comp_sum / max(steps, 1))
                impact_rates.append(impact_sum / max(steps, 1))
                valid_fracs.append(valid_sum / max(steps, 1))
        finally:
            env.close()
            np.random.set_state(np_rng_state)

        mean_red = float(np.mean(red_rewards))
        std_red = float(np.std(red_rewards, ddof=1)) if len(red_rewards) > 1 else 0.0
        mean_blue = float(np.mean(blue_rewards))
        mean_comp = float(np.mean(comp_means))
        mean_imp = float(np.mean(impact_rates))
        mean_valid = float(np.mean(valid_fracs))

        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.csv_path.exists()
        with self.csv_path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if write_header:
                writer.writerow(ATTACKER_CURVE_COLUMNS)
            writer.writerow(
                [
                    self.seed,
                    step,
                    self.n_eval_episodes,
                    f"{mean_red:.4f}",
                    f"{std_red:.4f}",
                    f"{mean_blue:.4f}",
                    f"{mean_comp:.4f}",
                    f"{mean_imp:.4f}",
                    f"{mean_valid:.4f}",
                ]
            )

        if self.verbose > 0:
            print(
                f"  [Attacker Eval seed={self.seed} step={step}] "
                f"red_reward={mean_red:.2f} ± {std_red:.2f} | "
                f"blue_reward={mean_blue:.2f} | opserv_impact={mean_imp:.3f} | "
                f"valid_act={mean_valid:.3f}",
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


def train_attacker(
    cfg: dict[str, Any],
    seed: int,
    eval_seed: int,
    checkpoint_dir: Path | None = None,
    curve_csv: Path | None = None,
    verbose: int = 1,
) -> Path:
    """Train one best-response PPO attacker against the configured Blue defender."""
    exp_name = str(cfg["experiment"]["name"])
    ckpt_root = checkpoint_dir or Path(cfg["experiment"]["checkpoint_dir"])
    ckpt_path = ckpt_root / f"{exp_name}_seed{seed}.zip"
    raw_dir = Path(cfg["experiment"]["output_dir"])
    out_csv = curve_csv or (raw_dir / "attacker_learning_curve.csv")

    env_cfg = cfg["env"]
    ppo_cfg = cfg["ppo"]
    eval_cfg = cfg["evaluation"]
    episode_length = resolve_episode_length(str(env_cfg["scenario"]), env_cfg)
    defender_spec = str(env_cfg["defender_checkpoint"])
    remove_bugs = bool(env_cfg["remove_bugs"])
    invalid_penalty = float(env_cfg.get("invalid_action_penalty", 0.05))
    device = str(ppo_cfg.get("device", "cpu"))

    set_global_seed(seed)

    def _make_worker(rank: int):
        def _init() -> Monitor:
            blue_agent = build_frozen_blue_agent(defender_spec, device=device)
            env = make_minicage_red_env(
                blue_agent=blue_agent,
                episode_length=episode_length,
                remove_bugs=remove_bugs,
                invalid_action_penalty=invalid_penalty,
            )
            env.reset(seed=seed + rank)
            return Monitor(env)

        return _init

    base_vec = DummyVecEnv([_make_worker(i) for i in range(int(ppo_cfg["n_envs"]))])
    vec_env: DummyVecEnv | VecNormalize = (
        VecNormalize(
            base_vec,
            training=True,
            norm_obs=False,
            norm_reward=True,
            clip_reward=10.0,
        )
        if bool(ppo_cfg.get("normalize_reward", True))
        else base_vec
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
        device=device,
        verbose=0,
    )

    callback = AttackerEvalCallback(
        seed=seed,
        eval_freq=int(eval_cfg.get("eval_freq", 20000)),
        n_eval_episodes=int(eval_cfg.get("n_episodes", 10)),
        eval_seed=eval_seed,
        defender_spec=defender_spec,
        episode_length=episode_length,
        remove_bugs=remove_bugs,
        csv_path=out_csv,
        verbose=verbose,
    )

    try:
        print(
            f"Training PPO Attacker | exp={exp_name} | seed={seed} "
            f"| defender={defender_spec} | steps={ppo_cfg['total_timesteps']}",
            flush=True,
        )
        model.learn(total_timesteps=int(ppo_cfg["total_timesteps"]), callback=callback)
        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
        model.save(str(ckpt_path))
        print(f"Saved PPO attacker checkpoint -> {ckpt_path}", flush=True)
    finally:
        vec_env.close()

    return ckpt_path


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for PPO attacker training."""
    parser = argparse.ArgumentParser(description="Train best-response PPO attacker on MiniCAGE.")
    parser.add_argument("--config", type=str, default="configs/attacker.yaml")
    parser.add_argument("--seeds-config", type=str, default="configs/seeds.yaml")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--defender-checkpoint", type=str, default=None)
    parser.add_argument("--total-timesteps", type=int, default=None)
    parser.add_argument("--overwrite-curves", action="store_true")
    return parser.parse_args()


def main() -> None:
    """Entrypoint for PPO attacker training."""
    args = parse_args()
    cfg = load_yaml(args.config)
    seeds_cfg = load_yaml(args.seeds_config)
    seed = int(args.seed or seeds_cfg["seeds"]["benchmark_seed"])
    eval_seed = int(seeds_cfg["seeds"]["eval_seed"])

    if args.defender_checkpoint is not None:
        cfg["env"]["defender_checkpoint"] = args.defender_checkpoint
    if args.total_timesteps is not None:
        cfg["ppo"]["total_timesteps"] = int(args.total_timesteps)

    curve_csv = Path(cfg["experiment"]["output_dir"]) / "attacker_learning_curve.csv"
    if args.overwrite_curves and curve_csv.exists():
        curve_csv.unlink()

    train_attacker(cfg=cfg, seed=seed, eval_seed=eval_seed, curve_csv=curve_csv)


if __name__ == "__main__":
    main()
