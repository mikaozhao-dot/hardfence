# Supabase MCP（`@supabase/mcp-server-supabase`）トークン消費ベンチマークと最適化ガイド

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [簡体字中国語](../../zh-CN/tools/supabase.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

Supabase の公式 MCP サーバー（`@supabase/mcp-server-supabase@latest`）は、単なる Postgres SQL ラッパーではありません。ローカルの `stdio` サーバーを直接プローブしたところ、Organizations/Projects/Cost、Postgres SQL/Migrations、ClickHouse `query_logs`、GraphQL `search_docs`、Edge Functions、Git ライクなデータベースブランチ機能、Analytics Notebooks という **7 つの異なる運用ドメインにまたがる `37` ツール** が公開されており、**1 ターン目だけで `10,500` raw tokens** を消費していることが判明しました。

プローブで取得した `tools/list` JSON を検査すると、**第1層スキーマ肥大化の 3 つの複合要因** が浮かび上がります。すなわち、巨大な `oneOf` マルチセル・ノートブック構築ツール（`create_notebook` 単体で `1,414` トークン）、埋め込み型の長大な解説 docstring（`search_docs` の `562` トークンに及ぶ GraphQL チュートリアルを筆頭に合計 `3,397` トークン）、そして **`37` ツールすべてに分散した `1,319` トークン（`12.6%`）の MCP `annotations` メタデータ** です。`hardfence mcp-diet` で `@supabase/mcp-server-supabase` を折り畳むと、1 ターン目のオーバーヘッドは **`10,500 → 387` トークン/ターン（`96.3%` 削減）** へ低下し、さらに `--features` と `--read-only` CLI フラグを使えば不要なドメインを発生源から丸ごと剪定できます。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `Supabase MCP (@supabase/mcp-server-supabase)` | 7 ドメインを網羅する Supabase 公式 MCP サーバー |
| **データソース** | **実機ワークステーション実測** | ライブ stdio プローブ：`npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **公開ツール数** | **37** | Orgs/Projects/Cost, Postgres SQL/Migrations, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **生の `tools/list` 消費量** | **10,500 tok/ターン** | `description` `3,397` tok + `inputSchema` `4,967` tok + **`annotations` `1,319` tok（12.6%）**（ツールあたり平均 `284` tok） |
| **スキーマ最小化後** | **5,215 tok/ターン** | `minify_tool_schema()` により `-50.3%`（`annotations` と GraphQL / ノートブック解説を除去） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **96.3% 削減**（`mcp_discover` + `mcp_invoke` の固定マイクロカーネル） |
| **肥大化分類タグ** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,414` tok の `oneOf` ノートブック AST、`562` tok の埋め込みチュートリアル、`12.6%` の `annotations` が複合 |

---

## 第1層の内訳：7 運用ドメインにまたがる 3 つの複合要因

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な肥大化要因 |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1,414** | 1,156 | 説明 `200` / `inputSchema` `1,156` | **40 プロパティ**、**7 列挙型（18 値）**、SQL / Markdown / Chart の `oneOf` マルチセルブロック（論理深さ `8` / 生 JSON 深さ `15`） |
| `query_logs` | **808** | 410 | 説明 `203` / `inputSchema` `549` | ClickHouse 統合ログテーブルのスキーマ解説 + タイムスタンプ / SQL パラメータ |
| `run_notebook` | **712** | 185 | 説明 `479` / `inputSchema` `176` | マルチセル実行ルールを規定する **`479` トークン** の指示 docstring |
| `search_docs` | **685** | 81 | 説明 `562` / `inputSchema` `66` | 単一 `graphql_query` 文字列プロパティの周囲に **`562` トークン** の GraphQL スキーマチュートリアル（最小化で `88.2%` 急減！） |
| `deploy_edge_function` | **560** | 269 | 説明 `141` / `inputSchema` `353` | 複数ファイル `files[]` アップロード構造、`entrypoint_path`、`import_map_path`、`verify_jwt`（深さ `6`） |

ローカルプローブからは 3 つの技術的な示唆が得られます。
1. **`search_docs` と `run_notebook` は極端な散文肥大化（2 つの説明だけで `1,041` トークン）を起こしています。** `search_docs` はインラインの GraphQL チュートリアルだけで `562` トークンを費やしているため、最小化すると `685 → 81` トークンへ急減します。
2. **`create_notebook` は純粋なスキーマ密度の塊（`1,414 → 1,156` トークン）です。** [MongoDB MCP](./mongodb.md) の `oneOf` AST と同様に、40 プロパティを持つ `oneOf` セル配列は最小化でも削り切れません。
3. **`annotations` だけで毎ターン `1,319` トークン（`12.6%`）を消費しています。** `37` ツールに付与された `readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint` ブロックだけで [PostgreSQL MCP](./postgresql.md) サーバー全体（`1,286` tok）を上回っています。5 サーバー構成のワークステーション基盤（`193` ツール = `99,331` → `387` tok/ターン、`99.6%` 削減）と併用する環境では、第1層の折り畳みが必須になります。

---

## 第2層の内訳：ClickHouse ログ、TypeScript `.d.ts` 生成、ノートブック出力

`37` ツールカタログを `387` トークンへ折り畳んだ後でも、Supabase の **第2層（`tools/call` のレスポンス）** は急速にコンテキストを膨張させる恐れがあります。

1. **`query_logs`（ClickHouse Edge / Auth / Postgres ログ）**：厳密な `iso_timestamp_start` / `iso_timestamp_end` 境界と小さな SQL `LIMIT` なしで `query_logs` を実行すると、HTTP ヘッダ、User-Agent、Auth JWT メタデータの巨大な JSON 配列が吐き出されます。
2. **`generate_typescript_types`**：60 テーブル規模の本番 Supabase プロジェクトでデータベース全体の `.d.ts` 型ファイルを返すと、数十キロバイトに及ぶ生成済み TypeScript インターフェースがチャット履歴へ直接注入され、以降の毎ターンで再送され続けます。
3. **`list_tables`（`verbose` + 広い `schemas`）と `run_notebook`**：フィルタなしの `list_tables` は `public`、`auth`、`storage` 全体にわたる列・制約定義をダンプし、`run_notebook` は 1 つの JSON ブロブ内に最大 50 セル分の出力を返すことがあります。

### 実践的な Supabase 肥大化対策チェックリスト
- **`--features` と `--read-only` でネイティブにドメインを絞る**：Postgres のクエリとドキュメント検索しか使わない場合は `--features database,docs --read-only` を渡し、Branching、Edge Functions、Notebooks を最初から登録しないようにします。
- **`query_logs` に必ず範囲制限を付ける**：狭い `iso_timestamp_start` / `iso_timestamp_end` ウィンドウと ClickHouse SQL 内の `LIMIT 20` を渡します。
- **`list_tables` は `schemas: ["public"]` でフィルタする**：RLS や認証トリガーをデバッグするのでない限り、`auth` や `storage` の内部スキーマをダンプしないようにします。
- **`16KB` 切り詰めまたは `Terse` で第2層を守る**：`hardfence mcp-diet` は `>16KB` の出力をページネーションヒント付きで切り詰め（全 `.d.ts` や ClickHouse 洪水からセッションを保護）、`Terse` は反復的な `query_logs` / `execute_sql` の行配列をロスなく圧縮します。

---

## Supabase スタック向け MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | Claude 専用 Supabase 作業で追加プロセス不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期 70%–97% 削減（`--shrinkfit` 2万文字超） | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | ローカル `stdio` と Supabase リモート HTTP MCP の両方に有効 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | 37 ツールへの BM25 検索 + TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | 「Supabase Ops」をフロントエンド作業空間から隔離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、表形式 JSON で 40%–80%+ | Python（`terse-mcp`）透過型 `stdio` プロキシ | `query_logs` と SQL 行に対する可逆 `__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | Supabase で **96.3%**（`10,500 → 387`）、5 サーバー構成で **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | `<0.2ms` BM25 折り畳み + `16KB` 上限 + `token-autopsy` |

### 設計上の率直なトレードオフ
- **Anthropic `defer_loading` / Tool Search** は Claude Code / Messages API 内でローカルミドルウェアなしに非コア Supabase ツールを遅延ロードできますが、Cursor、Codex CLI、Antigravity には共有できず、`query_logs` や `generate_typescript_types` の第2層ペイロードも制限しません。
- **Atlassian `mcp-compressor`** は `search_docs` や `run_notebook` の散文を綺麗に圧縮し、リモートの Streamable HTTP / OAuth にも対応するため（ローカル `stdio` ではなく Supabase のホスト型 HTTP MCP に接続する場合に便利）、汎用性が高い反面、コンパイル済み Rust / PyO3 依存を要し、オフラインのセッション課金診断は備えていません。
- **`mcpproxy-go`** はローカルおよび HTTP サーバー横断で BM25 遅延探索と Tool Poisoning Attack（TPA）隔離を組み合わせますが、個人開発のフルスタック構成では常駐 Go デーモンの管理が重めです。
- **MetaMCP** は Docker / Node.js 上で Supabase を専用の「Backend-DB」ワークスペースに隔離できるため UI 作業時のコストを `0` にできますが、そのワークスペース内ではターンごとの折り畳みと組み合わせない限り `37` ツールすべてが初回ロードされます。
- **Terse**（`terse-mcp`）は第2層（`query_logs` および `execute_sql` の行配列）を可逆的な `__terse_table__` エンコーディングで圧縮しますが、第1層の折り畳みプロキシ配下に置かない限り `10,500` トークンの `tools/list` スキーマは手つかずのまま残ります。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** は `37` 個の Supabase ツールすべてを外部依存ゼロ・AST 検証済み通信ゼロで `387` トークン/ターン（`96.3%` 削減）へ折り畳みます。**率直な制約事項**：現在の `hardfence` は `stdio` 専用であり（Web UI やホスト型 Supabase MCP エンドポイント向けのリモート Streamable HTTP / OAuth プロキシには非対応）、Python `3.11+` を必須とし、Terse 式の可逆構造シリアライズではなく `>16KB` のハード切り詰めレールを適用します。

---

## 60 秒セルフ監査と運用プレイブック

```bash
# 1. 有効な Supabase と併用 MCP スキーマをオフライン計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. ClickHouse の query_logs やスキーマ接頭辞がセッション課金を押し上げていないか確認
uvx hardfence autopsy --days 7
```

- **剪定と折り畳みを併用する**：`@supabase/mcp-server-supabase` に `--features database,docs`（または必要なサブセット）を渡しつつ `hardfence mcp-diet`（`387` tok/ターン）または `mcp-compressor` で折り畳むことで、残りのスキーマと `annotations` を最大 `96.3%` 削減できます。
- **`query_logs` と `generate_typescript_types` をガードする**：ログでは常に `iso_timestamp_start`/`end` + `LIMIT` を指定し、大きな結果セットには `mcp-diet` の `16KB` 上限（または `Terse`）を活用してください。

---

## よくある質問（FAQ）

### 1. `@supabase/mcp-server-supabase` はなぜ `postgres-mcp` の 8 倍にあたる 10,500 トークンも消費するのですか？
[PostgreSQL MCP](./postgresql.md)（`1,286` tok）が特化した `8` 個の DBA ツールだけを公開しているのに対し、Supabase は **7 つの運用ドメインにわたる `37` ツール** を公開しており、`1,414` トークンの `create_notebook` AST、`3,397` トークンの解説 docstring（`search_docs` の `562` トークン GraphQL チュートリアルなど）、および `1,319` トークン（`12.6%`）の MCP `annotations` を含むためです。

### 2. プロキシを導入せずに Supabase MCP のトークンを減らすことはできますか？
部分的には可能です。Supabase ネイティブの `--features` フラグ（例：`--features database,docs`）と `--read-only` を渡せば、Notebooks、Branching、Edge Functions といった未使用ドメインを除去できます。それでも残るツールの `annotations` と `search_docs` の負荷を完全に取り除くには、`hardfence mcp-diet`（`387` tok/ターン）または `defer_loading` との併用が有効です。

### 3. `mcp-diet` は Supabase のホスト型リモート MCP エンドポイントでも動作しますか？
`hardfence mcp-diet` は現在 `stdio` トランスポート（例：`npx -y @supabase/mcp-server-supabase`）のみに対応しています。ローカル `stdio` ではなくリモートの Streamable HTTP / OAuth エンドポイントへ接続する場合は、**Atlassian `mcp-compressor`** または **`mcpproxy-go`** を使用してください。

### 4. Supabase MCP における第2層最大のトークン罠は何ですか？
`iso_timestamp_start`/`end` と `LIMIT` を欠いた無制限の ClickHouse `query_logs` クエリ、および多テーブルの本番 DB 全体にわたる `.d.ts` ファイルを会話履歴へ直接ダンプしてしまう `generate_typescript_types` です。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP トークンベンチマーク](./postgresql.md)
- [Redis MCP トークンベンチマーク](./redis.md)
- [MongoDB MCP トークンベンチマーク](./mongodb.md)
