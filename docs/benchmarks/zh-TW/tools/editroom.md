# EditRoom MCP Token 消耗實測：44 個工具、扁平寬參數膨脹與 95.4% 折疊實測

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/editroom.md) | [簡體中文](../../zh-CN/tools/editroom.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md) | [影片與創作類 MCP 橫評](../roundups/video-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：[`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。為了確保這篇評測能真正協助影片剪輯與 AI 工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（例如僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非無損編碼），並提供完全離線、零網路連線的本機 CLI 複現稽核指令（`uvx hardfence mcp-audit`）。

乍看之下，**EditRoom MCP** 比動輒單工具破千 Token 的 DaVinci Resolve MCP 輕巧得多：平均描述僅 167 字元，工作站快取 Schema 裡也不含 `$schema`、`title`、`outputSchema` 或 `annotations` 中繼資料雜訊。然而本機實測結果顯示，它的 **44 個工具每輪仍固定消耗 8,502 Token**——更反直覺的是，靜態 Schema 精簡對它**僅能壓掉 20.1%（仍剩 6,792 Token）**。

為何寫法如此精煉的非線性剪輯（NLE）MCP 卻精簡不動？關鍵在於 EditRoom 將剪輯能力拆分為 44 個獨立端點，且核心介面具備極寬的扁平參數清單（光 `set_transform` 就平鋪了 24 個屬性），同時在日常製作中常與其他重型創意伺服器並列常駐。釐清這層結構與 `get_project`、`get_transcript(words=true)` 等第二層載荷傾印，就能明白為何按需 BM25 折疊遠勝於單純刪減描述文字。

---

## 數據來源邊界與核心實測指標

| 指標維度 | 實測數值 | 口徑說明 |
| :--- | :--- | :--- |
| **數據來源標註** | **本機實測**（`local_measured`） | 直接針對本機工作站 MCP 工具定義進行實測 |
| **證據引用** | `Antigravity workstation MCP cache (~/.gemini/antigravity/mcp/editroom/*.json, 44 cached tool definitions)` | 統一公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **暴露工具總數** | **44 個** | 涵蓋媒體庫、時間軸、變換/特效/調色/字幕、專案與匯出 |
| **原始 Schema 固定稅（第一層）** | **8,502 tok/輪** | 每輪會話皆會注入系統前綴 |
| **單工具平均體積** | **193 tok/工具** | 單體看似溫和，乘上 44 工具蔓延後規模可觀 |
| **靜態精簡後體積** | **6,792 tok/輪**（`-20.1%`） | 僅節省 1,710 Token，寬平參數骨架無法被靜態壓扁 |
| **折疊後開銷（`hardfence mcp-diet`）** | **387 tok/輪**（`-95.4%`） | 固定收斂為 `mcp_discover` + `mcp_invoke` 雙微核心 |
| **膨脹診斷標籤** | `Verbose prose`、`Deep schemas`、`Tool sprawl` | 寬平參數介面與 44 工具蔓延為主因 |

### 工作站 5 伺服器常駐基準中的位置

在真實影片工作流中，EditRoom 極少單獨運作。在日常 macOS 影片工作站上，它與另外 4 個伺服器共同組成 5 伺服器常駐管線：

| MCP 伺服器 | 工作站職責 | 工具數 | 原始 Schema 開銷 | 單工具均值 |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | DaVinci Resolve 時間軸、調色節點、媒體池與交付 | 37 | 39,780 tok/輪 | 1,075 tok |
| `libtv` | 生成式分鏡、節點畫布與非同步影片/影像 | 70 | 38,413 tok/輪 | 549 tok |
| `chrome-devtools` | 瀏覽器檢測、DOM/CSS 除錯與發佈後台 | 33 | 9,165 tok/輪 | 278 tok |
| **`editroom`** | **輕量非編組裝、語音字幕、混音與匯出** | **44** | **8,502 tok/輪** | **193 tok** |
| `gbrain` | 團隊知識庫與腳本記憶檢索 | 9 | 3,471 tok/輪 | 386 tok |
| **5 項常駐合計** | **日常影片工作站預設基準** | **193** | **99,331 tok/輪** | **515 tok** |
| **折疊後（`hardfence mcp-diet`）** | **跨 5 個伺服器統一雙入口微核心** | **2** | **387 tok/輪** | **-99.6%** |

若再同時掛載本機 `comfy-mcp`（鎖定基準 **39 個工具 ≈ 19,341 tok/輪**；本機 `comfy_mcp` v0.10.0 即時探測為 `17,510` 原始 Token），6 伺服器創作技術棧在第 1 輪開始前就達到 **232 個工具**與 **118,672 tok/輪（>118,000）**。

---

## 架構拆解：44 個工具分佈與 `-20.1%` 精簡瓶頸

`editroom` 將 44 個工具劃分為四大功能群組：

1. **媒體庫檢索與 AI 檢視（8 個）：** `import_media`、`download_media`、`list_media`、`analyze_media`、`look_at_media`、`note_media`、`search_media`、`get_transcript`。
2. **時間軸與片段操作（13 個）：** `add_clip`、`add_solid`、`add_title`、`add_track`、`delete_clips`、`detach_audio`、`duplicate_clip`、`freeze_frame`、`move_clip`、`reverse_clip`、`split_clip`、`trim_clip`、`auto_edit`。
3. **變換、特效、調色、音訊與字幕（12 個）：** `list_looks`、`set_audio`、`set_captions`、`set_effects`、`set_grade`、`set_solid_color`、`set_speed`、`set_speed_ramp`、`set_title_style`、`set_transform`、`set_transition`、`set_track`。
4. **專案、序列、標記、回放與匯出（11 個）：** `get_project`、`save_project`、`history`、`set_sequence`、`set_in_out`、`set_marker`、`delete_markers`、`playback`、`get_frame`、`export`、`export_status`。

不同於 [`davinci-resolve`](../tools/davinci-resolve.md) 將 55+ 個動作收斂進 `{action, params}` 多工器，EditRoom 為每個動作指派獨立端點並平鋪欄位。這讓定義本身不含 Pydantic `title`、`outputSchema` 或 `annotations` 雜訊，卻也形成了堅硬的**靜態精簡下限**：寬平參數骨架（`set_transform` 24 欄位、`set_title_style` 16 欄位、`export` 12 欄位、`set_grade` 12 欄位）無法在不破壞 Schema 的情況下縮短。

### EditRoom MCP 最重 Top 5 工具拆帳

| 排名 | 工具名稱 | 原始 | 精簡後 | 降幅 | Schema 參數與膨脹成因 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1,109** | **862** | -22.3% | **24 個扁平屬性**（`clip_id`、`focus_x/y`、`from_focus_x/y`、`reset`、`scale`、`x/x_from/x_move/x_seconds/x_smooth/x_start`、`y/y_from/y_move/y_seconds/y_smooth/y_start`、`zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`）+ 3 組 `["in","in_out","out","off"]` 列舉 |
| 2 | `set_effects` | **727** | **251** | -65.5% | **6 個屬性**（`clip_id` + 5 個無子結構型別的 `object` 區塊：`green_screen`、`hue_saturation`、`levels`、`mask`、`voice_isolation`）；子鍵與範圍全寫在描述文字（`desc_len=931`）中 |
| 3 | `export` | **520** | **408** | -21.5% | **12 個屬性**（`codec`、`format`、`height`、`include_audio`、`loudness`、`name`、`quality`、`range_only`、`reframe_x/y`、`shape`、`wait`）+ 4 組列舉 + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38.0% | **7 個屬性**（`clip_ids`、`edit`、`hidden`、`highlight`、`position`、`remove`、`size`）；`edit` 為 `{at, text}` 物件陣列（Schema 深度 `3`） |
| 5 | `set_title_style` | **488** | **465** | -4.7% | **16 個屬性**（`bold`、`clip_id`、`color`、`font`、`outline*`、`shadow*`、`size`、`text`、`x`、`y`），`desc_len=58`——純參數骨架 |

請注意 `set_effects` 的精簡陷阱：它從 `727` 降至 `251` Token，**靠的是將定義巢狀鍵名（`green_screen.threshold`、`levels.midtones`、`mask.corners`、`voice_isolation.amount`）的文字說明一併裁除**，僅留下無型別的 `object` 佔位。按需探索（`mcp_discover`）則能讓全部 44 個工具平時折疊為 **387 Token（`-95.4%`）**，僅在需要調整特效或變換時才回傳完整未截斷的 `set_effects` 或 `set_transform` Schema。

---

## 兩層成本機制拆解：第一層快取雪崩 vs 第二層媒體載荷

### 第一層：冷啟動 `tools/list` 稅與快取失效動態
單看 EditRoom 的 `8,502 tok/輪` 尚屬溫和，但納入 5 伺服器技術棧後便會共同撐起 `99,331` Token 的首輪門檻。同時，`export(wait=true)` 在 Mac 上最長可阻塞約 4 分鐘，而 `analyze_media`、`get_transcript` 與 `voice_isolation` 也會在背景處理。只要審片或等待轉寫超過 **5 分鐘 Prompt Cache TTL**，下一句單行微調指令就會觸發全量未命中快取或 Cache Write 計費。

### 第二層：`tools/call` 回傳體滾雪球
進入實質剪輯後，五個 EditRoom 工具最容易推高會話歷史：
- **`get_project`**：傾印完整序列規格、所有軌道與**每一個片段**（`id`、`track`、`times`、`source`、`grade`、`sound`、`transition`）。跨多軌編輯時反覆確認，每一輪都會重播數千 Token 的 JSON。
- **`get_transcript(words=true)`**：輸出整份媒體檔的**逐字起訖時間戳**；日常剪輯建議維持 `words=false`（句子/停頓層級）或先以 `search_media` 定位。
- **`list_media`**：回傳媒體庫內所有資產的中繼資料與已存 `notes`。
- **`look_at_media` 與 `get_frame`**：`look_at_media` 最多回傳 **12 畫格網格圖**；`get_frame` 回傳播放頭位置的 640px 圖片，高頻抽檢會迅速拉高多模態歷史帳單。
- **`set_captions` 與 `analyze_media`**：回傳完整字幕陣列或高分片段與音樂節拍/小節陣列。

---

## 6 款主流 MCP 省 Token 方案公平對比

| 方案名稱 | 治理層級與傳輸 | 實測 / 公開節省幅度 | 核心優勢 | 真實局限與適用邊界 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層（`managed-api`、`mcp_toolset`） | 初始省約 **85%**（Anthropic 工程基準） | 0 本機代理；原生維護快取邊界；提升工具選用準確率 | 僅限 Anthropic API 與 Claude Code（不支援 Cursor/Codex/Antigravity）；仍傳輸完整定義供索引；無第二層上限 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`） | 第一層（`stdio`、`streamable-http`、`sse` + OAuth） | 初始省 **70%–97%**；可選 `--shrinkfit`（>2 萬字元） | Rust 核心（`Apache-2.0`）+ Python/TS 繫結；支援 HTTP/SSE/OAuth；可恢復 `--shrinkfit` | 依賴編譯態 Rust/PyO3/napi-rs 二進位檔；無離線會話帳單與快取雪崩鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離（`stdio`、`streamable-http`、`sse`） | BM25 top-K 大幅降首輪（突破 40/128 工具上限） | Go 單一二進位檔 + Web UI；工具投毒攻擊（TPA）隔離與 SARIF 掃描 | 常駐守護程序與隔離審批流對單機個人剪輯偏重；不做第二層 JSON 無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層隔離（`stdio`、`streamable-http`、`sse`） | 取決於人工拆分 Workspace 粒度 | Docker/Node.js + Web GUI 隔離工作區與單工具開關 | 需 Docker + 資料庫；啟用工作區內部不做每輪 BM25 折疊；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)**（`v0.52.2`） | 第二層（`stdio`，Python） | GitHub 載荷省 **59.1%**；冗餘 JSON 省 **40%–80%+**；MCP 結果降 **22.6%** | 無損結構化序列化（`__terse_dict__`、`__terse_table__`）；可疊加在折疊代理下 | **不折疊第一層 `tools/list` Schema**；有一次性格式說明開銷；須搭配第一層折疊器才能省首輪 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`v1.1.3`）*（作者專案）* | 第一層 + `16KB` 截斷 + 稽核（`stdio`，Python `>=3.11`） | EditRoom（44 工具）降 **95.4%**（`8,502 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | 純 Python 標準庫（0 外部依賴、AST 驗證 0 網路）；`<0.2ms` BM25 折疊；離線 `mcp-audit` 與 `token-autopsy` | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；超過 `16KB`（`16,384 B`）採硬截斷而非 Terse 式無損壓縮 |

---

## 場景選型決策表與 60 秒 CLI 自測

| 你的真實情境 | 推薦方案 | 原因 |
| :--- | :--- | :--- |
| **只使用 Claude Code / Anthropic API** | **Anthropic Tool Search（`defer_loading`）** | 零中介層原生節省約 85% |
| **混用 Cursor / Claude / Codex，追求零依賴本機折疊** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | 離線將 EditRoom（44 工具）從 `8,502 → 387`（`-95.4%`），5 伺服器技術棧 `99,331 → 387`（`-99.6%`） |
| **本機 EditRoom 混接遠端 HTTP / OAuth MCP** | **Atlassian Labs `mcp-compressor`** | 支援 Streamable HTTP、SSE、OAuth 與 `--shrinkfit` |
| **掛載不受信任的第三方創意開源外掛** | **`mcpproxy-go`** | BM25 按需載入加上 TPA 隔離與 SARIF 檢查 |
| **高頻重播大型 `get_project` / `get_transcript` JSON** | **第一層折疊代理 + `Terse`** | 將 Schema 折疊至 ~387 Token，同時無損壓縮第二層 JSON 40–80%+ |

執行這三條完全離線的指令（0 次網路連線），即可實測你的本機技術棧並啟用折疊：

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 常見問題（FAQ）

### 1. 為何靜態精簡只能將 EditRoom MCP 縮減 20.1%？
EditRoom 原本就省略了中繼資料雜訊（`$schema`、`title`、`outputSchema`、`annotations`）且描述簡潔（平均 `167.1` 字元）。它的 `8,502` Token 主要集中在寬平屬性介面（`set_transform` 24 屬性 / 精簡後 `862`、`set_title_style` 16 屬性 / `465`），必須依靠按需 BM25 折疊（`8,502 → 387`，`-95.4%`）才能將未使用的 Schema 移出第 1 輪。

### 2. 使用 `hardfence mcp-diet` 折疊後，會遺失 `set_effects` 子參數說明嗎？
不會。靜態精簡將 `set_effects` 從 `727` 砍到 `251` 時，會刪掉描述中定義 `green_screen`、`hue_saturation`、`levels`、`mask` 與 `voice_isolation` 巢狀鍵名的文字；而 `mcp-diet` 的 `mcp_discover` 會在編輯特效時按需回傳完整未截斷的 Schema。

### 3. 哪些 EditRoom 呼叫會造成最大的第二層 Token 飆升？
`get_project`（完整片段/軌道陣列）、`get_transcript(words=true)`（每個字詞的時間戳）、`list_media`（所有資產與筆記）、`look_at_media`（最多 12 畫格）以及 `get_frame`（640px PNG）。預設維持 `words=false` 並優先使用 `search_media` 可讓會話保持精簡。

### 4. EditRoom 在多伺服器影片工作站中佔多少比重？
單獨計算為 `44` 工具 `8,502` Token（平均 `193` tok）。在 5 伺服器工作站基準中，與 `davinci-resolve`（`39,780`）、`libtv`（`38,413`）、`chrome-devtools`（`9,165`）及 `gbrain`（`3,471`）共同組成 **193 個工具 = 99,331 tok/輪**，經折疊後降至 **387 tok/輪（-99.6%）**。

### 5. 我可以在 EditRoom 上同時疊加 `Terse` 與 `hardfence mcp-diet` 嗎？
可以。`mcp-diet` 負責折疊第一層（`tools/list`），而 `Terse` 負責對 `16KB–50KB` 以下的第二層（`tools/call`）JSON 陣列進行無損壓縮，同時壓低冷啟動 Schema 稅與會話中段重播膨脹。

---

## 相關評測與站內導覽
- [50 個 MCP 工具 Token 消耗實測總表](../roundups/50-mcp-token-benchmark.md)
- [影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- [DaVinci Resolve MCP Token 消耗實測](../tools/davinci-resolve.md)
- [剪映 / CapCut MCP Token 消耗評測](../tools/jianying-capcut.md)
- [Final Cut Pro MCP Token 消耗實測](../tools/final-cut-pro.md)
- [繁體中文基準總覽](../index.md)
