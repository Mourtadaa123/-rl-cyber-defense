"""Uniform random Blue baseline agent."""

from __future__ import annotations

from typing import Any

import numpy as np


class RandomAgent:
    """Baseline Blue agent sampling uniformly from the discrete action space."""

    def __init__(
        self,
        action_space: Any | None = None,
        num_actions: int = 53,
        seed: int | None = None,
    ) -> None:
        self.num_actions = int(getattr(action_space, "n", num_actions))
        self._rng = np.random.default_rng(seed)

    def reset(self, seed: int | None = None) -> None:
        """Reset RNG state when an explicit seed is supplied."""
        if seed is not None:
            self._rng = np.random.default_rng(seed)

    def get_action(self, observation: np.ndarray) -> int:
        """Sample a uniform random Blue action index."""
        del observation
        return int(self._rng.integers(0, self.num_actions))
