"""Multi-seed evaluation runner exporting raw episode CSVs and summary tables."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd

from src.agents.ppo_defender import PPODefenderAgent
from src.agents.random_agent import RandomAgent
from src.agents.rule_based_agent import RuleBasedAgent
from src.agents.sleep_agent import SleepAgent
from src.env.minicage_wrapper import make_minicage_env
from src.env.scenario_loader import resolve_episode_length
from src.evaluation.metrics import (
    BLUE_ACTION_CATEGORIES,
    compute_action_distribution,
    compute_summary_stats,
)
from src.utils.config import load_config, load_yaml
from src.utils.seeding import set_global_seed


def build_baseline_factories(
    action_space: Any,
    seed: int,
) -> dict[str, Callable[[], Any]]:
    """Return constructors for all canonical Step 4 baseline Blue policies."""
    return {
        "sleep": SleepAgent,
        "random": lambda: RandomAgent(action_space=action_space, seed=seed),
        "rule_react_restore": lambda: RuleBasedAgent(strategy="react_restore"),
        "rule_react_decoy": lambda: RuleBasedAgent(strategy="react_decoy"),
    }


def run_episode(env: Any, agent: Any, seed: int) -> dict[str, Any]:
    """Run one complete evaluation episode and return scalar metrics + action shares."""
    obs, _ = env.reset(seed=seed)
    if hasattr(agent, "reset"):
        agent.reset()

    ep_return = 0.0
    comp_sum = 0.0
    comp_peak = 0
    avail_sum = 0.0
    healthy_sum = 0.0
    steps = 0
    action_categories: list[str] = []
    last_info: dict[str, Any] = {}

    terminated = False
    truncated = False
    while not (terminated or truncated):
        action = agent.get_action(obs)
        obs, reward, terminated, truncated, last_info = env.step(action)

        ep_return += float(reward)
        comp = int(last_info["compromised_hosts"])
        comp_sum += comp
        comp_peak = max(comp_peak, comp)
        avail_sum += float(last_info["service_availability"])
        healthy_sum += float(last_info["healthy_host_fraction"])
        action_categories.append(str(last_info["action_category"]))
        steps += 1

    first_comp = last_info.get("first_compromise_step")
    first_comp_val = float(first_comp) if first_comp is not None else float(steps + 1)
    action_dist = compute_action_distribution(action_categories)

    record: dict[str, Any] = {
        "episode_steps": steps,
        "cumulative_reward": ep_return,
        "mean_compromised_hosts": comp_sum / max(steps, 1),
        "peak_compromised_hosts": float(comp_peak),
        "service_availability": avail_sum / max(steps, 1),
        "healthy_host_fraction": healthy_sum / max(steps, 1),
        "restore_count": float(last_info.get("restore_count", 0)),
        "first_compromise_step": first_comp_val,
    }
    for cat in BLUE_ACTION_CATEGORIES:
        record[f"action_{cat}_frac"] = action_dist[cat]
    return record


def evaluate_agent(
    agent_name: str,
    agent_factory: Callable[[], Any],
    red_agent: str,
    restore_cost: float,
    episode_length: int,
    remove_bugs: bool,
    n_episodes: int,
    eval_seed: int,
    attacker_checkpoint: str | Path | None = None,
    red_label: str | None = None,
) -> pd.DataFrame:
    """Evaluate a Blue policy over n_episodes and return a tidy DataFrame."""
    env = make_minicage_env(
        red_agent=red_agent,
        restore_cost=restore_cost,
        episode_length=episode_length,
        remove_bugs=remove_bugs,
        seed=eval_seed,
        attacker_checkpoint=attacker_checkpoint,
    )
    agent = agent_factory()
    rows: list[dict[str, Any]] = []

    try:
        for ep_idx in range(n_episodes):
            ep_seed = eval_seed + ep_idx
            metrics = run_episode(env, agent, seed=ep_seed)
            metrics.update(
                {
                    "episode": ep_idx + 1,
                    "seed": ep_seed,
                    "agent": agent_name,
                    "red_agent": red_label or red_agent,
                    "restore_cost": restore_cost,
                }
            )
            rows.append(metrics)
    finally:
        env.close()

    return pd.DataFrame(rows)


def summarize_results(
    df: pd.DataFrame,
    confidence_level: float = 0.95,
    n_resamples: int = 2000,
    seed: int = 42,
) -> pd.DataFrame:
    """Aggregate raw episode logs into mean, std, IQM, and 95% bootstrap CI per pairing."""
    summary_rows: list[dict[str, Any]] = []
    metric_cols = [
        "cumulative_reward",
        "mean_compromised_hosts",
        "service_availability",
        "restore_count",
        "first_compromise_step",
        "action_sleep_frac",
        "action_analyse_frac",
        "action_decoy_frac",
        "action_remove_frac",
        "action_restore_frac",
    ]

    for (red_agent, restore_cost, agent_name), group in df.groupby(
        ["red_agent", "restore_cost", "agent"], sort=False
    ):
        row: dict[str, Any] = {
            "red_agent": red_agent,
            "restore_cost": restore_cost,
            "agent": agent_name,
            "n_episodes": len(group),
        }
        for col in metric_cols:
            stats = compute_summary_stats(
                group[col].tolist(),
                confidence_level=confidence_level,
                n_resamples=n_resamples,
                seed=seed,
            )
            row[f"{col}_mean"] = stats["mean"]
            row[f"{col}_std"] = stats["std"]
            row[f"{col}_iqm"] = stats["iqm"]
            row[f"{col}_ci_low"] = stats["ci_low"]
            row[f"{col}_ci_high"] = stats["ci_high"]
        summary_rows.append(row)

    return pd.DataFrame(summary_rows)


def format_markdown_table(summary_df: pd.DataFrame) -> str:
    """Render a clean Markdown summary table from aggregated evaluation results."""
    header = (
        "| Opponent | Agent | Reward (Mean ± SD) | IQM | 95% CI "
        "| Compromised | Availability | Restores | 1st Comp. |"
    )
    lines = [
        header,
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, row in summary_df.iterrows():
        lines.append(
            f"| {row['red_agent']} | {row['agent']} | "
            f"{row['cumulative_reward_mean']:.2f} ± {row['cumulative_reward_std']:.2f} | "
            f"{row['cumulative_reward_iqm']:.2f} | "
            f"[{row['cumulative_reward_ci_low']:.2f}, {row['cumulative_reward_ci_high']:.2f}] | "
            f"{row['mean_compromised_hosts_mean']:.2f} | "
            f"{row['service_availability_mean']:.3f} | "
            f"{row['restore_count_mean']:.1f} | "
            f"{row['first_compromise_step_mean']:.1f} |"
        )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for baseline and trained-agent evaluation."""
    parser = argparse.ArgumentParser(description="Evaluate Blue cyber defense agents on MiniCAGE.")
    parser.add_argument("--config", type=str, default="configs/base.yaml")
    parser.add_argument("--override", type=str, default=None)
    parser.add_argument("--seeds-config", type=str, default="configs/seeds.yaml")
    parser.add_argument("--seed", type=int, default=None, help="Evaluate one PPO seed.")
    parser.add_argument("--checkpoints", nargs="*", default=None, help="Explicit PPO .zip paths.")
    parser.add_argument("--opponents", nargs="+", default=["bline", "meander"])
    parser.add_argument("--episodes", type=int, default=None)
    parser.add_argument("--baselines-only", action="store_true")
    parser.add_argument("--include-baselines", action="store_true")
    parser.add_argument("--raw-out", type=str, default="results/raw/baselines_eval.csv")
    parser.add_argument("--table-out", type=str, default="results/tables/baselines_summary.csv")
    parser.add_argument("--md-out", type=str, default="results/tables/baselines_summary.md")
    return parser.parse_args()


def resolve_ppo_checkpoints(
    cfg: dict[str, Any],
    seeds_cfg: dict[str, Any],
    explicit_checkpoints: list[str] | None,
    single_seed: int | None,
) -> list[tuple[int | str, Path]]:
    """Resolve PPO checkpoint paths from CLI args or canonical seed list."""
    if explicit_checkpoints:
        return [(Path(p).stem, Path(p)) for p in explicit_checkpoints]

    ckpt_dir = Path(cfg["experiment"]["checkpoint_dir"])
    exp_name = str(cfg["experiment"]["name"])
    seeds = (
        [int(single_seed)]
        if single_seed is not None
        else [int(s) for s in seeds_cfg["seeds"]["train_seeds"]]
    )
    resolved: list[tuple[int | str, Path]] = []
    for seed in seeds:
        path = ckpt_dir / f"{exp_name}_seed{seed}.zip"
        if not path.exists():
            raise FileNotFoundError(
                f"Expected PPO checkpoint at {path}. Train it first via train_defender."
            )
        resolved.append((seed, path))
    return resolved


def main() -> None:
    """Run baseline and/or PPO evaluation across opponents and export tables."""
    args = parse_args()
    cfg = load_config(args.config, args.override)
    seeds_cfg = load_yaml(args.seeds_config)
    eval_seed = int(seeds_cfg["seeds"]["eval_seed"])
    set_global_seed(eval_seed)

    episode_length = resolve_episode_length(cfg["env"]["scenario"], cfg["env"])
    restore_cost = float(cfg["env"]["restore_cost"])
    remove_bugs = bool(cfg["env"]["remove_bugs"])
    n_episodes = int(args.episodes or cfg["evaluation"]["n_episodes"])
    deterministic = bool(cfg["evaluation"].get("deterministic", True))

    probe_env = make_minicage_env(
        red_agent=args.opponents[0],
        restore_cost=restore_cost,
        episode_length=episode_length,
        remove_bugs=remove_bugs,
        seed=eval_seed,
    )
    baseline_factories = build_baseline_factories(probe_env.action_space, seed=eval_seed)
    probe_env.close()

    frames: list[pd.DataFrame] = []
    for red_agent in args.opponents:
        if args.baselines_only or args.include_baselines:
            for agent_name, factory in baseline_factories.items():
                frames.append(
                    evaluate_agent(
                        agent_name=agent_name,
                        agent_factory=factory,
                        red_agent=red_agent,
                        restore_cost=restore_cost,
                        episode_length=episode_length,
                        remove_bugs=remove_bugs,
                        n_episodes=n_episodes,
                        eval_seed=eval_seed,
                    )
                )

        if not args.baselines_only:
            checkpoints = resolve_ppo_checkpoints(
                cfg=cfg,
                seeds_cfg=seeds_cfg,
                explicit_checkpoints=args.checkpoints,
                single_seed=args.seed,
            )
            device = str(cfg["ppo"].get("device", "cpu"))
            for model_seed, ckpt_path in checkpoints:
                df_ppo = evaluate_agent(
                    agent_name="ppo",
                    agent_factory=lambda p=ckpt_path: PPODefenderAgent.load(
                        p, device=device, deterministic=deterministic
                    ),
                    red_agent=red_agent,
                    restore_cost=restore_cost,
                    episode_length=episode_length,
                    remove_bugs=remove_bugs,
                    n_episodes=n_episodes,
                    eval_seed=eval_seed,
                )
                df_ppo["model_seed"] = model_seed
                frames.append(df_ppo)

    raw_df = pd.concat(frames, ignore_index=True)
    summary_df = summarize_results(
        raw_df,
        confidence_level=float(cfg["evaluation"]["confidence_level"]),
        n_resamples=int(cfg["evaluation"]["bootstrap_resamples"]),
        seed=eval_seed,
    )

    raw_path = Path(args.raw_out)
    table_path = Path(args.table_out)
    md_path = Path(args.md_out)
    for path in (raw_path, table_path, md_path):
        path.parent.mkdir(parents=True, exist_ok=True)

    raw_df.to_csv(raw_path, index=False)
    summary_df.to_csv(table_path, index=False)
    md_text = format_markdown_table(summary_df)
    md_path.write_text(md_text, encoding="utf-8")

    print(f"Saved raw episodes -> {raw_path}")
    print(f"Saved summary table -> {table_path} & {md_path}\n")
    print(md_text)


if __name__ == "__main__":
    main()
