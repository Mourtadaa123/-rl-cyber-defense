"""Interactive web dashboard package for real-time MiniCAGE simulation."""

from src.web.session import SimulationConfig, SimulationSession, discover_checkpoints

__all__ = [
    "SimulationConfig",
    "SimulationSession",
    "discover_checkpoints",
]
