**語言：** [English](../../en/tools/docker.md) | [簡體中文](../../zh-CN/tools/docker.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Docker MCP Token 消耗評測：19 個工具每輪 3,232 Token，為什麼真正的殺手在第二層日誌傾瀉？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、局限與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本機基準指標皆可使用 `uvx hardfence mcp-audit` 離線複現。

和動輒七八萬 Token 的 Linear（`77,477` tok）或近五萬的 Azure（`48,933` tok）相比，社群常用的 `ckreiling/mcp-server-docker` 乍看之下非常克制：**19 個工具、原始 `tools/list` 體積僅 3,232 Token/輪**。那為什麼在容器排查與本機微服務聯調中，Docker MCP 依然經常把 AI 代理的上下文迅速塞爆？

直接拆解從儲存庫擷取出的完整 Schema 可以看清兩件反常識的事實：第一，**Docker MCP 幾乎沒有冗長文件可以壓縮（精簡僅降 `2.5%`），48.0% 的體積純靠 3 個複製貼上的容器 Pydantic `anyOf` 巢狀定義撐起**；第二，單獨摺疊 Docker 省下的 `2,845` Token 並不算驚人，**真正危險的是多服務疊加稅，以及 `fetch_container_logs(tail="all")` 和 `list_containers(all=True)` 引發的第二層上下文爆炸。**

---

## 數據來源邊界與估算總覽

- **數據來源邊界**：**`公開倉庫實查估算`**（`public_repo_extracted`）
- **核驗依據（`evidence_ref`）**：[`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker)（commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`）
- **確定性 Token 測算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| 估算指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **19** 個 | 遠低於 Cursor `40` 與 OpenAI/VS Code `128` 工具上限 |
| **原始 Schema 體積（`raw_tokens`）** | **3,232** tok/輪 | `23,868` 位元組原始 JSON 定義，來自 Pydantic 模型自動匯出 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **170** tok/個 | 體積集中分布於 3 個容器建立/重建工具（每個 `495–544` tok） |
| **精簡後體積（`minified_tokens`）** | **3,151** tok/輪 | `minify_tool_schema()` 僅省 **`-2.5%`**（`-81` tok），幾乎無文字冗餘可刪 |
| **摺疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 透過 `hardfence mcp-diet` 摺疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-88.0%** | `3,232 -> 387` tok/輪（單掛可省 `2,845` tok/輪） |
| **膨脹診斷標籤（`bloat_tags`）** | `Deep schemas` | 深層 Pydantic `anyOf[..., null]` 聯合類型巢狀結構 |

### 誠實評估：單掛 Docker vs. 全棧疊加

必須實事求是地說：如果你的 `.mcp.json` 裡**只掛了 Docker 一個服務**，`3,232` Token 在 200k 上下文視窗中並不算極端（摺疊省 `2,845` tok/輪，`-88.0%`）。但真實開發工作站從來不是單打獨鬥——參考我們 5 服務基準工作站（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 合計 **193 工具 = 99,331 tok/輪 → 摺疊後 387 tok/輪，`-99.6%`**；另加本機 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪），當 Docker 與 `kubernetes`（`7,094`）、`github`、`linear`（`77,477`）或 `azure`（`48,933`）同時常駐時，統一摺疊把全棧底盤鎖死在 `387` Token 才真正展現價值——外加它附帶的 `16KB` 回傳截斷護欄。

---

## 為什麼 Docker MCP 會出現這種結構？兩層成本拆解

### 第一層：`48.0%` 體積來自 3 個重複的 Pydantic 容器 Schema

逐一檢查 `src/mcp_server_docker/server.py` 擷取出的 19 個工具 Schema，就能明白為什麼 `minify_tool_schema()` 對 Docker 幾乎無效（僅降 `-2.5%`）：

1. **零框架冗餘中繼資料**：不同於 FastMCP 或 TypeScript SDK 服務，`ckreiling/mcp-server-docker` 的 `19/19` 個工具均**不含** `outputSchema`、`annotations` 或 `_meta` 欄位；全部 19 個工具的 `description` 文字加起來也只有 **`170` Token**。
2. **三個複製貼上的容器工具佔了 `48.0%`（`1,550 / 3,232`）**：`recreate_container`（`544` tok）、`run_container`（`511` tok）與 `create_container`（`495` tok）逐字重複著同一套 Pydantic 產生的 `anyOf: [{type: ...}, {type: "null"}]` 可空封裝結構（涵蓋 `name`、`entrypoint`、`command`、`network`、`environment`、`ports`、`volumes`、`labels`）。僅 `ports` 一個參數就巢狀了 **4 層結構**（`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`）。
3. **壓縮失效、只能摺疊**：由於參數本身就是深層 JSON Schema 約束而非冗長文案，常規去冗餘壓縮幾乎無從下手，只有透過代理摺疊才能把 `3,232` Token 壓進 `387` Token。

#### `ckreiling/mcp-server-docker` 最重的前 5 個工具（Top Heavy Tools）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 結構原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | 重複完整 Pydantic 容器參數樹（4 層 `ports` `anyOf` + `environment` + `volumes` + `labels`）及 `container_id` |
| 2 | `run_container` | **511** | **511** | 與 `create_container` 幾乎完全一致的多層 `anyOf[..., null]` 定義，精簡可刪減 `0` tok |
| 3 | `create_container` | **495** | **495** | 同套深層容器建立 Schema，精簡可刪減 `0` tok |
| 4 | `list_images` | **208** | **177** | `filters` 巢狀 `anyOf` 物件（`dangling`、`label`、`reference`）與 `all`/`name` 參數 |
| 5 | `create_network` | **162** | **162** | `driver`、`internal`、`labels`、`options` 多組可空 Pydantic 欄位 |

### 第二層：`fetch_container_logs(tail="all")` 與 `list_containers(all=True)` 的帳單危機

在 Docker 排錯工作階段中，**第二層（`tools/call` 回傳體）才是真正的 Context 殺手**：
- **`fetch_container_logs`**：一旦模型傳入 `tail="all"` 或很大的行數（如 `5000`），崩潰服務的巨型堆疊日誌、高頻健康檢查紀錄與 ANSI 跳脫字元會瞬間灌入對話歷史。
- **`list_containers(all=True)` / `list_images(all=True)`**：在累積大量已退出容器與懸空映像層的工作站上，未分頁的全量 JSON 列表會塞進數十 KB 重複鍵名，並在後續每一輪繼續重播。

---

## 6 套主流 MCP 省 Token 方案公平對比

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 運作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本機程序）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端依需求展開 | 初始降約 **~85%** | 僅限 Claude 生態；**對 `fetch_container_logs` 第二層巨型日誌傾瀉沒有任何截斷保護** |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 / napi-rs / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，可選 `--shrinkfit`（>20,000 字元截斷恢復） | 初始省 **70%–97%** | 含原生編譯依賴；無離線非 MCP 工作階段帳單鑑識與快取崩潰診斷 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | Go 單一二進位檔（+ 內嵌 Web UI）；`stdio`, `streamable-http`, `sse` | BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔離 | 多服務疊加顯著降維 | 僅為一個 19 工具的本機 Docker 服務常駐 Go 守護程式略偏重；不做 Layer 2 無損 JSON 壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | Workspace 分組隔離與單工具開關 | 取決於人工拆分粒度 | **自舉悖論**：本身重度依賴 Docker + DB；工作區內部不做自動摺疊；上游 README 提示維護節奏放緩 |
| **Terse** | **第二層：回傳體** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；冗長 JSON 省 **40%–80%+** | 適合壓縮 `list_containers` / `list_images` 結構化陣列，**對非結構化純文字日誌省流有限**，且不減第一層 Schema |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25 + `16KB`（`16,384 B`）截斷護欄 + `token-autopsy` | Docker 估算 `3,232 -> 387`（**-88.0%**）；5 服務工作站 **-99.6%** | **僅支援 `stdio`**（無 Web UI、無 HTTP/OAuth）；要求 **Python >=3.11**；超 `16KB` 硬截斷會裁掉長日誌/長列表尾端內容 |

### Docker 場景選型判斷

- 如果你主要防 **`fetch_container_logs` 日誌瞬間撐爆上下文**，`hardfence mcp-diet` 的 `16KB` 硬截斷或 `mcp-compressor --shrinkfit`（>20k 字元防護）最有效；`defer_loading` 與 `MetaMCP` 都不會限制回傳體積。
- 如果你需要**完整無損檢視大型 `list_containers` / `list_images` 陣列**，可在 Layer 1 摺疊代理下疊加 **Terse**。

---

## 60 秒本機自測與落地建議

```bash
# 1. 離線掃描本機 stdio MCP 全棧（Docker + K8s + GitHub 等）Schema 體積
uvx hardfence mcp-audit

# 2. 排查過去 7 天工作階段究竟燒在 Schema 快取失效還是容器日誌重播
uvx hardfence autopsy --days 7
```

**Docker 實戰三條建議：**
1. **單獨使用 Docker MCP**：不必盲目上重型閘道器，重點是在提示詞或工作流程中約束 `fetch_container_logs` 傳 `tail=100`（嚴禁 `"all"`）、`list_containers` 預設 `all=False`；或用 `hardfence mcp-diet` 開啟 `16KB` 回傳護欄。
2. **與 `kubernetes` / `aws` / `github` / `linear` 多服務混掛**：直接把整套本機 `stdio` 工具鏈收斂進 **`hardfence mcp-diet`**（全棧合計固定 `387` tok/輪）或 **`mcp-compressor`**。
3. **高頻擷取大型容器/映像列表 JSON**：在摺疊代理下疊加 **Terse** 實現無損壓緊。

---

## 常見問答（FAQ）

### 1. Docker MCP 只有 3,232 Token，還值得專門做摺疊嗎？
如果只執行 Docker 一個服務，摺疊後省 `2,845` Token/輪（`3,232 -> 387`，`-88.0%`），收益確實屬於輕量級；真正讓它值得摺疊的是兩個現實場景：一是與 `kubernetes`、`aws`、`linear` 等多服務並跑時消除疊加稅，二是藉助 `mcp-diet` 的 `16KB` 硬截斷護欄防止 `fetch_container_logs` 把整螢幕容器日誌灌進上下文。

### 2. 為什麼 `minify_tool_schema()` 對 Docker 幾乎沒效果（只降了 2.5%）？
因為 `ckreiling/mcp-server-docker` 本身沒有 `outputSchema`、`annotations` 或 `_meta` 噪音，19 個工具的描述文字合計僅 `170` Token。它 `48.0%`（`1,550 / 3,232`）的體積集中在 `recreate_container`、`run_container` 和 `create_container` 三個工具重複的 Pydantic 深層 `anyOf[..., null]` 檢驗結構裡，精簡器不能破壞參數類型約束，因此只能靠代理按需摺疊。

### 3. Docker MCP 最容易在第二層（`tools/call`）踩什麼坑？
主要有兩個：`fetch_container_logs(tail="all")` 把崩潰服務的幾萬行堆疊打入對話歷史，以及在舊開發機上執行 `list_containers(all=True)` 回傳數十個已退出容器的全量 JSON 中繼資料。這些輸出會在後續每一輪對話中重複計費。

### 4. 本文的 Docker 數據是怎麼測算出來的？
屬於**公開倉庫實查估算（`public_repo_extracted`）**：直接從 `ckreiling/mcp-server-docker` 儲存庫 commit `57a7df208fdc2362505835f670e53c66f3717c48` 的 `src/mcp_server_docker/server.py` 擷取完整 Pydantic 工具 Schema，再按統一公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 離線算得。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具評測**：[Kubernetes MCP（7,094 tok）](../tools/kubernetes.md) · [AWS MCP（2,266 tok）](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
