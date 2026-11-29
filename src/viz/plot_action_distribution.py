"""Plot stacked Blue action distribution and substitution curves across restore_cost."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.evaluation.metrics import compute_summary_stats

ACTION_STACK_ORDER = [
    ("restore", "Restore", "#d62728", "o"),
    ("remove", "Remove", "#ff7f0e", "^"),
    ("decoy", "Decoy", "#1f77b4", "s"),
    ("analyse", "Analyse", "#9467bd", "D"),
    ("sleep", "Sleep", "#7f7f7f", "v"),
]


def summarize_action_shares(
    df: pd.DataFrame,
    confidence_level: float = 0.95,
    seed: int = 42,
) -> pd.DataFrame:
    """Aggregate episode action proportions into mean and 95% CI per (agent, cost)."""
    rows: list[dict[str, float | str]] = []
    for (agent, cost), group in df.groupby(["agent", "restore_cost"], sort=True):
        row: dict[str, float | str] = {
            "agent": str(agent),
            "restore_cost": float(cost),
            "n_episodes": int(len(group)),
        }
        for key, _, _, _ in ACTION_STACK_ORDER:
            col = f"action_{key}_frac"
            stats = compute_summary_stats(
                group[col].tolist(),
                confidence_level=confidence_level,
                seed=seed,
            )
            row[f"{key}_mean"] = stats["mean"]
            row[f"{key}_ci_low"] = stats["ci_low"]
            row[f"{key}_ci_high"] = stats["ci_high"]
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["agent", "restore_cost"]).reset_index(drop=True)


def format_action_table_markdown(summary_df: pd.DataFrame) -> str:
    """Format PPO and Rule-Based action share summary as a Markdown table."""
    lines = [
        "| Agent | `restore_cost` | Restore | Decoy | Remove | Analyse | Sleep |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, row in summary_df.iterrows():
        lines.append(
            f"| {row['agent']} | {row['restore_cost']:.2f} | "
            f"{100.0 * row['restore_mean']:.1f}% | "
            f"{100.0 * row['decoy_mean']:.1f}% | "
            f"{100.0 * row['remove_mean']:.1f}% | "
            f"{100.0 * row['analyse_mean']:.1f}% | "
            f"{100.0 * row['sleep_mean']:.1f}% |"
        )
    return "\n".join(lines) + "\n"


def generate_action_distribution_plot(
    raw_csv: str | Path = "results/raw/cost_sweep_eval.csv",
    out_dir: str | Path = "results/figures",
    stem: str = "action_distribution_vs_cost",
    table_csv: str | Path | None = "results/tables/action_distribution_summary.csv",
    table_md: str | Path | None = "results/tables/action_distribution_summary.md",
) -> tuple[Path, Path]:
    """Generate two-panel centerpiece figure: stacked bars + substitution curves."""
    csv_path = Path(raw_csv)
    if not csv_path.exists():
        raise FileNotFoundError(f"Cost sweep raw CSV not found: {csv_path}")

    df = pd.read_csv(csv_path)
    summary_df = summarize_action_shares(df)

    if table_csv is not None:
        t_csv = Path(table_csv)
        t_csv.parent.mkdir(parents=True, exist_ok=True)
        summary_df.to_csv(t_csv, index=False)
    if table_md is not None:
        t_md = Path(table_md)
        t_md.parent.mkdir(parents=True, exist_ok=True)
        t_md.write_text(format_action_table_markdown(summary_df), encoding="utf-8")

    ppo_df = summary_df[summary_df["agent"] == "ppo"].sort_values("restore_cost")
    if ppo_df.empty:
        raise ValueError("No 'ppo' rows found in cost sweep CSV.")

    costs = ppo_df["restore_cost"].to_numpy()
    cost_labels = [f"{c:.2f}" for c in costs]
    x_pos = np.arange(len(costs))

    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, (ax_bar, ax_line) = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=300)

    # Panel 1: 100% stacked bar chart for PPO action proportions
    bottom = np.zeros(len(costs), dtype=float)
    for key, label, color, _ in ACTION_STACK_ORDER:
        pct = 100.0 * ppo_df[f"{key}_mean"].to_numpy()
        ax_bar.bar(
            x_pos,
            pct,
            bottom=bottom,
            width=0.62,
            color=color,
            edgecolor="white",
            linewidth=0.8,
            label=label,
        )
        for xi, h_val, b_val in zip(x_pos, pct, bottom, strict=True):
            if h_val >= 6.0:
                ax_bar.text(
                    xi,
                    b_val + h_val / 2.0,
                    f"{h_val:.1f}%",
                    ha="center",
                    va="center",
                    color="white",
                    fontweight="bold",
                    fontsize=8.5,
                )
        bottom += pct

    ax_bar.set_xticks(x_pos)
    ax_bar.set_xticklabels(cost_labels)
    ax_bar.set_ylim(0.0, 116.0)
    ax_bar.set_yticks([0, 20, 40, 60, 80, 100])
    ax_bar.set_xlabel("Restore Action Cost ($c_{\\mathrm{restore}}$)")
    ax_bar.set_ylabel("Action Share (%)")
    ax_bar.set_title("PPO Action Mix Shift vs. Restore Cost")
    ax_bar.legend(
        loc="upper center",
        frameon=True,
        fontsize=8.2,
        ncol=5,
        columnspacing=0.9,
        handletextpad=0.4,
    )
    ax_bar.grid(axis="y", linestyle="--", alpha=0.3)

    # Panel 2: Substitution trajectories with 95% CI + Rule-Based rigid reference
    for key, label, color, marker in ACTION_STACK_ORDER[:4]:
        mean_pct = 100.0 * ppo_df[f"{key}_mean"].to_numpy()
        low_pct = 100.0 * ppo_df[f"{key}_ci_low"].to_numpy()
        high_pct = 100.0 * ppo_df[f"{key}_ci_high"].to_numpy()
        ax_line.plot(
            costs,
            mean_pct,
            color=color,
            marker=marker,
            linewidth=2.2,
            markersize=6,
            label=f"PPO {label}",
        )
        ax_line.fill_between(costs, low_pct, high_pct, color=color, alpha=0.16)

    decoy_rule = summary_df[summary_df["agent"] == "rule_react_decoy"]
    if not decoy_rule.empty:
        fixed_restore_pct = 100.0 * float(decoy_rule["restore_mean"].mean())
        ax_line.axhline(
            fixed_restore_pct,
            color="#d62728",
            linestyle="--",
            linewidth=1.5,
            label=f"Rule-Based (React-Decoy) Restore ({fixed_restore_pct:.1f}%)",
        )

    ax_line.set_ylim(-2.0, 75.0)
    ax_line.set_xlabel("Restore Action Cost ($c_{\\mathrm{restore}}$)")
    ax_line.set_ylabel("Mean Action Frequency (%)")
    ax_line.set_title("Action Substitution Trajectories (95% CI)")
    ax_line.legend(loc="best", frameon=True, fontsize=8.2)
    ax_line.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    png_path = out_path / f"{stem}.png"
    pdf_path = out_path / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    return png_path, pdf_path


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for action distribution plotting."""
    parser = argparse.ArgumentParser(
        description="Plot Blue action distribution shift across restore_cost."
    )
    parser.add_argument("--raw-csv", type=str, default="results/raw/cost_sweep_eval.csv")
    parser.add_argument("--out-dir", type=str, default="results/figures")
    parser.add_argument("--stem", type=str, default="action_distribution_vs_cost")
    return parser.parse_args()


def main() -> None:
    """CLI entrypoint to generate action distribution figures and summary table."""
    args = parse_args()
    png_path, pdf_path = generate_action_distribution_plot(
        raw_csv=args.raw_csv,
        out_dir=args.out_dir,
        stem=args.stem,
    )
    print(f"Saved action distribution figures -> {png_path} & {pdf_path}")


if __name__ == "__main__":
    main()
