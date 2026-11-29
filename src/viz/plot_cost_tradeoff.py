"""Plot security vs. availability trade-off across restore_cost from raw sweep CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.evaluation.metrics import compute_summary_stats

AGENT_STYLES = {
    "ppo": ("PPO Defender (3 seeds)", "#1f77b4", "-", "o"),
    "rule_react_decoy": ("Rule-Based (React-Decoy)", "#d62728", "--", "s"),
    "rule_react_restore": ("Rule-Based (React-Restore)", "#ff7f0e", "-.", "^"),
}

PANEL_SPECS = [
    ("cumulative_reward", "Cumulative Episode Reward", "Mean Episode Reward"),
    ("restore_count", "Valid Restores per Episode", "Restores / Episode"),
    ("mean_compromised_hosts", "Mean Compromised Hosts (Security)", "Compromised Hosts"),
    ("service_availability", "Operational Availability (OpServer)", "Uptime Fraction"),
]


def aggregate_sweep_metric(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Aggregate raw episode logs into mean and 95% CI per (agent, restore_cost)."""
    rows: list[dict[str, float | str]] = []
    for (agent, cost), group in df.groupby(["agent", "restore_cost"], sort=True):
        stats = compute_summary_stats(group[metric].tolist(), confidence_level=0.95, seed=42)
        rows.append(
            {
                "agent": str(agent),
                "restore_cost": float(cost),
                "mean": stats["mean"],
                "ci_low": stats["ci_low"],
                "ci_high": stats["ci_high"],
            }
        )
    return pd.DataFrame(rows)


def generate_cost_tradeoff_plot(
    raw_csv: str | Path = "results/raw/cost_sweep_eval.csv",
    out_dir: str | Path = "results/figures",
    stem: str = "cost_tradeoff",
) -> tuple[Path, Path]:
    """Generate 2x2 security/availability trade-off figure across restore_cost."""
    csv_path = Path(raw_csv)
    if not csv_path.exists():
        raise FileNotFoundError(f"Cost sweep raw CSV not found: {csv_path}")

    df = pd.read_csv(csv_path)
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 8.2), dpi=300, sharex=True)

    for ax, (metric, title, ylabel) in zip(axes.ravel(), PANEL_SPECS, strict=True):
        agg = aggregate_sweep_metric(df, metric)
        for agent_key, (label, color, ls, marker) in AGENT_STYLES.items():
            sub = agg[agg["agent"] == agent_key].sort_values("restore_cost")
            if sub.empty:
                continue
            ax.plot(
                sub["restore_cost"],
                sub["mean"],
                color=color,
                linestyle=ls,
                marker=marker,
                linewidth=2.0,
                markersize=6,
                label=label,
            )
            ax.fill_between(
                sub["restore_cost"],
                sub["ci_low"],
                sub["ci_high"],
                color=color,
                alpha=0.16,
            )

        ax.set_title(title)
        ax.set_ylabel(ylabel)
        if metric == "service_availability":
            ymin = max(-0.02, min(0.5, float(agg["ci_low"].min()) - 0.05))
            ax.set_ylim(ymin, 1.03)
        ax.grid(True, linestyle="--", alpha=0.35)

    for ax in axes[1, :]:
        ax.set_xlabel("Restore Action Cost ($c_{\\mathrm{restore}}$)")
    axes[0, 0].legend(loc="best", frameon=True, fontsize=8.5)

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
    """Parse CLI arguments for restore-cost trade-off plotting."""
    parser = argparse.ArgumentParser(
        description="Plot restore-cost security/availability trade-off."
    )
    parser.add_argument("--raw-csv", type=str, default="results/raw/cost_sweep_eval.csv")
    parser.add_argument("--out-dir", type=str, default="results/figures")
    parser.add_argument("--stem", type=str, default="cost_tradeoff")
    return parser.parse_args()


def main() -> None:
    """CLI entrypoint to generate restore-cost trade-off plots."""
    args = parse_args()
    png_path, pdf_path = generate_cost_tradeoff_plot(
        raw_csv=args.raw_csv,
        out_dir=args.out_dir,
        stem=args.stem,
    )
    print(f"Saved cost trade-off figures -> {png_path} & {pdf_path}")


if __name__ == "__main__":
    main()
