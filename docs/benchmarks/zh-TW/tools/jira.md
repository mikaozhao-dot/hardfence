**語言：** [English](../../en/tools/jira.md) | [簡體中文](../../zh-CN/tools/jira.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Jira MCP Token 消耗實測：63 個工具每輪 22,490 Token，FastMCP 中繼資料與長文件雙重膨脹拆解

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、局限與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本機實測數據皆可使用 `uvx hardfence mcp-audit` 離線複現。

Jira 位於企業研發衝刺規劃、故障單追蹤與發布合規的核心位置，開源的 `sooperset/mcp-atlassian` 也因此成為安裝率最高的開發協作類 MCP 之一。但在本機以純 Jira 憑證實測 `uvx mcp-atlassian` 後，底層帳單同樣不容忽視：**僅 Jira 單模組就暴露 63 個工具、每輪固定吞掉 22,490 輸入 Token**——直接超過 Cursor 的 `40` 工具上限；如果團隊在同一程序裡順手配上 Confluence 憑證，還會再多出 `35` 個 `confluence_*` 工具（額外 `13,784` Token），單一伺服器起跳直接突破 `36,200` Token/輪。

---

## 數據來源邊界與實測總覽

- **數據來源邊界**：**`本機實測`**（`local_measured`）
- **核驗依據（`evidence_ref`）**：本機 stdio 探針（`mcp_probe.probe_server`）：`JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **確定性 Token 測算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Server 版本與範圍提示**：本次實測對象為僅設定 **Jira 憑證** 的 `sooperset/mcp-atlassian`（`63` 個 `jira_*` 工具）。若同一程序額外設定 Confluence 憑證，會新增 `35` 個 `confluence_*` 工具（`13,784` 原始 Token）。此外，Atlassian 官方遠端 Rovo MCP 採用遠端 Streamable HTTP + OAuth 協定，與本機 `stdio` 模式執行路徑不同。

| 實測指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **63** 個 | 已超出 Cursor `40` 工具上限（1.58 倍），低於 OpenAI/VS Code `128` 上限 |
| **原始 Schema 體積（`raw_tokens`）** | **22,490** tok/輪 | `112,762` 位元組原始 JSON 定義在首輪即寫入系統前綴 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **357** tok/個 | 受 FastMCP 框架中繼資料與長篇操作手冊共同推高 |
| **精簡後體積（`minified_tokens`）** | **11,249** tok/輪 | `minify_tool_schema()` 砍掉 `-50.0%`，但 63 個工具仍全量駐留 |
| **摺疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 透過 `hardfence mcp-diet` 摺疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-98.3%** | 從 `22,490` 降至 `387` tok/輪 |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Tool sprawl` | FastMCP 中繼資料（`>4,500` tok）+ 長描述（`3,004` tok）雙驅動 |

對比基準工作站的多服務實測數據（5 個常駐服務 `davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 合計 **193 工具 = 99,331 tok/輪 → 摺疊後 387 tok/輪，`-99.6%`**），僅開啟 Jira 單模組的 `mcp-atlassian`（`22,490` tok）就已經超過了整套本機 `comfy-mcp`（`39` 工具 ≈ `19,341` tok/輪）的開銷。

---

## 為什麼 Jira MCP 每輪燒掉 22,490 Token？兩層成本拆解

### 第一層：FastMCP 框架中繼資料、RST 說明書與 16 組工具蔓延

與幾乎完全由 `outputSchema` 撐大的 Linear 不同，`sooperset/mcp-atlassian` 的 `22,490` Token 膨脹來自三塊疊加：

1. **FastMCP 框架自動注入中繼資料（合計 `>4,500` Token）**：逐工具統計顯示，`mcp-atlassian` 幾乎替每個工具都掛滿了框架級中繼資料：
   - **`61/63` 個工具攜帶 `outputSchema`**（含 `x-fastmcp-wrap-result: true` 封裝），佔 **`2,196` Token**；
   - **`63/63` 個工具攜帶 `_meta.fastmcp.tags`**，佔 **`1,295` Token**；
   - **`63/63` 個工具攜帶 `annotations`**（`readOnlyHint` 等），佔 **`1,006` Token**；
   - **`63/63` 個工具附帶重複 `title` 欄位**。
2. **嵌入式操作手冊與 RST 長文件（`description` 合計 `3,004` Token）**：最典型的是 `jira_update_proforma_form_answers`，僅一段 RST/Markdown 文件就長達 `1,854` 字元，內嵌 Python 範例程式碼與 `⚠️ KNOWN LIMITATION - DATETIME fields` 警告，原始高達 `829` Token（精簡後僅 `167` Token，文字佔比接近 80%）；`jira_update_issue`（`4,286` 位元組）則在 12 個參數裡塞入了 `{expand:Title}...{expand}` 語法範例、`customfield_10014` 說明與 `attachments_base64` 用法。
3. **跨 16 個 `toolset:jira_*` 分組的工具蔓延**：涵蓋 `jira_issues`（10 個）、`jira_projects`（10 個）、`jira_agile`（8 個）、`jira_service_desk`（6 個）、`jira_links`（5 個）、`jira_forms`（3 個）、`jira_watchers`（3 個）等全量功能。一般研發日常只查單與變更狀態，卻每輪都要為 Service Desk 佇列與 ProForma 表單付費。

#### `sooperset/mcp-atlassian`（純 Jira）最重的前 5 個工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1,210** | **497** | `4,286` 位元組 Schema 含 12 個參數（`fields`、`additional_fields`、`attachments`、Wiki `{expand}` 範例）及 FastMCP 封裝 |
| 2 | `jira_get_issue` | **1,030** | **482** | `501` 字元說明 + 10 個參數（`fields`、`expand`、`include`、`epic_summary_children`、`max_epic_children`、`use_display_names`） |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | `1,854` 字元 RST/Markdown 文件內嵌 Python 程式碼片段與日期限制提示（精簡後直降 `79.9%`） |
| 4 | `jira_search` | **674** | **354** | JQL 語法範例、`fields`/`expand`/`projects_filter` 參數及 FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | 多欄位建單定義、自訂欄位指引與 FastMCP 中繼資料 |

研發過程中等待單元測試、編譯或 Code Review 超過 5 分鐘快取 TTL 後，這 `22,490` Token 前綴快取即刻過期重算；而在 Cursor 裡，`63` 個工具會直接觸發 `40` 工具數紅線。

### 第二層：`tools/call` 的 JQL、ADF 與 `*all` 回傳體膨脹

比首輪 Schema 更燒錢的是第二層回傳體。只要呼叫 `jira_search` 或 `jira_get_issue` 時傳入 `fields="*all"`（或未顯式收窄欄位），Jira API 就會回傳臃腫的 Atlassian Document Format（ADF）巢狀樹、HTML 算繪內容、完整使用者物件、工作流程可流轉狀態陣列、SLA 計時器與數十個 `customfield_*` 欄位。單次擷取一頁 JQL 結果或呼叫 `jira_batch_get_changelogs` 就能向對話歷史注入 `10,000–50,000+` Token，並在後續每一輪繼續重播。

---

## 6 套主流 MCP 省 Token 方案公平對比

值得一提的是，**Atlassian Labs 自己就開源了 `mcp-compressor`** 來治理 Jira / Confluence 這類企業級龐大工具集。以下將 6 套真實方案放在同一標準下對比：

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 運作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本機程序）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端按需透過 `tool_search_tool_regex_20251119` / `bm25_20251119` 展開 | 初始降約 **~85%** | 僅限 Anthropic/Claude Code（不支援 Cursor / Codex CLI）；不壓縮 Layer 2 回傳 JSON |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | 封裝為 `get_tool_schema` + `invoke_tool`，多檔壓縮 + 可選 `--shrinkfit`（>20,000 字元） | 初始省 **70%–97%** | 依賴原生編譯元件；缺少離線非 MCP 工作階段帳單鑑識與快取崩潰診斷 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 編譯型 Go 單一二進位檔（+ Web UI）；`stdio`, `streamable-http`, `sse` | 本機 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ 工具投毒（TPA）隔離與 SARIF 掃描 | BM25 大幅降維，繞過 Cursor 40 上限 | 常駐守護程式與審批流程對單人設定偏重；不做 Layer 2 無損 JSON 壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離、單工具開關與描述覆寫 | 取決於人工拆分與開關粒度 | 依賴 Docker/資料庫；工作區內部不做自動單輪 BM25 摺疊；上游 README 提示維護節奏放緩 |
| **Terse** | **第二層：回傳體** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`，往返驗證）+ 跨呼叫增量 | GitHub API 省 **59.1%**；冗長 JSON 省 **40%–80%+** | **不摺疊第一層 Schema**，單用仍需每輪支付 Jira 63 個工具的 `22,490` Token 起跳負擔 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/輪），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截斷 + `token-autopsy` | Jira 實測 `22,490 -> 387`（**-98.3%**）；5 服務工作站 **-99.6%** | **僅支援 `stdio`**（無法代理 Atlassian 官方遠端 Rovo HTTP/OAuth 端點）；要求 **Python >=3.11**；超 `16KB` 硬截斷而非 Terse 無損序列化 |

### 誠實選型界線：本機 `mcp-atlassian` vs. 遠端官方 Rovo MCP

- **使用本機 `stdio` 版 `sooperset/mcp-atlassian`**（`uvx mcp-atlassian`）：`hardfence mcp-diet` 可零依賴將 63 個工具（或連同 Confluence 共 98 個工具）全部摺疊到 `387` tok/輪（純 Jira 降幅 `-98.3%`），同時用 `16KB` 護欄控制失控的 JQL 全量擷取。
- **使用 Atlassian 官方遠端 Rovo MCP（Streamable HTTP + OAuth）**：`hardfence` 目前不支援遠端 HTTP 與 OAuth 代理，此時應優先選擇 **Atlassian Labs `mcp-compressor`**（原生支援 Streamable HTTP、OAuth 及 `--shrinkfit` 超長截斷恢復）或 **`mcpproxy-go`**。

---

## 60 秒本機自測與降本清單

先用離線唯讀指令核查你的 Jira（以及可能同時開啟的 Confluence）工具真實開銷：

```bash
# 1. 唯讀測算本機 stdio MCP 的 tools/list 體積（0 聯網）
uvx hardfence mcp-audit

# 2. 剖析過去 7 天工作階段中 Schema 快取失效與 JQL 大回傳體的各自佔比
uvx hardfence autopsy --days 7
```

**Jira 工程降本三步驟：**
1. **收斂第一層**：若無需 Service Desk 或 ProForma 表單，可透過 `mcp-atlassian` 的 `ENABLED_TOOLS` 裁剪工具面，或直接接入 **`hardfence mcp-diet`** / **`mcp-compressor`** / **`mcpproxy-go`**，將 `63` 個工具收斂為 `2–5` 個元工具，順帶解決 Cursor `40` 工具上限。
2. **收窄第二層**：在團隊規範或提示詞中強制要求 `jira_search`、`jira_get_issue` 顯式傳入 `fields`（如 `summary,status,assignee,priority`），禁用 `*all`；若需無損擷取大批量看板數據，在摺疊代理下疊加 **Terse**。
3. **官方遠端 Rovo 使用者**：直接採用 **`Atlassian Labs mcp-compressor`**（配合 `--shrinkfit`）或 Claude 原生 `defer_loading: true`。

---

## 常見問答（FAQ）

### 1. 為什麼只配了 Jira 憑證，`sooperset/mcp-atlassian` 還要佔 22,490 Token？
本次實測的 `63` 個 `jira_*` 工具橫跨 16 個 `toolset:jira_*` 分組，涵蓋敏捷看板、Service Desk 佇列、ProForma 表單、關注者與變更歷史。其中僅 FastMCP 框架注入的 `outputSchema`（`x-fastmcp-wrap-result`）、`_meta.fastmcp.tags`、`annotations` 與 `title` 就佔了 **`>4,500` Token**，長篇操作說明佔 **`3,004` Token**。

### 2. 如果在同一 `mcp-atlassian` 程序裡再開啟 Confluence，體積會漲多少？
本次 `22,490` Token（`63` 工具）為純 Jira 憑證實測值；同一儲存庫加上 Confluence 憑證後，會額外暴露 `35` 個 `confluence_*` 工具（`13,784` 原始 Token），合併後總工具數達 `98` 個、首輪 Schema 體積突破 `36,200` Token/輪。

### 3. `hardfence` 能直接用於 Atlassian 官方遠端 Rovo MCP 嗎？
不能。`hardfence` 的 `mcp-diet` 僅支援本機 `stdio` 程序啟動並要求 Python `>=3.11`，適用於本機 `uvx mcp-atlassian` 等 `stdio` 服務。如果連線遠端 Streamable HTTP + OAuth 的官方 Rovo 端點，應選用 `Atlassian Labs mcp-compressor` 或 `mcpproxy-go`。

### 4. 為什麼 `jira_update_proforma_form_answers` 精簡後從 829 掉到了 167 Token？
該工具的 `description` 包含長達 `1,854` 字元的 RST/Markdown 說明、Python 程式碼範例以及日期欄位已知限制警告，文字部分佔了近 80% 的原始 Token。`minify_tool_schema()` 在壓縮/截斷長文字並剝離 FastMCP 中繼資料後可壓至 `167` Token，但整套 63 個工具仍留有 `11,249` Token；只有摺疊成 `mcp_discover` + `mcp_invoke`（`387` Token）才能在首輪省下 `98.3%`。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具實測**：[Linear MCP（77,477 tok）](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
