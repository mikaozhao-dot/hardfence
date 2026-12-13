# Gmail MCP（`taylorwilsdon/google_workspace_mcp`）Token 消耗評測：14,167 tok/輪拆帳與 Pydantic `anyOf` 膨脹分析

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [簡體中文](../../zh-CN/tools/gmail.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

將 `taylorwilsdon/google_workspace_mcp` 的 Gmail 模組（`gmail/*.py`）掛載到 Claude Code、Cursor、Codex CLI 或 Antigravity 後，AI 代理便能檢索收件匣、讀取單封或整串郵件對話、建立草稿、寄信並管理標籤與篩選規則。

即使只單獨啟用其中的 **14 個 Gmail 工具**（不疊加同一套件中的日曆、Docs 或雲端硬碟工具），光是 Gmail 模組每輪便固定消耗 **14,167 tok/輪**，單工具平均高達 **1,012 tok/工具**。更令人意外的是，整座伺服器的 **52.9% Token 預算**居然集中在短短兩個寫信工具的超長 docstring 說明書與 Pydantic 可空型別包裝上。

---

## 數據來源與核心指標邊界

| 評估維度 | 數值 / 結論 | 口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **公開倉庫實查估算** | 直接由公開倉庫 Python FastMCP 定義擷取工具 Schema |
| **評測目標倉庫** | `taylorwilsdon/google_workspace_mcp` | Commit `519111dd6ab9e25c210827065185b0485f84ca4d`（`gmail/*.py`） |
| **註冊工具數量** | **14 個** | 涵蓋搜尋、單封 / 批次讀取、討論串擷取、附件、草稿、寄信、標籤與篩選器 |
| **原始 Schema 開銷（第 1 輪）** | **14,167 tok/輪** | 依 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 確定性估算 |
| **單工具平均體積** | **1,012 tok/工具** | 在本次稽核的 5 款通訊與 CRM 工具中單工具均值最高 |
| **深度精簡後 Schema 體積** | **3,890 tok/輪** | 清除超長文件字串與可空 `anyOf` 冗餘後立刻驟降 **72.5%** |
| **折疊後開銷（`hardfence mcp-diet`）** | **387 tok/輪** | 降幅 **97.3%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Verbose prose`, `Deep schemas` | 頂層 `description` 佔 `8,401` tok（**59.3%**），含 `50` 組 `anyOf`（其中 `44` 組為可空包裝 `T \| None`） |

---

## 第一層帳單拆解：雙工具 7,500 Token 長文件與 44 組可空 `anyOf` 冗餘

逐一核對 `gmail/*.py` 匯出的 JSON Schema 後，可發現 Gmail MCP 的體積主要源自兩項疊加的 Python FastMCP 膨脹模式：

1. **兩個寄信工具吞掉半壁江山（頂層描述佔比 59.3%）：** 全庫 14 個工具的頂層 `description` 合計高達 **8,401 tok（佔全量 59.3%）**，`inputSchema` 則佔 **5,247 tok**（112 個屬性、13 組列舉共 37 個值）。其中僅 `draft_gmail_message`（**3,899** 原始 tokens，含 **7,667 字元**超長說明）與 `send_gmail_message`（**3,601** 原始 tokens，含 **7,442 字元**超長說明）兩項，便合計吃掉 **7,500 tok（佔整個 Gmail MCP 的 52.9%）**——作者把整套 HTML 格式規範、簽名處理規則、回覆標頭設定與使用範例全數寫進 docstring。
2. **Pydantic `T | None` 產生大量可空 `anyOf` 區塊：** 在 14 個工具之中，FastMCP / Pydantic 共編譯出 **50 組 `anyOf` 聯合定義**，其中 **44 組**僅為 `Optional[T]`（`T | None`）的可空包裝（`anyOf: [..., {"type": "null"}]`）。`draft_gmail_message` 獨佔 **17 組**，`send_gmail_message` 佔 **13 組**，直接把 Schema 巢狀深度推升至 **5–7 層**。

### `taylorwilsdon/google_workspace_mcp`（`gmail/`）體積最高的 5 個工具

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹成因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3,899** | 1,004 | 7,667 字元操作指南級 docstring + 17 組 Pydantic 可空 `anyOf` |
| 2 | `send_gmail_message` | **3,601** | 796 | 7,442 字元操作指南級 docstring + 13 組 Pydantic 可空 `anyOf` |
| 3 | `get_gmail_message_content` | **1,395** | 347 | 繁複的 HTML 與純文字內文擷取規範與格式參數 |
| 4 | `get_gmail_thread_content` | **721** | 211 | 整串郵件討論串格式化選項與參數說明 |
| 5 | `manage_gmail_label` | **668** | 259 | 標籤動作列舉（建立 / 更新 / 刪除）、可見性列舉與說明文本 |

由於 `gmail/` 的核心病灶在於大量說明文字與可空包裝噪訊，光靠 Schema 精簡即可將其從 **14,167 → 3,890 tokens（-72.5%）**；再搭配 `hardfence mcp-diet` 按需折疊，每輪固定前綴更可壓低至 **387 tok/輪（-97.3%）**。

---

## 第二層隱患：HTML 巢狀回覆鏈與無上限批次端點

當 AI 代理開始實際檢索與讀取收件匣時，**第二層（`tools/call` 回傳體）** 造成的上下文膨脹往往比 1.4 萬 Schema 更具破壞力：

1. **批次與討論串介面的 HTML 連鎖膨脹（`get_gmail_messages_content_batch`、`get_gmail_threads_content_batch`、`get_gmail_thread_content`）：** 若以 `body_format="html"` 或 `"raw"` 拉取討論串或批次郵件，回傳內容會挾帶完整 MIME 標頭、電子報內嵌 `<style>` 區塊、行銷追蹤標記，以及討論串中每一封信重複引用的歷史回覆鏈。
2. **附件與列表工具缺乏硬性分頁與格式邊界（`get_gmail_attachment_content`、`list_gmail_labels`、`list_gmail_filters`）：** 實查這 3 個工具的 `inputSchema` 均未定義 `page_size` 或 `format` 上限，其中 `get_gmail_attachment_content` 更可能把巨大的解碼後或 Base64 編碼附件內容直接倒回工作階段歷史。

### Gmail MCP 實務衛生守則

- **優先讀取中繼資料與純文字：** 呼叫 `get_gmail_message_content` 時一律優先傳入 `format="metadata"` 或 `body_format="text"`，非必要不請求 `"html"` 或 `"raw"`。
- **避免盲目呼叫 `*_batch` 批次掃描：** 先以 `search_gmail_messages` 搭配較小的 `page_size` 篩出目標訊息，再逐封按需讀取，避免一次傾倒 20 封信的長討論串。
- **攔截大型附件傾瀉：** 切勿無條件下載大型附件；務必維持 `16KB` 回傳體截斷上限處於啟用狀態。

---

## 6 款主流 MCP 省 Token 方案全景對比

在標準多伺服器工作站基準下（5 項常駐共 **193 個工具 = 99,331 tok/輪**，折疊後降至 **387 tok/輪**，降幅 **99.6%**），或是將 Gmail 與 Slack、CRM 自動化流程並用時，6 款真實方案的分工與表現如下：

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外本機代理** | 僅限 Anthropic API 與 Claude Code | 綁定 Claude 生態，無法用於 Cursor / Codex / Antigravity |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心壓縮代理 + 可選 `--shrinkfit` | 第一層 + 可選超長回收 | 省 **70%–97%** Schema | Rust 核心 + Python / TS / Rust CLI | 通用（支援 `stdio` / HTTP / OAuth） | 含編譯態相依套件，無離線工作階段帳單剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 守護程序 + BM25 + TPA 防投毒 | 第一層：Schema + 安全 | 透過 BM25 顯著削減初始載入 | 編譯態 Go 守護程序 + Web UI | 通用 | 常駐守護程序較重，不壓縮郵件討論串 JSON |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker / Node.js 閘道 + Workspace 隔離 | 工作區級實體隔離 | 取決於人工拆分粒度 | Docker + Node.js + 資料庫 + Web GUI | 通用（集中分發） | 啟用的工作區內部不會自動按輪折疊 |
| **[Terse](https://github.com/inth3shadows/terse)** | `__terse_dict__` / `__terse_table__` 無損壓縮 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 實測 **59.1%**） | Python `terse-mcp` 透明 `stdio` 代理 | 通用（`stdio` 用戶端） | **不折疊初始 Schema**，單獨使用仍背負 `14,167` tok 稅 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層 + 超長保護 + 稽核 | Gmail 14,167 → **387** tok/輪（**-97.3%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用（標準 `stdio` 用戶端） | 僅支援 `stdio`（無 Web UI / 遠端 HTTP），`>16KB` 採硬截斷而非無損重編碼 |

### 各方案取捨與 `hardfence` 誠實短板

1. **Anthropic Tool Search（`defer_loading`）：** 在純 Claude Code 環境下延遲載入 `draft_gmail_message` 與 `send_gmail_message`，可零代理節省約 85%。*取捨：* 綁定 Anthropic API / Claude Code，無法保護 Cursor 或 Codex CLI，也不會截斷 HTML 郵件傾倒。
2. **Atlassian Labs `mcp-compressor`：** 可跨壓縮等級精簡冗長 docstring，並支援 `stdio`、Streamable HTTP、OAuth 與 `--shrinkfit`（>20,000 字元）回收超長 `get_gmail_thread_content` 回傳體。*取捨：* 需編譯態 Rust / PyO3 / napi-rs 套件，且缺乏歷史工作階段計費剖析。
3. **`mcpproxy-go`：** 當 Gmail 需要與未受信任的第三方社群伺服器共存時，其 **Tool Poisoning Attack（TPA）隔離** 可偵測異常改寫的工具描述並強制審批把關。*取捨：* Go 守護程序管理較重，且不提供第二層無損 JSON 壓縮。
4. **MetaMCP：** 方便透過 Web GUI 命名空間將「收件匣與 CRM」從「程式開發」工作區隔離出去。*取捨：* 需要 Docker / Node.js 與資料庫，且每當切入「收件匣與 CRM」工作區時仍會一次載入全部 14,167 Gmail tokens。
5. **Terse：** 能無損壓縮批次 Gmail 回應與標籤列表中的重複結構化欄位。*取捨：* 單獨執行時第 1 輪依然會載入 7,500 tokens 的寫信 docstring，必須與第一層折疊器搭配使用。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）：** 零外部依賴純 Python 3.11+ 標準庫運作，將 Gmail 的 14 個工具從 **14,167 → 387 tok/輪（-97.3%）**，在 `16KB`（`16,384` 位元組）處攔截失控 HTML 討論串與 `get_gmail_attachment_content` 傾倒，並透過 `token-autopsy` 離線追蹤快取失效尖峰。*誠實短板：* 目前**僅支援本機 `stdio`**（無 Web UI，不支援遠端 Streamable HTTP 或 OAuth 代理），要求 **Python 3.11+**，且對超過 `16KB` 的回應採截斷加分頁提示，而非 Terse 式的無損結構序列化。

---

## 60 秒本機自我稽核與 Gmail 減負步驟

```bash
# 1. 離線測量 Gmail 與共掛 MCP 伺服器的真實 Schema 成本
uvx hardfence mcp-audit

# 2. 檢查近 7 天是 HTML 討論串回傳體還是前綴快取失效在燒錢
uvx hardfence autopsy --days 7
```

- **把 7,500 tok 的寫信文件稅移出第 1 輪：** 將 `taylorwilsdon/google_workspace_mcp` 掛在 **`hardfence mcp-diet`**（或 **`mcp-compressor`** / **`defer_loading`**）後方，讓 `draft_gmail_message`（`3,899` tok）與 `send_gmail_message`（`3,601` tok）只在實際草擬或寄信時才按需載入。
- **守住第二層討論串體積：** 強制使用 `body_format="text"`、避開對長電子報討論串呼叫 `*_batch`，並啟用 `16KB` 回傳體護欄。

---

## 常見問題解答（FAQ）

### 1. 為什麼僅僅兩個 Gmail 工具就吃掉整座伺服器 52.9% 的 Token？
因為 `draft_gmail_message`（`3,899` tok）與 `send_gmail_message`（`3,601` tok）各自在 docstring 內嵌了 7,400–7,600 多字元的完整操作手冊，並合計帶入 30 組 Pydantic `anyOf: [..., {"type": "null"}]` 可空聯合包裝。兩者相加就佔去全庫 `14,167` 原始 tokens 中的 `7,500` tokens。

### 2. 為什麼 Schema 精簡就能砍掉 Gmail MCP 72.5%，對部分 OpenAPI 伺服器卻效果有限？
因為 `taylorwilsdon/google_workspace_mcp` 的 Gmail 模組有 **59.3%（8,401 tok）** 屬於頂層自然語言說明，且 50 組 `anyOf` 聯合定義中有 44 組僅是冗餘的 `T | None` 可空包裝——這兩類雜訊都能被 `hardfence` 的 Schema 精簡乾淨剝除（`14,167 → 3,890` tok）。再經 `mcp-diet` 按需折疊，更可壓低至 `387` tok/輪（`-97.3%`）。

### 3. 這 14,167 Token 是否包含 `google_workspace_mcp` 同倉庫的 Drive、Docs 與 Calendar？
不包含。`14,167` tokens 僅涵蓋 `taylorwilsdon/google_workspace_mcp` 內的 **14 個 Gmail 工具**（`gmail/*.py`）。若同時啟用完整多服務 Google Workspace 套件，首輪 Schema 膨脹還會倍增，更需要第一層按需折疊。

### 4. 要如何避免 `get_gmail_thread_content` 一口氣塞爆上下文視窗？
讀取郵件時傳入 `body_format="text"` 以取代 `"html"` 或 `"raw"`，先以 `get_gmail_message_content(format="metadata")` 探測單封信件標頭，並掛在 `mcp-diet` 的 `16KB` 截斷防護（或 Atlassian `--shrinkfit`）後方。

---

## 相關評測與延伸閱讀

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類通訊與協作工具評測：[Slack MCP](./slack.md) | [飛書 / Lark MCP](./feishu-lark.md) | [Google Drive MCP](./google-drive.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md)
