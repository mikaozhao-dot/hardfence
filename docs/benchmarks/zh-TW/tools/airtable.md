# Airtable MCP Token 基準測試：5,569 Tokens、36.2% `outputSchema` 中繼資料噪訊與欄位投影實務

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/airtable.md) | [簡體中文](../../zh-CN/tools/airtable.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

表面上看，`airtable-mcp-server` 顯得相當克制：**16 個工具**合計 **5,569 tokens/輪**（平均每個工具 `348` tokens），全庫 16 條工具描述加總甚至僅有 **200 tokens**。然而檢視本機實際回傳的 `tools/list` 負載後，卻會發現它在整批知識庫與 SaaS 工具中擁有**最高的中繼資料與文本比例**——整整 **36.2%（`2,015` tokens）** 的首輪預算全是非輸入參數協議開銷（`outputSchema`、`annotations`、`execution`、`title`），其中僅 `outputSchema` 一項就消耗了 **1,634 tokens（29.3%）**。

---

## 數據來源與核心基準指標

| 評估維度 | 本機實測值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | `mcp_probe.probe_server`：`AIRTABLE_API_KEY=... npx -y airtable-mcp-server` |
| **註冊工具數** | **16 個** | `list_records`, `search_records`, `list_bases`, `list_tables`, `describe_table`, `get_record`, `create_record`, `update_records`, `delete_records`, `create_table`, `update_table`, `create_field`, `update_field`, `create_comment`, `list_comments`, `upload_attachment` |
| **原始 Schema 體積（第一層）** | **5,569 tokens / 輪** | 單工具平均 **348 tokens** |
| **精簡後 Schema 體積** | **2,541 tokens / 輪** | 僅剝離 `outputSchema` 與 MCP 中繼資料即可立刻降低 **-54.4%** |
| **折疊後開銷（`mcp-diet`）** | **387 tokens / 輪** | 第一層降幅 **93.1%**（每輪節省 `5,182` tokens） |
| **主要膨脹標籤** | `Deep schemas`, `Metadata noise` | `description` 總計僅 `200` tok，非輸入參數中繼資料卻高達 `2,015` tok（**36.2%**） |

---

## 第一層 Schema 診斷：200 Token 極簡描述 vs 2,015 Token 中繼資料

將 `airtable-mcp-server` 與描述偏冗長的 [Obsidian MCP](../tools/obsidian.md)（描述佔 30.7%）或 OpenAPI 巨獸 [Notion MCP](../tools/notion.md)（93.8% 位於 `inputSchema`）對照，會看見截然不同的膨脹輪廓：

- **極度精簡的工具描述（全庫合計 `200` tokens）：** 16 個工具平均每條 `description` 僅 **12.5 tokens**——其中 `list_records` 的描述本身就只有 7 個 Token。
- **`2,015` tokens（36.2%）純協議中繼資料：** 在 `2,821` tokens 的 `inputSchema`（最大深度 `7` 層，含 `3` 組共 `8` 個列舉值）之外，每個工具都附帶了四個非輸入參數 MCP 欄位：
  - `outputSchema`：**`1,634` tokens（佔整座伺服器 29.3%）**，用來描述多數 MCP 用戶端在工具呼叫提示中甚至不會呈現的 JSON 回傳形狀。
  - `annotations`：**`175` tokens**（`readOnlyHint`、`destructiveHint` 等提示旗標）。
  - `execution`：**`144` tokens**（`taskSupport` 任務執行中繼資料）。
  - `title`：**`62` tokens** 的冗餘顯示標題。
- **精簡與折疊曲線：** 正因為 `outputSchema` 與中繼資料比重極高，單靠靜態精簡即可砍掉 Airtable **-54.4%**（`5,569 → 2,541` tokens）；透過 `mcp-diet` 按需折疊則更進一步削減 **93.1%** 至 **387 tokens/輪**。

### `airtable-mcp-server` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要膨脹成因 |
| :--- | ---: | ---: | :--- |
| `list_records` | **528** | 287 | 7 個 Token 的極簡描述 + 篩選排序 `inputSchema` + 冗長 `outputSchema` |
| `describe_table` | **471** | 153 | 龐大的 `outputSchema` 欄位選項定義（移除中繼資料後立降 **-67.5%**） |
| `list_tables` | **449** | 123 | `detailLevel` 列舉加上過度膨脹的 `outputSchema`（精簡降 **-72.6%**） |
| `upload_attachment` | **444** | 261 | 巢狀附件負載結構與回傳中繼資料包袱 |
| `list_comments` | **432** | 161 | 留言討論串 `outputSchema` 與分頁欄位（精簡降 **-62.7%**） |

---

## 第二層風險：執行時期回傳體膨脹（`tools/call`）

在實際營運的 Airtable Base 中，第二層資料傾倒的體積很快就會壓過首輪 `5,569` tokens：

1. **未經欄位投影的 `list_records` 傾倒：** 呼叫 `list_records` 時若未傳入 `fields[]`、`maxRecords` 或 `filterByFormula`，一次就會拉回 100 筆以上完整紀錄——夾帶多行富文字欄位、含縮圖中繼資料的附件 URL 陣列，以及關聯紀錄 ID 陣列，並在每一筆紀錄重複同一套欄位名稱。
2. **全量 `detailLevel` 資料表結構傾倒（`list_tables`）：** 對擁有多張資料表的 Base 一次請求完整細節，會把所有單選 / 多選選項 ID、色彩與欄位設定 JSON 物件全數吐回上下文。

**第二層實務防護措施：**
- 呼叫 `list_records` / `search_records` 時務必傳入 `fields` 欄位投影陣列、緊湊的 `maxRecords`（例如 `10–25`）與 `filterByFormula` 篩選式。
- 探索 Base 結構時，先以低細節層級呼叫 `list_tables`，定位目標後再針對單張資料表呼叫 `describe_table`。
- 維持 `mcp-diet` 的 **16KB** 截斷護欄啟用；若須高頻拉取結構整齊的 Airtable 多行紀錄列表並維持無損，建議於內層疊加 **Terse**（`__terse_table__`）。

---

## 6 款主流 MCP 省 Token 方案客觀對比

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | `defer_loading` 按需延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Anthropic API / Claude Code | 不支援 Cursor / Codex / Antigravity，不壓縮紀錄回傳列 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 | 第一層：Schema | 省 **70%–97%** Schema | Rust / Python / TS 編譯依賴 | 通用（支援 `stdio` / HTTP / OAuth） | 僅代理層壓縮（含 `--shrinkfit`），缺離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始負載 | 編譯態 Go 守護程序 + Web UI | 通用 | 獨立背景守護程序較重，不壓縮表格回傳體 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 視覺化閘道 + 工作區實體隔離 | 工作區級隔離 | 取決於工作區拆分粒度 | Docker / Node.js + 後端資料庫 + Web GUI | 通用（集中分發） | 啟用的工作區內部不會自動進行 BM25 折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損緊湊結構編碼（`__terse_table__`） | **第二層：回傳體** | 冗餘紀錄陣列壓小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不折疊初始 Schema**，單獨用仍留存 `5,569` 首輪稅 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 本機 `<0.2ms` BM25 折疊 + 截斷 + 剖析 | 第一層 + 16KB 截斷 + 稽核 | Airtable 降 **93.1%**（`5,569 → 387`） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用標準 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），非 Terse 無損編解碼 |

### 針對 Airtable MCP 的選型取捨

- **僅使用 Claude Code：** 開啟 `defer_loading` 無須額外本機代理即可節省首輪開銷，但面對未做欄位投影的 `list_records` 長 JSON 陣列，仍須仰賴提示詞或分頁約束。
- **需同時連接遠端 HTTP / OAuth 服務：** 若同時操作本機 Airtable 與遠端 HTTP MCP，Atlassian `mcp-compressor` 是跨用戶端的穩健選擇，其 `--shrinkfit`（>20k 字元）也能接住超長的 `list_records` 傾倒。
- **與未受信任的社群 MCP 混用：** 當 Airtable 與外部社群工具共用同一份 `.mcp.json` 且需要 TPA 投毒隔離審批時，`mcpproxy-go` 會非常實用。
- **依場景隔離營運表與開發程式庫：** MetaMCP 適合在純寫程式時把「營運與 Airtable」工作區整個關掉；不過一旦開啟該工作區，全部 `5,569` tokens 仍會在無 BM25 折疊下全量載入。
- **高頻批次讀取紀錄列表：** 對 Airtable 的第二層輸出極其有效！正因 `list_records` 會吐出數十筆結構完全相同的 `{id, createdTime, fields: {...}}` 物件，**Terse** 的 `__terse_table__` 能無損消除重複欄位名稱——只要將它疊加在第一層折疊器後方，就能連同 `5,569` tokens 的 Schema 稅負一併歸零。
- **零依賴折疊 + 帳單剖析：** `hardfence` 的 `mcp-diet` 一次消除全部 `2,015` tokens 的 `outputSchema` 與中繼資料噪訊，將 Airtable 從 **5,569 → 387 tokens/輪（-93.1%）**。**誠實短板說明：** `mcp-diet` 目前僅支援本機 `stdio`（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理）、要求 **Python 3.11+**，且對超過 **16KB** 的回傳採硬截斷加分頁提示，而非 Terse 式的無損結構編碼。

---

## 60 秒本機自測與落地步驟

離線測量 Airtable 本機第一層 Schema 與中繼資料佔比：

```bash
uvx hardfence mcp-audit
```

稽核近 7 天歷史工作階段紀錄，確認 Token 消耗主要來自首輪 Schema 開銷，還是未投影 `list_records` 的多輪重播：

```bash
uvx hardfence autopsy --days 7
```

1. **第一層清理：** 透過 `mcp-diet`（`387` tok/輪）、`mcp-compressor`、`mcpproxy-go` 或 Claude `defer_loading` 折疊 `airtable-mcp-server`。
2. **第二層最佳化：** 呼叫 `list_records` 務必指定 `fields[]` + `maxRecords` + `filterByFormula`，高頻查詢寬表時於內層疊加 **Terse**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 Airtable MCP 的描述總共只有 200 tokens，精簡後卻能大降 54.4%（5,569 → 2,541）？
16 個工具的 `description` 合計僅 `200` tokens（`list_records` 甚至只有 7 tokens！）。真正的體積集中在 **36.2%（`2,015` tokens）** 的非輸入參數 MCP 中繼資料——主要是 `outputSchema`（`1,634` tokens）、`annotations`（`175`）、`execution`（`144`）與 `title`（`62`）。靜態精簡能立刻剝除這層中繼資料，而 `mcp-diet` 折疊則能進一步砍掉 **93.1%** 至 **387 tokens/輪**。

### 2. 為什麼 `list_records` 在第一層只佔 528 tokens，卻依然是預算殺手？
只要呼叫 `list_records` 時漏掉 `fields[]` 欄位投影或 `maxRecords`，第二層回傳體就會一次倒出上百筆含附件 URL、長富文字與重複欄位鍵名的完整紀錄，並在後續每一輪對話中不斷重播計費。

### 3. Terse 與 `airtable-mcp-server` 搭配效果好嗎？
相當出色。Airtable 結構整齊的 `{id, createdTime, fields}` 紀錄陣列非常契合 Terse 在第二層的無損 `__terse_table__` 序列化，特別建議疊加在 `hardfence mcp-diet` 或 `mcp-compressor` 等第一層折疊代理後方使用。

### 4. Airtable MCP 與 Notion MCP、Supabase MCP 相比體量如何？
Airtable（`16` 工具、`5,569` tokens）的首輪體積不到 [Notion MCP](../tools/notion.md)（`24` 工具、`23,921` tokens）的四分之一，也接近 [Supabase MCP](../tools/supabase.md)（`37` 工具、`10,500` tokens）的一半；不過它與 [Confluence MCP](../tools/confluence.md) 一樣具有偏高的 `outputSchema` 與中繼資料比重（`36.2%` 相比 `19.9%`）。

---

## 相關評測與索引導覽

- **旗艦總表：** [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評：** [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- **同類別資料與辦公評測：** [Notion MCP](../tools/notion.md) · [Supabase MCP](../tools/supabase.md) · [Google Drive MCP](../tools/google-drive.md)
- **評測總目錄：** [繁體中文基準總覽](../index.md)
