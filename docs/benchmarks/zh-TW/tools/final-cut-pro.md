[English](../../en/tools/final-cut-pro.md) | [簡體中文](../../zh-CN/tools/final-cut-pro.md) | [影片與創作類橫評](../roundups/video-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# Final Cut Pro MCP (`fcp-mcp-server`) Token 實測：為何收斂成 15 個多工器工具仍需消耗 9,171 Token

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，[GitHub](https://github.com/mikaozhao-dot/hardfence)）。下文所有數字皆來自可本機複現的 `tools/list` 實測探測；文中明確說明 `hardfence` 的真實權衡（目前僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、採 `16KB` 硬性輸出截斷而非無損 JSON 序列化），並對全部 6 款替代方案進行公平客觀評比。

在 macOS 上，**Final Cut Pro MCP (`fcp-mcp-server`)** 避開了脆弱的 CEP 面板橋接架構，改採在磁碟上直接讀寫 FCPXML 與 `.fcpxmld` 套件的檔案優先設計，並將數十項剪輯操作收斂進 **15 個動作路由工具**。儘管介面看似精簡，但即時本機實測顯示它每輪仍消耗 **9,171 個原始 Token**（平均 **611 tok/工具**）——而且超過一半的體積全集中於單一工具。

**數據來源邊界**：**本機實測** —— 透過本機 `stdio` 即時探測（`mcp_probe.probe_server` 執行 `uvx fcp-mcp-server`）擷取完整 `tools/list` Schema，並採用 `hardfence` 確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 測算。

---

## 核心實測指標與工作站基準背景

| 指標項目 | 實測數值 | 說明與邊界 |
| :--- | :---: | :--- |
| **數據來源標註** | **本機實測**（`local_measured`） | 本機 `stdio` 即時程序 `tools/list` 擷取 |
| **證據引用（`evidence_ref`）** | `uvx fcp-mcp-server` | `fcp-mcp-server` PyPI `stdio` 伺服器 |
| **暴露工具數** | **15 個** | 粗粒度動作路由多工器設計 |
| **原始 Schema 開銷 / 輪** | **9,171 tok/輪** | 壓倒性集中在 `edit`（`4,798` Token） |
| **單工具平均體積** | **611 tok** | 單工具均值高於 `libtv`（`549`）與 `after-effects`（`390`） |
| **靜態精簡後（`minified`）** | **6,762 tok**（−26.3%） | `edit` 僅從 `4,798 → 4,596`（−4.2%） |
| **`hardfence mcp-diet` 折疊後** | **387 tok/輪** | 閒置第 1 輪 Schema 折疊進 `mcp_discover` + `mcp_invoke` |
| **首層冷啟動降幅** | **95.8%** | `9,171 → 387` tok/輪 |
| **膨脹診斷標籤** | `Verbose prose`、`Redundant enums` | `edit` 內部嵌套條件式 `allOf` / `if-then` Schema 重複 |

單看本身，`9,171` Token 在 [Premiere Pro MCP](../tools/premiere-pro.md)（`38,042`）或 [DaVinci Resolve MCP](../tools/davinci-resolve.md)（`39,780`）旁顯得溫和。但在我們的 5 伺服器生產工作站——`davinci-resolve`（`37` / `39,780`）、`libtv`（`70` / `38,413`）、`chrome-devtools`（`33` / `9,165`）、`editroom`（`44` / `8,502`）與 `gbrain`（`9` / `3,471`）——**這 193 個工具每輪消耗 99,331 Token**，經 `hardfence mcp-diet` 折疊後降至 **387 tok/輪（-99.6%）**。若再加入 `comfy-mcp`（**39 個工具 ≈ 19,341 tok/輪**，本機 `v0.10.0` 即時探測為 `17,510`）與 `fcp-mcp-server`（`+9,171` tok/輪），第 1 輪開銷便突破 **127,800 Token**。

---

## 架構拆解：FCPXML 檔案優先安全性，以及為何多工聚合在 `edit` 上失效

閱讀這份 1,609 行的 `fcp-mcp-server` Schema 快照可歸納出兩項重要的架構啟示：

1. **FCPXML / `.fcpxmld` 檔案優先引擎 + `expected_sha256` 鎖定**：與 [Premiere Pro MCP](../tools/premiere-pro.md) 和 [After Effects MCP](../tools/after-effects.md) 不同，`fcp-mcp-server` 不會把 ExtendScript 注入執行中的桌面 UI。每次寫入都會輸出一個**新的編號同級檔案**（永不原地覆寫），背後搭配 `organize.undo`（`undone/` 日誌）與本機 SQLite 分析快取（`index.db`，可透過 `FCP_MCP_INDEX=off` 切換）。幾乎所有 `filepath` 操作都支援 **`expected_sha256`**，用來比對先前寫入或 `inspect.analyze_timeline` 回報的雜湊值，藉此拒絕過期檔案編輯。往返交付則使用 `deliver.push_to_fcp`（除非傳入 `confirm_unreviewed=true`，否則必須先經預覽審核）與 `watch`（`watch_start`/`watch_pull` 監聽 `Cmd-E` XML 匯出）。
2. **為何 15 個路由工具仍燒掉 `9,171` Token（`edit` 佔 52.3%）**：`fcp-mcp-server` 將所有功能彙整為 15 個路由器（`inspect`、`diagnose`、`edit`、`mark`、`generate`、`transcript`、`deliver`、`preview`、`watch`、`index`、`scenes`、`organize`、`find`、`view`、`gen`），然而 **單靠 `edit` 就吃掉 `4,798` 原始 Token（精簡後 `4,596`）——佔全伺服器 52.3%**，且精簡僅能削減 **4.2%**。`edit` 在 `action.enum` 中多工複用 **27 個動作**，並為 6 個關鍵影格與變速動作（`set_animation_curve`、`set_keyframes`、`delete_keyframes`、`batch_keyframes`、`set_speed_curve`、`reset_speed`）內嵌了一棵 Draft-07/2020-12 **`allOf` / `if-then`** 驗證樹。更糟的是，在 `set_keyframes` 與 `batch_keyframes` 兩者內部，巢狀 `allOf` 分別重複了 5 條獨立的 `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` 分支，反覆寫出相同的 `interp`/`curve`（`["linear"]`）與 `not` 規則，加上貝茲 `control_in`/`control_out`、有理數時間正規表示式（`^\d+(?:/[1-9]\d*)?s$`）及 `tolerance`。描述精簡器無法剝除結構化的 `allOf`/`if`/`then`/`not` 關鍵字。
3. **多模態視圖、轉錄與生成式補全**：`view` 暴露 MCP Apps UI `_meta.ui.resourceUri: "ui://fcp/timeline"`；`preview` 算圖產生 720p `burn_in` 代理、`phone` 聯繫表與 `look` 剪輯點畫格；`transcript` 執行本機語音轉文字以支援文字剪輯；`scenes` 採用 `PySceneDetect` 或 `ffmpeg`；`gen` 實作先報價再確認的生成式填補（`fal`：`kling-2.5`/`wan-2.5`；`gemini`：`veo-3.1`），受 `quote_id + confirm=true`、`FCP_MCP_GEN_MAX_USD`（預設 `$5`）及 `ffprobe` 門控保護。

### 最重 Top 5 工具（`fcp-mcp-server`）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 佔比 | 主要 Schema 膨脹驅動因子 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4,798** | **4,596** | **52.3%** | 27 動作列舉 + 巢狀 `allOf`/`if-then` 關鍵影格與速度曲線驗證樹 |
| 2 | `inspect` | **587** | **442** | 6.4% | 15 個唯讀動作 + `list_keyframes` 與 `list_speed_points` 上的 `allOf` 分支 |
| 3 | `gen` | **386** | **114** | 4.2% | 先報價後確認選項與 `fal`/`gemini` 模型描述 |
| 4 | `organize` | **363** | **124** | 4.0% | 套件管理、`undo` 與同級檔案清理說明 |
| 5 | `find` | **331** | **113** | 3.6% | 跨片段與逐字稿檢索參數 |

---

## 第一層（`tools/list`）vs 第二層（`tools/call`）成本拆解

- **第一層（`9,171 → 387` 折疊後，−95.8%）**：`fcp-mcp-server` 證明了單靠減少工具數量無法防止第一層膨脹——只要單一多工器內嵌條件式 `allOf`/`if-then` 樹就會如此。`hardfence mcp-diet` 將閒置第 1 輪成本從 `9,171 → 387` Token。**誠實執行時期附註**：一旦代理程式呼叫 `mcp_discover("edit")`，該輪便會按需載入 `edit` 的 **`4,596` Token 精簡 Schema**，因為其條件式 Schema 本身無法再進一步壓縮。
- **第二層（`tools/call`）**：`view.view_timeline`（軌道、標記、快取詞彙、膠片縮圖）、`inspect`（`list_clips`、`list_keyframes`）、`preview` 內聯圖片與 `transcript` 陣列會快速撐大對話歷史。疊加 **Terse** 可無損壓縮重複的 `list_clips` JSON，與 `hardfence` 的 `16KB` 截斷安全護欄相輔相成。

---

## 6 款主流 MCP 省 Token 方案公平對比

| 方案名稱 | 主要層級 | 傳輸與用戶端支援 | 機制與實測節省 | 核心優勢 | 真實權衡與局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層 | 僅限 Claude API 與 Claude Code | 伺服器端正規/BM25；初始省約 **85%** | 零本機代理；原生維持 Claude 快取前綴 | 鎖定 Anthropic；不支援 Cursor/Codex/Antigravity；無第二層壓縮 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一層 | 任何 MCP（`stdio`、Streamable HTTP、SSE、OAuth） | Rust 核心（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`；省 **70%–97%** | 支援遠端 HTTP/SSE/OAuth + `stdio`；壓縮檔位可調 | 編譯態 Rust/PyO3/napi-rs 二進位檔；無離線會話帳單鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全 | 任何 MCP（`stdio`、HTTP、SSE） | Go 常駐程序 + BM25（`retrieve_tools`、`describe_tool`、`call_tool_*`）+ TPA | TPA 隔離與 SARIF 掃描；突破 40/128 工具上限 | 常駐程序與 Web UI 對個人 macOS FCP 剪輯師偏重；無無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層隔離 | 任何 MCP（`stdio`、HTTP、SSE） | Docker/Node.js + DB + Web GUI 命名空間/工作區拆分 | 視覺化區隔「FCP Editing」與「Coding」技術棧 | 啟用工作區內部不做自動單輪折疊；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二層** | 任何 `stdio` 用戶端 | 無損結構化 JSON（`__terse_dict__` + `__terse_table__`）；GitHub 省 **59.1%** / 冗長 JSON 省 **40%–80%+** | 無損壓縮 `inspect.list_clips` 與 `transcript` 陣列 | **0%** 第一層縮減（無法壓縮 `edit` 的 `4,798` Schema）；須搭配第一層折疊器 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`1.1.3`，*作者專案*） | 第一層 + `16KB` 上限 + 稽核 | 任何 `stdio` 用戶端 | 純 Python `>=3.11` 標準庫 `<0.2ms` BM25（`387` tok/輪）+ `16KB`（`16,384 B`）護欄 + `token-autopsy`；FCP 降 **95.8%**（5 伺服器降 **99.6%**） | 零外部依賴；AST 驗證 0 網路連線；將折疊與快取鑑識合一 | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；需 **Python `>=3.11`**；採 `16KB` 硬截斷而非無損 JSON 序列化 |

---

## 60 秒自我檢測與場景決策矩陣

```bash
# 1. 離線測量啟用中的 MCP Schema 重量（零網路連線）
uvx hardfence mcp-audit

# 2. 檢查過去 7 天代理日誌中的快取雪崩與巨型時間軸傾印
uvx hardfence autopsy --days 7
```

| Final Cut Pro 工作流 | 推薦設定 | 原因 |
| :--- | :--- | :--- |
| **僅 Claude Code + 單掛 FCP** | Anthropic `defer_loading: true` | 延遲載入 `edit` 直至進入剪輯輪次，且零本機代理 |
| **多伺服器 macOS 工作站（`FCP` + Resolve + `AE` + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/輪） | 消除所有本機 `stdio` 伺服器加總 `100k+` 的第 1 輪基準 |
| **長篇紀錄片時間軸（`list_clips` + `transcript`）** | 第一層折疊代理 + **Terse** 串聯 | 砍除第 1 輪 Schema 並無損壓縮重複片段 JSON |
| **混接遠端 HTTP/OAuth MCP 或需要 TPA 安全規範** | `mcp-compressor` 或 `mcpproxy-go` | 提供原生 Streamable HTTP/OAuth 或 TPA 隔離防護 |

---

## 常見問題（FAQ）

### 1. 為何 `fcp-mcp-server` 只有 15 個工具，卻仍消耗 9,171 Token？
因為**單獨 `edit` 就消耗 4,798 原始 Token（佔全伺服器 52.3%）**，在巢狀 Draft-07/2020-12 `allOf` / `if-then` 驗證區塊下多工複用了 27 個動作。

### 2. 為何 Schema 精簡僅將 `edit` 縮減 4.2%（4,798 → 4,596）？
精簡器移除的是 `description` 文字，而 `edit` 的龐大體積來自結構化的 `allOf`/`if`/`then`/`not` 關鍵字、有理數時間正規表示式，以及在 `set_keyframes` 與 `batch_keyframes` 兩者中重複 5 次的屬性分支。

### 3. 執行 `uvx hardfence mcp-audit` 時，Final Cut Pro 必須開啟嗎？
不需要。`fcp-mcp-server` 是 FCPXML / `.fcpxmld` 檔案優先的伺服器，即使 FCP 的圖形介面關閉，它也會立即回應 `tools/list` 探測。

### 4. 在剪輯輪次中，當 `mcp-diet` 探索 `edit` 時會發生什麼？
非剪輯輪次會維持在總計 `387` Token。當代理程式呼叫 `mcp_discover("edit")` 時，`mcp-diet` 僅在該輪按需回傳 `edit` 的 `4,596` Token 精簡 Schema。

---

## 相關評測與站內導覽

- **全量總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- **同品類後期工具評測**：[DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **繁體中文目錄**：[繁體中文基準總覽](../index.md)
