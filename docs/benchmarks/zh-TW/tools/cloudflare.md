**語言：** [English](../../en/tools/cloudflare.md) | [簡體中文](../../zh-CN/tools/cloudflare.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗評測：172 個工具、結構化列舉膨脹與 Code Mode 演進

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 開源授權；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。下文對所有同類方案均如實列出優勢與適用邊界，也坦誠寫明 `hardfence` 的真實短板：目前僅支援本機 `stdio`（無 Web GUI、無遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `>=3.11`，且對超長回傳體執行 `16KB`（`16,384` 位元組）硬截斷而非無損 JSON 壓縮。所有指標皆可使用 `uvx hardfence mcp-audit` 在本機離線複核。

> **數據來源邊界——公開倉庫實查估算（`public_repo_extracted`）**：鑑於 Cloudflare 各域 MCP Worker 依賴帳號權杖與遠端 OAuth 驗證，本文全部數據均擷取自上游公開儲存庫 [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare)（commit `a21972e219289337731a066befb5c66886b9ce7b`，路徑 `apps/*/src/tools/*.tools.ts`、`apps/demo-day/src/demo-day.app.ts` 與 `packages/mcp-common/src/shared-tools/*.tools.ts`），並嚴格使用 `hardfence` 確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 測算，而非帶帳號憑證的即時探針輸出。

---

## 核心結論與評測快照

將 [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) 旗下各個業務域 Worker 彙整統計，全套服務共計註冊了 **`172` 個獨立工具**，涵蓋 Workers、KV、R2、D1、DNS/Zones、Hyperdrive、Containers、Browser Rendering、Radar、DEX、AI Gateway、AutoRAG、Audit Logs、Logpush、GraphQL 與 URL Scanner。

這 **`172` 個工具每輪冷啟動固定吞掉 `55,112` 個原始 Token**（單工具平均 `320` Token），不僅直接**突破 Cursor 的 40 工具上限（4.3 倍）與 OpenAI/VS Code 的 128 上限（1.34 倍）**，更揭示了一個反直覺的現象：Cloudflare 的膨脹**並不是靠長篇大論寫出來的**。例如 `get_http_data` 的描述欄位總共只有 **29 個字元**，卻因為深層巢狀陣列、全目錄 **`584` 個列舉值**（單個列舉最長 `47` 項）以及重複 Schema 中繼資料，單工具體積同樣高達 **`1,496` 原始 Token**。

| 指標項 | 實查數值 | 說明 |
|---|---:|---|
| **數據來源邊界** | `公開倉庫實查估算` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **註冊工具數（`tools/list`）** | `172` | 彙整全儲存庫域 Worker 與共享工具模組 |
| **原始每輪 Schema 開銷** | `55,112` tok/輪 | 遠超 Cursor 40 與 OpenAI / VS Code 128 工具上限 |
| **單工具平均體積** | `320` tok | 深層巢狀陣列、584 個列舉項與重複頂層描述推高體積 |
| **精簡後 Schema 體積** | `30,560` tok | 僅降 `-44.5%`，仍保留 172 個工具與超 3 萬 Token 開銷 |
| **摺疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | `mcp_discover` + `mcp_invoke` 固定微核心（**`-99.3%`**） |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 即便只有 29 字元描述同樣吃掉近 1,500 Token |

以工作站基準做橫向參照：我們參考工作站上 5 個常駐服務（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`）合計 **`193` 個工具 = `99,331` tok/輪**（經 `hardfence mcp-diet` 摺疊後降為 **`387` tok/輪，`-99.6%`**；另有 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪）。僅這一套完整 Cloudflare MCP 目錄就超過了整台 5 服務工作站的一半體量——也正因如此，Cloudflare 後來推出了全新的 [`cloudflare/mcp`](https://github.com/cloudflare/mcp) 儲存庫，主動把上百個端點收斂成 **2 工具的 Code Mode 門面**。

---

## 架構特徵、Code Mode 演進與 `top_heavy_tools` 明細

`cloudflare/mcp-server-cloudflare` 中開銷最大的前 5 個工具如下，精準呈現了「極短描述 + 重型參數樹」的典型特徵：

| 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 描述字元數 | 核心膨脹成因 |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1,997` | `745` | `-62.7%` | `1,597` 字元 | 內嵌 ClickHouse 風格 JSON 查詢範例 + 深層 `query` 物件 |
| `get_bots_data` | `1,506` | `694` | `-53.9%` | `148` 字元 | 13 個巢狀過濾陣列（`bot*`、`asn`、`dimension`）+ 長列舉 |
| `get_http_data` | `1,496` | `558` | `-62.7%` | **`29` 字元** | 9 組巢狀陣列與列舉屬性驅動的純結構化膨脹 |
| `get_netflows_data` | `1,477` | `503` | `-65.9%` | `151` 字元 | 11 個 Radar 巢狀參數（`product`、`normalization`、`dimension` 等） |
| `observability_keys` | `1,385` | `486` | `-64.9%` | `344` 字元 | 深層 `keysQuery` 參數樹 + 鍵值過濾列舉 |

直接拆解 TypeScript / Zod 擷取出的 Schema 快照，可以定位四個結構性膨脹源：

1. **沒有廢話同樣膨脹的純結構化開銷**：`get_http_data` 只有 29 個字元描述，但 `dateRange`、`dateStart`、`dateEnd`、`asn`、`continent`、`location`、`geoId`、`dimension`、`normalization` 這 9 個複合陣列/列舉屬性依然把它推到了 `1,496` 原始 Token（精簡後仍達 `558`）。全目錄累計包含 **`584` 個列舉條目**（最長單個列舉含 **`47`** 項），而 Radar 系列 17–34 個介面又在反覆複製相同的位置參數說明。
2. **46 個工具在頂層 `inputSchema.description` 重複貼上屬性文案**：在 **46 / 172 個工具**（例如 `auditlogs_by_account_id`、`search`、`ai_search`）中，Zod 轉換產物把最後一個欄位的說明（如 `"Pagination cursor for fetching the next set of results."` 或 `"Query to search for. Can be a URL, a title, or a snippet."`）一字不差地複製到了 `inputSchema` 根節點上，導致同一句話在一個工具裡付兩次費用。
3. **工具數牆與精簡手段的天花板**：對 Cloudflare 執行 `minify_tool_schema()` 雖能把 `55,112` 壓至 `30,560` Token（`-44.5%`），但每輪依然要消耗超過 3 萬 Token，且 **`172` 個工具數量紋絲不動**——Cursor（40 上限）與 OpenAI/VS Code（128 上限）同樣拒載或截斷。
4. **新版 `cloudflare/mcp` 的 2 工具 Code Mode 共識**：Cloudflare 隨後推出的新一代 `cloudflare/mcp` 放棄了一介面一工具的舊範式，改用極簡的 2 工具 Code Mode 門面——這與代理層將 172 個工具摺疊為 `mcp_discover` + `mcp_invoke`（`387` tok/輪）在第一性原理上完全一致。

---

## 兩層成本機制：Radar 列舉矩陣與 HAR / HTML 回傳體

### 第一層：跨服務疊加與 5 分鐘快取失效放大
在邊緣運算與全棧維運中，Cloudflare 常與 [AWS MCP](../tools/aws.md)、[Azure MCP](../tools/azure.md) 或 [Docker MCP](../tools/docker.md) 聯用。哪怕只啟用 Workers + Browser Rendering + Radar + Audit Logs 幾個子應用，工具數也會迅速跨過 40 個、體積直奔 1.5 萬–3 萬 Token。只要部署 Workers、等待 DNS 生效或執行瀏覽器爬取超過 5 分鐘，Prompt Caching 就會失效，迫使下一輪重新按數萬 Token 全額計費。

### 第二層：`tools/call` 回傳體雪崩（`get_url_scan_har`、`auditlogs_by_account_id`、`query_worker_observability`）
一旦呼叫瀏覽器算繪或日誌介面，第二層成本的破壞力遠大於第一層：
- **Browser Rendering 與 URL Scanner**：`get_url_html_content`、`get_url_markdown`、`get_url_snapshot` 與 `get_url_scan_har` 單次呼叫即可吐出整棵網頁 DOM 樹、大段 HTML 或完整 HAR 網路請求瀑布流 JSON，動輒數十至數百 KB。
- **稽核日誌與 Worker 日誌**：`auditlogs_by_account_id` 單次 `limit` 最高允許擷取 **`1000` 筆紀錄**；加上 `query_worker_observability`、`workers_get_worker_code`、`workers_builds_get_build_logs` 與 `get_post`，單次回傳就會污染整段對話歷史並在後續每一輪被反覆重播。

---

## 6 套 MCP 省 Token 方案公平對比表

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 Cloudflare 團隊的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有；Anthropic API / Claude Code（`0` 本機程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初始約省 **~85%** | 僅限 Claude 生態；無法繞開 Cursor 40 / OpenAI 128 上限；不壓縮 Layer 2 回傳體 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；可調壓縮檔位 + 可選 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴原生編譯二進位檔；缺乏離線非 MCP 工作階段帳單鑑識與快取崩潰排查 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單一二進位守護程式 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | BM25 檢索（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例 BM25 削減（輕鬆繞開 40/128 上限） | 常駐守護程式與隔離審批較重；無 Layer 2 無損 JSON 結構化壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker Compose + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離服務組，支援單工具開關與覆寫 | 取決於人工拆分 Worker 粒度 | 需執行 Docker 與資料庫；**同一 Cloudflare 工作區內部不做單輪 BM25 摺疊**；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回傳體 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一層摺疊（172 個工具與 55,112 Token 原樣保留）；須與第一層摺疊代理疊加 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截斷 + `token-autopsy` | Cloudflare 降 **`99.3%`**（`55,112 → 387`）；5 項工作站降 **`99.6%`**（`99,331 → 387`） | **僅支援 `stdio`**（無法直連遠端 Streamable HTTP / OAuth Worker）；要求 Python `>=3.11`；`16KB` 硬截斷 |

### 關鍵傳輸協定提醒：遠端 OAuth Worker vs. 本機 `stdio`
許多 Cloudflare MCP 應用直接以**帶 OAuth 的遠端 Streamable HTTP / SSE Worker** 形式運作。這項傳輸差異直接決定了你的工具選型：
- **`hardfence` 的明確邊界**：因為 `hardfence mcp-diet` 目前**僅支援本機 `stdio`**（依賴 `.mcp.json` 中的 `"command"` 子程序），它能無縫摺疊本機 `stdio` 服務或透過 `mcp-remote` 橋接的本機程序，但**無法直接代理遠端 Streamable HTTP 端點或接管 OAuth 登入流程**。
- **什麼時候 `mcp-compressor` 與 `mcpproxy-go` 更合適**：如果你直接連線 Cloudflare 託管的遠端 Streamable HTTP / SSE 端點與 OAuth 驗證，`mcp-compressor`（支援 Streamable HTTP、SSE 與 OAuth，且提供 `--shrinkfit` 壓縮 >20k 字元回傳）或 `mcpproxy-go`（支援 HTTP/SSE 彙整與 TPA 防投毒隔離）顯然比純 `stdio` 的 `hardfence` 更適配。
- **什麼時候選 `hardfence` + `Terse`**：對於在本機透過 `stdio` 執行 Cloudflare、Docker、AWS 多服務堆疊的工程師，`hardfence mcp-diet` 能把 `55,112` Token 壓至 `387` tok/輪（`-99.3%`）並搭配 `token-autopsy` 剖析帳單；需要無損保留 `query_worker_observability` 或 `auditlogs` 大 JSON 時，再在底層疊加 **Terse**。

---

## 60 秒本機自測與場景選型矩陣

```bash
# 1. 掃描本機組態中全部 stdio MCP Server 的冷啟動 Token 分布（0 聯網）
uvx hardfence mcp-audit

# 2. 排查近 7 天真實工作階段究竟燒在冷啟動快取失效還是大回傳體上
uvx hardfence autopsy --days 7

# 3. 將本機 stdio 大型目錄摺疊至固定 387 tok/輪（隨時可一鍵還原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Cloudflare 團隊選型清單
1. **已遷移至新版 `cloudflare/mcp` 2 工具 Code Mode**：冷啟動已經極輕，重點把控 `tools/call` 回傳體與查詢分頁即可。
2. **直連遠端 Streamable HTTP / OAuth 版 `cloudflare/mcp-server-cloudflare`**：優先選用 **`Atlassian mcp-compressor`**（HTTP + OAuth + `--shrinkfit`）或 **`mcpproxy-go`**（HTTP/SSE + TPA 安全隔離 + 突破 40/128 工具上限）。
3. **本機 `stdio` 多雲堆疊（Cloudflare + Docker + AWS），在 Cursor / Claude / Codex 間混用**：使用 **`hardfence mcp-diet`**（`55,112 → 387` tok/輪，`-99.3%`）並配合 `token-autopsy` 做工作階段剖析。
4. **高頻查詢 `query_worker_observability` 或 `auditlogs_by_account_id` 大列表**：在第一層摺疊代理下疊加 **Terse**，無損壓小重複結構化 JSON 40%–80%+。
5. **純 Claude Code 使用者**：開啟 **Anthropic Tool Search（`defer_loading: true`）**，零額外程序。

---

## 常見問答（FAQ）

### 1. 為什麼 `get_http_data` 描述只有 29 個字元，卻依然消耗 1,496 Token？
因為 `cloudflare/mcp-server-cloudflare` 的體積大戶不是文案，而是**巢狀 Schema 結構**。`get_http_data` 包含 `dateRange`、`dateStart`、`dateEnd`、`asn`、`continent`、`location`、`geoId`、`dimension`、`normalization` 共 9 組巢狀陣列與列舉參數（全目錄共 `584` 個列舉值，單列舉最長 `47` 項），原始體積高達 `1,496` Token（精簡後仍為 `558`）。

### 2. 為什麼精簡 Schema（`minify_tool_schema`）在 Cloudflare 上只省了 44.5%（`55,112 → 30,560`）？
精簡能剝掉 `query_worker_observability` 的 `1,597` 字元說明以及 46 個工具頂層重複貼上的 `inputSchema.description`，但無法刪掉巢狀陣列欄位、584 個列舉條目以及全部 **172 個工具槽位**——每輪仍要消耗 3 萬多 Token，且同樣撞上 Cursor 40 與 OpenAI/VS Code 128 工具上限。

### 3. `hardfence` 能直接代理 Cloudflare 的遠端 OAuth HTTP Worker 嗎？
不能直接代理純遠端 HTTP/OAuth 端點。`hardfence mcp-diet` 目前**僅支援本機 `stdio` 傳輸**。如果未透過 `mcp-remote` 等本機 `stdio` 橋接執行、而是直接設定遠端 Streamable HTTP / SSE 與 OAuth，建議選用支援 HTTP 與 OAuth 的 **`mcp-compressor`** 或 **`mcpproxy-go`**。

### 4. Cloudflare MCP 哪些工具最容易觸發 Layer 2 上下文爆炸？
`get_url_scan_har`、`get_url_html_content`、`get_url_markdown`、`get_url_snapshot`、`auditlogs_by_account_id`（`limit` 最高 `1000`）、`query_worker_observability`、`workers_get_worker_code` 與 `workers_builds_get_build_logs`。建議優先擷取 Markdown 而非整份 HTML/HAR、嚴格收緊 `limit`，並結合 `--shrinkfit`、`Terse` 或 `16KB` 截斷護欄。

---

## 相關評測延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [瀏覽器、開發與雲端基礎設施 MCP Token 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP（`awslabs/mcp`）Token 消耗評測](../tools/aws.md)
- [Azure MCP（`Azure/azure-mcp`）Token 消耗評測](../tools/azure.md)
- [Docker MCP（`ckreiling/mcp-server-docker`）Token 消耗評測](../tools/docker.md)
