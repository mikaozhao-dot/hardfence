# Redis MCP（`redis/mcp-redis`）トークン消費ベンチマークと最適化ガイド

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [簡体字中国語](../../zh-CN/tools/redis.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

Redis 自体はシンプルで高速なインメモリストアですが、公式の [`redis/mcp-redis`](https://github.com/redis/mcp-redis) サーバーをエージェントに接続すると事情が一変します。汎用的な単一 `redis_command` パススルーではなく、**データ構造とベクトル検索ごとに分割された 54 個の個別ツール** を登録するため、キーを 1 つ調べる前から **1 ターン目だけで `8,328` raw tokens** を消費します。

`src/tools/*.py` から正確なツール定義を抽出すると、典型的な **docstring 主導の肥大化パターン** が浮かび上がります。`inputSchema` が `2,566` トークンであるのに対し、**サーバー全体の `57.2%`（`8,328` トークン中 `4,767` トークン）が `description` ブロック内の長大な英語説明文** で占められています。`redis/mcp-redis` を `hardfence mcp-diet` の背後に折り畳むことで、第1層スキーマ負荷を **`8,328 → 387` トークン/ターン（`95.4%` 削減）** へ圧縮できると同時に、暴走した `hgetall`、`scan_all_keys`、ベクトル埋め込み配列ダンプを防ぐ `>16KB` の安全レールを適用できます。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測 / 抽出値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `Redis MCP (redis/mcp-redis)` | 8 つのデータ型・検索ファミリーを網羅する Redis 公式 Python MCP（`src/tools/*.py`） |
| **データソース** | **公開リポジトリスキーマ抽出** | [`redis/mcp-redis`](https://github.com/redis/mcp-redis)（コミット `31b33bf82fef14bdd7121c08f75832d0b8d003d6`）から抽出 |
| **公開ツール数** | **54** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Vector & Hybrid Search, Server Info |
| **生の `tools/list` 消費量** | **8,328 tok/ターン** | `description` が `4,767` tok（`57.2%`）、`inputSchema` が `2,566` tok（ツールあたり平均 `154` tok） |
| **スキーマ最小化後** | **4,262 tok/ターン** | `minify_tool_schema()` により `-48.8%`（Python の `Args:` / `Returns:` 散文除去で大幅縮小） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **95.4% 削減**（`mcp_discover` + `mcp_invoke` の固定マイクロカーネル） |
| **肥大化分類タグ** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | 直接マウント時点で Cursor の 40 ツール上限（`54 > 40`）を超過 |

---

## 第1層の内訳：データ構造別 54 ツールと 57.2% を占める docstring 散文

`redis/mcp-redis` は Redis の各プリミティブをそれぞれ独立した型付き FastMCP ツールにマッピングしています。Hashes（`hset`, `hget`, `hdel`, `hgetall`, `hexists`）、JSON（`json_set`, `json_get`, `json_del`）、Lists（`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`）、Sets（`sadd`, `srem`, `smembers`）、Sorted Sets（`zadd`, `zrange`, `zrem`）、Streams（`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`）、Pub/Sub（`publish`, `subscribe`, `psubscribe`）、および Redis 8 ベクトル/ハイブリッド検索がすべて並ぶため、ツール数（`54`）と Python docstring の冗長さが乗算的に効いてきます。

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な肥大化要因 |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | 説明 `440` / `inputSchema` `62` | わずか 3 つの単純パラメータ（`pattern`, `count`, `cursor`）に対し `440` トークンの警告文・ページネーション例を記載 |
| `hybrid_search` | **518** | 173 | 説明 `360` / `inputSchema` `132` | `360` トークンの散文ガイド + 6 パラメータ（`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`、深さ `6`） |
| `create_vector_index_hash` | **351** | 130 | 説明 `236` / `inputSchema` `91` | `236` トークンの docstring + 5 つのインデックス設定パラメータ（`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`） |
| `search_redis_documents` | **341** | 73 | 説明 `288` / `inputSchema` `28` | 単一 `question` 文字列プロパティの周囲に `288` トークンの RediSearch クエリ構文解説を記述 |
| `vector_search_hash` | **288** | 165 | 説明 `152` / `inputSchema` `115` | ベクトル KNN 検索（`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`、深さ `6`） |

ここから導かれる技術的ポイントは以下の 3 点です。
1. **Cursor 40 ツール上限の突破**：PostgreSQL や GitHub、ブラウザツールを追加する前の段階で、`redis/mcp-redis` 単体（`54` ツール）がすでに Cursor の 40 ツール上限を超えています。
2. **最小化でほぼ半減（`8,328 → 4,262`）、折り畳みで 95.4% 削減（`8,328 → 387`）**：`scan_keys` は `62` トークンのスキーマに `440` トークンの説明が付いているため（最小化後 `530 → 103`）、docstring 除去の効果は大きいものの、`54` ツールで `4,262` トークンを常駐させれば依然としてアテンション分散とツール数制限違反を引き起こします。遅延探索による折り畳みが不可欠です。
3. **高次元ベクトル系ツールの重複**：`hybrid_search` と `vector_search_hash` はほぼ同じパラメータ群を共有しており、`54` ツールすべてをシステム接頭辞に並置すると不要なパラメータ選択ミスを招きます。

---

## 第2層の内訳：キースペース走査、`hgetall`、浮動小数点ベクトルダンプ

第1層を圧縮した後でも、Redis の **第2層（`tools/call` のレスポンス）** は 1 回の誤った呼び出しでコンテキストウィンドウを使い切る危険があります。

1. **`scan_all_keys` と無制限の `scan_keys`**：50,000 件のセッションキーを持つキャッシュに対して広い `pattern`（`*`）で `scan_all_keys` を呼んだりプレフィックスを絞り忘れたりすると、数千個のキー文字列が会話ログへ溢れ出します。
2. **`hgetall`、`lrange`、`xrange`、`json_get`**：ホットな Redis Stream（`xrange`）、巨大なキャッシュ Hash（`hgetall`）、ネストされた RedisJSON ドキュメント（`json_get`）をフィールド指定なしで読むと、数メガバイトのセッションブロブやイベントデータが返却されます。
3. **ベクトル検索での生 float 埋め込み配列**：`vector_search_hash` や `hybrid_search` を呼び出す際に `return_fields` を明示的に制限しないと、格納されている `vector_field` 自体が返却され、一致ドキュメントごとに 1,536 次元の浮動小数点配列（`[0.012483, -0.049120, ...]`）が LLM コンテキストへ直接流し込まれます。

### 実践的な Redis 肥大化対策チェックリスト
- **`vector_search_hash` / `hybrid_search` では必ず `return_fields` を指定する**：埋め込みベクトル列を明示的に除外し、ID と短いテキストメタデータのみを要求します。
- **`scan_all_keys` よりカーソルベースの `scan_keys` を使う**：狭い `pattern` プレフィックス（例：`session:user:*`）と小さな `count`（`20–50`）を指定します。
- **`hget` および範囲限定 `lrange` / `xrange` を使う**：巨大な特徴量ストア Hash に対する `hgetall` は避け、`lrange`（`start=0, stop=20`）と `xrange` の件数を絞ります。
- **第2層サーキットブレーカーを維持する**：`hardfence mcp-diet` の `>16KB` 切り詰めレールが偶発的なキースペースや埋め込み配列ダンプを防ぎます。50KB 未満の反復的な Hash/Stream 配列をロスなく扱いたい場合は `Terse` を重ねて重複排除します。

---

## Redis スタック向け MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | Claude 専用構成でローカルプロキシ不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期 70%–97% 削減（`--shrinkfit` 2万文字超） | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | `redis/mcp-redis` の冗長 Python docstring を綺麗に圧縮 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | 54 ツールへの BM25 検索 + TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | Redis/キャッシュ調査をコーディング作業空間から分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、構造化リストで 40%–80%+ | Python（`terse-mcp`）透過型 `stdio` プロキシ | 大規模な `xrange` / `json_get` / `client_list` JSON を圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | `mcp-redis` で **95.4%**（`8,328 → 387`）、193 ツール 5 サーバー構成で **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | `<0.2ms` BM25 折り畳み + `16KB` 上限 + `token-autopsy` |

### 設計上の率直なトレードオフ
- **Anthropic `defer_loading` / Tool Search** は Claude Code / Messages API 内で追加プロセスなしに `8,328` トークンの Redis カタログの約 85% を削減できますが、Anthropic 環境に固定され、`scan_all_keys` やベクトル埋め込みダンプまでは防げません。
- **Atlassian `mcp-compressor`** は `redis/mcp-redis` のような docstring 比率の高いサーバー（`4,767` トークンの Python 散文）を `stdio` およびリモート Streamable HTTP / OAuth 経由でコンパクトなファサードへ変換できますが、コンパイル済み Rust / PyO3 / napi-rs パッケージを要し、オフラインのセッション課金診断機能はありません。
- **`mcpproxy-go`** は Redis の 54 ツールに対する Cursor の 40 ツール制限を解消しつつ Tool Poisoning Attack（TPA）隔離を適用しますが、常駐 Go デーモンと Web UI の運用管理が伴います。
- **MetaMCP** は Docker / Node.js 上で Redis を専用の「Infra-Debug」ワークスペースに隔離できますが、そのワークスペース内ではターンごとの折り畳みと併用しない限り `54` ツールすべてがフルロードされます。
- **Terse**（`terse-mcp`）は第2層（`xrange`, `hgetall`, `client_list` JSON ペイロード）を標的としますが、第1層折り畳みプロキシの配下に重ねない限り `8,328` トークンの第1層スキーマはそのまま残ります。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** は `54` 個の Redis ツール（および同居する DB・開発 MCP）を外部依存ゼロ・AST 検証済み通信ゼロで `387` トークン/ターン（`95.4%` 削減）へ折り畳みます。**率直な制約事項**：現在の `hardfence` は `stdio` 専用（Web UI およびリモート Streamable HTTP / OAuth プロキシ非対応）であり、Python `3.11+` を必須とし、Terse 式の可逆構造シリアライズではなく `>16KB` レスポンスのハード切り詰めレールを適用します。

---

## 60 秒セルフ監査と運用プレイブック

```bash
# 1. Redis および併用 MCP の正確な第1層トークン重量をオフライン検証
uvx hardfence mcp-audit

# 2. 過去 7 日間のキャッシュミスや第2層 Redis ダンプを解析
uvx hardfence autopsy --days 7
```

- **第1層では常に `redis/mcp-redis` を折り畳む**：`54` ツール（`8,328` tok）を `387` tok（`95.4%` 削減）へ落とすことで、Cursor の 40 ツール上限を安全に回避し、docstring の肥大化を一掃できます。
- **第2層では `return_fields` とカーソル上限を強制する**：`mcp-diet` の `16KB` レールと、狭い `scan_keys` パターン・ベクトル検索時の明示的 `return_fields` 指定を組み合わせて運用してください。

---

## よくある質問（FAQ）

### 1. Redis コマンドは短いのに、なぜ `redis/mcp-redis` は 8,328 トークンも消費するのですか？
`redis/mcp-redis` が Hashes、JSON、Lists、Sets、Sorted Sets、Streams、Pub/Sub、Vector Search ごとに **54 個の個別ツール** を作り、さらに **`4,767` トークン（57.2%）もの冗長な英語 docstring**（`scan_keys` 単体でも 62 トークンのスキーマに 440 トークンの説明が付いています）を埋め込んでいるためです。

### 2. `redis/mcp-redis` は Cursor の 40 ツール制限に引っかかりますか？
はい。`54` ツールを擁するため、`redis/mcp-redis` 単体で Cursor の 40 ツール上限を超過します。`hardfence mcp-diet`（または `mcp-compressor` / `mcpproxy-go`）でラップすれば、クライアントに見えるツール数を `2` 個のメタツール（`387` トークン/ターン）へ抑えられます。

### 3. なぜ `vector_search_hash` と `hybrid_search` は第2層のコンテキストをこれほど急速に消費するのですか？
`return_fields` を省略すると、Redis が格納済みの生 `vector_field`（一致レコード 1 件あたり数百〜数千次元の浮動小数点数配列）をテキストフィールドと一緒に返却するためです。ベクトル配列を除外した `return_fields` を必ず渡してください。

### 4. Redis MCP にはスキーマ最小化だけで十分ですか、それとも折り畳みが必要ですか？
最小化は docstring を削ることで `redis/mcp-redis` をほぼ半減（`8,328 → 4,262` トークン、`-48.8%`）させますが、依然として `54` ツールすべてが有効のまま残ります。折り畳み（`8,328 → 387`、`95.4%` 削減）を適用して初めて、さらに `3,875` トークン/ターンを節約しつつツール数制限も回避できます。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP トークンベンチマーク](./postgresql.md)
- [MongoDB MCP トークンベンチマーク](./mongodb.md)
- [Supabase MCP トークンベンチマーク](./supabase.md)
