**語言：** [English](../../en/tools/aws.md) | [簡體中文](../../zh-CN/tools/aws.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# AWS MCP（`awslabs/mcp` — `aws-api-mcp-server`）Token 消耗評測：提示詞手冊膨脹、Monorepo 蔓延與批次處理回傳雪崩

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 開源授權；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。下文對所有同類方案均如實列出優勢與適用邊界，也坦誠寫明 `hardfence` 的真實短板：目前僅支援本機 `stdio`（無 Web GUI、無遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `>=3.11`，且對超長回傳體採用 `16KB`（`16,384` 位元組）硬截斷而非無損 JSON 壓縮。所有指標皆可使用 `uvx hardfence mcp-audit` 在本機離線複核。

> **數據來源邊界——公開倉庫實查估算（`public_repo_extracted`）**：由於雲端基礎設施 MCP 需要真實雲端帳號憑證才能發起驗證呼叫，本文全部 AWS 數據均擷取自開源儲存庫 [`awslabs/mcp`](https://github.com/awslabs/mcp)（commit `6c9aade7988bd352dd7a77427e60efbc087e078a`，檔案路徑 `src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`），並嚴格使用 `hardfence` 確定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 計算，有別於需要雲端憑證的即時探針輸出。

---

## 核心結論與評測快照

表面上看，`aws-api-mcp-server` 顯得極其「克制」。與按 API 動作逐個註冊上百個工具的雲端廠商不同，AWS Labs 將整個 AWS CLI 能力收斂在 **3 個元工具** 背後：`suggest_aws_commands`、`call_aws` 與 `get_execution_plan`。

然而，這 **3 個工具每輪仍固定吞掉 `2,266` 個原始 Token**——單工具平均體積高達 **`755` Token**，是 [Azure MCP](../tools/azure.md)（`368` tok/工具）與 [Cloudflare MCP](../tools/cloudflare.md)（`320` tok/工具）平均單工具體積的兩倍以上。更值得注意的是，僅對 Schema 執行確定性精簡（`minify_tool_schema()`），就能直接砍掉 **85.4%** 的體積（`2,266 → 331` Token）。這說明 `aws-api-mcp-server` 的冷啟動負擔幾乎全部來自**冗長的提示詞工程說明書**，而不是複雜參數結構。

| 指標項 | 實查數值 | 說明 |
|---|---:|---|
| **數據來源邊界** | `公開倉庫實查估算` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **註冊工具數（`tools/list`）** | `3` | `suggest_aws_commands`、`call_aws`、`get_execution_plan` |
| **原始每輪 Schema 開銷** | `2,266` tok/輪 | 每次冷啟動及快取失效時全量注入 |
| **單工具平均體積** | `755` tok | 雲端基礎設施組中單工具提示詞密度最高 |
| **精簡後 Schema 體積** | `331` tok | 僅剝離冗長說明即可壓縮 **`-85.4%`** |
| **摺疊代理開銷（`hardfence mcp-diet`）** | `387` tok/輪 | `mcp_discover` + `mcp_invoke` 固定微核心（`-82.9%`） |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas` | 3 次重複棄用聲明 + 內嵌 CLI 操作手冊 |

這裡必須把單 Server 帳本算清：如果 `.mcp.json` 裡**只掛了** `aws-api-mcp-server` 一個服務，用 `hardfence mcp-diet` 摺疊可將開銷從 `2,266 → 387` tok/輪（**`-82.9%`**，每輪淨省 `1,879` Token），但 `387` Token 微核心其實比單純精簡後的 `331` Token 多出 `56` Token，還會多一次探索呼叫。因此，單獨為這 3 個工具架設代理的邊際收益有限；`mcp-diet` 真正的威力體現在**多服務雲原生疊加場景**——當 `aws-api-mcp-server` 與同儲存庫的 `aws-iac-mcp-server`（`8` 工具、`4,770` Token）、[Kubernetes MCP](../tools/kubernetes.md)（預設 `23` 工具、`7,094` Token）、[Azure MCP](../tools/azure.md)（`133` 工具、`48,933` Token）與 [Cloudflare MCP](../tools/cloudflare.md)（`172` 工具、`55,112` Token）同時掛載時，摺疊代理才能把整個堆疊鎖定在 `387` Token/輪。參考我們 5 個常駐服務的工作站基準（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合計 **`193` 工具 = `99,331` tok/輪**，另有 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪），經 `hardfence mcp-diet` 摺疊後同樣穩定在 **`387` tok/輪（`-99.6%`）**。

---

## 架構特徵、棄用公告與 `top_heavy_tools` 明細

`aws-api-mcp-server` 全部 3 個工具的精確 Token 拆帳如下：

| 工具名稱 | 原始 Token | 精簡後 Token | 精簡降幅 | 核心膨脹成因 |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89.9%` | `3,000` 字元提示詞手冊 + 9 條自然語言查詢範例 |
| `call_aws` | `907` | `152` | `-83.2%` | `2,791` 字元語法規範、Shell 禁令與 `anyOf` 聯合類型 |
| `get_execution_plan` | `424` | `85` | `-80.0%` | `1,305` 字元工作流強制指令 + 棄用聲明標頭 |
| **合計（`3` 個工具）** | **`2,266`** | **`331`** | **`-85.4%`** | **描述性長文案佔原始體積 85% 以上** |

直接審查擷取出的 `server.py` Schema 快照，可以確認三個關鍵工程細節：

1. **3 個工具全部重複貼上同一段 `DEPRECATION NOTICE`**：`suggest_aws_commands`、`call_aws` 與 `get_execution_plan` 的開頭一字不差地塞進了相同的 3 行棄用聲明，提示 `aws-api-mcp-server` 已進入開發尾聲，並要求模型在對話結束時提醒使用者檢視 `src/aws-api-mcp-server/MIGRATION.md`、遷移至新版 AWS MCP Server。這段聲明在每一輪上下文中被重複計費 3 次。
2. **把操作手冊直接寫進 `description`**：`suggest_aws_commands` 的輸入參數明明只有一個 `query` 字串（`maxLength: 2000`），描述欄位卻長達 `3,000` 字元，塞滿了 `IMPORTANT`、`DO NOT use`、`Best practices`、`CRITICAL: Query Granularity`、4 步 EC2/EBS 拆解示範以及 **9 條完整範例查詢**；`call_aws` 也用了 `2,791` 字元反覆叮囑單指令模式、批次處理陣列模式、`--region *` 規則以及禁用管線符號 `|`、`grep`、`awk`、`>`、`$()` 等 Shell 限制，同時用 `anyOf[string, array<string>]` 和 `anyOf[integer, null]` 包裝參數。
3. **`awslabs/mcp` Monorepo 的隱性疊加效應**：團隊在實戰中很少只掛 `aws-api-mcp-server`。同一儲存庫裡還包含 `aws-iac-mcp-server`（`8` 個工具、**`4,770` 原始 Token**）、`ccapi-mcp-server`（`14` 個工具）以及數十個按服務拆分的獨立 Server（IAM、EKS、S3、Lambda、CloudWatch、CDK）。只要多掛兩三個同倉服務，初始工具數很快突破 25 個、Schema 體量躍升至上萬 Token。

---

## 兩層成本機制：為什麼僅 3 個工具依然會燒穿上下文？

### 第一層：前綴快取失效與多服務疊加負擔
因為單個 `aws-api-mcp-server` 只有 `2,266` Token，許多工程師容易低估它的影響。但在真實 DevOps 工作流中，第一層成本會在兩個環節放大：
- **前綴擾動導致的快取連鎖失效**：只要你在設定中增刪或重啟同儲存庫任意 AWS 子服務（如 `aws-iac-mcp-server`），整個用戶端的工具列表前綴就會改變，導致此前快取的數萬 Token 全部失效並重新寫入。
- **等待部署收斂觸發 5 分鐘 TTL 過期**：執行 CloudFormation/Terraform 變更、等待 EKS 節點就緒或排查告警間隔往往超過 5 分鐘。一旦超過快取視窗，下一次狀態輪詢就會按未命中全額寫入全部雲端基礎設施 Schema。

### 第二層：`tools/call` 回傳體雪崩（`--region *` 與批次處理陣列）
`aws-api-mcp-server` 真正危險的出血點在 **第二層（`tools/call` 回傳載荷）**。`call_aws` 的工具描述明確要求模型：
- 跨區域排查時優先使用 `--region *`，一條指令掃遍帳號內**所有已啟用區域**；
- 盡量將多條獨立 AWS CLI 指令打包成陣列一次性批次執行。

這項設計減少了模型往返輪次，卻極易在單次呼叫裡製造數據炸彈。哪怕只執行一次不帶過濾條件的 `aws ec2 describe-instances --region *`、擷取整套 IAM 策略或 CloudWatch 日誌，單次回傳就能輕鬆達到 **20KB–100KB 以上**的深層巢狀 JSON。這些 JSON 一旦寫進對話歷史，就會在後續每一輪追問中反覆重播，直到觸發上下文壓縮或直接擠爆視窗。

---

## 6 套 MCP 省 Token 方案公平對比表

針對 AWS 與多雲維運場景，目前主流的 6 套方案在底層路徑與適用邊界上差異明顯：

| 方案名稱 | 主攻層級 | 授權與執行依賴 | 支援傳輸協定 | 核心機制與暴露介面 | 實測 / 公開節省幅度 | 面向 AWS 團隊的真實短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一層：Schema | 專有；Anthropic API / Claude Code（`0` 本機程序） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初始約省 **~85%** | 綁定 Claude 生態，無法用於 Cursor / Codex CLI / Antigravity；不壓縮 Layer 2 回傳 JSON |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；4 檔壓縮 + 可選 `--shrinkfit`（>2 萬字元） | 初始省 **70%–97%** | 依賴本機編譯態二進位檔；無歷史工作階段帳單鑑識或快取崩潰排查能力 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | MIT；Go 單一二進位守護程式 + 內建 Web UI | `stdio`, `streamable-http`, `sse` | BM25 檢索（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削減（突破 40/128 工具上限） | 常駐守護程式與隔離審批較重；無 Layer 2 無損 JSON 結構化壓縮 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：工作區隔離 | MIT；Node.js + Docker Compose + 資料庫 + Web GUI | `stdio`, `streamable-http`, `sse` | 依 Namespace / Workspace 隔離服務組，支援單工具開關與描述覆寫 | 取決於人工工作區拆分粒度 | 需執行 Docker 與資料庫；同一工作區內部不做自動 BM25 摺疊；上游提示維護節奏放緩 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回傳體 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 無損結構化編碼（`__terse_dict__` + `__terse_table__`）+ 跨呼叫增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **完全不摺疊**初始 Schema；有一次性格式引導開銷，須與第一層摺疊工具疊加 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT；純 Python `>=3.11` 標準函式庫（`0` 外部依賴、`0` 聯網 AST 稽核） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 硬截斷 + `token-autopsy` | 5 項工作站降 **99.6%**（`99,331 → 387`）；單 AWS 降 **82.9%** | **僅支援 `stdio`**（無 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截斷會丟棄超長尾端行 |

### 各方案在 AWS 場景中的真實優劣勢
- **什麼時候 `Terse` 更合適**：AWS CLI 回傳的 `Reservations`、`Instances`、`SecurityGroups` 與 `Tags` 存在海量重複鍵名。`Terse` 能在保留 100% ARN 與標籤欄位的同時將回應體積壓小 **40%–80%+**；相比之下，`hardfence` 的 `16KB` 截斷會直接裁掉尾端執行個體紀錄，要求配合 `--query` 或分頁二次查詢。
- **什麼時候 `mcp-compressor` 或 `mcpproxy-go` 勝出**：如果你按 `MIGRATION.md` 遷移到了遠端 Streamable HTTP / OAuth 服務端點，或者混用了大量社群 IaC MCP 並需要區分讀寫與破壞性操作（`call_tool_destructive`）及防 TPA 投毒隔離，`mcp-compressor` 的 HTTP/OAuth 能力與 `mcpproxy-go` 的安全門禁顯然比純 `stdio` 的 `hardfence` 更適配。
- **什麼時候選 `hardfence` 更合適**：當你在 Cursor、Claude Code、Codex CLI 之間切換使用本機 `stdio` 版 AWS、IaC、Kubernetes 與 Git MCP，追求零外部 PyPI 依賴把整套堆疊鎖死在 `387` tok/輪，並想用 `token-autopsy` 剖析是快取失效還是長輸出燒錢時，`hardfence` 最輕量可控。

---

## 60 秒本機自測與場景選型建議

無需上傳任何設定或 AWS 憑證，可在終端機用 60 秒摸清真實消耗：

```bash
# 1. 掃描本機 stdio MCP 組態的冷啟動 Schema 體積
uvx hardfence mcp-audit

# 2. 拆解過去 7 天的工作階段帳單（區分 Schema、大回傳體與快取失效）
uvx hardfence autopsy --days 7

# 3. 對多服務 stdio 堆疊一鍵啟用/還原 387-token 摺疊代理
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### AWS 工程團隊選型對照表
1. **只單獨啟用 `aws-api-mcp-server`（3 個工具）**：不必強行套第一層摺疊代理，優先用 AWS CLI `--query`（JMESPath）與 `max_results` 控住回傳體，需要無損壓縮大 JSON 時疊加 **Terse**。
2. **本機同時掛載 `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes / Cloudflare（`stdio`）**：使用 **`hardfence mcp-diet`**（或 **`mcp-compressor`**）將整套堆疊壓至 `387` tok/輪，並在重型查詢鏈路下層疊加 **Terse**。
3. **團隊 100% 綁定 Claude Code**：直接啟用原生 **Anthropic Tool Search（`defer_loading: true`）**，零額外程序。
4. **使用遠端 HTTP/OAuth AWS 閘道器或接入未稽核社群工具**：選擇 **`mcp-compressor`**（Streamable HTTP + `--shrinkfit`）或 **`mcpproxy-go`**（TPA 隔離與高風險寫操作審批）。
5. **需要視覺化後台隔離正式維運與日常開發**：使用 **MetaMCP** 依 Workspace 分組切換，避免閒置時長期背負雲端工具定義。

---

## 常見問答（FAQ）

### 1. 為什麼 `aws-api-mcp-server` 只有 3 個工具，平均每個卻高達 755 Token？
因為其 `2,266` Token 中有超過 **85%** 是寫進 `description` 裡的提示詞手冊：3 個工具全部重複貼上了相同的 3 行 `DEPRECATION NOTICE`，`suggest_aws_commands` 附帶 9 條完整自然語言範例與粒度規則（`3,000` 字元），`call_aws` 附帶批次處理與 Shell 禁令說明（`2,791` 字元）。只做 `minify_tool_schema()` 就能壓到 `331` Token（`-85.4%`）。

### 2. 只有 `aws-api-mcp-server` 一個服務時，有必要用摺疊代理嗎？
單掛這 3 個工具時，`hardfence mcp-diet` 雖然能從 `2,266` 降到 `387` tok/輪（`-82.9%`），但 `387` Token 微核心略高於單純精簡後的 `331` Token，且會增加一次探索步驟。摺疊代理的真正收益出現在它與 `aws-iac-mcp-server`（`4,770` Token）、`ccapi-mcp-server`（`14` 工具）或 Kubernetes / Azure / Cloudflare 並存時。

### 3. AWS MCP 最容易在什麼環節發生 Layer 2 上下文爆炸？
主要來自 `call_aws` 描述裡明確鼓勵的 `--region *`（跨全區域並行查詢）與命令列陣列批次處理。一旦對 EC2 執行個體、IAM 策略或 CloudWatch 日誌執行無過濾全區域擷取，單次回傳輕鬆突破 20KB–100KB，隨後每一輪對話都會重複計費該歷史片段。

### 4. `aws-api-mcp-server` 還會繼續迭代嗎？
根據本次擷取的 commit（`6c9aade7988bd352dd7a77427e60efbc087e078a`）原始碼，全部 3 個工具描述開頭都已標明 `DEPRECATION NOTICE: The AWS API MCP server is entering end of development`，並引導使用者參照 `src/aws-api-mcp-server/MIGRATION.md` 遷移至新版 AWS MCP Server。

---

## 相關評測延伸閱讀
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [瀏覽器、開發與雲端基礎設施 MCP Token 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Azure MCP（`Azure/azure-mcp`）Token 消耗評測](../tools/azure.md)
- [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗評測](../tools/cloudflare.md)
- [Kubernetes MCP（`containers/kubernetes-mcp-server`）Token 消耗評測](../tools/kubernetes.md)
