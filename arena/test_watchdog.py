"""Exercise both watchdog paths without leaving live timers or blocked workers."""
import io
import os
import signal
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.hook_io import emit_hook_decision
from core.safe_runner import run_fail_open


class TestWatchdog(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.ledger = Path(home.name) / "events"
        env = patch.dict(os.environ, HARDFENCE_HOME=home.name, HARDFENCE_LEDGER_PATH=str(self.ledger),
                         HARDFENCE_NO_LEDGER="0", HARDFENCE_DEMO_MODE="0", HARDFENCE_BYPASS="0")
        env.start()
        self.addCleanup(env.stop)

    @unittest.skipUnless(hasattr(signal, "setitimer"), "requires POSIX interval timers")
    def test_hook_exception_handler_cannot_swallow_alarm(self):
        def hook():
            try:
                # Synchronously exercise the installed handler without a sleep race.
                signal.getsignal(signal.SIGALRM)(signal.SIGALRM, None)
            except Exception:
                return 2
            return 2

        self.assertEqual(run_fail_open("test", hook, 1000), 0)

    @unittest.skipUnless(hasattr(signal, "setitimer"), "requires POSIX interval timers")
    def test_callers_periodic_timer_survives(self):
        previous = signal.setitimer(signal.ITIMER_REAL, 60, 10)
        try:
            self.assertEqual(run_fail_open("test", lambda: 2, 1000), 2)
            remaining, interval = signal.getitimer(signal.ITIMER_REAL)
            self.assertGreater(remaining, 0)
            self.assertEqual(interval, 10)
        finally:
            signal.setitimer(signal.ITIMER_REAL, *previous)

    def test_fallback_discards_late_decision_and_ledger_entry(self):
        self._check_late_decision()

    def test_expired_join_before_clock_tick(self):
        # A timed join can return before the next monotonic clock tick.
        # Mock only the watchdog clock. Thread waits still use real time.
        with patch("core.safe_runner.time") as clock:
            clock.monotonic.return_value = 100.0
            self._check_late_decision()

    def _check_late_decision(self):
        release = threading.Event()
        finished = threading.Event()
        out = io.StringIO()

        def hook():
            try:
                release.wait(5)
                return emit_hook_decision(True, "late", as_json=True)
            finally:
                finished.set()

        # Non-main thread forces the same fallback that runs on Windows.
        with ThreadPoolExecutor(max_workers=1) as pool, redirect_stdout(out):
            try:
                self.assertEqual(pool.submit(run_fail_open, "test", hook, 50).result(3), 0)
            finally:
                release.set()
                self.assertTrue(finished.wait(3))
            self.assertEqual((out.getvalue(), self.ledger.exists()), ("", False))
            rc = pool.submit(run_fail_open, "test", lambda: emit_hook_decision(True, "on time", as_json=True)).result(3)
            self.assertEqual(rc, 2)
            self.assertIn("on time", out.getvalue())
            self.assertTrue(self.ledger.exists())
