[English](../../en/tools/after-effects.md) | [簡體中文](../../zh-CN/tools/after-effects.md) | [影片與創作類橫評](../roundups/video-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# Adobe After Effects MCP Token 實測：57 個工具、22,250 Token，以及為何貝茲關鍵影格 Schema 壓不動

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，[GitHub](https://github.com/mikaozhao-dot/hardfence)）。下文所有數字均來自可本機複現的 `tools/list` 實測抓包；文中明確揭露 `hardfence` 的真實短板（僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非無損 JSON 序列化），並公平評比全部 6 款替代方案。

透過 MCP（Model Context Protocol）自動化控制 **Adobe After Effects**，能讓 AI 代理建立合成、繫結資料驅動範本、調整貝茲緩動曲線，並啟動無頭 `aerender` 算圖任務。然而 After Effects 暴露了創意工具中最緻密的結構化 Schema 之一：涵蓋 57 個工具的 `after-effects-mcp@1.13.0` 每輪就會燒掉 **22,250 Token**——而且單純剝除文字描述幾乎縮減不了體積。

**數據來源邊界**：**本機實測** —— 透過本機 `stdio` 即時探測（`mcp_probe.probe_server` 執行 `npx -y after-effects-mcp@1.13.0`）擷取完整 `tools/list` Schema，並採用 `hardfence` 確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算。

---

## 核心實測指標與工作站基準背景

| 指標項目 | 實測數值 | 說明與邊界 |
| :--- | :---: | :--- |
| **數據來源標註** | **本機實測**（`local_measured`） | 本機 `stdio` 即時程序 `tools/list` 擷取 |
| **證據引用（`evidence_ref`）** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`） |
| **暴露工具數** | **57 個** | 對照 GitHub 專案 `Dakkshin/after-effects-mcp`（1,003★）：`src/index.ts` 僅註冊 13 個 `server.tool()` |
| **原始 Schema 開銷 / 輪** | **22,250 tok/輪** | 超過 Cursor 40 工具上限 |
| **單工具平均體積** | **390 tok** | 受貝茲緩動、音訊波形與範本 Schema 推高 |
| **靜態精簡後（`minified`）** | **16,355 tok**（−26.5%） | `keyframeOptions` 骨架抗拒描述剝除 |
| **`hardfence mcp-diet` 折疊後** | **387 tok/輪** | 收斂為 `mcp_discover` + `mcp_invoke` |
| **首層冷啟動降幅** | **98.3%** | `22,250 → 387` tok/輪 |
| **膨脹診斷標籤** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 重複出現的 `keyframeOptions` 聯合型別與範本繫結規格 |

在我們的 5 伺服器生產工作站基準——`davinci-resolve`（37 工具 / `39,780` tok/輪）、`libtv`（70 工具 / `38,413` tok/輪）、`chrome-devtools`（33 工具 / `9,165` tok/輪）、`editroom`（44 工具 / `8,502` tok/輪）與 `gbrain`（9 工具 / `3,471` tok/輪）——**這 193 個工具每輪消耗 99,331 Token**，經 `hardfence mcp-diet` 折疊至 **387 tok/輪（-99.6%）**。若再疊加 `comfy-mcp`（**39 個工具 ≈ 19,341 tok/輪**，本機 `v0.10.0` 即時探測為 `17,510`）與 `after-effects`（`+22,250` tok/輪），第 1 輪開銷就會突破 **140,000 Token**。

---

## 深度架構解析：為何 `22,250 → 16,355` 會撞上精簡天花板

檢視這份 3,024 行的 `after-effects-mcp@1.13.0` Schema 快照，能清楚看見它的 IPC 架構與文字精簡停滯的原因：

1. **CEP Bridge 面板 + 共用橋接資料夾 + `aerender` 佇列**：`check-bridge` 會驗證 AE MCP Bridge CEP 面板以及供檔案級 ExtendScript IPC 使用的*共用橋接資料夾*（shared bridge folder）。`execute-script` 會在 `app.beginUndoGroup` 內包裹執行任意 ExtendScript（`app`、`app.project`），而 `run-script` 與 `get-results` 負責唯讀檢查。在算圖方面，`start-render` 會阻塞 After Effects 主介面，而 `render-aerender` 則會先儲存 `.aep`（`saveFirst: true`）再啟動背景無頭 `aerender` 工作程序並透過 `render-status` 追蹤 PID。
2. **為何 `keyframeOptions` 抗拒精簡（整體僅 −26.5%，關鍵影格工具不足 15%）**：`set-effect-property`（`1,303 → 1,115`，**−14.4%**) 與 `set-effect-keyframe`（`1,261 → 1,074`，**−14.8%**) 內嵌了巢狀時間與空間貝茲 **`keyframeOptions`** Schema：`easyEase`、`easyEaseInfluence`（`0.1–100`）、`interpolationIn`/`interpolationOut`（`linear`/`bezier`/`hold`）、`temporalContinuous`、`temporalAutoBezier`、`roving`、`spatialTangentsIn`/`spatialTangentsOut`、`spatialContinuous`、`spatialAutoBezier`，以及 `easeIn`/`easeOut` **`anyOf`** 聯合型別（單一 `{speed, influence}` 物件或逐維度陣列 `[{speed, influence}]`）。結構化 JSON Schema 關鍵字與數值範圍無法透過描述精簡器移除。`animate-to-audio`（`1,634` / `1,108`）與 `animate-from-data`（`1,592` / `1,114`）也完整複製了 `keyframeOptions` 並加上正規化參數（`outputMin`、`outputMax`、`curve`、`smoothingWindow`、`peakDecaySeconds`）。如同 [Premiere Pro MCP](../tools/premiere-pro.md)，`analyze-audio-waveform` 與 `animate-to-audio` 原生僅讀取 WAV，遇到 MP3/M4A/AAC 或影片音軌時會透過 `AE_FFMPEG_PATH` 呼叫本機 `ffmpeg`。
3. **500 列資料繫結與套件口徑分歧**：`populate-template`（`1,355` / `582`）透過遞迴 `path` 陣列將最多 `500` 列 `rows` 繫結至巢狀預合成（Precomposition），並與 `create-text-layer`、`localize-comp`（`819` 原始）共用阿拉伯文/RTL 自動偵測（`direction: auto|rtl|ltr`）。請注意生態系分歧：GitHub 上的 `Dakkshin/after-effects-mcp`（1,003★）在 `src/index.ts` 中僅定義 **13** 個 `server.tool()` 項目，而本機實測的 npm 套件 `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`）則暴露了 **57** 個工具。

### 最重 Top 5 工具（`after-effects-mcp@1.13.0`）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 降幅 | 結構膨脹驅動因子 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1,634** | **1,108** | −32.2% | 音訊頻段/平滑參數 + 複製的 `keyframeOptions` |
| 2 | `animate-from-data` | **1,592** | **1,114** | −30.0% | 資料陣列正規化 + `keyframeOptions` `anyOf` 聯合型別 |
| 3 | `populate-template` | **1,355** | **582** | −57.0% | 遞迴預合成 `path` 繫結、500 列批次與 RTL 選項 |
| 4 | `set-effect-property` | **1,303** | **1,115** | **−14.4%** | 時間與空間貝茲 `keyframeOptions` 驗證樹 |
| 5 | `set-effect-keyframe` | **1,261** | **1,074** | **−14.8%** | 相同 `keyframeOptions` + 效果 `matchName` 規格 |

---

## 第一層（`tools/list`）vs 第二層（`tools/call`）成本拆解

- **第一層（`22,250 → 16,355` 精簡後）**：既然靜態精簡會撞上 `16,355` Token 的硬底線，就只有按需探索能消除第 1 輪浪費。`hardfence mcp-diet` 將全部 57 個工具折疊進 **`387` tok/輪（−98.3%）**，僅當 `mcp_discover` 明確請求時才載入 `set-effect-property`（`1,115` 精簡後）——避免每次 RAM 預覽或 `aerender` 算圖超過 5 分鐘 Prompt Cache TTL 時，重新繳交 `22,250`（甚至 `100k+`）Token 的 Cache Write 費用。
- **第二層（`tools/call`）**：AE 面臨雙重執行時期膨脹：龐大的 DOM/效果 JSON（`list-available-effects` 預設 `maxResults: 5000`，上限 `20000`；`list-project-items` 最高 `2000`；`list-layer-effects` `maxDepth: 8`；`inspect-layer` 每個屬性最高 `500` 個關鍵影格）加上多模態圖片注入（`see-frame` 最高 `4096px`、`contact-sheet` 最多 `64` 畫格、`match-reference` 差異對照圖）。

---

## 6 款主流 MCP 省 Token 方案公平對比

| 方案名稱 | 主要層級 | 傳輸與用戶端支援 | 機制與實測節省 | 核心優勢 | 真實權衡與局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層 | 僅限 Claude API 與 Claude Code | 伺服器端正規/BM25；初始省約 **85%** | 零本機代理；原生維持 Claude 快取前綴 | 鎖定 Anthropic；不支援 Cursor/Codex/Antigravity；無第二層壓縮 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一層 | 任何 MCP（`stdio`、Streamable HTTP、SSE、OAuth） | Rust 核心（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`；省 **70%–97%** | 支援遠端 HTTP/SSE/OAuth + `stdio`；壓縮檔位可調 | 編譯態 Rust/PyO3/napi-rs 原生二進位檔；無離線會話帳單鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全 | 任何 MCP（`stdio`、HTTP、SSE） | Go 常駐程序 + BM25（`retrieve_tools`、`describe_tool`、`call_tool_*`）+ TPA | 工具投毒攻擊（TPA）隔離與 SARIF 掃描；清除 40/128 工具限制 | 常駐程序與 Web UI 對個人動態設計師偏重；無無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層隔離 | 任何 MCP（`stdio`、HTTP、SSE） | Docker/Node.js + DB + Web GUI 命名空間/工作區拆分 | 視覺化區隔「Motion」與「Dev」技術棧 | 啟用工作區內部不做自動單輪折疊；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二層** | 任何 `stdio` 用戶端 | 無損結構化 JSON（`__terse_dict__` + `__terse_table__`）；GitHub 省 **59.1%** / 冗長 JSON 省 **40%–80%+** | 無損壓縮 `list-available-effects` 與 `inspect-comp` JSON 陣列 | **0%** 第一層 Schema 縮減；有小型引導開銷；須搭配第一層折疊器 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`1.1.3`，*作者專案*） | 第一層 + `16KB` 上限 + 稽核 | 任何 `stdio` 用戶端 | 純 Python `>=3.11` 標準庫 `<0.2ms` BM25（`387` tok/輪）+ `16KB`（`16,384 B`）護欄 + `token-autopsy`；AE 降 **98.3%**（5 伺服器降 **99.6%**） | 零外部依賴；AST 驗證 0 網路連線；將折疊與快取鑑識合一 | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；需 **Python `>=3.11`**；採 `16KB` 硬截斷而非無損 JSON 序列化 |

---

## 60 秒自我檢測與場景決策矩陣

```bash
# 1. 離線稽核即時 stdio Schema（保持 After Effects 與 Bridge 面板開啟）
uvx hardfence mcp-audit

# 2. 檢查過去 7 天代理日誌中的快取雪崩與過大工具回傳
uvx hardfence autopsy --days 7
```

| After Effects 工作流 | 推薦設定 | 原因 |
| :--- | :--- | :--- |
| **僅 Claude Code + 輕量版 `Dakkshin` 13 工具伺服器** | Anthropic `defer_loading: true` | 零本機中介層需求 |
| **多用戶端動態設計工作站（`AE` + `PR` + Resolve + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/輪） | 跨所有創意伺服器進行零依賴 `stdio` 折疊 + `16KB` 上限 |
| **高頻讀取 `populate-template` / `inspect-comp` JSON 檢查** | 第一層折疊代理 + **Terse** 串聯 | 降低第 1 輪 `keyframeOptions` 稅並無損壓縮 JSON 陣列 |
| **遠端 HTTP/OAuth 或不受信任的社群外掛** | `mcp-compressor` 或 `mcpproxy-go` | 遠端驗證傳輸或 TPA 隔離防護 |

---

## 常見問題（FAQ）

### 1. 為何精簡只能將 `after-effects-mcp@1.13.0` 縮減 26.5%（22,250 → 16,355）？
像是 `set-effect-property`（`1,303 → 1,115`，−14.4%）與 `set-effect-keyframe`（`1,261 → 1,074`，−14.8%）都夾帶了高密度的結構化 `keyframeOptions` JSON Schema（單值 vs 陣列緩動的 `anyOf`、空間切線、數值邊界），這些結構欄位無法透過文字剝除器移除。

### 2. 為何部分評測稱 After Effects MCP 只有 13 個工具，而不是 57 個？
GitHub 上的 `Dakkshin/after-effects-mcp`（1,003★）在 `src/index.ts` 僅定義了 **13** 個 `server.tool()` 項目，而本處實測已發佈的 npm 套件 `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`）則暴露了 **57** 個工具（`22,250` 原始 Token）。

### 3. `hardfence` 的 `16KB` 截斷會弄壞 `list-available-effects` 嗎？
超過 `16,384` 位元組的輸出會乾淨截斷並附上分頁提示，確保未設防的 `maxResults: 5000` 呼叫不會撐爆上下文。建議將 `maxResults` 維持在保守範圍（`50`–`100`）或疊加 **Terse** 以取得無損緊湊 JSON。

### 4. 代理程式應該優先呼叫 `start-render` 還是 `render-aerender`？
建議優先使用 `render-aerender`：它會針對已儲存的 `.aep` 啟動背景無頭 `aerender` 程序，讓 `render-status` 能輪詢進度而不會阻塞 After Effects UI 或 CEP Bridge 面板。

---

## 相關評測與站內導覽

- **全量總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- **同品類後期工具評測**：[Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **繁體中文目錄**：[繁體中文基準總覽](../index.md)
