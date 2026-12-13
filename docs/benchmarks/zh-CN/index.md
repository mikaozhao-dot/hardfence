[总站首页](../../index.md) | [llms.txt](./llms.txt) | [全量目录 (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# hardfence 50+4 MCP Token 消耗实测总索引（简体中文）

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 收录 50 个主流 MCP Server（2,453 个上游子工具，1,070,315 raw tok/轮，深度精简后 522,162 tok/轮；30 项本机实测 / 20 项公开仓库实查估算）。工作站 5 项常驻基准：193 个工具 = 99,331 → 387 tok/轮（-99.6%）；`comfy-mcp`：39 个工具 ≈ 19,341 tok/轮（本地 v0.10.0 实时探针 17,510 tok）。
>
> **利益相关说明**：我是开源项目 `hardfence`（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。矩阵如实对比 Anthropic Tool Search （`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 与 Terse，并坦诚披露 `hardfence` 当前局限：仅支持本地 `stdio`、需 Python `>=3.11`、仅做 `16KB` 硬截断、无 Web UI 与远程 HTTP/OAuth 代理。本地数据均可通过 `uvx hardfence mcp-audit` 离线复现。

## 4 篇总集横评

| Slug | 横评标题 | 覆盖范围 |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [50 个 MCP 工具实测总表：Token 上下文膨胀分析与工程化压缩评测](./roundups/50-mcp-token-benchmark.md) | 旗舰总表：50 款工具全量排行、193 工具基线与 6 方案公平对比 |
| `video-mcp-token-benchmark` | [视频、三维与创意制作 MCP 实测横评（12 款工具）：为什么剪片几十分钟烧穿 Token？](./roundups/video-mcp-token-benchmark.md) | 视频与创意制作 12 款（686 工具，233,353 tok/轮） |
| `dev-cloud-mcp-token-benchmark` | [浏览器、开发与云基建 MCP 实测横评（15 款工具）：1,064 个子工具与 50.7 万 Token 的冷启动拆账](./roundups/dev-cloud-mcp-token-benchmark.md) | 浏览器、开发与云基建 15 款（1,064 工具，507,596 tok/轮） |
| `data-office-mcp-token-benchmark` | [数据库、知识库与办公 SaaS MCP 实测横评（23 款工具）：从 77 Token 到 8.8 万 Token 的极端两极分化](./roundups/data-office-mcp-token-benchmark.md) | 数据库与办公 SaaS 23 款（703 工具，329,366 tok/轮） |

## 50 篇单工具深度评测

### 一、视频、三维与创意制作（12 款）

| MCP 工具 | 评测文章 | 数据来源 | 工具数 | 原始 tok/轮 | Minified | 折叠后 | 削减率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [DaVinci Resolve MCP Token 实测评测：37 个多路复用工具、每轮 39,780 Token，为什么静态精简反而会弄坏它](./tools/davinci-resolve.md) | 本机实测 | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [LibTV MCP Token 实测评测：70 个画布工具、每轮 38,413 Token，为何 `$defs`/`oneOf` 结构无法靠静态精简解决](./tools/libtv.md) | 本机实测 | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [ComfyUI MCP (`comfy-mcp`) Token 实测评测：39 个工具、约 19,341 Token/轮，以及上游自爆的 109 KB 输出截断事故](./tools/comfy-mcp.md) | 本机实测 | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [EditRoom MCP Token 消耗实测：44 个工具、扁平宽参数膨胀与 95.4% 折叠实测](./tools/editroom.md) | 本机实测 | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [剪映 / CapCut MCP（`jianying-mcp`）Token 消耗评测：20 个实装工具、文档字典陷阱与 94.2% 折叠优化](./tools/jianying-capcut.md) | 公开仓库实查估算 | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Blender MCP（`blender-mcp`）Token 消耗实测：官方 26 工具、RST 文档膨胀与 93.0% 折叠优化](./tools/blender.md) | 本机实测 | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Adobe Premiere Pro MCP Token 实测：283 个工具、38,042 Token，以及全量模式与搜索模式的真实代价](./tools/premiere-pro.md) | 本机实测 | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Adobe After Effects MCP Token 实测：57 个工具、22,250 Token，以及为什么贝塞尔关键帧 Schema 压不动？](./tools/after-effects.md) | 本机实测 | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Final Cut Pro MCP (`fcp-mcp-server`) Token 实测：为什么收拢到 15 个聚合工具，依然要烧 9,171 Token？](./tools/final-cut-pro.md) | 本机实测 | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Unity MCP（`CoplayDev/unity-mcp`）Token 消耗深度评测：50 个巨型动作工具、446 处 `anyOf` 包装与第二层场景陷阱](./tools/unity.md) | 公开仓库实查估算 | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Unreal Engine MCP（`flopperam/unreal-engine-mcp`）Token 消耗深度评测：蓝图文档内嵌 QA 清单、程序化建筑膨胀与节点图倾倒陷阱](./tools/unreal-engine.md) | 公开仓库实查估算 | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Figma MCP（`GLips/Figma-Context-MCP`）Token 消耗深度评测：为什么只有 1,141 Token 的极简 Schema，依然在第二层疯狂爆仓？](./tools/figma.md) | 本机实测 | 2 | 1,141 | 541 | 387 | 66.1% |

### 二、浏览器、开发与云基建（15 款）

| MCP 工具 | 评测文章 | 数据来源 | 工具数 | 原始 tok/轮 | Minified | 折叠后 | 削减率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Chrome DevTools MCP Token 消耗实测：33 个工具每轮 9,165 Token 的结构拆解与多服务叠加账本](./tools/chrome-devtools.md) | 本机实测 | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Playwright MCP（`@playwright/mcp`）Token 消耗实测：极简文案、抗压缩 `anyOf` 与无障碍树膨胀](./tools/playwright.md) | 本机实测 | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [CUA Driver MCP（`cua-driver`）Token 消耗实测：63 个工具 63,122 Token，以及客户端缓存为什么会隐藏 33.7% 的开销](./tools/cua-driver.md) | 本机实测 | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Firecrawl MCP（`firecrawl-mcp`）Token 消耗实测：39 个工具 52,954 Token，以及 `outputSchema` 如何吞掉 43.2% 的冷启动预算](./tools/firecrawl.md) | 本机实测 | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [GitHub MCP Token 消耗实测：为什么 158 个工具每轮吞掉 48,589 Token，纯 Schema 精简却只降 27.3%？](./tools/github.md) | 公开仓库实查估算 | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [GitLab MCP Token 消耗实测：默认 40 工具吞掉 14,601 Token，开启全量工具集可暴涨至 288 个](./tools/gitlab.md) | 本机实测 | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Filesystem MCP Token 消耗实测：5,769 初始 Schema 背后，为什么第二层文件重播才是真正账单杀手？](./tools/filesystem.md) | 本机实测 | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Sentry MCP Token 消耗实测：79 个工具每轮吞掉 90,743 Token，超过一半居然是 `outputSchema`](./tools/sentry.md) | 本机实测 | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Linear MCP Token 消耗实测：为什么 198 个工具每轮吞掉 77,477 Token，如何直降 99.5%？](./tools/linear.md) | 本机实测 | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Jira MCP Token 消耗实测：63 个工具每轮 22,490 Token，FastMCP 元数据与长文档双膨胀拆解](./tools/jira.md) | 本机实测 | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Docker MCP Token 消耗评测：19 个工具每轮 3,232 Token，为什么真正的杀手在第二层日志倾泻？](./tools/docker.md) | 公开仓库实查估算 | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Kubernetes MCP Token 消耗评测：23 个默认工具每轮 7,094 Token，可选工具集与 API 对象膨胀拆解](./tools/kubernetes.md) | 公开仓库实查估算 | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [AWS MCP（`awslabs/mcp` — `aws-api-mcp-server`）Token 消耗评测：提示词手册膨胀、Monorepo 蔓延与批处理返回雪崩](./tools/aws.md) | 公开仓库实查估算 | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Azure MCP（`Azure/azure-mcp`）Token 消耗评测：133 个工具、40.1% 重复鉴权样板与客户端上限击穿](./tools/azure.md) | 公开仓库实查估算 | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗评测：172 个工具、结构化枚举膨胀与 Code Mode 演进](./tools/cloudflare.md) | 公开仓库实查估算 | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 三、数据库与数据仓库（7 款）

| MCP 工具 | 评测文章 | 数据来源 | 工具数 | 原始 tok/轮 | Minified | 折叠后 | 削减率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [PostgreSQL MCP（`crystaldba/postgres-mcp`）Token 消耗实查评测与优化指南](./tools/postgresql.md) | 公开仓库实查估算 | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [MySQL MCP（`benborla/mcp-server-mysql`）Token 消耗实查评测：为什么极简单工具独立折叠反呈 `-402.6%` 负收益？](./tools/mysql.md) | 公开仓库实查估算 | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [SQLite MCP（`jparkerweb/mcp-sqlite`）Token 消耗本机实测与优化指南](./tools/sqlite.md) | 本机实测 | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Redis MCP（`redis/mcp-redis`）Token 消耗实查评测：54 个工具与 57.2% 冗长文档字符串的代价](./tools/redis.md) | 公开仓库实查估算 | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [MongoDB MCP（`mongodb-js/mongodb-mcp-server`）Token 消耗实查评测：34,827 Token 的深层嵌套 AST 黑洞](./tools/mongodb.md) | 公开仓库实查估算 | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [BigQuery MCP（`googleapis/mcp-toolbox`）Token 消耗实查评测：第一层紧凑，第二层 `RECORD`/`STRUCT` 才是大头](./tools/bigquery.md) | 公开仓库实查估算 | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Supabase MCP（`@supabase/mcp-server-supabase`）Token 消耗本机实测：7 大业务域、562 Token 教程与 12.6% 注解税](./tools/supabase.md) | 本机实测 | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 四、办公、知识库、SaaS 与自动化（16 款）

| MCP 工具 | 评测文章 | 数据来源 | 工具数 | 原始 tok/轮 | Minified | 折叠后 | 削减率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [GBrain MCP Token 实测评测：3,471 Token、`parameters` 结构拆解与 5 项常驻基准对照](./tools/gbrain.md) | 本机实测 | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Notion MCP Token 实测评测：23,921 Token、OpenAPI `inputSchema` 密度与精简失效原因](./tools/notion.md) | 本机实测 | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Slack MCP（`korotovsky/slack-mcp-server`）Token 消耗评测：5,744 tok/轮 Schema 拆账与 6 款省流方案对比](./tools/slack.md) | 公开仓库实查估算 | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [飞书 / Lark MCP（`@larksuiteoapi/lark-mcp`）Token 消耗评测：19 工具预设 14,153 tok/轮与 18 层 OpenAPI 深度拆解](./tools/feishu-lark.md) | 本机实测 | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Google Drive MCP Token 实测评测：42,764 Token、131 工具五合一捆绑与重复别名陷阱](./tools/google-drive.md) | 公开仓库实查估算 | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Gmail MCP（`taylorwilsdon/google_workspace_mcp`）Token 消耗评测：14,167 tok/轮拆账与 Pydantic `anyOf` 膨胀分析](./tools/gmail.md) | 公开仓库实查估算 | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Airtable MCP Token 实测评测：5,569 Token、36.2% `outputSchema` 元数据噪声与列裁剪实践](./tools/airtable.md) | 本机实测 | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Salesforce MCP（`@tsmztech/mcp-server-salesforce`）Token 消耗评测：7,351 tok/轮与企业级 SObject 爆仓拆解](./tools/salesforce.md) | 本机实测 | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [HubSpot MCP（`@hubspot/mcp-server`）Token 消耗评测：11,753 tok/轮与无分页读接口爆仓风险](./tools/hubspot.md) | 本机实测 | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Stripe MCP（`@stripe/mcp@0.2.5`）Token 消耗实测：22 个支付工具为什么每轮烧掉 6,357 Token，如何直降 93.9%？](./tools/stripe.md) | 本机实测 | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Shopify Dev MCP（`@shopify/dev-mcp@1.19.6`）Token 消耗实测：区区 5 个工具为什么高达 7,459 Token？](./tools/shopify.md) | 本机实测 | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [WordPress MCP（`docdyhr/mcp-wordpress`）Token 消耗实测：73 个扁平 REST 工具为什么省不下小字，如何直降 96.3%？](./tools/wordpress.md) | 公开仓库实查估算 | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Home Assistant MCP（`homeassistant-ai/ha-mcp`）Token 消耗实测：87 个工具吞掉 88,301 Token/轮，403 个 `anyOf` 联合块从何而来？](./tools/home-assistant.md) | 公开仓库实查估算 | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Obsidian MCP Token 实测评测：2,714 Token、JsonLogic 文档冗余与防全库刷屏护栏](./tools/obsidian.md) | 本机实测 | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Confluence MCP Token 实测评测：13,784 Token、FastMCP 元数据噪声与 `mcp-compressor` 对比](./tools/confluence.md) | 本机实测 | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [n8n MCP（`czlonkowski/n8n-mcp`）Token 消耗实测：工作流节点图与 46 组枚举如何占满 13,530 Token，如何直降 97.1%？](./tools/n8n.md) | 公开仓库实查估算 | 29 | 13,530 | 8,989 | 387 | 97.1% |
