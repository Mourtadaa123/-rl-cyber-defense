"""Unit tests for action distribution aggregation and centerpiece figure generation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.viz.plot_action_distribution import (
    ACTION_STACK_ORDER,
    format_action_table_markdown,
    generate_action_distribution_plot,
    summarize_action_shares,
)


def _make_synthetic_sweep_df() -> pd.DataFrame:
    rows = []
    for cost, (res, dec, rem, ana, slp) in [
        (0.0, (0.50, 0.30, 0.15, 0.04, 0.01)),
        (1.0, (0.25, 0.50, 0.15, 0.09, 0.01)),
        (4.0, (0.08, 0.65, 0.15, 0.12, 0.00)),
    ]:
        for ep in range(4):
            rows.append(
                {
                    "agent": "ppo",
                    "restore_cost": cost,
                    "episode": ep + 1,
                    "action_restore_frac": res,
                    "action_decoy_frac": dec,
                    "action_remove_frac": rem,
                    "action_analyse_frac": ana,
                    "action_sleep_frac": slp,
                }
            )
            rows.append(
                {
                    "agent": "rule_react_decoy",
                    "restore_cost": cost,
                    "episode": ep + 1,
                    "action_restore_frac": 0.40,
                    "action_decoy_frac": 0.10,
                    "action_remove_frac": 0.00,
                    "action_analyse_frac": 0.00,
                    "action_sleep_frac": 0.50,
                }
            )
    return pd.DataFrame(rows)


def test_action_shares_sum_to_one_and_plot(tmp_path: Path) -> None:
    df = _make_synthetic_sweep_df()
    summary = summarize_action_shares(df)
    mean_cols = [f"{key}_mean" for key, _, _, _ in ACTION_STACK_ORDER]
    assert np.allclose(summary[mean_cols].sum(axis=1), 1.0)

    md = format_action_table_markdown(summary)
    assert "| ppo | 4.00 |" in md

    raw_csv = tmp_path / "sweep.csv"
    df.to_csv(raw_csv, index=False)
    table_csv = tmp_path / "action_summary.csv"
    table_md = tmp_path / "action_summary.md"
    png_path, pdf_path = generate_action_distribution_plot(
        raw_csv=raw_csv,
        out_dir=tmp_path / "figures",
        stem="action_dist_test",
        table_csv=table_csv,
        table_md=table_md,
    )
    assert table_csv.exists() and table_md.exists()
    assert png_path.exists() and png_path.stat().st_size > 0
    assert pdf_path.exists() and pdf_path.stat().st_size > 0
