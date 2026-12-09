"""Persistent local savings & interception ledger (`~/.hardfence/savings_ledger.jsonl`).

Zero external dependencies, zero network imports, privacy-safe by default.
Every real hook interception or MCP folding turn appends one compact JSONL event
so `hardfence stats` can report exact cumulative tokens & estimated USD saved.
"""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.ansi_ui import Colors, format_kv_row, paint, progress_bar, render_box

# Conservative blended input token rate ($ per 1M tokens) used for savings estimate
DEFAULT_BLENDED_USD_PER_1M = 3.00


def get_ledger_path(home: Optional[Path] = None) -> Path:
    env_override = os.environ.get("HARDFENCE_LEDGER_PATH", "").strip()
    if env_override:
        return Path(env_override)
    base = Path(os.environ.get("HARDFENCE_HOME", (home or Path.home()) / ".hardfence"))
    return base / "savings_ledger.jsonl"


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
    tok = max(0, int(tokens_saved))
    est_usd = round((tok / 1_000_000.0) * usd_per_1m, 6)
    event: Dict[str, Any] = {
        "ts": time.time(),
        "iso": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skill": skill,
        "action": action,
        "tokens_saved": tok,
        "bytes_saved": max(0, int(bytes_saved)),
        "est_usd_saved": est_usd,
        "note": note[:160],
    }
    try:
        path = ledger_path or get_ledger_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return event


def load_ledger_events(
    days: Optional[int] = None,
    ledger_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    path = ledger_path or get_ledger_path()
    if not path.is_file():
        return []
    cutoff = (time.time() - days * 86400.0) if (days is not None and days > 0) else 0.0
    events: List[Dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                if not isinstance(ev, dict):
                    continue
                ts = float(ev.get("ts") or 0.0)
                if cutoff and ts < cutoff:
                    continue
                events.append(ev)
    except OSError:
        return []
    return events


def summarize_savings(
    days: Optional[int] = 30,
    ledger_path: Optional[Path] = None,
) -> Dict[str, Any]:
    events = load_ledger_events(days=days, ledger_path=ledger_path)
    by_skill: Dict[str, Dict[str, Any]] = {}
    total_tokens = 0
    total_bytes = 0
    total_usd = 0.0
    total_blocks = 0

    for ev in events:
        sk = str(ev.get("skill") or "unknown")
        tok = int(ev.get("tokens_saved") or 0)
        byt = int(ev.get("bytes_saved") or 0)
        usd = float(ev.get("est_usd_saved") or 0.0)
        act = str(ev.get("action") or "")

        total_tokens += tok
        total_bytes += byt
        total_usd += usd
        if "block" in act or "intercept" in act or "prevent" in act:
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
        "total_events": len(events),
        "total_hard_blocks": total_blocks,
        "total_tokens_saved": total_tokens,
        "total_bytes_saved": total_bytes,
        "total_est_usd_saved": round(total_usd, 4),
        "by_skill": by_skill,
    }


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
