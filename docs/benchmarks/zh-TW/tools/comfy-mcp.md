[English](../../en/tools/comfy-mcp.md) | [簡體中文](../../zh-CN/tools/comfy-mcp.md) | [繁體中文基準總覽](../index.md)

# ComfyUI MCP (`comfy-mcp`) Token 實測評測：39 個工具、約 19,341 Token/輪，以及上游自爆的 109 KB 輸出截斷事故

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


將 `comfy-cli` 封裝為 MCP 伺服器後，Claude Code 或 Cursor 即可將 ComfyUI 節點管線化身為可由代理程式驅動的影像與影片工廠：直接搜尋範本、檢查 `object_info` 節點連線、改寫工作流槽位、驗證圖譜並輪詢 `prompt_id` 任務狀態。但代價十分明確：**光是掛載 `comfy-mcp`（39 個工具），每輪冷啟動就會新增約 19,341 個輸入 Token**（平均每個工具 `496` Token）。

若將 `comfy-mcp` 並入前述工作站的 5 項日常常駐基準（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **193 個工具 / 99,331 tok/輪**），6 個伺服器合計達到 **232 個工具，第 1 輪未算出一張畫格就已突破 118,000 Token（118,672 tok/輪）**。更耐人尋味的是，`comfy-mcp` 自己的 Schema 文件就承認了為何第二層上限防護至關重要：它的 `discover` 工具過去在預設參數下會回傳 `~63 KB`（排版縮排後 `~109 KB`），直接撞穿 `MAX_MCP_OUTPUT_TOKENS` 導致用戶端當機。

> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助影像生成與 AI 工程團隊，下文對所有競品均如實列出其優勢、機制與 GitHub 倉庫邊界，對自家工具也同樣寫明限制（目前僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非 Terse 式無損結構化編碼），並提供完全離線、零網路連線的本機 CLI 複現指令（`uvx hardfence mcp-audit`）。

---

## 數據來源邊界與雙口徑技術說明

- **數據來源標註**：**本機實測**（`local_measured`）
- **證據出處**：本機 `stdio` 實測探針（`mcp_probe.probe_server` 透過 `comfy_mcp.server:main` 探測，`comfy_mcp` v0.10.0），採用 `hardfence` 統一確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 測算。
- **膨脹診斷標籤**：`Verbose prose`（冗長描述）、`Deep schemas`（深層巢狀 Schema）、`Metadata noise`（中繼資料雜訊）

| 核心指標 | 實測數值 | 說明 |
| :--- | :---: | :--- |
| **暴露工具數（`tool_count`）** | **39 個** | 封裝 `comfy-cli` 範本、`object_info`、工作流槽位、任務與輸出擷取 |
| **原始冷啟動開銷（鎖定基準口徑）** | **≈ 19,341 tok/輪** | R2 工作站鎖定基準（平均 `496` tok/工具；與 5 伺服器疊加破 `118,000`） |
| **靜態 Schema 精簡後（`minified_tokens`）** | **3,909 tok/輪** | 採自本機 `comfy_mcp` v0.10.0 即時快照（較即時實探 `17,510` 降 `-77.7%`） |
| **經 `hardfence mcp-diet` 折疊後（`folded_tokens`）** | **387 tok/輪** | 固定為 `mcp_discover` + `mcp_invoke` 雙微核心（較 `19,341` 降 **-98.0%**） |

*遙測與口徑註記*：在鎖定的 R2 工作站基準測試套件中，`comfy-mcp` 佔 **`39` 個工具 ≈ `19,341` tok/輪**（平均 `496` tok，折疊至 `387` 降 `-98.0%`，使 5 伺服器 `99,331`-token 技術棧推升至 `118,672` / `>118,000` tok/輪）。對本機安裝的 `comfy_mcp` v0.10.0 套件重新執行 `stdio` 探測，則在完全相同的 `39` 個工具上測得 **`17,510` 原始 Token（`3,909` 精簡 Token）**——以下 5 項 `top_heavy_tools` 細項數字均直接採自此 v0.10.0 即時 Schema 快照。

---

## 架構深度拆解：`comfy-cli` 封裝、範本畫廊與槽位覆寫契約

`comfy-mcp` 透過 39 個工具將 `comfy-cli` 依工作流生命週期暴露給模型：工作流探索（`search_templates`、`get_template`、`fetch_template`、`discover`）、即時節點檢查（`nodes`、`node_dependencies`、`workflow_deps`）、前端 JSON 參數化（`list_workflow_slots`、`set_workflow_slot`、`vary_workflow`、`validate_workflow`）、執行與生命週期管理（`run_workflow`、`run_template`、`job`、`free_memory`、`get_logs`）以及資產與模型管理（`search_models`、`download_model`、`fetch_outputs`）。

與主要依靠結構 `$defs` 膨脹的 `libtv` 不同，`comfy-mcp` 的第一層體積主要是被詳盡的 `Args:` / `Gotchas:` / `Freshness:` 操作警示字串、多模式節點查詢參數，以及字串與結構化物件雙寫法覆寫 Schema（`"ADDR=VALUE"` 字串 vs. 結構化 `$defs` 物件）撐大。

### Top 5 最重工具實測拆帳（`comfy_mcp` v0.10.0 即時探測）

| 排名 | 工具名稱 | 原始 Token | 靜態精簡後 | 核心職責與 Schema 膨脹驅動因子 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **2,401 字元超長 docstring**，封裝 `comfy templates ls`（約 558 筆範本畫廊資料），詳述兩階段片語/全詞比對、`exclude_api` 過濾（區分付費 `API` 標記雲端範本與免費本機範本）以及 24 小時快取新鮮度警告。 |
| 2 | `nodes` | **770** | **259** | 多模式 `object_info` 節點目錄檢視器（`search`、`get`、`list`、`upstream`、`downstream`、`path`、`types`、`categories`），共含 **13 個參數**（`action`、`query`、`name`、`produces`、`accepts`、`category`、`pack`、`label`、`limit`、`from_type`、`to_type`、`max_depth`、`max_paths`）。 |
| 3 | `set_workflow_slot` | **719** | **213** | 參數化前端格式工作流槽位（`comfy workflow set-slot`），同時支援 `"ADDR=VALUE"` 字串（會執行 `json.loads` 強制轉型）或結構化 **`$defs/SlotOverride`**（`address`、`value`）以保留如 `"true"` 或 `"123"` 等字面量字串。 |
| 4 | `vary_workflow` | **719** | **237** | 對前端工作流的槽位取值清單進行批次展開，輸出變體 JSON（`comfy workflow vary`），使用結構化 **`$defs/SlotVariants`**（`address`、`values`）或 `"ADDR=[...]"` 字串。 |
| 5 | `run_workflow` | **694** | **112** | **2,013 字元 docstring**，封裝 `comfy run --workflow`：說明同步 `wait` 與非同步 `prompt_id` 輪詢（`job`）、`110s` 用戶端逾時上限、`confirm_spend` 額度閘門與透過 `get_logs` 排查 OOM 當機。 |

---

## 兩層成本拆解：ComfyUI 工作流如何同時擊穿快取與用戶端上限

### 第一層：冷啟動 Docstring 稅與高耗時算圖引發的 5 分鐘快取過期

光是 **≈ `19,341` tok/輪**（v0.10.0 即時探測 `17,510` tok/輪）的 Schema 就吃掉 200k 上下文視窗將近 10%。更棘手的是，`run_workflow` 明確記載單次等候有 `110s` 上限，面對 Wan/Flux/影片擴散等重型算圖工作流必須改走非同步 `job` 輪詢，經常耗時超過 **5 分鐘**。當 ComfyUI 生成執行 6–10 分鐘或觸發顯示記憶體（VRAM）OOM 導致必須呼叫 `restart_comfyui` + `free_memory` 時，上游 5 分鐘 Prompt Cache 早已過期——迫使下一輪 `job(action="status")` 或 `get_logs` 重新對 `19,341` Token（或 6 伺服器創作棧的 `>118,000` Token）全額繳納 Cache Write 費用。

### 第二層：上游文件親自留證的「109 KB 輸出截斷災難」

在整個 MCP 生態系中，`comfy-mcp` 提供了最明確的實證說明為何第二層輸出上限不可或缺。其 `discover` docstring（`comfy_mcp` v0.10.0）原文直書：

> *"`The default USED to return all 35 schema bodies — ~63 KB from the CLI and ~109 KB once pretty-printed, which exceeded a standard cap and made the tool uncallable at its own default. Measured on comfy-cli 1.15.0.`"*

由於 MCP 用戶端會透過從 JSON 中途硬切來強制執行 `MAX_MCP_OUTPUT_TOKENS`（通常為 `25,000` Token），過大的回傳體會直接損毀而無法解析。日常運行 ComfyUI 會話還有三大第二層風險：

1. **未分頁的目錄與節點圖譜傾印**：針對約 558 筆畫廊紀錄呼叫 `search_templates`，或在裝滿自訂節點包的工作站執行 `nodes(action="list")` 讀取 `object_info`，會瞬間把數十 KB 的節點定義塞滿對話歷史。
2. **內聯 Base64 圖片預覽**：呼叫 `fetch_outputs(inline_images=True)` 會將 Base64 編碼的圖片載荷（僅受 `_INLINE_IMAGE_MAX_BYTES` 限制）直接寫入對話歷史，遠不如改用 `url_only=True` 或透過 `out_dir` 寫入磁碟路徑省流。
3. **驗證盲點誘發多輪重試迴圈**：`validate_workflow` 明確警告存在四個盲點：`(1)` 漏報必填缺失輸入；`(2)` `COMFY_DYNAMICCOMBO_V3` 子輸入盲區；`(3)` 舊版 UI 匯出 JSON 會跳過節點檢查直接通過（回傳 `valid: true`，除非留意 `non_node_key` 警告）；`(4)` 不估算 VRAM 配置或 OOM 風險。此外，`set_workflow_slot` 的字串簡寫 `"6.text=true"` 會透過 `json.loads` 靜默強制轉型，除非改用 `$defs/SlotOverride`——踩中任一項都會在背負龐大工作流 JSON 的情況下觸發多輪重試。

`hardfence mcp-diet` 將全部 39 個工具從 `19,341` tok/輪折疊至 **`387` tok/輪（`-98.0%`）**，僅在需要寫入槽位或預檢時才按需載入完整未截斷的 `set_workflow_slot` 或 `validate_workflow` Schema（完整保留 `Gotchas:` 警告，不像靜態精簡般誤刪！），並在未分頁查詢企圖傾印 `object_info` 時，強制執行確定性 `16KB`（`16,384 B`）截斷保護與分頁縮限提示。

---

## 6 款主流 MCP 省 Token 方案客觀對比

| 方案名稱 | 核心治理層級 | 支援傳輸與執行環境 | 實測 / 公開數據 | 核心優勢 | 真實局限與權衡 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 託管 API / `mcp_toolset`（0 本機代理） | 初始節省約 **85%**（[Anthropic 工程實測](https://www.anthropic.com/research/advanced-tool-use)） | 零本機代理程序；原生維護伺服器端 Prompt Cache 邊界 | 鎖定 Anthropic API 與 Claude Code（不支援 Cursor、Codex CLI、Antigravity）；不截斷或壓縮第二層回傳體 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一層 + 可選第二層（`--shrinkfit`） | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | Schema 節省 **70%–97%**；`--shrinkfit` 可恢復截斷 `>20,000` 字元回傳 | 支援遠端 HTTP/SSE/OAuth（適合連線遠端 GPU Pod 上的 ComfyUI 端點）；具可恢復 `--shrinkfit` | 依賴編譯態 Rust/PyO3/napi-rs 原生二進位檔；無離線會話帳單或快取擊穿鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離 | `stdio`、`streamable-http`、`sse`（Go 常駐程序 + Web UI） | BM25 按需召回大幅降稅；突破 Cursor 40 工具上限 | 具工具投毒攻擊（TPA）隔離與 SARIF 掃描（防範第三方自訂節點說明注入提示詞） | 常駐程序 + Web UI + 隔離審批對單機跑圖工作站偏重；無第二層 JSON 無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層（工作區隔離） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 取決於人工拆分 Workspace 粒度 | 乾淨的 Web UI 可將 AIGC/ComfyUI 工作區與程式開發工作區隔開 | 需 Docker/Node.js + 資料庫；進入啟用中的 ComfyUI 工作區後仍會全量載入 39 個工具；上游提示維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二層：回傳體** | 僅 `stdio`（Python `terse-mcp`） | GitHub API 回傳降 **59.1%**；冗長 JSON 降 **40%–80%+**；MCP 結果成本降 **22.6%** | `__terse_dict__` + `__terse_table__` 無損序列化，壓縮重複的 `search_templates` / `nodes` JSON 陣列 | **不折疊初始 `tools/list` Schema**（`19,341` tok/輪仍原樣存在，須與第一層折疊器疊加） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（作者專案）* | 第一層 + `16KB` 硬上限 + 稽核 | 僅 `stdio`（純 Python `>=3.11` 標準庫，0 外部依賴） | `comfy-mcp`（39 工具）降 **98.0%**（`19,341 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | 0 外部依賴且 AST 驗證 0 網路連線；`<0.2ms` BM25 折疊 + `16KB` 安全上限 + `token-autopsy` | **僅支援 `stdio`**（無 Web UI、無遠端 HTTP 或 OAuth）；要求 Python `>=3.11`；超過 `16KB` 採硬截斷而非 Terse 式無損 JSON 重編碼 |

---

## 60 秒本機自我檢測與場景選型指南

### 60 秒離線測量你的 ComfyUI MCP 佔用

```bash
# 1. 掃描 comfy-mcp 與本機所有伺服器的冷啟動 tools/list 開銷
uvx hardfence mcp-audit

# 2. 檢查過去 7 天會話記錄：是算圖期間 5 分鐘快取失效，還是節點 JSON 傾印更傷額度
uvx hardfence autopsy --days 7

# 3. 將 .mcp.json 內的本機 stdio MCP 伺服器折疊至 387 tok/輪
uvx hardfence mcp-diet enable --config .mcp.json
```

### 場景選型建議

- **ComfyUI 部署於遠端雲端 GPU 且走 Streamable HTTP / SSE / OAuth**：選用 **Atlassian Labs `mcp-compressor`**（開啟 `--shrinkfit`）或 **`mcpproxy-go`**。
- **純 Claude Code / Anthropic API 工作流**：在 `comfy-mcp` 上啟用原生 `defer_loading: true`。
- **頻繁瀏覽大量 `nodes` / `search_templates` JSON 且不能遺失任何欄位**：在第一層折疊代理之下疊加 **`Terse`**，且呼叫 `fetch_outputs` 時務必傳入 `url_only=True` 或 `out_dir` 以取代 `inline_images=True`。
- **本機工作站同時掛載 `comfy-mcp` + DaVinci Resolve + LibTV（混用 Cursor / Claude Code / Codex）**：使用 **`hardfence`（`mcp-diet` + `token-autopsy`）**，將整組多伺服器技術棧鎖定在 `387` tok/輪。

---

## 常見問題（FAQ）

### 1. 為何基準總表將 `comfy-mcp` 標記為 39 個工具 ≈ 19,341 tok/輪，而即時 v0.10.0 實探顯示為 17,510 Token？
`19,341` tok/輪是工作站 R2 全套對比的鎖定基準數字（單工具平均 `496` tok，折疊至 `387` 降 `-98.0%`，並使 6 伺服器工作站總量突破 `118,000` tok/輪）。直接對本機安裝的 `comfy_mcp` v0.10.0 wheel 重新執行探測，會因版本間文件字串微調而在相同的 `39` 個工具上測得 `17,510` 原始 Token（`3,909` 精簡 Token）。

### 2. 為何不能對 `comfy-mcp` 使用盲目的靜態精簡？
像是 `validate_workflow`（`1,259` 字元 docstring）與 `set_workflow_slot` 都將關鍵邊界陷阱寫在文字描述裡——例如 4 項驗證盲點、`110s` 執行逾時，以及未使用 `$defs/SlotOverride` 時 `json.loads` 會將字串強制轉為布林值。`mcp-diet` 平時維持在 `387` Token，僅在代理程式實際搜尋該工具時才交付完整的 `Gotchas:` 說明。

### 3. 為何 `comfy-mcp` 自己的 `discover` 工具過去曾撞穿輸出上限？
如 `comfy_mcp` v0.10.0 文件所載，預設一次回傳全部 35 個 CLI 指令的 Schema 本體會產生約 `63 KB` 原始資料（縮排排版後約 `109 KB`），超過用戶端 `MAX_MCP_OUTPUT_TOKENS`（`25,000`）上限並在 JSON 中途遭到截斷。`hardfence` 的 `16KB` 護欄正是為了防範 `nodes` 或 `search_templates` 發生類似的未分頁傾印。

### 4. 在 `run_workflow` + `fetch_outputs` 迴圈期間，如何進一步降低 ComfyUI Token 消耗？
搜尋免費本機範本時務必設定 `exclude_api=True`；優先使用 `$defs/SlotOverride` 物件而非純字串賦值；呼叫 `fetch_outputs` 時搭配 `out_dir` 或 `url_only=True`（避免 `inline_images=True` 的 Base64 膨脹）；並將初始 Schema 折疊至 `387` Token，避免超過 5 分鐘的擴散算圖觸發 `19,341+` Token 的快取失效重計費。

---

## 相關評測與站內導覽

- **全量總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- **同品類 AIGC 與 3D 評測**：[LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **繁體中文目錄**：[繁體中文基準總覽](../index.md)
