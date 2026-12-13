[English](../../en/tools/libtv.md) | [簡體中文](../../zh-CN/tools/libtv.md) | [繁體中文基準總覽](../index.md)

# LibTV MCP Token 實測評測：70 個畫布工具、每輪 38,413 Token，為何 `$defs`/`oneOf` 結構無法靠靜態精簡解決

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


將 AI 代理接入 LibTV 後，劇本撰寫、語音合成、分鏡節點連線、影片生成與時間軸匯出都能整合進單一程式化畫布。但在真實創作工作站上，**光是一個 `libtv` 伺服器就暴露了 70 個獨立工具，第 1 輪冷啟動固定消耗 38,413 個輸入 Token**（單工具平均 `549` Token）。

更值得注意的是，`libtv` 與 `davinci-resolve`（`39,780` 原始 Token）展現出截然不同的架構特徵：**靜態 Schema 精簡在 `libtv` 上幾乎失效**。`davinci-resolve` 只要裁掉長文字描述就能縮減 `91.4%`，而 **`libtv` 經過靜態精簡後依然高達 23,787 Token——僅減少 `-38.1%`，體積仍是 `hardfence` `387` Token 折疊微核心的 61 倍**。原因在於 `libtv` 的膨脹是結構性的：由 Pydantic 產生的巢狀 `$defs` 區塊、`oneOf` 操作判別器、`sha256` 修訂版雜湊正規表示式，以及多重表單契約全部直接寫進 JSON Schema 骨架中。

> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助影片創作與 AI 工程團隊，下文對所有競品均如實列出其優勢、機制與 GitHub 倉庫邊界，對自家工具也同樣寫明限制（目前僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非 Terse 式無損結構化編碼），並提供完全離線、零網路連線的本機 CLI 複現指令（`uvx hardfence mcp-audit`）。

---

## 數據來源邊界與核心實測指標

- **數據來源標註**：**本機實測**（`local_measured`）
- **證據出處**：Antigravity 工作站本機 MCP 快取（`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`，共 70 個已快取工具定義），採用 `hardfence` 統一確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 測算。
- **膨脹診斷標籤**：`Verbose prose`（冗長描述）、`Deep schemas`（深層巢狀 Schema）、`Redundant enums`（冗餘列舉）

| 核心指標 | 實測數值 | 說明 |
| :--- | :---: | :--- |
| **暴露工具數（`tool_count`）** | **70 個** | 涵蓋劇本、節點畫布圖譜、音色、影片生成、代理託管與匯出 |
| **原始冷啟動開銷（`raw_tokens`）** | **38,413 tok/輪** | 工作站 5 項常駐服務中排名第 2 的消耗來源 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **549 tok** | 由深層 `$defs` 與圖譜邊更新契約推升 |
| **靜態 Schema 精簡後（`minified_tokens`）** | **23,787 tok/輪** | 僅減少 **`-38.1%`**——結構化 JSON Schema 抗靜態壓縮 |
| **經 `hardfence mcp-diet` 折疊後（`folded_tokens`）** | **387 tok/輪** | 固定為 `mcp_discover` + `mcp_invoke` 雙微核心（**-99.0%**） |

在工作站的 **5 項日常預設常駐基準**中，共 **193 個工具 = 99,331 tok/輪**（折疊後 **387 tok/輪，-99.6%**）：`davinci-resolve`（37 工具 / 39,780 tok）與 `libtv`（70 工具 / 38,413 tok）兩項合計就佔去近 80% 的首輪預算，其餘為 `chrome-devtools`（33 工具 / 9,165 tok）、`editroom`（44 工具 / 8,502 tok）與 `gbrain`（9 工具 / 3,471 tok）。若再同時開啟本機 `comfy-mcp`（39 工具 ≈ **19,341 tok/輪**），6 個伺服器合計 232 個工具的首輪底盤直接衝破 **118,000 Token**。

---

## 架構深度拆解：畫布有向圖、`$defs` 與長耗時非同步編排

不同於把邏輯藏進純文字描述的多工器伺服器，`libtv` 將 **70 個強型別 Pydantic 風格 JSON Schema 工具**劃分為五大功能層：

1. **專案、劇本與連貫性檢查**：`create_project`、`create_script_v2`、`write_screenplay`、`check_continuity`、`read_project_context`
2. **畫布節點圖譜與有向邊連線**：`create_node`、`update_node`、`delete_node`、`read_node`、`manage_group`、`apply_asset_to_canvas`
3. **模型檢索、語音合成與生成執行**：`search_models`、`get_model`、`generate_video`、`generation_submit`、`design_voice`、`synthesize_speech`
4. **無頭代理託管與互動卡片**：`run_agent`、`get_agent_status`、`steer_agent_run`、`ask_followup_questions`、`answer_agent_questions`
5. **時間軸裝配與持久交付匯出**：`apply_timeline_edit`、`export_readiness`、`export_video`、`prepare_project_delivery`

由於 `libtv` 直接在 JSON Schema 層使用 `$defs`、`oneOf` 判別分支、`minLength`/`maxLength` 邊界以及 `sha256-[a-f0-9]{64}` 正規表示式（用於 `expectedRevision` 與 `idempotencyKey`）嚴格驗證圖譜變更，單純刪減文字說明幾乎動搖不了 Schema 的核心體積。

### Top 5 最重工具實測拆帳

| 排名 | 工具名稱 | 原始 Token | 靜態精簡後 | 核心職責與結構膨脹驅動因子 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2,049** | **1,466** | 繪製互動式結構化追問卡片（最多 3 個問題、視覺預覽、語音試聽、略過/重新整理次級動作、`skill_template_selection` 最多 12 個候選）。定義了 **6 個巢狀 `$defs`**（`FollowupAction`、`FollowupContext`、`FollowupFieldInput`、`FollowupOption`、`SecondaryAction`、`SkillTemplateIdentity`）與嚴格長度限制，靜態精簡後仍達 `1,466` Token。 |
| 2 | `export_video` | **1,994** | **1,306** | 提交具冪等性的長耗時合成/匯出任務（`clips`、`audio_tracks`、`subtitles`、`reuse_clip_node_key`、`resume_task_id`），內含 **5 個巢狀 `$defs`**（`ExportAudioTrack`、`ExportClip`、`ExportTransition`、`SubtitleCue`、`SubtitleTrack`），包含毫秒正規化、`>=0.2s` 轉場下限與 `0.01s` ASS 字幕精確度檢查。 |
| 3 | `update_node` | **1,740** | **693** | 原子性更新節點參數、顯示名稱、內容與**有向畫布圖譜邊**（`leftAdd`、`leftEnsure`、`leftRemove`、`rightAdd`、`rightEnsure`、`rightRemove`），受 `expectedRevision`、`idempotencyKey` 與 `run=true` 持久執行保護。 |
| 4 | `create_node` | **1,609** | **618** | 建立畫布節點、左右參考邊與父群組座標（`x`/`y`、`nodeType`、`model`、`params`、`idempotencyKey`、`run`），呼叫前須先透過 `search_models` + `get_model` 滿足 `inputContract`。 |
| 5 | `generate_video` | **1,385** | **689** | 驗證（`run=false`）或啟動（`run=true`）持久影片生成任務，支援 `startFrameNode`、`endFrameNode`、`referenceAudioNodes`、`referenceImageNodes`、`referenceVideoNodes` 與 `{{Node <nodeId>}}` 提示詞插值。 |

*(緊隨前五名之後的重型工具同樣由結構主導：`prepare_project_delivery` 為 `1,343` 原始 / `950` 精簡；`run_agent` 為 `1,318` / `881`；`export_readiness` 為 `1,187` / `866`；`apply_timeline_edit` 為 `1,166` / `1,046`——內嵌 10 種 `oneOf` 片段編輯 Schema，靜態精簡總共只縮減 120 Token！)*

---

## 兩層成本拆解：`libtv` 如何同時在首輪與生成期間持續失血

### 第一層：為何 `$defs` / `oneOf` 必須靠按需折疊，而非靜態精簡

即使執行 `minify_tool_schema()`，這 70 個 `libtv` 工具在每一輪對話仍佔用 **23,787 Token**（約佔 200k 上下文視窗的 `12%`）。原因在於 `ask_followup_questions`（`1,466` 精簡）、`export_video`（`1,306` 精簡）、`apply_timeline_edit`（`1,046` 精簡）與 `prepare_project_delivery`（`950` 精簡）的深層 `$defs` 與 `oneOf` 驗證樹無法被文字精簡器刪除。只有按需 BM25 折疊（`hardfence mcp-diet`，每次依意圖回傳 Top-4 最相關 Schema）能把第 1 輪從 `38,413` 壓低至 **`387` Token（`-99.0%`）**，並在需要時透過 `mcp_discover` 回傳完整 `$defs` 結構，確保 `expectedRevision` 與 `ExportClip` 驗證不致損壞。

同時與本機非編軟體類似，**5 分鐘 Prompt Caching TTL 會在 AIGC 等待期間頻繁失效**：送出一批多鏡頭 `generate_video` 或 `run_agent` 任務後等待 5–8 分鐘算圖完成，前綴快取多半已經過期，下一輪狀態查詢就會重新為 `38,413`（或 5 伺服器合計 `99,331`）個 Schema Token 全額計費寫入快取。

### 第二層：單寫鎖輪詢與全量畫布投影滾雪球

在執行階段，`libtv` 的畫布編排模式會從三個方向放大 `tools/call` 歷史對話膨脹：

1. **單寫鎖（Single-Writer Lock）與持久任務輪詢**：`run_agent` 在背景無頭執行時會持有畫布單寫鎖，迫使呼叫端頻繁輪詢 `get_agent_status`、`task_status` 或 `get_web_operation_status`（比對 `cop_` 畫布寫入憑證與任務 ID），每次輪詢回傳的 JSON 都會不斷累積在會話歷史中。
2. **全量畫布投影（Canvas Snapshot）傾印**：呼叫 `read_project` 或 `get_project_snapshot` 會一次傳回節點圖譜、有向邊清單、群組佈局、修訂版本雜湊與持久媒體 URL；在多輪修改圖譜的過程中，每次重讀快照都會讓數千 Token 的節點 JSON 持續重播。
3. **模型契約查詢與交付封包**：建立節點前必跑的 `search_models` + `get_model`（探索 `inputContract`）、最多包含 12 個範本候選的 `ask_followup_questions`，以及支援最多 100 筆項目與 `1 MiB` UTF-8 文字預算的 `prepare_project_delivery`，都會在會話中後段推高大量結構化回傳體積。

---

## 6 款主流 MCP 省 Token 方案客觀對比

| 方案名稱 | 核心治理層級 | 支援傳輸與執行環境 | 實測 / 公開數據 | 核心優勢 | 真實局限與權衡 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 託管 API / `mcp_toolset`（0 本機代理） | 初始節省約 **85%**（[Anthropic 工程實測](https://www.anthropic.com/research/advanced-tool-use)） | 零本機代理設定；原生維護伺服器端 Prompt Cache 邊界 | 鎖定 Anthropic API 與 Claude Code（不支援 Cursor、Codex CLI、Antigravity）；不縮減第二層畫布或輪詢傾印 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一層 + 可選第二層（`--shrinkfit`） | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | Schema 節省 **70%–97%**；`--shrinkfit` 可恢復截斷 `>20,000` 字元回傳 | 若遠端 MCP 端點走 Streamable HTTP/SSE + OAuth，此方案支援最完整；具可恢復 `--shrinkfit` | 依賴編譯態 Rust/PyO3/napi-rs 原生二進位檔；無離線會話帳單稽核或快取擊穿鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離 | `stdio`、`streamable-http`、`sse`（Go 常駐程序 + Web UI） | BM25 按需召回大幅降稅；突破 Cursor 40 與 OpenAI 128 工具上限 | **可突破 Cursor 40 工具硬上限**（光 `libtv` 就有 **70** 個工具！）；具 TPA 投毒隔離與 SARIF 掃描 | 常駐程序 + Web UI + 隔離審批對個人創作者偏重；無第二層 JSON 無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層（工作區隔離） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 取決於人工拆分 Workspace 粒度 | 乾淨的 Web UI 將分鏡/AIGC 工作區與程式開發工作區隔開 | 需 Docker/Node.js + 資料庫；進入啟用工作區後全部 **70** 個 `libtv` 工具（`38,413` tok）仍會全量載入；上游提示維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **第二層：回傳體** | 僅 `stdio`（Python `terse-mcp`） | GitHub API 回傳降 **59.1%**；冗長 JSON 降 **40%–80%+**；MCP 結果成本降 **22.6%** | `__terse_dict__` + `__terse_table__` 無損序列化，壓縮重複的 `get_project_snapshot` / `search_models` 節點陣列 | **不折疊初始 `tools/list` Schema**（`38,413` tok/輪仍全額計入，除非疊加在第一層折疊器下） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（作者專案）* | 第一層 + `16KB` 硬上限 + 稽核 | 僅 `stdio`（純 Python `>=3.11` 標準庫，0 外部依賴） | LibTV（70 工具）降 **99.0%**（`38,413 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | 0 外部依賴且 AST 驗證 0 網路連線；`<0.2ms` BM25 折疊 + `token-autopsy` 快取鑑識 | **目前僅支援 `stdio`**（若經遠端 HTTP/SSE 連線 LibTV 且無 `stdio` 橋接，請選 `mcp-compressor` 或 `mcpproxy-go`）；要求 Python `>=3.11`；超過 `16KB` 採硬截斷而非 Terse 無損重編碼 |

*關於用戶端工具數上限的提醒*：光是 `libtv` 一個伺服器就暴露 **70 個工具**，只要與其他任何伺服器並列掛載，極易超過用戶端工具數量門檻（例如 Cursor 的 40 工具上限）。透過折疊代理（`mcp-diet`、`mcp-compressor` 或 `mcpproxy-go`）包裝 `libtv`，能將對外暴露的工具數降至 2–5 個中繼工具。

---

## 60 秒本機自我檢測與場景選型指南

### 60 秒離線測量你的 LibTV 與多伺服器佔用

```bash
# 1. 掃描每個 MCP 伺服器的 tools/list 冷啟動開銷與最重 Schema
uvx hardfence mcp-audit

# 2. 查明過去 7 天會話帳單主要是影片生成期間的 5 分鐘快取失效，還是畫布快照膨脹
uvx hardfence autopsy --days 7

# 3. 將 .mcp.json 中的本機 stdio 伺服器一鍵折疊至 387 tok/輪
uvx hardfence mcp-diet enable --config .mcp.json
```

### 場景選型建議

- **LibTV 透過遠端 Streamable HTTP / SSE / OAuth 連線**：選用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（`hardfence` 目前僅代理 `stdio` 傳輸）。
- **純 Claude Code / Anthropic API 工作流**：為 `libtv` 開啟原生 `defer_loading: true`，省去本機代理程序。
- **長會話中頻繁查詢 `get_project_snapshot` / `search_models` JSON 陣列**：在第一層折疊代理之下疊加 **`Terse`**，以無損方式壓縮節點圖譜清單。
- **在 Cursor / Claude Code / Codex 執行本機 `stdio` 創作技術棧（LibTV + DaVinci Resolve + EditRoom）**：使用零外部依賴的 **`hardfence`（`mcp-diet` + `token-autopsy`）**，將全部 193 個常駐工具從 `99,331` 壓平至 `387` tok/輪（`-99.6%`）。

---

## 常見問題（FAQ）

### 1. 為何靜態 Schema 精簡只能將 `libtv` 從 38,413 降至 23,787 Token（僅 -38.1%）？
因為 `libtv` 將領域驗證規則結構化寫在 JSON Schema `$defs`（`FollowupFieldInput`、`ExportClip`、`SubtitleCue`）、`oneOf` 判別器（`apply_timeline_edit`）、列舉清單與 `sha256` 修訂版正規表示式中，而非僅靠文字描述。靜態精簡保留了結構欄位，因此從 `38,413` 原始 Token 降至 `23,787` 精簡 Token——必須依賴 BM25 按需折疊（`387` tok/輪）才能達到 `-99.0%` 降幅。

### 2. 將 `libtv` 折疊進 `mcp_discover` + `mcp_invoke` 後，會不會破壞 `expectedRevision` 或 `$defs` 驗證？
不會。當代理程式針對「匯出影片」或「更新畫布節點」查詢 `mcp_discover` 時，`mcp-diet` 僅為最符合的少數工具回傳完整 Schema（包含巢狀 `$defs` 與 `idempotencyKey` 正規表示式），而不在每一輪預載全部 70 個工具。

### 3. 為何多鏡頭 LibTV 會話中，模型明明只呼叫幾次 `get_agent_status`，Token 仍快速暴漲？
兩項機制會產生疊加效應：每次 `run_agent` 或 `generate_video` 算圖等待超過 5 分鐘都會使上游 Prompt Cache 過期，重新對 `38,413` Schema Token（或 5 伺服器技術棧的 `99,331` Token）計費；同時，先前呼叫 `read_project` / `get_project_snapshot` 與狀態輪詢留下的 JSON 載荷也會在後續每一輪反覆重播。

### 4. 若 `read_project` 或 `prepare_project_delivery` 超過 `hardfence` 的 `16KB` 限制會怎樣？
`hardfence mcp-diet` 會在 `16KB`（`16,384 B`）處進行確定性截斷，並附上分頁或縮小查詢範圍的引導（例如改用 `read_node` 讀取單一節點而非傾印整張畫布）。若業務明確需要超過 `16KB` 的完整無損畫布 JSON 壓縮，請將第一層折疊器與 **Terse** 或 Atlassian `mcp-compressor --shrinkfit` 搭配使用。

---

## 相關評測與站內導覽

- **全量總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- **同品類創意與 AIGC 評測**：[ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **繁體中文目錄**：[繁體中文基準總覽](../index.md)
