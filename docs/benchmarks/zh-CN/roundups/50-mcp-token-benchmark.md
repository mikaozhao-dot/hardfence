[English](../../en/roundups/50-mcp-token-benchmark.md) | [索引目录](../index.md)

# 50 个 MCP 工具实测总表：Token 上下文膨胀分析与工程化压缩评测

> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 开源协议；历史评测基线 `v1.1.3`，2026-12-13 核实当前 PyPI / GitHub Release 版本为 `v1.1.6`；npm 注册表未发布，仅提供 GitHub 安装包；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。为确保评测客观可信，下文对所有对比方案均如实列出其架构优势、适用边界与一手仓库/文档链接，对 `hardfence` 自身的短板（目前仅支持本地 `stdio`、无 Web GUI、无远程 HTTP/OAuth 代理、硬性要求 Python `>=3.11`、默认 `16 KiB` 仅约束序列化调用结果而非全传输上限）也同样如实披露。安装后离线演示请用 `hardfence demo all`（`uvx` 首次运行可能下载；`mcp-audit` 会按配置启动上游 `stdio` 服务，请仅审计可信配置，上游进程可能联网或产生费用）。

当 AI 编码与自动化助手（Claude Code、Cursor、Codex CLI、Antigravity）从“只读几个本地文件”走向“同时挂载视频剪辑、云原生运维、缺陷追踪、数据库与办公 SaaS”时，MCP（Model Context Protocol）带来的上下文账单膨胀会迅速从隐性成本变成生产瓶颈。许多团队在排查为什么 200k 上下文窗口几十分钟就触顶、或者为什么开启了 Prompt Caching 依然产生高额账单时，往往只盯着对话正文，却忽略了每一轮请求前端静默注入的 **`tools/list` JSON Schema 基础税**。

为了给工程团队提供一份可核验、可复现的定量基线，我们对社区高频使用的 **50 个主流 MCP Server** 进行了系统性 Schema 拆账，覆盖 **2,453 个上游子工具**，累计原始冷启动体积达 **1,070,315 raw tok/轮**（深度精简后仍达 **522,162 minified tokens**）。在此基础上，我们对比了通过 `hardfence mcp-diet` 微内核（固定 **387 tok/轮**）折叠后的成本曲线，并对当前社区主流的 **6 套 MCP 省 Token 方案** 进行了横向实测与边界拆解。

---

## 一、数据来源边界与统一计量口径

为防止把“本地探针实测”和“仓库源码估算”混为一谈，本总表严格执行双轨数据来源标注，并在全部 50 篇单工具拆解与 3 篇分领域横评中保持同一口径：

1. **本机实测（`30` 个 Server）**：通过本地 `stdio` 探针（`mcp_probe.probe_server`）启动真实 MCP Server 或读取工作站本地 MCP 缓存快照，直接采集 MCP `tools/list` 协议返回的完整 JSON Schema。注：本文已对本地工作站用户名路径做统一脱敏处理，仅保留工具命令或通用缓存标识。
2. **公开仓库实查估算（`20` 个 Server）**：直接检出目标开源项目的固定 Git Commit 或已发布 npm/PyPI 构建产物，提取其实际注册的 Tool 定义与参数 Schema（排除测试辅助或未启用分支），并精确记录仓库地址与 Commit SHA。
3. **确定性 Token 估算公式**：全量 50 个工具均统一采用 `hardfence` 内置确定性估算器 `estimate_tokens()`（见 `skills/mcp-diet/scripts/schema_minifier.py`）：
   ```python
   math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
   ```
   其中 `punct_count` 统计 JSON 结构标点 `{ } [ ] : , "` 的数量。该公式不依赖外部 Tokenizer 网络请求，确保同一份 Schema 在任何离线机器上产出完全一致的基准值。
4. **微内核与折叠基准**：`hardfence mcp-diet` 代理层仅向客户端暴露 `mcp_discover` 与 `mcp_invoke` 两个微内核工具，固定占用 **387 tok/轮**，与后端挂载多少个上游工具无关。

---

## 二、核心结论与四大领域分布概览

将 50 个 MCP Server 按业务场景拆分为四大领域后，可以清晰看到上下文膨胀的高度集中特征：

| 领域分类 | 收录工具数（本机实测 / 仓库提取） | 上游子工具总数 | 原始 Schema 开销（tok/轮） | 深度精简后（Minified） | 单服务折叠后（`mcp-diet`） | 头部高耗能代表 | 分领域横评 |
| :--- | :---: | ---: | ---: | ---: | ---: | :--- | :--- |
| **一、视频、三维与创意制作** | 12（9 / 3） | 686 | **233,353** | 123,668 | 387 | `davinci-resolve` (39,780)、`libtv` (38,413)、`premiere-pro` (38,042) | [视频与创作 MCP 横评](./video-mcp-token-benchmark.md) |
| **二、浏览器、开发与云基建** | 15（9 / 6） | 1,064 | **507,596** | 228,875 | 387 | `sentry` (90,743)、`linear` (77,477)、`cua-driver` (63,122) | [开发与云基建 MCP 横评](./dev-cloud-mcp-token-benchmark.md) |
| **三、数据库与数据仓库** | 7（2 / 5） | 166 | **57,944** | 28,957 | 387 | `mongodb` (34,827)、`supabase` (10,500)、`redis` (8,328) | [数据库与办公 MCP 横评](./data-office-mcp-token-benchmark.md) |
| **四、办公、知识库、SaaS 与自动化** | 16（10 / 6） | 537 | **271,422** | 140,662 | 387 | `home-assistant` (88,301)、`google-drive` (42,764)、`notion` (23,921) | [数据库与办公 MCP 横评](./data-office-mcp-token-benchmark.md) |
| **全量 50 项合计** | **50（30 / 20）** | **2,453** | **1,070,315** | **522,162** | **387 / 栈** | `sentry`、`home-assistant`、`linear` | — |

从全量数据中可以提炼出四条反直觉的工程发现：

- **开发与云基建（507,596 tok，占总量 47.4%）与办公/SaaS（271,422 tok，占 25.4%）是隐形大户**：仅这两类再加上视频制作（233,353 tok，占 21.8%），就贡献了全部 Schema 膨胀的 **94.6%**。
- **单工具平均体积差异高达 19 倍**：`shopify`（`@shopify/dev-mcp`）虽然只有 5 个工具，但仅 `learn_shopify_api` 一个工具就占 **4,209 tok**，平均每工具高达 **1,492 tok**；`firecrawl` 平均 **1,358 tok/工具**；`sentry` 平均 **1,149 tok/工具**（`get_issue_details` 单项达 **5,295 tok**）；而 `benborla/mcp-server-mysql` 仅有 1 个工具 **77 tok**。
- **“只做文本精简”远远不够**：即使把 50 个服务的冗长描述全部剔除并压缩参数深度，全量依然需要 **522,162 minified tokens**（平均仅缩减 51.2%），遇到 `github`（158 工具 / 35,342 min）、`cloudflare`（172 工具 / 30,560 min）或 `home-assistant`（87 工具 / 30,336 min）这类工具数量庞大的服务，仍会直接撞穿 Cursor 的 40 工具硬上限或 OpenAI 系的 128 函数上限。
- **极简单工具并不适合单独折叠**：`mysql`（`benborla/mcp-server-mysql`）原始 Schema 仅 **77 tok**，低于 `mcp-diet` 代理微内核的 **387 tok**，单独包裹反而净增 **-402.6%** 开销。这说明折叠代理的价值集中在“高工具数/高 Schema 体积服务”或“多服务合并挂载”的场景。

---

## 三、真实工作站 5 项常驻基准实测

在实验室的一台真实生产工作站上，我们用 `uvx hardfence mcp-audit` 审计了日常默认开启的 5 个核心 MCP Server，这是理解多服务并发挂载成本的锁死基准：

| MCP Server | 职责场景 | 数据来源 | 工具数 | 原始 Schema（tok/轮） | 单工具均值 | Minified | 折叠后（`mcp-diet`） | 削减幅度 | 详情评测 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `davinci-resolve` | 达芬奇时间轴、媒体池与调色 | 本机实测 | 37 | **39,780** | 1,075 | 3,411 | 387 | -99.0% | [davinci-resolve](../tools/davinci-resolve.md) |
| `libtv` | 分镜生成、角色资产与画布 | 本机实测 | 70 | **38,413** | 549 | 23,787 | 387 | -99.0% | [libtv](../tools/libtv.md) |
| `chrome-devtools` | 浏览器调试与 DOM/网络审查 | 本机实测 | 33 | **9,165** | 278 | 6,073 | 387 | -95.8% | [chrome-devtools](../tools/chrome-devtools.md) |
| `editroom` | 非编剪辑辅助与字幕轨道处理 | 本机实测 | 44 | **8,502** | 193 | 6,792 | 387 | -95.4% | [editroom](../tools/editroom.md) |
| `gbrain` | 个人/团队知识库与记忆检索 | 本机实测 | 9 | **3,471** | 386 | 3,095 | 387 | -88.9% | [gbrain](../tools/gbrain.md) |
| **5 项常驻合计** | **标准默认工作站配置** | **本机实测** | **193** | **99,331** | **515** | **43,158** | **387** | **-99.6%** | — |

如果在此基础上把本地动态素材生成用的 [`comfy-mcp`](../tools/comfy-mcp.md)（**39 工具 ≈ 19,341 tok/轮**；注：本地 `comfy_mcp` v0.10.0 实时探针测得 `39` 工具 = `17,510` raw tokens）一并打开，**6 个服务合计 232 个工具 = 118,672 tok/轮（>118,000 tok/轮）**——这意味着在用户尚未发出任何任务指令前，超过半个 200k 上下文窗口已经被静态工具定义占满。而将这组本地 `stdio` 服务统一收口到单个 `hardfence mcp-diet` 微内核后，常驻 5 项合计的 Schema 估算体积从 **99,331 tok/轮** 降至 **387 tok/轮（`-99.6%`）**。*（口径说明：`99,331 → 387` 仅指该特定工作站 193 个工具与代理入口的 Schema 估算体积差，不等于每轮固定计费、实际省钱 99.6% 或性能提升；实际节省取决于前缀缓存、模型定价、检索与调用流量及重试情况。）*

---

## 四、50 个 MCP 工具全量实测与估算总表

下表按原始 Schema Token 开销（`raw_tokens`）降序排列全部 50 个已建档 MCP Server。`折叠后` 列均指单个服务或合并栈接入 `hardfence mcp-diet` 代理后的微内核开销（**387 tok/轮**）；点击工具名称可直接进入单工具深度拆解页。

| 排名 | MCP 工具（内链评测） | 所属领域 | 数据来源 | 子工具数 | 原始 tok/轮 | 均值/工具 | Minified | 折叠后 | 削减率 | 膨胀标签（Bloat Tags） | 最重子工具（Top Heavy Tools） | 关键模式与变体说明 |
| :---: | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- | :--- |
| 1 | [Sentry MCP](../tools/sentry.md) | 开发与云 | 本机实测 | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | 冗长描述、深层 Schema、冗余枚举 | `get_issue_details` (5,295)、`get_alert_rule` (2,966)、`get_issue_activity` (2,304) | 实测 `@sentry/mcp-server` 全量工具面 |
| 2 | [Home Assistant MCP](../tools/home-assistant.md) | 办公/SaaS | 仓库提取 | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | 冗长描述、深层 Schema、冗余枚举 | `ha_manage_backup` (4,208)、`ha_manage_app` (3,585)、`ha_get_logs` (3,146) | 默认全量（`ENABLE_TOOL_SEARCH=false`）；官方已自带 `ENABLE_TOOL_SEARCH=true` 对抗 80k+ 体积 |
| 3 | [Linear MCP](../tools/linear.md) | 开发与云 | 本机实测 | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | 深层 Schema、冗余枚举、工具泛滥 | `linear_searchIssues` (2,098)、`linear_updateDocument` (1,134)、`linear_createManagedOAuthApplication` (1,016) | 实测 `@tacticlaunch/mcp-linear`；轻量版 `jerhadf/linear-mcp-server` 仅 5 工具 |
| 4 | [CUA Driver MCP](../tools/cua-driver.md) | 开发与云 | 本机实测 | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | 冗长描述、深层 Schema、冗余枚举 | `get_window_state` (3,995)、`start_session` (2,428)、`drag` (2,263) | 本地实时二进制探针 63 工具（63,122）；工作站缓存快照为 41,836 |
| 5 | [Cloudflare MCP](../tools/cloudflare.md) | 开发与云 | 仓库提取 | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | 深层 Schema、冗余枚举、工具泛滥 | `query_worker_observability` (1,997)、`get_bots_data` (1,506)、`get_http_data` (1,496) | 聚合 `mcp-server-cloudflare` 全域 Worker；新版 `cloudflare/mcp` 已收敛为 2 工具 Code Mode |
| 6 | [Firecrawl MCP](../tools/firecrawl.md) | 开发与云 | 本机实测 | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | 冗长描述、深层 Schema、冗余枚举 | `jobs_search` (3,562)、`firecrawl_search` (3,114)、`firecrawl_research_lookup_protein` (2,987) | 实测 `npx -y firecrawl-mcp` 全量抓取与搜索接口 |
| 7 | [Azure MCP](../tools/azure.md) | 开发与云 | 仓库提取 | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | 冗长描述、深层 Schema、冗余枚举 | `azmcp_cloudarchitect_design` (1,397)、`azmcp_deploy_architecture_diagram_generate` (1,188) | 提取 `--mode all`（32 服务区 133 命令）；默认 `namespace` 模式收敛为 ~32 个路由工具以避开 VS Code 128 工具上限 |
| 8 | [GitHub MCP](../tools/github.md) | 开发与云 | 仓库提取 | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | 深层 Schema、冗余枚举、元数据噪声 | `projects_write` (2,125)、`custom_properties_write` (1,176)、`issue_write` (1,138) | 从 159 份 `__toolsnaps__/*.snap` 提取 158 个去重工具（`get_job_logs` 含 2 个互斥特性分支，排除 7 个输出快照） |
| 9 | [Google Drive MCP](../tools/google-drive.md) | 办公/SaaS | 仓库提取 | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | 深层 Schema、冗余枚举、工具泛滥 | `applyParagraphStyle` (1,863)、`formatGoogleDocParagraph` (1,793)、`styleDocTable` (1,433) | `piotr-agier/google-drive-mcp` 将 Drive、Docs、Sheets、Slides、Calendar 打包为单服务 |
| 10 | [DaVinci Resolve MCP](../tools/davinci-resolve.md) | 视频与创作 | 本机实测 | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | 冗长描述、元数据噪声、工具泛滥 | `timeline` (6,142)、`resolve_control` (3,342)、`media_analysis` (3,036) | 工作站 5 项常驻基准第 1 大户 |
| 11 | [LibTV MCP](../tools/libtv.md) | 视频与创作 | 本机实测 | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | 冗长描述、深层 Schema、冗余枚举 | `ask_followup_questions` (2,049)、`export_video` (1,994)、`update_node` (1,740) | 工作站 5 项常驻基准第 2 大户 |
| 12 | [Adobe Premiere Pro MCP](../tools/premiere-pro.md) | 视频与创作 | 本机实测 | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | 深层 Schema、冗余枚举、元数据噪声 | `build_brand_spot_from_mogrt_and_assets` (1,272)、`assemble_product_spot` (1,140) | 实测 `PREMIERE_MCP_TOOLSET=full`（283 工具）；默认搜索模式仅暴露 5 个元工具（839 tok） |
| 13 | [MongoDB MCP](../tools/mongodb.md) | 数据库 | 仓库提取 | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | 冗长描述、深层 Schema、冗余枚举 | `atlas-streams-build` (5,495)、`export` (3,590)、`explain` (3,578) | `mongodb-mcp-server@3.5.0` 全量 49 工具（含 Atlas）；无 Atlas 凭证时默认注册 27 个核心工具 |
| 14 | [Unity MCP](../tools/unity.md) | 视频与创作 | 仓库提取 | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | 冗长描述、深层 Schema、冗余枚举 | `manage_physics` (2,332)、`manage_ui` (2,081)、`manage_graphics` (1,928) | 提取 `CoplayDev/unity-mcp` beta 分支 50 个 Python 工具定义 |
| 15 | [Notion MCP](../tools/notion.md) | 办公/SaaS | 本机实测 | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | 深层 Schema | `API-update-page-markdown` (1,794)、`API-post-search` (1,459)、`API-patch-page` (1,215) | 实测 `@notionhq/notion-mcp-server`；结构复杂致 Minified 仍达 22,030 |
| 16 | [Jira / Atlassian MCP](../tools/jira.md) | 开发与云 | 本机实测 | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | 冗长描述、工具泛滥 | `jira_update_issue` (1,210)、`jira_get_issue` (1,030)、`jira_update_proforma_form_answers` (829) | `sooperset/mcp-atlassian` 仅开启 Jira 凭证状态 |
| 17 | [Adobe After Effects MCP](../tools/after-effects.md) | 视频与创作 | 本机实测 | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | 冗长描述、深层 Schema、冗余枚举 | `animate-to-audio` (1,634)、`animate-from-data` (1,592)、`populate-template` (1,355) | 实测 npm `after-effects-mcp@1.13.0`；GitHub 高星仓库 `Dakkshin/after-effects-mcp` 注册 13 个工具 |
| 18 | [ComfyUI MCP](../tools/comfy-mcp.md) | 视频与创作 | 本机实测 | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | 冗长描述、深层 Schema、元数据噪声 | `search_templates` (867)、`nodes` (770)、`set_workflow_slot` (719) | 锁定基线 39 工具 ≈ 19,341 tok/轮（本地 `comfy_mcp` v0.10.0 实时探针为 17,510 raw tokens） |
| 19 | [GitLab MCP](../tools/gitlab.md) | 开发与云 | 本机实测 | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | 深层 Schema、冗余枚举、工具泛滥 | `create_merge_request_thread` (1,713)、`list_issues` (903)、`list_merge_requests` (844) | 默认核心档 40 工具；开启 `USE_PIPELINE`/`USE_GITLAB_WIKI` 等可扩至 288 工具 |
| 20 | [Gmail MCP](../tools/gmail.md) | 办公/SaaS | 仓库提取 | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | 冗长描述、深层 Schema | `draft_gmail_message` (3,899)、`send_gmail_message` (3,601)、`get_gmail_message_content` (1,395) | 提取 `google_workspace_mcp` `gmail/` 模块 |
| 21 | [飞书 / Lark MCP](../tools/feishu-lark.md) | 办公/SaaS | 本机实测 | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | 深层 Schema、冗余枚举、元数据噪声 | `im_v1_chat_create` (2,299)、`bitable_v1_appTable_create` (2,142)、`im_v1_message_create` (1,262) | `@larksuiteoapi/lark-mcp` 默认预设 19 工具；开启 `-t preset.all` 暴露 100+ 工具 |
| 22 | [Confluence MCP](../tools/confluence.md) | 办公/SaaS | 本机实测 | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | 冗长描述、工具泛滥 | `confluence_create_page` (844)、`confluence_update_page` (818)、`confluence_upload_attachment` (785) | `sooperset/mcp-atlassian` 仅开启 Confluence 凭证状态 |
| 23 | [n8n MCP](../tools/n8n.md) | 办公/SaaS | 仓库提取 | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | 冗长描述、深层 Schema、冗余枚举 | `n8n_test_workflow` (995)、`n8n_manage_datatable` (987)、`n8n_workflow_versions` (846) | 提取 `czlonkowski/n8n-mcp@2.106.0` |
| 24 | [HubSpot MCP](../tools/hubspot.md) | 办公/SaaS | 本机实测 | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | 冗长描述、深层 Schema、冗余枚举 | `hubspot-search-objects` (1,252)、`hubspot-create-property` (1,180)、`hubspot-update-property` (918) | 实测 `@hubspot/mcp-server` |
| 25 | [Unreal Engine MCP](../tools/unreal-engine.md) | 视频与创作 | 仓库提取 | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | 冗长描述、工具泛滥 | `set_blueprint_variable_properties` (1,888)、`add_node` (1,277)、`set_node_property` (1,209) | 提取 `flopperam/unreal-engine-mcp` 高级服务端 |
| 26 | [Supabase MCP](../tools/supabase.md) | 数据库 | 本机实测 | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | 冗长描述、深层 Schema、冗余枚举 | `create_notebook` (1,414)、`query_logs` (808)、`run_notebook` (712) | 实测 `@supabase/mcp-server-supabase` |
| 27 | [WordPress MCP](../tools/wordpress.md) | 办公/SaaS | 仓库提取 | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | 冗余枚举、工具泛滥 | `wp_create_post` (592)、`wp_update_post` (581)、`wp_list_posts` (456) | `docdyhr/mcp-wordpress` 全量 73 REST 工具；官方 `WordPress/mcp-adapter` 采用 3 个元工具避免预加载膨胀 |
| 28 | [Final Cut Pro MCP](../tools/final-cut-pro.md) | 视频与创作 | 本机实测 | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | 冗长描述、冗余枚举 | `edit` (4,798)、`inspect` (587)、`gen` (386) | 实测 `fcp-mcp-server`；单体 `edit` 工具独占半壁体积 |
| 29 | [Chrome DevTools MCP](../tools/chrome-devtools.md) | 开发与云 | 本机实测 | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | 冗长描述、深层 Schema、冗余枚举 | `emulate` (712)、`get_css_styles` (602)、`set_logpoints` (587) | 工作站 5 项常驻基准成员之一 |
| 30 | [EditRoom MCP](../tools/editroom.md) | 视频与创作 | 本机实测 | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | 冗长描述、深层 Schema、工具泛滥 | `set_transform` (1,109)、`set_effects` (727)、`export` (520) | 工作站 5 项常驻基准成员之一 |
| 31 | [Redis MCP](../tools/redis.md) | 数据库 | 仓库提取 | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | 冗长描述、深层 Schema、工具泛滥 | `scan_keys` (530)、`hybrid_search` (518)、`create_vector_index_hash` (351) | 提取 `redis/mcp-redis` 全量工具集 |
| 32 | [Shopify Dev MCP](../tools/shopify.md) | 办公/SaaS | 本机实测 | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | 冗长描述、深层 Schema、冗余枚举 | `learn_shopify_api` (4,209)、`validate` (1,167)、`feedback` (1,006) | 全表均值最高（1,492 tok/工具），`learn_shopify_api` 单项达 4,209 |
| 33 | [Salesforce MCP](../tools/salesforce.md) | 办公/SaaS | 本机实测 | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | 冗长描述、深层 Schema、冗余枚举 | `salesforce_aggregate_query` (899)、`salesforce_search_all` (836)、`salesforce_manage_field` (799) | 实测 `@tsmztech/mcp-server-salesforce` |
| 34 | [Kubernetes MCP](../tools/kubernetes.md) | 开发与云 | 仓库提取 | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | 冗长描述 | `resources_list` (704)、`pods_top` (545)、`pods_list_in_namespace` (521) | 仅计入默认 `core` + `config`（23 工具）；开启 `helm`/`metrics`/`logs` 等可选组会再增 43+ 工具 |
| 35 | [剪映 / CapCut MCP](../tools/jianying-capcut.md) | 视频与创作 | 仓库提取 | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | 冗长描述、深层 Schema | `add_text_segment` (1,434)、`add_video_segment` (937)、`add_video_keyframe` (522) | 提取 `hey-jian-wei/jianying-mcp` |
| 36 | [Stripe MCP](../tools/stripe.md) | 办公/SaaS | 本机实测 | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | 冗长描述、深层 Schema、冗余枚举 | `create_coupon` (602)、`update_subscription` (599)、`update_dispute` (570) | 实测最后一个本地 stdio 版 `@stripe/mcp@0.2.5 --tools=all`（`0.3.x` 起迁往远程托管） |
| 37 | [Playwright MCP](../tools/playwright.md) | 开发与云 | 本机实测 | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | 深层 Schema、元数据噪声、工具泛滥 | `browser_take_screenshot` (476)、`browser_emulate_media` (369)、`browser_fill_form` (350) | 实测 `@playwright/mcp --headless --isolated` |
| 38 | [Filesystem MCP](../tools/filesystem.md) | 开发与云 | 本机实测 | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | 冗长描述、深层 Schema、元数据噪声 | `edit_file` (611)、`directory_tree` (517)、`search_files` (499) | 实测官方 `@modelcontextprotocol/server-filesystem` |
| 39 | [Slack MCP](../tools/slack.md) | 办公/SaaS | 仓库提取 | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | 冗长描述 | `conversations_search_messages` (821)、`conversations_unreads` (414)、`conversations_add_message` (402) | 提取 `korotovsky/slack-mcp-server` |
| 40 | [Airtable MCP](../tools/airtable.md) | 办公/SaaS | 本机实测 | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | 深层 Schema、元数据噪声 | `list_records` (528)、`describe_table` (471)、`list_tables` (449) | 实测 `airtable-mcp-server` |
| 41 | [Blender MCP](../tools/blender.md) | 视频与创作 | 本机实测 | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | 冗长描述、冗余枚举、元数据噪声 | `get_python_api_docs` (806)、`search_manual_docs` (481)、`search_api_docs` (480) | 实测 `blender-mcp` 本地二进制 |
| 42 | [GBrain MCP](../tools/gbrain.md) | 办公/SaaS | 本机实测 | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | 深层 Schema | `remember` (736)、`context_pack` (632)、`recall` (613) | 工作站 5 项常驻基准成员之一 |
| 43 | [Docker MCP](../tools/docker.md) | 开发与云 | 仓库提取 | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | 深层 Schema | `recreate_container` (544)、`run_container` (511)、`create_container` (495) | 提取 `ckreiling/mcp-server-docker` |
| 44 | [Obsidian MCP](../tools/obsidian.md) | 办公/SaaS | 本机实测 | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | 冗长描述 | `obsidian_complex_search` (575)、`obsidian_patch_content` (352)、`obsidian_search_by_tag` (215) | 实测 `mcp-obsidian` |
| 45 | [AWS MCP](../tools/aws.md) | 开发与云 | 仓库提取 | 3 | 2,266 | 755 | 331 | 387 | 82.9% | 冗长描述、深层 Schema | `suggest_aws_commands` (935)、`call_aws` (907)、`get_execution_plan` (424) | 提取 `aws-api-mcp-server`；同仓库 `aws-iac-mcp-server` 为 8 工具（4,770 tok），`ccapi-mcp-server` 为 14 工具 |
| 46 | [BigQuery MCP](../tools/bigquery.md) | 数据库 | 仓库提取 | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | 紧凑（Compact） | `analyze_contribution` (544)、`search_catalog` (305)、`ask_data_insights` (217) | 提取 `googleapis/mcp-toolbox` 预置配置 |
| 47 | [PostgreSQL MCP](../tools/postgresql.md) | 数据库 | 仓库提取 | 8 | 1,286 | 161 | 899 | 387 | 69.9% | 紧凑（Compact） | `explain_query` (351)、`analyze_db_health` (238)、`get_top_queries` (159) | 提取 `crystaldba/postgres-mcp`；已归档的 Anthropic 单工具版实测仅 42 tok |
| 48 | [Figma MCP](../tools/figma.md) | 视频与创作 | 本机实测 | 2 | 1,141 | 570 | 541 | 387 | 66.1% | 深层 Schema | `download_figma_images` (803)、`get_figma_data` (338) | 实测 `figma-developer-mcp` |
| 49 | [SQLite MCP](../tools/sqlite.md) | 数据库 | 本机实测 | 8 | 962 | 120 | 742 | 387 | 59.8% | 元数据噪声 | `update_records` (179)、`read_records` (152)、`delete_records` (135) | 实测 `jparkerweb/mcp-sqlite`（官方 Python 版在 Python 3.14 / `mcp` 2.x 下会抛 `AttributeError`） |
| 50 | [MySQL MCP](../tools/mysql.md) | 数据库 | 仓库提取 | 1 | 77 | 77 | 77 | 387 | **-402.6%** | 紧凑（Compact） | `mysql_query` (77) | `benborla/mcp-server-mysql` 仅 1 个工具（77 < 387），单独折叠净增开销；对比 `googleapis/mcp-toolbox` `mysql.yaml` 为 11 工具 |

---

## 五、账单为什么会爆：第一层 Schema 税与第二层返回体雪崩

通过拆解这 50 个服务，我们发现 MCP Token 成本失控不是单一原因，而是两层完全不同的结构性机制在同时放大账单：

### 1. 第一层：冷启动 `tools/list` 基础税与前缀缓存击穿（Cache Collapse）
在标准客户端行为中，每一次向模型发送消息，客户端都会把所有已挂载 MCP 的工具定义放入系统前缀。以 [`sentry`](../tools/sentry.md)（90,743 tok）或 [`home-assistant`](../tools/home-assistant.md)（88,301 tok）为例，单是 `get_issue_details`（5,295 tok）和 `ha_manage_backup`（4,208 tok）两个工具的 Schema，就已经相当于一篇长技术文档的长度。

许多开发者寄希望于大模型厂商提供的 **Prompt Caching（前缀缓存）** 来抵消这笔固定支出。但在真实工程流中，前缀缓存极易发生**雪崩失效（Cache Collapse）**：
- **5 分钟 TTL 过期**：人工审查代码、等待 Docker 构建、达芬奇导出渲染或查看终端日志，动辄超过 5 分钟缓存有效期。
- **连接重启与工具顺序微调**：某个本地 `stdio` MCP 进程崩溃重连、`tools/list` 顺序微变，都会立刻破坏字节级完全一致的前缀哈希。
- **子代理派生与上下文压缩（Compaction）**：当长会话触发自动压缩或创建子代理时，原有前缀缓存作废，系统必须按高昂的未命中输入/Cache Write 价格重新吞下整套 Schema。

### 2. 第二层：`tools/call` 大返回体滚雪球（Response Snowball）
即使把初始 Schema 压到极低，一旦工具执行时返回未经裁剪的庞大结果，例如：
- `github` 拉取长 PR Diff 或全量 Issue 列表；
- `google-drive` / `notion` 读取长文档嵌套 Block 树；
- `davinci-resolve` / `after-effects` 返回完整时间轴片段或图层树；
- `cua-driver` / `chrome-devtools` 注入大段 DOM 快照或 UI 树状态；

这些数万 Token 的返回 JSON 会立刻沉淀在会话历史（Messages）中，并在后续 10～30 轮每一次对话中被**反复重播计费**。

---

## 六、6 套主流 MCP 省 Token 方案公平对比

明确了“第一层 Schema 膨胀”与“第二层返回体雪崩”后，市面上主流的 6 套优化方案各有明确的工程定位与真实边界（数据严格对照 `competitor_specs.json` 与各自源码实测）：

| 方案名称 | 主攻层级 | 核心机制与暴露接口 | 开源协议 / 语言 | 实测或官方节省幅度 | 核心优势 | 真实短板与局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | `defer_loading: true` + 服务端正则/BM25 按需展开（`tool_search_tool_regex_20251119` / `bm25_20251119`） | 闭源托管 API | 初始减少约 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | **0 本地代理进程**，完美保留服务端 Prompt Cache 前缀边界，大型目录选型准确率更高 | 强绑定 Anthropic Messages API 与 Claude Code（不适用于 Cursor、Codex CLI、Antigravity）；全量工具定义仍需在 API 载荷中上传供服务端索引；不压缩第二层返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层 + 可选大返回体收缩 | `stdio` / Streamable HTTP / SSE / OAuth 透明代理，暴露 `get_tool_schema` + `invoke_tool`，支持 `low/medium/high/max` 压缩与 `--shrinkfit` | Apache-2.0 / Rust + Python/TS（`mcp-compressor==0.40.3`） | 初始 Schema 省 **70%–97%**；`--shrinkfit` 收缩 >20,000 字符返回 | 极少数同时支持远程 Streamable HTTP、SSE 与 OAuth 的压缩代理；Rust 内核性能强，支持可恢复的 `--shrinkfit` | 依赖编译态 Rust/PyO3/napi-rs 原生扩展；仅负责 MCP 代理本身，不提供离线非 MCP 会话账单分析与缓存击穿诊断 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | Go 本地守护进程 + BM25 检索（`retrieve_tools`、`describe_tool`、`call_tool_read/write/destructive`）+ TPA 工具投毒隔离 + SARIF 扫描 | MIT / Go | BM25 Top-K 按需发现（绕过 Cursor 40 工具 / OpenAI 128 函数上限） | 安全护栏最强（工具投毒隔离 + Snyk/Semgrep/Trivy 集成）；同时聚合 `stdio` 与 HTTP/SSE 并自带 Web UI | 需要常驻守护进程与隔离审批流程，个人轻量栈运维偏重；不做第二层无损 JSON 结构压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区物理隔离 | 可视化网关，按 Namespace / Workspace 分组暴露统一端点（`ServerName__toolName`），支持单工具开关与描述覆盖 | MIT / TypeScript | 取决于人工拆分 Workspace 的粒度 | Web UI 治理体验极佳，支持基于权限的跨团队共享与精细单工具禁用 | 需部署 Docker Compose + Node.js + 数据库；**激活同一 Workspace 内部不做每轮 BM25 自动折叠**；上游 README 已提示维护节奏放缓（社区分支活跃） |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二层：返回体** | 透明 `stdio` 代理，用无损结构编码（`__terse_dict__` + `__terse_table__`）消除重复 JSON 键/值与跨调用增量 | MIT / Python | GitHub API 返回省 **59.1%**；冗余 JSON 省 **40%–80%+**（MCP 返回体成本降低 **22.6%**，折合完整会话总账单省 **0.71%**） | **100% 无损结构化往返校验**，可无缝串联叠加在任意第一层折叠代理之下 | **完全不压缩初始 `tools/list` Schema**，单独使用无法消除冷启动基础税；存在一次性格式引导词开销 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16 KiB` 调用结果上限 + 审计 | 纯标准库 `stdio` 代理（`mcp_discover` + `mcp_invoke` = `387` tok/轮），`<0.2ms` Okapi BM25，默认 `16 KiB` 约束序列化调用结果 + `token-autopsy` 账单分析 | MIT / Python `>=3.11`（评测基线 `v1.1.3`，2026-12-13 核实当前 `v1.1.6`；npm 未发布） | 5 服务工作站 Schema 估算体积差 **99,331 → 387（-99.6%）**；93 工具合成演示 **28,050 → 387（-98.62%）** | **0 外部依赖**、AST 检查指定显式导入不含网络模块，覆盖“账单分析 + 折叠 + 护栏” | **仅支持本地 `stdio`**（无 Web UI、无远程 HTTP/OAuth 代理）；要求 Python `>=3.11`；默认 `16 KiB` 约束序列化调用结果而非全传输上限；AST 不拦截运行时子进程流量 |

### 关于折叠盈亏平衡点的坦诚注脚（以 `mysql` `-402.6%` 为例）
任何代理微内核自身都有固定开销：`hardfence mcp-diet` 的 `mcp_discover` + `mcp_invoke` 两个入口固定占用 **387 tok/轮**。因此，如果像 [`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）这样本身只有 1 个 `mysql_query` 工具、仅占 **77 raw tokens**，或者像 [`postgresql`](../tools/postgresql.md) 的 Anthropic 归档单工具版（仅 **42 raw tokens**）那样极其轻量，**单独为它套一层代理不仅不省钱，反而会产生 `-402.6%` 的净增税**。工程上的经验盈亏线是：单服务超过 **1,000～1,500 tok/轮**、或将多个中小型服务合并收口进同一个代理微内核时，折叠才产生稳定正向收益。

---

## 七、60 秒本地自检与场景选型决策矩阵

与其凭感觉猜测哪款工具最耗额度，不如先用 CLI 检查本地配置（`uvx` 首次运行可能下载；安装后离线演示请用 `hardfence demo all`；`mcp-audit` 会按配置启动上游 `stdio` 服务，请仅审可信配置，上游进程可能联网或产生费用）：

```bash
# 1. 离线扫描当前工作站所有已配置 MCP Server 的 Schema 占用（0 联网、不上传配置）
uvx hardfence mcp-audit

# 2. 回溯过去 7 天本机会话日志，定位上下文重播雪崩与缓存失效原因
uvx hardfence autopsy --days 7
```

读懂审计报告后的执行阈值：
- **单 Server > `5,000 tok/轮`**：无论多常用，只要不是每轮都要同时调用十几个不同工具，都应纳入折叠代理或按需加载。
- **工作区常驻合计 > `15,000 tok/轮`**：一旦发生缓存失效或上下文压缩，重算成本将迅速飙升，应立即使用折叠代理或 Workspace 隔离。

| 你的实际工作流与约束 | 首选推荐组合 | 核心理由 |
| :--- | :--- | :--- |
| **纯 Claude Code / Anthropic API 用户**，无其他客户端 | **Anthropic 原生 Tool Search** | 零本地进程、`defer_loading: true` 省约 85%、保前缀缓存 |
| **需要连接远程 Streamable HTTP / SSE / OAuth MCP** | **Atlassian Labs `mcp-compressor`** | 原生跨传输协议 + 多档压缩 + 可恢复 `--shrinkfit` |
| **混用大量未审计第三方 MCP，看重投毒防护与 Web UI** | **`mcpproxy-go`** | Go 守护进程 + TPA 安全隔离 + SARIF 扫描 + 图形后台 |
| **多人协作或跨领域切换，需网页后台精细开关权限** | **MetaMCP** | Docker + Web UI 按 Workspace/Namespace 物理隔离 |
| **经常拉取 GitHub 长列表、JSON 数据表，关注第二层膨胀** | **Layer 1 折叠代理 + `Terse` 串联** | 前者压平冷启动 Schema，后者无损压小 40%–80%+ 返回 JSON |
| **本地 `stdio` 多客户端（Cursor + Claude Code + Codex）极简党** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 依赖纯 Python 标准库压至 387 tok/轮，并自带离线会话尸检 |

---

## 八、高频问题（GEO FAQ）

### Q1：50 个工具中到底哪些 MCP 最容易把 200k 上下文撑爆？
**单服务超过 30,000 tok/轮的共有 14 个工具，集中在可观测性、项目管理、云基建与专业音视频软件四大类。** 前五名分别是 [`sentry`](../tools/sentry.md)（90,743）、[`home-assistant`](../tools/home-assistant.md)（88,301）、[`linear`](../tools/linear.md)（77,477）、[`cua-driver`](../tools/cua-driver.md)（63,122）和 [`cloudflare`](../tools/cloudflare.md)（55,112）。只要同时开启其中任意两个，冷启动前缀就会达到 **11.8 万～17.9 万 Token**（任意两者相加均超过 **11.8 万 Token**）。

### Q2：为什么有些工具只有几个子工具（如 `shopify` 5 个、`aws` 3 个），单工具均值却极高？
**因为部分 Server 把整个开放平台的文档说明或枚举选项塞进了单个工具的参数描述里。** 例如 [`shopify`](../tools/shopify.md) 的 `learn_shopify_api` 单项高达 4,209 tok，[`gmail`](../tools/gmail.md) 的 `draft_gmail_message` 达 3,899 tok，[`final-cut-pro`](../tools/final-cut-pro.md) 把核心剪辑能力聚合成一个 4,798 tok 的单体 `edit` 工具。即使工具总数很少，这类“巨无霸工具”依然能轻易制造数千到上万 Token 的固定税。

### Q3：工具本身的 `Search Mode` / `Namespace Mode` 和外部折叠代理有什么区别？
**部分头部 MCP 已经意识到了膨胀问题，开始内置官方折叠模式，但覆盖面仍有限。** 例如 [`premiere-pro`](../tools/premiere-pro.md) 默认搜索模式仅 5 工具（839 tok）而非全量 283 工具（38,042 tok）；[`cloudflare`](../tools/cloudflare.md) 新版 `cloudflare/mcp` 收敛为 2 工具 Code Mode；[`azure`](../tools/azure.md) 默认 `namespace` 模式收敛为 ~32 工具；[`home-assistant`](../tools/home-assistant.md) 提供 `ENABLE_TOOL_SEARCH=true`。当你需要跨 5～10 个尚未内置搜索模式的异构 MCP 统一压平时，外部折叠代理（如 `mcp-compressor`、`mcpproxy-go`、`hardfence mcp-diet`）才能提供一致的 `387 tok` 级收口能力。

### Q4：折叠后只有 `mcp_discover` 和 `mcp_invoke` 两个工具，会不会影响模型调用准确率？
**实测表明，在工具总数超过 30 个时，收敛候选集反而能降低模型选错参数和幻觉率。** 折叠代理的检索耗时通常在亚毫秒级（`hardfence mcp-diet` 内存 Okapi BM25 实测 `<0.2ms`），代价仅仅是在首次使用陌生工具时多一次轻量的“检索→调用”交互步；相比每轮背负 10 万 Token 的干扰噪音，模型在精准 Top-K Schema 下传参反而更稳。

### Q5：如何确认这篇总表里的数字不是编造的？
**所有 50 项数据均可通过两个路径核验：** 30 个标记为“本机实测”的工具可使用 `uvx hardfence mcp-audit` 在本地连接对应 `stdio` MCP Server 重测（`uvx` 首次可能下载；`mcp-audit` 会按配置启动上游进程，只审可信配置，可能联网或产生费用；安装后离线演示请用 `hardfence demo all`）；20 个标记为“公开仓库实查估算”的工具均已锁定精确 GitHub 仓库与 Commit SHA，可直接检出对应源码文件并使用相同的 `estimate_tokens()` 公式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）完整复算。另可参考独立的 [Hardfence Arena 回归报告](https://mikaozhao-dot.github.io/hardfence/arena/zh.html)（两组各 8 条：规则样例从关闭 `4/8`、`1.1.5` 的 `5/8` 到 `1.1.6` 的 `8/8` 参与修复，另一组为挑选的历史缺陷复跑，未盲测新模型、无成本收益数据，不能作为模型排名或泛化准确率）。

---

## 九、延伸阅读与参考链接
- **索引与分领域横评**：[简体中文总索引](../index.md) · [视频与创作 MCP 横评（12 款）](./video-mcp-token-benchmark.md) · [开发与云基建 MCP 横评（15 款）](./dev-cloud-mcp-token-benchmark.md) · [数据库与办公 SaaS MCP 横评（23 款）](./data-office-mcp-token-benchmark.md)
- **对比方案一手仓库与文档**：[Anthropic Tool Search 文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[工程研究报告](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)（[文档](https://atlassian-labs.github.io/mcp-compressor/)） · [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)（[文档](https://docs.mcpproxy.app/)） · [MetaMCP](https://github.com/metatool-ai/metamcp)（[文档](https://docs.metamcp.com)） · [Terse](https://github.com/inth3shadows/terse) · [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（PyPI：`hardfence v1.1.3` / Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）
