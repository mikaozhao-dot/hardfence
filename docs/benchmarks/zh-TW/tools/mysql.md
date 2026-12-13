# MySQL MCP（`benborla/mcp-server-mysql`）Token 消耗實查評測：為何極簡單工具獨立折疊反呈 `-402.6%` 負收益？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [簡體中文](../../zh-CN/tools/mysql.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

多數 MCP Token 基準測試都聚焦於動輒 50 或 100 個工具的龐大企業套件，而 [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) 恰好揭示了一個截然相反的工程教訓：**當上游 MCP 伺服器本身已極度精簡時，單獨為它套上一層 Schema 折疊代理反而會增加整體 Token 開銷。**

直接從原始碼定義（`index.ts` 第 51–180 行）擷取量測可知，`benborla/mcp-server-mysql` 僅暴露 **1 個工具**（`mysql_query`），每輪原始消耗僅 **`77` raw tokens**。由於 `hardfence mcp-diet` 的固定微核心（`mcp_discover` + `mcp_invoke`）本身佔用 `387` tokens，因此**單獨折疊 `mysql` 反而會讓每輪淨增 `+310` tokens（降幅 `-402.6%`）**。誠實的工程評測必須明確點出負投資報酬率（負 ROI）的邊界情況——極簡單工具伺服器不應獨立折疊，只有在併入多伺服器捆綁包，或改用像 `googleapis/mcp-toolbox`（`mysql.yaml`，11 個強型別工具）這類較大型目錄時，折疊才具備實質收益。

---

## 基準數據與數據來源邊界

| 指標項目 | 實查 / 擷取數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `MySQL MCP (benborla/mcp-server-mysql)` | 單工具唯讀 SQL 執行伺服器（`index.ts:51-180`） |
| **數據來源** | **公開倉庫實查估算** | 擷取自 [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql)（Commit `b9c714e182422b9f18437242b80cf003adf1c7ea`） |
| **註冊工具數** | **1 個** | `mysql_query`（僅含 `sql` 字串參數） |
| **原始 `tools/list` 開銷** | **77 tok/輪** | `description` 佔 `22` tok，`inputSchema` 佔 `38` tok（單工具平均 `77` tok） |
| **Schema 精簡後體積** | **77 tok/輪** | 變動 `0%`（結構已達極簡） |
| **獨立套用 `hardfence mcp-diet`** | **387 tok/輪** | **-402.6%（單獨封裝反增 `+310` tok 額外負擔！）** |
| **膨脹診斷標籤** | `Compact`（精簡型） | 獨立折疊負收益邊界案例；真正風險在第二層 SQL 查詢結果 |

---

## 第一層拆解：為何 77 Token 是折疊代理的損益兩平分水嶺？

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | 描述 `22` / Schema `38` | 僅定義 1 個必填 `sql` 字串屬性（深度 `3`、`1` 個屬性、`0` 個列舉） |

每一套第一層 Schema 折疊代理都帶有固定微核心開銷（`mcp-diet` 為 `387` tokens，`mcp-compressor` 與 `mcpproxy-go` 同樣具有元工具包裝體積），這劃出了一條明確的數學分界線：
- **僅單獨運行 `benborla/mcp-server-mysql`**：原始直連僅需 `77` tokens/輪，單獨包進 `mcp-diet` 卻會變成 `387` tokens/輪——**每輪淨虧損 `310` tokens（`-402.6%`）**，還多出一次 `mcp_discover` 呼叫來回。**千萬不要對 1 工具 `77` Token 的極簡伺服器單獨啟用折疊。**
- **併入多伺服器 `.mcp.json` 堆疊**：當工作區同時掛載重型伺服器——例如 [MongoDB MCP](./mongodb.md)（`34,827` tok）、[Supabase MCP](./supabase.md)（`10,500` tok）、[Redis MCP](./redis.md)（`8,328` tok）或 5 伺服器工作站棧（`193` 個工具 = `99,331` → `387` tok/輪，降幅 `99.6%`）——那 `387` Token 的微核心成本已由高耗能鄰居吸收。此時將 `mysql_query` 納入同一個 BM25 索引中，邊際第一層開銷為 **`0`**，在未使用 MySQL 的對話輪次還能順勢省下 `77` tokens。
- **留意替代 11 工具版本的體積差異**：相較之下，`googleapis/mcp-toolbox` 提供的 `mysql.yaml` 定義了 `11` 個強型別 MySQL 工具（如 `execute_sql`、`list_tables` 等），其第一層體積落在四位數區間，在混合 GCP／資料庫環境中折疊即可產生正收益。

---

## 第二層拆解：極簡 MySQL MCP 真正燒錢的地方在 `tools/call`

由於 `benborla/mcp-server-mysql` 將所有結構探勘與資料讀取都集中到單一泛用工具 `mysql_query`（Schema 中沒有獨立的 `list_tables`、`describe_table` 或必填 `limit` 參數），**實務上 `100%` 的 Token 浪費都發生在第二層（`tools/call`）**：

1. **無限制的 `SELECT *` 查詢**：因為 `inputSchema` 未強制 `limit` 欄位，代理程式在探索除錯階段常直接執行 `SELECT * FROM orders` 或 `SELECT * FROM users`，將數百列寬表 JSON 物件全數灌入對話紀錄。
2. **冗長的 `INFORMATION_SCHEMA.COLUMNS` 傾印**：由於缺乏精簡的 `describe_table` 工具（不像 [PostgreSQL MCP](./postgresql.md) 的 `get_object_details` 或 [SQLite MCP](./sqlite.md) 的 `get_table_schema`），模型常執行 `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...`，連帶回傳 `PRIVILEGES`、`CHARACTER_SET_NAME`、`COLLATION_NAME`、`EXTRA`、`GENERATION_EXPRESSION` 等數十個冗餘中繼欄位。
3. **重複的 JSON 資料列鍵名**：以 JSON 物件陣列回傳 50 筆 MySQL 資料列時，每個欄位名稱都會在純文字裡重複出現 50 次，並於後續每輪對話反覆重播。

### MySQL 實務防膨脹檢查清單
- **明確投影 `INFORMATION_SCHEMA` 欄位**：透過專案規範要求代理程式查詢結構時僅取 `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY`，禁止對 `INFORMATION_SCHEMA.COLUMNS` 使用 `SELECT *`。
- **強制搭配 `LIMIT` 與欄位清單**：要求探索性 `mysql_query` 呼叫必須指定欄位名稱與 `LIMIT 20`（或先跑 `COUNT(*)`）。
- **即使不做第一層折疊也要守住第二層**：若 `mysql` 位於多伺服器 `mcp-diet` 套件內，`hardfence` 的 `>16KB` 截斷護欄可防止失控的 `SELECT *` 傾印污染工作階段；若常在單機拉取 50KB 以內的大量重複資料列且不能截斷，建議疊加 `Terse`（`__terse_table__`）進行無損鍵名去重。

---

## 6 套 MCP 省 Token 方案對比（MySQL 工作流程視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 大目錄初始省約 **85%**（77 tok 無需延遲） | 內建（`defer_loading: true`），0 額外程序 | 讓 `mysql_query` 常駐，僅延遲載入重型伴隨伺服器 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 大目錄省 **70%–97%**（`--shrinkfit` >20k 字元） | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 適合多伺服器或 HTTP/OAuth 混合環境 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 多伺服器混掛時大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 混裝社群 MCP 時提供 TPA 投毒隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將純 SQL 設定檔與大型重型工具集隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；資料列陣列省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | **`mysql_query` 單掛最高投資報酬率**，無損壓縮寬表資料列 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | **獨立掛載 -402.6%**（`77 → 387`）；5 伺服器堆疊 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | `mcp-audit` 主動警示微型伺服器 + `16KB` 傾印上限 |

### 客觀架構取捨說明
- **為何純 MySQL 場景由 `Terse` 勝出**：由於 `benborla/mcp-server-mysql` 幾乎沒有第一層膨脹（僅 `77` tokens），**Terse**（`terse-mcp`）是比較矩陣中唯一能在純 MySQL 工作階段單獨創造正收益的工具——它透過 `__terse_table__` 無損去重 `mysql_query` 的重複欄位鍵名，而不會額外加上 `387`-token 的第一層代理外殼。
- **Anthropic `defer_loading` / Tool Search** 最適合讓 `mysql_query` 維持未延遲載入，同時延遲同機較龐大的伴隨伺服器；但它綁定於 Claude Code 與 Anthropic API。
- **Atlassian `mcp-compressor` 與 `mcpproxy-go`** 同樣受限於單伺服器損益兩平物理限制：僅在與其他重型 `stdio` 或遠端 HTTP/OAuth 伺服器並行時才將 `mysql` 納入折疊。
- **MetaMCP** 允許在 Docker/Node.js 中切出極簡的 `"SQL-Only"` 工作區，但若僅為了一個 MySQL 伺服器維護 Docker 與資料庫底座則過於沉重。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 內建的離線 `mcp-audit` 會直接提醒使用者哪些伺服器小於 `387` tokens、不應單獨折疊。**誠實的架構短板**：`mcp-diet` 目前僅支援 `stdio`（無 Web UI，也無遠端 Streamable HTTP 或 OAuth 代理）、需要 Python `3.11+`、單獨包覆 `mysql` 會增加 `+310` tokens，且超長結果採用 `>16KB` 截斷上限而非 Terse 式無損資料表編碼。

---

## 60 秒本機自我稽核與設定建議

先釐清你的 MySQL 伺服器是獨立運行，還是藏在多伺服器瓶頸之中：

```bash
# 1. 離線檢視設定檔中每個 MCP 伺服器的 Schema 體積（0 網路呼叫）
uvx hardfence mcp-audit

# 2. 檢查 SELECT * 第二層回應是否正在推高 MySQL 工作階段費用
uvx hardfence autopsy --days 7
```

- **若 `benborla/mcp-server-mysql` 是你唯一的 MCP（`77` tokens）**：第一層保持直連不折疊；若常拉取大量重複結構的資料列陣列，可單獨在前端串接 **Terse**（`terse-mcp`）。
- **若 `mysql` 與重型伺服器共同掛載**（例如 [Redis MCP](./redis.md)、[MongoDB MCP](./mongodb.md) 或 [BigQuery MCP](./bigquery.md)）：將它一併納入單一 `hardfence mcp-diet` 捆綁包，只需支付總計 `387` tokens 而非 `Σ(所有伺服器) + 77`，同時獲得防止意外 `SELECT *` 洪水的 `16KB` 截斷保護。

---

## 常見問題解答（FAQ）

### 1. 為何 `hardfence mcp-diet` 在 `benborla/mcp-server-mysql` 上會回報 `-402.6%` 的負縮減率？
因為 `benborla/mcp-server-mysql` 僅暴露單一 `mysql_query` 工具、原始體積只有 `77` tokens，而 `mcp-diet` 的 `mcp_discover` + `mcp_invoke` 微核心固定佔用 `387` tokens。單獨封裝一個 `77`-token 的伺服器會讓每輪多出 `310` tokens（`-402.6%`）。只有當 `mysql` 與其他更重型的 MCP 伺服器共用這組 `387`-token 微核心時，才會產生淨節省。

### 2. 是否所有 MySQL MCP 伺服器都只有約 77 Token？
不是。`benborla/mcp-server-mysql` 是刻意設計的極簡單工具包裝器。其他實作——例如 `googleapis/mcp-toolbox` 內的 `mysql.yaml`——定義了 `11` 個強型別工具（`execute_sql`、`list_tables` 等），其 Schema 體積更接近 [PostgreSQL MCP](./postgresql.md)（`1,286` tok）或 [BigQuery MCP](./bigquery.md)（`1,964` tok）。

### 3. 單獨運行 `benborla/mcp-server-mysql` 時，哪款省 Token 工具真正有幫助？
**Terse**（`inth3shadows/terse`）。因為在單工具 SQL 伺服器中，`100%` 的 Token 膨脹都發生在第二層（`tools/call` 資料列陣列與 `INFORMATION_SCHEMA` 輸出），而非第一層（`tools/list`）。

### 4. 如何避免代理程式透過 `mysql_query` 傾印整張 MySQL 資料表？
在代理指示中強制要求 `LIMIT` 與明確欄位投影、禁止對 `INFORMATION_SCHEMA.COLUMNS` 執行 `SELECT *`，並在多伺服器環境啟用 `>16KB` 截斷護欄（`hardfence mcp-diet`）或 `mcp-compressor --shrinkfit` 作為硬性斷路器。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 基準評測](./postgresql.md)
- [SQLite MCP 基準評測](./sqlite.md)
- [BigQuery MCP 基準評測](./bigquery.md)
