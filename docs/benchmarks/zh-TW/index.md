[總站首頁](../../index.md) | [llms.txt](./llms.txt) | [全量目錄 (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [簡體中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# hardfence 50+4 MCP Token 消耗實測總索引（繁體中文）

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 收錄 50 個主流 MCP 伺服器（2,453 個上游子工具，1,070,315 raw tok/輪，深度精簡後 522,162 tok/輪；30 項本機實測 / 20 項公開倉庫實查估算）。工作站 5 項常駐基準：193 個工具 = 99,331 → 387 tok/輪（-99.6%）；`comfy-mcp`：39 個工具 ≈ 19,341 tok/輪（本機 v0.10.0 即時探針 17,510 tok）。
>
> **利益相關說明**：我是開源專案 `hardfence`（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。矩陣如實對比 Anthropic Tool Search （`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 與 Terse，並坦誠揭露 `hardfence` 目前限制：僅支援本機 `stdio`、硬性要求 Python `>=3.11`、僅執行 `16KB` 硬截斷、無 Web UI 與遠端 HTTP/OAuth 代理。本機數據皆可透過 `uvx hardfence mcp-audit` 離線重現。

## 4 篇總集橫評

| Slug | 橫評標題 | 涵蓋範圍 |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [50 個 MCP 工具實測總表：2,453 個子工具、每輪 1,070,315 Raw Tokens 與 6 套架構工程化壓縮橫評](./roundups/50-mcp-token-benchmark.md) | 旗艦總表：50 款工具全量排行、193 工具基準與 6 套方案公平對比 |
| `video-mcp-token-benchmark` | [影片、三維與創意製作 MCP 實測橫評（12 款工具）：686 個子工具、每輪 233,353 Tokens 與 6 套壓縮方案對比](./roundups/video-mcp-token-benchmark.md) | 影片與創意製作 12 款（686 工具，233,353 tok/輪） |
| `dev-cloud-mcp-token-benchmark` | [瀏覽器、開發與雲端基建 MCP 實測橫評（15 款工具）：1,064 個子工具與每輪 507,596 Tokens 冷啟動拆帳](./roundups/dev-cloud-mcp-token-benchmark.md) | 瀏覽器、開發與雲端基建 15 款（1,064 工具，507,596 tok/輪） |
| `data-office-mcp-token-benchmark` | [資料庫、知識庫與辦公 SaaS MCP 實測橫評（23 款工具）：703 個子工具、從 77 到 88,301 Tokens 的極端兩極分化](./roundups/data-office-mcp-token-benchmark.md) | 資料庫與辦公 SaaS 23 款（703 工具，329,366 tok/輪） |

## 50 篇單工具深度評測

### 一、影片、三維與創意製作（12 款）

| MCP 工具 | 評測文章 | 數據來源 | 工具數 | 原始 tok/輪 | Minified | 折疊後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [DaVinci Resolve MCP Token 實測評測：37 個多工器工具、每輪 39,780 Token，為何靜態精簡反而會破壞它](./tools/davinci-resolve.md) | 本機實測 | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [LibTV MCP Token 實測評測：70 個畫布工具、每輪 38,413 Token，為何 `$defs`/`oneOf` 結構無法靠靜態精簡解決](./tools/libtv.md) | 本機實測 | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [ComfyUI MCP (`comfy-mcp`) Token 實測評測：39 個工具、約 19,341 Token/輪，以及上游自爆的 109 KB 輸出截斷事故](./tools/comfy-mcp.md) | 本機實測 | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [EditRoom MCP Token 消耗實測：44 個工具、扁平寬參數膨脹與 95.4% 折疊實測](./tools/editroom.md) | 本機實測 | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [剪映 / CapCut MCP（`jianying-mcp`）Token 消耗評測：20 個實裝工具、文件字典陷阱與 94.2% 折疊優化](./tools/jianying-capcut.md) | 公開倉庫實查估算 | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Blender MCP（`blender-mcp`）Token 消耗實測：官方 26 工具、RST 文件膨脹與 93.0% 折疊優化](./tools/blender.md) | 本機實測 | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Adobe Premiere Pro MCP Token 實測：283 個工具、38,042 Token，以及全量模式與搜尋模式的真實代價](./tools/premiere-pro.md) | 本機實測 | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Adobe After Effects MCP Token 實測：57 個工具、22,250 Token，以及為何貝茲關鍵影格 Schema 壓不動](./tools/after-effects.md) | 本機實測 | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Final Cut Pro MCP (`fcp-mcp-server`) Token 實測：為何收斂成 15 個多工器工具仍需消耗 9,171 Token](./tools/final-cut-pro.md) | 本機實測 | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Unity MCP（`CoplayDev/unity-mcp`）Token 消耗深度評測：50 個巨型動作工具、446 處 `anyOf` 封裝與第二層場景陷阱](./tools/unity.md) | 公開倉庫實查估算 | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Unreal Engine MCP（`flopperam/unreal-engine-mcp`）Token 消耗深度評測：藍圖文件內嵌 QA 清單、程序化建築膨脹與節點圖傾倒陷阱](./tools/unreal-engine.md) | 公開倉庫實查估算 | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Figma MCP（`GLips/Figma-Context-MCP`）Token 消耗深度評測：為何僅有 1,141 Token 的極簡 Schema，依然在第二層瘋狂爆倉？](./tools/figma.md) | 本機實測 | 2 | 1,141 | 541 | 387 | 66.1% |

### 二、瀏覽器、開發與雲端基建（15 款）

| MCP 工具 | 評測文章 | 數據來源 | 工具數 | 原始 tok/輪 | Minified | 折疊後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Chrome DevTools MCP Token 消耗實測：33 個工具每輪 9,165 Token 的結構拆解與多伺服器疊加帳本](./tools/chrome-devtools.md) | 本機實測 | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Playwright MCP（`@playwright/mcp`）Token 消耗實測：極簡文案、抗壓縮 `anyOf` 與無障礙樹膨脹](./tools/playwright.md) | 本機實測 | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [CUA Driver MCP（`cua-driver`）Token 消耗實測：63 個工具 63,122 Token，以及用戶端快取為何會隱藏 33.7% 的開銷](./tools/cua-driver.md) | 本機實測 | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Firecrawl MCP（`firecrawl-mcp`）Token 消耗實測：39 個工具 52,954 Token，以及 `outputSchema` 如何吞掉 43.2% 的冷啟動預算](./tools/firecrawl.md) | 本機實測 | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [GitHub MCP Token 消耗深度評測：為何 158 個工具每輪吞掉 48,589 Token，純 Schema 精簡卻只降 27.3%？](./tools/github.md) | 公開倉庫實查估算 | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [GitLab MCP Token 消耗實測：預設 40 工具吞掉 14,601 Token，開啟全量工具集可暴漲至 288 個](./tools/gitlab.md) | 本機實測 | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Filesystem MCP Token 消耗實測：5,769 初始 Schema 背後，為什麼第二層檔案重播才是真正帳單殺手？](./tools/filesystem.md) | 本機實測 | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Sentry MCP Token 消耗實測：79 個工具每輪吞掉 90,743 Token，超過一半居然是 `outputSchema`](./tools/sentry.md) | 本機實測 | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Linear MCP Token 消耗實測：為什麼 198 個工具每輪吞掉 77,477 Token，如何直降 99.5%？](./tools/linear.md) | 本機實測 | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Jira MCP Token 消耗實測：63 個工具每輪 22,490 Token，FastMCP 中繼資料與長文件雙重膨脹拆解](./tools/jira.md) | 本機實測 | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Docker MCP Token 消耗評測：19 個工具每輪 3,232 Token，為什麼真正的殺手在第二層日誌傾瀉？](./tools/docker.md) | 公開倉庫實查估算 | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Kubernetes MCP Token 消耗評測：23 個預設工具每輪 7,094 Token，可選工具集與 API 物件膨脹拆解](./tools/kubernetes.md) | 公開倉庫實查估算 | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [AWS MCP（`awslabs/mcp` — `aws-api-mcp-server`）Token 消耗評測：提示詞手冊膨脹、Monorepo 蔓延與批次處理回傳雪崩](./tools/aws.md) | 公開倉庫實查估算 | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Azure MCP（`Azure/azure-mcp`）Token 消耗評測：133 個工具、40.1% 重複驗證樣板與用戶端上限突破](./tools/azure.md) | 公開倉庫實查估算 | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗評測：172 個工具、結構化列舉膨脹與 Code Mode 演進](./tools/cloudflare.md) | 公開倉庫實查估算 | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 三、資料庫與資料倉儲（7 款）

| MCP 工具 | 評測文章 | 數據來源 | 工具數 | 原始 tok/輪 | Minified | 折疊後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [PostgreSQL MCP（`crystaldba/postgres-mcp`）Token 消耗實查評測與最佳化指南](./tools/postgresql.md) | 公開倉庫實查估算 | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [MySQL MCP（`benborla/mcp-server-mysql`）Token 消耗實查評測：為何極簡單工具獨立折疊反呈 `-402.6%` 負收益？](./tools/mysql.md) | 公開倉庫實查估算 | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [SQLite MCP（`jparkerweb/mcp-sqlite`）Token 消耗本機實測與最佳化指南](./tools/sqlite.md) | 本機實測 | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Redis MCP（`redis/mcp-redis`）Token 消耗實查評測：54 個工具與 57.2% 冗長文件字串的代價](./tools/redis.md) | 公開倉庫實查估算 | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [MongoDB MCP（`mongodb-js/mongodb-mcp-server`）Token 消耗實查評測：34,827 Token 的深層巢狀 AST 黑洞](./tools/mongodb.md) | 公開倉庫實查估算 | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [BigQuery MCP（`googleapis/mcp-toolbox`）Token 消耗實查評測與最佳化指南](./tools/bigquery.md) | 公開倉庫實查估算 | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Supabase MCP（`@supabase/mcp-server-supabase`）Token 消耗本機實測：7 大業務域、562 Token 教學與 12.6% 註解稅](./tools/supabase.md) | 本機實測 | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 四、辦公、知識庫、SaaS 與自動化（16 款）

| MCP 工具 | 評測文章 | 數據來源 | 工具數 | 原始 tok/輪 | Minified | 折疊後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [GBrain MCP Token 基準評測：3,471 Raw Tokens、`parameters` Schema 結構拆解與 5 項常駐基準對照](./tools/gbrain.md) | 本機實測 | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Notion MCP Token 基準評測：23,921 Tokens、OpenAPI `inputSchema` 密度與靜態精簡極限](./tools/notion.md) | 本機實測 | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Slack MCP（`korotovsky/slack-mcp-server`）Token 基準評測：5,744 Tokens/輪 Schema 稽核與 6 款最佳化方案對比](./tools/slack.md) | 公開倉庫實查估算 | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [飛書 / Lark MCP（`@larksuiteoapi/lark-mcp`）Token 基準評測：19 工具預設 14,153 Tokens/輪與 18 層 OpenAPI Schema 拆解](./tools/feishu-lark.md) | 本機實測 | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Google Drive MCP Token 基準測試：42,764 Tokens、131 工具五合一綑綁與重複別名陷阱](./tools/google-drive.md) | 公開倉庫實查估算 | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Gmail MCP（`taylorwilsdon/google_workspace_mcp`）Token 消耗評測：14,167 tok/輪拆帳與 Pydantic `anyOf` 膨脹分析](./tools/gmail.md) | 公開倉庫實查估算 | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Airtable MCP Token 基準測試：5,569 Tokens、36.2% `outputSchema` 中繼資料噪訊與欄位投影實務](./tools/airtable.md) | 本機實測 | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Salesforce MCP（`@tsmztech/mcp-server-salesforce`）Token 消耗評測：7,351 tok/輪與企業級 SObject 爆倉拆解](./tools/salesforce.md) | 本機實測 | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [HubSpot MCP（`@hubspot/mcp-server`）Token 消耗評測：11,753 tok/輪與無分頁讀介面爆倉風險](./tools/hubspot.md) | 本機實測 | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Stripe MCP（`@stripe/mcp@0.2.5`）Token 實測評測：22 個支付工具為何每輪消耗 6,357 Token，如何直降 93.9%？](./tools/stripe.md) | 本機實測 | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Shopify Dev MCP（`@shopify/dev-mcp@1.19.6`）Token 實測評測：區區 5 個工具為何高達 7,459 Token？](./tools/shopify.md) | 本機實測 | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [WordPress MCP（`docdyhr/mcp-wordpress`）Token 基準測試：73 個扁平 REST 工具 vs 3 元工具架構，如何直降 96.3%？](./tools/wordpress.md) | 公開倉庫實查估算 | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Home Assistant MCP（`homeassistant-ai/ha-mcp`）Token 基準測試：87 工具、88,301 Tokens/輪與 403 個 `anyOf` 可空區塊](./tools/home-assistant.md) | 公開倉庫實查估算 | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Obsidian MCP Token 基準測試：2,714 Tokens、JsonLogic 文件冗餘與防全庫刷屏護欄](./tools/obsidian.md) | 本機實測 | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Confluence MCP Token 基準測試：13,784 Tokens、FastMCP 中繼資料噪訊與 `mcp-compressor` 對比](./tools/confluence.md) | 本機實測 | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [n8n MCP（`czlonkowski/n8n-mcp`）Token 基準測試：工作流節點圖與 46 組列舉佔用 13,530 Token，如何直降 97.1%？](./tools/n8n.md) | 公開倉庫實查估算 | 29 | 13,530 | 8,989 | 387 | 97.1% |
