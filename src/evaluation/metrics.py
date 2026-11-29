"""Statistical aggregation and domain metric helpers for cyber defense evaluation."""

from __future__ import annotations

from collections import Counter
from typing import Iterable

import numpy as np

BLUE_ACTION_CATEGORIES = ("sleep", "analyse", "decoy", "remove", "restore")


def compute_iqm(values: np.ndarray) -> float:
    """Compute the Interquartile Mean (trimmed mean over the central 50% of sorted values)."""
    arr = np.sort(np.asarray(values, dtype=np.float64).ravel())
    if arr.size == 0:
        raise ValueError("Cannot compute IQM of an empty sequence.")
    if arr.size < 4:
        return float(np.mean(arr))
    q25 = int(np.floor(0.25 * arr.size))
    q75 = int(np.ceil(0.75 * arr.size))
    return float(np.mean(arr[q25:q75]))


def compute_summary_stats(
    values: Iterable[float],
    confidence_level: float = 0.95,
    n_resamples: int = 2000,
    seed: int = 42,
) -> dict[str, float]:
    """Compute mean, std, median, IQM, and percentile bootstrap confidence interval."""
    arr = np.asarray(list(values), dtype=np.float64)
    if arr.size == 0:
        raise ValueError("Cannot compute summary stats for an empty sequence.")

    mean_val = float(np.mean(arr))
    std_val = float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0
    median_val = float(np.median(arr))
    iqm_val = compute_iqm(arr)

    if arr.size == 1:
        ci_low, ci_high = mean_val, mean_val
    else:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, arr.size, size=(n_resamples, arr.size))
        boot_means = np.mean(arr[idx], axis=1)
        alpha = (1.0 - confidence_level) / 2.0
        ci_low = float(np.quantile(boot_means, alpha))
        ci_high = float(np.quantile(boot_means, 1.0 - alpha))

    return {
        "n": int(arr.size),
        "mean": mean_val,
        "std": std_val,
        "median": median_val,
        "iqm": iqm_val,
        "ci_low": ci_low,
        "ci_high": ci_high,
    }


def compute_action_distribution(action_categories: Iterable[str]) -> dict[str, float]:
    """Return normalized frequencies for all canonical Blue action categories."""
    items = [cat.lower() for cat in action_categories]
    total = len(items)
    if total == 0:
        return {cat: 0.0 for cat in BLUE_ACTION_CATEGORIES}
    counts = Counter(items)
    unknown = set(counts) - set(BLUE_ACTION_CATEGORIES)
    if unknown:
        raise ValueError(f"Unknown Blue action categories: {sorted(unknown)}")
    return {cat: counts[cat] / total for cat in BLUE_ACTION_CATEGORIES}
