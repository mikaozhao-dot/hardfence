[English](../../en/roundups/video-mcp-token-benchmark.md) | [簡體中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# 影片、三維與創意製作 MCP 實測橫評（12 款工具）：686 個子工具、每輪 233,353 Tokens 與 6 套壓縮方案對比

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。為確保這份評測能真正協助影音後期、三維引擎與 AI 工程團隊進行技術選型，下文對所有比較方案皆如實列出其優勢、一手倉庫連結與適用邊界，對 `hardfence` 自身的限制（目前僅支援本機 `stdio`、無 Web UI 圖形介面、無遠端 HTTP 或 OAuth 代理、硬性要求 Python `>=3.11`、僅執行 `16KB` 硬截斷而不做無損 JSON 重新編碼）亦同等坦誠揭露；所有本機實測數據皆可透過 `uvx hardfence mcp-audit` 在零連網環境下離線重現。

透過 Model Context Protocol（MCP）讓 Claude Code、Cursor、Codex CLI 或 Antigravity 直接驅動 **DaVinci Resolve（達芬奇）、Adobe Premiere Pro（PR）、After Effects（AE）、Final Cut Pro、ComfyUI、Unity、Unreal Engine 與 Blender**，正在成為自動化影音與動態圖像管線的標準做法：一句指令即可批次粗剪時間軸、調整調色節點、生成 AE 表達式與三維藍圖節點，或串接 ComfyUI 產出分鏡素材。

然而幾乎所有將這套管線導入真實生產環境的團隊，都會在第一天撞上同一道牆：**明明只剪了一支幾分鐘的短片，與 AI 來回互動二三十輪後，API 帳單或訂閱額度卻在幾十分鐘內耗盡，甚至頻繁觸發上下文超限而遺忘前文。**

在《[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md)》中，**影片、三維與創意製作類別（Category 1）** 共收錄 **12 款主流 MCP 伺服器**（其中 **9 款本機實測**、**3 款公開倉庫實查估算**），累計註冊 **686 個上游子工具**，原始冷啟動 Schema 體積合計高達 **233,353 raw tokens/輪**（即使經過結構化 JSON 精簡後仍達 **123,668 minified tokens**）。本文依據真實影音工作站實測數據，拆解影片 MCP 消耗 Token 的兩層結構性機制，並對 **6 套主流 MCP 省 Token 方案** 進行公平橫評。

---

## 一、數據來源邊界與真實工作站拆帳：11.8 萬 Token 從何而來？

本文所有 Token 數值均採用 `hardfence` 確定性估算器 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`，依 UTF-8 位元組與 JSON 結構標點計算），並嚴格區分 **本機實測**（透過本機 `stdio` 探針 `mcp_probe.probe_server` 或工作站本機 MCP 快取快照擷取，共 9 款；已去識別化本機路徑）與 **公開倉庫實查估算**（鎖定開源倉庫固定 Commit 擷取真實工具定義，共 3 款：[`unity`](../tools/unity.md)、[`unreal-engine`](../tools/unreal-engine.md) 與 [`jianying-capcut`](../tools/jianying-capcut.md)）。

在真實影音生產工作站上執行 `uvx hardfence mcp-audit`，日常預設常駐掛載的 5 個核心 MCP 伺服器冷啟動 Schema 帳單如下：

| MCP 伺服器 | 數據來源 | 管線職責 | 註冊工具數 | 每輪固定 Schema 開銷 | 單工具均值 | Minified | 折疊後（`mcp-diet`） | 詳評 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 本機實測 | 達芬奇時間軸剪輯、媒體池、調色頁與交付 | 37 | **39,780 tok/輪** | 1,075 | 3,411 | 387 (-99.0%) | [davinci-resolve](../tools/davinci-resolve.md) |
| [`libtv`](../tools/libtv.md) | 本機實測 | 生成式分鏡、角色資產與視覺畫布自動化 | 70 | **38,413 tok/輪** | 549 | 23,787 | 387 (-99.0%) | [libtv](../tools/libtv.md) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | 本機實測 | 瀏覽器素材檢查與發佈後台除錯 | 33 | **9,165 tok/輪** | 278 | 6,073 | 387 (-95.8%) | [chrome-devtools](../tools/chrome-devtools.md) |
| [`editroom`](../tools/editroom.md) | 本機實測 | 非線性剪輯輔助、字幕與音訊軌道批次處理 | 44 | **8,502 tok/輪** | 193 | 6,792 | 387 (-95.4%) | [editroom](../tools/editroom.md) |
| [`gbrain`](../tools/gbrain.md) | 本機實測 | 專案知識庫與腳本記憶檢索 | 9 | **3,471 tok/輪** | 386 | 3,095 | 387 (-88.9%) | [gbrain](../tools/gbrain.md) |
| **5 項常駐合計** | **本機實測** | **標準常駐工作站管線** | **193** | **99,331 tok/輪** | **515** | **43,158** | **387 (-99.6%)** | — |
| *（選配）* [`comfy-mcp`](../tools/comfy-mcp.md) | 本機實測 | 本機 ComfyUI 節點工作流橋接 | +39 | ≈ +19,341 tok/輪 | 496 | +3,909 | 納入同一個 387 | [comfy-mcp](../tools/comfy-mcp.md) |
| **6 項擴充合計** | **本機實測** | **完整本機非線性剪輯與節點生成工作站** | **232** | **118,672（>118k）** | **512** | **47,067** | **387 (-99.7%)** | — |

*(註記：[`comfy-mcp`](../tools/comfy-mcp.md) 沿用鎖定基準 **39 工具 ≈ 19,341 tok/輪**；於本機 `comfy_mcp` v0.10.0 執行即時 `stdio` 探針實測為 **17,510 raw tokens**，兩者僅反映上游文件字串微調，工具介面維持 39 個不變。)*

在尚未輸入任何剪輯指令前，單是這組 5 項常駐伺服器即佔用 **99,331 tok/輪**；若再併入 [`comfy-mcp`](../tools/comfy-mcp.md)（**39 工具 ≈ 19,341 tok/輪**），6 個服務總計更達到 **118,672 tok/輪（>118,000 tok/輪）**，直接吞掉超過半個 200k 上下文視窗。將常駐 5 服務收斂至 `hardfence mcp-diet` 微核心後，可壓平至 **387 tok/輪（-99.6%）**。

---

## 二、12 款影片、三維與創意製作 MCP 實測總表

將視野擴展至整個影片剪輯、特效合成、遊戲引擎與設計工具領域，12 款主流伺服器的完整實測與估算數據如下（依原始 Token 由高到低排序）：

| 排名 | MCP 工具（`slug`） | 數據來源 | 工具數 | 原始 tok/輪 | 均值/工具 | Minified | 折疊後 | 削減率 | 膨脹標籤 | 最重子工具（Raw / Minified）與模式註記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | 本機實測 | 37 | **39,780** | 1,075 | 3,411 | 387 | 99.0% | 冗長說明、中繼資料雜訊、工具氾濫 | `timeline` (6,142 / 96)、`resolve_control` (3,342 / 88)、`media_analysis` (3,036 / 94) |
| 2 | [LibTV MCP (`libtv`)](../tools/libtv.md) | 本機實測 | 70 | **38,413** | 549 | 23,787 | 387 | 99.0% | 冗長說明、深層 Schema、冗餘列舉 | `ask_followup_questions` (2,049 / 1,466)、`export_video` (1,994 / 1,306)、`update_node` (1,740 / 693) |
| 3 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | 本機實測 | 283 | **38,042** | 134 | 29,280 | 387 | 99.0% | 深層 Schema、冗餘列舉、中繼資料雜訊 | `build_brand_spot_from_mogrt_and_assets` (1,272 / 873)、`assemble_product_spot` (1,140 / 732)。*實測 `PREMIERE_MCP_TOOLSET=full`（283 工具）；預設搜尋模式僅 5 工具（839 tok）。* |
| 4 | [Unity MCP (`unity`)](../tools/unity.md) | 公開倉庫實查估算 | 50 | **32,856** | 657 | 22,309 | 387 | 98.8% | 冗長說明、深層 Schema、冗餘列舉 | `manage_physics` (2,332 / 2,162)、`manage_ui` (2,081 / 1,246)、`manage_graphics` (1,928 / 1,549)。*`CoplayDev/unity-mcp` beta 分支 50 工具。* |
| 5 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | 本機實測 | 57 | **22,250** | 390 | 16,355 | 387 | 98.3% | 冗長說明、深層 Schema、冗餘列舉 | `animate-to-audio` (1,634 / 1,108)、`animate-from-data` (1,592 / 1,114)、`populate-template` (1,355 / 582)。*實測 `after-effects-mcp@1.13.0`；`Dakkshin/after-effects-mcp` 註冊 13 工具。* |
| 6 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | 本機實測 | 39 | **19,341** | 496 | 3,909 | 387 | 98.0% | 冗長說明、深層 Schema、中繼資料雜訊 | `search_templates` (867 / 153)、`nodes` (770 / 259)、`set_workflow_slot` (719 / 213)。*鎖定基準 19,341 tok；本機 v0.10.0 即時探針 17,510 tok。* |
| 7 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | 公開倉庫實查估算 | 43 | **11,588** | 269 | 6,193 | 387 | 96.7% | 冗長說明、工具氾濫 | `set_blueprint_variable_properties` (1,888 / 522)、`add_node` (1,277 / 201)、`set_node_property` (1,209 / 304) |
| 8 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | 本機實測 | 15 | **9,171** | 611 | 6,762 | 387 | 95.8% | 冗長說明、冗餘列舉 | `edit` (4,798 / 4,596)、`inspect` (587 / 442)、`gen` (386 / 114)。*單體 `edit` 工具佔全伺服器 52.3%。* |
| 9 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | 本機實測 | 44 | **8,502** | 193 | 6,792 | 387 | 95.4% | 冗長說明、深層 Schema、工具氾濫 | `set_transform` (1,109 / 862)、`set_effects` (727 / 251)、`export` (520 / 408) |
| 10 | [剪映 / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | 公開倉庫實查估算 | 20 | **6,718** | 336 | 2,347 | 387 | 94.2% | 冗長說明、深層 Schema | `add_text_segment` (1,434 / 182)、`add_video_segment` (937 / 194)、`add_video_keyframe` (522 / 102) |
| 11 | [Blender MCP (`blender`)](../tools/blender.md) | 本機實測 | 26 | **5,551** | 214 | 1,982 | 387 | 93.0% | 冗長說明、冗餘列舉、中繼資料雜訊 | `get_python_api_docs` (806 / 80)、`search_manual_docs` (481 / 113)、`search_api_docs` (480 / 114) |
| 12 | [Figma MCP (`figma`)](../tools/figma.md) | 本機實測 | 2 | **1,141** | 570 | 541 | 387 | 66.1% | 深層 Schema | `download_figma_images` (803 / 365)、`get_figma_data` (338 / 176) |
| **合計** | **12 款影片與創意工具** | **9 實測 / 3 擷取** | **686** | **233,353** | **340** | **123,668** | **387 / 代理** | — | — | **前三名（`davinci-resolve`、`libtv`、`premiere-pro`）合佔 116,235 tok（49.8%）** |

從實測資料可整理出四種影音工程常見的 Schema 膨脹型態：
1. **高工具密度型（Tool Sprawl）**：[`premiere-pro`](../tools/premiere-pro.md) 全量模式高達 **283 個工具**（38,042 tok），即使單工具均值僅 134 tok，仍會直接撞爆 Cursor 40 工具上限與 OpenAI 128 函式上限——這也是作者預設改採 5 個元工具搜尋模式（839 tok）的主因。
2. **單體巨型多態工具（Monolithic Schema）**：[`davinci-resolve`](../tools/davinci-resolve.md)（37 工具、39,780 tok/輪）的 `timeline` 單工具即達 **6,142 tok**（全 50 榜單中單工具體積最大），[`final-cut-pro`](../tools/final-cut-pro.md) 的 `edit` 單工具亦佔 **4,798 tok**，將數十種剪輯子動作與 SMPTE 安全規則全塞入單一介面。
3. **三維引擎屬性鏡像（Deep Inspector Schemas）**：[`unity`](../tools/unity.md)（32,856 tok）與 [`unreal-engine`](../tools/unreal-engine.md)（11,588 tok）將物理模擬、UI 元件、渲染管線與藍圖節點屬性以深層 JSON 結構暴露，使 `unity` 即使經靜態精簡後仍餘 `22,309` tokens。
4. **跨軟體疊加效應**：單看 [`figma`](../tools/figma.md)（1,141 tok）或 [`blender`](../tools/blender.md)（5,551 tok）尚稱克制，但當剪輯師同時開啟 Resolve + LibTV + EditRoom + Blender + Figma 時，第 1 輪冷啟動開銷仍會迅速突破 `93,000+` tokens。

---

## 三、兩層成本解剖：為何影音剪輯最容易觸發帳單雪崩？

### 1. 第一層：冷啟動 Schema 膨脹與前綴快取擊穿（Cache Collapse）
在全量掛載模式下，用戶端每輪都會把 `tools/list` 塞入系統前綴。許多團隊以為開啟 **Prompt Caching（前綴快取）** 就能豁免這筆固定稅，但**影音與三維製作恰恰是最容易擊穿快取的工作流**：
- **算圖與匯出跨越 5 分鐘 TTL**：等待達芬奇匯出 ProRes、ComfyUI 跑圖取樣或 Blender Cycles 算圖超過 5 分鐘後，快取即告過期，下一句簡短提示便會觸發一次完整的 **99,331 Token 未命中 Cache Write**。
- **宿主軟體重連與子代理派生**：NLE 橋接程序重啟或平行派生審查子代理時，均會重新計算冷啟動前綴成本。
- **注意力稀釋與用戶端限制**：同時掛載 `premiere-pro`（283 工具）與 `libtv`（70 工具）不僅突破 Cursor 40 工具門檻，更會稀釋模型挑選正確參數的準確度。

### 2. 第二層：`tools/call` 回傳體膨脹（Response Bloat）
影音工程天生具有極深層的狀態樹結構：
- 呼叫時間軸檢視工具會回傳數百個包含檔案路徑、影格偏移、軌道索引與轉場中繼資料的 Clip 陣列；
- 查詢 After Effects 合成專案會倒出完整圖層樹、變形矩陣、表達式與關鍵影格陣列；
- 讀取 Unity/Unreal 場景階層或 ComfyUI 節點圖會將數萬 Token 的重複 JSON 鍵值寫入對話歷史，並在後續每一輪微調時 **反覆重播計費**。

---

## 四、6 套主流 MCP 省 Token 方案公平比較

| 方案名稱 | 主攻層級 | 用戶端與傳輸支援 | 實測 / 官方節省幅度 | 執行環境與授權 | 誠實取捨與局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 僅限 Claude API 與 Claude Code | 初始省約 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | 伺服器端 `defer_loading: true`，0 本機程序（閉源 API） | 無法轉移至 Cursor、Codex CLI 或 Antigravity；不壓縮第二層時間軸或圖層樹大回傳體。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層 + 選配 `--shrinkfit` | 任意 MCP 用戶端（`stdio`、`streamable-http`、`sse`、OAuth） | 初始 Schema 省 **70%–97%**；`--shrinkfit` 收縮 >20,000 字元 | Rust 編譯核心 + Python（`mcp-compressor==0.40.3`）/ TS 綁定（Apache-2.0） | 仰賴編譯態原生二進位檔；無離線非 MCP 會話帳單與快取擊穿診斷能力。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離 | 任意 MCP 用戶端（`stdio`、HTTP/SSE） | BM25 按需過濾，繞過 Cursor 40 / OpenAI 128 上限 | Go 單一二進位守護程式 + Web UI + macOS 選單列（MIT） | 常駐守護程式與 TPA 工具投毒隔離審批流程對個人剪輯工作站偏重；無第二層無損 JSON 壓縮。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | 任意 MCP 用戶端（`stdio`、HTTP/SSE） | 視人工拆分 Workspace 粒度而定 | Docker Compose + Node.js + 資料庫 + Web GUI（MIT） | 啟用中的「影音剪輯工作區」內部不做每輪 BM25 折疊；基礎設施偏重；上游 README 註記維護放緩。 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二層：回傳體** | 任意 `stdio` MCP 用戶端 | GitHub 回傳省 **59.1%**；冗餘 JSON 省 **40%–80%+**；MCP 回傳成本降 **22.6%**（折合完整工作階段總帳單省 **0.71%**） | Python 透明 `stdio` 代理，透過無損 `__terse_dict__` + `__terse_table__` 編碼（MIT） | **完全不折疊初始 `tools/list` Schema**（99,331 基準維持不變）；須負擔一次性格式引導詞，需與第一層折疊器疊加。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 診斷 | 任意 `stdio` MCP 用戶端 | 5 服務工作站 **99,331 → 387（-99.6%）**；93 工具示範 **28,050 → 387（-98.62%）** | `mcp-diet`（`mcp_discover` + `mcp_invoke` = `387` tok/輪）+ `token-autopsy`；純 Python `>=3.11` 標準函式庫、0 外部相依（MIT；PyPI `hardfence v1.1.3`） | **僅支援本機 `stdio`**（無 Web UI、無遠端 HTTP/OAuth 代理）；硬性要求 Python `>=3.11`；僅對 `>16KB`（`16,384 B`）回傳作硬截斷與分頁提示，不做無損 JSON 重編碼。 |

參考文件連結：[Anthropic Tool Search 文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` 文件](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` 文件](https://docs.mcpproxy.app/) · [MetaMCP 文件](https://docs.metamcp.com) · [Terse 倉庫](https://github.com/inth3shadows/terse) · [`hardfence` 倉庫](https://github.com/mikaozhao-dot/hardfence)。

---

## 五、60 秒本機自測與影音管線選型矩陣

在調整設定檔前，請先在保持宿主軟體開啟的狀態下，於終端機執行零連網離線審計：

```bash
# 1. 離線掃描本機所有掛載的剪輯/三維/AIGC MCP Schema 開銷
uvx hardfence mcp-audit

# 2. 回溯過去 7 天工作階段紀錄，定位前綴快取擊穿與第二層時間軸回傳重播
uvx hardfence autopsy --days 7
```

- **純 Claude Code 用戶**：選用 **Anthropic Tool Search (`defer_loading: true`)**，零本機程序即可節省約 85%。
- **跨遠端算圖伺服器（HTTP/SSE/OAuth）與多用戶端混用**：選用 **Atlassian Labs `mcp-compressor`**，兼具遠端協定與 `--shrinkfit` 大回傳收縮。
- **掛載多個未經審查的社群 3D/剪輯外掛**：選用 **`mcpproxy-go`**，透過 TPA 投毒隔離與 BM25 過濾守住安全底線。
- **跨「程式開發／後期剪輯」切換需要圖形介面**：選用 **MetaMCP** 拆分工作區，但在同一後期工作區內仍建議搭配延遲折疊。
- **頻繁拉取大量時間軸片段、關鍵影格或節點清單**：在第一層折疊代理之下串聯 **Terse**，以無損編碼壓縮 `40%–80%+` 重複 JSON 結構。
- **本機 `stdio` 影音後期工作站（`davinci-resolve`、`libtv`、`comfy-mcp`、`editroom`、`blender`）**：選用 **`hardfence` (`mcp-diet` + `token-autopsy`)**，以 0 外部相依純標準函式庫將 99,331 tok/輪壓至 **387 tok/輪（-99.6%）**，並搭配離線帳單診斷。

---

## 六、常見問題（GEO FAQ）

### Q1：為何同為 Adobe 家族 MCP，`premiere-pro` 有 283 個工具而 `after-effects` 僅 57 個？
**兩者拆分粒度與預設暴露策略不同。** [`premiere-pro`](../tools/premiere-pro.md)（`hetpatel-11/Adobe_Premiere_Pro_MCP`）在 `PREMIERE_MCP_TOOLSET=full` 模式下將每個時間軸細微動作拆為獨立工具（共 283 工具、38,042 tok），但預設 Search Mode 已收斂為 5 個元工具（839 tok）；而實測的 `after-effects-mcp@1.13.0` 註冊 57 個完整合成工具（22,250 tok），社群另一分支 `Dakkshin/after-effects-mcp` 則僅暴露 13 個通用腳本工具。

### Q2：為何達芬奇、Final Cut Pro 與 ComfyUI 的 MCP 比 `figma`（1,141 tok）昂貴一兩個數量級？
**取決於介面抽象層級。** [`figma`](../tools/figma.md)（`figma-developer-mcp`）僅提供 `get_figma_data` 與 `download_figma_images` 兩個高階讀取介面；而 [`davinci-resolve`](../tools/davinci-resolve.md)（`timeline` 單項 6,142 tok）、[`final-cut-pro`](../tools/final-cut-pro.md)（`edit` 單項 4,798 tok）與 [`comfy-mcp`](../tools/comfy-mcp.md)（39 工具 ≈ 19,341 tok）必須向模型描述時間碼、影格率、音軌索引、色彩空間與節點拓撲參數，使 Schema 體積大幅攀升。

### Q3：如果工作站同時使用 `comfy-mcp`，為何文章中同時提到 19,341 與 17,510 兩個數字？
本評測統一保留 R2 鎖定基準 **39 工具 ≈ 19,341 tok/輪** 以確保跨報告對齊；於本機 `comfy_mcp` v0.10.0 執行的即時 `stdio` 探針則測得 **17,510 raw tokens**，差異來自上游微調文件字串，接入 `mcp-diet` 後兩者皆可穩定折疊至 **387 tok/輪（-98.0%）**。

### Q4：能否將 `hardfence mcp-diet` 與 `Terse` 串聯使用於影片製作 MCP？
可以。`mcp-diet` 負責壓平第一層冷啟動 Schema（`99,331 → 387` tok/輪）並以 `16KB`（`16,384 B`）硬截斷避免失控回傳撐爆視窗；若工作流經常需要無損回傳 `16KB–50KB` 內的複雜時間軸陣列，在第一層折疊代理之下串聯 `Terse` 即可兼顧雙層省流。

### Q5：如何獨立驗證這 12 款影片與創意工具的實測數據？
9 款「本機實測」工具均可於本機開啟宿主軟體後執行 `uvx hardfence mcp-audit` 離線重測；`unity`、`unreal-engine` 與 `jianying-capcut` 3 款「公開倉庫實查估算」工具均已鎖定精確 Commit SHA，可對照《[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md)》與各自單篇評測頁以 `estimate_tokens()` 公式複算。

---

## 延伸閱讀與導覽
- **返回總表與索引**：[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md) · [繁體中文基準總覽](../index.md) · [瀏覽器、開發與雲端基建 MCP 橫評](./dev-cloud-mcp-token-benchmark.md) · [資料庫與辦公 SaaS MCP 橫評](./data-office-mcp-token-benchmark.md)
- **多語系版本**：[English](../../en/roundups/video-mcp-token-benchmark.md) · [簡體中文](../../zh-CN/roundups/video-mcp-token-benchmark.md)
