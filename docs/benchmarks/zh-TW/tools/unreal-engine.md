[English](../../en/tools/unreal-engine.md) | [簡體中文](../../zh-CN/tools/unreal-engine.md) | [繁體中文基準總覽](../index.md)

# Unreal Engine MCP（`flopperam/unreal-engine-mcp`）Token 消耗深度評測：藍圖文件內嵌 QA 清單、程序化建築膨脹與節點圖傾倒陷阱

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`；GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。為確保評測客觀中立，下文對全部 6 套方案均如實呈現技術優勢與短板，對 `hardfence` 自身限制亦不迴避，並提供可純離線本地重現的稽核指令 `uvx hardfence mcp-audit`。

單看帳面數字，[`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) 的 **43 個工具** 共計 **11,588 raw tokens**（單工具平均 **269 tokens**），似乎遠不如達芬奇或 Unity 驚人。然而拆解其擷取出的完整 Schema 後，會發現它將兩種極具代表性的 MCP 膨脹病集中到同一個伺服器裡：**藍圖（Blueprint）工具描述中硬塞了大段內部 QA 驗收清單**，外加 **十餘個單用途程序化建築產生工具橫向鋪開**；而在實際執行時期，藍圖解析工具預設全開布林開關又極易在第二層傾倒出數萬位元組的節點連線 JSON。

使用契約保留式精簡後，Unreal MCP 的首輪 Schema 可壓至 **6,193 tokens（保留 `53.4%`）**；若透過按需 BM25 折疊，則進一步收斂至 **387 tokens/輪（降幅 `-96.7%`）**。

---

## 一、數據來源邊界與核心指標

| 指標維度 | 驗證數值 / 來源說明 |
| :--- | :--- |
| **數據來源** | **公開倉庫實查估算**（`public_repo_extracted`） |
| **證據參照（`evidence_ref`）** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp)（commit `b1b495b7c396002108ecf5fed7853e5799be834c`，`Python/unreal_mcp_server_advanced.py`） |
| **暴露工具數（`tool_count`）** | **43 個工具** |
| **原始 Schema 開銷（`raw_tokens`）** | **11,588 tokens/輪**（單工具平均 **269 tokens**） |
| **精簡後 Schema（`minified_tokens`）** | **6,193 tokens**（佔原始體積 **`53.4%`**，削減 `46.6%`） |
| **按需折疊後（`hardfence mcp-diet`）** | **387 tokens/輪**（較原始體積 **`-96.7%`**） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`（冗長敘述）、`Tool sprawl`（工具蔓延） |
| **Token 統一估算公式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **驗證邊界說明**：`unreal-engine` 指標屬於**公開倉庫實查估算**，直接自上述鎖定 commit 的 `Python/unreal_mcp_server_advanced.py` 擷取完整工具 Schema 計算得出。

在真實的多工具創作工作站上，我們 5 項常駐基準服務（`davinci-resolve` 37 / `39,780`、`libtv` 70 / `38,413`、`chrome-devtools` 33 / `9,165`、`editroom` 44 / `8,502`、`gbrain` 9 / `3,471`）的 **193 個工具合計已佔用 99,331 tok/輪**（經 `hardfence mcp-diet` 折疊後僅 **387 tok/輪，`-99.6%`**），疊加上 `comfy-mcp`（**39 工具 ≈ 19,341 tok/輪**，v0.10.0 實探 `17,510` tok）更突破 11.8 萬。Unreal 的 `11,588` tok 會直接疊加在這套已經擁擠的上下文前綴之上。

---

## 二、第一層成本拆解：兩大典型膨脹病灶

逐一排查 `unreal-engine.json` 全部 43 個工具，可以清楚看到 **僅排名前 3 的藍圖工具便吞掉了 `4,374` tokens，佔整套伺服器原始開銷的 `37.7%`**：

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 保留比例 | 核心膨脹成因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1,888** | **522** | `27.6%` | 4,823 字元文件內嵌內部 QA 驗收清單（`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`）+ 23 屬性（20 處 `anyOf`） |
| 2 | `add_node` | **1,277** | **201** | `15.7%` | 3,771 字元文件內聯羅列 6 大類共 23 種 `K2Node` 節點類型 |
| 3 | `set_node_property` | **1,209** | **304** | `25.1%` | 3,157 字元文件詳述 Phase 1–3 語意動作與 4 段程式碼範例 + 14 屬性（10 處 `anyOf`） |
| 4 | `create_suspension_bridge` | **548** | **296** | `54.0%` | 960 字元說明 + 13 個建築參數（`span_length`、`cable_sag_ratio`、`dry_run` 等） |
| 5 | `create_aqueduct` | **529** | **277** | `52.4%` | 963 字元說明 + 13 個高架渠結構參數（`arches`、`tiers`、`pier_width`、`dry_run` 等） |

### 病灶 1：將內部 QA 測試紀錄與 `K2Node` 手冊直接寫進 `description`
與 Unity `manage_physics`（敘述精簡僅砍掉 7.3%）不同，Unreal 前三大藍圖工具的臃腫幾乎全來自超大篇幅說明文字。尤其是 `set_blueprint_variable_properties`，把面向開發者的版本驗收日誌（包含 `✅ PASS`、`⚠️ NOT returned by get_variable_details()`、`❌ UNRESOLVED` 以及完整的 `/Script/...` 引擎列舉路徑）全部塞進工具描述，導致每輪對話都得被迫重播近兩千 Token。經過精簡後，這 3 個工具從 **4,374 tok 驟降至 1,027 tok（`-76.5%`）**；但剩餘 40 個工具仍使全伺服器留存 **6,193 tokens（`53.4%`）**。

### 病灶 2：十餘個程序化建築工具橫向蔓延 + 歷史遺留欄位
43 個工具中包含十幾個高度細分的世界搭建產生器：`create_pyramid`、`create_wall`、`create_tower`、`create_staircase`、`construct_house`、`construct_mansion`、`create_arch`、`create_maze`、`create_town`、`create_castle_fortress`、`create_suspension_bridge`（`548` raw）與 `create_aqueduct`（`529` raw）——部分描述裡甚至帶著「適合製作戲劇性短影音展示」的示範文案；此外，`get_actors_in_level` 中還殘留了早期版本遺留的無用參數 `random_string`。當團隊只在調整 UE5 藍圖邏輯、元件繫結或角色移動時，每輪都在為「造金字塔／懸索橋／高架渠」的 Schema 買單。使用 BM25 按需折疊後，全伺服器降至 **387 tokens/輪（`-96.7%`）**，唯有明確建置場景時才會按需檢索建築工具。

---

## 三、第二層成本拆解：藍圖圖譜工具的「預設全開」陷阱

在 UE5 實際開發會話中，比首輪 `11,588` tok 更致命的是 **`tools/call` 回傳值傾倒**：

- **`read_blueprint_content`（`322` raw tokens）**：暴露的 5 個開關參數——`include_event_graph`、`include_functions`、`include_variables`、`include_components`、`include_interfaces`——**全部預設為 `true`**。只要未明確關閉不需要的分支，模型一呼叫就會把整張藍圖連同事件圖節點全量吐入上下文。
- **`analyze_blueprint_graph`（`287` raw tokens）**：`include_node_details`、`include_pin_connections`、`trace_execution_flow` **同樣全部預設 `true`**。複雜專案藍圖動輒上百個 `K2Node` 與密集接腳連線陣列，單次回傳就是巨型重複結構 JSON，隨後每一輪提問都在會話歷史中滾雪球重播。
- **`get_blueprint_function_details`（預設 `include_graph=true`）與未分頁的 `get_actors_in_level`**：在大型關卡中未加過濾直接拉取 Actor 清單，同樣會瞬間塞滿視窗。

**實務治理建議**：在提示詞或工作流規則中要求只讀取目標分支（例如 `include_event_graph=false`，或依 `function_name` 精確查詢），並搭配 **Terse** 對重複 `K2Node`／接腳陣列進行 `40%–80%+` 無損壓縮，或啟用 **`hardfence mcp-diet` 的 `16KB`（`16,384 B`）硬截斷護欄**，防止單次藍圖讀取直接打穿上下文視窗。

---

## 四、6 套主流 MCP 省 Token 方案公平橫評

| 方案名稱 | 核心治理層級 | 支援用戶端與傳輸協定 | 實查 / 公開節省幅度 | 真實短板與前置門檻 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層：Schema | 僅 Anthropic API 與 Claude Code | 初始省約 **~85%**（`defer_loading: true`） | 綁定 Claude 生態，無法用於 Cursor / Codex / Antigravity；不壓縮第二層藍圖大回傳值 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`，Apache-2.0） | 第一層 + 選用超長截斷 | 全用戶端（`stdio`、`streamable-http`、`sse`、OAuth） | 初始省 **70%–97%**（`get_tool_schema` + `invoke_tool`；選用 `--shrinkfit` >20k 字元） | 依賴 Rust/PyO3/napi-rs 原生編譯元件；缺乏離線會話快取雪崩帳單剖析能力 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第一層 + 安全隔離 | 全用戶端（`stdio`、`streamable-http`、`sse`） | BM25 按需檢索 + 工具投毒攻擊（TPA）隔離與 SARIF 掃描 | 常駐 Go 守護程序、Web UI 與審批流對個人開發者偏重；不做第二層無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 工作區級實體隔離 | 全用戶端（`stdio`、`streamable-http`、`sse`） | 透過 Web GUI 將 UE5 隔離為獨立 Workspace | 需 Docker / Node.js 與資料庫支撐；工作區內部不做每輪折疊；上游 README 提示維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`，MIT） | **第二層：回傳值** | 任意 `stdio` 用戶端（可串聯疊加） | 重複結構 JSON 無損壓縮 **40%–80%+**（GitHub API 實測 `59.1%`） | **不折疊第一層 Schema**——單用時 Unreal 的 `11,588` tok 首輪基礎稅一分不減 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`，MIT，`v1.1.3`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | 任意 `stdio` MCP 用戶端 | **`11,588 → 387` tok/輪（`-96.7%`）**，`<0.2ms` BM25 + `16KB` 護欄 + 離線剖析 | **僅支援本地 `stdio`**（無 Web UI、無遠端 HTTP/OAuth）；強制要求 **Python >=3.11**；超長回傳採 `16KB` 硬截斷而非 Terse 無損序列化 |

---

## 五、60 秒本地自測與情境選型建議

```bash
# 1. 純離線掃描本機 Unreal 及全部 stdio MCP 的首輪 Schema 開銷
uvx hardfence mcp-audit

# 2. 複盤過去 7 天會話日誌：分清帳單是燒在快取失效還是藍圖大 JSON 重播
uvx hardfence autopsy --days 7
```

| 你的 Unreal Engine 開發情境 | 推薦選型組合 |
| :--- | :--- |
| 僅使用 Claude Code / Anthropic API，不想裝任何本地代理 | **Anthropic 原生 `defer_loading: true`**（同時手動限制藍圖查詢開關） |
| 混用 Cursor / Claude Code / Codex / Antigravity 的本地 `stdio` 工作流 | **`hardfence`**（`387` tok/輪 + `16KB` 護欄 + `token-autopsy`）或 **`mcp-compressor`** |
| 需要頻繁讀取完整複雜藍圖節點圖與關卡 Actor 清單，且不能遺失尾端節點 | **第一層折疊代理（`mcp-diet` / `mcp-compressor`）+ `Terse` 無損壓縮** |
| 團隊共享遠端 HTTP/SSE 閘道，或混掛未知第三方 MCP 外掛 | **`Atlassian mcp-compressor`**（HTTP/OAuth）或 **`mcpproxy-go`**（TPA 隔離） |

---

## 六、常見問題（FAQ）

### 1. 為何僅僅 3 個藍圖工具就佔了 `unreal-engine-mcp` 37.7% 的原始 Token？
`set_blueprint_variable_properties`（`1,888` raw）、`add_node`（`1,277` raw）與 `set_node_property`（`1,209` raw）在描述欄位內嵌了數千字元的內部 QA 狀態標記（`✅ PASS` / `⚠️ NOT returned`）、`K2Node` 分類手冊與多段程式碼範例，三者合計高達 `4,374` tokens（佔 `11,588` 的 `37.7%`）。

### 2. 折疊了第一層 Schema 之後，為何查一張 UE5 藍圖還是會擠爆上下文？
因為 `read_blueprint_content` 的 5 個開關與 `analyze_blueprint_graph` 的 3 個追蹤開關全部預設 `true`，單次呼叫就會把完整事件圖節點與接腳連線陣列吐進對話歷史。必須配合明確關閉無關布林參數，並在回傳鏈路疊加 **Terse** 或 `hardfence` 的 `16KB` 截斷上限。

### 3. Unreal Engine MCP 和 Unity MCP、Blender MCP 相比體量如何？
在第一層原始 Schema 體積上，`unreal-engine`（**11,588** tok / 43 工具）介於 [Blender MCP](../tools/blender.md)（**5,551** tok / 26 工具）與 [Unity MCP](../tools/unity.md)（**32,856** tok / 50 工具）之間；經過 `hardfence mcp-diet` 折疊後，三者均收斂為統一的 **387 tokens/輪**。

### 4. 用 `uvx hardfence mcp-audit` 稽核 Unreal MCP 時需要開啟 UE5 編輯器嗎？
若你的本地設定直接拉起 `unreal_mcp_server_advanced.py` 並在啟動階段就完成工具註冊，稽核指令無須等待編輯器即可讀取 `tools/list`；若你使用的伺服器改版需連線 UE5 Socket 後才動態註冊工具，則須先啟動對應專案編輯器。

---

## 相關評測與導覽
- [50 個 MCP 工具實測總表（旗艦總集）](../roundups/50-mcp-token-benchmark.md)
- [影音與創意設計 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token 評測](../tools/unity.md)
- [Blender MCP Token 評測](../tools/blender.md)
- [After Effects MCP Token 評測](../tools/after-effects.md)
- [繁體中文基準總覽](../index.md)
