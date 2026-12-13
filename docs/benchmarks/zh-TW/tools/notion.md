# Notion MCP Token 基準評測：23,921 Tokens、OpenAPI `inputSchema` 密度與靜態精簡極限

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [簡體中文](../../zh-CN/tools/notion.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

將 `@notionhq/notion-mcp-server` 接入 Claude Code、Cursor、Codex CLI 或 Antigravity 表面上看似非常輕巧——它僅註冊了 **24 個工具**。然而本機 `stdio` 探針實測顯示，第 1 輪即消耗高達 **23,921 tokens/輪**，單工具平均達 **997 tokens**。更關鍵的是，由於高達 **93.8%** 的體積集中在由 OpenAPI 生成的 `inputSchema` 負載而非冗長說明文字，單純的 Schema 靜態精簡幾乎毫無作用（**-7.9%**），使得延遲探索折疊（**-98.4%**）成為不可或缺的手段。

---

## 數據來源與基準指標

| 指標項目 | 本機實測數值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | `mcp_probe.probe_server`：`NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **註冊工具數** | **24 個** | 源自 OpenAPI 衍生之 `API-*` 端點（`API-post-search`、`API-patch-page`、`API-query-data-source` 等） |
| **原始 Schema 體積（第一層）** | **23,921 tokens / 輪** | 單工具平均 **997 tokens**（本機實測知識庫中單工具密度最高） |
| **Schema 精簡後體積** | **22,030 tokens / 輪** | 靜態精簡僅節省 **-7.9%**（`1,891` tokens） |
| **折疊後開銷（`mcp-diet`）** | **387 tokens / 輪** | 第一層降幅 **98.4%**（每輪節省 `23,534` tokens） |
| **主要膨脹標籤** | `Deep schemas` | `23,921` 中有 `22,445` tokens 位於 `inputSchema` 內 |

---

## 第一層 Schema 診斷：為何 OpenAPI 生成結構會讓靜態精簡失效？

與散文比重偏高的 MCP 伺服器（例如 [Obsidian MCP](../tools/obsidian.md)，其中 30.7% 為文字說明）不同，`@notionhq/notion-mcp-server` 的**頂層工具描述極為精簡（全部 24 個工具合計僅 `521` tokens）**，且 `annotations` 也僅佔 `375` tokens。取而代之的是，**22,445 tokens（佔 93.8%）** 全數被鎖死在直接從 Notion REST OpenAPI 規格書生成的深層巢狀 `inputSchema` 圖譜裡：

- **深層聯合型別與屬性樹**：Schema 達到**巢狀深度 10**，並打包了 **100 組列舉定義（129 個值）**，涵蓋 Notion 區塊型別、富文本樣式旗標、色票、複合篩選運算子（`and`/`or`）以及 Markdown 修補聯合結構。
- **靜態精簡撞上硬牆**：剝除文件字串與空白後，目錄僅從 `23,921` 降至 **`22,030` tokens（-7.9%）**。即便精簡過後，Notion 的 24 個工具仍在每次新對話或子代理啟動時佔用 200k 上下文視窗超過 11% 的空間——相對地，折疊至 `mcp_discover` + `mcp_invoke` 後方可將第 1 輪開銷降至 **387 tokens/輪（-98.4%）**。

### `@notionhq/notion-mcp-server` 體積最重的 Top 5 工具

| 工具名稱 | 原始 Token | 精簡後 Token | 為何精簡後依然龐大 |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1,794** | 1,330 | 深度 5 聯合 Schema，含 20 個屬性用於 Markdown 搜尋取代與頁面更新 |
| `API-post-search` | **1,459** | 1,047 | 工作區搜尋篩選器、排序物件聯集與分頁游標 |
| `API-patch-page` | **1,215** | 1,075 | 巢狀頁面屬性映射、圖示／封面聯集與封存旗標 |
| `API-post-page` | **1,114** | 994 | 父節點物件聯集（`page_id` / `database_id` / `data_source_id`）、屬性與子區塊陣列 |
| `API-query-data-source` | **1,051** | 1,029 | 複合資料庫篩選 AST（`and`/`or`/型別述詞）與多鍵排序 |

特別留意 `API-query-data-source`：靜態精簡僅移除了 **22 tokens**（`1,051 → 1,029`），因為幾乎每一個位元組都是結構化 JSON Schema。

---

## 第二層回應膨脹風險（`tools/call`）

Notion 的 REST 回應在多輪工作階段向來極為冗長，與第一層成本形成雙重疊加：

1. **區塊樹 JSON 膨脹（`API-get-block-children`、`API-retrieve-a-block`）**：每一個段落、標題、項目符號或提示框都會回傳巢狀 `rich_text[]` 陣列、`annotations` 物件、`parent` 指標以及 `created_by` / `last_edited_by` UUID 區塊。一篇中等篇幅的 1,500 字規格文件就可能展開成 `20KB–45KB` 的原始 Notion 區塊 JSON。
2. **寬大資料庫資料列傾印（`API-query-data-source`）**：未經屬性篩選便回傳 100 筆資料庫資料列，會為每一列輸出完整的多欄屬性字典（選單項目、關聯 ID 陣列、日期物件與使用者物件）。

**第二層實務緩解措施：**
- 只要需要可讀的頁面文字而非區塊 UUID，請優先使用 `API-retrieve-page-markdown` 取代 `API-get-block-children`。
- 呼叫 `API-query-data-source` / `API-retrieve-a-page` 時務必傳入緊縮的 `page_size` 邊界與 `filter_properties`。
- 保持 `mcp-diet` 的 `>16KB` 截斷護欄啟用（若執行重複的結構化資料庫查詢且必須無損保留，可於前端疊加 **Terse**）。

---

## 6 套 MCP 省 Token 方案對比

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Anthropic API 與 Claude Code | 初始省約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 零本機代理；原生 Prompt 快取整合 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始省 **70–97%** | Rust 核心；Python / TS / Rust 套件 + CLI | 可設定壓縮層級 + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 本機常駐服務 + Web UI | 工具投毒攻擊（TPA）隔離與審批閘門 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Docker / Node.js 閘道 + 後端資料庫 + Web GUI | 跨專案視覺化工作區邊界 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | 冗長 JSON 輸出省 **40–80%+** | Python `terse-mcp` 透明 `stdio` 代理 | 對 Notion 資料列／區塊陣列進行無損 `__terse_table__` 壓縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | Notion 省 **98.4%**（`23,921 → 387` tok/輪） | 純 Python 3.11+ 標準函式庫，0 外部依賴 | 零依賴 `<0.2ms` BM25 折疊 + `token-autopsy` 鑑識 |

### 部署 Notion MCP 的取捨分析

- **Anthropic Tool Search（`defer_loading`）**：非常適合純 Claude 管線，能零本機包裝程序地消除 Notion 大部分的 `23,921`-token 冷啟動稅；但它無法帶入 Cursor 或 Codex CLI，也無法縮減 `API-get-block-children` 負載。
- **Atlassian `mcp-compressor`**：穩健的跨用戶端代理；由於 Notion 的描述原本就僅 `521` tokens，請採用最大幅度折疊而非僅精簡描述。若同時連線遠端 HTTP/OAuth 伺服器也非常實用。
- **`mcpproxy-go`**：若 Notion 與社群 MCP 並存，且希望在單一 Go 常駐服務內獲得 BM25 延遲載入與 TPA 安全隔離，這是相當強大的選擇。
- **MetaMCP**：可將 Notion 隔離進 `"Docs & PM"` 工作區以保持程式開發工作階段輕量，但在該工作區內所有 `23,921` tokens 仍會載入，除非搭配延遲探索。
- **Terse**：由於 Notion 區塊與資料庫回應會在單次呼叫內重複出現數十次相同鍵名（`rich_text`、`annotations`、`plain_text`、`type`），**Terse** 是極佳的第二層搭檔——但切勿單獨依賴它，因為它會完整保留這 `23,921` 個第一層 Schema Tokens。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依賴地將全部 24 個 `API-*` 工具折疊至 **387 tokens/輪（-98.4%）**。**誠實的架構短板**：目前僅支援 `stdio`（無 Web GUI，亦無遠端 HTTP/OAuth 代理）、硬性要求 **Python 3.11+**，且對超過 `16KB` 的回應執行帶分頁提示的硬性截斷，而非 Terse 式的無損結構化序列化。

---

## 60 秒 CLI 自我稽核與實戰手冊

在自身用戶端設定中驗證 Notion 的即時 Token 成本（唯讀、零網路呼叫）：

```bash
uvx hardfence mcp-audit
```

檢查歷史工作階段紀錄，看究竟是第 1 輪 Schema 寫入還是 `API-get-block-children` / `API-query-data-source` 回應主導你的帳單：

```bash
uvx hardfence autopsy --days 7
```

1. **第一層立即止血**：使用 `mcp-diet`（`387` tok/輪）、`mcp-compressor`、`mcpproxy-go` 或 Claude `defer_loading` 包裝 `@notionhq/notion-mcp-server`。
2. **第二層衛生原則**：讀取頁面預設改用 `API-retrieve-page-markdown`，資料庫查詢務必傳入 `page_size` + `filter_properties`，若拉取大型無損資料列集合可疊加 **Terse**。

---

## 常見問題解答（FAQ）

### 1. 為何 Notion MCP 僅 24 個工具卻消耗高達 23,921 Token？
`@notionhq/notion-mcp-server` 直接依據 Notion 的 OpenAPI 規格書自動生成 `API-*` Schema，將 10 層巢狀屬性篩選器、富文本物件與 **100 組列舉區塊**全數嵌進 `inputSchema`——將單工具平均重量推升至 **997 tokens/工具**。

### 2. 為何 Schema 靜態壓縮／精簡對 Notion MCP 減重有限？
因為 Notion 體積的 **93.8%（`22,445` tokens）** 屬於結構化 `inputSchema` 欄位與巢狀聯集，而非冗長散文文件字串（合計僅 `521` tokens）。修剪空白與描述僅能削減 **-7.9%**（`23,921 → 22,030`），而延遲工具折疊則能削減 **98.4%** 至 **387 tokens/輪**。

### 3. 我應該改用 `API-retrieve-page-markdown` 而非 `API-get-block-children` 嗎？
是的，在單純閱讀頁面內容時強烈建議改用。`API-get-block-children` 會回傳逐區塊的冗長 JSON（UUID、`rich_text[]`、`annotations`、使用者參照），大幅拉高第二層對話重播成本；除非你需要特定區塊 ID 來編輯個別區塊，否則 Markdown 擷取會輕巧許多。

### 4. 我可以將 `hardfence mcp-diet` 與 `Terse` 串聯用於 Notion MCP 嗎？
可以。第一層折疊（`mcp-diet` / `mcp-compressor` / `defer_loading`）移除首輪 `23,921`-token 的 Schema 稅，而 `Terse` 則會在觸及 `16KB` 截斷上限前無損壓縮重複的第二層 `API-query-data-source` 與區塊清單 JSON 負載。

---

## 相關評測與導覽

- **旗艦實測總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類綜合評比**：[資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- **同類別知識庫與 SaaS 評測**：[Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **總目錄**：[繁體中文基準總覽](../index.md)
