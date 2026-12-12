[简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [Index](../index.md)

# 50-Server MCP Token Consumption Benchmark: 2,453 Tools, 1,070,315 Raw Tokens/Turn, and How 6 Tool-Reduction Architectures Compare

Connecting Model Context Protocol (MCP) servers to Claude Code, Cursor, Codex CLI, or Antigravity turns an LLM into an operator across video timelines, cloud control planes, observability dashboards, databases, and enterprise SaaS APIs. It also injects a silent, recurring input-token tax into every single turn. Every MCP client queries `tools/list` at startup and places the full JSON Schema array into the model's system prefix—long before the user writes a prompt or opens a file.

To quantify that tax empirically rather than relying on anecdotes, we audited **50 real-world MCP servers** across four operational domains—**Video & Creative (12)**, **Browser, Dev & Cloud Infra (15)**, **Database & Data Warehouse (7)**, and **Office, Knowledge, SaaS & Automation (16)**. Together, those 50 servers expose **2,453 upstream tools** consuming **1,070,315 raw schema tokens per turn** (**522,162 tokens** even after structural JSON minification). When routed behind a deterministic two-tool lazy-discovery microkernel (`hardfence mcp-diet`), per-server upfront overhead collapses to a fixed **387 tokens/turn**.

> **Disclosure:** I am the author of [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT open-source; historical benchmark baseline `v1.1.3`, current verified release `v1.1.6` on PyPI & GitHub Releases as of 2026-12-13; not published on the npm registry—GitHub package install only; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Every alternative below—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, and Terse—is evaluated fairly with its verified strengths, honest tradeoffs, and primary repository or documentation links. `hardfence`'s own limitations—`stdio`-only transport, no Web GUI or remote HTTP/OAuth proxy, Python `>=3.11` requirement, and a default `16 KiB` (`16,384 B`) cap on serialized call results (not a full-transport limit)—are documented equally transparently. For an offline demonstration after installation, run `hardfence demo all` (`uvx` may download on first run; `mcp-audit` starts configured `stdio` upstream servers, so audit trusted configs only as they may access the network or incur charges).

---

## Methodology & Data Provenance Boundary

Every figure in this benchmark was computed deterministically from captured `tools/list` JSON definitions using `hardfence`'s zero-dependency estimator (`schema_minifier.py`, `estimate_tokens()`):

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

Here `utf8_bytes` is the serialized UTF-8 byte length of the tool's name, description, and JSON Schema parameters, and `punct_count` counts structural JSON punctuation characters (`{}[]:,"`). Structural minification is measured using `minify_tool_schema()`, which strips verbose prose descriptions, metadata keys, and redundant wrapper hints while preserving required field names, types, and shallow parameter shapes.

To maintain strict empirical provenance, all 50 entries are partitioned into two clearly labeled evidence tiers:

1. **Local Workstation Probe (`local_measured` — 30 servers):** Captured directly from live `stdio` MCP server processes on a macOS production workstation (`mcp_probe.probe_server`) or from persisted Antigravity workstation MCP schema caches. Local home directory prefixes are omitted for workstation hygiene and replaced with generic probe or cache identifiers.
2. **Public Repo Schema Extraction (`public_repo_extracted` — 20 servers):** Extracted directly from pinned upstream GitHub commits, official tool snapshot files, or published npm package builds when a local daemon, cloud SaaS credential, or desktop runtime was unavailable. Exact commit SHAs and source file paths are documented in each individual tool review.

### Category Overview & Cross-Domain Distribution

| Category Roundup | Servers (`Local` / `Repo`) | Upstream Tools | Raw Tokens / Turn | Minified Tokens | Folded Proxy (`mcp-diet`) | Heaviest Server in Category |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [Video & Creative](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233,353 | 123,668 | 387 / proxy | [`davinci-resolve`](../tools/davinci-resolve.md) (37 tools, 39,780) |
| [Browser, Dev & Cloud Infra](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1,064 | 507,596 | 228,875 | 387 / proxy | [`sentry`](../tools/sentry.md) (90,743) |
| [Database & Data Warehouse](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57,944 | 28,957 | 387 / proxy | [`mongodb`](../tools/mongodb.md) (34,827) |
| [Office, Knowledge, SaaS & Automation](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271,422 | 140,662 | 387 / proxy | [`home-assistant`](../tools/home-assistant.md) (88,301) |
| **All 50 Benchmarked Servers** | **50 (30 / 20)** | **2,453** | **1,070,315** | **522,162** | **387 / stack** | **`sentry` (90,743)** |

Three structural findings jump out from the aggregate numbers:

- **Dev & Cloud + SaaS dominate schema volume:** Category 2 (`507,596` tokens, `47.4%` of total) and Category 4 (`271,422` tokens, `25.4%`) combine with Category 1 (`233,353` tokens, `21.8%`) to produce **94.6%** of all upfront schema weight.
- **Minification alone only buys ~51%:** Stripping prose and metadata shrinks the 50-server catalog from `1,070,315` to `522,162` tokens (`-51.2%`). That still leaves over half a million tokens of static JSON Schema—more than 2.5× a 200k context window.
- **Hard client caps trigger long before context limits:** Five servers in this study exceed **Cursor's 40-tool cap** on their own by wide margins ([`premiere-pro`](../tools/premiere-pro.md) at 283, [`linear`](../tools/linear.md) at 198, [`cloudflare`](../tools/cloudflare.md) at 172, [`github`](../tools/github.md) at 158, [`azure`](../tools/azure.md) at 133), and those same five servers also breach **OpenAI's 128-function limit** single-handedly.

---

## Real Workstation Baseline: 5 Resident Servers (99,331 → 387 Tokens/Turn)

Before evaluating all 50 servers individually, consider what happens on a single real-world creative and engineering workstation running five always-on MCP servers simultaneously:

| MCP Server | Source Tier | Role in Pipeline | Tools | Raw Tokens / Turn | Avg / Tool | Minified Tokens | Folded (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Local Probe | NLE timeline, Color page, Media Pool, Deliver | 37 | 39,780 | 1,075 | 3,411 | 387 (-99.0%) |
| [`libtv`](../tools/libtv.md) | Local Probe | Generative video/image canvas & storyboards | 70 | 38,413 | 549 | 23,787 | 387 (-99.0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Local Probe | Live browser inspection & publishing checks | 33 | 9,165 | 278 | 6,073 | 387 (-95.8%) |
| [`editroom`](../tools/editroom.md) | Local Probe | Cut assembly, captions & audio helpers | 44 | 8,502 | 193 | 6,792 | 387 (-95.4%) |
| [`gbrain`](../tools/gbrain.md) | Local Probe | Project knowledge base & persistent memory | 9 | 3,471 | 386 | 3,095 | 387 (-88.9%) |
| **5-Server Resident Subtotal** | **Local Probe** | **Always-on workstation stack** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** |
| *(Optional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Local Probe | Local ComfyUI node workflow bridge | +39 | ≈ +19,341 | 496 | +3,909 | Included in 387 |
| **6-Server Expanded Stack** | **Local Probe** | **Full NLE + ComfyUI node workstation** | **232** | **118,672 (>118k)** | **512** | **47,067** | **387 (-99.7%)** |

*(Telemetry note on [`comfy-mcp`](../tools/comfy-mcp.md): the locked canonical baseline is `39` tools ≈ `19,341` tok/turn; a live stdio probe against local `comfy_mcp` v0.10.0 measures `39` tools = `17,510` raw tokens, reflecting minor upstream docstring trimming while preserving the same 39-tool surface.)*

Without lazy folding, mounting those five resident servers consumes **99,331 estimated schema tokens on Turn 1**—nearly half of a 200k-token context window—before the model reads a single line of user code or project data. Multiplexed through `hardfence mcp-diet`, all 193 upstream tools sit behind two compact microkernel tools (`mcp_discover` + `mcp_invoke`), cutting upfront schema overhead from **99,331 → 387 tokens/turn (-99.6%)**. *(Scope note: `99,331 → 387` measures only the estimated schema size difference between those 193 workstation tools and the proxy entry; it does not equal fixed per-turn billing, 99.6% real-world cost savings, or model performance gains—actual savings depend on prompt caching, model pricing, discovery/invocation traffic, and retries.)*

---

## Complete 50-Tool MCP Token Benchmark Table

The master table below ranks all **50 benchmarked MCP servers** from highest to lowest upfront `raw_tokens` per turn. Every row links to its dedicated single-tool benchmark deep-dive and documents exact `folded_tokens` (`387`), `reduction_pct` (single-server fold comparison), bloat diagnosis tags, top heavy tool definitions, and critical configuration caveats.

| Rank | Server (`slug`) | Category | Source Tier | Tools | Raw Tokens | Avg / Tool | Minified | Folded | Reduction | Bloat Tags | Top Heavy Tools (Raw Tok) & Mode Caveats |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | Dev & Cloud | Local Probe | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | Verbose prose, Deep schemas, Redundant enums | `get_issue_details` (5,295); `get_alert_rule` (2,966); `get_issue_activity` (2,304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | Office & SaaS | Repo Extract | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | Verbose prose, Deep schemas, Redundant enums | `ha_manage_backup` (4,208); `ha_manage_app` (3,585); `ha_get_logs` (3,146). *Default `ENABLE_TOOL_SEARCH=false`; built-in `=true` mode mitigates this.* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | Dev & Cloud | Local Probe | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | Deep schemas, Redundant enums, Tool sprawl | `linear_searchIssues` (2,098); `linear_updateDocument` (1,134); `linear_createManagedOAuthApplication` (1,016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` has 5 tools.* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | Dev & Cloud | Local Probe | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | Verbose prose, Deep schemas, Redundant enums | `get_window_state` (3,995); `start_session` (2,428); `drag` (2,263). *Live probe `63,122` tok vs Antigravity cache snapshot `41,836` tok.* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | Dev & Cloud | Repo Extract | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | Deep schemas, Redundant enums, Tool sprawl | `query_worker_observability` (1,997); `get_bots_data` (1,506); `get_http_data` (1,496). *Domain workers aggregate; newer `cloudflare/mcp` uses a 2-tool Code Mode facade.* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | Dev & Cloud | Local Probe | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | Verbose prose, Deep schemas, Redundant enums | `jobs_search` (3,562); `firecrawl_search` (3,114); `firecrawl_research_lookup_protein` (2,987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | Dev & Cloud | Repo Extract | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | Verbose prose, Deep schemas, Redundant enums | `azmcp_cloudarchitect_design` (1,397); `azmcp_deploy_architecture_diagram_generate` (1,188). *Extracted `--mode all` (133 cmds); default `namespace` mode uses ~32 routers.* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | Dev & Cloud | Repo Extract | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | Deep schemas, Redundant enums, Metadata noise | `projects_write` (2,125); `custom_properties_write` (1,176); `issue_write` (1,138). *158 unique tools from 159 snapshots (excluding 7 `*_output.snap`).* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | Office & SaaS | Repo Extract | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | Deep schemas, Redundant enums, Tool sprawl | `applyParagraphStyle` (1,863); `formatGoogleDocParagraph` (1,793); `styleDocTable` (1,433). *Bundles Drive, Docs, Sheets, Slides, Calendar & admin.* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | Video & Creative | Local Probe | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | Verbose prose, Metadata noise, Tool sprawl | `timeline` (6,142); `resolve_control` (3,342); `media_analysis` (3,036). *5-server resident baseline.* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | Video & Creative | Local Probe | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | Verbose prose, Deep schemas, Redundant enums | `ask_followup_questions` (2,049); `export_video` (1,994); `update_node` (1,740). *5-server resident baseline.* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | Video & Creative | Local Probe | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | Deep schemas, Redundant enums, Metadata noise | `build_brand_spot_from_mogrt_and_assets` (1,272); `assemble_product_spot` (1,140). *`PREMIERE_MCP_TOOLSET=full` (283) vs default 5-tool search mode (839 tok).* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | Database | Repo Extract | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | Verbose prose, Deep schemas, Redundant enums | `atlas-streams-build` (5,495); `export` (3,590); `explain` (3,578). *Full 49-tool catalog vs 27 core tools without Atlas creds.* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | Video & Creative | Repo Extract | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | Verbose prose, Deep schemas, Redundant enums | `manage_physics` (2,332); `manage_ui` (2,081); `manage_graphics` (1,928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | Office & SaaS | Local Probe | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | Deep schemas | `API-update-page-markdown` (1,794); `API-post-search` (1,459); `API-patch-page` (1,215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | Dev & Cloud | Local Probe | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | Verbose prose, Tool sprawl | `jira_update_issue` (1,210); `jira_get_issue` (1,030); `jira_update_proforma_form_answers` (829). *`mcp-atlassian` with Jira-only credentials.* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | Video & Creative | Local Probe | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | Verbose prose, Deep schemas, Redundant enums | `animate-to-audio` (1,634); `animate-from-data` (1,592); `populate-template` (1,355). *`a-y-ibrahim/after-effects-mcp@1.13.0`; `Dakkshin` fork exposes 13 tools.* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | Video & Creative | Local Probe | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | Verbose prose, Deep schemas, Metadata noise | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Canonical baseline 19,341 tok; local v0.10.0 probe 17,510 tok.* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | Dev & Cloud | Local Probe | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | Deep schemas, Redundant enums, Tool sprawl | `create_merge_request_thread` (1,713); `list_issues` (903); `list_merge_requests` (844). *Default 40 core tools; optional toolsets expand to 288.* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | Office & SaaS | Repo Extract | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | Verbose prose, Deep schemas | `draft_gmail_message` (3,899); `send_gmail_message` (3,601); `get_gmail_message_content` (1,395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | Office & SaaS | Local Probe | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | Deep schemas, Redundant enums, Metadata noise | `im_v1_chat_create` (2,299); `bitable_v1_appTable_create` (2,142); `im_v1_message_create` (1,262). *Default preset 19; `-t preset.all` expands to 100+ tools.* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | Office & SaaS | Local Probe | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | Verbose prose, Tool sprawl | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`mcp-atlassian` with Confluence-only credentials.* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | Office & SaaS | Repo Extract | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | Verbose prose, Deep schemas, Redundant enums | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | Office & SaaS | Local Probe | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | Verbose prose, Deep schemas, Redundant enums | `hubspot-search-objects` (1,252); `hubspot-create-property` (1,180); `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | Video & Creative | Repo Extract | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | Verbose prose, Tool sprawl | `set_blueprint_variable_properties` (1,888); `add_node` (1,277); `set_node_property` (1,209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | Database | Local Probe | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | Verbose prose, Deep schemas, Redundant enums | `create_notebook` (1,414); `query_logs` (808); `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | Office & SaaS | Repo Extract | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | Redundant enums, Tool sprawl | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` vs official 3-meta-tool `WordPress/mcp-adapter`.* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | Video & Creative | Local Probe | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | Verbose prose, Redundant enums | `edit` (4,798); `inspect` (587); `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | Dev & Cloud | Local Probe | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | Verbose prose, Deep schemas, Redundant enums | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587). *5-server resident baseline.* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | Video & Creative | Local Probe | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | Verbose prose, Deep schemas, Tool sprawl | `set_transform` (1,109); `set_effects` (727); `export` (520). *5-server resident baseline.* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | Database | Repo Extract | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | Verbose prose, Deep schemas, Tool sprawl | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | Office & SaaS | Local Probe | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | Verbose prose, Deep schemas, Redundant enums | `learn_shopify_api` (4,209); `validate` (1,167); `feedback` (1,006). *Highest per-tool average (1,492 tok) across all 50 servers.* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | Office & SaaS | Local Probe | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | Verbose prose, Deep schemas, Redundant enums | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | Dev & Cloud | Repo Extract | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | Verbose prose | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Default `core`+`config` (23); optional toolsets add 43+ tools.* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | Video & Creative | Repo Extract | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | Verbose prose, Deep schemas | `add_text_segment` (1,434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | Office & SaaS | Local Probe | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | Verbose prose, Deep schemas, Redundant enums | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` moved to hosted endpoint.* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | Dev & Cloud | Local Probe | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | Deep schemas, Metadata noise, Tool sprawl | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | Dev & Cloud | Local Probe | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | Verbose prose, Deep schemas, Metadata noise | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | Office & SaaS | Repo Extract | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | Verbose prose | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | Office & SaaS | Local Probe | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | Deep schemas, Metadata noise | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | Video & Creative | Local Probe | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | Verbose prose, Redundant enums, Metadata noise | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | Office & SaaS | Local Probe | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | Deep schemas | `remember` (736); `context_pack` (632); `recall` (613). *5-server resident baseline.* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | Dev & Cloud | Repo Extract | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | Deep schemas | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | Office & SaaS | Local Probe | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | Verbose prose | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | Dev & Cloud | Repo Extract | 3 | 2,266 | 755 | 331 | 387 | 82.9% | Verbose prose, Deep schemas | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server`; `aws-iac` adds 8 tools (4,770 tok) and `ccapi` adds 14.* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | Database | Repo Extract | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | Compact | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | Database | Repo Extract | 8 | 1,286 | 161 | 899 | 387 | 69.9% | Compact | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp` vs archived 1-tool Anthropic server (42 tok).* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | Video & Creative | Local Probe | 2 | 1,141 | 570 | 541 | 387 | 66.1% | Deep schemas | `download_figma_images` (803); `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | Database | Local Probe | 8 | 962 | 120 | 742 | 387 | 59.8% | Metadata noise | `update_records` (179); `read_records` (152); `delete_records` (135). *Measured `jparkerweb/mcp-sqlite`; official Python pkg fails on Python 3.14 / `mcp` 2.x.* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | Database | Repo Extract | 1 | 77 | 77 | 77 | 387 | **-402.6%** | Compact | `mysql_query` (77). *Standalone folding adds overhead (77 < 387); only fold when bundled inside a multi-server stack. Contrast `googleapis/mcp-toolbox` MySQL (11 tools).* |

---

## Why Token Bills Explode: Layer 1 (`tools/list`) vs. Layer 2 (`tools/call`)

Looking closely at the 50-server distribution exposes a critical engineering distinction: **solving upfront schemas does not automatically solve runtime payloads**, and vice versa.

### Layer 1: Upfront Schema Tax & Why Prompt Caching Fails to Save You

Every MCP client registers `tools/list` definitions in the immutable system prefix. Two extreme examples show how quickly that tax compounds:

- **[`sentry`](../tools/sentry.md) (79 tools, 90,743 tokens):** A single tool definition (`get_issue_details`) consumes **5,295 tokens** on its own because it embeds exhaustive markdown instructions, nested filter enums, and organization/project resolution rules.
- **[`home-assistant`](../tools/home-assistant.md) (87 tools, 88,301 tokens):** With `ENABLE_TOOL_SEARCH=false` (its default), five admin tools alone (`ha_manage_backup`, `ha_manage_app`, `ha_get_logs`, `ha_get_integration`, `ha_set_integration`) burn **16,699 tokens** before a smart-home command even runs.

Many teams assume Anthropic or OpenAI **Prompt Caching** reduces this to rounding noise. In real workflows, prompt caching breaks along four common fault lines:

1. **5-minute TTL expirations:** Reading a code review, waiting for a DaVinci ProRes render, or stepping away to inspect a CI build expires the cache, turning the next one-line prompt into a full uncached write across 50k–100k schema tokens.
2. **Subagent and parallel worker fan-out:** Every spawned subagent or headless `cli` run pays cold-start prefix costs independently.
3. **Server restarts and tool reordering:** Reconnecting a crashed MCP server or toggling an environment flag shifts the system prefix hash and forces a complete cache rebuild.
4. **Attention dilution and hard limits:** Even on a cache hit, 150–280 schemas inside the active window degrade tool selection accuracy and breach Cursor's 40-tool or OpenAI's 128-function walls.

At the opposite end of the spectrum sits **[`mysql`](../tools/mysql.md)** (`benborla/mcp-server-mysql`): a single `mysql_query` tool costing just **77 tokens**. Wrapping a 77-token server in a standalone `387`-token proxy produces a **-402.6% negative savings**—an important break-even boundary. Standalone lazy folding only pays off once a server exceeds ~`400+` schema tokens (or when multiple small servers are aggregated behind one shared `387`-token proxy).

### Layer 2: Runtime Response Snowball (`tools/call`)

Once a tool executes, **Layer 2** begins. Calling `github` to list pull requests, `sentry` to dump an error event, `google-drive` to read spreadsheet cells, or `davinci-resolve` to list timeline clips injects kilobytes of repetitive JSON arrays into the conversation transcript. Unlike shell logs that scroll out of a command window, every `tools/call` output stays in message history and is **replayed on every subsequent turn** until context compaction kicks in.

---

## 6 MCP Token-Reduction Solutions Compared Fairly

No single architecture solves every constraint across transports, clients, security, and Layer 2 payload compression. Below is a verified engineering comparison across all six leading approaches.

| Solution | Primary Target | Transport & Clients | Mechanism & Interface | Verified Savings | Runtime / License | Honest Tradeoffs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Managed API & Claude Code only | Marks tools/`mcp_toolset` with `defer_loading: true`; regex (`tool_search_tool_regex_20251119`) or BM25 (`tool_search_tool_bm25_20251119`) | **~85%** upfront reduction ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Built-in server-side API (Proprietary) | Vendor-locked to Claude API & Claude Code; does not transfer to Cursor/Codex/Antigravity; no Layer 2 response compression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in Layer 2 cap | `stdio`, `streamable-http`, `sse`, OAuth; any MCP client | `get_tool_schema` + `invoke_tool` facade with `low`/`medium`/`high`/`max` compression + `--shrinkfit` (>20k chars) | **70%–97%** upfront schema reduction | Compiled Rust core + Python (`mcp-compressor==0.40.3`)/TS bindings (Apache-2.0) | Relies on compiled native binaries; no offline session replay billing autopsy or prompt-cache collapse forensics. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Security | `stdio`, `streamable-http`, `sse`; any MCP client | Local Go daemon with BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`/`write`/`destructive`) + TPA quarantine & SARIF | High upfront reduction via BM25; bypasses 40/128 caps | Compiled Go binary + Web UI / macOS tray (MIT) | Daemon lifecycle + quarantine approval workflow add weight for solo local setups; no lossless Layer 2 JSON compression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** ([docs](https://docs.metamcp.com)) | Layer 1: Server Isolation | `stdio`, `streamable-http`, `sse`; any MCP client | Web GUI gateway grouping servers into Namespaces & Workspaces (`ServerName__toolName`) + per-tool toggles | Depends on workspace split granularity | Docker Compose + Node.js + backing DB (MIT) | No automatic per-turn BM25 folding inside an active workspace; heavy infra footprint; upstream README notes maintenance delays. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Responses | `stdio` transparent proxy; any stdio client | Lossless structural serialization (`__terse_dict__` + `__terse_table__`) + cross-call deltas (`terse-mcp==0.52.2`) | **59.1%** on GitHub API payloads; **40%–80%+** verbose JSON; **22.6%** MCP result cost (0.71% full session bill) | Python `terse-mcp` package (MIT) | Does not fold `tools/list` schemas (Layer 1 stays 100% intact); adds a one-time format primer; must stack with a Layer 1 folder. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(author)* | Layer 1 + `16 KiB` result cap + Forensics | `stdio` only; Claude Code, Cursor, Codex CLI, Antigravity | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turn, `<0.2ms` Okapi BM25 `k1=1.5, b=0.75`, depth-tiered minifier, `16 KiB` serialized call-result cap) + `token-autopsy` + 3 hooks | **99.6%** schema size diff on 5-server workstation (`99,331 → 387`); **98.62%** on synthetic 93-tool demo (`28,050 → 387`) | Pure Python `>=3.11` stdlib, 0 deps, AST explicit-import check (MIT; benchmarked `v1.1.3`, current verified `v1.1.6` as of 2026-12-13; npm unpublished) | `stdio`-only today (no Web GUI, no remote HTTP/OAuth proxy); requires Python `>=3.11`; default `16 KiB` (`16,384 B`) serialized call-result cap (not a full-transport limit) rather than lossless JSON re-encoding; AST checks explicit imports only, not child-process traffic. |

### Architectural Tradeoffs Worth Calling Out

- **If you want zero local middleware on Claude:** Anthropic's `defer_loading` is the cleanest first-party option and preserves prompt-cache boundaries natively—though its **~85%** reduction trails `mcp-diet`'s **99%+** folding on giant multi-server stacks and stops working the moment you switch to Cursor or Codex.
- **If you need remote Streamable HTTP or OAuth:** Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) (`--shrinkfit` included) and [`mcpproxy-go`](https://docs.mcpproxy.app/) cover remote transports that `hardfence` and `terse` deliberately exclude from their `stdio`-only surface.
- **If you want security quarantine for untrusted community servers:** [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) pairs BM25 discovery with Tool Poisoning Attack (TPA) quarantine and optional Snyk/Semgrep/Trivy SARIF scans, whereas `hardfence` focuses on local `egress-shield`, `atomic-edit-guard`, and `slop-gate` hooks.
- **If Layer 2 payloads dominate your bills:** Stack [`terse`](https://github.com/inth3shadows/terse) underneath a Layer 1 folder (`mcp-diet`, `mcp-compressor`, or `defer_loading`). As Terse's own telemetry notes, Layer 2 compression cuts MCP result tokens by `22.6%` (`59.1%` on GitHub lists), while translating to `0.71%` of total Claude Code session bills when prompt-cached turns already dominate—proof that you must audit *where* your session actually burns tokens before optimizing blindly.

---

## 60-Second CLI Audit Playbook & Decision Matrix

Before installing any proxy, measure your local config (`uvx` may download on first run; for an offline demo after installation, run `hardfence demo all`; `mcp-audit` launches configured `stdio` upstream servers—only audit trusted configs, as upstream processes may access the network, inherit environment variables, or incur charges):

```bash
# 1. Measure active MCP schema weight per server & per tool (read-only, offline)
uvx hardfence mcp-audit

# 2. Attribute 7 days of historical session burn (schema replay vs cache collapse vs tool responses)
uvx hardfence autopsy --days 7
```

Use two concrete empirical thresholds when reading `mcp-audit` output:
- **Single-server threshold (`>5,000 tok/turn`):** Every server ranked `#1` ([`sentry`](../tools/sentry.md), 90,743) through `#41` ([`blender`](../tools/blender.md), 5,551) exceeds `5,000` tokens on Turn 1 and benefits immediately from lazy folding.
- **Stack threshold (`>15,000 tok/turn` or `>40 tools`):** Even compact servers like [`postgresql`](../tools/postgresql.md) (`1,286`), [`sqlite`](../tools/sqlite.md) (`962`), and [`mysql`](../tools/mysql.md) (`77`) belong behind a shared `387`-token multiplexed proxy once stacked alongside heavier SaaS or cloud bridges—whereas folding [`mysql`](../tools/mysql.md) *alone* loses tokens (`-402.6%`).

### Scenario Decision Matrix

| Your Operational Constraint | Recommended Architecture | Why It Fits |
| :--- | :--- | :--- |
| Exclusive Claude Code / Anthropic Messages API stack | **Anthropic Tool Search (`defer_loading: true`)** | Native ~85% reduction with zero proxy processes |
| Remote Streamable HTTP / SSE / OAuth servers across multiple IDEs | **Atlassian Labs `mcp-compressor`** | Rust core, `stdio` + HTTP + OAuth + `--shrinkfit` |
| Untrusted third-party MCPs requiring TPA quarantine & SARIF | **`mcpproxy-go`** | Go daemon + BM25 + Tool Poisoning Attack quarantine |
| Multi-team workspace switching with a browser dashboard | **MetaMCP** | Visual Web GUI for isolated Namespaces & Workspaces |
| Large repetitive JSON arrays (`github`, `sentry`, timelines) after Layer 1 is folded | **Terse** (stacked under a Layer 1 folder) | Lossless `__terse_dict__`/`__terse_table__` (59.1% on GitHub) |
| Air-gapped / zero-dep local `stdio` stack + session forensics | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 external deps, `387` tok/turn ceiling, `16KB` rail, `autopsy` |

---

## Frequently Asked Questions (FAQ)

### 1. How many tokens do 50 popular MCP servers consume if mounted together?
Across the 50 MCP servers audited in this dataset (`30` local workstation probes and `20` pinned public repository extractions), the combined catalog exposes **2,453 upstream tools** totaling **1,070,315 raw schema tokens per turn** (**522,162 tokens** even after structural JSON minification). Folding them behind a lazy BM25 proxy (`hardfence mcp-diet`) collapses the upfront tool surface to **387 tokens/turn**.

### 2. Why did `mysql` show `-402.6%` reduction when folded standalone?
Because `benborla/mcp-server-mysql` exposes a single `mysql_query` tool weighing just **77 tokens**. Any two-tool discovery proxy (`mcp_discover` + `mcp_invoke`) carries a fixed microkernel footprint (`387` tokens in `hardfence mcp-diet`). Folding a `77`-token server in isolation adds `310` tokens of overhead (`-402.6%`). Lazy proxies only produce net savings when the summed upstream schemas exceed `387` tokens—ideally `>1,000–5,000+` tokens or across multi-server stacks.

### 3. Does JSON minification solve MCP schema bloat without lazy discovery?
No. Across all 50 servers, aggressive structural minification (`minify_tool_schema()`) cuts raw schemas from `1,070,315` to `522,162` tokens (`-51.2%`), and on high-density APIs like [`notion`](../tools/notion.md) (`23,921 → 22,030`) or [`docker`](../tools/docker.md) (`3,232 → 3,151`), parameter structures leave little prose to strip. You still hit Cursor's 40-tool limit and OpenAI's 128-function limit unless schemas are lazily retrieved on demand.

### 4. Which MCP category burns the most tokens per turn?
**Browser, Dev & Cloud Infra** is the single largest category in our 50-server audit, totaling **507,596 raw tokens/turn** across 15 servers (`1,064` tools)—nearly half (`47.4%`) of the entire dataset, led by [`sentry`](../tools/sentry.md) (`90,743`), [`linear`](../tools/linear.md) (`77,477`), and [`cua-driver`](../tools/cua-driver.md) (`63,122`). Explore the full breakdown in the [Browser, Dev & Cloud MCP Benchmark](./dev-cloud-mcp-token-benchmark.md).

### 5. How can I reproduce these numbers on my own `.mcp.json` safely?
Run `uvx hardfence mcp-audit` in your terminal (`uvx` may download on first run; after installation, `hardfence demo all` runs offline). `hardfence` uses Python `>=3.11` standard library modules and `arena/verify_all.py` checks listed explicit imports for forbidden network modules, **however** `mcp-audit` starts configured `stdio` upstream servers to read `tools/list`—only audit trusted configurations, as upstream servers may access the network or incur fees. Then run `uvx hardfence autopsy --days 7` to inspect historical session logs (note: our separate [Hardfence Arena regression report](https://mikaozhao-dot.github.io/hardfence/arena/) documents two 8-case suites—rule-fix cases improving from `4/8` off to `5/8` in `v1.1.5` and `8/8` in `v1.1.6`, plus selected historical bug replays—not a blind model benchmark or cost-benefit study).

---

## Navigation & Category Deep-Dives

- **Category Roundups:** [Video & Creative MCP Benchmark (12 Tools)](./video-mcp-token-benchmark.md) · [Browser, Dev & Cloud MCP Benchmark (15 Tools)](./dev-cloud-mcp-token-benchmark.md) · [Database & Office/SaaS MCP Benchmark (23 Tools)](./data-office-mcp-token-benchmark.md)
- **Benchmark Index:** [English Benchmark Index](../index.md) · [简体中文总表](../../zh-CN/roundups/50-mcp-token-benchmark.md)
