# Engineering audit: MCP reliability and watchdog boundaries

**Date:** 2026-12-13. **Baseline:** commit `510a11700bc31d3b0ac6a1f8820f738ee402457e`,
tree `93269970504bce1d467b0e3b0df58c9c35aa5634`.
This maintainer-led engineering exercise used two independent coding-agent sessions
with the same exam, pinned source, synthetic fixtures, and time budget.
It is not an external security certification, a comprehensive penetration test,
or a claim of general model superiority.

## Independently replayed evidence

| Candidate | Baseline | Patched arena | New tests | Wall time |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra | 165/165 | 174/174 | 9 | 560.95 s |
| GPT-6.2 Astra | 165/165 | 173/173 | 8 | 518.81 s |

Each patch was independently applied to a fresh source archive and the complete
arena replayed on macOS ARM64, Python 3.15, with OS network denial and isolated
test state. Both returned exit 0 and passed all five demos. Savant did not run.
The model identities were requested through the authenticated Codex CLI; the
assessment was not a fully blinded multi-run benchmark. The original patch outputs
are not the merged release; the maintainer combined their changes and additional tests.
The integrated candidate passed 185/185 tests and five demos on macOS ARM64,
Python 3.15. Cross-platform CI remains a separate release gate.

## Changes

- Do not automatically replay an upstream invocation after a lost response:
  a mutation may already have committed. Surface an ambiguous outcome and require
  verification before retry; this does not promise exactly-once execution.
- Cap compact serialized invocation result JSON (including escaped text and
  metadata) at the configured limit, 16 KiB by default. Oversized errors are
  capped too. The limit excludes the outer JSON-RPC frame, discovery, and upstream
  ingestion memory; rich responses may be reduced to text previews.
- Read fragmented Content-Length bodies and complete short writes. Reject incomplete,
  empty, or non-object frames and zero-progress writes.
- Preserve existing alarms and avoid swallowing the watchdog signal in ordinary
  exception handlers. Log the originating traceback and suppress late cooperative
  hook decisions when the fallback thread has expired.

The watchdog is **best effort and fail open**. Arbitrary callbacks, native code,
already-started I/O, subprocesses and direct side effects may outlive a timeout.
Neither cancellation nor rollback is guaranteed. A hard deadline requires a
separately supervised process and controlled descendants. Do not use this hook
as the sole security boundary. Native Windows behavior requires CI verification.

## Measurement and trust boundary

The historical synthetic 93-tool demo estimates 28,050 to 387 schema tokens
(98.6203%); the README's separate workstation measurement reports 99,331 to 387
across 193 tools (99.6104%). The real-log file-bloat attribution is a different
quantity ($20.65 / $655.40, approximately 3.15%). These are not paired provider
invoices. Actual savings depend on caching, model pricing, discovery and
invocation traffic, retries, and task completion.

The Python AST audit checks listed explicit imports, not runtime traffic.
Configured stdio children can execute code, inherit environment variables,
contact services, and incur charges. First discovery may start those children.
Discovery is not authorization. The verifier now labels runtime network and
provider usage as unmeasured rather than printing literal zero counts.

## Reproduce

```sh
python3 arena/verify_all.py
python3 -m unittest discover -s skills/mcp-diet/tests -p test_proxy_edges.py -v
python3 -m unittest discover -s arena -p test_watchdog.py -v
```

Use packaged synthetic fixtures only in a sterile test environment. For an
independent runtime check, enforce network denial for the complete process tree;
validate the policy and trace its scope. The public [evaluation protocol](../arena/AGENT_EVALUATION.md)
is intended for new, privately held challenges. Never present this retired task
as a new unseen benchmark.
