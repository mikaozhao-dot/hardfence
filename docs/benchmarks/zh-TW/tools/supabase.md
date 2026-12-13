# Supabase MCP（`@supabase/mcp-server-supabase`）Token 消耗本機實測：7 大業務域、562 Token 教學與 12.6% 註解稅

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [簡體中文](../../zh-CN/tools/supabase.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

Supabase 官方 MCP 伺服器（`@supabase/mcp-server-supabase@latest`）遠不只是 Postgres SQL 包裝器。透過本機即時 `stdio` 探針實測可知，它一口氣暴露 **`37` 個工具，橫跨 7 個截然不同的維運領域**——組織／專案／計費、Postgres SQL／遷移、ClickHouse `query_logs`、GraphQL `search_docs`、Edge Functions、類 Git 資料庫分支（Branching）以及分析型 Notebook——第 1 輪即消耗 **`10,500` raw tokens**。

檢視探測取得的 `tools/list` JSON 可發現**三重疊加的第一層 Schema 膨脹源**：支援多儲存格的 `oneOf` Notebook 建構器（`create_notebook` 單一工具即佔 `1,414` tokens）、總計 `3,397` tokens 的龐大內嵌教學式文件字串（以 `search_docs` 的 `562`-token GraphQL 教學為首），以及分佈於全部 `37` 個工具、高達 **`1,319` tokens（`12.6%`）的 MCP `annotations` 中繼資料**。以 `hardfence mcp-diet` 折疊 `@supabase/mcp-server-supabase` 可將第 1 輪開銷從 **`10,500 → 387` tokens/輪（降幅 `96.3%`）**，同時搭配 `--features` 與 `--read-only` CLI 旗標可從源頭裁除未使用的領域。

---

## 基準數據與數據來源邊界

| 指標項目 | 本機實測數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `Supabase MCP (@supabase/mcp-server-supabase)` | 官方完整 7 領域 Supabase MCP 伺服器 |
| **數據來源** | **本機實測** | 本機 `stdio` 探針實測：`npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **註冊工具數** | **37 個** | 組織／專案／計費、Postgres SQL／遷移、`query_logs`、`search_docs`、Edge Functions、分支、Notebook |
| **原始 `tools/list` 開銷** | **10,500 tok/輪** | `description` `3,397` tok + `inputSchema` `4,967` tok + **`annotations` `1,319` tok（12.6%）**（平均 `284` tok/工具） |
| **Schema 精簡後體積** | **5,215 tok/輪** | 經 `minify_tool_schema()` 移除 `annotations` 與 GraphQL／Notebook 教學後降幅 `-50.3%` |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **節省 96.3%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 同時結合 1,414-tok `oneOf` Notebook AST、562-tok 內嵌教學與 12.6% `annotations` |

---

## 第一層拆解：橫跨 7 大維運領域的三重疊加膨脹因素

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1,414** | 1,156 | 描述 `200` / Schema `1,156` | **40 個屬性**、**7 組列舉（18 個值）**、`oneOf` 多儲存格 SQL / Markdown / Chart 區塊（邏輯深度 `8` / 原始 JSON 深度 `15`） |
| `query_logs` | **808** | 410 | 描述 `203` / Schema `549` | ClickHouse 統一記錄表結構文件 + 時間戳記／SQL 參數 |
| `run_notebook` | **712** | 185 | 描述 `479` / Schema `176` | **`479`-token** 規範多儲存格執行規則的說明式文件字串 |
| `search_docs` | **685** | 81 | 描述 `562` / Schema `66` | 圍繞單一 `graphql_query` 字串屬性塞入 **`562`-token** GraphQL Schema 教學（精簡後暴降 `88.2%`！） |
| `deploy_edge_function` | **560** | 269 | 描述 `141` / Schema `353` | 多檔案 `files[]` 上傳 Schema、`entrypoint_path`、`import_map_path` 與 `verify_jwt`（深度 `6`） |

本機實測浮現三個鮮明的技術重點：
1. **`search_docs` 與 `run_notebook` 屬於極端散文膨脹（光這兩條描述就佔 `1,041` tokens）。** `search_docs` 經精簡後從 `685 → 81` tokens，因為其中 `562` tokens 是一整段內聯 GraphQL 教學。
2. **`create_notebook` 則是純粹的 Schema 密度（`1,414 → 1,156` tokens）。** 即使經過靜態精簡，其 40 個屬性的 `oneOf` 儲存格陣列仍難以靠字元修剪縮減——就如同 [MongoDB MCP](./mongodb.md) 的 `oneOf` AST。
3. **光 `annotations` 每輪就課徵 `1,319` tokens（`12.6%`）的稅。** 橫跨 `37` 個工具的 `readOnlyHint`、`destructiveHint`、`idempotentHint` 與 `openWorldHint` 區塊所消耗的 Token，甚至比整座 [PostgreSQL MCP](./postgresql.md) 伺服器（`1,286` tok）還要高！當 Supabase 與 5 伺服器工作站基準共同掛載（`193` 個工具 = `99,331` → `387` tok/輪，降幅 `99.6%`），第一層折疊格外關鍵。

---

## 第二層拆解：ClickHouse 日誌、TypeScript `.d.ts` 生成與 Notebook 資料塊

即使將這 `37`-tool 目錄折疊至 `387` tokens，Supabase 的 **第二層（`tools/call` 回應）** 仍可能迅速撐爆上下文：

1. **`query_logs`（ClickHouse Edge / Auth / Postgres 日誌）**：執行 `query_logs` 時若未設緊縮的 `iso_timestamp_start` / `iso_timestamp_end` 邊界與小額 SQL `LIMIT`，會傾印包含 HTTP 標頭、User-Agent 與 Auth JWT 中繼資料的龐大 JSON 陣列。
2. **`generate_typescript_types`**：對擁有 60 張資料表的正式 Supabase 專案回傳完整資料庫 `.d.ts` 型別檔案，會將數萬位元組的生成 TypeScript 介面直接注入對話紀錄——並在後續每一輪重播。
3. **`list_tables`（`verbose` + 寬泛 `schemas`）與 `run_notebook`**：未過濾的 `list_tables` 會同時倒出 `public`、`auth` 與 `storage` 的完整欄位／約束定義，而 `run_notebook` 單一 JSON 資料塊最多可回傳 50 個儲存格輸出。

### Supabase 實務防膨脹檢查清單
- **先透過 `--features` 與 `--read-only` 原生裁剪領域**：若只執行 Postgres 查詢與查閱文件，啟動時傳入 `--features database,docs --read-only`，讓 Branching、Edge Functions 與 Notebooks 根本不註冊。
- **對 `query_logs` 加上嚴格邊界**：在 ClickHouse SQL 內傳入窄幅 `iso_timestamp_start` / `iso_timestamp_end` 時間窗與 `LIMIT 20`。
- **將 `list_tables` 過濾為 `schemas: ["public"]`**：除非正在除錯 RLS／驗證觸發程序，否則避免傾印 `auth` 與 `storage` 內部 Schema。
- **以 `16KB` 截斷或 `Terse` 保護第二層**：`hardfence mcp-diet` 會對 `>16KB` 輸出執行附分頁提示的截斷（避免整份 `.d.ts` 或 ClickHouse 日誌洪水摧毀工作階段），而 `Terse` 則可無損壓縮重複的 `query_logs` / `execute_sql` 資料列陣列。

---

## 6 套 MCP 省 Token 方案對比（Supabase 堆疊視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 初始省約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 純 Claude Supabase 工作流程零額外程序 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始省 **70%–97%**（`--shrinkfit` >20k 字元） | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 同時支援本機 `stdio` 與 Supabase 遠端 HTTP MCP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 37 工具 BM25 搜尋 + TPA 投毒隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將 `"Supabase Ops"` 與前端／設計工作區隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；表格式 JSON 省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 對 `query_logs` 與 SQL 資料列無損 `__terse_table__` 壓縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | Supabase 降 **96.3%**（`10,500 → 387`）；5 伺服器棧降 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | `<0.2ms` BM25 折疊 + `16KB` 傾印上限 + `token-autopsy` |

### 客觀架構取捨說明
- **Anthropic `defer_loading` / Tool Search** 在 Claude Code 與 Messages API 內無需本機中介層即可延遲非核心 Supabase 工具，但無法帶到 Cursor、Codex CLI 或 Antigravity，也無法限制 `query_logs` / `generate_typescript_types` 第二層負載。
- **Atlassian `mcp-compressor`** 能乾淨壓縮 `search_docs` 與 `run_notebook` 散文，並支援遠端 Streamable HTTP/OAuth（若連線至 Supabase 託管的 HTTP MCP 而非本機 `stdio` 特別便利），代價是需編譯式 Rust/PyO3 依賴且無離線工作階段帳單剖析。
- **`mcpproxy-go`** 將 BM25 延遲探索與工具投毒攻擊（TPA）隔離結合於本機與 HTTP 伺服器，但維護常駐 Go 背景常駐服務對單人全端開發者略顯繁重。
- **MetaMCP** 讓 Supabase 乾淨隔離於 `"Backend-DB"` Docker/Node.js 工作區內，讓 UI／文案任務支付 `0` Supabase Tokens，不過進入該工作區後這 `37` 個工具仍會在初始載入，除非再搭配逐輪折疊。
- **Terse**（`terse-mcp`）透過無損 `__terse_table__` 編碼處理第二層（`query_logs` 與 `execute_sql` 資料列陣列），若未疊加於第一層折疊代理後方則會完整保留 `10,500`-token `tools/list` Schema。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 零外部依賴且經 AST 驗證零網路呼叫，將全部 `37` 個 Supabase 工具折疊至 `387` tokens/輪（降幅 `96.3%`）。**誠實的架構短板**：`hardfence` 目前僅支援 `stdio`（無 Web GUI，不支援遠端 Streamable HTTP 或託管 Supabase MCP 端點的 OAuth 代理）、硬性要求 Python `3.11+`，且對超過 `16KB` 的輸出執行硬性截斷護欄而非 Terse 式的無損結構化序列化。

---

## 60 秒本機自我稽核與設定建議

```bash
# 1. 離線量測現有 Supabase 與伴隨 MCP 的 Schema 體積（0 網路呼叫）
uvx hardfence mcp-audit

# 2. 檢查究竟是 ClickHouse query_logs 還是 Schema 前綴主導工作階段帳單
uvx hardfence autopsy --days 7
```

- **先裁剪再折疊**：在 `@supabase/mcp-server-supabase` 傳入 `--features database,docs`（或所需子集），再透過 `hardfence mcp-diet`（`387` tok/輪）或 `mcp-compressor` 折疊，讓剩餘 Schema 與 `annotations` 最多再降 `96.3%`。
- **防護 `query_logs` 與 `generate_typescript_types`**：務必限制日誌的 `iso_timestamp_start`/`end` + `LIMIT`，並仰賴 `mcp-diet` 的 `16KB` 上限（或 `Terse`）來控制大型結果集。

---

## 常見問題解答（FAQ）

### 1. 為何 `@supabase/mcp-server-supabase` 佔用 10,500 Token——是 `postgres-mcp` 的 8 倍？
[PostgreSQL MCP](./postgresql.md)（`1,286` tok）僅暴露 `8` 個專注的 DBA 工具，而 Supabase 暴露 **`37` 個工具橫跨 7 大維運領域**，其中包括 `1,414`-token 的 `create_notebook` AST、`3,397` tokens 的說明式文件字串（如 `search_docs` 的 `562`-token GraphQL 教學），以及 `1,319` tokens（`12.6%`）的 MCP `annotations`。

### 2. 不安裝任何代理能減少 Supabase MCP 的 Token 嗎？
可以減少一部分：傳入 Supabase 原生的 `--features` 旗標（如 `--features database,docs`）與 `--read-only` 能直接移除 Notebooks、Branching 與 Edge Functions 等未使用領域。即便如此，將剩餘工具搭配 `hardfence mcp-diet`（`387` tok/輪）或 `defer_loading` 仍能徹底消除 `annotations` 與 `search_docs` 的開銷。

### 3. `mcp-diet` 能搭配 Supabase 託管的遠端 MCP 端點使用嗎？
`hardfence mcp-diet` 目前僅支援 `stdio` 傳輸（例如 `npx -y @supabase/mcp-server-supabase`）。若你改為連接遠端 Streamable HTTP/OAuth 端點而非本機 `stdio`，請改用 **Atlassian `mcp-compressor`** 或 **`mcpproxy-go`**。

### 4. Supabase MCP 中最大的第二層 Token 陷阱是什麼？
未設 `iso_timestamp_start`/`end` 與 `LIMIT` 的無界 `query_logs` ClickHouse 查詢，以及 `generate_typescript_types` 直接將多張資料表的整份 `.d.ts` 檔案傾印進對話歷史。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 基準評測](./postgresql.md)
- [Redis MCP 基準評測](./redis.md)
- [MongoDB MCP 基準評測](./mongodb.md)
