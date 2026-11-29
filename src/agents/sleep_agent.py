"""Inactive Sleep Blue baseline agent."""

from __future__ import annotations

import numpy as np


class SleepAgent:
    """Baseline Blue agent that always selects the Sleep (no-op) action."""

    def reset(self, seed: int | None = None) -> None:
        """Reset agent internal state (no-op for SleepAgent)."""
        del seed

    def get_action(self, observation: np.ndarray) -> int:
        """Always return action index 0 (sleep)."""
        del observation
        return 0
