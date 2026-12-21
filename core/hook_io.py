"""Unified Hook stdin/stdout/exit-code protocol for Claude Code, Cursor, Codex, and CLI."""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any, Dict, Optional

from core.safe_runner import hook_expired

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


def _infer_skill_and_savings(reason: str, details: Optional[Dict[str, Any]]) -> tuple[str, int, int]:
    d = details or {}
    skill = str(d.get("skill") or "")
    if not skill:
        low = reason.lower()
        if "token-autopsy" in low or "full read" in low or "skeleton" in low:
            skill = "token-autopsy"
        elif "mcp-diet" in low or "schema" in low:
            skill = "mcp-diet"
        elif "egress" in low or "stego" in low or "secret" in low or "email" in low:
            skill = "egress-shield"
        elif "cas" in low or "atomic" in low or "armor" in low or "lease" in low:
            skill = "atomic-edit-guard"
        elif "slop" in low or "test_sabotage" in low or "rule_violation" in low:
            skill = "slop-gate"
        else:
            skill = "hardfence-hook"
    tok_saved = int(d.get("tokens_saved") or d.get("estimated_tokens") or 0)
    bytes_saved = int(d.get("bytes_saved") or d.get("size_bytes") or 0)
    return skill, max(0, tok_saved), max(0, bytes_saved)


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_FRAME_CHARS = "─━│┃╭╮╰╯┌┐└┘├┤┬┴┼═║╔╗╚╝╠╣╦╩╬·•-=*_#|+ \t"


def _ledger_note(reason: str, details: Optional[Dict[str, Any]]) -> str:
    """One readable line for the ledger: explicit details["note"], else the first
    line of the reason that has real text (skips ANSI codes and box-drawing frames)."""
    explicit = (details or {}).get("note")
    if isinstance(explicit, str) and explicit.strip():
        return " ".join(explicit.split())
    for line in (reason or "").splitlines():
        clean = _ANSI_RE.sub("", line).strip().strip(_FRAME_CHARS).strip()
        if any(ch.isalnum() for ch in clean):
            return " ".join(clean.split())
    return ""


def _should_record_ledger() -> bool:
    for var in ("HARDFENCE_DEMO_MODE", "HARDFENCE_NO_LEDGER"):
        if os.environ.get(var, "").strip().lower() in {"1", "true", "yes"}:
            return False
    return True


def emit_hook_decision(
    blocked: bool,
    reason: str = "",
    details: Optional[Dict[str, Any]] = None,
    as_json: bool = False,
) -> int:
    """Emit structured feedback for AI coding agent hooks and return Unix exit code."""
    if hook_expired():
        return EXIT_ALLOW

    if blocked and is_bypassed():
        blocked = False
        reason = f"[HARDFENCE_BYPASS=1] Bypassed block: {reason}"

    if blocked and _should_record_ledger():
        try:
            from core.savings_ledger import record_saving_event

            skill, tok_saved, bytes_saved = _infer_skill_and_savings(reason, details)
            if hook_expired():
                return EXIT_ALLOW
            record_saving_event(
                skill=skill,
                action="hook_block",
                tokens_saved=tok_saved,
                bytes_saved=bytes_saved,
                note=_ledger_note(reason, details),
            )
        except Exception:
            pass

    payload: Dict[str, Any] = {
        "decision": "block" if blocked else "allow",
        "reason": reason,
    }
    if details:
        payload["details"] = details

    if hook_expired():
        return EXIT_ALLOW
    if as_json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    elif blocked:
        sys.stderr.write(reason.rstrip() + "\n")
    elif reason:
        sys.stdout.write(reason.rstrip() + "\n")

    return EXIT_BLOCK if blocked else EXIT_ALLOW
