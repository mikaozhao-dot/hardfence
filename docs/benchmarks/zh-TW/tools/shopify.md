# Shopify Dev MCP（`@shopify/dev-mcp@1.19.6`）Token 實測評測：區區 5 個工具為何高達 7,459 Token？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [簡體中文](../../zh-CN/tools/shopify.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（僅支援本機 `stdio`、要求 Python `3.11+`、對超 `16KB` 回傳體執行硬截斷且無 Web UI 或遠端 HTTP 代理），並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

多數開發者往往以為只有掛載 50 至 150 個工具的企業級 MCP 伺服器才會造成上下文膨脹。**`@shopify/dev-mcp@1.19.6` 僅憑 5 個工具便打破了這項認知**：在直接的 **本機實測** 中，這 5 個工具每輪對話便固定注入 **7,459 tokens/輪**，單工具平均體積高達 **1,492 tokens/工具**——高居所有分類 4（辦公與 SaaS）**單工具平均密度第一名**。

將這座伺服器納入 `hardfence mcp-diet` 折疊後，第 1 輪 Schema 負載可從 `7,459` 驟降至 **387 tokens/輪**（降幅 **94.8%**）；而且單靠 Schema 最小化剝離（`minify_tool_schema()`），體積就能立刻削減 **76.4%**（降至 `1,764` tokens），原因在於整份負載接近三分之二全是硬塞進工具描述裡的提示詞工程手冊。

---

## 數據來源與量化基準摘要

| 指標項目 | 本機實測值 | 證據與口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | 透過 `mcp_probe.probe_server` 擷取本機 `stdio` 握手回傳的完整 `tools/list` |
| **實測目標** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js`（`@shopify/dev-mcp@1.19.6`） | 確定性公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **註冊工具數** | `5` 個 | `learn_shopify_api`、`validate`、`feedback`、`validate_theme`、`search_docs_chunks` |
| **原始冷啟動 Schema** | `7,459` tok/輪 | 頂層 `description` 佔 `4,808`（64.5%）、`inputSchema` 佔 `2,475`、含 `execution` 鍵 |
| **單工具平均體積** | `1,492` tok | 全部 16 款分類 4 辦公與 SaaS 伺服器中單工具均值最高 |
| **精簡後 Schema 體積** | `1,764` tok/輪 | 僅剝離冗長手冊散文即可壓減 **76.4%**（其中 `learn_shopify_api`：`4,209 → 326`） |
| **折疊後開銷（`mcp-diet`）** | **`387`** tok/輪 | 透過 `mcp_discover` + `mcp_invoke` 微核心總降幅 **94.8%** |
| **主要膨脹驅動** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `13,488` 字元引導手冊 + 重複出現的 `22`/`23` 值 `api` 列舉 |

---

## 第一層帳單拆解：為何 5 個 Shopify 工具首輪就燒掉 7,459 Tokens

`@shopify/dev-mcp@1.19.6` 展現了極為典型的**「把操作手冊塞進 Schema 裡」**反模式。它並未提供精簡的工具合約，而是把 `tools/list` 負載當成永遠常駐的系統提示詞：

1. **單一巨無霸入門手冊（`learn_shopify_api` = `4,209` tokens = 佔全庫 56.4%）：** 超過一半的 `@shopify/dev-mcp` 體積全都落在這單一工具上。`learn_shopify_api` 內嵌了一段長達 **13,488 字元（`3,694` tokens）的頂層 `description`**，裡面寫滿了強制工作流規範（`🚨 MANDATORY FIRST STEP`）、API 選型檢查表，外加一組 **22 值的 `api` 列舉**（涵蓋 `flow`、`use-shopify-cli`、`ucp`、`admin`、`shopifyql`、`storefront-graphql`、`partner`、`customer` 等）。由於實際參數結構其實很精簡，僅做靜態精簡就能將 `learn_shopify_api` 從 `4,209` 砍到 **`326` tokens（-92.3%）**！
2. **驗證工具間重複定義多 API 列舉（`validate` 與 `feedback`）：** `validate`（`1,167` tokens、巢狀深度 `7`）又重複宣告了一組 **23 值的 `api` 列舉** 與 8 值 `fileType` 列舉；`feedback`（`1,006` tokens）則加入了 1,866 字元的能力評分提示詞以及 5 組共 19 個值的列舉。
3. **頂層散文主導（`64.5%`）+ `execution` 中繼資料：** 5 個工具的頂層 `description` 合計耗費 `4,808` / `7,459` tokens（`64.5%`），並搭配 `10` 組列舉（共 `77` 個列舉值）與 MCP `execution` 鍵。

### `@shopify/dev-mcp@1.19.6` 全部 5 個工具依 Token 重量排序

| 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 膨脹成因 |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4,209` | `326` | `13,488` 字元強制工作流手冊（`3,694` tok）+ 22 值 `api` 列舉 |
| `validate` | `1,167` | `555` | 巢狀深度 `7` + 重複 23 值 `api` 列舉 + 8 值 `fileType` 列舉 |
| `feedback` | `1,006` | `417` | `1,866` 字元能力評分指引 + 5 組列舉（19 個值） |
| `validate_theme` | `624` | `241` | 佈景主題 Liquid / JSON 驗證指引 + 巢狀檔案驗證結構 |
| `search_docs_chunks` | `453` | `225` | 片段檢索指引 + `conversationId` / `max_num_results` 參數 |

就算你覺得單輪 `7,459` tokens 尚可接受，別忘了電商工程工作區極少單獨掛載 `@shopify/dev-mcp`——日常開發通常會同時連接 [Stripe MCP](./stripe.md)（`6,357` tok）、[WordPress MCP](./wordpress.md)（`10,384` tok）或 [n8n MCP](./n8n.md)（`13,530` tok），而且本機跑 Shopify CLI 開發伺服器隨便超過 5 分鐘 Prompt 快取 TTL，整批未快取前綴就會重新全額計費。

---

## 第二層成本風險：文件片段與驗證診斷輸出膨脹

代理開始實際呼叫 Shopify Dev 工具後，**第二層（`tools/call` 負載增長）** 主要來自兩類操作：

- **無範圍限制的 `learn_shopify_api` 與 `search_docs_chunks` 回應：** 呼叫 `learn_shopify_api` 會回傳大段 GraphQL Admin / Storefront API 規格、Liquid 參考資料與引導摘要；而呼叫 `search_docs_chunks` 時若傳入過高的 `max_num_results`，就會把多篇冗長的 Markdown 文件片段塞進訊息歷史，並在之後每一輪寫程式時持續重播。
- **多檔案 `validate` 與 `validate_theme` 診斷傾倒：** 一次傳入整個主題目錄或大型多操作 GraphQL 文件，會產出冗長的逐檔警告陣列與結構比對追蹤。

### Shopify Dev MCP 第二層實務防護措施

1. **跨呼叫沿用 `conversationId`：** 針對每個目標 `api`（`admin`、`storefront-graphql`、`shopifyql` 等）只呼叫一次 `learn_shopify_api`，並保留回傳的 `conversationId` 供後續沿用，切勿重複拉取整套 API 入門指南。
2. **將 `search_docs_chunks` 限制在 `max_num_results: 3`–`5`：** 避免寬泛的多主題查詢一次把 10 份以上文件片段拉進上下文。
3. **只針對有異動的檔案子集執行驗證：** 僅把這次修改過的 `.liquid` / `.graphql` 檔案交給 `validate_theme` 與 `validate`，並仰賴 `hardfence` 的 `>16KB` 截斷護欄（或在處理大型結構化 JSON 驗證報告時疊加 **Terse**）防止超長診斷塞滿視窗。

---

## 6 款主流 MCP 省 Token 方案對比（Shopify 開發場景）

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Claude API / Claude Code | 綁定 Claude 生態，無法覆蓋 Cursor 或 Codex |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 | 第一層 + 可選 `--shrinkfit` | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用 | 僅處理代理層壓縮，無本機工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 單人前端開發混接社群套件時背景程序較重 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker + Web UI 按 Workspace 隔離 | 工作區級實體隔離 | 取決於工作區拆分粒度 | Node.js + Docker Compose + Web GUI | 通用 | 啟用的工作區內部不會自動按輪折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損結構化編碼壓縮 JSON 回傳 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 實測 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少 `7,459` 第一層稅負**，須搭配折疊代理 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層 + `>16KB` 封頂 + 稽核 | Shopify 降 **94.8%**（`7,459 → 387`）；5 項基準 `193` 工具 `99,331 → 387`（**-99.6%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP 代理），超 `16KB` 硬截斷而非無損編碼 |

### `hardfence` 在 Shopify 場景的誠實架構取捨

- **呼叫 `learn_shopify_api` 前須先經一次 `mcp_discover`：** 由於 `@shopify/dev-mcp` 高度依賴寫在 `learn_shopify_api` 內的 `13,488` 字元手冊，經 `mcp-diet` 折疊後會先把這段說明隱藏起來——這為所有非 Shopify 輪次與冷啟動省下 **94.8%**（`7,459 → 387` tokens/輪），代價是真正開始查 Shopify API 時會多出一次輕量的探索呼叫。
- **無 Web GUI、HTTP 代理或無損 JSON 序列化：** `hardfence mcp-diet` 僅支援本機 `stdio`、要求 Python `3.11+`、不提供 Web UI 或遠端 HTTP 傳輸，且對超過 `16KB` 的工具回傳採截斷策略，而非 **Terse** 式的無損結構化序列化。

---

## 60 秒本機自我稽核與組態建議

```bash
# 1. 離線確認 Shopify 與共存 MCP 在第 1 輪的精確重量
uvx hardfence mcp-audit

# 2. 檢查近 7 天對話紀錄，判斷耗損主因是第一層 Schema 還是文件片段回傳
uvx hardfence autopsy --days 7
```

- **電商全端聯合掛載：** 將 `@shopify/dev-mcp`（`7,459` tok）、[Stripe MCP](./stripe.md)（`6,357` tok）與 [WordPress MCP](./wordpress.md)（`10,384` tok）統一包裝在 `hardfence mcp-diet`（或 **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**）後方，即可將合計 `24,200` tokens 的電商堆疊一次壓縮至 **387 tokens/輪**。

---

## 常見問題解答（FAQ）

### 1. 為什麼僅僅 5 個工具的 `@shopify/dev-mcp` 會消耗 7,459 tokens？
因為整套 `tools/list` 負載有 **64.5%（`4,808` tokens）** 是教學散文——主要由 `learn_shopify_api`（`4,209` tokens）領頭，把 `13,488` 字元的入門手冊與 22 值的 `api` 列舉直接塞進工具定義中。

### 2. 為什麼 Schema 精簡能砍掉 `@shopify/dev-mcp` 76.4%，卻對某些 OpenAPI 伺服器效果有限？
`minify_tool_schema()` 會剝除冗長的敘述教學與重複欄位說明，同時保留結構化參數型別與名稱。由於移除散文後 `learn_shopify_api` 本身就從 `4,209` 暴跌到 `326` tokens（-92.3%），`@shopify/dev-mcp` 壓縮幅度極為驚人；再搭配 `mcp-diet` 折疊後更可壓至 `387` tokens/輪（**-94.8%**）。

### 3. 把 `learn_shopify_api` 的指示藏在 `mcp-diet` 後方會破壞 Shopify 程式碼生成嗎？
不會——只要代理執行一次 `mcp_discover` 查詢 Shopify API，便能按需取得精簡後的 Schema 並正常呼叫。與此同時，所有未主動查詢 Shopify API 的子代理、對話輪次或日常開發工作階段都可免去這筆 `7,459` tokens 的前置稅負。

### 4. Shopify Dev MCP 該選用 `hardfence` 還是 `Terse`？
請優先採用第一層折疊方案（`hardfence mcp-diet`、`mcp-compressor` 或 Anthropic `defer_loading`），因為 **5 個工具就佔 7,459 tokens** 明顯屬於第一層 Schema 散文問題。唯有當第二層的 `validate` 呼叫頻繁回傳龐大且重複的結構化 JSON 診斷陣列時，才需要再疊加 **Terse**。

---

## 相關評測與索引導覽

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類工具評測：[Stripe MCP](./stripe.md) | [WordPress MCP](./wordpress.md) | [n8n MCP](./n8n.md) | [Notion MCP](./notion.md)
