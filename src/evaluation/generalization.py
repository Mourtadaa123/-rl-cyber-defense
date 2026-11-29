"""Zero-shot and learned-adversary generalization evaluation (RQ2)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from src.agents.ppo_defender import PPODefenderAgent
from src.agents.rule_based_agent import RuleBasedAgent
from src.env.scenario_loader import resolve_episode_length
from src.evaluation.evaluate import (
    evaluate_agent,
    format_markdown_table,
    resolve_ppo_checkpoints,
    summarize_results,
)
from src.utils.config import load_config, load_yaml
from src.utils.seeding import set_global_seed

DEFAULT_CONDITIONS = ("bline", "meander", "bline_legacy", "ppo_attacker")


def run_condition(
    condition: str,
    cfg: dict[str, Any],
    seeds_cfg: dict[str, Any],
    attacker_checkpoint: str | None,
    n_episodes: int,
    eval_seed: int,
    reuse_existing: bool = True,
) -> pd.DataFrame:
    """Evaluate PPO (5 seeds) and Rule-Based baselines under one RQ2 condition."""
    episode_length = resolve_episode_length(str(cfg["env"]["scenario"]), cfg["env"])
    restore_cost = float(cfg["env"]["restore_cost"])
    deterministic = bool(cfg["evaluation"].get("deterministic", True))
    device = str(cfg["ppo"].get("device", "cpu"))
    checkpoints = resolve_ppo_checkpoints(
        cfg=cfg,
        seeds_cfg=seeds_cfg,
        explicit_checkpoints=None,
        single_seed=None,
    )

    if condition == "bline" and reuse_existing:
        ppo_csv = Path("results/raw/ppo_bline_eval.csv")
        base_csv = Path("results/raw/baselines_eval.csv")
        if ppo_csv.exists() and base_csv.exists():
            df_ppo = pd.read_csv(ppo_csv)
            df_base = pd.read_csv(base_csv)
            df_base = df_base[
                (df_base["red_agent"] == "bline")
                & (df_base["agent"].isin(["rule_react_restore", "rule_react_decoy"]))
            ]
            if len(df_ppo) == len(checkpoints) * n_episodes and len(df_base) == 2 * n_episodes:
                print("[Reuse] Loaded existing 100-episode bline results.", flush=True)
                return pd.concat([df_ppo, df_base], ignore_index=True)

    if condition == "bline":
        red_name, remove_bugs, red_ckpt = "bline", True, None
    elif condition == "meander":
        red_name, remove_bugs, red_ckpt = "meander", True, None
    elif condition == "bline_legacy":
        red_name, remove_bugs, red_ckpt = "bline", False, None
    elif condition == "ppo_attacker":
        red_name, remove_bugs, red_ckpt = "ppo_attacker", True, attacker_checkpoint
    else:
        raise ValueError(f"Unknown generalization condition '{condition}'.")

    frames: list[pd.DataFrame] = []
    baselines_raw = Path("results/raw/baselines_eval.csv")
    if condition == "meander" and reuse_existing and baselines_raw.exists():
        df_base = pd.read_csv(baselines_raw)
        df_base = df_base[
            (df_base["red_agent"] == "meander")
            & (df_base["agent"].isin(["rule_react_restore", "rule_react_decoy"]))
        ]
        if len(df_base) == 2 * n_episodes:
            print("[Reuse] Loaded existing 100-episode meander baseline results.", flush=True)
            frames.append(df_base)
    if not frames:
        for strat_name, strat in (
            ("rule_react_restore", "react_restore"),
            ("rule_react_decoy", "react_decoy"),
        ):
            frames.append(
                evaluate_agent(
                    agent_name=strat_name,
                    agent_factory=lambda s=strat: RuleBasedAgent(strategy=s),
                    red_agent=red_name,
                    restore_cost=restore_cost,
                    episode_length=episode_length,
                    remove_bugs=remove_bugs,
                    n_episodes=n_episodes,
                    eval_seed=eval_seed,
                    attacker_checkpoint=red_ckpt,
                    red_label=condition,
                )
            )

    for model_seed, ckpt_path in checkpoints:
        print(f"  Evaluating PPO seed={model_seed} under '{condition}'...", flush=True)
        df_ppo = evaluate_agent(
            agent_name="ppo",
            agent_factory=lambda p=ckpt_path: PPODefenderAgent.load(
                p, device=device, deterministic=deterministic
            ),
            red_agent=red_name,
            restore_cost=restore_cost,
            episode_length=episode_length,
            remove_bugs=remove_bugs,
            n_episodes=n_episodes,
            eval_seed=eval_seed,
            attacker_checkpoint=red_ckpt,
            red_label=condition,
        )
        df_ppo["model_seed"] = model_seed
        frames.append(df_ppo)

    return pd.concat(frames, ignore_index=True)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for RQ2 generalization evaluation."""
    parser = argparse.ArgumentParser(
        description="Evaluate PPO generalization across RQ2 conditions."
    )
    parser.add_argument("--config", type=str, default="configs/base.yaml")
    parser.add_argument("--seeds-config", type=str, default="configs/seeds.yaml")
    parser.add_argument(
        "--attacker-checkpoint",
        type=str,
        default="results/checkpoints/ppo_attacker_vs_bline_def_seed42.zip",
    )
    parser.add_argument("--conditions", nargs="+", default=list(DEFAULT_CONDITIONS))
    parser.add_argument("--episodes", type=int, default=None)
    parser.add_argument("--no-reuse", action="store_true")
    parser.add_argument("--raw-out", type=str, default="results/raw/generalization_eval.csv")
    parser.add_argument(
        "--table-out",
        type=str,
        default="results/tables/generalization_summary.csv",
    )
    parser.add_argument("--md-out", type=str, default="results/tables/generalization_summary.md")
    parser.add_argument("--isolated-child", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args()


def main() -> None:
    """Run generalization evaluation and export tidy CSV + summary tables."""
    args = parse_args()
    cfg = load_config(args.config)
    seeds_cfg = load_yaml(args.seeds_config)
    eval_seed = int(seeds_cfg["seeds"]["eval_seed"])
    set_global_seed(eval_seed)
    n_episodes = int(args.episodes or cfg["evaluation"]["n_episodes"])

    frames: list[pd.DataFrame] = []
    for cond in args.conditions:
        if cond == "bline_legacy" and not args.isolated_child and len(args.conditions) > 1:
            # Isolate remove_bugs=False in a fresh Python process so HOST_EXPLOITS[11] is never
            # polluted by prior remove_bugs=True instantiations in the parent process.
            tmp_csv = Path(args.raw_out).with_name("_tmp_bline_legacy.csv")
            cmd = [
                sys.executable,
                "-m",
                "src.evaluation.generalization",
                "--config",
                args.config,
                "--seeds-config",
                args.seeds_config,
                "--conditions",
                "bline_legacy",
                "--episodes",
                str(n_episodes),
                "--raw-out",
                str(tmp_csv),
                "--isolated-child",
            ]
            subprocess.run(cmd, check=True)
            frames.append(pd.read_csv(tmp_csv))
            tmp_csv.unlink(missing_ok=True)
        else:
            frames.append(
                run_condition(
                    condition=cond,
                    cfg=cfg,
                    seeds_cfg=seeds_cfg,
                    attacker_checkpoint=args.attacker_checkpoint,
                    n_episodes=n_episodes,
                    eval_seed=eval_seed,
                    reuse_existing=not args.no_reuse,
                )
            )

    raw_df = pd.concat(frames, ignore_index=True)
    raw_path = Path(args.raw_out)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(raw_path, index=False)

    if args.isolated_child:
        return

    summary_df = summarize_results(
        raw_df,
        confidence_level=float(cfg["evaluation"]["confidence_level"]),
        n_resamples=int(cfg["evaluation"]["bootstrap_resamples"]),
        seed=eval_seed,
    )

    table_path = Path(args.table_out)
    md_path = Path(args.md_out)
    for path in (table_path, md_path):
        path.parent.mkdir(parents=True, exist_ok=True)

    summary_df.to_csv(table_path, index=False)
    md_text = format_markdown_table(summary_df)
    md_path.write_text(md_text, encoding="utf-8")

    print(f"Saved raw generalization episodes -> {raw_path}")
    print(f"Saved summary -> {table_path} & {md_path}\n")
    print(md_text)


if __name__ == "__main__":
    main()
