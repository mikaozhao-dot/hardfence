# MongoDB MCP（`mongodb-js/mongodb-mcp-server`）トークン消費ベンチマークと最適化ガイド

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [簡体字中国語](../../zh-CN/tools/mongodb.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

カテゴリ 3 でベンチマークした全 7 つのデータベース MCP サーバーの中でも、公式の [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)（`mongodb-mcp-server@3.5.0`）は別格の重量級です。フルカタログでは **49 ツール** を登録し、**1 ターンあたり `34,827` raw tokens** を消費します。ツールあたりの平均は **`711` トークン** に達し、[PostgreSQL MCP](./postgresql.md)（`161` tok/ツール）や [Redis MCP](./redis.md)（`154` tok/ツール）の **4 倍以上**、[BigQuery MCP](./bigquery.md) サーバー全体（`1,964` tok）の実に **18 倍近く** に相当します。

`@modelcontextprotocol/server` によってシリアライズされた生の JSON Schema を検証すると、単純な docstring 削減だけではほとんど歯が立たない理由が分かります。**サーバー全体の `91.0%`（`34,827` トークン中 `31,700` トークン）が `description` ではなく `inputSchema` の内部に存在する**ためです。`minify_tool_schema()` を実行した後でさえ MongoDB は **`16,233` トークン/ターン** を維持しており、多くのマルチサーバー構成全体よりも重くなります。`hardfence mcp-diet` による完全な第1層遅延探索を適用して初めて、カタログ全体を **`387` トークン/ターン（`98.9%` 削減）** へ折り畳むことができます。

---

## ベンチマーク概要とデータソース境界

| 指標項目 | 実測 / 抽出値 | 補足説明 |
| :--- | :--- | :--- |
| **対象サーバー** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | `npm mongodb-mcp-server@3.5.0` の `McpServer.listTools()` 経由による全量 `AllTools` カタログ |
| **データソース** | **公開リポジトリスキーマ抽出** | [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)（コミット `e4e0374936e6a3f087a88993513828a758cb71f4`）から抽出 |
| **公開ツール数** | **49** *(Atlas 認証情報なし時はコア 27 ツール)* | MongoDB コア + Atlas + Atlas Local + Assistant の全構成（`49` は Cursor の `40` ツール上限を超過） |
| **生の `tools/list` 消費量** | **34,827 tok/ターン** | `description` `2,228` tok + **`inputSchema` `31,700` tok（91.0%）**（ツールあたり平均 `711` tok） |
| **スキーマ最小化後** | **16,233 tok/ターン** | `minify_tool_schema()` で `-53.4%` となるものの、`oneOf`/`anyOf` AST により依然 `16k` 超 |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **98.9% 削減**（`mcp_discover` + `mcp_invoke` の固定マイクロカーネル） |
| **肥大化分類タグ** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 単一ツール `atlas-streams-build` のみで `5,495` トークンを消費 |

ランタイム設定に関する補足として、Atlas API 認証情報を指定しない場合、`mongodb-mcp-server` はデフォルトで `27` 個のコア MongoDB ツールを登録します。Atlas、Atlas Local、Assistant のフルツールセットを有効にすると `49` ツール（`34,827` トークン）となり、Cursor の 40 ツール上限を突破します。

---

## 第1層の内訳：89 プロパティの Streams 巨大ツールと深いクエリ AST

`mongodb-mcp-server` では、わずか上位 6 ツールだけでカタログ全体の **64% 以上（`34,827` トークン中 `22,313` トークン）** を占めています。

| ツール名 | 生トークン数 | 最小化後トークン数 | 説明 / `inputSchema` 内訳 | 構造的な肥大化要因 |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5,495** | 2,180 | 説明 `197` / `inputSchema` `5,279` | **89 個のネストされたプロパティ**、**15 個の列挙型（62 値）**、5 つの `anyOf` マルチクラウド接続スキーマ（Kafka, Cluster, S3, Https, AWSKinesisDataStreams, Databricks OAuth） |
| `export` | **3,590** | 954 | 説明 `19` / `inputSchema` `3,556` | `exportTarget` の `oneOf` に完全な `find` + `aggregate` パイプライン + `$vectorSearch` AST を埋め込み（JSON ネスト深さ `21`、論理深さ `11`） |
| `explain` | **3,578** | 1,017 | 説明 `56` / `inputSchema` `3,507` | `method` の `oneOf` に完全な `find` + `aggregate` + `count` + `$vectorSearch` AST を埋め込み（`35` プロパティ、JSON 深さ `21`） |
| `atlas-streams-manage` | **3,440** | 1,820 | 説明 `107` / `inputSchema` `3,314` | **79 プロパティ**、**11 個の列挙型（45 値）**、ライフサイクル・自動スケール・チェックポイント・DLQ 用の 5 つの `anyOf` ブロック |
| `create-index` | **3,311** | 941 | 説明 `9` / `inputSchema` `3,285` | **27 プロパティ**、`4` 列挙型（`11` 値）、従来型 vs Atlas Search / Vector Search インデックス定義用の `oneOf` 分岐（深さ `14`） |
| `aggregate` | **2,899** | 595 | 説明 `13` / `inputSchema` `2,869` | `22` プロパティ、完全な `$vectorSearch` + `$search` ステージ共用体（深さ `14`） |

これらの数値からは、本番運用に直結する 3 つの重要な事実が読み取れます。
1. **`34,827` トークン規模ではプロンプトキャッシュが非常に壊れやすい**：例えば [PostgreSQL MCP](./postgresql.md)、[Redis MCP](./redis.md)、GitHub といった標準的な開発スタックと並べてマウントした場合、5 分 TTL の失効、サブエージェントの起動、MCP の再接続が起きるたびに巨大なキャッシュミスが発生します。さらに `49` ツール構成ではアテンションの希薄化により、`aggregate` や `create-index` のパラメータハルシネーションが格段に起こりやすくなります。
2. **最小化だけでは MongoDB を救えない**：冗長な説明文をすべて削ぎ落としても（最小化後 `16,233` トークン）、MongoDB の `oneOf`/`anyOf` による Zod-to-JSON-Schema 共用体は、5 サーバー構成の動画ワークステーション基準全体（`193` ツール = `99,331` → `387` tok/ターン、`99.6%` 削減）の半分近い重さを残します。ターンごとの遅延折り畳みが必須です。
3. **折り畳み前のツール剪定も有効**：Atlas Streams や Atlas クラスター構築をまったく使わない場合、それらのツールセットを無効化すれば `49` ツールからコア `27` ツールへ絞り込んだうえで、残る `find`/`aggregate`/`explain` の AST を `387` トークンへ折り畳めます。

---

## 第2層の内訳：未射影の BSON ドキュメントと `explain` ツリー

MongoDB のスキーマレスな柔軟性は、複数スキーマに `responseBytesLimit` が備わっていてもなお、危険な **第2層（`tools/call`）** の罠を生み出します。

1. **射影なしの `find` および `aggregate` ドキュメント**：本番 MongoDB ドキュメントには埋め込み配列、監査ログ、Stripe Webhook、ベクトル埋め込みなどが含まれることが多く、明示的な `projection` と厳しい `limit` を渡さずに `find` を呼ぶと、一致レコードごとに数キロバイトの EJSON ドキュメントが返却されます。
2. **多態コレクションに対する `collection-schema` の大サンプル抽出**：スキーマが多様なコレクションに対して大きな `sampleSize` で `collection-schema` を実行すると、多数の任意サブフィールドにまたがる肥大化した型ツリーが生成されます。
3. **詳細実行統計付きの `explain`**：`explain` に `allPlansExecution` の詳細度を指定すると、採用されたプランだけでなく却下された全候補プランのツリー、インデックス境界、実行ステージ統計まで丸ごと返却されます。
4. **意図しない `export` ペイロード**：クエリのエクスポート結果をファイルや `responseBytesLimit` で制限せずモデルコンテキスト経由で流し込むと、たちまち `16KB–50KB` を突破します。

### 実践的な MongoDB 肥大化対策チェックリスト
- **常に `projection`、`limit`、`responseBytesLimit` を指定する**：`find` と `aggregate`（`$project`, `$limit`）は必要なフィールドだけに厳格に絞ります。
- **`collection-schema` の `sampleSize` を小さく保つ**：まず `10–25` 件だけサンプリングし、構造を把握してから必要に応じて広げます。
- **`explain` の既定値は `queryPlanner` または `executionStats` にする**：`allPlansExecution` はインデックス選択のリグレッション調査時に限定します。
- **第2層の保護機構を活用する**：上限のハードガードとして `hardfence mcp-diet` の `>16KB` 切り詰めレールを有効に保ち、均質な BSON ドキュメント配列を反復取得する場合は `Terse` を重ねてロスなく圧縮します。

---

## MongoDB スタック向け MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | Claude 専用環境でローカルプロキシ不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期 70%–97% 削減（`--shrinkfit` 2万文字超） | Rust コア、Python / TS / Rust + CLI（`stdio`, HTTP, OAuth） | 深い Zod `inputSchema` の隠蔽 + リモート HTTP/OAuth 対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | 40/128 ツール上限回避 + TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + バックエンド DB + Web GUI | 34k トークンの MongoDB を非 DB 作業空間から分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | GitHub JSON で 59.1%、JSON 配列で 40%–80%+ | Python（`terse-mcp`）透過型 `stdio` プロキシ | 反復的な BSON/EJSON 配列を可逆で重複排除 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | MongoDB で **98.9%**（`34,827 → 387`）、5 サーバー構成で **99.6%**（`99,331 → 387`） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0、通信 0 | `<0.2ms` BM25 折り畳み + `16KB` 切り詰め + `token-autopsy` |

### 設計上の率直なトレードオフ
- **Anthropic `defer_loading` / Tool Search** は Claude Code と Anthropic API 内で追加ローカルプロセスなしに MongoDB の `49` スキーマを遅延ロードできますが、Cursor、Codex CLI、Antigravity には引き継げず、射影なしの `find`/`aggregate` 出力も圧縮しません。
- **Atlassian `mcp-compressor`** は `stdio` と Streamable HTTP / OAuth の両方で、`mongodb-mcp-server` が持つ `31,700` トークンの `inputSchema` の壁を `get_tool_schema` + `invoke_tool` の背後に折り畳めます。ただしコンパイル済み Rust / PyO3 / napi-rs 依存を伴い、オフラインのセッション課金診断は持ちません。
- **`mcpproxy-go`** は BM25 を使って全 `49` ツールを索引化し、Cursor の 40 ツール上限回避と TPA セキュリティ隔離を提供しますが、常駐 Go デーモンと Web UI の管理が必要です。
- **MetaMCP** は MongoDB を Docker / Node.js 上の専用「NoSQL-Ops」ワークスペースへ隔離して日常の開発セッションでの負担を `0` トークンにできますが、その「NoSQL-Ops」ワークスペース内ではターンごとの折り畳みと併用しない限り `34,827` トークンすべてが初期ロードされます。
- **Terse**（`terse-mcp`）は `find` や `aggregate` が均質な MongoDB ドキュメント配列を返す第2層（`__terse_table__`）で非常に強力ですが、第1層の折り畳みプロキシの配下に置かない限り `34,827` トークンの初回スキーマ税自体は下げられません。
- **`hardfence`（`mcp-diet` + `token-autopsy`）** は `mongodb-mcp-server` を外部依存ゼロ・AST 検証済み通信ゼロで `34,827` から `387` トークン/ターン（`98.9%` 削減）へ引き下げます。**率直な制約事項**：現在の `hardfence` は `stdio` 専用であり（Web UI やリモート Streamable HTTP / OAuth プロキシ非対応）、Python `3.11+` を必須とし、Terse 式の可逆構造シリアライズではなく `>16KB` のハード切り詰め上限を適用します。

---

## 60 秒セルフ監査と運用プレイブック

```bash
# 1. MongoDB が 27 ツールのコアモードか 49 ツールの Atlas フルモードかをオフライン確認
uvx hardfence mcp-audit

# 2. 過去セッションのプロンプトキャッシュミスと第2層 BSON ペイロード急騰を確認
uvx hardfence autopsy --days 7
```

- **第1層の折り畳みは必須**：`34,827` トークン（`49` ツール）を `.mcp.json` に生で放置せず、`hardfence mcp-diet`（`387` tok/ターン）、`mcp-compressor`、`mcpproxy-go`、または Claude `defer_loading` で必ず折り畳んでください。
- **不要な Atlas ツールセットの無効化と射影の徹底**：使わない Atlas Streams は無効化し、すべての `find`/`aggregate` 呼び出しに `projection` + `limit` + `responseBytesLimit` を組み込んでください。

---

## よくある質問（FAQ）

### 1. なぜ `mongodb-mcp-server` は 34,827 トークンもあり、PostgreSQL や Redis よりはるかに大きいのですか？
[PostgreSQL MCP](./postgresql.md)（`1,286` tok）や主に docstring が重い [Redis MCP](./redis.md)（`8,328` tok）とは異なり、`mongodb-mcp-server` は **`31,700` トークン（91.0%）を深くネストされた `inputSchema` AST に詰め込んでいる** ためです。`atlas-streams-build` 単体で `89` プロパティと `15` 列挙型にわたる `5,495` トークンを使い、`export`（`3,590` tok）と `explain`（`3,578` tok）は `oneOf` 分岐内に完全な `find`/`aggregate`/`$vectorSearch` 共用体を埋め込んでいます。

### 2. スキーマ最小化だけで MongoDB MCP のトークン肥大化は解消できますか？
いいえ。`minify_tool_schema()` で空白と説明文を削ぎ落とした後でも MongoDB は **`16,233` トークン/ターン**（`49` ツール）を消費しており、依然として Cursor の 40 ツール上限を超え、`hardfence mcp-diet` の折り畳み後 `387` トークンと比べて約 42 倍もの負荷が残ります。

### 3. `mongodb-mcp-server` は常に 49 ツールを公開するのですか？
`49` ツール（`34,827` トークン）は Atlas、Atlas Local、Assistant モジュールを含むフル `AllTools` カタログです。Atlas API 認証情報を省略した場合、デフォルトでは `27` 個のコア MongoDB ツールが登録されますが、それでも重い `export`、`explain`、`create-index`、`aggregate` のスキーマを含むため折り畳みの恩恵は非常に大きいです。

### 4. `find` と `aggregate` がコンテキストウィンドウを溢れさせるのを防ぐにはどうすればよいですか？
クエリでは常に `projection`（または `$project`）、`limit`、`responseBytesLimit` を明示し、`hardfence mcp-diet` の `16KB` 切り詰めレールを有効にしてください。大規模で均質なドキュメント配列をロスなく圧縮する必要がある場合は、`Terse` を併用するのが効果的です。

---

## 関連ベンチマーク
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP トークンベンチマーク](./postgresql.md)
- [Redis MCP トークンベンチマーク](./redis.md)
- [Supabase MCP トークンベンチマーク](./supabase.md)
