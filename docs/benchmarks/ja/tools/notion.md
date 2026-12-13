# Notion MCP トークンベンチマーク：`23,921` トークン、OpenAPI `inputSchema` 密度、最小化の限界

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [簡体字中国語](../../zh-CN/tools/notion.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

`@notionhq/notion-mcp-server` を Claude Code、Cursor、Codex CLI、Antigravity に接続すると、一見シンプルに見えます――登録されるのはわずか **24 ツール** だからです。ところがライブ `stdio` プローブで実測すると、1 ターン目だけで **23,921 tokens/ターン**、**ツールあたり平均 997 トークン** を消費します。さらに重要なことに、その重量の **93.8%** は冗長な説明文ではなく OpenAPI から自動生成された `inputSchema` ペイロード内部に存在するため、単純なスキーマ最小化ではほとんど削れず（**-7.9%**）、遅延探索による折り畳み（**-98.4%**）が不可欠となります。

---

## 計測元とベースライン指標

| 評価項目 | 実測値 | 補足説明 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | `mcp_probe.probe_server`：`NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **公開ツール数** | **24** | OpenAPI 由来の `API-*` エンドポイント群（`API-post-search`, `API-patch-page`, `API-query-data-source` など） |
| **生スキーマ消費量（第1層）** | **23,921 tok/ターン** | ツールあたり平均 **997 トークン**（ローカル KB 実測群の中でツール単体密度が最高） |
| **スキーマ最小化後** | **22,030 tok/ターン** | 最小化ではわずか **-7.9%**（`1,891` トークン）のみ削減 |
| **折り畳み後（`mcp-diet`）** | **387 tok/ターン** | 第1層を **98.4%** 削減（毎ターン `23,534` トークン節約） |
| **主な肥大化タグ** | `Deep schemas` | `23,921` トークン中 `22,445` トークンが `inputSchema` 内部に集中 |

---

## 第1層スキーマ診断：なぜ OpenAPI 自動生成スキーマは最小化を無力化するのか

[Obsidian MCP](../tools/obsidian.md)（30.7% が解説文）のような散文過多型の MCP サーバーとは異なり、`@notionhq/notion-mcp-server` の **トップレベル説明文は極めて小さく（24 ツール合計で `521` トークン）**、`annotations` も控えめ（`375` トークン）です。その代わり、**22,445 トークン（93.8%）** が Notion REST OpenAPI 仕様から直接生成された深いネスト構造の `inputSchema` グラフに閉じ込められています。

- **深い共用体とプロパティツリー**：スキーマは **ネスト深さ 10** に達し、Notion のブロック種別、リッチテキスト装飾フラグ、カラーパレット、複合フィルタ演算子（`and`/`or`）、Markdown パッチ共用体を網羅した **100 個の列挙定義（129 値）** を内包します。
- **最小化がぶつかる硬い壁**：docstring と空白を取り除いても、カタログ全体は `23,921` から **`22,030` トークン（-7.9%）** へしか下がりません。最小化後ですら、Notion の 24 ツールだけで新規ターンやサブエージェント起動のたびに 200k コンテキストウィンドウの 11% 超を占有します。対照的に、`mcp_discover` + `mcp_invoke` の背後に折り畳めば 1 ターン目のオーバーヘッドは **387 トークン/ターン（-98.4%）** へ落ちます。

### `@notionhq/notion-mcp-server` で最も重い上位 5 ツール

| ツール名 | 生トークン数 | 最小化後トークン数 | 最小化後も重いままの構造的理由 |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1,794** | 1,330 | Markdown 検索・置換とページ更新用の 20 プロパティを持つ深さ 5 共用体スキーマ |
| `API-post-search` | **1,459** | 1,047 | ワークスペース検索フィルタ、ソートオブジェクト共用体、ページネーションカーソル |
| `API-patch-page` | **1,215** | 1,075 | ネストされたページプロパティマップ、アイコン・カバー共用体、アーカイブフラグ |
| `API-post-page` | **1,114** | 994 | 親オブジェクト共用体（`page_id` / `database_id` / `data_source_id`）、プロパティ、子ブロック配列 |
| `API-query-data-source` | **1,051** | 1,029 | 複合データベースフィルタ AST（`and`/`or`/型述語）と複数キーソート |

`API-query-data-source` に注目してください。ほぼすべてのバイトが構造的な JSON Schema であるため、最小化してもわずか **22 トークン**（`1,051 → 1,029`）しか削れません。

---

## 第2層の応答肥大化リスク（`tools/call`）

Notion の REST レスポンスは複数ターンに及ぶセッションで極めて冗長になりやすく、第1層のコストに追い打ちをかけます。

1. **ブロックツリー JSON の肥大化（`API-get-block-children`, `API-retrieve-a-block`）**：段落、見出し、箇条書き、コールアウトの 1 つひとつに対して、ネストされた `rich_text[]` 配列、`annotations` オブジェクト、`parent` ポインタ、`created_by` / `last_edited_by` の UUID ブロックが返却されます。1,500 語程度の中規模な仕様書ページでも、生の Notion ブロック JSON は容易に `20KB–45KB` へ膨らみます。
2. **ワイドなデータベース行ダンプ（`API-query-data-source`）**：プロパティを絞らず 100 行のデータベースレコードを取得すると、すべての行について全列のプロパティ辞書（セレクト選択肢、リレーション ID 配列、日付オブジェクト、ユーザーオブジェクト）が吐き出されます。

**実践的な第2層対策**：
- ブロック UUID ではなく読めるページ本文だけが必要な場合は、常に `API-get-block-children` ではなく `API-retrieve-page-markdown` を優先します。
- `API-query-data-source` と `API-retrieve-a-page` では、必ず狭い `page_size` 上限と `filter_properties` を指定します。
- `mcp-diet` の `>16KB` 切り詰めレールを有効に保ちます（可逆性を保ったまま反復的な構造化データベースクエリを頻繁に回す場合は、上流に **Terse** を重ねます）。

---

## MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | ローカルプロキシ不要、ネイティブなキャッシュ統合 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期スキーマを 70–97% 削減 | Rust コア、Python / TS / Rust パッケージ + CLI | 圧縮率調整 + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go ローカルプロキシデーモン + Web UI | Tool Poisoning Attack（TPA）隔離と承認ゲート |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Docker / Node.js ゲートウェイ + バックエンド DB + Web GUI | プロジェクトごとの視覚的ワークスペース境界 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | 冗長 JSON 出力を 40–80%+ 削減 | Python `terse-mcp` 透過型 `stdio` プロキシ | Notion 行・ブロック配列に対する可逆 `__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | Notion で **98.4%**（`23,921 → 387` tok/ターン） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0 | 依存ゼロ `<0.2ms` BM25 折り畳み + `token-autopsy` 解析 |

### Notion MCP 導入時のトレードオフ

- **Anthropic Tool Search（`defer_loading`）**：Claude 専用パイプラインに最適で、ローカルラッパーなしに Notion の `23,921` トークンのコールドスタート税をほぼ排除できます。ただし Cursor や Codex CLI では使えず、`API-get-block-children` のペイロードも縮小しません。
- **Atlassian `mcp-compressor`**：堅実なクロスプラットフォームプロキシです。Notion の説明文はもともと `521` トークンしかないため、説明文だけの最小化ではなく最大レベルの折り畳み設定を使ってください。リモートの HTTP/OAuth サーバーも併用する場合に便利です。
- **`mcpproxy-go`**：Notion をコミュニティ製 MCP と並べて動かし、単一の Go デーモン内で BM25 遅延ロードと TPA セキュリティ隔離を両立したい場合に有力な選択肢です。
- **MetaMCP**：Notion を「Docs & PM」ワークスペースへ隔離してコーディングセッションを軽く保てますが、そのワークスペース内では遅延探索と併用しない限り `23,921` トークンすべてがロードされます。
- **Terse**：Notion のブロックやデータベース応答は呼び出しごとに同じキー（`rich_text`, `annotations`, `plain_text`, `type`）を何十回も繰り返すため、**Terse** は第2層の相棒として非常に優秀です。ただし `23,921` トークンの第1層スキーマには一切手を加えないため、単独利用は避けてください。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：24 個すべての `API-*` ツールを外部依存ゼロで **387 トークン/ターン（-98.4%）** へ折り畳みます。**率直な制約事項**：現在の `hardfence` は `stdio` 専用であり（Web UI やリモート HTTP/OAuth プロキシ非対応）、**Python 3.11+** を必須とし、Terse 式の可逆構造シリアライズではなくページネーションヒント付きのハードな **`>16KB`** 応答上限を適用します。

---

## 60 秒 CLI セルフ監査とプレイブック

ご自身のクライアント設定における Notion のライブトークン消費量を確認します（読み取り専用、ネットワーク通信ゼロ）：

```bash
# 1. Notion と併用 MCP の第1層消費量をオフライン検証
uvx hardfence mcp-audit
```

過去のセッションログから、請求の主因が 1 ターン目のスキーマ書き込みか `API-get-block-children` / `API-query-data-source` のレスポンスかを切り分けます：

```bash
# 2. 過去 7 日間の履歴を監査
uvx hardfence autopsy --days 7
```

1. **第1層の即時対策**：`@notionhq/notion-mcp-server` を `mcp-diet`（`387` tok/ターン）、`mcp-compressor`、`mcpproxy-go`、または Claude `defer_loading` でラップします。
2. **第2層の衛生管理**：読み取りの既定を `API-retrieve-page-markdown` にし、データベースクエリでは `page_size` + `filter_properties` を渡し、大規模で可逆性が必須の行セットを引く場合は **Terse** を重ねます。

---

## よくある質問（FAQ）

### 1. なぜ Notion MCP は 24 ツールしかないのに 23,921 トークンも消費するのですか？
`@notionhq/notion-mcp-server` が Notion の OpenAPI 仕様から `API-*` スキーマを直接自動生成しており、10 階層のネストされたプロパティフィルタ、リッチテキストオブジェクト、**100 個の列挙ブロック** を `inputSchema` に埋め込んでいるためです。その結果、ツールあたりの平均重量が **997 トークン** に跳ね上がっています。

### 2. なぜスキーマ圧縮・最小化で Notion MCP があまり減らなかったのですか？
Notion のフットプリントの **93.8%（`22,445` トークン）** が長い散文 docstring（合計 `521` トークン）ではなく構造的な `inputSchema` フィールドとネスト共用体で構成されているためです。空白と説明文を削っても **-7.9%**（`23,921 → 22,030`）しか減らず、遅延ツール折り畳みだけが **98.4%** 削減して **387 トークン/ターン** にできます。

### 3. `API-get-block-children` ではなく `API-retrieve-page-markdown` を使うべきですか？
ページ内容を読む目的ならはい、その通りです。`API-get-block-children` はブロックごとの冗長な JSON（UUID、`rich_text[]`、`annotations`、ユーザー参照）を返して第2層の会話再送コストを膨張させます。個々のブロックを編集するためにブロック ID が必要な場合を除き、Markdown 取得のほうがコンパクトです。

### 4. Notion MCP で `hardfence mcp-diet` と `Terse` を併用できますか？
はい、併用できます。第1層の折り畳み（`mcp-diet` / `mcp-compressor` / `defer_loading`）が `23,921` トークンの初期スキーマ税を取り除き、第2層では `Terse` が `16KB` の切り詰め上限に達する前に反復的な `API-query-data-source` やブロックリストの JSON ペイロードを可逆圧縮します。

---

## 関連ベンチマークとナビゲーション

- **総合一覧表：** [50 MCP ツール実測トークンベンチマーク](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較：** [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- **関連ナレッジ・SaaS ベンチマーク：** [Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **ディレクトリ：** [日本語ベンチマーク一覧](../index.md)
