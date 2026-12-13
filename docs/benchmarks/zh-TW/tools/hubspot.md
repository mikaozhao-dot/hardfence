# HubSpot MCP（`@hubspot/mcp-server`）Token 消耗評測：11,753 tok/輪與無分頁讀介面爆倉風險

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [簡體中文](../../zh-CN/tools/hubspot.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

掛載官方 `@hubspot/mcp-server` 後，Claude Code、Cursor、Codex CLI 與 Antigravity 內的 AI 代理便能透過本機 `stdio` 直接查詢 CRM 物件、批次建立紀錄與關聯、修改自訂 CRM 屬性、記錄互動歷程並檢視自動化工作流。

在本機工作站實測 `tools/list` 顯示，這座伺服器包含 **21 個工具**，每輪固定消耗 **11,753 tok/輪**（平均每個工具 **560 tok**）。其膨脹不僅源自工具描述內獨特的 Emoji 分段提示詞工程、深達 **13 層** 的批次關聯結構與重複屬性列舉；更危險的是第二層隱患——**12 個唯讀查詢工具中有 8 個完全沒有提供 `limit` 或 `page` 分頁參數**。

---

## 數據來源與核心指標邊界

| 評估維度 | 數值 / 結論 | 口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | 本機工作站 `stdio` 探針直接擷取 `tools/list`（`mcp_probe.probe_server`） |
| **實測目標與指令** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **註冊工具數量** | **21 個** | 涵蓋物件、搜尋、批次操作、關聯、屬性、互動紀錄與工作流 |
| **原始 Schema 開銷（第 1 輪）** | **11,753 tok/輪** | 依 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 確定性計算 |
| **單工具平均體積** | **560 tok/工具** | 由 `inputSchema`（`58.0%`）與分段式結構描述共同推升 |
| **深度精簡後 Schema 體積** | **5,037 tok/輪** | 裁去結構化提示詞區塊與 `annotations` 後下降 **57.1%** |
| **折疊後開銷（`hardfence mcp-diet`）** | **387 tok/輪** | 降幅 **96.7%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `inputSchema` 佔 `6,816` tok；最大深度 `13`；`144` 屬性；`10` 列舉（`57` 值） |

---

## 第一層帳單拆解：Emoji 分段提示詞與 13 層批次關聯樹

檢視實測擷取的 `@hubspot/mcp-server` 21 個工具定義（全部 21 個工具皆附帶 MCP `annotations`，並含 18 個 `default` 預設值），可看出三項明確的第一層膨脹模式：

1. **描述內嵌 Emoji 提示詞工程區塊（3,576 tok）：** 幾乎每個工具的頂層 `description` 都塞入了多段式 `🎯 Purpose`、`📋 Prerequisites` 與 `🛡️ Guardrails`（`Data Modification Warning...`）引導文字，使 `hubspot-search-objects` 描述長達 **1,439 字元**、`hubspot-create-property` 達 **1,073 字元**、`hubspot-create-engagement` 達 **1,043 字元**。
2. **13 層批次樹與 10 層搜尋 AST（`inputSchema` 佔 6,816 tok，佔比 58.0%）：** `hubspot-batch-create-objects` 沿著 `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]` 一路到達 **JSON 深度 13**；同時 `hubspot-search-objects`（**1,252** 原始 tokens）的 `filterGroups -> filters -> operator` 語法樹也深達 **10 層**，並攜帶 **13 項運算子列舉**（`EQ`、`NEQ`、`LT`、`LTE`、`GT`、`GTE`、`BETWEEN`、`IN` 等）。
3. **重複的屬性結構列舉：** `hubspot-create-property`（**1,180** 原始 tokens）與 `hubspot-update-property`（**918** 原始 tokens）各自完整複製了相同的 6 項 `type` 與 10 項 `fieldType` 列舉。

### `@hubspot/mcp-server` 體積最高的 5 個工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1,252** | 503 | 1,439 字元 Purpose/Guardrails 說明 + 10 層 `filterGroups`（13 項運算子列舉） |
| 2 | `hubspot-create-property` | **1,180** | 624 | 1,073 字元描述 + 6 項 `type` 與 10 項 `fieldType` 屬性列舉 |
| 3 | `hubspot-update-property` | **918** | 544 | 重複定義同一套 `type` 與 `fieldType` DDL 列舉 |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | 巢狀批次關聯負載結構 + 防護提示長文本 |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | **13 層巢狀** `inputs -> associations -> types -> associationCategory` 結構樹 |

即便精簡將 `11,753 → 5,037` tok 砍掉 `57.1%`，在與開發或辦公伺服器並存時，5,037 tokens 依然偏高；改用 `hardfence mcp-diet` 折疊則可將全數 21 個工具壓縮至 **387 tok/輪（`-96.7%`）**。

---

## 第二層隱患：12 個讀介面中有 8 個無分頁（屬性字典單次破 50KB）

HubSpot MCP 的 **第二層（`tools/call`）** 風險結構性極高，原因在於 **12 個唯讀工具裡有多達 8 個在 `inputSchema` 中完全沒有暴露 `limit` 或 `page` 參數**：

1. **無上限的結構與屬性字典傾倒（`hubspot-list-properties`、`hubspot-get-schemas`、`hubspot-list-associations`、`hubspot-get-workflow`）：** 在擁有數百個自訂聯絡人、交易或公司欄位的成熟 HubSpot Portal 上，呼叫 `hubspot-list-properties` 會一口氣吐出整個入口網站的屬性定義與下拉選項陣列（**輕易超過 50KB**），而 `hubspot-get-workflow` 則會傾倒完整的多分支工作流動作樹。
2. **未做欄位投影的 CRM 物件陣列（`hubspot-search-objects`、`hubspot-list-objects`、`hubspot-batch-read-objects`）：** 執行物件查詢時若未明確傳入精簡的 `properties` 清單，回傳物件就會夾帶大量時間戳記、`archived` 旗標與巢狀 `associations`，並在後續每一輪不斷重播。

### HubSpot MCP 實務衛生守則

- **優先查閱單一屬性：** 檢查特定欄位時改用 `hubspot-get-property`，避免動輒以 `hubspot-list-properties` 拉取整座入口網站字典。
- **固定傳入 `properties` + `limit` + `after`：** 呼叫 `hubspot-search-objects` 與 `hubspot-list-objects` 時只列出真正需要的 3–5 個屬性名、設定較小的 `limit`（例如 `10`–`25`），並用 `after` 游標分頁。
- **強制執行 `16KB` 回應上限：** 利用 `mcp-diet` 的 `16KB` 截斷護欄防止 `hubspot-list-properties` 或 `hubspot-get-workflow` 意外炸毀工作階段上下文。

---

## 6 款主流 MCP 省 Token 方案全景對比

在重度工作站基準環境（5 項常駐共 **193 個工具 = 99,331 tok/輪**，折疊後降至 **387 tok/輪**，降幅 **99.6%**）或 CRM 搭配行銷自動化流程中，6 款真實方案從不同層面處理 HubSpot 膨脹問題：

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外本機代理** | 僅限 Anthropic API 與 Claude Code | 無法跨至 Cursor / Codex CLI，不限制 50KB 屬性字典 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心壓縮代理 + 可選 `--shrinkfit` | 第一層 + 可選超長回收 | 省 **70%–97%** Schema | Rust 核心 + Python / TS / Rust CLI | 通用（支援 `stdio` / HTTP / OAuth） | 需編譯態相依套件，缺乏離線工作階段帳單剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 守護程序 + BM25 + TPA 防投毒 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 單人開發者維護守護程序偏重，不壓縮重複 JSON |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker / Node.js 閘道 + Workspace 隔離 | 工作區級實體隔離 | 取決於人工拆分粒度 | Docker + Node.js + 資料庫 + Web GUI | 通用（集中分發） | 啟用的 CRM 工作區內部不自動折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | `__terse_dict__` / `__terse_table__` 無損壓縮 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 實測 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 用戶端） | **不減少初始 Schema**，單獨用仍背負 `11,753` tok 稅 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層為主 + 超長保護 + 稽核 | HubSpot 11,753 → **387** tok/輪（**-96.7%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用（標準 `stdio` 用戶端） | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），`>16KB` 採硬截斷而非無損重編碼 |

### 各方案取捨與 `hardfence` 誠實短板

1. **Anthropic Tool Search（`defer_loading`）：** 在 Claude Code 內可延遲載入屬性 DDL 與工作流工具（約省 85%）。*取捨：* 綁定 Anthropic API / Claude Code，不涵蓋 Cursor 或 Codex CLI，也無法截斷 50KB 的 `hubspot-list-properties` 回應。
2. **Atlassian Labs `mcp-compressor`：** 透過 `get_tool_schema` + `invoke_tool` 剝除 HubSpot 的 Emoji 防護與列舉，並可啟用 `--shrinkfit`（>20,000 字元）回收失控的 `hubspot-list-properties` 傾倒。*取捨：* 需編譯態原生套件且無離線帳單剖析。
3. **`mcpproxy-go`：** 適合將 HubSpot 與社群 MCP 並用、需要 **TPA 防投毒隔離** 與本機 Go 守護程序的團隊。*取捨：* 個人開發維護守護程序成本較高，且不提供第二層無損 JSON 壓縮。
4. **MetaMCP：** 透過 Web GUI 命名空間隔離「HubSpot RevOps」與「程式開發」。*取捨：* 需維護 Docker / Node.js 與資料庫，且在啟用的 CRM 工作區內仍會全量載入 `11,753` tok。
5. **Terse：** 透過 `__terse_table__` 無損壓縮 HubSpot 重複的屬性陣列與 `hubspot-search-objects` 結果集。*取捨：* 除非疊加在第一層折疊代理後方，否則無法削減首輪 11,753 tok 的 Schema 稅負。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）：** 零外部依賴純 Python 3.11+ 標準庫運作，將全部 21 個 HubSpot 工具從 **11,753 → 387 tok/輪（-96.7%）**，在 `16KB`（`16,384` 位元組）處攔截無分頁 `>50KB` 的 `hubspot-list-properties` 或 `hubspot-get-workflow` 傾倒，並由 `token-autopsy` 追蹤歷史重播膨脹。*誠實短板：* 目前**僅支援本機 `stdio`**（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理）、要求 **Python 3.11+**，且超 `16KB` 採硬截斷而非 Terse 式無損編碼。

---

## 60 秒本機自我稽核與 HubSpot 減負步驟

```bash
# 1. 離線測量 HubSpot 與共存 MCP 的實際 Schema 成本
uvx hardfence mcp-audit

# 2. 檢查近 7 天工作階段是否有屬性清單傾倒或前綴快取崩潰
uvx hardfence autopsy --days 7
```

- **消除 11,753 tok 的首輪稅負：** 將 `@hubspot/mcp-server` 包裝在 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**）後方，讓屬性 DDL 與批次關聯結構僅在需要時載入。
- **遏止無分頁第二層爆炸：** 以 `hubspot-get-property` 取代 `hubspot-list-properties`，搜尋與列表呼叫必帶 `properties` 投影與 `limit`，處理大型 CRM 匯出時再於 `mcp-diet` 內層疊加 **Terse**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 `@hubspot/mcp-server` 僅有 21 個工具就達到 11,753 tokens？
兩大原因相互疊加：工具描述中的結構化 Emoji 提示詞工程（`🎯 Purpose`、`📋 Prerequisites`、`🛡️ Guardrails`）就佔了 `3,576` tokens；同時 `inputSchema`（`6,816` tok = 58.0%）內嵌了 13 層批次關聯物件、10 層搜尋 `filterGroups`，以及在 `hubspot-create-property` 與 `hubspot-update-property` 間重複出現的 `type`/`fieldType` 列舉。

### 2. 為什麼 HubSpot 的唯讀工具特別容易引發第二層上下文爆倉？
因為 **12 個唯讀工具中有 8 個**（`hubspot-list-properties`、`hubspot-get-schemas`、`hubspot-list-associations`、`hubspot-get-workflow` 等）在 Schema 中完全沒有提供 `limit` 或 `page` 參數。在成熟的 Portal 上呼叫一次 `hubspot-list-properties`，單輪就會傾倒超過 50KB 的自訂屬性 JSON。

### 3. HubSpot 的 `hubspot-search-objects` 是否支援篩選與分頁？
支援——`hubspot-search-objects` 提供 `filterGroups`、`properties`、`limit` 與 `after`。務必傳入窄化的 `properties` 陣列與較小的 `limit`，讓回傳的 CRM 物件維持精簡。

### 4. HubSpot 該選 `Terse` 還是 `hardfence mcp-diet`？
建議先透過 `hardfence mcp-diet`（或 `mcp-compressor` / `defer_loading`）將第 1 輪 Schema 削減 **96.7%**（`11,753 → 387` tok）並用 `16KB` 上限攔住無分頁讀取；若日常工作流常在 `16KB`–`50KB` 之間拉取重複鍵名極多的 CRM 多筆搜尋列表，可再於下層疊加 `Terse`。

---

## 相關評測與延伸閱讀

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類 CRM 與營運工具評測：[Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
