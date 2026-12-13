# Home Assistant MCP（`homeassistant-ai/ha-mcp`）Token 基準測試：87 工具、88,301 Tokens/輪與 403 個 `anyOf` 可空區塊

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [簡體中文](../../zh-CN/tools/home-assistant.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（僅支援本機 `stdio`、要求 Python `3.11+`、對超 `16KB` 回傳體執行硬截斷且無 Web UI 或遠端 HTTP 代理），並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

`homeassistant-ai/ha-mcp` 是**分類 3 與分類 4 全部工具中總 Schema 體積第一名**——也是**整份 50 工具基準總表中的第二大巨型伺服器**。在針對其預設全量目錄（`ENABLE_TOOL_SEARCH=false`）進行 **公開倉庫實查估算** 後，`ha-mcp` 共註冊了 **87 個工具**，每輪合計高達 **88,301 tokens/輪**（單工具平均 **1,015 tokens/工具**）。

這單一伺服器尚未查詢任何智慧家庭實體，便已經在第 1 輪吃掉標準 200k 上下文視窗的 **44%**——同時以超過兩倍的數量突破 Cursor 的 40 工具上限。值得注意的是，`ha-mcp` 維護者也意識到了這股體積壓力，並內建了 `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）模式；與此同時，透過 `hardfence mcp-diet` 將 `ha-mcp`（連同其他本機 `stdio` MCP 伺服器）統一折疊，可把整體前置負載壓低至 **387 tokens/輪**（**-99.6%**）。

---

## 數據來源與量化基準摘要

| 指標項目 | 擷取估算值 | 證據與口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **公開倉庫實查估算** | 靜態擷取完整 FastMCP 目錄（預設 `ENABLE_TOOL_SEARCH=false`） |
| **目標倉庫** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp`（`commit 8a94fece772e99be34ad539462a459c8659f5d7e`，`src/ha_mcp/tools/*.py` + `server.py`） |
| **註冊工具數** | `87` 個 | 涵蓋跨領域 Home Assistant 自動化、備份、日誌、應用程式、整合與實體控制 |
| **原始冷啟動 Schema** | `88,301` tok/輪 | 頂層 `description` 佔 `38,960`（44.1%）+ `inputSchema` 佔 `46,645`（52.8%） |
| **單工具平均體積** | `1,015` tok | 分類 3/4 總體積最大（`88.3k`），全榜 50 工具第二大冷啟動體積 |
| **精簡後 Schema 體積** | `30,336` tok/輪 | 經 `minify_tool_schema()` 降 `-65.6%`，但 `30,336` 仍比多數完整堆疊還重 |
| **折疊後開銷（`mcp-diet`）** | **`387`** tok/輪 | 透過 `mcp_discover` + `mcp_invoke` 微核心降幅高達 **99.6%** |
| **主要膨脹驅動** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `403` 個 Pydantic `T \| None` `anyOf` 區塊 + 數千位元組的單體式 docstring |

---

## 第一層帳單拆解：為何 `ha-mcp` 膨脹至 88,301 Tokens

檢視 `src/ha_mcp/tools/*.py` 可找出推升 `88,301`-token 第 1 輪帳單的三股疊加結構力量：

1. **巨型多模式操作說明書（頂層描述共 `38,960` tokens = 44.1%）：** `ha-mcp` 並未將小動作拆分為精簡工具，而是把龐大的操作矩陣全塞進單工具 docstring。僅 `ha_manage_backup` 一項便高達 **`4,208` 原始 tokens**，因為它攜帶了一段 **10,176 字元（`2,795` tokens）的頂層 docstring** 來解釋 3 種作用域 × 9 種備份動作；同樣地，`ha_config_set_helper` 內嵌了 `4,136` 字元頂層說明、`ha_set_integration` 內嵌 `4,018` 字元，`ha_search` 則內嵌 `3,457` 字元。
2. **403 個 FastMCP / Pydantic `T | None` 可空 `anyOf` 包裝（`inputSchema` 佔 `46,645` tokens）：** 在 `635` 個屬性（最大深度 `9`、共 `41` 組列舉含 `154` 個值、`167` 個 `default` 預設值）之間，Python `Optional[...]` 型別註記編譯出了 **`411` 個 `anyOf` 區塊——其中多達 `403` 個都是冗長的 `anyOf: [..., {"type": "null"}]` 樣板**！再加上超長參數描述（`ha_manage_app` 參數說明達 `8,670` 字元、`ha_get_logs` 達 `7,367` 字元、`ha_get_integration` 達 `5,811` 字元），就連**靜態精簡後也只能把 `ha-mcp` 降至 `30,336` tokens**。
3. **原生 `ENABLE_TOOL_SEARCH=true` vs 多伺服器統一折疊：** `ha-mcp` 本身提供了選用的 `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）旗標來緩解這套 8 萬+ 目錄。然而 `ENABLE_TOOL_SEARCH=true` 僅涵蓋 `ha-mcp` 內部——若你的智慧家庭或 Homelab 代理同時掛載了 GitHub、PostgreSQL、[Obsidian MCP](./obsidian.md) 或 Playwright，外部折疊代理（`mcp-diet`、`mcp-compressor`、`mcpproxy-go` 或 `defer_loading`）才能把全部伺服器統一收斂進單一探索層（合計僅 `387` tokens）。

### `homeassistant-ai/ha-mcp` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 膨脹成因 |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4,208` | `1,021` | `10,176` 字元頂層 docstring（`2,795` tok），涵蓋 3 作用域 × 9 種備份動作 |
| `ha_manage_app` | `3,585` | `1,175` | 深度 `9`、`30` 屬性、`23` 組 `anyOf` 聯合定義、`8,670` 字元參數說明 |
| `ha_get_logs` | `3,146` | `1,017` | `7,367` 字元參數散文，涵蓋 system / core / supervisor / addon 日誌模式 |
| `ha_get_integration` | `3,054` | `1,133` | `5,811` 字元參數描述 + 診斷截斷與過濾旗標 |
| `ha_set_integration` | `2,706` | `842` | `4,018` 字元頂層 docstring + 巢狀整合設定流程參數 |

---

## 第二層成本風險：500–2,000 個實體狀態傾倒與無上限讀取工具

即使靠 `ENABLE_TOOL_SEARCH=true` 或 `mcp-diet` 把第一層從 `88,301` 壓縮至 `387` tokens，在真實 Home Assistant 實例上，**第二層（`tools/call` 負載爆炸）** 仍可在兩輪之內塞滿上下文視窗：

- **龐大的實體目錄（`ha_get_overview`、`ha_get_state`、`ha_get_history`、`ha_get_logs`、`ha_get_automation_traces`）：** 實際營運的 Home Assistant 家庭普遍管理著 **500 至 2,000+ 個實體**（Zigbee 感測器、燈具、電錶、氣象實體、媒體播放器）。呼叫 `ha_get_overview`、未過濾的 `ha_get_state` 或未設限的 `ha_get_history` / `ha_get_logs`，會一次灌入數萬位元組的實體屬性、ISO 時間戳記與自動化追蹤樹；而 `ha_get_camera_image` / `ha_get_dashboard_screenshot` 更可能夾帶大型二進位 / 圖片負載。
- **14 個缺乏 `limit`/`offset` 參數的讀取工具：** 包括 `ha_get_app`、`ha_config_get_automation`、`ha_config_get_dashboard`、`ha_config_get_script`、`ha_get_entity`、`ha_list_files`、`ha_config_get_yaml` 與 `ha_get_zone` 在 Schema 中均無分頁上限，會原封不動回傳完整 YAML / JSON 組態。

### `ha-mcp` 內建標記與代理控制的第二層實務減負法

1. **一律傳入 `ha-mcp` 內建的精簡 / 摘要旗標：** 優先使用 `ha_get_logs(source="system", compact=true, limit=20)`、`ha_get_history(summary=true, limit=50, fields=...)` 以及 `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)`，取代預設的全量傾倒。
2. **先窄域搜尋再讀取個別實體：** 以依網域 / 區域過濾的 `ha_search` 查詢先行定位，不要每輪都呼叫全量 `ha_get_overview`。
3. **開啟 `ENABLE_TOOL_SEARCH=true` 或以 `mcp-diet` 包裝：** 切勿將預設 `ENABLE_TOOL_SEARCH=false`（`88,301` tok/輪）直接暴露給 LLM。透過 `hardfence mcp-diet` 包裝可將第 1 輪降至 **387 tokens**（**-99.6%**），並對失控的 `ha_get_history` / `ha_get_logs` 傾倒強制執行 `>16KB` 截斷護欄（若須壓縮超過 16KB 的完整無損實體狀態表，可再疊加 **Terse**）。

---

## 6 款主流 MCP 省 Token 方案對比（Home Assistant 場景）

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Claude API / Claude Code | 無法覆蓋 Cursor / Codex，不壓縮大型實體 JSON |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 + HTTP | 第一層 + 可選 `--shrinkfit` | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用 | 兼顧本機 `stdio` 與遠端 HTTP HA 實例，缺離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 輕鬆繞過 Cursor 40 工具上限並附 TPA 隔離，個人輕量部署守護程序較重 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker + Web UI 按 Workspace 隔離 | 工作區級實體隔離 | 取決於工作區拆分粒度 | Node.js + Docker Compose + Web GUI | 通用 | 隔離出「智慧家庭工作區」後，該工作區內未折疊仍載入 8.8 萬 tokens |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損結構化編碼壓縮 JSON 回傳 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 基準 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少 `88,301` 第一層稅負**，須搭配折疊代理 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層 + `>16KB` 封頂 + 稽核 | HA 降 **99.6%**（`88,301 → 387`）；5 項基準 `193` 工具 `99,331 → 387`（**-99.6%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP 代理），超 `16KB` 硬截斷而非無損編碼 |

### `hardfence` 在 Home Assistant 場景的誠實架構取捨

- **僅支援本機 `stdio`（無遠端 HTTP / OAuth 代理或 Web UI）：** 許多 Home Assistant 部署會把 `ha-mcp` 跑在遠端 NAS 或 Home Assistant Add-on 的 HTTP / SSE 埠上；`hardfence mcp-diet` 需要 Python `3.11+` 且僅能包裹本機 `stdio` 指令。若是遠端 HTTP / OAuth 橋接，請使用 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **`ha-mcp` 內建的 `ENABLE_TOOL_SEARCH=true`**。
- **硬性 `>16KB` 截斷 vs 無損實體陣列：** 對於超過 `16KB` 的數百筆實體狀態表，`hardfence` 會進行截斷並給出分頁提示，而不執行 **Terse** 式的無損鍵名去重編碼。

---

## 60 秒本機自我稽核與組態建議

```bash
# 1. 檢查本機組態中的 ha-mcp 是否仍處於 ENABLE_TOOL_SEARCH=false（88,301 tok/輪）
uvx hardfence mcp-audit

# 2. 查核近 7 天紀錄中的 8.8 萬冷啟動稅負與大型實體歷史傾倒
uvx hardfence autopsy --days 7
```

- **Homelab / 智慧家庭 + 自動化編排組合：** 將 `homeassistant-ai/ha-mcp`（`88,301` tok）與 [n8n MCP](./n8n.md)（`13,530` tok）或 [Obsidian MCP](./obsidian.md)（`2,714` tok）並用時，原始前綴合計超過 `104,545` tokens——納入 `mcp-diet` 後，第 1 輪開銷可統一降為 **387 tokens/輪**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 `homeassistant-ai/ha-mcp` 每輪要消耗 88,301 tokens？
這 `87` 個工具上有三大膨脹源相互疊加：長篇多模式 docstring（`38,960` tokens，以佔 `4,208` tokens 且具 `10,176` 字元說明的 `ha_manage_backup` 為首）、涵蓋 `635` 個屬性的 `46,645` tokens `inputSchema`，以及 FastMCP 注入的 **`403` 個 Pydantic `T | None` `anyOf` 可空包裝區塊**。

### 2. `ha-mcp` 不是已經內建 `ENABLE_TOOL_SEARCH=true` 嗎？
沒錯——設定 `ENABLE_TOOL_SEARCH=true` 後，`ha-mcp` 會切換至 `/catalog/search` 模式，避免一開始就把全數 `87` 個 Schema 倒進上下文（因為預設 `ENABLE_TOOL_SEARCH=false` 要價 `88,301` tokens）。不過原生工具搜尋僅管得到 `ha-mcp` 自身；若你同時掛載多座 MCP 伺服器，`hardfence mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 能將全部目錄統一收斂進單一探索預算（在 `mcp-diet` 下合計僅 `387` tokens）。

### 3. 只靠 Schema 精簡能解決 `homeassistant-ai/ha-mcp` 的膨脹嗎？
遠遠不夠。精簡雖可砍掉 `65.6%`（`88,301 → 30,336` tokens），但 `87` 個工具高達 `30,336` tokens 依然超過 Cursor 的 40 工具上限，且每次冷啟動仍白白浪費 3 萬 tokens。必須採用按需折疊（`387` tokens，**-99.6%**）。

### 4. 如何避免 `ha_get_state` 與 `ha_get_logs` 撐爆第二層上下文？
在 `ha_get_logs` 固定傳入 `compact=true` 與 `limit=20`，在 `ha_get_history` 傳入 `summary=true` 與 `fields` 投影，讀取個別實體前先用窄條件 `ha_search` 篩選，並搭配 `>16KB` 截斷上限（`hardfence mcp-diet`）或無損 JSON 壓縮（**Terse**）。

---

## 相關評測與索引導覽

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類工具評測：[n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
