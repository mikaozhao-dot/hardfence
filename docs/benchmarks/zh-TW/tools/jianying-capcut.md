# 剪映 / CapCut MCP（`jianying-mcp`）Token 消耗評測：20 個實裝工具、文件字典陷阱與 94.2% 折疊優化

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/jianying-capcut.md) | [簡體中文](../../zh-CN/tools/jianying-capcut.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md) | [影片與創作類 MCP 橫評](../roundups/video-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：[`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。為了確保這篇評測能真正協助影片剪輯與 AI 工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（例如僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非無損編碼），並提供完全離線、零網路連線的本機 CLI 複現稽核指令（`uvx hardfence mcp-audit`）。

在中文短影音自動化工作流中，開源專案 [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) 是最常被用來將自然語言腳本轉換為剪映草稿 JSON 的 MCP 實作。經對公開倉庫進行確定性 Python AST 擷取驗證，其實際註冊的 **20 個工具每輪消耗 6,718 個原始 Token**（單工具平均 **336 Token**）。

然而，`6,718` Token 的總量背後藏著一個經典的 FastMCP 反模式：`add_text_segment` 單一工具就佔去 **1,434 Token（佔整個伺服器 21.3%）**，因為它的中文 docstring 在文字中內嵌了 4 個字典共 30 個巢狀鍵名，而 JSON Schema 參數本身卻只標註了無型別的 `object` 區塊。若暴力將描述精簡至 `2,347` Token（`-65.1%`），模型會失去所有字典契約；只有改用按需 Schema 召回（`mcp_discover`），才能讓冷啟動降至 **387 tok/輪（`-94.2%`）** 並在需要時載入完整規格。

---

## 數據來源邊界與核心指標

| 指標維度 | 實測數值 | 口徑說明 |
| :--- | :--- | :--- |
| **數據來源標註** | **公開倉庫實查估算**（`public_repo_extracted`） | 對公開倉庫 FastMCP `@mcp.tool()` 原始碼執行確定性 AST 擷取 |
| **證據引用** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)（commit `f312beac6091c9580e85edb4094878916b7b983d`，`jianyingdraft/tool/*.py`） | 統一公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **實際註冊工具數** | **20 個** | 橫跨 6 個模組（`draft`、`track`、`video`、`text`、`audio`、`utility`） |
| **原始 Schema 固定稅（第一層）** | **6,718 tok/輪** | 多位元組 UTF-8 中文 docstring 推高按位元組加權的 Token 密度 |
| **單工具平均體積** | **336 tok/工具** | 主要受 `add_text_segment`（1,434）與 `add_video_segment`（937）拉高 |
| **靜態精簡後體積** | **2,347 tok/輪**（`-65.1%`） | **單獨使用有風險**：會裁掉嵌在註解裡的巢狀字典契約 |
| **折疊後開銷（`hardfence mcp-diet`）** | **387 tok/輪**（`-94.2%`） | `mcp_discover` + `mcp_invoke` 按需回傳完整 Schema |
| **膨脹診斷標籤** | `Verbose prose`、`Deep schemas` | 平均描述 518.3 字元（18/20 為多段長文件）；Schema 最大深度 `4` |

> **實查範圍核驗：** 直接檢查 commit `f312beac6091c9580e85edb4094878916b7b983d` 的 `jianyingdraft/server.py` 與 `jianyingdraft/tool/*.py` 確認：**程式庫實際僅實作 20 個工具，且沒有任何貼圖工具**；雖然上游 `README.md` 列出了 `add_text_bubble` 與 `add_text_effect`，但這兩個函式並不存在於 `jianyingdraft/tool/text_tool.py` 中，也未註冊至伺服器。

---

## 架構拆解：20 個實裝工具與「靜態精簡陷阱」

在 `jianyingdraft/tool/*.py` 底下，伺服器實作了一套循序式草稿組裝 API：

- **`draft_tool.py`（3）：** `rules`、`create_draft`、`export_draft`
- **`track_tool.py`（1）：** `create_track`
- **`video_tool.py`（8）：** `add_video_segment`、`add_video_animation`、`add_video_transition`、`add_video_keyframe`、`add_video_filter`、`add_video_background_filling`、`add_video_mask`、`add_video_effect`
- **`text_tool.py`（2）：** `add_text_segment`、`add_text_animation`
- **`audio_tool.py`（4）：** `add_audio_segment`、`add_audio_effect`、`add_audio_fade`、`add_audio_keyframe`
- **`utility_tool.py`（2）：** `find_effects_by_type`、`parse_media_info`

### `jianying-mcp` 最重 Top 5 工具拆帳

| 排名 | 工具名稱 | 原始 | 精簡後 | 降幅 | Schema 與 Docstring 膨脹機制 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1,434** | **182** | -87.3% | **2,984 字元中文 docstring**內嵌 4 個 Python 預設字典（`style` 12 鍵、`clip_settings` 7 鍵、`border`/`stroke_style` 3 鍵、`background` 8 鍵，共 **30 個巢狀鍵**）+ 4 段 `Examples:`；Schema 將 4 個字典僅標示為 `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79.3% | **1,815 字元 docstring**，詳述 `target_start_end` 與 `source_start_end` 時間重疊規則、`clip_settings` 字典、`ToolResponse` 結構與 4 段 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80.5% | **975 字元 docstring**，列出 11 種 `property_name` 選項（`position_x/y`、`rotation`、`scale_x/y`、`uniform_scale`、`alpha`、`saturation`、`contrast`、`brightness`、`volume`）與互斥規則，而 Schema 中 `property_name` 只是普通 `string` |
| 4 | `add_audio_segment` | **463** | **174** | -62.4% | **599 字元 docstring**，說明 `target_start_end`、`source_start_end`、`speed`、`volume` 與 `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55.1% | **469 字元 docstring** + 10 個參數（`video_segment_id`、`mask_type`、`center_x/y`、`size`、`rotation`、`feather`、`invert`、`rect_width`、`round_corner`） |

### 為何靜態精簡會弄壞 `jianying-mcp`？
1. **`Dict[str, Any]` 文件字典陷阱（`add_text_segment`：`1,434 → 182`）**：由於 `font`、`style`、`clip_settings`、`border` 與 `background` 採用 `Optional[Dict[str, Any]]`，FastMCP 產出的 Schema 只有 `{"anyOf": [{"type": "object"}, {"type": "null"}]}` 而**沒有任何巢狀屬性定義**。全部 30 個子鍵（如 `style.max_line_width`、`clip_settings.transform_y`、`background.round_radius`、RGB `[0,1]` vs `#RRGGBB`）*僅存在於* 這段 2,984 字元的 docstring 裡。砍掉描述雖省下 87.3% Token，代價卻是樣式呼叫頻頻寫錯參數。
2. **深度 4 的 `anyOf` 巢狀**：`add_audio_effect`（`334 → 126`）與 `add_video_effect`（`208 → 111`）使用 `Optional[List[Optional[float]]]`，展開為深度 4 的 JSON Schema（`anyOf → array → items → anyOf[number, null]`）。

按需 BM25 折疊可乾淨解決這兩個問題：`hardfence mcp-diet` 將全部 20 個工具維持在 **387 tok/輪（`-94.2%`）**，只在需要放置字幕時透過 `mcp_discover("text segment")` 回傳**完整未截斷的 `add_text_segment` 文件**。

---

## 兩層成本機制拆解：ID 串聯長鏈路與 `limit=None` 目錄傾印

### 第一層：多伺服器疊加與 UTF-8 密度
單獨掛載 `jianying-mcp` 佔用 `6,718` 原始 Token（因每位元組密度受 3-byte UTF-8 中文文字拉高，平均 `336` tok/工具）。一旦並入多伺服器創作技術棧——例如搭配我們的 5 伺服器工作站基準（**193 個工具 = 99,331 → 387 tok/輪，`-99.6%`**：`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471）或 `comfy-mcp`（**39 個工具 ≈ 19,341 tok/輪**）——未折疊的 Schema 會迅速推高第 1 輪膨脹與 5 分鐘 Prompt Cache TTL 過期重計費。

### 第二層：`tools/call` 載荷滾雪球與 `limit=None` 陷阱
草稿組裝必須跨多輪循序串聯：
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`。
每一步都會把一個 `ToolResponse` JSON（`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`）附加進歷史紀錄。更危險的是 **`find_effects_by_type(limit=None)`**（`381 → 117`）：涵蓋 15 個分類（`VIDEO_SCENE`、`TransitionType`、`Font`、`TextIntro`、`filter_type` 等），但 `limit` 預設為 `None`（`None表示返回全部`），極易引發巨量目錄傾印；而 `add_text_animation` 比對失敗時也會回傳 `suggestions: all_suggestions` 全量陣列。

---

## 6 款主流 MCP 省 Token 方案公平對比

| 方案名稱 | 治理層級與傳輸 | 實測 / 公開節省幅度 | 核心優勢 | 真實局限與適用邊界 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層（`managed-api`、`mcp_toolset`） | 初始省約 **85%**（Anthropic 工程基準） | 0 本機代理；原生維護快取邊界；按需展開完整字典文件 | 僅限 Anthropic API 與 Claude Code（不支援 Cursor/Codex/Antigravity）；仍傳輸全量定義供索引；無第二層上限 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`） | 第一層（`stdio`、`streamable-http`、`sse` + OAuth） | 初始省 **70%–97%**；可選 `--shrinkfit`（>2 萬字元） | Rust 核心（`Apache-2.0`）+ Python/TS 繫結；支援 HTTP/SSE/OAuth；可恢復 `--shrinkfit` | 依賴編譯態 Rust/PyO3/napi-rs 二進位檔；無離線會話帳單與快取雪崩鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離（`stdio`、`streamable-http`、`sse`） | BM25 top-K 大幅降首輪（突破 40/128 工具上限） | Go 單一二進位檔 + Web UI；TPA 投毒隔離與 SARIF 掃描 | 常駐守護程序與隔離審批流對單人草稿腳本偏重；不做第二層 JSON 無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層隔離（`stdio`、`streamable-http`、`sse`） | 取決於人工拆分 Workspace 粒度 | Docker/Node.js + Web GUI 隔離工作區與單工具開關 | 需 Docker + 資料庫；啟用工作區內部不做每輪 BM25 折疊；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)**（`v0.52.2`） | 第二層（`stdio`，Python） | GitHub 載荷省 **59.1%**；冗餘 JSON 省 **40%–80%+**；MCP 結果降 **22.6%** | 無損結構化序列化（`__terse_dict__`、`__terse_table__`）；可疊加在折疊代理下 | **不折疊第一層 `tools/list` Schema**；有一次性引導開銷；須搭配第一層折疊器才能省首輪 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`v1.1.3`）*（作者專案）* | 第一層 + `16KB` 截斷 + 稽核（`stdio`，Python `>=3.11`） | 剪映 MCP 降 **94.2%**（`6,718 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | 純 Python 標準庫（0 外部依賴、AST 驗證 0 網路）；`<0.2ms` BM25 折疊；`16KB` 護欄攔截 `limit=None` 傾印；離線鑑識 | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；超過 `16KB`（`16,384 B`）採硬截斷而非 Terse 式無損壓縮 |

---

## 場景選型決策表與 60 秒 CLI 自測

| 你的真實情境 | 推薦方案 | 原因 |
| :--- | :--- | :--- |
| **只使用 Claude Code**，不想裝中介層 | **Anthropic Tool Search（`defer_loading`）** | 原生省約 85% 並支援完整字典展開 |
| **在 Cursor / Codex / Claude Code 本機製作剪映草稿** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | 將 `6,718 → 387`（`-94.2%`），透過 `mcp_discover` 保留完整 `style` 字典文件，並以 `16KB` 上限攔截 `limit=None` 傾印 |
| **混接 `jianying-mcp` 與遠端 HTTP / OAuth MCP** | **Atlassian Labs `mcp-compressor`** | 支援 Streamable HTTP、SSE、OAuth 與 `--shrinkfit` |
| **掛載不受信任的第三方創意 MCP** | **`mcpproxy-go`** | BM25 按需載入加上 TPA 隔離與 SARIF 檢查 |
| **完整瀏覽 `find_effects_by_type` 清單且不截斷** | **第一層折疊代理 + `Terse`** | 折疊 Schema 同時無損壓縮特效 JSON 陣列 |

執行以下三條完全離線的指令（0 次網路連線），並在使用 `find_effects_by_type` 時明確傳入 `keyword` 與 `limit` 參數：

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 常見問題（FAQ）

### 1. `hey-jian-wei/jianying-mcp` 是否包含貼圖工具或 `add_text_bubble` / `add_text_effect`？
沒有。直接核查 commit `f312beac6091c9580e85edb4094878916b7b983d` 下的 `jianyingdraft/server.py` 與 `jianyingdraft/tool/*.py` 確認：**實作工具嚴格為 20 個**，且**沒有任何貼圖工具**。雖然 `README.md` 提及 `add_text_bubble` 與 `add_text_effect`，但兩者皆未實作於 `text_tool.py`。

### 2. 為何不能對 `jianying-mcp` 單獨使用激進的靜態 docstring 精簡？
`add_text_segment`（`1,434` 原始 Token）將 `style`、`clip_settings`、`border` 與 `background` 宣告為無型別的 `Optional[Dict[str, Any]]`，並把全部 30 個巢狀鍵名寫在純文字說明裡。靜態截斷（`→ 182`）會直接刪光這些契約；`mcp_discover` 則在平時省下 **94.2%**（`6,718 → 387`）並在需要時回傳完整字典說明。

### 3. `jianying-mcp` 在第二層（`tools/call`）有哪些回傳體膨脹風險？
依序串聯 `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` 時，每步回傳的 `ToolResponse` JSON 會在對話中持續重播；同時 `find_effects_by_type` 預設 `limit=None`（`None表示返回全部`），極易造成全量特效與字體目錄傾印。

### 4. 為何僅有 20 個工具的 `jianying-mcp` 仍會觸發 `Deep schemas`？
FastMCP 會將 `Optional[List[Optional[float]]]`（如 `add_video_effect.params`、`add_audio_effect.params`）展開成深度 4 的 JSON Schema（`anyOf → array → items → anyOf[number, null]`）。

### 5. 這份評測數據來自實際探測還是公開倉庫擷取？
文中明確標註為**公開倉庫實查估算**（`public_repo_extracted`），從 `hey-jian-wei/jianying-mcp` commit `f312beac6091c9580e85edb4094878916b7b983d` 進行確定性擷取，並採用與工作站 5 伺服器基準（`193` 個工具 = `99,331 → 387 tok/輪`）完全一致的 `schema_minifier.py` 公式測算。

---

## 相關評測與站內導覽
- [50 個 MCP 工具 Token 消耗實測總表](../roundups/50-mcp-token-benchmark.md)
- [影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- [EditRoom MCP Token 消耗實測](../tools/editroom.md)
- [Adobe Premiere Pro MCP Token 消耗評測](../tools/premiere-pro.md)
- [DaVinci Resolve MCP Token 消耗實測](../tools/davinci-resolve.md)
- [繁體中文基準總覽](../index.md)
