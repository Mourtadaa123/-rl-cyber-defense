"""Smoke tests for package structure, imports, and CLI benchmark dry-run."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_modules_import_cleanly() -> None:
    modules = [
        "src",
        "src.utils.config",
        "src.utils.seeding",
        "src.env.minicage_wrapper",
        "src.env.scenario_loader",
        "src.agents.ppo_defender",
        "src.agents.ppo_attacker",
        "src.agents.random_agent",
        "src.agents.sleep_agent",
        "src.agents.rule_based_agent",
        "src.training.train_defender",
        "src.training.train_attacker",
        "src.training.alternating",
        "src.evaluation.evaluate",
        "src.evaluation.cost_sweep",
        "src.evaluation.generalization",
        "src.evaluation.metrics",
        "src.viz.plot_learning_curves",
        "src.viz.plot_action_distribution",
        "src.viz.plot_cost_tradeoff",
        "src.viz.plot_generalization_heatmap",
    ]
    for mod in modules:
        assert importlib.import_module(mod) is not None


def test_required_docs_and_scripts_exist() -> None:
    expected = [
        REPO_ROOT / "docs" / "problem_definition.md",
        REPO_ROOT / "docs" / "limitations.md",
        REPO_ROOT / "docs" / "report.md",
        REPO_ROOT / "scripts" / "run_all.sh",
        REPO_ROOT / "scripts" / "run_all.ps1",
        REPO_ROOT / "scripts" / "run_one_seed.sh",
    ]
    for path in expected:
        assert path.exists(), f"Missing required file: {path}"


def test_benchmark_speed_dry_run_cli() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "benchmark_speed.py"),
            "--config",
            str(REPO_ROOT / "configs" / "base.yaml"),
            "--steps",
            "50000",
            "--seed",
            "42",
            "--dry-run",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "[DRY-RUN] Speed benchmark config verified" in proc.stdout
