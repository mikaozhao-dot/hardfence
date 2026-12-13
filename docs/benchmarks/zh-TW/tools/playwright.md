[English](../../en/tools/playwright.md) | [簡體中文](../../zh-CN/tools/playwright.md) | [繁體中文基準總覽](../index.md) · **分類導覽：** [開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Playwright MCP（`@playwright/mcp`）Token 消耗實測：極簡文案、抗壓縮 `anyOf` 與無障礙樹膨脹

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文對所有同類方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 與 Terse——均如實列出其架構原理、優勢與適用邊界，對 `hardfence` 自家短板（目前僅支援 `stdio`、無 Web UI 與遠端 HTTP/OAuth 代理、依賴 Python `>=3.11`、超長回應採用 `16KB` / `16,384` 位元組硬截斷而非無損 JSON 壓縮）也同樣如實揭露。文內所有本地實測數據皆可透過 `uvx hardfence mcp-audit` 離線重現。

> **數據來源邊界——本機實測（`local_measured`）**：本文全部指標來自**本機實測**（本地 stdio 實測 `npx -y @playwright/mcp --headless --isolated`，現場採集 `25` 個工具的 `tools/list` 回傳），並統一使用 `hardfence` 確定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算。

---

## 核心結論與實測快照

微軟官方維護的 `@playwright/mcp` 是瀏覽器自動化領域 Schema 最精幹的實作之一。全部 **25 個工具**的原始 `tools/list` 開銷僅為 **`6,049` tok/輪**（單工具平均 **`242` Token**），比 [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` 工具 = `9,165` Token）輕 **`34.0%`**，比原生桌面 GUI 自動化工具 [CUA Driver MCP](../tools/cua-driver.md)（`63` 工具 = `63,122` Token）輕 **`90.4%`**，也遠低於 [Firecrawl MCP](../tools/firecrawl.md)（`39` 工具 = `52,954` Token）。

然而實測卻揭示了一個反直覺現象：**單純對 Playwright 做 Schema 靜態精簡幾乎壓不下去。** 執行確定性 `minify_tool_schema()` 只能把 `6,049` 壓到 `3,782` Token，降幅僅 **`37.5%`**（而 `cua-driver` 與 `firecrawl` 單靠精簡就能降 `69.6%` 與 `69.5%`）。原因在於 Playwright 本身的 `description` 已經極度克制（25 個工具合計僅 `499` Token），真正佔位的是必須保留的結構化契約（`anyOf` 可空列舉、`element` + `target` 互動定義）與 `annotations` 中繼資料（`716` Token）。唯有透過 `hardfence mcp-diet` 執行按需折疊，才能把這 25 個工具統一壓至 **`387` tok/輪（`-93.6%`）**。

| 指標項目 | 實測數值 | 工程說明 |
|---|---:|---|
| **數據來源** | `本機實測` | 本地 stdio 實測（`npx -y @playwright/mcp --headless --isolated`，`25` 個工具） |
| **註冊工具數（`tools/list`）** | `25` | 涵蓋導覽、ARIA 無障礙快照、互動、媒體模擬、網路 / 主控台與分頁 |
| **原始每輪 Schema 開銷** | `6,049` tok/輪 | `499` Token 極簡文案 + `716` Token `annotations` + `anyOf` 聯合型別 |
| **單工具平均體積** | `242` tok | 2A 瀏覽器與網頁擷取組中單輪原始起步體積最小 |
| **精簡後 Schema 體積** | `3,782` tok | 僅降 **`-37.5%`**，因淺層 `anyOf` 結構無法被安全剔除 |
| **折疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | **`-93.6%`**（`mcp_discover` + `mcp_invoke` 微核心） |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations` 噪音、重複 `$schema` 與 `element`/`target` |

---

## Schema 解剖與 `top_heavy_tools` 明細

拆解 `@playwright/mcp` 現場抓回的 25 個工具 Schema，能看出它與「長文案型」MCP 截然不同的構成：

1. **短文案與全覆蓋 `annotations` 形成倒掛**：全部 25 個工具的 `description` 總計只有 **`499` Token**（平均每個工具不到 20 Token）；但 MCP `annotations`（`title`、`readOnlyHint`、`destructiveHint`、`openWorldHint`）覆蓋了 **`25/25` 個工具**，獨佔 **`716` Token（佔原始 Schema 總量的 `11.8%`）**，中繼資料開銷反超功能描述本身。
2. **重複的 Draft 2020-12 宣告與互動參數樣板**：全部 `25` 個工具皆附帶 `"$schema": "https://json-schema.org/draft/2020-12/schema"` 與 `"additionalProperties": false`；其中 `7` 個互動工具重複宣告相同的 `"element"`（權限提示文字）與 `"target"`（快照參照或選取器）欄位。
3. **`anyOf` 聯合型別抵抗靜態精簡**：排名前五的重型工具如下：

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 核心膨脹成因 |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47.5%` | 6 個輸入參數（`element`、`target`、`type` 列舉 `["png","jpeg","webp"]`、`filename`、`fullPage`、`scale` 列舉 `["css","device"]`） |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18.7%`** | 5 個參數全部採用巢狀 `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` 聯合型別，精簡幾乎無效 |
| 3 | `browser_fill_form` | `350` | `171` | `-51.1%` | 巢狀 `fields` 物件陣列（含 `element`、`target`、`name`、5 項 `type` 列舉與 `value`） |
| 4 | `browser_find` | `349` | `154` | `-55.9%` | `text`、`regex`、`filename`；說明中明確標註「比擷取完整快照更省開銷」 |
| 5 | `browser_drop` | `325` | `223` | `-31.4%` | `element`、`target`、`paths` 陣列，以及帶 `propertyNames` + `additionalProperties` 的 `data` 映射 |

完整 25 工具清單包含：`browser_close`、`browser_resize`、`browser_console_messages`、`browser_handle_dialog`、`browser_emulate_media`、`browser_evaluate`、`browser_file_upload`、`browser_drop`、`browser_find`、`browser_fill_form`、`browser_press_key`、`browser_type`、`browser_navigate`、`browser_navigate_back`、`browser_network_requests`、`browser_network_request`、`browser_run_code_unsafe`、`browser_take_screenshot`、`browser_snapshot`、`browser_click`、`browser_drag`、`browser_hover`、`browser_select_option`、`browser_tabs`、`browser_wait_for`。值得安全團隊額外留意的是，`browser_run_code_unsafe` 在其 Schema 描述中明確標註了 `"RCE-equivalent"`（等效遠端程式碼執行）風險，多租戶或共享工作站應評估是否放行。

---

## 兩層成本機制：6,049 Token 的輕量伺服器為何仍會撐爆會話？

### 第一層：單掛載尚可承受，多伺服器並存立觸紅線
若只為專項 E2E 測試單獨掛載 `@playwright/mcp`，`6,049` tok/輪（精簡後 `3,782`）尚在可控區間；當然用 `hardfence mcp-diet` 折到 `387` tok/輪仍能每輪淨省 `5,662` Token（`-93.6%`）。

但在真實全端開發環境中，`25` 個工具疊加其他伺服器會迅速撞上兩堵牆：
- **Cursor 40 工具上限**：把 Playwright（`25` 工具）與 `GitHub MCP`（`158` 工具）甚至 `filesystem`（`16` 工具）並排掛載時，立刻超出 Cursor 的 40 工具限制。
- **工作站前綴膨脹連動**：參考我們 5 個常駐伺服器的真實工作站基準（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合計 **`193` 工具 = `99,331` tok/輪**），未折疊時再疊加 Playwright 會把冷啟動推高到 `105,000+` Token；而納入 `mcp-diet` 後，整套多伺服器棧依然鎖定在 `387` tok/輪（5 伺服器基準降幅 `-99.6%`）。

### 第二層：`tools/call` 無障礙快照與截圖雪崩
Playwright 真正吞噬額度的是 **Layer 2（`tools/call`）** 的頁面狀態回傳：

- **全量 `browser_snapshot` 膨脹**：Playwright 依賴結構化 ARIA 無障礙快照定位元素。在複雜後台管理系統或資訊流頁面上，一次不加限制的 `browser_snapshot`（尤其當傳入 `boxes: true` 附帶座標框時）單次就會向對話歷史灌入 **10,000–35,000+ Token** 的結構文字，並在後續每一輪繼續重播。
- **內聯截圖與靜態資源網路噪音**：呼叫 `browser_take_screenshot` 時若不傳 `filename`，影像資料會直接塞進訊息體；呼叫 `browser_network_requests`（帶 `static: true`）或 `browser_console_messages`（帶 `all: true`）則會將大量靜態資源與冗餘日誌寫入上下文。

**Playwright 自帶的 3 個 Layer 2 止血開關：**
1. **用 `browser_find` 代替全量 `browser_snapshot`**：透過 `text` 或 `regex` 精準檢索無障礙樹局部節點（官方文件直言 `"cheaper than capturing the whole snapshot"`）。
2. **用 `depth` 與 `target` 收窄 `browser_snapshot`**：把快照範圍限制在目標容器節點與淺層深度，避免每次掃整棵 `document`。
3. **在 8 個工具上啟用 `filename` 落盤**：`browser_console_messages`、`browser_evaluate`、`browser_find`、`browser_network_requests`、`browser_network_request`、`browser_run_code_unsafe`、`browser_take_screenshot` 與 `browser_snapshot` 全部支援 `filename` 參數，把大體積輸出寫進本地檔案而非對話流。

---

## 6 套 MCP 省 Token 方案公平對比

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 `@playwright/mcp` 的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有授權；Anthropic API / Claude Code（`0` 本地處理程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 伺服器端正則 / BM25（`tool_search_tool_bm25_20251119`） | 初始約省 **~85%** | 僅限 Claude 生態，無法跨 Cursor / Codex CLI / Antigravity；不壓縮 Layer 2 快照回傳 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多檔壓縮 + 選用 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴編譯態擴充函式庫；缺少針對 Layer 2 快照重播的離線帳單剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單二進位守護程序 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | 守護程序 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削減（突破 40/128 工具上限） | 可借審批門控攔截 `browser_run_code_unsafe`，但個人跑 E2E 偏重；無 Layer 2 無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離，支援單工具開關與描述覆寫 | 取決於人工工作區拆分粒度 | 適合用開關單獨關掉 `browser_run_code_unsafe`，但需 Docker/DB 且工作區內不做按輪折疊；上游維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：回傳值 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一層折疊；擅長壓縮 `browser_network_requests` 類 JSON，但對純 YAML 文字型 ARIA 樹效益有限 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截斷 + `token-autopsy` | Playwright 降 **93.6%**（`6,049 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截斷會直接裁掉超長 `browser_snapshot` 尾部而非無損壓縮 |

---

## 60 秒本地自測與情境選型建議

用一分鐘確認你的 Playwright 會話究竟卡在多伺服器 Schema 稅還是 Layer 2 快照重播：

```bash
# 1. 掃描本地 stdio 設定的冷啟動 Schema 開銷（0 聯網）
uvx hardfence mcp-audit

# 2. 拆解過去 7 天會話帳單，辨識快照滾雪球與快取失效
uvx hardfence autopsy --days 7

# 3. 將 Playwright 與同棧伺服器折疊為 387 tok/輪（隨時可還原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選型建議
1. **單獨掛載 Playwright 跑短週期 E2E（總工具數 `<30`）**：可以保持直連減少探索輪次，但在提示詞中強制要求優先用 `browser_find`、`browser_snapshot` 傳 `depth`/`target`，並在截圖與網路抓包時指定 `filename`。
2. **Playwright 與 `chrome-devtools`、`cua-driver`、`github` 或 `firecrawl` 並存**：使用 **`hardfence mcp-diet`**（Playwright 單項 `-93.6%`，5 伺服器工作站基準 `99,331 → 387` tok/輪 `-99.6%`）或 **`mcp-compressor`** 折疊全棧。
3. **團隊需要硬性停用或審批 `browser_run_code_unsafe`**：利用 **MetaMCP** 單工具開關直接關閉高危工具，或透過 **`mcpproxy-go`** 設定高危呼叫審批。
4. **純 Claude Code 環境**：直接啟用原生 **Anthropic Tool Search（`defer_loading: true`）**。

---

## 常見問題（FAQ）

### 1. `@playwright/mcp` 只有 25 個工具、6,049 Token，算不算小到可以不做 Schema 折疊？
如果你的設定裡**只掛了** Playwright 且會話較短，`6,049` tok/輪的負擔尚可接受，直連還能省掉一次探索呼叫。但只要同時掛載了其他重型研發工具——例如 `GitHub MCP`（`158` 工具 / `48,589` Token）或 [Firecrawl MCP](../tools/firecrawl.md)（`39` 工具 / `52,954` Token）——或者受到 Cursor 40 工具數限制，`mcp-diet` 把全棧壓平到 `387` tok/輪（Playwright 單項 `-93.6%`）就能同時消除工具上限與冷啟動前綴成本。

### 2. 為何靜態精簡只能把 Playwright 壓縮 `37.5%`（`6,049 → 3,782`），而 `mcp-diet` 能壓掉 `93.6%`（`→ 387`）？
因為 Playwright 的 25 個工具 `description` 總計只有 `499` Token，刪文案幾乎榨不出水分；真正佔體積的是全覆蓋的 `annotations`（`716` Token）、`browser_fill_form` 的巢狀 `fields` 陣列，以及 `browser_emulate_media` 中 5 個淺層 `anyOf` 可空列舉（靜態精簡僅降 `18.7%`，`369 → 300`）。唯有按需探索折疊（`mcp_discover` + `mcp_invoke`）才能徹底把 Turn-1 上下文與這 25 個結構定義解耦，降至 `387` Token。

### 3. `browser_find`、`browser_snapshot` 和 `browser_take_screenshot`，哪個在 Layer 2 最省 Token？
`browser_find` 最省，它只依 `text` 或 `regex` 在無障礙樹裡做局部比對；其次是帶 `target` 與 `depth` 限制（且 `boxes: false`）的 `browser_snapshot`；如果不傳 `filename` 落盤，全量 `browser_snapshot` 或直接內聯回傳圖片的 `browser_take_screenshot` 會讓後續對話消耗高出 10–50 倍。

### 4. Playwright E2E 會話應該把 `hardfence mcp-diet` 和 `Terse` 或 `filename` 落盤搭配使用嗎？
優先開啟 `@playwright/mcp` 原生的 `filename` 落盤參數（涵蓋 `browser_snapshot`、`browser_take_screenshot`、`browser_network_requests`、`browser_console_messages` 等 8 個工具），因為寫入磁碟檔案的輸出不佔任何對話 Token。在此基礎上部署 `hardfence mcp-diet`（`387` tok/輪 + `16KB` 異常大回傳截斷護欄）即可涵蓋絕大部分開銷；只有當你必須讓模型直接內聯讀取大段 `browser_network_requests` JSON 清單時，才需要再疊加 `Terse`。

---

## 相關實測與延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Chrome DevTools MCP Token 消耗實測](../tools/chrome-devtools.md)（`33` 工具 = `9,165` tok/輪）
- [CUA Driver MCP Token 消耗實測](../tools/cua-driver.md)（`63` 工具 = `63,122` tok/輪）
- [Firecrawl MCP Token 消耗實測](../tools/firecrawl.md)（`39` 工具 = `52,954` tok/輪）
