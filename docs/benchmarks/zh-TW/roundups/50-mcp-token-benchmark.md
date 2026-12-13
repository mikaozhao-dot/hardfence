[English](../../en/roundups/50-mcp-token-benchmark.md) | [簡體中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# 50 個 MCP 工具實測總表：2,453 個子工具、每輪 1,070,315 Raw Tokens 與 6 套架構工程化壓縮橫評

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。為確保這份基準測試對工程團隊具備真實參考價值，下文對所有比較方案皆如實列出其架構優勢、適用邊界與一手倉庫或官方文件連結，對 `hardfence` 自身的限制（目前僅支援本機 `stdio` 傳輸、無 Web UI 圖形介面、無遠端 HTTP 或 OAuth 代理功能、硬性要求 Python `>=3.11`、僅對超過 `16KB` 的回應執行硬截斷而不做無損 JSON 重新編碼）亦同等坦誠揭露；所有本機實測數據皆可透過 `uvx hardfence mcp-audit` 在零連網環境下離線重現。

當 AI 程式設計與自動化助理（Claude Code、Cursor、Codex CLI、Antigravity）從「僅讀取幾個本機檔案」走向「同時掛載影片剪輯、雲端原生維運、問題追蹤系統、資料庫與企業級 SaaS 整合」時，Model Context Protocol（MCP）所帶來的上下文 Token 帳單膨脹，會迅速從隱性開銷演變成生產瓶頸。許多團隊在追查為何 200k 上下文視窗不到幾十分鐘就觸頂、或為何開啟了 Prompt Caching（前綴快取）依然產生高額帳單時，往往只盯著對話正文，卻忽略了每一輪請求前端靜默注入的 **`tools/list` JSON Schema 固定基礎稅**。

為了替工程團隊提供一份可驗證、可重現的定量基準，我們對社群高頻使用的 **50 個主流 MCP 伺服器（MCP Server）** 進行了系統性 Schema 拆帳，涵蓋 **影片與創意製作（12 款）**、**瀏覽器、開發與雲端基建（15 款）**、**資料庫與資料倉儲（7 款）** 以及 **辦公、知識庫、SaaS 與自動化（16 款）** 四大領域，合計共 **2,453 個上游子工具**，原始冷啟動體積高達 **1,070,315 raw tokens/輪**（即使經過結構化 JSON 精簡後仍達 **522,162 minified tokens**）。在此基礎上，我們比較了透過 `hardfence mcp-diet` 雙工具延遲探索微核心（固定 **387 tok/輪**）折疊後的成本曲線，並針對目前主流的 **6 套 MCP 省 Token 方案** 進行公平的橫向實測與取捨分析。

---

## 一、數據來源邊界與統一計量口徑

為避免將「本機探針實測」與「公開倉庫原始碼估算」混為一談，本總表嚴格執行雙軌數據來源標註，並在全部 50 篇單工具拆解與 3 篇分領域橫評中維持一致口徑：

1. **本機實測（`30` 個伺服器）**：透過本機 `stdio` 探針（`mcp_probe.probe_server`）啟動真實 MCP 伺服器程序，或讀取工作站本機 MCP 快取快照，直接擷取 MCP `tools/list` 協定回傳的完整 JSON Schema。註：本報告已將工作站本機路徑與使用者名稱做統一去識別化處理，僅保留通用探針或快取識別標記。
2. **公開倉庫實查估算（`20` 個伺服器）**：當缺乏本機常駐程序、雲端 SaaS 憑證或桌面宿主執行時期時，直接檢出目標開源專案的鎖定 Git Commit、官方工具快照檔案或已發佈的 npm 套件建置產物，擷取實際註冊的工具定義與參數 Schema（排除測試輔助與未啟用分支），並精確記錄倉庫位址與 Commit SHA。
3. **確定性 Token 估算公式**：全量 50 個工具皆統一採用 `hardfence` 內建且零外部相依的確定性估算器 `estimate_tokens()`（定義於 `skills/mcp-diet/scripts/schema_minifier.py`）：
   ```python
   math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
   ```
   其中 `utf8_bytes` 為工具名稱、說明文字與 JSON Schema 參數序列化後的 UTF-8 位元組長度，`punct_count` 統計 JSON 結構標點 `{ } [ ] : , "` 的總數。結構化精簡則使用 `minify_tool_schema()`，在保留必要欄位名稱、型別與淺層參數結構的前提下，移除冗長文字說明、中繼資料鍵值與多餘包裝提示。
4. **微核心折疊基準**：`hardfence mcp-diet` 代理層僅對用戶端暴露 `mcp_discover` 與 `mcp_invoke` 兩個微核心工具，固定佔用 **387 tok/輪**，與後端掛載的上游工具總數無關。

---

## 二、核心發現與四大領域分佈概覽

將 50 個 MCP 伺服器依業務情境劃分為四大領域後，可以清楚看見上下文膨脹高度集中的特徵：

| 領域分類 | 收錄工具數（本機實測 / 倉庫擷取） | 上游子工具總數 | 原始 Schema 開銷（tok/輪） | 深度精簡後（Minified） | 單服務折疊後（`mcp-diet`） | 頭部高耗能代表 | 分領域橫評 |
| :--- | :---: | ---: | ---: | ---: | ---: | :--- | :--- |
| **一、影片、三維與創意製作** | 12（9 / 3） | 686 | **233,353** | 123,668 | 387 / 代理 | [`davinci-resolve`](../tools/davinci-resolve.md)（37 工具，39,780）、[`libtv`](../tools/libtv.md)（38,413）、[`premiere-pro`](../tools/premiere-pro.md)（38,042） | [影片與創意 MCP 橫評](./video-mcp-token-benchmark.md) |
| **二、瀏覽器、開發與雲端基建** | 15（9 / 6） | 1,064 | **507,596** | 228,875 | 387 / 代理 | [`sentry`](../tools/sentry.md)（90,743）、[`linear`](../tools/linear.md)（77,477）、[`cua-driver`](../tools/cua-driver.md)（63,122） | [開發與雲端基建 MCP 橫評](./dev-cloud-mcp-token-benchmark.md) |
| **三、資料庫與資料倉儲** | 7（2 / 5） | 166 | **57,944** | 28,957 | 387 / 代理 | [`mongodb`](../tools/mongodb.md)（34,827）、[`supabase`](../tools/supabase.md)（10,500）、[`redis`](../tools/redis.md)（8,328） | [資料庫與辦公 MCP 橫評](./data-office-mcp-token-benchmark.md) |
| **四、辦公、知識庫、SaaS 與自動化** | 16（10 / 6） | 537 | **271,422** | 140,662 | 387 / 代理 | [`home-assistant`](../tools/home-assistant.md)（88,301）、[`google-drive`](../tools/google-drive.md)（42,764）、[`notion`](../tools/notion.md)（23,921） | [資料庫與辦公 MCP 橫評](./data-office-mcp-token-benchmark.md) |
| **全量 50 項合計** | **50（30 / 20）** | **2,453** | **1,070,315** | **522,162** | **387 / 堆疊** | `sentry`、`home-assistant`、`linear` | — |

從全量數據中可歸納出四項關鍵工程發現：

- **開發與雲端基建（507,596 tok，佔總量 47.4%）與辦公/SaaS（271,422 tok，佔 25.4%）為主要膨脹來源**：僅這兩大類加上影片製作（233,353 tok，佔 21.8%），即貢獻了全部 Schema 體積的 **94.6%**。
- **單工具平均體積差距高達 19 倍**：[`shopify`](../tools/shopify.md)（`@shopify/dev-mcp`）雖然僅有 5 個工具，但單是 `learn_shopify_api` 就佔 **4,209 tok**，平均每個工具高達 **1,492 tok**；[`firecrawl`](../tools/firecrawl.md) 平均 **1,358 tok/工具**；[`sentry`](../tools/sentry.md) 平均 **1,149 tok/工具**（`get_issue_details` 單項達 **5,295 tok**）；相較之下，`benborla/mcp-server-mysql` 僅有 1 個工具 **77 tok**。
- **單靠靜態精簡遠遠不足**：即使將 50 個伺服器的冗長說明全數剔除並壓縮參數深度，全量依然高達 **522,162 minified tokens**（平均僅縮減 51.2%），遇到 [`premiere-pro`](../tools/premiere-pro.md)（283 工具）、[`linear`](../tools/linear.md)（198 工具）、[`cloudflare`](../tools/cloudflare.md)（172 工具）、[`github`](../tools/github.md)（158 工具）與 [`azure`](../tools/azure.md)（133 工具），仍會單獨突破 Cursor 的 **40 工具上限** 與 OpenAI 系列的 **128 函式上限**。
- **極簡單工具不適合單獨折疊**：[`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）原始 Schema 僅 **77 tok**，低於 `mcp-diet` 代理微核心本身的 **387 tok**，單獨封裝反而淨增 **-402.6%** 開銷。這驗證了折疊代理的價值主要集中在「高工具數／高 Schema 體積伺服器」或「多伺服器合併掛載」的整合情境。

---

## 三、真實工作站 5 項常駐基準實測（99,331 → 387 Tokens/輪）

在實驗室的真實生產工作站上，我們以 `uvx hardfence mcp-audit` 盤點了日常預設常駐開啟的 5 個核心 MCP 伺服器，作為評估多服務併發掛載成本的鎖定基準：

| MCP 伺服器 | 數據來源 | 管線職責 | 工具數 | 原始 Schema（tok/輪） | 單工具均值 | Minified | 折疊後（`mcp-diet`） | 詳情評測 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 本機實測 | 達芬奇時間軸、調色頁、媒體池與算圖交付 | 37 | **39,780** | 1,075 | 3,411 | 387 (-99.0%) | [davinci-resolve](../tools/davinci-resolve.md) |
| [`libtv`](../tools/libtv.md) | 本機實測 | 生成式分鏡畫布、角色資產與視覺管線 | 70 | **38,413** | 549 | 23,787 | 387 (-99.0%) | [libtv](../tools/libtv.md) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | 本機實測 | 瀏覽器即時除錯與發佈檢查 | 33 | **9,165** | 278 | 6,073 | 387 (-95.8%) | [chrome-devtools](../tools/chrome-devtools.md) |
| [`editroom`](../tools/editroom.md) | 本機實測 | 剪輯組裝、字幕與音訊輔助處理 | 44 | **8,502** | 193 | 6,792 | 387 (-95.4%) | [editroom](../tools/editroom.md) |
| [`gbrain`](../tools/gbrain.md) | 本機實測 | 專案知識庫與持久記憶檢索 | 9 | **3,471** | 386 | 3,095 | 387 (-88.9%) | [gbrain](../tools/gbrain.md) |
| **5 項常駐合計** | **本機實測** | **標準常駐工作站管線** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** | — |
| *（選配）* [`comfy-mcp`](../tools/comfy-mcp.md) | 本機實測 | 本機 ComfyUI 節點工作流橋接 | +39 | ≈ +19,341 | 496 | +3,909 | 納入同一個 387 | [comfy-mcp](../tools/comfy-mcp.md) |
| **6 項擴充堆疊** | **本機實測** | **完整剪輯與 ComfyUI 節點工作站** | **232** | **118,672（>118k）** | **512** | **47,067** | **387 (-99.7%)** | — |

*(註記：[`comfy-mcp`](../tools/comfy-mcp.md) 沿用鎖定基準 **39 工具 ≈ 19,341 tok/輪**；於本機 `comfy_mcp` v0.10.0 執行即時 `stdio` 探針實測為 `39` 工具 = `17,510` raw tokens，兩者僅反映上游文件字串微調，工具介面維持 39 個不變。)*

在未經延遲折疊的情況下，僅掛載上述 5 項常駐伺服器，第 1 輪就會吃掉 **99,331 個輸入 Token**——在模型尚未讀入任何一行程式碼或專案資料前，便已佔滿 200k 上下文視窗將近一半；若再把本機用於生成動態素材的 [`comfy-mcp`](../tools/comfy-mcp.md)（**39 工具 ≈ 19,341 tok/輪**）一併打開，6 個服務總計高達 **118,672 tok/輪**。將這組本機 `stdio` 服務統一收斂至單一 `hardfence mcp-diet` 微核心後，常駐 5 項合計的 Schema 固定稅直接從 **99,331 降至 387 tok/輪（-99.6%）**。

---

## 四、50 個 MCP 工具全量實測與估算總表

下表依原始 Schema Token 開銷（`raw_tokens`）由高到低排列全部 **50 個建檔 MCP 伺服器**。`折疊後` 欄位皆指單一伺服器或整合堆疊接入 `hardfence mcp-diet` 代理後的微核心體積（**387 tok/輪**）；點選工具名稱即可前往對應的單工具深度拆解報告。

| 排名 | MCP 工具（`slug`） | 領域分類 | 數據來源 | 子工具數 | 原始 tok/輪 | 均值/工具 | Minified | 折疊後 | 削減率 | 膨脹標籤（Bloat Tags） | 最重子工具（Raw Tok）與模式註記 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | 開發與雲端 | 本機實測 | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | 冗長說明、深層 Schema、冗餘列舉 | `get_issue_details` (5,295)、`get_alert_rule` (2,966)、`get_issue_activity` (2,304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | 辦公/SaaS | 公開倉庫實查估算 | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | 冗長說明、深層 Schema、冗餘列舉 | `ha_manage_backup` (4,208)、`ha_manage_app` (3,585)、`ha_get_logs` (3,146)。*預設 `ENABLE_TOOL_SEARCH=false`；開啟 `=true` 可啟用內建搜尋模式。* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | 開發與雲端 | 本機實測 | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | 深層 Schema、冗餘列舉、工具氾濫 | `linear_searchIssues` (2,098)、`linear_updateDocument` (1,134)、`linear_createManagedOAuthApplication` (1,016)。*實測 `@tacticlaunch/mcp-linear`；輕量版 `jerhadf/linear-mcp-server` 僅 5 工具。* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | 開發與雲端 | 本機實測 | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | 冗長說明、深層 Schema、冗餘列舉 | `get_window_state` (3,995)、`start_session` (2,428)、`drag` (2,263)。*即時二進位探針 `63,122` tok；工作站快取快照為 `41,836` tok。* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | 開發與雲端 | 公開倉庫實查估算 | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | 深層 Schema、冗餘列舉、工具氾濫 | `query_worker_observability` (1,997)、`get_bots_data` (1,506)、`get_http_data` (1,496)。*聚合 `mcp-server-cloudflare` 全域 Worker；新版 `cloudflare/mcp` 收斂為 2 工具 Code Mode。* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | 開發與雲端 | 本機實測 | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | 冗長說明、深層 Schema、冗餘列舉 | `jobs_search` (3,562)、`firecrawl_search` (3,114)、`firecrawl_research_lookup_protein` (2,987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | 開發與雲端 | 公開倉庫實查估算 | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | 冗長說明、深層 Schema、冗餘列舉 | `azmcp_cloudarchitect_design` (1,397)、`azmcp_deploy_architecture_diagram_generate` (1,188)。*擷取 `--mode all`（133 指令）；預設 `namespace` 模式為 ~32 個路由工具以避開 VS Code 128 工具上限。* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | 開發與雲端 | 公開倉庫實查估算 | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | 深層 Schema、冗餘列舉、中繼資料雜訊 | `projects_write` (2,125)、`custom_properties_write` (1,176)、`issue_write` (1,138)。*自 159 份快照擷取 158 個去重工具（排除 7 份輸出快照）。* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | 辦公/SaaS | 公開倉庫實查估算 | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | 深層 Schema、冗餘列舉、工具氾濫 | `applyParagraphStyle` (1,863)、`formatGoogleDocParagraph` (1,793)、`styleDocTable` (1,433)。*整合 Drive、Docs、Sheets、Slides、Calendar 與管理介面。* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | 影片與創意 | 本機實測 | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | 冗長說明、中繼資料雜訊、工具氾濫 | `timeline` (6,142)、`resolve_control` (3,342)、`media_analysis` (3,036)。*5 項常駐工作站基準第 1 大戶。* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | 影片與創意 | 本機實測 | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | 冗長說明、深層 Schema、冗餘列舉 | `ask_followup_questions` (2,049)、`export_video` (1,994)、`update_node` (1,740)。*5 項常駐工作站基準第 2 大戶。* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | 影片與創意 | 本機實測 | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | 深層 Schema、冗餘列舉、中繼資料雜訊 | `build_brand_spot_from_mogrt_and_assets` (1,272)、`assemble_product_spot` (1,140)。*實測 `PREMIERE_MCP_TOOLSET=full`（283 工具）；預設搜尋模式僅暴露 5 個元工具（839 tok）。* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | 資料庫 | 公開倉庫實查估算 | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | 冗長說明、深層 Schema、冗餘列舉 | `atlas-streams-build` (5,495)、`export` (3,590)、`explain` (3,578)。*含 Atlas 完整 49 工具；無 Atlas 憑證時預設註冊 27 個核心工具。* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | 影片與創意 | 公開倉庫實查估算 | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | 冗長說明、深層 Schema、冗餘列舉 | `manage_physics` (2,332)、`manage_ui` (2,081)、`manage_graphics` (1,928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | 辦公/SaaS | 本機實測 | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | 深層 Schema | `API-update-page-markdown` (1,794)、`API-post-search` (1,459)、`API-patch-page` (1,215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | 開發與雲端 | 本機實測 | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | 冗長說明、工具氾濫 | `jira_update_issue` (1,210)、`jira_get_issue` (1,030)、`jira_update_proforma_form_answers` (829)。*`sooperset/mcp-atlassian` 僅啟用 Jira 憑證。* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | 影片與創意 | 本機實測 | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | 冗長說明、深層 Schema、冗餘列舉 | `animate-to-audio` (1,634)、`animate-from-data` (1,592)、`populate-template` (1,355)。*實測 `after-effects-mcp@1.13.0`；`Dakkshin` 分支僅註冊 13 工具。* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | 影片與創意 | 本機實測 | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | 冗長說明、深層 Schema、中繼資料雜訊 | `search_templates` (867)、`nodes` (770)、`set_workflow_slot` (719)。*鎖定基準 19,341 tok；本機 v0.10.0 即時探針為 17,510 tok。* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | 開發與雲端 | 本機實測 | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | 深層 Schema、冗餘列舉、工具氾濫 | `create_merge_request_thread` (1,713)、`list_issues` (903)、`list_merge_requests` (844)。*預設核心 40 工具；開啟選配群組可擴展至 288 工具。* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | 辦公/SaaS | 公開倉庫實查估算 | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | 冗長說明、深層 Schema | `draft_gmail_message` (3,899)、`send_gmail_message` (3,601)、`get_gmail_message_content` (1,395) |
| 21 | [飛書 / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | 辦公/SaaS | 本機實測 | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | 深層 Schema、冗餘列舉、中繼資料雜訊 | `im_v1_chat_create` (2,299)、`bitable_v1_appTable_create` (2,142)、`im_v1_message_create` (1,262)。*預設組合 19 工具；`-t preset.all` 可達 100+ 工具。* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | 辦公/SaaS | 本機實測 | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | 冗長說明、工具氾濫 | `confluence_create_page` (844)、`confluence_update_page` (818)、`confluence_upload_attachment` (785)。*`sooperset/mcp-atlassian` 僅啟用 Confluence 憑證。* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | 辦公/SaaS | 公開倉庫實查估算 | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | 冗長說明、深層 Schema、冗餘列舉 | `n8n_test_workflow` (995)、`n8n_manage_datatable` (987)、`n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | 辦公/SaaS | 本機實測 | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | 冗長說明、深層 Schema、冗餘列舉 | `hubspot-search-objects` (1,252)、`hubspot-create-property` (1,180)、`hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | 影片與創意 | 公開倉庫實查估算 | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | 冗長說明、工具氾濫 | `set_blueprint_variable_properties` (1,888)、`add_node` (1,277)、`set_node_property` (1,209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | 資料庫 | 本機實測 | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | 冗長說明、深層 Schema、冗餘列舉 | `create_notebook` (1,414)、`query_logs` (808)、`run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | 辦公/SaaS | 公開倉庫實查估算 | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | 冗餘列舉、工具氾濫 | `wp_create_post` (592)、`wp_update_post` (581)、`wp_list_posts` (456)。*`docdyhr/mcp-wordpress`（73 工具）對照官方 3 元工具 `WordPress/mcp-adapter`。* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | 影片與創意 | 本機實測 | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | 冗長說明、冗餘列舉 | `edit` (4,798)、`inspect` (587)、`gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | 開發與雲端 | 本機實測 | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | 冗長說明、深層 Schema、冗餘列舉 | `emulate` (712)、`get_css_styles` (602)、`set_logpoints` (587)。*5 項常駐工作站基準成員。* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | 影片與創意 | 本機實測 | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | 冗長說明、深層 Schema、工具氾濫 | `set_transform` (1,109)、`set_effects` (727)、`export` (520)。*5 項常駐工作站基準成員。* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | 資料庫 | 公開倉庫實查估算 | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | 冗長說明、深層 Schema、工具氾濫 | `scan_keys` (530)、`hybrid_search` (518)、`create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | 辦公/SaaS | 本機實測 | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | 冗長說明、深層 Schema、冗餘列舉 | `learn_shopify_api` (4,209)、`validate` (1,167)、`feedback` (1,006)。*全表單工具均值最高（1,492 tok/工具）。* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | 辦公/SaaS | 本機實測 | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | 冗長說明、深層 Schema、冗餘列舉 | `salesforce_aggregate_query` (899)、`salesforce_search_all` (836)、`salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | 開發與雲端 | 公開倉庫實查估算 | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | 冗長說明 | `resources_list` (704)、`pods_top` (545)、`pods_list_in_namespace` (521)。*預設 `core`+`config`（23 工具）；選配群組再增 43+ 工具。* |
| 35 | [剪映 / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | 影片與創意 | 公開倉庫實查估算 | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | 冗長說明、深層 Schema | `add_text_segment` (1,434)、`add_video_segment` (937)、`add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | 辦公/SaaS | 本機實測 | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | 冗長說明、深層 Schema、冗餘列舉 | `create_coupon` (602)、`update_subscription` (599)、`update_dispute` (570)。*`@stripe/mcp@0.2.5 --tools=all`；`0.3.x` 改為遠端託管。* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | 開發與雲端 | 本機實測 | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | 深層 Schema、中繼資料雜訊、工具氾濫 | `browser_take_screenshot` (476)、`browser_emulate_media` (369)、`browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | 開發與雲端 | 本機實測 | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | 冗長說明、深層 Schema、中繼資料雜訊 | `edit_file` (611)、`directory_tree` (517)、`search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | 辦公/SaaS | 公開倉庫實查估算 | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | 冗長說明 | `conversations_search_messages` (821)、`conversations_unreads` (414)、`conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | 辦公/SaaS | 本機實測 | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | 深層 Schema、中繼資料雜訊 | `list_records` (528)、`describe_table` (471)、`list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | 影片與創意 | 本機實測 | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | 冗長說明、冗餘列舉、中繼資料雜訊 | `get_python_api_docs` (806)、`search_manual_docs` (481)、`search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | 辦公/SaaS | 本機實測 | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | 深層 Schema | `remember` (736)、`context_pack` (632)、`recall` (613)。*5 項常駐工作站基準成員。* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | 開發與雲端 | 公開倉庫實查估算 | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | 深層 Schema | `recreate_container` (544)、`run_container` (511)、`create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | 辦公/SaaS | 本機實測 | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | 冗長說明 | `obsidian_complex_search` (575)、`obsidian_patch_content` (352)、`obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | 開發與雲端 | 公開倉庫實查估算 | 3 | 2,266 | 755 | 331 | 387 | 82.9% | 冗長說明、深層 Schema | `suggest_aws_commands` (935)、`call_aws` (907)、`get_execution_plan` (424)。*`aws-api-mcp-server`；同倉庫 `aws-iac` 另含 8 工具（4,770 tok）。* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | 資料庫 | 公開倉庫實查估算 | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | 緊湊（Compact） | `analyze_contribution` (544)、`search_catalog` (305)、`ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | 資料庫 | 公開倉庫實查估算 | 8 | 1,286 | 161 | 899 | 387 | 69.9% | 緊湊（Compact） | `explain_query` (351)、`analyze_db_health` (238)、`get_top_queries` (159)。*對照 Anthropic 已封存單工具版僅 42 tok。* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | 影片與創意 | 本機實測 | 2 | 1,141 | 570 | 541 | 387 | 66.1% | 深層 Schema | `download_figma_images` (803)、`get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | 資料庫 | 本機實測 | 8 | 962 | 120 | 742 | 387 | 59.8% | 中繼資料雜訊 | `update_records` (179)、`read_records` (152)、`delete_records` (135)。*實測 `jparkerweb/mcp-sqlite`；官方 Python 版於 Python 3.14 / `mcp` 2.x 會拋出 `AttributeError`。* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | 資料庫 | 公開倉庫實查估算 | 1 | 77 | 77 | 77 | 387 | **-402.6%** | 緊湊（Compact） | `mysql_query` (77)。*單工具 77 < 387，單獨折疊淨增開銷；對照 `googleapis/mcp-toolbox` MySQL 含 11 工具。* |

---

## 五、帳單為何會失控：第一層 Schema 稅與第二層回傳體雪球

透過拆解這 50 個伺服器，我們發現 MCP Token 成本失控並非單一原因，而是兩層截然不同的結構性機制同時放大帳單：

### 1. 第一層：冷啟動 `tools/list` 基礎稅與前綴快取擊穿（Cache Collapse）
在標準用戶端運作模式下，每次向模型發送訊息，用戶端都會將所有已掛載 MCP 的工具定義注入系統前綴。以 [`sentry`](../tools/sentry.md)（90,743 tok）與 [`home-assistant`](../tools/home-assistant.md)（88,301 tok）為例，單是 `get_issue_details`（5,295 tok）與 `ha_manage_backup`（4,208 tok）兩個工具的 Schema，就已相當於一篇長篇技術文件的體積。

許多開發者寄望透過大型語言模型供應商的 **Prompt Caching（前綴快取）** 來吸收這筆固定開銷。然而在真實工程工作流中，前綴快取極易發生 **雪崩失效（Cache Collapse）**：
- **5 分鐘 TTL 過期**：人工檢視程式碼審查、等待 Docker 建置、達芬奇算圖匯出或檢查 CI 執行紀錄，動輒超過 5 分鐘快取有效期，使下一句簡短提示詞瞬間變成完整的未命中 Cache Write 計費。
- **子代理分支與並行任務派發**：每派生一個子代理（Subagent）或啟動無頭 CLI 執行序，都會各自獨立支付冷啟動前綴成本。
- **伺服器重連與工具排序微調**：某個本機 `stdio` MCP 程序崩潰重啟、或環境旗標切換導致 `tools/list` 順序些微變動，都會立刻破壞位元組級完全一致的前綴雜湊，迫使快取全面重建。
- **注意力稀釋與硬上限觸發**：即便快取命中，將 150～280 個 Schema 塞進作用中視窗仍會稀釋模型選用參數的準確率，並直接撞破 Cursor 40 工具與 OpenAI 128 函式的硬性限制。

而在光譜另一端的 [`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`），只有單一 `mysql_query` 工具、僅佔 **77 tokens**。為一個 77 Token 的伺服器單獨套上 `387` Token 的代理微核心，會產生 **-402.6%** 的負收益——這個損益兩平邊界說明：只有當單伺服器超過 ~`400+` Token（實務建議 `1,000～1,500+` tok/輪），或將多個中小型服務收斂進同一個共享 `387` Token 代理時，延遲折疊才具備穩定正報酬。

### 2. 第二層：`tools/call` 大型回傳體滾雪球（Response Snowball）
即使將初始 Schema 壓至極低，一旦工具執行後回傳未經裁剪的龐大結果，例如：
- `github` 拉取長篇 Pull Request Diff 或全量 Issue 清單；
- `google-drive` 或 `notion` 讀取長篇文件與巢狀 Block 樹；
- `davinci-resolve` 或 `after-effects` 回傳完整時間軸片段陣列或圖層樹；
- `cua-driver` 或 `chrome-devtools` 注入大段 DOM 快照或無障礙樹狀態；

這些動輒數萬 Token 的回傳 JSON 會立刻沉積在對話歷史（Messages）中，並在後續 10～30 輪每次互動時被 **反覆重播計費**，直到上下文壓縮機制介入為止。

---

## 六、6 套主流 MCP 省 Token 方案公平比較

釐清「第一層 Schema 膨脹」與「第二層回傳體雪球」後，市面上主流的 6 套最佳化方案各有明確的架構定位與真實邊界（數據嚴格對照 `competitor_specs.json` 與各自原始碼實測）：

| 方案名稱 | 主攻層級 | 傳輸協定與支援用戶端 | 核心機制與暴露介面 | 實測或官方節省幅度 | 執行時期與授權 | 誠實取捨與限制 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 僅限託管 API 與 Claude Code | 標記 `defer_loading: true`，由伺服器端正則（`tool_search_tool_regex_20251119`）或 BM25（`tool_search_tool_bm25_20251119`）按需展開 | 初始減少約 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | 閉源託管 API（0 本機代理程序） | 深度綁定 Claude API 與 Claude Code，無法跨至 Cursor、Codex CLI 或 Antigravity；API 酬載仍須上傳完整工具定義供索引；不壓縮第二層回傳體。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層 + 選配第二層收縮 | `stdio`、`streamable-http`、`sse`、OAuth；任意 MCP 用戶端 | 透過 `get_tool_schema` + `invoke_tool` 代理，支援 `low`/`medium`/`high`/`max` 壓縮與可還原 `--shrinkfit`（>20k 字元） | 初始 Schema 省 **70%–97%** | Rust 編譯核心 + Python（`mcp-compressor==0.40.3`）/ TS 綁定（Apache-2.0） | 仰賴編譯態 Rust/PyO3/napi-rs 原生二進位元件；僅處理 MCP 代理本身，未提供離線非 MCP 工作階段帳單分析與快取擊穿診斷。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離 | `stdio`、`streamable-http`、`sse`；任意 MCP 用戶端 | 本機 Go 常駐程式 + BM25 檢索（`retrieve_tools`、`describe_tool`、`call_tool_read`/`write`/`destructive`）+ TPA 工具投毒隔離與 SARIF 掃描 | BM25 Top-K 按需探索（繞過 Cursor 40 / OpenAI 128 上限） | Go 單一二進位常駐程式 + 內嵌 Web UI / macOS 選單列（MIT） | 常駐守護程序與隔離審批流程對個人輕量工作站維運偏重；未進行第二層無損 JSON 結構壓縮。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** ([文件](https://docs.metamcp.com)) | 第一層：工作區隔離 | `stdio`、`streamable-http`、`sse`；任意 MCP 用戶端 | 視覺化 Web GUI 閘道器，依 Namespace / Workspace 分組暴露統一端點（`ServerName__toolName`），支援單工具開關與說明覆寫 | 視人工拆分 Workspace 粒度而定 | Docker Compose + Node.js + 後端資料庫 + Web GUI（MIT） | **啟用中的同一個 Workspace 內部不做每輪 BM25 自動折疊**；基礎設施較重；上游 README 已註記維護節奏放緩。 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二層：回傳體** | `stdio` 透明代理；任意 stdio 用戶端 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`）消除重複 JSON 鍵值與跨呼叫增量，並做往返驗證 | GitHub API 回傳省 **59.1%**；冗餘 JSON 省 **40%–80%+**；MCP 回傳成本降 **22.6%**（折合完整工作階段總帳單省 **0.71%**） | Python `terse-mcp` 套件（MIT） | **完全不壓縮初始 `tools/list` Schema**（第一層冷啟動稅維持 100% 不變）；需負擔一次性格式引導提示詞，必須與第一層折疊器串聯使用。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 事後診斷 | 僅限本機 `stdio`；Claude Code、Cursor、Codex CLI、Antigravity | 純標準函式庫 `stdio` 代理（`mcp_discover` + `mcp_invoke` = `387` tok/輪）+ `<0.2ms` 記憶體 Okapi BM25 + `16KB` 分頁截斷 + `token-autopsy` + 3 項安全 Hook | 5 服務工作站 **99,331 → 387（-99.6%）**；93 工具示範 **28,050 → 387（-98.62%）** | 純 Python `>=3.11` 標準函式庫，0 外部相依、AST 驗證 0 連網（MIT；PyPI `hardfence v1.1.3`） | **目前僅支援本機 `stdio`**（無 Web GUI、無遠端 HTTP/OAuth 代理）；要求 Python `>=3.11`；對 `>16KB`（`16,384 B`）回傳僅作硬截斷與分頁提示，不做 Terse 式無損重編碼。 |

### 架構取捨重點拆解
- **若只使用 Claude Code 且不想部署本機中介層**：Anthropic 的 `defer_loading` 是最乾淨的原廠方案，能原生維持 Prompt Cache 邊界；但其約 **85%** 的縮減幅度在大型多伺服器堆疊上仍低於 `mcp-diet` 的 **99%+**，且一旦切換至 Cursor 或 Codex CLI 便無法沿用。
- **若必須連線遠端 Streamable HTTP 或 OAuth MCP**：Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/)（含 `--shrinkfit`）與 [`mcpproxy-go`](https://docs.mcpproxy.app/) 支援遠端傳輸協定，補齊了 `hardfence` 與 `Terse` 專注於本機 `stdio` 而不支援的遠端場景。
- **若重視第三方社群工具的投毒防護**：[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) 將 BM25 探索與工具投毒攻擊（TPA）隔離、Snyk/Semgrep/Trivy SARIF 掃描結合；而 `hardfence` 則專注於本機端的 `egress-shield`、`atomic-edit-guard` 與 `slop-gate` Hook 防護。
- **若第二層回傳體成為主要帳單來源**：建議將 [`Terse`](https://github.com/inth3shadows/terse) 串聯在第一層折疊代理之下。正如 Terse 自身遙測數據所指出：在快取命中的工作階段裡，第二層壓縮雖能將 MCP 回傳成本大砍 `22.6%`（GitHub 列表省 `59.1%`），但在完整 Claude Code 會話總帳單中僅佔 `0.71%`——這印證了最佳化前必須先審計真實消耗分佈。

---

## 七、60 秒本機自檢指令手冊與選型決策矩陣

在安裝任何代理工具前，建議先花 60 秒以零連網 CLI 掃描本機真實設定與歷史帳單：

```bash
# 1. 離線唯讀掃描本機已設定的所有 MCP 伺服器 Schema 佔用（0 連網、不外傳設定）
uvx hardfence mcp-audit

# 2. 回溯過去 7 天本機對話紀錄，歸因 Schema 重播、前綴快取擊穿與工具回傳體浪費
uvx hardfence autopsy --days 7
```

解讀審計報表的兩條實務閾值：
- **單伺服器閾值（`>5,000 tok/輪`）**：排行榜第 `#1`（[`sentry`](../tools/sentry.md)，90,743）到第 `#41`（[`blender`](../tools/blender.md)，5,551）皆在第 1 輪即超過 `5,000` Token，建議全面納入延遲折疊代理。
- **工作區總量閾值（`>15,000 tok/輪` 或 `>40 工具`）**：即使是 [`postgresql`](../tools/postgresql.md)（1,286）、[`sqlite`](../tools/sqlite.md)（962）或 [`mysql`](../tools/mysql.md)（77）這類輕量服務，一旦與大型 SaaS 或雲端伺服器同時掛載，也應合併收斂至同一個共享 `387` Token 代理；唯有單獨使用 `mysql`（77 tok）時才應保持原生直連（否則將產生 `-402.6%` 淨增開銷）。

| 你的實際工作流與工程限制 | 首選推薦架構 | 核心理由 |
| :--- | :--- | :--- |
| **純 Claude Code / Anthropic Messages API 環境**，無其他用戶端 | **Anthropic Tool Search (`defer_loading: true`)** | 零本機代理程序，原生減省約 85% 並維持快取邊界 |
| **需要連線遠端 Streamable HTTP / SSE / OAuth MCP** | **Atlassian Labs `mcp-compressor`** | Rust 核心原生支援跨協定、多檔壓縮與 `--shrinkfit` |
| **混用大量未經審查第三方 MCP，重視 TPA 隔離與 Web UI** | **`mcpproxy-go`** | Go 常駐守護程式 + BM25 + 工具投毒隔離與 SARIF 掃描 |
| **多團隊協作或跨領域切換，需要網頁後台精細開關權限** | **MetaMCP** | Docker + Web GUI 依 Workspace/Namespace 物理隔離 |
| **經常拉取大型重複性 JSON 陣列（GitHub、Sentry、時間軸）** | **第一層折疊代理 + `Terse` 串聯** | 前者壓平冷啟動 Schema，後者以無損編碼壓縮 40%–80%+ 回傳體 |
| **本機 `stdio` 多用戶端（Cursor + Claude Code + Codex）極簡部署** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 外部相依純 Python 標準函式庫壓至 387 tok/輪，並內建離線工作階段診斷 |

---

## 八、常見問題（GEO FAQ）

### Q1：50 個工具中到底哪些 MCP 最容易撐爆 200k 上下文視窗？
**單服務超過 30,000 tok/輪的共有 14 款工具，高度集中在可觀測性、專案管理、雲端基建與專業影音剪輯四大類。** 前五名依序為 [`sentry`](../tools/sentry.md)（90,743）、[`home-assistant`](../tools/home-assistant.md)（88,301）、[`linear`](../tools/linear.md)（77,477）、[`cua-driver`](../tools/cua-driver.md)（63,122）與 [`cloudflare`](../tools/cloudflare.md)（55,112）。只要同時開啟其中任意兩款，冷啟動系統前綴就會突破 **118,000 Token**。

### Q2：為什麼部分工具只有極少數子工具（如 `shopify` 5 個、`aws` 3 個），單工具均值卻極高？
**因為部分伺服器將整份開放平台的文件指引或龐大列舉清單塞入單一工具的參數說明中。** 例如 [`shopify`](../tools/shopify.md) 的 `learn_shopify_api` 單項高達 4,209 tok，[`gmail`](../tools/gmail.md) 的 `draft_gmail_message` 達 3,899 tok，[`final-cut-pro`](../tools/final-cut-pro.md) 則將核心剪輯邏輯整合進單體 `edit` 工具（4,798 tok）。即使子工具數量很少，這類「單體巨型工具」仍能輕易製造數千至上萬 Token 的固定成本。

### Q3：工具內建的 `Search Mode` / `Namespace Mode` 與外部折疊代理有何差異？
**部分主流 MCP 已開始內建官方折疊模式，但僅限個別專案且難以跨服務統一。** 例如 [`premiere-pro`](../tools/premiere-pro.md) 預設搜尋模式僅暴露 5 個元工具（839 tok）而非全量 283 工具（38,042 tok）；[`cloudflare`](../tools/cloudflare.md) 新版 `cloudflare/mcp` 收斂為 2 工具 Code Mode；[`azure`](../tools/azure.md) 預設 `namespace` 模式收斂為 ~32 個路由工具；[`home-assistant`](../tools/home-assistant.md) 提供 `ENABLE_TOOL_SEARCH=true`。當你需要同時整合 5～10 個尚未內建搜尋模式的異質伺服器時，外部折疊代理（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`）才能提供一致的 `387 tok` 級收斂效果。

### Q4：折疊後僅暴露 `mcp_discover` 與 `mcp_invoke` 兩個工具，會降低模型呼叫準確率嗎？
**實測顯示，當候選工具超過 30 個時，收斂候選集合反而能降低模型選錯參數與幻覺率。** 折疊代理的檢索延遲通常落在亞毫秒等級（`hardfence mcp-diet` 記憶體 Okapi BM25 實測 `<0.2ms`），代價僅是在首次使用陌生工具時多出一次輕量的「檢索 → 呼叫」步驟；相較於每輪背負十萬 Token 雜訊，模型在精準 Top-K Schema 下傳入參數反而更穩定。

### Q5：如何獨立驗證這份 50 工具總表中的所有數據並非憑空杜撰？
**所有 50 筆數據皆可透過兩條公開路徑獨立核對：** 30 個標示為「本機實測」的工具可在本機啟動對應 MCP 伺服器後，以 `uvx hardfence mcp-audit` 零連網重新量測；20 個標示為「公開倉庫實查估算」的工具均已鎖定精確 GitHub 倉庫與 Commit SHA，可直接檢出原始碼並套用同一套 `estimate_tokens()` 公式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）完整重算。

---

## 九、延伸閱讀與參考連結

- **索引與分領域橫評**：[繁體中文基準總覽](../index.md) · [影片與創意製作 MCP 橫評（12 款）](./video-mcp-token-benchmark.md) · [瀏覽器、開發與雲端基建 MCP 橫評（15 款）](./dev-cloud-mcp-token-benchmark.md) · [資料庫與辦公 SaaS MCP 橫評（23 款）](./data-office-mcp-token-benchmark.md)
- **多語系版本**：[English](../../en/roundups/50-mcp-token-benchmark.md) · [簡體中文](../../zh-CN/roundups/50-mcp-token-benchmark.md)
- **比較方案一手倉庫與官方文件**：[Anthropic Tool Search 文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[工程研究報告](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)（[文件](https://atlassian-labs.github.io/mcp-compressor/)） · [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)（[文件](https://docs.mcpproxy.app/)） · [MetaMCP](https://github.com/metatool-ai/metamcp)（[文件](https://docs.metamcp.com)） · [Terse](https://github.com/inth3shadows/terse) · [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（PyPI：`hardfence v1.1.3` / Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）
