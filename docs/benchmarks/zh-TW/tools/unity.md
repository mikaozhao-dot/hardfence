[English](../../en/tools/unity.md) | [簡體中文](../../zh-CN/tools/unity.md) | [繁體中文基準總覽](../index.md)

# Unity MCP（`CoplayDev/unity-mcp`）Token 消耗深度評測：50 個巨型動作工具、446 處 `anyOf` 封裝與第二層場景陷阱

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`；GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。為確保評測的客觀與實用性，下文對全部 6 套方案皆如實列出優勢與真實限制，對 `hardfence` 自身短板亦不迴避，並附上可純離線本地重現的稽核指令 `uvx hardfence mcp-audit`。

透過 MCP 讓 Claude Code、Cursor、Codex CLI 或 Antigravity 直接操作 Unity 編輯器，已經能完成場景檢視、URP/HDRP 體積光調整、物理碰撞矩陣設定、UI Toolkit 版面編排，乃至於與 Blender 跨軟體連動建模。然而整合 [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) 的工程團隊很快會發現一個反直覺現象：**即便把上百個介面合併成 50 個工具，傳統 Schema 精簡依然幾乎砍不動它的首輪體積。**

經由原始碼擷取驗證，這 **50 個工具**每輪冷啟動固定佔用 **32,856 raw tokens**（單工具平均 **657 tokens**）；即使執行保留契約的 Schema 精簡（minification），體積仍高達 **22,309 tokens（保留率高達 `67.9%`）**。要真正控制帳單，必須看清 Pydantic/FastMCP 序列化所帶來的深層巢狀結構，以及 `batch_execute`、`mcpforunity://` 資源 URI 與螢幕截圖／階層樹回傳值背後的兩層成本機制。

---

## 一、數據來源邊界與核心指標

| 指標維度 | 驗證數值 / 來源說明 |
| :--- | :--- |
| **數據來源** | **公開倉庫實查估算**（`public_repo_extracted`） |
| **證據參照（`evidence_ref`）** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp)（`beta` 分支，commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`，`Server/src/services/tools/*.py`） |
| **暴露工具數（`tool_count`）** | **50 個工具** |
| **原始 Schema 開銷（`raw_tokens`）** | **32,856 tokens/輪**（單工具平均 **657 tokens**） |
| **精簡後 Schema（`minified_tokens`）** | **22,309 tokens**（佔原始體積 **`67.9%`**，僅削減 `32.1%`） |
| **按需折疊後（`hardfence mcp-diet`）** | **387 tokens/輪**（較原始體積 **`-98.8%`**） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`（冗長說明）、`Deep schemas`（深層巢狀）、`Redundant enums`（冗餘列舉） |
| **Token 統一估算公式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **驗證邊界說明**：本文中的 `unity` 指標屬於**公開倉庫實查估算**，直接自上述鎖定 commit 的工具原始碼擷取完整 JSON Schema 後計算得出，不同於本機直接探測執行中處理程序的本地探測。

在真實的多工具創作工作站中，Unity 很少單獨執行。在我們日常 5 項常駐基準測試中（`davinci-resolve` 37 工具 / `39,780` tok、`libtv` 70 工具 / `38,413` tok、`chrome-devtools` 33 工具 / `9,165` tok、`editroom` 44 工具 / `8,502` tok、`gbrain` 9 工具 / `3,471` tok），**193 個工具合計已佔用 99,331 tok/輪**（啟用 `hardfence mcp-diet` 後折疊為 **387 tok/輪，降幅 `-99.6%`**）；若再疊加 `comfy-mcp`（**39 工具 ≈ 19,341 tok/輪**，v0.10.0 實探約 `17,510` tok）與 Unity MCP 的 `32,856` tok，尚未送出任何業務指令前，上下文就已經消耗過半。

---

## 二、第一層成本拆解：為何合併成 50 個「巨型工具」仍高達 32,856 Token？

`CoplayDev/unity-mcp` 為了避免工具數量破百，採用了典型的 **Action 分派式巨型工具（Mega-Tool）**架構——把同一子系統的十幾種操作塞進單一工具的 `action` 列舉與選填參數中。但實查其 Top 5 重型工具後可見，這類聚合只是把「工具數量膨脹」轉移成「單工具參數聯合型別膨脹」：

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 保留比例 | 核心膨脹成因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2,332** | **2,162** | `92.7%` | 53 個屬性欄位、**52 個 `anyOf[..., null]` 可空封裝**、21 項 `action` 列舉，頂部描述僅 501 字元 |
| 2 | `manage_ui` | **2,081** | **1,246** | `59.9%` | 30 個屬性、**29 處 `anyOf`**、14 項 `action` 列舉及 1,469 字元 UI Toolkit 工作流說明 |
| 3 | `manage_graphics` | **1,928** | **1,549** | `80.3%` | 42 個屬性、**41 處 `anyOf`**，涵蓋 URP/HDRP 體積光、烘焙、天空盒與算繪統計 |
| 4 | `manage_camera` | **1,721** | **903** | `52.5%` | 19 個屬性、**18 處 `anyOf`**、2,200 字元 Cinemachine 與多視角螢幕截圖指南 |
| 5 | `blender_bridge` | **1,592** | **880** | `55.3%` | 20 個屬性、**19 處 `anyOf`**、10 項 `action` 列舉與 2,145 字元 Blender Socket 連動說明 |

最明顯的訊號來自排名第一的 `manage_physics`：它的頂部說明文字本來就不算長，經過 Schema 精簡移除冗長敘述後，仍留下 **2,162 tokens（保留了 `92.7%`，僅節省 7.3%）**。整套 50 個工具的 Schema 中共包含 **446 處 `anyOf` 聯合型別封裝**（僅 `manage_physics`、`manage_graphics`、`manage_ui`、`manage_gameobject`、`blender_bridge`、`manage_camera` 六個工具便佔了近兩百處）。

根源在於 Python FastMCP/Pydantic 會將所有 `Optional[T]` 欄位序列化為 `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}`。只要精簡器必須保留參數契約（鍵名、型別聯合、列舉值與深度 2 的簡短參數提示），`22,309` tokens（`67.9%`）的結構骨架就完全壓不掉。因此針對 Unity MCP，**靜態精簡欄位描述收效有限，必須透過按需檢索折疊（例如 BM25 折疊至 `387` tok/輪，降幅 `-98.8%`）將未使用的巨型工具移出首輪前綴**。

另外值得一提的是 `blender_bridge`（`1,592` raw tokens）：它直接透過本機 Socket（`127.0.0.1:9876`）讓 Unity 與執行中的 BlenderMCP 外掛通訊，支援從 Blender 匯出 GLB/FBX、自動產生 AnimatorController 以及輸出左右對比螢幕截圖——若你同時掛載兩套工具，可參考我們的 [Blender MCP 評測](../tools/blender.md)。

---

## 三、第二層成本拆解：Unity MCP 做對了什麼？哪些回傳值仍會擠爆上下文？

客觀而言，`CoplayDev/unity-mcp` 在協定設計上已主動內建三項相當優秀的第二層減負機制：

1. **`batch_execute`（`324` raw tokens）**：支援將建立多個物件、批次掛載元件等操作打包進單次 `commands[]` 呼叫（支援 `parallel`、`fail_fast`、`max_parallelism`），相較逐筆呼叫可將往返延遲與歷史重播成本降低 **10–100 倍**。
2. **`find_gameobjects` 分頁僅回傳 ID（`353` raw tokens）**：預設依 `page_size=50` 與 `cursor` 只回傳輕量實例 ID，不直接傾倒全量元件樹。
3. **`mcpforunity://` 資源 URI 按需讀取**：將詳細物件檢視拆分至 `mcpforunity://editor/state`、`mcpforunity://path/Assets/...`、`mcpforunity://scene/gameobject/{id}`、`.../components` 等 MCP Resource 中；同時 `manage_scene` 提供 `max_nodes`、`max_depth`、`max_children_per_node` 與分頁參數。

即便如此，實戰中仍有四類 **第二層（`tools/call`）回傳值陷阱** 容易導致上下文滾雪球：

- **`manage_camera` 環繞與網格截圖**：開啟 `include_image=true` 執行 `batch='surround'`（6 角度）或 `'orbit'` 網格拍照時，多張 base64 影像會直接灌入對話歷史。
- **`manage_ui` 的 `render_ui` 與 `get_visual_tree`**：高頻拉取 UI Toolkit 完整視覺樹或 base64 PNG 算繪圖會迅速拉高單輪重播體積。
- **未收緊深度參數的 `manage_scene(action='get_hierarchy')`**：在大型專案場景中一旦放寬 `max_depth` 或 `max_nodes`，單次回傳便是數萬字元巢狀 JSON。
- **`manage_profiler` 效能與記憶體快照**：影格剖析器與記憶體物件清單包含大量重複鍵名陣列，適合搭配壓縮或嚴格截斷上限。

---

## 四、6 套主流 MCP 省 Token 方案公平橫評

| 方案名稱 | 核心治理層級 | 支援用戶端與傳輸協定 | 實查 / 公開節省幅度 | 真實短板與前置門檻 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層：Schema | 僅 Anthropic API 與 Claude Code | 初始省約 **~85%**（伺服器端正則/BM25 按需展開） | 綁定 Claude 生態，無法帶到 Cursor / Codex / Antigravity；不壓縮第二層大 JSON 回傳 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`，Apache-2.0） | 第一層 + 選用超長截斷 | 全用戶端（`stdio`、`streamable-http`、`sse`、OAuth） | 初始省 **70%–97%**（`get_tool_schema` + `invoke_tool`；選用 `--shrinkfit` >20k 字元） | 依賴編譯態 Rust/PyO3/napi-rs 原生二進位檔；無離線會話快取失效剖析功能 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第一層 + 安全隔離 | 全用戶端（`stdio`、`streamable-http`、`sse`） | BM25 按需檢索 + 工具投毒攻擊（TPA）隔離與 SARIF 掃描 | 常駐 Go 守護程序、Web UI 與審批流對個人開發者偏重；不做第二層無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 工作區級實體隔離 | 全用戶端（`stdio`、`streamable-http`、`sse`） | 透過 Web GUI 拆分 Unity 專屬 Workspace，消除跨領域閒置工具 | 需執行 Docker / Node.js 與資料庫；同一工作區內部不做每輪自動折疊；上游 README 提示維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`，MIT） | **第二層：回傳值** | 任意 `stdio` 用戶端（可串聯疊加） | 結構化 JSON 無損壓縮 **40%–80%+**（GitHub API 實測省 `59.1%`） | **完全不折疊第一層 Schema**——單掛 Terse 時 Unity 的 32,856 tok 首輪基礎稅一分不少 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`，MIT，`v1.1.3`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | 任意 `stdio` MCP 用戶端 | **`32,856 → 387` tok/輪（`-98.8%`）**，`<0.2ms` BM25 + `16KB` 護欄 + 離線剖析 | **目前僅支援本地 `stdio`**（無 Web UI、無遠端 HTTP/OAuth）；強制要求 **Python >=3.11**；超長回傳值採 `16KB` 硬截斷而非 Terse 無損序列化 |

---

## 五、60 秒本地自測與情境選型建議

無須修改現有設定，直接在本地終端機執行唯讀稽核指令（0 聯網、不上傳任何專案路徑或金鑰）：

```bash
# 1. 掃描本機 Unity 及其他常駐 stdio MCP 的首輪 Schema 真實帳單
uvx hardfence mcp-audit

# 2. 複盤過去 7 天歷史會話：定位費用是燒在快取失效雪崩還是大 JSON 重播
uvx hardfence autopsy --days 7
```

| 你的 Unity 實際工作流 | 推薦選型組合 |
| :--- | :--- |
| 100% 僅用 Claude Code / Anthropic API，不想裝任何本地代理 | **Anthropic 原生 `defer_loading: true`** |
| 混用 Cursor / Claude Code / Codex / Antigravity 的本地 `stdio` 工作站 | **`hardfence`**（`387` tok/輪 + `16KB` 截斷 + `token-autopsy`）或 **`mcp-compressor`** |
| 需要連接遠端 Streamable HTTP / SSE 閘道或掛載第三方未知社群外掛 | **`Atlassian mcp-compressor`**（HTTP/OAuth）或 **`mcpproxy-go`**（TPA 安全隔離） |
| 高頻拉取深層場景階層、Profiler 快照等大體積 JSON 樹 | **第一層折疊代理 + `Terse` 無損壓縮**，並優先使用 `batch_execute` 與 `mcpforunity://` URI |

---

## 六、常見問題（FAQ）

### 1. 為何 `CoplayDev/unity-mcp` 明明合併成 50 個工具，精簡後還剩 22,309 Token？
因為 50 個巨型工具裡塞進了 **446 處 `anyOf[..., null]`** 可空型別封裝與大量列舉參數（僅 `manage_physics` 就有 53 個屬性與 52 處 `anyOf`）。精簡文字描述保留了參數型別骨架，只能砍掉 `32.1%`；必須透過 BM25 按需折疊（`387` tok/輪，`-98.8%`）才能徹底消除冷啟動稅。

### 2. 套上 `mcp-diet` 或 `mcp-compressor` 後，Unity 的 `batch_execute` 和 `mcpforunity://` 還能正常使用嗎？
可以。折疊代理僅將 `tools/list` 暴露面收斂為極簡中繼工具；當模型透過 `mcp_discover` 召回 `batch_execute` 或 `find_gameobjects` 後，參數會原樣透傳給 Unity MCP，且 `mcpforunity://scene/gameobject/{id}` 資源讀取通道維持完整。

### 3. 在 Unity MCP 情境下，`Terse` 和 `hardfence` 該選哪一個？
兩者解決不同層級的問題：若首輪 **32,856 tokens** 的靜態 Schema 稅與快取失效是主因，先啟用 `hardfence mcp-diet`（或 `mcp-compressor`）將其壓到 `387` tok/輪；如果你經常需要讓模型無損閱讀上萬位元組的 Profiler 或階層 JSON 且不希望被 `16KB` 硬截斷，可將 **Terse** 串聯在折疊代理下游。

### 4. Unity MCP 和 Unreal Engine MCP 的 Token 胃口差距有多大？
`CoplayDev/unity-mcp` 的首輪 Schema 體積（**32,856 tokens** / 50 工具）幾乎是 `flopperam/unreal-engine-mcp`（**11,588 tokens** / 43 工具）的 **2.8 倍**，且 Unity 精簡後保留率（`67.9%`）顯著高於 Unreal（`53.4%`）。詳細對比可檢視 [Unreal Engine MCP 評測](../tools/unreal-engine.md)。

---

## 相關評測與導覽
- [50 個 MCP 工具實測總表（旗艦總集）](../roundups/50-mcp-token-benchmark.md)
- [影音與創意設計 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- [Unreal Engine MCP Token 評測](../tools/unreal-engine.md)
- [Blender MCP Token 評測](../tools/blender.md)
- [Figma MCP Token 評測](../tools/figma.md)
- [繁體中文基準總覽](../index.md)
