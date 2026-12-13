# Redis MCP（`redis/mcp-redis`）Token 消耗實查評測：54 個工具與 57.2% 冗長文件字串的代價

> 證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [簡體中文](../../zh-CN/tools/redis.md) | [繁體中文基準總覽](../index.md)

> **利益相關說明**：我是開源專案 `hardfence` 的作者（MIT 授權條款，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。為了確保這篇評測能真正協助工程團隊，下文對所有競品均如實列出其優勢與適用邊界，對自家工具也同樣寫明短板，並提供可於本機離線重現的稽核指令（`uvx hardfence mcp-audit`）。

Redis 看似指令簡潔，但只要把代理程式接上官方 [`redis/mcp-redis`](https://github.com/redis/mcp-redis) 伺服器，工程師往往會驚訝於它第 1 輪的預設負擔。該專案並未採用泛用的 `redis_command` 透傳設計，而是註冊了 **54 個獨立的資料結構與向量搜尋工具**——在查詢任何一個 Key 之前，第 1 輪就先消耗 **`8,328` raw tokens**。

從 `src/tools/*.py` 擷取完整工具定義後，可見到極具代表性的**文件字串驅動膨脹特徵**：**整座伺服器有 `57.2%`（`8,328` 中的 `4,767` tokens）是塞在 `description` 區塊裡的冗長英文散文**，相比之下 `inputSchema` 僅佔 `2,566` tokens。透過 `hardfence mcp-diet` 折疊 `redis/mcp-redis`，可將第 1 輪 Schema 開銷從 **`8,328 → 387` tokens/輪（降幅 `95.4%`）**，同時加裝 `>16KB` 安全護欄，攔截失控的 `hgetall`、`scan_all_keys` 與浮點數向量傾印。

---

## 基準數據與數據來源邊界

| 指標項目 | 實查 / 擷取數值 | 說明 |
| :--- | :--- | :--- |
| **評測目標** | `Redis MCP (redis/mcp-redis)` | Redis 官方 Python MCP，涵蓋 8 類資料與搜尋家族（`src/tools/*.py`） |
| **數據來源** | **公開倉庫實查估算** | 擷取自 [`redis/mcp-redis`](https://github.com/redis/mcp-redis)（Commit `31b33bf82fef14bdd7121c08f75832d0b8d003d6`） |
| **註冊工具數** | **54 個** | Hashes、JSON、Lists、Sets、Sorted Sets、Streams、Pub/Sub、向量與混合搜尋、Server Info |
| **原始 `tools/list` 開銷** | **8,328 tok/輪** | `description` 佔 `4,767` tok（`57.2%`）+ `inputSchema` 佔 `2,566` tok（平均 `154` tok/工具） |
| **Schema 精簡後體積** | **4,262 tok/輪** | 經 `minify_tool_schema()` 剝離 Python `Args:` / `Returns:` 文本後降幅 `-48.8%` |
| **折疊後（`hardfence mcp-diet`）** | **387 tok/輪** | **節省 95.4%**（收斂為 `mcp_discover` + `mcp_invoke` 雙微核心） |
| **膨脹診斷標籤** | `Verbose prose`、`Deep schemas`、`Tool sprawl` | 直接掛載時亦已突破 Cursor 的 40 工具上限（`54 > 40`） |

---

## 第一層拆解：54 個依資料結構拆分的工具與 57.2% 文件散文

`redis/mcp-redis` 為每一種 Redis 原語註冊專屬強型別 FastMCP 工具——Hashes（`hset`、`hget`、`hdel`、`hgetall`、`hexists`）、JSON（`json_set`、`json_get`、`json_del`）、Lists（`lpush`、`rpush`、`lpop`、`rpop`、`lrange`、`llen`、`lrem`）、Sets（`sadd`、`srem`、`smembers`）、Sorted Sets（`zadd`、`zrange`、`zrem`）、Streams（`xadd`、`xrange`、`xdel`、`xgroup_create`、`xreadgroup`、`xack`）、Pub/Sub（`publish`、`subscribe`、`psubscribe`）以及 Redis 8 向量／混合搜尋——使工具數量（`54`）與 Python 文件字串長度同時倍增：

| 工具名稱 | 原始 Token | 精簡後 Token | 描述 / `inputSchema` 佔比 | 結構驅動因素 |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | 描述 `440` / Schema `62` | 圍繞僅 3 個簡單參數（`pattern`、`count`、`cursor`）撰寫了 `440`-token 的警告與分頁範例文件 |
| `hybrid_search` | **518** | 173 | 描述 `360` / Schema `132` | `360`-token 散文指南 + 6 個參數（`query_vector`、`filter_expression`、`index_name`、`vector_field`、`k`、`return_fields`，深度 `6`） |
| `create_vector_index_hash` | **351** | 130 | 描述 `236` / Schema `91` | `236`-token 文件說明 + 5 個索引設定參數（`index_name`、`prefix`、`vector_field`、`dim`、`distance_metric`） |
| `search_redis_documents` | **341** | 73 | 描述 `288` / Schema `28` | 圍繞單一 `question` 字串屬性塞入 `288`-token 的 RediSearch 查詢語法教學 |
| `vector_search_hash` | **288** | 165 | 描述 `152` / Schema `115` | 向量 KNN 查詢（`query_vector`、`index_name`、`vector_field`、`k`、`return_fields`，深度 `6`） |

三項技術重點值得留意：
1. **突破 Cursor 40 工具上限**：單靠 `54` 個工具，裸掛 `redis/mcp-redis` 就已超過 Cursor 的 40 工具上限，甚至還沒加上 PostgreSQL、GitHub 或瀏覽器工具。
2. **精簡砍掉近半（`8,328 → 4,262`），折疊砍掉 95.4%（`8,328 → 387`）**：例如 `scan_keys` 在僅 `62`-token Schema 外包了 `440` tokens 文本（精簡後 `530 → 103`），剝離文件雖有顯著成效，但 `54` 個工具合計 `4,262` tokens 仍會干擾模型注意力並觸及工具上限，必須靠延遲探索折疊解決。
3. **高維度向量參數重疊**：`hybrid_search` 與 `vector_search_hash` 擁有高度重疊的參數群，當 `54` 個工具同時平鋪在系統前綴時更容易分散注意力。

---

## 第二層拆解：鍵空間掃描、`hgetall` 與浮點向量陣列傾印

即使壓低了第一層開銷，Redis 的 **第二層（`tools/call` 回應）** 仍可能在一通失敗呼叫內耗盡上下文視窗：

1. **`scan_all_keys` 與無界 `scan_keys`**：在擁有 50,000 個工作階段 Key 的快取環境中使用寬泛的 `pattern`（`*`）或省略窄前綴，會直接將數千條 Key 字串灌入對話紀錄。
2. **`hgetall`、`lrange`、`xrange` 與 `json_get`**：不經欄位篩選直接讀取熱門 Redis Stream（`xrange`）、大型 Hash（`hgetall`）或巢狀 RedisJSON 文件（`json_get`），單次便可能回傳數十 KB 至數 MB 的工作階段資料塊或事件負載。
3. **向量搜尋回傳原始浮點數嵌入陣列**：呼叫 `vector_search_hash` 或 `hybrid_search` 時若未明確透過 `return_fields` 限制傳回欄位，伺服器往往會連同儲存的 `vector_field` 一併回傳——將每筆匹配文件高達 1,536 維的浮點數陣列（`[0.012483, -0.049120, ...]`）直接倒進 LLM 上下文！

### Redis 實務防膨脹檢查清單
- **呼叫 `vector_search_hash` / `hybrid_search` 時務必傳入 `return_fields`**：明確排除向量嵌入欄位，僅要求主鍵與簡短文字中繼資料。
- **優先選用游標式 `scan_keys` 而非 `scan_all_keys`**：搭配精確的 `pattern` 前綴（如 `session:user:*`）與較小的 `count`（`20–50`）。
- **改用 `hget` 與受限的 `lrange` / `xrange` 區間**：避免對寬特徵儲存 Hash 執行 `hgetall`，並限制 `lrange`（`start=0, stop=20`）與 `xrange` 筆數。
- **保持第二層斷路器啟用**：`hardfence mcp-diet` 的 `>16KB` 截斷護欄能阻止意外的鍵空間或向量陣列傾印毀掉工作階段；針對 50KB 以內的大型重複 Hash／Stream 陣列，可疊加 `Terse` 進行無損去重。

---

## 6 套 MCP 省 Token 方案對比（Redis 堆疊視角）

| 工具方案 | 主要治理目標 | 支援用戶端 | 實測 / 公開報告節省幅度 | 執行環境與設定 | 突出優勢 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第一層：Schema | 僅限 Claude API 與 Claude Code | 初始省約 **85%** | 內建（`defer_loading: true`），0 額外程序 | 純 Claude 環境零本機代理 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一層：Schema | 任意 MCP 用戶端 | 初始省 **70%–97%**（`--shrinkfit` >20k 字元） | Rust 核心；Python / TS / Rust + CLI（`stdio`、HTTP、OAuth） | 乾淨剝離 `redis/mcp-redis` 冗長 Python 文件 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一層：Schema + 安全 | 任意 MCP 用戶端 | 透過 BM25 大幅削減初始集 | 編譯式 Go 背景常駐服務 + Web UI | 54 工具 BM25 檢索 + TPA 投毒隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一層：伺服器隔離 | 任意 MCP 用戶端 | 視工作區切分粒度而定 | Node.js + Docker Compose + 後端資料庫 + Web GUI | 將 Redis / 快取除錯與一般程式開發工作區隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二層：工具回應 | 任意 `stdio` MCP 用戶端 | GitHub JSON 省 **59.1%**；結構清單省 **40%–80%+** | Python（`terse-mcp`）透明 `stdio` 代理 | 壓縮大型 `xrange` / `json_get` / `client_list` JSON |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(作者)* | 第一層 + `>16KB` 上限 + 稽核 | 任意 `stdio` MCP 用戶端 | `mcp-redis` 降 **95.4%**（`8,328 → 387`）；5 伺服器 193 工具棧降 **99.6%**（`99,331 → 387`） | 純 Python 3.11+ 標準函式庫，0 外部依賴、0 網路呼叫 | `<0.2ms` BM25 折疊 + `16KB` 傾印上限 + `token-autopsy` |

### 客觀架構取捨說明
- **Anthropic `defer_loading` / Tool Search** 在 Claude Code 與 Messages API 內以零本機程序移除約 85% 的 `8,328`-token Redis 目錄，但綁定 Anthropic 且無法防範 `scan_all_keys` 或向量陣列傾印。
- **Atlassian `mcp-compressor`** 面對像 `redis/mcp-redis` 這類文件字串佔比高的伺服器表現優異（將 `4,767` tokens Python 文本收斂為精簡介面，支援 `stdio` 與遠端 Streamable HTTP/OAuth），但須引入編譯式 Rust/PyO3/napi-rs 套件且缺少離線帳單剖析。
- **`mcpproxy-go`** 能對 Redis 的 54 個工具解除 Cursor 40 工具限制並提供工具投毒攻擊（TPA）隔離，代價是需管理 Go 背景常駐服務與 Web UI。
- **MetaMCP** 可於 Docker/Node.js 中將 Redis 放進專屬 `"Infra-Debug"` 工作區，但進入該工作區後這 `54` 個工具仍會全數載入，除非再結合逐輪折疊。
- **Terse**（`terse-mcp`）專精於第二層（`xrange`、`hgetall`、`client_list` JSON 負載），單獨使用時不會削減第一層這 `8,328` tokens 的 Schema。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** 將全部 `54` 個 Redis 工具（連同併掛的資料庫／開發 MCP）折疊至 `387` tokens/輪（降幅 `95.4%`），零外部依賴且經 AST 稽核零網路呼叫。**誠實的架構短板**：`hardfence` 目前僅支援 `stdio`（無 Web GUI，也不支援遠端 Streamable HTTP/OAuth 代理）、硬性要求 Python `3.11+`，且採 `>16KB` 硬性回應截斷護欄而非 Terse 式無損結構化序列化。

---

## 60 秒本機自我稽核與設定建議

```bash
# 1. 離線驗證 Redis 與伴隨 MCP 的第一層精確 Token 權重
uvx hardfence mcp-audit

# 2. 檢查過去 7 天工作階段是否有快取未命中或大型第二層 Redis 傾印
uvx hardfence autopsy --days 7
```

- **第一層務必折疊 `redis/mcp-redis`**：將 `54` 個工具（`8,328` tok）壓至 `387` tok（`95.4%`），既能安全維持在 Cursor 40 工具上限內，又能消除 4,767 tok 的冗長文件稅。
- **第二層嚴格執行 `return_fields` 與游標上限**：結合 `mcp-diet` 的 `16KB` 護欄、窄化 `scan_keys` 前綴，並在向量搜尋明確指定 `return_fields`。

---

## 常見問題解答（FAQ）

### 1. Redis 指令明明很短，為何 `redis/mcp-redis` 會佔用 8,328 Token？
因為 `redis/mcp-redis` 橫跨 Hashes、JSON、Lists、Sets、Sorted Sets、Streams、Pub/Sub 與向量搜尋建立了 **54 個獨立工具**，並在其中嵌入了 **`4,767` tokens（57.2%）的冗長英文文件字串**（光是 `scan_keys` 就在僅 `62`-token 的 Schema 外包了 `440`-token 的描述）。

### 2. `redis/mcp-redis` 會觸及 Cursor 的 40 工具上限嗎？
會的。僅 `54` 個工具就已單獨超過 Cursor 的 40 工具上限。將其封裝在 `hardfence mcp-diet`（或 `mcp-compressor` / `mcpproxy-go`）後方，即可將用戶端可見的工具數縮減為 `2` 個元工具（`387` tokens/輪）。

### 3. 為何 `vector_search_hash` 與 `hybrid_search` 會在第二層迅速塞爆上下文？
如果省略 `return_fields`，Redis 會連同文字欄位一併傳回儲存的原始 `vector_field`——每筆匹配記錄動輒包含數百至上千個浮點數。請務必傳入排除向量陣列的 `return_fields`。

### 4. 對 Redis MCP 來說，只做 Schema 精簡就夠了嗎？還是仍需折疊？
靜態精簡能透過移除文件字串讓 `redis/mcp-redis` 縮減近一半（`8,328 → 4,262` tokens，`-48.8%`），但仍留有 `54` 個活躍工具與超過四千 Token 的前綴。折疊（`8,328 → 387`，`95.4%`）則能再省下 `3,875` tokens/輪，並一併解除工具數量上限。

---

## 相關評測與延伸閱讀
- [50 個 MCP 工具實測總表（旗艦綜合評比）](../roundups/50-mcp-token-benchmark.md)
- [資料庫、知識庫與辦公 SaaS MCP 綜合評比](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 基準評測](./postgresql.md)
- [MongoDB MCP 基準評測](./mongodb.md)
- [Supabase MCP 基準評測](./supabase.md)
