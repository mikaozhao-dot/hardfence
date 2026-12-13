# MySQL MCP（`benborla/mcp-server-mysql`）トークン消費ベンチマークと `-402.6%` 負のオーバーヘッド分析

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [簡体字中国語](../../zh-CN/tools/mysql.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項（極小サーバー単独折り畳み時の負の ROI を含む）も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

多くの MCP トークンベンチマークは 50〜100 ツールに及ぶ肥大化したエンタープライズカタログばかりに注目しますが、[`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) はその真逆の重要な工学的教訓を示しています。すなわち、**上流の MCP サーバーがすでに極限まで最小化されている場合、スキーマ折り畳みプロキシで単独ラップするとかえってトークン消費が増えてしまう**という点です。

リポジトリのソース定義（`index.ts` 51〜180 行目）から直接抽出した結果、`benborla/mcp-server-mysql` が公開しているのは **`1` ツール**（`mysql_query`）のみで、1 ターンあたりの消費量はわずか **`77` raw tokens** です。`hardfence mcp-diet` は固定で `387` トークンのマイクロカーネル（`mcp_discover` + `mcp_invoke`）を展開するため、`mysql` を単独で折り畳むと **1 ターンあたり `+310` トークンの純増（`-402.6%` 削減）** になってしまいます。誠実なベンチマークとは、こうしたマイナス ROI 構成を隠さず明記し、スキーマ折り畳みをマルチサーバーバンドルや `googleapis/mcp-toolbox`（`mysql.yaml`、11 ツール）のような多機能型サーバーに限定して適用することです。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測 / 抽出値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `MySQL MCP (benborla/mcp-server-mysql)` | 単一ツールの読み取り専用 SQL 実行サーバー（`index.ts:51-180`） |
| **データソース** | **公開リポジトリスキーマ抽出** | [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql)（コミット `b9c714e182422b9f18437242b80cf003adf1c7ea`）から抽出 |
| **公開ツール数** | **1** | `mysql_query`（`sql` 文字列パラメータのみ） |
| **生の `tools/list` 消費量** | **77 tok/ターン** | `description` が `22` tok、`inputSchema` が `38` tok（ツールあたり平均 `77` tok） |
| **スキーマ最小化後** | **77 tok/ターン** | `0%` 変化（すでに最小限の構造） |
| **単独折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **-402.6%（単独ラップ時は `+310` tok の純増！）** |
| **肥大化分類タグ** | `Compact`（コンパクト型） | 単独折り畳みの負の境界事例。注意すべきは第2層の SQL 結果サイズ |

---

## 第1層の内訳：なぜ単独折り畳みは生公開より高コストになるのか

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な要因 |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | 説明 `22` / `inputSchema` `38` | 必須の `sql` 文字列プロパティ 1 つのみ（深さ `3`、`1` プロパティ、列挙型 `0`） |

あらゆるスキーマ折り畳みプロキシにはゼロではないマイクロカーネル固定費が存在します（`mcp-diet` は `387` トークン、`mcp-compressor` や `mcpproxy-go` も同様にメタツールラッパーを持ちます）。この固定費によって明確な損益分岐点が生まれます。
- **`benborla/mcp-server-mysql` を単独実行する場合**：生の `mysql_query` は `77` tok/ターンで済むのに対し、`mcp-diet` で単独ラップすると `387` tok/ターンとなり、**毎ターン `310` トークンの純損（`-402.6%`）** に加え、最初のクエリ前に `mcp_discover` の 1 往復が余計に発生します。**1 ツール `77` トークンのサーバーは絶対に単独で折り畳んではいけません。**
- **マルチサーバーの `.mcp.json` スタックに同梱する場合**：[MongoDB MCP](./mongodb.md)（`34,827` tok）、[Supabase MCP](./supabase.md)（`10,500` tok）、[Redis MCP](./redis.md)（`8,328` tok）、あるいは 5 サーバー構成のワークステーション基盤（`193` ツール = `99,331` → `387` tok/ターン、`99.6%` 削減）のような重いサーバー群と同居させれば、`387` トークンのマイクロカーネル固定費はすでに周囲の重量級サーバーによって償却済みです。その共有 BM25 インデックスに `mysql_query` を相乗りさせれば**第1層の限界追加コストは `0` トークン**となり、MySQL を使わないターンでは `77` トークンも丸ごと節約できます。
- **11 ツール型の別実装との違い**：一方で `googleapis/mcp-toolbox` の `mysql.yaml` は型付きの `11` ツール（`execute_sql`, `list_tables` など）を定義しており、第1層スキーマが 4 桁トークンに達するため、GCP・DB 混在スタック内での折り畳みで明確なプラス効果が得られます。

---

## 第2層の内訳：極小 MySQL MCP サーバーでもコンテキストが燃える場所

`benborla/mcp-server-mysql` は専用の `list_tables` や `describe_table`、スキーマ上の `limit` パラメータを持たず、すべてのメタデータ照会とデータ取得を単一の汎用 `mysql_query` へ集約するため、**実質的なトークン浪費の 100% が第2層（`tools/call`）で発生します**。

1. **無制限の `SELECT *` クエリ**：`inputSchema` に必須の `limit` フィールドがないため、エージェントは探索的なデバッグ中に `SELECT * FROM orders` や `SELECT * FROM users` を実行しがちで、何百行ものワイドな JSON 行オブジェクトが会話履歴に流れ込みます。
2. **冗長な `INFORMATION_SCHEMA.COLUMNS` ダンプ**：[PostgreSQL MCP](./postgresql.md) の `get_object_details` や [SQLite MCP](./sqlite.md) の `get_table_schema` のような専用ツールがないため、モデルは頻繁に `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...` を実行し、全列について `PRIVILEGES`、`CHARACTER_SET_NAME`、`COLLATION_NAME`、`EXTRA`、`GENERATION_EXPRESSION` など多数の不要メタデータ列を吐き出させます。
3. **反復的な JSON 行キー名**：50 行の MySQL レコードを JSON オブジェクト配列で返すと、すべての列名が 50 回ずつテキストとして後続ターンへ繰り返し課金されます。

### 実践的な MySQL 肥大化対策チェックリスト
- **`INFORMATION_SCHEMA` の射影列を限定する**：プロジェクトルール（`CLAUDE.md` など）で、`INFORMATION_SCHEMA.COLUMNS` に対して `SELECT *` ではなく `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY` のみを取得するよう指示します。
- **`LIMIT` と明示的な列指定を徹底する**：探索的な `mysql_query` 呼び出しでは、明示的な列リストと `LIMIT 20`（または事前の `COUNT(*)`）を必須にします。
- **第1層を折り畳まない場合でも第2層ガードレールを維持する**：マルチサーバーの `mcp-diet` バンドルに含めている場合は `hardfence` の `>16KB` 切り詰めレールが暴走 `SELECT *` ダンプからセッションを守ります。50KB 未満の複数行 MySQL 出力を切り詰めずに処理したい場合は、`Terse`（`__terse_table__`）を前段に挟んで反復キーを可逆圧縮します。

---

## MySQL ワークフロー向け MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 大規模カタログで約 85%（77 tok 単独では不要） | 組み込み（`defer_loading: true`）、追加プロセス 0 | `mysql_query` は常駐させつつ重い他サーバーのみ遅延ロード |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 大規模カタログで 70%–97%（`--shrinkfit` 2万文字超） | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | マルチサーバーや HTTP/OAuth 構成の統合に有効 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | マルチサーバー構成時に初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | コミュニティ製 MCP 混在時の TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | MySQL 用プロファイルを重量級ツール群から切り離し |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、行配列で 40%–80%+ | Python（`terse-mcp`）透過型 `stdio` プロキシ | **`mysql_query` 単独構成で最大の ROI**（行配列を圧縮） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | **単独時 -402.6%**（`77 → 387`）、5 サーバー構成時 **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | `mcp-audit` が極小サーバーを自動警告 + `16KB` ダンプ上限 |

### 設計上の率直なトレードオフ
- **なぜ単独構成では `Terse` が最適なのか**：`benborla/mcp-server-mysql` には第1層の肥大化がほぼ存在しない（`77` トークン）ため、純粋な MySQL セッションで単独プラスの節約効果を出せるのは **Terse**（`terse-mcp`）だけです。387 トークンの第1層ファサードを追加せずに、`mysql_query` の行配列に含まれる重複列名を `__terse_table__` へ可逆圧縮できます。
- **Anthropic `defer_loading` / Tool Search** は `mysql_query` を遅延対象から外しつつ他の重いサーバーだけを遅延ロードする運用に適していますが、Claude Code と Anthropic API 専用です。
- **Atlassian `mcp-compressor` と `mcpproxy-go`** も `mcp-diet` と同じ単一サーバー損益分岐点の物理法則に従うため、他の重い `stdio` やリモート HTTP/OAuth サーバーが同居する場合にのみバンドルに含めるべきです。
- **MetaMCP** は Docker / Node.js 上で最小限の「SQL 専用」ワークスペースを構築できますが、単一ツールのためだけに Docker とバックエンド DB を立てるのは過剰になりがちです。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** はオフラインの `mcp-audit` によって `387` トークン未満の小規模サーバーを即座に警告します。**率直な制約事項**：`mcp-diet` は現在 `stdio` 専用であり（Web UI やリモート HTTP/OAuth プロキシには非対応）、Python `3.11+` を必須とし、`mysql` 単独をラップすると `+310` トークンの増加を招き、さらに Terse 式の可逆テーブル符号化ではなく `>16KB` のハード切り詰め上限を適用します。

---

## 60 秒セルフ監査と運用プレイブック

あなたの MySQL サーバーが単独構成か、それともマルチサーバー構成のボトルネックに埋もれているかを確認します。

```bash
# 1. 設定内の全 MCP サーバーをオフラインで検査（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. SELECT * などの第2層レスポンスが MySQL セッションを膨張させていないか確認
uvx hardfence autopsy --days 7
```

- **`benborla/mcp-server-mysql` のみが唯一の MCP（`77` トークン）である場合**：第1層はラップせずそのまま直結し、反復的な行配列を頻繁に取得する場合は前段に **Terse**（`terse-mcp`）を配置します。
- **他の重量級サーバーと併用している場合**（[Redis MCP](./redis.md)、[MongoDB MCP](./mongodb.md)、[BigQuery MCP](./bigquery.md) など）：単一の `hardfence mcp-diet` バンドルに含めることで、`Σ(全サーバー) + 77` ではなく合計 `387` トークンに抑えつつ、意図しない `SELECT *` 洪水を止める `16KB` 切り詰めガードを獲得できます。

---

## よくある質問（FAQ）

### 1. なぜ `hardfence mcp-diet` は `benborla/mcp-server-mysql` に対して `-402.6%` の削減率と報告するのですか？
`benborla/mcp-server-mysql` はわずか `77` raw tokens の `mysql_query` 1 ツールしか公開していない一方、`mcp-diet` の `mcp_discover` + `mcp_invoke` マイクロカーネルは固定で `387` トークンを消費するためです。`77` トークンのサーバーを単独ラップすると `+310` トークン増（`-402.6%`）になります。`mysql` がより重い MCP サーバー群と同じ `387` トークンのマイクロカーネルを共有して初めて純減効果が得られます。

### 2. すべての MySQL MCP サーバーが約 77 トークンなのですか？
いいえ。`benborla/mcp-server-mysql` は意図的に最小化された単一ツールラッパーです。`googleapis/mcp-toolbox` の `mysql.yaml` など他の実装では `11` 個の型付きツール（`execute_sql`, `list_tables` など）が定義されており、[PostgreSQL MCP](./postgresql.md)（`1,286` tok）や [BigQuery MCP](./bigquery.md)（`1,964` tok）に近い振る舞いをします。

### 3. 単独構成の `benborla/mcp-server-mysql` で実際にコスト削減に役立つツールはどれですか？
**Terse**（`inth3shadows/terse`）です。1 ツールの SQL サーバーでは肥大化の `100%` が第1層（`tools/list`）ではなく第2層（`tools/call` の行配列と `INFORMATION_SCHEMA` 出力）で発生するためです。

### 4. エージェントが `mysql_query` でテーブル全体をダンプするのを防ぐにはどうすればよいですか？
エージェントへの指示で `LIMIT` と明示的な列射影を強制し、`INFORMATION_SCHEMA.COLUMNS` への `SELECT *` を禁止したうえで、マルチサーバー構成なら `hardfence mcp-diet` の `>16KB` 切り詰めレール、あるいは `mcp-compressor --shrinkfit` をハードなサーキットブレーカーとして併用してください。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP トークンベンチマーク](./postgresql.md)
- [SQLite MCP トークンベンチマーク](./sqlite.md)
- [BigQuery MCP トークンベンチマーク](./bigquery.md)
