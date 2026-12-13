# n8n MCP（`czlonkowski/n8n-mcp`）トークンベンチマーク：ワークフローグラフスキーマ、46 個の enum と 13,530 トークンを 97.1% 削減する方法

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [簡体字中国語](../../zh-CN/tools/n8n.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

`czlonkowski/n8n-mcp` を使ってワークフロー作成、ノード探索、テンプレート検索、実行デバッグを自動化すると、AI コーディングアシスタントが強力な n8n オーケストレーターになりますが、有向ノードグラフを JSON Schema 内にモデリングすることには大きな構造コストが伴います。`n8n-mcp@2.106.0` に対する **公開リポジトリスキーマ抽出** では、ワークフローを 1 つも検査しないうちから **29 ツール** が **毎ターン 13,530 トークン**（**1 ツールあたり平均 467 トークン**）を消費しています。

そのスキーマの **75.2%**（`10,179` トークン）が削りやすい散文ではなく、深くネストされた `inputSchema` ツリーと `46` 個の enum 内部に存在するため、スキーマ最小化だけでは **33.6%**（`13,530` → `8,989` トークン）しか下がりません。`czlonkowski/n8n-mcp` を `hardfence mcp-diet` で折りたたむことで、常駐の 1 ターン目フットプリントを **387 トークン/ターン**（**-97.1%**）へ圧縮できます。

---

## データソースと定量サマリー

| 評価項目 | 抽出値 | 根拠・計測手法 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出** | 公開リポジトリおよび npm ビルド成果物からの静的抽出 |
| **対象リポジトリ** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp`（コミット `12fa823e7c5053fb3d739394ac2cb81400688846`、`n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`） |
| **公開ツール数** | `29` | ノードカタログ検索、テンプレート検索、データテーブルおよびワークフロー管理ツール群 |
| **生スキーマトークン（初期）** | `13,530` tok/ターン | トップレベル `description` `2,800` + `inputSchema` `10,179`（75.2%）、`236` プロパティ |
| **1 ツールあたり平均トークン** | `467` tok | ワークフローグラフ AST と `46` 個の enum（合計 `213` 値）が押し上げ要因 |
| **最小化後のスキーマトークン** | `8,989` tok/ターン | 構造的な enum とグラフが支配的なため `minify_tool_schema()` では **-33.6%** に留まる |
| **折りたたみ後トークン（`mcp-diet`）** | **`387`** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネルにより **97.1% 削減** |
| **主な肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 深度 7 の `nodes[]`/`connections{}` スキーマ + 13 アクションのデータテーブル enum |

---

## なぜ `czlonkowski/n8n-mcp` は初期 13,530 トークンを消費するのか（第 1 層分析）

`dist/mcp/tools.js` と `tools-n8n-manager.js` を調べると、n8n 自動化スキーマが単純なテキスト削減に抵抗する理由が明確になります。

1. **ワークフローグラフとデータテーブルのスキーマ（`Deep schemas`、`inputSchema` が `10,179` トークン）：**
   - `n8n_create_workflow`（生 `845` / 最小化後 `646` tok）は `nodes[]`、`connections{}`、ワークフロー実行 `settings` enum を定義する **33 プロパティ** を持ち、**JSON 深度 `7`** に達します。
   - `n8n_manage_datatable`（生 `987` / 最小化後 `708` tok）も **深度 `7`** に達し、`21` プロパティ、型付きカラム enum、そして **13 アクションの `action` enum**（`createTable`、`listTables`、`getTable`、`updateTable`、`deleteTable`、`getRows`、`insertRows`、`updateRows`、`upsertRows`、`deleteRows` 等）を詰め込んでいます。
   - `n8n_test_workflow`（生 `995` / 最小化後 `561` tok）は Webhook、チャット、フォームトリガーのテスト用に `16` プロパティと `4` 個の enum（`14` 値）を持ちます。
2. **合計 213 値に及ぶ 46 個の enum（`Redundant enums`）：** 読み取り専用の検索ツールですら重い enum を抱えています。`search_templates`（`792` トークン）は合計 **27 値** の `4` 個の enum（`searchMode`、`fields`、`task`、`complexity`）を埋め込んでおり、`n8n_workflow_versions`（`846` トークン）は 6 モード（`list`、`get`、`rollback`、`delete`、`prune`、`diff`）を説明する `981` 文字の記述を含んでいます。
3. **最小化が -33.6% で止まる理由：** 解説文を削除して `13,530 → 8,989` トークンまで削っても、回避不能なグラフ構造と enum 値が約 `9,000` トークン残ります。1 ターン目のオーバーヘッドを `400` トークン未満に落とせるのは遅延折りたたみ（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、または `defer_loading`）だけです。

### `czlonkowski/n8n-mcp` の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` プロパティ + `4` トリガー/モード enum（`14` 値） |
| `n8n_manage_datatable` | `987` | `708` | 深度 `7`、`21` プロパティ、**13 アクション enum** + 型付きカラム定義 |
| `n8n_workflow_versions` | `846` | `452` | `981` 文字の 6 モード（`list`/`get`/`rollback`/`delete`/`prune`/`diff`）説明文 |
| `n8n_create_workflow` | `845` | `646` | 深度 `7` のワークフローグラフ（`33` プロパティにまたがる `nodes[]`、`connections{}`、`settings` enum） |
| `search_templates` | `792` | `592` | 合計 `27` 値の `4` 個の enum（`searchMode`、`fields`、`task`、`complexity`） |

---

## 第 2 層のコストリスク：20〜80KB のノードグラフダンプと実行トレース

n8n エージェントにおいては、**第 2 層（`tools/call` 応答ペイロード）** が第 1 層以上に大きなトークン増幅要因になることが少なくありません。

- **フィルタ無しの完全ワークフローおよびテンプレートグラフ（`n8n_get_workflow`、`get_template`）：** `n8n_get_workflow` と `get_template` のどちらにも、スキーマ上に `limit` や `fields` プロジェクションパラメータが存在しません。30 ノード規模の本番ワークフローやコミュニティテンプレートを 1 件取得するだけで、全ノードの `parameters`、クレデンシャル参照、付箋 Markdown、キャンバス座標、`typeVersions` を含む **ノード JSON グラフ全体** が返却され、1 回の呼び出しで日常的に **20KB〜80KB の JSON** が生成されて以降の全編集ターンで再送され続けます。
- **無制限の実行履歴とノードメタデータペイロード（`n8n_executions`、`get_node`、`n8n_manage_datatable`）：** 厳格な件数上限なしで `n8n_executions` を呼ぶと失敗実行のノード単位入出力 JSON 全体が返却され、`get_node` は `detail` と `maxPropertyResults` を制限しない限り巨大なプロパティカタログをダンプし、`n8n_manage_datatable(action="getRows")` も巨大なデータテーブル行配列を吐き出す可能性があります。

### n8n MCP の実践的な第 2 層対策

1. **増分差分更新（`n8n_update_partial_workflow`）を優先する：** 完全なワークフロー JSON グラフを何度も取得して書き換えるのではなく、ワークフローの読み取りは最小限にとどめ、`n8n_update_partial_workflow` で狙いを定めたパッチ操作を適用します。
2. **診断とテーブルに対する厳格な上限を徹底する：** `n8n_executions` では `limit`、`itemsLimit`、`errorItemsLimit` を指定し、`get_node` では `detail` と `maxPropertyResults` を制限し、`search_templates` では絞り込んだ `fields` + `limit` を渡し、`n8n_manage_datatable` では `limit`/`cursor` とともに `returnType="id"` または `"count"` を使用します。
3. **`16KB` 切り詰めまたは Terse で履歴を保護する：** `czlonkowski/n8n-mcp` を `hardfence mcp-diet` でラップすると 1 ターン目が `387` トークン（`-97.1%`）に下がり、想定外の `n8n_get_workflow` ダンプが発生しても確定的な `>16KB` 安全切り詰めが作動します。複数行のデータテーブルや実行配列を欠損なく頻繁に確認する場合は、可逆構造圧縮のために **Terse** を併用してください。

---

## n8n ワークフロー向け MCP トークン削減ツール 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Claude API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | Claude Code 専用のワークフロー構築で追加ミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70%〜97%** 削減 | Rust コア、Python / TS / Rust CLI + HTTP | リモート HTTP 版 n8n MCP エンドポイント接続時に有効（`--shrinkfit` >20k 文字） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | n8n とコミュニティ MCP 併用時の BM25 遅延検出 + TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + Web GUI | `"Automation Ops"` をコーディング環境から GUI で分離（有効時は `13.5k` ロード） |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON を **40%〜80%+** 削減（GitHub API で 59.1%） | Python `terse-mcp` 透過プロキシ | 反復する `n8n_executions` & `n8n_manage_datatable` JSON 配列を可逆的に重複排除 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | n8n で **97.1%**（`13,530 → 387`）、5 サーバー基準（`193` ツール、`99,331 → 387`）で **99.6%** | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | `13,530` tok（`29` ツール）を `387` tok へ集約 + `>16KB` 上限 & オフライン `token-autopsy` |

### n8n における `hardfence` の率直なアーキテクチャ上のトレードオフ

- **ローカル `stdio` 専用（Web GUI やリモート HTTP プロキシなし）：** `hardfence mcp-diet` は Python `3.11+` を必須とし、ローカル `stdio` サーバー（`npx -y n8n-mcp`）を対象としています。n8n MCP サーバーを Streamable HTTP / SSE 認証の背後でリモート運用している場合は、**Atlassian `mcp-compressor`**、**`mcpproxy-go`**、または **MetaMCP** を使用してください。
- **`>16KB` 切り詰めにより巨大なワークフロー JSON が分割される：** 40KB の `n8n_get_workflow` ノードグラフをそのままコンテキストに載せる必要がある場合、`hardfence` の `16KB` ハード切り詰めガードがヒント付きで応答をカットします。その場合は第 1 層の折り畳みプロキシと **Terse** を組み合わせるか、サブワークフロー単位での取得や `n8n_update_partial_workflow` を活用してください。

---

## 60 秒セルフ監査と設定プレイブック

```bash
# 1. CRM、CMS、データベースサーバーと合わせた n8n-mcp の負荷をオフライン計測
uvx hardfence mcp-audit

# 2. 直近 7 日間のログから 20〜80KB の n8n_get_workflow グラフ再送を調査
uvx hardfence autopsy --days 7
```

- **システム横断の自動化スタック：** `czlonkowski/n8n-mcp`（`13,530` tok）を [Home Assistant MCP](../tools/home-assistant.md)（`88,301` tok）、[HubSpot MCP](../tools/hubspot.md)（`11,753` tok）、[Stripe MCP](../tools/stripe.md)（`6,357` tok）と同時にマウントすると、`159` ツールで **合計 `119,941` 生トークン** に達しますが、スタック全体を `mcp-diet` で折りたためば 1 ターン目スキーマが **387 トークン/ターン** になります。

---

## よくある質問（FAQ）

### 1. なぜ `czlonkowski/n8n-mcp` はわずか 29 ツールで 13,530 トークンも消費するのですか？
全体の **75.2%**（`10,179` トークン）が、`n8n_test_workflow`、`n8n_manage_datatable`、`n8n_create_workflow` などのツールにまたがる深くネストされた `inputSchema` ワークフロー/データテーブルグラフ（深度最大 `7` の `nodes[]`、`connections{}`）と、**合計 `213` 値を持つ `46` 個の enum** の内部に存在するためです。

### 2. ツール説明文を削るだけでは `n8n-mcp` のスキーマコストを解決できないのはなぜですか？
解説用の散文を削除しても、`minify_tool_schema()` 後に構造的な JSON グラフスキーマと enum リストが **`8,989` トークン**（-33.6%）残るためです。`mcp-diet` で折りたたむ（`387` トークン、**-97.1%**）ことで、未使用のスキーマを 1 ターン目から完全に取り除けます。

### 3. なぜ `n8n_get_workflow` はセッション途中で巨大なトークン急増を引き起こすのですか？
`n8n_get_workflow` と `get_template` のスキーマには `fields` も `limit` パラメータも存在しないため、複数分岐を含むワークフローを取得すると `20KB〜80KB` のノードグラフ JSON 全体がコンテキストに投入され、以降の毎ターンで再送されるためです。編集には `n8n_update_partial_workflow` を優先してください。

### 4. 大規模な n8n ワークフローの編集と実行ログ検査を両立するには、どの組み合わせが最適ですか？
第 1 層を `hardfence mcp-diet`、**Atlassian `mcp-compressor`**、または Anthropic `defer_loading` で折りたたんで `13,530` トークンのコールドスタート税を解消し、実行履歴やデータテーブルを照会する際は厳格な `limit` / `itemsLimit` / `detail` 上限を指定してください（必要に応じて上層に **Terse** を併用します）。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリのベンチマーク：[Home Assistant MCP](../tools/home-assistant.md) | [HubSpot MCP](../tools/hubspot.md) | [Stripe MCP](../tools/stripe.md) | [Shopify Dev MCP](../tools/shopify.md)
