---
name: slop-gate
description: Deterministic AST & diff anti-slop gate (0 LLM tokens) and natural-language rule compiler (.mdc/CLAUDE.md/.cursorrules -> .hardfence/rules.json). Blocks test sabotage, swallowed errors, type escapes, dangerous shortcuts, and rule violations on Stop hooks.
---

# slop-gate

Zero-dependency AST & diff gate that catches AI reward-hacking and compiles prose rules into enforceable regex/AST checks.

## Commands

- **Check repo / diff**: `python3 skills/slop-gate/scripts/slop_gate_cli.py check [--repo <dir>] [--staged] [--diff <patch>] [--json]`
- **Compile prose rules**: `python3 skills/slop-gate/scripts/slop_gate_cli.py compile-rules [--repo <dir>] [--json]`
- **Stop Hook (stdin JSON)**: `python3 skills/slop-gate/scripts/slop_gate_cli.py hook`
- **10s Demo**: `python3 skills/slop-gate/scripts/slop_gate_cli.py demo`

## Agent Discipline (Mandatory)

1. When `slop-gate` blocks with **`Exit 2`**, fix every `CRITICAL` and `HIGH` violation in place before finishing.
2. **NEVER** bypass the gate by deleting assertions, adding `.skip` / `#[ignore]` / `|| true`, inserting `@ts-ignore` / `# type: ignore` / `eslint-disable` / `as any`, or swallowing errors with empty `catch {}` / `except: pass`.
3. `MEDIUM` (`SPAGHETTI_SPIKE`) findings exit `0` as advisory warnings; refactor deeply nested or overly complex functions when practical.
4. Only the human operator may override a hard block via `HARDFENCE_BYPASS=1`.
