# Google Drive MCP Token 基準測試：42,764 Tokens、131 工具五合一綑綁與重複別名陷阱

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [簡體中文](../../zh-CN/tools/google-drive.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

許多工程師預期安裝 `piotr-agier/google-drive-mcp`（`@piotr-agier/google-drive-mcp@2.14.1`）只是增加幾個雲端硬碟檔案讀寫工具，但實際擷取其 `createMcpServer()` 完整定義後卻會大吃一驚：它一口氣註冊了 **131 個工具**，在第一輪冷啟動便消耗 **42,764 tokens/輪**。深入拆解這 131 份 Schema 可以看到**三重疊加反模式**——打著 Drive 名義塞入五套 Google Workspace 產品、一字不差的重複別名結構，以及直接擊穿 Cursor 40 工具建議上限與 OpenAI 128 函式硬上限的工具總數。

---

## 數據來源與核心基準指標

| 評估維度 | 擷取估算值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **公開倉庫實查估算** | `piotr-agier/google-drive-mcp`（commit `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`，npm `@piotr-agier/google-drive-mcp@2.14.1`，透過 `InMemoryTransport` 擷取 `createMcpServer()`） |
| **註冊工具數** | **131 個** | 超越 Cursor 的 40 工具上限（3.3 倍）與 OpenAI 的 128 函式硬上限 |
| **原始 Schema 體積（第一層）** | **42,764 tokens / 輪** | 單工具平均 **326 tokens**（`inputSchema` 佔 `34,754`，`description` 佔 `5,597`） |
| **僅做 Schema 精簡壓縮** | **29,624 tokens / 輪** | 靜態精簡雖可省 **-30.7%**，但首輪仍殘留近 3 萬 Token 且工具數未減 |
| **折疊後開銷（`mcp-diet`）** | **387 tokens / 輪** | 第一層降幅 **99.1%**（每輪立省 `42,377` tokens） |
| **主要膨脹標籤** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 最大巢狀深度 **9 層**，含 **75 組列舉（294 個列舉值）** |

---

## 第一層 Schema 診斷：三重疊加的膨脹反模式

針對 `piotr-agier/google-drive-mcp` 全部 131 個工具定義逐一解構，可以看到三大典型結構病灶：

1. **「Drive」名義下綑綁五套 Google Workspace 產品（131 工具）：** 這座伺服器實際掛載了 **Google Drive（30 工具）**、**Google Docs（36 工具）**、**Google Sheets（34 工具）**、**Google Slides（25 工具）** 以及 **Google Calendar（6 工具）**。就算你只想在雲端硬碟裡搜尋一份 PDF，第一輪也必須把 34 個試算表樣式介面與 25 個簡報版面介面全數塞入系統前綴。
2. **完全重複的別名 Schema（單一功能雙倍計費）：** 多個相容別名直接複製了整套龐大的 `inputSchema`：
   - `formatGoogleDocParagraph`（**1,793** tokens）在說明中明確標註為 `applyParagraphStyle`（**1,863** tokens）的別名——兩者完整重複同一份包含 28 個屬性、8 組列舉（34 個值）的段落排版參數樹！
   - `formatGoogleDocText`（**648** tokens）同樣鏡像複製了 `applyTextStyle`，`addSheet`（**160** tokens）則直接重複包裝了 `addSpreadsheetSheet`。
3. **靜默擊穿用戶端工具數量上限：** 僅僅掛載這單一伺服器（**131 個工具**），便已經超越 OpenAI API 的 128 函式硬上限，更超過 Cursor 40 工具建議線的 3 倍以上，極易導致用戶端截斷錯誤或模型選錯工具。

### `piotr-agier/google-drive-mcp` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要膨脹成因 |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1,863** | 1,412 | 28 個 Docs 段落對齊、框線、底紋屬性與 8 組列舉（34 個值） |
| `formatGoogleDocParagraph` | **1,793** | 1,412 | `applyParagraphStyle` 的完全重複別名，攜帶一模一樣的 `inputSchema` |
| `styleDocTable` | **1,433** | 1,061 | 深層巢狀的文件儲存格內距、RGB 框線色彩與範圍結構 |
| `updateGoogleSheetIfUnchanged` | **1,083** | 414 | 條件併發驗證說明加上 A1 儲存格矩陣更新結構 |
| `getGoogleSheetCells` | **756** | 407 | 多區域 A1 範圍語法、值算繪模式與格線中繼資料開關 |

---

## 第二層風險：執行時期回傳體膨脹（`tools/call`）

一旦 AI 代理開始讀寫文件或試算表，第二層工具呼叫回傳體的膨脹速度同樣驚人：

- **逐儲存格吐出的試算表矩陣（`getGoogleSheetCells`）：** 讀取較大範圍的試算表時，系統會為每個儲存格回傳 A1 座標、公式、`formattedValue` 與樣式字典，實務表單動輒膨脹至 `20KB–80KB`。
- **整份文件與簡報 JSON 樹（`getGoogleDocContent`、`getGoogleSlidesContent`）：** 未經分頁直接讀取整份 Docs 或 Slides 會把結構元素樹、行內樣式區段與講者備忘錄全部灌入對話歷史。
- **未限流的資料夾列舉（`listFolder`、`search`）：** 若未傳入嚴格的 `pageSize` 與 `q` 過濾條件，單次目錄搜尋就會回傳數百筆檔案的權限與擁有者陣列。

**第二層實務防護措施：**
- 讀取文件優先採用分頁介面（`readGoogleDocPaginated` / `getGoogleDocContentPaginated`），讀取試算表務必限定緊湊的 A1 範圍（例如 `Sheet1!A1:F50`）。
- 呼叫 `listFolder` 與 `search` 時傳入精確的 `q` 查詢條件與較小的 `pageSize`。
- 維持 `mcp-diet` 的 **16KB** 截斷護欄啟用；若需高頻拉取大型試算表儲存格陣列且要求無損格式，建議於內層疊加 **Terse**。

---

## 6 款主流 MCP 省 Token 方案客觀對比

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | `defer_loading` 按需延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Anthropic API / Claude Code | 無法解決 Cursor / OpenAI 用戶端超限問題 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 | 第一層：Schema | 省 **70%–97%** Schema | Rust / Python / TS 編譯依賴 | 通用（支援 `stdio` / HTTP / OAuth） | 僅代理層壓縮（含 `--shrinkfit`），缺離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 按需檢索繞過 40/128 上限 | 編譯態 Go 守護程序 + Web UI | 通用 | 獨立背景守護程序較重，不壓縮回傳體 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 視覺化閘道 + 逐工具開關 / 隔離 | 工作區級隔離 | 取決於人工開關力度 | Docker / Node.js + 後端資料庫 + Web GUI | 通用（集中分發） | 工作區內不會自動按輪折疊，須手動關閉百餘工具 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損緊湊結構編碼（`__terse_table__`） | **第二層：回傳體** | 冗餘 JSON 壓小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少 131 工具數量**，單獨使用仍留存 `42,764` 首輪稅 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 本機 `<0.2ms` BM25 折疊 + 截斷 + 剖析 | 第一層 + 16KB 截斷 + 稽核 | Google Drive 降 **99.1%**（`42,764 → 387`） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用標準 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），非 Terse 無損編解碼 |

### 針對 Google Drive MCP 的選型取捨

- **僅使用 Claude Code：** 開啟 Anthropic `defer_loading` 即可緩解大部分首輪 Schema 擁堵，但跨端切換到 Cursor 或 OpenAI 相容的 128 工具用戶端時仍會撞上上限。
- **跨多用戶端且需大回傳體緩衝：** Atlassian `mcp-compressor` 透過 `get_tool_schema` + `invoke_tool` 規避工具數上限，並支援 Streamable HTTP / OAuth，搭配 `--shrinkfit`（>20k 字元回收）能接住大型試算表回傳。
- **需要安全隔離與繞過 40/128 上限：** `mcpproxy-go` 是專門針對工具數超限與工具投毒攻擊（TPA）隔離防護的 Go 閘道方案。
- **想手動永久停用 Slides / Calendar 子集：** MetaMCP 的網頁端逐工具開關能直接關掉不需要的 31 個簡報與行事曆工具，但剩下的 100 個工具仍需搭配按需 BM25 折疊。
- **高頻讀取大型 Google Sheets 網格：** **Terse** 對試算表儲存格 JSON 陣列的壓縮率極高，但必須疊加在第一層折疊代理後方才能消除首輪 `42,764` tokens 稅負。
- **零依賴全自動折疊 + 繞過工具上限：** `hardfence` 的 `mcp-diet` 將全部 131 個工具折疊為 `mcp_discover` + `mcp_invoke`（**387 tokens/輪，降幅 -99.1%**），一次解決 `42,764` tokens 帳單與 40/128 工具上限問題。**誠實短板說明：** `mcp-diet` 目前僅支援本機 `stdio`（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 **Python 3.11+**，且對超過 **16KB** 的回傳採硬截斷加分頁提示，而非 Terse 式的無損結構編碼。

---

## 60 秒本機自測與落地步驟

離線掃描本機 Google Drive MCP 是否已佔用超過 4 萬 Token 或逼近用戶端工具上限：

```bash
uvx hardfence mcp-audit
```

稽核近 7 天歷史工作階段紀錄，區分耗損來自首輪 `42,764` tokens 前綴快取失效，或是 `getGoogleSheetCells` / `getGoogleDocContent` 大回傳重播：

```bash
uvx hardfence autopsy --days 7
```

1. **第一層必選動作：** 將 `piotr-agier/google-drive-mcp` 接入 `mcp-diet`（`387` tok/輪）、`mcp-compressor`、`mcpproxy-go` 或 Claude `defer_loading`。
2. **第二層防護：** 文件統一分頁讀取、試算表嚴格限制 A1 範圍，大量儲存格讀取情境可於內層疊加 **Terse**。

---

## 常見問題解答（FAQ）

### 1. 為什麼一個 Google Drive MCP 會多達 131 個工具、42,764 tokens？
因為 `piotr-agier/google-drive-mcp` 實際上把 Drive（30）、Docs（36）、Sheets（34）、Slides（25）和 Calendar（6）五套產品全數打包進同一座 MCP 伺服器中，甚至還保留了如 `formatGoogleDocParagraph`（`1,793` tokens）完整複製 `applyParagraphStyle`（`1,863` tokens）的重複別名介面。

### 2. 為什麼在 Cursor 或 OpenAI 類模型中掛載它經常失敗或遺失工具？
**131 個工具**已直接超越 OpenAI 的 128 函式硬上限，也是 Cursor 40 工具建議上限的 3.3 倍。透過 `hardfence mcp-diet`（僅暴露 2 個元工具 / `387` tokens）或 `mcpproxy-go` 進行 BM25 折疊後，即可在只佔用 2–5 個工具槽位的情況下完整檢索並呼叫全部 131 項能力。

### 3. 只做 Schema 精簡能解決 Google Drive MCP 的問題嗎？
無法徹底解決。精簡後體積仍剩 **29,624 tokens**（僅降 -30.7%），而且全部 131 個工具依然處於註冊狀態，仍舊會擊穿 128 函式上限；必須搭配第一層按需折疊才能降至 **387 tokens/輪（-99.1%）**。

### 4. Google Drive MCP 與 Gmail MCP 的膨脹成因有何不同？
兩者正好代表兩種極端：`piotr-agier/google-drive-mcp` 靠 131 個多產品平鋪介面堆出 `42,764` tokens（均值 `326`/工具）；而 [Gmail MCP](../tools/gmail.md) 雖然僅有 `14` 個工具，卻高達 `14,167` tokens（均值 `1,012`/工具），根源在於單一工具 7,500 字元級的長篇操作手冊與 Pydantic `anyOf` 可空聯合結構。兩者接入 `mcp-diet` 後皆可達到 97%–99% 以上的節省幅度。

---

## 相關評測與索引導覽

- **旗艦總表：** [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評：** [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- **同類別工具評測：** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **評測總目錄：** [繁體中文基準總覽](../index.md)
