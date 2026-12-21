#!/usr/bin/env python3
"""hardfence — Deterministic zero-token guardrails for AI coding agents."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SKILL_SLUGS = [
    "token-autopsy",
    "mcp-diet",
    "egress-shield",
    "atomic-edit-guard",
    "slop-gate",
]

SKILL_SCRIPTS: Dict[str, Path] = {
    "token-autopsy": ROOT / "skills" / "token-autopsy" / "scripts" / "autopsy_cli.py",
    "mcp-diet": ROOT / "skills" / "mcp-diet" / "scripts" / "mcp_diet_cli.py",
    "egress-shield": ROOT / "skills" / "egress-shield" / "scripts" / "egress_cli.py",
    "atomic-edit-guard": ROOT / "skills" / "atomic-edit-guard" / "scripts" / "atomic_cli.py",
    "slop-gate": ROOT / "skills" / "slop-gate" / "scripts" / "slop_gate_cli.py",
}


def _run_script(script: Path, args: List[str], demo_mode: bool = False) -> int:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{ROOT}{os.pathsep}{existing}" if existing else str(ROOT)
    if demo_mode:
        env["HARDFENCE_DEMO_MODE"] = "1"
    proc = subprocess.run([sys.executable, str(script), *args], env=env)
    return proc.returncode


def _cmd_stats(rest: List[str]) -> int:
    import argparse
    import json
    from core.savings_ledger import archive_ledger, get_ledger_path, render_stats_box, summarize_savings

    parser = argparse.ArgumentParser(prog="hardfence stats", description="Live cumulative savings & guard ledger")
    parser.add_argument("--days", type=int, default=30, help="Rolling window in days (default: 30)")
    parser.add_argument("--all", action="store_true", help="Include all historical events")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Start a fresh ledger (the old one is archived next to it, never deleted)",
    )
    ns = parser.parse_args(rest)

    lp = get_ledger_path()
    if ns.reset:
        archived = archive_ledger(lp)
        if archived is None:
            print(f"Savings ledger already empty: {lp}")
        else:
            print(f"Cleared savings ledger: {lp}\nPrevious entries archived to: {archived}")
        return 0

    summary = summarize_savings(days=None if ns.all else ns.days, ledger_path=lp)
    if ns.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(render_stats_box(summary))
    return 0


def print_help() -> None:
    print(
        """hardfence v1.2.0 — Soft prompts get ignored. Deterministic zero-token guardrails.

Usage:
  hardfence stats [--days 30|--all] [--json] [--reset]  (Show estimated tokens & USD saved)
  hardfence dashboard [--detach|--stop|--status] [--demo] [--no-browser]  (Desktop savings dashboard, local only)
  hardfence autopsy [--days 7] [--fix] [--full-path] [--json]
  hardfence mcp-audit [--config <mcp.json>] [--json]
  hardfence mcp-diet <enable|restore|proxy> [--config <mcp.json>]
  hardfence attest [paths...] [--json]
  hardfence shield [--json]                  (PreToolUse / PostToolUse egress hook)
  hardfence timeline [--dir <workspace>] [--limit 20] [--json]
  hardfence undo [steps] [--file <path>] [--dir <workspace>]
  hardfence compile-rules [--repo <dir>] [--json]
  hardfence check [--repo <dir>] [--staged] [--diff <patch>] [--json]
  hardfence demo [skill|all] [--json]
  hardfence add <all|skill...> [--client auto|claude,cursor,codex,antigravity] [--scope user|project]
  hardfence remove <all|skill...> [--client auto|claude,cursor,codex,antigravity] [--scope user|project]
  hardfence verify                           (Run full test suite + benchmark arena + explicit import audit)

Skills:
  1. token-autopsy      Autopsy local AI logs & block >32KB context vampires
  2. mcp-diet           Expose two entry points and discover upstream tools on demand
  3. egress-shield      Decode hidden Unicode stego & block silent PII/secret leaks
  4. atomic-edit-guard  0ms SHA-256 CAS file locks & git-free instant undo ring
  5. slop-gate          0-token AST anti-cheat gate & .mdc/CLAUDE.md hard compiler
"""
    )


def main(argv: List[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"-h", "--help", "help"}:
        print_help()
        return 0
    if args[0] in {"-v", "--version", "version"}:
        print("hardfence 1.2.0")
        return 0

    cmd, rest = args[0], args[1:]

    if cmd == "stats":
        return _cmd_stats(rest)
    if cmd == "dashboard":
        # Imported lazily: the dashboard is the only component that opens a
        # (loopback-only) socket, so guardrail engines never load it.
        from dashboard.app import main as dashboard_main

        return dashboard_main(rest)
    if cmd == "autopsy":
        return _run_script(SKILL_SCRIPTS["token-autopsy"], rest)
    if cmd == "mcp-audit":
        return _run_script(SKILL_SCRIPTS["mcp-diet"], ["audit", *rest])
    if cmd == "mcp-diet":
        return _run_script(SKILL_SCRIPTS["mcp-diet"], rest or ["demo"])
    if cmd == "attest":
        return _run_script(SKILL_SCRIPTS["egress-shield"], ["attest", *rest])
    if cmd == "shield":
        return _run_script(SKILL_SCRIPTS["egress-shield"], ["hook", *rest])
    if cmd == "timeline":
        return _run_script(SKILL_SCRIPTS["atomic-edit-guard"], ["timeline", *rest])
    if cmd == "undo":
        return _run_script(SKILL_SCRIPTS["atomic-edit-guard"], ["undo", *rest])
    if cmd == "compile-rules":
        return _run_script(SKILL_SCRIPTS["slop-gate"], ["compile-rules", *rest])
    if cmd == "check":
        return _run_script(SKILL_SCRIPTS["slop-gate"], ["check", *rest])
    if cmd == "verify":
        return _run_script(ROOT / "arena" / "verify_all.py", rest)
    if cmd in {"add", "install"}:
        return _run_script(ROOT / "install.py", ["add", *rest])
    if cmd in {"remove", "uninstall"}:
        return _run_script(ROOT / "install.py", ["remove", *rest])
    if cmd == "demo":
        target = rest[0] if rest and not rest[0].startswith("-") else "all"
        extra = rest[1:] if rest and not rest[0].startswith("-") else rest
        if target == "all":
            rc = 0
            for slug in SKILL_SLUGS:
                demo_args = ["--demo", *extra] if slug == "token-autopsy" else ["demo", *extra]
                code = _run_script(SKILL_SCRIPTS[slug], demo_args, demo_mode=True)
                if code != 0 and rc == 0:
                    rc = code
                print()
            return rc
        if target not in SKILL_SCRIPTS:
            sys.stderr.write(f"Unknown skill '{target}'. Choose from: {', '.join(SKILL_SLUGS)} or 'all'\n")
            return 1
        demo_args = ["--demo", *extra] if target == "token-autopsy" else ["demo", *extra]
        return _run_script(SKILL_SCRIPTS[target], demo_args, demo_mode=True)

    sys.stderr.write(f"Unknown command '{cmd}'. Run `hardfence --help` for usage.\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
