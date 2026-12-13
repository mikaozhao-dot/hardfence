**語言：** [English](../../en/tools/kubernetes.md) | [簡體中文](../../zh-CN/tools/kubernetes.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Kubernetes MCP Token 消耗評測：23 個預設工具每輪 7,094 Token，可選工具集與 API 物件膨脹拆解

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、局限與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本機基準指標皆可使用 `uvx hardfence mcp-audit` 離線複現。

`containers/kubernetes-mcp-server` 是以 Go 編寫的高效能 Kubernetes MCP Server，支援叢集資源檢索、Pod 日誌排查、節點指標查詢與清單變更。按其預設設定（僅啟用 `["core", "config"]` 兩個工具集），它註冊了 **23 個工具、原始 `tools/list` 開銷 7,094 Token/輪**；一旦開啟 `helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp` 等可選工具集，工具數會直接再暴增 **43+ 個（總計 66+ 個）**——不僅瞬間突破 Cursor 的 `40` 工具上限，更危險的是第二層呼叫回傳的 `managedFields`、`last-applied-configuration` 與無上限 `pods_log` 日誌流。

---

## 數據來源邊界與估算總覽

- **數據來源邊界**：**`公開倉庫實查估算`**（`public_repo_extracted`）
- **核驗依據（`evidence_ref`）**：[`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server)（commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`）
- **確定性 Token 測算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **工具集範圍說明**：本次擷取的是 `pkg/config/config.go` 預設開啟的 `["core", "config"]`（`23` 個工具）；若開啟可選工具集（`helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`），將額外增加 `43+` 個工具。

| 估算指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **23** 個 | 預設 `["core", "config"]`；開啟可選工具集後可達 `66+` 個（越過 Cursor 40 上限） |
| **原始 Schema 體積（`raw_tokens`）** | **7,094** tok/輪 | `31,754` 位元組原始 JSON 定義，未含可選工具集 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **308** tok/個 | 根級與欄位級重複說明及正則檢驗佔比較高 |
| **精簡後體積（`minified_tokens`）** | **3,818** tok/輪 | 即便無 `outputSchema`，`minify_tool_schema()` 仍砍掉 **`-46.2%`** |
| **摺疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 透過 `hardfence mcp-diet` 摺疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-94.5%** | `7,094 -> 387` tok/輪（開啟可選工具集後降幅更大） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose` | 根級/屬性級重複說明與分頁參數長段複用 |

在真實雲原生研發工作站裡，Kubernetes 從不單獨執行——正如我們 5 服務基準工作站數據（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 合計 **193 工具 = 99,331 tok/輪 → 摺疊後 387 tok/輪，`-99.6%`**；外加 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪），`kubernetes`（預設 `7,094` tok，全開工具集約 `20k+`）常與 `docker`、`aws`、`azure`、`github` 疊在一起，迅速抬高首輪上下文底盤。

---

## 為什麼 Kubernetes MCP 這麼吃上下文？兩層成本拆解

### 第一層：根級與屬性級雙重重複 + 分頁說明大段複用

拆解 `23` 個預設 Go 工具 Schema 會發現一個很典型的現象：`containers/kubernetes-mcp-server` 的 `23/23` 個工具**完全沒有** `outputSchema`、`annotations` 或 `_meta` 中繼資料，但 `minify_tool_schema()` 依然一口氣削掉了 **`46.2%`（`7,094 -> 3,818` Token）**，原因有二：

1. **根級（`depth=0`）與 `properties.*`（`depth=1`）逐字重複 `description` 和 `pattern` 正則**：在 `events_list`、`namespaces_list`、`nodes_log`、`nodes_top`、`pods_list`、`resources_list` 等工具中，Schema 產生器把參數描述與複雜檢驗正則（例如 `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`）既掛在了 `inputSchema` 根節點上，又原封不動保留在 `properties.*` 內部。
2. **7 個列表工具大段複用 `fieldSelector`、`limit` 與 `continue` 文件（`description` 合計 `1,273` tok）**：`events_list`、`namespaces_list`、`pods_list`、`pods_list_in_namespace`、`pods_top`、`nodes_top`、`resources_list` 反覆貼上大段 `fieldSelector` 支援欄位列表、`limit`（含 `max_backend_response_bytes` 警告）與 `continue` 分頁游標說明。
3. **可選工具集的 40 工具門檻**：一旦把 `helm`、`metrics`、`logs`、`traces`、`tekton`、`otelcol` 等全部打開，總工具數突破 `66+`，立即撞上 Cursor 的 `40` 工具上限。

#### `containers/kubernetes-mcp-server`（預設 `core` + `config`）最重的前 5 個工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 結構膨脹原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | 根級/屬性級重複 `pattern` 與說明 + `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` 長文件 |
| 2 | `pods_top` | **545** | **278** | 根級與屬性級正則及說明雙重重複 + `all_namespaces`/`namespace`/`name`/`label_selector` 參數 |
| 3 | `pods_list_in_namespace` | **521** | **257** | 重複貼上 `fieldSelector` 支援欄位列表與 `limit`/`continue` 分頁說明 |
| 4 | `pods_list` | **519** | **221** | 全叢集查詢版，同樣大段複用 `fieldSelector`/`labelSelector`/`limit`/`continue` 文字 |
| 5 | `events_list` | **477** | **220** | 根級重複 `namespace` 說明 + 11 個 `fieldSelector` 支援欄位說明 + 分頁段落 |

### 第二層：`managedFields`、`last-applied-configuration` 與日誌傾瀉（`nodes_log` `tailLines: 0` / `pods_log` `tail`）

比 Schema 更致命的是第二層回傳體膨脹：
- **K8s 資源物件自帶巨型中繼資料**：呼叫 `pods_list`、`pods_list_in_namespace`、`pods_get` 或 `resources_list` 回傳的原生 Kubernetes 資源物件，預設塞滿 `metadata.managedFields`（體積常常比容器設定本身還大）、`status.conditions` 以及整份 `kubectl.kubernetes.io/last-applied-configuration` 註解。一次列出 `50` 個 Pod 就可能注入 `40,000–120,000+` Token。
- **無上限擷取與全量日誌**：Schema 自己都明確提示 `limit: 0` 或省略 `limit` 會嘗試擷取全量（*「fails if the response exceeds max_backend_response_bytes」*）；日誌方面，`nodes_log` 透過 `tailLines` 控制行數且傳入 `tailLines: 0` 會擷取**全部歷史日誌**，而 `pods_log` 使用 `tail` 參數（`Optional, default: 100`）——若給 `nodes_log` 傳入 `tailLines: 0` 或給 `pods_log` 傳入過大的 `tail` 值，幾秒鐘就能把幾 MB 的 kubelet 或 CrashLoopBackOff 日誌灌進上下文並輪輪重播。

---

## 6 套主流 MCP 省 Token 方案公平對比

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 運作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本機程序）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端依需求展開 | 初始降約 **~85%** | 僅限 Claude 生態；**無法攔截 `pods_list` / `pods_log` 第二層巨型輸出** |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 / napi-rs / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，可選 `--shrinkfit`（>20,000 字元截斷恢復） | 初始省 **70%–97%** | 含原生編譯依賴；支援叢集內遠端 HTTP 端點是亮點；無離線工作階段帳單鑑識 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | Go 單一二進位檔（+ Web UI）；`stdio`, `streamable-http`, `sse` | BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔離 | 繞過 40/128 上限，多服務顯著降維 | 守護程式與審批流維運偏重；不做 Layer 2 無損 JSON 壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 隔離與單工具開關 | 取決於人工拆分粒度 | 依賴 Docker/DB；工作區內部不做自動摺疊；上游 README 提示維護節奏放緩 |
| **Terse** | **第二層：回傳體** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；冗長 JSON 省 **40%–80%+** | 極適合壓緊 `pods_list` / `events_list` 重複 JSON 陣列，但**不摺疊第一層 Schema**，對純文字 `pods_log` 收益有限 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截斷護欄 + `token-autopsy` | K8s 估算 `7,094 -> 387`（**-94.5%**）；5 服務工作站 **-99.6%** | **僅支援 `stdio`**（無法代理部署在叢集內的遠端 HTTP/SSE K8s MCP）；要求 **Python >=3.11**；超 `16KB` 硬截斷而非 Terse 無損序列化 |

### 本機 `kubeconfig` `stdio` vs. 叢集內遠端 HTTP

`containers/kubernetes-mcp-server` 既可執行於本機 `stdio` 模式（讀取本機 `~/.kube/config`），也能部署在堡壘機或叢集內暴露 Streamable HTTP/SSE：
- **本機 `stdio` 模式**：`hardfence mcp-diet` 零依賴把 `23` 個（乃至 `66+` 個）工具摺疊為 `387` tok/輪（`-94.5%`），並用 `16KB` 截斷擋住 `pods_list` / `pods_log` 失控傾瀉；如需無損檢視超大 Pod 列表，可在其下疊加 **Terse**。
- **叢集內遠端 HTTP/SSE 模式**：`hardfence` 目前僅支援 `stdio`，請直接選用原生支援 HTTP/SSE 的 **Atlassian Labs `mcp-compressor`**（配合 `--shrinkfit`）或 **`mcpproxy-go`**。

---

## 60 秒本機自測與降本清單

```bash
# 1. 離線掃描本機 stdio MCP 全棧體積（確認是否意外開啟了 K8s 全部可選工具集）
uvx hardfence mcp-audit

# 2. 排查過去 7 天帳單究竟燒在 Schema 快取失效還是 pods_list / pods_log 大回傳體
uvx hardfence autopsy --days 7
```

**Kubernetes MCP 實戰控費三條線：**
1. **按需開啟工具集**：若日常無需 `tekton`、`kcp`、`otelcol` 或 `alertmanagement`，保持預設 `["core", "config"]`（`23` 工具、`7,094` tok）而非全量 `66+` 工具。
2. **嚴控第二層參數**：強制要求代理在呼叫 `pods_list`、`events_list` 時傳入 `limit`（如 `20–50`）與 `labelSelector`/`fieldSelector`；在 `pods_log` 限制 `tail`（預設 `100`，避免傳入過大數值），在 `nodes_log` 嚴格設定 `tailLines`（如 `100`，嚴禁傳 `0`）。
3. **疊加防線**：本機 `stdio` 工作站用 **`hardfence mcp-diet`** 壓低首輪底盤並啟用 `16KB` 截斷；遠端 HTTP 端點選用 **`mcp-compressor`**；需要完整結構化列表時疊加 **Terse**。

---

## 常見問答（FAQ）

### 1. Kubernetes MCP 連 `outputSchema` 都沒有，為什麼 `minify_tool_schema()` 還能砍掉 46.2%（7,094 → 3,818）？
因為 `containers/kubernetes-mcp-server` 的 Schema 產生器在 `inputSchema` 根節點（`depth=0`）和 `properties.*`（`depth=1`）兩層重複輸出了完全相同的 `description` 與檢驗 `pattern` 正則，並且在 `events_list`、`pods_list`、`resources_list` 等 7 個工具裡大段複製 `fieldSelector`、`limit` 和 `continue` 分頁說明。精簡後可省 `46.2%`，再透過 `mcp-diet` 摺疊至 `387` Token 則實現 `-94.5%`。

### 2. 如果把 Kubernetes MCP 的可選工具集全打開，工具數和體積會變成多少？
本文的 `23` 工具（`7,094` Token）對應 `pkg/config/config.go` 預設的 `["core", "config"]`。如果額外啟用 `helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`，會再多出 `43+` 個工具，總數突破 `66+` 個，直接越過 Cursor 的 `40` 工具上限。

### 3. 為什麼即使摺疊了 Schema，用 Kubernetes MCP 排查線上故障還是很快耗盡上下文？
主要因為第二層回傳體（`tools/call`）：Kubernetes 原生資源包含冗長的 `metadata.managedFields`、`status.conditions` 與 `last-applied-configuration` 註解，同時 `limit: 0`、`nodes_log(tailLines=0)` 或過大的 `pods_log(tail=...)` 值（預設 `100`）會一次性回傳全叢集物件或數 MB 日誌。建議配合參數限流、`16KB` 截斷護欄（`mcp-diet` / `--shrinkfit`）或 `Terse` 無損壓縮。

### 4. `hardfence` 支援接入部署在 K8s 叢集內的遠端 HTTP MCP 嗎？
目前不支援。`hardfence` 的 `mcp-diet` 代理僅支援本機 `stdio` 傳輸並要求 Python `>=3.11`，適合本機掛載 `kubeconfig` 執行 `kubernetes-mcp-server`。若連線遠端 Streamable HTTP 或 SSE 端點，請選用 `Atlassian Labs mcp-compressor` 或 `mcpproxy-go`。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具評測**：[Docker MCP（3,232 tok）](../tools/docker.md) · [AWS MCP（2,266 tok）](../tools/aws.md) · [Azure MCP（48,933 tok）](../tools/azure.md)
