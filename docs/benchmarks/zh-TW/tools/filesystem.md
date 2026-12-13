**語言：** [English](../../en/tools/filesystem.md) | [簡體中文](../../zh-CN/tools/filesystem.md) | [繁體中文基準總覽](../index.md) · **導覽：** [瀏覽器、開發與雲端基礎設施橫評](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)

# Filesystem MCP Token 消耗實測：5,769 初始 Schema 背後，為什麼第二層檔案重播才是真正帳單殺手？

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相關說明**：我是開源專案 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 授權，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文對所有同類方案均如實列出優勢、適用邊界與開源連結，對 `hardfence` 自身短板亦不做迴避；所有本機實測數據皆可使用 `uvx hardfence mcp-audit` 離線複現。

從表面數據來看，官方參考實作 [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) 似乎是所有常用開發類 MCP 中最輕量、最克制的一個：在本機 `stdio` 實測中，它的 **`16` 個工具每輪僅消耗 `5,769` Token（平均 `361` tok/工具）**——遠低於 `sentry`（`90,743` tok）與 `github`（`48,589` tok）。

然而將 `@modelcontextprotocol/server-filesystem` 放進顯微鏡下檢視，它恰好揭示了 MCP 成本最佳化中**最容易被忽略的兩條鐵律**。第一，在第一層（`tools/list`）上，這 `5,769` Token 裡居然有超過一半並非輸入參數定義，而是大段 `description`（`1,503` tok）、`outputSchema`（`1,024` tok）、`annotations`（`437` tok）與 `title`（`71` tok），使 `minify_tool_schema()` 一刀就能砍掉 **`-67.7%`**（降至 `1,863` Token），再經 `mcp-diet` 摺疊更直降至 **`387` Token（`-93.3%`）**。第二，它是全矩陣中最典型的**「第一層溫和、第二層失控」**樣本——一次未限制行數的 `read_text_file`、一次回傳 base64 的 `read_media_file`，或一次未排除目錄的 `directory_tree`，就能把數十 KB 到數 MB 的內容直接釘死在多輪對話歷史中反覆重播。

---

## 數據來源邊界與實測總覽

- **數據來源邊界**：**`本機實測`**（`local_measured`）
- **核驗依據（`evidence_ref`）**：本機 stdio 探針（`mcp_probe.probe_server`）：`npx -y @modelcontextprotocol/server-filesystem /tmp`
- **確定性 Token 測算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（針對精簡 UTF-8 JSON 計算，全矩陣 50 篇統一採行）
- **歷史殘留工具提示**：雖然總計僅有 `16` 個工具，目錄中仍保留著已棄用的重複工具 `read_file`（原始 `302` / 精簡後 `150` Token，描述明確寫著 *"DEPRECATED: Use read_text_file instead."*），與新版 `read_text_file`（`401` / `157` Token）同時暴露。

| 實測指標 | 數值 | 工程含義 |
| :--- | ---: | :--- |
| **註冊工具數（`tool_count`）** | **16** 個 | 單獨掛載不會觸發 Cursor `40` 或 OpenAI `128` 工具上限 |
| **原始 Schema 體積（`raw_tokens`）** | **5,769** tok/輪 | `19,634` 位元組精簡 JSON 在第 1 輪即注入系統前綴 |
| **單工具平均體積（`avg_tokens_per_tool`）** | **361** tok/個 | 高於 `github`（`308`），主要被說明文字與回傳 Schema 拉高 |
| **精簡後體積（`minified_tokens`）** | **1,863** tok/輪 | `minify_tool_schema()` 降幅高達 **-67.7%**，剝離大量非輸入中繼資料 |
| **摺疊代理微核心（`folded_tokens`）** | **387** tok/輪 | 經 `hardfence mcp-diet` 摺疊為 `mcp_discover` + `mcp_invoke` |
| **首輪 Schema 總降幅（`reduction_pct`）** | **-93.3%** | 從 `5,769` 降至 `387` tok/輪 |
| **膨脹診斷標籤（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Metadata noise` | 非輸入中繼資料（`3,035` tok）反超 `inputSchema`（`2,259` tok） |

對照工作站多服務基準（`davinci-resolve` 37 / 39,780、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471，**5 項合計 193 個工具 = 99,331 tok/輪 → 摺疊後 `387` tok/輪，`-99.6%`**），`filesystem` 的首輪佔比僅 `5.8%`，也不到 `comfy-mcp`（`39` 個工具 ≈ `19,341` tok/輪）的三分之一——但只要與重型開發 MCP 並行，它的冷啟動負擔與第二層檔案雪球依然不容小覷。

---

## 為什麼 Filesystem MCP 會悄悄燒穿工作階段？中繼資料佔比與第二層重播雪球

### 第一層：為什麼僅靠 Schema 精簡就能砍掉 `-67.7%`（`5,769 -> 1,863` Token）？

按頂層鍵值拆解 `@modelcontextprotocol/server-filesystem` 的 `5,769` Token：
- **`inputSchema`：`2,259` Token（佔比 `39.2%`）**——`path`、`head`、`tail`、`edits`、`pattern`、`excludePatterns` 本身相當精簡。
- **`description`：`1,503` Token（佔比 `26.1%`）**——平均每個工具將近 `94` Token 的行為指引與棄用提示。
- **`outputSchema`：`1,024` Token（佔比 `17.8%`）**——詳盡宣告回傳區塊結構，例如 `read_media_file` 光是 `outputSchema` 就佔去一半以上體積。
- **`annotations`：`437` Token（`7.6%`）** + **`title`：`71` Token（`1.2%`）** + **`name`：`68` Token（`1.2%`）**。

四項非輸入參數欄位合計 **`3,035` Token（`52.6%`）**，比 `inputSchema` 本身還要龐大。正因如此，只剝離非輸入冗餘的 `minify_tool_schema()` 就能砍掉 **-67.7%（`5,769 -> 1,863`）**，而 `hardfence mcp-diet` 進一步將全套 16 個工具（含已棄用的 `read_file`）壓縮進 `387` Token（`-93.3%`）。

#### `@modelcontextprotocol/server-filesystem` 最重的前 5 個工具（Top Heavy Tools）

| 排名 | 工具名稱 | 原始 Token | 精簡後 Token | 核心膨脹原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | 深度 3 層（`path`、`edits` 陣列 `{oldText, newText}`、`dryRun`）疊加長篇行為約束與 `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | 深度 2 層（`path`、`excludePatterns`、`depth`）+ 樹狀 JSON 回傳契約 |
| 3 | `search_files` | **499** | **170** | 深度 2 層檔案萬用字元參數（`path`、`pattern`、`excludePatterns`）+ `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | **`outputSchema` 單項高達 `229` Token（超過 51%）**，而 `inputSchema` 僅 `88` Token；呼叫時回傳 base64 影音區塊 |
| 5 | `read_text_file` | **401** | **157** | `path`、`head`、`tail` 參數疊加 `outputSchema` 與說明文字（並與 `302`/`150` 的棄用工具 `read_file` 並存） |

### 第二層：多輪上下文雪球（`read_text_file`、`directory_tree`、`read_media_file`）

在真實開發任務中，Filesystem MCP 真正導致 API 帳單失控或 200k 上下文爆倉的是 **第二層（`tools/call` 回傳體重播）**：
1. **無切片全量讀取檔案**：對 `package-lock.json`、`.map` sourcemap、打包後的 `.min.js` 或數千行自動產生的檔案呼叫 `read_text_file`（未傳 `head`/`tail`）或 `read_multiple_files`，單次就能往對話歷史灌入數萬 Token。
2. **Base64 媒體大區塊**：`read_media_file` 直接把圖片/音訊轉成 base64 文字區塊塞進 MCP 回傳體。
3. **未排除建置目錄的目錄樹**：呼叫 `directory_tree` 或 `search_files` 時忘記傳入 `depth` 或 `excludePatterns: ["node_modules", ".git", "dist"]`，瞬間傾瀉上千筆節點 JSON。

這些回傳體一旦進入對話歷史，後續每一輪追問都會被反覆重播，並迅速誘發上下文壓縮與 Prompt Cache 失效。為此，**`hardfence` 的雙層防護與 `Terse` 各自扮演明確角色**：
- **`mcp-diet`（`16KB` 截斷護欄）**：對經由 `mcp_invoke` 回傳的所有結果強制執行 **`16KB`（`16,384 B`）上限**，超長時自動附帶 `head`/`tail`/`depth` 或分頁提示，防止大型檔案瞬間淹沒上下文。
- **`token-autopsy`（`autopsy --days 7`、`--fix` 與 `32KB` Read-Guard）**：掃描歷史工作階段日誌以定位 `lockfile`/`sourcemap`/`minified`/`large_file` 重播大戶，支援 `--fix` 自動修補 `.claudeignore`/`.cursorignore`；其 PreToolUse `read_guard_hook`（`32KB` / `32,768 B` 門檻，超限時回傳 `<500` Token / 最多 `1,650` 字元的 AST 符號骨架）針對用戶端原生讀取工具及 `read_file`（`read`、`read_file`、`view_file`、`fileread`、`cat`），而透過 MCP 呼叫 `read_text_file` 或 `mcp_invoke` 時，則由 `mcp-diet` 的 `16KB` 護欄與顯式 `head`/`tail`/`depth` 參數把關。
- **`Terse`**：對未觸及截斷線的結構化 JSON 回傳（如 `directory_tree`、`list_directory_with_sizes`）可無損壓縮 **`40%–80%+`**，但對純文字程式碼或 base64 二進位區塊無效。

---

## 6 套主流 MCP 省 Token 方案公平對比

| 方案名稱 | 核心治理層 | 開源授權與出處 | 執行依賴與傳輸協定 | 運作機制與暴露介面 | 實測 / 公開降幅 | 真實短板與適用邊界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一層：Schema | 專有方案（[Anthropic 官方文件](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 伺服器端（`0` 本機代理）；`managed-api`, `mcp_toolset` | 標記 `defer_loading: true`，伺服器端依需求展開 | 初始降約 **~85%** | 僅限 Anthropic/Claude Code；**完全不管第二層大檔案與目錄樹回傳體膨脹** |
| **Atlassian Labs `mcp-compressor`** | 第一層：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，多級壓縮 + `--shrinkfit`（>20,000 字元） | 初始省 **70%–97%** | 含原生編譯依賴；無離線工作階段重播帳單鑑識與 `.claudeignore` 自動修補 |
| **`mcpproxy-go`** | 第一層：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 編譯型 Go 單一二進位檔（+ 內嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本機 BM25 + TPA 投毒隔離與 SARIF 掃描 | BM25 大幅降維 | 若本機僅掛載 `filesystem`（`5,769` tok），常駐 Go 守護程式略顯偏重；無 Layer 2 JSON 壓縮 |
| **MetaMCP** | 第一層：工作區隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 資料庫 + Web GUI；`stdio`, `streamable-http`, `sse` | 依 Workspace 實體隔離與單工具開關（可手動關閉棄用的 `read_file`） | 取決於人工開關粒度 | 依賴 Docker/資料庫堆疊；不做自動按需摺疊，也不攔截 Layer 2 大檔案讀取 |
| **Terse** | **第二層：回傳體** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 無損結構化序列化（`__terse_dict__` + `__terse_table__`） | 冗長 JSON 省 **40%–80%+**；GitHub API **59.1%** | 只壓縮 `directory_tree` 等結構化 JSON，**無法壓縮純文字檔案與 base64**，也不摺疊初始 Schema |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者專案)* | 第一層 + `16KB` 截斷 + 稽核 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純 Python `>=3.11` 標準函式庫（`0` 外部依賴，AST 稽核 `0` 聯網）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/輪）+ `16KB` 截斷 + `token-autopsy` + `32KB` Read-Guard 與 `.claudeignore` 修補 | Filesystem 降 **-93.3%**（`5,769 -> 387`）；5 服務工作站 **-99.6%** | **僅支援 `stdio`**（無 Web UI / HTTP）；需 **Python >=3.11**；`16KB`（`16,384 B`）硬截斷要求超長檔案改用 `head`/`tail` 分段讀取 |

### 什麼時候摺疊 `filesystem` 性價比高，什麼時候屬於過度設計？

坦白算一筆帳：如果你的用戶端裡**只掛了 `@modelcontextprotocol/server-filesystem` 這一個 MCP 服務**（`16` 工具、`5,769` tok），且跑在本身就具備內建檔案工具的 Claude Code / Cursor 中，那麼把 `5,769` 摺成 `387` 每輪省下 `5,382` Token，收益往往不如先跑一次 `uvx hardfence autopsy --days 7` 堵住 lockfile/sourcemap 重播漏斗。只有當你同時掛載了 `github`、`sentry`、`docker` 或 `linear` 等多套工具時，把 `filesystem` 一併納管進 `mcp-diet` 才能同時收斂第一層總量並啟用 `16KB` 讀取護欄。

---

## 60 秒本機自測與選型落地建議

先釐清你的檔案類 Token 消耗究竟來自 Schema 還是 Layer 2 大檔案重播：

```bash
# 1. 唯讀掃描本機 stdio MCP 的 tools/list 體積（0 聯網）
uvx hardfence mcp-audit

# 2. 剖析過去 7 天工作階段日誌中 lockfile / sourcemap / 大檔案引發的重播雪球
uvx hardfence autopsy --days 7
```

**Filesystem 場景快速選型：**
1. **Claude Code / Cursor 原生檔案工具已夠用**：先執行 `uvx hardfence autopsy --days 7` 排查歷史大檔案重播並修補 `.claudeignore`/`.cursorignore`，不必盲目重複掛載 `filesystem` MCP。
2. **多 `stdio` 服務並行（如 `github` + `sentry` + `filesystem`）**：全部收斂到 **`hardfence mcp-diet`**（固定 `387` tok/輪，附帶 `16KB` 截斷保護）。
3. **需讀取大型 Monorepo 目錄樹 JSON 且不能截斷**：疊加 **`Terse`** 壓縮 `directory_tree` 回傳結構，或使用 **`mcp-compressor --shrinkfit`**，並顯式傳入 `depth` 與 `excludePatterns`。

---

## 常見問答（FAQ）

### 1. `@modelcontextprotocol/server-filesystem` 只有 16 個工具、5,769 Token（摺疊後 `387`，`-93.3%`），為什麼仍常導致帳單暴增？
因為它的主戰場在 **第二層（`tools/call` 回傳體雪球）**。一次沒加 `head`/`tail` 的 `read_text_file`、一次回傳 base64 數據的 `read_media_file`，或一次未設 `excludePatterns` 的 `directory_tree` 就會把數十 KB 到數 MB 寫入對話歷史，並在隨後的每一輪對話中反覆重播。

### 2. 為什麼僅僅執行 Schema 精簡就能讓 `filesystem` 暴降 `-67.7%`（`5,769 -> 1,863` Token）？
在 `filesystem` 的 `5,769` Token 中，文字 `description`（`1,503` tok）、`outputSchema`（`1,024` tok）、`annotations`（`437` tok）與 `title`（`71` tok）合計高達 `3,035` Token，超過了 `inputSchema` 本身（`2,259` tok）。`minify_tool_schema()` 剝離這些非輸入中繼資料即可立省 `67.7%`，而 `mcp-diet` 再把包含已棄用 `read_file`（`302` tok）在內的全部 16 個工具摺疊為 `387` Token（`-93.3%`）。

### 3. `mcp-diet` 的 `16KB` 截斷、`token-autopsy` 的 `32KB` Read-Guard 與 `.claudeignore` 修補以及 `Terse` 是如何配合的？
三者覆蓋不同邊界：**`mcp-diet`** 在 `mcp_invoke` 層鎖定 `16KB`（`16,384 B`）回應上限並提示 `head`/`tail`/`depth` 分片；**`token-autopsy`** 負責 `--days 7` 帳單鑑識、`--fix` 修補 `.claudeignore`/`.cursorignore`，並透過 `32KB` AST 骨架 Read-Guard 攔截原生 `read`/`read_file`/`view_file`/`fileread`/`cat` 讀取超大程式碼或鎖檔；**`Terse`** 則負責將未超限的 `directory_tree` 等 JSON 回傳體無損壓縮 `40%–80%+`（但不壓縮純文字程式碼與 base64）。

### 4. 如果只用 `filesystem` 一個 MCP，值得為了省 `-93.3%` 上摺疊代理嗎？
如果只有 `filesystem` 這一個低負擔工具且工作階段較短，多一次 `mcp_discover` 回合未必划算，優先用 `token-autopsy` 管住第二層檔案重播即可；但只要它與 `github`、`sentry`、`docker` 等重型服務共同掛載，或需要頻繁啟動子代理，把 `filesystem` 一併放入 `mcp-diet`（`387` tok/輪）就能同步享受零增量 Schema 開銷與 `16KB` 截斷防線。

---

## 相關評測與延伸閱讀
- **全集總表**：[50 個 MCP 工具實測總表](../roundups/50-mcp-token-benchmark.md)
- **分類橫評**：[瀏覽器、開發與雲端基礎設施 MCP 橫評](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同組工具實測**：[GitHub MCP（48,589 tok）](../tools/github.md) · [Docker MCP（3,232 tok）](../tools/docker.md) · [Chrome DevTools MCP（9,165 tok）](../tools/chrome-devtools.md)
