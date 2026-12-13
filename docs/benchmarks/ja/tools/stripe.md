# Stripe MCP（`@stripe/mcp@0.2.5`）トークンベンチマーク：22 の決済ツールが毎ターン 6,357 トークンを消費する理由と 93.9% 削減の方法

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [簡体字中国語](../../zh-CN/tools/stripe.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

Model Context Protocol（MCP）を介して AI コーディングエージェントや請求運用エージェントを Stripe に直接接続すると、顧客検索、請求書確認、サブスクリプション更新、不審請求（Dispute）対応を即座に実行できるようになりますが、1 ターン目のプロンプト重量を確認すると事情が変わります。`@stripe/mcp@0.2.5 --tools=all` に対する **実機ワークステーション実測** では、ユーザーが最初のプロンプトを送る前に **22 ツール** が **毎ターン 6,357 トークン**（**1 ツールあたり平均 289 トークン**）を注入します。これを `hardfence mcp-diet` で折りたたむと、初期フットプリントは **387 トークン/ターン**（**-93.9%**）まで低下します。

重要な点として、`@stripe/mcp@0.2.5` は `@stripe/mcp` 系列における **最後のローカル `stdio` 版リリース** でもあります。`@stripe/mcp@0.3.x` 以降、Stripe はツール定義をホスト型リモートエンドポイント（`https://mcp.stripe.com`）のサーバー側へ移行したため、トランスポート方式と導入可能な最適化プロキシの選択肢が変化しています。

---

## データソースと定量サマリー

| 評価項目 | 実測値 | 根拠・計測手法 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | `mcp_probe.probe_server` による実機 `stdio` `tools/list` キャプチャ |
| **実測コマンド** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | 確定式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出 |
| **公開ツール数** | `22` | 最終ローカル `stdio` ビルド（`0.2.5`）の `--tools=all` 全カタログ |
| **生スキーマトークン（初期）** | `6,357` tok/ターン | トップレベル `description` `1,796` + `inputSchema` `2,970` + `annotations`/`execution` `1,591` |
| **1 ツールあたり平均トークン** | `289` tok | 引数説明の二重記述とメタデータにより一般的な軽量 API より高め |
| **最小化後のスキーマトークン** | `3,031` tok/ターン | `minify_tool_schema()` による説明・メタデータ除去のみで **-52.3%** |
| **折りたたみ後トークン（`mcp-diet`）** | **`387`** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネルにより **93.9% 削減** |
| **主な肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 引数ごとの docstring 重複記述 + 全ツールへの `annotations` & `execution` 付与 |

---

## なぜ Stripe MCP は初期 6,357 トークンを消費するのか（第 1 層分析）

100 以上のエンドポイントをそのまま出力する OpenAPI 自動生成ラッパーとは異なり、`@stripe/mcp@0.2.5` が登録するのは厳選された `22` 個の決済・ドキュメントツールだけです。それにもかかわらず生スキーマが `6,357` トークン（`289` tok/ツール）に達する理由は、次の 3 つの第 1 層メカニズムにあります。

1. **引数ごとの docstring 二重記述（トップレベル `description` で `1,796` トークン）：** Stripe の TypeScript ツール定義は、ツールのトップレベル `description` 内にパラメータを箇条書きの散文で列挙したうえで（`It takes several arguments:` に続く引数リスト）、まったく同じ説明を `inputSchema.properties[*].description` 内でも繰り返しています。`create_coupon` ではトップレベルの散文が 665 文字、プロパティ説明が 643 文字を占め、`update_subscription` ではトップレベル説明だけで 885 文字に達しています。
2. **`description` と `inputSchema` 以外のメタデータ負荷（`1,591` トークン = 25.0%）：** `22` ツールすべてが MCP `annotations`（`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint`）と `execution` ブロックの両方を保持しています。この 2 つの非パラメータメタデータキーだけで `1,591` トークン——サーバー全体の 1 ターン目コストの 4 分の 1 を消費しています。
3. **ネストされたサブスクリプションスキーマとステータス enum（`Deep schemas`、`Redundant enums`）：** `update_subscription` は JSON ネスト深度 `6`（`items.items.properties.id.type`）に達し、4 値の `proration_behavior` enum を搭載しています。また、`list_subscriptions` には 8 値の `status` enum、`search_stripe_documentation` には 8 値のカテゴリ enum が埋め込まれています。

### `@stripe/mcp@0.2.5` の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | 引数説明の二重記述（`665` + `643` 文字）+ 割引・通貨パラメータ検証 |
| `update_subscription` | `599` | `239` | `885` 文字のトップ docstring + 深度 6 の `items` 配列 + `proration_behavior` enum |
| `update_dispute` | `570` | `268` | `683` 文字のトップ docstring + 証拠提出パラメータ定義 + `annotations` |
| `list_subscriptions` | `366` | `201` | 8 値のサブスクリプション `status` enum + `customer`/`price` フィルタ説明 |
| `list_disputes` | `323` | `159` | ページネーションカーソル/limit 説明文 + `charge`/`payment_intent` フィルタメタデータ |

`inputSchema` が `2,970` トークンであるのに対し、重複 docstring と `annotations`/`execution` メタデータが `3,387` トークンを占めているため、`hardfence` の可逆スキーマ最小化（`minify_tool_schema()`）だけでも遅延検出を行う前に **52.3%**（`6,357` → `3,031` トークン）削減できます。さらに `mcp-diet` で折りたためば 1 ターン目の常駐コストは **387 トークン/ターン**（**-93.9%**）となり、[HubSpot MCP](../tools/hubspot.md) や [n8n MCP](../tools/n8n.md) などの重い CRM・自動化サーバーと併用してもこの固定 `387` トークン上限を維持できます。

---

## 第 2 層のコストリスク：`tools/call` における Stripe オブジェクトの雪だるま式膨張

第 1 層の `6,357` トークンは [Home Assistant MCP](../tools/home-assistant.md)（`88,301` トークン）のような巨大サーバーに比べれば控えめですが、**第 2 層（`tools/call` 応答肥大化）** は課金セッションを急速に圧迫します。

- **深くネストされた Stripe JSON オブジェクト（`list_invoices`、`list_payment_intents`、`list_subscriptions`、`list_customers`、`list_disputes`）：** Stripe の API ペイロードは横幅が広くネストが深いことで知られています。請求書オブジェクト 1 件ごとに `lines.data[]`、`payment_settings`、`automatic_tax`、`status_transitions`、`customer_address`、`metadata` ブロックが含まれるため、`list_invoices` や `list_payment_intents` で `limit: 10` を指定しただけでも **16KB〜40KB 以上** の反復 JSON が返却され、後続の全ターンで会話履歴として再送され続けます。
- **件数上限のないドキュメント検索（`search_stripe_documentation`）：** ドキュメント検索ツールの `inputSchema` には **`limit` パラメータが存在しません**。そのため、広範な問い合わせを行うと複数 KB に及ぶドキュメント塊がいくつもメッセージ履歴に注入されます。
- **プロンプトキャッシュ TTL 失効：** 請求やサポートのデバッグ中、エンジニアが Stripe Dashboard のログ確認やローカルでの Webhook 検証のために 5 分以上作業を止めると、プロバイダ側のプロンプトキャッシュが失効し、`tools/list` プレフィックス全体と再送される `tools/call` JSON 全体が非キャッシュ料金またはキャッシュ書き込み料金で再課金されます。

### Stripe MCP の実践的な第 2 層対策

1. **`limit` を絞り ID で事前フィルタリングする：** `list_invoices`、`list_payment_intents`、`list_subscriptions` では常に `limit: 5`〜`10` を指定し、一覧取得前に `customer`、`payment_intent`、または `status` で絞り込みます。
2. **ドキュメント検索クエリを具体化する：** `search_stripe_documentation` の `question` は単一の API オブジェクトやエラーコードに限定します。
3. **一括請求一覧を上限規制または構造圧縮する：** 第 1 層の折りたたみと併せて `hardfence` の確定的な `>16KB` 切り詰めガードを有効にする（偶発的な 50 件一括取得を防ぐ）か、すべての明細フィールドを欠損なく保持したい場合は表形式の Stripe オブジェクト一覧に対して **Terse** を併用します。
4. **v0.2.5 と v0.3.x のトランスポート差を考慮する：** ローカル `stdio` 上で `@stripe/mcp@0.2.5 --tools=all`（または `--tools=invoices.read,customers.read`）を固定利用する場合は、あらゆる `stdio` プロキシ（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、`Terse`）がそのまま動作します。Stripe のホスト版 `https://mcp.stripe.com`（`@stripe/mcp@0.3.x` 以降）へ移行する場合は、HTTP/OAuth 対応プロキシ（`mcp-compressor`、`mcpproxy-go`、`MetaMCP`）または Anthropic ネイティブの `defer_loading` が必要です。

---

## Stripe ワークフロー向け MCP トークン削減ツール 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Claude API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | ローカルミドルウェア不要。Claude 内でホスト版 `https://mcp.stripe.com` とも円滑に連携 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70%〜97%** 削減 | Rust コア、Python / TS / Rust CLI + OAuth/HTTP | `@stripe/mcp@0.2.5`（`stdio`）とホスト版 `https://mcp.stripe.com`（`HTTP` + OAuth）の双方を橋渡し |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | 決済系とサードパーティ MCP を併用する際の TPA 隔離と SARIF チェック |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + Web GUI | JSON を編集せずに `"Billing Ops"` ワークスペースを日常のコーディング環境から分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON を **40%〜80%+** 削減（GitHub API で 59.1%） | Python `terse-mcp` 透過プロキシ | 深い `list_invoices` 配列に対する可逆 `__terse_table__` / `__terse_dict__` 重複排除 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Stripe で **93.9%**（`6,357 → 387`）、5 サーバー基準（`193` ツール、`99,331 → 387`）で **99.6%** | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | 依存ゼロのオフライン BM25 プロキシ（`mcp-diet`）+ `token-autopsy` 履歴監査・`>16KB` 上限 |

### Stripe における `hardfence` の率直なアーキテクチャ上のトレードオフ

- **ローカル `stdio` 専用（`@stripe/mcp@0.2.5` またはローカル `stdio` ブリッジ向け）：** `hardfence mcp-diet` には Web UI がなく、Stripe のホスト版 `https://mcp.stripe.com`（`0.3.x`）向けのリモート Streamable HTTP / OAuth プロキシも提供していません。Streamable HTTP 経由のリモート OAuth が必須の場合は、**Atlassian `mcp-compressor`**、**`mcpproxy-go`**、または **Anthropic `defer_loading`** を選択してください。
- **Python `3.11+` ランタイムと `16KB` ハード切り詰め：** ローカル環境に Python `3.11+` が必要であり、**Terse** のような可逆 JSON 構造エンコードではなくページングヒント付きの `>16KB` 応答上限を強制します。複数ページの `list_invoices` 配列を欠損なく取得するワークフローでは、**Terse** を併用するか `limit` を絞ってください。

---

## 60 秒セルフ監査と設定プレイブック

ミドルウェアを選定する前に、Stripe の `6,357` トークンのスキーマと肥大化した第 2 層請求書ペイロードのどちらがセッション消費を押し上げているかを検証します。

```bash
# 1. ローカル MCP 設定の正確な 1 ターン目スキーマ重量を計測（オフライン、ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 直近 7 日間のセッションからプロンプトキャッシュ崩壊と巨大なツール応答を調査
uvx hardfence autopsy --days 7
```

- **`@stripe/mcp@0.2.5` を単体で動かす場合：** `--tools=all`（`22` ツール、`6,357` tok）から読み取り専用スコープへ絞るか、`mcp-diet` で折りたたむことで 1 ターン目コストを **387 トークン** に削減できます。
- **EC・CRM サーバーと併用する場合：** `@stripe/mcp@0.2.5`、[Shopify Dev MCP](../tools/shopify.md)（`7,459` tok）、[HubSpot MCP](../tools/hubspot.md)（`11,753` tok）を単一の `mcp-diet` ラッパー配下にまとめることで、合計 `25,569` トークンのスキーマプールが **387 トークン/ターン** へ集約されます。

---

## よくある質問（FAQ）

### 1. なぜ `@stripe/mcp@0.2.5` はわずか 22 ツールで 6,357 トークンも消費するのですか？
回避可能な 2 つのパターンが `tools/list` ペイロードを肥大化させているためです。第 1 に、全ツールがトップレベル `description` と `inputSchema.properties[*].description` の両方でパラメータ説明を二重記述しています（`1,796` + `2,970` トークン）。第 2 に、`22` ツールすべてに `annotations` と `execution` ブロックが付与されており、純粋なメタデータだけで `1,591` トークン（25.0%）を占めています。

### 2. `@stripe/mcp@0.2.5` と `@stripe/mcp@0.3.x` の違いは何ですか？
`@stripe/mcp@0.2.5` はツールスキーマを内蔵した最後のローカル `stdio` ビルド（`--tools=all` で `22` ツール）です。`@stripe/mcp@0.3.x` では Stripe がツール定義をホスト型リモートエンドポイント `https://mcp.stripe.com` へ移行したため、`hardfence mcp-diet` のようなローカル `stdio` 専用プロキシは固定した `@stripe/mcp@0.2.5` 環境に適用し、リモート OAuth 接続には Atlassian `mcp-compressor`、`mcpproxy-go`、または Anthropic `defer_loading` を使い分けます。

### 3. Stripe しか使わない場合でも `mcp-diet` で折りたたむコスト削減効果はありますか？
はい、`@stripe/mcp@0.2.5 --tools=all` 単体でも、折りたたみにより 1 ターン目のスキーマ負荷が `6,357` トークンから `387` トークン（**-93.9%**）へ下がります。さらに [Shopify Dev MCP](../tools/shopify.md) や [WordPress MCP](../tools/wordpress.md) と `.mcp.json` プロファイルを共有する場合、`387` トークンのマイクロカーネルが全マウントサーバー間で償却されるため、削減効果は一層大きくなります。

### 4. スキーマを折りたたんだ後でも `list_invoices` と `list_payment_intents` がコンテキストを急増させるのはなぜですか？
第 1 層の折りたたみは初期の `tools/list` スキーマのみを削減するためです。1 回の `list_invoices` 呼び出しで 10〜20 件の完全な Stripe 請求書オブジェクトが返ると、深くネストされた `lines.data`、`tax`、`payment_method_details` の JSON が会話履歴に入り、後続の全ターンで再送されます。`limit: 5` の指定と `customer` フィルタリングを行い、`hardfence` の `16KB` 切り詰めガードまたは **Terse** 可逆圧縮を併用してください。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリのベンチマーク：[Shopify Dev MCP](../tools/shopify.md) | [HubSpot MCP](../tools/hubspot.md) | [Salesforce MCP](../tools/salesforce.md) | [n8n MCP](../tools/n8n.md)
