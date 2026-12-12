# Hardfence 1.1.4 — reliability and security hardening

- Avoid implicit replay of ambiguous upstream calls.
- Enforce serialized invocation result budgets, including oversized errors.
- Handle partial stdio reads and writes, and reject malformed frames.
- Preserve active alarms, improve exception traceback logging, and suppress late
  cooperative decisions from timed-out fallback workers.
- Expand deterministic regressions and clarify audit, billing and network scope.
- Count successful test methods directly, report skips and reject empty suites.
- Scope import checks to Hardfence files so installed copies ignore unrelated packages.
- Add a reusable engineering evaluation protocol and pinned workspace preparer.

Compatibility: callers must reconcile uncertain mutations before explicit retries.
The watchdog remains fail-open and cannot cancel arbitrary thread side effects.
See [engineering audit](ENGINEERING_AUDIT_2026-12-13.md) for scope and evidence.
