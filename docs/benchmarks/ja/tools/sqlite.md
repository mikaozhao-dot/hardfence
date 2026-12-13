# SQLite MCP（`jparkerweb/mcp-sqlite`）トークン消費ベンチマークと最適化ガイド

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [簡体字中国語](../../zh-CN/tools/sqlite.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

SQLite はプロトタイプ、CLI ツール、デスクトップアプリ、テストフィクスチャにおける標準的なローカル永続化レイヤーであり、開発者が Claude Code、Cursor、Codex CLI、Antigravity に最初にマウントするデータベース MCP の 1 つです。今回のベンチマークにおけるローカル `stdio` プローブ検証では、エコシステム上の重要なランタイム互換性も明らかになりました。Anthropic の旧 Python パッケージ（`mcp-server-sqlite==2025.4.25`）は Python 3.14 / `mcp` 2.x 環境で即座にクラッシュするため（`AttributeError: 'Server' object has no attribute 'list_resources'`）、現在アクティブに動作する Node/TypeScript 実装 [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite)（`npx -y mcp-sqlite :memory:`）を実動作 `stdio` ベースラインとして計測しています。

ライブ `stdio` プローブによる直接計測の結果、`jparkerweb/mcp-sqlite` は **`8` ツール** を公開し、1 ターンあたり **`962` raw tokens** を消費します。`hardfence mcp-diet` でこれら `8` ツールを `387` トークン/ターンへ折り畳むと `59.8%` の削減となりますが、スキーマ内部には MCP 2025 プロトコル由来の `execution` メタデータノイズ（`{"taskSupport": "forbidden"}`）が存在し、さらに実運用の最大のリスクは **第2層（`tools/call`）における無制限のテーブル読み取り** に潜んでいます。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `SQLite MCP (mcp-sqlite)` | アクティブな JS/TS 実装 `jparkerweb/mcp-sqlite` の stdio サーバー |
| **データソース** | **実機ワークステーション実測** | ライブ stdio プローブ実測：`npx -y mcp-sqlite :memory:`（`mcp_probe.probe_server`） |
| **公開ツール数** | **8** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **生の `tools/list` 消費量** | **962 tok/ターン** | `description` `150` tok + `inputSchema` `577` tok + `execution` メタデータ `72` tok（ツールあたり平均 `120` tok） |
| **スキーマ最小化後** | **742 tok/ターン** | `minify_tool_schema()` により `-22.9%`（`execution` メタデータ除去と説明文トリム） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **59.8% 削減**（`mcp_discover` + `mcp_invoke` の固定マイクロカーネル） |
| **肥大化分類タグ** | `Metadata noise`（メタデータノイズ） | 全 8 ツールに付与された MCP 2025 `execution` ブロックが全体の `7.5%`（`72` tok）を占有 |

---

## 第1層の内訳：CRUD 分割と MCP 2025 `execution` メタデータノイズ

単一ツール型の [MySQL MCP](./mysql.md)（`77` tok、`mysql_query` のみ）とは異なり、`jparkerweb/mcp-sqlite` は構造化テーブル CRUD（`create_record`, `read_records`, `update_records`, `delete_records`）と生 SQL（`query`）、カタログ検査（`db_info`, `list_tables`, `get_table_schema`）を明確に分離しています。

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な要因 |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | 説明 `15` / `inputSchema` `133` | `table`、`data` オブジェクト、`conditions` フィルタオブジェクト（深さ `5`、`3` プロパティ） |
| `read_records` | **152** | 124 | 説明 `19` / `inputSchema` `103` | `table`、`conditions`、`limit`、`offset`（深さ `5`、`4` プロパティ） |
| `delete_records` | **135** | 108 | 説明 `16` / `inputSchema` `89` | `table` と `conditions` オブジェクト（深さ `5`、`2` プロパティ） |
| `create_record` | **130** | 103 | 説明 `15` / `inputSchema` `86` | `table` と `data` オブジェクト（深さ `5`、`2` プロパティ） |
| `query` | **116** | 89 | 説明 `21` / `inputSchema` `68` | パラメータ化 `sql` 文字列と `values` 配列（深さ `5`、`2` プロパティ） |
| `get_table_schema` | **95** | 67 | 説明 `20` / `inputSchema` `44` | 単一 `tableName` パラメータ |
| `db_info` | **80** | 53 | 説明 `25` / `inputSchema` `27` | 引数なしの DB パス・サイズ・テーブル数取得 |
| `list_tables` | **75** | 47 | 説明 `19` / `inputSchema` `27` | 引数なしのユーザーテーブル列挙 |

生の `tools/list` JSON を検査すると、2 つの実務的な知見が得られます。
1. **`execution: {"taskSupport": "forbidden"}` が純粋なメタデータノイズとして `72` トークン（`7.5%`）を追加しています。** `8` ツールすべてが同一の `execution` オブジェクト（1 ツールあたり約 9 トークン）を出力します。単独では小さな数字に見えますが、パラメータ名を一切変えずに最小化だけで `962 → 742` トークン（`-220` トークン）へ落ちる主因がここにあります。
2. **単独利用の控えめな ROI とバンドル時の高い ROI。** `sqlite` 単体での折り畳み（`962 → 387`、`575` tok/ターン削減、`59.8%`）は 30 ターンを超える長期セッションでは有効ですが、[MongoDB MCP](./mongodb.md)（`34,827` tok）や [Redis MCP](./redis.md)（`8,328` tok）に比べると絶対量は小さめです。一方、5 サーバー構成のワークステーション基盤（`193` ツール = `99,331` → `387` tok/ターン、`99.6%` 削減）のようなマルチサーバー構成に組み込めば、マイクロカーネルの限界追加コストゼロで `962` トークンを丸ごと削減できます。

---

## 第2層の内訳：無制限の `read_records` とローカル SQLite の状態肥大化

日常のエージェント開発において、SQLite のトークン急騰を引き起こすのは `tools/list` ではなく **第2層（`tools/call`）** です。

1. **`limit` / `offset` なしの `read_records`**：`read_records` には任意の `limit` と `offset` プロパティが用意されていますが、`inputSchema` 上は必須ではありません。エージェントが `limit` なしでローカルの `cache.db` や `analytics.sqlite` を読むと、1 回の JSON レスポンスで数千行がコンテキストへ流入します。
2. **`query` 経由の巨大な BLOB / JSON テキスト列**：ローカル SQLite DB では `TEXT` 列にシリアライズ済み JSON や HTML スナップショット、Base64 データを格納することがよくあります。`SELECT * FROM events LIMIT 25` を 1 回叩くだけで、`30KB–100KB` のエスケープ済み JSON 文字列が履歴に残ります。
3. **反復的なスキーマ取得（`get_table_schema`）**：20〜40 テーブルを持つローカルアプリ DB では、エージェントが `list_tables` の後に `get_table_schema` を連続呼び出しし、冗長な列メタデータが何ターンも蓄積します。

### 実践的な SQLite 肥大化対策チェックリスト
- **`read_records` では常に `limit` と `offset` を渡す**（例：`limit: 20`）。特定の列だけ欲しい場合は `SELECT *` を避けて `query` で明示的に列射影（`SELECT id, status, created_at`）を行います。
- **`TEXT` ペイロード列をいきなりダンプしない**：生の列を読む前に `SELECT id, length(payload) FROM events LIMIT 10` で長さを確認します。
- **過大レスポンスを自動で上限管理する**：`hardfence mcp-diet` の `>16KB` 切り詰めレール（ページネーションヒント付き）を有効にするか、同質性の高い行配列を反復取得する場合は `Terse` を前段に配置します。

---

## SQLite スタック向け MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 大規模カタログで初期約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | Claude 専用ワークフローでミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期 70%–97% 削減（`--shrinkfit` 2万文字超） | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | マルチクライアント圧縮 + HTTP/OAuth 対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | TPA 隔離 + SARIF セキュリティスキャン |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | ローカル DB ツールを重い SaaS/動画ワークスペースから隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、行配列で 40%–80%+ | Python（`terse-mcp`）透過型 `stdio` プロキシ | `read_records` / `query` に対する可逆 `__terse_table__` 重複排除 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | `mcp-sqlite` で **59.8%**（`962 → 387`）、5 サーバー構成で **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | 依存ゼロ BM25 折り畳み + `16KB` 切り詰め + `token-autopsy` |

### 設計上の率直なトレードオフ
- **Anthropic `defer_loading` / Tool Search** は Claude Code と Anthropic API 内でローカルラッパーなしに動作しますが、Cursor、Codex CLI、Antigravity には流用できず、第2層の SQLite ダンプも圧縮されません。
- **Atlassian `mcp-compressor`** はスキーマのノイズを除去し、`stdio` および Streamable HTTP / OAuth 経由でオプトインの `--shrinkfit`（20,000 文字超）を提供しますが、コンパイル済み Rust / PyO3 / napi-rs 依存関係が必要で、セッション課金分析機能はありません。
- **`mcpproxy-go`** は Tool Poisoning Attack（TPA）隔離と組み込み Web UI を提供し、サードパーティ製サーバーを併用する環境で役立ちますが、`mcp-sqlite` が主力の場合はやや重厚です。
- **MetaMCP** は Web GUI でローカル DB サーバーを専用ワークスペースへ分離できますが、軽量なローカル SQLite ファイルのためだけに Docker + Node.js + バックエンド DB を構築するのは過剰になりやすいです。
- **Terse**（`terse-mcp`）は第2層のみを対象とし、`read_records` や `query` が均質なオブジェクト配列を返す場面で威力を発揮しますが、第1層の `962` トークン自体は削減しません。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** は `mcp-sqlite` を他の `stdio` ツールと合わせて依存ゼロ・通信ゼロで `387` トークン/ターンへ折り畳みます。**率直な制約事項**：現在の `hardfence` は `stdio` 専用（Web UI、リモート Streamable HTTP / OAuth プロキシ非対応）であり、Python `3.11+` を必須とし、Terse 式の可逆構造シリアライズではなくページネーションヒント付きの `>16KB` ハード切り詰め上限を適用します。

---

## 60 秒セルフ監査と運用プレイブック

```bash
# 1. ローカルの SQLite と併用 MCP スキーマをオフライン計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. query/read_records の応答とスキーマ接頭辞のどちらが請求を押し上げているか確認
uvx hardfence autopsy --days 7
```

- **単独 SQLite（`962` トークン）**：折り畳みで `575` tok/ターン（`59.8%`）を削減できます。同時に `read_records` への `limit` + `offset` 指定と `SELECT *` からの `TEXT` BLOB 列除外を徹底してください。
- **マルチサーバー構成**：`mcp-sqlite` を `hardfence mcp-diet`（または `mcp-compressor` / `defer_loading`）に同梱することで、`8` 個の SQLite ツールすべてを共有 `387` トークンマイクロカーネルへ統合し、`>16KB` 切り詰め安全レールを継承できます。

---

## よくある質問（FAQ）

### 1. なぜ公式 Python 版 `mcp-server-sqlite` ではなく `jparkerweb/mcp-sqlite` を実測したのですか？
ローカル `stdio` プローブ検証において、PyPI パッケージ `mcp-server-sqlite==2025.4.25` は Python 3.14 / `mcp` 2.x 環境で即座にクラッシュしたためです（`AttributeError: 'Server' object has no attribute 'list_resources'`）。アクティブな JS/TS 実装の `jparkerweb/mcp-sqlite`（`npx -y mcp-sqlite :memory:`）は `stdio` 上で安定して初期化され、実利用環境を正確に反映しています。

### 2. SQLite MCP のベンチマークにある `Metadata noise` タグは何を指していますか？
`jparkerweb/mcp-sqlite` の全 `8` ツールには MCP 2025 仕様の `execution: {"taskSupport": "forbidden"}` ブロックが含まれており、モデルが SQLite を呼び出すために必要なスキーマ情報を一切追加することなく `72` トークン（サーバー全体の `7.5%`）を消費している点を指しています。

### 3. `mcp-sqlite` で `mcp-diet` を使うだけの削減効果はありますか？
`mcp-sqlite` 単体でも `962 → 387` トークン（`59.8%` 削減）で毎ターン `575` トークン節約でき、さらに無制限 `read_records` に対する `>16KB` 切り詰め安全レールも得られます。より重いデータベースやブラウザ、SaaS サーバーと `387` トークンのマイクロカーネルを共有させると ROI は飛躍的に高まります。

### 4. 第2層トークンを最小化するには `read_records` と `query` のどちらを使うべきですか？
単純なフィルタ検索には明示的な `limit` と `offset` を付けた `read_records` を使い、巨大な `TEXT` 列や JSON 列を除外したい場合や `COUNT(*)` / `length()` の事前確認を行う場合は列射影を指定できる `query` に切り替えてください。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP トークンベンチマーク](./postgresql.md)
- [MySQL MCP トークンベンチマーク](./mysql.md)
- [MongoDB MCP トークンベンチマーク](./mongodb.md)
