# Salesforce MCP（`@tsmztech/mcp-server-salesforce`）トークンベンチマーク：7,351 tok/ターン監査と企業向け SObject ペイロードリスク

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [簡体字中国語](../../zh-CN/tools/salesforce.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

`@tsmztech/mcp-server-salesforce` を介して AI エージェントを Salesforce に接続すると、RevOps エンジニアや Apex 開発者は Claude Code、Cursor、Codex CLI、または Antigravity からカスタムオブジェクトの確認、SOQL/SOSL クエリ実行、カスタムフィールドや権限の管理、Apex トリガーのデプロイ、デバッグログの追跡を直接行えるようになります。

**15 ツールで 7,351 生トークン/ターン**（**1 ツールあたり平均 490 トークン**）という数値は、第 1 層スキーマ重量としては中位に位置します。しかし、そのスキーマにはインライン JSON/SOQL チュートリアルと高密度な管理者向け DDL enum が混在しており、さらに実際のエンタープライズ Salesforce Org では **第 2 層（`tools/call`）** のペイロード——具体的には 300〜800 項目以上の `describe` ダンプ、件数無制限の SOSL 検索、生 Apex デバッグログ——がコンテキストウィンドウを一瞬で枯渇させる危険があります。

---

## データソースと主要計測指標

| 評価項目 | 計測値 / 結論 | 算出根拠・補足 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | ローカル `stdio` `tools/list` 実機プローブ（`mcp_probe.probe_server`） |
| **計測対象パッケージ** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **公開ツール数** | **15** | SObject メタデータ、SOQL/SOSL、DML、Apex クラス/トリガー、デバッグログ |
| **生スキーマコスト（1 ターン目）** | **7,351 tok/ターン** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **1 ツールあたり平均トークン** | **490 tok/ツール** | トップレベル説明文（`48.9%`）と `inputSchema` がほぼ半々 |
| **最小化後のスキーマコスト** | **3,685 tok/ターン** | インライン JSON 例と docstring 削減により **-49.9%** |
| **折りたたみ後コスト（`hardfence mcp-diet`）** | **387 tok/ターン** | **94.7% 削減**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | トップレベル説明文 `3,593` tok、`15` 個の enum（`72` 値）、最大深度 `7` |

---

## 第 1 層の解剖：インライン SOQL/SOSL マニュアルと 17 値の DDL フィールド enum

`@tsmztech/mcp-server-salesforce` をプローブすると、15 ツール（計 91 プロパティ、うち 7 ツールに `annotations` 付与）全体で 2 系統の第 1 層コストが確認できます。

1. **インライン JSON 例と SOQL/SOSL チュートリアル（`3,593` tok = 全体の 48.9%）：** 5 つのツールが複数段落にわたる利用マニュアルと JSON ペイロード例をトップレベル `description` に直接埋め込んでいます。内訳は `salesforce_aggregate_query`（1,989 文字）、`salesforce_manage_debug_logs`（JSON 例を含む 1,471 文字）、`salesforce_execute_anonymous`（1,263 文字）、`salesforce_query_records`（1,121 文字）、`salesforce_search_all`（SOSL JSON 例を含む 1,076 文字）です。
2. **管理者向け DDL enum と深度 7 の SOSL ツリー（`inputSchema` が `3,199` tok）：** `salesforce_manage_field`（**生 799 / 最小化後 673 トークン**）は、**17 値の Salesforce フィールド `type` enum**（`Checkbox`、`Currency`、`Date`、`Picklist`、`Lookup`、`MasterDetail` 等）と `deleteConstraint` enum を含む 20 プロパティを搭載しているため、テキスト最小化では **-15.8%** しか縮みません。一方、`salesforce_search_all` は 7 値の `withClauses.type` enum を持ち、**JSON 深度 7**（`objects.items.properties.fields.items.type`）に達しています。

### `@tsmztech/mcp-server-salesforce` の重いツール Top 5

| 順位 | ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | 1,989 文字の SOQL `GROUP BY` / 集計チュートリアルとインライン例 |
| 2 | `salesforce_search_all` | **836** | 406 | 1,076 文字の SOSL JSON 例 + 深度 7 の `objects`/`withClauses` スキーマ |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 プロパティ + **17 値** の Salesforce DDL フィールド `type` enum + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | ユーザー/レベル/ログ取得の JSON 例を含む 1,471 文字の説明文 |
| 5 | `salesforce_query_records` | **536** | 214 | 1,121 文字の SOQL クエリガイドと `fields`/`whereClause`/`orderBy` ルール |

スキーマ最小化によりインラインチュートリアルを削除すると `7,351 → 3,685` トークン（`-49.9%`）に圧縮でき、`hardfence mcp-diet` で遅延折りたためば 15 ツール全体を **387 トークン/ターン（`-94.7%`）** に縮小できます。

---

## 第 2 層のリスク：800 項目 SObject 爆発、無制限 SOSL、メガバイト級 Apex ログ

本番稼働の CRM Org では、Salesforce MCP の **第 2 層（`tools/call`）** 出力が 7,351 トークンのスキーマを容易に圧倒します。

1. **エンタープライズ `describe` 爆発（`salesforce_describe_object`、`salesforce_search_objects`）：** 成熟した Salesforce 環境の `Account`、`Opportunity`、`Contact` SObject には **300〜800 項目以上のカスタムフィールド** が存在することが珍しくありません。`salesforce_describe_object` を呼び出すと、すべての選択リスト値配列、数式フラグ、リレーション名を含む全フィールドメタデータ辞書が単一の数十 KB の JSON 応答として返却されます。
2. **`salesforce_search_all` の `limit` 欠如と巨大 Apex デバッグログ（`salesforce_manage_debug_logs`）：** 実測スキーマを確認すると、**`salesforce_search_all` にはトップレベルの `limit` パラメータが存在しません**。また、`salesforce_manage_debug_logs` を `includeBody=true` で呼び出すと、数メガバイトの生 Apex 実行トレースがモデルコンテキストへ直接流入します。
3. **列未指定の SOQL レコード配列（`salesforce_query_records`）：** 数百件の CRM レコードに対して広い `fields` 配列を取得すると、ネストされた JSON 属性が大量に挿入され、以降の全ターンで再送され続けます。

### 実践的な Salesforce 運用ガードレール

- **一覧取得の前に集計する：** 先に `salesforce_aggregate_query`（`COUNT()`、`SUM()`、グループ集計）を実行し、その後に厳密な `fields` プロジェクションと小さな `limit` を指定して `salesforce_query_records` を呼び出します。
- **初期段階では `includeBody=false` を維持する：** まず `includeBody=false` で `salesforce_manage_debug_logs` のログ ID 一覧を取得し、目的の `logId` だけを `16KB` 切り詰めガード配下で取得します。
- **`salesforce_describe_object` を保護する：** `Account` や `Opportunity` では極めて大きな出力になるため、`16KB` 応答上限（または反復的な SOQL レコード一覧向けの `Terse` 構造シリアライズ）を併用します。

---

## MCP トークン削減ソリューション 6 種の比較

複数サーバー構成のエンジニアリング環境（5 つの常駐サーバー合計 **193 ツール = 99,331 tok/ターン** を **387 tok/ターン**、**-99.6%** へ折りたたむベースライン）や、CRM + 開発連携環境において、6 つの実在ツールはそれぞれ明確なトレードオフを持ちます。

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第 1 層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロキシ不要 | Claude Code 内でプロキシなしのネイティブ遅延ロード |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ + 任意上限 | Claude Code、Cursor、Codex、Antigravity | 初期スキーマ **70%〜97%** 削減 | Rust コア + Python / TS / Rust CLI | `stdio`、Streamable HTTP、OAuth、および `--shrinkfit`（>20k 文字）対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go デーモン + Web UI | BM25 検出 + Tool Poisoning Attack（TPA）隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker + DB + Web GUI | CRM 管理ワークスペースと開発ワークスペースの視覚的分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 40%〜80%+（GitHub API JSON で 59.1%） | Python `terse-mcp` 透過プロキシ | SOQL レコード配列・フィールド一覧に対する可逆 `__terse_table__` 重複排除 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | 第 1 層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Salesforce で **94.7%** 削減（7,351 → **387** tok/ターン） | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | `<0.2ms` BM25 折りたたみ、`16KB` Apex ログ/describe 上限、オフライン履歴監査 |

### 各ソリューションの仕組みと率直なトレードオフ

1. **Anthropic Tool Search（`defer_loading`）：** Claude Code 内で重い DDL/Apex ツール（`salesforce_manage_field`、`salesforce_write_apex`）を必要時まで遅延ロードし、初期負担を約 85% 削減します。*トレードオフ：* Claude/Anthropic API 専用であり、800 項目 `describe` ダンプの圧縮も行いません。
2. **Atlassian Labs `mcp-compressor`：** Salesforce のインライン SOQL/SOSL チュートリアルを除去でき、`salesforce_describe_object` が溢れた際には `--shrinkfit`（20,000 文字超）で復元可能な短縮を行えます。*トレードオフ：* コンパイル済みネイティブバイナリに依存し、オフラインのセッション課金監査機能はありません。
3. **`mcpproxy-go`：** Salesforce とコミュニティ製 MCP を混在させるエンタープライズ RevOps チームにとって、**TPA 隔離** と SARIF セキュリティチェックが強力な選択肢になります。*トレードオフ：* デーモンのライフサイクル管理負担があり、SOQL クエリ行の可逆第 2 層 JSON 圧縮は行いません。
4. **MetaMCP：** Web GUI 名前空間により `"Salesforce Ops"` と `"Frontend/Backend Dev"` を分離でき、無関係なコード執筆時に 7,351 CRM トークンを持ち歩かずに済みます。*トレードオフ：* Docker/Node.js + データベースが必須で、有効なワークスペース内部の自動折りたたみは**行いません**。
5. **Terse：** Salesforce の **第 2 層** の重複に直接作用し、`salesforce_describe_object` の数百個に及ぶ同一構造フィールドオブジェクトや `salesforce_query_records` のレコード配列を、フィールド名を一つも落とさず `__terse_table__` で圧縮します。*トレードオフ：* 単体では 1 ターン目の 7,351 トークンのスキーマ税を削減できません。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）：** Salesforce の 15 ツールを **7,351 → 387 トークン/ターン（-94.7%）** へ折りたたみ、数 MB の `includeBody=true` Apex デバッグログや 800 項目 `describe` ダンプを `16KB`（`16,384` バイト）で遮断し、`token-autopsy` で過去のキャッシュ崩壊を特定します。*率直なトレードオフ：* 現時点では `stdio` 専用（Web GUI なし、リモート Streamable HTTP や OAuth プロキシ非対応）で、**Python 3.11+** が必須であり、Terse のような可逆エンコードではなく `>16KB` のハード切り詰め上限を適用します。

---

## 60 秒セルフ監査と Salesforce 負荷軽減プレイブック

```bash
# 1. Salesforce と併用中の MCP スキーマコストをオフライン計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 直近 7 日間の SObject describe / Apex デバッグログ応答膨張を確認
uvx hardfence autopsy --days 7
```

- **管理者向け DDL スキーマを 1 ターン目から外す：** `@tsmztech/mcp-server-salesforce` を **`hardfence mcp-diet`**（または **`mcp-compressor`** / **`defer_loading`**）でラップし、`salesforce_manage_field`（`799` tok）と `salesforce_aggregate_query`（`899` tok）を必要時のみロードします。
- **エンタープライズ Org での暴走を抑える：** `mcp-diet` の `16KB` 上限と併せて、最初に `salesforce_aggregate_query` を実行し、デバッグログは `includeBody=false` を基本とし、多行の SOQL エクスポートを頻繁に扱う場合は **Terse** を併用してください。

---

## よくある質問（FAQ）

### 1. なぜ `@tsmztech/mcp-server-salesforce` は 15 ツールしかないのに 1 ツール平均 490 トークンにもなるのですか？
全体の約半数（`7,351` トークンのうち `3,593` トークン = `48.9%`）がツール説明文に埋め込まれたインライン SOQL/SOSL チュートリアルと JSON 使用例（`salesforce_aggregate_query` 単体で 1,989 文字）であり、さらに `inputSchema`（`3,199` tok）が深度 7 の検索ツリーと `salesforce_manage_field` 内の 17 値 Salesforce フィールド `type` enum を抱えているためです。

### 2. 実運用の Salesforce Org で `salesforce_describe_object` が特に危険なのはなぜですか？
本番の `Account`、`Opportunity`、`Contact` オブジェクトには 300〜800 以上のカスタムフィールドと長い選択リスト配列が蓄積されていることが多く、無防備な 1 回の `salesforce_describe_object` 呼び出しだけで数十 KB の JSON メタデータが返り、以降の全ターンで再送され続けるためです。

### 3. `salesforce_search_all` はページネーションや `limit` をサポートしていますか？
いいえ、`inputSchema` をプローブした結果、`salesforce_search_all` にはトップレベルの `limit` パラメータが存在しません。件数制限が必要な場合は `limit` と明示的な `fields` プロジェクションをサポートする `salesforce_query_records` を使用し、`16KB` 切り詰めガードを有効にしてください。

### 4. Salesforce では `Terse` と `hardfence mcp-diet` を併用すべきですか？
はい、ワークフローで `16KB`〜`50KB` 規模の大規模 SOQL クエリ配列（`salesforce_query_records`）やカスタムフィールドメタデータを頻繁に調査する場合に有効です。`mcp-diet` が 1 ターン目スキーマを `94.7%` 削減（`7,351 → 387` tok）し、`Terse` が第 2 層出力の重複 CRM キーを可逆的に排除します。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリの CRM・運用ベンチマーク：[HubSpot MCP](../tools/hubspot.md) | [Slack MCP](../tools/slack.md) | [Gmail MCP](../tools/gmail.md) | [Stripe MCP](../tools/stripe.md) | [PostgreSQL MCP](../tools/postgresql.md)
