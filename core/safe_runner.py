"""Fail-Open watchdog wrapper: guarantees hardfence hooks NEVER deadlock the host agent."""

from __future__ import annotations

import os
import signal
import threading
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, List, Optional


def _log_error(skill_name: str, exc: BaseException) -> None:
    try:
        log_dir = Path(os.environ.get("HARDFENCE_HOME", Path.home() / ".hardfence")) / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "fail_open.log"
        stamp = datetime.now(timezone.utc).isoformat()
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] skill={skill_name} error={type(exc).__name__}: {exc}\n")
            fh.write(traceback.format_exc() + "\n")
    except Exception:
        pass


def run_fail_open(
    skill_name: str,
    fn: Callable[[], int],
    timeout_ms: int = 1500,
) -> int:
    """Execute a hook function with a strict watchdog; on crash/timeout, return Exit 0."""
    has_alarm = (
        hasattr(signal, "SIGALRM")
        and hasattr(signal, "setitimer")
        and threading.current_thread() is threading.main_thread()
    )

    if has_alarm and timeout_ms > 0:
        prev_handler = None

        def _timeout_handler(_signum: int, _frame: object) -> None:
            raise TimeoutError(f"hardfence watchdog exceeded {timeout_ms}ms")

        try:
            prev_handler = signal.signal(signal.SIGALRM, _timeout_handler)
            signal.setitimer(signal.ITIMER_REAL, timeout_ms / 1000.0)
            code = fn()
            return int(code) if isinstance(code, int) else 0
        except BaseException as exc:
            if isinstance(exc, KeyboardInterrupt):
                return 0
            _log_error(skill_name, exc)
            return 0
        finally:
            try:
                signal.setitimer(signal.ITIMER_REAL, 0)
                if prev_handler is not None:
                    signal.signal(signal.SIGALRM, prev_handler)
            except Exception:
                pass

    # Cross-platform fallback (Windows / non-main threads): daemon thread + join timeout
    result_box: List[int] = []
    error_box: List[BaseException] = []

    def _target() -> None:
        try:
            code = fn()
            result_box.append(int(code) if isinstance(code, int) else 0)
        except BaseException as exc:
            error_box.append(exc)

    worker = threading.Thread(target=_target, daemon=True)
    worker.start()
    worker.join(timeout=(timeout_ms / 1000.0) if timeout_ms > 0 else None)

    if worker.is_alive():
        _log_error(skill_name, TimeoutError(f"hardfence watchdog exceeded {timeout_ms}ms"))
        return 0
    if error_box:
        if not isinstance(error_box[0], KeyboardInterrupt):
            _log_error(skill_name, error_box[0])
        return 0
    return result_box[0] if result_box else 0
