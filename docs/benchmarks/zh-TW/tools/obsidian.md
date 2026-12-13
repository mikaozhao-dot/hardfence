# Obsidian MCP Token 基準測試：2,714 Tokens、JsonLogic 文件冗餘與防全庫刷屏護欄

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [簡體中文](../../zh-CN/tools/obsidian.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

`mcp-obsidian` 是本次基準測試中體積最精簡的專用知識庫伺服器：**15 個工具**合計 **2,714 tokens/輪**，單工具平均僅 **181 tokens/工具**。然而拆解其內部結構，依然能看見典型的 MCP 反模式——接近**三分之一（30.7%）** 的 Schema 體積由教學說明散文構成，僅 `obsidian_complex_search` 一個工具因內嵌 JsonLogic 與 `glob` 教學 docstring 就膨脹至 **575 tokens**（靜態精簡後驟降至 **73**）。與此同時，在真實筆記庫中，全庫檔案清單與批次全文拉取所引發的第二層回傳風險，遠比第 1 輪 Schema 本身更具威脅。

---

## 數據來源與核心基準指標

| 評估維度 | 本機實測值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | `mcp_probe.probe_server`：`OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **註冊工具數** | **15 個** | 基於 Obsidian Local REST API 的完整 `obsidian_*` 工具集 |
| **原始 Schema 體積（第一層）** | **2,714 tokens / 輪** | 單工具平均 **181 tokens**（本批專用知識庫伺服器最低均值） |
| **精簡後 Schema 體積** | **1,789 tokens / 輪** | 剝除冗長 docstring 後立刻下降 **-34.1%** |
| **折疊後開銷（`mcp-diet`）** | **387 tokens / 輪** | 第一層降幅 **85.7%**（每輪節省 `2,327` tokens） |
| **主要膨脹標籤** | `Verbose prose` | `2,714` tokens 中有 `832` tokens（**30.7%**）位於 `description` 文本 |

---

## 第一層 Schema 診斷：為何 `obsidian_complex_search` 精簡後暴降 87.3%？

把 `mcp-obsidian` 與 OpenAPI 驅動的 [Notion MCP](../tools/notion.md)（`23,921` tokens，93.8% 位於 `inputSchema`）並列比較，就能看出知識庫伺服器之間的結構差異：

- **無中繼資料包袱，主要靠散文推高：** 15 個工具的 `inputSchema` 合計僅 `1,552` tokens（最大深度僅 4 層，僅含 5 組列舉共 18 個值），完全沒有 `outputSchema` 或 `_meta` 包裝噪訊；膨脹來源集中在 `description` 字串（`832` tokens，佔 **30.7%**）。
- **`obsidian_complex_search` 單一離群值：** `obsidian_complex_search` 獨佔 **575** 原始 tokens（佔整座伺服器 21.2%），原因僅僅是在描述中嵌入了一段 ~301 tokens 的 JsonLogic `var`/`glob` 運算子手冊與範例。當 `hardfence` 的 Schema 精簡器剝除多餘散文後，`obsidian_complex_search` 立即從 **575 → 73 tokens（-87.3%）**。

### `mcp-obsidian` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要膨脹成因 |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | 頂層 `description` 內嵌長篇 JsonLogic 與 `glob` 查詢語法說明 |
| `obsidian_patch_content` | **352** | 228 | 標題 / 區塊 / Frontmatter 插入目標列舉與操作旗標 |
| `obsidian_search_by_tag` | **215** | 111 | 標籤查詢語法說明加上選用的數量上限與格式提示 |
| `obsidian_put_content` | **200** | 118 | docstring 中的檔案覆寫語意與路徑正規化規則 |
| `obsidian_get_periodic_note` | **184** | 147 | 週期列舉（`daily`、`weekly`、`monthly`、`quarterly`、`yearly`）與中繼資料開關 |

*（精簡讀取工具如 `obsidian_list_files_in_vault` 僅 `59` tokens、`obsidian_get_file_contents` 僅 `89` tokens，本身維持相當輕巧。）*

---

## 第二層風險：執行時期回傳體膨脹（`tools/call`）

對 Obsidian 使用者而言，**第二層執行時期回傳體才是真正的上下文殺手**——體積往往比 `2,714`-token 第 1 輪 Schema 高出好幾個數量級：

1. **無上限的全庫路徑清單（`obsidian_list_files_in_vault`）：** 個人或團隊筆記庫動輒累積 **2,000–10,000+ 篇 Markdown 筆記**、Excalidraw 畫板與附件。只要模型順手呼叫一次 `obsidian_list_files_in_vault`，整份全庫檔案路徑陣列就會在第 2 輪直接寫入對話歷史，並在後續每一輪持續重播。
2. **多筆記全文拼接炸彈（`obsidian_batch_get_file_contents`）：** 一次批次讀取 10–20 篇筆記，會把完整 Markdown 本文、YAML Frontmatter、內嵌 Base64 / Wikilink 區塊與 Dataview 表格串成單一 `30KB–100KB+` 負載。

**第二層實務防護措施：**
- 以指定特定目錄（`dirpath`）的 `obsidian_list_files_in_dir` 取代全庫掃描 `obsidian_list_files_in_vault`。
- 呼叫 `obsidian_batch_get_file_contents` 之前，先透過 `obsidian_get_frontmatter` 或 `obsidian_simple_search` 摘要鎖定目標檔案。
- 仰賴 `mcp-diet` 確定性的 **`>16KB` 截斷護欄**，避免誤觸全庫列舉時直接衝垮工作階段視窗。

---

## 6 款主流 MCP 省 Token 方案客觀對比

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | `defer_loading` 按需延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Anthropic API / Claude Code | 無法跨 Cursor / Codex / Antigravity，無 16KB 截斷 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 | 第一層：Schema | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用（支援 `stdio` / HTTP / OAuth） | 僅代理層壓縮（含 `--shrinkfit`），缺離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 獨立背景守護程序對輕量筆記庫而言偏重 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 視覺化閘道 + 工作區實體隔離 | 工作區級隔離 | 取決於工作區拆分粒度 | Docker / Node.js + 後端資料庫 + Web GUI | 通用（集中分發） | 啟用的工作區內部不會自動進行 BM25 折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損緊湊結構編碼（`__terse_dict__`） | **第二層：回傳體** | 冗餘 JSON 壓小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少初始 Schema**，對純 Markdown 本文收益有限 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 本機 `<0.2ms` BM25 折疊 + 截斷 + 剖析 | 第一層 + 16KB 截斷 + 稽核 | Obsidian 降 **85.7%**（`2,714 → 387`） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用標準 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），非 Terse 無損編解碼 |

### 針對 `mcp-obsidian` 的選型取捨

- **僅使用 Claude Code：** 直接開啟 `defer_loading` 操作筆記庫相當順暢，但會失去跨 Cursor 或 Codex CLI 的可攜性，也沒有針對巨型全庫清單的 `16KB` 硬截斷。
- **跨用戶端且需防範大型筆記傾倒：** Atlassian `mcp-compressor` 是極佳的跨端選擇，其 `--shrinkfit`（>20k 字元可恢復截斷）與 `mcp-obsidian` 相當契合，特別適合還同時橋接遠端 HTTP 伺服器的情境。
- **納入大型未受信任 `.mcp.json` 目錄：** 若需工具投毒攻擊（TPA）隔離防護，可採用 `mcpproxy-go`，不過對單純的本機筆記工作流來說 Go 守護程序略顯厚重。
- **寫作與開發環境切換：** MetaMCP 方便在純寫程式時透過 Web GUI 把「Obsidian 寫作」工作區整組關閉；但在該工作區啟用期間，全數 `2,714` tokens 仍會在無按需探索下常駐載入。
- **結構化搜尋結果壓縮：** 對 `obsidian_get_file_contents` 的純 Markdown 文字壓縮幅有限，對結構化的 `obsidian_simple_search` / `obsidian_list_files_in_vault` JSON 陣列較有效；若未疊加在第一層折疊器後方，則所有 `2,714` 第一層 Schema tokens 仍保持原樣。
- **零依賴極簡折疊 + 全庫防呆：** `hardfence` 的 `mcp-diet` 將 `mcp-obsidian`（`2,714 → 387`，**85.7%**）連同其他較重伺服器一起折疊進共享微核心，並透過 `>16KB` 截斷護欄擋住失控的全庫路徑清單。**誠實短板說明：** 目前僅支援 `stdio`（無 Web UI 或 HTTP / OAuth 代理）、要求 **Python 3.11+**，且對超過 `16KB` 的回應採截斷加分頁提示，而非 Terse 式的無損編碼。

---

## 60 秒本機自測與落地步驟

離線測量本機實際 Obsidian 與多伺服器第 1 輪 Schema 重量：

```bash
uvx hardfence mcp-audit
```

檢查歷史工作階段究竟在預先載入的 Schema 燒錢，還是在 `obsidian_batch_get_file_contents` 整篇筆記重播上消耗最多 Token：

```bash
uvx hardfence autopsy --days 7
```

- **單獨只跑 `mcp-obsidian`？** `2,714` tokens 相對輕量；請將重點放在第二層紀律（`dirpath` 範圍限制、`obsidian_get_frontmatter` 預覽與 `>16KB` 上限）。
- **與程式開發、瀏覽器或影音伺服器並存？** 透過 `mcp-diet`（`387` tok/輪）或 `defer_loading` 折疊整份 `.mcp.json` 堆疊，讓閒置中的 Obsidian 工具達到零邊際第 1 輪成本。

---

## 常見問題解答（FAQ）

### 1. Obsidian MCP 僅有 2,714 tokens，還值得折疊嗎？
若完全孤立運行，2,714 tokens 相較 [Notion MCP](../tools/notion.md)（`23,921` tokens）或 [Google Drive MCP](../tools/google-drive.md)（`42,764` tokens）確實容易管理。然而多數知識管理（PKM）使用者會將 Obsidian 與程式開發、瀏覽器及記憶伺服器同時常駐——將它納入共享的 **387-token** `mcp-diet` 代理，不僅能消除 100% 邊際第 1 輪成本，還能順便獲得抵禦大型全庫清單傾倒的關鍵 `16KB` 護欄。

### 2. 為什麼 `obsidian_complex_search` 精簡後會從 575 驟降至 73 tokens？
它幾乎整份體積都來自 `description` 內約 ~301 tokens 的 JsonLogic 與 `glob` 運算子散文教學。一旦 `hardfence` 剝除冗長範例並精簡 `description`，便只剩下緊湊的 73-token 結構簽章。

### 3. 哪幾個 Obsidian MCP 工具最容易在工作階段中段引發上下文尖峰？
大型筆記庫上的 `obsidian_list_files_in_vault`（數千條路徑）以及一次拉取數十篇完整 Markdown 筆記的 `obsidian_batch_get_file_contents`。務必優先限縮到子目錄（`obsidian_list_files_in_dir`）並先檢視 Frontmatter。

### 4. `mcp-obsidian` 與 `gbrain` 在 Token 效率上相比如何？
`mcp-obsidian` 在第 1 輪消耗較少（15 個工具 `2,714` tokens 相比 [GBrain MCP](../tools/gbrain.md) 的 9 個工具 `3,471` tokens），主要原因在於 Obsidian 傳遞的是簡單的 Markdown 路徑與純文字，而非深層巢狀的實體 / 論點 `parameters` 樹（佔 GBrain 體積的 `85.4%`）。

---

## 相關評測與索引導覽

- **旗艦總表：** [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評：** [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- **同類別知識庫評測：** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **評測總目錄：** [繁體中文基準總覽](../index.md)
