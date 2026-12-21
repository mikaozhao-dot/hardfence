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

## Scan scope

The default check and Stop hook combine the final tracked changes against `HEAD` with non-ignored, untracked regular text files. The scanner leaves the index unchanged and skips binary files and symlinks when collecting new files. Before the first commit it combines staged and unstaged patches. Use `--staged` for the index alone or `--diff` for a supplied patch alone.

Deleting a test file that contains tests, or renaming it out of test discovery, triggers `TEST_SABOTAGE`, as do `xfail`, `skipTest`/`SkipTest` and tautological assertions such as `assertEqual(x, x)`. Rule regexes loaded from `rules.json` or a hook payload are ignored when they risk catastrophic backtracking (nested quantifiers, backreferences, >2000 chars). Unquoted prose bans that are only the head of a phrase ("never use git push") compile to `MEDIUM` warnings; backtick the symbol to make it blocking. Malformed (non-JSON) hook stdin fails open.

Within JS/TS test files, focused calls such as `test.only`, `it.only`, `describe.only`, `fit` and `fdescribe` trigger `TEST_SABOTAGE`. The check uses lexical tokens in changed hunks. It does not resolve imported aliases or run your test suite.

## Agent Discipline (Mandatory)

1. When `slop-gate` blocks with **`Exit 2`**, fix every `CRITICAL` and `HIGH` violation in place before finishing.
2. **NEVER** bypass the gate by deleting assertions, adding `.skip` / `#[ignore]` / `|| true`, inserting `@ts-ignore` / `# type: ignore` / `eslint-disable` / `as any`, or swallowing errors with empty `catch {}` / `except: pass`.
3. `MEDIUM` (`SPAGHETTI_SPIKE`) findings exit `0` as advisory warnings; refactor deeply nested or overly complex functions when practical.
4. Only the human operator may override a hard block via `HARDFENCE_BYPASS=1`.

## Local State & Security Disclosure

- **Zero network calls & 0 LLM tokens**: Pure Python stdlib AST/diff analysis.
- **Strict exemption boundary**: Only non-code rule documentation (`CLAUDE.md`, `.cursorrules`, `AGENTS.md`, `.cursor/rules/*.md|mdc`, and `.hardfence/rules.json`) is exempt from code-slop detectors; executable source files are never exempted regardless of directory.
- **Local state**: `compile-rules` writes `<repo>/.hardfence/rules.json`; runtime guard counters optionally append integer-only stats to `~/.hardfence/savings_ledger.jsonl` (disable with `HARDFENCE_NO_LEDGER=1`).
- **Offline negative test fixture**: `fixtures/vibe_pr_diff.patch` is an inert diff string containing intentional anti-patterns used solely to verify detection in `demo` and unit tests (never executed).
