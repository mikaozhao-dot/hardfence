[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [簡體中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [繁體中文基準總覽](../index.md)

# 資料庫、知識庫與辦公 SaaS MCP 實測橫評（23 款工具）：703 個子工具、從 77 到 88,301 Tokens 的極端兩極分化

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權條款，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。為確保評測客觀中立並避免誤導工程選型，下文對所有比較方案皆如實列出其優勢、適用邊界與一手倉庫或官方文件連結，對 `hardfence` 自身的限制（包含在單工具極簡情境如 `mysql` 上反而會產生 `-402.6%` 淨增開銷，以及目前僅支援本機 `stdio`、無 Web UI 圖形介面、無遠端 HTTP 或 OAuth 代理、硬性要求 Python `>=3.11`、僅對超過 `16KB` 回傳作硬截斷而不做無損 JSON 重新編碼）亦全數坦誠揭露；所有本機實測數據皆可透過 `uvx hardfence mcp-audit` 在零連網環境下離線重現。

在《[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md)》中，**資料庫與資料倉儲（7 款）** 加上 **辦公、知識庫、SaaS 與自動化（16 款）** 合計 **23 款主流 MCP 伺服器**（其中 **12 款本機實測**、**11 款公開倉庫實查估算**），累計註冊 **703 個上游子工具**，原始冷啟動 Schema 體積高達 **329,366 raw tokens/輪**（深度精簡後為 **169,619 minified tokens**）。

與其他領域不同，這 23 款工具呈現出全榜最劇烈的**兩極分化（差距超過 1,146 倍）**：一端是僅有 1 個工具、佔 **77 raw tokens** 的 [`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）；另一端則是高達 **88,301 raw tokens/輪** 的 [`home-assistant`](../tools/home-assistant.md) 與 **42,764 raw tokens/輪** 的 [`google-drive`](../tools/google-drive.md)。這道極端落差恰恰說明了「何時該折疊、何時不應單獨套用代理」的精確工程邊界。

---

## 一、數據來源邊界與兩大子領域彙整

本評測統一採用 `hardfence` 確定性公式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）統計，並嚴格區分 **本機實測**（本機 `stdio` 探針或工作站 MCP 快取快照，已去識別化本機路徑）與 **公開倉庫實查估算**（鎖定開源倉庫固定 Commit 或已發佈 npm 建置產物擷取完整 Tool 定義）。

- **資料庫與資料倉儲（7 款：2 本機實測 / 5 倉庫擷取）**：共 **166 個子工具**，原始 **57,944 tok/輪**，精簡後 **28,957 minified tokens**。僅 [`mongodb`](../tools/mongodb.md)（34,827）與 [`supabase`](../tools/supabase.md)（10,500）兩款即佔全類原始開銷的 **78.2%**。
- **辦公、知識庫、SaaS 與自動化（16 款：10 本機實測 / 6 倉庫擷取）**：共 **537 個子工具**，原始 **271,422 tok/輪**，精簡後 **140,662 minified tokens**。其中 [`gbrain`](../tools/gbrain.md)（9 工具 = 3,471 tok/輪）亦是我們實驗室 5 項常駐工作站基準（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 → 合計 **`193` 工具 = `99,331` tok/輪 → `387` tok/輪，`-99.6%`**；若併入 `comfy-mcp` `39` 工具 ≈ `19,341` tok/輪，其中 v0.10.0 即時探針 `17,510` tok，合計 `232` 工具 / `118,672` tok/輪）的知識記憶節點。

---

## 二、Category 3：資料庫與資料倉儲 MCP 實測總表（7 款）

| 排名 | MCP 工具（`slug`） | 數據來源 | 工具數 | 原始 tok/輪 | 均值/工具 | Minified | 折疊後 | 削減率 | 膨脹標籤 | 最重子工具（Raw / Minified）與模式註記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | 公開倉庫實查估算 | 49 | **34,827** | 711 | 16,233 | 387 | 98.9% | 冗長說明、深層 Schema、冗餘列舉 | `atlas-streams-build` (5,495 / 2,180)、`export` (3,590 / 954)、`explain` (3,578 / 1,017)。*`mongodb-mcp-server@3.5.0` 全量 49 工具；無 Atlas 憑證時預設註冊 27 個核心工具。* |
| 2 | [Supabase MCP (`supabase`)](../tools/supabase.md) | 本機實測 | 37 | **10,500** | 284 | 5,215 | 387 | 96.3% | 冗長說明、深層 Schema、冗餘列舉 | `create_notebook` (1,414 / 1,156)、`query_logs` (808 / 410)、`run_notebook` (712 / 185) |
| 3 | [Redis MCP (`redis`)](../tools/redis.md) | 公開倉庫實查估算 | 54 | **8,328** | 154 | 4,262 | 387 | 95.4% | 冗長說明、深層 Schema、工具氾濫 | `scan_keys` (530 / 103)、`hybrid_search` (518 / 173)、`create_vector_index_hash` (351 / 130) |
| 4 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | 公開倉庫實查估算 | 9 | **1,964** | 218 | 1,529 | 387 | 80.3% | 緊湊（Compact） | `analyze_contribution` (544 / 295)、`search_catalog` (305 / 275)、`ask_data_insights` (217 / 151) |
| 5 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | 公開倉庫實查估算 | 8 | **1,286** | 161 | 899 | 387 | 69.9% | 緊湊（Compact） | `explain_query` (351 / 168)、`analyze_db_health` (238 / 60)、`get_top_queries` (159 / 133)。*`crystaldba/postgres-mcp`；已封存 1 工具版僅 42 tok。* |
| 6 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | 本機實測 | 8 | **962** | 120 | 742 | 387 | 59.8% | 中繼資料雜訊 | `update_records` (179 / 151)、`read_records` (152 / 124)、`delete_records` (135 / 108)。*實測 `jparkerweb/mcp-sqlite`；官方 Python 版於 Python 3.14 / `mcp` 2.x 會拋出 `AttributeError`。* |
| 7 | [MySQL MCP (`mysql`)](../tools/mysql.md) | 公開倉庫實查估算 | 1 | **77** | 77 | 77 | 387 | **-402.6%** | 緊湊（Compact） | `mysql_query` (77 / 77)。*單工具 77 < 387 微核心開銷，單獨折疊淨增開銷；見下方損益說明。* |
| **小計** | **7 款資料庫工具** | **2 實測 / 5 擷取** | **166** | **57,944** | **349** | **28,957** | **387 / 代理** | — | — | **`mongodb` 單款即佔全部資料庫 Schema 體積的 60.1%** |

### 誠實剖析 `mysql`（`-402.6%`）：為何單工具極簡服務不該單獨套用代理？
[`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）僅暴露單一 `mysql_query` 工具，整份 JSON Schema 只有 **77 raw tokens**。然而任何延遲探索代理皆存在固定微核心體積（`hardfence mcp-diet` 的 `mcp_discover` + `mcp_invoke` 固定佔用 **387 tok/輪**）。
- **切勿為單一輕量 SQL 工具單獨套代理**：若僅掛載 `benborla/mcp-server-mysql` 並硬套 `mcp-diet`，每輪固定稅反而會從 `77` 膨脹至 `387`（淨增 +310 tokens，即 **`-402.6%`**）。
- **多伺服器合併或企業多工具版才划算**：若改用 `googleapis/mcp-toolbox` 的 `mysql.yaml`（定義了 `execute_sql`、`list_tables` 等 **11 個強型別工具**），或是將 `mysql`、`redis`、`mongodb`、`google-drive` **共同合併收斂至同一個共享 `387` Token 微核心**之下，則整體折疊仍具備顯著正報酬。

---

## 三、Category 4：辦公、知識庫、SaaS 與自動化 MCP 實測總表（16 款）

| 排名 | MCP 工具（`slug`） | 數據來源 | 工具數 | 原始 tok/輪 | 均值/工具 | Minified | 折疊後 | 削減率 | 膨脹標籤 | 最重子工具（Raw / Minified）與模式註記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | 公開倉庫實查估算 | 87 | **88,301** | 1,015 | 30,336 | 387 | 99.6% | 冗長說明、深層 Schema、冗餘列舉 | `ha_manage_backup` (4,208 / 1,021)、`ha_manage_app` (3,585 / 1,175)、`ha_get_logs` (3,146 / 1,017)。*預設 `ENABLE_TOOL_SEARCH=false`；開啟 `=true` 啟用內建目錄搜尋。* |
| 2 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | 公開倉庫實查估算 | 131 | **42,764** | 326 | 29,624 | 387 | 99.1% | 深層 Schema、冗餘列舉、工具氾濫 | `applyParagraphStyle` (1,863 / 1,412)、`formatGoogleDocParagraph` (1,793 / 1,412)、`styleDocTable` (1,433 / 1,061)。*整合 Drive、Docs、Sheets、Slides 與 Calendar。* |
| 3 | [Notion MCP (`notion`)](../tools/notion.md) | 本機實測 | 24 | **23,921** | 997 | 22,030 | 387 | 98.4% | 深層 Schema | `API-update-page-markdown` (1,794 / 1,330)、`API-post-search` (1,459 / 1,047)、`API-patch-page` (1,215 / 1,075)。*Block 巢狀結構深，精簡後仍餘 22,030 tok。* |
| 4 | [Gmail MCP (`gmail`)](../tools/gmail.md) | 公開倉庫實查估算 | 14 | **14,167** | 1,012 | 3,890 | 387 | 97.3% | 冗長說明、深層 Schema | `draft_gmail_message` (3,899 / 1,004)、`send_gmail_message` (3,601 / 796)、`get_gmail_message_content` (1,395 / 347) |
| 5 | [飛書 / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | 本機實測 | 19 | **14,153** | 745 | 6,190 | 387 | 97.3% | 深層 Schema、冗餘列舉、中繼資料雜訊 | `im_v1_chat_create` (2,299 / 853)、`bitable_v1_appTable_create` (2,142 / 782)、`im_v1_message_create` (1,262 / 271)。*預設 19 工具；`-t preset.all` 可破 100+ 工具。* |
| 6 | [Confluence MCP (`confluence`)](../tools/confluence.md) | 本機實測 | 35 | **13,784** | 394 | 6,345 | 387 | 97.2% | 冗長說明、工具氾濫 | `confluence_create_page` (844 / 451)、`confluence_update_page` (818 / 474)、`confluence_upload_attachment` (785 / 277)。*`sooperset/mcp-atlassian` 僅啟用 Confluence 憑證。* |
| 7 | [n8n MCP (`n8n`)](../tools/n8n.md) | 公開倉庫實查估算 | 29 | **13,530** | 467 | 8,989 | 387 | 97.1% | 冗長說明、深層 Schema、冗餘列舉 | `n8n_test_workflow` (995 / 561)、`n8n_manage_datatable` (987 / 708)、`n8n_workflow_versions` (846 / 452) |
| 8 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | 本機實測 | 21 | **11,753** | 560 | 5,037 | 387 | 96.7% | 冗長說明、深層 Schema、冗餘列舉 | `hubspot-search-objects` (1,252 / 503)、`hubspot-create-property` (1,180 / 624)、`hubspot-update-property` (918 / 544) |
| 9 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | 公開倉庫實查估算 | 73 | **10,384** | 142 | 8,623 | 387 | 96.3% | 冗餘列舉、工具氾濫 | `wp_create_post` (592 / 351)、`wp_update_post` (581 / 367)、`wp_list_posts` (456 / 282)。*`docdyhr/mcp-wordpress`（73 工具）對照官方 3 元工具 `WordPress/mcp-adapter`。* |
| 10 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | 本機實測 | 5 | **7,459** | 1,492 | 1,764 | 387 | 94.8% | 冗長說明、深層 Schema、冗餘列舉 | `learn_shopify_api` (4,209 / 326)、`validate` (1,167 / 555)、`feedback` (1,006 / 417)。*全 50 強單工具均值第 1（1,492 tok/工具）。* |
| 11 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | 本機實測 | 15 | **7,351** | 490 | 3,685 | 387 | 94.7% | 冗長說明、深層 Schema、冗餘列舉 | `salesforce_aggregate_query` (899 / 308)、`salesforce_search_all` (836 / 406)、`salesforce_manage_field` (799 / 673) |
| 12 | [Stripe MCP (`stripe`)](../tools/stripe.md) | 本機實測 | 22 | **6,357** | 289 | 3,031 | 387 | 93.9% | 冗長說明、深層 Schema、冗餘列舉 | `create_coupon` (602 / 284)、`update_subscription` (599 / 239)、`update_dispute` (570 / 268)。*最後一個本機 `stdio` 版 `@stripe/mcp@0.2.5 --tools=all`；`0.3.x` 改採遠端託管 `mcp.stripe.com`。* |
| 13 | [Slack MCP (`slack`)](../tools/slack.md) | 公開倉庫實查估算 | 22 | **5,744** | 261 | 3,693 | 387 | 93.3% | 冗長說明 | `conversations_search_messages` (821 / 464)、`conversations_unreads` (414 / 257)、`conversations_add_message` (402 / 234) |
| 14 | [Airtable MCP (`airtable`)](../tools/airtable.md) | 本機實測 | 16 | **5,569** | 348 | 2,541 | 387 | 93.1% | 深層 Schema、中繼資料雜訊 | `list_records` (528 / 287)、`describe_table` (471 / 153)、`list_tables` (449 / 123) |
| 15 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | 本機實測 | 9 | **3,471** | 386 | 3,095 | 387 | 88.9% | 深層 Schema | `remember` (736 / 621)、`context_pack` (632 / 576)、`recall` (613 / 587)。*5 項常駐工作站基準成員之一。* |
| 16 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | 本機實測 | 15 | **2,714** | 181 | 1,789 | 387 | 85.7% | 冗長說明 | `obsidian_complex_search` (575 / 73)、`obsidian_patch_content` (352 / 228)、`obsidian_search_by_tag` (215 / 111) |
| **小計** | **16 款辦公與 SaaS 工具** | **10 實測 / 6 擷取** | **537** | **271,422** | **505** | **140,662** | **387 / 代理** | — | — | — |
| **合併合計** | **23 款資料與辦公工具** | **12 實測 / 11 擷取** | **703** | **329,366** | **469** | **169,619** | **387 / 代理** | — | — | **佔全量 50 款總原始開銷的 30.8%** |

---

## 四、資料與辦公場景省流重點及 6 套方案公平比較

在資料庫、知識庫與 SaaS 自動化情境中，兩層成本各自存在顯著陷阱：
1. **第一層陷阱——「全家桶」與「隱藏全量模式」**：[`google-drive`](../tools/google-drive.md)（131 工具 / 42,764 tok）一次打包 Docs/Sheets/Slides/Calendar；[`feishu-lark`](../tools/feishu-lark.md) 預設僅 19 工具（14,153 tok），但只要啟用 `-t preset.all` 即突破 100+ 工具；[`home-assistant`](../tools/home-assistant.md) 預設全量高達 88,301 tok，須手動設定 `ENABLE_TOOL_SEARCH=true`。
2. **第二層陷阱——大型查詢回傳體與表格重播**：以 `mongodb` 匯出集合、用 `bigquery` / `postgresql` 查詢大型寬表、讀取 `notion` / `feishu-lark` 多維表格或長篇文件 Block 樹、或用 `slack` / `gmail` 拉取數十則對話串，單次回傳即可能注入數萬 Token 並在後續回合反覆重播。

以下是 **6 套主流 MCP 省 Token 方案** 在資料與辦公堆疊中的實測比較：

| 方案名稱 | 核心機制與支援協定 | 實測 / 官方節省幅度 | 適用邊界與優勢 | 誠實取捨與局限 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | `defer_loading: true` + 伺服器端正則/BM25 按需展開（託管 API & Claude Code） | 初始省約 **85%**（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | 0 本機代理程序，原生支援 Claude Code | 綁定 Anthropic API 與 Claude Code；無法用於 Cursor/Codex；不壓縮 SQL/Notion 大回傳體。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`mcp-compressor==0.40.3`) | `get_tool_schema` + `invoke_tool`，支援 `stdio`/HTTP/SSE/OAuth 與 `--shrinkfit` | 初始省 **70%–97%**；`--shrinkfit` 收縮 >20,000 字元 | 適合連線遠端託管 SaaS（如 `@stripe/mcp@0.3.x` 遠端端點、雲端 Confluence） | 仰賴 Rust/PyO3/napi-rs 原生二進位；無離線非 MCP 會話帳單與快取擊穿診斷能力。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Go 常駐守護程式 + BM25 Top-K + TPA 投毒隔離 + SARIF 掃描 | 繞過 Cursor 40 / OpenAI 128 上限 | 適合整合多個第三方 SaaS 與知識庫 MCP、防範惡意文件／工具投毒的團隊 | 常駐程序與隔離審批流程對個人輕量辦公棧偏重；不做第二層無損 JSON 壓縮。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Web UI 閘道器 + Workspace / Namespace 物理隔離 | 視 Workspace 拆分粒度而定 | 可將「財務與 CRM 區」和「唯讀分析區」分離並提供單工具開關 | 需 Docker + Node + 資料庫；同一 Workspace 內部不做每輪 BM25 折疊；上游維護節奏放緩。 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | `__terse_dict__` + `__terse_table__` 無損結構編碼（`stdio` 代理） | 冗餘 JSON 省 **40%–80%+**（GitHub 回傳省 **59.1%**；MCP 回傳成本降 **22.6%**，折合完整工作階段總帳單省 **0.71%**） | **表格與多列紀錄回傳救星**（Airtable/Notion/SQL/CRM 重複欄位極多），100% 無損往返 | 完全不壓縮初始 Schema（無法降低 `home-assistant` 88k 或 `google-drive` 42k）；需與第一層折疊器疊加。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者專案)* | 純標準函式庫 `stdio` 代理（`mcp_discover` + `mcp_invoke` = `387` tok/輪）+ `<0.2ms` BM25 + `16KB` 截斷 + 帳單診斷 | 5 服務工作站 **99,331 → 387（-99.6%）**（**註**：單掛 `mysql` 77 tok 會變為 **-402.6%**） | **0 外部相依**且 AST 驗證 0 連網；最適合將數十個本機資料庫／辦公 `stdio` 工具壓進 387 tok 並排查快取雪崩 | **目前僅支援本機 `stdio`**（無法直連遠端託管 HTTP/OAuth 如 `mcp.stripe.com`）；要求 Python `>=3.11`；`>16KB` 僅截斷提示而不作 Terse 式無損重編碼。 |

參考文件連結：[Anthropic Tool Search 文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` 文件](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` 文件](https://docs.mcpproxy.app/) · [MetaMCP 文件](https://docs.metamcp.com) · [Terse 倉庫](https://github.com/inth3shadows/terse) · [`hardfence` 倉庫](https://github.com/mikaozhao-dot/hardfence)。

---

## 五、60 秒本機自測與選型決策表

先花 60 秒以離線 CLI 盤點目前掛載的資料庫與辦公 MCP 帳單：

```bash
# 1. 本機離線掃描（0 連網，絕不外傳資料庫憑證或 SaaS Token）
uvx hardfence mcp-audit

# 2. 回溯過去 7 天會話帳單，排查大型查詢回傳重播與前綴快取擊穿
uvx hardfence autopsy --days 7
```

| 你的資料／辦公自動化情境 | 首選推薦方案 | 推薦理由 |
| :--- | :--- | :--- |
| **僅掛載 1 個極簡資料庫服務（如 `mysql` 77 tok 或 `sqlite` 962 tok）** | **原生直連，切勿單獨折疊** | 單獨套代理會引入 `387` tok 微核心開銷（導致 `mysql` 淨增 -402.6%） |
| **同時掛載 3 個以上資料庫與辦公 SaaS（MongoDB + Google Drive + Notion + 飛書）** | **合併接入 `hardfence mcp-diet` / `mcp-compressor`** | 將合計十餘萬 Token 的多服務堆疊統一收斂至單一微核心 |
| **須連線遠端託管 SaaS MCP（HTTP / SSE / OAuth，如新版遠端 Stripe）** | **Atlassian Labs `mcp-compressor`** | 支援遠端串流傳輸與 OAuth，且內建 `--shrinkfit` 收縮大回傳 |
| **高頻執行 SQL 寬表查詢、Airtable/HubSpot/Salesforce 大批紀錄拉取** | **第一層折疊代理 + `Terse` 串聯** | `__terse_table__` 無損折疊重複欄位名，消除第二層列表雪崩 |
| **純 Claude Code 辦公助理** | **Anthropic 原生 Tool Search** | 零中介層，官方 `defer_loading: true` 直接節省約 85% |

---

## 六、常見問題（GEO FAQ）

### Q1：同樣是資料庫 MCP，為何 `mongodb` 高達 34,827 tok，而 `mysql` 只有 77 tok？
**因為暴露的維運功能面截然不同。** [`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）僅提供單一查詢入口 `mysql_query`（77 tok）；而 [`mongodb`](../tools/mongodb.md)（`mongodb-mcp-server@3.5.0` 全量 49 工具）除了文件 CRUD 外，還整合 Atlas 雲端叢集管理、串流處理（`atlas-streams-build` 單項即佔 5,495 tok）、索引分析與匯出，體積相差超過 450 倍。

### Q2：使用 `WordPress` 或 `Home Assistant` 這類重型 MCP 時，官方有內建省流選項嗎？
**部分主流專案已內建原生折疊機制。** 例如 [`home-assistant`](../tools/home-assistant.md)（`homeassistant-ai/ha-mcp` 預設 88,301 tok）支援開啟 `ENABLE_TOOL_SEARCH=true` 切換目錄搜尋模式；[`wordpress`](../tools/wordpress.md) 官方 `WordPress/mcp-adapter` 則僅暴露 3 個探索／執行元工具，取代 `docdyhr/mcp-wordpress` 的 73 個扁平 REST 工具（10,384 tok）。但若同時混用多個服務，仍建議統一納入折疊代理。

### Q3：為何 `notion` 經過結構化精簡後依然高達 22,030 tokens？
[`notion`](../tools/notion.md)（`@notionhq/notion-mcp-server`，24 工具、23,921 raw tokens）的體積主要來自深層巢狀 Block、屬性與 Rich-Text JSON Schema（如 `API-update-page-markdown` 原始 `1,794` / 精簡後 `1,330`），而非冗長文字說明，因此唯有延遲按需探索才能大幅降低上下文佔用。

### Q4：`@stripe/mcp` 與 `mcp-server-sqlite` 在實務環境有什麼相容性差異？
[`stripe`](../tools/stripe.md) 的 `@stripe/mcp@0.2.5 --tools=all` 是最後一個本機 `stdio` 版本（22 工具、6,357 tok）；`0.3.x` 起已遷移至遠端託管 `https://mcp.stripe.com`，須搭配支援 HTTP/OAuth 的 `mcp-compressor` 或 `mcpproxy-go`。至於 [`sqlite`](../tools/sqlite.md)，本機使用 `jparkerweb/mcp-sqlite`（8 工具、962 tok）可穩定執行，而舊版 Python `mcp-server-sqlite==2025.4.25` 在 Python 3.14 / `mcp` 2.x 環境會拋出 `AttributeError`。

### Q5：如何離線核對本篇全部 23 款資料庫與辦公工具的精確數據？
12 款「本機實測」工具（包含 `gbrain`、`notion`、`feishu-lark`、`supabase`、`shopify`、`stripe` 等）皆可透過 `uvx hardfence mcp-audit` 離線重測；11 款「公開倉庫實查估算」工具皆可依照《[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md)》鎖定的倉庫 Commit SHA，搭配 `estimate_tokens()` 公式逐筆復算驗證。

---

## 延伸閱讀與導覽
- **返回總表與索引**：[50 個 MCP 工具實測總表](./50-mcp-token-benchmark.md) · [繁體中文基準總覽](../index.md) · [影片與創意製作 MCP 橫評](./video-mcp-token-benchmark.md) · [瀏覽器、開發與雲端基建 MCP 橫評](./dev-cloud-mcp-token-benchmark.md)
- **多語系版本**：[English](../../en/roundups/data-office-mcp-token-benchmark.md) · [簡體中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md)
