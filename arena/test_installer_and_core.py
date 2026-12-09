"""Unit tests for hardfence core utilities and cross-platform non-destructive installer."""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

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


class TestNonDestructiveInstaller(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
