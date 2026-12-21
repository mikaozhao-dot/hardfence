"""End-to-end proof that a crashing or hanging hook cannot block the host tool,
plus durability tests for the user's savings ledger."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import install as installer  # noqa: E402
from core.savings_ledger import (  # noqa: E402
    archive_ledger,
    iter_ledger_events,
    record_saving_event,
    summarize_savings,
)


def _env(home: str) -> dict:
    env = dict(os.environ)
    env.update(
        PYTHONPATH=str(ROOT),
        HARDFENCE_HOME=home,
        HARDFENCE_LEDGER_PATH=str(Path(home) / "ledger.jsonl"),
        HARDFENCE_NO_LEDGER="1",
    )
    env.pop("HARDFENCE_HARD_EXIT", None)
    return env


class TestHookProcessesFailOpen(unittest.TestCase):
    """Run hooks the way the host does: as a separate process with a pipe on stdin."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.home = self.td.name

    def _script(self, body: str) -> Path:
        # Lives at <tmp>/skills/fake/scripts/hook.py, i.e. looks like a real hook entry point.
        path = Path(self.home) / "skills" / "fake" / "scripts" / "hook.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "import sys, time\n"
            f"sys.path.insert(0, {str(ROOT)!r})\n"
            "from core.safe_runner import run_fail_open\n" + textwrap.dedent(body),
            encoding="utf-8",
        )
        return path

    def _run(self, script: Path, timeout: float, stdin_data: bytes = b"{}") -> tuple:
        t0 = time.monotonic()
        proc = subprocess.run([sys.executable, str(script)], input=stdin_data, capture_output=True,
                              env=_env(self.home), timeout=timeout)
        return proc.returncode, time.monotonic() - t0

    def test_crashing_hook_exits_zero(self):
        script = self._script("""
            def hook():
                raise RuntimeError("boom")
            sys.exit(run_fail_open("fake", hook, 1500))
        """)
        rc, elapsed = self._run(script, timeout=20)
        self.assertEqual(rc, 0)
        self.assertLess(elapsed, 10)
        log = Path(self.home) / "logs" / "fail_open.log"
        self.assertIn("boom", log.read_text(encoding="utf-8"))

    def test_hanging_hook_exits_zero_at_deadline(self):
        script = self._script("""
            def hook():
                time.sleep(60)
                return 2
            sys.exit(run_fail_open("fake", hook, 300))
        """)
        rc, elapsed = self._run(script, timeout=20)
        self.assertEqual(rc, 0)
        self.assertLess(elapsed, 6)

    def test_hook_that_swallows_watchdog_is_force_exited(self):
        # A hook with `except BaseException` defeats the cooperative SIGALRM deadline;
        # the hard-exit backstop must still end the process with status 0 (allow).
        script = self._script("""
            def hook():
                while True:
                    try:
                        time.sleep(0.05)
                    except BaseException:
                        pass
            sys.exit(run_fail_open("fake", hook, 300))
        """)
        rc, elapsed = self._run(script, timeout=20)
        self.assertEqual(rc, 0)
        self.assertLess(elapsed, 8)

    def test_hook_hanging_in_worker_thread_fallback_exits_zero(self):
        # Non-main-thread fallback (the Windows path) must not keep the process alive.
        script = self._script("""
            import threading
            out = []
            def hook():
                threading.Event().wait(60)
                return 2
            t = threading.Thread(target=lambda: out.append(run_fail_open("fake", hook, 300)))
            t.start(); t.join()
            sys.exit(out[0])
        """)
        rc, elapsed = self._run(script, timeout=20)
        self.assertEqual(rc, 0)
        self.assertLess(elapsed, 8)

    def test_real_hooks_do_not_block_when_host_never_closes_stdin(self):
        hooks = [
            ["skills/token-autopsy/scripts/read_guard_hook.py"],
            ["skills/egress-shield/scripts/egress_firewall_hook.py"],
            ["skills/atomic-edit-guard/scripts/atomic_cli.py", "hook-write"],
            ["skills/slop-gate/scripts/slop_gate_cli.py", "hook"],
        ]
        for argv in hooks:
            with self.subTest(hook=argv[0]):
                t0 = time.monotonic()
                proc = subprocess.Popen([sys.executable, str(ROOT / argv[0]), *argv[1:]], stdin=subprocess.PIPE,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=_env(self.home),
                                        cwd=self.home)
                try:
                    rc = proc.wait(timeout=15)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(5)
                    proc.stdin.close()
                self.assertEqual(rc, 0)
                self.assertLess(time.monotonic() - t0, 15)

    def test_real_hooks_allow_on_garbage_input(self):
        hooks = [
            ["skills/token-autopsy/scripts/read_guard_hook.py"],
            ["skills/egress-shield/scripts/egress_firewall_hook.py"],
            ["skills/atomic-edit-guard/scripts/atomic_cli.py", "hook-read"],
            ["skills/atomic-edit-guard/scripts/atomic_cli.py", "hook-write"],
            ["skills/slop-gate/scripts/slop_gate_cli.py", "hook"],
        ]
        payloads = [b"\xff\xfe\x00 not json", b'{"tool_name": 5, "tool_input": "x"}', b"[" * 100000]
        for argv in hooks:
            for data in payloads:
                with self.subTest(hook=argv, payload=data[:12]):
                    # cwd outside any git repo: the Stop hook must not grade this checkout's diff.
                    proc = subprocess.run([sys.executable, str(ROOT / argv[0]), *argv[1:]], input=data,
                                          capture_output=True, env=_env(self.home), timeout=20, cwd=self.home)
                    self.assertEqual(proc.returncode, 0, proc.stderr[-400:])


class TestInstalledHookCommands(unittest.TestCase):
    def test_every_installed_hook_command_is_a_real_entry_point(self):
        hooks = installer._build_claude_hooks(list(installer.ALL_SKILLS), ROOT)
        commands = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]
        self.assertTrue(commands)
        for cmd in commands:
            with self.subTest(cmd=cmd):
                script = Path(cmd.split('"')[3])
                self.assertTrue(script.is_file(), script)
                source = script.read_text(encoding="utf-8")
                # A module without a __main__ guard does nothing when the host runs it.
                self.assertIn('if __name__ == "__main__":', source)
                self.assertNotIn("cas_hook.py", cmd)


class TestLedgerDurability(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.lp = Path(self.td.name) / "sub" / "ledger.jsonl"

    def test_torn_tail_does_not_corrupt_next_event(self):
        record_saving_event("token-autopsy", "hook_block", 100, ledger_path=self.lp)
        with open(self.lp, "ab") as fh:  # a writer killed mid-line
            fh.write(b'{"ts": 1, "skill": "usage-au')
        record_saving_event("egress-shield", "hook_block", 7, ledger_path=self.lp)
        events = list(iter_ledger_events(ledger_path=self.lp))
        self.assertEqual([e["skill"] for e in events], ["token-autopsy", "egress-shield"])
        self.assertTrue(self.lp.read_bytes().endswith(b"\n"))

    def test_glued_line_from_old_writer_is_recovered(self):
        self.lp.parent.mkdir(parents=True)
        good = json.dumps({"ts": time.time(), "skill": "slop-gate", "action": "hook_block", "tokens_saved": 3})
        self.lp.write_text('{"ts": 1, "skill": "trunc' + good + "\n", encoding="utf-8")
        events = list(iter_ledger_events(ledger_path=self.lp))
        self.assertEqual([(e["skill"], e["tokens_saved"]) for e in events], [("slop-gate", 3)])

    def test_bad_field_types_never_crash_stats(self):
        self.lp.parent.mkdir(parents=True)
        self.lp.write_text(
            "\n".join([
                '{"ts": "abc", "tokens_saved": "12k", "skill": null}',
                '{"ts": [1], "tokens_saved": {"a": 1}, "bytes_saved": "x", "est_usd_saved": "NaN"}',
                '{"ts": 1e400, "tokens_saved": 1e400}',
                '{"ts": true, "tokens_saved": true, "action": ["block"]}',
                "[" * 50000,
                '"just a string"',
            ]) + "\n",
            encoding="utf-8",
        )
        summary = summarize_savings(days=None, ledger_path=self.lp)
        self.assertEqual(summary["total_events"], 4)
        self.assertEqual(summary["total_tokens_saved"], 0)
        import hardfence_cli

        os.environ["HARDFENCE_LEDGER_PATH"] = str(self.lp)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(hardfence_cli.main(["stats", "--all"]), 0)
                self.assertEqual(hardfence_cli.main(["stats", "--json"]), 0)
        finally:
            os.environ.pop("HARDFENCE_LEDGER_PATH", None)

    def test_new_events_are_versioned_and_private(self):
        ev = record_saving_event("token-autopsy", "hook_block", 5, note="line one\nline two", ledger_path=self.lp)
        self.assertEqual(ev["v"], 1)
        self.assertEqual(ev["note"], "line one line two")
        if os.name == "posix":
            self.assertEqual(self.lp.stat().st_mode & 0o777, 0o600)
        line = json.loads(self.lp.read_text(encoding="utf-8").strip())
        self.assertEqual(set(line) >= {"v", "ts", "iso", "skill", "action", "tokens_saved", "bytes_saved", "est_usd_saved", "note"}, True)

    def test_reset_archives_instead_of_deleting(self):
        record_saving_event("token-autopsy", "hook_block", 5, ledger_path=self.lp)
        archived = archive_ledger(self.lp)
        self.assertIsNotNone(archived)
        self.assertFalse(self.lp.exists())
        self.assertIn('"token-autopsy"', archived.read_text(encoding="utf-8"))
        self.assertIsNone(archive_ledger(self.lp))

    def test_concurrent_writers_never_interleave(self):
        code = textwrap.dedent(f"""
            import sys
            sys.path.insert(0, {str(ROOT)!r})
            from pathlib import Path
            from core.savings_ledger import record_saving_event
            for i in range(200):
                record_saving_event("token-autopsy", "hook_block", 1, note="x" * 150, ledger_path=Path({str(self.lp)!r}))
        """)
        procs = [subprocess.Popen([sys.executable, "-c", code]) for _ in range(4)]
        for p in procs:
            self.assertEqual(p.wait(60), 0)
        lines = self.lp.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 800)
        for line in lines:
            json.loads(line)


if __name__ == "__main__":
    unittest.main()
