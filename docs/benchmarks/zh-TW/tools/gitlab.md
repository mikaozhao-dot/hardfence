[English](../../en/tools/gitlab.md) | [簡體中文](../../zh-CN/tools/gitlab.md) | [繁體中文基準總覽](../index.md) · **分類導覽：** [開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# GitLab MCP Token 消耗實測：預設 40 工具吞掉 14,601 Token，開啟全量工具集可暴漲至 288 個

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、限制與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本地實測數據皆可透過 `uvx hardfence mcp-audit` 離線重現。

在企業內網或私有化研發流水線中，GitLab MCP 承擔著合併請求（Merge Request）評審、行內 Diff 批註、CI/CD Pipeline 排障、Issue 流轉與釋出管理等核心工作。單看表面，社群主流的 [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) 比動輒一百五十個工具的倉庫伺服器克制得多：在預設設定下，它暴露 **`40` 個核心工具，每輪消耗 `14,601` Token**，剛好卡在 Cursor 的 `40` 工具上限邊緣。

但對 `@zereight/mcp-gitlab` 做完本機 `stdio` 實測與 Schema 逐層解剖後，兩個真實隱患立刻暴露出來：第一，這 `40` 個預設工具依然擁有高達 **`365` Token/工具** 的平均密度（其中 `78.6%` 為深層 `inputSchema`），`minify_tool_schema()` 僅能砍掉 `24.2%`（剩餘 `11,068` Token）；第二，一旦透過環境變數打開 CI 流水線、Wiki 或全量工具集（`USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all`），註冊工具數會瞬間從 **`40` 個暴漲至最多 `288` 個**，直接擊穿各類用戶端上限並引爆冷啟動帳單。

---

## 數據來源邊界與實測總覽

- **數據來源**：**`本機實測`**（`local_measured`）
- **證據參照（`evidence_ref`）**：Local stdio probe (`mcp_probe.probe_server`): `GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **確定性 Token 估算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（全矩陣 50 篇統一計算標準）
- **動態工具集膨脹提示**：`40` 工具 / `14,601` Token 為 `@zereight/mcp-gitlab` 預設核心檔位；開啟 `USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all` 等開關後會擴展至最多 **`288` 個工具**（橫跨 23 個分類）。伺服器端內建的 `discover_tools` 描述甚至明確警告開發者謹慎使用 `GITLAB_TOOLSETS=all`（`"(loads ~all schemas)"`）。

| 實測指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **40** 個（預設） | 剛好頂住 Cursor `40` 上限；全開工具集後飆升至最多 **288** 個 |
| **原始 Schema 體積（`raw_tokens`）** | **14,601** tok/輪 | `48,794` 位元組緊湊 JSON 在第 1 輪即注入上下文前綴 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **365** tok/個 | 單工具密度高於 `github`（`308` tok/個） |
| **精簡後體積（`minified_tokens`）** | **11,068** tok/輪 | `minify_tool_schema()` 僅降 **-24.2%**，輸入參數樹佔比極高 |
| **折疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 經 `hardfence mcp-diet` 折疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-97.3%** | 預設檔 `14,601 -> 387` tok/輪；擴展工具集下省流幅度更高 |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 6 層巢狀 Diff 座標物件 + 可膨脹至 288 工具的目錄架構 |

對照工作站多伺服器基準（`davinci-resolve` 37 / `39,780`、`libtv` 70 / `38,413`、`chrome-devtools` 33 / `9,165`、`editroom` 44 / `8,502`、`gbrain` 9 / `3,471`，**5 項合計 193 個工具 = 99,331 tok/輪 → 折疊後 `387` tok/輪，`-99.6%`**），預設版 GitLab MCP（`14,601` tok）低於 `comfy-mcp`（`39` 個工具 ≈ `19,341` tok/輪），約為 `github`（`158` 工具 = `48,589` tok）的三成——但只要多掛一個其他 MCP 或開啟 Pipeline/Wiki 工具集，就立刻變成高耗能大戶。

---

## 為何 GitLab MCP 每輪燒掉 14,601+ Token？兩層機制拆解

### 第一層：`inputSchema` 深度（`78.6%`）與內建 `discover_tools` 的限制

拆解 `@zereight/mcp-gitlab` 預設 `40` 個工具的欄位構成：
- **`inputSchema`：`11,480` Token（佔比 `78.6%`）**——核心來自 MR 行內評論定位物件與多維度清單過濾參數。
- **`description`：`1,731` Token（佔比 `11.9%`）**（平均約 `43` tok/工具）。
- **`annotations`：`472` Token（`3.2%`）**、**`name`：`209` Token（`1.4%`）**，`outputSchema` 為 `0`。

值得一提的是，`@zereight/mcp-gitlab` 自帶了兩個中繼工具 `discover_tools` 與 `help`，把 23 個能力域（`core`、`merge_requests`、`issues`、`repositories`、`branches`、`projects`、`labels`、`ci`、`groups`、`pipelines`、`milestones`、`wiki`、`releases`、`tags`、`snippets`、`users`、`workitems`、`webhooks`、`search`、`variables`、`dependency_proxy`、`vulnerabilities`、`orbit`）做了分組說明；同時 **40/40 全量工具都內嵌了 `jmespath` 參數**，允許模型按需裁剪回傳欄位。

但為何預設啟動依然要繳 `14,601` Token？因為那 `40` 個核心工具仍全部直出在 `tools/list` 裡，內建 `discover_tools` 只是會話期動態啟用補充類別，並不能把常駐核心工具壓縮成 `387` Token 的微核心；在 Cursor 裡掛載 GitLab 後，哪怕再加一個 `filesystem`（16 工具 = 5,769 Token）或 `chrome-devtools`（33 工具 = 9,165 Token）就會立刻超出 `40` 工具上限。

#### `@zereight/mcp-gitlab` 最重的前 5 個工具（預設 40 工具檔位）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹成因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1,713** | **803** | 深度達 6 層的巢狀 `position` 物件（含 `base_sha`、`start_sha`、`head_sha`、`position_type`、`new_path`、`old_path`、`new_line`、`old_line` 及起訖 `line_range` 座標） |
| 2 | `list_issues` | **903** | **743** | 10 項 `order_by` 列舉、`issue_type`（`issue`/`incident`/`test_case`/`task`）、`scope`、`state`、`sort` 外加 15+ 過濾參數與 `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | 詳盡的 MR 篩選條件（`reviewer_id`、`approved_by_usernames`、`my_reaction_emoji`、`wip` 等）與 `jmespath` |
| 4 | `list_projects` | **518** | **472** | 可見性、成員權限、統計開關與檢索述詞 |
| 5 | `update_issue` | **499** | **412** | 多欄位 Issue 更新輸入參數（`state_event`、`labels`、`assignee_ids`、`milestone_id`、`due_date`） |

在日常研發中，等待 GitLab CI Runner 跑完超過 5 分鐘導致 Prompt Cache TTL 過期、切換特性分支、或拉起多個並行審查子代理，都會把 `14,601` Token（若開全量工具集則遠超此數）重新全額計入帳單。

### 第二層：`tools/call` 回傳值、`jmespath`、`16KB` 護欄與 `Terse`

在第二層（回傳值膨脹）上，`list_merge_requests`、`get_merge_request_diffs`、`list_issues` 與流水線日誌一旦不加收斂，就會吐出幾十 KB 乃至上百 KB 的 JSON（含海量使用者頭像、完整 Diff Hunk 與作業日誌）。`40/40` 工具內建的 `jmespath` 本意就是讓模型只投影必要欄位（如 `[].{iid:iid,title:title,state:state}`），但只要模型偷懶省略該參數，全量載荷就會在後續每一輪對話中滾雪球重播。此時：
- **`hardfence mcp-diet`** 會在 `mcp_invoke` 出口強制執行 **`16KB`（`16,384 B`）硬截斷護欄**並給出分頁／過濾提示，防止單次 Diff 直接衝垮會話。
- **`Terse`** 則在不截斷的前提下，對清單回傳的重複 JSON 鍵名執行 **`40%–80%+` 無損壓縮**，適合必須完整保留長清單紀錄的情境。

---

## 6 套主流 MCP 省 Token 方案公平對比

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 工作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本地代理）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端按需透過 `tool_search_tool_regex_20251119` / `bm25_20251119` 展開 | 初始降約 **~85%** | **綁定 Anthropic/Claude Code**（無法用於 Cursor/Codex）；不壓縮 Layer 2 回傳 JSON |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，多級壓縮 + `--shrinkfit`（>20,000 字元） | 初始省 **70%–97%** | 含原生編譯依賴；不含離線非 MCP 會話帳單剖析與快取雪崩診斷 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 編譯型 Go 單二進位（+ 內嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔離與 SARIF 掃描 | BM25 大幅降維，繞過 `40`/`128` 上限 | 常駐 Go 守護程序與審批流較重；不做 Layer 2 無損 JSON 壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 實體隔離與單工具開關 | 取決於人工拆分粒度 | 依賴 Docker/資料庫棧；**工作區內部不做單輪自動 BM25 折疊**；上游維護節奏放緩 |
| **Terse** | **第二層：回傳值** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`，往返驗證）+ 增量編碼 | GitHub API 實測省 **59.1%**；冗長 JSON 省 **40%–80%+** | **不折疊第一層 Schema**——預設 `14,601` Token（或 288 工具）仍會全量載入 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（固定 `387` tok/輪），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截斷護欄 + `token-autopsy` | GitLab 預設降 **-97.3%**（`14,601 -> 387`）；5 伺服器工作站 **-99.6%**（`99,331 -> 387`） | **僅支援 `stdio`**（無法代理自建遠端 HTTP/OAuth GitLab MCP 閘道）；強制 **Python >=3.11**；超 `16KB` 硬截斷而非無損編碼 |

### 部署邊界：`stdio` 本地處理程序 vs. 私有化 HTTP/OAuth GitLab MCP

許多企業團隊將 GitLab MCP 部署在內網 Kubernetes 閘道上，透過 Streamable HTTP 或 OAuth 接入用戶端。需要坦誠說明：**`hardfence` 目前僅支援本地 `stdio`**，不代理遠端 HTTP/OAuth；此類情境應優先選用 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**（若全員僅用 Claude Code 則可直接開啟 `defer_loading`）。而在本機執行 `npx -y @zereight/mcp-gitlab` 的 `stdio` 開發者，用 `hardfence mcp-diet` 即可把 `40` 個核心工具乃至開啟 Pipeline/Wiki 後的上百個工具統一壓平至 `387` Token/輪。

---

## 60 秒本地自測與選型落地建議

先核查自己當前是否開啟了擴展工具集，以及過去 7 天的真實消耗來源：

```bash
# 1. 唯讀掃描本地 stdio MCP 的 tools/list 帳單（0 聯網）
uvx hardfence mcp-audit

# 2. 複盤過去 7 天會話帳單（Schema 稅 vs MR Diff 重播 vs 快取擊穿）
uvx hardfence autopsy --days 7
```

**GitLab 情境快速選型：**
1. **預設 40 工具 + 僅用 Claude Code**：啟用 `defer_loading: true`，或在系統提示詞裡強制要求查詢清單時傳 `jmespath` 投影。
2. **多用戶端混用本地 `stdio`（Cursor `40` 上限須疊加其他 MCP，或開啟了 `USE_PIPELINE` / `288` 工具全集）**：用 **`hardfence mcp-diet`**（`14,601 -> 387` tok/輪，`-97.3%`）或 **`mcpproxy-go`** 折疊。
3. **私有化遠端 HTTP / OAuth GitLab MCP**：選用 **`mcp-compressor`** 或 **`mcpproxy-go`**。
4. **經常拉取完整 MR / Issue JSON 清單且不可接受截斷**：在折疊代理下疊加 **`Terse`** 與 `jmespath` 參數過濾。

---

## 常見問題（FAQ）

### 1. `@zereight/mcp-gitlab` 預設（`40` 工具 = `14,601` Token）與開啟 `USE_PIPELINE`、`USE_GITLAB_WIKI` 或 `GITLAB_TOOLSETS=all`（`288` 工具）差異有多大？
本機 `stdio` 實測預設核心設定暴露 **`40` 個工具 = `14,601` Token/輪**（單工具均值 `365` tok，精簡後 `11,068` tok）。但該伺服器透過環境變數控制 23 個業務域工具集，開啟流水線、Wiki 或 `GITLAB_TOOLSETS=all` 後工具數可擴展至最多 **`288` 個**——連內建 `discover_tools` 的說明文字都專門警告不要開啟 `GITLAB_TOOLSETS=all`（`"(loads ~all schemas)"`），以免 Schema 體積成倍暴漲並撐爆用戶端上限。

### 2. `@zereight/mcp-gitlab` 已經自帶 `discover_tools` 和 `jmespath`，為何還要在前面加 `mcp-diet`（`387` Token）或 `mcp-compressor`？
因為內建 `discover_tools` 是會話內動態載入擴展模組的輔助工具，並不會把預設常駐的那 `40` 個核心工具（包含 `1,713` Token 的 `create_merge_request_thread` 與 `903` Token 的 `list_issues`）從 `tools/list` 裡拿掉——首輪依然白繳 `14,601` Token，且在 Cursor 裡剛好頂滿 `40` 工具上限。前置 `mcp-diet` 後，初始暴露面直接收斂為 `387` Token/輪（`-97.3%`），同時 `mcp_invoke` 仍可透傳 `jmespath` 參數。

### 3. 本地 `stdio` 與遠端 HTTP/OAuth GitLab MCP 在選型上有什麼區別？
`hardfence` 的 `mcp-diet` 僅支援本地 `stdio`（如 `npx -y @zereight/mcp-gitlab`）並要求 Python `>=3.11`，優勢是零外部依賴與自帶 `token-autopsy` 會話稽核；如果你的 GitLab MCP 部署在企業內網遠端 HTTP/SSE/OAuth 閘道後方，請使用原生支援遠端傳輸的 **Atlassian Labs `mcp-compressor`** 或 **`mcpproxy-go`**。

### 4. 在 `list_merge_requests` 和 `get_merge_request_diffs` 上，`jmespath`、`Terse` 和 `hardfence` 的 `16KB` 截斷怎麼配合？
`jmespath`（40/40 工具皆支援）在伺服器端產生回傳值前先做欄位裁剪；如果模型忘記傳 `jmespath` 或請求了巨型程式碼 Diff，**`hardfence mcp-diet`** 會用 **`16KB`（`16,384 B`）硬截斷護欄**保底並給出分頁提示；若你需要在不遺失尾部紀錄的前提下盡量壓小結構化 JSON 清單，可在第一層折疊代理下方疊加 **`Terse`** 實現 `40%–80%+` 無損壓縮。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具實測**：[GitHub MCP（48,589 tok）](../tools/github.md) · [Jira MCP（22,490 tok）](../tools/jira.md) · [Kubernetes MCP（7,094 tok）](../tools/kubernetes.md)
