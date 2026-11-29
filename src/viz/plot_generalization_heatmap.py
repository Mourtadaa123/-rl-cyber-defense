"""Plot RQ2 generalization matrix heatmaps from generalization_summary.csv."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

AGENT_LABELS = {
    "ppo": "PPO Defender (5 seeds)",
    "rule_react_decoy": "Rule-Based (React-Decoy)",
    "rule_react_restore": "Rule-Based (React-Restore)",
}

CONDITION_LABELS = {
    "bline": "B-Line\n(Train)",
    "meander": "Meander\n(Unseen)",
    "bline_legacy": "B-Line Legacy\n(Variant)",
    "ppo_attacker": "PPO Attacker\n(Adaptive)",
}


def generate_generalization_heatmap(
    summary_csv: str | Path = "results/tables/generalization_summary.csv",
    out_dir: str | Path = "results/figures",
    stem: str = "generalization_heatmap",
) -> tuple[Path, Path]:
    """Render two-panel generalization heatmaps (Mean Reward & Service Availability)."""
    csv_path = Path(summary_csv)
    if not csv_path.exists():
        raise FileNotFoundError(f"Generalization summary CSV not found: {csv_path}")

    df = pd.read_csv(csv_path)
    df["agent_label"] = df["agent"].map(lambda a: AGENT_LABELS.get(a, a))
    df["cond_label"] = df["red_agent"].map(lambda c: CONDITION_LABELS.get(c, c))

    row_order = [v for k, v in AGENT_LABELS.items() if k in set(df["agent"])]
    col_order = [v for k, v in CONDITION_LABELS.items() if k in set(df["red_agent"])]

    rew_mat = df.pivot(
        index="agent_label",
        columns="cond_label",
        values="cumulative_reward_mean",
    ).reindex(index=row_order, columns=col_order)
    avail_mat = df.pivot(
        index="agent_label",
        columns="cond_label",
        values="service_availability_mean",
    ).reindex(index=row_order, columns=col_order)

    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11})
    fig, (ax_rew, ax_avail) = plt.subplots(1, 2, figsize=(13.2, 4.2), dpi=300)

    sns.heatmap(
        rew_mat,
        annot=True,
        fmt=".1f",
        cmap="RdYlGn",
        ax=ax_rew,
        cbar_kws={"label": "Mean Episode Reward"},
        linewidths=0.6,
    )
    ax_rew.set_title("Generalization: Cumulative Reward (Higher is Better)")
    ax_rew.set_xlabel("")
    ax_rew.set_ylabel("")

    sns.heatmap(
        avail_mat,
        annot=True,
        fmt=".3f",
        cmap="YlGnBu",
        vmin=0.0,
        vmax=1.0,
        ax=ax_avail,
        cbar_kws={"label": "OpServer Availability"},
        linewidths=0.6,
    )
    ax_avail.set_title("Generalization: Operational Service Availability")
    ax_avail.set_xlabel("")
    ax_avail.set_ylabel("")
    ax_avail.set_yticklabels([])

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
    """Parse CLI arguments for generalization heatmap plotting."""
    parser = argparse.ArgumentParser(description="Plot generalization heatmap from summary CSV.")
    parser.add_argument(
        "--summary-csv",
        type=str,
        default="results/tables/generalization_summary.csv",
    )
    parser.add_argument("--out-dir", type=str, default="results/figures")
    parser.add_argument("--stem", type=str, default="generalization_heatmap")
    return parser.parse_args()


def main() -> None:
    """CLI entrypoint to render generalization heatmaps."""
    args = parse_args()
    png_path, pdf_path = generate_generalization_heatmap(
        summary_csv=args.summary_csv,
        out_dir=args.out_dir,
        stem=args.stem,
    )
    print(f"Saved generalization heatmaps -> {png_path} & {pdf_path}")


if __name__ == "__main__":
    main()
