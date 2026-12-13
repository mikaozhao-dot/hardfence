# Blender MCP（`blender-mcp`）Token 消耗實測：官方 26 工具、RST 文件膨脹與 93.0% 折疊優化

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/blender.md) | [簡體中文](../../zh-CN/tools/blender.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md) | [影片與創作類 MCP 橫評](../roundups/video-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 開源授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：[`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)，GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。為了確保這篇評測能真正協助 3D 美術與 AI 工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（例如僅支援本機 `stdio`、需要 Python `>=3.11`、無 Web UI 與遠端 HTTP/OAuth 代理、超過 `16KB` 採硬截斷而非無損編碼），並提供完全離線、零網路連線的本機 CLI 複現稽核指令（`uvx hardfence mcp-audit`）。

聽到「Blender MCP」，許多創意工程師會聯想到串接 Polyhaven 材質或 Sketchfab 模型的第三方市場外掛。但在本機針對 Claude Desktop 官方擴充套件 **Blender Lab `blender-mcp`**（`ant.dir.gh.blender.blender-mcp`）執行真實 `stdio` 探測後，揭露的卻是一套截然不同的工程導向 **26 工具架構**：每輪固定消耗 **5,551 個原始 Token**（平均 **214 tok/工具**）。

更出乎意料的是，官方 `blender-mcp` 首輪最大的 Token 消耗元兇完全不是 3D 幾何參數，而是**僅僅 3 個內建 RST 文件檢索工具**（`get_python_api_docs`、`search_manual_docs`、`search_api_docs`）——光是它們就佔去了 **31.8%（`1,767` Token）**，再加上 Pydantic 產生的 `title`/`outputSchema`/`annotations` 中繼資料雜訊，以及互動式與 `*_for_cli` 成對工具拆分。經 `hardfence mcp-diet` 折疊這 26 個工具後，第 1 輪負載降至 **387 tok/輪（`-93.0%`）**。

---

## 數據來源邊界與核心實測指標

| 指標維度 | 實測數值 | 口徑說明 |
| :--- | :--- | :--- |
| **數據來源標註** | **本機實測**（`local_measured`） | 透過 `mcp_probe.probe_server` 進行即時本機 `stdio` `tools/list` 探測 |
| **證據引用** | Claude Desktop Extension `ant.dir.gh.blender.blender-mcp`（Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp)，擴充套件 `v1.0.1` / 套件 `v1.0.0`，`GPL-3.0-or-later`） | 統一公式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **暴露工具總數** | **26 個** | 互動式 + `--background` CLI `bpy`、RST 文件、`.blend` 診斷、場景/視埠 |
| **原始 Schema 固定稅（第一層）** | **5,551 tok/輪** | 僅 3 個 RST 文件工具即佔 `1,767` Token（`31.8%`） |
| **單工具平均體積** | **214 tok/工具** | 受 `get_python_api_docs`（806）與 FastMCP 中繼資料推高 |
| **靜態精簡後體積** | **1,982 tok/輪**（`-64.3%`） | 剝離 `title`、`outputSchema`、`annotations` 與冗長 RST 說明 |
| **折疊後開銷（`hardfence mcp-diet`）** | **387 tok/輪**（`-93.0%`） | 固定 `mcp_discover` + `mcp_invoke` 雙微核心 |
| **膨脹診斷標籤** | `Verbose prose`、`Redundant enums`、`Metadata noise` | 含 `56` 個 `title`、`24/26` `outputSchema`、`26/26` `annotations` 及 22 項 `area_ui_type` 列舉 |

> **生態系統範圍註記：** 本評測實測對象為 **Blender Lab 官方 `blender-mcp`**（`https://projects.blender.org/lab/blender_mcp`），其 26 個經核驗工具中**包含零個** Polyhaven、Sketchfab、Hyper3D Rodin 或混元 3D 整合。獨立的社群分支 `ahujasid/blender-mcp` 暴露了位於不同 Schema 介面的資產市集工具，與本次 26 工具官方實測不混為一談。

---

## 架構拆解：官方 26 工具分佈、成對 CLI 與中繼資料膨脹

Blender Lab 的 `blender-mcp` 將 26 個工具組織為六大群組：

1. **Python `bpy` 執行（2）：** `execute_blender_code`（連線即時互動 Blender 附加元件並附帶 `result` 字典）與 `execute_blender_code_for_cli`（`blender --background <blend_file>`）。
2. **內建 RST 文件檢索（3）：** `get_python_api_docs`、`search_manual_docs`、`search_api_docs`。
3. **`.blend` 檔案診斷——互動式 + `*_for_cli` 雙套配對（10）：** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 個 `*_for_cli` 鏡像工具。
4. **場景圖結構檢視（2）：** `get_objects_summary`、`get_object_detail_summary`。
5. **視埠截圖、版面與算圖（5）：** `get_screenshot_of_area_as_image`、`get_screenshot_of_window_as_image`、`get_screenshot_of_window_as_json`、`render_thumbnail_to_path`、`render_viewport_to_path`。
6. **工作區導覽跳轉（4）：** `jump_to_tab_by_name`、`jump_to_tab_by_space_type`、`jump_to_view3d_object_by_name`、`jump_to_view3d_object_data_by_name`。

### Blender Lab `blender-mcp` 最重 Top 5 工具拆帳

| 排名 | 工具名稱 | 原始 | 精簡後 | 降幅 | 膨脹成因拆解 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90.1% | **2,459 字元 docstring**，涵蓋 `*` / `X.*` 探索語法與 6 種回應 `kind` 變體（`exact` 含 32 KB 截斷、`namespace`、`definition`、`partial`、`suggestions`、`missing`）+ `outputSchema` & `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76.5% | **1,065 字元 docstring**，說明內建使用手冊 RST 的空白斷詞、停用詞過濾、`context` 與 `index` 章節擴展 + `outputSchema` & `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76.3% | **1,074 字元 docstring**，鏡像複製 `search_manual_docs` 以涵蓋內建 Python API RST + `outputSchema` & `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33.9% | **22 項 `area_ui_type` 列舉**（從 `VIEW_3D` 到 `PREFERENCES`）+ `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71.0% | **345 字元 docstring**說明 `bpy`、`result` 字典與背景模式拒絕規則 + `outputSchema` + `annotations`（`destructiveHint: true`） |

三大結構因素共同解釋了 `5,551 → 1,982`（`-64.3%`）的精簡落差：RST 檢索指南（`1,767` Token = `31.8%`）、FastMCP 中繼資料（`56` 個 `title` 鍵、`24/26` `outputSchema`、`26/26` `annotations`），以及 6 對互動式/`*_for_cli` 鏡像工具。

---

## 兩層成本機制拆解：多伺服器疊加與第二層場景/圖片傾印

### 第一層：多伺服器上下文壓力與算圖快取失效
將 Blender（`5,551`）與 [`comfy-mcp`](../tools/comfy-mcp.md)（`39` 個工具 ≈ `19,341` tok/輪鎖定基準；本機 `v0.10.0` 即時探測 `17,510` Token）並列掛載就已突破 `24,800` tok/輪；若再加入我們的 5 伺服器工作站基準（**193 個工具 = 99,331 → 387 tok/輪，`-99.6%`**：`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471），冷啟動 Schema 直接超過 `104,000` Token。Cycles/EEVEE 視埠算圖（`render_viewport_to_path`）與背景 `.blend` 任務經常超過 **5 分鐘 Prompt Cache TTL**，觸發全量 Cache Write 重新載入。

### 第二層：`blender-mcp` 中的 `tools/call` 載荷滾雪球
- **`get_objects_summary` 與 `get_object_detail_summary`**：大型場景會傾印完整集合樹、變換矩陣、修改器、約束與材質/資料區塊參照。
- **`get_screenshot_of_area_as_image` 與 `get_screenshot_of_window_as_image`**：兩者皆預設 `size_limit_in_bytes=0`，直接將完整 Base64 PNG 載荷注入會話歷史。在外觀開發（lookdev）反覆調整之間，建議優先使用 `render_thumbnail_to_path` 或 `get_screenshot_of_window_as_json`。
- **`get_python_api_docs` 與 `search_*_docs`**：分別會回傳最高 **32 KB** RST 文字 + `examples`（`{path, content}`），或透過 `index` 擴展回傳預設 `max_results=20` 筆結果。
- **`execute_blender_code`**：來自 `bpy` 查詢的無上限 `result` 字典會在後續每一輪持續重播。

---

## 6 款主流 MCP 省 Token 方案公平對比

| 方案名稱 | 治理層級與傳輸 | 實測 / 公開節省幅度 | 核心優勢 | 真實局限與適用邊界 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層（`managed-api`、`mcp_toolset`） | 初始省約 **85%**（Anthropic 工程基準） | 0 本機代理；原生維護快取邊界；提升工具選用準確率 | 僅限 Anthropic API 與 Claude Code（不支援 Cursor/Codex/Antigravity）；仍傳輸全量定義供索引；無第二層上限 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`） | 第一層（`stdio`、`streamable-http`、`sse` + OAuth） | 初始省 **70%–97%**；可選 `--shrinkfit`（>2 萬字元） | Rust 核心（`Apache-2.0`）+ Python/TS 繫結；支援 HTTP/SSE/OAuth；可恢復 `--shrinkfit` | 依賴編譯態 Rust/PyO3/napi-rs 二進位檔；無離線會話帳單與快取雪崩鑑識 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離（`stdio`、`streamable-http`、`sse`） | BM25 top-K 大幅降首輪（突破 40/128 工具上限） | Go 單一二進位檔 + Web UI；TPA 投毒隔離與 SARIF 掃描 | 常駐守護程序與隔離審批流對單人 Blender 腳本開發偏重；不做第二層 JSON 無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層隔離（`stdio`、`streamable-http`、`sse`） | 取決於人工拆分 Workspace 粒度 | Docker/Node.js + Web GUI 隔離工作區與單工具開關 | 需 Docker + 資料庫；啟用工作區內部不做每輪 BM25 折疊；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)**（`v0.52.2`） | 第二層（`stdio`，Python） | GitHub 載荷省 **59.1%**；冗餘 JSON 省 **40%–80%+**；MCP 結果降 **22.6%** | 無損結構化序列化（`__terse_dict__`、`__terse_table__`）；可疊加在折疊代理下 | **不折疊第一層 `tools/list` Schema**；有一次性引導開銷；須搭配第一層折疊器才能省首輪 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`v1.1.3`）*（作者專案）* | 第一層 + `16KB` 截斷 + 稽核（`stdio`，Python `>=3.11`） | Blender 降 **93.0%**（`5,551 → 387`）；5 伺服器工作站降 **99.6%**（`99,331 → 387`） | 純 Python 標準庫（0 外部依賴、AST 驗證 0 網路）；`<0.2ms` BM25 折疊；`16KB` 護欄攔截 32 KB RST/場景傾印；離線鑑識 | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；超過 `16KB`（`16,384 B`）採硬截斷而非 Terse 式無損壓縮 |

---

## 場景選型決策表與 60 秒 CLI 自測

| 你的真實情境 | 推薦方案 | 原因 |
| :--- | :--- | :--- |
| **僅使用 Claude Desktop / Claude Code** | **Anthropic Tool Search（`defer_loading`）** | 零本機代理原生省約 85% |
| **跨用戶端 3D + AIGC（Cursor + Claude + Codex）** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | 將 `blender-mcp` `5,551 → 387`（`-93.0%`），搭配 `comfy-mcp`（39 工具，`19,341 → 387`），並以 `16KB` 攔截巨型 RST/場景傾印 |
| **混合本機 Blender 與遠端 HTTP / OAuth API** | **Atlassian Labs `mcp-compressor`** | 支援 Streamable HTTP、SSE、OAuth 與 `--shrinkfit` |
| **不受信任的社群 3D/遊戲引擎 MCP** | **`mcpproxy-go`** | BM25 按需載入加上 TPA 隔離與 SARIF 檢查 |
| **無損檢視大型 `get_objects_summary` JSON** | **第一層折疊代理 + `Terse`** | 折疊 Schema 同時將集合/物件 JSON 壓縮 40–80%+ |

執行這三條完全離線的指令（0 次網路連線），即可稽核你的 Blender 技術棧並啟用折疊：

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 常見問題（FAQ）

### 1. 為何本評測沒有實測 Blender MCP 中的 Polyhaven、Sketchfab 或 Hyper3D Rodin 工具？
因為本機實測的是官方 **Blender Lab `blender-mcp`** 擴充套件（`ant.dir.gh.blender.blender-mcp`，`https://projects.blender.org/lab/blender_mcp`），其暴露的 **26 個工具**涵蓋 `bpy` 執行、內建 RST 文件、`.blend` 診斷、場景摘要、截圖/算圖與工作區跳轉——包含**零個**市集工具。那些整合屬於另一個社群分支 `ahujasid/blender-mcp`。

### 2. 為何三個文件工具會吃掉 Blender MCP 31.8% 的冷啟動 Token？
`get_python_api_docs`（`806`）、`search_manual_docs`（`481`）與 `search_api_docs`（`480`）將檢索語法指南、停用詞清單以及六種回應格式說明（`exact`、`namespace`、`definition`、`partial`、`suggestions`、`missing`）直接塞進 docstring，並疊加 `outputSchema` 與 `annotations`（`1,767 / 5,551 = 31.8%`）。

### 3. 為何 `blender-mcp` 有六個工具具備 `*_for_cli` 複本？
互動式工具（`execute_blender_code` 與五個 `get_blendfile_summary_*` 工具）連線至執行中的 Blender 附加元件，而 `*_for_cli` 鏡像工具則接收 `blend_file` 並執行 `blender --background`。成對拆分使工具目錄增至 26 個並在每一對上重複 Pydantic 中繼資料。

### 4. 哪些 Blender MCP 呼叫會導致最大的第二層執行時期 Token 膨脹？
`get_objects_summary`（集合樹）、`get_object_detail_summary`（修改器/約束/材質）、`get_python_api_docs`（最高 `32 KB` RST + 範例）、`search_*_docs`（`max_results=20`、`index` 擴展），以及設定 `size_limit_in_bytes=0` 的 `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image`。

### 5. `hardfence mcp-diet` 能否完整保留 Blender 的 22 項 `area_ui_type` 列舉？
可以。平時 `mcp-diet` 將全部 26 個工具從 `5,551` 折疊至 `387 tok/輪`（`-93.0%`）。當查詢 `mcp_discover("screenshot area")` 時，就會按需回傳包含全部 22 項 `area_ui_type` 列舉值（從 `VIEW_3D` 到 `PREFERENCES`）的 `get_screenshot_of_area_as_image`。

---

## 相關評測與站內導覽
- [50 個 MCP 工具 Token 消耗實測總表](../roundups/50-mcp-token-benchmark.md)
- [影片與創作類 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- [ComfyUI MCP (`comfy-mcp`) Token 消耗實測](../tools/comfy-mcp.md)
- [Unity MCP Token 消耗評測](../tools/unity.md)
- [Unreal Engine MCP Token 消耗評測](../tools/unreal-engine.md)
- [繁體中文基準總覽](../index.md)
