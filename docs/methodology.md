# Benchmark methodology, evidence and trust boundaries

This author-maintained dataset describes historical MCP tool-schema measurements and estimates. The current software version and the historical measurement version are separate fields in [benchmark-data.json](benchmark-data.json). No claim is made that all upstream servers were live-probed or that these estimates have been remeasured for the deployed release.

- **93-tool synthetic fixture:** 28,050 to 387 estimated schema tokens (98.6203%).
- **193-tool workstation reference:** 99,331 to 387 estimated schema tokens (99.6104%). This is a catalog comparison, not an invoice.
- **50-server matrix:** distinguishes local workstation probes from public repository schema extraction; upstream toolsets, commits, flags, versions and host serialization may change.
- The deterministic estimator uses compact UTF-8 JSON and an approximate formula, not a provider tokenizer. The folded catalog is a two-tool interface; discovery responses, invocation data, caching, extra model requests, retries, and upstream charges are excluded from the headline comparison.
- **Actual savings:** compare matched tasks with equivalent completion quality and real provider usage, separating uncached input, cache reads/writes, output and upstream charges. No paired invoices are published here.
- **Network boundary:** local guard logic does not need model inference. The runtime's static explicit-import check is not a network traffic meter. Configured stdio child processes can execute code, inherit environment variables, contact services or incur charges, including at discovery time. Discovery is not authorization.
- The default 16 KiB cap limits compact serialized invocation result JSON; outer RPC framing, discovery and upstream memory are outside the limit. Ambiguous state-changing calls require reconciliation before retry. The fail-open watchdog cannot cancel arbitrary side effects.
- [Engineering audit](ENGINEERING_AUDIT_2026-12-13.md) and [Arena](arena/index.html) describe finite synthetic regressions, not external certification or a general model leaderboard.

See [raw data](benchmark-data.json), [LLM discovery](llms.txt), and [source code](https://github.com/mikaozhao-dot/hardfence).
