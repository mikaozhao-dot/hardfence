[English](../../en/tools/figma.md) | [簡體中文](../../zh-CN/tools/figma.md) | [繁體中文基準總覽](../index.md)

# Figma MCP（`GLips/Figma-Context-MCP`）Token 消耗深度評測：為何僅有 1,141 Token 的極簡 Schema，依然在第二層瘋狂爆倉？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`；GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。為保持絕對客觀，下文不僅公平對比全部 6 套方案，還會明確指出在「單獨只掛 Figma MCP」的情境下 `hardfence` 的第一層效益極其有限；所有本地實測數據均可透過 `uvx hardfence mcp-audit` 離線重現。

如果只看第一層冷啟動 Schema 開銷，[`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP)（`figma-developer-mcp`）幾乎是本評測矩陣 50 款工具裡最克制的一個：在本機 `stdio` 實測下，它僅暴露 **2 個工具**，原始 Schema 合計只有 **1,141 tokens/輪**（單工具平均 **570 tokens**）。

也正因如此，我們必須給出一條相當坦誠的結論：**如果你的工作區裡只單獨掛載了 Figma MCP，第一層 Schema 折疊的 ROI 很低**——把 `1,141` 壓到 `387`（`-66.1%`）每輪只省下 **754 tokens**，反而多出一次 `mcp_discover` 往返；Figma MCP 真正的上下文殺手幾乎全數集中在 **第二層（`tools/call`）**：`get_figma_data` 無邊界深度走訪與實例覆寫鏈傾倒出的巨型 UI 節點樹 JSON。

---

## 一、數據來源邊界與核心實測指標

| 指標維度 | 驗證數值 / 來源說明 |
| :--- | :--- |
| **數據來源** | **本機實測**（`local_measured`） |
| **證據參照（`evidence_ref`）** | Local stdio probe（`mcp_probe.probe_server`）：`npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **暴露工具數（`tool_count`）** | **2 個工具** |
| **原始 Schema 開銷（`raw_tokens`）** | **1,141 tokens/輪**（單工具平均 **570 tokens**） |
| **精簡後 Schema（`minified_tokens`）** | **541 tokens**（佔原始體積 **`47.4%`**，削減 `52.6%`） |
| **按需折疊後（`hardfence mcp-diet`）** | **387 tokens/輪**（較原始體積 **`-66.1%`**） |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas`（深層巢狀結構） |
| **Token 統一估算公式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **驗證邊界說明**：本文中的 `figma` 指標屬於**本機實測**，是在 macOS 工作站直接啟動 `figma-developer-mcp` 擷取真實 `tools/list` 回應後計算得出。

---

## 二、第一層拆帳：單兵效益有限 vs. 多工具棧「零邊際稅」

在實測擷取回來的 `figma.json` 中，僅有的 2 個工具體積構成如下：

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 保留比例 | 結構說明 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45.5%` | 巢狀 `nodes[]` 陣列項目含 8 個屬性（`nodeId`、`imageRef`、`gifRef`、`fileName`、`needsCropping`、`cropTransform` 二維變換矩陣、`requiresImageDimensions`、`filenameSuffix`）+ 正則驗證規則 + `draft-07` 中繼資料 |
| 2 | `get_figma_data` | **338** | **176** | `52.1%` | 僅 3 個參數（`fileKey`、`nodeId`、`depth`）；第一層極小，但第二層殺傷力極大 |

### 什麼時候該對 Figma 做第一層折疊？什麼時候沒必要？
- **單獨執行 Figma MCP 時沒必要折騰**：從 `1,141` 壓至 `387` 只省 `754` tokens/輪，省下的額度還不夠抵銷首次多一次探索呼叫的提示詞開銷，遠不如達芬奇、Unity 這類 30k–40k 大戶效益顯著。
- **混裝在多 MCP 創作／開發工作站時效益顯著**：在真實開發或動效交接中，Figma 往往與前端除錯、引擎工具並肩執行。在我們的 5 項常駐工作站實測基準中（`davinci-resolve` 37 / `39,780`、`libtv` 70 / `38,413`、`chrome-devtools` 33 / `9,165`、`editroom` 44 / `8,502`、`gbrain` 9 / `3,471`），**193 個工具合計已佔 99,331 tok/輪**（折疊後 **387 tok/輪，`-99.6%`**），再加上 `comfy-mcp`（**39 工具 ≈ 19,341 tok/輪**，v0.10.0 實探 `17,510` tok）或 [Unity MCP](../tools/unity.md)（`32,856` tok），前綴早已擁擠。此時將 Figma 併入 `mcp-diet` 共用同一套 `387`-token 微核心，等同 **以 0 邊際 Schema 成本把 Figma 掛進工作站**。

---

## 三、第二層成本拆解：`get_figma_data` 才是真正的上下文殺手

別被 `get_figma_data` 僅有 **338 tokens** 的溫和外表騙了。實查 `figma.json` 可以看到兩個直接引爆 **第二層（`tools/call`）回傳值** 的設計細節：

1. **Schema 明確「勸退」模型主動傳入 `depth` 參數**：
   `get_figma_data.inputSchema.properties.depth.description` 原文寫道：
   > `"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."`
   正因為工具描述要求模型「除非使用者明確要求，否則不要使用 `depth`」，只要使用者貼了一張整頁或複雜設計稿連結，AI 預設就會觸發 **無邊界遞迴走訪**。
2. **巢狀元件實例覆寫鏈（Instance Override Chains）**：
   `nodeId` 不只支援 `1234:5678`，還支援分號串接的深層實例覆寫路徑（例如 `I5666:180910;1:10515;1:10336`）。真實商業設計稿裡層層巢狀的 Auto Layout 容器、填色／描邊／陰影陣列、字體樣式與向量節點，單次回傳輕鬆達到數萬 Token，隨後在每一輪撰寫 React/CSS 或 Unity UI Toolkit 程式碼時持續於對話歷史中重播。

### 三步防爆實戰規範
1. **強制鎖定 URL `nodeId` + 顯式淺層 `depth`**：永遠不要只傳 `fileKey` 拉整份設計檔案；先用 `depth: 2` 摸清頁面骨架，再依子元件 `nodeId` 逐塊細讀。
2. **用 `Terse` 對 Figma 節點樹進行無損壓縮**：Figma JSON 中 `children`、`layout`、`fills`、`strokes`、`style` 等鍵名高度重複，**Terse** 的 `__terse_dict__` / `__terse_table__` 可在不遺失任何色碼與像素尺寸的前提下將回傳值壓小 **40%–80%+**。
3. **用 `hardfence` `16KB` 截斷當最後一道熔斷器**：若模型失手拉取整頁，[`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的 `16KB`（`16,384 B`）硬截斷護欄能防止單次回傳直接衝垮 200k 上下文視窗——代價是尾端節點會被截斷並提示改查局部 `nodeId`，不如 Terse 能無損保留全量樹。

---

## 四、6 套主流 MCP 省 Token 方案公平橫評

| 方案名稱 | 核心治理層級 | 支援用戶端與傳輸協定 | 對 Figma MCP 的實際價值 | 真實短板與前置門檻 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層：Schema | 僅 Anthropic API 與 Claude Code | 僅在掛載大量 MCP 時有折疊意義；**完全管不住 `get_figma_data` 大回傳** | 綁定 Claude 生態；無第二層 JSON 壓縮 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`，Apache-2.0） | 第一層 + 選用超長截斷 | 全用戶端（`stdio`、`streamable-http`、`sse`、OAuth） | 多工具站第一層省 `70%–97%` + **選用 `--shrinkfit`**（>20k 字元可恢復截斷） | 依賴 Rust/PyO3/napi-rs 原生編譯套件；無離線歷史會話剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第一層 + 安全隔離 | 全用戶端（`stdio`、`streamable-http`、`sse`） | 適合企業多工具棧 BM25 聚合與 TPA 投毒隔離 | 常駐 Go 守護程序與 Web UI 對單用 Figma 過重；不做第二層無損壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 工作區級實體隔離 | 全用戶端（`stdio`、`streamable-http`、`sse`） | 可把 Figma 劃進前端專屬 Workspace；**無法縮小 `get_figma_data` 回傳 JSON** | 需 Docker/Node.js + 資料庫；無單輪折疊與第二層壓縮；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`，MIT） | **第二層：回傳值** | 任意 `stdio` 用戶端（可串聯疊加） | **單用 Figma 時 ROI 最高**：對 `get_figma_data` 節點樹無損壓縮 **40%–80%+** | 不折疊第一層 Schema（單掛 Figma 僅 1,141 tok 時影響小，多工具棧需疊加折疊代理） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`，MIT，`v1.1.3`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | 任意 `stdio` MCP 用戶端 | 多工具棧內 **0 邊際稅**（共用 `387` tok/輪，單用 `-66.1%`）+ **`16KB` 防爆熔斷** + 會話帳單剖析 | **僅支援 `stdio`**（無 Web UI/HTTP/OAuth）；強制 **Python >=3.11**；`16KB` 硬截斷會裁掉超長節點尾端而非 Terse 無損壓縮 |

---

## 五、60 秒本地自測與情境選型建議

```bash
# 1. 排查你當前的工具棧裡，Figma 是小頭還是正被其他重型 MCP 拖垮
uvx hardfence mcp-audit

# 2. 追溯近 7 天會話：核實 Token 究竟燒在 get_figma_data 回傳值還是快取失效
uvx hardfence autopsy --days 7
```

| 你的 Figma MCP 實際情境 | 推薦選型組合 |
| :--- | :--- |
| **只掛 Figma 一個 MCP**（`1,141` tok），主做複雜元件切圖與程式碼還原 | **Terse**（無損壓縮第二層節點樹）+ 顯式傳入局部 `nodeId` 與 `depth` |
| **Figma + 前端／遊戲／動效全家桶**（`Chrome DevTools`、`Unity`、`AE`、`GitHub`） | **第一層折疊代理（`hardfence mcp-diet` / `mcp-compressor`）+ `Terse`** 串聯 |
| **零依賴本地 `stdio` 防止模型失手拉整份設計檔案** | **`hardfence`**（`16KB` 硬截斷護欄 + `token-autopsy` 帳單稽核） |
| **遠端 HTTP/SSE 設計閘道且需要超長回傳可恢復截斷** | **`Atlassian mcp-compressor --shrinkfit`** |

---

## 六、常見問題（FAQ）

### 1. 如果我本機只開一個 Figma MCP，還有必要套 `hardfence mcp-diet` 嗎？
單純為了省第一層 Schema 沒必要。把 `1,141` 壓到 `387` 每輪只省 `754` tokens，卻要多一次 `mcp_discover` 探索步驟。只有當你同時掛了 `unity`（`32,856`）、`chrome-devtools`（`9,165`）等大戶想共用 `387` tok/輪微核心，或者需要 `16KB` 硬熔斷防止爆倉時，才值得把 Figma 一併納入 `mcp-diet`。

### 2. 為何只有 2 個工具，`download_figma_images`（`803` tok）卻比 `get_figma_data`（`338` tok）大一倍多？
因為 `download_figma_images` 在 `nodes[]` 陣列裡巢狀定義了 8 個圖片匯出與裁切矩陣欄位（含 `cropTransform` 二維陣列與多條正則驗證規則），而 `get_figma_data` 的輸入參數只有 `fileKey`、`nodeId` 與 `depth` 三個欄位。

### 3. 既然 `get_figma_data` 的 Schema 只有 338 tokens，為何還原設計稿時上下文還是幾輪就滿？
因為其 `depth` 參數描述明確寫著「除非使用者要求否則不要使用」，加上 `nodeId` 支援 `I5666:180910;1:10515;1:10336` 這類多層實例覆寫路徑，模型在未限深的情況下一次呼叫就會把整塊畫板的樣式與節點樹 JSON 全部寫進對話歷史並輪輪重播。

### 4. 處理 Figma 的大體積回傳值，`Terse` 和 `hardfence` 該怎麼搭配？
如果需要**完整無損保留大型元件樹的每一個子節點與樣式屬性**，**Terse**（40%–80%+ 無損壓縮）是最佳拍檔；如果希望替所有本地 `stdio` 工具加上 **不可突破的 `16KB` 熔斷上限與離線 `token-autopsy` 複盤**，則使用 **`hardfence`**（或將兩者串聯）。

---

## 相關評測與導覽
- [50 個 MCP 工具實測總表（旗艦總集）](../roundups/50-mcp-token-benchmark.md)
- [影音與創意設計 MCP Token 橫評](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token 評測](../tools/unity.md)
- [After Effects MCP Token 評測](../tools/after-effects.md)
- [Blender MCP Token 評測](../tools/blender.md)
- [繁體中文基準總覽](../index.md)
