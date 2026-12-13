# PostgreSQL MCP（`crystaldba/postgres-mcp`）Token 消耗實查評測與最佳化指南

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [簡體中文](../../zh-CN/tools/postgresql.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

將 Claude Code、Cursor、Codex CLI 或 Antigravity 透過 [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) 連接至 PostgreSQL 後，AI 代理就不再只是盲寫 SQL 的程式碼補全工具，而是能直接檢視資料表結構、運用 HypoPG 虛擬索引模擬執行計畫、排查 `pg_stat_statements` 慢查詢熱點與資料庫健康狀態的 DBA 診斷夥伴。

與動輒數萬 Token 的大型雲端或 SaaS MCP 伺服器不同，`crystaldba/postgres-mcp` 的初始 Schema 設計相當節制：`8` 個工具合計僅佔 `1,286` raw tokens。但在實際排障工作流程中，真正令人意外的是成本分佈——使用 `hardfence mcp-diet` 折疊可將第一層壓低至 `387` tok/輪（降幅 `69.9%`），而**第二層（`tools/call` 回應）傳回的 `EXPLAIN` JSON 執行樹、`pg_stat_statements` 長 SQL 與大型目錄傾印**，往往在兩輪對話內就會反超整個初始 Schema 開銷。

---

## 基準數據與數據來源邊界

| 指標項目 | 實查 / 擷取數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | DBA 診斷與索引調校 MCP（`src/postgres_mcp/server.py`） |
| **數據來源** | **公開倉庫實查估算** | 擷取自 [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp)（Commit `03c9b31684c178dff0a4139811626411083cebf6`） |
| **註冊工具數** | **8 個** | `list_schemas`、`list_objects`、`get_object_details`、`explain_query`、`analyze_workload_indexes`、`analyze_query_indexes`、`analyze_db_health`、`get_top_queries` |
| **原始 `tools/list` 開銷** | **1,286 tok/輪** | `description` 佔 `311` tok，`inputSchema` 佔 `825` tok（單工具平均 `161` tok） |
| **Schema 精簡後體積** | **899 tok/輪** | 經 `minify_tool_schema()` 剝離說明文本後降幅 `-30.1%` |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **節省 69.9%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Compact`（精簡型） | 第一層負擔較輕；主要風險集中在第二層診斷 JSON 膨脹 |

作為架構對照，Anthropic 早年封存的單工具版本 `@modelcontextprotocol/server-postgres`（僅包含 `query` 一個工具）僅佔 `42` raw tokens；`crystaldba/postgres-mcp` 多出的 `1,244` Token，換來了完整的執行計畫分析、HypoPG 虛擬索引模擬與資料庫健康巡檢能力。

---

## 第一層拆解：`postgres-mcp` 雖屬精簡型，重量集中在哪些工具？

`crystaldba/postgres-mcp` 共 `8` 個工具、`1,286` raw tokens（平均 `161` tok/工具），並未出現 [MongoDB MCP](./mongodb.md)（`34,827` tok）或 [Supabase MCP](./supabase.md)（`10,500` tok）那種數百個屬性或數十個工具的膨脹問題。不過，拆解各工具體積後，重量明顯集中在兩項 DBA 核心工具上：

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | 描述 `34` / Schema `300` | `sql`、`analyze` 布林開關，以及用於 HypoPG 虛擬索引測試的 `hypothetical_indexes` 巢狀陣列（深度 4） |
| `analyze_db_health` | **238** | 60 | 描述 `177` / Schema `40` | `177` Token 長文件字串，逐一列舉索引、連線、清理、序列、複寫、快取與約束檢查項目 |
| `get_top_queries` | **159** | 133 | 描述 `29` / Schema `112` | 查詢 `pg_stat_statements` 的 `sort_by` 排序維度與 `limit` 限制參數 |
| `analyze_query_indexes` | **152** | 152 | 描述 `19` / Schema `113` | `queries` 查詢陣列（深度 4）、`max_index_size_mb` 與雙值索引建議方法列舉（`dta`、`llm`） |
| `get_object_details` | **132** | 132 | 描述 `14` / Schema `99` | 依 `schema_name`、`object_name` 與 `object_type` 讀取欄位、索引與約束詳情 |
| `analyze_workload_indexes` | **116** | 116 | 描述 `22` / Schema `74` | 全域工作負載索引顧問參數（`max_index_size_mb` 與方法列舉） |
| `list_objects` | **100** | 100 | 描述 `7` / Schema `76` | 依 `schema_name` 與 `object_type` 篩選列舉資料庫物件 |
| `list_schemas` | **38** | 38 | 描述 `9` / Schema `11` | 無參數列舉全部資料庫 Schema |

從數據中可以整理出兩項關鍵工程觀察：
1. **`explain_query` 與 `analyze_db_health` 合計佔去整座伺服器 45.8% 的體積（`589 / 1,286` tok）。** 其中 `analyze_db_health` 經靜態精簡後大幅下降 `74.8%`（`238 → 60` tok），主因是 `74%` 的權重來自文字說明清單而非結構化 JSON Schema；相對地，`explain_query` 的重量集中在 `300` Token 的 `hypothetical_indexes` 巢狀結構，讓模型能在不執行 `CREATE INDEX` 的情況下先透過 HypoPG 測試候選索引。
2. **單掛與多伺服器混掛的成本結構截然不同。** 若工作區僅單獨掛載 `crystaldba/postgres-mcp`，獨立折疊僅省下 `899` tok/輪（`1,286 → 387`）；但實務上團隊通常會同時掛載 [Redis MCP](./redis.md)（`8,328` tok）、[Supabase MCP](./supabase.md)（`10,500` tok）或瀏覽器與開發輔助工具（對照 5 伺服器工作站基準：`193` 個工具合計 `99,331` → `387` tok/輪，降幅 `99.6%`）。將 `postgres-mcp` 納入同一折疊匯流排後，這 `8` 個工具的邊際冷啟動稅即可直接歸零。

---

## 第二層拆解：PostgreSQL MCP 工作階段真正消耗 Token 的黑洞

當代理程式開始針對慢查詢除錯時，**第二層（`tools/call` 回應負載）** 會迅速成為主要成本來源：

1. **`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 巢狀執行樹**：對多表 Join 分析查詢開啟 `analyze: true` 時，PostgreSQL 會回傳深層巢狀的 JSON 執行計畫節點（`Plan`、`Plans[]`、`Actual Startup Time`、`Shared Hit Blocks`、`Shared Read Blocks`、`Sort Method` 與 `Filter` 字串）。一個 15 節點的查詢計畫常產生 `6KB–25KB` 的 JSON，並在後續每輪追問中反覆重播。
2. **`get_top_queries` 未截斷的 ORM 巨型 SQL**：正式環境 ORM（Prisma、Drizzle、SQLAlchemy、Hibernate）生成的 SQL 常包含超過 80 個欄位投影與超長 `IN ($1, $2, ...)` 子句。若未收緊 `limit` 就一次拉取前 10–20 條慢查詢，原始 SQL 字串與 I/O 計數器會迅速塞滿上下文。
3. **大型企業目錄下的 `list_objects` / `get_object_details`**：在擁有 300 張以上資料表與檢視表的 `public` Schema 中不加過濾呼叫 `list_objects`，或對帶有 90 個欄位與十餘個部分索引的事件寬表執行 `get_object_details`，會直接灌入密集的冗餘 JSON 字典。

### PostgreSQL 實務防膨脹檢查清單
- **嚴格限制 `get_top_queries` 的 `limit`**：維持在 `3` 到 `5` 之間，避免一次拉取 `20+` 條，並明確指定依 `total_time` 或 `mean_time` 排序。
- **先測試 HypoPG 虛擬索引再開啟 `analyze: true`**：針對高耗時 SQL 先將 `explain_query` 的 `analyze` 設為 `false`，確認執行計畫估算與索引覆蓋度後再決定是否採集實測 `Buffers` 統計。
- **為 `list_objects` 指定 `schema_name` 與 `object_type`**：排查單一資料表或實體化檢視表時，切勿無過濾傾印整個 `public`。
- **在傳輸層啟用硬性防護**：仰賴 `hardfence mcp-diet` 的 `>16KB` 回應截斷護欄（附帶分頁提示）避免上下文失控；若需無損保留重複的 JSON 查詢樹與目錄陣列，可搭配 `Terse`。

---

## 6 套 MCP 省 Token 方案對比（PostgreSQL 場景視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 初始減少約 **85%** | 內建（`defer_loading: true`），0 額外程序 | Claude 生態系零額外本機代理設定 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始減少 **70%–97%** | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 可調壓縮等級 + `--shrinkfit`（>20k 字元） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 工具投毒攻擊（TPA）隔離與 SARIF 掃描 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將資料庫工作區與無關工具集實體隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；表格式清單省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 無損 `__terse_table__` 壓縮寬表 SQL 與目錄列 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | `postgres-mcp` 降 **69.9%**（`1,286 → 387`）；5 伺服器棧降 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | `<0.2ms` BM25 折疊 + `token-autopsy` 快取鑑識 |

### 客觀架構取捨說明
- **Anthropic `defer_loading` / Tool Search** 能在 Claude Code 與 Messages API 內原生維持 Prompt 快取邊界且零額外子程序，對純 Claude 團隊最省事；但它無法帶到 Cursor、Codex CLI 或 Antigravity，也無法壓縮 `EXPLAIN` 或 `pg_stat_statements` 第二層回應。
- **Atlassian `mcp-compressor`** 同時支援 `stdio` 與遠端 Streamable HTTP / OAuth MCP 閘道（`crates/mcp-compressor-core`），並提供超過 20,000 字元的 `--shrinkfit` 可恢復截斷；代價是依賴編譯式 Rust/PyO3/napi-rs 套件，且不含離線工作階段帳單剖析功能。
- **`mcpproxy-go`** 結合 BM25 工具探索與工具投毒攻擊（TPA）隔離及 SARIF 掃描，適合將 `postgres-mcp` 與社群 MCP 混裝的團隊；不過對單人本機 Postgres 開發而言，維護 Go 背景常駐程式顯得偏重。
- **MetaMCP** 擅長以 Web GUI 切分工作區（例如將正式資料庫伺服器與前端設計工具隔開），但需要執行 Docker + Node.js + 後端資料庫，且同一啟用工作區內不會逐輪自動折疊 Schema。
- **Terse**（`terse-mcp`）專注於第二層，透過 `__terse_dict__` / `__terse_table__` 無損序列化大幅縮減 `get_top_queries` 與 `list_objects` 回傳的重複列結構，但若未搭配第一層折疊代理則不會縮減初始 Schema。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 能將 `postgres-mcp` 與同機掛載的 `stdio` 伺服器統一折疊為固定 `387` Token 微核心（`mcp_discover` + `mcp_invoke`），零外部依賴且經 AST 驗證零網路呼叫。**誠實的架構短板**：`hardfence` 目前僅支援本機 `stdio` 傳輸（無 Web UI，也不支援遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `3.11+`，且對超過 `16KB` 的回應採取附分頁提示的截斷機制，而非 Terse 式的無損結構化重編碼。

---

## 60 秒本機自我稽核與設定建議

在調整代理層之前，先透過兩條純離線指令確認工作階段消耗究竟來自初始 `tools/list` Schema 還是 `tools/call` 查詢計畫：

```bash
# 1. 離線量測現有 stdio MCP 的 Schema 佔用（0 網路呼叫）
uvx hardfence mcp-audit

# 2. 歸因最近 7 天工作階段花費（區分 Schema 前綴與第二層回應負載）
uvx hardfence autopsy --days 7
```

- **若僅單獨掛載 `postgres-mcp`（`1,286` tokens）**：獨立折疊每輪僅省 `899` tokens，除非會頻繁啟動大量短生命週期子代理，否則屬於可選項；更應優先控制 `get_top_queries` 的 `limit` 並做好第二層 `>16KB` / Terse 防護。
- **若與其他重型伺服器共同掛載**（例如 [MongoDB MCP](./mongodb.md)、[Redis MCP](./redis.md)、[Supabase MCP](./supabase.md) 或瀏覽器／開發工具棧）：建議透過 `hardfence mcp-diet`（或 `mcp-compressor` / `defer_loading`）統一封裝 `.mcp.json`，讓 PostgreSQL 的 `8` 個診斷工具直接攤提在單一 `387`-token 微核心內。

---

## 常見問題解答（FAQ）

### 1. `crystaldba/postgres-mcp` 只有 1,286 Token，還需要用 `mcp-diet` 折疊嗎？
若完全單獨使用，折疊 `1,286 → 387` tokens 可省下 `69.9%`（每輪 `899` tokens），相較於動輒數萬 Token 的伺服器幅度較溫和。但在實際工程環境中，PostgreSQL 很少單獨運行——將它一併納入多伺服器 `.mcp.json` 的 `hardfence mcp-diet` 匯流排後，這 `8` 個工具就能與 Redis、MongoDB、Supabase 或開發工具共用同一個 `387`-token 微核心，邊際第一層成本幾乎為零。

### 2. 為什麼 `explain_query`（351 tokens）比其他 PostgreSQL 工具更重？
`explain_query` 的 `351` tokens 中有 `300` tokens 集中在 `inputSchema`，專門定義 PostgreSQL HypoPG 擴充功能所需的 `hypothetical_indexes` 陣列結構（包含 `table`、`columns` 與 `using` 索引類型），讓代理程式能在建立真實索引前先模擬驗證效果。

### 3. `crystaldba/postgres-mcp` 與 Anthropic 早期封存的 `@modelcontextprotocol/server-postgres` 有何差異？
已封存的 `@modelcontextprotocol/server-postgres` 僅提供單一 `query` 工具（`42` raw tokens），模型必須手動撰寫 `pg_catalog` 與 `EXPLAIN` 查詢；`crystaldba/postgres-mcp` 以 `1,286` tokens 換取 `8` 個結構化 DBA 工具（`explain_query`、`analyze_db_health`、`analyze_workload_indexes`、`analyze_query_indexes`、`get_top_queries`），大幅提升診斷穩定度，同時依然保持精簡且易於折疊。

### 4. PostgreSQL MCP 工作階段中最常見的 Token 暴衝原因為何？
主要來自第二層 `tools/call` 回應：未截斷的 `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 深層執行樹、`get_top_queries` 拉回的巨型 ORM SQL 字串，以及在數百張資料表的大庫中未加篩選執行 `list_objects` 或 `get_object_details`。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [MySQL MCP 基準評測](./mysql.md)
- [SQLite MCP 基準評測](./sqlite.md)
- [Supabase MCP 基準評測](./supabase.md)
