**語言：** [English](../../en/tools/sentry.md) | [簡體中文](../../zh-CN/tools/sentry.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Sentry MCP Token 消耗實測：79 個工具每輪吞掉 90,743 Token，超過一半居然是 `outputSchema`

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、局限與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本機實測數據皆可使用 `uvx hardfence mcp-audit` 離線複現。

把 Sentry 接入 Claude Code、Cursor、Codex CLI 或 Antigravity，能讓 AI 代理在排查線上故障時直接擷取堆疊追蹤（Stacktrace）、麵包屑日誌、分散式鏈路 Trace 與告警規則。然而對 [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) 進行本機 `stdio` 實測後，結果卻相當驚人：**僅 `79` 個工具，每輪冷啟動就要吞掉 `90,743` Token（單工具均值高達 `1,149` Token）**。

換句話說，**單獨掛載一個 Sentry MCP，就幾乎等同於整套五服務生產工作站基準的體積**（`davinci-resolve` + `libtv` + `chrome-devtools` + `editroom` + `gbrain` 共 `193` 個工具 = `99,331` tok/輪），更是 `comfy-mcp`（`39` 個工具 ≈ `19,341` tok/輪）的 **`4.69` 倍**。拆解內部結構後的發現更加震撼：**Sentry 高達 `51.1%`（`46,344` Token）的體積完全來自 `72/79` 個工具附帶的 `outputSchema` 回傳類型定義**——單是 `get_issue_details` 這一個工具的 `outputSchema` 就佔用了 **`4,837` Token**。

---

## 數據來源邊界與實測總覽

- **數據來源邊界**：**`本機實測`**（`local_measured`）
- **核驗依據（`evidence_ref`）**：本機 stdio 探針（`mcp_probe.probe_server`）：`npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **確定性 Token 測算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（針對精簡 UTF-8 JSON 計算，50 篇評測全矩陣統一採行）
- **用戶端上限提示**：`79` 個工具本身就已達到 **Cursor `40` 工具上限的 `1.98` 倍**，不經代理摺疊根本無法在 Cursor 中全量正常載入。

| 實測指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **79** 個 | 單獨掛載即接近 Cursor `40` 工具上限的 `2` 倍 |
| **原始 Schema 體積（`raw_tokens`）** | **90,743** tok/輪 | `292,632` 位元組精簡 JSON（約佔 200k 上下文視窗的 `45%`） |
| **單工具平均體積（`avg_tokens_per_tool`）** | **1,149** tok/個 | 單工具平均密度甚至超過了 `davinci-resolve`（`1,075` tok/個） |
| **精簡後體積（`minified_tokens`）** | **29,804** tok/輪 | `minify_tool_schema()` 剝離 `outputSchema` 立降 **-67.2%**，但仍留存近 `3` 萬 Token |
| **摺疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 經 `hardfence mcp-diet` 摺疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-99.6%** | 從 `90,743` 降至 `387` tok/輪 |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `72/79` 工具攜帶的 `outputSchema` 獨佔 `46,344` Token（`51.1%`） |

對比工作站五服務基準（`davinci-resolve` 37 / 39,780、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471，**合計 193 工具 = 99,331 tok/輪 → 摺疊後 `387` tok/輪，`-99.6%`**），一個 Sentry MCP 就吃掉了該工作站總底盤的 **`91.4%`**。

---

## 為什麼 Sentry MCP 每輪燒掉 90,743 Token？`outputSchema` 失控與第二層傾瀉

### 第一層：`outputSchema`（`51.1%`）+ 深度 6 層告警與監控輸入參數

按頂層 JSON 欄位拆解 `@sentry/mcp-server` 的 `90,743` Token：
- **`outputSchema`：`46,344` Token（佔比 `51.1%`）**，覆蓋 `79` 個工具中的 `72` 個——把 Sentry API 回傳物件（`issue`、`event`、`seer`、`replays`、`suspectCommit`、`sideQuests`）的完整 JSON Schema 原封不動塞進每輪 Prompt。
- **`inputSchema`：`34,148` Token（佔比 `37.6%`）**——主要由深度 5～6 層的告警規則、指標監控與 Trace 搜尋參數支撐。
- **`description`：`5,648` Token（`6.2%`）**、**`annotations`：`1,710` Token（`1.9%`）**、**`title`：`422` Token**、**`name`：`408` Token**、**`_meta`：`62` Token**（2 個工具）。

因為 `minify_tool_schema()` 會剝離大型模型填寫參數時並不需要的 `outputSchema`、`annotations`、`title`、`_meta` 與 `$schema` 中繼資料，所以僅做精簡就能將 Sentry 從 `90,743` 砍至 `29,804`（**-67.2%**）。但 **`29,804` Token 仍然佔掉 200k 視窗的將近 `15%`**，且 `79` 個工具依舊超過 Cursor `40` 工具上限。只有透過 BM25 摺疊代理（`hardfence mcp-diet` → `387` tok/輪，`-99.6%`），才能把 `outputSchema` 與 `29.8k` 輸入參數目錄一起從首輪上下文徹底清零。

#### `@sentry/mcp-server` 最重的前 5 個工具（Top Heavy Tools）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5,295** | **308** | **僅 `outputSchema` 就達 `4,837` Token（佔 `91.3%`，`16,322` 字元）**，巢狀包含 11 個回傳物件（`issue`、`relatedIssues`、`event`、`seer`、`codeLocation`、`suspectCommit`、`replays`、`externalIssues`、`aiConversations`、`suggestedActions`、`sideQuests`），而 `inputSchema` 只有 `321` Token |
| 2 | `get_alert_rule` | **2,966** | **279** | `outputSchema` 高達 `2,513` Token，對比 `inputSchema` 僅 `333` Token |
| 3 | `get_issue_activity` | **2,304** | **257** | `outputSchema` 佔 `1,957` Token，對比 `inputSchema` 僅 `258` Token |
| 4 | `get_agent_conversation_details` | **2,209** | **332** | `outputSchema` 佔 `1,705` Token，對比 `inputSchema` 僅 `345` Token |
| 5 | `update_alert_rule` | **2,207** | **1,033** | **雙向膨脹**：深度 6 層 `inputSchema`（`1,241` tok，含 `triggers`、`actionFilters`、`addProjectSlugs` 等）**疊加** `outputSchema`（`786` tok） |

緊隨其後的還有 5 個約兩千 Token 的重型工具：`get_replay_details`（`2,084` / `451`）、`search_traces`（`2,058` / `694`，深度 5）、`create_alert_rule`（`2,003` / `809`，深度 6）、`update_metric_monitor`（`1,977` / `954`，深度 6）、`create_metric_monitor`（`1,956` / `923`，深度 6）。修復線上 Bug 時往往要花幾分鐘在本機重現或執行整合測試，極易跨過 5 分鐘 Prompt Cache TTL 視窗——每次過期都意味著再次按 `90,743` Token 全額寫入快取。

### 第二層：堆疊追蹤、麵包屑、鏈路 Trace 與 Replay JSON 傾瀉

在 **第二層（`tools/call` 回傳體膨脹）** 上，Sentry 同樣極具殺傷力。呼叫 `get_issue_details`、`get_event_stacktrace`、`get_issue_breadcrumbs`、`search_issue_events`、`get_trace_details`、`get_replay_details` 或 `get_profile_details` 時，回傳的 JSON 包含深層呼叫堆疊訊框、原始碼上下文、請求標頭、長麵包屑佇列與 span 樹。這些數十 KB 的酬載一旦寫入對話歷史，後續改寫程式碼、跑測試的每一輪都會反覆重播。

---

## 6 套主流 MCP 省 Token 方案公平對比

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 運作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本機代理）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端依需求展開 | 初始降約 **~85%** | **僅限 Anthropic/Claude Code**（救不了 Cursor `40` 上限）；不壓縮 Layer 2 堆疊回傳體 |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，多級壓縮 + `--shrinkfit`（>20,000 字元） | 初始省 **70%–97%** | 含原生編譯依賴；不含離線非 MCP 工作階段帳單鑑識與快取崩潰診斷 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 編譯型 Go 單一二進位檔（+ 內嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本機 BM25 + TPA 投毒隔離與 SARIF 掃描 | BM25 大幅降維，繞過 `40` 上限 | 常駐 Go 守護程式與審批流程較重；不做 Layer 2 無損 JSON 結構壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | 依 Workspace 實體隔離與單工具開關（可關掉不常用的告警/指標 CRUD） | 取決於人工拆分粒度 | 依賴 Docker/資料庫堆疊；**工作區內不做單輪自動 BM25 摺疊**；上游維護節奏放緩 |
| **Terse** | **第二層：回傳體** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`）+ 增量編碼 | GitHub API 省 **59.1%**；冗長 JSON 省 **40%–80%+** | **不摺疊第一層 Schema**——`90,743` Token（含 `46,344` `outputSchema`）仍會每輪全量載入 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/輪），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截斷護欄 + `token-autopsy` | Sentry 降 **-99.6%**（`90,743 -> 387`）；5 服務工作站 **-99.6%**（`99,331 -> 387`） | **僅支援 `stdio`**（無法代理 Sentry 官方遠端 HTTP/OAuth `mcp.sentry.dev/mcp`）；需 **Python >=3.11**；超 `16KB` 硬截斷而非無損編碼 |

### 傳輸協定分水嶺：遠端託管 `mcp.sentry.dev` vs. 本機 `stdio` `@sentry/mcp-server`

Sentry 同時提供本機 `stdio` 模式（`npx -y @sentry/mcp-server --access-token=...`）與官方遠端託管 HTTP/OAuth 端點（`https://mcp.sentry.dev/mcp`）。由於 `hardfence mcp-diet` **目前僅支援本機 `stdio`**，如果你的團隊走的是遠端 HTTP/OAuth 接入，請直接採用 **Atlassian Labs `mcp-compressor`**、**`mcpproxy-go`** 或 **Anthropic `defer_loading`**；而對於在本機 `stdio` 執行 `@sentry/mcp-server` 的開發者，`hardfence mcp-diet` 可以零外部依賴將 `90,743` Token 摺疊至 `387` Token（`-99.6%`）並用 `16KB` 護欄截斷失控的堆疊與麵包屑回傳，必要時還可疊加 **Terse** 對中小規模 Trace/Event JSON 列表做無損壓縮。

---

## 60 秒本機自測與選型落地建議

先核實你的 Sentry MCP 究竟在第一層還是第二層吃掉最多額度：

```bash
# 1. 唯讀掃描本機 stdio MCP 的 tools/list 體積（0 聯網）
uvx hardfence mcp-audit

# 2. 剖析過去 7 天工作階段帳單（Schema 前綴 vs 堆疊/Trace 重播）
uvx hardfence autopsy --days 7
```

**Sentry 場景快速選型：**
1. **本機 `stdio` 執行 `@sentry/mcp-server`（混用 Cursor / Claude Code / Codex / Antigravity）**：用 **`hardfence mcp-diet`** 封裝（`90,743 -> 387` tok/輪，`-99.6%`），一次性清零 `46,344` Token 的 `outputSchema`、繞過 Cursor `40` 上限，並用 `16KB` 截斷控制巨型堆疊。
2. **接入 Sentry 官方遠端 HTTP/OAuth 服務（`mcp.sentry.dev`）**：選用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（純 Claude Code 可用 `defer_loading: true`）。
3. **需要完整保留多段 Trace Span 樹或事件陣列而不想被 `16KB` 截斷**：在摺疊代理之下疊加 **`Terse`**，或啟用 **`mcp-compressor --shrinkfit`** 取得超長結果的可恢復截斷參照。

---

## 常見問答（FAQ）

### 1. 為什麼 `@sentry/mcp-server` 只有 79 個工具卻燒掉 90,743 Token（均值 1,149/工具，幾乎等於整套 5 服務工作站）？
在本機 `stdio` 實測中，**Sentry 高達 `51.1%`（`46,344` Token）的體積來自 `72/79` 個工具附帶的 `outputSchema` 定義**。典型如 `get_issue_details` 單個工具重達 `5,295` Token，其中 **`outputSchema` 就佔 `4,837` Token（`91.3%`）**（描述 11 個巢狀回傳物件），而 `inputSchema` 僅僅只有 `321` Token。

### 2. 為什麼 `minify_tool_schema()` 能把 Sentry 從 90,743 砍到 29,804 Token（`-67.2%`），卻依然不夠用？
`minify_tool_schema()` 剝離了 `outputSchema`（`46,344` tok）、`annotations`（`1,710` tok）、`title`（`422` tok）與 `_meta`，瞬間砍掉 `60,939` Token。但剩下的 `79` 個工具的深度 5～6 層 `inputSchema`（如 `update_alert_rule` 精簡後仍有 `1,033` Token、`update_metric_monitor` 仍有 `954` Token）加起來仍高達 `29,804` Token/輪，且依然超過 Cursor `40` 上限。必須經 `mcp-diet` 摺疊成 `387` Token（`-99.6%`）才能徹底解決首輪負擔。

### 3. 如何防止 Sentry 堆疊追蹤、麵包屑、Trace 與 Replay 撐爆第二層對話歷史？
呼叫 `get_issue_details`、`get_event_stacktrace`、`get_issue_breadcrumbs`、`search_issue_events`、`get_trace_details` 與 `get_replay_details` 時盡量先按時間窗與筆數收斂查詢範圍；並在代理層使用 **`hardfence mcp-diet`**（`16KB` / `16,384 B` 硬截斷護欄）、**`mcp-compressor --shrinkfit`**，或疊加 **`Terse`** 將重複 JSON 堆疊訊框無損壓縮 `40%–80%+`。

### 4. Sentry 場景下什麼時候該選 `mcp-compressor` / `mcpproxy-go`，什麼時候選 `hardfence mcp-diet`？
如果走本機 `stdio` 啟動 `npx -y @sentry/mcp-server` 且環境具備 Python `>=3.11`，選 **`hardfence mcp-diet`** 可獲得零外部依賴、固定 `387` Token（`-99.6%`）與離線 `token-autopsy` 診斷；如果連線的是官方遠端 HTTP/OAuth 端點 `https://mcp.sentry.dev/mcp`，由於 `hardfence` 目前只支援 `stdio`，請改用原生支援 `streamable-http` 與 OAuth 的 **`mcp-compressor`** 或 **`mcpproxy-go`**。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具實測**：[GitHub MCP（48,589 tok）](../tools/github.md) · [Cloudflare MCP（55,112 tok）](../tools/cloudflare.md) · [Linear MCP（77,477 tok）](../tools/linear.md)
