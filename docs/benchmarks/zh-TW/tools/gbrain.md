# GBrain MCP Token 基準評測：3,471 Raw Tokens、`parameters` Schema 結構拆解與 5 項常駐基準對照

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [簡體中文](../../zh-CN/tools/gbrain.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

GBrain MCP 在多伺服器協同的 AI 工作站中扮演「持久性專案知識庫與跨工作階段記憶層」角色。單就帳面來看，它的介面相當克制：僅 **9 個工具**合計 **3,471 tokens/輪**。然而在真實生產堆疊裡，GBrain 極少單獨運行——它常駐掛載於剪輯工具、瀏覽器檢查器與時間軸輔助工具旁，共同構成 **193 個工具 = 99,331 tokens/輪** 的工作站常駐基準，而 `hardfence mcp-diet` 可將這整套基準折疊至 **387 tokens/輪（-99.6%）**。

---

## 數據來源與基準指標

| 指標項目 | 本機實測數值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | Antigravity 工作站本機 MCP 快取（共 9 份快取工具 JSON 定義） |
| **註冊工具數** | **9 個** | `context_pack`、`correct`、`delta`、`entity`、`forget`、`recall`、`remember`、`request_tools`、`synthesize` |
| **原始 Schema 體積（第一層）** | **3,471 tokens / 輪** | 單工具平均 **386 tokens** |
| **Schema 精簡後體積** | **3,095 tokens / 輪** | 僅透過 Schema 靜態精簡只能降低 **-10.8%** |
| **折疊後開銷（`mcp-diet`）** | **387 tokens / 輪** | 第一層降幅 **88.9%**（併入 5 伺服器堆疊總降幅 **-99.6%**） |
| **主要膨脹標籤** | `Deep schemas` | **85.4%**（`2,963` tok）位於結構化 `parameters` Schema 內 |

### 在不可變 5 伺服器工作站基準中的位置

由於知識庫伺服器會在每一次寫程式、撰稿與剪輯工作階段保持常駐，GBrain 的 Schema 會與更重型的工作站橋接工具一同永久停留在第 1 輪系統前綴中：

| MCP 伺服器 | 在工作站堆疊中的職責 | 工具數 | 每輪原始 Schema 開銷 | 單工具平均體積 |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | NLE 時間軸、調色、媒體池與交付輸出 | 37 | 39,780 | 1,075 |
| `libtv` | 生成式影音／圖像畫布與分鏡腳本 | 70 | 38,413 | 549 |
| `chrome-devtools` | 瀏覽器檢查與發佈後台驗證 | 33 | 9,165 | 278 |
| `editroom` | 時間軸剪輯組裝與音訊／字幕輔助 | 44 | 8,502 | 193 |
| `gbrain` | 專案知識庫與腳本記憶檢索 | 9 | 3,471 | 386 |
| **5 項小計（活躍常駐伺服器）** | **不可變常駐工作站基準** | **193** | **99,331** | **515** |

將這 5 座伺服器全部納入 `hardfence mcp-diet` 後，合計 193 個工具的目錄會從 **99,331** 收斂至 **387 tokens/輪（-99.6%）**。

---

## 第一層 Schema 診斷：為何靜態精簡幾乎削不動 GBrain？

逐一檢視全部 9 個 GBrain 工具的原始 JSON 定義，可發現兩項結構特性使 GBrain 截然不同於 [Obsidian MCP](../tools/obsidian.md) 這類冗長散文型伺服器：

1. **極簡說明文本，高密度 `parameters` 鍵（佔 85.4% Schema 負載）**：不同於將參數 Schema 放在 `inputSchema` 的標準 MCP 伺服器，GBrain 的工作站快取採用 `parameters` 鍵（在 `3,471` 中佔 **`2,963` tokens**，即 **85.4%**），而全部 9 個工具的頂層 `description` 字串合計僅 **369 tokens**（單工具約 41 tokens）。整個目錄的 Schema 達到**巢狀深度 7**，並帶有 **12 組列舉區塊（45 個列舉值）**。正因原本就幾乎沒有冗餘散文可刪，正規化與靜態精簡僅能移除 **-10.8%**（`3,471 → 3,095` tokens）——使得延遲代理折疊（`3,471 → 387`，**88.9%**）成為唯一有效的第一層減重手段。
2. **內建 `request_tools` 漸進式揭露**：GBrain 本身暴露了專屬的 `request_tools` 工具（`142` tokens），接受 `{tools: [...]}` 或 `{surface}` 依需求擴展至 9 個核心記憶動詞之外的功能。就連一個僅 9 個工具的知識引擎也認同：第一輪就暴露所有專業介面會傷害上下文效率與選取精準度。

### GBrain MCP 體積最重的 Top 5 工具

| 工具名稱 | 原始 Token | 精簡後 Token（正規化） | 主要 Schema 驅動因素 |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | 深層巢狀實體／主張寫入參數與型別／範圍列舉 |
| `context_pack` | **632** | 576 | 多槽位檢索控制項（實體預算、未結線索、熱門事實） |
| `recall` | **613** | 587 | 查詢模式、時間／實體篩選條件與結構化列舉選擇器 |
| `correct` | **474** | 435 | 修訂目標參照、取代主張物件與信心度欄位 |
| `delta` | **337** | 310 | 游標／時間戳記差異邊界與變更類型參數 |

*（其餘四個工具——`entity` `258`、`forget` `155`、`request_tools` `142` 與 `synthesize` `124`——構成 `3,471`-token 體積的剩餘部分。）*

---

## 第二層回應膨脹風險（`tools/call`）

對於 9 個工具的記憶伺服器而言，在多輪研究或編輯工作階段中，第二層執行時期回應的消耗往往很快就會超過 `3,471`-token 的 Schema：

- **`context_pack` 實體卡爆炸**：在工作階段初期呼叫 `context_pack` 可能一口氣將多張實體卡片、未結線索與熱門事實打包進單一高密度 JSON/Markdown 負載，並在後續每一輪反覆重播。
- **未設範圍的 `recall` 掃描**：缺乏精確實體 ID 或主題過濾條件的寬泛 `recall` 查詢，會拉回橫跨數十次過去工作階段的冗餘片段。
- **多頁 `synthesize` 輸出**：`synthesize` 彙整跨頁面引用的知識摘要，在拉取長專案歷史時輕易突破 `8KB–20KB`。

**第二層實務緩解措施：** 在進行寬泛的 `context_pack` 或 `synthesize` 掃描前，先使用 `entity` 或游標受限的 `delta` 查詢；保持 `hardfence mcp-diet` 的確定性 `>16KB` 截斷護欄作為硬性安全上限；並避免在早先實體卡已駐留於活躍對話紀錄時重複呼叫 `recall`。

---

## 6 套 MCP 省 Token 方案對比

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Anthropic API 與 Claude Code | 初始減少約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 零中介層；原生整合 Prompt 快取 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始減少 **70–97%** | Rust 核心；Python / TS / Rust 套件 + CLI | 成熟壓縮模式 + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 本機常駐服務 + Web UI | 工具投毒攻擊（TPA）隔離與 SARIF 掃描 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Docker / Node.js 閘道 + 後端資料庫 + Web GUI | 視覺化工作區邊界（例如影音 vs. 寫碼） |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | 冗長 JSON 輸出省 **40–80%+** | Python `terse-mcp` 透明 `stdio` 代理 | 無損 `__terse_dict__` / `__terse_table__` 序列化 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | GBrain 省 **88.9%**（`3,471 → 387`）；5 伺服器棧省 **99.6%** | 純 Python 3.11+ 標準函式庫，0 外部依賴 | 零依賴 `<0.2ms` BM25 折疊 + `token-autopsy` 鑑識 |

### GBrain 與多伺服器堆疊的選型取捨評估

- **Anthropic Tool Search（`defer_loading`）**：若你僅在 Claude Code 或 Anthropic Messages API 中運行 GBrain 並希望零本機程序，這是理想選擇；但 `defer_loading` 無法帶往 Cursor、Codex CLI 或 Antigravity，也不提供第二層回應保護。
- **Atlassian Labs `mcp-compressor`**：當你將 GBrain 等本機 `stdio` 伺服器與遠端 Streamable HTTP/OAuth 閘道（如 [Confluence MCP](../tools/confluence.md)）混搭時是強力的跨用戶端選擇；其選用旗標 `--shrinkfit` 也會截斷超過 20,000 字元的回應，但缺乏離線工作階段帳單剖析能力。
- **`mcpproxy-go`**：若你的 GBrain 堆疊與未受信任的社群 MCP 伺服器共存，且需要 TPA 隔離與執行審批閘門，Go 背景常駐服務的投入便相當值得。
- **MetaMCP**：適合透過 Web GUI 將 GBrain 的知識工作區與大型寫碼或基礎設施伺服器隔開，但在啟用中的工作區內並不會逐輪自動執行 BM25 折疊。
- **Terse**：對 GBrain 而言屬於互補而非單獨解方——Terse 會完整保留全部 `3,471`（或全堆疊 `99,331`）個第一層 Schema Tokens，因此僅建議在 `recall` 或 `context_pack` 產生大量重複 JSON 陣列時疊加於第一層折疊代理後方。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：零外部依賴地將 GBrain 與共掛的工作站伺服器壓低至 **387 tokens/輪**。**誠實的架構短板**：`mcp-diet` 目前僅支援 `stdio`（無 Web GUI，不支援 Streamable HTTP 或 OAuth 代理）、硬性要求 **Python 3.11+**，且強制執行硬性 `>16KB` 截斷護欄而非 Terse 式的無損結構化序列化。

---

## 60 秒 CLI 自我稽核與決策指南

在你的環境中量測 GBrain 與相鄰伺服器實際消耗了多少第 1 輪預算（唯讀、零網路呼叫）：

```bash
uvx hardfence mcp-audit
```

接著檢視歷史工作階段紀錄，確認究竟是第 1 輪 Schema 前綴還是多頁 `synthesize` / `context_pack` 回應推高了你的 Token 花費：

```bash
uvx hardfence autopsy --days 7
```

- **若 GBrain 單獨運行（`9` 個工具、`3,471` tok/輪）**：單靠折疊就能節省 **88.9%**（每輪 `3,084` tokens），在高輪次或重度子代理管線中相當划算，不過仍須同步修剪 `synthesize` 負載大小。
- **若完整 5 伺服器堆疊共同運行（`193` 個工具 = `99,331` tok/輪）**：請立即透過 `mcp-diet`（`387` tok/輪，**-99.6%**）、`mcp-compressor` 或 `defer_loading` 折疊整個 `.mcp.json` 堆疊——每輪立省將近十萬個冷啟動 Token。

---

## 常見問題解答（FAQ）

### 1. GBrain MCP 只有 9 個工具（3,471 tokens），值得折疊嗎？
若完全單獨執行，3,471 tokens 屬於中等規模；但跨這 9 個工具計算，單工具平均高達 **386 tokens**，已超過 [Obsidian MCP](../tools/obsidian.md)（181 tok/工具）的兩倍。更重要的是，它本就設計為與更大型伺服器並肩作戰的常駐記憶夥伴（5 伺服器工作站基準合計 **193 個工具 = 99,331 tokens/輪**），將其折疊進共用的 **387-token** `mcp-diet` 微核心（全堆疊降幅 **-99.6%**）能以零額外開銷消除 100% 的邊際第 1 輪成本。

### 2. 為何 Schema 靜態精簡只能將 GBrain 減少 10.8%（3,471 → 3,095）？
在全部 9 個工具（總計 `3,471` tokens）中，描述本身已經極精簡（總計僅 `369` tokens），而 **85.4%（`3,471` 中的 `2,963` tokens）** 位於 `remember`、`context_pack` 與 `recall` 的結構化 `parameters` 樹狀結構與 12 組列舉定義內。移除註解與空白無法刪除必填參數結構——唯有延遲探索（`mcp-diet`、`mcp-compressor` 或 `defer_loading`）能將閒置 Schema 成本壓至 `387` tokens/輪。

### 3. GBrain 內建的 `request_tools` 能否取代折疊代理？
`request_tools` 解決的是在擴展至 9 個核心工具之外時 GBrain *內部*的漸進式揭露，但全部 9 個核心 Schema（`3,471` tokens）仍會在第 1 輪載入，且 `request_tools` 無法折疊同機掛載的其他伺服器，例如 [Notion MCP](../tools/notion.md)（`23,921` tok）或 DaVinci Resolve（`39,780` tok）。外部代理才能統一處理跨伺服器的折疊。

### 4. 如何防止 `context_pack` 與 `synthesize` 在工作階段中段灌爆上下文？
在要求完整的 `context_pack` 組合之前，先用 `delta` 或單一 `entity` 查詢限縮範圍，並保持 `hardfence mcp-diet` 的 `16KB` 回應上限開啟，讓過大的多頁 `synthesize` 輸出乾淨截斷，避免污染後續對話輪次。

---

## 相關評測與導覽

- **旗艦實測總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類綜合評比**：[資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- **同類別知識庫評測**：[Obsidian MCP](../tools/obsidian.md) · [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md)
- **總目錄**：[繁體中文基準總覽](../index.md)
