"""`hardfence dashboard` — launch, find, or stop the local desktop dashboard.

    hardfence dashboard              # start (or reuse) and open the browser; Ctrl+C stops
    hardfence dashboard --detach     # start in the background (what the Mac app does)
    hardfence dashboard --status     # print the running dashboard's address
    hardfence dashboard --stop       # stop the running dashboard cleanly
    hardfence dashboard --demo       # preview with sample data (real ledger untouched)
"""

from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, List, Optional

from dashboard.instance import InstanceLock, default_state_dir

ENV_PORT = "HARDFENCE_DASHBOARD_PORT"
ENV_IDLE = "HARDFENCE_DASHBOARD_IDLE_MINUTES"
DEFAULT_IDLE_MINUTES = 30.0
MAIN_SCRIPT = Path(__file__).resolve().parent / "__main__.py"


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default


def log_dir() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "Hardfence"
    return default_state_dir() / "logs"


def open_in_browser(url: str) -> bool:
    """Open *url* in the user's default browser. Local URL only; never a remote site."""
    if not url.startswith("http://127.0.0.1:"):
        return False
    try:
        if sys.platform == "darwin" and Path("/usr/bin/open").exists():
            return subprocess.run(["/usr/bin/open", url], check=False, timeout=15).returncode == 0
        import webbrowser

        return bool(webbrowser.open(url, new=2))
    except Exception:
        return False


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hardfence dashboard", description="Local savings dashboard (nothing leaves this machine)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--detach", action="store_true", help="Run in the background and return immediately")
    mode.add_argument("--status", action="store_true", help="Show whether the dashboard is running")
    mode.add_argument("--stop", action="store_true", help="Stop the running dashboard")
    p.add_argument("--demo", action="store_true", help="Show sample data from a temporary ledger (your real ledger is untouched)")
    p.add_argument("--no-browser", action="store_true", help="Do not open a browser window")
    p.add_argument("--port", type=int, default=None, help=f"Port on 127.0.0.1 (default: random free port; env {ENV_PORT})")
    p.add_argument("--ledger", default=None, help="Ledger file to read (default: the hardfence ledger)")
    p.add_argument("--usd-per-million", type=float, default=None, help="Price per 1M tokens used for the money estimate (default 3.00)")
    p.add_argument(
        "--idle-minutes",
        type=float,
        default=None,
        help=f"Quit after this many minutes with no dashboard window open (default {DEFAULT_IDLE_MINUTES:g}; 0 = never)",
    )
    p.add_argument("--state-dir", default=None, help=argparse.SUPPRESS)
    p.add_argument("--from-app", action="store_true", help=argparse.SUPPRESS)
    return p


def _say(msg: str) -> None:
    try:
        print(msg.partition("#k=")[0], flush=True)
    except Exception:
        pass


def cmd_status(lock: InstanceLock) -> int:
    if not lock.is_running_elsewhere():
        _say("The dashboard is not running.")
        return 0
    state = lock.read_state() or {}
    _say(f"The dashboard is running (pid {state.get('pid', '?')}): {state.get('url', 'address unknown')}")
    return 0


def cmd_stop(lock: InstanceLock, wait_s: float = 8.0) -> int:
    if not lock.is_running_elsewhere():
        _say("The dashboard is not running.")
        return 0
    state = lock.read_state() or {}
    from dashboard.server import stop_local_server
    if not stop_local_server(state):
        _say("Could not reach the dashboard. Close it from its page.")
        return 1
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        if not lock.is_running_elsewhere():
            _say("Dashboard stopped.")
            return 0
        time.sleep(0.1)
    _say("The dashboard did not stop in time.")
    return 1


def _child_argv(ns: argparse.Namespace, state_dir: Path, ledger: Optional[str]) -> List[str]:
    argv = [sys.executable, "-B", "-s", str(MAIN_SCRIPT), "--no-browser", "--state-dir", str(state_dir)]
    if ns.port is not None:
        argv += ["--port", str(ns.port)]
    if ledger:
        argv += ["--ledger", ledger]
    if ns.usd_per_million is not None:
        argv += ["--usd-per-million", str(ns.usd_per_million)]
    if ns.idle_minutes is not None:
        argv += ["--idle-minutes", str(ns.idle_minutes)]
    return argv


def _wait_for_child_or_peer(lock: InstanceLock, proc: "subprocess.Popen[bytes]", timeout_s: float) -> Optional[dict]:
    """Wait until our child publishes its address, or (if two launches raced and our
    child stepped aside) until the instance that won the race is known."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        state = lock.read_state()
        exited = proc.poll() is not None
        if state and state.get("url") and (state.get("pid") == proc.pid or exited):
            return state
        if exited and not lock.is_running_elsewhere():
            return None  # child failed and nobody else is serving
        time.sleep(0.05)
    return None


def cmd_detach(ns: argparse.Namespace, lock: InstanceLock, ledger: Optional[str]) -> int:
    if lock.is_running_elsewhere():
        state = lock.wait_for_state(3.0)
        if state and not ns.no_browser:
            open_in_browser(state["url"])
        _say(f"The dashboard is already running: {state['url'] if state else 'starting up'}")
        return 0
    logs = log_dir()
    logs.mkdir(parents=True, exist_ok=True)
    with open(logs / "dashboard.log", "ab") as log_fh:
        kwargs = {"stdin": subprocess.DEVNULL, "stdout": log_fh, "stderr": log_fh, "close_fds": True}
        if os.name == "posix":
            kwargs["start_new_session"] = True
        else:  # pragma: no cover - Windows
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        proc = subprocess.Popen(_child_argv(ns, lock.state_dir, ledger), **kwargs)  # type: ignore[arg-type]
    state = _wait_for_child_or_peer(lock, proc, 10.0)
    if state is None:
        _say(f"The dashboard did not start. Details are in {logs / 'dashboard.log'}")
        return 1
    if not ns.no_browser:
        open_in_browser(state["url"])
    _say(f"Dashboard running in the background: {state['url']}")
    return 0


def serve_foreground(
    ns: argparse.Namespace,
    lock: InstanceLock,
    ledger: Optional[str],
    on_ready: Optional[Callable[[str], None]] = None,
) -> int:
    from dashboard.server import DashboardServer  # the only networked import, loaded on demand

    if not lock.acquire():
        state = lock.wait_for_state(3.0)
        if state and not ns.no_browser:
            open_in_browser(state["url"])
        _say(f"The dashboard is already running: {state['url'] if state else 'starting up'}")
        return 0
    server = None
    try:
        port = ns.port if ns.port is not None else _env_int(ENV_PORT, 0)
        idle_min = ns.idle_minutes if ns.idle_minutes is not None else _env_float(ENV_IDLE, DEFAULT_IDLE_MINUTES)
        server = DashboardServer(
            port=port,
            ledger_path=Path(ledger).expanduser() if ledger else None,
            usd_per_1m=ns.usd_per_million,
            idle_timeout_s=max(0.0, idle_min) * 60.0,
            log=lambda m: _say(m),
        )
        lock.write_state(
            {
                "pid": os.getpid(),
                "port": server.port,
                "url": server.url,
                "started_at": time.time(),
                "ledger": str(ledger or ""),
                "version": 1,
            }
        )

        def _on_signal(_signum: int, _frame: object) -> None:
            server.request_stop()  # type: ignore[union-attr]

        for sig_name in ("SIGTERM", "SIGINT", "SIGHUP"):
            sig = getattr(signal, sig_name, None)
            if sig is not None:
                try:
                    signal.signal(sig, _on_signal)
                except (ValueError, OSError):  # not main thread / unsupported
                    pass
        server.demo = ns.demo
        server.start_idle_watchdog()
        if on_ready is not None:
            on_ready(server.url)
        if not ns.no_browser:
            open_in_browser(server.url)
        _say(f"Hardfence dashboard: {server.url}")
        _say("Everything stays on this machine. Press Ctrl+C (or use 'Close dashboard' on the page) to stop.")
        server.serve_forever(poll_interval=0.25)
        return 0
    finally:
        if server is not None:
            server.server_close()
        lock.release()


def main(argv: Optional[List[str]] = None) -> int:
    ns = build_parser().parse_args(argv)
    ledger = ns.ledger
    demo_dir: Optional[str] = None
    try:
        if ns.demo:
            from dashboard.sample_data import write_sample_ledger

            demo_dir = tempfile.mkdtemp(prefix="hardfence-demo-")
            ledger = str(Path(demo_dir) / "sample_ledger.jsonl")
            write_sample_ledger(Path(ledger))
            state_dir = Path(demo_dir) / "state"
        else:
            state_dir = Path(ns.state_dir).expanduser() if ns.state_dir else default_state_dir()
        lock = InstanceLock(state_dir)
        if ns.status:
            return cmd_status(lock)
        if ns.stop:
            return cmd_stop(lock)
        if ns.detach and not ns.demo:
            return cmd_detach(ns, lock, ledger)
        return serve_foreground(ns, lock, ledger)
    except KeyboardInterrupt:
        return 0
    finally:
        if demo_dir:
            shutil.rmtree(demo_dir, ignore_errors=True)
