**語言：** [English](../../en/tools/azure.md) | [簡體中文](../../zh-CN/tools/azure.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Azure MCP（`Azure/azure-mcp`）Token 消耗評測：133 個工具、40.1% 重複驗證樣板與用戶端上限突破

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 開源授權；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。下文對所有同類方案均如實列出優勢與適用邊界，也坦誠寫明 `hardfence` 的真實短板：目前僅支援本機 `stdio`（無 Web GUI、無遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `>=3.11`，且對超長回傳體執行 `16KB`（`16,384` 位元組）硬截斷而非無損 JSON 壓縮。所有指標皆可使用 `uvx hardfence mcp-audit` 在本機離線複核。

> **數據來源邊界——公開倉庫實查估算（`public_repo_extracted`）**：鑑於線上呼叫 Azure MCP 需要已授權的 Azure 訂閱憑證，本文全部數值均擷取自上游公開儲存庫 [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp)（commit `54f04ab1ade20b4adc4955cffea0833788307596`，路徑 `areas/*/src/*/Commands/**/*Command.cs`、`*Setup.cs` 與 `*OptionDefinitions.cs`），並嚴格採用 `hardfence` 確定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 測算，而非帶雲端憑證的即時探針輸出。

---

## 核心結論與評測快照

當以完整操作模式（`--mode all`，由 `CommandFactoryToolLoader` 載入）啟動 [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) 時，它會一次性向 AI 用戶端暴露橫跨 **32 個 Azure 服務域的 `133` 個獨立工具**（涵蓋 `storage`、`keyvault`、`loadtesting`、`monitor`、`mysql`、`postgres`、`appconfig`、`kusto`、`deploy`、`servicebus`、`sql`、`workbooks`、`cosmos`、`foundry`、`redis`、`search` 等）。

這 **`133` 個工具在第一輪就會吞掉 `48,933` 個原始 Token**——單工具平均 `368` Token，直接佔據標準 200k 上下文視窗的將近四分之一。更致命的是，`133` 個工具數量會同時**突破 Cursor 的 40 工具上限、OpenAI 的 128 函式上限以及 VS Code 的 128 工具上限**。微軟之所以在預設組態中提供 `namespace` 模式（`ServerToolLoader`）將指令摺疊為約 32 個命名空間路由工具，正是為了規避 128 工具硬性限制。

| 指標項 | 實查數值 | 說明 |
|---|---:|---|
| **數據來源邊界** | `公開倉庫實查估算` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **註冊工具數（`--mode all`）** | `133` | 涵蓋 `32` 個 Azure 服務域（`namespace` 模式降至 ~32 路由） |
| **原始每輪 Schema 開銷** | `48,933` tok/輪 | 直接突破 Cursor 40 及 OpenAI / VS Code 128 上限 |
| **單工具平均體積** | `368` tok | 大量重複的訂閱與驗證參數拉高平均體積 |
| **精簡後 Schema 體積** | `26,976` tok | 剝離文案後僅降 `-44.9%`，`133` 個工具總數依然超限 |
| **摺疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | `mcp_discover` + `mcp_invoke` 固定微核心（**`-99.2%`**） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 僅 3 個公共參數重複定義就浪費 `19,645` Token（`40.1%`） |

放到真實工作站維度來看：我們先前對 5 個常駐服務（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`）的工作站基準合計是 **`193` 工具 = `99,331` tok/輪**（摺疊後 `387` tok/輪，`-99.6%`；另有 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪）。也就是說，僅僅開啟一個 `--mode all` 的 Azure MCP，就已經燒掉了整套 5 服務工作站將近一半的冷啟動額度——一旦再同時掛上 [Cloudflare MCP](../tools/cloudflare.md)（`55,112` Token）、[Kubernetes MCP](../tools/kubernetes.md)（`7,094` Token）或 [AWS MCP](../tools/aws.md)（`2,266` Token），上下文空間瞬間見底。

---

## 架構特徵、`namespace` 模式權衡與 `top_heavy_tools` 明細

`Azure/azure-mcp`（`--mode all`）中體積最大的前 5 個工具如下，集中體現了「字串內嵌 JSON Schema」與「監控查詢多維參數」兩類膨脹病灶：

| 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 核心膨脹成因 |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1,397` | `309` | `-77.9%` | 在 `state.description` 字串中直接嵌入完整原始 JSON Schema |
| `azmcp_deploy_architecture_diagram_generate` | `1,188` | `582` | `-51.0%` | 工作區掃描長指令 + 多欄位應用拓撲輸入參數 |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42.4%` | 壓測組態複雜參數 + 公共驗證與訂閱欄位重複 |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53.0%` | KQL 查詢提示文案 + 工作區與資源參數 + 公共欄位 |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25.6%` | 指標過濾/聚合定義 + 重複選項樣板欄位 |

順著擷取出的 C# 指令原始碼與 JSON Schema 往下查，能看到四個非常具體的工程真相：

1. **全量體積的 `40.1%`（`19,645` Token）在重複貼上同一個 3 件套**：由於每個子指令都各自完整展開了公共 CLI 選項，`resource-group` 在 **`132/133` 個工具**裡重複出現，`auth-method`（`'credential'`、`'key'`、`'connectionString'`）在 **`128/133` 個工具**裡重複出現，`subscription` 在 **`115/133` 個工具**裡重複出現。光這三個完全相同的屬性定義，就在目錄中白白消耗了 **`19,645` 個 Token**。
2. **字串裡硬塞整份 JSON Schema**：在 `azmcp_cloudarchitect_design` 中，`state` 參數的類型明明是 `"string"`，它的 `description` 卻直接內嵌了一份完整的巢狀 JSON Schema 字串（包含 `architectureComponents`、`architectureTiers`、`requirements.explicit/implicit/assumed`、`confidenceFactors`），把單個工具推到了 `1,397` 原始 Token（精簡後 `309`）。
3. **`--mode all` 與預設 `namespace` 模式的真實取捨**：Azure MCP 預設 `ServerToolLoader` 會把 133 個指令壓縮進 ~32 個命名空間路由工具以躲開 VS Code 的 128 工具牆。這解決了用戶端報錯問題，但代價是仍要在初始上下文裡常駐 ~32 個路由工具，且模型在進入二級命名空間前無法直接搜尋葉子工具參數。相比之下，`hardfence mcp-diet` 等 BM25 摺疊代理直接索引全部 133 個原子工具的完整簽章，同時把每輪固定前置體積鎖死在 **`387` Token（`-99.2%`）**。
4. **為什麼只做 `minify_tool_schema()` 救不了 Azure MCP**：雖然確定性精簡把 `48,933` 壓到了 `26,976` Token（`-44.9%`），但每輪 2.7 萬 Token 依然沉重，且 **`133` 個工具數量一個沒少**——Cursor（`40` 上限）和 OpenAI/VS Code（`128` 上限）照樣拒載或截斷。

---

## 兩層成本機制：Schema 重複負擔與遙測大回傳體

### 第一層：用戶端工具數紅線與快取失效雪崩
在 Azure 維運任務中，第一層痛點不僅在於昂貴，更在於「不可用」：
- **硬性截斷風險**：在 Cursor 或 OpenAI 相容用戶端裡掛載 `--mode all` 時，`storage`（15）、`keyvault`（10）、`monitor`（8）、`loadtesting`（8）、`mysql`（8）、`postgres`（8）等大量工具要麼報錯失敗，要麼被強制裁剪。
- **5 分鐘快取 TTL 過期反噬**：建立 Cosmos DB 帳戶、執行 Load Testing 壓測或等待 `azd up` 部署往往超過 5 分鐘。快取一過期，下一輪任何簡單追問都會觸發近 4.9 萬 Token 的全量 Cache Write。

### 第二層：`tools/call` 遙測與列表回傳體雪崩
一旦開始呼叫查詢類工具，第二層回傳體膨脹會迅速接管上下文消耗：
- **`azmcp_deploy_app_logs_get`**：預設 **`limit: 200` 行日誌**，其自身 Schema 描述甚至主動提醒模型調整 `limit`，*「以避免擷取的日誌觸及 Token 上限」*。
- **`azmcp_monitor_resource_log_query`、`azmcp_monitor_metrics_query` 與 `azmcp_kusto_*`**：未設邊界的 KQL 查詢與時間序列指標陣列單次即可回傳數十 KB 的巢狀表格 JSON。
- **`azmcp_cosmos_database_container_item_query` 與 `azmcp_role_assignment_list`**：寬範圍權限列表或未做欄位投影的 Cosmos 文件查詢會向對話歷史注入海量中繼資料，並在後續每一輪持續重播。

---

## 6 套 MCP 省 Token 方案公平對比表

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 Azure 團隊的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有；Anthropic API / Claude Code（`0` 本機程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初始約省 **~85%** | 僅限 Claude 生態；無法跨端解決 Cursor 40 / OpenAI 128 工具上限；不壓縮 Layer 2 回傳體 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；可調壓縮檔位 + 可選 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴原生編譯二進位檔；缺乏離線非 MCP 工作階段帳單鑑識與快取失效分析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單一二進位守護程式 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | BM25 檢索（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例 BM25 削減（徹底繞過 40/128 上限） | 常駐守護程式與隔離審批鏈條偏重；無 Layer 2 無損 JSON 壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker Compose + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離服務組，支援單工具開關與覆寫 | 取決於人工工作區拆分粒度 | 需維護 Docker 與資料庫；**同一 Azure 工作區內不做單輪自動摺疊**；上游維護放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回傳體 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一層摺疊（133 個工具與 48,933 Token 原封不動）；須疊在摺疊代理之下 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截斷 + `token-autopsy` | Azure 實查降 **`99.2%`**（`48,933 → 387`）；5 項工作站降 **`99.6%`**（`99,331 → 387`） | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截斷會裁掉超長 KQL/Cosmos 尾端行 |

### Azure 團隊如何客觀權衡取捨
- **單靠 MetaMCP 解決不了 Azure 內部膨脹**：把 Azure 劃進獨立 Workspace 確實能防止它污染日常開發環境，但一旦切進 Azure Workspace，133 個 `--mode all` 工具依舊全量載入，仍會觸發 40/128 牆。
- **什麼時候 `mcp-compressor` 與 `mcpproxy-go` 比 `hardfence` 更強**：如果你們企業透過遠端 Streamable HTTP / SSE 接入帶 Entra ID / OAuth 驗證的 Azure MCP 託管端點，或者需要 `mcpproxy-go` 的 TPA 工具防投毒隔離與寫/破壞性操作分離審批（`call_tool_destructive`），支援 HTTP 與 OAuth 的 `mcp-compressor` 或 `mcpproxy-go` 是更穩妥的選擇，純 `stdio` 的 `hardfence` 無法代理遠端 HTTP 閘道器。
- **什麼時候選 `hardfence` + `Terse` 組合**：如果你在本機用 `stdio` 跑 `azure-mcp` 搭配 Kubernetes、AWS 或 Git，希望零依賴把 `48,933` Token 直接壓平到 `387` tok/輪（`-99.2%`）並繞開 Cursor 40 與 VS Code 128 上限，選 `hardfence mcp-diet`；若業務頻繁讀取完整 KQL 日誌或 Cosmos JSON 陣列且不能接受 `16KB` 截斷丟行，在底層疊加 **Terse** 即可實現無損回傳壓縮。

---

## 60 秒本機自測與選型矩陣

```bash
# 1. 離線估算每個本機 stdio MCP Server 的冷啟動開銷（0 聯網）
uvx hardfence mcp-audit

# 2. 剖析近 7 天真實工作階段究竟是 Schema 負擔還是 KQL/日誌回傳體燒穿了額度
uvx hardfence autopsy --days 7

# 3. 將 133 工具的 stdio 目錄摺疊至 387 tok/輪（支援隨時一鍵還原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Azure 場景選型清單
1. **在 Cursor（40 工具上限）或 OpenAI / VS Code（128 上限）中使用 `azure-mcp --mode all`**：必須前置一層摺疊代理（**`hardfence mcp-diet`**、**`mcpproxy-go`** 或 **`mcp-compressor`**），否則可直接切回 `--mode namespace`。
2. **使用遠端 HTTP / OAuth 託管版 Azure MCP**：選擇 **`mcp-compressor`** 或 **`mcpproxy-go`**。
3. **高頻執行 `azmcp_monitor_*`、`azmcp_kusto_*` 或 `azmcp_cosmos_*` 大表格查詢**：在第一層摺疊代理之下疊加 **Terse**，將重複 JSON 鍵名無損壓縮 40%–80%+。
4. **純 Claude Code 單一用戶端**：直接啟用 **Anthropic Tool Search（`defer_loading: true`）**。
5. **本機 `stdio` 多雲堆疊、追求零外部依賴與工作階段帳單鑑識**：選用 **`hardfence`**（`mcp-diet` + `token-autopsy`）。

---

## 常見問答（FAQ）

### 1. 為什麼 `Azure/azure-mcp` 展開後會有 48,933 Token？
在 `--mode all` 下，`CommandFactoryToolLoader` 會註冊橫跨 32 個 Azure 服務的 `133` 個獨立操作。其中有高達 **`40.1%`（`19,645` Token）** 純粹消耗在 `resource-group`（`132/133`）、`auth-method`（`128/133`）與 `subscription`（`115/133`）這三個相同參數的百餘次重複定義上；此外，`azmcp_cloudarchitect_design`（`1,397` Token）等工具還在字串描述裡硬編碼了整份 JSON Schema。

### 2. Azure MCP 的 `namespace` 模式和代理摺疊有什麼區別？
預設 `namespace` 模式（`ServerToolLoader`）把 133 個子指令聚合成約 32 個命名空間路由工具，主要是為了避開 VS Code 的 128 工具牆。但它依然需要在初始提示詞裡保留 ~32 個路由定義，且必須經過二次路由才能看到葉子參數；而 BM25 代理摺疊（如 `hardfence mcp-diet`）直接把所有 133 個葉子工具納入檢索，同時將冷啟動總開銷鎖死在 **`387` Token/輪（`-99.2%`）**。

### 3. 僅靠精簡 Schema 文案（`minify_tool_schema`）夠用嗎？
不夠。精簡雖然能把 `48,933` 壓到 `26,976` Token（`-44.9%`），把 `azmcp_cloudarchitect_design` 從 `1,397` 降到 `309`，但仍然保留了全部 **133 個工具**，Cursor（40）和 OpenAI/VS Code（128）依然無法直接全量掛載，且每輪仍要多付將近 2.7 萬 Token。

### 4. Azure MCP 哪些工具最容易觸發 Layer 2 上下文爆炸？
`azmcp_deploy_app_logs_get`（預設擷取 `limit: 200` 行日誌）、`azmcp_monitor_resource_log_query`、`azmcp_monitor_metrics_query`、`azmcp_kusto_*`、`azmcp_cosmos_database_container_item_query` 以及 `azmcp_role_assignment_list`。務必顯式限制 `limit` 與時間範圍，或結合 `Terse` 與 `16KB` 截斷護欄控制回傳體。

---

## 相關評測延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [瀏覽器、開發與雲端基礎設施 MCP Token 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP（`awslabs/mcp`）Token 消耗評測](../tools/aws.md)
- [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗評測](../tools/cloudflare.md)
- [Kubernetes MCP（`containers/kubernetes-mcp-server`）Token 消耗評測](../tools/kubernetes.md)
