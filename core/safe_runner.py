"""Best-effort hook deadlines with fail-open exit status."""

from __future__ import annotations

import os
import signal
import sys
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, List, Optional

# Extra time a hook process gets after its soft deadline before it is force-exited.
HARD_EXIT_GRACE_MS = 1000


class _WatchdogTimeout(BaseException):
    """Escape ordinary 'except Exception' handlers inside hooks."""


_worker = threading.local()


def hook_expired() -> bool:
    """A fallback worker can outlive its caller. Ignore late hook decisions."""
    expired = getattr(_worker, "expired", None)
    if expired is not None and expired.is_set():
        return True
    deadline = getattr(_worker, "deadline", None)
    return deadline is not None and time.monotonic() >= deadline


def _log_error(skill_name: str, exc: BaseException) -> None:
    try:
        log_dir = Path(os.environ.get("HARDFENCE_HOME", Path.home() / ".hardfence")) / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "fail_open.log"
        stamp = datetime.now(timezone.utc).isoformat()
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] skill={skill_name} error={type(exc).__name__}: {exc}\n")
            fh.writelines(traceback.format_exception(exc))
    except Exception:
        pass


def _is_hook_process() -> bool:
    """True when this interpreter exists only to run a guardrail script (i.e. a hook).

    Override with HARDFENCE_HARD_EXIT=1/0. Library callers (tests, the MCP
    proxy, the dashboard) are never force-exited.
    """
    flag = os.environ.get("HARDFENCE_HARD_EXIT", "").strip().lower()
    if flag in {"1", "true", "yes", "on"}:
        return True
    if flag in {"0", "false", "no", "off"}:
        return False
    main_file = getattr(sys.modules.get("__main__"), "__file__", None)
    if not main_file:
        return False
    try:
        script = Path(main_file).resolve()
    except (OSError, RuntimeError):
        return False
    return script.parent.name == "scripts" and script.parent.parent.parent.name == "skills"


def _arm_hard_exit(skill_name: str, timeout_ms: int) -> Optional[threading.Timer]:
    """Backstop for hooks that swallow the watchdog exception or hang in cleanup.

    The soft deadline (SIGALRM / join timeout) is cooperative. If the hook is still
    running HARD_EXIT_GRACE_MS later, exit the process with status 0 (allow) so the
    host tool can never be blocked by a guardrail.
    """
    def _fire() -> None:
        os._exit(0)

    timer = threading.Timer((timeout_ms + HARD_EXIT_GRACE_MS) / 1000.0, _fire)
    timer.daemon = True
    timer.start()
    return timer


def run_fail_open(
    skill_name: str,
    fn: Callable[[], int],
    timeout_ms: int = 1500,
    hard_exit: Optional[bool] = None,
) -> int:
    """Return 0 on error or timeout. A thread deadline cannot cancel arbitrary work.

    hard_exit: force-exit the process (status 0) if *fn* is still running
    HARD_EXIT_GRACE_MS after the deadline. Default: auto (only in hook processes).
    """
    backstop: Optional[threading.Timer] = None
    if timeout_ms > 0 and (_is_hook_process() if hard_exit is None else hard_exit):
        backstop = _arm_hard_exit(skill_name, timeout_ms)
    try:
        return _run_fail_open(skill_name, fn, timeout_ms)
    finally:
        if backstop is not None:
            backstop.cancel()


def _run_fail_open(skill_name: str, fn: Callable[[], int], timeout_ms: int) -> int:
    has_alarm = (
        hasattr(signal, "SIGALRM")
        and hasattr(signal, "setitimer")
        and threading.current_thread() is threading.main_thread()
        # ITIMER_REAL is process-wide. Leave an owner's active timer untouched.
        and signal.getsignal(signal.SIGALRM) is not None
        and signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    )

    if has_alarm and timeout_ms > 0:
        def _timeout_handler(_signum: int, _frame: object) -> None:
            raise _WatchdogTimeout(f"hardfence watchdog exceeded {timeout_ms}ms")

        try:
            prev_handler = signal.signal(signal.SIGALRM, _timeout_handler)
            try:
                signal.setitimer(signal.ITIMER_REAL, timeout_ms / 1000.0)
                code = fn()
                return int(code) if isinstance(code, int) else 0
            finally:
                # Disarm before logging a crash, which may itself take time.
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, prev_handler)
        except BaseException as exc:
            if isinstance(exc, KeyboardInterrupt):
                return 0
            _log_error(skill_name, exc)
            return 0

    # Cross-platform fallback (Windows / non-main threads): daemon thread + join timeout
    result_box: List[int] = []
    error_box: List[BaseException] = []
    deadline = time.monotonic() + timeout_ms / 1000.0 if timeout_ms > 0 else None

    # Timed joins and the monotonic clock may have different resolution.
    # A timeout observed by the caller must also invalidate the worker.
    expired = threading.Event()

    def _target() -> None:
        _worker.expired = expired
        _worker.deadline = deadline
        try:
            if hook_expired():
                return
            code = fn()
            result_box.append(int(code) if isinstance(code, int) else 0)
        except BaseException as exc:
            error_box.append(exc)

    worker = threading.Thread(target=_target, daemon=True)
    worker.start()
    worker.join(timeout=max(0.0, deadline - time.monotonic()) if deadline is not None else None)

    if worker.is_alive() or (deadline is not None and time.monotonic() >= deadline):
        expired.set()
        _log_error(skill_name, TimeoutError(f"hardfence watchdog exceeded {timeout_ms}ms"))
        return 0
    if error_box:
        if not isinstance(error_box[0], KeyboardInterrupt):
            _log_error(skill_name, error_box[0])
        return 0
    return result_box[0] if result_box else 0
