# n8n MCP（`czlonkowski/n8n-mcp`）Token 基準測試：工作流節點圖與 46 組列舉佔用 13,530 Token，如何直降 97.1%？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [簡體中文](../../zh-CN/tools/n8n.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（僅支援本機 `stdio`、要求 Python `3.11+`、對超 `16KB` 回傳體執行硬截斷且無 Web UI 或遠端 HTTP 代理），並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

透過 `czlonkowski/n8n-mcp` 讓 AI 開發助手自動建立工作流、查詢節點文件、搜尋範本與排查執行紀錄，確實能把自動化編排能力大幅提升——然而在 JSON Schema 內直接建模有向節點圖，卻也伴隨高昂的結構性稅負。在針對 `n8n-mcp@2.106.0` 進行 **公開倉庫實查估算** 後，這座 **29 個工具** 的伺服器還沒檢視任何一條工作流，每輪便固定消耗 **13,530 tokens/輪**（平均每個工具 **467 tokens**）。

由於這份 Schema 高達 **75.2%**（`10,179` tokens）位於巢狀 `inputSchema` 結構樹與 `46` 組列舉，而非可隨意刪減的散文說明，僅靠靜態精簡只能壓低 **33.6%**（`13,530` → `8,989` tokens）。將 `czlonkowski/n8n-mcp` 納入 `hardfence mcp-diet` 折疊後，常駐第 1 輪負載才得以壓縮至 **387 tokens/輪**（**-97.1%**）。

---

## 數據來源與量化基準摘要

| 指標項目 | 擷取估算值 | 證據與口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **公開倉庫實查估算** | 自公開程式碼倉庫與 npm 建置產物靜態擷取 `tools/list` Schema |
| **目標倉庫** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp`（`commit 12fa823e7c5053fb3d739394ac2cb81400688846`，`n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`） |
| **註冊工具數** | `29` 個 | 整合節點目錄探索、範本搜尋、資料表與工作流管理員工具 |
| **原始冷啟動 Schema** | `13,530` tok/輪 | 頂層 `description` 佔 `2,800`、`inputSchema` 佔 `10,179`（75.2%），含 `236` 個屬性 |
| **單工具平均體積** | `467` tok | 受工作流圖 AST 與 `46` 組列舉（共 `213` 個列舉值）拉高 |
| **精簡後 Schema 體積** | `8,989` tok/輪 | 經 `minify_tool_schema()` 僅降 `-33.6%`，因結構列舉與節點圖佔主導 |
| **折疊後開銷（`mcp-diet`）** | **`387`** tok/輪 | 透過 `mcp_discover` + `mcp_invoke` 微核心降幅達 **97.1%** |
| **主要膨脹驅動** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 7 層深度的 `nodes[]`/`connections{}` 結構 + 13 動作資料表列舉 |

---

## 第一層帳單拆解：為何 `czlonkowski/n8n-mcp` 首輪消耗 13,530 Tokens

檢視 `dist/mcp/tools.js` 與 `tools-n8n-manager.js`，可以看見 n8n 自動化 Schema 難以靠單純刪字壓縮的原因：

1. **工作流節點圖與資料表 Schema（`Deep schemas`，`inputSchema` 佔 `10,179` tokens）：**
   - `n8n_create_workflow`（原始 `845` / 精簡 `646` tokens）以 **33 個屬性** 達到 **JSON 深度 `7`**，用來定義 `nodes[]`、`connections{}` 與工作流執行 `settings` 列舉。
   - `n8n_manage_datatable`（原始 `987` / 精簡 `708` tokens）同樣深達 **深度 `7`**，塞入 `21` 個屬性、型別化欄位列舉，以及包含 **13 種動作的 `action` 列舉**（`createTable`、`listTables`、`getTable`、`updateTable`、`deleteTable`、`getRows`、`insertRows`、`updateRows`、`upsertRows`、`deleteRows` 等）。
   - `n8n_test_workflow`（原始 `995` / 精簡 `561` tokens）再加入 `16` 個屬性與 `4` 組列舉（`14` 個值），供 Webhook、聊天與表單觸發模擬使用。
2. **46 組列舉共計 213 個列舉值（`Redundant enums`）：** 連唯讀搜尋工具也夾帶重型列舉——`search_templates`（`792` tokens）內嵌 `4` 組共 **27 個值**（`searchMode`、`fields`、`task`、`complexity`），而 `n8n_workflow_versions`（`846` tokens）則內嵌一段 `981` 字元的 6 模式說明（`list`、`get`、`rollback`、`delete`、`prune`、`diff`）。
3. **為何精簡停在 -33.6%：** 移除敘述說明僅能將 `13,530 → 8,989` tokens，留下將近 `9,000` tokens 無法刪減的節點圖結構與列舉值。唯有按需折疊（`mcp-diet`、`mcp-compressor`、`mcpproxy-go` 或 `defer_loading`）能將第 1 輪開銷壓到 `400` tokens 以下。

### `czlonkowski/n8n-mcp` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 膨脹成因 |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` 個屬性 + `4` 組觸發 / 模式列舉（`14` 個值） |
| `n8n_manage_datatable` | `987` | `708` | 深度 `7`、`21` 個屬性、**13 動作列舉** + 型別化欄位定義 |
| `n8n_workflow_versions` | `846` | `452` | `981` 字元 6 模式（`list`/`get`/`rollback`/`delete`/`prune`/`diff`）說明 |
| `n8n_create_workflow` | `845` | `646` | 深度 `7` 的工作流圖（橫跨 `33` 屬性的 `nodes[]`、`connections{}`、`settings` 列舉） |
| `search_templates` | `792` | `592` | `4` 組合計 `27` 個值的列舉（`searchMode`、`fields`、`task`、`complexity`） |

---

## 第二層成本風險：20–80KB 節點圖傾倒與執行追蹤

對於 n8n 代理而言，**第二層（`tools/call` 回傳負載）** 的 Token 倍增效應往往比第一層還要驚人：

- **未經篩選的完整工作流與範本圖（`n8n_get_workflow`、`get_template`）：** `n8n_get_workflow` 與 `get_template` 的 Schema 皆未提供 `limit` 或 `fields` 投影參數。拉取單一 30 節點的正式環境工作流或社群範本時，就會回傳**整張節點 JSON 圖**——每個節點的 `parameters`、憑證參照、便利貼 Markdown、畫布座標與 `typeVersions`——單次呼叫便常產生 **20KB–80KB 的 JSON**，並在後續每一輪編輯對話中反覆重播。
- **無上限的執行明細與節點中繼資料（`n8n_executions`、`get_node`、`n8n_manage_datatable`）：** 呼叫 `n8n_executions` 時若缺乏嚴格的項目上限，會回吐失敗執行中每個節點的完整輸入 / 輸出 JSON；`get_node` 除非限制 `detail` 與 `maxPropertyResults`，否則會傾倒龐大屬性目錄；`n8n_manage_datatable(action="getRows")` 亦可能一次倒出整張資料表列陣列。

### n8n MCP 第二層實務防護措施

1. **優先採用增量局部更新（`n8n_update_partial_workflow`）：** 節制讀取完整工作流，改以 `n8n_update_partial_workflow` 套用精準修補操作，避免反覆拉取並重寫整份工作流 JSON 圖。
2. **為診斷與資料表強制設定嚴格上限：** 在 `n8n_executions` 傳入 `limit`、`itemsLimit` 與 `errorItemsLimit`；在 `get_node` 限制 `detail` 與 `maxPropertyResults`；在 `search_templates` 傳入窄化的 `fields` + `limit`；並在 `n8n_manage_datatable` 搭配 `limit`/`cursor` 使用 `returnType="id"` 或 `"count"`。
3. **以 `16KB` 截斷或 **Terse** 保護對話紀錄：** 將 `czlonkowski/n8n-mcp` 包裝於 `hardfence mcp-diet` 後方可把第 1 輪降至 `387` tokens（`-97.1%`），並在意外出現 `n8n_get_workflow` 大圖傾倒時觸發確定性 `>16KB` 安全截斷；若須頻繁完整檢視多行資料表或執行陣列，可再疊加 **Terse** 進行無損結構壓縮。

---

## 6 款主流 MCP 省 Token 方案對比（n8n 工作流）

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Claude API / Claude Code | 無法跨 Cursor / Codex 復用，也不控管 80KB 工作流 JSON |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 + HTTP | 第一層 + 可選 `--shrinkfit` | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用 | 連接遠端 HTTP n8n MCP 時相當合適，無離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 兼顧 BM25 探索與 TPA 防投毒，個人輕量部署守護程序偏重 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker + Web UI 按 Workspace 隔離 | 工作區級實體隔離 | 取決於工作區拆分粒度 | Node.js + Docker Compose + Web GUI | 通用 | 可隔離「Automation Ops」工作區，但啟用該區仍載入 `13.5k` |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損結構化編碼壓縮 JSON 回傳 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 基準 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少 `13,530` 第一層稅負**，須搭配折疊代理 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層 + `>16KB` 封頂 + 稽核 | n8n 降 **97.1%**（`13,530 → 387`）；5 項基準 `193` 工具 `99,331 → 387`（**-99.6%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP 代理），超 `16KB` 硬截斷而非無損編碼 |

### `hardfence` 在 n8n 場景的誠實架構取捨

- **僅支援本機 `stdio`（無 Web UI 或遠端 HTTP 代理）：** `hardfence mcp-diet` 需要 Python `3.11+` 且僅針對本機 `stdio` 伺服器（如 `npx -y n8n-mcp`）；若你的 n8n MCP 伺服器部署於遠端 Streamable HTTP / SSE 驗證之後，請改用 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **MetaMCP**。
- **`>16KB` 截斷會裁切大型工作流 JSON：** 若你的工作流確實需要在上下文中保留整份 40KB 的 `n8n_get_workflow` 節點圖，`hardfence` 的 `16KB` 硬截斷護欄會加以裁切並給予提示——在該情境下，請將第一層折疊器與 **Terse** 結合，或改為擷取目標子工作流並使用 `n8n_update_partial_workflow`。

---

## 60 秒本機自我稽核與組態建議

```bash
# 1. 離線測量 n8n-mcp 與 CRM、CMS 及資料庫伺服器的共掛開銷
uvx hardfence mcp-audit

# 2. 檢視近 7 天紀錄中 20–80KB n8n_get_workflow 節點圖的重播耗損
uvx hardfence autopsy --days 7
```

- **跨系統自動化堆疊：** 將 `czlonkowski/n8n-mcp`（`13,530` tok）與 [Home Assistant MCP](./home-assistant.md)（`88,301` tok）、[HubSpot MCP](./hubspot.md)（`11,753` tok）及 [Stripe MCP](./stripe.md)（`6,357` tok）共同掛載，原始合計達 **`119,941` tokens**（橫跨 `159` 個工具）——將整套堆疊納入 `mcp-diet` 後，第 1 輪 Schema 便直接壓縮至 **387 tokens/輪**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 `czlonkowski/n8n-mcp` 僅有 29 個工具卻消耗 13,530 tokens？
因為高達 **75.2%**（`10,179` tokens）位於深層巢狀的 `inputSchema` 工作流 / 資料表圖結構（深度達 `7` 的 `nodes[]`、`connections{}`），以及橫跨 `n8n_test_workflow`、`n8n_manage_datatable` 與 `n8n_create_workflow` 等工具的 **`46` 組列舉（共 `213` 個值）**。

### 2. 為什麼移除工具描述依然無法解決 `n8n-mcp` 的 Schema 成本？
就算剝除全部敘述散文，`minify_tool_schema()` 依然會留下 **`8,989` tokens**（-33.6%）的結構化 JSON 節點圖 Schema 與列舉清單。唯有透過 `mcp-diet` 折疊（`387` tokens，**-97.1%**），才能徹底把未使用的定義移出第 1 輪。

### 3. 為什麼 `n8n_get_workflow` 會在工作階段中段造成巨大 Token 尖峰？
`n8n_get_workflow` 與 `get_template` 在 Schema 中均無 `fields` 或 `limit` 參數——擷取一座多分支工作流會把整份 `20KB–80KB` 節點圖 JSON 倒進上下文，並在後續每一輪持續重傳。進行修改時請優先採用 `n8n_update_partial_workflow`。

### 4. 若需要頻繁編輯大型 n8n 工作流並檢查執行日誌，哪種工具組合最理想？
在第一層使用 `hardfence mcp-diet`、**Atlassian `mcp-compressor`** 或 Anthropic `defer_loading` 消除 `13,530`-token 冷啟動稅負，並在查詢執行紀錄或資料表時傳入嚴格的 `limit` / `itemsLimit` / `detail` 上限（或於其上疊加 **Terse**）。

---

## 相關評測與索引導覽

- **旗艦總表：** [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評：** [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- **同類別工具評測：** [Home Assistant MCP](./home-assistant.md) · [HubSpot MCP](./hubspot.md) · [Stripe MCP](./stripe.md) · [Shopify Dev MCP](./shopify.md)
- **評測總目錄：** [繁體中文基準總覽](../index.md)
