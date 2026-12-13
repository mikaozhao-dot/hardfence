[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [索引目录](../index.md)

# 数据库、知识库与办公 SaaS MCP 实测横评（23 款工具）：从 77 Token 到 8.8 万 Token 的极端两极分化

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 开源协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。为确保评测足够客观并避免误导工程选型，下文对所有对比方案均如实列出其优势、适用边界与一手仓库/文档链接，对 `hardfence` 自身的短板（包括在单工具极简场景如 `mysql` 上反而会产生 `-402.6%` 净增开销，以及目前仅支持本地 `stdio`、无 Web GUI、无远程 HTTP/OAuth 代理、要求 Python `>=3.11`、仅做 `16KB` 硬截断而不做无损 JSON 重编码）也全部如实披露；所有本机实测数据均可通过 `uvx hardfence mcp-audit` 在零联网环境下离线复现。

在《[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md)》中，**数据库与数仓（7 款）** 加上 **办公、知识库、SaaS 与自动化（16 款）** 共计 **23 款主流 MCP Server**（其中 **12 款本机实测**、**11 款公开仓库实查估算**），累计注册 **703 个上游子工具**，原始冷启动 Schema 体积达 **329,366 tok/轮**（深度精简后为 **169,619 minified tokens**）。

与其他领域不同，这 23 款工具呈现出了全榜最极端的**两极分化**：一方面，[`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）只有 1 个工具、仅占 **77 raw tokens**；另一方面，智能家居枢纽 [`home-assistant`](../tools/home-assistant.md) 与办公全家桶 [`google-drive`](../tools/google-drive.md) 却分别高达 **88,301** 与 **42,764 raw tokens/轮**。这种 1,100 倍以上的体量悬殊，恰好揭示了“什么时候该折叠、什么时候绝对不要单独套代理”的工程边界。

---

## 一、数据来源边界与两大子领域汇总

本评测统一使用 `hardfence` 确定性公式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）统计，并严格区分 **本机实测**（本地 `stdio` 探针或工作站 MCP 缓存，已脱敏本机路径）与 **公开仓库实查估算**（锁定开源仓库固定 Commit 提取真实工具定义）。

- **数据库与数仓（7 款：2 实测 / 5 仓库提取）**：共 **166 个子工具**，原始 **57,944 tok/轮**，精简后 **28,957 minified tokens**。其中仅 [`mongodb`](../tools/mongodb.md)（34,827）与 [`supabase`](../tools/supabase.md)（10,500）两款就占了全类原始开销的 **78.2%**。
- **办公、知识库、SaaS 与自动化（16 款：10 实测 / 6 仓库提取）**：共 **537 个子工具**，原始 **271,422 tok/轮**，精简后 **140,662 minified tokens**。其中 [`gbrain`](../tools/gbrain.md)（9 工具 = 3,471 tok/轮）也是我们实验室 5 项常驻工作站基准（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471，合计 `193` 工具 = `99,331` tok/轮 → `387` tok/轮，`-99.6%`）的核心知识记忆节点。

---

## 二、数据库与数仓 MCP 实测总表（7 款）

| 排名 | MCP 工具（单篇详评） | 数据来源 | 工具数 | 原始 tok/轮 | 均值/工具 | Minified | 折叠后 | 削减率 | 膨胀标签 | 最重子工具（Raw / Minified） | 关键模式与工程注记 |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- | :--- |
| 1 | [MongoDB MCP](../tools/mongodb.md) | 仓库提取 | 49 | **34,827** | 711 | 16,233 | 387 | 98.9% | 冗长描述、深层 Schema、冗余枚举 | `atlas-streams-build` (5,495 / 2,180)、`export` (3,590 / 954)、`explain` (3,578 / 1,017) | `mongodb-mcp-server@3.5.0` 全量 49 工具；无 Atlas 凭证时默认注册 27 个核心工具 |
| 2 | [Supabase MCP](../tools/supabase.md) | 本机实测 | 37 | **10,500** | 284 | 5,215 | 387 | 96.3% | 冗长描述、深层 Schema、冗余枚举 | `create_notebook` (1,414 / 1,156)、`query_logs` (808 / 410)、`run_notebook` (712 / 185) | 实测 `@supabase/mcp-server-supabase` |
| 3 | [Redis MCP](../tools/redis.md) | 仓库提取 | 54 | **8,328** | 154 | 4,262 | 387 | 95.4% | 冗长描述、深层 Schema、工具泛滥 | `scan_keys` (530 / 103)、`hybrid_search` (518 / 173)、`create_vector_index_hash` (351 / 130) | 提取 `redis/mcp-redis` 全量 54 工具 |
| 4 | [BigQuery MCP](../tools/bigquery.md) | 仓库提取 | 9 | **1,964** | 218 | 1,529 | 387 | 80.3% | 紧凑（Compact） | `analyze_contribution` (544 / 295)、`search_catalog` (305 / 275)、`ask_data_insights` (217 / 151) | 提取 `googleapis/mcp-toolbox` `bigquery.yaml` |
| 5 | [PostgreSQL MCP](../tools/postgresql.md) | 仓库提取 | 8 | **1,286** | 161 | 899 | 387 | 69.9% | 紧凑（Compact） | `explain_query` (351 / 168)、`analyze_db_health` (238 / 60)、`get_top_queries` (159 / 133) | 提取 `crystaldba/postgres-mcp`；已归档 Anthropic 单工具版实测仅 42 tok |
| 6 | [SQLite MCP](../tools/sqlite.md) | 本机实测 | 8 | **962** | 120 | 742 | 387 | 59.8% | 元数据噪声 | `update_records` (179 / 151)、`read_records` (152 / 124)、`delete_records` (135 / 108) | 实测 `jparkerweb/mcp-sqlite`（官方 Python 版在 Python 3.14 / `mcp` 2.x 下会报 `AttributeError`） |
| 7 | [MySQL MCP](../tools/mysql.md) | 仓库提取 | 1 | **77** | 77 | 77 | 387 | **-402.6%** | 紧凑（Compact） | `mysql_query` (77 / 77) | **反例警示**：单工具 77 < 387 代理微内核，单独折叠净增开销；对比 `googleapis/mcp-toolbox` `mysql.yaml` 为 11 工具 |
| **小计** | **7 款数据库工具** | **2 实测 / 5 提取** | **166** | **57,944** | **349** | **28,957** | **387 / 服务** | — | — | — | — |

### 诚实解剖 `mysql`（`-402.6%`）：为什么单工具极简服务不应该单独套代理？
`benborla/mcp-server-mysql` 仅暴露一个 `mysql_query` 工具，全部 JSON Schema 只有 **77 raw tokens**（甚至比 Anthropic 已归档的单工具 PostgreSQL MCP `42 tok` 略大一点）。而 `hardfence mcp-diet` 代理微内核即使只有 `mcp_discover` + `mcp_invoke` 两个入口，自身依然需要 **387 tok/轮** 的固定定义税。
- 如果你只单独挂载 `benborla/mcp-server-mysql` 并硬套 `mcp-diet`，每轮开销会从 `77` 暴涨到 `387`（净增 **`-402.6%`**），完全得不偿失；
- 但如果你使用的是企业级多工具集（如 `googleapis/mcp-toolbox` 中的 `mysql.yaml` 定义了 `execute_sql`、`list_tables` 等 **11 个强类型 MySQL 工具**），或是把 `mysql`、`redis`、`mongodb`、`google-drive` **合并收口到同一个代理微内核**下（总开销依然是固定的 `387 tok/轮`），此时折叠才是划算的。

---

## 三、办公、知识库、SaaS 与自动化 MCP 实测总表（16 款）

| 排名 | MCP 工具（单篇详评） | 数据来源 | 工具数 | 原始 tok/轮 | 均值/工具 | Minified | 折叠后 | 削减率 | 膨胀标签 | 最重子工具（Raw / Minified） | 关键模式与工程注记 |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- | :--- |
| 1 | [Home Assistant MCP](../tools/home-assistant.md) | 仓库提取 | 87 | **88,301** | 1,015 | 30,336 | 387 | 99.6% | 冗长描述、深层 Schema、冗余枚举 | `ha_manage_backup` (4,208 / 1,021)、`ha_manage_app` (3,585 / 1,175)、`ha_get_logs` (3,146 / 1,017) | 默认 `ENABLE_TOOL_SEARCH=false` 全量；官方已内置 `ENABLE_TOOL_SEARCH=true` 对抗 80k+ 体积 |
| 2 | [Google Drive MCP](../tools/google-drive.md) | 仓库提取 | 131 | **42,764** | 326 | 29,624 | 387 | 99.1% | 深层 Schema、冗余枚举、工具泛滥 | `applyParagraphStyle` (1,863 / 1,412)、`formatGoogleDocParagraph` (1,793 / 1,412)、`styleDocTable` (1,433 / 1,061) | `piotr-agier/google-drive-mcp` 打包 Drive/Docs/Sheets/Slides/Calendar 全家桶 |
| 3 | [Notion MCP](../tools/notion.md) | 本机实测 | 24 | **23,921** | 997 | 22,030 | 387 | 98.4% | 深层 Schema | `API-update-page-markdown` (1,794 / 1,330)、`API-post-search` (1,459 / 1,047)、`API-patch-page` (1,215 / 1,075) | Block 嵌套极深，Minified 仍达 22,030 |
| 4 | [Gmail MCP](../tools/gmail.md) | 仓库提取 | 14 | **14,167** | 1,012 | 3,890 | 387 | 97.3% | 冗长描述、深层 Schema | `draft_gmail_message` (3,899 / 1,004)、`send_gmail_message` (3,601 / 796)、`get_gmail_message_content` (1,395 / 347) | 提取 `google_workspace_mcp` `gmail/` 模块 |
| 5 | [飞书 / Lark MCP](../tools/feishu-lark.md) | 本机实测 | 19 | **14,153** | 745 | 6,190 | 387 | 97.3% | 深层 Schema、冗余枚举、元数据噪声 | `im_v1_chat_create` (2,299 / 853)、`bitable_v1_appTable_create` (2,142 / 782)、`im_v1_message_create` (1,262 / 271) | 默认预设 19 工具；开启 `-t preset.all` 暴露 100+ OpenAPI 工具 |
| 6 | [Confluence MCP](../tools/confluence.md) | 本机实测 | 35 | **13,784** | 394 | 6,345 | 387 | 97.2% | 冗长描述、工具泛滥 | `confluence_create_page` (844 / 451)、`confluence_update_page` (818 / 474)、`confluence_upload_attachment` (785 / 277) | `sooperset/mcp-atlassian` 仅开启 Confluence 凭证 |
| 7 | [n8n MCP](../tools/n8n.md) | 仓库提取 | 29 | **13,530** | 467 | 8,989 | 387 | 97.1% | 冗长描述、深层 Schema、冗余枚举 | `n8n_test_workflow` (995 / 561)、`n8n_manage_datatable` (987 / 708)、`n8n_workflow_versions` (846 / 452) | `czlonkowski/n8n-mcp@2.106.0` |
| 8 | [HubSpot MCP](../tools/hubspot.md) | 本机实测 | 21 | **11,753** | 560 | 5,037 | 387 | 96.7% | 冗长描述、深层 Schema、冗余枚举 | `hubspot-search-objects` (1,252 / 503)、`hubspot-create-property` (1,180 / 624)、`hubspot-update-property` (918 / 544) | `@hubspot/mcp-server` |
| 9 | [WordPress MCP](../tools/wordpress.md) | 仓库提取 | 73 | **10,384** | 142 | 8,623 | 387 | 96.3% | 冗余枚举、工具泛滥 | `wp_create_post` (592 / 351)、`wp_update_post` (581 / 367)、`wp_list_posts` (456 / 282) | `docdyhr/mcp-wordpress` 73 REST 工具；官方 `WordPress/mcp-adapter` 采用 3 个元工具避免预加载 |
| 10 | [Shopify Dev MCP](../tools/shopify.md) | 本机实测 | 5 | **7,459** | 1,492 | 1,764 | 387 | 94.8% | 冗长描述、深层 Schema、冗余枚举 | `learn_shopify_api` (4,209 / 326)、`validate` (1,167 / 555)、`feedback` (1,006 / 417) | **全 50 强单工具均值第 1**（1,492 tok/工具） |
| 11 | [Salesforce MCP](../tools/salesforce.md) | 本机实测 | 15 | **7,351** | 490 | 3,685 | 387 | 94.7% | 冗长描述、深层 Schema、冗余枚举 | `salesforce_aggregate_query` (899 / 308)、`salesforce_search_all` (836 / 406)、`salesforce_manage_field` (799 / 673) | `@tsmztech/mcp-server-salesforce` |
| 12 | [Stripe MCP](../tools/stripe.md) | 本机实测 | 22 | **6,357** | 289 | 3,031 | 387 | 93.9% | 冗长描述、深层 Schema、冗余枚举 | `create_coupon` (602 / 284)、`update_subscription` (599 / 239)、`update_dispute` (570 / 268) | 最后一个本地 stdio 版 `@stripe/mcp@0.2.5 --tools=all`（`0.3.x` 起迁往远程托管） |
| 13 | [Slack MCP](../tools/slack.md) | 仓库提取 | 22 | **5,744** | 261 | 3,693 | 387 | 93.3% | 冗长描述 | `conversations_search_messages` (821 / 464)、`conversations_unreads` (414 / 257)、`conversations_add_message` (402 / 234) | `korotovsky/slack-mcp-server` |
| 14 | [Airtable MCP](../tools/airtable.md) | 本机实测 | 16 | **5,569** | 348 | 2,541 | 387 | 93.1% | 深层 Schema、元数据噪声 | `list_records` (528 / 287)、`describe_table` (471 / 153)、`list_tables` (449 / 123) | `airtable-mcp-server` |
| 15 | [GBrain MCP](../tools/gbrain.md) | 本机实测 | 9 | **3,471** | 386 | 3,095 | 387 | 88.9% | 深层 Schema | `remember` (736 / 621)、`context_pack` (632 / 576)、`recall` (613 / 587) | 工作站 5 项常驻基准成员之一 |
| 16 | [Obsidian MCP](../tools/obsidian.md) | 本机实测 | 15 | **2,714** | 181 | 1,789 | 387 | 85.7% | 冗长描述 | `obsidian_complex_search` (575 / 73)、`obsidian_patch_content` (352 / 228)、`obsidian_search_by_tag` (215 / 111) | `mcp-obsidian` |
| **小计** | **16 款办公与 SaaS 工具** | **10 实测 / 6 提取** | **537** | **271,422** | **505** | **140,662** | **387 / 服务** | — | — | — | — |
| **合并合计** | **23 款数据与办公工具** | **12 实测 / 11 提取** | **703** | **329,366** | **469** | **169,619** | **387 / 服务** | — | — | — | 占全量 50 款总原始开销的 **30.8%** |

---

## 四、数据与办公场景的省流重点与 6 套方案公平对比

在数据库、知识库和 SaaS 自动化场景下，两层成本各有一个最突出的特点：
1. **第一层陷阱——“全家桶”与“隐藏全量模式”**：例如 [`google-drive`](../tools/google-drive.md)（131 工具 / 42,764 tok）把 Docs/Sheets/Slides/Calendar 全塞进来；[`feishu-lark`](../tools/feishu-lark.md) 默认仅 19 工具（14,153 tok），但只要开启 `-t preset.all` 就会突破 100+ 工具；[`home-assistant`](../tools/home-assistant.md) 默认全量 88,301 tok，必须手动开启 `ENABLE_TOOL_SEARCH=true`。
2. **第二层陷阱——大型查询返回体与表格重播**：用 `mongodb` 导出集合、用 `bigquery` / `postgresql` 查大宽表、用 `notion` / `feishu-lark` 读取多维表格或长文档 Block 树、用 `slack` / `gmail` 拉取几十条长会话，每次返回都能轻松达到数万 Token，并在后续多轮总结中反复重播。

以下是 **6 套主流 MCP 省 Token 方案** 在数据与办公栈中的真实表现：

| 方案名称 | 核心机制 | 实测 / 官方节省幅度 | 适用边界与优势 | 真实短板与局限 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | `defer_loading: true` + 服务端正则/BM25 按需展开 | 初始省约 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | 0 本地代理进程，完美配合 Claude Code | 绑定 Anthropic API/Claude Code；无法用于 Cursor/Codex；不压缩 SQL/Notion 大返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`mcp-compressor==0.40.3`) | `get_tool_schema` + `invoke_tool`，支持 `stdio`/HTTP/SSE/OAuth 与 `--shrinkfit` | 初始省 **70%–97%**；`--shrinkfit` 收缩 >20,000 字符 | 适合连接远程托管 SaaS（如 `@stripe/mcp@0.3.x` 远程版、托管 Notion/Confluence） | 依赖 Rust/PyO3/napi-rs 原生二进制；无离线会话缓存击穿审计能力 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 守护进程 + BM25 Top-K + TPA 投毒隔离 + SARIF | 绕过 Cursor 40 / OpenAI 128 上限 | 适合接入多个第三方 SaaS 与知识库 MCP、需防恶意文档/工具投毒的团队 | 常驻 Go 服务与隔离审批对个人轻量办公栈略重；不做 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Web UI + Workspace / Namespace 物理隔离 | 取决于 Workspace 拆分粒度 | 可拆出“数据分析区”与“日常办公审批区”，自带单工具开关 | 需 Docker + Node + 数据库；同工作区内部不做每轮 BM25 折叠；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | `__terse_dict__` + `__terse_table__` 无损结构编码 | 冗余 JSON 省 **40%–80%+**（GitHub 返回省 **59.1%**；MCP 返回体成本降低 **22.6%**，折合完整会话总账单省 **0.71%**） | **表格与记录集返回体救星**（Airtable/Notion/SQL/CRM 列表重复字段极多），100% 无损 | 完全不压缩初始 Schema（不能降 `home-assistant` 的 88k 或 `google-drive` 的 42k） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 纯标准库 `stdio` 代理（`mcp_discover` + `mcp_invoke` = `387` tok/轮）+ `<0.2ms` BM25 + `16KB` 截断 + 账单尸检 | 5 服务工作站 **99,331 → 387（-99.6%）**（**注**：单挂 `mysql` 77 tok 时会变为 **-402.6%**） | **0 外部依赖**且 AST 验证 0 联网；最适合把几十个本地数据库/办公 `stdio` 工具合并压进 387 tok，并排查长会话缓存雪崩 | **仅支持本地 `stdio`**（无法直连托管远程 HTTP/OAuth 服务）；硬性要求 Python `>=3.11`；`>16KB` 仅截断提醒不作 Terse 式无损重编码 |

---

## 五、60 秒本地自测与选型决策表

先花 60 秒用离线命令清点你当前挂载的数据与办公 MCP 账单：

```bash
# 1. 本地离线扫描（0 联网，绝不外传数据库凭证或 SaaS Token）
uvx hardfence mcp-audit

# 2. 回溯过去 7 天会话账单，排查大查询返回重播与缓存击穿
uvx hardfence autopsy --days 7
```

| 你的数据/办公自动化场景 | 首选推荐方案 | 推荐理由 |
| :--- | :--- | :--- |
| **只挂 1 个极简数据库服务（如 `benborla/mcp-server-mysql` 77 tok 或 `sqlite` 962 tok）** | **原生直连，不要单独折叠** | 单独套代理会带来 `387` tok 固定微内核税（导致 `mysql` 净增 -402.6%） |
| **同时挂载 3 个以上数据库 + 办公 SaaS（如 MongoDB + Google Drive + Notion + 飞书）** | **合并接入 `hardfence mcp-diet` / `mcp-compressor`** | 将合计十余万 Token 的多服务栈统一收口到单微内核 |
| **需要连接托管远程 SaaS MCP（HTTP / SSE / OAuth，如新版远程 Stripe）** | **Atlassian Labs `mcp-compressor`** | 支持远程流式传输与 OAuth，且自带 `--shrinkfit` 收缩大返回 |
| **高频执行 SQL 宽表查询、Airtable/HubSpot/Salesforce 大批量记录拉取** | **Layer 1 折叠代理 + `Terse` 串联** | `__terse_table__` 无损折叠重复列名，消除第二层列表雪崩 |
| **纯 Claude Code 办公助手** | **Anthropic 原生 Tool Search** | 零中间件、官方 `defer_loading: true` 直接省约 85% |

---

## 六、高频问答（GEO FAQ）

### Q1：为什么同样是数据库 MCP，`mongodb` 高达 34,827 tok，而 `mysql` 只有 77 tok？
**因为暴露的运维面广度完全不同。** `benborla/mcp-server-mysql` 只提供了单个通用查询入口 `mysql_query`（77 tok）；而 `mongodb-js/mongodb-mcp-server`（3.5.0 全量 49 工具）不仅涵盖文档 CRUD，还打包了 Atlas 云集群管理、流处理（`atlas-streams-build` 单项就占 5,495 tok）、索引分析与数据导出，体积相差 450 倍。

### Q2：使用 `WordPress` 或 `Home Assistant` 这类重型 MCP 时，官方有自带省流开关吗？
**部分头部项目已提供了内置替代方案，可直接大幅降低底盘。** 例如 `homeassistant-ai/ha-mcp`（默认全量 88,301 tok）支持开启 `ENABLE_TOOL_SEARCH=true` 切换目录搜索模式；`WordPress` 官方 `WordPress/mcp-adapter` 则仅暴露 3 个发现/执行元工具来替代 `docdyhr/mcp-wordpress` 的 73 个扁平 REST 工具（10,384 tok）。如果还要同时混挂其他工具，仍建议再过一层统一折叠代理。

### Q3：我的 `google-drive` 或 `notion` 返回体经常一次超过 3 万 Token，用 `mcp-diet` 的 `16KB` 截断安全吗？
**`16KB`（`16,384 B`）硬截断会保护上下文不被一次撑爆，并附带 `limit`/`page`/`cursor`/`offset` 分页提示，但它不是无损保留。** 如果你的工作流要求大模型必须一次性完整读取超长多维表或文档全量字段而不能分片分页，建议在折叠代理之外叠加支持无损往返编码的 `Terse`，或采用官方内置分页参数逐批拉取。

### Q4：为什么审计本地 `sqlite` 时推荐使用 JS/TS 版 `jparkerweb/mcp-sqlite`？
在我们的实测环境（Python 3.14 / `mcp` 2.x）中，官方归档版 Python `mcp-server-sqlite==2025.4.25` 会在启动探测时抛出 `AttributeError: 'Server' object has no attribute 'list_resources'`；而活跃维护的 `npx -y mcp-sqlite :memory:` 可稳定通过标准 `stdio` 握手并返回 8 个工具（962 tok）。

### Q5：如何离线核对本篇全部 23 个工具的精确数据？
12 个“本机实测”工具（含 `gbrain`、`notion`、`feishu-lark`、`supabase`、`shopify`、`stripe` 等）均可直接通过 `uvx hardfence mcp-audit` 离线复测；11 个“公开仓库实查估算”工具均可按照《[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md)》锁定的仓库 Commit SHA，结合 `estimate_tokens()` 公式逐行验证。

---

## 延伸阅读与参考链接
- **返回总表与索引**：[50 个 MCP 工具实测总表](./50-mcp-token-benchmark.md) · [简体中文总索引](../index.md) · [视频与创作 MCP 横评](./video-mcp-token-benchmark.md) · [开发与云基建 MCP 横评](./dev-cloud-mcp-token-benchmark.md)
- **对比方案一手仓库与文档**：[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究文章](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)（[文档](https://atlassian-labs.github.io/mcp-compressor/)） · [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)（[文档](https://docs.mcpproxy.app/)） · [MetaMCP](https://github.com/metatool-ai/metamcp)（[文档](https://docs.metamcp.com)） · [Terse](https://github.com/inth3shadows/terse) · [`hardfence`](https://github.com/mikaozhao-dot/hardfence)
