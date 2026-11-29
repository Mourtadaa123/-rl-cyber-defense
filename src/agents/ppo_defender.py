"""PPO Blue defender agent interface wrapping Stable-Baselines3."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from stable_baselines3 import PPO


class PPODefenderAgent:
    """Wrapper around a trained Stable-Baselines3 PPO policy for CAGE 2 Blue defense."""

    def __init__(self, model: PPO, deterministic: bool = True) -> None:
        self.model = model
        self.deterministic = deterministic

    @classmethod
    def load(
        cls,
        checkpoint_path: str | Path,
        device: str = "cpu",
        deterministic: bool = True,
    ) -> PPODefenderAgent:
        """Load a saved SB3 PPO checkpoint from disk."""
        path = Path(checkpoint_path)
        if not path.exists():
            raise FileNotFoundError(f"PPO checkpoint not found: {path}")
        model = PPO.load(str(path), device=device)
        return cls(model=model, deterministic=deterministic)

    def save(self, checkpoint_path: str | Path) -> None:
        """Save the underlying SB3 PPO checkpoint to disk."""
        path = Path(checkpoint_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(str(path))

    def reset(self, seed: int | None = None) -> None:
        """Reset agent state (no-op for feedforward MLP policy)."""
        del seed

    def get_action(self, observation: np.ndarray | dict[str, Any]) -> int:
        """Predict the next Blue discrete action index from an observation."""
        obs = np.asarray(observation, dtype=np.float32)
        action, _ = self.model.predict(obs, deterministic=self.deterministic)
        return int(np.asarray(action).item())
