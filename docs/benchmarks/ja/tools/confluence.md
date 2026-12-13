# Confluence MCP トークンベンチマーク：13,784 トークン、FastMCP メタデータ負荷と `mcp-compressor` vs `mcp-diet`

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [簡体字中国語](../../zh-CN/tools/confluence.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

Confluence の認証情報で `sooperset/mcp-atlassian` を起動すると、**35 個の `confluence_*` ツール** が登録され、1 ターン目に **13,784 トークン/ターン** を消費します。同一サーバー内で Jira も同時に有効化すると、合算フットプリントは **98 ツール（36,274 トークン/ターン）** へと跳ね上がります。実際の `tools/list` 出力を解析すると、FastMCP 特有の明確な原因が浮かび上がります。Confluence ペイロード全体の **約 20%（`2,737` トークン）** が、パラメータ定義が始まる前の純粋なラッパーおよびプロトコルメタデータ（`outputSchema`、`_meta`、`annotations`、`title`）で消費されているのです。

---

## データソースとベースライン計測値

| 評価項目 | 実測値 | 補足・算出方法 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | `mcp_probe.probe_server`：`CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **公開ツール数** | **35** | Confluence 専用モード（`confluence_*`）。Jira + Confluence 併用時は 98 ツール（`36,274` tok） |
| **生スキーマフットプリント（第 1 層）** | **13,784 トークン / ターン** | **1 ツールあたり平均 394 トークン** |
| **最小化後のスキーマフットプリント** | **6,345 トークン / ターン** | メタデータノイズと冗長な散文の除去で **-54.0%** 削減 |
| **折りたたみ後コスト（`mcp-diet`）** | **387 トークン / ターン** | 第 1 層を **97.2%** 削減（毎ターン `13,397` トークン節約） |
| **主な肥大化診断タグ** | `Verbose prose`、`Tool sprawl` | FastMCP の `outputSchema`/`_meta`/`annotations`/`title` だけで `2,737` トークン（**19.9%**） |

---

## 第 1 層スキーマ診断：19.9% の FastMCP メタデータ負荷 + 35 ツールの乱立

OpenAPI に直結した [Notion MCP](../tools/notion.md)（`93.8%` が `inputSchema` 内部）とは異なり、Confluence の `sooperset/mcp-atlassian` サーバーは `minify_tool_schema()` によるスキーマ最小化だけで **全体の 54.0%（13,784 → 6,345 トークン）** を削減できます。これは 1 ターン目重量のほぼ半分が非構造的なメタデータと複数段落の docstring であるためです。

1. **`2,737` トークン（19.9%）の FastMCP ラッパーノイズ：** 35 ツールすべてに、FastMCP が入力以外の 4 つのフィールドを注入しています。
   - `outputSchema`（`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`）：全ツールがラップ済み文字列を返すことを示すためだけで **`1,152` トークン** を消費。
   - `_meta.fastmcp.tags`：内部タグ配列で **`855` トークン**。
   - `annotations`：ヒント用ブール値で **`556` トークン**。
   - `title`：重複した表示タイトルで **`174` トークン**。
2. **`2,109` トークンの説明文 + 35 ツールの乱立：** トップレベル `description` が `2,109` トークン、`inputSchema` が `7,679` トークン（最大深度 4、enum は 1 個 / 5 値）を占めています。設計ドキュメントを 1 件読みたいだけでも、添付ファイル、ページ制限、コメント、インラインコメント、テンプレート、履歴、ラベル関連ツールがすべて最初から読み込まれます。
3. **Jira + Confluence 同時有効化による倍増：** Jira と Confluence を両方有効にして `mcp-atlassian` を動かすと `63 + 35 = 98` ツール（`36,274` トークン/ターン）となり、Cursor の 40 ツール上限を約 2.5 倍超過します。

### `sooperset/mcp-atlassian`（Confluence モード）の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | コンテンツ形式ガイド、親/スペース規則 + FastMCP `outputSchema`/`_meta` ラッパー |
| `confluence_update_page` | **818** | 474 | バージョン増分警告、軽微な編集フラグ、ストレージ形式注記 |
| `confluence_upload_attachment` | **785** | 277 | マルチパート/ファイルパス手順とメタデータ負荷（最小化で **-64.7%**） |
| `confluence_get_attachments` | **699** | 244 | ページネーション/フィルタ説明 + `outputSchema` と `_meta` ラッパー肥大化 |
| `confluence_search` | **644** | 165 | 散文内の CQL 構文例（docstring とメタデータ除去で **-74.4%**） |

---

## 第 2 層（`tools/call`）の応答肥大化リスク

エンタープライズ向け Confluence Wiki は、ツールが呼び出されると深刻な第 2 層応答リスクを引き起こします。

1. **XHTML Storage Format とマクロ膨張（`confluence_get_page`）：** Confluence ページはリッチレイアウト、Jira 課題一覧マクロ、ステータスロゼンジ、横幅の広い HTML テーブル、インラインコメントマーカーを冗長な XHTML Storage Format で保存しています。アーキテクチャ RFC ページ 1 件だけで容易に `25KB〜60KB` を超えます。
2. **再帰ツリーと差分ダンプ（`confluence_get_space_page_tree`、`confluence_get_page_history`、`confluence_get_page_diff`）：** スペース全体のページツリーや複数リビジョン間の差分を取得すると、数百件のページ ID、祖先チェーン、生の HTML 差分塊が会話履歴に溢れかえります。

**実践的な第 2 層対策：**
- 対象ページ ID を特定するためのツリー取得や検索呼び出しでは、`include_content=false` を指定します。
- `confluence_get_attachments` と `confluence_get_comments` は厳密にページングし、スペース全体のツリーをダンプするのではなく `confluence_get_page_children` で段階的に確認します。
- マクロを多く含む XHTML ページがコンテキスト履歴を静かに圧迫しないよう、`mcp-diet` の `>16KB` 切り詰めガード（または 20,000 文字超に対する Atlassian `mcp-compressor --shrinkfit`）を有効にしておきます。

---

## MCP トークン削減ソリューション 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | ローカルミドルウェア不要で Claude プロンプトキャッシュを維持 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70〜97%** 削減 | Rust コア、Python / TS / Rust パッケージ + CLI | ネイティブ Streamable HTTP/OAuth 対応 + `--shrinkfit`（>20k 文字） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | Tool Poisoning Attack（TPA）隔離と SARIF スキャン |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker ゲートウェイ + バックエンド DB + Web GUI | Atlassian Wiki サーバーをコーディング用ワークスペースから分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON 出力を **40〜80%+** 削減 | Python `terse-mcp` 透過 `stdio` プロキシ | 検索・添付ファイル JSON 一覧に対する可逆構造圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Confluence で **97.2%** 削減（`13,784 → 387` tok/ターン） | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | 依存ゼロ `<0.2ms` BM25 折りたたみ + `16KB` 上限 + `token-autopsy` |

### Confluence における `mcp-compressor` と `hardfence mcp-diet` の選び方

そもそも Atlassian Labs は Confluence や Jira のような巨大なエンタープライズカタログ向けに `mcp-compressor` を開発しているため、比較軸は非常に明確です。

- **Atlassian `mcp-compressor` を選ぶべきケース：** **リモート Streamable HTTP、SSE、または OAuth 経由で Atlassian Cloud / Rovo** に接続する場合や、ローカル・リモート両方のエンドポイントに対して Rust 製の段階的説明文圧縮と `--shrinkfit`（20,000 文字超の復元可能な短縮）を求める場合。
- **`hardfence`（`mcp-diet` + `token-autopsy`）を選ぶべきケース：** `sooperset/mcp-atlassian` をローカルの `stdio` 上で実行し、外部バイナリや依存関係ゼロ（純粋 Python 3.11+ 標準ライブラリのみ）を望み、他のローカル MCP と合わせて **97.2%** の折りたたみ（`13,784 → 387` tok/ターン）と、プロンプトキャッシュ崩壊を特定するオフライン `token-autopsy` 監査を活用したい場合。**率直なトレードオフ：** 現時点で `mcp-diet` は `stdio` 専用（Web GUI なし、リモート Streamable HTTP や OAuth プロキシ非対応）で **Python 3.11+** が必須であり、Terse のような可逆エンコードではなく `>16KB` のハード切り詰めガードを適用します。
- **その他 4 つの選択肢：** **Anthropic Tool Search（`defer_loading`）** は Claude 専用ユーザー向け、**`mcpproxy-go`** は混在するサードパーティカタログへの TPA 隔離を追加、**MetaMCP** は Web GUI ワークスペースで純粋なコーディングプロファイルから Confluence を切り離し、**Terse** は大規模な構造化 CQL 結果配列を照会する場合に下層へ組み合わせられます（ただし生の XHTML 本文塊よりも JSON 構造に対して効果が高く、単体では `13,784` トークンの第 1 層負担はそのまま残ります）。

---

## 60 秒 CLI セルフ監査と実践プレイブック

ローカルの `mcp-atlassian` スキーマ重量（Confluence 単体または Jira + Confluence 併用）をオフラインで実測します。

```bash
uvx hardfence mcp-audit
```

過去のセッション履歴から、1 ターン目スキーマ肥大化と `confluence_get_page` の XHTML 再送急増のどちらが主因かを調査します。

```bash
uvx hardfence autopsy --days 7
```

1. **第 1 層アクション：** `mcp-atlassian` を `mcp-diet`（`387` tok/ターン）、`mcp-compressor`（Streamable HTTP/OAuth 向け）、または Claude `defer_loading` で折りたたみます。
2. **第 2 層アクション：** 検索やツリー取得には `include_content=false` を使い、マクロの多いページを開く際は応答上限（`16KB` または `--shrinkfit`）を有効にしておきます。

---

## よくある質問（FAQ）

### 1. 折りたたみ前でも、なぜ Confluence MCP を最小化するだけで 54.0%（13,784 → 6,345）も削減できるのですか？
`sooperset/mcp-atlassian` は FastMCP で構築されており、35 ツールすべてに `outputSchema`（`1,152` トークン）、`_meta.fastmcp.tags`（`855` トークン）、`annotations`（`556` トークン）、`title`（`174` トークン）——合計 **2,737 トークン（19.9%）** の純粋なラッパーノイズ——と `2,109` トークンの説明用散文を付与しているためです。さらに `mcp-diet` で折りたためば **97.2%** 削減の **387 トークン/ターン** になります。

### 2. `mcp-atlassian` で Confluence と Jira の両方を有効にするとどうなりますか？
ツール数が 35（`13,784` トークン）から **98 ツール（`36,274` トークン/ターン）** へ急増し、`mcp-diet`、`mcp-compressor`、`mcpproxy-go` といった BM25 折りたたみプロキシを通さない限り Cursor の 40 ツール上限を突破してしまいます。

### 3. Confluence には Atlassian `mcp-compressor` と `hardfence mcp-diet` のどちらを使うべきですか？
リモートの Atlassian Streamable HTTP/OAuth サーバーに接続する場合や復元可能な `--shrinkfit`（>20k 文字）が必要な場合は **`mcp-compressor`** を使ってください。ローカルで `uvx mcp-atlassian` を `stdio` 経由で動かし、Python 3.11+ 上で外部依存ゼロと統合された `token-autopsy` セッション診断を求める場合は **`hardfence mcp-diet`** を選択してください。

### 4. スキーマを折りたたんだ後も、1 回の `confluence_get_page` 呼び出しが大量のトークンを消費するのはなぜですか？
Confluence がレイアウトタグ、埋め込み Jira/ステータスマクロ、巨大な HTML テーブルを含む生の XHTML Storage Format を返却するためです。必ず先に `include_content=false` で CQL 検索を絞り込み、`16KB` 切り詰めを有効にして巨大マクロダンプを遮断してください。

---

## 関連ベンチマーク・ナビゲーション

- **フラッグシップ総表：** [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ別横断比較：** [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク：** [Notion MCP](../tools/notion.md) ・ [GBrain MCP](../tools/gbrain.md) ・ [Google Drive MCP](../tools/google-drive.md)
- **ディレクトリ：** [日本語ベンチマーク一覧](../index.md)
