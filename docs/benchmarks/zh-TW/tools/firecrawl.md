[English](../../en/tools/firecrawl.md) | [簡體中文](../../zh-CN/tools/firecrawl.md) | [繁體中文基準總覽](../index.md) · **分類導覽：** [開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Firecrawl MCP（`firecrawl-mcp`）Token 消耗實測：39 個工具 52,954 Token，以及 `outputSchema` 如何吞掉 43.2% 的冷啟動預算

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文對所有同類方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 與 Terse——均如實列出其架構原理、優勢與適用邊界，對 `hardfence` 自家短板（目前僅支援 `stdio`、無 Web UI 與遠端 HTTP/OAuth 代理、依賴 Python `>=3.11`、超長回應採用 `16KB` / `16,384` 位元組硬截斷而非無損 JSON 壓縮）也同樣如實揭露。文內所有本地實測數據皆可透過 `uvx hardfence mcp-audit` 離線重現。

> **數據來源邊界——本機實測（`local_measured`）**：本文全部指標來自**本機實測**（本地 stdio 實測 `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`，採集鑑權狀態下完整的 `39` 個工具；註：無 API Key 的匿名模式僅暴露較小的純網頁子集），並統一使用 `hardfence` 確定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算。

---

## 核心結論與實測快照

許多團隊接入 `firecrawl-mcp` 時，本以為只是掛載了幾個輕量網頁抓包工具，結果第一輪帳單直接暴漲。實測顯示，Firecrawl 鑑權後的 **39 個工具**在 `stdio` `tools/list` 下固定吞掉 **`52,954` 個原始 Token/輪**——單工具平均體積高達 **`1,358` Token**，成為 2A 瀏覽器與網頁擷取組中**單工具密度最高**的伺服器，不僅高於 `CUA Driver MCP`（`1,002` tok/工具）、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`278` tok/工具）與 [Playwright MCP](../tools/playwright.md)（`242` tok/工具），總體積甚至反超了多達 `158` 個工具的 [GitHub MCP](../tools/github.md)（`48,589` Token，平均 `308` tok/工具）。

造成這種反常高密度膨脹的頭號元兇不是輸入參數，而是 **`outputSchema`**。Firecrawl 的 **`39/39` 個工具全部附帶龐大輸出結構定義，獨佔 `22,865` Token（佔全伺服器原始體積的 `43.2%`）**，再加上 `8,569` Token 的長文案描述與 `1,300` Token 的 `annotations`。儘管 Firecrawl 在 4 個核心工具上標註了 `_meta: {"anthropic/alwaysLoad": true}` 試圖配合延遲載入，但非 Anthropic 原生的 `stdio` 用戶端（Cursor、Codex CLI、Antigravity）會直接忽略該標記，在 Turn 1 照單全收全部 `52,954` Token。接入 `hardfence mcp-diet` 折疊後，全套 39 個工具直接壓縮至 **`387` tok/輪（`-99.3%`）**。

| 指標項目 | 實測數值 | 工程說明 |
|---|---:|---|
| **數據來源** | `本機實測` | 本地 stdio 實測 `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`（`39` 個工具） |
| **註冊工具數（`tools/list`）** | `39` | 打包 5 大產品線：擷取爬蟲、Alexandria、監控任務、生物醫學研究、垂直搜尋 |
| **原始每輪 Schema 開銷** | `52,954` tok/輪 | `22,865` tok `outputSchema`（`43.2%`）+ `8,569` tok 說明 + `1,300` tok `annotations` |
| **單工具平均體積** | `1,358` tok | 2A 瀏覽器與網頁擷取組單工具平均 Token 最高 |
| **精簡後 Schema 體積** | `16,174` tok | **`-69.5%`**（`minify_tool_schema()` 剔除 `outputSchema`、`annotations`、`_meta` 與冗餘文案） |
| **折疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | **`-99.3%`**（固定 `mcp_discover` + `mcp_invoke` 微核心） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `39/39` 全量 `outputSchema` + 5 套業務線單包耦合 |

---

## Schema 解剖、5 大工具叢集與 `top_heavy_tools` 明細

核查帶鑑權的 `firecrawl-mcp` `tools/list` 快照，可以清楚看到這 `52,954` Token 源於它將 **5 套獨立業務能力** 塞進了同一個 MCP 伺服器裡：

1. **核心擷取、爬取與互動（`11` 個工具）**：`firecrawl_scrape`、`firecrawl_map`、`firecrawl_search`、`firecrawl_crawl`、`firecrawl_check_crawl_status`、`firecrawl_agent`、`firecrawl_agent_status`、`firecrawl_interact`、`firecrawl_interact_stop`、`firecrawl_parse`、`firecrawl_credit_usage`。
2. **Alexandria 語意工具庫與回饋（`5` 個工具）**：`alexandria_library_search`、`alexandria_library_read`、`firecrawl_save_skill`、`firecrawl_search_feedback`、`firecrawl_feedback`。
3. **監控與排程任務（`12` 個工具）**：`firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`、`firecrawl_job_{create,run,status,export}`。
4. **生物醫學與學術檢索（`5` 個工具）**：`firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`。
5. **垂直產業搜尋與富化（`6` 個工具）**：`firecrawl_developer_search`、`firecrawl_gov_search`、`people_company_search`、`people_company_enrich`、`jobs_search`、`shopping_search`。

因為 `39/39` 個工具全部繫結了 `annotations`（`1,300` tok）與巨型 `outputSchema`（`22,865` tok），排名前五的重型工具大多是被「輸出契約」拖垮的：

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 核心膨脹成因 |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3,562` | `535` | `-85.0%` | `14` 個輸入參數；僅 **`outputSchema` 就佔 `2,525` Token（佔該工具 `70.9%`！）** |
| 2 | `firecrawl_search` | `3,114` | `1,367` | `-56.1%` | `15` 個輸入參數含深層巢狀 `scrapeOptions`、`jsonOptions`、`screenshotOptions`、`sources` 聯合陣列、`categories` 列舉；`description` = `545` tok；`outputSchema` = `420` tok |
| 3 | `firecrawl_research_lookup_protein` | `2,987` | `164` | **`-94.5%`** | 輸入參數明明只有 **`2` 個**（`protein`、`organism`），但 **`outputSchema` 高達 `2,246` Token** + `description` `450` Token |
| 4 | `shopping_search` | `2,918` | `513` | `-82.4%` | `13` 個輸入參數；**`outputSchema` 獨佔 `1,980` Token（`67.9%`）** |
| 5 | `firecrawl_scrape` | `2,701` | `843` | `-68.8%` | `23` 個輸入參數（`formats` 11 項列舉、`actions[]` 9 項動作列舉、`screenshotOptions`、`pdfOptions`、`location`、`profile`、`proxy`）；`outputSchema` = `1,350` tok |

看看第 3 名的 `firecrawl_research_lookup_protein`：哪怕你只是想讓 AI 抓一篇普通技術文件，每輪也得硬背 `2,987` Token 的蛋白質查詢工具定義（其中 `2,246` Token 是 `outputSchema`）；一旦 `minify_tool_schema()` 剝掉輸出結構與長說明，它立刻從 `2,987` 暴跌 `94.5%` 到 `164` Token。

---

## 兩層成本機制：為何 `anthropic/alwaysLoad` 救不了標準 `stdio` 用戶端？

### 第一層：`_meta["anthropic/alwaysLoad"]` 失效與多伺服器疊加雪崩
`firecrawl-mcp` 在 4 個主力工具（`firecrawl_scrape`、`firecrawl_search`、`alexandria_library_search`、`alexandria_library_read`）上寫入了 `_meta: {"anthropic/alwaysLoad": true}`，意圖配合 Anthropic 的延遲載入機制隱藏其餘 35 個垂直／監控／學術工具。

但現實是：**標準 `stdio` MCP 用戶端不辨識 `_meta["anthropic/alwaysLoad"]`。** 在 Cursor、Codex CLI、Antigravity 或通用 SDK 宿主中，全部 `39` 個工具（`52,954` Token）會在 Turn 1 全部注入，幾乎直接佔滿 Cursor 的 40 工具限額；一旦再與 [GitHub MCP](../tools/github.md)（`158` 工具 / `48,589` Token）或類似我們 5 伺服器常駐工作站基準（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合計 **`193` 工具 = `99,331` tok/輪 → 折疊後 `387` tok/輪，`-99.6%`**）並排掛載，冷啟動開銷立刻突破 10 萬～15 萬 Token。

### 第二層：`tools/call` 網頁抓包膨脹與 `scrapeOptions` 放大效應
在執行時期，Firecrawl 的 **Layer 2（`tools/call`）** 同樣容易失控：
- **`firecrawl_scrape` 的多格式並選**：若同時要求回傳 `rawHtml`、`html`、`markdown` 與 `links`，HTML 導覽列、內聯 SVG 與指令碼標籤會讓輸出暴漲 `3–10 倍`，並在後續每一輪對話中重複重播。
- **`firecrawl_search` 誤開 `scrapeOptions`**：Firecrawl 在 Schema 說明裡明確提醒，一旦在搜尋時打開 `scrapeOptions`，系統會擷取並計費**每一條搜尋結果的完整內文**，一次搜尋瞬間把 5–10 篇整頁文章灌入上下文。
- **無上限 `firecrawl_crawl`**：不設 `limit` 與 `maxDiscoveryDepth` 時，整站爬取會把幾十個文件頁面同時塞進會話歷史。

**伺服器端預算機制 vs. 用戶端兜底護欄**：`firecrawl_scrape` 的 `outputSchema` 顯示其伺服器端內建了 `inlineTokenBudget` 保留機制（超限後切換為 `delivery: "retained"` + `workspaceId`）。但在實際呼叫中，10KB–50KB 的一般網頁 Markdown 依然會直接回傳上下文。實戰務必堅持 `onlyMainContent: true`、`formats: ["markdown"]`、搜尋初篩停用 `scrapeOptions`，並由折疊代理的 `16KB` 截斷護欄（或疊加 `Terse`）防止異常網頁撐爆會話。

---

## 6 套 MCP 省 Token 方案公平對比

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 `firecrawl-mcp` 的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有授權；Anthropic API / Claude Code（`0` 本地處理程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 伺服器端正則 / BM25（`tool_search_tool_bm25_20251119`） | 初始約省 **~85%** | 在 Claude 體系內可呼應 `anthropic/alwaysLoad`，但跨不出 Cursor / Codex CLI / Antigravity；不壓縮 Layer 2 網頁抓包 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多檔壓縮 + 選用 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴編譯態原生擴充；`--shrinkfit` 可兜底超長抓包，但缺少離線 `token-autopsy` 歷史帳單剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單二進位守護程序 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | 守護程序 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削減（突破 40/128 工具上限） | 混用第三方網頁擷取外掛時 TPA 隔離很穩，但守護程序對輕量腳本偏重；無 Layer 2 無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離，支援單工具開關與描述覆寫 | 取決於人工工作區拆分粒度 | 可用後台開關手動關掉科研／徵才／監控等非必要工具，但需 Docker/DB 且工作區內不做按輪折疊；上游維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：回傳值 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一層折疊（`52,954` tok 冷啟動原封不動）；對 `jobs_search` 等 JSON 清單很強，對純散文 Markdown 壓縮有限 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截斷 + `token-autopsy` | Firecrawl 降 **99.3%**（`52,954 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截斷會裁掉超長網頁內文尾部，須配合分頁或精確擷取 |

---

## 60 秒本地自測與情境選型建議

用一分鐘確認你的帳單究竟是被 `52,954` Token 的 Schema 拖垮，還是被全頁爬取後的對話重播燒穿：

```bash
# 1. 離線核算本地 stdio 設定的 Turn-1 Schema 體積（hardfence 全程 0 聯網）
uvx hardfence mcp-audit

# 2. 拆解過去 7 天的會話帳單（區分 Schema 稅 vs. 網頁內文重播）
uvx hardfence autopsy --days 7

# 3. 把 Firecrawl 39 個工具折疊至 387 tok/輪（隨時可還原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選型建議
1. **在 Cursor、Codex CLI、Antigravity 或多伺服器棧中使用 Firecrawl**：立即用 **`hardfence mcp-diet`**（`52,954 → 387` tok/輪，**`-99.3%`**）或 **`mcp-compressor`** 折疊，先將 `22,865` Token 的 `outputSchema` 從首輪上下文移出，同時為 `playwright`（25 工具 = 6,049 Token）、`chrome-devtools`（33 工具 = 9,165 Token）或 `github`（158 工具 = 48,589 Token）騰出工具配額。
2. **高頻呼叫結構化垂直搜尋（`jobs_search`、`shopping_search`、`people_company_search`）**：在第一層折疊代理下層疊加 **Terse**，把重複 JSON 欄位無損壓縮 `40%–80%+`，避免被 `16KB` 硬截斷丟棄尾部紀錄。
3. **需要登入態、互動點擊或即時 DOM 除錯的動態 SPA**：改用 [Playwright MCP](../tools/playwright.md)（`25` 工具 / `6,049` Token）或 [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` 工具 / `9,165` Token），比雲端爬蟲更省且可控。
4. **純 Claude Code 團隊**：開啟原生 **Anthropic Tool Search（`defer_loading: true`）**，可直接連動 Firecrawl 的 `anthropic/alwaysLoad` 中繼資料。

---

## 常見問題（FAQ）

### 1. 為何 `firecrawl-mcp` 只有 39 個工具，單工具平均卻高達 1,358 Token（總計 52,954 Token），甚至比 `cua-driver` 更密？
因為 Firecrawl 把擷取、Alexandria 工具庫、監控任務、生物醫學研究與產業垂直搜尋 5 條業務線全塞進同一個伺服器，而且為 **`39/39` 個工具全部產生了詳盡的 `outputSchema`（`22,865` Token，佔比 `43.2%`）**，外加 `8,569` Token 的長文案。相比之下，`CUA Driver MCP` 只在 `34/63` 個工具上帶了 `outputSchema`（平均 `1,002` tok），[GitHub MCP](../tools/github.md) 雖然有 `158` 個工具但平均僅 `308` tok。

### 2. 為何 `firecrawl_research_lookup_protein` 明明只有 2 個輸入參數（`protein` 和 `organism`），卻佔用 2,987 Token？
它的輸入結構非常短，但 **`outputSchema` 單項就佔了 `2,246` Token**，`description` 佔了 `450` Token。用 `minify_tool_schema()` 剝離輸出定義與冗長說明後，它立刻暴跌 **`94.5%`** 至 `164` Token；接入 `mcp-diet` 則能徹底從 Turn 1 移除（全伺服器合計僅 `387` tok/輪）。

### 3. Firecrawl 自帶的 `anthropic/alwaysLoad` 中繼資料能不能幫 Cursor、Codex CLI 或 Antigravity 使用者省掉這 52,954 Token？
不能。`_meta: {"anthropic/alwaysLoad": true}`（掛在 `firecrawl_scrape`、`firecrawl_search`、`alexandria_library_search`、`alexandria_library_read` 4 個工具上）只對 Anthropic 原生延遲載入體系生效。其他標準 `stdio` 用戶端會直接忽略 `_meta`，在 Turn 1 把全部 `39` 個工具（`52,954` Token）全量灌入上下文。

### 4. 如何透過 `onlyMainContent`、停用 `scrapeOptions` 與 `hardfence mcp-diet` 的 16KB 護欄管住 Layer 2 網頁擷取膨脹？
呼叫 `firecrawl_scrape` 時開啟 `onlyMainContent: true` 並鎖定 `formats: ["markdown"]`，可以把冗餘 HTML 導覽與指令碼過濾在上下文之外；執行 `firecrawl_search` 初篩時關閉 `scrapeOptions`，防止每條搜尋結果都順帶擷取整頁內文；同時利用 `hardfence mcp-diet` 的 `16KB` 硬截斷護欄，在 `firecrawl_crawl` 失控時及時煞車並提示分頁。

---

## 相關實測與延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token 消耗實測](../tools/playwright.md)（`25` 工具 = `6,049` tok/輪）
- [Chrome DevTools MCP Token 消耗實測](../tools/chrome-devtools.md)（`33` 工具 = `9,165` tok/輪）
- [GitHub MCP Token 消耗實測](../tools/github.md)（`158` 工具 = `48,589` tok/輪）
