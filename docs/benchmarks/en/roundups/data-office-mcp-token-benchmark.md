[简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [Index](../index.md)

# Database, Knowledge & Office/SaaS MCP Token Benchmark (23 Servers): 703 Tools, 329,366 Tokens/Turn, and 6 Optimization Tools Compared

> Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Database connectors and office/SaaS integrations form the quiet backbone of enterprise AI agents—and expose the widest **token density range** in the entire Model Context Protocol ecosystem. Across the **23 Category 3 & Category 4 servers** audited in our [50-Server Master Benchmark](./50-mcp-token-benchmark.md), total footprint reaches **703 upstream tools** and **329,366 raw schema tokens per turn** (**169,619 tokens** minified):

- **Category 3 — Database & Data Warehouse (7 servers):** **166 tools**, **57,944 raw tokens/turn** (**28,957 minified**), spanning from a 1-tool `77`-token [`mysql`](../tools/mysql.md) wrapper up to [`mongodb`](../tools/mongodb.md) at `34,827` tokens.
- **Category 4 — Office, Knowledge, SaaS & Automation (16 servers):** **537 tools**, **271,422 raw tokens/turn** (**140,662 minified**), spanning from [`obsidian`](../tools/obsidian.md) (`2,714` tok) and [`gbrain`](../tools/gbrain.md) (`9` tools, `3,471` tok) up to [`home-assistant`](../tools/home-assistant.md) (`88,301` tok) and [`google-drive`](../tools/google-drive.md) (`42,764` tok).

This extreme spread—over **1,146×** between the lightest (`77` tokens) and heaviest (`88,301` tokens) server in this roundup—proves why blind rule-of-thumb optimization fails, and why measuring exact schema weights before deploying a proxy prevents negative-ROI wrapping.

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its verified strengths, honest tradeoffs, and primary repository or documentation links. `hardfence`'s own limitations—`stdio`-only transport, no Web GUI or remote HTTP/OAuth proxy, Python `>=3.11` requirement, and hard `16KB` response truncation—are documented equally transparently, and all local benchmark figures can be reproduced offline via `uvx hardfence mcp-audit`.

---

## Methodology & Data Provenance

All counts are calculated deterministically with `hardfence`'s `estimate_tokens()` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Across these 23 servers:
- **12 servers (Local Workstation Probe / `local_measured`)** were measured directly on a macOS workstation via live `stdio` probes (`mcp_probe.probe_server`) or Antigravity workstation MCP schema caches (`2` database servers + `10` office/SaaS servers; local home directory paths redacted).
- **11 servers (Public Repo Schema Extraction / `public_repo_extracted`)** were extracted directly from pinned GitHub repositories or published npm package builds (`5` database servers + `6` office/SaaS servers).

Note that [`gbrain`](../tools/gbrain.md) (`9` tools = `3,471` tok/turn) is also part of the locked **5-server workstation baseline** (`davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, `gbrain` 9/3,471 → **`193` tools = `99,331` tok/turn → `387` tok/turn `-99.6%`**; plus `comfy-mcp` `39` tools ≈ `19,341` tok/turn, with v0.10.0 live telemetry `17,510` tok, reaching `232` tools / `118,672` tok/turn).

---

## Category 3: Database & Data Warehouse MCP Benchmark (7 Servers)

| Rank | Server (`slug`) | Source Tier | Tools | Raw Tokens | Avg / Tool | Minified | Folded | Reduction | Top Heavy Tools (Raw Tokens) & Mode Caveats |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | Repo Extract | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | `atlas-streams-build` (5,495); `export` (3,590); `explain` (3,578). *Full 49-tool catalog; 27 core tools register without Atlas API credentials.* |
| 2 | [`supabase`](../tools/supabase.md) | Local Probe | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | `create_notebook` (1,414); `query_logs` (808); `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | Repo Extract | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | Repo Extract | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | Repo Extract | 8 | 1,286 | 161 | 899 | 387 | 69.9% | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`; archived 1-tool `@modelcontextprotocol/server-postgres` measures 42 tok.* |
| 6 | [`sqlite`](../tools/sqlite.md) | Local Probe | 8 | 962 | 120 | 742 | 387 | 59.8% | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite`; official Python `mcp-server-sqlite==2025.4.25` fails under Python 3.14 / `mcp` 2.x.* |
| 7 | [`mysql`](../tools/mysql.md) | Repo Extract | 1 | 77 | 77 | 77 | 387 | **-402.6%** | `mysql_query` (77). *See break-even caveat below.* |
| **—** | **Cat 3 Subtotal** | **2 Local / 5 Repo** | **166** | **57,944** | **349** | **28,957** | **387 / proxy** | **—** | **`mongodb` alone = 60.1% of all database schema tokens** |

### Honest Break-Even Caveat: Why `mysql` Shows `-402.6%` When Folded Standalone

Look closely at row `#7` ([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`): it exposes a single `mysql_query` tool consuming only **77 raw tokens**. Any lazy-discovery proxy carries a fixed microkernel footprint (`387` tokens for `mcp_discover` + `mcp_invoke` in `hardfence mcp-diet`). Wrapping a 77-token server behind a dedicated 387-token proxy increases upfront overhead by **+310 tokens (`-402.6%`)**.

Two practical rules follow from that measurement:
1. **Do not wrap a single-tool SQL server standalone.** Leave `benborla/mcp-server-mysql` (`77` tok) or Anthropic's archived 1-tool Postgres server (`42` tok) unwrapped if it is your only server—or bundle it inside a **multi-server multiplexed stack** where the `387`-token proxy is already amortized across heavier servers.
2. **Watch out for multi-tool SQL packages:** By contrast, `googleapis/mcp-toolbox`'s `mysql.yaml` defines **11 typed MySQL tools** (`execute_sql`, `list_tables`, etc.), and full-featured database platforms like [`mongodb`](../tools/mongodb.md) (`34,827` tok) or [`supabase`](../tools/supabase.md) (`10,500` tok) cross the proxy break-even threshold by `27×–90×`.

---

## Category 4: Office, Knowledge, SaaS & Automation MCP Benchmark (16 Servers)

| Rank | Server (`slug`) | Source Tier | Tools | Raw Tokens | Avg / Tool | Minified | Folded | Reduction | Top Heavy Tools (Raw Tokens) & Mode Caveats |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | Repo Extract | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | `ha_manage_backup` (4,208); `ha_manage_app` (3,585); `ha_get_logs` (3,146). *Default `ENABLE_TOOL_SEARCH=false`; setting `=true` activates built-in `/catalog/search`.* |
| 2 | [`google-drive`](../tools/google-drive.md) | Repo Extract | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | `applyParagraphStyle` (1,863); `formatGoogleDocParagraph` (1,793); `styleDocTable` (1,433). *Bundles Drive, Docs, Sheets, Slides, Calendar & admin tools.* |
| 3 | [`notion`](../tools/notion.md) | Local Probe | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | `API-update-page-markdown` (1,794); `API-post-search` (1,459); `API-patch-page` (1,215) |
| 4 | [`gmail`](../tools/gmail.md) | Repo Extract | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | `draft_gmail_message` (3,899); `send_gmail_message` (3,601); `get_gmail_message_content` (1,395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | Local Probe | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | `im_v1_chat_create` (2,299); `bitable_v1_appTable_create` (2,142); `im_v1_message_create` (1,262). *Default preset 19; `-t preset.all` exposes 100+ tools.* |
| 6 | [`confluence`](../tools/confluence.md) | Local Probe | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`sooperset/mcp-atlassian` Confluence-only.* |
| 7 | [`n8n`](../tools/n8n.md) | Repo Extract | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | Local Probe | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | `hubspot-search-objects` (1,252); `hubspot-create-property` (1,180); `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | Repo Extract | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73) vs official `WordPress/mcp-adapter` (3 meta-tools).* |
| 10 | [`shopify`](../tools/shopify.md) | Local Probe | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | `learn_shopify_api` (4,209); `validate` (1,167); `feedback` (1,006). *Highest per-tool average (1,492 tok) across all 50 servers.* |
| 11 | [`salesforce`](../tools/salesforce.md) | Local Probe | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | Local Probe | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` moved to hosted `mcp.stripe.com`.* |
| 13 | [`slack`](../tools/slack.md) | Repo Extract | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | Local Probe | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | Local Probe | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | `remember` (736); `context_pack` (632); `recall` (613). *Part of 5-server workstation baseline.* |
| 16 | [`obsidian`](../tools/obsidian.md) | Local Probe | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| **—** | **Cat 4 Subtotal** | **10 Local / 6 Repo** | **537** | **271,422** | **505** | **140,662** | **387 / proxy** | **—** | **Combined Cat 3+4 = 23 servers, 703 tools, 329,366 raw tok (169,619 min)** |

### Key Patterns Across Data & Office MCPs

1. **Small tool count ≠ small token bill:** [`shopify`](../tools/shopify.md) (`@shopify/dev-mcp`) registers just **5 tools**, yet burns **7,459 tokens (`1,492` tok/tool)**—led by `learn_shopify_api` (`4,209` tokens), the highest per-tool average across all 50 servers. [`gmail`](../tools/gmail.md) (`14` tools, `14,167` tokens) similarly averages `1,012` tokens/tool because `draft_gmail_message` (`3,899`) and `send_gmail_message` (`3,601`) pack large HTML/MIME guidance blocks.
2. **Suite bundlers vs. focused single-app servers:** [`google-drive`](../tools/google-drive.md) (`piotr-agier/google-drive-mcp`) bundles Drive, Docs, Sheets, Slides, Calendar, and multi-account admin into **131 tools (`42,764` tokens)**—crossing both Cursor's 40-tool and OpenAI's 128-function caps. Meanwhile, [`wordpress`](../tools/wordpress.md) (`docdyhr/mcp-wordpress`, `73` tools, `10,384` tokens) contrasts sharply with the official `WordPress/mcp-adapter`, which avoids upfront bloat via 3 discovery meta-tools.
3. **Layer 2 (`tools/call`) risk is extreme in SaaS & Databases:** Querying an unfiltered MongoDB collection, dumping a 500-row Airtable/Google Sheet range, or reading long Gmail/Slack/Confluence threads injects massive JSON or HTML payloads into chat history—replayed on every subsequent turn.

---

## 6 MCP Token-Reduction Solutions Compared Fairly

| Solution | Primary Target | Transport & Clients | Verified Savings | Runtime / License | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Managed API & Claude Code only | **~85%** upfront ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Server-side regex/BM25 (`defer_loading: true`) (Proprietary) | Vendor-locked to Claude API & Claude Code; does not transfer to Cursor/Codex/Antigravity; no Layer 2 response compression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; any MCP client | **70%–97%** upfront schema reduction | Compiled Rust core + Python (`mcp-compressor==0.40.3`) / TS bindings (Apache-2.0) | Compiled native binary dependencies; crucial if using hosted OAuth SaaS servers (`mcp.stripe.com`, Confluence Cloud), but lacks offline session replay `autopsy`. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | `stdio`, `streamable-http`, `sse`; any MCP client | High BM25 upfront reduction; bypasses 40/128 caps | Compiled Go daemon + Web UI + TPA quarantine (MIT) | Daemon + quarantine approval adds weight for simple personal DB/notes setups; no lossless Layer 2 JSON compression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Workspace Isolation | `stdio`, `streamable-http`, `sse`; any MCP client | Depends on manual workspace split | Docker Compose + Node.js + DB + Web GUI (MIT) | Tools inside an active `"Data & CRM"` workspace still load in full; Docker/DB footprint; upstream README notes maintenance delays. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool Responses | `stdio` transparent proxy | **59.1%** on GitHub payloads; **40%–80%+** verbose JSON arrays; **22.6%** MCP result cost (0.71% full session bill) | Python `terse-mcp==0.52.2` via lossless `__terse_dict__` + `__terse_table__` (MIT) | Does not fold upfront `tools/list` schemas (`home-assistant` `88,301` or `google-drive` `42,764` stay intact alone); adds format primer; stack with a Layer 1 folder. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `16KB` cap + Audit | `stdio` only; Claude Code, Cursor, Codex CLI, Antigravity | **99.6%** on 5-server stack (`99,331 → 387`); **98.62%** on 93-tool demo (`28,050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turn) + `token-autopsy`; pure Python `>=3.11` stdlib, 0 deps, AST zero-network (MIT; PyPI `hardfence v1.1.3`) | `stdio`-only today (no Web GUI, no remote HTTP/OAuth proxy—cannot directly proxy hosted `mcp.stripe.com`); Python `>=3.11`; hard `16KB` (`16,384 B`) truncation rather than lossless JSON re-encoding. |

Documentation links: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-Second CLI Audit & Decision Matrix

```bash
# 1. Measure active DB/Office/SaaS schema footprint offline
uvx hardfence mcp-audit

# 2. Check whether schema replay or giant DB/SaaS query results drive your 7-day bill
uvx hardfence autopsy --days 7
```

- **Skip standalone folding on `<400`-token single-tool servers** like [`mysql`](../tools/mysql.md) (`77` tok) or 1-tool Postgres (`42` tok); only fold them when multiplexed inside a multi-server stack.
- **Pick Atlassian Labs `mcp-compressor`** when your Office/SaaS stack relies on remote **Streamable HTTP / OAuth** endpoints (such as hosted Stripe `0.3.x` or Atlassian Cloud).
- **Pick `mcpproxy-go`** when aggregating local databases + third-party SaaS servers with TPA quarantine and SARIF checks.
- **Pick MetaMCP** when teams need GUI-governed workspace isolation (`Finance & CRM` vs `Read-Only Analytics`) with per-tool toggles.
- **Stack Terse underneath a Layer 1 folder** when SQL/MongoDB/Airtable/Sheets queries return large repetitive row arrays that you need compressed losslessly (`40%–80%+`) rather than truncated at `16KB`.
- **Pick `hardfence` (`mcp-diet` + `token-autopsy`)** for local `stdio` stacks (`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`) needing zero-dependency `387`-token folding, a `16KB` runaway-query circuit breaker, and offline billing forensics.

---

## Frequently Asked Questions (FAQ)

### 1. When does a database MCP server actually save tokens behind a folding proxy?
Only when its raw schema footprint exceeds the proxy's microkernel cost (`387` tokens in `hardfence mcp-diet`) or when it shares one proxy with other servers. [`mongodb`](../tools/mongodb.md) (`34,827` → `387`, `-98.9%`), [`supabase`](../tools/supabase.md) (`10,500` → `387`, `-96.3%`), and [`redis`](../tools/redis.md) (`8,328` → `387`, `-95.4%`) save heavily even solo; [`mysql`](../tools/mysql.md) (`77` tokens) loses tokens (`-402.6%`) if folded alone.

### 2. How can I cut `home-assistant` (`88,301` tokens) or `feishu-lark` (`14,153` → `100+` tools) without a proxy?
Both expose built-in server flags: `ha-mcp` supports `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) to avoid loading all `87` schemas upfront, while `@larksuiteoapi/lark-mcp` defaults to a `19`-tool preset unless you pass `-t preset.all`. Use a Layer 1 proxy when mounting multiple servers together so everything shares one `387`-token surface.

### 3. Why did `notion` keep 22,030 tokens even after structural minification?
[`notion`](../tools/notion.md) (`@notionhq/notion-mcp-server`, `24` tools, `23,921` raw tokens) derives most of its weight from deeply nested block, property, and rich-text JSON Schema trees (`API-update-page-markdown` `1,794` raw / `1,330` minified), not verbose prose—making lazy discovery mandatory for real savings.

### 4. What happened with `@stripe/mcp` and `mcp-server-sqlite` compatibility?
`@stripe/mcp@0.2.5 --tools=all` is the final local `stdio` release (`22` tools, `6,357` tokens); `@stripe/mcp@0.3.x` moved definitions to hosted `https://mcp.stripe.com` (requiring HTTP/OAuth support such as `mcp-compressor` or `mcpproxy-go`). On SQLite, `jparkerweb/mcp-sqlite` (`8` tools, `962` tokens) runs cleanly, whereas the older official Python `mcp-server-sqlite==2025.4.25` fails under Python 3.14 / `mcp` 2.x.

### 5. Where can I inspect the individual benchmarks for all 23 Category 3–4 tools?
Click any slug link in the Database or Office/SaaS tables above—such as [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md), or [`gbrain`](../tools/gbrain.md)—or return to the [50-Server Master Benchmark](./50-mcp-token-benchmark.md) and [English Benchmark Index](../index.md).
