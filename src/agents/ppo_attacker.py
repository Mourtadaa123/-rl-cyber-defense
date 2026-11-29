"""Learned PPO Red attacker agent interface wrapping Stable-Baselines3."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from stable_baselines3 import PPO


class PPOAttackerAgent:
    """Best-response PPO Red attacker trained against a frozen Blue defender."""

    def __init__(self, model: PPO, deterministic: bool = True) -> None:
        self.model = model
        self.deterministic = deterministic

    @classmethod
    def load(
        cls,
        checkpoint_path: str | Path,
        device: str = "cpu",
        deterministic: bool = True,
    ) -> PPOAttackerAgent:
        """Load a saved SB3 PPO attacker checkpoint from disk."""
        path = Path(checkpoint_path)
        if not path.exists():
            raise FileNotFoundError(f"PPO attacker checkpoint not found: {path}")
        model = PPO.load(str(path), device=device)
        return cls(model=model, deterministic=deterministic)

    def save(self, checkpoint_path: str | Path) -> None:
        """Save the underlying SB3 PPO attacker checkpoint to disk."""
        path = Path(checkpoint_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(str(path))

    def reset(self, seed: int | None = None) -> None:
        """Reset agent state (no-op for feedforward MLP policy)."""
        del seed

    def get_action(self, observation: np.ndarray | dict[str, Any]) -> np.ndarray:
        """Predict Red action index formatted as MiniCAGE (1, 1) int32 array."""
        obs = np.asarray(observation, dtype=np.float32).ravel()
        action, _ = self.model.predict(obs, deterministic=self.deterministic)
        return np.array([[int(np.asarray(action).item())]], dtype=np.int32)
