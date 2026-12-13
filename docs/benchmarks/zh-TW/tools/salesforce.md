# Salesforce MCP（`@tsmztech/mcp-server-salesforce`）Token 消耗評測：7,351 tok/輪與企業級 SObject 爆倉拆解

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [簡體中文](../../zh-CN/tools/salesforce.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

透過 `@tsmztech/mcp-server-salesforce` 將 AI 代理連接到 Salesforce 後，RevOps 工程師與 Apex 開發人員便能直接從 Claude Code、Cursor、Codex CLI 或 Antigravity 查詢自訂物件、執行 SOQL / SOSL 檢索、管理自訂欄位與權限、部署 Apex 觸發程序並讀取除錯日誌。

在本機實測中，這座包含 **15 個工具** 的伺服器每輪固定消耗 **7,351 tok/輪**（平均每個工具 **490 tok**），第一層體積屬於中等規模。然而，一旦進入真實企業級 Salesforce Org，它在 **第二層（`tools/call` 回傳體）** 極易引發毀滅性上下文爆倉——包含 300–800+ 個自訂欄位的 `describe` 全量字典、缺乏 `limit` 上限的 SOSL 全域搜尋，以及數 MB 等級的 Apex 除錯日誌。

---

## 數據來源與核心指標邊界

| 評估維度 | 數值 / 結論 | 口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | 本機工作站 `stdio` 探針直接擷取 `tools/list`（`mcp_probe.probe_server`） |
| **實測目標與指令** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **註冊工具數量** | **15 個** | 涵蓋 SObject 中繼資料、SOQL / SOSL、DML、欄位權限 DDL、Apex 與除錯日誌 |
| **原始 Schema 開銷（第 1 輪）** | **7,351 tok/輪** | 依 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 確定性計算 |
| **單工具平均體積** | **490 tok/工具** | 頂層描述文本（`48.9%`）與 `inputSchema` 幾乎各佔一半 |
| **深度精簡後 Schema 體積** | **3,685 tok/輪** | 裁去內嵌 JSON 範例與教學說明後下降 **49.9%** |
| **折疊後開銷（`hardfence mcp-diet`）** | **387 tok/輪** | 降幅 **94.7%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 頂層描述 `3,593` tok；含 `15` 組列舉（`72` 值）；最大深度 `7` |

---

## 第一層帳單拆解：內嵌 SOQL/SOSL 教學與 17 項欄位型別列舉

剖析本機擷取的 15 個工具（合計 91 個參數屬性，其中 7 個工具附帶 `annotations` 中繼資料），可以看見兩股主要的膨脹驅動力：

1. **將 JSON 範例與 SOQL / SOSL 教學直接塞進描述（3,593 tok，佔比 48.9%）：** 五個核心工具在頂層 `description` 內嵌了長達數段的使用手冊與 JSON 範例，包含 `salesforce_aggregate_query`（1,989 字元）、`salesforce_manage_debug_logs`（1,471 字元含 JSON 範例）、`salesforce_execute_anonymous`（1,263 字元）、`salesforce_query_records`（1,121 字元）與 `salesforce_search_all`（1,076 字元含 SOSL JSON 範例）。
2. **管理員 DDL 列舉與 7 層 SOSL 結構樹（`inputSchema` 佔 3,199 tok）：** `salesforce_manage_field`（**799 原始 / 673 精簡 tok**）塞入 20 個屬性與一組 **17 項 Salesforce 欄位 `type` 列舉**（涵蓋 `Checkbox`、`Currency`、`Date`、`Picklist`、`Lookup`、`MasterDetail` 等）外加 `deleteConstraint` 列舉，因此純文本精簡僅能縮水 `15.8%`；而 `salesforce_search_all` 則深達 **JSON 第 7 層**（`objects.items.properties.fields.items.type`）並帶有 7 項 `withClauses.type` 列舉。

### `@tsmztech/mcp-server-salesforce` 體積最高的 5 個工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | 1,989 字元 SOQL `GROUP BY` 聚合語法教學與內嵌範例 |
| 2 | `salesforce_search_all` | **836** | 406 | 1,076 字元 SOSL JSON 範例 + 7 層巢狀 `objects`/`withClauses` 結構 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 個屬性 + **17 項** Salesforce DDL 欄位 `type` 列舉 + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | 1,471 字元說明與使用者 / 日誌層級擷取 JSON 範例 |
| 5 | `salesforce_query_records` | **536** | 214 | 1,121 字元 SOQL 查詢指南與 `fields`/`whereClause`/`orderBy` 規則 |

靜態精簡剝除內嵌教學後，可將體積由 `7,351 → 3,685` tok（`-49.9%`）；再透過 `hardfence mcp-diet` 按需折疊，無論搭配多少伺服器，整套 15 個工具的固定前綴一律降至 **387 tok/輪（`-94.7%`）**。

---

## 第二層隱患：800 欄位 SObject 字典、無 `limit` 搜尋與 MB 級 Apex 日誌

在真實企業的 Salesforce 環境中，**第二層（`tools/call` 回傳體）** 才是瞬間打穿預算的真正元凶：

1. **超寬 SObject 字典傾瀉（`salesforce_describe_object`、`salesforce_search_objects`）：** 成熟的 `Account`、`Opportunity` 或 `Contact` 物件往往累積 **300–800+ 個自訂欄位**。呼叫一次 `salesforce_describe_object` 會將所有欄位中繼資料字典——包含每個下拉選項陣列、公式旗標與關聯名稱——在單一數十 KB 的 JSON 回應中全數吐出。
2. **`salesforce_search_all` 缺乏 `limit` 且 Apex 日誌動輒數 MB：** 檢驗實測 Schema 可確認 **`salesforce_search_all` 沒有頂層 `limit` 參數**；而 `salesforce_manage_debug_logs` 一旦傳入 `includeBody=true`，便會把數 MB 的原始 Apex 執行追蹤直接灌進模型上下文。
3. **未裁剪欄位的 SOQL 紀錄陣列（`salesforce_query_records`）：** 查詢大範圍紀錄時若漏掉最小 `fields` 投影，大量重複的巢狀 JSON 屬性會在後續每一輪不斷重播。

### Salesforce MCP 實務操作守則

- **先聚合統計再查明細：** 優先執行 `salesforce_aggregate_query`（`COUNT()`、`SUM()` 與分組統計），再以 `salesforce_query_records` 搭配嚴格的 `fields` 投影與較小的 `limit` 擷取明細。
- **除錯日誌先設 `includeBody=false`：** 先以 `includeBody=false` 列出日誌 ID 摘要，鎖定目標 `logId` 後再於 `16KB` 截斷護欄下讀取。
- **防護 `salesforce_describe_object`：** 預期 `Account` / `Opportunity` 會產生巨型輸出，務必仰賴 `16KB` 回傳上限（或針對重複 SOQL 紀錄列疊加 `Terse` 結構化壓縮）。

---

## 6 款主流 MCP 省 Token 方案全景對比

在標準多伺服器工作站基準下（5 項常駐共 **193 個工具 = 99,331 tok/輪**，折疊後降至 **387 tok/輪**，降幅 **99.6%**），或是將 Salesforce 與開發、資料庫 MCP 協同掛載時，6 款真實方案的定位與取捨如下：

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外本機代理** | 僅限 Anthropic API 與 Claude Code | 綁定 Claude 生態，不管 800 欄位 `describe` 大回傳 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心壓縮代理 + 可選 `--shrinkfit` | 第一層 + 可選超長回收 | 省 **70%–97%** Schema | Rust 核心 + Python / TS / Rust CLI | 通用（支援 `stdio` / HTTP / OAuth） | 含編譯態相依套件，無離線工作階段帳單剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 守護程序 + BM25 + TPA 防投毒 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 常駐守護程序較重，不壓縮 SOQL 紀錄重複鍵 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker / Node.js 閘道 + Workspace 隔離 | 工作區級實體隔離 | 取決於人工拆分粒度 | Docker + Node.js + 資料庫 + Web GUI | 通用（集中分發） | 啟用的工作區內部不會自動按輪折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | `__terse_dict__` / `__terse_table__` 無損壓縮 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 實測 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 用戶端） | **不折疊初始 Schema**，單獨使用仍每輪消耗 `7,351` tok |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層為主 + 超長保護 + 稽核 | Salesforce 7,351 → **387** tok/輪（**-94.7%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用（標準 `stdio` 用戶端） | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），`>16KB` 採硬截斷而非無損重編碼 |

### 各方案取捨與 `hardfence` 誠實短板

1. **Anthropic Tool Search（`defer_loading`）：** 在純 Claude Code 環境中將 `salesforce_manage_field` 與 Apex 工具設為延遲載入，可零代理節省約 85%。*取捨：* 綁定 Anthropic API / Claude Code，無法跨至 Cursor 或 Codex CLI，也不壓縮 800 欄位的 `describe` 傾倒。
2. **Atlassian Labs `mcp-compressor`：** 能乾淨精簡 Salesforce 的內嵌 SOQL / SOSL 教學，並在 `salesforce_describe_object` 溢位時以 `--shrinkfit`（>20,000 字元）進行可恢復截斷。*取捨：* 仰賴編譯態原生套件，且欠缺離線工作階段計費剖析。
3. **`mcpproxy-go`：** 對於需將 Salesforce 與第三方社群 MCP 混用的企業 RevOps 團隊而言，其 **TPA 防投毒隔離** 與 SARIF 安全掃描相當實用。*取捨：* 守護程序維運較重，且不提供 SOQL 查詢列的第二層無損 JSON 壓縮。
4. **MetaMCP：** 適合透過 Web GUI 命名空間將「Salesforce 營運」與「前後端開發」徹底隔開，寫程式時不用扛著 7,351 CRM tokens。*取捨：* 需部署 Docker / Node.js 與資料庫，且在啟用的工作區內部不會做逐輪折疊。
5. **Terse：** 精準命中 Salesforce **第二層** 重複痛點——無論是 `salesforce_describe_object` 裡數百個相同結構的欄位定義，還是 `salesforce_query_records` 的紀錄物件陣列，Terse 都能透過 `__terse_table__` 無損去重；唯獨須疊加在第一層折疊器後方才能消除首輪 7,351 tokens。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）：** 零外部依賴純 Python 3.11+ 標準庫運作，將 Salesforce 的 15 個工具從 **7,351 → 387 tok/輪（-94.7%）**，並在 `16KB`（`16,384` 位元組）處攔截數 MB 的 `includeBody=true` Apex 日誌與 800 欄位 `describe` 傾倒，同時由 `token-autopsy` 追查歷史快取失效。*誠實短板：* 目前**僅支援本機 `stdio`**（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理）、要求 **Python 3.11+**，且對超過 `16KB` 的回應採硬截斷加分頁提示，而非 Terse 式的無損結構編碼。

---

## 60 秒本機自我稽核與 Salesforce 調校步驟

```bash
# 1. 離線測量 Salesforce 與共存 MCP 的實際 Schema 佔比（0 聯網呼叫）
uvx hardfence mcp-audit

# 2. 檢查近 7 天紀錄，定位 SObject describe 或 Apex 除錯日誌引起的回傳滾雪球
uvx hardfence autopsy --days 7
```

- **把管理員 DDL Schema 移出第 1 輪：** 將 `@tsmztech/mcp-server-salesforce` 接入 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**），讓 `salesforce_manage_field`（`799` tok）與 `salesforce_aggregate_query`（`899` tok）僅在真正需要時載入。
- **穩住企業級 Org 輸出：** 固定以 `salesforce_aggregate_query` 先行探測、除錯日誌維持 `includeBody=false`，搭配 `mcp-diet` 的 `16KB` 上限；若需頻繁匯出多行 SOQL 紀錄，可於內層疊加 **Terse**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 `@tsmztech/mcp-server-salesforce` 只有 15 個工具，平均卻達 490 tok/工具？
將近一半體積（`7,351` 中的 `3,593` tok = `48.9%`）來自寫進頂層描述裡的 SOQL / SOSL 語法教學與 JSON 範例（單是 `salesforce_aggregate_query` 就佔了 1,989 字元），而 `inputSchema`（`3,199` tok）則內含 7 層搜尋樹與 `salesforce_manage_field` 內的 17 項欄位 `type` 列舉。

### 2. 為什麼在真實 Salesforce Org 裡呼叫 `salesforce_describe_object` 特別危險？
營運中的 `Account`、`Opportunity` 與 `Contact` 物件常累計 300–800+ 個自訂欄位與龐大下拉選項陣列。單次未設防的 `salesforce_describe_object` 會吐出數十 KB 的 JSON 中繼資料，並在後續每一輪對話不斷重播。

### 3. `salesforce_search_all` 是否支援分頁或 `limit` 參數？
不支援——實測其 `inputSchema` 證實 `salesforce_search_all` 沒有任何頂層 `limit` 參數。需要嚴格控管筆數時請改用支援 `limit` 與明確 `fields` 投影的 `salesforce_query_records`，並保持 `16KB` 截斷護欄啟用。

### 4. Salesforce 情境下適合把 `Terse` 與 `hardfence mcp-diet` 疊加使用嗎？
適合。當你的工作流經常在 `16KB`–`50KB` 區間重複讀取大型 SOQL 查詢陣列（`salesforce_query_records`）或自訂欄位中繼資料時，`mcp-diet` 先將首輪 Schema 砍掉 `94.7%`（`7,351 → 387` tok），而 `Terse` 則於第二層無損消除重複的 CRM 欄位鍵名。

---

## 相關評測與延伸閱讀

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類 CRM 與營運工具評測：[HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
