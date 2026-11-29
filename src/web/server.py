"""Lightweight HTTP server exposing the MiniCAGE live simulation REST API and web UI."""

from __future__ import annotations

import argparse
import csv
import json
import mimetypes
import threading
import urllib.parse
import webbrowser
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from src.web.session import (
    DEFAULT_CHECKPOINTS_DIR,
    DEFAULT_FIGURES_DIR,
    DEFAULT_TABLES_DIR,
    SimulationSession,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_BODY_BYTES = 1_048_576

FIGURE_CATALOG: tuple[tuple[str, str, str], ...] = (
    (
        "learning_curves_bline.png",
        "PPO Learning Curves vs. B-Line (5 Seeds)",
        "RQ3: Episodic return progression over 100k environment steps.",
    ),
    (
        "cost_tradeoff.png",
        "Security vs. Availability Trade-off",
        "RQ1: Compromised hosts, OpServer availability, and restores across restore_cost.",
    ),
    (
        "action_distribution_vs_cost.png",
        "Blue Action Distribution Shift",
        "RQ1: Policy substitution from Restore toward Decoy and Analyse.",
    ),
    (
        "generalization_heatmap.png",
        "Zero-Shot and Adaptive Generalization",
        "RQ2: Cross-attacker matrix across B-Line, Meander, Legacy, and PPO Attacker.",
    ),
)

TABLE_CATALOG: tuple[tuple[str, str], ...] = (
    ("baselines_summary.csv", "Baselines Summary"),
    ("ppo_bline_summary.csv", "PPO vs. B-Line Summary"),
    ("generalization_summary.csv", "Generalization Summary (RQ2)"),
    ("cost_sweep_summary.csv", "Restore Cost Sweep (RQ1)"),
    ("action_distribution_summary.csv", "Action Distribution Shift"),
)


def load_benchmark_results(
    tables_dir: str | Path = DEFAULT_TABLES_DIR,
    figures_dir: str | Path = DEFAULT_FIGURES_DIR,
) -> dict[str, Any]:
    """Load saved benchmark CSV tables and available PNG figure descriptors."""
    tables_path = Path(tables_dir)
    figures_path = Path(figures_dir)

    figures: list[dict[str, str]] = []
    for filename, title, caption in FIGURE_CATALOG:
        if (figures_path / filename).is_file():
            figures.append(
                {
                    "filename": filename,
                    "title": title,
                    "caption": caption,
                    "url": f"/figures/{filename}",
                }
            )

    tables: list[dict[str, Any]] = []
    for filename, title in TABLE_CATALOG:
        csv_path = tables_path / filename
        if not csv_path.is_file():
            continue
        with csv_path.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            columns = list(reader.fieldnames or [])
            rows = [dict(row) for row in reader]
        tables.append(
            {
                "id": filename,
                "title": title,
                "columns": columns,
                "rows": rows,
            }
        )

    return {"figures": figures, "tables": tables}


def _safe_resolve_child(root_dir: Path, raw_subpath: str) -> Path | None:
    """Resolve raw_subpath strictly under root_dir, returning None on traversal."""
    cleaned = urllib.parse.unquote(raw_subpath).lstrip("/\\")
    if not cleaned:
        return None
    root_resolved = root_dir.resolve()
    target = (root_resolved / cleaned).resolve()
    if not target.is_relative_to(root_resolved):
        return None
    return target


class MiniCAGEHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler bridging static web assets and SimulationSession."""

    protocol_version = "HTTP/1.1"

    def __init__(
        self,
        *args: Any,
        session: SimulationSession,
        static_dir: Path = STATIC_DIR,
        figures_dir: Path = DEFAULT_FIGURES_DIR,
        tables_dir: Path = DEFAULT_TABLES_DIR,
        quiet: bool = False,
        **kwargs: Any,
    ) -> None:
        self.session = session
        self.static_dir = static_dir
        self.figures_dir = figures_dir
        self.tables_dir = tables_dir
        self.quiet = quiet
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if not self.quiet:
            super().log_message(format, *args)

    def _send_bytes(
        self,
        status: int,
        payload: bytes,
        content_type: str,
        *,
        no_store: bool = False,
    ) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            if no_store:
                self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data, allow_nan=False).encode("utf-8")
        self._send_bytes(
            status,
            body,
            "application/json; charset=utf-8",
            no_store=True,
        )

    def _read_json_body(self) -> dict[str, Any]:
        length_header = self.headers.get("Content-Length", "0").strip()
        try:
            content_length = int(length_header)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if content_length < 0 or content_length > MAX_BODY_BYTES:
            raise ValueError("Request body size out of allowed bounds.")
        if content_length == 0:
            return {}
        raw = self.rfile.read(content_length)
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON payload root must be an object.")
        return parsed

    def _serve_file(self, path: Path | None, *, allowed_suffixes: set[str] | None = None) -> None:
        if path is None or not path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "File not found."})
            return
        if allowed_suffixes is not None and path.suffix.lower() not in allowed_suffixes:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Unsupported file type."})
            return
        mime, _ = mimetypes.guess_type(str(path))
        content_type = mime or "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type = f"{content_type}; charset=utf-8"
        self._send_bytes(HTTPStatus.OK, path.read_bytes(), content_type)

    def do_GET(self) -> None:
        parsed_url = urllib.parse.urlparse(self.path)
        route = parsed_url.path

        if route in {"/", "/index.html"}:
            self._serve_file(_safe_resolve_child(self.static_dir, "index.html"))
            return

        if route.startswith("/static/"):
            rel = route[len("/static/") :]
            self._serve_file(
                _safe_resolve_child(self.static_dir, rel),
                allowed_suffixes={".html", ".css", ".js", ".svg", ".json"},
            )
            return

        if route.startswith("/figures/"):
            rel = route[len("/figures/") :]
            if "/" in rel or "\\" in rel:
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid figure path."})
                return
            self._serve_file(
                _safe_resolve_child(self.figures_dir, rel),
                allowed_suffixes={".png"},
            )
            return

        if route == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        if route == "/api/options":
            self._send_json(HTTPStatus.OK, self.session.get_options())
            return

        if route == "/api/state":
            self._send_json(HTTPStatus.OK, self.session.build_snapshot())
            return

        if route == "/api/results":
            results = load_benchmark_results(
                tables_dir=self.tables_dir,
                figures_dir=self.figures_dir,
            )
            self._send_json(HTTPStatus.OK, results)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {route}"})

    def do_POST(self) -> None:
        parsed_url = urllib.parse.urlparse(self.path)
        route = parsed_url.path

        try:
            payload = self._read_json_body()
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        try:
            if route == "/api/configure":
                snapshot = self.session.configure(
                    blue_agent=str(payload.get("blue_agent", "ppo")),
                    checkpoint_path=payload.get("checkpoint_path"),
                    red_agent=str(payload.get("red_agent", "bline")),
                    attacker_checkpoint=payload.get("attacker_checkpoint"),
                    restore_cost=float(payload.get("restore_cost", 1.0)),
                    episode_length=int(payload.get("episode_length", 100)),
                    remove_bugs=bool(payload.get("remove_bugs", True)),
                    seed=int(payload.get("seed", 42)),
                    deterministic=bool(payload.get("deterministic", True)),
                )
                self._send_json(HTTPStatus.OK, snapshot)
                return

            if route == "/api/reset":
                seed_val = payload.get("seed")
                snapshot = self.session.reset(
                    seed=int(seed_val) if seed_val is not None else None
                )
                self._send_json(HTTPStatus.OK, snapshot)
                return

            if route == "/api/step":
                manual_raw = payload.get("manual_action")
                steps_raw = payload.get("steps")
                if manual_raw is not None:
                    snapshot = self.session.step(manual_action=int(manual_raw))
                elif steps_raw is not None and int(steps_raw) > 1:
                    snapshot = self.session.run_steps(int(steps_raw))
                else:
                    snapshot = self.session.step()
                self._send_json(HTTPStatus.OK, snapshot)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {route}"})
        except FileNotFoundError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except (ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except RuntimeError as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})


def create_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    *,
    session: SimulationSession | None = None,
    checkpoints_dir: str | Path = DEFAULT_CHECKPOINTS_DIR,
    figures_dir: str | Path = DEFAULT_FIGURES_DIR,
    tables_dir: str | Path = DEFAULT_TABLES_DIR,
    quiet: bool = False,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer instance ready to serve."""
    active_session = session or SimulationSession(checkpoints_dir=checkpoints_dir)
    handler_cls = partial(
        MiniCAGEHTTPHandler,
        session=active_session,
        static_dir=STATIC_DIR,
        figures_dir=Path(figures_dir),
        tables_dir=Path(tables_dir),
        quiet=quiet,
    )
    server = ThreadingHTTPServer((host, port), handler_cls)
    server.daemon_threads = True
    return server


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Launch the MiniCAGE interactive real-time web interface."
    )
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Bind address.")
    parser.add_argument("--port", type=int, default=8080, help="HTTP listen port.")
    parser.add_argument(
        "--open-browser",
        action="store_true",
        help="Open the local dashboard URL automatically in the default web browser.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress per-request HTTP access logs.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server = create_server(host=args.host, port=args.port, quiet=args.quiet)
    url = f"http://{args.host}:{server.server_port}/"
    print(f"MiniCAGE Web Interface running at {url}")
    print("Press Ctrl+C to stop.")

    if args.open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
