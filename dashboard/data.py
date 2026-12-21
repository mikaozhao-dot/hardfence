"""Pure view-model builder for the dashboard: ledger events in, JSON-ready dict out.

No I/O besides streaming the ledger file, no global state, no network.
Every string that may contain a local path is masked unless the caller asks
for full paths explicitly.
"""

from __future__ import annotations

import heapq
import os
import re
import time
from datetime import date, datetime, timedelta, tzinfo
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from core.path_mask import mask_email, mask_path
from core.savings_ledger import (
    DEFAULT_BLENDED_USD_PER_1M,
    get_ledger_path,
    is_interception,
    iter_ledger_events,
)

# Friendly, non-technical names. Slugs are the ledger's "skill" field.
ENGINES: Tuple[Dict[str, str], ...] = (
    {
        "slug": "token-autopsy",
        "name": "Oversized File Blocker",
        "blurb": "Keeps huge files such as lockfiles, minified code and giant images out of the AI's memory.",
    },
    {
        "slug": "mcp-diet",
        "name": "Tool List Shrinker",
        "blurb": "Folds long lists of plug-in tools into a short menu, so every request is smaller.",
    },
    {
        "slug": "egress-shield",
        "name": "Secret Leak Shield",
        "blurb": "Stops the AI from sending your passwords, keys or personal details anywhere.",
    },
    {
        "slug": "atomic-edit-guard",
        "name": "Edit Collision Guard",
        "blurb": "Stops two AI helpers from silently overwriting each other's changes to a file.",
    },
    {
        "slug": "slop-gate",
        "name": "Shortcut Catcher",
        "blurb": "Flags AI shortcuts, like deleted tests or hidden errors, before they reach your code.",
    },
)
OTHER_ENGINE = {
    "slug": "other",
    "name": "Other guardrails",
    "blurb": "Events from guardrails this version of the dashboard does not recognise yet.",
}
_KNOWN = {e["slug"] for e in ENGINES}

PRICING_ASSUMPTION = (
    "Estimate only. Assumes ${rate:.2f} per 1 million input tokens, a typical price for "
    "a large AI model. Your real price depends on your plan and model."
)

_ACTION_WORDS = (
    ("fold", "Shrank a tool list"),
    ("block", "Blocked"),
    ("intercept", "Intercepted"),
    ("prevent", "Prevented"),
    ("redact", "Redacted"),
    ("warn", "Warned"),
    ("slice", "Trimmed a large file"),
)

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PATH_RE = re.compile(
    r"""(?x)
      (?:[A-Za-z]:\\|\\\\)[^\s'"`<>|]+          # Windows drive or UNC path
    | (?:~|\.{1,2})?/[^\s'"`<>|]+               # POSIX absolute, ~/..., ./..., ../...
    | [\w.@-]+(?:/[\w.@-]+)+                    # relative a/b/c
    """
)


def resolve_usd_rate(explicit: Optional[float] = None) -> Tuple[float, str]:
    """Return (usd_per_1m_tokens, source). Source is 'setting', 'environment' or 'default'."""
    if explicit is not None:
        try:
            val = float(explicit)
            if val >= 0 and val == val and val != float("inf"):
                return val, "setting"
        except (TypeError, ValueError):
            pass
    raw = os.environ.get("HARDFENCE_USD_PER_1M", "").strip()
    if raw:
        try:
            val = float(raw)
            if val >= 0 and val == val and val != float("inf"):
                return val, "environment"
        except ValueError:
            pass
    return DEFAULT_BLENDED_USD_PER_1M, "default"


def mask_text(text: str, full_paths: bool = False) -> str:
    """Mask every path-like token and e-mail address inside free text."""
    if not text or full_paths:
        return text or ""
    masked = _EMAIL_RE.sub(lambda m: mask_email(m.group(0)), text)
    return _PATH_RE.sub(lambda m: mask_path(m.group(0)), masked)


def engine_info(slug: str) -> Dict[str, str]:
    for eng in ENGINES:
        if eng["slug"] == slug:
            return eng
    return OTHER_ENGINE


def action_label(action: str) -> str:
    low = (action or "").lower()
    for needle, label in _ACTION_WORDS:
        if needle in low:
            return label
    text = (action or "event").replace("_", " ").replace("-", " ").strip()
    return text[:1].upper() + text[1:] if text else "Event"


def _local_dt(ts: float, tz: Optional[tzinfo]) -> datetime:
    try:
        return datetime.fromtimestamp(ts, tz) if tz is not None else datetime.fromtimestamp(ts)
    except (OverflowError, OSError, ValueError):
        return datetime.fromtimestamp(0, tz) if tz is not None else datetime.fromtimestamp(0)


def _event_view(ev: Dict[str, Any], full_paths: bool, tz: Optional[tzinfo]) -> Dict[str, Any]:
    slug = ev["skill"] if ev["skill"] in _KNOWN else "other"
    local = _local_dt(ev["ts"], tz)
    note = mask_text(ev.get("note") or "", full_paths)
    return {
        "ts": ev["ts"],
        "local_time": local.isoformat(timespec="seconds"),
        "engine": slug,
        "engine_name": engine_info(slug)["name"],
        "raw_engine": ev["skill"],
        "action": ev["action"],
        "what": action_label(ev["action"]),
        "detail": note,
        "tokens_saved": ev["tokens_saved"],
        "interception": is_interception(ev["action"]),
    }


def build_view_model(
    events: Iterable[Dict[str, Any]],
    *,
    ledger_display: str = "",
    ledger_exists: bool = True,
    now: Optional[float] = None,
    usd_per_1m: Optional[float] = None,
    full_paths: bool = False,
    trend_days: int = 30,
    recent_limit: int = 40,
    tz: Optional[tzinfo] = None,
    sample: bool = False,
) -> Dict[str, Any]:
    """Aggregate normalized ledger events (as yielded by iter_ledger_events) in one pass."""
    now_ts = time.time() if now is None else float(now)
    rate, rate_source = resolve_usd_rate(usd_per_1m)
    trend_days = max(1, min(int(trend_days), 366))
    today: date = _local_dt(now_ts, tz).date()
    first_day = today - timedelta(days=trend_days - 1)

    per_engine: Dict[str, Dict[str, Any]] = {}
    per_day: Dict[date, List[int]] = {}
    recent_heap: List[Tuple[float, int, Dict[str, Any]]] = []
    total_tokens = 0
    total_events = 0
    total_blocks = 0
    first_ts: Optional[float] = None
    last_ts: Optional[float] = None

    for seq, ev in enumerate(events):
        slug = ev["skill"] if ev["skill"] in _KNOWN else "other"
        tok = int(ev["tokens_saved"])
        ts = float(ev["ts"])
        total_events += 1
        total_tokens += tok
        if is_interception(ev["action"]):
            total_blocks += 1
        first_ts = ts if first_ts is None else min(first_ts, ts)
        last_ts = ts if last_ts is None else max(last_ts, ts)

        bucket = per_engine.setdefault(slug, {"tokens_saved": 0, "events": 0, "last": None})
        bucket["tokens_saved"] += tok
        bucket["events"] += 1
        if bucket["last"] is None or ts >= bucket["last"]["ts"]:
            bucket["last"] = ev

        day = _local_dt(ts, tz).date()
        if first_day <= day <= today:
            cell = per_day.setdefault(day, [0, 0])
            cell[0] += tok
            cell[1] += 1

        item = (ts, seq, ev)
        if len(recent_heap) < recent_limit:
            heapq.heappush(recent_heap, item)
        elif recent_limit > 0 and item[:2] > recent_heap[0][:2]:
            heapq.heapreplace(recent_heap, item)

    engines_out: List[Dict[str, Any]] = []
    slugs = [e["slug"] for e in ENGINES] + (["other"] if "other" in per_engine else [])
    for slug in slugs:
        info = engine_info(slug)
        b = per_engine.get(slug, {"tokens_saved": 0, "events": 0, "last": None})
        last = _event_view(b["last"], full_paths, tz) if b["last"] is not None else None
        engines_out.append(
            {
                "slug": slug,
                "name": info["name"],
                "blurb": info["blurb"],
                "tokens_saved": b["tokens_saved"],
                "events": b["events"],
                "share_of_tokens": (b["tokens_saved"] / total_tokens) if total_tokens else 0.0,
                "share_of_events": (b["events"] / total_events) if total_events else 0.0,
                "last_event": last,
            }
        )

    trend: List[Dict[str, Any]] = []
    for i in range(trend_days):
        d = first_day + timedelta(days=i)
        tok, cnt = per_day.get(d, [0, 0])
        trend.append({"date": d.isoformat(), "tokens_saved": tok, "events": cnt})

    recent = [_event_view(ev, full_paths, tz) for _, _, ev in sorted(recent_heap, key=lambda t: t[:2], reverse=True)]

    return {
        "schema": 1,
        "generated_at": now_ts,
        "sample": bool(sample),
        "empty": total_events == 0,
        "ledger": {"display_path": ledger_display, "exists": bool(ledger_exists)},
        "privacy": {
            "paths_masked": not full_paths,
            "statement": "Everything on this page is read from a file on this Mac. Nothing is uploaded, "
            "and this page never contacts the internet.",
        },
        "totals": {
            "tokens_saved": total_tokens,
            "events": total_events,
            "blocks": total_blocks,
            "est_usd_saved": round(total_tokens / 1_000_000.0 * rate, 6),
            "first_event_ts": first_ts,
            "last_event_ts": last_ts,
        },
        "pricing": {
            "usd_per_million_tokens": rate,
            "source": rate_source,
            "assumption": PRICING_ASSUMPTION.format(rate=rate),
        },
        "engines": engines_out,
        "trend": {"days": trend, "window_days": trend_days},
        "recent": recent,
    }


def build_view_model_from_ledger(
    ledger_path: Optional[Path] = None,
    *,
    full_paths: bool = False,
    **kwargs: Any,
) -> Dict[str, Any]:
    path = Path(ledger_path) if ledger_path else get_ledger_path()
    try:
        exists = path.is_file()
    except OSError:
        exists = False
    display = str(path) if full_paths else mask_path(str(path))
    return build_view_model(
        iter_ledger_events(ledger_path=path),
        ledger_display=display,
        ledger_exists=exists,
        full_paths=full_paths,
        **kwargs,
    )
