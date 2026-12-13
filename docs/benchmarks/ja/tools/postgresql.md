# PostgreSQL MCP（`crystaldba/postgres-mcp`）トークン消費ベンチマークと最適化ガイド

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [簡体字中国語](../../zh-CN/tools/postgresql.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

Claude Code、Cursor、Codex CLI、Antigravity を [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) 経由で PostgreSQL に接続すると、AI コーディングアシスタントは単なる SQL 生成器ではなく、データベース診断のパートナーへと変わります。マイグレーションがシーケンシャルスキャンを引き起こすかどうかを推測する代わりに、エージェントはスキーマ定義の検査、HypoPG 仮想インデックスを使ったインデックスカバレッジの評価、`pg_stat_statements` のホットスポット抽出、さらには `EXPLAIN (ANALYZE, BUFFERS)` の実行までを IDE ループ内で直接完結できます。

数万トークン規模に膨らむ大型 SaaS やクラウド管理系 MCP サーバーとは異なり、`crystaldba/postgres-mcp` は初期スキーマの表面積を驚くほど抑制的に設計しています（`8` ツール合計で `1,286` raw tokens）。しかし PostgreSQL ワークフローにおける本当の落とし穴は、**トークン請求が実際にどこで膨らむか**にあります。`hardfence mcp-diet` で `1,286` トークンを `387` tok/ターンへ折り畳むとマルチサーバー構成時の第1層コストを `69.9%` 削減できますが、**第2層（`tools/call`）が返す実行計画 JSON、`pg_stat_statements` の長大な SQL テキスト、大規模カタログの一覧ダンプ**は、わずか 2 ターンで第1層のスキーマコスト全体を簡単に上回ってしまいます。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測 / 抽出値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | DBA 診断およびインデックスチューニング向け MCP（`src/postgres_mcp/server.py`） |
| **データソース** | **公開リポジトリスキーマ抽出** | [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp)（コミット `03c9b31684c178dff0a4139811626411083cebf6`）から抽出 |
| **公開ツール数** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **生の `tools/list` 消費量** | **1,286 tok/ターン** | `description` が `311` tok、`inputSchema` が `825` tok（ツールあたり平均 `161` tok） |
| **スキーマ最小化後** | **899 tok/ターン** | `minify_tool_schema()` により `-30.1%`（主に `analyze_db_health` と `explain_query` の説明文を削減） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **69.9% 削減**（`mcp_discover` + `mcp_invoke` の固定マイクロカーネル） |
| **肥大化分類タグ** | `Compact`（コンパクト型） | 第1層カタログは軽量。主なリスクは第2層の診断用 JSON 肥大化 |

比較対象として、Anthropic が過去にアーカイブした単一ツール版 `@modelcontextprotocol/server-postgres`（`query` のみ）のライブ計測値はわずか `42` raw tokens でした。`crystaldba/postgres-mcp` の `1,286` トークンは、インデックス分析、HypoPG ドライラン、`pg_stat_statements` 検査といった構造化 DBA 機能を提供するための妥当なコストと言えます。

---

## 第1層の内訳：`postgres-mcp` がコンパクトでありながら無視できない理由

`8` ツールで `1,286` トークン（ツールあたり `161` tok）に収まっているため、`crystaldba/postgres-mcp` には [MongoDB MCP](./mongodb.md)（`34,827` トークン）や [Supabase MCP](./supabase.md)（`10,500` トークン）のようなツール乱立や数百プロパティに及ぶ OpenAPI 爆発は見られません。それでも、スキーマ重量は DBA 特化の 2 ツールに大きく偏っています。

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な肥大化要因 |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | 説明 `34` / `inputSchema` `300` | `sql`、`analyze` 真偽値、HypoPG 用のネストされた `hypothetical_indexes` 配列（テーブル・列・インデックス方式） |
| `analyze_db_health` | **238** | 60 | 説明 `177` / `inputSchema` `40` | ヘルスチェック種別（`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`）を列挙した `177` トークンの長文 docstring |
| `get_top_queries` | **159** | 133 | 説明 `29` / `inputSchema` `112` | `pg_stat_statements` を対象とした `sort_by` と `limit` パラメータ |
| `analyze_query_indexes` | **152** | 152 | 説明 `19` / `inputSchema` `113` | `queries` 配列（深さ 4）、`max_index_size_mb`、2値の `method` 列挙型（`dta`, `llm`） |
| `get_object_details` | **132** | 132 | 説明 `14` / `inputSchema` `99` | `schema_name`、`object_name`、`object_type` 指定 |
| `analyze_workload_indexes` | **116** | 116 | 説明 `22` / `inputSchema` `74` | ワークロード全体のインデックスアドバイザ（`max_index_size_mb`、2値の `method` 列挙型） |
| `list_objects` | **100** | 100 | 説明 `7` / `inputSchema` `76` | `schema_name` と `object_type` フィルタ |
| `list_schemas` | **38** | 38 | 説明 `9` / `inputSchema` `11` | 引数なしの全スキーマ列挙ツール |

抽出データから、実務上重要な 2 つの設計パターンが読み取れます。
1. **`explain_query` と `analyze_db_health` の 2 つだけでサーバー全体の 45.8%（`1,286` トークン中 `589` トークン）を占めています。** `analyze_db_health` は重量の `74%` が構造化スキーマではなく長大な docstring チェックリストであるため、最小化すると一気に `238 → 60` トークンへ縮みます。一方、`explain_query` は `CREATE INDEX` を実行せずに HypoPG で B-tree や GIN インデックスの効果を検証できるよう、深さ 4 のネストされた `hypothetical_indexes` スキーマに `300` トークンを費やしています。
2. **単独利用とマルチサーバー構成では経済性がまったく異なります。** `crystaldba/postgres-mcp` を完全に単独で動かす場合、`1,286 → 387` トークンへの単独折り畳みで節約できるのは `899` tok/ターンのみです。しかし実際の開発現場では PostgreSQL だけを単独マウントすることは稀であり、[Redis MCP](./redis.md)（`8,328` トークン）や [Supabase MCP](./supabase.md)（`10,500` トークン）、あるいは 5 サーバー構成のワークステーション基盤（`193` ツール = `99,331` → `387` tok/ターン、`99.6%` 削減）と同居させた場合、統合折り畳みによってコールドスタートやキャッシュミスごとの `1,286` トークンの追加課金をゼロにできます。

---

## 第2層の内訳：PostgreSQL MCP セッションで本当にトークンを消費する箇所

エージェントがスロークエリの調査を始めた瞬間、コストの主戦場は **第2層（`tools/call` のレスポンス）** へ移ります。

1. **ネストされた `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 実行ツリー**：複数テーブルの JOIN や分析系 SQL に対して `analyze: true` で `explain_query` を呼ぶと、`Plan`、`Plans[]`、`Actual Startup Time`、`Shared Hit Blocks`、`Shared Read Blocks`、`Sort Method`、`Filter` 文字列を含む多層 JSON プランが返却されます。15 ノード程度の結合プランでも `6KB–25KB` の JSON になり、後続ターンごとに会話履歴として再送され続けます。
2. **無制限の `pg_stat_statements` ペイロード（`get_top_queries`）**：Prisma、Drizzle、SQLAlchemy、Hibernate などの本番 ORM が生成するクエリは、80 列以上の射影や巨大な `IN ($1, $2, ...)` 句を含み、数キロバイトに達することが珍しくありません。`limit` を絞らず上位 10〜20 件を取得すると、生の SQL 文と I/O カウンタがコンテキストを圧迫します。
3. **大規模エンタープライズカタログ（`list_objects` / `get_object_details`）**：300 以上のテーブルやビューを含むレガシーな `public` スキーマで `list_objects` を実行したり、18 個の部分インデックスと外部キー制約を持つ 90 列の非正規化イベントテーブルを `get_object_details` で検査したりすると、高密度で冗長な JSON 辞書がセッションに注入されます。

### 実践的な PostgreSQL 肥大化対策チェックリスト
- **`get_top_queries` の `limit` を厳格に制限する**：`20+` 件ではなく `3`〜`5` 件に絞り、`total_time` や `mean_time` で明確にソートします。
- **`analyze: true` の前に HypoPG で事前検証する**：コストの高いクエリにはまず `analyze: false` で `explain_query` を実行し、実行時間と冗長な `Buffers` テレメトリを支払う前にプランナの推定値を確認します。
- **`list_objects` は `schema_name` と `object_type` で絞り込む**：単一パーティションやマテリアライズドビューを調べる際に、フィルタなしで `public` 全体をダンプしないようにします。
- **トランスポート層で過大出力をガードする**：`hardfence mcp-diet` の `>16KB` レスポンス切り詰めガードレール（ページネーションヒント付き）を有効にするか、反復的な JSON 実行計画ツリーを扱う場合は `Terse` を併用します。

---

## PostgreSQL スタック向け MCP トークン削減ソリューション 6 選の比較

PostgreSQL を重量級の開発・クラウド・SaaS 系 MCP サーバーと併用する場合、第1層および第2層のコストに対してそれぞれ異なるトレードオフを持つ 6 つの実在ソリューションが利用できます。

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | Claude 環境内でローカルプロキシ構築が不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期スキーマを 70%–97% 削減 | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | 調整可能な圧縮率 + `--shrinkfit`（2万文字超を縮小） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期読み込みを大幅削減 | コンパイル済み Go デーモン + Web UI | Tool Poisoning Attack（TPA）隔離と SARIF 検査 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | DB 用ワークスペースを無関係なツール群から物理分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、表形式リストで 40%–80%+ | Python（`terse-mcp`）透過型 `stdio` プロキシ | ワイドな SQL / カタログ行に対する可逆 `__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | `postgres-mcp` で **69.9%**（`1,286 → 387`）、5 サーバー構成で **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | `<0.2ms` BM25 折り畳み + `token-autopsy` キャッシュ解析 |

### 設計上の率直なトレードオフ
- **Anthropic `defer_loading` / Tool Search** は Claude Code と Messages API の内部で追加サブプロセスなしにプロンプトキャッシュ境界を維持できるため、Claude 専用環境では最も手軽です。一方で Cursor、Codex CLI、Antigravity には持ち込めず、`EXPLAIN` や `pg_stat_statements` の第2層ペイロードも圧縮しません。
- **Atlassian `mcp-compressor`** は `stdio` とリモートの Streamable HTTP / OAuth ゲートウェイの両方に対応し（`crates/mcp-compressor-core`）、20,000 文字超の応答を縮小するオプトインの `--shrinkfit` も備えています。ただしコンパイル済み Rust / PyO3 / napi-rs バインディングに依存し、オフラインのセッション課金診断機能は含まれません。
- **`mcpproxy-go`** は BM25 ツール探索に Tool Poisoning Attack（TPA）隔離と任意の SARIF スキャンを組み合わせているため、`postgres-mcp` を未検証のコミュニティ製 MCP と混在させる環境で有効です。ただし個人利用のローカル Postgres 環境では Go デーモンの運用がやや重くなります。
- **MetaMCP** は Web GUI 上で本番 DB サーバーをフロントエンドやデザインツールから切り離すワークスペース管理に優れていますが、Docker + Node.js + バックエンドデータベースを必要とし、アクティブなワークスペース内のスキーマを毎ターン自動折り畳みする機能はありません。
- **Terse**（`terse-mcp`）は第2層に特化し、可逆的な `__terse_dict__` / `__terse_table__` シリアライズで `get_top_queries` や `list_objects` が返す反復的な行オブジェクトを大幅に圧縮します。ただし第1層の折り畳みプロキシの下に重ねない限り、初期 `tools/list` スキーマはそのまま残ります。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** は `postgres-mcp` と同居する任意の `stdio` サーバーを、外部依存ゼロかつ AST 検証済みの通信ゼロ環境で固定 `387` トークンのマイクロカーネル（`mcp_discover` + `mcp_invoke`）へ折り畳みます。**率直な制約事項**：現在の `hardfence` は `stdio` 専用であり（Web UI やリモート Streamable HTTP / OAuth プロキシには非対応）、Python `3.11+` を必須とし、`>16KB` を超えるレスポンスは Terse 式の可逆構造シリアライズではなくページネーションヒント付きのハード切り詰めを行います。

---

## 60 秒セルフ監査と運用プレイブック

プロキシを調整する前に、PostgreSQL セッションのコストが第1層の `tools/list` スキーマと第2層の `tools/call` 実行計画のどちらから発生しているかを実測してください。

```bash
# 1. 有効な stdio MCP スキーマをオフラインで計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション支出の内訳を解析（スキーマ接頭辞 vs 第2層ペイロード）
uvx hardfence autopsy --days 7
```

- **`postgres-mcp` のみを単独マウントしている場合**（`1,286` トークン）：単独折り畳みによる削減は `899` tok/ターンにとどまるため、何百回も短命なサブエージェントを起動する用途でなければ任意です。むしろ `get_top_queries` の `limit` 制限や `>16KB` / Terse による第2層対策を優先してください。
- **重量級サーバーと併用している場合**（[MongoDB MCP](./mongodb.md)、[Redis MCP](./redis.md)、[Supabase MCP](./supabase.md)、あるいはブラウザ・開発スタックなど）：`.mcp.json` の構成全体を `hardfence mcp-diet`（または `mcp-compressor` / `defer_loading`）でラップすれば、PostgreSQL の `8` 個の診断ツールは追加の限界コストなしに `387` トークンのマイクロカーネルへ統合できます。

---

## よくある質問（FAQ）

### 1. `crystaldba/postgres-mcp` は 1,286 トークンしかないのに、`mcp-diet` で折り畳む価値はありますか？
単独では `1,286 → 387` トークンで `69.9%`（`899` tok/ターン）の節約にとどまり、数万トークン級のサーバーに比べると控えめです。しかし実務では PostgreSQL だけを単独で使うことは少なく、Redis、MongoDB、Supabase、開発系ツールと共有するマルチサーバー `.mcp.json` を `hardfence mcp-diet` でまとめることで、これら `8` ツールを単一の `387` トークンマイクロカーネルへ実質的な追加コストゼロで相乗りさせられます。

### 2. `explain_query`（351 トークン）が他の PostgreSQL ツールより大きいのはなぜですか？
`explain_query` は `351` トークンのうち `300` トークンを `inputSchema` に割いており、PostgreSQL の HypoPG 拡張機能で実インデックスを作成する前に効果を模擬テストできるよう、`hypothetical_indexes` 配列（`table`、`columns`、`using` インデックス種別）を厳密に定義しているためです。

### 3. `crystaldba/postgres-mcp` は Anthropic の旧 `@modelcontextprotocol/server-postgres` とどう違いますか？
アーカイブ済みの `@modelcontextprotocol/server-postgres` は `query` ツール 1 本（`42` raw tokens）のみを公開しており、`pg_catalog` や `EXPLAIN` の SQL をすべてモデルに手書きさせる仕様でした。`crystaldba/postgres-mcp` は `1,286` トークンと引き換えに `8` 個の構造化 DBA ツール（`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`）を提供し、診断精度を高めながら折り畳みやすいサイズに収めています。

### 4. PostgreSQL MCP セッションでトークン爆発を引き起こす最大の原因は何ですか？
第2層の `tools/call` の返却結果です。具体的には、切り詰めなしの `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 実行ツリー、`get_top_queries` による長大な `pg_stat_statements` ORM SQL 文字列、数百のテーブルや列を含むスキーマへの無制限な `list_objects` / `get_object_details` ダンプが主な原因です。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [MySQL MCP トークンベンチマーク](./mysql.md)
- [SQLite MCP トークンベンチマーク](./sqlite.md)
- [Supabase MCP トークンベンチマーク](./supabase.md)
