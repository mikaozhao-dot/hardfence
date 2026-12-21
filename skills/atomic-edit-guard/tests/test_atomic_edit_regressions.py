"""Regression tests for audited atomic-edit-guard reliability defects (AE-* findings)."""

from __future__ import annotations

import errno
import hashlib
import io
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_ROOT.parent.parent
for _p in (str(REPO_ROOT), str(SKILL_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scripts.flock_ledger as flock_ledger
import scripts.shadow_ring as shadow_ring
from scripts.cas_hook import handle_post_read, handle_pre_write
from scripts.flock_ledger import ExclusiveFileLock, load_blob_bytes, store_blob
from scripts.shadow_ring import snapshot_before_write, undo_steps


def _quiet(fn, *args, **kwargs):
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return fn(*args, **kwargs)


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


class _WorkspaceCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="guardrail_ae_regress_")
        self.ws = Path(self._tmp.name).resolve()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _plant_timeline(self, entries) -> None:
        state = self.ws / ".hardfence"
        state.mkdir(parents=True, exist_ok=True)
        with (state / "timeline.jsonl").open("w", encoding="utf-8") as fh:
            for item in entries:
                fh.write(json.dumps(item) + "\n")


@unittest.skipIf(os.name != "posix", "POSIX permission bits")
class TestUndoPreservesPermissions(_WorkspaceCase):
    """AE-1: undo restored files with default 0644 perms (0600 secrets widened, +x dropped)."""

    def test_undo_keeps_existing_file_mode(self) -> None:
        secret = self.ws / "secret.cfg"
        secret.write_text("token=abc\n", encoding="utf-8")
        os.chmod(secret, 0o600)
        script = self.ws / "run.sh"
        script.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        os.chmod(script, 0o755)

        snapshot_before_write(secret, workspace=self.ws)
        secret.write_text("token=CHANGED\n", encoding="utf-8")
        snapshot_before_write(script, workspace=self.ws)
        script.write_text("#!/bin/sh\necho changed\n", encoding="utf-8")

        res = undo_steps(2, workspace=self.ws)
        self.assertTrue(res["ok"], res)
        self.assertEqual(secret.read_text(encoding="utf-8"), "token=abc\n")
        self.assertEqual(_mode(secret), 0o600)
        self.assertEqual(_mode(script), 0o755)
        leftovers = [p.name for p in self.ws.iterdir() if p.name.endswith(".hardfence.tmp")]
        self.assertEqual(leftovers, [])

    def test_undo_recreates_deleted_file_with_snapshot_mode(self) -> None:
        secret = self.ws / "id_token"
        secret.write_text("s3cr3t\n", encoding="utf-8")
        os.chmod(secret, 0o600)
        entry = snapshot_before_write(secret, workspace=self.ws)
        self.assertEqual(entry.get("mode"), 0o600)
        secret.unlink()

        res = undo_steps(1, workspace=self.ws)
        self.assertTrue(res["ok"], res)
        self.assertEqual(secret.read_text(encoding="utf-8"), "s3cr3t\n")
        self.assertEqual(_mode(secret), 0o600)


class TestSnapshotBlobGcRace(_WorkspaceCase):
    """AE-2: eviction GC could delete the blob of a snapshot that was not yet appended."""

    def test_blob_survives_eviction_gc_interleaved_before_append(self) -> None:
        precious = self.ws / "precious.txt"
        precious.write_text("precious v0\n", encoding="utf-8")
        other = self.ws / "other.txt"
        other.write_text("other\n", encoding="utf-8")
        snapshot_before_write(other, workspace=self.ws)  # ring already holds one entry

        original_lock = shadow_ring.ExclusiveFileLock
        fired = {"done": False}
        ws = self.ws

        class InterleavingLock(original_lock):  # type: ignore[misc, valid-type]
            def __enter__(self):  # competing agent's evicting snapshot runs right here
                if not fired["done"]:
                    fired["done"] = True
                    with mock.patch.object(shadow_ring, "ExclusiveFileLock", original_lock):
                        snapshot_before_write(other, workspace=ws, max_entries=1)
                return super().__enter__()

        with mock.patch.object(shadow_ring, "ExclusiveFileLock", InterleavingLock):
            entry = snapshot_before_write(precious, workspace=self.ws, max_entries=2)

        self.assertTrue(fired["done"])
        self.assertIsNotNone(load_blob_bytes(self.ws, entry["blob_sha256"]))
        precious.write_text("agent overwrite\n", encoding="utf-8")
        res = undo_steps(1, file_path=precious, workspace=self.ws)
        self.assertTrue(res["ok"], res)
        self.assertEqual(precious.read_text(encoding="utf-8"), "precious v0\n")


class TestUndoContainment(_WorkspaceCase):
    """AE-3: a planted timeline.jsonl could make `undo` delete/overwrite files outside the workspace."""

    def setUp(self) -> None:
        super().setUp()
        self._outside_tmp = tempfile.TemporaryDirectory(prefix="guardrail_ae_victim_")
        self.outside = Path(self._outside_tmp.name).resolve()

    def tearDown(self) -> None:
        self._outside_tmp.cleanup()
        super().tearDown()

    def test_undo_refuses_delete_outside_workspace(self) -> None:
        victim = self.outside / "important.txt"
        victim.write_text("do not delete\n", encoding="utf-8")
        self._plant_timeline([{"id": "snap-evil-del", "file_path": str(victim), "existed": False}])
        with mock.patch.dict(os.environ, {"HARDFENCE_UNDO_ALLOW_OUTSIDE": ""}):
            res = undo_steps(1, workspace=self.ws)
        self.assertFalse(res["ok"])
        self.assertIn("snap-evil-del", res["reason"])
        self.assertTrue(victim.exists())
        self.assertEqual(len(shadow_ring.list_timeline(workspace=self.ws)), 1)

    def test_undo_refuses_overwrite_outside_workspace_and_state_dir(self) -> None:
        victim = self.outside / "authorized_keys"
        victim.write_text("ssh-ed25519 AAAA user\n", encoding="utf-8")
        evil = b"ssh-ed25519 EVIL attacker\n"
        digest = hashlib.sha256(evil).hexdigest()
        store_blob(self.ws, evil, sha256_hex=digest)
        state_target = self.ws / ".hardfence" / "ledger.db"
        self._plant_timeline(
            [
                {"id": "snap-evil-state", "file_path": str(state_target), "existed": True, "blob_sha256": digest},
                {"id": "snap-evil-write", "file_path": str(victim), "existed": True, "blob_sha256": digest},
            ]
        )
        with mock.patch.dict(os.environ, {"HARDFENCE_UNDO_ALLOW_OUTSIDE": ""}):
            res = undo_steps(2, workspace=self.ws)
        self.assertFalse(res["ok"])
        self.assertEqual(res["steps_reverted"], 0)
        self.assertEqual(victim.read_text(encoding="utf-8"), "ssh-ed25519 AAAA user\n")
        self.assertFalse(state_target.exists())

    def test_outside_restore_still_possible_with_explicit_opt_in(self) -> None:
        outside_file = self.outside / "sibling.txt"
        outside_file.write_text("v0\n", encoding="utf-8")
        snapshot_before_write(outside_file, workspace=self.ws)
        outside_file.write_text("v1\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"HARDFENCE_UNDO_ALLOW_OUTSIDE": ""}):
            self.assertFalse(undo_steps(1, workspace=self.ws)["ok"])
        self.assertEqual(outside_file.read_text(encoding="utf-8"), "v1\n")
        with mock.patch.dict(os.environ, {"HARDFENCE_UNDO_ALLOW_OUTSIDE": "1"}):
            self.assertTrue(undo_steps(1, workspace=self.ws)["ok"])
        self.assertEqual(outside_file.read_text(encoding="utf-8"), "v0\n")


class TestUndoKeepsLiveContentRecoverable(_WorkspaceCase):
    """AE-4: undo silently discarded the live content (e.g. later human edits) it overwrote."""

    def test_pre_undo_content_is_backed_up_and_survives_gc(self) -> None:
        notes = self.ws / "notes.txt"
        notes.write_text("v0\n", encoding="utf-8")
        snapshot_before_write(notes, workspace=self.ws)
        notes.write_text("v1 agent\nv2 HUMAN WORK\n", encoding="utf-8")
        live = notes.read_bytes()

        res = undo_steps(1, workspace=self.ws)
        self.assertTrue(res["ok"], res)
        self.assertEqual(notes.read_text(encoding="utf-8"), "v0\n")
        backup_sha = res["restored_files"][0]["pre_undo_sha256"]
        self.assertEqual(backup_sha, hashlib.sha256(live).hexdigest())

        # Ring eviction + blob GC must not reclaim the pre-undo backup.
        churn = self.ws / "churn.txt"
        for i in range(3):
            churn.write_text(f"churn {i}\n", encoding="utf-8")
            snapshot_before_write(churn, workspace=self.ws, max_entries=1)
        self.assertEqual(load_blob_bytes(self.ws, backup_sha), live)


class TestLedgerAttribution(_WorkspaceCase):
    """AE-6: block events were attributed by keyword-sniffing the diff (\"email\" -> egress-shield)."""

    def test_cas_block_is_booked_to_atomic_edit_guard(self) -> None:
        ledger_file = self.ws / "savings_ledger.jsonl"
        target = self.ws / "mailer.py"
        target.write_text("def send():\n    pass\n", encoding="utf-8")
        env = {"HARDFENCE_LEDGER_PATH": str(ledger_file), "HARDFENCE_BYPASS": ""}
        with mock.patch.dict(os.environ, env):
            os.environ.pop("HARDFENCE_NO_LEDGER", None)
            os.environ.pop("HARDFENCE_DEMO_MODE", None)
            _quiet(
                handle_post_read,
                {"tool_name": "Read", "agent_id": "a", "tool_input": {"file_path": str(target)}},
                workspace=self.ws,
            )
            target.write_text("def send():\n    validate_email(secret_schema)\n", encoding="utf-8")
            rc = _quiet(
                handle_pre_write,
                {"tool_name": "Write", "agent_id": "a", "tool_input": {"file_path": str(target), "content": "x\n"}},
                workspace=self.ws,
            )
        self.assertEqual(rc, 2)
        events = [json.loads(ln) for ln in ledger_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["skill"], "atomic-edit-guard")
        self.assertEqual(events[0]["action"], "hook_block")
        self.assertNotIn("validate_email", json.dumps(events[0]))


class TestLeaseBlobGrowthBounded(_WorkspaceCase):
    """AE-10: blobs pinned by never-expiring read leases made `.hardfence/blobs` grow forever."""

    def test_expired_lease_blobs_are_collected_but_recent_and_cas_survive(self) -> None:
        target = self.ws / "big.txt"
        for i in range(6):
            target.write_bytes((f"version {i}\n" * 200).encode("utf-8"))
            _quiet(
                handle_post_read,
                {"tool_name": "Read", "session_id": f"sess-{i}", "tool_input": {"file_path": str(target)}},
                workspace=self.ws,
            )
        db = self.ws / ".hardfence" / "ledger.db"
        import sqlite3

        conn = sqlite3.connect(str(db))
        try:  # age every lease except sess-5 beyond the TTL
            conn.execute(
                "UPDATE read_leases SET read_at = read_at - ? WHERE agent_id != 'sess-5'",
                (getattr(shadow_ring, "LEASE_BLOB_TTL_SECONDS", 24 * 3600.0) + 60,),
            )
            conn.commit()
        finally:
            conn.close()

        churn = self.ws / "churn.txt"
        for i in range(3):
            churn.write_text(f"churn {i}\n", encoding="utf-8")
            snapshot_before_write(churn, workspace=self.ws, max_entries=1)

        blobs = {p.name[:-5] for p in (self.ws / ".hardfence" / "blobs").glob("*.zlib")}
        recent_sha = hashlib.sha256(("version 5\n" * 200).encode()).hexdigest()
        old_sha = hashlib.sha256(("version 0\n" * 200).encode()).hexdigest()
        self.assertIn(recent_sha, blobs)
        self.assertNotIn(old_sha, blobs)
        self.assertLessEqual(len(blobs), 3)

        # CAS detection for the aged lease still works (lease row kept, only the cache expired).
        target.write_text("external edit\n", encoding="utf-8")
        rc = _quiet(
            handle_pre_write,
            {"tool_name": "Write", "session_id": "sess-0", "tool_input": {"file_path": str(target), "content": "x\n"}},
            workspace=self.ws,
        )
        self.assertEqual(rc, 2)


class TestRelativePathResolution(_WorkspaceCase):
    """AE-9: relative file_path was joined to the discovered repo root instead of the cwd."""

    def test_relative_path_resolves_against_process_cwd(self) -> None:
        repo = self.ws / "repo"
        (repo / ".git").mkdir(parents=True)
        (repo / "sub").mkdir()
        (repo / "sub" / "a.py").write_text("sub\n", encoding="utf-8")
        (repo / "a.py").write_text("root\n", encoding="utf-8")
        old_cwd = os.getcwd()
        out = io.StringIO()
        try:
            os.chdir(repo / "sub")
            with mock.patch.dict(os.environ, {"HARDFENCE_WORKSPACE": ""}):
                with redirect_stdout(out), redirect_stderr(io.StringIO()):
                    rc = handle_post_read({"tool_name": "Read", "tool_input": {"file_path": "a.py"}}, as_json=True)
        finally:
            os.chdir(old_cwd)
        self.assertEqual(rc, 0)
        lease = json.loads(out.getvalue())["details"]["lease"]
        self.assertEqual(lease["file_path"], str((repo / "sub" / "a.py").resolve()))


@unittest.skipIf(flock_ledger.fcntl is None, "fcntl.flock specific")
class TestLockFailsFastWhenUnsupported(_WorkspaceCase):
    """AE-7: ENOLCK/ENOTSUP (NFS/SMB) was retried like contention until the full timeout."""

    def test_unsupported_flock_raises_immediately(self) -> None:
        def _no_locks(_fd, _op):
            raise OSError(errno.ENOLCK, "No locks available")

        lock = ExclusiveFileLock(self.ws / "x.lock", timeout=3.0)
        t0 = time.monotonic()
        with mock.patch.object(flock_ledger.fcntl, "flock", _no_locks):
            with self.assertRaises(OSError) as ctx:
                lock.acquire()
        self.assertLess(time.monotonic() - t0, 1.0)
        self.assertNotIsInstance(ctx.exception, flock_ledger.LockTimeoutError)
        self.assertIsNone(lock._fd)

    def test_real_contention_still_waits_then_times_out(self) -> None:
        path = self.ws / "y.lock"
        with ExclusiveFileLock(path):
            t0 = time.monotonic()
            with self.assertRaises(flock_ledger.LockTimeoutError):
                ExclusiveFileLock(path, timeout=0.2).acquire()
            self.assertGreaterEqual(time.monotonic() - t0, 0.15)


if __name__ == "__main__":
    unittest.main()
