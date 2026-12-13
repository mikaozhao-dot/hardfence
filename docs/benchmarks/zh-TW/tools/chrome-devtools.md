[English](../../en/tools/chrome-devtools.md) | [簡體中文](../../zh-CN/tools/chrome-devtools.md) | [繁體中文基準總覽](../index.md) · **分類導覽：** [開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Chrome DevTools MCP Token 消耗實測：33 個工具每輪 9,165 Token 的結構拆解與多伺服器疊加帳本

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文對所有同類方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 與 Terse——均如實列出其架構原理、優勢與適用邊界，對 `hardfence` 自家短板（目前僅支援 `stdio`、無 Web UI 與遠端 HTTP/OAuth 代理、依賴 Python `>=3.11`、超長回應採用 `16KB` / `16,384` 位元組硬截斷而非無損 JSON 壓縮）也同樣如實揭露。文內所有本地實測數據皆可透過 `uvx hardfence mcp-audit` 離線重現。

> **數據來源邊界——本機實測（`local_measured`）**：本文全部指標來自**本機實測**（本地 Antigravity 工作站 MCP 快取快照，採集自常駐 Chrome DevTools MCP 伺服器的 33 個規範化工具 Schema），並統一使用 `hardfence` 確定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算。

---

## 核心結論與實測快照

單看數字，Chrome DevTools MCP 的冷啟動體積似乎不算極端：**33 個工具**每輪佔用 **`9,165` 個原始 Token**（單工具平均 **`278` Token**），遠低於 [CUA Driver MCP](../tools/cua-driver.md)（`63` 個工具 = `63,122` Token）或 [Sentry MCP](../tools/sentry.md)（`79` 個工具 = `90,743` Token），但也比主打輕量 E2E 控制的 [Playwright MCP](../tools/playwright.md)（`25` 個工具 = `6,049` Token）高出 **`51.5%`**。

真正讓 `chrome-devtools` 成為帳單隱形推手的原因，是它在工作站設定中**長期常駐**。在我們實測的 5 伺服器常駐工作站基準中，`chrome-devtools` 與另外 4 個影音及知識庫伺服器並存（`davinci-resolve` `37` 工具 / `39,780` Token；`libtv` `70` 工具 / `38,413` Token；`chrome-devtools` `33` 工具 / `9,165` Token；`editroom` `44` 工具 / `8,502` Token；`gbrain` `9` 工具 / `3,471` Token），合計 **`193` 個工具 = `99,331` tok/輪**。接入 `hardfence mcp-diet` 折疊後，無論是整套 5 伺服器工作站還是單獨的 `chrome-devtools`，每輪固定開銷都會統一收斂至 **`387` tok/輪**（5 伺服器整棧降幅 **`-99.6%`**，單工具降幅 **`-95.8%`**）。

| 指標項目 | 實測數值 | 工程說明 |
|---|---:|---|
| **數據來源** | `本機實測` | 本地 Antigravity 工作站 MCP 快取快照（`33` 個規範化工具 Schema） |
| **註冊工具數（`tools/list`）** | `33` | 涵蓋頁面互動、DOM/CSS、主控台、網路、Lighthouse、堆積快照與效能追蹤 |
| **原始每輪 Schema 開銷** | `9,165` tok/輪 | `parameters` 規範化為 `inputSchema`；每次冷啟動與快取失效全量注入 |
| **單工具平均體積** | `278` tok | 高於 `playwright`（`242` tok/工具），受 CSS / 環境模擬 / Logpoint 規則拖累 |
| **精簡後 Schema 體積** | `6,073` tok | **`-33.7%`**（`minify_tool_schema()` 剝離長說明與重複 `$schema`） |
| **折疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | **`-95.8%`**（固定 `mcp_discover` + `mcp_invoke` 微核心） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,555` Token 說明文案 + 重複 `$schema` 與 `pageId` 樣板 |

---

## Schema 解剖與 `top_heavy_tools` 明細

逐條核查 Chrome DevTools MCP 的 33 份工具定義，可以定位三個最核心的結構特徵：

1. **零 `outputSchema` 與 `annotations` 噪音，但參數樣板高頻重複**：與 `Firecrawl MCP`（`outputSchema` 獨佔 `22,865` Token）或 [Playwright MCP](../tools/playwright.md)（`annotations` 佔 `716` Token）不同，`chrome-devtools` 的 `outputSchema` 與 `annotations` 皆為 `0`。全部 `9,165` Token 都消耗在工具名稱、`1,555` Token 的 `description` 說明文案與輸入參數結構中；其中 `33/33` 個工具重複宣告 `"$schema": "https://json-schema.org/draft/2020-12/schema"` 與 `"additionalProperties": false`，且 **`31/33` 個工具重複貼上完全一致的 `pageId` 物件定義**（`"Targets a specific page by ID."`）。
2. **高密度除錯工具撐起三分之一開銷**：排名前五的重型工具合計佔用 **`2,905` 原始 Token（佔全伺服器 `31.7%`）**：

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 核心膨脹成因 |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39.0%` | 11 個輸入欄位（`viewport`、`geolocation`、`userAgent`、`cpuThrottlingRate`、`extraHttpHeaders` 等）+ 5 組列舉 |
| 2 | `get_css_styles` | `602` | `266` | `-55.8%` | 僅 `description` 就佔 **`307` Token**，詳述 CSS 層疊優先權、`[overloaded]`、`var()` 解析與分頁規範 |
| 3 | `set_logpoints` | `587` | `147` | `-75.0%` | 僅 2 個輸入參數（`logpoints`、`pageId`），卻附帶 **`248` Token** 的長說明與中斷點語法範例 |
| 4 | `evaluate_script` | `581` | `316` | `-45.6%` | 8 個輸入參數（`function`、`args`、`format` 列舉 `["function","script"]`、`filePath`、`sourcePath`、`dialogAction`、`waitForStableDom`、`pageId`） |
| 5 | `list_console_messages` | `423` | `355` | `-16.1%` | 6 個輸入參數，包含 20 項 `types` 列舉清單（`"log"`、`"debug"`、`"info"`……`"issue"`）、`includeStackTraces` 與分頁參數 |

在完整 33 個工具集合（`click`、`close_page`、`drag`、`emulate`、`evaluate_script`、`fill`、`fill_form`、`get_console_message`、`get_css_styles`、`get_network_request`、`handle_dialog`、`hover`、`lighthouse_audit`、`list_console_messages`、`list_network_requests`、`list_pages`、`navigate_page`、`new_page`、`performance_analyze_insight`、`performance_start_trace`、`performance_stop_trace`、`press_key`、`resize_page`、`screencast_start`、`screencast_stop`、`select_page`、`set_logpoints`、`take_heapsnapshot`、`take_screenshot`、`take_snapshot`、`type_text`、`upload_file`、`wait_for`）中，單靠靜態壓縮（`minify_tool_schema()`）只能把體積從 `9,165` 壓到 `6,073` Token（`-33.7%`），因為 `emulate` 與 `list_console_messages` 等必須保留的列舉與深層物件依然佔據逾六千 Token。

---

## 兩層成本機制：Schema 常駐稅與執行時期對話雪崩

### 第一層：常駐掛載導致的 TTL 快取失效與工具數上限
單獨掛載一個 `chrome-devtools`（`9,165` Token）看似尚可承受，但它最常見的使用形態是**作為全域常駐除錯器與其他大體積 MCP 並行開啟**。在我們的[影音與創作類 MCP 橫評](../roundups/video-mcp-token-benchmark.md)所測 5 伺服器工作站上，它與達芬奇、LibTV、EditRoom、GBrain 共同組成 **`193` 工具 = `99,331` tok/輪** 的龐大前綴（若再開啟 `comfy-mcp` 的 `39` 個工具 ≈ `19,341` tok/輪，總量更突破 `118,000` tok/輪）。

只要你在等待前端建置、Lighthouse 跑分或本地影片匯出時暫停超過 5 分鐘，大模型供應商的 Prompt Cache TTL 就會過期，下一次互動立刻重新為這 `9,165` Token（及同棧所有伺服器）按高價快取寫入重新計費。此外，在 Cursor 這類限制 40 個工具上限的用戶端中，單獨一個 `chrome-devtools` 就佔掉了 `33/40` 的配額。

### 第二層：`tools/call` 回傳值雪崩（無障礙樹、網路流與全量快照）
即便透過折疊代理把第一層壓到了 `387` Token，Chrome DevTools MCP 在對話中段依然可能因為 **Layer 2 回傳載荷過大**把上下文撐爆——所有回傳值都會留在歷史訊息裡，在後續每一輪追問中重複計費：

- **`includeSnapshot: true` 觸發的連續重播**：`take_snapshot`（尤其開啟 `verbose: true` 時）會吐出整棵頁面的 UID 無障礙樹；更危險的是 **`7` 個高頻互動工具**（`click`、`drag`、`fill`、`fill_form`、`hover`、`press_key`、`upload_file`）都帶有 `includeSnapshot` 開關，一旦設為 `true`，每次點擊或輸入都會把整頁 DOM 快照再次塞回對話流。
- **未分頁的主控台與網路請求風暴**：呼叫 `list_console_messages`（開啟 `includeStackTraces: true`）或 `list_network_requests` 時，若省略 `pageIdx` 與 `pageSize` 分頁參數，單次就能把幾十條第三方追蹤請求與壓縮後的 JS 呼叫堆疊全量灌入上下文。
- **效能追蹤與診斷大檔案**：`take_screenshot`、`lighthouse_audit`、`performance_start_trace` / `performance_stop_trace`、`screencast_start` 與 `take_heapsnapshot` 若直接內聯回傳，單次即可製造數十 KB 至上 MB 的載荷衝擊。

**Schema 內建防爆參數（實戰必用）**：`chrome-devtools` 本身已經設計了完善的 Layer 2 節流閥——互動操作預設保持 `includeSnapshot: false`；清單查詢（`get_css_styles`、`list_console_messages`、`list_network_requests`）務必傳入 `pageIdx` 與 `pageSize`；在支援磁碟寫入的 **`9` 個工具**（`evaluate_script`、`get_network_request`、`lighthouse_audit`、`performance_start_trace`、`performance_stop_trace`、`screencast_start`、`take_heapsnapshot`、`take_screenshot`、`take_snapshot`）上優先指定 `filePath` 或 `outputDirPath`，讓大產物留在本地磁碟而非聊天視窗。

---

## 6 套 MCP 省 Token 方案公平對比

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 `chrome-devtools` 的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有授權；Anthropic API / Claude Code（`0` 本地處理程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 伺服器端正則 / BM25（`tool_search_tool_bm25_20251119`） | 初始約省 **~85%** | 綁定 Claude 生態，無法複用到 Cursor / Codex CLI / Antigravity；不壓縮 Layer 2 回傳值 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多檔壓縮 + 選用 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴本地編譯態擴充套件；缺少離線歷史會話帳單剖析與快取失效歸因 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單二進位守護程序 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | 守護程序 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削減（突破 40/128 工具上限） | 守護程序與審批機制對本地除錯偏重；無 Layer 2 無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離伺服器，支援單工具開關與描述覆寫 | 取決於人工工作區拆分粒度 | 需執行 Docker 與資料庫；同一工作區內部不做自動 BM25 折疊；上游提示維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：回傳值 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一層折疊（`9,165` tok/輪原樣存在）；有一次性引導開銷，須與第一層工具疊加 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截斷 + `token-autopsy` | 單伺服器降 **95.8%**（`9,165 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；強制要求 Python `>=3.11`；`16KB` 硬截斷會丟棄超長尾端 DOM/網路列 |

### 各方案在瀏覽器除錯情境的取捨
- **`hardfence` 的優勢區**：當 `chrome-devtools` 長期掛在多伺服器本地 `stdio` 棧裡時，`mcp-diet` 能零外部依賴地把整套 `193` 工具（`99,331` Token）或單伺服器 `9,165` Token 一律壓平到 `387` tok/輪，同時用 `16KB` 硬截斷兜底，防止一次忘加 `pageSize` 的 `list_network_requests` 瞬間寫爆上下文。
- **`Terse` 與原生 `filePath` 的優勢區**：如果你需要完整分析數百條網路請求 JSON 而不想觸發 `16KB` 截斷，`Terse` 能在無損保留全部欄位的前提下將 JSON 回傳壓小 `40%–80%+`；而對於效能 trace、堆積快照與螢幕截圖，直接使用 `chrome-devtools` 內建的 `filePath` / `outputDirPath` 落盤更徹底。
- **`mcp-compressor` / `mcpproxy-go` 的優勢區**：如果瀏覽器除錯執行在 CI 容器的遠端 Streamable HTTP 端點，或者同設定中混用了未稽核的第三方 MCP 需要 TPA 防投毒隔離，`mcp-compressor` 與 `mcpproxy-go` 支援的傳輸協定與安全策略是純 `stdio` 版的 `hardfence` 目前不具備的。

---

## 60 秒本地自測與情境選型建議

無須聯網或上傳設定，一分鐘內就能測出你本地瀏覽器 MCP 的真實帳單：

```bash
# 1. 掃描所有本地 stdio MCP 的冷啟動 Schema 體積
uvx hardfence mcp-audit

# 2. 排查過去 7 天帳單究竟燒在快取失效還是快照/網路回傳值膨脹
uvx hardfence autopsy --days 7

# 3. 將多伺服器 stdio 設定折疊為 387 tok/輪（隨時可無損還原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選型建議
1. **只使用 Claude Code**：開啟官方 **Anthropic Tool Search（`defer_loading: true`）**，零代理即可省約 `85%`，同時保持 `includeSnapshot: false`。
2. **多用戶端混用本地 `stdio` 棧（Claude Code / Cursor / Codex CLI / Antigravity）**：用 **`hardfence mcp-diet`**（5 伺服器基準 `99,331 → 387` tok/輪）或 **`mcp-compressor`**（`70%–97%`）折疊，一併解決 Cursor 的 40 工具限制。
3. **僅做一般無頭網頁點擊與表單回歸（不需要 CSS 層疊、Logpoint 或記憶體堆積快照）**：改用更輕的 [Playwright MCP](../tools/playwright.md)（`25` 工具 = `6,049` Token），或用 **MetaMCP** 把 `chrome-devtools`（33 工具 = 9,165 Token）隔離在獨立前端工作區中按需開啟。
4. **高頻排查大型 JSON 網路清單與介面日誌**：在折疊代理下層疊加 **Terse**，並強制配合 `pageIdx` / `pageSize` 分頁。

---

## 常見問題（FAQ）

### 1. 為何 Chrome DevTools MCP 只有 33 個工具卻要 9,165 Token，而且在 5 伺服器工作站裡特別顯眼？
雖然它沒有 `outputSchema` 與 `annotations`，但自帶 `1,555` Token 的長文案（如 `get_css_styles` 單條說明佔 `307` Token、`set_logpoints` 佔 `248` Token）、高密度的多列舉參數（`emulate` 佔 `712` Token、`list_console_messages` 含 20 項 `types` 列舉），以及 31–33 次重複的 `$schema` 與 `pageId` 定義。在 `193` 工具 / `99,331` tok/輪的 5 伺服器工作站中，只要它保持常駐，就會直接佔用 33/40 的 Cursor 工具配額並放大每次快取失效的重建帳單。

### 2. Chrome DevTools MCP（`9,165` Token）和 Playwright MCP（`6,049` Token）哪個更省 Token？
依第一層冷啟動 Schema 計算，[Playwright MCP](../tools/playwright.md) 比 `chrome-devtools` 輕 **34.0%**（`6,049` vs. `9,165` Token，`25` 工具 vs. `33` 工具）。但 Playwright 不提供 CDP 層的 `get_css_styles`、`set_logpoints`、`performance_start_trace`、`take_heapsnapshot` 與 `lighthouse_audit`。日常 E2E 選 Playwright，深度樣式／效能排障選 Chrome DevTools，多伺服器並存時用 `mcp-diet` 統一折到 `387` tok/輪即可。

### 3. `includeSnapshot: false`、`pageSize`/`pageIdx` 與 `filePath` 如何阻止 Layer 2 上下文雪崩？
保持 `includeSnapshot: false` 可以避免 `click`、`fill`、`drag`、`hover` 每次操作後重新把整棵無障礙樹塞回歷史紀錄；傳入 `pageIdx` 與 `pageSize` 能限制 `get_css_styles`、`list_console_messages`、`list_network_requests` 的單次回傳筆數；而在 `evaluate_script`、`take_screenshot`、`take_snapshot`、`lighthouse_audit` 等 9 個工具上啟用 `filePath` / `outputDirPath`，能把大體積追蹤檔案留在磁碟上，徹底阻斷每輪對話重播。

### 4. 用 `defer_loading`、`mcp-compressor` 或 `hardfence mcp-diet` 折疊後，會不會影響 `pageId` 和 `uid` 的連續操作？
不會。Schema 折疊代理只負責在工具探索階段按需回傳精簡或按需檢索的 Schema（如 `mcp_discover` / `get_tool_schema`）；一旦模型透過 `mcp_invoke` 呼叫 `select_page`、`take_snapshot` 或 `click`，所有參數（`pageId`、`uid`）與底層有狀態的 Chromium 瀏覽器會話都會原封不動地透傳給 `chrome-devtools` 處理程序。

---

## 相關實測與延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [影音與創作類 MCP Token 消耗橫評](../roundups/video-mcp-token-benchmark.md)
- [Playwright MCP Token 消耗實測](../tools/playwright.md)（`25` 工具 = `6,049` tok/輪）
- [CUA Driver MCP Token 消耗實測](../tools/cua-driver.md)（`63` 工具 = `63,122` tok/輪）
- [Sentry MCP Token 消耗實測](../tools/sentry.md)（`79` 工具 = `90,743` tok/輪）
