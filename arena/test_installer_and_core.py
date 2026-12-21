"""Unit tests for hardfence core utilities and cross-platform non-destructive installer."""

from __future__ import annotations

import json
import os
import signal
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from core.ansi_ui import progress_bar, render_box, visible_len
from core.hook_io import EXIT_ALLOW, EXIT_BLOCK, emit_hook_decision, read_hook_payload
from core.path_mask import mask_email, mask_path, mask_secret
from core.safe_runner import run_fail_open
import install as installer


class TestCoreUtilities(unittest.TestCase):
    def test_mask_path_hides_private_dirs_and_keeps_basename(self) -> None:
        masked = mask_path("/Users/alice/work/acme-secret-api/pnpm-lock.yaml")
        self.assertIn("pnpm-lock.yaml", masked)
        self.assertIn("ac***pi", masked)
        self.assertEqual(
            mask_path("/Users/alice/work/acme-secret-api/pnpm-lock.yaml", full_path=True),
            "/Users/alice/work/acme-secret-api/pnpm-lock.yaml",
        )

    def test_mask_email_and_secret(self) -> None:
        self.assertEqual(mask_email("founder@corp.io"), "fo***@corp.io")
        self.assertEqual(mask_secret("sk-ant-api03-1234567890"), "sk-a…7890")

    def test_ansi_ui_render_box_and_bar(self) -> None:
        bar = progress_bar(0.75, width=20)
        self.assertEqual(len(bar), 20)
        box = render_box("HARDFENCE", [["Line 1", "Line 2"]], width=64, subtitle="[TEST]")
        self.assertIn("╭", box)
        self.assertIn("HARDFENCE", box)
        self.assertIn("╰", box)
        self.assertEqual(visible_len("\x1b[31mABC\x1b[0m"), 3)

    def test_hook_payload_and_bypass(self) -> None:
        import contextlib
        import io

        self.assertEqual(read_hook_payload('{"tool_name": "Read"}')["tool_name"], "Read")
        self.assertEqual(read_hook_payload("not-json")["raw"], "not-json")
        old = os.environ.get("HARDFENCE_BYPASS")
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                os.environ["HARDFENCE_BYPASS"] = "0"
                self.assertEqual(emit_hook_decision(True, "blocked", as_json=False), EXIT_BLOCK)
                os.environ["HARDFENCE_BYPASS"] = "1"
                self.assertEqual(emit_hook_decision(True, "blocked", as_json=False), EXIT_ALLOW)
        finally:
            if old is None:
                os.environ.pop("HARDFENCE_BYPASS", None)
            else:
                os.environ["HARDFENCE_BYPASS"] = old

    def test_fail_open_catches_crash_and_timeout(self) -> None:
        def boom() -> int:
            raise RuntimeError("simulated hook crash")

        self.assertEqual(run_fail_open("test-skill", boom, timeout_ms=500), 0)

        def slow() -> int:
            time.sleep(0.5)
            return 2

        self.assertEqual(run_fail_open("test-skill", slow, timeout_ms=80), 0)


class TestWatchdogEdgeCases(unittest.TestCase):
    def test_worker_failure_records_originating_traceback(self) -> None:
        def hook():
            raise ValueError("synthetic worker failure")

        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"HARDFENCE_HOME": td}):
            decisions = []
            caller = threading.Thread(target=lambda: decisions.append(run_fail_open("fixture", hook)))
            caller.start()
            caller.join(timeout=2)
            self.assertEqual(decisions, [0])
            log = (Path(td) / "logs" / "fail_open.log").read_text(encoding="utf-8")
            self.assertIn("in hook", log)

    @unittest.skipUnless(hasattr(signal, "setitimer"), "requires POSIX timers")
    def test_timeout_survives_hook_io_error_handling(self) -> None:
        def hook():
            try:
                signal.raise_signal(signal.SIGALRM)
            except OSError:
                return 2
            return 2

        self.assertEqual(run_fail_open("fixture", hook, timeout_ms=1000), 0)

    @unittest.skipUnless(hasattr(signal, "setitimer"), "requires POSIX timers")
    def test_active_caller_timer_keeps_running(self) -> None:
        previous = signal.setitimer(signal.ITIMER_REAL, 60, 5)
        try:
            self.assertEqual(run_fail_open("fixture", lambda: 2, timeout_ms=500), 2)
            delay, interval = signal.getitimer(signal.ITIMER_REAL)
            self.assertGreater(delay, 0)
            self.assertEqual(interval, 5)
        finally:
            signal.setitimer(signal.ITIMER_REAL, *previous)

    def test_thread_fallback_returns_while_callback_is_waiting(self) -> None:
        release = threading.Event()
        finished = threading.Event()
        decisions = []

        def hook():
            release.wait()
            finished.set()
            return 2

        caller = threading.Thread(
            target=lambda: decisions.append(run_fail_open("fixture", hook, timeout_ms=25)),
            daemon=True,
        )
        caller.start()
        try:
            caller.join(timeout=2)
            self.assertEqual(decisions, [0])
            self.assertFalse(finished.is_set())
        finally:
            release.set()
            caller.join(timeout=2)
        self.assertTrue(finished.wait(timeout=2))


class TestNonDestructiveInstaller(unittest.TestCase):
    def test_partial_refresh_keeps_other_guards_and_installs_bash_once(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            settings = home / ".claude" / "settings.json"
            installer.install_skills(["token-autopsy", "atomic-edit-guard"], ["claude"], home=home)
            for _ in range(2):
                installer.install_skills(["egress-shield"], ["claude"], home=home)
            hooks = json.loads(settings.read_text(encoding="utf-8"))["hooks"]
            self.assertCountEqual([g["matcher"] for g in hooks["PostToolUse"]], ["Read", "Bash"])
            self.assertCountEqual([g["matcher"] for g in hooks["PreToolUse"]],
                                  ["Bash|WebFetch|WebSearch|mcp__.*", "Read", "Edit|MultiEdit|Write"])
            script = home / ".hardfence/runtime/skills/egress-shield/scripts/egress_firewall_hook.py"
            post = next(g for g in hooks["PostToolUse"] if g["matcher"] == "Bash")
            self.assertIn(str(script), post["hooks"][0]["command"])
            self.assertTrue(script.is_file())

    def test_partial_remove_preserves_mixed_group(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            installer.install_skills(["egress-shield", "atomic-edit-guard"], ["claude"], home=home)
            settings = home / ".claude" / "settings.json"
            data = json.loads(settings.read_text(encoding="utf-8"))
            post = next(g for g in data["hooks"]["PostToolUse"] if g["matcher"] == "Bash")
            other = {"type": "command", "command": "echo keep"}
            post["hooks"].append(other)
            settings.write_text(json.dumps(data), encoding="utf-8")
            installer.remove_skills(["egress-shield"], ["claude"], home=home)
            hooks = json.loads(settings.read_text(encoding="utf-8"))["hooks"]
            self.assertNotIn("egress_firewall_hook", json.dumps(hooks))
            self.assertIn("atomic_cli.py", json.dumps(hooks))
            self.assertIn({"matcher": "Bash", "hooks": [other]}, hooks["PostToolUse"])

    def test_install_preserves_existing_claude_settings_and_removes_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td) / "home"
            proj = Path(td) / "proj"
            (home / ".claude").mkdir(parents=True)
            settings = home / ".claude" / "settings.json"
            existing = {
                "theme": "dark",
                "hooks": {
                    "PreToolUse": [
                        {"matcher": "CustomTool", "hooks": [{"type": "command", "command": "echo keep-me"}]}
                    ]
                },
            }
            settings.write_text(json.dumps(existing), encoding="utf-8")

            res = installer.install_skills(
                skills=["token-autopsy", "slop-gate"],
                clients=["claude", "cursor", "codex", "antigravity"],
                scope="user",
                home=home,
                project_dir=proj,
            )
            self.assertEqual(res["skills"], ["token-autopsy", "slop-gate"])
            # Backup file must exist
            backups = list((home / ".claude").glob("settings.json.hardfence-backup-*"))
            self.assertTrue(len(backups) >= 1)
            # Existing custom hook must be preserved untouched
            merged = json.loads(settings.read_text(encoding="utf-8"))
            self.assertEqual(merged["theme"], "dark")
            pre_cmds = [
                h["command"]
                for entry in merged["hooks"]["PreToolUse"]
                for h in entry.get("hooks", [])
            ]
            self.assertIn("echo keep-me", pre_cmds)
            self.assertTrue(any("read_guard_hook.py" in c for c in pre_cmds))
            # Cursor .mdc rule created with alwaysApply: false
            mdc = (home / ".cursor" / "rules" / "hardfence-token-autopsy.mdc").read_text(encoding="utf-8")
            self.assertIn("alwaysApply: false", mdc)

            # Remove cleanly and ensure custom hook survives
            installer.remove_skills(
                skills=["token-autopsy", "slop-gate"],
                clients=["claude", "cursor", "codex", "antigravity"],
                scope="user",
                home=home,
                project_dir=proj,
            )
            cleaned = json.loads(settings.read_text(encoding="utf-8"))
            pre_cmds_after = [
                h["command"]
                for entry in cleaned["hooks"]["PreToolUse"]
                for h in entry.get("hooks", [])
            ]
            self.assertEqual(pre_cmds_after, ["echo keep-me"])
            self.assertFalse((home / ".cursor" / "rules" / "hardfence-token-autopsy.mdc").exists())


class TestSavingsLedger(unittest.TestCase):
    def test_record_summarize_and_render_stats_box(self) -> None:
        from core.savings_ledger import record_saving_event, render_stats_box, summarize_savings

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "savings_ledger.jsonl"
            record_saving_event(
                skill="token-autopsy",
                action="hook_block",
                tokens_saved=12500,
                bytes_saved=50000,
                note="Blocked full read of pnpm-lock.yaml",
                ledger_path=lp,
            )
            record_saving_event(
                skill="mcp-diet",
                action="schema_fold",
                tokens_saved=98944,
                bytes_saved=395776,
                note="193 -> 2 tools",
                ledger_path=lp,
            )
            summary = summarize_savings(days=30, ledger_path=lp)
            self.assertEqual(summary["total_events"], 2)
            self.assertEqual(summary["total_hard_blocks"], 1)
            self.assertEqual(summary["total_tokens_saved"], 111444)
            self.assertGreater(summary["total_est_usd_saved"], 0.30)
            self.assertIn("token-autopsy", summary["by_skill"])
            self.assertIn("mcp-diet", summary["by_skill"])

            box = render_stats_box(summary)
            self.assertIn("LIVE SAVINGS LEDGER", box)
            self.assertIn("token-autopsy", box)
            self.assertIn("mcp-diet", box)

    def test_emit_hook_decision_respects_demo_and_no_ledger_flags(self) -> None:
        import contextlib
        import io
        from core.savings_ledger import summarize_savings

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "hook_ledger.jsonl"
            env_keys = ("HARDFENCE_LEDGER_PATH", "HARDFENCE_NO_LEDGER", "HARDFENCE_DEMO_MODE", "HARDFENCE_BYPASS")
            saved = {k: os.environ.get(k) for k in env_keys}
            try:
                os.environ["HARDFENCE_LEDGER_PATH"] = str(lp)
                os.environ.pop("HARDFENCE_NO_LEDGER", None)
                os.environ.pop("HARDFENCE_DEMO_MODE", None)
                os.environ.pop("HARDFENCE_BYPASS", None)

                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    rc = emit_hook_decision(
                        True,
                        "Blocked full read of lockfile",
                        details={"skill": "token-autopsy", "tokens_saved": 8000, "bytes_saved": 32000},
                        as_json=False,
                    )
                    self.assertEqual(rc, EXIT_BLOCK)

                    os.environ["HARDFENCE_DEMO_MODE"] = "1"
                    emit_hook_decision(
                        True,
                        "Demo fixture block",
                        details={"skill": "token-autopsy", "tokens_saved": 99999},
                        as_json=False,
                    )

                summary = summarize_savings(days=30, ledger_path=lp)
                self.assertEqual(summary["total_events"], 1)
                self.assertEqual(summary["total_tokens_saved"], 8000)
            finally:
                for k, v in saved.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    def test_cli_stats_json_and_reset(self) -> None:
        import contextlib
        import io
        import hardfence_cli
        from core.savings_ledger import record_saving_event

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "cli_ledger.jsonl"
            record_saving_event(skill="egress-shield", action="hook_block", tokens_saved=0, ledger_path=lp)
            old_lp = os.environ.get("HARDFENCE_LEDGER_PATH")
            try:
                os.environ["HARDFENCE_LEDGER_PATH"] = str(lp)
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = hardfence_cli.main(["stats", "--json"])
                self.assertEqual(rc, 0)
                data = json.loads(buf.getvalue())
                self.assertEqual(data["total_events"], 1)
                self.assertEqual(data["total_hard_blocks"], 1)

                buf2 = io.StringIO()
                with contextlib.redirect_stdout(buf2):
                    rc2 = hardfence_cli.main(["stats", "--reset"])
                self.assertEqual(rc2, 0)
                self.assertFalse(lp.exists())
            finally:
                if old_lp is None:
                    os.environ.pop("HARDFENCE_LEDGER_PATH", None)
                else:
                    os.environ["HARDFENCE_LEDGER_PATH"] = old_lp


if __name__ == "__main__":
    unittest.main()
