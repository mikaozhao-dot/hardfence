[English](../../en/tools/davinci-resolve.md) | [簡體中文](../../zh-CN/tools/davinci-resolve.md) | [繁體中文基準總覽](../index.md)

# DaVinci Resolve MCP Token 實測評測：37 個多工器工具、每輪 39,780 Token，為何靜態精簡反而會破壞它

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


將 AI 代理直接接入 Blackmagic Design 的 DaVinci Resolve，正在徹底改變後製自動化流程：不需手寫一次性 `DaVinciResolveScript` 腳本，代理程式即可直接在 32 條軌道之間查詢片段屬性、驗證 FCPXML 匯入、複製 Color 頁面調色節點（Grade），或檢查 Fairlight 音訊映射。但打開 Token 計費帳單後，許多工程團隊會立刻踩到陷阱：**在一台真實的 macOS 剪輯工作站上，光是掛載 `davinci-resolve` 這一個伺服器（37 個工具），第 1 輪冷啟動就會固定消耗 39,780 個輸入 Token，單工具平均高達 1,075 Token**——在全部 50 個 MCP 評測工具中屬於單工具 Schema 密度最高的一級。

更關鍵的陷阱在於：**DaVinci Resolve MCP 的膨脹並非來自複雜的 JSON Schema 結構巢狀，而是把整本英文操作手冊硬塞進 `description` 自然語言描述裡。** 若單純使用靜態精簡工具暴力截斷描述文字，模型反而會失去所有 `action` 名稱與參數規則，導致工具呼叫頻頻報錯。

> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助影片剪輯與 AI 工程團隊，下文對所有競品均如實列出其優勢、機制與 GitHub 倉庫邊界，對自家工具也同樣寫明限制（目前僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非 Terse 式無損結構化編碼），並提供完全離線、零網路連線的本機 CLI 複現指令（`uvx hardfence mcp-audit`）。

---

## 數據來源邊界與核心實測指標

- **數據來源標註**：**本機實測**（`local_measured`）
- **證據出處**：Antigravity 工作站本機 MCP 快取（`~/.gemini/antigravity/mcp/davinci-resolve/*.json`，共 37 個已快取工具定義），採用 `hardfence` 統一確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 測算。
- **膨脹診斷標籤**：`Verbose prose`（冗長描述）、`Metadata noise`（中繼資料雜訊）、`Tool sprawl`（工具蔓延）

| 核心指標 | 實測數值 | 說明 |
| :--- | :---: | :--- |
| **暴露工具數（`tool_count`）** | **37 個** | 37 個依功能域劃分的多工（Multiplexer）端點 |
| **原始冷啟動開銷（`raw_tokens`）** | **39,780 tok/輪** | 每次未命中快取或新會話啟動時全量注入系統前綴 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **1,075 tok** | 5 項常駐工作站 MCP 中單工具均值最高 |
| **靜態 Schema 精簡後（`minified_tokens`）** | **3,411 tok/輪** | 體積縮減 `-91.4%`，*但會誤刪內嵌於描述中的 action 文件* |
| **經 `hardfence mcp-diet` 折疊後（`folded_tokens`）** | **387 tok/輪** | 固定為 `mcp_discover` + `mcp_invoke` 雙微核心（**-99.0%**） |

在真實後期工作流程中，DaVinci Resolve 極少單獨執行。同一台工作站的 **5 項日常預設常駐基準**實測共包含 **193 個工具 = 99,331 tok/輪**（經 `mcp-diet` 折疊至 **387 tok/輪，-99.6%**）：其中 `davinci-resolve`（37 工具 / 39,780 tok）與 `libtv`（70 工具 / 38,413 tok）兩項就佔了將近 79% 的首輪開銷，其餘為 `chrome-devtools`（33 工具 / 9,165 tok）、`editroom`（44 工具 / 8,502 tok）與 `gbrain`（9 工具 / 3,471 tok）。若再同時開啟本機 `comfy-mcp`（39 工具 ≈ **19,341 tok/輪**），6 項合計 232 個工具，第 1 輪冷啟動底盤直接突破 **118,000 Token**。

---

## 架構深度拆解：把整本操作手冊塞進 `description` 的多工器

不同於「一個操作註冊一個工具」的細粒度 CRUD 伺服器，`davinci-resolve` 將數百個 Resolve Scripting API 壓縮進 **37 個功能域多工器**（如 `timeline`、`resolve_control`、`media_analysis`、`media_pool`、`timeline_item_color`、`fusion_comp`、`render`、`gallery_stills` 等）。幾乎所有工具的參數結構都共用同一個極簡外殼：

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

因為 `params` 本身只是無型別的 `object | null` 包裝，JSON Schema 屬性欄位幾乎沒有任何結構化約束資訊。伺服器作者不得不將全部 `action` 清單、回傳物件格式、Resolve 19.x 與 21.x 的版本行為差異以及防誤刪保護提示，全部直接寫進頂層 `description` 字串中。

### Top 5 最重工具實測拆帳

| 排名 | 工具名稱 | 原始 Token | 靜態精簡後 | 核心職責與膨脹根因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6,142** | **96** | **高達 21,677 字元的超長 docstring**，塞入 55+ 個時間軸動作：增刪鎖定軌道、`clip_where` 查詢、無損剪輯變體（`create_variant_from_ranges` / `ripple_insert`）、字幕與轉錄剪輯（`get_transcript`、`propose_cuts`、`apply_cuts`）、XML/AAF/FCPXML/DRP 匯入（`import_timeline_checked`）、Fairlight 音訊探測（`safe_set_audio_properties`）及 SMPTE 影格率陷阱警告。 |
| 2 | `resolve_control` | **3,342** | **88** | 宿主生命週期管理（`launch(headless?)`、`runtime_mode`、`get_version`）、背景任務輪詢（`job_status`）、`api_truth` 版本行為查詢與介面分頁切換。 |
| 3 | `media_analysis` | **3,036** | **94** | 專案級媒體分析、視覺與轉錄額度治理（`get_caps`、`set_caps_preset`、`get_ai_governance`）、分片批次任務（`start_batch_job`、`run_batch_job_slice`）、視覺合併（`commit_vision`）、感知層（`strata_run`、`take_diff`、`cut_candidates`）與故事節拍規劃（`plan_story_beats`）。 |
| 4 | `media_pool` | **2,605** | **94** | 媒體池資料夾樹管理、Resolve 21.1 原生多機位建立（`create_multicam_clip`）、最多 32 軌時間軸裝配（`create_timeline_from_clips`）、資料夾刪除與受保護的 `safe_*` / `*_checked` 封裝。 |
| 5 | `timeline_item_color` | **2,242** | **98** | Color 調色頁節點控制（`grade_evidence_base`、`safe_set_cdl`、`safe_copy_grade`、`safe_apply_drx`、`apply_trace_plan`、`safe_export_lut`）、Magic Mask v2 人工介入（`create_magic_mask`）、色彩分組與 `NodeIndex`（1-based）/ `item_index`（0-based）索引防錯提示。 |

*(第二梯隊體積依然龐大：`fusion_comp` 1,899 原始 / 88 精簡、`render` 1,838 / 93、`timeline_frame` 1,649 / 99、`timeline_item` 1,623 / 98、`media_pool_item` 1,510 / 86。)*

### 靜態精簡的悖論：為何 `39,780 → 3,411` 反而不可用？

只看數字很容易產生誤判：靜態 Schema 精簡能將 `davinci-resolve` 砍掉 **91.4%**（`39,780 → 3,411`，`timeline` 從 `6,142` 縮減到 `96`）。**但若直接把精簡後的 Schema 餵給模型，DaVinci Resolve MCP 會立刻失明。** 一旦 `description` 被截斷至約 120 字元，`timeline` 暴露給模型的只剩下 `{action: string, params: object}`，全部 55+ 個合法 `action` 名稱與參數規則都被刪光，模型只能盲猜字串並不斷觸發錯誤重試。

相較之下，按需 BM25 折疊（`hardfence mcp-diet`）走的是完全不同的路線：每輪僅暴露 **387 Token** 的雙微核心（`mcp_discover` + `mcp_invoke`）；當模型真正要剪輯時間軸時，才透過 `mcp_discover` 拉取 **完整未截斷** 的 `timeline` Schema，必要時還能呼叫伺服器內建的 `timeline(action="action_help", params={"name": "<action>"})` 取得單一動作的詳細參數與範例——既保住 99.0% 的首輪節省幅度，又一字不漏保留操作文件。

---

## 兩層成本拆解與 DaVinci Resolve 真實工作流踩坑點

### 第一層：冷啟動 Schema 稅與 5 分鐘 Prompt Cache 擊穿雪崩

許多團隊以為開啟 Prompt Caching 就能無視這 39,780 Token，但在實際 DaVinci Resolve 剪輯互動中，快取失效極為頻繁：

1. **算圖匯出與 AI 分析輕易擊穿 5 分鐘 TTL**：主流模型的前綴快取預設存活時間只有 **5 分鐘**。切到 Deliver 頁等待 ProRes 匯出、執行 `transcribe_audio` 或等待 `detect_scene_cuts` 完成，往往超過 5 分鐘；只要超時，下一句簡單的「把第 3 個片段往左移動 10 畫格」就會觸發快取未命中，對 `39,780` Token（乃至 5 伺服器合計 `99,331` Token）重新全額計費寫入快取。
2. **宿主重啟與無頭模式切換**：Resolve 偶爾當機重啟，或透過 `resolve_control` 切換執行模式導致橋接重連，只要工具註冊表有任何微調，前綴雜湊就會立刻失效。
3. **子代理平行放大**：每派發一個子代理去核對音訊映射或檢查算圖預設集，都要重新繳交一次 `39,780` Token 的冷啟動開銷。

### 第二層：執行時期回傳載荷滾雪球與 Resolve API 隱性重試迴圈

一旦開始執行工具呼叫，DaVinci Resolve 的工程狀態樹與底層 API 限制會迅速撐爆上下文：

- **靜格 Base64 與 DRX 文字內聯**：`gallery_stills.grab_and_export` 在 Schema 文件中明確說明會將匯出的 DRX 文字與靜格圖片以 `base64` 形式直接塞入回傳值（且回放期間呼叫會直接回報 `PLAYBACK_ACTIVE` 拒絕執行）。
- **時間軸與逐字稿大陣列重播**：`timeline.get_items`、`timeline.probe_timeline_structure`、`timeline.get_transcript` 以及 `folder.get_clips` 會吐出大量片段邊界、標記中繼資料與逐詞時間戳陣列，並在後續每一輪微調中持續重播。
- **靜默 API 限制誘發多輪無效重試**：`timeline.safe_set_audio_properties` 明確警告 Resolve Scripting API 會靜默忽略 Volume、Pan 與 EQ 寫入（回傳 `known_limitation`）；`probe_timeline_structure` 提醒先匯入 WAV 音訊會鎖死專案匯入影格率（脫離時間軸 fps）；`timeline_item_color.create_magic_mask` 會回傳 `needs_hitl` 要求人工在 UI 點擊。每踩中一項限制，模型就會在背負龐大歷史上下文的前提下多跑數輪排錯。

---

## 6 款主流 MCP 省 Token 方案客觀對比

沒有任何單一方案能解決所有本機非編橋接與遠端 SaaS 工作流限制，以下是目前 6 套真實方案在 DaVinci Resolve 場景下的客觀對比：

| 方案名稱 | 核心治理層級 | 支援傳輸與執行環境 | 實測 / 公開數據 | 核心優勢 | 真實局限與權衡 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 託管 API / `mcp_toolset`（0 本機代理） | 初始節省約 **85%**（[Anthropic 工程實測](https://www.anthropic.com/research/advanced-tool-use)） | 零本機代理程序；原生維護伺服器端 Prompt Cache 前綴邊界 | 綁定 Anthropic API 與 Claude Code，無法用於 Cursor、Codex CLI 或 Antigravity；不壓縮第二層回傳載荷 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一層 + 可選第二層（`--shrinkfit`） | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | Schema 節省 **70%–97%**；`--shrinkfit` 可恢復截斷 `>20,000` 字元回傳 | 原生支援遠端 HTTP/SSE/OAuth；支援多檔位壓縮與可恢復 `--shrinkfit` | 依賴編譯態 Rust/PyO3/napi-rs 原生二進位檔；無離線會話帳單稽核或快取擊穿鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離 | `stdio`、`streamable-http`、`sse`（Go 常駐程序 + Web UI） | BM25 按需召回大幅降稅；突破 40/128 工具數上限 | 內建工具投毒攻擊（TPA）隔離與 Snyk/Semgrep/Trivy SARIF 掃描；彙整本機與遠端服務 | 常駐 Go 守護程序、Web UI 與隔離審批流程對個人剪輯偏重；無第二層 JSON 無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層（工作區隔離） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 取決於人工拆分 Workspace 粒度 | 視覺化 Web UI 可將「DaVinci 剪輯」與「程式開發」工作區隔離，支援單工具開關 | 依賴 Docker/Node.js + 資料庫堆疊；工作區內部不做單輪自動 BM25 折疊；上游文件提示維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二層：回傳體** | 僅 `stdio`（Python `terse-mcp`） | GitHub API 回傳降 **59.1%**；冗長 JSON 降 **40%–80%+**；MCP 結果成本降 **22.6%** | 透過 `__terse_dict__` + `__terse_table__` 無損壓縮重複鍵名，100% 保留片段與標記欄位 | **不折疊初始 `tools/list` Schema**（DaVinci Resolve 的 39,780 tok/輪仍原樣保留，須與第一層折疊器疊加） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（作者專案）* | 第一層 + `16KB` 硬上限 + 稽核 | 僅 `stdio`（純 Python `>=3.11` 標準庫，0 外部依賴） | Resolve 降 **99.0%**（`39,780 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | 0 外部依賴且 AST 驗證 0 網路連線；`<0.2ms` BM25 折疊 + `token-autopsy` 快取雪崩鑑識 | **僅支援 `stdio`**（無 Web UI、無遠端 HTTP/OAuth）；要求 Python `>=3.11`；超過 `16KB` 採硬截斷而非 Terse 式無損結構編碼 |

*實務組合建議*：由於 `davinci-resolve` 的 `timeline.get_items` 與 `media_analysis` 常回傳高度重複的 JSON 陣列，將 **`Terse` 疊加在第一層折疊代理（如 `mcp-diet` 或 `mcp-compressor`）之下**，即可同時將首輪 Schema 壓低至 `387` Token 並無損壓縮大型時間軸 JSON 回傳。

---

## 60 秒本機自我檢測與場景選型指南

### 60 秒離線摸底指令

保持本機 DaVinci Resolve 開啟（確保 MCP 橋接能回應 `tools/list`），在終端機執行以下完全離線的唯讀指令（0 次網路連線）：

```bash
# 1. 掃描目前設定檔內各 MCP 伺服器的冷啟動 tools/list 開銷
uvx hardfence mcp-audit

# 2. 回溯過去 7 天真實會話日誌，拆帳是快取擊穿還是回傳體滾雪球
uvx hardfence autopsy --days 7

# 3. 若需將 .mcp.json 內的本機 stdio 伺服器一鍵折疊至 387 tok/輪：
uvx hardfence mcp-diet enable --config .mcp.json
```

### 場景選型建議

- **僅使用 Claude Code / Anthropic API，且不想引入本機代理**：在 `davinci-resolve` 等重型工具上啟用原生 `defer_loading: true`。
- **本機 DaVinci Resolve 與遠端 HTTP/OAuth 團隊 MCP 混用**：選用 **Atlassian Labs `mcp-compressor`**（大型時間軸查詢建議開啟 `--shrinkfit`）。
- **混掛來源不明的社群外掛、重視提示詞注入防護**：選用 **`mcpproxy-go`** 取得 BM25 折疊與 TPA 隔離保護。
- **多輪高頻讀取 `timeline.get_items` / 轉錄逐字稿大陣列**：在第一層折疊代理下疊加 **`Terse`**，並優先用 `clip_where` 條件過濾取代全時間軸傾印。
- **混用 Cursor / Claude Code / Codex 的本機剪輯工作站**：使用零依賴、純 `stdio` 的 **`hardfence`（`mcp-diet` + `token-autopsy`）** 壓平冷啟動底盤並定位 5 分鐘快取失效節點。

---

## 常見問題（FAQ）

### 1. 為何 `davinci-resolve` 只有 37 個工具，平均每個工具卻高達 1,075 Token？
因為這 37 個工具全部屬於動作多工器（`{action, params}`），每個工具都將數十個子動作、回傳結構、版本相容警告與安全護欄直接寫進 `description` 長文字中。單一 `timeline` 工具的描述就長達 `21,677` 字元（`6,142` Token），前 5 大工具合計佔去全伺服器 `39,780` 原始 Token 中的 `17,367` Token。

### 2. 既然靜態精簡能將 `39,780` 壓至 `3,411` Token（-91.4%），為何不直接精簡描述？
靜態精簡會把寫在自然語言描述裡的合法 `action` 清單與 `params` 鍵名一併裁掉，導致模型連 `timeline` 支援哪些操作都不知道。採用按需檢索折疊（`mcp_discover` 或 `get_tool_schema`）平時僅花費 `387` Token，真正需要剪輯或調色時才載入完整未截斷文件，才能兼顧可用性與省流。

### 3. 已經開啟 Prompt Caching，為何使用 DaVinci Resolve 幾十分鐘仍會迅速燒光額度？
Deliver 算圖匯出、`transcribe_audio` 批次處理或手動在 Color 頁面調色很容易超過 **5 分鐘** 的快取 TTL 視窗；一旦快取過期或 Resolve 重啟重連，下一句指令就會對 `39,780` Token（或 5 伺服器合計 `99,331` Token）重新全額觸發 Cache Write 計費。

### 4. `hardfence mcp-diet` 能防止靜格 Base64 匯出或超大 `get_transcript` 撐爆上下文嗎？
可以透過硬上限防護：`mcp-diet` 針對過大的 `tools/call` 回傳強制執行確定性 `16KB`（`16,384 B`）截斷並附上分頁提示；但若你需要在 `16KB–50KB` 區間內 100% 無損保留所有片段 JSON 欄位，建議疊加 **Terse** 或改以 `folder_path` 輸出磁碟檔案取代內聯 Base64 靜格。

---

## 相關評測與站內導覽

- **全量總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- **同品類深度評測**：[EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **繁體中文目錄**：[繁體中文基準總覽](../index.md)
