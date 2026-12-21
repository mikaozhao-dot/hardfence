"""Single-instance lock + state file for the dashboard (no sockets involved).

The lock is an OS advisory lock held for the server's whole lifetime, so it is
released automatically if the process dies (no stale-lock cleanup needed).
The state file (0600) tells a second launch where the running dashboard is.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import fcntl as _fcntl
except ImportError:  # pragma: no cover - Windows
    _fcntl = None  # type: ignore[assignment]
try:
    import msvcrt as _msvcrt  # type: ignore[import-not-found]
except ImportError:
    _msvcrt = None  # type: ignore[assignment]


def default_state_dir() -> Path:
    base = os.environ.get("HARDFENCE_HOME", "").strip()
    return (Path(base).expanduser() if base else Path.home() / ".hardfence") / "dashboard"


class InstanceLock:
    def __init__(self, state_dir: Optional[Path] = None) -> None:
        self.state_dir = Path(state_dir) if state_dir else default_state_dir()
        self.lock_path = self.state_dir / "instance.lock"
        self.state_path = self.state_dir / "instance.json"
        self._fd: Optional[int] = None

    @property
    def held(self) -> bool:
        return self._fd is not None

    def acquire(self) -> bool:
        """Non-blocking. True if this process is now the single dashboard instance."""
        if self._fd is not None:
            return True
        self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_RDWR | os.O_CREAT | getattr(os, "O_CLOEXEC", 0), 0o600)
        try:
            if _fcntl is not None:
                _fcntl.flock(fd, _fcntl.LOCK_EX | _fcntl.LOCK_NB)
            elif _msvcrt is not None:  # pragma: no cover - Windows
                _msvcrt.locking(fd, _msvcrt.LK_NBLCK, 1)
        except OSError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def is_running_elsewhere(self) -> bool:
        """True if another live process holds the lock."""
        if self._fd is not None:
            return False
        if self.acquire():
            self.release(remove_state=False)
            return False
        return True

    def write_state(self, info: Dict[str, Any]) -> None:
        self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".instance.", dir=str(self.state_dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(info, fh)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.state_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def read_state(self) -> Optional[Dict[str, Any]]:
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def wait_for_state(self, timeout_s: float = 5.0, pid: Optional[int] = None) -> Optional[Dict[str, Any]]:
        deadline = time.monotonic() + timeout_s
        while True:
            state = self.read_state()
            if state and state.get("url") and (pid is None or state.get("pid") == pid):
                return state
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.05)

    def release(self, remove_state: bool = True) -> None:
        if self._fd is None:
            return
        if remove_state:
            state = self.read_state()
            if state is None or state.get("pid") == os.getpid():
                try:
                    self.state_path.unlink()
                except OSError:
                    pass
        try:
            if _fcntl is not None:
                _fcntl.flock(self._fd, _fcntl.LOCK_UN)
            elif _msvcrt is not None:  # pragma: no cover - Windows
                try:
                    _msvcrt.locking(self._fd, _msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
        finally:
            os.close(self._fd)
            self._fd = None
