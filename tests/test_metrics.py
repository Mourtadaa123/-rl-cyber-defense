"""Unit tests for statistical metrics and action distribution helpers."""

from __future__ import annotations

import pytest

from src.evaluation.metrics import compute_action_distribution, compute_iqm, compute_summary_stats


def test_compute_summary_stats_bounds_and_determinism() -> None:
    values = [10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 22.0, 24.0]
    res_a = compute_summary_stats(values, confidence_level=0.95, n_resamples=500, seed=7)
    res_b = compute_summary_stats(values, confidence_level=0.95, n_resamples=500, seed=7)

    assert res_a == res_b
    assert res_a["n"] == 8
    assert res_a["mean"] == pytest.approx(17.0)
    assert res_a["median"] == pytest.approx(17.0)
    assert res_a["iqm"] == pytest.approx(17.0)
    assert res_a["ci_low"] <= res_a["mean"] <= res_a["ci_high"]


def test_compute_iqm_trims_outliers() -> None:
    assert compute_iqm([1.0, 2.0, 3.0, 1000.0]) == pytest.approx(2.5)


def test_compute_action_distribution() -> None:
    dist = compute_action_distribution(["Sleep", "analyse", "restore", "restore"])
    assert dist["sleep"] == pytest.approx(0.25)
    assert dist["analyse"] == pytest.approx(0.25)
    assert dist["decoy"] == pytest.approx(0.0)
    assert dist["remove"] == pytest.approx(0.0)
    assert dist["restore"] == pytest.approx(0.50)
    assert sum(dist.values()) == pytest.approx(1.0)


def test_compute_action_distribution_rejects_unknown() -> None:
    with pytest.raises(ValueError, match="Unknown Blue action"):
        compute_action_distribution(["sleep", "invalid_action"])
