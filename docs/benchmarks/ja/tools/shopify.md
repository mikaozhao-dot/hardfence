# Shopify Dev MCP（`@shopify/dev-mcp@1.19.6`）トークンベンチマーク：5 ツールで毎ターン 7,459 トークンを消費する構造と `learn_shopify_api` が請求額の 56.4% を占める理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [簡体字中国語](../../zh-CN/tools/shopify.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

多くの開発者は、トークン肥大化は 50〜150 ツールを搭載したエンタープライズ向け MCP サーバーだけで起きると思い込んでいます。しかし `@shopify/dev-mcp@1.19.6` は **わずか 5 ツール** でその思い込みを覆します。**実機ワークステーション実測** において、これら 5 ツールは **毎ターン 7,459 トークン**（**1 ツールあたり平均 1,492 トークン**——**カテゴリ 4 全体で最高の単一ツール密度**）を注入します。

このサーバーを `hardfence mcp-diet` で折りたたむと 1 ターン目のスキーマ負荷は `7,459` から **387 トークン/ターン**（**-94.8%**）へと劇的に縮小します。さらに、`minify_tool_schema()` によるスキーマ最小化だけでも **76.4%**（`1,764` トークン）削減されます。なぜなら、ペイロード全体の実に 3 分の 2 近くがツール説明文に詰め込まれたプロンプトエンジニアリング用の長文だからです。

---

## データソースと定量サマリー

| 評価項目 | 実測値 | 根拠・計測手法 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | `mcp_probe.probe_server` による実機 `stdio` `tools/list` キャプチャ |
| **実測対象** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js`（`@shopify/dev-mcp@1.19.6`） | 確定式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出 |
| **公開ツール数** | `5` | `learn_shopify_api`、`validate`、`feedback`、`validate_theme`、`search_docs_chunks` |
| **生スキーマトークン（初期）** | `7,459` tok/ターン | トップレベル `description` `4,808`（64.5%）+ `inputSchema` `2,475` + `execution` キー |
| **1 ツールあたり平均トークン** | `1,492` tok | カテゴリ 4（オフィス・SaaS）全 16 サーバー中で最大の平均値 |
| **最小化後のスキーマトークン** | `1,764` tok/ターン | 冗長なマニュアル記述の除去で **-76.4%**（`learn_shopify_api`: `4,209 → 326`） |
| **折りたたみ後トークン（`mcp-diet`）** | **`387`** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネルにより **94.8% 削減** |
| **主な肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | `13,488` 文字の導入マニュアル + 重複した `22`/`23` 値 `api` enum |

---

## なぜ 5 つの Shopify ツールが初期 7,459 トークンを消費するのか（第 1 層分析）

`@shopify/dev-mcp@1.19.6` は典型的な **「スキーマ内プロンプトマニュアル埋め込み」** アンチパターンを示しています。簡潔なツール契約ではなく、`tools/list` ペイロードを常時読み込みのシステムプロンプトとして扱っています。

1. **1 つの巨大なオンボーディングマニュアル（`learn_shopify_api` = `4,209` トークン = サーバー全体の 56.4%）：** `@shopify/dev-mcp` の全体フットプリントの半分以上が単一ツールに集中しています。`learn_shopify_api` には **13,488 文字（`3,694` トークン）のトップレベル `description`** が埋め込まれており、必須ワークフロールール（`🚨 MANDATORY FIRST STEP`）、API 選択チェックリスト、そして **22 値の `api` enum**（`flow`、`use-shopify-cli`、`ucp`、`admin`、`shopifyql`、`storefront-graphql`、`partner`、`customer` など）がぎっしり詰め込まれています。実際のパラメータスキーマ自体は比較的コンパクトなため、スキーマ最小化により `learn_shopify_api` は `4,209` から **`326` トークン（-92.3%）** へと激減します。
2. **検証ツール間でのマルチ API enum 重複（`validate` と `feedback`）：** `validate`（`1,167` トークン、ネスト深度 `7`）は **23 値の `api` enum** と 8 値の `fileType` enum を重複定義しており、`feedback`（`1,006` トークン）は `1,866` 文字の機能スコアカード指示文と合計 19 値の 5 つの enum を追加しています。
3. **トップレベル散文の圧倒的比率（64.5%）+ `execution` メタデータ：** 5 ツール合計でトップレベル `description` が `4,808` / `7,459` トークン（`64.5%`）を占め、これに `10` 個の enum（計 77 値）と MCP `execution` キーが付随しています。

### `@shopify/dev-mcp@1.19.6` 全 5 ツールのトークン重量ランキング

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4,209` | `326` | `13,488` 文字の必須ワークフローマニュアル（`3,694` tok）+ 22 値 `api` enum |
| `validate` | `1,167` | `555` | ネスト深度 `7` + 重複した 23 値 `api` enum + 8 値 `fileType` enum |
| `feedback` | `1,006` | `417` | `1,866` 文字の機能スコアカード指示文 + 5 enum（19 値） |
| `validate_theme` | `624` | `241` | テーマ Liquid/JSON 検証手順 + ネストされたファイル検証スキーマ |
| `search_docs_chunks` | `453` | `225` | チャンク検索ガイド + `conversationId` / `max_num_results` パラメータ |

単体の 1 ターン目リクエストで `7,459` トークンなら許容範囲に思えるかもしれませんが、EC 開発ワークスペースでは `@shopify/dev-mcp` だけを単独マウントすることは稀です。[Stripe MCP](../tools/stripe.md)（`6,357` tok）、[WordPress MCP](../tools/wordpress.md)（`10,384` tok）、[n8n MCP](../tools/n8n.md)（`13,530` tok）と同時マウントするのが一般的であり、ローカルの Shopify CLI 開発サーバービルド中に 5 分間のプロンプトキャッシュ TTL が切れるたびに、キャッシュなしのプレフィックス再課金がフルで発生します。

---

## 第 2 層のコストリスク：ドキュメントチャンクと検証診断出力

エージェントが Shopify Dev ツールを呼び出し始めると、**第 2 層（`tools/call` ペイロード増加）** は次の 2 つのワークフローから発生します。

- **スコープ未指定の `learn_shopify_api` と `search_docs_chunks` 応答：** `learn_shopify_api` を呼ぶと広範な GraphQL Admin/Storefront API 仕様や Liquid リファレンス、導入抜粋が返却されます。また、`search_docs_chunks` を大きな `max_num_results` で呼ぶと、複数の長大な Markdown ドキュメントチャンクがメッセージ履歴へ注入され、以降のコード編集ターンすべてで再送され続けます。
- **複数ファイルに対する `validate` と `validate_theme` の診断ダンプ：** 大規模なテーマディレクトリや複数オペレーションの GraphQL ドキュメントを渡すと、ファイル単位の冗長な警告配列とスキーマ不一致トレースが出力されます。

### Shopify Dev MCP の実践的な第 2 層対策

1. **呼び出し間で `conversationId` を保持する：** 対象の `api`（`admin`、`storefront-graphql`、`shopifyql` 等）ごとに `learn_shopify_api` を 1 回だけ呼び出し、毎回 API 導入ガイドを再取得するのではなく返却された `conversationId` を引き継ぎます。
2. **`search_docs_chunks` を `max_num_results: 3`〜`5` に制限する：** 一度に 10 チャンク以上をコンテキストへ引き込む広範なクエリを避けます。
3. **変更対象ファイルに限定して検証する：** `validate_theme` と `validate` には変更した `.liquid` / `.graphql` ファイルだけを渡し、肥大化した診断出力がコンテキストを埋め尽くすのを防ぐため `hardfence` の `>16KB` 切り詰めガード（または構造化 JSON 検証レポートを大量に扱う場合は **Terse**）を活用します。

---

## Shopify Dev ワークフロー向け MCP トークン削減ツール 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Claude API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | Claude Code 専用の Shopify テーマ・アプリ開発でローカルミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70%〜97%** 削減 | Rust コア、Python / TS / Rust CLI | 段階的圧縮レベル + `--shrinkfit`（>20k 文字）応答トリミング |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | Shopify とコミュニティ MCP 併用時の BM25 遅延検出 + TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + Web GUI | `"Shopify Storefront"` プロジェクトを無関係なバックエンド/運用 MCP から分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON を **40%〜80%+** 削減（GitHub API で 59.1%） | Python `terse-mcp` 透過プロキシ | 大規模な反復 JSON 検証出力を圧縮（単体では `7,459` の第 1 層税は削減不可） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Shopify で **94.8%**（`7,459 → 387`）、5 サーバー基準（`193` ツール、`99,331 → 387`）で **99.6%** | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | 依存ゼロのオフライン BM25 プロキシ（`mcp-diet`）+ `token-autopsy` 履歴監査・`>16KB` 上限 |

### Shopify における `hardfence` の率直なアーキテクチャ上のトレードオフ

- **`learn_shopify_api` 呼び出し前に `mcp_discover` が必要：** `@shopify/dev-mcp` は `learn_shopify_api` 内の `13,488` 文字マニュアルに大きく依存しているため、`mcp-diet` で折りたたむとエージェントが `mcp_discover` を呼ぶまでその指示文は隠されます。これにより Shopify 以外の全ターンおよびコールドスタートで **94.8%**（`7,459 → 387` トークン/ターン）を節約できる一方、実際に Shopify API 参照を始める際に軽微な検出ターンが 1 回入ります。
- **Web GUI、HTTP プロキシ、可逆 JSON シリアライザは非搭載：** `hardfence mcp-diet` は `stdio` 専用かつ Python `3.11+` 必須であり、Web UI やリモート HTTP トランスポートは持たず、**Terse** のような可逆 JSON シリアライズではなく `>16KB` 応答のハード切り詰めを行います。

---

## 60 秒セルフ監査と設定プレイブック

```bash
# 1. 併用中の他 MCP と合わせた Shopify の正確な 1 ターン目重量を確認（オフライン）
uvx hardfence mcp-audit

# 2. 直近 7 日間のログから第 1 層スキーマとドキュメントチャンクの消費比率を監査
uvx hardfence autopsy --days 7
```

- **Shopify + Stripe + CMS ツールの併用：** `@shopify/dev-mcp`（`7,459` tok）、[Stripe MCP](../tools/stripe.md)（`6,357` tok）、[WordPress MCP](../tools/wordpress.md)（`10,384` tok）を `hardfence mcp-diet`（または **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**）配下にまとめることで、合計 `24,200` トークンのコマース構成が **387 トークン/ターン** に縮小します。

---

## よくある質問（FAQ）

### 1. `@shopify/dev-mcp` のようなわずか 5 ツールの MCP サーバーがなぜ 7,459 トークンも消費するのですか？
サーバーの `tools/list` ペイロードの **64.5%**（`4,808` トークン）が指示文の散文であるためです。特に `learn_shopify_api`（`4,209` トークン）が `13,488` 文字のオンボーディングマニュアルと 22 値 `api` enum をツール定義内に直接埋め込んでいます。

### 2. OpenAPI サーバーではあまり効かない最小化が、`@shopify/dev-mcp` ではなぜ 76.4% も削減できるのですか？
`minify_tool_schema()` は構造的なパラメータ型と名前を保持したまま、冗長な解説チュートリアルや重複したプロパティ説明を削除します。散文を取り除くと `learn_shopify_api` が `4,209` から `326` トークン（-92.3%）へ縮小するため `@shopify/dev-mcp` は大きく圧縮され、`mcp-diet` で折りたためば初期コスト全体が `387` トークン/ターン（**-94.8%**）まで下がります。

### 3. `learn_shopify_api` の指示文を `mcp-diet` で隠すと、Shopify コード生成が壊れませんか？
いいえ。エージェントが Shopify API 向けに `mcp_discover` を実行した瞬間に、最小化されたスキーマがオンデマンドで取得されます。その一方で、Shopify API を実際に参照しないサブエージェントやチャットターン、コーディングセッションでは `7,459` トークンの初期税を一切支払わずに済みます。

### 4. Shopify Dev MCP には `hardfence` と `Terse` のどちらを使うべきですか？
まずは第 1 層の折りたたみ（`hardfence mcp-diet`、`mcp-compressor`、または Anthropic `defer_loading`）から始めてください。**5 ツールで初期 7,459 トークン** という問題は圧倒的に第 1 層のスキーマ散文に起因するためです。第 2 層の `validate` 呼び出しが巨大な構造化 JSON 診断配列を頻繁に返す場合にのみ **Terse** を追加してください。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリのベンチマーク：[Stripe MCP](../tools/stripe.md) | [WordPress MCP](../tools/wordpress.md) | [n8n MCP](../tools/n8n.md) | [Notion MCP](../tools/notion.md)
