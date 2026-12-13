# Stripe MCP（`@stripe/mcp@0.2.5`）Token 實測評測：22 個支付工具為何每輪消耗 6,357 Token，如何直降 93.9%？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [簡體中文](../../zh-CN/tools/stripe.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（僅支援本機 `stdio`、要求 Python `3.11+`、對超 `16KB` 回傳體執行硬截斷且無 Web UI 或遠端 HTTP 代理），並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

將 AI 開發或帳務維運代理透過 Model Context Protocol（MCP）直接連上 Stripe，雖然能即時處理客戶查詢、發票對帳、訂閱更新與爭議單，但一旦檢視第 1 輪提示詞重量就會發現不小的冷啟動成本。在工作站針對 `@stripe/mcp@0.2.5 --tools=all` 進行 **本機實測** 時，這座僅 **22 個工具** 的伺服器每輪便固定注入 **6,357 tokens/輪**（平均每個工具 **289 tokens**）。經 `hardfence mcp-diet` 折疊後，該前綴開銷可降至 **387 tokens/輪**（降幅 **93.9%**）。

更關鍵的版本分水嶺在於：`@stripe/mcp@0.2.5` 是 `@stripe/mcp` 系列中**最後一個本機 `stdio` 版本**；自 `@stripe/mcp@0.3.x` 起，Stripe 將工具定義移至遠端代管端點 `https://mcp.stripe.com`，這直接影響傳輸協定與代理工具的選型。

---

## 數據來源與量化基準摘要

| 指標項目 | 本機實測值 | 證據與口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | 透過 `mcp_probe.probe_server` 擷取本機 `stdio` 握手回傳的完整 `tools/list` |
| **實測指令** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | 確定性公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **註冊工具數** | `22` 個 | `@stripe/mcp@0.2.5` 在 `--tools=all` 模式下的完整帳務與文件工具 |
| **原始冷啟動 Schema** | `6,357` tok/輪 | 頂層 `description` 佔 `1,796`、`inputSchema` 佔 `2,970`、`annotations`/`execution` 佔 `1,591` |
| **單工具平均體積** | `289` tok | 受參數說明雙寫與全面中繼資料拖累，高於一般輕量 API |
| **精簡後 Schema 體積** | `3,031` tok/輪 | 僅剝離冗餘說明與中繼資料（`minify_tool_schema()`）即可降 **52.3%** |
| **折疊後開銷（`mcp-diet`）** | **`387`** tok/輪 | 透過 `mcp_discover` + `mcp_invoke` 微核心降幅達 **93.9%** |
| **主要膨脹驅動** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 逐參數雙寫說明 + 全數附加 `annotations` 與 `execution` 鍵 |

---

## 第一層帳單拆解：為何 22 個 Stripe 工具佔用 6,357 Tokens

不同於動輒匯出上百個端點的 REST OpenAPI 封裝器，`@stripe/mcp@0.2.5` 僅註冊了 `22` 個精選支付與文件工具；但其原始 Schema 仍高達 `6,357` tokens（`289` tok/工具），背後的三大第一層機制如下：

1. **逐參數 docstring 雙寫冗餘（頂層描述共 `1,796` tokens）：** Stripe 的 TypeScript 工具定義在頂層 `description` 中先用條列自然語言把所有參數列過一遍（例如 `It takes several arguments:` 接著 `- name (str): ...`），隨後又在 `inputSchema.properties[*].description` 內完整複述相同內容。在 `create_coupon` 上，頂層說明佔了 665 字元、屬性說明佔 643 字元；`update_subscription` 的頂層描述更達 885 字元。
2. **`description` 與 `inputSchema` 之外的中繼資料開銷（`1,591` tokens = 25.0%）：** 全部 `22` 個工具皆附帶 MCP `annotations`（`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint`）與 `execution` 區塊。這兩個非參數鍵合計佔去 `1,591` tokens——整座伺服器首輪稅負的四分之一。
3. **深層訂閱結構與狀態列舉（`Deep schemas`, `Redundant enums`）：** `update_subscription` 的 JSON 巢狀深度達 `6` 層（`items.items.properties.id.type`）並內含 4 值 `proration_behavior` 列舉；`list_subscriptions` 嵌有 8 值 `status` 列舉；`search_stripe_documentation` 亦帶有 8 值分類列舉。

### `@stripe/mcp@0.2.5` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 膨脹成因 |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | 逐參數雙寫說明（`665` + `643` 字元）+ 折扣 / 幣別驗證欄位 |
| `update_subscription` | `599` | `239` | `885` 字元頂層 docstring + 6 層 `items` 陣列 + `proration_behavior` 列舉 |
| `update_dispute` | `570` | `268` | `683` 字元頂層 docstring + 爭議舉證參數定義 + `annotations` |
| `list_subscriptions` | `366` | `201` | 8 值訂閱 `status` 列舉 + `customer`/`price` 篩選說明 |
| `list_disputes` | `323` | `159` | 分頁游標 / 上限說明 + `charge`/`payment_intent` 篩選中繼資料 |

正因 `2,970` tokens 位於 `inputSchema`，而高達 `3,387` tokens 屬於雙寫文件與 `annotations`/`execution` 中繼資料，`hardfence` 的無損 Schema 精簡器在按需探索前即可先將 `@stripe/mcp` 削減 **52.3%**（`6,357` → `3,031` tokens）。經 `mcp-diet` 折疊後，固定第 1 輪體積壓低至 **387 tokens/輪**（**-93.9%**），就算同時掛載 [HubSpot MCP](./hubspot.md) 或 [n8n MCP](./n8n.md) 等重型 CRM / 自動化伺服器，入口成本依然鎖定在 `387` tokens。

---

## 第二層成本風險：`tools/call` 中的 Stripe 物件雪崩

即使 `6,357` tokens 的第一層 Schema 比起 [Home Assistant MCP](./home-assistant.md)（`88,301` tokens）等巨型伺服器相對溫和，**第二層（`tools/call` 回傳膨脹）** 仍會迅速推高帳務排錯成本：

- **深層巢狀 Stripe JSON 物件（`list_invoices`、`list_payment_intents`、`list_subscriptions`、`list_customers`、`list_disputes`）：** Stripe API 回傳物件天生寬大且巢狀極深。每一筆發票皆包含 `lines.data[]`、`payment_settings`、`automatic_tax`、`status_transitions`、`customer_address` 與 `metadata` 區塊。僅以 `limit: 10` 呼叫 `list_invoices` 或 `list_payment_intents`，便常回傳 **16KB–40KB+** 的重複 JSON，隨後在對話歷史的每一輪反覆重播。
- **無上限的文件搜尋（`search_stripe_documentation`）：** 文件查詢工具的 `inputSchema` **未暴露 `limit` 參數**——寬泛提問（例如 Webhook 簽章驗證或訂閱比例分攤）可能將多段數 KB 的文件區塊直接注入對話紀錄。
- **排障暫停導致的 Prompt 快取 TTL 失效：** 在帳務或客服除錯時，工程師常需暫停 5 分鐘以上前往 Stripe Dashboard 查看日誌或在本機重放 Webhook，這會使供應商的前綴快取過期，讓整份 `tools/list` 前綴與重播的 `tools/call` JSON 重新以未快取或快取寫入費率計費。

### Stripe MCP 第二層實務防護措施

1. **收緊 `limit` 並預先篩選 ID：** 呼叫 `list_invoices`、`list_payment_intents` 與 `list_subscriptions` 時一律傳入 `limit: 5` 到 `limit: 10`，並先以 `customer`、`payment_intent` 或 `status` 限定範圍。
2. **窄化文件查詢問題：** 將 `search_stripe_documentation` 的 `question` 參數限縮於單一 API 物件或明確錯誤碼。
3. **封頂或結構化壓縮大批帳單列表：** 將第一層折疊搭配 `hardfence` 確定性的 `>16KB` 截斷護欄（防止誤拉 50 張發票傾倒），或於需要無損保留每個明細欄位的財務稽核場景下疊加 **Terse**。
4. **區分 v0.2.5 與 v0.3.x 傳輸路線：** 若固定於本機 `stdio` 使用 `@stripe/mcp@0.2.5 --tools=all`（或精簡的 `--tools` 白名單），任何 `stdio` 代理（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、`Terse`）皆可直接包裹；若已遷移至 Stripe 遠端代管端點 `https://mcp.stripe.com`（`@stripe/mcp@0.3.x`+），則須採用支援 HTTP / OAuth 的代理（`mcp-compressor`、`mcpproxy-go`、`MetaMCP`）或 Anthropic 原生 `defer_loading`。

---

## 6 款主流 MCP 省 Token 方案對比（Stripe 場景）

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Claude API / Claude Code | 無法跨 Cursor / Codex 使用，不壓縮 `list_invoices` 回傳 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + HTTP / OAuth | 第一層 + 可選 `--shrinkfit` | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用 | 聚焦代理壓縮，缺乏本機離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 個人僅接少數支付工具時常駐守護程序偏重 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker + Web UI 按 Workspace 隔離 | 工作區級實體隔離 | 取決於工作區拆分粒度 | Node.js + Docker Compose + Web GUI | 通用 | 不在單一工作區內自動做 BM25 折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損結構化編碼（`__terse_table__`） | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 實測 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不折疊初始 Schema**，單獨使用仍繳 `6,357` tok 稅 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層 + `>16KB` 封頂 + 稽核 | Stripe 降 **93.9%**（`6,357 → 387`）；5 項基準 `193` 工具 `99,331 → 387`（**-99.6%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP 代理），超 `16KB` 硬截斷而非無損編碼 |

### `hardfence` 在 Stripe 場景的誠實架構取捨

- **僅支援本機 `stdio`（`@stripe/mcp@0.2.5` 或本機 `stdio` 橋接）：** `hardfence mcp-diet` 不提供 Web UI，也不提供連接 Stripe 遠端代管 `https://mcp.stripe.com`（`0.3.x`）的 Streamable HTTP / OAuth 代理。若團隊需要遠端 OAuth over Streamable HTTP，請改用 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **Anthropic `defer_loading`**。
- **Python `3.11+` 執行環境與 `16KB` 硬截斷：** 本機須具備 Python `3.11+`，且針對超過 `16KB` 的回應採強制截斷加分頁提示，而非 **Terse** 式的無損 JSON 結構編碼。若工作流須完整保留多頁 `list_invoices` 明細，請疊加 **Terse** 或收緊 `limit`。

---

## 60 秒本機自我稽核與組態建議

在調整設定前，先以離線唯讀指令確認消耗主要來自 Stripe 的 `6,357`-token Schema 還是肥大的第二層發票回傳：

```bash
# 1. 離線測量本機 MCP 組態的真實第 1 輪 Schema 重量（0 聯網呼叫）
uvx hardfence mcp-audit

# 2. 檢查近 7 天工作階段中的 Prompt 快取崩潰與大型工具回應
uvx hardfence autopsy --days 7
```

- **單獨使用 `@stripe/mcp@0.2.5` 時：** 將 `--tools=all`（`22` 工具、`6,357` tok）縮減為唯讀範圍，或直接透過 `mcp-diet` 折疊，可把第 1 輪開銷壓至 **387 tokens**。
- **與電商及 CRM 伺服器並存時：** 把 `@stripe/mcp@0.2.5`（`6,357` tok）、[Shopify Dev MCP](./shopify.md)（`7,459` tok）與 [HubSpot MCP](./hubspot.md)（`11,753` tok）同時收入單一 `mcp-diet` 包裝器中，三者合計 `25,569` tokens 的 Schema 池便會直接折疊為 **387 tokens/輪**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 `@stripe/mcp@0.2.5` 僅有 22 個工具卻消耗 6,357 tokens？
兩項可避免的重複結構推高了 `tools/list` 負載：每個工具都在頂層 `description` 與 `inputSchema.properties[*].description` 中雙寫參數說明（`1,796` + `2,970` tokens），且全數 `22` 個工具皆附帶 `annotations` 與 `execution` 區塊（`1,591` tokens 純中繼資料開銷）。

### 2. `@stripe/mcp@0.2.5` 與 `@stripe/mcp@0.3.x` 在代理選型上有何差異？
`@stripe/mcp@0.2.5` 是最後一個將工具 Schema 內建於本機 `stdio` 的版本（`--tools=all` 下為 `22` 工具），適用 `hardfence mcp-diet`、**Terse** 等本機 `stdio` 代理；而 `@stripe/mcp@0.3.x` 將定義移至遠端代管端點 `https://mcp.stripe.com`，遠端 OAuth 連線更適合交給 Atlassian `mcp-compressor`、`mcpproxy-go` 或 Anthropic `defer_loading`。

### 3. 如果只使用 Stripe 一座伺服器，接上 `mcp-diet` 還值得嗎？
值得。即使只單開 `@stripe/mcp@0.2.5 --tools=all`，折疊後仍能將第 1 輪開銷從 `6,357` tokens 降至 `387` tokens（**-93.9%**）。若與 [Shopify Dev MCP](./shopify.md) 或 [WordPress MCP](./wordpress.md) 共用同一組 `.mcp.json`，`387` tokens 微核心的成本更可由多座伺服器共同攤平。

### 4. 為什麼折疊 Schema 後，`list_invoices` 與 `list_payment_intents` 依然迅速塞滿上下文？
因為第一層折疊只消除啟動時的 `tools/list` Schema；單次 `list_invoices` 回傳 10–20 筆完整發票物件時，仍會把深層巢狀的 `lines.data`、`tax` 與 `payment_method_details` JSON 灌入對話歷史並於每輪重播。請固定傳入 `limit: 5`、以 `customer` 過濾，並搭配 `hardfence` 的 `16KB` 截斷護欄或 **Terse** 無損壓縮。

---

## 相關評測與索引導覽

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類工具評測：[Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
