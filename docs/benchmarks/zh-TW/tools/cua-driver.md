[English](../../en/tools/cua-driver.md) | [簡體中文](../../zh-CN/tools/cua-driver.md) | [繁體中文基準總覽](../index.md) · **分類導覽：** [開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# CUA Driver MCP（`cua-driver`）Token 消耗實測：63 個工具 63,122 Token，以及用戶端快取為何會隱藏 33.7% 的開銷

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。下文對所有同類方案——Anthropic 原生 Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP 與 Terse——均如實列出其架構原理、優勢與適用邊界，對 `hardfence` 自家短板（目前僅支援 `stdio`、無 Web UI 與遠端 HTTP/OAuth 代理、依賴 Python `>=3.11`、超長回應採用 `16KB` / `16,384` 位元組硬截斷而非無損 JSON 壓縮）也同樣如實揭露。文內所有本地實測數據皆可透過 `uvx hardfence mcp-audit` 離線重現。

> **數據來源邊界——本機實測（`local_measured`）**：本文全部指標來自**本機實測**（本地 stdio 實測 `cua-driver mcp`，`63` 個工具 = `63,122` 原始 Token；同時對照本機 Antigravity 用戶端規範化快取快照 `41,836` Token 解釋口徑差異），並統一使用 `hardfence` 確定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算。

---

## 核心結論與實測快照

`cua-driver` 是面向 macOS 原生桌面與 GUI 操控的電腦使用（Computer Use）MCP 伺服器，一次性註冊了 **63 個工具**，涵蓋應用程式與視窗生命週期、虛擬副屏（`agent_display`）、無障礙樹讀取、像素座標點擊／拖曳、游標特效、軌跡錄製回放以及內建瀏覽器橋接。如此龐大的能力面帶來了驚人的第一層冷啟動帳單：即時 `stdio` 探針測得 `cua-driver mcp` 的 `tools/list` 原始體量高達 **`63,122` tok/輪**（單工具平均 **`1,002` Token**）——超過了 `Firecrawl MCP`（`52,954` Token），更是 [Playwright MCP](../tools/playwright.md)（`6,049`）、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`9,165`）與 [Filesystem MCP](../tools/filesystem.md)（`16` 工具 = `5,769`）三者之和的近三倍。

僅 `get_window_state` 這 **1 個工具便重達 `3,995` Token**，比我們 5 伺服器常駐工作站基準（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合計 **`193` 工具 = `99,331` tok/輪 → 折疊後 `387` tok/輪，`-99.6%`**）中 `gbrain` 全部 `9` 個工具（`3,471` Token）還要昂貴。好消息是 `cua-driver` 超過 `55%` 的體積來自 `outputSchema`、長文件說明與中繼資料——接入 `hardfence mcp-diet` 折疊後，全套 63 個工具可一步壓至 **`387` tok/輪（`-99.4%`）**。

| 指標項目 | 實測數值 | 工程說明 |
|---|---:|---|
| **數據來源** | `本機實測` | 本地 stdio 實測 `cua-driver mcp`（`63` 個即時工具） |
| **註冊工具數（`tools/list`）** | `63` | 涵蓋原生視窗 / 無障礙樹、鍵鼠輸入、剪貼簿、游標、內嵌瀏覽器與錄製指令碼 |
| **原始每輪 Schema 開銷（即時 `stdio`）** | `63,122` tok/輪 | 完整協定輸出，含 `outputSchema`、`annotations`、`risk` 與 `capabilities` |
| **Antigravity 用戶端快取快照** | `41,836` tok/輪 | 用戶端剝離 `outputSchema` / `annotations` / `risk` / `capabilities`（少 `33.7%`） |
| **單工具平均體積** | `1,002` tok | 2A 組僅次於 `firecrawl`（`1,358`）的高密度重型工具集 |
| **精簡後 Schema 體積** | `19,211` tok | **`-69.6%`**（`minify_tool_schema()` 剝離長說明與輸出 / 中繼資料區塊） |
| **折疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | **`-99.4%`**（固定 `mcp_discover` + `mcp_invoke` 微核心） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16,089` Token `outputSchema` + `15,323` Token `description` 長文案 |

---

## 即時探針 vs. 用戶端快取差異，及 `top_heavy_tools` 明細

### 為何即時 `cua-driver mcp`（`63,122`）比 Antigravity 快取（`41,836`）多出 2.1 萬 Token？
許多開發者只翻看 IDE 本地快取檔案時會低估 `cua-driver` 的真實體積。把即時 `stdio` `tools/list` 與 Antigravity 快取快照逐欄位對比，可以精確算出這 `21,286` Token 的去向：

- **即時 `cua-driver mcp` 輸出（`63,122` Token）**：保留完整 MCP 協定結構：
  - **`outputSchema`（`34/63` 個工具）**：`16,089` Token（佔總體積 **`25.5%`**）
  - **`description` 長說明（`63/63` 個工具）**：`15,323` Token（佔 **`24.3%`**）
  - **`annotations`（`63/63` 個工具）**：`1,728` Token（佔 **`2.7%`**）
  - **`risk` 風險標記（`63/63` 個工具）**：`1,629` Token（佔 **`2.6%`**）
  - **`capabilities` 能力描述（`63/63` 個工具）**：**`817` Token（佔 `1.3%`）**
  - **`deprecated` 標記（`3/63` 個工具）+ JSON 鍵名封包與 `inputSchema`→`parameters` 規範化差異**：`142` Token（`0.2%`）+ `881` Token（`1.4%`，後兩項合計 `1,023` Token）
- **Antigravity 用戶端快取（`41,836` Token）**：逐一核查全部 `63` 份快取工具 JSON（如 `get_window_state.json`）可見，Antigravity 僅儲存 `['name', 'description', 'parameters']`，在入庫前剔除了 `outputSchema`、`annotations`、`risk`、`capabilities` 與 `deprecated`（精確累加 `16,089 + 1,728 + 1,629 + 817 + 142 + 881 = 21,286` Token，與 `63,122 - 41,836 = 21,286` 完全吻合）。因此直接透傳 `tools/list` 的標準用戶端每輪吞下全部 **`63,122` Token**，而即便經過 Antigravity 裁剪，每次冷啟動依然要繳 **`41,836` Token**。

### 體積前五的重型工具（`top_heavy_tools`）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 核心膨脹成因 |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3,995` | `685` | `-82.9%` | `20` 個輸入參數（`since`、`query`、`tree_format`、`include_screenshot`、`screenshot_out_file`、`max_depth`、`max_elements` 等）；`description` = `996` tok；`outputSchema` = `1,120` tok |
| 2 | `start_session` | `2,428` | `809` | `-66.7%` | `5` 個輸入參數（`capture_scope`、`cursor_badge`、`cursor_motion`、`cursor_theme`、`session`）；長說明 + `outputSchema` = `593` tok |
| 3 | `drag` | `2,263` | `761` | `-66.4%` | `17` 個輸入參數（`delivery_mode`、`ui_tree_revision`、`from_x/y`、`to_x/y`、`from_zoom`、`scope`、`post_action_wait`）；`description` = `542` tok；`outputSchema` = `606` tok |
| 4 | `click` | `2,218` | `704` | `-68.3%` | `18` 個輸入參數（`element_token`、`capture_id`、`debug_image_out`、`delivery_mode`、`x`、`y`、`ui_tree_revision`）；`description` = `451` tok；`outputSchema` = `606` tok |
| 5 | `hotkey` | `2,179` | `579` | `-73.4%` | `12` 個輸入參數；`description` = `656` tok；`outputSchema` = `606` tok |

除前五名外，`start_recording`（`1,175` Token 描述）與 `run_steps`（`1,145` Token 描述）也自帶整頁巨集腳本語法手冊。放眼全量 63 個工具（涵蓋 `list_apps`、`list_windows`、`get_window_state`、`verify_state`、`launch_app`、`kill_app`、`agent_display`、`bring_to_front`、`set_window_frame`、`invoke_menu`、`click`/`drag`/`hotkey`/`scroll`、`clipboard_read/write`、5 個 `agent_cursor` 工具、11 個 `browser_*` 內嵌瀏覽器工具以及錄製／巨集會話工具），單做 `minify_tool_schema()` 雖然能砍掉 `69.6%`（`63,122 → 19,211` Token），但仍留有近兩萬 Token；唯有折疊進 `mcp-diet` 才能降到 **`387` tok/輪（`-99.4%`）**。

---

## 兩層成本機制：6.3 萬冷啟動重稅 vs. 無障礙樹與截圖雪崩

### 第一層：單伺服器直接擊穿 40 工具上限
`cua-driver` 自己就註冊了 `63` 個工具，無須任何其他伺服器配合便能直接超出 Cursor 的 40 工具硬上限；其 `63,122` 原始 Token（即便依 Antigravity 快取計算也有 `41,836` Token）足以在 Turn 1 吃掉 200k 視窗的五分之一到三分之一。若它還與本地開發工具（如 [Filesystem MCP](../tools/filesystem.md) `16` 工具 / `5,769` Token）或類似我們 5 伺服器常駐工作站基準（`193` 工具 = `99,331` tok/輪）的環境並存，每等待一次超過 5 分鐘的桌面任務或派發子代理，都會觸發一次天價快取重建。

### 第二層：`tools/call` 無障礙樹與 Base64 截圖滾雪球
桌面 GUI 自動化是高頻「觀察 → 操作 → 再觀察」循環，**Layer 2 回傳膨脹**的殺傷力極強：
- **全量樹與雙格式翻倍**：呼叫 `get_window_state` 時若傳入 `full_output: true`（最多吐出 `2,000` 個 UI 節點）或 `tree_format: "both"`（同時回傳 Markdown 樹與完整 JSON 節點陣列），單步即可製造數萬 Token 的上下文增量；不帶過濾呼叫 `list_windows` / `get_desktop_state` 也會拉回背景所有無關視窗。
- **內聯 Base64 截圖炸彈**：若開啟 `include_screenshot: true` 卻未指定 `screenshot_out_file`，高解析度 PNG 會以 Base64 或多模態影像區塊形式永久留在歷史訊息裡反覆計費。

**`cua-driver` 內建的 Layer 2 防爆設計：** `cua-driver` 在 `get_window_state` 參數層已經提供了相當專業的節流手段——預設 **`tree_format: "markdown"`**、`max_elements: 250`、`max_depth: 25` 與 **`include_screenshot: false`**；支援 **`since: "latest"`**（或快照 ID）做增量 UI 差異比對，避免每點擊一次就重傳整棵視窗樹；支援 **`query`** 子字串過濾精準擷取目標控制項；並支援 **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` 把截圖寫到磁碟，徹底繞開聊天上下文。

---

## 6 套 MCP 省 Token 方案公平對比

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 `cua-driver` 的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有授權；Anthropic API / Claude Code（`0` 本地處理程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + 伺服器端正則 / BM25（`tool_search_tool_bm25_20251119`） | 初始約省 **~85%** | 僅限 Claude 生態，無法涵蓋 Codex CLI / Cursor / Antigravity 桌面代理；不管理 Layer 2 樹差異 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；多檔壓縮 + 選用 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴編譯態擴充函式庫；`--shrinkfit` 可兜底 >2 萬字元樹輸出，但缺少離線 `token-autopsy` 快取診斷 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單二進位守護程序 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | 守護程序 BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削減（突破 40/128 工具上限） | 適合對 `kill_app` / `run_script` 等高危桌面動作設審批門禁，但個人本地執行偏重；無 Layer 2 無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離伺服器，支援單工具開關與描述覆寫 | 取決於人工工作區拆分粒度 | 能把 `cua-driver` 從日常寫程式碼工作區隔離開，但進入桌面操控工作區後 63 個工具仍全量注入；上游維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：回傳值 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一層折疊（`63,122` Token 冷啟動稅紋絲不動）；須疊加第一層工具，僅在回傳 JSON 元素陣列時優勢明顯 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截斷 + `token-autopsy` | `cua-driver` 降 **99.4%**（`63,122 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截斷會裁掉超長無障礙樹，須配合 `since: "latest"` / `query` |

---

## 60 秒本地自測與情境選型建議

一分鐘查清你本機的 `cua-driver` 究竟繳了 `63,122` 還是 `41,836` Token，以及是否存在 Layer 2 樹膨脹：

```bash
# 1. 實測本地 stdio 設定的真實冷啟動體積（0 聯網）
uvx hardfence mcp-audit

# 2. 稽核過去 7 天的會話重播與快取雪崩來源
uvx hardfence autopsy --days 7

# 3. 將 cua-driver 的 63 個工具折疊至 387 tok/輪（隨時可還原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選型建議
1. **純網頁任務（不涉及原生 macOS Finder、達芬奇或系統彈窗）**：直接改用 [Playwright MCP](../tools/playwright.md)（`25` 工具 / `6,049` Token）或 [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` 工具 / `9,165` Token），初始體量直降 `85%–90%`。
2. **在 Cursor / Codex CLI / Antigravity / Claude Code 中操控原生桌面軟體**：務必用 **`hardfence mcp-diet`**（`63,122 → 387` tok/輪，**`-99.4%`**）或 **`mcp-compressor`** 折疊 `cua-driver mcp`，並在呼叫規則中固定傳入 `since: "latest"`、`query`、`tree_format: "markdown"` 與 `screenshot_out_file`。
3. **僅使用 Claude Code**：直接啟用原生 **Anthropic Tool Search（`defer_loading: true`）**。
4. **多人環境須對 `kill_app` / `run_script` 做權限審批隔離**：使用 **`mcpproxy-go`**（`call_tool_destructive` 門禁）或 **MetaMCP** 單工具開關。

---

## 常見問題（FAQ）

### 1. 為何即時 `cua-driver mcp` 測出 63,122 原始 Token，而 Antigravity 快取快照只有 41,836 Token？
因為即時 `cua-driver mcp` 的 `tools/list` 回傳了完整協定欄位，其中 `34/63` 個工具附帶的 `outputSchema` 佔 `16,089` Token、`63/63` 個工具附帶的 `annotations` 佔 `1,728` Token、`risk` 佔 `1,629` Token、`capabilities` 佔 `817` Token、`deprecated`（`3/63` 個工具）佔 `142` Token，外加 JSON 鍵名封包與 `inputSchema`→`parameters` 規範化帶來的 `881` Token 差異（後兩項合計 `1,023` Token，總差額 `21,286` Token）。Antigravity 在本地快取標準化時會剔除這些擴充欄位，只留 `name`、`description` 與 `parameters`（`41,836` Token）；但一般透傳 `stdio` 用戶端每輪會完整吃下全部 `63,122` Token。

### 2. 為何單單一個 `get_window_state` 就要 3,995 Token？`hardfence mcp-diet` 對 `cua-driver` 能省多少？
`get_window_state` 集齊了 `20` 個複雜輸入參數（`since`、`query`、`tree_format`、`screenshot_out_file`、`max_depth`、`max_elements` 等）、`996` Token 的詳盡操作說明與 `1,120` Token 的 `outputSchema`——單工具體積便超過了 `gbrain` 全部 `9` 個工具之和（`3,471` Token）。透過 `hardfence mcp-diet` 折疊後，全套 63 個工具統一縮為 `387` tok/輪，降幅達 **`-99.4%`**。

### 3. `since: "latest"`、`query` 和 `screenshot_out_file` 如何阻止原生 GUI 自動化中的 Layer 2 上下文爆炸？
`since: "latest"` 讓 `get_window_state` 只回傳上次快照之後的增量變化元素，避免每次點擊重傳 250+ 節點；`query` 依關鍵字在伺服器端預先過濾控制項樹；`screenshot_out_file`（配合 `include_screenshot: false` 按需截圖）把視覺驗證圖片寫入磁碟，避免 Base64 影像資料進入歷史訊息反覆計費。

### 4. 什麼時候應該用 `playwright`（`6,049` tok）或 `chrome-devtools`（`9,165` tok）取代 `cua-driver`（`63,122` tok）？
只要操作對象侷限在瀏覽器頁面內部（DOM 表單回歸、CSS／網路／主控台除錯），優先選用 [Playwright MCP](../tools/playwright.md) 或 [Chrome DevTools MCP](../tools/chrome-devtools.md)，它們冷啟動低 `85%–90%` 且無須搶佔系統焦點；只有當任務涉及原生 macOS 應用程式、系統檔案對話方塊或跨桌面軟體串聯時，才需要請出 `cua-driver`。

---

## 相關實測與延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token 消耗實測](../tools/playwright.md)（`25` 工具 = `6,049` tok/輪）
- [Chrome DevTools MCP Token 消耗實測](../tools/chrome-devtools.md)（`33` 工具 = `9,165` tok/輪）
- [Filesystem MCP Token 消耗實測](../tools/filesystem.md)（`16` 工具 = `5,769` tok/輪）
