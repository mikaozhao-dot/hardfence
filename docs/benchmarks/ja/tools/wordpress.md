# WordPress MCP（`docdyhr/mcp-wordpress`）トークンベンチマーク：73 のフラット REST ツール vs 3 メタツール設計と 10,384 トークンを 96.3% 削減する方法

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [簡体字中国語](../../zh-CN/tools/wordpress.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

WordPress ブリッジは、他のどの CMS エコシステムよりも鮮明に MCP アーキテクチャの分岐点を示しています。`docdyhr/mcp-wordpress`（`mcp-wordpress@4.2.20`）に対する **公開リポジトリスキーマ抽出** では、WordPress の各 REST エンドポイントを個別のフラットなツールとして公開した結果、1 ツールあたり平均は比較的軽量（`142` トークン/ツール）であるにもかかわらず、**73 ツール** 合計で **毎ターン 10,384 トークン** を消費しています。

重要なのは、これら `73` ツールには長大な複数段落の docstring がないため、単なるスキーマ最小化だけではほとんど効果が出ない（`10,384` → `8,623` トークン、**-17.0%**）という点です。1 ターン目の請求額を削減するには構造的な折りたたみが不可欠であり、WordPress 公式の GPL-2.0 `WordPress/mcp-adapter`（わずか **3 メタツール** のみを公開）のような設計へ切り替えるか、`docdyhr/mcp-wordpress` を `hardfence mcp-diet` でラップして 1 ターン目スキーマ負荷を **387 トークン/ターン**（**-96.3%**）へ落とす必要があります。

---

## データソースと定量サマリー

| 評価項目 | 抽出値 | 根拠・計測手法 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出** | 公開リポジトリおよび npm ビルド成果物からの静的抽出 |
| **対象リポジトリ** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress`（コミット `1c04144a2ed83a4a5896dd18b2bea42629f9f42a`、`mcp-wordpress@4.2.20` `dist/tools/index.js`） |
| **公開ツール数** | `73` | REST エンドポイントごとのフラットなカタログ（Cursor の 40 ツール上限を超過） |
| **生スキーマトークン（初期）** | `10,384` tok/ターン | トップレベル `description` `2,584` + `inputSchema` `6,405` + `title` メタデータ `9` 件 |
| **1 ツールあたり平均トークン** | `142` tok | 単体サイズは小さいが 73 エンドポイントにわたる **ツール拡散（`Tool sprawl`）** が深刻 |
| **最小化後のスキーマトークン** | `8,623` tok/ターン | `minify_tool_schema()` で **-17.0%** のみ——最小化だけではツール乱立を解決不可 |
| **折りたたみ後トークン（`mcp-diet`）** | **`387`** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネルにより **96.3% 削減** |
| **主な肥大化診断タグ** | `Redundant enums`、`Tool sprawl` | 73 個のフラット REST エンドポイント + 重複する投稿/固定ページ/コメントステータス enum |

---

## なぜ 73 のフラットな WordPress ツールは最小化に抵抗するのか（第 1 層分析）

最小化だけで散文肥大化の `76.4%` を削れる [Shopify Dev MCP](../tools/shopify.md) のようなドキュメント偏重サーバーとは異なり、`docdyhr/mcp-wordpress` は **水平方向のツール乱立（`Tool sprawl`）** に陥っています。

1. **REST エンドポイント単位の細分化（`73` ツール）：** `dist/tools/index.js` のカタログは WordPress 管理操作を `11` 個の `wp_seo_*`、`6` 個の `wp_performance_*`、`7` 個の `wp_list_*`、6 つの投稿ツール、7 つのコメントツール、6 つの固定ページツール、6 つのユーザー管理ツール、5 つのメディアツール、5 つのカテゴリツール、5 つのタグツール、4 つのキャッシュツール、3 つの認証ツール、3 つのアプリケーションパスワードツールへと分割しています。`178` 個のプロパティ（最大深度 `5`）全体で `inputSchema` が `6,405` トークン（`61.7%`）を占める一方、`description` はわずか `2,584` トークン（`24.9%`）です。
2. **ステータスと権限 enum の反復（`15` enum、`70` 値）：** `wp_create_post`、`wp_update_post`、`wp_list_posts`、および類似の固定ページ/コメントエンドポイントが、同じ WordPress ステータス enum（`publish`、`draft`、`pending`、`private`、`future`）を何度も再宣言しています。
3. **最小化が `-17.0%` 止まりな理由と IDE 上限の突破：** もともと簡潔な 73 ツールから散文を削っても構造トークン `8,623` が残り、なおかつ **Cursor の 40 ツール上限**（`73 > 40`）を超過したままです。メタツール折りたたみ（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、または `defer_loading`）だけがトークン重量とツール数上限の両方を同時に解消します。
4. **`WordPress/mcp-adapter` との設計対比：** 公式の `WordPress/mcp-adapter`（GPL-2.0）はフラットな REST 展開を完全に回避し、わずか **3 つの検索・実行メタツール**（`mcp-adapter-discover-abilities`、`get-ability-info`、`execute-ability`）のみを公開しています。これは `mcp-diet` があらゆる `stdio` MCP サーバーに外部から提供するメタツールパターンそのものです。

### `docdyhr/mcp-wordpress` の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | 投稿フィールド + 重複する `status`/`comment_status`/`ping_status` enum |
| `wp_update_post` | `581` | `367` | `wp_create_post` スキーマのミラー + 対象 `id` とタクソノミ配列 |
| `wp_list_posts` | `456` | `282` | ページネーション、日付範囲、著者/カテゴリ/タグフィルタと並び順 enum |
| `wp_list_users` | `271` | `120` | `per_page`/`page` 制限を持たないロール・コンテキストフィルタパラメータ |
| `wp_switch_auth_method` | `265` | `229` | マルチ認証方式切り替えスキーマ（アプリパスワード、JWT、Cookie 等） |

---

## 第 2 層のコストリスク：ページング欠如とレンダリング済み Gutenberg HTML ダンプ

`10,384` トークンのスキーマを `387` トークンへ折りたたんだ後でも、**第 2 層（`tools/call` ペイロード肥大化）** は WordPress 編集セッションを急速に圧迫します。

- **19 の読み取り・一覧ツールがスキーマ上で `per_page`/`page` 制限を持たない：** 具体的には `wp_list_users`、`wp_list_plugins`、`wp_list_themes`、`wp_search_site`、`wp_get_post_revisions`、`wp_get_page_revisions`、`wp_seo_site_audit` などの `inputSchema` には `per_page` や `page` の上限定義がありません。プラグイン数が多いサイトやリビジョン履歴が深い成熟サイトでは、1 回の呼び出しで無制限の JSON 配列が吐き出されます。
- **レンダリング済み HTML と Gutenberg ブロック（`wp_list_posts`、`wp_get_post`、`wp_get_post_revisions`）：** WordPress REST オブジェクトは生データとレンダリング済み HTML（`content.rendered`、`excerpt.rendered`）、冗長な `<!-- wp:paragraph -->` Gutenberg ブロックコメント、Yoast/SEO メタ塊、そして投稿レコードごとの `_links` HAL ハイパーメディア配列を同時に返却します。
- **公開プレビュー中のプロンプトキャッシュ失効：** WordPress 管理画面の確認、CSS 修正、プラグインデバッグを行き来していると容易に 5 分間のプロンプトキャッシュ TTL を超過し、履歴内に残った未整理 REST ペイロード全体がフル課金で再送されます。

### WordPress MCP の実践的な第 2 層対策

1. **必ず `per_page`（例：`5`〜`10`）を制限し `status` で絞り込む：** `wp_list_posts` などのページング対応エンドポイントでは、デフォルトの 10〜100 件一括取得を避け、`per_page` を小さく保ちます。
2. **編集途中のサイト全体監査やリビジョンダンプを避ける：** `wp_get_post_revisions`、`wp_search_site`、`wp_seo_site_audit` は定例確認ではなくピンポイント診断としてのみ使用します。
3. **`WordPress/mcp-adapter` vs `mcp-diet` + `Terse` を評価する：** WordPress 6.8+ Abilities API 上で `WordPress/mcp-adapter`（GPL-2.0）を使える環境なら 3 メタツール検索がネイティブに得られます。`stdio` 経由で `docdyhr/mcp-wordpress` を使う場合は、`hardfence mcp-diet`（`10,384 → 387` tok + `>16KB` 切り詰めガード）でラップし、構造化された投稿配列を一括取得するなら **Terse** を併用します。

---

## WordPress ワークフロー向け MCP トークン削減ツール 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Claude API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | Claude 専用 WordPress コンテンツ運用でローカルミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70%〜97%** 削減 | Rust コア、Python / TS / Rust CLI | ローカルツールとリモート HTTP/OAuth エンドポイントを橋渡し |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | Cursor の 40 ツール上限を回避 + TPA セキュリティ隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + Web GUI | `"WordPress CMS"` サーバーをコーディングツールから GUI で分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON を **40%〜80%+** 削減（GitHub API で 59.1%） | Python `terse-mcp` 透過プロキシ | 反復する WordPress REST JSON キーの重複排除（73 ツール数は減らせない） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | WordPress で **96.3%**（`10,384 → 387`）、5 サーバー基準（`193` ツール、`99,331 → 387`）で **99.6%** | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | 73 ツールを Cursor 40 ツール上限以下に集約（`387` tok）+ `>16KB` 切り詰めガード |

### WordPress における `hardfence` の率直なアーキテクチャ上のトレードオフ

- **`stdio` トランスポートと Python `3.11+` が必須：** `hardfence mcp-diet` は `npx -y mcp-wordpress` のようなローカル `stdio` サーバーを綺麗にラップしますが、Web UI はなく、チームで WordPress MCP をリモート共有するための Streamable HTTP / OAuth プロキシも備えていません。リモート HTTP エンドポイントには **Atlassian `mcp-compressor`**、**`mcpproxy-go`**、または **MetaMCP** を使用してください。
- **ハード `>16KB` 切り詰め vs 可逆シリアライズ：** `wp_list_posts` や `wp_get_post_revisions` が `>16KB` の Gutenberg HTML を返した場合、`hardfence` は **Terse** のような可逆 JSON キー折りたたみではなく、ページングヒント付きで切り詰めを行います。

---

## 60 秒セルフ監査と設定プレイブック

```bash
# 1. WordPress の 73 ツールが 1 ターン目予算や 40 ツール上限を超えていないか計測（オフライン）
uvx hardfence mcp-audit

# 2. 直近 7 日間のログからキャッシュ崩壊や無制限 wp_list_* ダンプを監査
uvx hardfence autopsy --days 7
```

- **パブリッシング・EC スタック：** `docdyhr/mcp-wordpress`（`10,384` tok）を [Shopify Dev MCP](../tools/shopify.md)（`7,459` tok）および [Stripe MCP](../tools/stripe.md)（`6,357` tok）と一緒に `mcp-diet` でラップすると、**100 個の上流ツール（`24,200` トークン）** が **2 つのマイクロカーネルツール（`387` トークン/ターン）** に集約されます。

---

## よくある質問（FAQ）

### 1. なぜ `docdyhr/mcp-wordpress` ではスキーマ最小化で 17.0% しか減らないのですか？
`73` 個の REST ツールそれぞれの平均がすでに `142` トークンと小さいためです（73 ツール合計で `description` は `2,584` トークン）。散文を削除しても `8,623` トークンの構造的な REST パラメータが残るため、**ツール折りたたみ**（`10,384 → 387`、**-96.3%**）または 3 メタツール設計（`WordPress/mcp-adapter`）が不可欠になります。

### 2. `docdyhr/mcp-wordpress` は Cursor の 40 ツール上限に引っかかりますか？
はい。`73` 個のアクティブツールを公開すると Cursor の 40 ツール上限を超えるため、手動でツール群を無効化するか、BM25 折りたたみプロキシ（`hardfence mcp-diet`、`mcpproxy-go`、または Atlassian `mcp-compressor`）の背後に配置してクライアントに見せるメタツールを 2〜5 個に抑える必要があります。

### 3. `docdyhr/mcp-wordpress` と公式 `WordPress/mcp-adapter` はどう違いますか？
`docdyhr/mcp-wordpress` は WordPress REST エンドポイントを `73` 個のフラットなツール（`10,384` トークン）へ直接マッピングしており、npm（`mcp-wordpress@4.2.20`）で手軽に導入できる反面、第 1 層コンテキストが重くなります。公式 `WordPress/mcp-adapter`（GPL-2.0）は **3 つのメタツール**（`mcp-adapter-discover-abilities`、`get-ability-info`、`execute-ability`）を使って WordPress 内部で段階的なオンデマンド検出を実現します。

### 4. WordPress MCP で最も深刻な第 2 層コンテキスト爆発を引き起こすツールはどれですか？
`per_page`/`page` 制限を持たない `19` 個の読み取りツール（`wp_list_users`、`wp_list_plugins`、`wp_list_themes`、`wp_search_site`、`wp_get_post_revisions`、`wp_seo_site_audit`）と、レンダリング済み HTML および Gutenberg ブロックコメントを返すページング無しの `wp_list_posts` 呼び出しに注意してください。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリのベンチマーク：[Shopify Dev MCP](../tools/shopify.md) | [Stripe MCP](../tools/stripe.md) | [Notion MCP](../tools/notion.md) | [n8n MCP](../tools/n8n.md)
