[English](../../en/tools/github.md) | [簡體中文](../../zh-CN/tools/github.md) | [繁體中文基準總覽](../index.md) · **分類導覽：** [開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# GitHub MCP 評測：工具 Schema 大小估算、最佳化取捨與可重現來源

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、適用邊界與開源連結，對 `hardfence` 自身限制亦不做迴避；所有本地實測數據均可使用 `uvx hardfence mcp-audit` 離線重現。

把 GitHub 接入 Claude Code、Cursor、Codex CLI 或 Antigravity，通常是研發團隊設定 MCP（Model Context Protocol）的第一步：不用切換視窗，AI 就能直接檢視 Pull Request 差異、拉取 GitHub Actions 失敗日誌、管理 Issue 與專案看板、檢查程式碼安全告警。

官方 GitHub MCP 工具快照包含 158 個去重工具。按本文公式，緊湊 tools/list 目錄估算為 48,589 Schema Token，精簡後為 35,342（降幅 27.3%）；其中約 80.2% 來自 inputSchema。這是目錄估算，不是每輪實測消耗或帳單。 [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## 數據來源邊界與評測總覽

- **數據來源**：**`公開倉庫實查估算`**（`public_repo_extracted`）
- **證據參照（`evidence_ref`）**：`https://github.com/github/github-mcp-server`（commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`，`pkg/github/__toolsnaps__/*.snap`，不含 7 份 `*_output.snap`）
- **確定性 Token 估算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（針對緊湊 UTF-8 JSON 計算，50 篇評測全矩陣統一計算標準）
- **快照與特性開關提示**：`158` 個去重工具擷取自 `pkg/github/__toolsnaps__/*.snap` 共 `159` 份工具快照（已剔除 7 份 `*_output.snap` 輸出測試快照；其中 `get_job_logs` 存在兩個互斥特性開關變體：`get_job_logs.snap` 與 `get_job_logs_actions.snap`）。實際執行時期若透過 `--toolsets` 裁剪模組，註冊工具數會隨設定變化。

| 評測指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **158** 個 | 直接擊穿 Cursor `40` 工具上限（`3.95` 倍）與 OpenAI/VS Code `128` 函式上限（`1.23` 倍） |
| **原始 Schema 體積（`raw_tokens`）** | **48,589** tok/輪 | `162,821` 位元組緊湊 JSON 在第 1 輪即注入系統前綴 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **308** tok/個 | 單一工具並不算最極端，但 158 個廣域目錄疊加後體量驚人 |
| **精簡後體積（`minified_tokens`）** | **35,342** tok/輪 | `minify_tool_schema()` 僅省 **-27.3%**，輸入參數樹依然龐大 |
| **折疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 經 `hardfence mcp-diet` 折疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-99.2%** | 從 `48,589` 降至 `387` tok/輪 |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema` 佔 `80.2%`，另有 32 項事件列舉等結構冗餘 |

放到工作站多伺服器基準下對比：我們日常常駐的 5 個 MCP 伺服器（`davinci-resolve` 37 工具 / 39,780 tok、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471）**合計 193 個工具 = 99,331 tok/輪**（折疊後 `387` tok/輪，`-99.6%`）。僅掛載一個全量 GitHub MCP，就吃掉了整套五伺服器工作站近一半（`48.9%`）的預算，更是 `comfy-mcp`（`39` 個工具 ≈ `19,341` tok/輪）的 **`2.51` 倍**。

---

## 為何 GitHub MCP 每輪吞掉 48,589 Token？兩層成本結構拆解

### 第一層：`tools/list` 輸入參數密度（`80.2%` `inputSchema`）與用戶端硬上限

與 `sentry`（`51.1%` 體積來自 `outputSchema`）或 `filesystem`（文字說明與中繼資料超過輸入參數）截然不同，`github/github-mcp-server` 的工具快照中 **`outputSchema` 為 `0`、`annotations` 也為 `0`**。依頂層 JSON 欄位拆解 `48,589` Token：

- **`inputSchema`：`38,972` Token（佔比 `80.2%`）**——涵蓋深層巢狀過濾器、多態 `method` 分派器與密集列舉。
- **`description`：`6,542` Token（佔比 `13.5%`）**——平均每個工具僅約 `41` Token，說明作者撰寫得相當克制。
- **`name`：`951` Token（佔比 `2.0%`）**，其餘為 JSON 結構括號與鍵值封裝開銷。

正因為超過八成的體積是硬核輸入參數結構，單純刪掉註解與空白只能把 `48,589` 降到 `35,342`（`-27.3%`）。不僅每輪仍白白燒掉 `3.5 萬+` Token，還依然保留著 **`158` 個工具**——一掛載就突破 **Cursor 的 `40` 工具上限** 與 **OpenAI / VS Code 的 `128` 函式上限**，導致部分工具被靜默截斷或直接報錯拒載。

整個目錄跨越十餘個完整業務面：Actions 工作流與日誌（`actions_*`、`get_job_logs`）、Issue / Sub-issue / 依賴關係、Pull Request 與評審執行緒、Projects v2、倉庫 Rulesets、Custom Properties、程式碼／金鑰／Dependabot 安全掃描與全域漏洞庫、Copilot 指派與審查（`assign_copilot_to_issue`、`request_copilot_review`）、Discussions、Gists 與通知。而日常撰寫程式碼往往只用到 4～6 個 PR 與 Issue 工具。

#### `github/github-mcp-server` 最重的前 5+1 個工具（Top Heavy Tools）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心結構膨脹成因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2,125** | **1,259** | 深度 4 層 `inputSchema`，內嵌 10 項 `method` 多態列舉（`add_project_item`、`update_project_item`、`update_project_items`、`delete_project_item`、`create_project_status_update`、`create_project_view`、`update_project_view`、`delete_project_view`、`create_project`、`create_iteration_field`）及 `filter`、`field_name` 等欄位 |
| 2 | `custom_properties_write` | **1,176** | **524** | 深度達 6 層的巢狀 `properties` 物件，涵蓋 `enterprise`、`level`、`org`、`owner`、`properties`、`repo` |
| 3 | `issue_write` | **1,138** | **627** | 深度 3 層多態建立／編輯參數（`assignees`、`body`、`duplicate_of`、`issue_fields`、`issue_number`、`labels`、`method`、`milestone`） |
| 4 | `repository_ruleset_read` | **1,005** | **626** | 多層級規則集查詢參數（`actor_name`、`branch`、`enterprise`、`evaluate_status`、`includes_parents`、`level`、`method`、`org`） |
| 5 | `create_repository_ruleset` | **965** | **548** | 深度 3 層倉庫保護規則設定（`bypass_actors`、`conditions`、`enforcement`、`enterprise`、`level`、`name`、`org`、`owner`） |
| 6 *(典型代表)* | `actions_list` | **782** | **593** | 在 `workflow_runs_filter` 內塞入 **32 項 `event` 觸發事件列舉**（`branch_protection_rule`、`check_run`、`pull_request_target`、`workflow_dispatch` 等）及 4 項 `method` 列舉 |

許多人寄望於 Prompt Caching，但在實際開發節奏裡，切換 Git 分支、等 CI 或單元測試超過 5 分鐘導致快取 TTL 過期、拉起並行子代理（每個子代理都要冷啟動重寫一遍 `48,589` Token 前綴），或觸發上下文自動壓縮（Compaction），都會瞬間擊穿前綴快取。

### 第二層：`tools/call` 回傳值雪球效應與 GitHub API 實測

進入呼叫階段後，**第二層（回傳值膨脹）** 同樣兇猛。用 `pull_request_read` 拉取大型 PR Diff、呼叫未收緊分頁的 `list_issues` / `search_code`，或用 `get_job_logs` 拉取冗長 CI 報錯日誌，會把大量重複的 GitHub JSON 欄位（`user`、`avatar_url`、`html_url`、`node_id`、`labels`、`reactions`）直接寫入會話歷史，並在後續每一輪對話尾部反覆重播。**`Terse` 對 GitHub API JSON 負載做過獨立基準測試，僅靠無損去除重複鍵名與結構就能把回傳值壓縮 `59.1%`**，足以證明 GitHub API 回傳結構中的冗餘比例之高。

---

## 6 套主流 MCP 省 Token 方案公平對比

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 工作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本地代理）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端按需透過 `tool_search_tool_regex_20251119` / `bm25_20251119` 展開 | 初始降約 **~85%** | **僅限 Anthropic/Claude Code**，幫不了 Cursor `40` 上限或 Codex CLI；不壓縮 Layer 2 回傳值 |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 門面，多級壓縮 + `--shrinkfit`（>20,000 字元） | 初始省 **70%–97%** | 含原生 Rust/PyO3 編譯依賴；不含離線非 MCP 會話帳單剖析與快取雪崩診斷 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 編譯型 Go 單二進位（+ 內嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔離與 SARIF 掃描 | BM25 大幅降維，繞過 `40`/`128` 上限 | 常駐 Go 守護程序與審批流較重；不做 Layer 2 無損 JSON 結構壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 實體隔離與單工具開關 | 取決於人工拆分粒度 | 依賴 Docker/資料庫棧；**工作區內不做單輪自動 BM25 折疊**；上游 README 提示維護節奏放緩 |
| **Terse** | **第二層：回傳值** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`，往返驗證）+ 增量編碼 | GitHub API 實測省 **59.1%**；冗長 JSON 省 **40%–80%+** | **不折疊第一層 Schema**——單獨用時 `158` 個工具與 `48,589` Token 仍會全量載入 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/輪），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截斷護欄 + `token-autopsy` | GitHub 降 **-99.2%**（`48,589 -> 387`）；5 伺服器工作站 **-99.6%**（`99,331 -> 387`） | **僅支援 `stdio`**（無法代理遠端 HTTP/OAuth GitHub MCP 端點）；強制 **Python >=3.11**；超 `16KB`（`16,384 B`）硬截斷而非 Terse 無損編碼 |

### 上游 `--toolsets` 裁剪 vs. 折疊代理 vs. 疊加 `Terse`

`github/github-mcp-server` 原生支援 `--toolsets` 參數（如 `--toolsets repos,issues,pull_requests`），可以關閉 Projects、Custom Properties 或 Security Advisories。對於靜態輕量團隊，這是有用的第一步；但即使只開 3 個模組，往往仍有 45–60 個工具（依然超出 Cursor `40` 上限），且 `issue_write`（`1,138` tok）等重型輸入參數依然全量常駐。

對於本地 `stdio` 模式（`docker run -i ghcr.io/github/github-mcp-server` 或本地二進位 `github-mcp-server stdio`），用 **`hardfence mcp-diet`** 可一次性把 `158` 個工具折疊為 `387` tok/輪（`-99.2%`），並用 `16KB` 護欄兜底超長 `get_job_logs` 輸出。如果你在 PR/Issue 巡檢中頻繁拉取 `16KB`–`50KB` 的多筆 JSON 清單且不希望尾部項目被截斷，建議在 **`mcp-diet`（或 `mcp-compressor`）之下疊加 `Terse`**，兼顧 `-99.2%` 的首層折疊與 `59.1%` 的 GitHub API 回傳值無損壓縮。若你連接的是遠端 HTTP/OAuth 託管端點，請直接選用 **`mcp-compressor`** 或 **`mcpproxy-go`**（`hardfence` 暫不支援 HTTP/OAuth）。

---

## 60 秒本地自測與選型落地建議

先用離線唯讀指令核查你的 GitHub MCP 真實設定開銷：

```bash
# 1. 唯讀掃描本地 stdio MCP 的 tools/list 開銷（0 聯網）
uvx hardfence mcp-audit

# 2. 複盤過去 7 天會話帳單中「冷啟動 Schema vs 回傳值重播 vs 快取擊穿」的真實佔比
uvx hardfence autopsy --days 7
```

**GitHub 情境快速選型：**
1. **純 Claude Code / Anthropic API**：開啟原生 `defer_loading: true`，若長期不用 Projects/Rulesets 可配合 `--toolsets` 進一步收窄範圍。
2. **Cursor（`40` 上限）或 OpenAI/VS Code（`128` 上限）本地 `stdio`**：用 **`hardfence mcp-diet`**（零依賴 `387` tok/輪）、**`mcpproxy-go`**（需要 TPA 防投毒時）或 **`mcp-compressor`** 包裹，徹底繞開工具數硬限制。
3. **遠端 HTTP / OAuth GitHub MCP**：選用 **`mcp-compressor`** 或 **`mcpproxy-go`**（`hardfence` 僅支援 `stdio`）。
4. **高頻批次拉取 PR / Issue 清單**：在 Layer 1 折疊代理下疊加 **`Terse`**，將 GitHub API 回傳 JSON 無損壓縮 `59.1%`。

---

## 常見問題（FAQ）

### 1. 為何 `github/github-mcp-server` 的 158 個工具消耗 48,589 Token，而 Schema 精簡（`35,342` Token）只省了 27.3%？
因為 GitHub MCP 高達 `80.2%`（`38,972` Token）的重量分佈在 `inputSchema` 輸入參數定義中，而文字 `description` 僅佔 `13.5%`、`outputSchema` 為 `0`。像 `projects_write`（原始 `2,125` / 精簡後 `1,259`）、深度 6 層的 `custom_properties_write`（`1,176` / `524`）以及帶 32 項事件列舉的 `actions_list`（`782` / `593`），剝離註解後依然非常龐大，必須透過 BM25 按需折疊（`mcp-diet` → `387` tok，`-99.2%`）或 `defer_loading` 才能消除剩餘 `3.5 萬+` Token 開銷。

### 2. 只靠 `--toolsets` 參數裁剪 GitHub 工具集夠不夠，什麼時候仍須 `mcp-diet` 或 `mcp-compressor`？
如果你永遠只用某十幾個固定工具，`--toolsets` 可以直接砍掉一半以上的模組。但只要組合啟用 `repos,issues,pull_requests,actions` 並搭配另外 1–2 個 MCP 伺服器，總工具數仍極易突破 Cursor `40` 工具上限，且臨時需要查一次安全告警還得改設定重啟。BM25 代理可以在保留全部 `158` 個工具隨叫隨到的前提下，把首輪開銷鎖定在幾百 Token。

### 3. `hardfence`（`387` Token，僅 `stdio`）與 `Terse`（GitHub API 降 `59.1%`）在 GitHub 情境如何互補？
兩者針對完全正交的兩層成本：`hardfence mcp-diet` 把第一層 `tools/list` 從 `48,589` Token 折疊為 `387` Token/輪（`-99.2%`），並用 `16KB` 截斷防止巨型 CI 日誌撐爆對話；`Terse` 則在第二層 `tools/call` 無損壓縮重複鍵名的 GitHub JSON 回傳值（實測省 `59.1%`），但不折疊初始 Schema。兩者串聯可以同時壓低冷啟動稅與多輪歷史雪球。

### 4. 為何 158 個 GitHub 工具會擊穿 Cursor 40 上限與 OpenAI 128 上限，哪些代理能解決？
用戶端對單次推論請求注入的工具宣告數量設有硬上限（Cursor 為 `40` 個，OpenAI / VS Code 為 `128` 個），全量 `github-mcp-server`（`158` 工具）單獨就會超標。透過代理把上游工具收斂為 2–5 個檢索／呼叫中繼工具——例如 `hardfence mcp-diet`（`mcp_discover` + `mcp_invoke`）、Atlassian `mcp-compressor`（`get_tool_schema` + `invoke_tool`）或 `mcpproxy-go`（`retrieve_tools`, `describe_tool`, `call_tool_*`）——即可讓用戶端穩定執行全量 GitHub 能力。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具評測**：[GitLab MCP（14,601 tok）](../tools/gitlab.md) · [Sentry MCP（90,743 tok）](../tools/sentry.md) · [Linear MCP（77,477 tok）](../tools/linear.md)
