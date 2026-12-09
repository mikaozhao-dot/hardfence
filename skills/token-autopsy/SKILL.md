---
name: token-autopsy
description: Audit AI coding session token bills, attribute snowball context-replay waste, detect prompt-cache collapses, patch .claudeignore/.cursorignore, and enforce PreToolUse AST-skeleton read slicing on large/generated files. Use when investigating high token burn, context bloat, compaction amnesia, or blocking full reads of lockfiles, sourcemaps, and oversized modules.
---

# token-autopsy

Deterministic, zero-dependency context-cost autopsy and read-slicing guardrail.

## Trigger
- High token burn, prompt-cache drops, or compaction amnesia.
- Repos missing `.claudeignore` / `.cursorignore`.
- `PreToolUse` guard blocking full reads of lockfiles, `*.map`, minified bundles, or files >32 KB.

## CLI & Hook
```bash
python3 skills/token-autopsy/scripts/autopsy_cli.py --demo
python3 skills/token-autopsy/scripts/autopsy_cli.py --days 7 [--json] [--full-path]
python3 skills/token-autopsy/scripts/autopsy_cli.py --path <dir_or_jsonl> [--fix]
python3 skills/token-autopsy/scripts/read_guard_hook.py   # or: autopsy_cli.py --hook
```

## Discipline
- On `Exit 2`, inspect the returned AST line-range skeleton and re-issue `Read` with explicit `offset` and `limit`.
- Never bypass guards via full-file `cat` or `HARDFENCE_BYPASS=1` unless explicitly authorized.
