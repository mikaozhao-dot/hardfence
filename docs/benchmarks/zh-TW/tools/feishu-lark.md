# 飛書 / Lark MCP（`@larksuiteoapi/lark-mcp`）Token 基準評測：19 工具預設 14,153 Tokens/輪與 18 層 OpenAPI Schema 拆解

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [簡體中文](../../zh-CN/tools/feishu-lark.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

ByteDance 官方 `@larksuiteoapi/lark-mcp` 伺服器能將 AI 寫碼與維運代理直接連接至飛書 / Lark 群組聊天、多維表格（Bitable）、文件（Docs）、知識庫節點（Wiki）、通訊錄與雲端硬碟權限，是 Claude Code、Cursor、Codex CLI 與 Antigravity 雙語工程及維運工作流程中的常見要角。

由於 `@larksuiteoapi/lark-mcp` 附帶了精選的 **19 個工具預設組合**，團隊經常誤以為其上下文成本十分輕盈。在本機透過 `stdio` 實測卻呈現截然不同的結果：即便是精選的 **19 工具預設集**，每輪仍消耗 **14,153 tokens**（單工具平均 **745 tokens/工具**），主因正是源自 OpenAPI 衍生的 **18 層深度** `inputSchema` 樹狀結構；若啟用完整的 `-t preset.all` OpenAPI 目錄，更會暴增至 **100+ 個工具**與每輪超過 ~75,000 tokens。

---

## 數據來源與核心指標

| 指標項目 | 本機實測數值 | 說明 |
| :--- | :--- | :--- |
| **數據來源** | **本機實測** | 本機 `stdio` `tools/list` 探針實測（`mcp_probe.probe_server`） |
| **評測目標** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **註冊工具數** | **19 個** *（預設組合）* | 啟用 `-t preset.all` 或自訂 OpenAPI 旗標後擴張至 **100+ 個工具** |
| **原始 Schema 開銷（第 1 輪）** | **14,153 tok/輪** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **單工具平均體積** | **745 tok/工具** | 本批次即時通訊／工作區伺服器中 Schema 密度最高 |
| **Schema 精簡後體積** | **6,190 tok/輪** | 經分層描述與中繼資料修剪後降幅 **-56.3%** |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **降幅 97.3%**（`mcp_discover` + `mcp_invoke` 微核心） |
| **膨脹診斷標籤** | `Deep schemas`、`Redundant enums`、`Metadata noise` | 光是 `inputSchema` 即佔 `12,830` tok（全量 **90.7%**） |

---

## 第一層解剖：18 層 OpenAPI 樹狀結構與列舉矩陣

檢視擷取到的 19 工具 Schema 可看出，為何頂層工具 `description` 欄位合計僅 **701 tokens**，`@larksuiteoapi/lark-mcp` 的單工具平均卻仍高達 745 tokens：

1. **極端的 `inputSchema` 主導佔比（`14,153` 中的 `12,830` tokens = 90.7%）**：幾乎每個端點都直接鏡像飛書 OpenAPI 的巢狀 `path` + `params` + `data` 封裝結構。橫跨 19 個工具，`inputSchema` 塞入了 **209 個屬性**、**31 組列舉（135 個列舉值）**，以及額外的 `execution` 中繼資料鍵（`Metadata noise`）。
2. **JSON 巢狀深度 18（`bitable_v1_appTable_create`）**：高達 **2,142 raw tokens**，`bitable_v1_appTable_create` 將 43 個屬性與 4,152 字元的 Schema 說明一路巢狀包至深度 18（`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`）。
3. **列舉與權限矩陣爆炸**：`im_v1_chat_create`（**2,299 raw tokens**）打包了 30 個屬性、9 組列舉（19 個值）與 5,630 字元的參數說明；`drive_v1_permissionMember_create`（**1,055 tokens**）則編碼了 5 組列舉共 30 個值（`8` 種 `member_type` 變體、`7` 種 `type` 變體與權限角色列舉）。
4. **`-t preset.all` 陷阱**：19 工具預設組合已消耗 14,153 tokens/輪，一旦切換 `-t preset.all` 暴露 100+ 個 OpenAPI 端點，便會瞬間衝破 Cursor 的 40 工具上限與每輪 ~75k+ tokens。

### `@larksuiteoapi/lark-mcp`（19 工具預設組合）體積最重的 Top 5 工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 驅動因素 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2,299** | 853 | 30 個屬性、9 組列舉（19 個值）、5,630 字元巢狀參數文件 |
| 2 | `bitable_v1_appTable_create` | **2,142** | 782 | **深度 18** 多維表格欄位／自動編號樹（43 個屬性、4,152 字元說明） |
| 3 | `im_v1_message_create` | **1,262** | 271 | `inputSchema` 內嵌冗長訊息／卡片負載規範指南 |
| 4 | `bitable_v1_appTableRecord_search` | **1,087** | 561 | **深度 11** 篩選 AST，含 12 種運算子列舉與排序條件 |
| 5 | `drive_v1_permissionMember_create` | **1,055** | 494 | 5 組權限／成員列舉（合計 30 個列舉值） |

即便激進的 Schema 靜態精簡將 `14,153 → 6,190` tokens（`-56.3%`），殘餘的 OpenAPI AST 每輪仍會消耗超過 6,000 tokens。透過 `hardfence mcp-diet` 折疊後，無論是 19 工具預設組合或 100+ `-t preset.all` 設定，皆可壓平至 **387 tokens/輪（-97.3%）**。

---

## 第二層風險：巢狀分頁盲區與 500 列多維表格傾印

`@larksuiteoapi/lark-mcp` 同樣埋藏著隱蔽的 **第二層（`tools/call`）** 膨脹陷阱：

1. **隱藏的分頁參數（`params.page_size` vs. 頂層 `limit`）**：在 10 個讀取／列表工具中，沒有任何一個在頂層暴露 `limit` 或 `page` 欄位。分頁參數反而藏在 `params` 或 `data` 內（`page_size`、`page_token`），且 `bitable_v1_appTableRecord_search` 單次查詢允許高達 **500 筆資料列**。呼叫時若遺漏明確的小額 `page_size` 與 `field_names` 投影，就會回傳龐大的富文本、人員與附件物件 JSON 陣列。
2. **完整文件與聊天歷史傾印**：`docx_v1_document_rawContent` 會單次負載回傳整份飛書文件的原始純文字／結構，而 `im_v1_message_list` 則可能傳回高密度的多使用者卡片與討論串負載，並於後續每輪重播。

### 飛書 / Lark 實務防膨脹檢查清單

- **嚴格綁定多維表格投影**：呼叫 `bitable_v1_appTableRecord_search` 時務必明確指定 `params.page_size`（如 `20`–`50`）與 `data.field_names`，並搭配精確的 `filter` 條件。
- **為訊息與知識庫搜尋加上分頁**：對 `im_v1_message_list` 傳入明確的 `page_size` 與 `start_time`/`end_time` 時間窗，切勿掃描整個群組歷史。
- **限制原始文件拉取**：將 `docx_v1_document_rawContent` 置於 `16KB` 回應截斷護欄後方，防止數千字規格文件灌爆活躍上下文。

---

## 6 套 MCP 省 Token 方案對比

無論是在重型工作站（**193 個工具 = 99,331 tok/輪**的 5 伺服器堆疊可折疊至 **387 tok/輪**，降幅 **-99.6%**) 還是雙語飛書／Lark 設定中，這六款真實方案分別以不同機制處理第一層與第二層成本：

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一層：Schema | 僅限 Anthropic API 與 Claude Code | 初始省約 **85%** | 內建（`defer_loading: true`），0 代理 | Claude Code 內零本機代理設定 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema + 選用上限 | Claude Code、Cursor、Codex、Antigravity | 初始省 **70%–97%** | Rust 核心 + Python / TS / Rust CLI | 支援 `stdio`、Streamable HTTP、OAuth 與 `--shrinkfit`（>20k 字元） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 透過 TPA 隔離與 SARIF 檢查繞過 40/128 工具上限 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker + 資料庫 + Web GUI | 將飛書維運與寫碼工作區清晰隔開 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | **40%–80%+**（GitHub API JSON 實測 **59.1%**） | Python `terse-mcp` 透明代理 | 對 500 列 Bitable JSON 進行無損 `__terse_table__` 序列化 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | 第一層 + `16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | Lark 預設組合省 **97.3%**（14,153 → **387** tok/輪） | 純 Python 3.11+ 標準函式庫，0 外部依賴 | 跨 19 或 100+ OpenAPI 工具 `<0.2ms` BM25 折疊 + `16KB` 護欄 |

### 方案拆解與客觀取捨說明

1. **Anthropic Tool Search（`defer_loading`）**：讓 Claude Code 延遲載入 `bitable_*` 與 `drive_*` Schema 直到需要時才展開，削減約 85% 前置開銷。*取捨：* 僅綁定於 Claude / Anthropic API；無法在 Cursor 或 Codex CLI 運作，也不會壓縮 `docx_v1_document_rawContent` 回應。
2. **Atlassian Labs `mcp-compressor`**：若你透過 Streamable HTTP 暴露 `@larksuiteoapi/lark-mcp`，或需要 `--shrinkfit`（>20k 字元）回收大型 Bitable 查詢結果，這是極佳選擇。*取捨：* 依賴編譯式原生套件且缺少離線工作階段帳單剖析。
3. **`mcpproxy-go`**：若希望使用帶有 **TPA 隔離**的中央 Go 背景常駐服務並在 100+ 個 `-t preset.all` 端點間執行 BM25 檢索，這相當實用。*取捨：* 常駐服務生命週期與隔離審批對個人使用者略偏繁重，且不對第二層 Bitable JSON 鍵名去重。
4. **MetaMCP**：透過 Web GUI 命名空間將 `"Feishu Ops"` 與 `"Backend Dev"` 隔開。*取捨：* 需維護 Docker/Node.js + 後端資料庫，且**不會**在啟用中的 Lark 工作區內執行逐輪 BM25 折疊（14,153 個預設組合 Token 仍會同時載入）。
5. **Terse**：當 `bitable_v1_appTableRecord_search` 或 `im_v1_message_list` 回傳重複的 JSON 物件陣列時，它是理想的 **第二層**搭檔——透過 `__terse_table__` 無損壓縮鍵名與結構。*取捨：* 除非搭配第一層折疊代理，否則會完整保留全部 14,153 個第一層 Tokens。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：將 `@larksuiteoapi/lark-mcp` 從 **14,153 → 387 tokens/輪（-97.3%）**——且即使開啟 `-t preset.all`（100+ 工具）仍維持完全相同的 **387-token** 上限——同時強制套用 `16KB`（`16,384` B）回應護欄與離線 `token-autopsy` 診斷。*誠實的架構短板：* 目前僅支援 `stdio`（無 Web GUI，亦無遠端 Streamable HTTP 或 OAuth 代理）、硬性要求 **Python 3.11+**，且對超過 `16KB` 的回應執行帶分頁提示的硬性截斷，而非 Terse 式的無損編碼。

---

## 60 秒自我稽核與飛書 / Lark 實戰手冊

調整預設組合前，先離線稽核你的本機設定：

```bash
# 1. 量測 lark-mcp 與併掛伺服器的實際第 1 輪 Schema 權重
uvx hardfence mcp-audit

# 2. 歸因過去 7 天工作階段消耗（Schema 快取未命中 vs. Bitable/Doc 傾印）
uvx hardfence autopsy --days 7
```

- **若需要完整的 `-t preset.all`（100+ 工具）能力，卻不想撞破 Cursor 40 工具上限或每輪燃燒 ~75k+ tok**：將 `@larksuiteoapi/lark-mcp` 封裝於 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`mcpproxy-go`**）後方，讓常駐佔用維持僅 **387 tokens**。
- **若反覆查詢大型多維表格資料表**：在 `mcp-diet` 下層疊加 **Terse**，並傳入明確的 `params.page_size` + `data.field_names`。

---

## 常見問題解答（FAQ）

### 1. 為何 19 個工具的飛書 / Lark 預設組合每輪仍需 14,153 Token？
因為有 90.7%（`12,830` tokens）位於 OpenAPI 生成的 `inputSchema` 樹狀結構內——包含深度 18 的巢狀多維表格建表器（`bitable_v1_appTable_create` 佔 `2,142` tok）、31 組列舉（135 個值）與 `im_v1_chat_create`（`2,299` tok）。就連靜態精簡後仍遺留 `6,190` tokens，使延遲折疊顯著更具效率。

### 2. 若在 `@larksuiteoapi/lark-mcp` 啟用 `-t preset.all` 會發生什麼事？
啟用 `-t preset.all` 會暴露 100+ 個飛書 OpenAPI 端點，直接突破 Cursor 的 40 工具上限與每輪 ~75,000+ tokens，除非置於 BM25 折疊代理（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`）或 Anthropic `defer_loading` 後方。

### 3. 為何飛書讀取工具上看不到頂層 `limit` 篩選條件？
在 `@larksuiteoapi/lark-mcp` 中，分頁參數（`page_size`、`page_token`）巢狀嵌在 `params` 或 `data` 物件內，而非頂層引數。遺漏巢狀分頁的代理程式可能在單次 `bitable_v1_appTableRecord_search` 呼叫中意外拉回多達 500 筆多維表格紀錄。

### 4. `hardfence` 如何處理 `docx_v1_document_rawContent` 傾印？
`hardfence mcp-diet` 強制執行確定性的 `16KB`（`16,384`-byte）回應截斷上限並附帶分頁指引，防止數 MB 的文件或聊天傾印永久撐大後續對話輪次。

---

## 相關評測與延伸閱讀

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- 同類別通訊與工作區基準評測：[Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
