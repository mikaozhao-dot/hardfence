# Slack MCP（`korotovsky/slack-mcp-server`）Token 基準評測：5,744 Tokens/輪 Schema 稽核與 6 款最佳化方案對比

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [簡體中文](../../zh-CN/tools/slack.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

透過 `korotovsky/slack-mcp-server` 將程式開發或維運代理程式直接接入 Slack，可把對話紀錄轉化為可查詢的工程上下文：無需離開 Claude Code、Cursor、Codex CLI 或 Antigravity，就能分流故障討論串、檢查跨頻道未讀提及、解析使用者 ID 並發佈狀態更新。

在 **22 個工具**合計 **5,744 raw tokens/輪**的規模下，Slack MCP 相較於動輒 4 萬 Token 的 IDE 或智慧家庭伺服器看似溫和。然而一旦與 Jira、GitHub、Chrome DevTools 或 CRM 連接器共同掛載，這 5,744 個前置 Schema Token 仍會在每次冷啟動與快取失效時反覆計費——而且它的 **第二層（`tools/call`）** 訊息搜尋與附件負載能在三次呼叫內就撐爆上下文視窗。

---

## 數據來源與核心指標

| 指標項目 | 實查 / 擷取數值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **公開倉庫實查估算** | 未連接線上 Slack 工作區憑證，直接自公開原始碼定義擷取 |
| **評測目標倉庫** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524`（`pkg/server/server.go`） |
| **註冊工具數** | **22 個** | 頻道、對話、表情回應、使用者群組、已儲存項目、附件 |
| **原始 Schema 開銷（第 1 輪）** | **5,744 tok/輪** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **單工具平均體積** | **261 tok/工具** | 主要由參數級說明文本驅動，而非深層 JSON 巢狀結構 |
| **Schema 精簡後體積** | **3,693 tok/輪** | 經分層描述修剪降幅 **-35.7%** |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **降幅 93.3%**（`mcp_discover` + `mcp_invoke` 微核心） |
| **膨脹診斷標籤** | `Verbose prose` | `inputSchema` 佔 `4,224` tok（高達全量 **73.5%**） |

---

## 第一層解剖：為何 `korotovsky/slack-mcp-server` 會消耗 5,744 Token？

不同於透過 15 層 JSON 巢狀結構或數十個列舉清單而膨脹的企業級 OpenAPI 生成伺服器，`korotovsky/slack-mcp-server` 擁有 **0 個列舉**、**0 個 `anyOf` 聯集**、**0 個 MCP `annotations`**，且橫跨 **78 個總屬性**的最大 `inputSchema` 深度僅為 **3**（附帶 24 個 `default` 預設值）。

相對地，Slack MCP 的第一層成本幾乎全數來自 **`inputSchema` 內部的參數級教學散文**：

- 頂層工具 `description` 欄位合計僅 **1,110 tokens**（單工具約 50 tokens），整體相當精鍊。
- `inputSchema` 內部的參數說明將 Schema 區塊推高至 **4,224 tokens（佔整座伺服器的 73.5%）**。
- 光是 `conversations_search_messages` 單一工具，就在 12 個篩選參數（`search_query`、`filter_in_channel`、`filter_in_im_or_mpim`、`filter_users_with`、`filter_users_from`、`filter_date_before`、`filter_date_after`、`filter_date_on`、`filter_date_during`、`filter_threads_only`、`cursor` 與 `limit`）內嵌了 **1,920 個字元的 Schema 描述文本**，直接在定義裡教導模型頻道前綴（`#general`）、私訊解析與 `YYYY-MM-DD` 日期語法。

### `korotovsky/slack-mcp-server` 體積最重的 Top 5 工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 驅動因素 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 個搜尋／篩選屬性，附帶 1,920 字元語法範例 |
| 2 | `conversations_unreads` | **414** | 257 | 多頻道聚合篩選器（`include_messages`、`max_channels`、`max_messages_per_channel`） |
| 3 | `conversations_add_message` | **402** | 234 | 頻道／討論串定位、`payload` 與 `content_type` Markdown／純文字規則 |
| 4 | `conversations_replies` | **390** | 246 | 討論串時間戳記 `thread_ts`、`cursor` 與範圍分頁語意 |
| 5 | `channels_list` | **371** | 198 | `channel_types` 逗號分隔字串格式與排序／游標規則 |

觀察靜態 Schema 精簡僅透過壓縮參數描述將 `5,744 → 3,693` tokens（`-35.7%`），而透過 `hardfence mcp-diet` 延遲折疊則能將常駐的第 1 輪開銷降至 **387 tokens（-93.3%）**。

---

## 第二層風險：Slack 在工作階段中段真正消耗上下文的來源

雖然單看 5,744 tokens 尚屬可控，但由於聊天紀錄冗長、重複性高且常缺乏限制，Slack 對話會製造嚴重的 **第二層（`tools/call`）回應膨脹**：

1. **多頻道未讀全掃（`conversations_unreads`）**：當在活躍公司工作區開啟 `include_messages` 且將 `max_channels` 與 `max_messages_per_channel` 設得過高時，單次呼叫就會回傳巢狀訊息物件陣列，夾帶重複的 `user_id`、`username`、`channel`、`ts`、`thread_ts` 與 Block Kit 中繼資料。
2. **討論串與歷史傾印（`conversations_search_messages`、`conversations_history`、`conversations_replies`）**：事故頻道與 CI 告警機器人常輸出冗長 JSON 附件、堆疊追蹤與多段落回覆。每一筆 `tools/call` 輸出都會留在對話紀錄中，並在後續每輪重播直到壓縮觸發。
3. **無上限的附件讀取（`attachment_get_data`）**：檢視擷取出的 Schema 可知，`attachment_get_data` 在 `inputSchema` 中**未暴露任何分頁或位元組／大小上限參數**——這意味著透過附件 ID 擷取大型日誌檔或 CSV 片段時，數十 KB 的資料會直接傾印進模型上下文。

### Slack 實務防膨脹檢查清單

- **緊縮搜尋範圍**：呼叫 `conversations_search_messages` 與 `conversations_history` 時，務必結合 `filter_in_channel`、`filter_date_after` 與較小的 `limit`（例如 `10`–`20`），僅在必要時透過 `cursor` 翻頁。
- **限制 `conversations_unreads`**：初步分流時維持 `include_messages=false`，或傳入嚴格的 `max_channels` 與 `max_messages_per_channel` 上限。
- **保護附件讀取**：避免在未知檔案大小的情況下盲目呼叫 `attachment_get_data`，並透過代理護欄或第二層序列化器強制套用 `16KB` 回應上限。

---

## 6 套 MCP 省 Token 方案對比

無論 Slack MCP 是與重型工程伺服器並行掛載（在 **193 個工具 = 99,331 tok/輪**的 5 伺服器工作站基準上，折疊能將前置 Schema 降至 **387 tok/輪**，降幅達 **99.6%**），還是與 CRM／工作區橋接工具搭配，這六款真實方案分別治理不同層級的成本：

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層：Schema | 僅限 Anthropic API 與 Claude Code | 初始省約 **85%** | 伺服器端內建（`defer_loading: true`），0 代理 | 零額外本機程序與原生 Prompt 快取前綴穩定度 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema + 選用上限 | Claude Code、Cursor、Codex、Antigravity | 初始省 **70%–97%** | Rust 核心 + Python / TS / Rust CLI | 支援 `stdio`、Streamable HTTP、SSE、OAuth 與 `--shrinkfit`（>20k 字元） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 本機常駐服務 + Web UI | 工具投毒攻擊（TPA）隔離與 SARIF 安全掃描 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker + 資料庫 + Web GUI | 視覺化工作區分隔（例如通訊 vs. 正式資料庫） |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | **40%–80%+**（GitHub API JSON 實測 **59.1%**） | Python `terse-mcp` 透明代理 | 對訊息陣列進行無損 `__terse_dict__`/`__terse_table__` 壓縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | 第一層 + `16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | Slack 省 **93.3%**（5,744 → **387** tok/輪） | 純 Python 3.11+ 標準函式庫，0 外部依賴 | `<0.2ms` BM25 折疊、`16KB` 回應護欄與離線工作階段鑑識 |

### 方案拆解與客觀取捨說明

1. **Anthropic Tool Search（`defer_loading`）**：為非核心 MCP 工具標記 `defer_loading: true`，讓 Claude 依需求載入 Slack 搜尋或使用者群組 Schema。*取捨：* 僅限 Anthropic API 與 Claude Code；無法帶往 Cursor、Codex CLI 或 Antigravity，且不壓縮第二層 Slack 訊息陣列。
2. **Atlassian Labs `mcp-compressor`**：將 `korotovsky/slack-mcp-server` 封裝於 `get_tool_schema` + `invoke_tool` 後方，具備可調壓縮率並在 `conversations_search_messages` 超過 20,000 字元時提供選用 `--shrinkfit` 恢復機制。*取捨：* 依賴編譯式原生 Rust/PyO3/napi-rs 套件，且缺乏離線工作階段帳單剖析。
3. **`mcpproxy-go`**：執行帶有 BM25 探索與 **TPA 隔離**的 Go 背景常駐服務——當你將 Slack 與未受信任的社群 MCP 伺服器搭配，並擔憂訊息或文件字串注入時相當實用。*取捨：* 對個人開發者而言常駐服務生命週期偏重，且無第二層 JSON 無損壓縮。
4. **MetaMCP**：讓團隊透過 Web GUI 命名空間將 `"Comms & Support"`（Slack、Gmail、HubSpot）與 `"Code & Infra"` 實體隔離。*取捨：* 需維護 Docker/Node.js + 資料庫容器，且在啟用中的工作區內**不會**逐輪自動執行 BM25 折疊。
5. **Terse**：直擊 Slack 的 **第二層**痛點——透過 `__terse_table__` 無損去重 `conversations_search_messages` 與 `conversations_replies` JSON 負載中重複的 `channel`、`user`、`ts` 與 `text` 鍵名，不遺漏任何字元。*取捨：* 除非疊加於第一層折疊代理後方，否則會完整保留這 5,744 個第一層 Schema Tokens。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：採用純 Python 標準函式庫 BM25（`<0.2ms`）將 Slack 的 22 個工具從 **5,744 → 387 tokens/輪（-93.3%）**，將失控的 `attachment_get_data` 或未讀傾印限制在 `16KB`（`16,384` 位元組）並附帶分頁提示，並透過 `token-autopsy` 診斷歷史快取雪崩。*誠實的架構短板：* 目前僅支援 `stdio`（無 Web GUI，也無遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 **Python 3.11+**，且強制執行硬性 `>16KB` 截斷上限而非 Terse 式的無損結構化序列化。

---

## 60 秒自我稽核與 Slack 實戰手冊

在加入中介軟體前，先量測你實際的 MCP 體積佔用：

```bash
# 1. 離線檢視所有本機 stdio 伺服器的前置 tools/list Schema 權重
uvx hardfence mcp-audit

# 2. 檢查最近 7 天的代理對話紀錄，辨識快取崩潰與大型工具回應
uvx hardfence autopsy --days 7
```

- **若 Slack 是你唯一的 MCP 伺服器**（`5,744` tok/輪），且主要消耗來自反覆的多頻道討論串傾印，請優先搭配 **Terse** 與嚴格的 `limit`/`filter_date_after` 參數。
- **若 Slack 與 Notion、HubSpot、Salesforce 或 Chrome DevTools 並存**，請將整個堆疊折疊進 **`hardfence mcp-diet`**（或 **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**），並保持 `16KB` 截斷啟用，以免單次 `attachment_get_data` 呼叫拖垮整個工作階段。

---

## 常見問題解答（FAQ）

### 1. 僅就 Slack MCP 而言，5,744 Token 值得折疊嗎？
若 Slack 是唯一掛載在短暫 5 輪對話中的伺服器，5,744 tokens 尚屬溫和。但在多伺服器堆疊中——例如與 [飛書 / Lark MCP](./feishu-lark.md)（`14,153` tok）、[Gmail MCP](./gmail.md)（`14,167` tok）或 [HubSpot MCP](./hubspot.md)（`11,753` tok）併行時——將 Slack 折疊進共用的 `387`-token `mcp-diet` 微核心能以 `<0.2ms` BM25 查詢延遲每輪穩定移除 5,357 tokens 的常駐前綴開銷。

### 2. 為何 `conversations_search_messages` 沒有任何列舉卻達到 821 Token？
因為 `korotovsky/slack-mcp-server` 在其 12 個篩選屬性（`filter_in_channel`、`filter_date_during`、`filter_users_with` 等）內部嵌了 1,920 字元的內聯語法範例。分層精簡可將其從 `821` 壓減至 `464` tokens，而延遲折疊則在代理程式實際查詢 Slack 前完全隱藏該定義。

### 3. 為何 `attachment_get_data` 會有撐爆上下文的風險？
從公開倉庫擷取出的 `attachment_get_data` Schema 中未包含任何 `limit`、`offset` 或 `max_bytes` 參數。對大型已上傳除錯日誌或匯出檔呼叫它時，會直接把原始負載倒進訊息紀錄，並在之後每一輪對話反覆重播。

### 4. 我可以在 Slack 上同時結合 `hardfence mcp-diet` 與 `Terse` 嗎？
可以。將 `Terse` 疊加於 `mcp-diet`（或 `mcp-compressor`）之下封裝 `korotovsky/slack-mcp-server`，既能將第一層 Schema 壓至 `387` tokens/輪，又能在 `16KB` 以內無損壓縮重複的 `conversations_history` 與 `conversations_replies` JSON 陣列。

---

## 相關評測與延伸閱讀

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- 同類別通訊與 CRM 基準評測：[飛書 / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
