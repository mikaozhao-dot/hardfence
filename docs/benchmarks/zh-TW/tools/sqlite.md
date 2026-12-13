# SQLite MCP（`jparkerweb/mcp-sqlite`）Token 消耗本機實測與最佳化指南

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [簡體中文](../../zh-CN/tools/sqlite.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

SQLite 是原型開發、CLI 工具、桌面應用程式與測試夾具的預設本機持久層，因此 SQLite MCP 伺服器往往是開發者在 Claude Code、Cursor、Codex CLI 或 Antigravity 中最先掛載的資料庫橋接工具之一。在本機執行 `stdio` 探針實測時，我們也發現了一個關鍵的生態系執行時期細節：Anthropic 早期的 Python 套件（`mcp-server-sqlite==2025.4.25`）在現代 Python 3.14 / `mcp` 2.x 環境下會直接崩潰（`AttributeError` 顯示 `'Server'` 物件缺乏 `list_resources` 屬性），使活躍維護的 Node/TypeScript 實作 [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite)（`npx -y mcp-sqlite :memory:`）成為目前可靠的本機 `stdio` 基準。

經由真實 `stdio` 探針直接量測，`jparkerweb/mcp-sqlite` 暴露 **`8` 個工具**，每輪合計消耗 **`962` raw tokens**。雖然 `hardfence mcp-diet` 可將這 `8` 個工具折疊至 `387` tokens/輪（降幅 `59.8%`），但檢視 Schema 仍可見到一項 MCP 2025 協定的中繼資料特徵（`execution: {"taskSupport": "forbidden"}`），以及結合 CRUD 與原生 SQL 的拆分設計——其真正的成本風險則落在**第二層（`tools/call`）未限制筆數的整表讀取**。

---

## 基準數據與數據來源邊界

| 指標項目 | 本機實測數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `SQLite MCP (mcp-sqlite)` | 活躍 JS/TS 版 `jparkerweb/mcp-sqlite` `stdio` 伺服器 |
| **數據來源** | **本機實測** | 本機 `stdio` 探針實測：`npx -y mcp-sqlite :memory:`（`mcp_probe.probe_server`） |
| **註冊工具數** | **8 個** | `db_info`、`query`、`list_tables`、`get_table_schema`、`create_record`、`read_records`、`update_records`、`delete_records` |
| **原始 `tools/list` 開銷** | **962 tok/輪** | `description` `150` tok + `inputSchema` `577` tok + `execution` 中繼資料 `72` tok（平均 `120` tok/工具） |
| **Schema 精簡後體積** | **742 tok/輪** | 經 `minify_tool_schema()` 移除 `execution` 中繼資料並修剪描述後降幅 `-22.9%` |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **節省 59.8%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Metadata noise`（中繼資料噪訊） | 全數 8 個工具皆附帶 MCP 2025 `execution` 中繼資料區塊，佔比 `7.5%`（`72` tok） |

---

## 第一層拆解：CRUD 拆分與 MCP 2025 `execution` 中繼資料噪訊

不同於單工具 SQL 包裝器 [MySQL MCP](./mysql.md)（僅 `mysql_query`，`77` tok），`jparkerweb/mcp-sqlite` 將結構化資料表 CRUD（`create_record`、`read_records`、`update_records`、`delete_records`）與原生 SQL（`query`）及目錄檢視（`db_info`、`list_tables`、`get_table_schema`）拆分開來：

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | 描述 `15` / Schema `133` | `table`、`data` 物件與 `conditions` 篩選物件（深度 `5`、`3` 個屬性） |
| `read_records` | **152** | 124 | 描述 `19` / Schema `103` | `table`、`conditions`、`limit` 與 `offset`（深度 `5`、`4` 個屬性） |
| `delete_records` | **135** | 108 | 描述 `16` / Schema `89` | `table` 與 `conditions` 條件物件（深度 `5`、`2` 個屬性） |
| `create_record` | **130** | 103 | 描述 `15` / Schema `86` | `table` 與 `data` 寫入物件（深度 `5`、`2` 個屬性） |
| `query` | **116** | 89 | 描述 `21` / Schema `68` | 參數化 `sql` 字串與 `values` 陣列（深度 `5`、`2` 個屬性） |
| `get_table_schema` | **95** | 67 | 描述 `20` / Schema `44` | 單一 `tableName` 參數 |
| `db_info` | **80** | 53 | 描述 `25` / Schema `27` | 無參數資料庫路徑、檔案大小與資料表數量探測 |
| `list_tables` | **75** | 47 | 描述 `19` / Schema `27` | 無參數使用者資料表列舉器 |

檢視原始 `tools/list` JSON 可得出兩項第一層關鍵結論：
1. **`execution: {"taskSupport": "forbidden"}` 帶來 `72` Tokens（`7.5%`）的純中繼資料噪訊。** 全部 `8` 個工具均輸出完全相同的 `execution` 物件（每個工具約 `9` tok）。雖然 `72` tokens 單獨看來不大，但它解釋了為何在不更動任何參數名稱的情況下，靜態精簡能立刻將 `962 → 742` tokens（移除 `execution` 與冗餘詞句共省下 `220` tokens）。
2. **單掛投資報酬率適中，多伺服器捆綁效益顯著。** 獨立折疊 `sqlite`（`962 → 387`，每輪省 `575` tok）可獲得 `59.8%` 降幅——在 30 輪長工作階段頗具價值，但仍遠低於折疊 [MongoDB MCP](./mongodb.md)（`34,827` tok）或 [Redis MCP](./redis.md)（`8,328` tok）的規模。當 `sqlite` 位於多伺服器工作站堆疊中（參照 5 伺服器基準：`193` 個工具 = `99,331` → `387` tok/輪，降幅 `99.6%`），折疊即可在零邊際微核心成本下消除這 `962` tokens。

---

## 第二層拆解：無界 `read_records` 與本機 SQLite 狀態膨脹

在日常代理程式除錯中，SQLite Token 暴衝往往源自 **第二層（`tools/call` 回應）** 而非 `tools/list`：

1. **未傳 `limit` / `offset` 的 `read_records`**：雖然 `read_records` 提供了選填的 `limit` 與 `offset` 屬性，但兩者在 `inputSchema` 皆非必填。當代理程式檢視本機 `cache.db`、`analytics.sqlite` 或爬蟲資料集卻漏傳 `limit` 時，單一 JSON 負載就會拉回數千筆資料列。
2. **透過 `query` 讀取大型 BLOB/JSON `TEXT` 欄位**：本機 SQLite 資料庫常在 `TEXT` 欄位中儲存序列化 JSON、HTML 快照或 Base64 字串。一條 `SELECT * FROM events LIMIT 25` 便可能將 `30KB–100KB` 跳脫字元滿滿的 JSON 字串注入對話歷史。
3. **重複的結構探勘（`get_table_schema`）**：在包含 20–40 張資料表的本機應用資料庫中，代理程式常先呼叫 `list_tables` 接著依序呼叫多次 `get_table_schema`，累積數十輪冗餘的欄位中繼資料。

### SQLite 實務防膨脹檢查清單
- **呼叫 `read_records` 時務必傳入 `limit` 與 `offset`**（例如 `limit: 20`），或改用 `query` 搭配明確欄位投影（`SELECT id, status, created_at` 取代 `SELECT *`）。
- **避免直接傾印大型 `TEXT` 欄位**：讀取原始內容前先執行 `SELECT id, length(payload) FROM events LIMIT 10` 確認欄位長度。
- **自動限制超長回應**：維持 `hardfence mcp-diet` 的 `>16KB` 截斷護欄（附帶分頁提示），或在頻繁處理寬大且結構一致的資料列陣列時於前端疊加 `Terse`。

---

## 6 套 MCP 省 Token 方案對比（SQLite 堆疊視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 大目錄初始省約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 純 Claude 工作流程零中介層 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始省 **70%–97%**（`--shrinkfit` >20k 字元） | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 跨用戶端壓縮 + HTTP/OAuth 支援 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | TPA 投毒隔離 + SARIF 安全掃描 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將本機資料庫與大型 SaaS／影音工作區隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；資料列陣列省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 對 `read_records` / `query` 無損 `__terse_table__` 去重 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | `mcp-sqlite` 降 **59.8%**（`962 → 387`）；5 伺服器棧降 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | 零依賴 BM25 折疊 + `16KB` 截斷護欄 + `token-autopsy` |

### 客觀架構取捨說明
- **Anthropic `defer_loading` / Tool Search** 在 Claude Code 與 Anthropic API 內可免除任何本機包裝程序，但無法帶入 Cursor、Codex CLI 或 Antigravity，也不會壓縮第二層 SQLite 傾印內容。
- **Atlassian `mcp-compressor`** 可在 `stdio` 與 Streamable HTTP/OAuth 環境剝離 Schema 噪訊並提供選用 `--shrinkfit`（>20k 字元），代價是需依賴編譯式 Rust/PyO3/napi-rs 套件，且缺乏工作階段帳單剖析。
- **`mcpproxy-go`** 提供工具投毒攻擊（TPA）隔離與內建 Web UI，在混用第三方社群伺服器時很實用；但若 `mcp-sqlite` 是主要本機伺服器，背景常駐服務相對偏重。
- **MetaMCP** 能透過 Web GUI 將本機資料庫隔離進專屬工作區，但若只是為了管理本機 SQLite 檔案而起整套 Docker + Node.js + 後端資料庫則略顯過重。
- **Terse**（`terse-mcp`）專攻第二層——在 `read_records` 或 `query` 回傳大批量同質物件陣列時效果極佳，但單獨使用並不會縮減這 `962`-token 的第一層 Schema。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 能在零依賴與零網路呼叫的前提下，將 `mcp-sqlite` 與其他 `stdio` 工具一同折疊至 `387` tokens/輪。**誠實的架構短板**：`hardfence` 目前僅支援 `stdio`（無 Web GUI，不支援遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `3.11+`，且對超過 `16KB` 的回應執行帶分頁提示的硬性截斷，而非 Terse 式的無損結構化序列化。

---

## 60 秒本機自我稽核與設定建議

```bash
# 1. 離線量測本機 SQLite 與伴隨 MCP 的 Schema 體積（0 網路呼叫）
uvx hardfence mcp-audit

# 2. 辨識究竟是 query/read_records 負載還是 Schema 前綴主導帳單
uvx hardfence autopsy --days 7
```

- **單獨掛載 SQLite（`962` tok）**：折疊可每輪省下 `575` tokens（`59.8%`），同時務必對 `read_records` 傳入 `limit` + `offset`，並避免把大型 `TEXT` BLOB 欄位放進 `SELECT *`。
- **多伺服器工作區**：將 `mcp-sqlite` 併入 `hardfence mcp-diet`（或 `mcp-compressor` / `defer_loading`），讓全部 `8` 個 SQLite 工具折進共用 `387`-token 微核心並繼承 `>16KB` 截斷安全護欄。

---

## 常見問題解答（FAQ）

### 1. 為何實測採用 `jparkerweb/mcp-sqlite` 而非官方 Python 版 `mcp-server-sqlite`？
在本機 `stdio` 探針實測期間，PyPI 套件 `mcp-server-sqlite==2025.4.25` 在 Python 3.14 / `mcp` 2.x 環境下會立即崩潰（`AttributeError` 顯示缺少 `list_resources` 屬性）。活躍維護的 JS/TS 版 `jparkerweb/mcp-sqlite`（`npx -y mcp-sqlite :memory:`）可正常完成 `stdio` 初始化，更符合現行實務使用狀況。

### 2. SQLite MCP 基準測試中的 `Metadata noise`（中繼資料噪訊）指什麼？
`jparkerweb/mcp-sqlite` 的全部 `8` 個工具皆包含一段 MCP 2025 `execution: {"taskSupport": "forbidden"}` 區塊，合計消耗 `72` tokens（佔整座 `962`-token 伺服器的 `7.5%`），但對模型呼叫 SQLite 並未提供任何必要的參數資訊。

### 3. `mcp-sqlite` 僅 962 Token，使用 `mcp-diet` 折疊值得嗎？
單獨運作（`962 → 387` tokens，降幅 `59.8%`）時每輪可省 `575` tokens 並獲得防止無界 `read_records` 的 `>16KB` 截斷安全護欄；當 `sqlite` 與更龐大的資料庫、瀏覽器或 SaaS 伺服器共用同一個 `387`-token 微核心時，投資報酬率會進一步大幅放大。

### 4. 為了壓低第二層 Token，應該優先使用 `read_records` 還是 `query`？
簡單的條件分頁查詢建議使用明確指定 `limit` 與 `offset` 的 `read_records`；凡是需要進行欄位投影（排除大型 `TEXT` 或 JSON 欄位）或先跑 `COUNT(*)` / `length()` 預檢時，請改用 `query`。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 基準評測](./postgresql.md)
- [MySQL MCP 基準評測](./mysql.md)
- [MongoDB MCP 基準評測](./mongodb.md)
