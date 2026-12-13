# WordPress MCP（`docdyhr/mcp-wordpress`）Token 基準測試：73 個扁平 REST 工具 vs 3 元工具架構，如何直降 96.3%？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [簡體中文](../../zh-CN/tools/wordpress.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板（僅支援本機 `stdio`、要求 Python `3.11+`、對超 `16KB` 回傳體執行硬截斷且無 Web UI 或遠端 HTTP 代理），並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

WordPress 橋接套件幾乎比任何 CMS 生態都更鮮明地呈現了 MCP 架構的根本分歧。在針對 `docdyhr/mcp-wordpress`（`mcp-wordpress@4.2.20`）進行 **公開倉庫實查估算** 時，將每個 WordPress REST 端點一對一暴露為扁平獨立工具，一共產生了 **73 個工具**、每輪合計 **10,384 tokens/輪**——即便單個工具的平均體積其實相當精悍（僅 **142 tokens/工具**）。

關鍵在於，正因為這 `73` 個工具並沒有冗長的多段式 docstring，單純做 Schema 精簡幾乎毫無作用（`10,384` → `8,623` tokens，僅 **-17.0%**）。想真正壓低第 1 輪帳單必須靠結構性折疊：要嘛改採官方 GPL-2.0 授權的 `WordPress/mcp-adapter`（僅暴露 **3 個元工具**），要嘛用 `hardfence mcp-diet` 包裹 `docdyhr/mcp-wordpress`，把第 1 輪負載壓低至 **387 tokens/輪**（**-96.3%**）。

---

## 數據來源與量化基準摘要

| 指標項目 | 擷取估算值 | 證據與口徑說明 |
| :--- | :--- | :--- |
| **數據來源** | **公開倉庫實查估算** | 自公開程式碼倉庫與 npm 建置產物靜態擷取 `tools/list` Schema |
| **目標倉庫** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress`（`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`，`mcp-wordpress@4.2.20` `dist/tools/index.js`） |
| **註冊工具數** | `73` 個 | 扁平 REST 端點一對一目錄（已超越 Cursor 40 工具上限） |
| **原始冷啟動 Schema** | `10,384` tok/輪 | 頂層 `description` 佔 `2,584`、`inputSchema` 佔 `6,405`、含 `9` 個 `title` 中繼資料欄位 |
| **單工具平均體積** | `142` tok | 單工具偏輕，但 73 個工具累積形成典型工具蔓延（`Tool sprawl`） |
| **精簡後 Schema 體積** | `8,623` tok/輪 | 經 `minify_tool_schema()` 僅降 **-17.0%**，證實壓字救不了端點數量過多 |
| **折疊後開銷（`mcp-diet`）** | **`387`** tok/輪 | 透過 `mcp_discover` + `mcp_invoke` 微核心降幅達 **96.3%** |
| **主要膨脹驅動** | `Redundant enums`, `Tool sprawl` | 73 個扁平 REST 端點 + 重複宣告的文章 / 頁面 / 留言狀態列舉 |

---

## 第一層帳單拆解：為何 73 個扁平 WordPress 工具抗拒精簡

不同於文件說明偏重的 [Shopify Dev MCP](./shopify.md)（精簡散文就能砍掉 `76.4%`），`docdyhr/mcp-wordpress` 的問題在於**橫向工具蔓延（Tool sprawl）**：

1. **按 REST 端點切分的 73 個扁平工具：** `dist/tools/index.js` 目錄把 WordPress 管理作業拆散成 `11` 個 `wp_seo_*`、`6` 個 `wp_performance_*`、`7` 個 `wp_list_*`、6 個文章工具、7 個留言工具、6 個頁面工具、6 個使用者工具、5 個媒體工具、5 個分類工具、5 個標籤工具、4 個快取工具、3 個驗證工具與 3 個應用程式密碼工具。橫跨 `178` 個屬性（最大深度 `5`），`inputSchema` 佔了 `6,405` tokens（`61.7%`），描述反而僅佔 `2,584` tokens（`24.9%`）。
2. **重複的狀態與角色列舉（`15` 組列舉共 `70` 個值）：** `wp_create_post`、`wp_update_post`、`wp_list_posts` 以及頁面 / 留言端點一再重複定義完全相同的 WordPress 狀態列舉（`publish`、`draft`、`pending`、`private`、`future`）。
3. **為何精簡失效（僅 `-17.0%`）且 73 工具擊穿 IDE 上限：** 把 73 個原本就精簡的工具刪去說明後，依然剩下 `8,623` 個結構性 tokens——不但依舊偏重，且仍**超越 Cursor 的 40 工具硬上限**（`73 > 40`）。唯有元工具折疊（`mcp-diet`、`mcp-compressor`、`mcpproxy-go` 或 `defer_loading`）能同時解決 Token 重量與工具數上限。
4. **與官方 `WordPress/mcp-adapter` 的架構對比：** 值得留意的是，官方 `WordPress/mcp-adapter`（GPL-2.0）從源頭避開扁平 REST 蔓延，僅暴露 **3 個探索 / 執行元工具**（`mcp-adapter-discover-abilities`、`get-ability-info`、`execute-ability`）——這與 `mcp-diet` 在外部代理層為任意 `stdio` MCP 伺服器提供的微核心模式完全一致。

### `docdyhr/mcp-wordpress` 體積最高的 5 個工具

| 工具名稱 | 原始 Token | 精簡後 Token | 主要 Schema 膨脹成因 |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | 文章欄位 + 重複的 `status`/`comment_status`/`ping_status` 列舉 |
| `wp_update_post` | `581` | `367` | 複製 `wp_create_post` Schema + 目標 `id` 與分類標籤陣列 |
| `wp_list_posts` | `456` | `282` | 分頁、日期區間、作者 / 分類 / 標籤篩選與排序列舉 |
| `wp_list_users` | `271` | `120` | 角色 / 上下文篩選參數（且缺乏 `per_page`/`page` 分頁欄位） |
| `wp_switch_auth_method` | `265` | `229` | 多驗證方式切換結構（`app-password`、`jwt`、`cookie` 等） |

---

## 第二層成本風險：缺少分頁參數與算繪後的 Gutenberg HTML 傾倒

即便已經將 `10,384`-token Schema 折疊至 `387` tokens，**第二層（`tools/call` 負載膨脹）** 依然能迅速淹沒 WordPress 編輯工作階段：

- **19 個讀取 / 列表工具在 Schema 中缺乏 `per_page`/`page` 分頁限制：** 具體來說，`wp_list_users`、`wp_list_plugins`、`wp_list_themes`、`wp_search_site`、`wp_get_post_revisions`、`wp_get_page_revisions` 與 `wp_seo_site_audit` 在 `inputSchema` 內皆未暴露 `per_page` 或 `page` 上限。面對裝有數十個外掛、數百位帳號或龐大修訂歷史的成熟網站，單次呼叫便會倒出毫無上限的 JSON 陣列。
- **算繪後 HTML 與 Gutenberg 區塊註解（`wp_list_posts`、`wp_get_post`、`wp_get_post_revisions`）：** WordPress REST 物件同時回傳原始與算繪後的 HTML 欄位（`content.rendered`、`excerpt.rendered`）、冗長的 `<!-- wp:paragraph -->` Gutenberg 區塊註解、Yoast / SEO 中繼區塊，以及每筆文章都攜帶的 `_links` HAL 超媒體陣列。
- **發布預覽停頓導致 Prompt 快取失效：** 在檢視 WordPress 後台、修改 CSS 或外掛除錯之間切換常會超過 5 分鐘 Prompt 快取 TTL 視窗，致使對話歷史中未經修剪的 REST 負載全部重新計費。

### WordPress MCP 第二層實務防護措施

1. **固定限制 `per_page`（例如 `5`–`10`）並以 `status` 篩選：** 呼叫 `wp_list_posts` 等支援分頁的端點時保持較小的 `per_page`，切勿拉取預設 10–100 篇文章批次。
2. **避免在編輯途中執行全站健檢與修訂歷史傾倒：** 將 `wp_get_post_revisions`、`wp_search_site` 與 `wp_seo_site_audit` 視為針對性診斷工具，不要當成每輪例行前檢。
3. **評估 `WordPress/mcp-adapter` vs `mcp-diet` + `Terse`：** 若環境支援 WordPress 6.8+ Abilities API 與 `WordPress/mcp-adapter`（GPL-2.0），可直接獲得原生 3 元工具探索；若透過 `stdio` 使用 `docdyhr/mcp-wordpress`，請以 `hardfence mcp-diet` 包裝（`10,384 → 387` tok + `>16KB` 截斷護欄），並於大量讀取結構化文章陣列時視需求疊加 **Terse**。

---

## 6 款主流 MCP 省 Token 方案對比（WordPress 工作流）

| 方案名稱 | 核心技術路線 | 治理層級 | Schema / 回傳體節省幅度 | 執行環境依賴 | 跨用戶端通用性 | 核心侷限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 官方 `defer_loading: true` 延遲載入 | 第一層：Schema | 初始節省約 **85%** | **0 額外代理程序** | 僅限 Claude API / Claude Code | 無法用於 Cursor / Codex，且不壓縮 `wp_list_posts` HTML |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Rust 核心元工具代理 + 分級壓縮 | 第一層 + 可選 `--shrinkfit` | 省 **70%–97%** Schema | Rust / Python / TS 套件 + CLI | 通用 | 擅長銜接本機與遠端 HTTP/OAuth，無離線工作階段剖析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 本機守護程序 + BM25 + TPA 隔離 | 第一層：Schema + 安全 | 透過 BM25 大幅削減初始集 | 編譯態 Go 守護程序 + Web UI | 通用 | 輕鬆繞過 Cursor 40 工具上限，但個人建站守護程序偏重 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Docker + Web UI 按 Workspace 隔離 | 工作區級實體隔離 | 取決於工作區拆分粒度 | Node.js + Docker Compose + Web GUI | 通用 | 啟用「WordPress CMS」工作區時 73 工具仍全量載入 |
| **[Terse](https://github.com/inth3shadows/terse)** | 無損結構化編碼壓縮 JSON 回傳 | **第二層：回傳體** | 冗餘 JSON 省 **40%–80%+**（GitHub 基準 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可疊加） | **不減少 73 工具數量**，仍會觸發 Cursor 40 工具上限 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | `<0.2ms` BM25 折疊 + `16KB` 截斷 + 剖析 | 第一層 + `>16KB` 封頂 + 稽核 | WordPress 降 **96.3%**（`10,384 → 387`）；5 項基準 `193` 工具 `99,331 → 387`（**-99.6%**） | 純 Python 3.11+ 標準庫（0 外部依賴） | 通用 `stdio` | 僅支援 `stdio`（無 Web UI / 遠端 HTTP 代理），超 `16KB` 硬截斷而非無損編碼 |

### `hardfence` 在 WordPress 場景的誠實架構取捨

- **要求 `stdio` 傳輸與 Python `3.11+`：** `hardfence mcp-diet` 能乾淨包裹 `npx -y mcp-wordpress` 等本機 `stdio` 伺服器，但不提供 Web UI，也沒有跨團隊遠端託管 WordPress MCP 所需的遠端 Streamable HTTP / OAuth 代理。若使用遠端 HTTP 端點，請改選 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **MetaMCP**。
- **硬性 `>16KB` 截斷 vs 無損序列化：** 當 `wp_list_posts` 或 `wp_get_post_revisions` 回傳超過 `16KB` 的 Gutenberg HTML 時，`hardfence` 會截斷並提示分頁縮小範圍，而不進行 **Terse** 式的無損 JSON 鍵名折疊。

---

## 60 秒本機自我稽核與組態建議

```bash
# 1. 檢查 WordPress 的 73 個工具是否已突破第 1 輪預算或 40 工具上限
uvx hardfence mcp-audit

# 2. 檢視近 7 天對話紀錄中的快取崩潰或無分頁 wp_list_* 傾倒
uvx hardfence autopsy --days 7
```

- **內容站與電商協作堆疊：** 將 `docdyhr/mcp-wordpress`（`10,384` tok）與 [Shopify Dev MCP](./shopify.md)（`7,459` tok）及 [Stripe MCP](./stripe.md)（`6,357` tok）一併收進 `mcp-diet`，即可將 `100` 個上游工具（`24,200` tokens）直接壓縮為 **2 個微核心工具（`387` tokens/輪）**。

---

## 常見問題解答（FAQ）

### 1. 為什麼 Schema 精簡僅能減少 `docdyhr/mcp-wordpress` 17.0%？
因為它每個 REST 工具平均只有 `142` tokens（73 個工具合計描述僅 `2,584` tokens）。移除散文後仍剩下 `8,623` tokens 的結構化 REST 參數——因此**工具折疊**（`10,384 → 387`，**-96.3%**）或 3 元工具伺服器設計（`WordPress/mcp-adapter`）才是根本解方。

### 2. `docdyhr/mcp-wordpress` 會撞上 Cursor 的 40 工具上限嗎？
會。直接暴露 `73` 個活躍工具已超過 Cursor 40 工具上限，除非你手動停用部分工具群組，或是將其包裝在 BM25 折疊代理（`hardfence mcp-diet`、`mcpproxy-go` 或 Atlassian `mcp-compressor`）後方，只向模型暴露 2–5 個元工具。

### 3. `docdyhr/mcp-wordpress` 與官方 `WordPress/mcp-adapter` 有何差異？
`docdyhr/mcp-wordpress` 將 WordPress REST 端點一對一對應為 `73` 個扁平工具（`10,384` tokens），透過 npm（`mcp-wordpress@4.2.20`）即可快速設定，但第一層上下文較重；官方 `WordPress/mcp-adapter`（GPL-2.0）則使用 **3 個元工具**（`mcp-adapter-discover-abilities`、`get-ability-info`、`execute-ability`）在 WordPress 內部原生達成漸進式按需探索。

### 4. 哪些 WordPress MCP 工具最容易造成第二層上下文爆倉？
務必留意缺乏 `per_page`/`page` 上限的 `19` 個讀取工具（`wp_list_users`、`wp_list_plugins`、`wp_list_themes`、`wp_search_site`、`wp_get_post_revisions`、`wp_seo_site_audit`），以及未限制筆數而回傳算繪 HTML 與 Gutenberg 區塊註解的 `wp_list_posts` 呼叫。

---

## 相關評測與索引導覽

- [繁體中文基準總覽](../index.md)
- [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公協作 MCP 橫評](../roundups/data-office-mcp-token-benchmark.md)
- 同類工具評測：[Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
