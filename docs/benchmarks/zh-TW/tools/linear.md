**語言：** [English](../../en/tools/linear.md) | [簡體中文](../../zh-CN/tools/linear.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Linear MCP Token 消耗實測：為什麼 198 個工具每輪吞掉 77,477 Token，如何直降 99.5%？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、局限與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本機實測數據皆可使用 `uvx hardfence mcp-audit` 離線複現。

把 AI 程式設計代理（Claude Code、Cursor、Codex CLI 或 Antigravity）直接接入 Linear，確實能讓需求拆解、Issue 分派、迭代排程與研發文件更新形成閉環。但只要在真實工程中掛載社群常用的 `@tacticlaunch/mcp-linear`，多數團隊在第一天就會撞上兩道硬牆：**還沒發出任何指令，每輪對話光是 `tools/list` 靜態 Schema 就先燒掉 77,477 Token**；同時 `198` 個工具直接突破 Cursor 的 `40` 工具上限與 OpenAI/VS Code 的 `128` 函式上限，導致工具被截斷或無法載入。

---

## 數據來源邊界與實測總覽

- **數據來源邊界**：**`本機實測`**（`local_measured`）
- **核驗依據（`evidence_ref`）**：本機 stdio 探針（`mcp_probe.probe_server`）：`LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **確定性 Token 測算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（全矩陣統一採行）
- **Server 版本差異提示**：本次本機實測對象為 `@tacticlaunch/mcp-linear`（`198` 個工具）；社群輕量化替代方案 [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) 僅暴露 `5` 個基礎工具，而 Linear 官方託管服務則部署於遠端 HTTP 端點 `https://mcp.linear.app/mcp`。

| 實測指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **198** 個 | 超出 Cursor `40` 上限 4.95 倍，超出 OpenAI/VS Code `128` 上限 1.55 倍 |
| **原始 Schema 體積（`raw_tokens`）** | **77,477** tok/輪 | `583,744` 位元組原始 JSON 定義在首輪即注入系統前綴 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **391** tok/個 | 體積大宗並非文字說明，而是回傳體 Schema 定義 |
| **精簡後體積（`minified_tokens`）** | **29,473** tok/輪 | 經 `minify_tool_schema()` 剝離中繼資料降幅 `-62.0%`，但仍暴露 198 個工具 |
| **摺疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 透過 `hardfence mcp-diet` 摺疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-99.5%** | 從 `77,477` 降至 `387` tok/輪 |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 僅 `outputSchema` 一項即佔原始體積 `50.3%` |

放在工作站多服務基準下檢視更直觀：我們基準工作站上日常常駐的 5 個 MCP Server（`davinci-resolve` 37 工具 / 39,780 tok、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471）**合計 193 個工具 = 99,331 tok/輪**（經 `mcp-diet` 摺疊後 `387` tok/輪，`-99.6%`）。單獨一個 `@tacticlaunch/mcp-linear` 的體積，就相當於這整套五服務工作站底盤的 **78%**，更是本機單獨實測 `comfy-mcp`（`39` 個工具 ≈ `19,341` tok/輪）的 **4 倍**。

---

## 為什麼 Linear MCP 每輪燒掉 77,477 Token？兩層成本拆解

### 第一層：`tools/list` 冷啟動 Schema 膨脹與中繼資料冗餘

逐欄位拆解 `@tacticlaunch/mcp-linear` 的原始 `tools/list` 快照，會發現它與常見的「長篇 Prompt 說明書型」MCP 截然不同：全部 `198` 個工具的 `description` 文字合計僅有 **2,749 Token**（平均每個工具僅約 14 Token）。真正撐爆 `77,477` Token 的是三大結構性開銷：

1. **`198/198` 全量工具附帶 `outputSchema`（`38,938` Token，佔比 `50.3%`）**：每個工具都附帶了詳盡的回傳值 JSON Schema 結構描述，而大型模型在發起呼叫時核心依賴的是 `inputSchema` 傳參契約。
2. **`198/198` 全量工具重複 `annotations`（`5,435` Token，佔比 `7.0%`）**：每個工具重複攜帶 `readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint` 四個布林標註。僅 `outputSchema` + `annotations` 兩項就吞掉了 **44,373 Token（`57.3%`）**。
3. **跨 19+ 業務域的工具蔓延（Tool Sprawl）**：目錄涵蓋 `Issue`（33 個）、`Project`（18 個）、`Customer`（14 個）、`Document`（13 個）、`Initiative`（13 個）、`Team`（12 個）、`OAuth`（10 個，含 `linear_createManagedOAuthApplication` 與密鑰輪換介面）、`Cycle`（7 個）、`Webhook`（6 個）、`Roadmap`（5 個）等全量管理面。日常開發通常只用到 4～6 個 Issue/評論工具，卻被迫每輪背負客戶分級與 OAuth 應用管理 Schema。

#### `@tacticlaunch/mcp-linear` 最重的前 5 個工具（Top Heavy Tools）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2,098** | **731** | `7,305` 位元組 Schema 內嵌 7 組並列 `dates` 過濾維度（`due`、`created`、`updated`、`started`、`completed`、`autoClosed`、`triaged`），每組重複 `{after, before, on}` 子結構 |
| 2 | `linear_updateDocument` | **1,134** | **455** | 完整 `outputSchema` 鏡像 + 文件關聯欄位與內文更新參數 |
| 3 | `linear_createManagedOAuthApplication` | **1,016** | **556** | 託管 OAuth 權限域陣列、回呼網址驗證與完整回傳契約 |
| 4 | `linear_createDocument` | **971** | **380** | 專案/倡議/團隊多型綁定參數 + 文件 `outputSchema` |
| 5 | `linear_getDocuments` | **920** | **301** | 分頁游標、多條件過濾與列表 `outputSchema` |

許多人誤以為開啟 Prompt Caching 就能無視這 7.7 萬 Token。但在日常研發中，切換分支、執行單元測試等待超過 5 分鐘快取 TTL、啟動並行子代理（每次冷啟動都重寫 77k 前綴），或長對話觸發自動壓縮（Compaction），都會瞬間使前綴快取失效並觸發高昂的 Cache Write 計費；更致命的是 `198` 個工具在注意力視窗內的互相干擾與用戶端 `40/128` 工具數硬性限制。

### 第二層：`tools/call` 回傳體雪球效應

一旦模型開始檢索 Issue 或文件，**第二層成本**立即浮現。未收斂查詢條件的 `linear_searchIssues`、`linear_getIssues`、`linear_getProjectIssues` 或 `linear_getDocuments` 會直接回傳 GraphQL 映射出的完整 JSON 陣列——包含長篇 Markdown 內文、關聯人員物件、狀態流轉中繼資料、標籤列表與評論歷史。只要寫入上下文，後續每一輪修改程式碼都會把這幾萬 Token 反覆重播到對話尾端。

---

## 6 套主流 MCP 省 Token 方案公平對比

選型時不能只看「摺疊率」，還要結合你的用戶端（Claude Code / Cursor / Codex CLI）、傳輸協定（本機 `stdio` 還是託管 HTTP）以及是否受困於大型 JSON 回傳體：

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 運作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本機程序）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端按需透過 `tool_search_tool_regex_20251119` / `bm25_20251119` 展開 | 初始降約 **~85%** | **生態綁定 Anthropic/Claude Code**，無法用於 Cursor / Codex CLI；不壓縮 Layer 2 回傳 JSON |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | 封裝為 `get_tool_schema` + `invoke_tool`，多檔壓縮 + 可選 `--shrinkfit`（>20,000 字元） | 初始省 **70%–97%** | 含原生 Rust/PyO3 編譯依賴；不含離線非 MCP 工作階段帳單鑑識與快取崩潰診斷 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 編譯型 Go 單一二進位檔（+ 內嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本機 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ 工具投毒（TPA）隔離與 SARIF 掃描 | BM25 大幅降維，繞過 40/128 上限 | 需常駐 Go 守護程式與審批流程，個人輕量設定偏重；不做 Layer 2 無損 JSON 壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 實體隔離與單工具開關 | 取決於人工拆分與開關粒度 | 依賴 Docker/資料庫堆疊；**工作區內部不做單輪自動 BM25 摺疊**；上游 README 提示維護節奏放緩 |
| **Terse** | **第二層：回傳體** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`，往返驗證）+ 跨呼叫增量 | GitHub API 省 **59.1%**；冗長 JSON 省 **40%–80%+** | **不摺疊第一層 Schema**，單獨使用無法消除 Linear 198 個工具的 `77,477` Token 起跳負擔 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/輪），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截斷護欄 + `token-autopsy` | Linear 實測 `77,477 -> 387`（**-99.5%**）；5 服務工作站 **-99.6%** | **僅支援 `stdio`**（無 Web GUI、無遠端 HTTP/OAuth 代理，不支援 `mcp.linear.app/mcp`）；強制 **Python >=3.11**；超 `16KB` 硬截斷而非 Terse 無損編碼 |

### 什麼時候該選替代方案而非 `hardfence`？

- **如果你接入的是 Linear 官方託管 HTTP 端點（`https://mcp.linear.app/mcp`）且走 OAuth 驗證**：`hardfence` 目前僅支援本機 `stdio` 程序啟動，無法代理遠端 HTTP/OAuth；此時應直接選用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（若僅用 Claude Code 則可直接開啟 `defer_loading`）。
- **如果你頻繁批次擷取數十筆 Issue 內文且不能接受 `16KB` 截斷**：建議在 Layer 1 摺疊代理之下疊加 **Terse**，對重複 JSON 鍵名執行無損壓縮。

---

## 60 秒本機自測與選型落地建議

無需猜測組態到底消耗多少上下文，先用離線唯讀指令算清實帳：

```bash
# 1. 唯讀掃描本機 stdio MCP 的 tools/list 開銷（0 聯網）
uvx hardfence mcp-audit

# 2. 剖析過去 7 天工作階段帳單中「冷啟動 Schema vs 回傳體重播 vs 快取失效」的真實佔比
uvx hardfence autopsy --days 7
```

**Linear 場景快速選型：**
1. **只做基礎查詢/建立/評論 Issue**：可評估換用僅 `5` 個工具的 `jerhadf/linear-mcp-server`，或透過 **MetaMCP** 單獨關閉 OAuth、Customer、Initiative 等管理類工具。
2. **在 Cursor（40 上限）或 OpenAI/VS Code（128 上限）中執行全量 `@tacticlaunch/mcp-linear`**：必須經由 **`hardfence mcp-diet`**、**`mcpproxy-go`** 或 **`mcp-compressor`** 摺疊，將 `198` 個工具收斂為 `2–5` 個探索/呼叫介面（`mcp-diet` 下固定 `387` tok/輪，降幅 `-99.5%`）。
3. **使用官方遠端 HTTP/OAuth**：選用 **`mcp-compressor`**、**`mcpproxy-go`** 或 Claude 原生 `defer_loading`。

---

## 常見問答（FAQ）

### 1. 為什麼 Linear MCP 在 Cursor 和 VS Code 中經常報錯或工具列表被截斷？
`@tacticlaunch/mcp-linear` 一次性暴露了 `198` 個工具，遠超過 Cursor 的 `40` 工具上限與 OpenAI/VS Code 的 `128` 工具上限。接入任何基於 BM25 按需探索的摺疊代理（如 `hardfence mcp-diet`、`mcpproxy-go` 或 `mcp-compressor`）後，用戶端只會看到 `2–5` 個代理元工具，即可徹底繞過上限。

### 2. 為什麼精簡描述後還有近 3 萬 Token，而原始體積更高達 77,477？
實測拆解顯示，`@tacticlaunch/mcp-linear` 的文字描述僅佔 `2,749` Token；真正佔大宗的是 `198/198` 工具全量攜帶的 `outputSchema`（`38,938` Token，佔 `50.3%`）與 `annotations`（`5,435` Token，佔 `7.0%`）。`minify_tool_schema()` 能剝離這部分冗餘降至 `29,473` Token（`-62.0%`），但仍留存 `198` 個輸入參數定義；只有摺疊為 `mcp_discover` + `mcp_invoke`（`387` Token）才能實現 `-99.5%` 的徹底減負。

### 3. `jerhadf/linear-mcp-server` 或官方 `https://mcp.linear.app/mcp` 也會燒 77,477 Token 嗎？
不會。`77,477` Token 僅針對本機實測的 `@tacticlaunch/mcp-linear`（`198` 工具）。`jerhadf/linear-mcp-server` 僅有 `5` 個核心工具，而 Linear 官方託管 HTTP 服務採用獨立精簡介面。建議始終以本機執行 `uvx hardfence mcp-audit` 的實際輸出為準。

### 4. `hardfence` 能直接代理 Linear 官方遠端 HTTP 服務嗎？
目前不能。`hardfence` 的 `mcp-diet` 僅支援本機 `stdio` 傳輸並要求 Python `>=3.11`。如果你的工作流依賴 `https://mcp.linear.app/mcp` 遠端 HTTP 與 OAuth 登入，請選用支援 `streamable-http` 的 `mcp-compressor` 或 `mcpproxy-go`。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具實測**：[Jira MCP（22,490 tok）](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
