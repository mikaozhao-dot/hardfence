# We benchmarked 50 MCP servers: how large are their tool schemas?

Maintainer disclosure: I build Hardfence, an MIT-licensed local guardrail suite. These are historical schema estimates, not provider invoices or independently certified results.

## What we measured

The matrix covers 50 MCP servers, 2,453 catalog tools and 10 locales. Thirty sources were local workstation probes and 20 were public-repository schema extractions. The compact JSON estimator is ceil(utf8_bytes / 3.7 + punct_count * 0.16), not a provider tokenizer. The aggregate raw estimate is 1,070,315 schema tokens; this is a sum across catalogs, not a claim that a single request pays that amount.

| Example | Raw schema estimate | Folded interface estimate |
| --- | ---: | ---: |
| GitHub (public snapshots, 158 tools) | 48,589 | 387 |
| Sentry (79 tools) | 90,743 | 387 |
| MySQL (1 tool) | 77 | 387 |
| Five-server workstation (193 tools) | 99,331 | 387 |

The last comparison is a 99.61% estimated catalog-size reduction, not a bill reduction. MySQL is a counterexample: the two-tool folded interface is larger than its original catalog. Tool selection, cache behavior, discovery responses, invocation traffic, retries and task quality determine actual value.

## Reproduce and critique

Run the packaged synthetic demo with `uvx hardfence demo all`. Review configuration before `uvx hardfence mcp-audit`: configured stdio upstream processes can execute code, access networks, inherit environment variables or incur charges. Discovery is not authorization. The local guard does not require model inference. The 16 KiB cap covers serialized invocation result JSON, not all traffic or upstream memory.

- [Full benchmark](https://mikaozhao-dot.github.io/hardfence/benchmarks/en/roundups/50-mcp-token-benchmark.html)
- [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html)
- [Machine-readable data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json)
- [Source](https://github.com/mikaozhao-dot/hardfence)

We welcome corrections with pinned versions, toolsets, raw snapshots, and reproducible measurements. No paired invoices have been published.

## Distribution plan (not yet posted)

- HN / Reddit: share this technical comparison, not an advertisement. Disclose authorship and respect self-promotion rules.
- Upstream GitHub discussions: share a single relevant finding with the pinned evidence, ask maintainers to reproduce or correct it; no mass issues.
- Registry / Glama: link methodology and canonical benchmark from existing listing if the owner approves.
- Campaign UTM example: utm_source=developer_community&utm_medium=organic&utm_campaign=mcp_schema_evidence. Record actual clicks, referrals and install intent separately.
