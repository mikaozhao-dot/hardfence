"""Persistent local savings & interception ledger (`~/.hardfence/savings_ledger.jsonl`).

Zero external dependencies, zero network imports, privacy-safe by default.
Every real hook interception or MCP folding turn appends one compact JSONL event
so `hardfence stats` (and the desktop dashboard) can report cumulative
tokens & estimated USD saved.

Ledger schema (one JSON object per line, UTF-8, newline-terminated)
-------------------------------------------------------------------
    v              int    schema version (1). Absent on events written by
                          <= 1.1.8; such legacy lines have the same fields and
                          are read as version 1. Readers MUST ignore unknown keys.
    ts             float  UNIX epoch seconds (UTC) when the event was recorded
    iso            str    same instant, "YYYY-MM-DDTHH:MM:SSZ"
    skill          str    engine slug, e.g. "egress-shield" (<= 64 chars)
    action         str    e.g. "hook_block", "schema_fold" (<= 64 chars)
    tokens_saved   int    >= 0, estimated tokens kept out of the model context
    bytes_saved    int    >= 0
    est_usd_saved  float  >= 0, tokens_saved priced at the rate used when written
    note           str    one-line human description (<= 160 chars, may contain paths)

Durability guarantees (1.2.0+)
------------------------------
* Appends are a single O_APPEND write of the whole line, serialized between
  cooperating writers with an advisory lock (best effort, bounded wait).
* If a previous writer was killed mid-line (torn tail), the next append starts
  on a fresh line, so a crash can never corrupt the *following* event.
* Readers never raise on bad data: malformed lines are skipped, wrong field
  types are coerced, and an event glued onto a torn line is recovered.
* The ledger is created with 0600 permissions (notes can contain local paths).
"""

from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from core.ansi_ui import Colors, format_kv_row, paint, progress_bar, render_box

try:  # POSIX advisory locking.
    import fcntl as _fcntl
except ImportError:  # pragma: no cover - Windows
    _fcntl = None  # type: ignore[assignment]

if os.name == "nt":
    import msvcrt

# Windows byte-range locks also block readers. Lock a byte far beyond EOF
# so the dashboard can read the actual events while a writer holds the lock.
_WINDOWS_LOCK_POSITION = 1 << 60

SCHEMA_VERSION = 1

# Conservative blended input token rate ($ per 1M tokens) used for savings estimate
DEFAULT_BLENDED_USD_PER_1M = 3.00

_MAX_SKILL = 64
_MAX_ACTION = 64
_MAX_NOTE = 160
# A single event is tiny; anything beyond this is not a ledger line we wrote.
_MAX_LINE_BYTES = 64 * 1024
# Absurd per-event values are clamped on read so one bad line cannot dominate totals.
_MAX_TOKENS_PER_EVENT = 10**12
_LOCK_WAIT_S = 0.25


def get_ledger_path(home: Optional[Path] = None) -> Path:
    env_override = os.environ.get("HARDFENCE_LEDGER_PATH", "").strip()
    if env_override:
        return Path(env_override).expanduser()
    base = Path(os.environ.get("HARDFENCE_HOME", (home or Path.home()) / ".hardfence"))
    return base.expanduser() / "savings_ledger.jsonl"


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------

def _try_lock(fd: int) -> bool:
    """Take an exclusive advisory lock, waiting at most _LOCK_WAIT_S. Never blocks forever."""
    if _fcntl is None and os.name != "nt":
        return False
    deadline = time.monotonic() + _LOCK_WAIT_S
    while True:
        try:
            if os.name == "nt":
                os.lseek(fd, _WINDOWS_LOCK_POSITION, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                _fcntl.flock(fd, _fcntl.LOCK_EX | _fcntl.LOCK_NB)
            return True
        except OSError:
            if time.monotonic() >= deadline:
                if os.name == "nt":
                    raise
                return False  # POSIX still has atomic O_APPEND.
            time.sleep(0.005)


def _append_line(path: Path, data: bytes) -> None:
    if not path.parent.exists():
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_BINARY", 0)
    readable = True
    try:
        fd = os.open(str(path), flags, 0o600)
    except PermissionError:
        fd = os.open(str(path), (flags & ~os.O_RDWR) | os.O_WRONLY, 0o600)
        readable = False
    try:
        locked = _try_lock(fd)
        try:
            size = os.fstat(fd).st_size
            if size > 0 and not readable:
                data = b"\n" + data
            if size > 0 and readable:
                # Heal a torn tail left by a writer killed mid-line.
                os.lseek(fd, size - 1, os.SEEK_SET)
                if os.read(fd, 1) != b"\n":
                    data = b"\n" + data
            if os.name == "nt":
                os.lseek(fd, 0, os.SEEK_END)
            view = memoryview(data)
            while view:
                written = os.write(fd, view)
                if written <= 0:  # pragma: no cover - defensive
                    raise OSError("short write to savings ledger")
                view = view[written:]
        finally:
            if locked:
                try:
                    if os.name == "nt":
                        os.lseek(fd, _WINDOWS_LOCK_POSITION, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                    else:
                        _fcntl.flock(fd, _fcntl.LOCK_UN)
                except OSError:
                    pass
    finally:
        os.close(fd)


def record_saving_event(
    skill: str,
    action: str,
    tokens_saved: int = 0,
    bytes_saved: int = 0,
    usd_per_1m: float = DEFAULT_BLENDED_USD_PER_1M,
    note: str = "",
    ledger_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Append a real savings/guard event to the local JSONL ledger (fail-silent)."""
    tok = max(0, _to_int(tokens_saved))
    rate = _to_float(usd_per_1m)
    rate = rate if rate is not None and rate >= 0 else DEFAULT_BLENDED_USD_PER_1M
    est_usd = round((tok / 1_000_000.0) * rate, 6)
    now = time.time()
    event: Dict[str, Any] = {
        "v": SCHEMA_VERSION,
        "ts": now,
        "iso": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skill": _one_line(skill)[:_MAX_SKILL],
        "action": _one_line(action)[:_MAX_ACTION],
        "tokens_saved": tok,
        "bytes_saved": max(0, _to_int(bytes_saved)),
        "est_usd_saved": est_usd,
        "note": _one_line(note)[:_MAX_NOTE],
    }
    try:
        path = ledger_path or get_ledger_path()
        line = json.dumps(event, ensure_ascii=False) + "\n"
        _append_line(Path(path), line.encode("utf-8", errors="replace"))
    except Exception:
        pass
    return event


# ---------------------------------------------------------------------------
# Reading (never raises on bad data)
# ---------------------------------------------------------------------------

def _one_line(value: Any) -> str:
    if value is None:
        return ""
    text = value if isinstance(value, str) else str(value)
    return " ".join(text.split()) if ("\n" in text or "\r" in text or "\t" in text) else text


def _to_float(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        out = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return out if math.isfinite(out) else None


def _to_int(value: Any) -> int:
    if isinstance(value, bool) or value is None:
        return 0
    if isinstance(value, int):
        return value
    as_float = _to_float(value)
    if as_float is None:
        return 0
    try:
        return int(as_float)
    except (OverflowError, ValueError):
        return 0


def _iso_to_ts(value: Any) -> Optional[float]:
    if not isinstance(value, str) or not value:
        return None
    try:
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def normalize_event(raw: Any) -> Optional[Dict[str, Any]]:
    """Return a copy with every documented field present and correctly typed, or None."""
    if not isinstance(raw, dict):
        return None
    ev = dict(raw)
    ts = _to_float(raw.get("ts"))
    if ts is None or ts < 0:
        ts = _iso_to_ts(raw.get("iso"))
    ev["ts"] = ts if ts is not None and ts >= 0 else 0.0
    ev["v"] = _to_int(raw.get("v")) or SCHEMA_VERSION
    ev["skill"] = _one_line(raw.get("skill"))[:_MAX_SKILL] or "unknown"
    ev["action"] = _one_line(raw.get("action"))[:_MAX_ACTION]
    ev["tokens_saved"] = min(max(0, _to_int(raw.get("tokens_saved"))), _MAX_TOKENS_PER_EVENT)
    ev["bytes_saved"] = min(max(0, _to_int(raw.get("bytes_saved"))), _MAX_TOKENS_PER_EVENT * 8)
    usd = _to_float(raw.get("est_usd_saved"))
    ev["est_usd_saved"] = usd if usd is not None and usd >= 0 else 0.0
    ev["note"] = _one_line(raw.get("note"))[:_MAX_NOTE]
    if not isinstance(ev.get("iso"), str):
        ev["iso"] = ""
    return ev


_DECODER = json.JSONDecoder()


def _parse_line(line: str) -> Optional[Dict[str, Any]]:
    try:
        return normalize_event(json.loads(line))
    except (ValueError, RecursionError):
        pass
    # Recovery: a writer killed mid-line (or an old writer without torn-tail
    # healing) can leave "<partial>{...valid event...}" on one line.
    idx = line.rfind("{", 1)
    while idx > 0:
        try:
            obj, end = _DECODER.raw_decode(line, idx)
            if not line[end:].strip():
                return normalize_event(obj)
        except (ValueError, RecursionError):
            pass
        idx = line.rfind("{", 0, idx)
    return None


def iter_ledger_events(
    days: Optional[int] = None,
    ledger_path: Optional[Path] = None,
    now: Optional[float] = None,
) -> Iterator[Dict[str, Any]]:
    """Stream normalized events (constant memory). Silently skips unreadable lines."""
    path = Path(ledger_path) if ledger_path else get_ledger_path()
    try:
        if not path.is_file():
            return
    except OSError:
        return
    ref = time.time() if now is None else now
    cutoff = (ref - days * 86400.0) if (days is not None and days > 0) else None
    try:
        with path.open("rb") as fh:
            for raw in fh:
                if len(raw) > _MAX_LINE_BYTES:
                    continue
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                ev = _parse_line(line)
                if ev is None:
                    continue
                if cutoff is not None and ev["ts"] < cutoff:
                    continue
                yield ev
    except OSError:
        return


def load_ledger_events(
    days: Optional[int] = None,
    ledger_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    return list(iter_ledger_events(days=days, ledger_path=ledger_path))


def is_interception(action: str) -> bool:
    act = action or ""
    return "block" in act or "intercept" in act or "prevent" in act


def summarize_savings(
    days: Optional[int] = 30,
    ledger_path: Optional[Path] = None,
) -> Dict[str, Any]:
    by_skill: Dict[str, Dict[str, Any]] = {}
    total_events = 0
    total_tokens = 0
    total_bytes = 0
    total_usd = 0.0
    total_blocks = 0

    for ev in iter_ledger_events(days=days, ledger_path=ledger_path):
        sk = ev["skill"]
        tok = ev["tokens_saved"]
        byt = ev["bytes_saved"]
        usd = ev["est_usd_saved"]

        total_events += 1
        total_tokens += tok
        total_bytes += byt
        total_usd += usd
        if is_interception(ev["action"]):
            total_blocks += 1

        bucket = by_skill.setdefault(
            sk,
            {"events": 0, "tokens_saved": 0, "bytes_saved": 0, "est_usd_saved": 0.0},
        )
        bucket["events"] += 1
        bucket["tokens_saved"] += tok
        bucket["bytes_saved"] += byt
        bucket["est_usd_saved"] = round(bucket["est_usd_saved"] + usd, 4)

    return {
        "window_days": days,
        "ledger_path": str(ledger_path or get_ledger_path()),
        "total_events": total_events,
        "total_hard_blocks": total_blocks,
        "total_tokens_saved": total_tokens,
        "total_bytes_saved": total_bytes,
        "total_est_usd_saved": round(total_usd, 4),
        "by_skill": by_skill,
    }


def archive_ledger(ledger_path: Optional[Path] = None) -> Optional[Path]:
    """Move the ledger aside (never delete user data). Returns the archive path or None."""
    path = Path(ledger_path) if ledger_path else get_ledger_path()
    if not path.exists():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = path.with_name(f"{path.name}.{stamp}.bak")
    n = 1
    while True:
        try:
            os.close(os.open(target, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600))
            break
        except FileExistsError:
            target = path.with_name(f"{path.name}.{stamp}-{n}.bak")
            n += 1
    try:
        os.replace(path, target)
    except FileNotFoundError:
        target.unlink(missing_ok=True)
        return None
    except OSError:
        target.unlink(missing_ok=True)
        raise
    return target


def _fmt_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def render_stats_box(summary: Dict[str, Any]) -> str:
    days = summary.get("window_days")
    win_label = f"LAST {days}D" if days else "ALL TIME"
    tot_ev = int(summary["total_events"])
    tot_blk = int(summary["total_hard_blocks"])
    tot_tok = int(summary["total_tokens_saved"])
    tot_usd = float(summary["total_est_usd_saved"])

    sec1 = [
        format_kv_row(
            ("Real Guard Events", paint(str(tot_ev), Colors.BOLD, Colors.CYAN)),
            ("Hard Blocks (Exit 2)", paint(str(tot_blk), Colors.BOLD, Colors.BRIGHT_YELLOW)),
            col_split=36,
        ),
        format_kv_row(
            ("Real Tokens Saved", paint(_fmt_tokens(tot_tok), Colors.BOLD, Colors.BRIGHT_GREEN)),
            ("Est. USD Saved (@$3/1M)", paint(f"${tot_usd:.2f}", Colors.BOLD, Colors.BRIGHT_GREEN)),
            col_split=36,
        ),
    ]

    by_skill = summary.get("by_skill") or {}
    sec2: List[str] = []
    if not by_skill:
        sec2.append(paint("No live guard events recorded yet in this window.", Colors.DIM))
        sec2.append("Hooks record automatically when Claude Code / Cursor / Codex triggers them,")
        sec2.append("or when `hardfence mcp-diet proxy` serves folded MCP calls.")
    else:
        sec2.append(paint("BREAKDOWN BY GUARDRAIL (LIVE RECORDED EVENTS)", Colors.BOLD, Colors.WHITE))
        ranked = sorted(by_skill.items(), key=lambda kv: (-kv[1]["tokens_saved"], -kv[1]["events"]))
        for sk, info in ranked:
            tok_str = _fmt_tokens(int(info["tokens_saved"]))
            usd_str = f"${float(info['est_usd_saved']):.2f}"
            ratio = (info["tokens_saved"] / tot_tok) if tot_tok > 0 else 0.0
            bar = progress_bar(ratio, width=14)
            sec2.append(
                f"  {sk:<18} {paint(bar, Colors.BRIGHT_GREEN)}  "
                f"{info['events']:>3} hits · {tok_str:>7} tok · {paint(usd_str, Colors.BRIGHT_GREEN)}"
            )

    sec3 = [
        f"Ledger: {paint(summary['ledger_path'], Colors.DIM)}",
        paint("Note: Counts ONLY real runtime guard triggers (demos never pollute stats).", Colors.DIM),
    ]

    return render_box(
        title=paint("HARDFENCE // LIVE SAVINGS LEDGER", Colors.BOLD, Colors.BRIGHT_CYAN),
        subtitle=paint(f"{win_label} · 0-NET", Colors.DIM),
        sections=[sec1, sec2, sec3],
        width=80,
    )
