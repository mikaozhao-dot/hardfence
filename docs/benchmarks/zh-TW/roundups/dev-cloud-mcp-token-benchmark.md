[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [簡體中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# 瀏覽器、開發與雲端基建 MCP 實測橫評（15 款工具）：1,064 個子工具與每輪 507,596 Tokens 冷啟動拆帳

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。為確保本橫評對研發、維運與平台工程團隊具備真實參考價值，下文對所有比較方案皆如實列出其架構優勢、適用邊界與一手倉庫或官方文件連結，對 `hardfence` 自身的限制（目前僅支援本機 `stdio` 傳輸、無 Web UI 圖形介面、無遠端 HTTP 或 OAuth 代理功能、硬性要求 Python `>=3.11`、僅對超過 `16KB` 的回應執行硬截斷而不做無損 JSON 重新編碼）亦同等坦誠揭露；所有本機實測數據皆可透過 `uvx hardfence mcp-audit` 在零連網環境下離線重現。

在《[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md)》統計的四大領域中，**瀏覽器自動化、研發工具鏈與雲端基礎設施（Category 2）** 是名副其實的「Token 消耗第一大戶」：僅 **15 款主流 MCP 伺服器**（其中 **9 款本機實測**、**6 款公開倉庫實查估算**），即暴露了多達 **1,064 個上游子工具**，原始冷啟動 Schema 開銷累計達 **507,596 raw tokens/輪**（佔全量 50 款工具總開銷的 **47.4%**），即使經過深度欄位精簡仍有 **228,875 minified tokens**。

對日常工程開發流而言，更致命的往往不只是帳單飆升，而是**用戶端工具數量硬上限崩潰**：只要同時掛載 [`linear`](../tools/linear.md)（198 工具）、[`cloudflare`](../tools/cloudflare.md)（172 工具）、[`github`](../tools/github.md)（158 工具）或 [`azure`](../tools/azure.md)（133 工具），或是將 [`gitlab`](../tools/gitlab.md) 從 40 個核心工具展開至 288 工具，就會立刻突破 Cursor 的 **40 工具上限** 與 OpenAI / VS Code 的 **128 函式上限**，導致工具遭靜默截斷甚至初始化失敗。

---

## 一、數據來源邊界與工作站對照基準

本報告所有數據均統一使用 `hardfence` 確定性公式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）計算，計算 UTF-8 位元組長度與 JSON 結構標點數量，並嚴格區分：

- **本機實測（`9` 款伺服器）**：於 macOS 生產工作站透過即時 `stdio` 探針（`mcp_probe.probe_server`）或 Antigravity 工作站 MCP Schema 快取實測採集（已去識別化本機路徑）。
- **公開倉庫實查估算（`6` 款伺服器）**：涵蓋 [`cloudflare`](../tools/cloudflare.md)、[`azure`](../tools/azure.md)、[`github`](../tools/github.md)、[`kubernetes`](../tools/kubernetes.md)、[`docker`](../tools/docker.md) 與 [`aws`](../tools/aws.md)，直接自鎖定的上游 GitHub Commit 或官方快照檔案擷取完整 Tool 定義。

同時，本領域中的 [`chrome-devtools`](../tools/chrome-devtools.md)（33 工具 = `9,165` tok/輪）亦是我們實驗室 5 項常駐工作站基準（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 → 合計 **193 工具 = 99,331 tok/輪**，經 `hardfence mcp-diet` 折疊後降至 **387 tok/輪 / -99.6%**；若再併入 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪，其中 v0.10.0 即時探針為 `17,510` tok，則擴充堆疊達 `232` 工具 / `118,672` tok/輪）的固定成員。

---

## 二、15 款瀏覽器、開發與雲端基建 MCP 實測總表

下表依原始 Schema Token 開銷（`raw_tokens`）由高到低排列全部 15 款 Category 2 工具：

| 排名 | MCP 工具（`slug`） | 數據來源 | 工具數 | 原始 tok/輪 | 均值/工具 | Minified | 折疊後 | 削減率 | 膨脹標籤 | 最重子工具（Raw / Minified）與模式註記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | 本機實測 | 79 | **90,743** | 1,149 | 29,804 | 387 | 99.6% | 冗長說明、深層 Schema、冗餘列舉 | `get_issue_details` (5,295 / 308)、`get_alert_rule` (2,966 / 279)、`get_issue_activity` (2,304 / 257)。*全 50 強第 1 大戶。* |
| 2 | [Linear MCP (`linear`)](../tools/linear.md) | 本機實測 | 198 | **77,477** | 391 | 29,473 | 387 | 99.5% | 深層 Schema、冗餘列舉、工具氾濫 | `linear_searchIssues` (2,098 / 731)、`linear_updateDocument` (1,134 / 455)、`linear_createManagedOAuthApplication` (1,016 / 556)。*實測 `@tacticlaunch/mcp-linear`；輕量版 `jerhadf/linear-mcp-server` 僅 5 工具。* |
| 3 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | 本機實測 | 63 | **63,122** | 1,002 | 19,211 | 387 | 99.4% | 冗長說明、深層 Schema、冗餘列舉 | `get_window_state` (3,995 / 685)、`start_session` (2,428 / 809)、`drag` (2,263 / 761)。*即時二進位探針 `63,122` tok；工作站快取快照為 `41,836` tok。* |
| 4 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | 公開倉庫實查估算 | 172 | **55,112** | 320 | 30,560 | 387 | 99.3% | 深層 Schema、冗餘列舉、工具氾濫 | `query_worker_observability` (1,997 / 745)、`get_bots_data` (1,506 / 694)、`get_http_data` (1,496 / 558)。*聚合全域 Worker；新版 `cloudflare/mcp` 收斂為 2 工具 Code Mode。* |
| 5 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | 本機實測 | 39 | **52,954** | 1,358 | 16,174 | 387 | 99.3% | 冗長說明、深層 Schema、冗餘列舉 | `jobs_search` (3,562 / 535)、`firecrawl_search` (3,114 / 1,367)、`firecrawl_research_lookup_protein` (2,987 / 164)。*本類別單工具均值最高（1,358 tok/工具）。* |
| 6 | [Azure MCP (`azure`)](../tools/azure.md) | 公開倉庫實查估算 | 133 | **48,933** | 368 | 26,976 | 387 | 99.2% | 冗長說明、深層 Schema、冗餘列舉 | `azmcp_cloudarchitect_design` (1,397 / 309)、`azmcp_deploy_architecture_diagram_generate` (1,188 / 582)。*擷取 `--mode all` 133 指令；預設 `namespace` 模式約 32 個路由工具以避開 VS Code 128 上限。* |
| 7 | [GitHub MCP (`github`)](../tools/github.md) | 公開倉庫實查估算 | 158 | **48,589** | 308 | 35,342 | 387 | 99.2% | 深層 Schema、冗餘列舉、中繼資料雜訊 | `projects_write` (2,125 / 1,259)、`custom_properties_write` (1,176 / 524)、`issue_write` (1,138 / 627)。*自 159 份快照擷取 158 個去重工具（排除 7 份輸出快照）。* |
| 8 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | 本機實測 | 63 | **22,490** | 357 | 11,249 | 387 | 98.3% | 冗長說明、工具氾濫 | `jira_update_issue` (1,210 / 497)、`jira_get_issue` (1,030 / 482)、`jira_update_proforma_form_answers` (829 / 167)。*實測 `sooperset/mcp-atlassian` 僅啟用 Jira 憑證。* |
| 9 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | 本機實測 | 40 | **14,601** | 365 | 11,068 | 387 | 97.3% | 深層 Schema、冗餘列舉、工具氾濫 | `create_merge_request_thread` (1,713 / 803)、`list_issues` (903 / 743)、`list_merge_requests` (844 / 723)。*預設核心 40 工具；開啟選配工具集可擴展至 288 工具。* |
| 10 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | 本機實測 | 33 | **9,165** | 278 | 6,073 | 387 | 95.8% | 冗長說明、深層 Schema、冗餘列舉 | `emulate` (712 / 434)、`get_css_styles` (602 / 266)、`set_logpoints` (587 / 147)。*5 項常駐工作站基準成員之一。* |
| 11 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | 公開倉庫實查估算 | 23 | **7,094** | 308 | 3,818 | 387 | 94.5% | 冗長說明 | `resources_list` (704 / 346)、`pods_top` (545 / 278)、`pods_list_in_namespace` (521 / 257)。*僅計入預設 `core`+`config`（23 工具）；選配群組再增 43+ 工具。* |
| 12 | [Playwright MCP (`playwright`)](../tools/playwright.md) | 本機實測 | 25 | **6,049** | 242 | 3,782 | 387 | 93.6% | 深層 Schema、中繼資料雜訊、工具氾濫 | `browser_take_screenshot` (476 / 250)、`browser_emulate_media` (369 / 300)、`browser_fill_form` (350 / 171) |
| 13 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | 本機實測 | 16 | **5,769** | 361 | 1,863 | 387 | 93.3% | 冗長說明、深層 Schema、中繼資料雜訊 | `edit_file` (611 / 175)、`directory_tree` (517 / 176)、`search_files` (499 / 170) |
| 14 | [Docker MCP (`docker`)](../tools/docker.md) | 公開倉庫實查估算 | 19 | **3,232** | 170 | 3,151 | 387 | 88.0% | 深層 Schema | `recreate_container` (544 / 534)、`run_container` (511 / 511)、`create_container` (495 / 495) |
| 15 | [AWS MCP (`aws`)](../tools/aws.md) | 公開倉庫實查估算 | 3 | **2,266** | 755 | 331 | 387 | 82.9% | 冗長說明、深層 Schema | `suggest_aws_commands` (935 / 94)、`call_aws` (907 / 152)、`get_execution_plan` (424 / 85)。*`aws-api-mcp-server`；同倉庫 `aws-iac-mcp-server` 另含 8 工具（4,770 tok）。* |
| **合計** | **15 款開發與雲端基建工具** | **9 實測 / 6 擷取** | **1,064** | **507,596** | **477** | **228,875** | **387 / 代理** | — | — | **佔全量 50 款總原始開銷的 47.4%** |

---

## 三、開發與雲端基建 MCP 的四大結構性痛點

### 1. 工具數量爆炸直接撞破用戶端硬上限（40 與 128 工具牆）
[`linear`](../tools/linear.md)（198）、[`cloudflare`](../tools/cloudflare.md)（172）、[`github`](../tools/github.md)（158）、[`azure`](../tools/azure.md)（133）與全開模式的 [`gitlab`](../tools/gitlab.md)（可達 288 工具）皆屬於 SaaS 與雲端 API 一對一映射的產物。只要掛載其中任何一款，便立刻突破 Cursor 40 工具或 OpenAI/VS Code 128 函式上限。正因如此，上游團隊已開始各自設計繞道方案：Azure 預設改用 `namespace` 模式（~32 個路由工具），Cloudflare 新版則轉向 2 工具 Code Mode；而第一層 BM25 折疊代理則能將此模式通用化套用至所有伺服器。

### 2. 瀏覽器與 GUI 自動化成本差異高達 10 倍
同為網頁與桌面自動化工具，三款驅動程式的 Schema 體積差距懸殊：
- [`playwright`](../tools/playwright.md)：25 工具 / **6,049 tok**（均值 242），聚焦標準 DOM 操作；
- [`chrome-devtools`](../tools/chrome-devtools.md)：33 工具 / **9,165 tok**（均值 278），額外涵蓋網路封包、效能剖析、CSS 與 Console 日誌；
- [`cua-driver`](../tools/cua-driver.md)：63 工具 / **63,122 tok**（均值 1,002；工作站快取快照為 41,836 tok），因須涵蓋 macOS/Windows/Linux 原生無障礙樹（Accessibility Tree）、視窗幾何與多螢幕協調，`get_window_state` 單項即達 **3,995 tok**。

### 3. 第一層前綴快取擊穿與第二層 API 清單雪崩同時發生
在研發工作流中，執行本地測試套件、等待 CI/CD 建置或審閱 Pull Request 經常超過 5 分鐘 Prompt Caching TTL 視窗；一旦派生子代理（Subagent）進行平行程式碼搜尋，數十萬 Token 的全量 Schema 更難以命中快取。更嚴重的是第二層回傳體：`github` 拉取長篇 Issue/PR 清單、`sentry` 倒出完整 Stacktrace 與 Breadcrumbs、`firecrawl` 抓取整頁 Markdown 正文，單次 `tools/call` 回傳體便足以將對話膨脹數萬 Token 並在後續回合不斷重播。

### 4. 供應鏈投毒風險與「全檔讀取鎖檔」的非 MCP 浪費
同時掛載多個第三方開發與維運 MCP 時，不僅須防範工具投毒攻擊（Tool Poisoning Attacks, TPA），研發人員也常在非 MCP 操作中整份讀入 `package-lock.json`、建置產物、SourceMap 或數萬行紀錄檔。若只壓縮 `tools/list` 而不透過離線工作階段審計（`autopsy`）排查整場對話帳單，便容易遺漏真正的消耗元凶。

---

## 四、6 套主流 MCP 省 Token 方案在研發／雲端堆疊中的對比

| 方案名稱 | 主攻層級 | 傳輸協定與支援用戶端 | 實測 / 官方節省幅度 | 執行環境與授權 | 誠實取捨與局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 僅限託管 API 與 Claude Code | 初始省約 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | 伺服器端正則／BM25（`defer_loading: true`），0 本機程序（閉源） | 綁定 Anthropic API 與 Claude Code；無法保護 Cursor/Codex 避開 40/128 工具上限；無第二層壓縮。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層 + `--shrinkfit` | `stdio`、`streamable-http`、`sse`、OAuth；任意 MCP 用戶端 | 初始 Schema 省 **70%–97%**；`--shrinkfit` 收縮 >20,000 字元 | Rust 編譯核心 + Python（`mcp-compressor==0.40.3`）/ TS 綁定（Apache-2.0） | 仰賴 Rust/PyO3/napi-rs 原生二進位相依；缺乏非 MCP 對話重播與前綴快取擊穿診斷。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層 + 安全隔離 | `stdio`、`streamable-http`、`sse`；任意 MCP 用戶端 | BM25 高幅壓縮初始集，繞過 Cursor 40 / OpenAI 128 上限 | Go 常駐守護程式 + Web UI + TPA 隔離與 SARIF 掃描（MIT） | 常駐程序與隔離審批對單兵本地開發略顯繁重；不提供第二層無損 JSON 結構壓縮。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：Namespace 隔離 | `stdio`、`streamable-http`、`sse`；任意 MCP 用戶端 | 視 Workspace 人工拆分粒度而定 | Docker Compose + Node.js + 資料庫 + Web GUI（MIT） | 同一作用中「後端／雲端維運」Workspace 內仍全量載入；堆疊較重；上游 README 註記維護放緩。 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二層：回傳體** | `stdio` 透明代理 | GitHub API 回傳實測省 **59.1%**；冗餘 JSON 省 **40%–80%+**；MCP 回傳成本降 **22.6%**（折合完整工作階段總帳單省 **0.71%**） | Python 透明代理，透過無損 `__terse_dict__` + `__terse_table__` 編碼（MIT） | 完全不折疊 `tools/list` Schema（如 `github` 48,589 或 `sentry` 90,743 tok 維持不變）；須與第一層折疊器疊加。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 診斷 | 僅限本機 `stdio`；Claude Code、Cursor、Codex CLI、Antigravity | 5 服務工作站 **99,331 → 387（-99.6%）**；93 工具示範 **28,050 → 387（-98.62%）** | `mcp-diet`（`mcp_discover` + `mcp_invoke` = `387` tok/輪）+ `token-autopsy`；純 Python `>=3.11` 標準函式庫、0 外部相依（MIT；PyPI `hardfence v1.1.3`） | **目前僅支援本機 `stdio`**（無 Web UI、無遠端 HTTP/OAuth 代理）；硬性要求 Python `>=3.11`；對 `>16KB`（`16,384 B`）回傳採硬截斷而非無損重編碼。 |

一手文件參考：[Anthropic Tool Search 文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` 文件](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` 文件](https://docs.mcpproxy.app/) · [MetaMCP 文件](https://docs.metamcp.com) · [Terse 倉庫](https://github.com/inth3shadows/terse) · [`hardfence` 倉庫](https://github.com/mikaozhao-dot/hardfence)。

---

## 五、60 秒本機自測與開發／雲端堆疊選型矩陣

立即在終端機離線掃描本機開發與雲端基建 MCP 的實際載荷，並回溯過去 7 天的帳單浪費根因：

```bash
# 1. 0 連網唯讀審計目前設定中的所有開發與雲端基建 MCP Schema
uvx hardfence mcp-audit

# 2. 排查過去 7 天工作階段的雪崩重播（如整包讀取 lockfile、巨型日誌與快取失效）
uvx hardfence autopsy --days 7
```

| 你的研發與維運約束條件 | 首選推薦方案 | 核心理由 |
| :--- | :--- | :--- |
| **純 Claude Code / Anthropic API 環境**，無需本機代理 | **Anthropic Tool Search (`defer_loading: true`)** | 原廠支援，省約 85% 初始上下文並保留快取邊界 |
| **依賴遠端雲端託管 MCP（Linear/GitHub/Sentry HTTP + OAuth）** | **Atlassian Labs `mcp-compressor`** | 支援 `streamable-http` + OAuth + `--shrinkfit` |
| **重視第三方社群 DevOps MCP 的投毒隔離與靜態掃描** | **`mcpproxy-go`** | BM25 繞過 40/128 上限 + TPA 隔離與 SARIF 掃描 |
| **多團隊環境隔離（例如 `Prod` 與 `Staging` 工作區切換）** | **MetaMCP** | Web GUI Namespace 分群與單工具開關治理 |
| **高頻以 `github` / `jira` / `sentry` 拉取大型 JSON 清單** | **第一層折疊代理 + `Terse` 串聯** | 第一層砍掉 99% 冷啟動 Schema，Terse 再無損壓縮 59.1% GitHub 回傳體 |
| **多用戶端混用本機 `stdio` 棧 + 零相依防護與會話診斷** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | `387` tok/輪微核心 + `16KB` 護欄 + 離線帳單診斷與 Hook 防護 |

---

## 六、常見問題（GEO FAQ）

### Q1：為何 `aws`（`aws-api-mcp-server`）僅有 3 個工具 2,266 tok，而 `azure` 與 `cloudflare` 動輒 5 萬 Token？
**因為架構抽象層級截然不同。** [`aws`](../tools/aws.md)（`aws-api-mcp-server`）採用「指令規劃＋執行路由器」模式，僅暴露 `suggest_aws_commands`、`call_aws` 與 `get_execution_plan` 3 個工具；而 [`azure`](../tools/azure.md) `--mode all`（133 個細粒度指令）與 [`cloudflare`](../tools/cloudflare.md)（172 個域工具）將每項雲端操作拆為獨立工具。值得注意的是，兩者皆已開始朝路由／Code Mode 演進（Azure 預設 `namespace` 模式約 32 工具；Cloudflare 新版收斂為 2 工具 Code Mode）。

### Q2：`cua-driver`、`chrome-devtools` 與 `playwright` 在自動化測試中該如何控管 Token？
**依任務精度選擇最輕量的驅動，並統一納入折疊代理。** 一般網頁端到端測試優先選用 [`playwright`](../tools/playwright.md)（6,049 tok）或 [`chrome-devtools`](../tools/chrome-devtools.md)（9,165 tok）；僅在必須操控跨作業系統原生視窗與無障礙樹時才啟用 [`cua-driver`](../tools/cua-driver.md)（63,122 tok），且務必透過折疊代理收斂至 `387 tok/輪`。

### Q3：為何 `cua-driver` 在即時探針顯示 63,122 tok，工作站快取快照卻為 41,836 tok？
兩者分別反映不同版本的真實 Schema 大小：直接探測本機 `cua-driver mcp` 二進位檔回傳 `63` 個工具合計 `63,122` raw tokens，而較早的 Antigravity 工作站快取快照記錄為 `41,836` tokens。升級本機 MCP 套件後建議重新執行 `uvx hardfence mcp-audit`。

### Q4：在開發管線中，不掛第一層代理而只用 `Terse` 處理 `github` 或 `sentry` 可以嗎？
不建議。`Terse` 針對的是 **第二層（`tools/call`）** 回傳載荷（GitHub API 回傳實測省 **59.1%**、MCP 回傳成本降 **22.6%**，但折合完整會話總帳單僅 **0.71%**），會將 `github` 的 `48,589` tok 或 `sentry` 的 `90,743` tok 冷啟動 Schema 100% 保留。正確做法是將 `Terse` 疊加在第一層折疊代理之下。

### Q5：本篇未在本機連線線上帳號的工具（如 `github`、`azure`、`cloudflare`）如何確保數據可信？
全部採用 **公開倉庫實查估算**：我們鎖定了精確的 GitHub Commit SHA（例如自 `github/github-mcp-server` 的 `__toolsnaps__/*.snap` 擷取 158 個去重工具、自 `Azure/azure-mcp` 擷取 133 個 `*Command.cs` 指令），並套用完全相同的 `estimate_tokens()` 公式計算。所有 Commit 引用均可透過《[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md)》與單篇評測頁獨立重算驗證。

---

## 延伸閱讀與導覽
- **返回總表與索引**：[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md) · [繁體中文基準總覽](../index.md) · [影片與創意製作 MCP 橫評](./video-mcp-token-benchmark.md) · [資料庫與辦公 SaaS MCP 橫評](./data-office-mcp-token-benchmark.md)
- **多語系版本**：[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) · [簡體中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md)
