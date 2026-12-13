[English](../../en/tools/premiere-pro.md) | [簡體中文](../../zh-CN/tools/premiere-pro.md) | [影片與創作類橫評](../roundups/video-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# Adobe Premiere Pro MCP Token 實測：283 個工具、38,042 Token，以及全量模式與搜尋模式的真實代價

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，[GitHub](https://github.com/mikaozhao-dot/hardfence)）。下文所有基準數字皆來自可本機複現的 `tools/list` 實測抓包；文章對 `hardfence` 的真實短板（目前僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、對超長回傳體採 `16KB` 硬截斷而非無損 JSON 壓縮）及所有同類方案的優缺點均如實揭露。

透過 MCP（Model Context Protocol）讓 AI 代理直接操控 **Adobe Premiere Pro**，可以把時間軸組裝、片段修剪、音訊閃避（Ducking）與 `.mogrt` 動態圖形範本字幕疊加變成確定性的自動化工具呼叫。但當團隊將 `hetpatel-11/Adobe_Premiere_Pro_MCP` 切換至完整工具集模式並掛入真實後期工作站時，第 1 輪冷啟動上下文預算會在幾秒內消耗殆盡。

**數據來源邊界**：**本機實測** —— 透過本機 `stdio` 探針（`mcp_probe.probe_server` 實跑 `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`）擷取完整 `tools/list` Schema，並嚴格採用 `hardfence` 確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算。

---

## 核心實測指標與工作站基準背景

| 指標項目 | 實測數值 | 說明與邊界 |
| :--- | :---: | :--- |
| **數據來源標註** | **本機實測**（`local_measured`） | 本機 `stdio` 即時程序 `tools/list` 擷取 |
| **取證指令（`evidence_ref`）** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP`（`full` 全量模式） |
| **暴露工具數（`full` 模式）** | **283 個** | 預設搜尋模式僅暴露 **5 個**中繼工具（**839** 原始 Token） |
| **原始 Schema 開銷 / 輪** | **38,042 tok/輪** | `full` 模式下每輪對話固定注入系統前綴 |
| **單工具平均體積** | **134 tok** | 被 168 個極簡擴充樁（Stub）拉低算術平均值 |
| **靜態精簡後（`minified`）** | **29,280 tok**（−23.0%） | 剝離描述文字後，巢狀結構陣列與列舉仍佔近 3 萬 Token |
| **`hardfence mcp-diet` 折疊後** | **387 tok/輪** | 收斂為 `mcp_discover` + `mcp_invoke` 雙工具微核心 |
| **首層冷啟動降幅** | **99.0%** | `38,042 → 387` tok/輪 |
| **膨脹診斷標籤** | `Deep schemas`、`Redundant enums`、`Metadata noise` | 複合廣告編排工具與轉場/MOGRT 列舉選項疊加 |

Premiere Pro 在實務剪輯中極少孤立運行。在我們的 5 伺服器生產工作站基準——`davinci-resolve`（37 工具 / `39,780` tok/輪）、`libtv`（70 工具 / `38,413` tok/輪）、`chrome-devtools`（33 工具 / `9,165` tok/輪）、`editroom`（44 工具 / `8,502` tok/輪）與 `gbrain`（9 工具 / `3,471` tok/輪）——**這 193 個工具每輪消耗 99,331 Token**，經 `hardfence mcp-diet` 折疊後降至 **387 tok/輪（-99.6%）**。若再並入本機 `comfy-mcp`（**39 個工具 ≈ 19,341 tok/輪**，本機 `v0.10.0` 即時探測為 `17,510`）與 `full` 模式的 Premiere Pro（`+38,042` tok/輪），第 1 輪 Schema 開銷直接衝破 **156,000 Token**。

---

## 架構與 Schema 稽核：283 個工具、168 個極簡樁與 CEP 檔案往返通訊

單看每個工具 `134` Token 的平均值，`adobe-premiere-pro-mcp` 看似比 `davinci-resolve`（`37` 工具、`39,780` tok、平均 `1,075`）或 `after-effects`（平均 `390`）輕巧許多。
逐行檢視這份 5,924 行的 `tools/list` Schema 快照後，會發現截然不同的工程真相：

1. **CEP 面板心跳 + 基於檔案的 ExtendScript IPC**：`verify_premiere_connection` 會啟動或偵測 Premiere Pro 並等待 **CEP 面板** MCP Bridge 心跳。單次修改操作必須經過基於檔案的 IPC 往返進入 ExtendScript——這也是為何 `add_to_timeline_batch`（`578` 原始 / `232` 精簡）在文件中明確註記「在單一 ExtendScript 迴圈中執行比逐片段檔案往返快約 50 倍」，而 `apply_audio_effect_to_all_clips` 也透過單次 ExtendScript 呼叫對整條序列所有片段套用音效。
2. **內建搜尋門面 vs. `full` 模式工具上限越界**：即使切換至 `PREMIERE_MCP_TOOLSET=full`（`283` 個工具、`38,042` Token），編號 #1–#3 本身就是一組自建的延遲探索層：`search_tools`（針對工具名稱、描述、分類與參數名執行 BM25 與不分大小寫正規比對）、`get_tool_schema` 與 `invoke_tool`。預設搜尋模式僅暴露 **5 個中繼工具（`839` 原始 Token）**，藉以守住 Cursor 的 40 工具門檻與 OpenAI 的 128 函式上限；一旦改用 `full` 模式暴露 **283 個工具**，便會直接超過 Cursor 上限 **>7 倍**、超過 OpenAI 上限 **>2.2 倍**。
3. **168 個極簡樁掩蓋重型複合編排工具**：283 個工具中整整 **168 個**是以 `"Premiere Pro expanded operation: ..."` 開頭且帶有 `"additionalProperties": {}` 的極簡樁（例如 `set_uniform_scale`、`freeze_frame`、`nest_clips`、`consolidate_and_transfer`），大幅拉低了整體平均數，而高階廣告編排工具則塞滿巢狀結構與列舉。
4. **寫進 Schema 的 ExtendScript 引擎變通方案**：
   - **`detect_silence` 必須呼叫本機 `ffmpeg`**：Premiere 的 ExtendScript API 完全沒有讀取音訊電平或 RMS 響度的能力（音訊工具只能寫入增益，無法讀取音量表）。因此 `detect_silence` 會透過 `child_process` 在本機執行 `ffmpeg`（`silencedetect`），再以 `split_clip`、`ripple_delete` 或 `razor_timeline_at_time` 執行剪斷。
   - **純文字標題強制依賴 `.mogrt`**：`add_text_overlay`（`601` 原始 / `422` 精簡）註明 Premiere 無法僅靠純字串憑空建立標題圖層，必須傳入 `.mogrt` 路徑（`mogrtPath`）並驅動 `AE.ADBE Text` 槽位（`text`–`text4`）。

### 最重 Top 5 工具（`PREMIERE_MCP_TOOLSET=full`）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 膨脹主因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1,272** | **873** | 巢狀 `clipPlan` 陣列、MOGRT 槽位、轉場列舉、`applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1,140** | **732** | 多素材時間軸編排計畫、節奏控制、音訊與標題設定 |
| 3 | `add_text_overlay` | **601** | **422** | 強制 `mogrtPath`、4 組文字槽位、定位與時間參數 |
| 4 | `add_to_timeline_batch` | **578** | **232** | 供單次 ExtendScript 執行使用的批次片段陣列 |
| 5 | `setup_ducking` | **500** | **334** | 封裝 `add_audio_keyframes`，每個 `duckingWindows` 產生 4 個關鍵影格 |

---

## 第一層（`tools/list`）vs 第二層（`tools/call`）成本拆解

- **第一層（`38,042` 原始 / `29,280` 精簡）**：文字精簡僅削減 **−23.0%**。雖然 Premiere 預設的 5 工具搜尋模式可將單獨掛載的 Premiere 降至 `839` Token，但在同時執行 Resolve（`39,780`）、After Effects（`22,250`）或 LibTV（`38,413`）的多伺服器工作站上，各伺服器獨立的探索門面無法合併。`hardfence mcp-diet` 將**所有**設定的本機 `stdio` 伺服器統一收斂進單一 **387 Token** 微核心（`mcp_discover` + `mcp_invoke`），徹底消除當 Media Encoder 算圖超過 5 分鐘 Prompt Cache TTL 或 CEP 面板重啟時引發的 `100k+` Token 快取未命中罰款。
- **第二層（`tools/call`）**：`list_project_items`（`includeBins: true, includeMetadata: true`）、`list_sequence_tracks`（回傳每個片段 GUID 與效果屬性），以及 `apply_audio_effect_to_all_clips` 回傳的逐片段陣列，會在後續每一輪會話歷史中持續重播。

---

## 6 款主流 MCP 省 Token 方案公平對比

| 方案名稱 | 主要層級 | 傳輸與用戶端支援 | 機制與實測節省 | 核心優勢 | 真實權衡與局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層 | 僅限 Claude API 與 Claude Code | 伺服器端正規/BM25；初始省約 **85%** | 零本機中介層；原生維持 Claude Prompt Cache | 鎖定 Anthropic 生態；不支援 Cursor/Codex/Antigravity；無第二層壓縮 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一層 | 任何 MCP（`stdio`、Streamable HTTP、SSE、OAuth） | Rust 核心（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`；省 **70%–97%** | 同時支援遠端 HTTP/SSE/OAuth 與 `stdio`；壓縮檔位可調 | 依賴編譯態 Rust/PyO3/napi-rs 原生二進位檔；無離線會話帳單鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全 | 任何 MCP（`stdio`、HTTP、SSE） | Go 常駐程序 + BM25（`retrieve_tools`、`describe_tool`、`call_tool_*`）+ TPA | 工具投毒攻擊（TPA）隔離與 SARIF 掃描；突破 40/128 上限 | 常駐程序與 Web UI 生命週期對個人剪輯師偏重；無無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層隔離 | 任何 MCP（`stdio`、HTTP、SSE） | Docker/Node.js + DB + Web GUI 命名空間/工作區拆分 | 視覺化區隔「Video」與「Coding」設定檔 | 啟用工作區內部不做自動單輪折疊；上游提示維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二層** | 任何 `stdio` 用戶端 | 無損結構化 JSON（`__terse_dict__` + `__terse_table__`）；GitHub 省 **59.1%** / 冗長 JSON 省 **40%–80%+** | 無損壓縮 `list_project_items` 與軌道陣列；可乾淨疊加 | **0%** 第一層 Schema 縮減；有格式引導開銷；須搭配第一層折疊器 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`1.1.3`，*作者專案*） | 第一層 + `16KB` 上限 + 稽核 | 任何 `stdio` 用戶端 | 純 Python `>=3.11` 標準庫 `<0.2ms` BM25（`387` tok/輪）+ `16KB`（`16,384 B`）護欄 + `token-autopsy`；PR 降 **99.0%**（5 伺服器降 **99.6%**） | 零外部依賴；AST 驗證 0 網路連線；將折疊與快取鑑識合一 | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；需 **Python `>=3.11`**；採 `16KB` 硬截斷而非無損 JSON 壓縮 |

---

## 60 秒自我檢測與場景決策矩陣

```bash
# 1. 離線測量冷啟動 Schema（保持 Premiere Pro 與 CEP 面板開啟）
uvx hardfence mcp-audit

# 2. 檢查過去 7 天代理日誌中的快取雪崩與巨型工具回傳
uvx hardfence autopsy --days 7
```

| Premiere Pro 工作流 | 推薦設定 | 原因 |
| :--- | :--- | :--- |
| **僅 Claude Code，單掛 Premiere 伺服器** | Premiere 搜尋模式（`839` tok）或 Anthropic `defer_loading` | 零額外代理程序；遠低於工具數量上限 |
| **多伺服器 NLE 技術棧（`PR` + `AE` + Resolve + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/輪）或 `mcp-compressor` | 將全部本機 `stdio` 伺服器收斂進單一微核心 |
| **長篇剪輯中頻繁傾印素材箱與軌道 JSON** | 第一層折疊代理 + **Terse** 串聯 | 砍除第 1 輪 Schema 並無損壓縮片段/軌道陣列 |
| **遠端 HTTP/OAuth MCP 或不受信任的外掛** | `mcp-compressor` 或 `mcpproxy-go` | 提供原生 HTTP/OAuth 傳輸或 TPA 隔離防護 |

---

## 常見問題（FAQ）

### 1. 為何 Premiere Pro MCP 平均每個工具僅 134 Token，總計卻仍消耗 38,042 Token？
因為 `full` 模式下的 **283 個工具中有 168 個**是極簡的 `"Premiere Pro expanded operation: ..."` 擴充樁，僅帶空 `additionalProperties: {}` Schema，拉低了平均值；同時 `build_brand_spot_from_mogrt_and_assets`（`1,272` tok）與 `assemble_product_spot`（`1,140` tok）等複合編排工具將總目錄推升至 `38,042` Token，並直接突破 Cursor（40）與 OpenAI（128）的上限。

### 2. 如果 Premiere Pro 已經內建 5 工具搜尋模式（839 Token），為何還需要 `mcp-diet`（387 Token）？
單獨運行 Premiere 時內建搜尋模式確實有幫助。但在同時執行 `davinci-resolve`（`39,780`）、`after-effects`（`22,250`）與 `libtv`（`38,413`）的多伺服器工作站上，各自獨立的搜尋門面會讓中繼工具倍增。`mcp-diet` 能將所有本機 `stdio` 伺服器統一收斂到同一個共用的 `387` Token 介面之後。

### 3. 為何 `detect_silence` 要呼叫 `ffmpeg` 而不是直接讀取 Premiere 音訊音量表？
Premiere Pro 的 ExtendScript API 僅能寫入音訊電平（`adjust_audio_levels`、`setup_ducking`），未提供任何 RMS 或電平讀取介面。因此 `detect_silence` 會在執行本機 `ffmpeg`（`silencedetect`）後，再透過 ExtendScript 時間軸指令進行剪斷。

### 4. `mcp-audit` 能否在不傳送專案資料的前提下測量 Premiere Pro MCP？
可以。只要保持 Premiere Pro 與其 CEP 面板開啟，讓本機 `stdio` 伺服器暴露完整目錄，即可執行 `uvx hardfence mcp-audit`——純 Python 標準庫、零外部依賴、零網路連線。

---

## 相關評測與站內導覽

- **全量總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- **同品類後期工具評測**：[Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **繁體中文目錄**：[繁體中文基準總覽](../index.md)
