"""Unified Hook stdin/stdout/exit-code protocol for Claude Code, Cursor, Codex, and CLI."""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, Optional

EXIT_ALLOW = 0
EXIT_BLOCK = 2


def is_bypassed() -> bool:
    """Emergency escape hatch: HARDFENCE_BYPASS=1 disables hard blocks."""
    val = os.environ.get("HARDFENCE_BYPASS", "").strip().lower()
    return val in {"1", "true", "yes", "on"}


def read_hook_payload(raw_text: Optional[str] = None) -> Dict[str, Any]:
    """Parse JSON hook payload from stdin or explicit string; fail-open to empty dict."""
    if raw_text is None:
        if sys.stdin.isatty():
            return {}
        try:
            raw_text = sys.stdin.read()
        except Exception:
            return {}
    raw_text = (raw_text or "").strip()
    if not raw_text:
        return {}
    try:
        parsed = json.loads(raw_text)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except Exception:
        return {"raw": raw_text}


def emit_hook_decision(
    blocked: bool,
    reason: str = "",
    details: Optional[Dict[str, Any]] = None,
    as_json: bool = False,
) -> int:
    """Emit structured feedback for AI coding agent hooks and return Unix exit code."""
    if blocked and is_bypassed():
        blocked = False
        reason = f"[HARDFENCE_BYPASS=1] Bypassed block: {reason}"

    payload: Dict[str, Any] = {
        "decision": "block" if blocked else "allow",
        "reason": reason,
    }
    if details:
        payload["details"] = details

    if as_json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    elif blocked:
        sys.stderr.write(reason.rstrip() + "\n")
    elif reason:
        sys.stdout.write(reason.rstrip() + "\n")

    return EXIT_BLOCK if blocked else EXIT_ALLOW
