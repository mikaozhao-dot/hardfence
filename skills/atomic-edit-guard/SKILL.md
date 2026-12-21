---
name: atomic-edit-guard
description: Deterministic CAS optimistic-lock guard and Git-free micro-snapshot undo fuse for concurrent AI coding agents. Blocks silent lost-update overwrites (Exit 2 + unified diff), protects sacred config templates, and provides <10ms zero-deadlock rollback.
---

# atomic-edit-guard

Deterministic concurrency & rollback rail for multi-agent coding sessions.

## Mandatory Discipline

1. **On CAS Conflict (`Exit 2`)**: Never blindly retry or overwrite. Read the returned `unified_diff` delta, re-read the non-secret target source file (`Read`), merge both edits losslessly, then submit the updated edit.
2. **Sacred Config Armor**: Protects non-secret config templates (`.env.example`, `.gitlab/merge_request_templates/*`, `.github/PULL_REQUEST_TEMPLATE*`, `tsconfig.json`, and `pyproject.toml`) by preserving `\$` escapes and blocking destructive full-file `Write` truncation (>40% shrinkage). **Never instruct the agent to `Read` or edit live `.env` credential files** — real `.env` files remain human-managed (if accidentally targeted, the guard blocks destructive overwrites rather than reading secrets into context).
3. **Instant Rollback**: Every allowed write records a Git-free zlib micro-snapshot (`.hardfence/timeline.jsonl` + content-addressed `.hardfence/blobs/`), with CAS lease metadata in `.hardfence/ledger.db`. Roll back safely even on dirty Git trees or non-Git directories. `undo` keeps file permission bits, first backs up the live content it replaces (blob hash reported as `pre_undo_sha256`, retained via `.hardfence/undo_backups.jsonl`), and only touches files inside the workspace (outside paths need `HARDFENCE_UNDO_ALLOW_OUTSIDE=1`).

## Hook & CLI Wiring

- `PostToolUse (Read)`: `python3 scripts/atomic_cli.py hook-read`
- `PreToolUse (Edit|MultiEdit|Write)`: `python3 scripts/atomic_cli.py hook-write`
- Inspect history: `python3 scripts/atomic_cli.py timeline [--dir <ws>] [--limit 20] [--json]`
- Roll back N steps: `python3 scripts/atomic_cli.py undo [steps] [--file <path>] [--dir <ws>]`
- Live race demo: `python3 scripts/atomic_cli.py demo [--json]`
- Emergency escape hatch (human operator only): `HARDFENCE_BYPASS=1`

## Local State & Privacy

- Stores SHA-256 CAS metadata locally in `<workspace>/.hardfence/ledger.db` and micro-snapshots in `<workspace>/.hardfence/timeline.jsonl` + `blobs/` (ring of 100 entries; blobs cached for read leases older than 24h are garbage-collected on ring eviction).
- Known limit: the PreToolUse check and the host's actual write are not atomic. Two agents whose pre-write checks both pass before either write lands can still lose an update; the guard narrows, but does not close, that window.
- Optionally appends integer-only guard counters to `~/.hardfence/savings_ledger.jsonl` (never file contents or secrets; disable with `HARDFENCE_NO_LEDGER=1`). Zero network calls.
