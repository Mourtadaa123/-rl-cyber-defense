"""Heuristic Rule-Based Blue baseline agent for CAGE 2 / MiniCAGE."""

from __future__ import annotations

import numpy as np

NUM_HOSTS = 13
USER0_HOST_IDX = 8
DECOY_OFFSET = 14
RESTORE_OFFSET = 40

# Criticality-first host priority for restoration (excludes user0 at index 8).
RESTORE_PRIORITY_ORDER = (7, 3, 2, 1, 0, 4, 5, 6, 9, 10, 11, 12)

# Strategic decoy sequence matching CAGE 2 Cardiff / MiniCAGE Restore_decoys order.
STRATEGIC_DECOY_HOSTS = (3, 7, 2, 1, 7, 7, 1, 7, 1, 1)


class RuleBasedAgent:
    """Heuristic defender supporting 'react_restore' and 'react_decoy' policies."""

    def __init__(self, strategy: str = "react_restore") -> None:
        normalized = strategy.lower().strip()
        if normalized not in {"react_restore", "react_decoy"}:
            raise ValueError(
                f"Unknown RuleBasedAgent strategy '{strategy}'. "
                "Expected 'react_restore' or 'react_decoy'."
            )
        self.strategy = normalized
        self._flagged_hosts = np.zeros(NUM_HOSTS, dtype=bool)
        self._decoy_cursor = 0

    def reset(self, seed: int | None = None) -> None:
        """Reset flagged-host memory and decoy deployment cursor."""
        del seed
        self._flagged_hosts = np.zeros(NUM_HOSTS, dtype=bool)
        self._decoy_cursor = 0

    def get_action(self, observation: np.ndarray) -> int:
        """Select a defensive action from the 78-dim Blue observation vector."""
        obs = np.asarray(observation, dtype=np.float32).ravel()
        host_info = obs[: 4 * NUM_HOSTS].reshape(NUM_HOSTS, 4)

        # Column 3 (safety[1] == 1) signals detected compromise or privileged exploit.
        newly_flagged = host_info[:, 3] == 1.0
        self._flagged_hosts |= newly_flagged
        self._flagged_hosts[USER0_HOST_IDX] = False

        for host_idx in RESTORE_PRIORITY_ORDER:
            if self._flagged_hosts[host_idx]:
                self._flagged_hosts[host_idx] = False
                return RESTORE_OFFSET + host_idx

        if self.strategy == "react_decoy":
            available_decoys = obs[5 * NUM_HOSTS : 6 * NUM_HOSTS]
            while self._decoy_cursor < len(STRATEGIC_DECOY_HOSTS):
                target_host = STRATEGIC_DECOY_HOSTS[self._decoy_cursor]
                self._decoy_cursor += 1
                if available_decoys[target_host] > 0:
                    return DECOY_OFFSET + target_host

        return 0
