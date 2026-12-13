# Confluence MCP Token 基準測試：13,784 Tokens、FastMCP 中繼資料噪訊與 `mcp-compressor` 對比

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [簡體中文](../../zh-CN/tools/confluence.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

以 Confluence 憑證掛載 `sooperset/mcp-atlassian` 時，伺服器會註冊 **35 個 `confluence_*` 工具**，在第一輪就消耗 **13,784 tokens/輪**——若你在同一座伺服器中同時啟用 Jira 與 Confluence，合計負載更會直接跳升至 **98 個工具（36,274 tokens/輪）**。深入拆解本機即時回傳的 `tools/list` 輸出，能發現一個驚人的 FastMCP 病灶：整份 Confluence 負載將近 **20%（`2,737` tokens）** 在參數還沒登場前，就全數耗費在純包裝與協議中繼資料（`outputSchema`、`_meta`、`annotations`、`title`）上。

---

## 數據來源與核心基準指標

| 評估維度 | 本機實測值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | `mcp_probe.probe_server`：`CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **註冊工具數** | **35 個** | 僅啟用 Confluence 憑證模式（`confluence_*`）；Jira 與 Confluence 並開可達 98 個工具（`36,274` tok） |
| **原始 Schema 體積（第一層）** | **13,784 tokens / 輪** | 單工具平均 **394 tokens** |
| **精簡後 Schema 體積** | **6,345 tokens / 輪** | 剝除中繼資料噪訊與冗長說明後立刻減少 **-54.0%** |
| **折疊後開銷（`mcp-diet`）** | **387 tokens / 輪** | 第一層降幅 **97.2%**（每輪節省 `13,397` tokens） |
| **主要膨脹標籤** | `Verbose prose`, `Tool sprawl` | 疊加 **19.9%**（`2,737` tokens）的 FastMCP `outputSchema`/`_meta`/`annotations`/`title` |

---

## 第一層 Schema 診斷：19.9% FastMCP 中繼資料開銷 + 35 工具蔓延

不同於受限於 OpenAPI 的 [Notion MCP](../tools/notion.md)（`93.8%` 集中在 `inputSchema`），Confluence 的 `sooperset/mcp-atlassian` 伺服器光靠靜態 Schema 精簡就能砍掉 **54.0% 的體積（`13,784 → 6,345` tokens）**——因為它第一輪重量有將近一半是非結構性中繼資料與多段式 docstring：

1. **`2,737` tokens（19.9%）的 FastMCP 包裝噪訊：** 在全部 35 個工具之中，FastMCP 皆注入了四組非輸入參數欄位：
   - `outputSchema`（`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`）：光為了宣告每個工具都會回傳包裝字串就消耗 **`1,152` tokens**！
   - `_meta.fastmcp.tags`：**`855` tokens** 的內部標籤陣列。
   - `annotations`：**`556` tokens** 的提示布林旗標。
   - `title`：**`174` tokens** 的重複顯示標題。
2. **`2,109` tokens 散文說明 + 35 工具蔓延：** 頂層描述佔用 `2,109` tokens，`inputSchema` 則佔 `7,679` tokens（最大深度 4 層，1 組列舉含 5 個值）。就算你只想讀取單一篇設計文件，附件、頁面權限、留言、行內批注、範本、歷史紀錄與標籤工具依然會在第 1 輪全數載入。
3. **Jira + Confluence 雙開倍增效應：** 同時開啟 Jira 與 Confluence 執行 `mcp-atlassian` 會掛載 `63 + 35 = 98` 個工具（`36,274` tokens/輪）——達到 Cursor 40 工具上限的近 2.5 倍。

### `sooperset/mcp-atlassian`（Confluence 模式）體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要膨脹成因 |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | 內容格式指南、父頁面 / 空間規則，外加 FastMCP `outputSchema`/`_meta` 包裝 |
| `confluence_update_page` | **818** | 474 | 版本遞增警告、次要編輯旗標與儲存格式備註 |
| `confluence_upload_attachment` | **785** | 277 | Multipart / 檔案路徑說明與中繼資料開銷（精簡降 **-64.7%**） |
| `confluence_get_attachments` | **699** | 244 | 分頁 / 篩選描述加上 `outputSchema` 與 `_meta` 包裝膨脹 |
| `confluence_search` | **644** | 165 | 散文中的 CQL 語法範例（剝離 docstring 與中繼資料後降 **-74.4%**） |

---

## 第二層風險：執行時期回傳體膨脹（`tools/call`）

企業級 Confluence Wiki 一旦開始呼叫工具，極易引發嚴重的第二層回傳體風險：

1. **XHTML Storage Format 與巨集膨脹（`confluence_get_page`）：** Confluence 頁面以繁瑣的 XHTML Storage Format 儲存版面設定、Jira 問題清單巨集、狀態徽章、寬版 HTML 表格與行內留言標記。單一篇架構 RFC 文件動輒突破 `25KB–60KB`。
2. **遞迴頁面樹與差異傾倒（`confluence_get_space_page_tree`、`confluence_get_page_history`、`confluence_get_page_diff`）：** 拉取整棵空間頁面樹或跨版本差異，會把數百筆頁面 ID、祖先鏈與原始 HTML diff 區塊灌滿對話歷史。

**第二層實務防護措施：**
- 在定位目標頁面 ID 的搜尋或目錄樹呼叫中，傳入 `include_content=false`。
- 對 `confluence_get_attachments` 與 `confluence_get_comments` 嚴格分頁，並以增量方式呼叫 `confluence_get_page_children`，取代倒出整棵空間頁面樹。
- 啟用 `mcp-diet` 的 **`>16KB` 截斷護欄**（或 Atlassian `mcp-compressor --shrinkfit` 於 >20k 字元觸發），避免富含巨集的 XHTML 頁面靜默塞爆上下文歷史。

---

## 6 款主流 MCP 省 Token 方案客觀對比

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | `defer_loading` 按需延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Anthropic API / Claude Code | 無本機中介層，不跨 Cursor / Codex，不限大頁面 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 | 第一層：Schema | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用（支援 `stdio` / HTTP / OAuth） | 原生支援 Streamable HTTP/OAuth + `--shrinkfit`（>20k 字元），缺離線剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 獨立背景守護程序偏重，不壓縮回傳體 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 視覺化閘道 + 工作區實體隔離 | 工作區級隔離 | 取決於工作區拆分粒度 | Docker / Node.js + 後端資料庫 + Web GUI | 通用（集中分發） | 可將 Atlassian Wiki 與程式工作區隔開，但不自動按輪折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損緊湊結構編碼（`__terse_dict__`） | **第二層：回傳體** | 冗餘 JSON 壓小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少初始 Schema**，對結構化清單較有效 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 本機 `<0.2ms` BM25 折疊 + 截斷 + 剖析 | 第一層 + 16KB 截斷 + 稽核 | Confluence 降 **97.2%**（`13,784 → 387`） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用標準 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），非 Terse 無損編解碼 |

### Confluence 場景下如何選擇 `mcp-compressor` 與 `hardfence mcp-diet`

Atlassian Labs 當初打造 `mcp-compressor` 正是針對 Confluence 與 Jira 這類龐大企業目錄，因此兩者的定位界線非常清晰：

- **選用 Atlassian `mcp-compressor`：** 當你需要透過**遠端 Streamable HTTP、SSE 或 OAuth** 連接 Atlassian Cloud / Rovo，或需要在本機與遠端端點同時具備 Rust 驅動的多層級描述壓縮與 `--shrinkfit` 可恢復截斷（>20,000 字元）時。
- **選用 `hardfence`（`mcp-diet` + `token-autopsy`）：** 當你在本機透過 `stdio` 執行 `uvx mcp-atlassian`、偏好零外部二進位檔與相依套件（純 Python 3.11+ 標準庫）、需要連同其他本機 MCP 一起達成 **97.2%** 折疊（`13,784 → 387` tok/輪），並希望透過離線 `token-autopsy` 剖析抓出 Prompt 快取崩潰時。**誠實短板說明：** `mcp-diet` 目前僅支援本機 `stdio`（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理）、要求 **Python 3.11+**，且對超過 `16KB` 的回傳採硬截斷護欄，而非 Terse 式的無損編碼。
- **其餘 4 種方案：** **Anthropic Tool Search（`defer_loading`）** 適合純 Claude 使用者；**`mcpproxy-go`** 為混用第三方目錄提供 TPA 隔離；**MetaMCP** 透過 Web GUI 工作區讓 Confluence 遠離純開發組態；**Terse** 則可接在下游處理大型結構化 CQL 查詢陣列（須注意它對 JSON 結構的壓縮遠勝於純 XHTML 本文區塊，且單獨使用不會減少任何第 1 輪的 `13,784` tokens）。

---

## 60 秒本機自測與落地步驟

離線測量本機 `mcp-atlassian` 的 Schema 重量（僅 Confluence 或 Jira + Confluence 並開）：

```bash
uvx hardfence mcp-audit
```

檢視歷史工作階段紀錄，比對耗損究竟來自第 1 輪 Schema 膨脹，還是 `confluence_get_page` 的 XHTML 重播尖峰：

```bash
uvx hardfence autopsy --days 7
```

1. **第一層動作：** 透過 `mcp-diet`（`387` tok/輪）、`mcp-compressor`（支援 Streamable HTTP/OAuth）或 Claude `defer_loading` 折疊 `mcp-atlassian`。
2. **第二層動作：** 搜尋與樹狀瀏覽一律帶上 `include_content=false`，開啟富含巨集的頁面時務必保留 `16KB` 或 `--shrinkfit` 上限。

---

## 常見問題解答（FAQ）

### 1. 為什麼甚至還沒啟用折疊，精簡 Confluence MCP 就先砍掉了 54.0%（13,784 → 6,345）？
`sooperset/mcp-atlassian` 採用 FastMCP 建置，為全部 35 個工具一律掛上 `outputSchema`（`1,152` tokens）、`_meta.fastmcp.tags`（`855` tokens）、`annotations`（`556` tokens）與 `title`（`174` tokens）——合計 **2,737 tokens（19.9%）** 的純包裝噪訊——外加 `2,109` tokens 的教學散文。進一步透過 `mcp-diet` 折疊更可削減 **97.2%** 至 **387 tokens/輪**。

### 2. 如果在 `mcp-atlassian` 同時啟用 Confluence 與 Jira 會發生什麼事？
工具數量會從 35 個（`13,784` tokens）暴增至 **98 個工具（`36,274` tokens/輪）**，直接超越 Cursor 的 40 工具上限近 2.5 倍，除非路由經過 `mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 等 BM25 折疊代理。

### 3. 針對 Confluence 應該使用 Atlassian `mcp-compressor` 還是 `hardfence mcp-diet`？
若連接遠端 Atlassian Streamable HTTP / OAuth 伺服器，或需要可恢復的 `--shrinkfit`（>20k 字元），請使用 **`mcp-compressor`**；若在本機透過 `stdio` 執行 `uvx mcp-atlassian`、偏好 Python 3.11+ 零外部依賴，且需要整合式的 `token-autopsy` 工作階段診斷，請使用 **`hardfence mcp-diet`**。

### 4. 為什麼折疊 Schema 後，單次 `confluence_get_page` 呼叫依然消耗大量 Token？
Confluence 回傳的是原始 XHTML Storage Format，內含版面標籤、內嵌 Jira / 狀態巨集以及大型 HTML 表格。請一律先以 `include_content=false` 縮小 CQL 搜尋範圍，並啟用 `16KB` 截斷以攔截巨型巨集傾倒。

---

## 相關評測與索引導覽

- **旗艦總表：** [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評：** [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- **同類別知識庫與協作評測：** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **評測總目錄：** [繁體中文基準總覽](../index.md)
