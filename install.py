#!/usr/bin/env python3
"""Cross-platform, non-destructive installer & uninstaller for hardfence skills.

Supports Claude Code, Cursor, Codex CLI, and Antigravity (.agents/skills).
Never overwrites existing user settings; always creates timestamped backups before JSON merge.
Zero external dependencies, zero network imports.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set

ROOT = Path(__file__).resolve().parent
ALL_SKILLS = [
    "token-autopsy",
    "mcp-diet",
    "egress-shield",
    "atomic-edit-guard",
    "slop-gate",
]
ALL_CLIENTS = ["claude", "cursor", "codex", "antigravity"]
HARDFENCE_MARKER = "hardfence-managed-hook"


def _backup_file(path: Path) -> Path | None:
    if not path.exists():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bak = path.with_name(f"{path.name}.hardfence-backup-{stamp}")
    shutil.copy2(path, bak)
    return bak


def _load_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _backup_file(path)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _detect_clients(home: Path, project_dir: Path) -> List[str]:
    found: List[str] = []
    if (home / ".claude").exists() or (project_dir / ".claude").exists():
        found.append("claude")
    if (home / ".cursor").exists() or (project_dir / ".cursor").exists():
        found.append("cursor")
    if (home / ".codex").exists() or (project_dir / ".agents").exists():
        found.append("codex")
    if (home / ".gemini" / "config").exists() or (home / ".agents").exists():
        found.append("antigravity")
    return found or ["claude", "cursor", "codex", "antigravity"]


def _copy_skill(slug: str, dest_dir: Path) -> None:
    src = ROOT / "skills" / slug
    if not src.exists():
        raise FileNotFoundError(f"Skill source not found: {src}")
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    shutil.copytree(
        src,
        dest_dir,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )
    # Also bundle core/ inside ~/.hardfence/runtime or adjacent for standalone execution
    core_dest = dest_dir / "core"
    if core_dest.exists():
        shutil.rmtree(core_dest)
    shutil.copytree(
        ROOT / "core",
        core_dest,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )


def _write_cursor_mdc(slug: str, rules_dir: Path) -> Path:
    src_md = ROOT / "skills" / slug / "SKILL.md"
    body = src_md.read_text(encoding="utf-8") if src_md.exists() else f"# {slug}\n"
    # Strip existing frontmatter if present
    if body.startswith("---"):
        parts = body.split("---", 2)
        if len(parts) == 3:
            body = parts[2].lstrip("\n")
    rules_dir.mkdir(parents=True, exist_ok=True)
    target = rules_dir / f"hardfence-{slug}.mdc"
    mdc = (
        "---\n"
        f"description: hardfence deterministic guardrail — {slug}\n"
        "globs: \"**/*\"\n"
        "alwaysApply: false\n"
        "---\n\n"
        f"{body}"
    )
    target.write_text(mdc, encoding="utf-8")
    return target


EGRESS_PRE_MATCHER = "Bash|WebFetch|WebSearch|mcp__.*"


def _build_claude_hooks(skills: List[str], runtime_root: Path) -> Dict[str, List[Dict[str, Any]]]:
    py = sys.executable
    hooks: Dict[str, List[Dict[str, Any]]] = {"PreToolUse": [], "PostToolUse": [], "Stop": []}
    if "token-autopsy" in skills:
        cmd = f'"{py}" "{runtime_root / "skills/token-autopsy/scripts/read_guard_hook.py"}"'
        hooks["PreToolUse"].append({"matcher": "Read", "hooks": [{"type": "command", "command": cmd, "_managed_by": HARDFENCE_MARKER}]})
    if "egress-shield" in skills:
        cmd = f'"{py}" "{runtime_root / "skills/egress-shield/scripts/egress_firewall_hook.py"}"'
        # WebSearch queries and MCP tool arguments can carry secrets too (audit EG-1/EG-11).
        hooks["PreToolUse"].append({"matcher": EGRESS_PRE_MATCHER, "hooks": [{"type": "command", "command": cmd, "_managed_by": HARDFENCE_MARKER}]})
        hooks["PostToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": cmd, "_managed_by": HARDFENCE_MARKER}]})
    if "atomic-edit-guard" in skills:
        # cas_hook.py is a library module without a __main__ entry point; commands that
        # invoked it directly (<= 1.1.8) were silent no-ops. Re-running `add` migrates
        # them, because removal matches on the /skills/<slug>/scripts/ path prefix.
        cmd_r = f'"{py}" "{runtime_root / "skills/atomic-edit-guard/scripts/atomic_cli.py"}" hook-read'
        cmd_w = f'"{py}" "{runtime_root / "skills/atomic-edit-guard/scripts/atomic_cli.py"}" hook-write'
        hooks["PostToolUse"].append({"matcher": "Read", "hooks": [{"type": "command", "command": cmd_r, "_managed_by": HARDFENCE_MARKER}]})
        hooks["PreToolUse"].append({"matcher": "Edit|MultiEdit|Write", "hooks": [{"type": "command", "command": cmd_w, "_managed_by": HARDFENCE_MARKER}]})
    if "slop-gate" in skills:
        cmd_s = f'"{py}" "{runtime_root / "skills/slop-gate/scripts/slop_gate_cli.py"}" hook'
        hooks["Stop"].append({"matcher": "*", "hooks": [{"type": "command", "command": cmd_s, "_managed_by": HARDFENCE_MARKER}]})
    return {k: v for k, v in hooks.items() if v}


def _without_selected_hooks(groups: list, skills: List[str]) -> list:
    """Keep other skills and unowned commands, even inside a shared matcher."""
    def selected(hook: Any) -> bool:
        if not isinstance(hook, dict) or hook.get("_managed_by") != HARDFENCE_MARKER:
            return False
        # Also recognize the paths written by pre-1.1.8 installers on Windows.
        command = str(hook.get("command", "")).replace("\\", "/")
        return any(f"/skills/{slug}/scripts/" in command for slug in skills)

    kept = []
    for group in groups:
        commands = group.get("hooks") if isinstance(group, dict) else None
        if not isinstance(commands, list) or not commands:
            kept.append(group)
            continue
        remaining = [h for h in commands if not selected(h)]
        if remaining:
            kept.append({**group, "hooks": remaining})
    return kept


def _merge_claude_settings(settings_path: Path, new_hooks: Dict[str, List[Dict[str, Any]]], skills: List[str]) -> None:
    data = _load_json(settings_path)
    existing_hooks = data.setdefault("hooks", {})
    if not isinstance(existing_hooks, dict):
        existing_hooks = {}
        data["hooks"] = existing_hooks

    for event, entries in new_hooks.items():
        cur_list = existing_hooks.get(event, [])
        if not isinstance(cur_list, list):
            cur_list = []
        existing_hooks[event] = _without_selected_hooks(cur_list, skills) + entries
    _save_json(settings_path, data)


def _strip_claude_settings(settings_path: Path, skills: List[str]) -> None:
    if not settings_path.exists():
        return
    data = _load_json(settings_path)
    existing_hooks = data.get("hooks")
    if not isinstance(existing_hooks, dict):
        return
    for event in list(existing_hooks.keys()):
        cur_list = existing_hooks.get(event, [])
        if isinstance(cur_list, list):
            existing_hooks[event] = _without_selected_hooks(cur_list, skills)
    _save_json(settings_path, data)


def install_skills(
    skills: List[str],
    clients: List[str],
    scope: str = "user",
    home: Path | None = None,
    project_dir: Path | None = None,
    with_hooks: bool = True,
) -> Dict[str, Any]:
    home = home or Path.home()
    project_dir = project_dir or Path.cwd()

    runtime_root = (home / ".hardfence" / "runtime") if scope == "user" else (project_dir / ".hardfence" / "runtime")
    runtime_root.mkdir(parents=True, exist_ok=True)
    # Sync core + requested skills into runtime_root for stable hook paths
    core_rt = runtime_root / "core"
    if core_rt.exists():
        shutil.rmtree(core_rt)
    shutil.copytree(ROOT / "core", core_rt, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for slug in skills:
        _copy_skill(slug, runtime_root / "skills" / slug)

    installed_paths: List[str] = []
    for client in clients:
        if client == "claude":
            base = (home / ".claude" / "skills") if scope == "user" else (project_dir / ".claude" / "skills")
            for slug in skills:
                dest = base / slug
                _copy_skill(slug, dest)
                installed_paths.append(str(dest))
            if with_hooks:
                settings = (home / ".claude" / "settings.json") if scope == "user" else (project_dir / ".claude" / "settings.json")
                _merge_claude_settings(settings, _build_claude_hooks(skills, runtime_root), skills)
                installed_paths.append(str(settings))
        elif client == "cursor":
            rules_dir = (home / ".cursor" / "rules") if scope == "user" else (project_dir / ".cursor" / "rules")
            for slug in skills:
                p = _write_cursor_mdc(slug, rules_dir)
                installed_paths.append(str(p))
        elif client == "codex":
            base = (home / ".codex" / "skills") if scope == "user" else (project_dir / ".agents" / "skills")
            for slug in skills:
                dest = base / slug
                _copy_skill(slug, dest)
                installed_paths.append(str(dest))
        elif client == "antigravity":
            base = (home / ".gemini" / "config" / "skills") if scope == "user" else (project_dir / ".agents" / "skills")
            for slug in skills:
                dest = base / slug
                _copy_skill(slug, dest)
                installed_paths.append(str(dest))

    return {
        "action": "add",
        "scope": scope,
        "clients": clients,
        "skills": skills,
        "runtime_root": str(runtime_root),
        "installed_paths": installed_paths,
    }


def remove_skills(
    skills: List[str],
    clients: List[str],
    scope: str = "user",
    home: Path | None = None,
    project_dir: Path | None = None,
) -> Dict[str, Any]:
    home = home or Path.home()
    project_dir = project_dir or Path.cwd()
    removed: List[str] = []

    for client in clients:
        if client == "claude":
            base = (home / ".claude" / "skills") if scope == "user" else (project_dir / ".claude" / "skills")
            for slug in skills:
                p = base / slug
                if p.exists():
                    shutil.rmtree(p)
                    removed.append(str(p))
            settings = (home / ".claude" / "settings.json") if scope == "user" else (project_dir / ".claude" / "settings.json")
            _strip_claude_settings(settings, skills)
        elif client == "cursor":
            rules_dir = (home / ".cursor" / "rules") if scope == "user" else (project_dir / ".cursor" / "rules")
            for slug in skills:
                p = rules_dir / f"hardfence-{slug}.mdc"
                if p.exists():
                    p.unlink()
                    removed.append(str(p))
        elif client == "codex":
            base = (home / ".codex" / "skills") if scope == "user" else (project_dir / ".agents" / "skills")
            for slug in skills:
                p = base / slug
                if p.exists():
                    shutil.rmtree(p)
                    removed.append(str(p))
        elif client == "antigravity":
            base = (home / ".gemini" / "config" / "skills") if scope == "user" else (project_dir / ".agents" / "skills")
            for slug in skills:
                p = base / slug
                if p.exists():
                    shutil.rmtree(p)
                    removed.append(str(p))

    return {"action": "remove", "scope": scope, "clients": clients, "skills": skills, "removed": removed}


def _resolve_skills(raw: List[str]) -> List[str]:
    if not raw or "all" in raw:
        return list(ALL_SKILLS)
    out: List[str] = []
    seen: Set[str] = set()
    for item in raw:
        for token in item.split(","):
            t = token.strip()
            if not t:
                continue
            if t == "all":
                return list(ALL_SKILLS)
            if t not in ALL_SKILLS:
                raise ValueError(f"Unknown skill '{t}'. Valid: {', '.join(ALL_SKILLS)}")
            if t not in seen:
                seen.add(t)
                out.append(t)
    return out


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="hardfence cross-platform non-destructive installer")
    parser.add_argument("action", nargs="?", default="add", choices=["add", "remove"])
    parser.add_argument("skills", nargs="*", default=["all"], help="Skill slugs or 'all'")
    parser.add_argument("--client", default="auto", help="auto or comma-separated: claude,cursor,codex,antigravity")
    parser.add_argument("--scope", default="user", choices=["user", "project"])
    parser.add_argument("--no-hooks", action="store_true", help="Install SKILL.md only without wiring hooks")
    parser.add_argument("--json", action="store_true", help="Output JSON summary")
    args = parser.parse_args(argv)

    skills = _resolve_skills(args.skills)
    if args.client == "auto":
        clients = _detect_clients(Path.home(), Path.cwd())
    else:
        clients = [c.strip() for c in args.client.split(",") if c.strip()]
        for c in clients:
            if c not in ALL_CLIENTS:
                sys.stderr.write(f"Unknown client '{c}'. Valid: {', '.join(ALL_CLIENTS)}\n")
                return 1

    if args.action == "add":
        res = install_skills(skills, clients, scope=args.scope, with_hooks=not args.no_hooks)
    else:
        res = remove_skills(skills, clients, scope=args.scope)

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"hardfence {res['action']} completed ({res['scope']} scope)")
        print(f"  Clients : {', '.join(res['clients'])}")
        print(f"  Skills  : {', '.join(res['skills'])}")
        items = res.get("installed_paths") or res.get("removed") or []
        print(f"  Touched : {len(items)} path(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
