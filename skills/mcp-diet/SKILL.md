---
name: mcp-diet
description: Collapse bloated MCP tool schemas behind a 2-tool lazy-loading stdio proxy (mcp_discover + mcp_invoke), cutting per-turn cold-start token tax by ~98%. Use when auditing MCP token bloat, discovering tools on demand, or wrapping .mcp.json servers behind mcp-diet.
---

# mcp-diet

## 2-Step Agent Discipline

Only 2 proxy tools appear in `tools/list`:

1. `mcp_discover(query, top_k=4)` — BM25-search upstream MCP tools; returns `tool_id` (`server.tool`) + minified schemas.
2. `mcp_invoke(tool_id, arguments)` — Lazily spawn/reuse the upstream server and execute the tool. Responses >16KB auto-truncate; retry with filters or pagination.

## CLI

```bash
python3 skills/mcp-diet/scripts/mcp_diet_cli.py demo
python3 skills/mcp-diet/scripts/mcp_diet_cli.py audit [--config path] [--json]
python3 skills/mcp-diet/scripts/mcp_diet_cli.py enable --config .mcp.json
python3 skills/mcp-diet/scripts/mcp_diet_cli.py restore --config .mcp.json
python3 skills/mcp-diet/scripts/stdio_diet_proxy.py --config <mcp.json>
```
