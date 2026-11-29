"""Unit and HTTP integration tests for the real-time MiniCAGE web interface."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from src.web.server import _safe_resolve_child, create_server, load_benchmark_results
from src.web.session import SimulationConfig, SimulationSession, discover_checkpoints

REPO_ROOT = Path(__file__).resolve().parent.parent
MINICAGE_PATH = (
    REPO_ROOT / "third_party" / "CybORG_plus_plus" / "mini_CAGE" / "minimal.py"
)


def test_discover_checkpoints_parses_baseline_cost_and_attacker(tmp_path: Path) -> None:
    (tmp_path / "ppo_cage2_baseline_seed42.zip").write_bytes(b"zip")
    (tmp_path / "ppo_cage2_cost_0p25_seed101.zip").write_bytes(b"zip")
    (tmp_path / "ppo_attacker_vs_bline_def_seed42.zip").write_bytes(b"zip")
    (tmp_path / "ignore_me.txt").write_text("noop", encoding="utf-8")

    found = discover_checkpoints(tmp_path)
    assert len(found["blue"]) == 2
    assert len(found["red"]) == 1

    baseline = found["blue"][0]
    cost_item = found["blue"][1]
    assert baseline["group"] == "baseline"
    assert baseline["recommended_restore_cost"] == 1.0
    assert baseline["seed"] == 42

    assert cost_item["group"] == "cost_sweep"
    assert cost_item["recommended_restore_cost"] == 0.25
    assert cost_item["seed"] == 101

    assert found["red"][0]["id"] == "ppo_attacker_vs_bline_def_seed42.zip"


def test_safe_resolve_child_blocks_traversal(tmp_path: Path) -> None:
    inside = tmp_path / "valid.png"
    inside.write_bytes(b"png")

    assert _safe_resolve_child(tmp_path, "valid.png") == inside.resolve()
    assert _safe_resolve_child(tmp_path, "../secret.txt") is None
    assert _safe_resolve_child(tmp_path, "..\\..\\secret.txt") is None
    assert _safe_resolve_child(tmp_path, "") is None


def test_load_benchmark_results_handles_csv_and_png(tmp_path: Path) -> None:
    tables_dir = tmp_path / "tables"
    figures_dir = tmp_path / "figures"
    tables_dir.mkdir()
    figures_dir.mkdir()

    (tables_dir / "baselines_summary.csv").write_text(
        "agent,mean_reward\nsleep,-2271.26\n",
        encoding="utf-8",
    )
    (figures_dir / "cost_tradeoff.png").write_bytes(b"fake_png")

    results = load_benchmark_results(tables_dir=tables_dir, figures_dir=figures_dir)
    assert len(results["tables"]) == 1
    assert results["tables"][0]["id"] == "baselines_summary.csv"
    assert results["tables"][0]["rows"][0]["agent"] == "sleep"
    assert len(results["figures"]) == 1
    assert results["figures"][0]["url"] == "/figures/cost_tradeoff.png"


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_simulation_session_lifecycle_and_manual_mode(tmp_path: Path) -> None:
    session = SimulationSession(
        checkpoints_dir=tmp_path,
        initial_config=SimulationConfig(
            blue_agent="rule_react_decoy",
            red_agent="bline",
            restore_cost=2.0,
            episode_length=15,
            seed=42,
        ),
    )

    initial = session.build_snapshot()
    assert initial["step"] == 0
    assert len(initial["hosts"]) == 13
    assert len(initial["links"]) == 5
    assert initial["config"]["restore_cost"] == 2.0

    # Verify step execution and action history consistency.
    after_step = session.step()
    assert after_step["step"] == 1
    assert len(after_step["history"]) == 2
    assert len(after_step["events"]) == 1
    assert sum(after_step["action_counts"].values()) == 1

    # Switch to manual control mode; stepping without action must fail.
    session.configure(
        blue_agent="manual",
        red_agent="random",
        restore_cost=0.5,
        episode_length=5,
        seed=7,
    )
    with pytest.raises(ValueError, match="Manual mode requires"):
        session.step()

    # Step manually with sleep action (id=0) until termination.
    for expected_step in range(1, 6):
        snap = session.step(manual_action=0)
        assert snap["step"] == expected_step
    assert snap["terminated"] is True


def _http_json(url: str, payload: dict | None = None) -> tuple[int, dict]:
    if payload is None:
        req = urllib.request.Request(url, method="GET")
    else:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


@pytest.mark.skipif(not MINICAGE_PATH.exists(), reason="MiniCAGE not cloned yet.")
def test_http_server_routes_and_security(tmp_path: Path) -> None:
    figs_dir = tmp_path / "figures"
    tables_dir = tmp_path / "tables"
    figs_dir.mkdir()
    tables_dir.mkdir()
    (figs_dir / "cost_tradeoff.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (tables_dir / "ppo_bline_summary.csv").write_text("seed,mean\n42,-210\n", encoding="utf-8")

    session = SimulationSession(
        checkpoints_dir=tmp_path,
        initial_config=SimulationConfig(
            blue_agent="sleep",
            red_agent="bline",
            episode_length=10,
            seed=42,
        ),
    )
    server = create_server(
        host="127.0.0.1",
        port=0,
        session=session,
        figures_dir=figs_dir,
        tables_dir=tables_dir,
        quiet=True,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"

    try:
        with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
            html = resp.read().decode("utf-8")
            assert resp.status == 200
            assert "CyberShield RL // MiniCAGE Command Center" in html

        code, opts = _http_json(f"{base}/api/options")
        assert code == 200
        assert any(item["id"] == "manual" for item in opts["blue_agents"])
        assert len(opts["executive_presets"]) == 5
        assert "opserv" in opts["host_profiles"]

        code, snap = _http_json(
            f"{base}/api/configure",
            {
                "blue_agent": "rule_react_restore",
                "red_agent": "meander",
                "restore_cost": 4.0,
                "episode_length": 6,
                "seed": 11,
            },
        )
        assert code == 200
        assert snap["step"] == 0
        assert snap["config"]["restore_cost"] == 4.0
        assert snap["reference_baseline"] is not None
        assert len(snap["reference_baseline"]["history"]) == 7
        assert all("role_fr" in h and "role_en" in h for h in snap["hosts"])

        code, stepped = _http_json(f"{base}/api/step", {"steps": 3})
        assert code == 200
        assert stepped["step"] == 3
        assert stepped["reference_baseline"]["current"]["step"] == 3

        code, reset_snap = _http_json(f"{base}/api/reset", {"seed": 99})
        assert code == 200
        assert reset_snap["step"] == 0
        assert reset_snap["config"]["seed"] == 99

        code, res_data = _http_json(f"{base}/api/results")
        assert code == 200
        assert len(res_data["figures"]) == 1
        assert len(res_data["tables"]) == 1

        with urllib.request.urlopen(f"{base}/figures/cost_tradeoff.png", timeout=5) as resp:
            assert resp.status == 200
            assert resp.headers["Content-Type"] == "image/png"

        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(f"{base}/figures/../secret.png", timeout=5)
        assert exc_info.value.code in {403, 404}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
