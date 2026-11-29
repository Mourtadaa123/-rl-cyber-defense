"""Restore-cost sweep training and evaluation for security vs. availability (RQ1)."""

from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path
from typing import Any

import pandas as pd

from src.agents.ppo_defender import PPODefenderAgent
from src.agents.rule_based_agent import RuleBasedAgent
from src.env.scenario_loader import resolve_episode_length
from src.evaluation.evaluate import evaluate_agent, format_markdown_table, summarize_results
from src.training.train_defender import train_single_seed
from src.utils.config import load_config, load_yaml
from src.utils.seeding import set_global_seed


def cost_tag(cost: float) -> str:
    """Format a restore_cost float cleanly for checkpoint filenames."""
    return f"{cost:.2f}".replace(".", "p")


def run_cost_sweep(
    cfg: dict[str, Any],
    sweep_costs: list[float],
    sweep_seeds: list[int],
    eval_seed: int,
    n_episodes: int,
    checkpoint_dir: Path | None = None,
    reuse_baseline_at_one: bool = True,
    verbose: int = 1,
) -> pd.DataFrame:
    """Train/load PPO defenders and evaluate baselines across restore_cost values."""
    episode_length = resolve_episode_length(str(cfg["env"]["scenario"]), cfg["env"])
    remove_bugs = bool(cfg["env"]["remove_bugs"])
    red_agent = str(cfg["env"]["red_agent"])
    deterministic = bool(cfg["evaluation"].get("deterministic", True))
    device = str(cfg["ppo"].get("device", "cpu"))
    ckpt_root = checkpoint_dir or Path(cfg["experiment"]["checkpoint_dir"])
    base_exp_name = str(cfg["experiment"]["name"])

    frames: list[pd.DataFrame] = []
    for cost in sweep_costs:
        cost_val = float(cost)
        is_unit_cost = abs(cost_val - 1.0) < 1e-9

        if is_unit_cost and reuse_baseline_at_one:
            ppo_csv = Path("results/raw/ppo_bline_eval.csv")
            base_csv = Path("results/raw/baselines_eval.csv")
            if ppo_csv.exists() and base_csv.exists():
                df_ppo = pd.read_csv(ppo_csv)
                df_ppo = df_ppo[
                    (df_ppo["red_agent"] == red_agent)
                    & (df_ppo["model_seed"].isin(sweep_seeds))
                ]
                df_base = pd.read_csv(base_csv)
                df_base = df_base[
                    (df_base["red_agent"] == red_agent)
                    & (df_base["agent"].isin(["rule_react_restore", "rule_react_decoy"]))
                ]
                if (
                    len(df_ppo) == len(sweep_seeds) * n_episodes
                    and len(df_base) == 2 * n_episodes
                ):
                    print(
                        f"[Reuse] Loaded existing restore_cost=1.0 results "
                        f"for seeds {sweep_seeds}.",
                        flush=True,
                    )
                    frames.extend([df_ppo, df_base])
                    continue

        cost_cfg = deepcopy(cfg)
        cost_cfg["env"]["restore_cost"] = cost_val
        cost_cfg["experiment"]["name"] = (
            base_exp_name if is_unit_cost else f"ppo_cage2_cost_{cost_tag(cost_val)}"
        )

        print(f"\n=== Restore Cost Sweep: restore_cost={cost_val:.2f} ===", flush=True)
        for seed in sweep_seeds:
            ckpt_path = train_single_seed(
                cfg=cost_cfg,
                seed=seed,
                eval_seed=eval_seed,
                eval_freq=0,
                checkpoint_dir=ckpt_root,
                skip_existing=True,
                verbose=verbose,
            )
            df_ppo = evaluate_agent(
                agent_name="ppo",
                agent_factory=lambda p=ckpt_path: PPODefenderAgent.load(
                    p, device=device, deterministic=deterministic
                ),
                red_agent=red_agent,
                restore_cost=cost_val,
                episode_length=episode_length,
                remove_bugs=remove_bugs,
                n_episodes=n_episodes,
                eval_seed=eval_seed,
            )
            df_ppo["model_seed"] = seed
            frames.append(df_ppo)

        for strat_name, strat in (
            ("rule_react_restore", "react_restore"),
            ("rule_react_decoy", "react_decoy"),
        ):
            frames.append(
                evaluate_agent(
                    agent_name=strat_name,
                    agent_factory=lambda s=strat: RuleBasedAgent(strategy=s),
                    red_agent=red_agent,
                    restore_cost=cost_val,
                    episode_length=episode_length,
                    remove_bugs=remove_bugs,
                    n_episodes=n_episodes,
                    eval_seed=eval_seed,
                )
            )

    return pd.concat(frames, ignore_index=True)


def export_sweep_outputs(
    raw_df: pd.DataFrame,
    cfg: dict[str, Any],
    eval_seed: int,
    raw_out: Path,
    table_out: Path,
    md_out: Path,
) -> pd.DataFrame:
    """Sort, save raw sweep CSV, and export aggregated summary tables."""
    sorted_df = raw_df.sort_values(
        ["restore_cost", "agent", "episode"],
        kind="stable",
    ).reset_index(drop=True)
    summary_df = summarize_results(
        sorted_df,
        confidence_level=float(cfg["evaluation"]["confidence_level"]),
        n_resamples=int(cfg["evaluation"]["bootstrap_resamples"]),
        seed=eval_seed,
    )

    for path in (raw_out, table_out, md_out):
        path.parent.mkdir(parents=True, exist_ok=True)

    sorted_df.to_csv(raw_out, index=False)
    summary_df.to_csv(table_out, index=False)
    md_text = format_markdown_table(summary_df)
    md_out.write_text(md_text, encoding="utf-8")

    print(f"Saved raw cost sweep episodes -> {raw_out}")
    print(f"Saved summary -> {table_out} & {md_out}\n")
    print(md_text)
    return summary_df


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for restore-cost sweep."""
    parser = argparse.ArgumentParser(description="Run restore_cost sweep on MiniCAGE.")
    parser.add_argument("--config", type=str, default="configs/base.yaml")
    parser.add_argument("--sweep-config", type=str, default="configs/cost_sweep.yaml")
    parser.add_argument("--seeds-config", type=str, default="configs/seeds.yaml")
    parser.add_argument("--costs", type=float, nargs="*", default=None)
    parser.add_argument("--seeds", type=int, nargs="*", default=None)
    parser.add_argument("--episodes", type=int, default=None)
    parser.add_argument("--no-reuse", action="store_true")
    parser.add_argument("--merge-csvs", type=str, nargs="*", default=None)
    parser.add_argument("--raw-out", type=str, default="results/raw/cost_sweep_eval.csv")
    parser.add_argument("--table-out", type=str, default="results/tables/cost_sweep_summary.csv")
    parser.add_argument("--md-out", type=str, default="results/tables/cost_sweep_summary.md")
    return parser.parse_args()


def main() -> None:
    """Entrypoint for restore_cost sweep or merging parallel worker CSVs."""
    args = parse_args()
    cfg = load_config(args.config)
    sweep_cfg = load_yaml(args.sweep_config)
    seeds_cfg = load_yaml(args.seeds_config)
    eval_seed = int(seeds_cfg["seeds"]["eval_seed"])
    set_global_seed(eval_seed)

    if args.merge_csvs:
        raw_df = pd.concat([pd.read_csv(p) for p in args.merge_csvs], ignore_index=True)
    else:
        sweep_costs = [float(c) for c in (args.costs or sweep_cfg["sweep"]["values"])]
        sweep_seeds = [
            int(s)
            for s in (
                args.seeds
                or sweep_cfg["sweep"].get("seeds")
                or seeds_cfg["seeds"]["train_seeds"]
            )
        ]
        n_episodes = int(
            args.episodes
            or sweep_cfg.get("evaluation", {}).get("n_episodes")
            or cfg["evaluation"]["n_episodes"]
        )
        raw_df = run_cost_sweep(
            cfg=cfg,
            sweep_costs=sweep_costs,
            sweep_seeds=sweep_seeds,
            eval_seed=eval_seed,
            n_episodes=n_episodes,
            reuse_baseline_at_one=not args.no_reuse,
        )

    export_sweep_outputs(
        raw_df=raw_df,
        cfg=cfg,
        eval_seed=eval_seed,
        raw_out=Path(args.raw_out),
        table_out=Path(args.table_out),
        md_out=Path(args.md_out),
    )


if __name__ == "__main__":
    main()
