"""Thread-safe real-time simulation session engine for MiniCAGE web visualization."""

from __future__ import annotations

import re
import threading
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from src.agents.ppo_defender import PPODefenderAgent
from src.agents.random_agent import RandomAgent
from src.agents.rule_based_agent import RuleBasedAgent
from src.agents.sleep_agent import SleepAgent
from src.env.minicage_wrapper import (
    MAX_COMPROMISABLE_HOSTS,
    OPSERVER_HOST_IDX,
    USER0_HOST_IDX,
    MiniCAGEBlueEnv,
    decode_blue_action,
)
from src.evaluation.metrics import BLUE_ACTION_CATEGORIES

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CHECKPOINTS_DIR = REPO_ROOT / "results" / "checkpoints"
DEFAULT_TABLES_DIR = REPO_ROOT / "results" / "tables"
DEFAULT_FIGURES_DIR = REPO_ROOT / "results" / "figures"

VALID_BLUE_AGENTS = frozenset(
    {"ppo", "rule_react_decoy", "rule_react_restore", "random", "sleep", "manual"}
)
VALID_RED_AGENTS = frozenset({"bline", "meander", "random", "ppo_attacker"})

COST_PRESETS = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)

HOST_SUBNETS: dict[str, str] = {
    "def": "enterprise",
    "ent0": "enterprise",
    "ent1": "enterprise",
    "ent2": "enterprise",
    "ophost0": "operational",
    "ophost1": "operational",
    "ophost2": "operational",
    "opserv": "operational",
    "user0": "user",
    "user1": "user",
    "user2": "user",
    "user3": "user",
    "user4": "user",
}

TOPOLOGY_LINKS: tuple[dict[str, str], ...] = (
    {"source": "user1", "target": "ent0", "kind": "uplink"},
    {"source": "user2", "target": "ent0", "kind": "uplink"},
    {"source": "user3", "target": "ent1", "kind": "uplink"},
    {"source": "user4", "target": "ent1", "kind": "uplink"},
    {"source": "ent2", "target": "opserv", "kind": "uplink"},
)

_BASELINE_RE = re.compile(r"^ppo_cage2_baseline_seed(\d+)\.zip$")
_COST_RE = re.compile(r"^ppo_cage2_cost_(\d+p\d+)_seed(\d+)\.zip$")
_ATTACKER_RE = re.compile(r"^ppo_attacker.*_seed(\d+)\.zip$")


@dataclass(frozen=True)
class SimulationConfig:
    """Active simulation configuration parameters."""

    blue_agent: str = "ppo"
    checkpoint_path: str | None = None
    red_agent: str = "bline"
    attacker_checkpoint: str | None = None
    restore_cost: float = 1.0
    episode_length: int = 100
    remove_bugs: bool = True
    seed: int = 42
    deterministic: bool = True


def _parse_cost_token(token: str) -> float:
    return float(token.replace("p", "."))


def discover_checkpoints(
    checkpoints_dir: str | Path = DEFAULT_CHECKPOINTS_DIR,
) -> dict[str, list[dict[str, Any]]]:
    """Scan checkpoints directory and classify available Blue and Red PPO checkpoints."""
    base = Path(checkpoints_dir)
    if not base.exists() or not base.is_dir():
        return {"blue": [], "red": []}

    blue_entries: list[dict[str, Any]] = []
    red_entries: list[dict[str, Any]] = []

    for file_path in sorted(base.glob("*.zip")):
        name = file_path.name
        try:
            rel_path = str(file_path.relative_to(REPO_ROOT)).replace("\\", "/")
        except ValueError:
            rel_path = str(file_path).replace("\\", "/")

        base_match = _BASELINE_RE.match(name)
        if base_match:
            seed_val = int(base_match.group(1))
            blue_entries.append(
                {
                    "id": name,
                    "label": f"PPO Baseline (seed {seed_val})",
                    "path": rel_path,
                    "group": "baseline",
                    "recommended_restore_cost": 1.0,
                    "seed": seed_val,
                }
            )
            continue

        cost_match = _COST_RE.match(name)
        if cost_match:
            cost_val = _parse_cost_token(cost_match.group(1))
            seed_val = int(cost_match.group(2))
            blue_entries.append(
                {
                    "id": name,
                    "label": f"PPO Cost {cost_val:.2f} (seed {seed_val})",
                    "path": rel_path,
                    "group": "cost_sweep",
                    "recommended_restore_cost": cost_val,
                    "seed": seed_val,
                }
            )
            continue

        att_match = _ATTACKER_RE.match(name)
        if att_match or "attacker" in name.lower():
            seed_label = f" (seed {att_match.group(1)})" if att_match else ""
            red_entries.append(
                {
                    "id": name,
                    "label": f"PPO Attacker{seed_label}",
                    "path": rel_path,
                }
            )
            continue

        blue_entries.append(
            {
                "id": name,
                "label": file_path.stem,
                "path": rel_path,
                "group": "custom",
                "recommended_restore_cost": 1.0,
                "seed": None,
            }
        )

    return {"blue": blue_entries, "red": red_entries}


def _decode_red_action(red_action_idx: int, red_action_map: list[str]) -> tuple[str, str]:
    """Decode an integer Red action ID into (category, target)."""
    if 0 <= red_action_idx < len(red_action_map):
        label = red_action_map[red_action_idx]
    else:
        return "unknown", "none"
    if "_" not in label:
        return label, "none"
    category, target = label.split("_", 1)
    return category, target


def _resolve_checkpoint_path(
    raw_path: str | Path | None,
    checkpoints_dir: Path,
    default_entries: list[dict[str, Any]],
    preferred_name: str | None = None,
) -> Path | None:
    """Resolve and validate a checkpoint path safely within allowed bounds."""
    if raw_path is None or str(raw_path).strip() == "":
        if not default_entries:
            return None
        if preferred_name is not None:
            for item in default_entries:
                if item["id"] == preferred_name:
                    candidate = REPO_ROOT / item["path"]
                    return candidate if candidate.exists() else Path(item["path"])
        first_item = default_entries[0]
        candidate = REPO_ROOT / first_item["path"]
        return candidate if candidate.exists() else Path(first_item["path"])

    path_obj = Path(raw_path)
    if not path_obj.is_absolute():
        candidate_repo = (REPO_ROOT / path_obj).resolve()
        candidate_dir = (checkpoints_dir / path_obj).resolve()
        resolved = candidate_repo if candidate_repo.exists() else candidate_dir
    else:
        resolved = path_obj.resolve()

    allowed_root = checkpoints_dir.resolve()
    if allowed_root.exists() and not resolved.is_relative_to(allowed_root):
        raise ValueError("Checkpoint path must remain inside the checkpoints directory.")
    if resolved.suffix.lower() != ".zip" or not resolved.exists():
        raise FileNotFoundError(f"Checkpoint not found: {raw_path}")
    return resolved


def _host_visual_status(
    known_scanned: int,
    user_access: int,
    priv_access: int,
    impacted: int,
) -> str:
    if impacted > 0:
        return "impacted"
    if priv_access > 0:
        return "privileged"
    if user_access > 0:
        return "compromised"
    if known_scanned > 0:
        return "scanned"
    if known_scanned == 0:
        return "known"
    return "clean"


class SimulationSession:
    """Stateful, lock-protected MiniCAGE live simulation controller."""

    def __init__(
        self,
        checkpoints_dir: str | Path = DEFAULT_CHECKPOINTS_DIR,
        initial_config: SimulationConfig | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self.checkpoints_dir = Path(checkpoints_dir)
        self.env: MiniCAGEBlueEnv | None = None
        self.blue_agent: Any = None
        self.config: SimulationConfig = SimulationConfig()
        self._last_obs: np.ndarray | None = None
        self._last_info: dict[str, Any] = {}
        self._cumulative_reward: float = 0.0
        self._step_count: int = 0
        self._terminated: bool = False
        self._action_counts: Counter[str] = Counter()
        self._history: list[dict[str, Any]] = []
        self._events: list[dict[str, Any]] = []

        if initial_config is None:
            discovered = discover_checkpoints(self.checkpoints_dir)
            default_blue = "ppo" if discovered["blue"] else "rule_react_decoy"
            initial_config = SimulationConfig(blue_agent=default_blue)

        self.configure(
            blue_agent=initial_config.blue_agent,
            checkpoint_path=initial_config.checkpoint_path,
            red_agent=initial_config.red_agent,
            attacker_checkpoint=initial_config.attacker_checkpoint,
            restore_cost=initial_config.restore_cost,
            episode_length=initial_config.episode_length,
            remove_bugs=initial_config.remove_bugs,
            seed=initial_config.seed,
            deterministic=initial_config.deterministic,
        )

    def get_options(self) -> dict[str, Any]:
        """Return selectable defenders, attackers, checkpoints, and presets."""
        discovered = discover_checkpoints(self.checkpoints_dir)
        blue_modes = [
            {
                "id": "ppo",
                "label": "PPO Defender (RL)",
                "requires_checkpoint": True,
                "available": len(discovered["blue"]) > 0,
            },
            {
                "id": "rule_react_decoy",
                "label": "Rule-Based (React + Decoy)",
                "requires_checkpoint": False,
                "available": True,
            },
            {
                "id": "rule_react_restore",
                "label": "Rule-Based (React Restore)",
                "requires_checkpoint": False,
                "available": True,
            },
            {
                "id": "random",
                "label": "Random Agent",
                "requires_checkpoint": False,
                "available": True,
            },
            {
                "id": "sleep",
                "label": "Sleep (No-Op)",
                "requires_checkpoint": False,
                "available": True,
            },
            {
                "id": "manual",
                "label": "Manual Control (Human)",
                "requires_checkpoint": False,
                "available": True,
            },
        ]
        red_modes = [
            {"id": "bline", "label": "B-Line (Scripted)", "available": True},
            {"id": "meander", "label": "Meander (Scripted)", "available": True},
            {"id": "random", "label": "Random Red", "available": True},
            {
                "id": "ppo_attacker",
                "label": "PPO Attacker (Best Response)",
                "available": len(discovered["red"]) > 0,
            },
        ]
        with self._lock:
            return {
                "blue_agents": blue_modes,
                "red_agents": red_modes,
                "blue_checkpoints": discovered["blue"],
                "red_checkpoints": discovered["red"],
                "restore_cost_presets": list(COST_PRESETS),
                "episode_length_presets": [20, 50, 100],
                "active_config": asdict(self.config),
            }

    def configure(
        self,
        *,
        blue_agent: str = "ppo",
        checkpoint_path: str | None = None,
        red_agent: str = "bline",
        attacker_checkpoint: str | None = None,
        restore_cost: float = 1.0,
        episode_length: int = 100,
        remove_bugs: bool = True,
        seed: int = 42,
        deterministic: bool = True,
    ) -> dict[str, Any]:
        """Rebuild the environment and agents cleanly and reset the episode."""
        blue_norm = str(blue_agent).lower().strip()
        red_norm = str(red_agent).lower().strip()
        cost_val = float(restore_cost)
        horizon_val = int(episode_length)
        seed_val = int(seed)
        det_val = bool(deterministic)
        bugs_val = bool(remove_bugs)

        if blue_norm not in VALID_BLUE_AGENTS:
            valid_blue = sorted(VALID_BLUE_AGENTS)
            raise ValueError(
                f"Unsupported blue_agent '{blue_agent}'. Expected one of {valid_blue}."
            )
        if red_norm not in VALID_RED_AGENTS:
            valid_red = sorted(VALID_RED_AGENTS)
            raise ValueError(
                f"Unsupported red_agent '{red_agent}'. Expected one of {valid_red}."
            )
        if cost_val < 0.0:
            raise ValueError("restore_cost must be non-negative.")
        if not 1 <= horizon_val <= 1000:
            raise ValueError("episode_length must be between 1 and 1000.")

        discovered = discover_checkpoints(self.checkpoints_dir)

        resolved_blue_ckpt: Path | None = None
        if blue_norm == "ppo":
            resolved_blue_ckpt = _resolve_checkpoint_path(
                checkpoint_path,
                self.checkpoints_dir,
                discovered["blue"],
                preferred_name="ppo_cage2_baseline_seed42.zip",
            )
            if resolved_blue_ckpt is None:
                raise FileNotFoundError(
                    "No PPO defender checkpoint found under results/checkpoints/."
                )

        resolved_red_ckpt: Path | None = None
        if red_norm == "ppo_attacker":
            resolved_red_ckpt = _resolve_checkpoint_path(
                attacker_checkpoint,
                self.checkpoints_dir,
                discovered["red"],
            )
            if resolved_red_ckpt is None:
                raise FileNotFoundError(
                    "No PPO attacker checkpoint found under results/checkpoints/."
                )

        with self._lock:
            env = MiniCAGEBlueEnv(
                red_agent=red_norm,
                restore_cost=cost_val,
                episode_length=horizon_val,
                remove_bugs=bugs_val,
                seed=seed_val,
                attacker_checkpoint=resolved_red_ckpt,
            )

            agent: Any
            if blue_norm == "ppo":
                assert resolved_blue_ckpt is not None
                agent = PPODefenderAgent.load(
                    resolved_blue_ckpt,
                    device="cpu",
                    deterministic=det_val,
                )
            elif blue_norm == "rule_react_decoy":
                agent = RuleBasedAgent(strategy="react_decoy")
            elif blue_norm == "rule_react_restore":
                agent = RuleBasedAgent(strategy="react_restore")
            elif blue_norm == "random":
                agent = RandomAgent(action_space=env.action_space, seed=seed_val)
            elif blue_norm == "sleep":
                agent = SleepAgent()
            else:
                agent = None

            self.env = env
            self.blue_agent = agent
            self.config = SimulationConfig(
                blue_agent=blue_norm,
                checkpoint_path=(
                    self._display_path(resolved_blue_ckpt) if resolved_blue_ckpt else None
                ),
                red_agent=red_norm,
                attacker_checkpoint=(
                    self._display_path(resolved_red_ckpt) if resolved_red_ckpt else None
                ),
                restore_cost=cost_val,
                episode_length=horizon_val,
                remove_bugs=bugs_val,
                seed=seed_val,
                deterministic=det_val,
            )
            return self.reset(seed=seed_val)

    def _display_path(self, path: Path) -> str:
        try:
            return str(path.relative_to(REPO_ROOT)).replace("\\", "/")
        except ValueError:
            return str(path).replace("\\", "/")

    def reset(self, seed: int | None = None) -> dict[str, Any]:
        """Reset the active episode cleanly while preserving configuration."""
        with self._lock:
            if self.env is None:
                raise RuntimeError("Simulation environment is not initialized.")

            active_seed = int(seed) if seed is not None else self.config.seed
            self.config = SimulationConfig(
                blue_agent=self.config.blue_agent,
                checkpoint_path=self.config.checkpoint_path,
                red_agent=self.config.red_agent,
                attacker_checkpoint=self.config.attacker_checkpoint,
                restore_cost=self.config.restore_cost,
                episode_length=self.config.episode_length,
                remove_bugs=self.config.remove_bugs,
                seed=active_seed,
                deterministic=self.config.deterministic,
            )

            obs, info = self.env.reset(seed=active_seed)
            reset_fn = getattr(self.blue_agent, "reset", None)
            if callable(reset_fn):
                reset_fn(seed=active_seed)

            self._last_obs = np.asarray(obs, dtype=np.float32)
            self._last_info = dict(info)
            self._cumulative_reward = 0.0
            self._step_count = 0
            self._terminated = False
            self._action_counts = Counter()
            self._history = [
                {
                    "step": 0,
                    "step_reward": 0.0,
                    "cumulative_reward": 0.0,
                    "compromised_hosts": int(info.get("compromised_hosts", 0)),
                    "opserver_impacted": bool(info.get("opserver_impacted", False)),
                    "service_availability": float(info.get("service_availability", 1.0)),
                    "restore_count": int(info.get("restore_count", 0)),
                }
            ]
            self._events = []
            return self.build_snapshot()

    def step(self, manual_action: int | None = None) -> dict[str, Any]:
        """Advance the simulation by one step using policy prediction or manual_action."""
        with self._lock:
            if self.env is None or self._last_obs is None:
                raise RuntimeError("Simulation environment must be reset before stepping.")
            if self._terminated:
                return self.build_snapshot()

            if manual_action is not None:
                action_idx = int(manual_action)
                if not 0 <= action_idx < int(self.env.action_space.n):
                    raise ValueError(
                        f"manual_action {action_idx} out of range [0, {self.env.action_space.n})."
                    )
            elif self.config.blue_agent == "manual":
                raise ValueError("Manual mode requires a Blue action index.")
            else:
                action_idx = int(self.blue_agent.get_action(self._last_obs))

            obs, reward, terminated, truncated, info = self.env.step(action_idx)
            self._last_obs = np.asarray(obs, dtype=np.float32)
            self._last_info = dict(info)
            self._step_count = int(info["step"])
            step_reward = float(reward)
            self._cumulative_reward += step_reward
            self._terminated = bool(terminated or truncated)

            action_cat = str(info["action_category"])
            self._action_counts[action_cat] += 1

            blue_idx = int(info["blue_action"])
            blue_label = self.env.blue_action_map[blue_idx]
            red_idx = int(info["red_action"])
            red_map = list(self.env.sim.action_mapping["Red"])
            red_label = red_map[red_idx] if 0 <= red_idx < len(red_map) else f"red_{red_idx}"
            red_category, red_target = _decode_red_action(red_idx, red_map)

            event = {
                "step": self._step_count,
                "blue_action_id": blue_idx,
                "blue_action": blue_label,
                "blue_category": action_cat,
                "blue_target": str(info["target_host"]),
                "blue_success": bool(info["blue_success"] == 1),
                "red_action_id": red_idx,
                "red_action": red_label,
                "red_category": red_category,
                "red_target": red_target,
                "red_success": bool(info["red_success"] == 1),
                "step_reward": round(step_reward, 4),
                "raw_reward": round(float(info["raw_reward"]), 4),
                "cumulative_reward": round(self._cumulative_reward, 4),
                "restore_executed": bool(info["restore_executed"]),
                "restore_count": int(info["restore_count"]),
                "compromised_hosts": int(info["compromised_hosts"]),
                "opserver_impacted": bool(info["opserver_impacted"]),
                "service_availability": float(info["service_availability"]),
            }
            self._events.append(event)
            self._history.append(
                {
                    "step": self._step_count,
                    "step_reward": round(step_reward, 4),
                    "cumulative_reward": round(self._cumulative_reward, 4),
                    "compromised_hosts": int(info["compromised_hosts"]),
                    "opserver_impacted": bool(info["opserver_impacted"]),
                    "service_availability": float(info["service_availability"]),
                    "restore_count": int(info["restore_count"]),
                }
            )
            return self.build_snapshot()

    def run_steps(self, count: int) -> dict[str, Any]:
        """Advance up to `count` steps synchronously until termination."""
        steps = int(count)
        if steps <= 0 or steps > 1000:
            raise ValueError("count must be between 1 and 1000.")
        with self._lock:
            snapshot = self.build_snapshot()
            for _ in range(steps):
                if self._terminated:
                    break
                snapshot = self.step()
            return snapshot

    def _extract_hosts(self) -> list[dict[str, Any]]:
        assert self.env is not None and self._last_obs is not None
        hosts = self.env.hosts
        num_hosts = len(hosts)
        sim = self.env.sim
        sim_state = np.asarray(sim.state).reshape(num_hosts, 3)
        impacted = np.asarray(sim.impacted).reshape(num_hosts)
        curr_procs = np.asarray(sim.current_processes[0])

        obs_arr = np.asarray(self._last_obs, dtype=np.float32).ravel()
        def_info = obs_arr[: 4 * num_hosts].reshape(num_hosts, 4)
        blue_scans = obs_arr[4 * num_hosts : 5 * num_hosts]
        remaining_decoys = obs_arr[5 * num_hosts : 6 * num_hosts]

        last_event = self._events[-1] if self._events else None
        last_blue_target = last_event["blue_target"] if last_event else None
        last_red_target = last_event["red_target"] if last_event else None

        items: list[dict[str, Any]] = []
        for idx, host in enumerate(hosts):
            known_scanned = int(sim_state[idx, 0])
            user_acc = int(sim_state[idx, 1] > 0)
            priv_acc = int(sim_state[idx, 2] > 0)
            imp = int(impacted[idx] > 0)
            active_decoys = int(np.sum(curr_procs[idx] == -1))

            items.append(
                {
                    "index": idx,
                    "name": host,
                    "subnet": HOST_SUBNETS.get(host, "unknown"),
                    "status": _host_visual_status(known_scanned, user_acc, priv_acc, imp),
                    "known_or_scanned": known_scanned,
                    "user_access": bool(user_acc),
                    "priv_access": bool(priv_acc),
                    "impacted": bool(imp),
                    "is_foothold": idx == USER0_HOST_IDX,
                    "is_opserver": idx == OPSERVER_HOST_IDX,
                    "active_decoys": active_decoys,
                    "remaining_decoys": int(remaining_decoys[idx]),
                    "blue_obs": {
                        "activity": [int(def_info[idx, 0]), int(def_info[idx, 1])],
                        "safety": [int(def_info[idx, 2]), int(def_info[idx, 3])],
                        "scan_memory": int(blue_scans[idx]),
                    },
                    "targeted_by_blue": last_blue_target == host,
                    "targeted_by_red": last_red_target == host,
                }
            )
        return items

    def _build_manual_actions(self) -> list[dict[str, Any]]:
        assert self.env is not None
        actions: list[dict[str, Any]] = []
        for idx, label in enumerate(self.env.blue_action_map):
            category, target = decode_blue_action(idx, self.env.blue_action_map)
            # In MiniCAGE, restore_user0 (index 48) is permanently masked off.
            disabled = idx == 48 or (category == "restore" and target == "user0")
            actions.append(
                {
                    "id": idx,
                    "label": label,
                    "category": category,
                    "target": target,
                    "enabled": not disabled,
                }
            )
        return actions

    def build_snapshot(self) -> dict[str, Any]:
        """Build a JSON-serializable state snapshot of the active simulation."""
        with self._lock:
            if self.env is None or self._last_obs is None:
                raise RuntimeError("Simulation session is not initialized.")

            step_rows = self._history[1:]
            total_steps = len(step_rows)
            if total_steps > 0:
                availability_pct = 100.0 * float(
                    np.mean([row["service_availability"] for row in step_rows])
                )
                mean_compromised = float(
                    np.mean([row["compromised_hosts"] for row in step_rows])
                )
                max_compromised = max(int(row["compromised_hosts"]) for row in step_rows)
            else:
                availability_pct = 100.0
                mean_compromised = 0.0
                max_compromised = 0

            action_dist = {
                cat: (self._action_counts[cat] / total_steps if total_steps > 0 else 0.0)
                for cat in BLUE_ACTION_CATEGORIES
            }
            action_counts = {cat: int(self._action_counts[cat]) for cat in BLUE_ACTION_CATEGORIES}

            latest_event = self._events[-1] if self._events else None
            return {
                "config": asdict(self.config),
                "step": self._step_count,
                "episode_length": self.env.episode_length,
                "terminated": self._terminated,
                "max_compromisable_hosts": MAX_COMPROMISABLE_HOSTS,
                "kpis": {
                    "cumulative_reward": round(self._cumulative_reward, 4),
                    "last_step_reward": (latest_event["step_reward"] if latest_event else 0.0),
                    "compromised_hosts": int(self._last_info.get("compromised_hosts", 0)),
                    "mean_compromised_hosts": round(mean_compromised, 2),
                    "max_compromised_hosts": max_compromised,
                    "opserver_impacted": bool(self._last_info.get("opserver_impacted", False)),
                    "availability_pct": round(availability_pct, 1),
                    "restore_count": int(self._last_info.get("restore_count", 0)),
                    "first_compromise_step": self._last_info.get("first_compromise_step"),
                },
                "action_distribution": action_dist,
                "action_counts": action_counts,
                "hosts": self._extract_hosts(),
                "links": list(TOPOLOGY_LINKS),
                "latest_event": latest_event,
                "history": list(self._history),
                "events": list(reversed(self._events[-100:])),
                "manual_actions": self._build_manual_actions(),
            }
