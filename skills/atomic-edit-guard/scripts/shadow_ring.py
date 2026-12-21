"""Git-free, zero-deadlock content-addressed micro-snapshot ring buffer."""

from __future__ import annotations

import json
import os
import stat
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Union

from scripts.flock_ledger import (
    HARDFENCE_DIR_NAME,
    BLOBS_DIR_NAME,
    ExclusiveFileLock,
    LeaseLedger,
    compute_bytes_sha256,
    guardrail_dir,
    load_blob_bytes,
    normalize_file_path,
    resolve_workspace,
    store_blob,
)

TIMELINE_FILE_NAME = "timeline.jsonl"
RING_LOCK_NAME = "ring.lock"
DEFAULT_MAX_ENTRIES = 100
UNDO_ALLOW_OUTSIDE_ENV = "HARDFENCE_UNDO_ALLOW_OUTSIDE"
UNDO_BACKUPS_FILE_NAME = "undo_backups.jsonl"
# Read leases never expire, so pinning every leased blob forever grew blobs/ without bound
# (one full compressed copy per file version ever read). Only recent leases pin blobs.
LEASE_BLOB_TTL_SECONDS = 24 * 3600.0


def _timeline_path(workspace: Path) -> Path:
    return guardrail_dir(workspace) / TIMELINE_FILE_NAME


def _ring_lock_path(workspace: Path) -> Path:
    return guardrail_dir(workspace) / RING_LOCK_NAME


def _read_timeline_unlocked(timeline_file: Path) -> List[Dict[str, Any]]:
    if not timeline_file.is_file():
        return []
    entries: List[Dict[str, Any]] = []
    with timeline_file.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            raw = line.strip()
            if not raw:
                continue
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    entries.append(parsed)
            except json.JSONDecodeError:
                continue
    return entries


def _write_timeline_unlocked(timeline_file: Path, entries: List[Dict[str, Any]]) -> None:
    timeline_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = timeline_file.parent / f".{TIMELINE_FILE_NAME}.{os.getpid()}.{time.time_ns()}.tmp"
    try:
        with tmp.open("w", encoding="utf-8", errors="replace") as fh:
            for item in entries:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
        os.replace(str(tmp), str(timeline_file))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _gc_orphan_blobs(workspace: Path, kept_entries: List[Dict[str, Any]]) -> int:
    """Remove unreferenced zlib blobs after ring eviction, preserving active leases."""
    referenced: Set[str] = {
        str(e["blob_sha256"])
        for e in kept_entries
        if e.get("blob_sha256")
    }
    referenced |= {
        str(e["blob_sha256"])
        for e in _read_timeline_unlocked(guardrail_dir(workspace) / UNDO_BACKUPS_FILE_NAME)
        if e.get("blob_sha256")
    }
    try:
        ledger = LeaseLedger(workspace)
        referenced |= ledger.active_blob_hashes(max_age_seconds=LEASE_BLOB_TTL_SECONDS)
    except Exception:
        pass

    blobs_dir = guardrail_dir(workspace) / BLOBS_DIR_NAME
    if not blobs_dir.is_dir():
        return 0
    removed = 0
    for item in blobs_dir.iterdir():
        if not item.is_file() or not item.name.endswith(".zlib"):
            continue
        digest = item.name[:-5]
        if digest not in referenced:
            try:
                item.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def _safe_rel_path(norm_path: str, workspace: Path) -> str:
    try:
        return str(Path(norm_path).relative_to(workspace))
    except ValueError:
        return norm_path


def _default_file_mode() -> int:
    current = os.umask(0)
    os.umask(current)
    return 0o666 & ~current


def _atomic_write_bytes(target: Path, data: bytes, fallback_mode: Optional[int] = None) -> None:
    """Temp file in the same dir + fsync + os.replace, keeping the target's permission bits.

    The temp file is created 0600 so restored content is never briefly exposed with
    wider permissions; the final mode is the existing target's mode, else the
    snapshot-time mode (``fallback_mode``), else the process default (0666 & ~umask).
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    mode: Optional[int] = None
    try:
        st = os.stat(str(target))
        if stat.S_ISREG(st.st_mode):
            mode = stat.S_IMODE(st.st_mode)
    except OSError:
        mode = None
    if mode is None:
        valid = isinstance(fallback_mode, int) and not isinstance(fallback_mode, bool)
        # Snapshot-time mode comes from timeline.jsonl (plain data): plain rwx bits only.
        mode = (int(fallback_mode) & 0o777) if valid else _default_file_mode()
    tmp = target.parent / f".{target.name}.{os.getpid()}.{time.time_ns()}.hardfence.tmp"
    try:
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(str(tmp), mode)
        os.replace(str(tmp), str(target))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _undo_allow_outside() -> bool:
    val = os.environ.get(UNDO_ALLOW_OUTSIDE_ENV, "").strip().lower()
    return val in {"1", "true", "yes", "on"}


def _restore_target_allowed(target: Path, workspace: Path) -> bool:
    """Undo may only touch files inside the workspace, never its `.hardfence/` state.

    timeline.jsonl is plain data inside the (possibly cloned/untrusted) workspace, so a
    planted entry must not be able to overwrite or delete arbitrary files on undo.
    """
    try:
        rel = target.relative_to(workspace)
    except ValueError:
        return _undo_allow_outside()
    if not rel.parts or rel.parts[0] == HARDFENCE_DIR_NAME:
        return False
    return True


def snapshot_before_write(
    file_path: Union[str, Path],
    agent_id: str = "default-agent",
    reason: str = "",
    workspace: Optional[Union[str, Path]] = None,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> Dict[str, Any]:
    """Capture a zlib content-addressed pre-write snapshot without touching Git."""
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    norm_path = normalize_file_path(file_path)
    target = Path(norm_path)

    timeline_file = _timeline_path(ws)
    limit = max(1, int(max_entries))

    # Read + store the blob while holding the ring lock: blob GC also runs under this
    # lock, so it can no longer delete a blob whose timeline entry is not yet appended.
    with ExclusiveFileLock(_ring_lock_path(ws)):
        existed = target.is_file()
        blob_sha256: Optional[str] = None
        size_bytes = 0
        file_mode: Optional[int] = None
        if existed:
            raw_bytes = target.read_bytes()
            size_bytes = len(raw_bytes)
            blob_sha256 = compute_bytes_sha256(raw_bytes)
            store_blob(ws, raw_bytes, sha256_hex=blob_sha256)
            try:
                file_mode = stat.S_IMODE(target.stat().st_mode)
            except OSError:
                file_mode = None

        now = time.time()
        iso_time = datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        snap_id = f"snap-{int(now * 1000)}-{(blob_sha256 or 'newfile')[:8]}"

        entry: Dict[str, Any] = {
            "id": snap_id,
            "timestamp": now,
            "iso_time": iso_time,
            "file_path": norm_path,
            "rel_path": _safe_rel_path(norm_path, ws),
            "agent_id": agent_id,
            "reason": reason,
            "existed": existed,
            "blob_sha256": blob_sha256,
            "size_bytes": size_bytes,
        }
        if file_mode is not None:
            entry["mode"] = file_mode

        entries = _read_timeline_unlocked(timeline_file)
        entries.append(entry)
        evicted = False
        if len(entries) > limit:
            entries = entries[-limit:]
            evicted = True
        _write_timeline_unlocked(timeline_file, entries)
        if evicted:
            _gc_orphan_blobs(ws, entries)

    return entry


def list_timeline(
    limit: int = 20,
    workspace: Optional[Union[str, Path]] = None,
    file_path: Optional[Union[str, Path]] = None,
) -> List[Dict[str, Any]]:
    """Return recent AI micro-snapshots, newest first."""
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    timeline_file = _timeline_path(ws)
    filter_norm = normalize_file_path(file_path) if file_path is not None else None

    with ExclusiveFileLock(_ring_lock_path(ws)):
        entries = _read_timeline_unlocked(timeline_file)

    if filter_norm is not None:
        entries = [e for e in entries if e.get("file_path") == filter_norm]

    entries.reverse()
    if limit > 0:
        return entries[:limit]
    return entries


def undo_steps(
    steps: int = 1,
    file_path: Optional[Union[str, Path]] = None,
    workspace: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Losslessly roll back the latest N snapshots without touching Git index."""
    t0 = time.perf_counter()
    count = max(1, int(steps))
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    timeline_file = _timeline_path(ws)
    filter_norm = normalize_file_path(file_path) if file_path is not None else None

    with ExclusiveFileLock(_ring_lock_path(ws)):
        entries = _read_timeline_unlocked(timeline_file)
        if not entries:
            return {
                "ok": False,
                "reason": "Timeline is empty; nothing to undo.",
                "steps_requested": count,
                "steps_reverted": 0,
                "restored_files": [],
                "entries": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

        selected_indices: List[int] = []
        for idx in range(len(entries) - 1, -1, -1):
            item = entries[idx]
            if filter_norm is not None and item.get("file_path") != filter_norm:
                continue
            selected_indices.append(idx)
            if len(selected_indices) >= count:
                break

        if not selected_indices:
            return {
                "ok": False,
                "reason": f"No snapshots found matching {filter_norm}.",
                "steps_requested": count,
                "steps_reverted": 0,
                "restored_files": [],
                "entries": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

        # Apply snapshots in reverse chronological order (newest -> oldest).
        # Because each entry holds the exact pre-write content of that edit,
        # applying them newest-to-oldest leaves each touched file in the exact
        # state prior to the oldest reverted edit.
        reverted_entries: List[Dict[str, Any]] = []
        reverted_set: Set[int] = set()
        restored_files_map: Dict[str, Dict[str, Any]] = {}
        missing_blobs: List[str] = []
        refused: List[str] = []
        failed: List[str] = []
        backups: List[Dict[str, Any]] = []
        backed_up: Dict[str, Optional[str]] = {}
        ws_resolved = ws.resolve()

        for idx in selected_indices:
            snap = entries[idx]
            snap_id = str(snap.get("id", "unknown"))
            raw_path = snap.get("file_path")
            if not raw_path:
                refused.append(snap_id)
                continue
            target_path = Path(normalize_file_path(str(raw_path)))
            if not _restore_target_allowed(target_path, ws_resolved):
                refused.append(snap_id)
                continue
            existed = bool(snap.get("existed", True))
            blob_sha = snap.get("blob_sha256")

            data: Optional[bytes] = None
            if existed:
                data = load_blob_bytes(ws, str(blob_sha) if blob_sha else None)
                if data is None:
                    missing_blobs.append(snap_id)
                    continue

            try:
                # Keep the live content (which may include human edits made after the
                # snapshot) recoverable before overwriting/deleting it.
                key = str(target_path)
                if key not in backed_up:
                    backed_up[key] = None
                    if target_path.is_file():
                        live = target_path.read_bytes()
                        live_sha = compute_bytes_sha256(live)
                        store_blob(ws, live, sha256_hex=live_sha)
                        backed_up[key] = live_sha
                        backups.append(
                            {
                                "timestamp": time.time(),
                                "file_path": key,
                                "blob_sha256": live_sha,
                                "size_bytes": len(live),
                                "undone_snapshot_id": snap_id,
                            }
                        )
                if not existed:
                    if target_path.is_file() or target_path.is_symlink():
                        target_path.unlink()
                    elif target_path.exists():
                        raise IsADirectoryError(str(target_path))
                    action = "deleted_new_file"
                else:
                    _atomic_write_bytes(target_path, data or b"", fallback_mode=snap.get("mode"))
                    action = "restored"
            except OSError:
                failed.append(snap_id)
                continue

            reverted_entries.append(snap)
            reverted_set.add(idx)
            restored_files_map[str(target_path)] = {
                "file_path": str(target_path),
                "rel_path": snap.get("rel_path", str(target_path)),
                "action": action,
                "restored_sha256": blob_sha,
                "size_bytes": snap.get("size_bytes", 0),
                "snapshot_id": snap.get("id"),
                "pre_undo_sha256": backed_up.get(str(target_path)),
            }

        if backups:
            backups_file = guardrail_dir(ws) / UNDO_BACKUPS_FILE_NAME
            kept = (_read_timeline_unlocked(backups_file) + backups)[-max(1, DEFAULT_MAX_ENTRIES):]
            _write_timeline_unlocked(backups_file, kept)

        remaining = [e for i, e in enumerate(entries) if i not in reverted_set]
        _write_timeline_unlocked(timeline_file, remaining)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    ok = len(reverted_entries) > 0 and not missing_blobs and not refused and not failed
    problems: List[str] = []
    if missing_blobs:
        problems.append(f"Missing blob payloads for snapshots: {', '.join(missing_blobs)}")
    if refused:
        problems.append(
            "Refused to restore outside the workspace or into its .hardfence state "
            f"(set {UNDO_ALLOW_OUTSIDE_ENV}=1 to allow outside paths): {', '.join(refused)}"
        )
    if failed:
        problems.append(f"I/O error while restoring snapshots: {', '.join(failed)}")
    reason = "; ".join(problems)

    return {
        "ok": ok,
        "reason": reason,
        "steps_requested": count,
        "steps_reverted": len(reverted_entries),
        "remaining_snapshots": len(remaining),
        "restored_files": list(restored_files_map.values()),
        "entries": reverted_entries,
        "elapsed_ms": elapsed_ms,
    }
