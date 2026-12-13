# MongoDB MCP（`mongodb-js/mongodb-mcp-server`）Token 消耗實查評測：34,827 Token 的深層巢狀 AST 黑洞

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [簡體中文](../../zh-CN/tools/mongodb.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

在分類 3 的全部 7 款資料庫 MCP 伺服器中，官方 [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)（`mongodb-mcp-server@3.5.0`）的體量完全屬於另一個量級。完整目錄註冊 **49 個工具**，每輪消耗 **`34,827` raw tokens**——單工具平均高達 **`711` tokens**，是 [PostgreSQL MCP](./postgresql.md)（`161` tok/工具）或 [Redis MCP](./redis.md)（`154` tok/工具）單工具體積的 **4 倍以上**，幾乎相當於整座 [BigQuery MCP](./bigquery.md)（`1,964` tok）的 **20 倍**。

檢視由 `@modelcontextprotocol/server` 序列化的原始 JSON Schema，就能明白為何單純修剪文件字串幾乎無濟於事：**整座伺服器有 `91.0%`（`34,827` 中的 `31,700` tokens）直接嵌在 `inputSchema` 裡**，而非 `description`。即使執行完 `minify_tool_schema()`，MongoDB 仍高達 **`16,233` tokens/輪**——比多數完整的多伺服器堆疊還龐大。唯有透過 `hardfence mcp-diet` 進行完整第一層延遲探索折疊，才能將目錄壓縮至 **`387` tokens/輪（降幅 `98.9%`）**。

---

## 基準數據與數據來源邊界

| 指標項目 | 實查 / 擷取數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | `npm mongodb-mcp-server@3.5.0` 經 `McpServer.listTools()` 取得完整 `AllTools` 目錄 |
| **數據來源** | **公開倉庫實查估算** | 擷取自 [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)（Commit `e4e0374936e6a3f087a88993513828a758cb71f4`） |
| **註冊工具數** | **49 個** *（無 Atlas 憑證時預設 27 個核心工具）* | 完整 MongoDB + Atlas + Atlas Local + Assistant（`49` 已突破 Cursor 的 `40` 工具上限） |
| **原始 `tools/list` 開銷** | **34,827 tok/輪** | `description` 僅 `2,228` tok + **`inputSchema` 高達 `31,700` tok（91.0%）**（平均 `711` tok/工具） |
| **Schema 精簡後體積** | **16,233 tok/輪** | 經 `minify_tool_schema()` 降 `-53.4%`，受 `oneOf`/`anyOf` AST 影響仍超過 `16k` tokens |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **節省 98.9%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 單一工具 `atlas-streams-build` 即佔 `5,495` tokens |

執行時期設定備註：若未設定 Atlas API 憑證，`mongodb-mcp-server` 預設僅註冊 `27` 個核心 MongoDB 工具；啟用完整的 Atlas + Atlas Local + Assistant 工具集後，目錄會擴張至 `49` 個工具（`34,827` tokens），並突破 Cursor 的 40 工具上限。

---

## 第一層拆解：89 個屬性的串流巨型工具與深層查詢 AST

在 `mongodb-mcp-server` 中，僅前六個工具就佔去整個目錄超過 **64%（`34,827` 中的 `22,313` tokens）**：

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5,495** | 2,180 | 描述 `197` / Schema `5,279` | **89 個巢狀屬性**、**15 組列舉（62 個值）**、5 組 `anyOf` 多雲端連線 Schema（Kafka、Cluster、S3、Https、AWSKinesisDataStreams、Databricks OAuth） |
| `export` | **3,590** | 954 | 描述 `19` / Schema `3,556` | `oneOf` `exportTarget` 內嵌完整的 `find` + `aggregate` 管線 + `$vectorSearch` AST（JSON 巢狀深度 `21`，邏輯深度 `11`） |
| `explain` | **3,578** | 1,017 | 描述 `56` / Schema `3,507` | `oneOf` `method` 內嵌完整 `find` + `aggregate` + `count` + `$vectorSearch` AST（`35` 個屬性，JSON 巢狀深度 `21`） |
| `atlas-streams-manage` | **3,440** | 1,820 | 描述 `107` / Schema `3,314` | **79 個屬性**、**11 組列舉（45 個值）**、5 組 `anyOf` 區塊涵蓋生命週期、自動擴縮、檢查點與 DLQ |
| `create-index` | **3,311** | 941 | 描述 `9` / Schema `3,285` | **27 個屬性**、`4` 組列舉（`11` 個值）、`oneOf` 分支涵蓋傳統與 Atlas Search / Vector Search 索引定義（深度 `14`） |
| `aggregate` | **2,899** | 595 | 描述 `13` / Schema `2,869` | `22` 個屬性、完整 `$vectorSearch` + `$search` 階段聯集（深度 `14`） |

檢視這些數字可整理出三項生產環境工程實情：
1. **`34,827` Token 下 Prompt 快取極為脆弱**：即使只搭配小規模開發工具棧（例如 [PostgreSQL MCP](./postgresql.md)、[Redis MCP](./redis.md) 與 GitHub），任何 5 分鐘 TTL 過期、子代理產生或 MCP 重新連線都會引發龐大的快取失效——且在 `49`-tool 目錄中，注意力稀釋更容易導致 `aggregate` 與 `create-index` 出現參數幻覺。
2. **光靠靜態精簡救不了 MongoDB**：即使剝除所有冗餘描述（剩 `16,233` tokens），MongoDB 的 `oneOf`/`anyOf` Zod-to-JSON-Schema 聯集體積仍將近整個 5 伺服器影音工作站基準（`193` 個工具 = `99,331` → `387` tok/輪，降幅 `99.6%`）的一半。逐輪延遲折疊是必要條件。
3. **折疊前先裁剪工具依然有效**：若團隊從不使用 Atlas Streams 或 Atlas 叢集佈建，停用這些工具集可先將曝光面從 `49` 縮減為 `27` 個核心工具，再將剩餘的 `find`/`aggregate`/`explain` AST 一併折疊至 `387` tokens。

---

## 第二層拆解：無投影 BSON 文件與 `explain` 執行樹

即便部分 Schema 已內建 `responseBytesLimit`，MongoDB 的無結構彈性仍在 **第二層（`tools/call`）** 埋下四個危險陷阱：

1. **未帶投影的 `find` 與 `aggregate` 文件**：正式環境 MongoDB 文件常夾帶巢狀陣列、稽核日誌、Stripe Webhook 或向量嵌入。呼叫 `find` 若未明確指定 `projection` 與緊縮的 `limit`，每筆符合條件的紀錄都會回傳數 KB 的 EJSON 文件。
2. **多型集合的 `collection-schema` 抽樣**：對結構異質的集合以過大的 `sampleSize` 執行 `collection-schema`，會生成跨越數十個選填子欄位的龐大巢狀型別樹。
3. **`explain` 啟用冗長執行統計**：要求 `explain` 回傳 `allPlansExecution` 詳細層級時，會一併輸出完整勝出計畫與被淘汰候選計畫樹、索引邊界與執行階段統計。
4. **誤用 `export` 回吐龐大負載**：將大型查詢匯出直接串流回模型上下文而非限制於檔案或 `responseBytesLimit` 上限，會迅速衝破 `16KB–50KB`。

### MongoDB 實務防膨脹檢查清單
- **務必傳入 `projection`、`limit` 與 `responseBytesLimit`**：將 `find` 與 `aggregate`（`$project`、`$limit`）限定在真正需要的欄位。
- **將 `collection-schema` 的 `sampleSize` 維持在較小數值**：先抽樣 `10–25` 筆文件，有需要再檢視邊緣紀錄。
- **`explain` 預設使用 `queryPlanner` 或 `executionStats`**：僅在追查主動索引選擇退化時才啟用 `allPlansExecution`。
- **啟用第二層安全防護**：保持 `hardfence mcp-diet` 的 `>16KB` 截斷護欄作為硬性上限，或在大量遍歷重複 BSON 文件陣列時疊加 `Terse`。

---

## 6 套 MCP 省 Token 方案對比（MongoDB 堆疊視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 初始省約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 純 Claude 環境零本機代理 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始省 **70%–97%**（`--shrinkfit` >20k 字元） | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 處理深層 Zod `inputSchema` 隱藏 + 遠端 HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 繞過 40/128 工具上限 + TPA 投毒隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將 34k-tok 的 MongoDB 隔離出非資料庫工作區 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；JSON 陣列省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 無損去重重複的 BSON/EJSON 陣列 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | MongoDB 降 **98.9%**（`34,827 → 387`）；5 伺服器棧降 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | `<0.2ms` BM25 折疊 + `16KB` 截斷 + `token-autopsy` |

### 客觀架構取捨說明
- **Anthropic `defer_loading` / Tool Search** 在 Claude Code 與 Anthropic API 內可無額外程序地延遲載入 MongoDB 的 `49` 個 Schema，但無法沿用至 Cursor、Codex CLI 或 Antigravity，且不壓縮未投影的 `find`/`aggregate` 輸出。
- **Atlassian `mcp-compressor`** 可跨 `stdio` 與 Streamable HTTP/OAuth 將 `mongodb-mcp-server` 的 `31,700`-token `inputSchema` 巨牆收進 `get_tool_schema` + `invoke_tool`，但引入了編譯式 Rust/PyO3/napi-rs 依賴且不具離線工作階段帳單剖析功能。
- **`mcpproxy-go`** 以 BM25 索引全部 `49` 個工具，同時突破 Cursor 的 40 工具上限並套用 TPA 安全隔離，代價是需維護常駐 Go 背景常駐服務與 Web UI。
- **MetaMCP** 能把 MongoDB 隔離在專屬的 `"NoSQL-Ops"` Docker/Node.js 工作區內，讓日常寫碼工作階段支付 `0` MongoDB Tokens——但在該 `"NoSQL-Ops"` 工作區裡，若未搭配逐輪折疊，全數 `34,827` tokens 仍會在啟動時載入。
- **Terse**（`terse-mcp`）在 `find` 或 `aggregate` 回傳同質 MongoDB 文件陣列時表現極佳（`__terse_table__`），但單靠自己無法削減第 1 輪這 `34,827` tokens 的 Schema 稅。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 零外部依賴且經 AST 驗證零網路呼叫，能將 `mongodb-mcp-server` 從 `34,827` 壓低至 `387` tokens/輪（降幅 `98.9%`）。**誠實的架構短板**：`hardfence` 目前僅支援 `stdio`（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `3.11+`，且對超過 `16KB` 的回應執行帶分頁提示的硬性截斷，而非 Terse 式的無損結構化序列化。

---

## 60 秒本機自我稽核與設定建議

```bash
# 1. 量測 MongoDB 目前運行於 27 工具核心模式還是 49 工具完整 Atlas 模式
uvx hardfence mcp-audit

# 2. 檢查歷史工作階段中的 Prompt 快取未命中與第二層 BSON 負載暴衝
uvx hardfence autopsy --days 7
```

- **強制進行第一層折疊**：切勿將 `34,827` tokens（`49` 個工具）裸掛在 `.mcp.json`；務必透過 `hardfence mcp-diet`（`387` tok/輪）、`mcp-compressor`、`mcpproxy-go` 或 Claude `defer_loading` 折疊。
- **停用未用到的 Atlas 工具集 + 強制投影**：若不用 Atlas Streams 便直接裁掉，並在每次 `find`/`aggregate` 呼叫中強制要求 `projection` + `limit` + `responseBytesLimit`。

---

## 常見問題解答（FAQ）

### 1. 為何 `mongodb-mcp-server` 高達 34,827 Token——比 PostgreSQL 與 Redis 大這麼多？
不同於 [PostgreSQL MCP](./postgresql.md)（`1,286` tok）或主要受文件字串影響的 [Redis MCP](./redis.md)（`8,328` tok），`mongodb-mcp-server` 將 **`31,700` tokens（91.0%）塞進深層巢狀的 `inputSchema` AST**：光是 `atlas-streams-build` 就橫跨 `89` 個屬性與 `15` 組列舉佔用 `5,495` tokens，而 `export`（`3,590` tok）與 `explain`（`3,578` tok）則在 `oneOf` 分支內嵌了完整的 `find`/`aggregate`/`$vectorSearch` 聯集。

### 2. 光靠 Schema 精簡能解決 MongoDB MCP 的 Token 膨脹嗎？
無法。即使執行 `minify_tool_schema()` 剝除空白與描述，MongoDB 仍消耗 **`16,233` tokens/輪**（`49` 個工具）——依然突破 Cursor 的 40 工具上限，且是 `hardfence mcp-diet` `387`-token 折疊微核心的約 42 倍。

### 3. `mongodb-mcp-server` 總是會暴露 49 個工具嗎？
`49` 個工具（`34,827` tokens）是包含 Atlas、Atlas Local 與 Assistant 模組的完整 `AllTools` 目錄。若省略 Atlas API 憑證，預設會註冊 `27` 個核心 MongoDB 工具——但其中仍包含沉重的 `export`、`explain`、`create-index` 與 `aggregate` Schema，同樣極度需要折疊。

### 4. 如何防止 `find` 與 `aggregate` 灌爆上下文視窗？
在查詢中務必指定 `projection`（或 `$project`）、`limit`（或 `$limit`）與 `responseBytesLimit`，保持 `hardfence mcp-diet` 的 `16KB` 截斷護欄啟用，並在工作流程需要無損壓縮大型同質文件陣列時疊加 `Terse`。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 基準評測](./postgresql.md)
- [Redis MCP 基準評測](./redis.md)
- [Supabase MCP 基準評測](./supabase.md)
