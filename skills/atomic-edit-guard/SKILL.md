---
name: atomic-edit-guard
description: Deterministic CAS optimistic-lock guard and Git-free micro-snapshot undo fuse for concurrent AI coding agents. Blocks silent lost-update overwrites (Exit 2 + unified diff), protects sacred config templates, and provides <10ms zero-deadlock rollback.
---

# atomic-edit-guard

Deterministic concurrency & rollback rail for multi-agent coding sessions.

## Mandatory Discipline

1. **On CAS Conflict (`Exit 2`)**: Never blindly retry or overwrite. Read the returned `unified_diff` delta, re-read the target file (`Read`), merge both edits losslessly, then submit the updated edit.
2. **Sacred Config Armor**: For `.env*`, `.gitlab/merge_request_templates/*`, `.github/PULL_REQUEST_TEMPLATE*`, `tsconfig.json`, and `pyproject.toml`, preserve all `\$` escapes and avoid destructive full-file `Write` shrinking >40%—use targeted `Edit` instead.
3. **Instant Rollback**: Every allowed write records a Git-free zlib micro-snapshot. Roll back safely even on dirty Git trees or non-Git directories.

## Hook & CLI Wiring

- `PostToolUse (Read)`: `python3 scripts/atomic_cli.py hook-read`
- `PreToolUse (Edit|MultiEdit|Write)`: `python3 scripts/atomic_cli.py hook-write`
- Inspect history: `python3 scripts/atomic_cli.py timeline [--dir <ws>] [--limit 20] [--json]`
- Roll back N steps: `python3 scripts/atomic_cli.py undo [steps] [--file <path>] [--dir <ws>]`
- Live race demo: `python3 scripts/atomic_cli.py demo [--json]`
- Emergency escape hatch: `HARDFENCE_BYPASS=1`
