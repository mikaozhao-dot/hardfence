# BigQuery MCP（`googleapis/mcp-toolbox`）Token 消耗實查評測與最佳化指南

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [簡體中文](../../zh-CN/tools/bigquery.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

Google Cloud 官方工具箱 [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)（預建 `bigquery.yaml` 設定）在第一層 Schema 設計上相當節制。橫跨 **`9` 個分析與目錄探索工具**，其原始 `tools/list` 體積僅佔 **`1,964` tokens/輪**——整座伺服器的頂層 `description` 區塊合計甚至只有 **`144` tokens**。將 BigQuery 納入 `hardfence mcp-diet` 折疊可讓第 1 輪開銷再降 **`80.3%`**（`1,964 → 387` tokens/輪）。

然而，任何曾將 AI 代理接上正式 Google BigQuery 資料倉儲的工程師都知道，`1,964` 個第一層 Token 很少是真正的帳單衝擊來源。**第二層（`tools/call` 回應）才是 BigQuery MCP Token 消耗的主戰場**：對包含巢狀 `RECORD`/`STRUCT` 欄位的大型事件寬表執行一次 `get_table_info`，或無限制呼叫 `list_table_ids` / `execute_sql`，往往一次就灌入比整個第一層目錄高出 **10 倍至 50 倍**的 Token。

---

## 基準數據與數據來源邊界

| 指標項目 | 實查 / 擷取數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `BigQuery MCP (googleapis/mcp-toolbox)` | 預建 BigQuery 工具集（`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`） |
| **數據來源** | **公開倉庫實查估算** | 擷取自 [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)（Commit `a06773c5df4df550eec0bc52e43f3d336a70c5b5`） |
| **註冊工具數** | **9 個** | `analyze_contribution`、`search_catalog`、`ask_data_insights`、`forecast`、`list_table_ids`、`list_dataset_ids`、`get_table_info`、`execute_sql`、`get_dataset_info` |
| **原始 `tools/list` 開銷** | **1,964 tok/輪** | `description` 佔 `144` tok + `inputSchema` 佔 `1,660` tok（平均 `218` tok/工具） |
| **Schema 精簡後體積** | **1,529 tok/輪** | 經 `minify_tool_schema()` 降 `-22.1%`（描述文字原本就已極簡） |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **節省 80.3%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Compact`（精簡型） | 第一層 Schema 輕巧；**第二層（`RECORD`/`STRUCT` 中繼資料與 SQL 資料列）為主導** |

---

## 第一層拆解：精簡 BI 與 ML Schema（`1,964` Tokens）

不同於 [Redis MCP](./redis.md)（`57.2%` 散文）或 [MongoDB MCP](./mongodb.md)（`34,827` tok AST），`googleapis/mcp-toolbox` 將說明文字壓到極簡（9 個工具合計僅 `144` tok），並把 `84.5%`（`1,660` tok）集中於強型別分析 `inputSchema` 參數：

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | 描述 `27` / Schema `498` | 6 個多維度 BigQuery ML 貢獻度分析屬性（`input_data`、`contribution_metric`、`is_test_col`、`dimension_id_cols`、`top_k_insights_by_apriori_support`、`pruning_method`） |
| `search_catalog` | **305** | 275 | 描述 `20` / Schema `267` | 8 個 Dataplex／目錄範圍參數（`prompt`、`datasetIds`、`projectIds`、`types`、`pageSize` 等） |
| `ask_data_insights` | **217** | 151 | 描述 `36` / Schema `163` | 對話式分析提問與 `table_references` 資料表參照陣列 |
| `forecast` | **202** | 202 | 描述 `12` / Schema `174` | BigQuery ML 時間序列預測屬性（`history_data`、`timestamp_col`、`data_col`、`id_cols`、`horizon`） |
| `list_table_ids` | **184** | 154 | 描述 `8` / Schema `158` | `project`、`dataset`、`limit` 與 `prefix` 前綴篩選 |

其餘四個工具——`list_dataset_ids`（`155` tok）、`get_table_info`（`127` tok）、`execute_sql`（`118` tok）與 `get_dataset_info`（`112` tok）——都非常輕量。值得留意一個實務重點：**透過 `hardfence mcp-diet` 折疊 `bigquery` 可削減 `80.3%`（`1,964 → 387` tokens/輪）**，只要 BigQuery 與雲端、瀏覽器或資料庫伺服器共用 `.mcp.json` 就能立刻獲益（對照 5 伺服器工作站基準：`193` 個工具從 `99,331 → 387` tok/輪，降幅 `-99.6%`）。

---

## 第二層拆解：為何 BigQuery MCP 的 Token 消耗會在執行時期暴衝？

在 BigQuery 資料倉儲中，**第二層（`tools/call` 回應）** 才是真正的預算殺手：

1. **巢狀 `RECORD` / `STRUCT` 資料表結構（`get_table_info`）**：企業級 BigQuery 資料表（GA4 事件匯出、帳單明細、遙測日誌）經常定義 **100–400+ 個欄位並帶有巢狀 `RECORD`（`REPEATED` / `STRUCT`）子欄位**。呼叫 `get_table_info` 會回傳完整的 JSON Schema 樹——包含欄位名稱、巢狀欄位、說明、模式與分區中繼資料——單張表就輕易消耗 `15KB–80KB`！
2. **包含數千張分片表的資料集（`list_table_ids` / `search_catalog`）**：在包含按日分片 `events_YYYYMMDD` 資料表的資料集上呼叫 `list_table_ids` 卻未加嚴格 `limit` 與 `prefix`，或未限制 `search_catalog` 的 `pageSize`，會把數千個資料表識別碼直接倒進上下文。
3. **寬廣的分析結果集（`execute_sql`）**：執行 `execute_sql` 前未先跑 `dry_run: true`——或未加 `LIMIT` 就回傳寬表格聚合結果——會同時製造上下文 Token 膨脹與 BigQuery 掃描位元組計費風險。

### BigQuery 實務防膨脹檢查清單
- **優先使用 `execute_sql(..., dry_run=true)`**：BigQuery MCP 在 `execute_sql` 明確提供了 `dry_run` 布林參數！執行前先驗證 SQL 語法與預估掃描位元組數。
- **改查 `INFORMATION_SCHEMA.COLUMNS` 而非對大型寬表盲目呼叫 `get_table_info`**：僅需少數巢狀欄位時，改以 `SELECT column_name, data_type` 搭配前綴或頂層欄位條件過濾。
- **呼叫 `list_table_ids` 必帶 `prefix` + `limit`，呼叫 `search_catalog` 必帶 `pageSize`**：避免 `events_2026*` 日期分片表淹沒第 2 輪上下文。
- **防護第二層負載**：仰賴 `hardfence mcp-diet` 的 `>16KB` 截斷護欄作為安全斷路器；若工作流程常拉取 50KB 以內的多列分析資料表並需要無損鍵名去重，可疊加 `Terse`（`__terse_table__`）。

---

## 6 套 MCP 省 Token 方案對比（BigQuery 堆疊視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 大目錄初始省約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 純 Claude 分析工作流程零額外程序 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始省 **70%–97%**（`--shrinkfit` >20k 字元） | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 非常適合透過 Streamable HTTP 運行 `mcp-toolbox` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 支援遠端 HTTP/SSE + TPA 投毒隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將 `"BI / Warehouse"` 工具隔離到專屬工作區 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；**表格式資料列省 40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | **`execute_sql` 與 `get_table_info` JSON 最高第二層投資報酬率** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | BigQuery 降 **80.3%**（`1,964 → 387`）；5 伺服器棧降 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | 零依賴 BM25 折疊 + `16KB` 傾印上限 + `token-autopsy` |

### 客觀架構取捨說明
- **Anthropic `defer_loading` / Tool Search** 可於 Claude Code 免代理延遲載入 BigQuery 的 ML/BI 工具，但僅限 Anthropic 生態使用，也無法壓縮寬闊的 `execute_sql` 或 `get_table_info` 回應。
- **Atlassian `mcp-compressor`** 若團隊將 `googleapis/mcp-toolbox` 部署為遠端 Streamable HTTP / OAuth 服務會特別合適（`--shrinkfit` 亦能修剪超過 20,000 字元的回應），但需引入編譯式 Rust/PyO3 依賴且缺少離線帳單剖析。
- **`mcpproxy-go`** 支援 `stdio` 與遠端 HTTP/SSE 部署的 `mcp-toolbox`，具備 BM25 探索與 TPA 隔離，代價是需維護常駐 Go 背景常駐服務。
- **MetaMCP** 能透過 Docker + Web GUI 將 BigQuery 與軟體開發工作區乾淨隔開，不過在啟用中的工作區內不會自動折疊 Schema 或壓縮第二層 SQL 輸出。
- **Terse**（`terse-mcp`）直擊 BigQuery 真正的痛點（**第二層**）——將重複的 `execute_sql` 分析資料列與巢狀 `get_table_info` Schema 陣列無損壓縮為 `__terse_table__`——但若未配合第一層折疊代理，則無法縮減第一層開銷。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 能將 `bigquery` 與本機 `stdio` 伺服器一同折疊至 `387` tokens/輪（降幅 `80.3%`）並強制執行 `>16KB` 截斷上限。**誠實的架構短板**：`hardfence` 目前僅支援 `stdio`（無 Web GUI，亦無支援託管 `mcp-toolbox` 執行個體的遠端 Streamable HTTP/OAuth 代理）、硬性要求 Python `3.11+`，且對超過 `16KB` 的輸出執行帶分頁提示的硬性截斷，而非 Terse 式的無損結構化序列化。

---

## 60 秒本機自我稽核與設定建議

```bash
# 1. 離線量測第一層 BigQuery 與伴隨 MCP 的體積（0 網路呼叫）
uvx hardfence mcp-audit

# 2. 檢查第二層 execute_sql / get_table_info 傾印是否主導工作階段消耗
uvx hardfence autopsy --days 7
```

- **若透過本機 `stdio` 執行 `mcp-toolbox`**：將 BigQuery 併入 `hardfence mcp-diet`（`1,964 → 387` tok/輪，降幅 `80.3%`），獲得第一層折疊與 `>16KB` 回應安全護欄，並可視需求疊加 **Terse** 無損壓縮表格化的 `execute_sql` 結果。
- **若連接遠端 Streamable HTTP `mcp-toolbox` 端點**：建議採用 **Atlassian `mcp-compressor`** 或 **`mcpproxy-go`**，因 `hardfence` 目前僅支援 `stdio` 傳輸。

---

## 常見問題解答（FAQ）

### 1. 資料倉儲帳單通常很高，為何 BigQuery MCP 在 1,964 Token 被標記為 `Compact`？
因為 `googleapis/mcp-toolbox` 的 `bigquery.yaml` 將 `9` 個工具的 `description` 字串壓縮在僅 `144` tokens（總計 `1,964` raw tokens）。BigQuery 龐大的 Token 消耗發生在 **第二層（`tools/call`）**——當 `get_table_info` 傾印巢狀 `RECORD`/`STRUCT` 欄位或 `execute_sql` 回傳寬廣的分析資料表時才會暴衝。

### 2. 使用 BigQuery MCP 最立竿見影的省 Token SQL 習慣是什麼？
執行探索查詢前先在 `execute_sql` 傳入 `dry_run: true`，避免對寬大的 `RECORD` 資料表執行 `SELECT *`，並改以帶有精確 `WHERE table_name = ...` 條件的 `INFORMATION_SCHEMA.COLUMNS` 查詢取代不必要的 400 欄 `get_table_info` 樹狀傾印。

### 3. 如果我透過遠端 Streamable HTTP 運行 `googleapis/mcp-toolbox`，還能用 `mcp-diet` 嗎？
不能直接代理——`hardfence mcp-diet` 目前僅支援 `stdio` 傳輸。若你的 `mcp-toolbox` 執行個體是透過遠端 Streamable HTTP 或 OAuth 運行，請改用 **Atlassian `mcp-compressor`** 或 **`mcpproxy-go`**，或改在本機以 `mcp-toolbox --stdio` 掛接在 `mcp-diet` 後方。

### 4. 在 BigQuery 分析情境下，應該將第一層折疊代理與 `Terse` 搭配使用嗎？
若你經常從 `execute_sql` 拉取 20–100+ 筆結構一致的結果列，建議兩者搭配。在第二層疊加 `Terse`（`__terse_table__`）並於第一層搭配折疊代理（`mcp-diet` / `mcp-compressor`），即可同時化解 `1,964`-token Schema 與重複分析資料列鍵名的開銷。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 基準評測](./postgresql.md)
- [MySQL MCP 基準評測](./mysql.md)
- [MongoDB MCP 基準評測](./mongodb.md)
