"""Plot multi-seed PPO learning curves with confidence intervals from raw CSV logs."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.evaluation.metrics import compute_summary_stats


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for learning-curve plotting."""
    parser = argparse.ArgumentParser(description="Plot PPO learning curves across seeds.")
    parser.add_argument(
        "--curves-csv",
        type=str,
        default="results/raw/learning_curves_bline.csv",
        help="Path to periodic PPO evaluation CSV produced by train_defender.",
    )
    parser.add_argument(
        "--baselines-csv",
        type=str,
        default="results/raw/baselines_eval.csv",
        help="Optional baseline evaluation CSV for horizontal reference lines.",
    )
    parser.add_argument(
        "--red-agent",
        type=str,
        default="bline",
        help="Red opponent name used to filter baseline reference lines.",
    )
    parser.add_argument(
        "--out-dir",
        type=str,
        default="results/figures",
        help="Directory to write PNG and PDF output figures.",
    )
    parser.add_argument(
        "--stem",
        type=str,
        default="learning_curves_bline",
        help="Output filename stem without extension.",
    )
    return parser.parse_args()


def aggregate_curve_by_step(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Compute per-timestep mean and 95% bootstrap CI across seeds."""
    rows: list[dict[str, float]] = []
    for step, group in df.groupby("timesteps", sort=True):
        stats = compute_summary_stats(group[col].tolist(), confidence_level=0.95, seed=42)
        rows.append(
            {
                "timesteps": float(step),
                "mean": stats["mean"],
                "ci_low": stats["ci_low"],
                "ci_high": stats["ci_high"],
            }
        )
    return pd.DataFrame(rows)


def generate_learning_curves_plot(
    curves_csv: str | Path,
    baselines_csv: str | Path | None = None,
    red_agent: str = "bline",
    out_dir: str | Path = "results/figures",
    stem: str = "learning_curves_bline",
) -> tuple[Path, Path]:
    """Generate and save two-panel PPO learning curve figure (Reward + Availability)."""
    curves_path = Path(curves_csv)
    if not curves_path.exists():
        raise FileNotFoundError(f"Learning curve CSV not found: {curves_path}")

    df = pd.read_csv(curves_path)
    reward_agg = aggregate_curve_by_step(df, "mean_reward")
    avail_agg = aggregate_curve_by_step(df, "service_availability")

    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, (ax_rew, ax_avail) = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=300)

    # Individual seed traces for transparency
    for _, seed_df in df.groupby("seed", sort=True):
        seed_sorted = seed_df.sort_values("timesteps")
        ax_rew.plot(
            seed_sorted["timesteps"],
            seed_sorted["mean_reward"],
            color="#1f77b4",
            alpha=0.22,
            linewidth=1.0,
        )
        ax_avail.plot(
            seed_sorted["timesteps"],
            seed_sorted["service_availability"],
            color="#2ca02c",
            alpha=0.22,
            linewidth=1.0,
        )

    n_seeds = df["seed"].nunique()
    ax_rew.plot(
        reward_agg["timesteps"],
        reward_agg["mean"],
        color="#1f77b4",
        linewidth=2.3,
        label=f"PPO Defender ({n_seeds} seeds mean)",
    )
    ax_rew.fill_between(
        reward_agg["timesteps"],
        reward_agg["ci_low"],
        reward_agg["ci_high"],
        color="#1f77b4",
        alpha=0.20,
        label="95% Bootstrap CI",
    )

    ax_avail.plot(
        avail_agg["timesteps"],
        avail_agg["mean"],
        color="#2ca02c",
        linewidth=2.3,
        label=f"PPO Availability ({n_seeds} seeds)",
    )
    ax_avail.fill_between(
        avail_agg["timesteps"],
        avail_agg["ci_low"],
        avail_agg["ci_high"],
        color="#2ca02c",
        alpha=0.20,
    )

    if baselines_csv is not None and Path(baselines_csv).exists():
        base_df = pd.read_csv(baselines_csv)
        base_sub = base_df[base_df["red_agent"] == red_agent]
        ref_styles = {
            "rule_react_decoy": ("Rule-Based (React-Decoy)", "#d62728", "--"),
            "rule_react_restore": ("Rule-Based (React-Restore)", "#ff7f0e", "-."),
            "sleep": ("Sleep Baseline", "#7f7f7f", ":"),
        }
        for agent_key, (label, color, ls) in ref_styles.items():
            sub = base_sub[base_sub["agent"] == agent_key]
            if not sub.empty:
                ax_rew.axhline(
                    float(sub["cumulative_reward"].mean()),
                    color=color,
                    linestyle=ls,
                    linewidth=1.5,
                    label=label,
                )
                ax_avail.axhline(
                    float(sub["service_availability"].mean()),
                    color=color,
                    linestyle=ls,
                    linewidth=1.3,
                    label=label,
                )

    ax_rew.set_title(f"PPO Learning Curve vs. {red_agent.upper()}")
    ax_rew.set_xlabel("Training Timesteps")
    ax_rew.set_ylabel("Mean Evaluation Episode Reward")
    ax_rew.grid(True, linestyle="--", alpha=0.35)
    ax_rew.legend(loc="lower right", frameon=True, fontsize=8.5)

    ax_avail.set_title(f"Operational Service Availability vs. {red_agent.upper()}")
    ax_avail.set_xlabel("Training Timesteps")
    ax_avail.set_ylabel("OpServer Uptime Fraction")
    ax_avail.set_ylim(-0.02, 1.05)
    ax_avail.grid(True, linestyle="--", alpha=0.35)
    ax_avail.legend(loc="lower right", frameon=True, fontsize=8.5)

    fig.tight_layout()
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    png_path = out_path / f"{stem}.png"
    pdf_path = out_path / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    return png_path, pdf_path


def main() -> None:
    """CLI entrypoint to generate learning curve figures from raw CSVs."""
    args = parse_args()
    png_path, pdf_path = generate_learning_curves_plot(
        curves_csv=args.curves_csv,
        baselines_csv=args.baselines_csv,
        red_agent=args.red_agent,
        out_dir=args.out_dir,
        stem=args.stem,
    )
    print(f"Saved learning curve figures -> {png_path} & {pdf_path}")


if __name__ == "__main__":
    main()
