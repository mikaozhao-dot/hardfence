"""Deterministic sample ledger data for demos and tests.

Never touches the real ledger unless you pass its path explicitly.

    python3 -m dashboard.sample_data --out /tmp/sample_ledger.jsonl
    HARDFENCE_LEDGER_PATH=/tmp/sample_ledger.jsonl python3 hardfence_cli.py dashboard
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.savings_ledger import DEFAULT_BLENDED_USD_PER_1M, SCHEMA_VERSION, normalize_event  # noqa: E402

_TEMPLATES = (
    ("token-autopsy", "hook_block", (6_000, 60_000), "Blocked full read of /Users/demo/acme-app/package-lock.json"),
    ("token-autopsy", "hook_block", (3_000, 25_000), "Blocked full read of /Users/demo/acme-app/dist/bundle.min.js"),
    ("token-autopsy", "hook_block", (8_000, 40_000), "Served skeleton instead of full read: src/services/billing_engine.py"),
    ("mcp-diet", "schema_fold", (20_000, 98_000), "Folded 193 tools (99,000 -> 1,100 tok)"),
    ("mcp-diet", "schema_fold", (9_000, 30_000), "Folded 64 tools (31,000 -> 1,100 tok)"),
    ("egress-shield", "hook_block", (0, 0), "Blocked outbound request containing an API key (sk-a…9f2c)"),
    ("egress-shield", "hook_block", (0, 0), "Blocked hidden Unicode instructions in skills/pdf-helper/SKILL.md"),
    ("atomic-edit-guard", "hook_block", (0, 0), "CAS mismatch: src/app/router.ts changed by another agent"),
    ("slop-gate", "hook_block", (0, 0), "test_sabotage: assertion deleted in tests/test_payments.py"),
    ("slop-gate", "hook_block", (0, 0), "slop: swallowed exception in api/handlers/user.py"),
)


def generate_events(days: int = 30, seed: int = 7, now: Optional[float] = None, per_day: int = 6) -> List[Dict[str, Any]]:
    rng = random.Random(seed)
    end = time.time() if now is None else float(now)
    events: List[Dict[str, Any]] = []
    for day in range(days, -1, -1):
        busy = rng.random()
        count = 0 if busy < 0.12 else rng.randint(1, max(1, per_day + (day % 4)))
        for _ in range(count):
            skill, action, (lo, hi), note = _TEMPLATES[rng.randrange(len(_TEMPLATES))]
            ts = end - day * 86400 - rng.uniform(0, 20 * 3600)
            ts = min(ts, end - 30)
            tok = rng.randint(lo, hi) if hi > 0 else 0
            events.append(
                {
                    "v": SCHEMA_VERSION,
                    "ts": round(ts, 3),
                    "iso": datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "skill": skill,
                    "action": action,
                    "tokens_saved": tok,
                    "bytes_saved": tok * 4,
                    "est_usd_saved": round(tok / 1_000_000.0 * DEFAULT_BLENDED_USD_PER_1M, 6),
                    "note": note,
                }
            )
    events.sort(key=lambda e: e["ts"])
    return events


def normalized_sample_events(**kwargs: Any) -> List[Dict[str, Any]]:
    return [ev for ev in (normalize_event(e) for e in generate_events(**kwargs)) if ev is not None]


def write_sample_ledger(path: Path, **kwargs: Any) -> int:
    """Append sample events to *path* (an explicit, caller-chosen file). Returns count."""
    events = generate_events(**kwargs)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return len(events)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Write deterministic sample events to a ledger file for testing")
    parser.add_argument("--out", required=True, help="Ledger file to append to (never defaults to your real ledger)")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=7)
    ns = parser.parse_args(argv)
    n = write_sample_ledger(Path(ns.out).expanduser(), days=ns.days, seed=ns.seed)
    print(f"Wrote {n} sample events to {ns.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
