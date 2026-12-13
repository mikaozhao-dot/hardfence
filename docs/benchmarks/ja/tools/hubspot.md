# HubSpot MCP（`@hubspot/mcp-server`）トークンベンチマーク：11,753 tok/ターン監査とページング無し読み取りリスク

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [簡体字中国語](../../zh-CN/tools/hubspot.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

HubSpot 公式の `@hubspot/mcp-server` を導入すると、Claude Code、Cursor、Codex CLI、または Antigravity 内の AI エージェントからローカル `stdio` 経由で CRM オブジェクトの検索、レコードや関連付けの一括作成、カスタム CRM プロパティの編集、エンゲージメントの記録、ワークフローの確認を直接行えます。

実機サーバーをプローブすると、**21 ツールで 11,753 生トークン/ターン**（**1 ツールあたり平均 560 トークン**）を消費していることがわかります。この負荷は、ツール説明文内の絵文字を使った構造化プロンプト、**深度 13** のバッチ関連付けスキーマ、重複したプロパティ型 enum、そして第 2 層において最も危険な **12 個の読み取りツールのうち 8 個が `limit` や `page` ページングパラメータを持たない** という設計によって生じています。

---

## データソースと主要計測指標

| 評価項目 | 計測値 / 結論 | 算出根拠・補足 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | ローカル `stdio` `tools/list` 実機プローブ（`mcp_probe.probe_server`） |
| **計測対象パッケージ** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **公開ツール数** | **21** | オブジェクト、検索、バッチ処理、関連付け、プロパティ、エンゲージメント、ワークフロー |
| **生スキーマコスト（1 ターン目）** | **11,753 tok/ターン** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **1 ツールあたり平均トークン** | **560 tok/ツール** | `inputSchema`（`58.0%`）と構造化説明ブロックが要因 |
| **最小化後のスキーマコスト** | **5,037 tok/ターン** | 構造化プロンプトブロックと `annotations` 除去後 **-57.1%** |
| **折りたたみ後コスト（`hardfence mcp-diet`）** | **387 tok/ターン** | **96.7% 削減**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | `inputSchema` = `6,816` tok、最大深度 `13`、`144` プロパティ、`10` enum（`57` 値） |

---

## 第 1 層の解剖：構造化絵文字ガードレールと深度 13 の CRM ツリー

実機 `@hubspot/mcp-server` の `tools/list` 応答を精査すると、21 ツール全体（全 21 ツールに `annotations` 付与、18 個の `default` 値を搭載）で 3 つの具体的な第 1 層肥大化パターンが確認できます。

1. **説明文内の絵文字プロンプトエンジニアリングブロック（`3,576` tok）：** ほぼすべてのツールがトップレベル `description` に `🎯 Purpose`、`📋 Prerequisites`、`🛡️ Guardrails`（`Data Modification Warning...`）といった複数セクションの指示文を埋め込んでおり、`hubspot-search-objects` は **1,439 文字**、`hubspot-create-property` は **1,073 文字**、`hubspot-create-engagement` は **1,043 文字** に達しています。
2. **深度 13 のバッチツリーと深度 10 の検索 AST（`inputSchema` が `6,816` tok = 全体の 58.0%）：** `hubspot-batch-create-objects` は `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]` に沿って **JSON 深度 13** に達します。一方、`hubspot-search-objects`（**生トークン 1,252**）は `filterGroups -> filters -> operator` AST により **深度 10** に達し、**13 値の演算子 enum**（`EQ`、`NEQ`、`LT`、`LTE`、`GT`、`GTE`、`BETWEEN`、`IN` 等）を含みます。
3. **プロパティスキーマ enum の重複定義：** `hubspot-create-property`（**生トークン 1,180**）と `hubspot-update-property`（**生トークン 918**）は、同一の 6 値 `type` enum と 10 値 `fieldType` enum を両方の定義で重複宣言しています。

### `@hubspot/mcp-server` の重いツール Top 5

| 順位 | ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1,252** | 503 | 1,439 文字の Purpose/Guardrails 説明 + 深度 10 `filterGroups`（13 演算子 enum） |
| 2 | `hubspot-create-property` | **1,180** | 624 | 1,073 文字の説明文 + 6 値 `type` & 10 値 `fieldType` enum |
| 3 | `hubspot-update-property` | **918** | 544 | `type` & `fieldType` プロパティ DDL enum の重複定義 |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | ネストされたバッチ関連付けペイロードスキーマ + ガードレール説明文 |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | **深度 13** の `inputs -> associations -> types -> associationCategory` ツリー |

スキーマ最小化で `11,753 → 5,037` トークン（`-57.1%`）へ削減しても、開発・ワークスペース系サーバーと併用するには 5,037 トークンは依然として重いため、`hardfence mcp-diet` で折りたたんで 21 ツール全体を **387 トークン/ターン（-96.7%）** に圧縮する効果が大きくなります。

---

## 第 2 層のリスク：12 個の読み取りツールのうち 8 個にページネーションが無く `50KB` 超のプロパティダンプが発生

HubSpot MCP の **第 2 層（`tools/call`）** リスクは構造的に深刻です。なぜなら、**12 個の読み取りツールのうち 8 個が `inputSchema` 内に `limit` も `page` パラメータも公開していない** ためです。

1. **無制限のスキーマ・プロパティダンプ（`hubspot-list-properties`、`hubspot-get-schemas`、`hubspot-list-associations`、`hubspot-get-workflow`）：** 数百個のカスタム Contact/Deal/Company プロパティを持つ成熟した HubSpot ポータルでは、`hubspot-list-properties` を 1 回呼ぶだけでポータル全体のプロパティ定義とドロップダウン選択肢配列が一気に返却され（**容易に 50KB を超過**）、`hubspot-get-workflow` は分岐を含むワークフローアクションツリー全体をダンプします。
2. **プロジェクション無しの CRM オブジェクト配列（`hubspot-search-objects`、`hubspot-list-objects`、`hubspot-batch-read-objects`）：** 最小限の `properties` リストを明示せずにクエリを実行すると、タイムスタンプ、`archived` フラグ、ネストされた `associations` を満載した肥大化 CRM オブジェクトが返され、後続の全ターンで再送されます。

### 実践的な HubSpot 運用ガードレール

- **単一プロパティ取得を優先する：** 特定フィールドを調べる際は、`hubspot-list-properties` でポータル全体をダンプするのではなく `hubspot-get-property` を呼び出します。
- **常に `properties` + `limit` + `after` を指定する：** `hubspot-search-objects` と `hubspot-list-objects` では、必要な 3〜5 個のプロパティ名、小さな `limit`（例：`10`〜`25`）、および `after` カーソルでのページングを指定します。
- **`16KB` 応答上限を強制する：** `mcp-diet` の `16KB` 切り詰めガードにより、偶発的な `hubspot-list-properties` や `hubspot-get-workflow` の爆発からセッションを保護します。

---

## MCP トークン削減ソリューション 6 種の比較

高負荷なワークステーション（5 つの常駐サーバー合計 **193 ツール = 99,331 tok/ターン** を **387 tok/ターン**、**-99.6%** へ折りたたむ構成）や、CRM + マーケティング運用スタックにおいて、6 つの実在ソリューションは HubSpot の肥大化へ相補的な角度から対処します。

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第 1 層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロキシ不要 | Claude Code 内でローカルプロキシ負担ゼロ |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ + 任意上限 | Claude Code、Cursor、Codex、Antigravity | 初期スキーマ **70%〜97%** 削減 | Rust コア + Python / TS / Rust CLI | `stdio`、Streamable HTTP、OAuth、および `--shrinkfit`（>20k 文字）対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索により初期トークンを大幅削減 | コンパイル済み Go デーモン + Web UI | BM25 遅延取得 + Tool Poisoning Attack（TPA）隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker + DB + Web GUI | Growth/CRM と開発ワークスペースの視覚的分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 40%〜80%+（GitHub API JSON で 59.1%） | Python `terse-mcp` 透過プロキシ | CRM レコードおよびプロパティ配列に対する可逆 `__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | 第 1 層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | HubSpot で **96.7%** 削減（11,753 → **387** tok/ターン） | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | `<0.2ms` BM25 折りたたみ、`>50KB` プロパティダンプを防ぐ `16KB` 上限、オフライン履歴監査 |

### 各ソリューションの仕組みと率直なトレードオフ

1. **Anthropic Tool Search（`defer_loading`）：** Claude Code 内でプロパティ DDL やワークフローツールを遅延ロードします（初期約 85% 削減）。*トレードオフ：* Anthropic API / Claude Code 専用であり、Cursor や Codex CLI では利用できず、50KB 級の `hubspot-list-properties` 応答も制限しません。
2. **Atlassian Labs `mcp-compressor`：** `get_tool_schema` + `invoke_tool` の背後で HubSpot の絵文字ガードレールや enum を削ぎ落とし、オプトインの `--shrinkfit`（20,000 文字超）が暴走した `hubspot-list-properties` ダンプを捕捉します。*トレードオフ：* ネイティブコンパイル済みパッケージが必要で、オフラインのセッション課金監査機能はありません。
3. **`mcpproxy-go`：** HubSpot をコミュニティ製 MCP と併用し、**TPA 隔離** とローカル Go デーモンを求めるチームに適しています。*トレードオフ：* 個人開発者にとっては追加のデーモン管理負担があり、第 2 層の可逆 JSON 圧縮はありません。
4. **MetaMCP：** Web GUI 名前空間を通じて `"HubSpot RevOps"` と `"Code"` を分離します。*トレードオフ：* Docker/Node.js + データベースが必要で、有効化された CRM ワークスペース内では依然として 11,753 HubSpot トークン全量が初期ロードされます。
5. **Terse：** HubSpot の反復する CRM プロパティ配列や `hubspot-search-objects` の結果セットを `__terse_table__` で可逆圧縮します。*トレードオフ：* 第 1 層折りたたみプロキシの配下に重ねない限り、1 ターン目の 11,753 トークンのスキーマ税は削減されません。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）：** HubSpot の全 21 ツールを **11,753 → 387 トークン/ターン（-96.7%）** へ折りたたみ、ページネーション無しの `>50KB` `hubspot-list-properties` や `hubspot-get-workflow` ダンプを `16KB`（`16,384` バイト）で遮断し、`token-autopsy` で過去の再送肥大化を追跡します。*率直なトレードオフ：* 現時点では `stdio` 専用（Web GUI なし、リモート Streamable HTTP や OAuth プロキシ非対応）、**Python 3.11+** 必須であり、Terse のような可逆エンコードではなく `>16KB` のハード切り詰めを適用します。

---

## 60 秒セルフ監査と HubSpot 負荷軽減プレイブック

```bash
# 1. HubSpot と併用中の MCP スキーマコストをオフライン計測
uvx hardfence mcp-audit

# 2. 直近 7 日間のプロパティ一覧ダンプやプロンプトキャッシュ崩壊を確認
uvx hardfence autopsy --days 7
```

- **1 ターン目の 11,753 トークン税を排除する：** `@hubspot/mcp-server` を **`hardfence mcp-diet`**（または **`mcp-compressor`** / **`defer_loading`**）でラップし、プロパティ DDL やバッチ関連付けスキーマを必要時のみ読み込むようにします。
- **ページング無しの第 2 層爆発を止める：** `hubspot-list-properties` ではなく `hubspot-get-property` を使い、検索・一覧呼び出しには `properties` プロジェクションと `limit` を強制し、大規模 CRM エクスポートを扱う場合は `mcp-diet` の配下に **Terse** を重ねます。

---

## よくある質問（FAQ）

### 1. なぜ `@hubspot/mcp-server` はわずか 21 ツールで 11,753 トークンにも達するのですか？
2 つの要因が重なっているためです。構造化された絵文字プロンプト（`🎯 Purpose`、`📋 Prerequisites`、`🛡️ Guardrails`）が説明文だけで `3,576` トークンを消費し、さらに `inputSchema`（`6,816` tok = 58.0%）に深度 13 のバッチ関連付けオブジェクト、深度 10 の検索 `filterGroups`、`hubspot-create-property` と `hubspot-update-property` 間で重複した `type`/`fieldType` enum が含まれています。

### 2. HubSpot の読み取りツールが第 2 層でコンテキスト爆発を起こしやすいのはなぜですか？
**12 個の読み取りツールのうち 8 個**（`hubspot-list-properties`、`hubspot-get-schemas`、`hubspot-list-associations`、`hubspot-get-workflow` 等）がスキーマ内に `limit` も `page` パラメータも持たないためです。成熟したポータルで `hubspot-list-properties` を呼ぶと、1 ターンで 50KB を超えるカスタムプロパティ JSON が返却されます。

### 3. HubSpot の `hubspot-search-objects` はフィルタリングとページネーションに対応していますか？
はい、`hubspot-search-objects` は `filterGroups`、`properties`、`limit`、および `after` カーソルをサポートしています。返却される CRM オブジェクトをコンパクトに保つため、必ず絞り込んだ `properties` 配列と小さな `limit` を指定してください。

### 4. HubSpot では `Terse` と `hardfence mcp-diet` のどちらを使うべきですか？
まず `hardfence mcp-diet`（または `mcp-compressor` / `defer_loading`）を導入して 1 ターン目スキーマを **96.7%** 削減（`11,753 → 387` tok）し、無制限読み取りを `16KB` でブロックしてください。そのうえで、キーの重複が多い `16KB`〜`50KB` 規模の CRM 検索一覧を頻繁に取得する場合は、下層に `Terse` を併用するのが最適です。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリの CRM・運用ベンチマーク：[Salesforce MCP](../tools/salesforce.md) | [Slack MCP](../tools/slack.md) | [Gmail MCP](../tools/gmail.md) | [Stripe MCP](../tools/stripe.md) | [Airtable MCP](../tools/airtable.md)
