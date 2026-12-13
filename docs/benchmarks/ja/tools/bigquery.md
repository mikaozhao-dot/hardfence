# BigQuery MCP（`googleapis/mcp-toolbox`）トークン消費ベンチマークと最適化ガイド

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [簡体字中国語](../../zh-CN/tools/bigquery.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

Google Cloud の [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)（プリビルド設定 `bigquery.yaml`）は、第1層のスキーマ設計において非常に規律あるアプローチを取っています。**`9` 個の分析およびカタログツール** 全体で生の `tools/list` 消費量はわずか **`1,964` トークン/ターン** に抑えられており、トップレベルの `description` ブロックは **サーバー合計でたった `144` トークン** です。`hardfence mcp-diet` の背後に BigQuery を折り畳むと、1 ターン目のオーバーヘッドを **`80.3%`**（`1,964 → 387` トークン/ターン）削減できます。

しかし、本番の Google BigQuery データウェアハウスに AI エージェントを向けたことがある方なら、`1,964` トークンの第1層が本当の請求ショックになることはほとんどないとお分かりでしょう。**BigQuery MCP のトークン消費を支配するのは第2層（`tools/call` のレスポンス）です。** ネストされた `RECORD`/`STRUCT` フィールドを持つワイドなイベントテーブルへの `get_table_info` 呼び出し 1 回や、境界指定のない `list_table_ids` / `execute_sql` ダンプ 1 回だけで、第1層カタログ全体の **10 倍〜50 倍** ものトークンがコンテキストへ注入されます。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測 / 抽出値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `BigQuery MCP (googleapis/mcp-toolbox)` | プリビルド BigQuery ツールセット（`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`） |
| **データソース** | **公開リポジトリスキーマ抽出** | [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)（コミット `a06773c5df4df550eec0bc52e43f3d336a70c5b5`）から抽出 |
| **公開ツール数** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **生の `tools/list` 消費量** | **1,964 tok/ターン** | `description` `144` tok + `inputSchema` `1,660` tok（ツールあたり平均 `218` tok） |
| **スキーマ最小化後** | **1,529 tok/ターン** | `minify_tool_schema()` により `-22.1%`（説明文が元々最小限のため） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **80.3% 削減**（`mcp_discover` + `mcp_invoke` の固定マイクロカーネル） |
| **肥大化分類タグ** | `Compact`（コンパクト型） | 第1層スキーマはスリム。**第2層（`RECORD`/`STRUCT` メタデータと SQL 行結果）が支配的** |

---

## 第1層の内訳：コンパクトな BI / ML スキーマ（`1,964` トークン）

[Redis MCP](./redis.md)（`57.2%` が説明散文）や [MongoDB MCP](./mongodb.md)（`34,827` tok の深い AST）とは対照的に、`googleapis/mcp-toolbox` は説明文を簡潔（9 ツール合計で `144` tok）に保ち、重量の `84.5%`（`1,660` tok）を型付きの分析用 `inputSchema` パラメータに充てています。

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な要因 |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | 説明 `27` / `inputSchema` `498` | BigQuery ML 寄与度分析の 6 つの多次元プロパティ（`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`） |
| `search_catalog` | **305** | 275 | 説明 `20` / `inputSchema` `267` | Dataplex / カタログ検索スコープ用の 8 プロパティ（`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize` など） |
| `ask_data_insights` | **217** | 151 | 説明 `36` / `inputSchema` `163` | 対話型分析プロンプト + `table_references` 配列 |
| `forecast` | **202** | 202 | 説明 `12` / `inputSchema` `174` | BigQuery ML 時系列予測プロパティ（`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`） |
| `list_table_ids` | **184** | 154 | 説明 `8` / `inputSchema` `158` | `project`、`dataset`、`limit`、`prefix` フィルタ |

残る 4 ツール――`list_dataset_ids`（`155` tok）、`get_table_info`（`127` tok）、`execute_sql`（`118` tok）、`get_dataset_info`（`112` tok）――も極めて軽量です。重要なポイントとして、**`hardfence mcp-diet` で `bigquery` を折り畳むと `80.3%`（`1,964 → 387` トークン/ターン）を削減できる** ため、BigQuery をクラウド、ブラウザ、他の DB サーバーと `.mcp.json` で共有する際に即座に効いてきます（比較として、5 サーバー構成のワークステーション基準では `193` ツールが `99,331 → 387` tok/ターンへ `-99.6%` 削減されます）。

---

## 第2層の内訳：BigQuery MCP のトークン消費が実行時に爆発する理由

BigQuery データウェアハウスでは、**第2層（`tools/call` のレスポンス）** こそが真の予算キラーです。

1. **ネストされた `RECORD` / `STRUCT` テーブルスキーマ（`get_table_info`）**：エンタープライズ向け BigQuery テーブル（GA4 イベントエクスポート、課金エクスポート、テレメトリログなど）では、**100〜400 列以上とネストされた `RECORD`（`REPEATED` / `STRUCT`）サブフィールド** を持つのが一般的です。`get_table_info` を呼ぶと列名、ネストフィールド、説明、モード、パーティション情報を含む完全な JSON スキーマツリーが返り、1 テーブルあたり容易に `15KB–80KB` を消費します。
2. **数千テーブル規模のデータセット（`list_table_ids` / `search_catalog`）**：特に日次シャーディングされた `events_YYYYMMDD` テーブル群に対して厳格な `limit` と `prefix` なしで `list_table_ids` を呼んだり、小さな `pageSize` なしで `search_catalog` を実行したりすると、数千個のテーブル識別子がコンテキストを埋め尽くします。
3. **ワイドな分析結果セット（`execute_sql`）**：事前に `dry_run: true` を通さず `execute_sql` を実行したり、`LIMIT` なしで広い集計結果を返したりすると、トークン肥大化と BigQuery のスキャンバイト課金リスクの両方を招きます。

### 実践的な BigQuery 肥大化対策チェックリスト
- **まず `execute_sql(..., dry_run=true)` を使う**：BigQuery MCP は `execute_sql` 上に明示的な `dry_run` 真偽値を公開しています。実行前に SQL 構文と推定スキャンバイト数を検証してください。
- **巨大テーブルには盲目的な `get_table_info` ではなく `INFORMATION_SCHEMA.COLUMNS` を使う**：一部のネストフィールドだけが必要な場合は `SELECT column_name, data_type` とプレフィックスフィルタで取得します。
- **`list_table_ids` では必ず `prefix` + `limit` を、`search_catalog` では `pageSize` を指定する**：`events_2026*` のような日付分割テーブルで 2 ターン目が溢れるのを防ぎます。
- **第2層ペイロードを保護する**：安全上のサーキットブレーカーとして `hardfence mcp-diet` の `>16KB` 切り詰めレールを有効にし、50KB 未満の複数行分析テーブルでキー名の可逆重複排除を行いたい場合は `Terse`（`__terse_table__`）を併用します。

---

## BigQuery スタック向け MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 大規模カタログで初期約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | Claude 専用分析環境で追加プロセス不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期 70%–97% 削減（`--shrinkfit` 2万文字超） | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | `mcp-toolbox` を Streamable HTTP 経由で運用する場合に好適 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | リモート HTTP/SSE + TPA 隔離に対応 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | 「BI / Warehouse」ツール群を専用ワークスペースへ隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、**表形式行で 40%–80%+** | Python（`terse-mcp`）透過型 `stdio` プロキシ | **`execute_sql` と `get_table_info` JSON で最大の第2層 ROI** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | BigQuery で **80.3%**（`1,964 → 387`）、5 サーバー構成で **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | 依存ゼロ BM25 折り畳み + `16KB` 上限 + `token-autopsy` |

### 設計上の率直なトレードオフ
- **Anthropic `defer_loading` / Tool Search** はプロキシなしで Claude Code 内の BigQuery ML/BI ツールを遅延ロードできますが、Anthropic 環境限定であり、巨大な `execute_sql` や `get_table_info` のレスポンスは圧縮しません。
- **Atlassian `mcp-compressor`** は `googleapis/mcp-toolbox` をリモートの Streamable HTTP / OAuth サービスとしてデプロイする場合に特に魅力的（`--shrinkfit` で 20,000 文字超の応答も短縮可能）ですが、コンパイル済み Rust / PyO3 依存関係が加わり、オフラインのセッション課金診断はありません。
- **`mcpproxy-go`** はローカル `stdio` とリモート HTTP/SSE の両方の `mcp-toolbox` 配置に対して BM25 検索と TPA 隔離を提供しますが、常駐 Go デーモンの運用が必要です。
- **MetaMCP** は Docker + Web GUI で BigQuery をソフトウェア開発用ワークスペースから綺麗に分離できますが、アクティブなワークスペース内ではスキーマ折り畳みも第2層 SQL 出力の圧縮も行いません。
- **Terse**（`terse-mcp`）は BigQuery の真のペインポイント（**第2層**）を突き、`execute_sql` の反復的な分析行やネストされた `get_table_info` スキーマ配列を `__terse_table__` へロスなく重複排除しますが、第1層折り畳みプロキシの下に重ねない限り第1層には手を加えません。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** は `bigquery` をローカルの `stdio` サーバー群とまとめて `387` トークン/ターン（`80.3%` 削減）へ折り畳み、ハードな `>16KB` 切り詰め上限を適用します。**率直な制約事項**：現在の `hardfence` は `stdio` 専用であり（Web UI やホスト型 `mcp-toolbox` 向けのリモート Streamable HTTP / OAuth プロキシには非対応）、Python `3.11+` を必須とし、Terse 式の可逆構造シリアライズではなくページネーションヒント付きの `>16KB` 出力切り詰めを行います。

---

## 60 秒セルフ監査と運用プレイブック

```bash
# 1. 第1層の BigQuery と併用 MCP のフットプリントをオフライン計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 第2層の execute_sql / get_table_info ダンプがセッション消費を牽引していないか確認
uvx hardfence autopsy --days 7
```

- **ローカル `stdio` 経由で `mcp-toolbox` を起動している場合**：BigQuery を `hardfence mcp-diet`（`1,964 → 387` tok/ターン、`80.3%` 削減）に同梱して第1層折り畳みと `>16KB` 応答保護を得つつ、必要に応じて表形式 `execute_sql` の可逆圧縮用に **Terse** を重ねます。
- **リモートの Streamable HTTP `mcp-toolbox` エンドポイントへ接続する場合**：現在の `hardfence` は `stdio` 転送のみに対応しているため、**Atlassian `mcp-compressor`** または **`mcpproxy-go`** を検討してください。

---

## よくある質問（FAQ）

### 1. データウェアハウスのトークン請求が高いことで知られるのに、なぜ BigQuery MCP は 1,964 トークンで `Compact` 分類なのですか？
`googleapis/mcp-toolbox` の `bigquery.yaml` が `9` ツール全体の `description` 文字列をわずか `144` トークン（合計 `1,964` raw tokens）に抑えているためです。BigQuery における膨大なトークン消費は、**第2層（`tools/call`）** で `get_table_info` がネストされた `RECORD`/`STRUCT` 列をダンプしたり、`execute_sql` がワイドな分析表を返したりするときに発生します。

### 2. BigQuery MCP でトークンを節約する最も効果的な SQL プラクティスは何ですか？
探索クエリの実行前に `execute_sql` で `dry_run: true` を渡し、ワイドな `RECORD` テーブルに対する `SELECT *` を避け、不要な 400 列の `get_table_info` ツリーを引く代わりに狭い `WHERE table_name = ...` フィルタ付きで `INFORMATION_SCHEMA.COLUMNS` を照会することです。

### 3. リモートの Streamable HTTP 経由で `googleapis/mcp-toolbox` を動かしている場合も `mcp-diet` は使えますか？
いいえ。`hardfence mcp-diet` は現在 `stdio` トランスポートのみに対応しています。`mcp-toolbox` がリモートの Streamable HTTP または OAuth で稼働している場合は **Atlassian `mcp-compressor`** または **`mcpproxy-go`** を使用するか、ローカルで `mcp-toolbox --stdio` を起動して `mcp-diet` の配下に置いてください。

### 4. BigQuery 分析では第1層折り畳みツールと `Terse` を組み合わせるべきですか？
`execute_sql` から 20〜100 行以上の均一な結果行を頻繁に取得する場合は推奨されます。第1層折り畳みツール（`mcp-diet` / `mcp-compressor`）と第2層の `Terse`（`__terse_table__`）を重ねることで、`1,964` トークンのスキーマと反復的な分析行キーの両方に対処できます。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP トークンベンチマーク](./postgresql.md)
- [MySQL MCP トークンベンチマーク](./mysql.md)
- [MongoDB MCP トークンベンチマーク](./mongodb.md)
