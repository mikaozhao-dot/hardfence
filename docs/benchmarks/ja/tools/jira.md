**言語：** [English](../../en/tools/jira.md) | [簡体字中国語](../../zh-CN/tools/jira.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Jira MCP トークン消費ベンチマーク：63 ツールで毎ターン 22,490 トークンと FastMCP メタデータ肥大化の解剖

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリリンクを公平に評価しており、`hardfence` 自身の制約（`stdio` 専用でリモート HTTP/OAuth 非対応、Python `>=3.11` 必須、`16KB` ハード切り詰めなど）も隠さず記載しています。ローカル実測値はすべて `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

Jira はエンタープライズのスプリント計画、インシデント追跡、リリースコンプライアンスの中核を担っており、`sooperset/mcp-atlassian` は開発ワークフローで最も広くインストールされている MCP サーバーの 1 つです。ところが Jira 専用認証情報のみを与えて `mcp-atlassian` を実測すると、見えにくい Turn 1 の固定コストが判明します。**JQL クエリを 1 本も実行しないうちから、`63` ツールが毎ターン `22,490` 入力トークンを消費するのです**。この時点で Cursor の `40` ツール上限を即座に超過しており、同じサーバーに Confluence 認証情報も与えるとさらに `35` 個の `confluence_*` ツール（`13,784` トークン増）が追加され、単一プロセスだけで `36,200` トークン/ターンを突破します。

---

## データソース境界と実測サマリー

- **データソース**：**`実機ワークステーション実測`**（`local_measured`）
- **検証根拠（`evidence_ref`）**：ローカル `stdio` プローブ（`mcp_probe.probe_server`）：`JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **決定論的トークン計算式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **サーバー変種の注記**：本実測は **Jira のみ**の認証情報で起動した `sooperset/mcp-atlassian`（`63` 個の `jira_*` ツール）を対象としています。同一 `mcp-atlassian` プロセスに Confluence 認証情報を追加すると `35` 個の `confluence_*` ツール（`13,784` 生トークン）が追加されます。一方、Atlassian 公式のリモート Rovo MCP サーバーはローカル `stdio` ではなくリモート Streamable HTTP + OAuth で動作します。

| 実測指標 | 数値 | 補足 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **63** | Cursor の `40` ツール上限を超過（`1.58` 倍）、OpenAI / VS Code の `128` 上限未満 |
| **生スキーマ重量（`raw_tokens`）** | **22,490** tok/ターン | Turn 1 で `112,762` バイトの生 UTF-8 JSON を送信 |
| **1 ツールあたり平均（`avg_tokens_per_tool`）** | **357** tok/ツール | FastMCP ラッパーメタデータと複数段落の docstring により増加 |
| **最小化後重量（`minified_tokens`）** | **11,249** tok/ターン | `minify_tool_schema()` で `-50.0%` 削減しても 63 ツールは露出したまま |
| **折り畳みプロキシ重量（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 総削減率（`reduction_pct`）** | **-98.3%** | `22,490 -> 387` トークン/ターン |
| **肥大化診断タグ（`bloat_tags`）** | `Verbose prose`, `Tool sprawl` | `>4,500` トークンの FastMCP メタデータ ＋ `3,004` トークンの説明文 |

基準となる 5 サーバー構成のワークステーション実測値（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **5 サーバー合計 193 ツール、99,331 tok/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**）と比較すると、Jira 単体設定の `mcp-atlassian`（`22,490` tok）だけでも Confluence ツールを有効化する前からローカルの `comfy-mcp` サーバー（`39` ツール ≈ `19,341` tok/ターン）を上回っています。

---

## なぜ Jira MCP は毎ターン 22,490 トークンを消費するのか：2 層コスト分解

### 第 1 層：FastMCP 定型メタデータ、RST ドキュメント、16 ツールセット群

肥大化の大半が `outputSchema` による `linear` とは異なり、`sooperset/mcp-atlassian` の `22,490` トークン消費は 3 つの異なる仕組みに分散しています。

1. **FastMCP フレームワークのメタデータ（63 ツール合計で `>4,500` トークン）**：`mcp-atlassian` は FastMCP で構築されているため、ほぼすべてのツールが定型ブロックを繰り返し出力します。
   - **`63` ツール中 `61` ツール**に付与された `x-fastmcp-wrap-result: true` 付きの `outputSchema`（**`2,196` トークン**）
   - **`63/63` ツール**に付与された `_meta.fastmcp.tags`（**`1,295` トークン**）
   - **`63/63` ツール**に付与された `annotations`（`readOnlyHint`、`destructiveHint` 等：**`1,006` トークン**）
   - **`63/63` ツール**に付与された `title` 文字列
2. **冗長な Docstring とインライン構文マニュアル（説明文合計 `3,004` トークン）**：各ツールの docstring が小型の Jira ユーザーガイドを兼ねています。たとえば `jira_update_proforma_form_answers` は Python サンプルペイロードと `⚠️ KNOWN LIMITATION - DATETIME fields` ブロックを含む `1,854` 文字の reStructuredText / Markdown docstring を埋め込んでおり、生 `829` トークンを消費します（最小化後は `167` トークンで、文章削除だけで `80%` 削減）。また `jira_update_issue`（`4,286` バイト）は 12 個のパラメータにわたって `{expand:Title}...{expand}` Wiki マークアップ例、`customfield_10014`、`attachments_base64` の説明を詰め込んでいます。
3. **16 個の `toolset:jira_*` 管理サーフェス**：カタログは `jira_issues`（`10` ツール）、`jira_projects`（`10`）、`jira_agile`（`8`）、`jira_service_desk`（`6`）、`jira_links`（`5`）、`jira_forms`（`3`）、`jira_watchers`（`3`）、`jira_versions`、`jira_changelogs`、`jira_dev_info` にまたがります。エージェントがスプリントチケットの閲覧とステータス更新しか行わなくても、毎ターン ProForma フォーム編集や Jira Service Desk キューのスキーマを読み込むことになります。

#### `sooperset/mcp-atlassian`（Jira のみ）の最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン | 最小化後トークン | 主なコスト要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1,210** | **497** | 12 パラメータ（`fields`, `additional_fields`, `attachments`, Wiki `{expand}` 長文）を持つ `4,286` バイトスキーマ ＋ FastMCP ラッパー |
| 2 | `jira_get_issue` | **1,030** | **482** | `501` 文字の docstring ＋ 10 パラメータ（`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`） |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | インライン Python スニペットと日付制約警告を含む `1,854` 文字の RST/Markdown docstring（最小化で `-79.9%`） |
| 4 | `jira_search` | **674** | **354** | JQL 構文例、`fields`/`expand`/`projects_filter` オプション、FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | 複数フィールド起票スキーマ、カスタムフィールド案内、FastMCP メタデータ |

待ち時間の長い作業（ビルド実行、CI ステータス確認、PR レビュー待ちなどで 5 分を超える場合）では Anthropic/OpenAI の Prompt Cache TTL が失効し、`22,490` トークンがキャッシュ書き込み課金として繰り返し発生します。さらに Cursor ユーザーは最初から `40` ツール制限の壁に直面します。

### 第 2 層：`tools/call` の JQL、ADF、`*all` ペイロード肥大化

エージェントが `jira_search` や `jira_get_issue` を呼び出した瞬間から第 2 層が効いてきます。`fields="*all"` を渡す（あるいは `fields` フィルタを省略する）と、Atlassian Document Format（ADF）ツリー、レンダリング済み HTML、ユーザーのアバターやタイムゾーン情報、ワークフロー遷移配列、SLA タイマー、数十個の `customfield_*` キーを満載した巨大な Jira JSON ドキュメントが返却されます。`jira_batch_get_changelogs` を呼んだり未絞り込みの JQL 検索ページを取得したりすると、`10,000–50,000+` トークンの反復 JSON が会話履歴に注入され、以降のすべてのターンで再送され続けます。

---

## 主要 6 つの MCP トークン削減ツールの公平な比較

ここでエコシステム上の興味深い構図があります。実は **Atlassian Labs** 自身が、Jira や Confluence のような巨大な Atlassian ツール群の課題を解決するために `mcp-compressor` を開発しています。以下では 6 つの実在ソリューションを同じ基準で比較します。

| ソリューション | 主な対象層 | ライセンスと出典 | ランタイムとトランスポート | 仕組みと公開インターフェース | 検証済み削減効果 | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ（[Anthropic 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code サーバー側（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Anthropic API & Claude Code にロックイン（Cursor、Codex CLI、Antigravity 非対応）；第 2 層レスポンス圧縮なし |
| **Atlassian Labs `mcp-compressor`** | 第 1 層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード；段階的圧縮 + オプション `--shrinkfit`（20,000 文字超） | 初期ロードを **70%–97%** 削減 | ネイティブ Rust/PyO3/napi-rs 依存；オフラインの非 MCP セッション課金監査や Prompt Cache 崩壊診断なし |
| **`mcpproxy-go`** | 第 1 層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 単一 Go バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ Tool Poisoning Attack (TPA) 隔離 & SARIF | 高い初期 BM25 削減（Cursor 40 上限を回避） | デーモン管理 + 隔離承認フローにより導入負荷が増加；第 2 層の可逆 JSON 圧縮なし |
| **MetaMCP** | 第 1 層：ワークスペース分離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグル、メタデータ上書き | 手動分割・トグル粒度に依存 | Docker/Node.js + DB が必要；アクティブワークスペース内でターンごとの BM25 折り畳みなし；上流 README でメンテナンス遅延を記載 |
| **Terse** | 第 2 層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`、往復検証済み）+ 呼び出し間差分 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | **第 1 層スキーマを折り畳まない**（第 1 層ツールと併用しない限り Jira 63 ツール / `22,490` tok が毎回読み込まれる） |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリのみ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 制限 + `token-autopsy` | Jira を **98.3%** 削減（`22,490 -> 387`）、5 サーバー構成で **99.6%**（`99,331 -> 387`） | **`stdio` 専用**（Atlassian のリモート Rovo HTTP/OAuth エンドポイントはプロキシ不可）；**Python `>=3.11`** 必須；Terse 型可逆シリアライズではなく **`16KB` ハード切り詰め** |

### トランスポートに関する率直な補足：ローカル `mcp-atlassian` vs リモート Atlassian Rovo MCP

- **`sooperset/mcp-atlassian` をローカル `stdio`（`uvx mcp-atlassian`）で実行する場合**：**`hardfence mcp-diet`** は外部依存ゼロで全 63 ツール（Confluence 有効時は 98 ツール）を `387` トークン/ターン（Jira 単体で `-98.3%`）に折り畳み、暴走した JQL ダンプも `16KB` で抑止できます。
- **Atlassian 公式のリモート Rovo MCP（`Streamable HTTP` + `OAuth`）を標準採用している場合**：`mcp-diet` は厳密に `stdio` 専用であるため、**`hardfence` は前段に配置できません**。この構成では **Atlassian Labs `mcp-compressor`**（ネイティブ HTTP/OAuth + `--shrinkfit` 対応）または **`mcpproxy-go`** が適切な選択肢になります。

---

## 60 秒 CLI セルフ監査と意思決定ガイド

ネットワーク通信ゼロのローカル監査を実行して、ご自身の `mcp-atlassian`（特に Confluence や Bitbucket の認証情報も同時に読み込んでいる場合）の正確なフットプリントを確認してください。

```bash
# 1. 有効なローカル stdio MCP スキーマをオフラインで計測
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッションログからスキーマキャッシュミス vs 巨大 JQL レスポンスを分析
uvx hardfence autopsy --days 7
```

**実践的な Jira コスト削減チェックリスト：**
1. **第 1 層を絞る**：Service Desk や ProForma フォームを一切使わない場合は `mcp-atlassian` の `--enabled-tools` / `ENABLED_TOOLS` でツールを絞るか、サーバー全体を **`hardfence mcp-diet`**、**`mcp-compressor`**、または **`mcpproxy-go`** でラップして Cursor 側に `63` ツールではなく `2–5` ツールのみを見せるようにしてください。
2. **プロンプトと呼び出しで第 2 層を絞る**：`jira_search` や `jira_get_issue` では `*all` ではなく明示的な `fields`（例：`summary,status,assignee,priority`）を渡すようエージェントに指示し、大規模なスプリントボードを可逆で取得したい場合は **Terse** を重ねてください。
3. **リモート Rovo HTTP/OAuth の場合**：**`Atlassian Labs mcp-compressor`**（`--shrinkfit` 有効）または Claude 専用なら **`defer_loading: true`** を使用してください。

---

## よくある質問（FAQ）

### 1. Jira では数個の Issue 操作しか使わないのに、なぜ `sooperset/mcp-atlassian` は 22,490 トークンも消費するのですか？
ローカル実測では、アジャイルスプリント、Service Desk キュー、ProForma フォーム、ウォッチャー、バージョン、変更履歴など 16 個の `toolset:jira_*` グループにわたる `63` 個の `jira_*` ツールが登録されていました。そのうち **`>4,500` トークン**はほぼ全ツールに付与された FastMCP ラッパーメタデータ（`x-fastmcp-wrap-result` 付き `outputSchema`、`_meta.fastmcp.tags`、`annotations`、`title`）に由来し、さらに `jira_update_proforma_form_answers` の `1,854` 文字 RST ガイドなど複数段落の docstring が `3,004` トークンを占めています。

### 2. Confluence も有効にした場合、`mcp-atlassian` はどれくらい膨らみますか？
`22,490` トークン（`63` ツール）という数値は Jira のみの認証情報で実測した値です。同一 `mcp-atlassian` プロセスに Confluence の認証情報を追加すると、さらに `35` 個の `confluence_*` ツール（`13,784` 生トークン）が公開され、折り畳み前の合計は `98` ツール・`36,200+` トークン/ターンに達します。

### 3. `hardfence` は Atlassian 公式のリモート Rovo MCP サーバーでも使えますか？
いいえ。`hardfence` の `mcp-diet` プロキシは `stdio` 専用かつ Python `>=3.11` 必須のため、ローカルの `uvx mcp-atlassian`（`stdio`）には使えますが、リモートの Streamable HTTP + OAuth エンドポイントには非対応です。リモート Rovo MCP には、Streamable HTTP と OAuth にネイティブ対応する `Atlassian Labs mcp-compressor` または `mcpproxy-go` をご利用ください。

### 4. なぜ `jira_update_issue` だけで 1,210 トークンも消費するのですか？
`jira_update_issue`（生 `4,286` バイト）は `issue_key`、`fields`、`additional_fields`、`attachments` など 12 個のパラメータに加え、埋め込み Jira マークアップおよび JSON 文字列構文ガイド（`{expand:Title}...{expand}`、`customfield_10014`、`attachments_base64`）、さらに FastMCP の `outputSchema`/`_meta`/`annotations` メタデータをすべて抱えているためです。最小化で `58.9%`（`1,210 -> 497`）削減でき、遅延プロキシ折り畳みを使えば実際に更新が必要になるまで Turn 1 コンテキストから完全に除外できます。

---

## 関連ベンチマーク
- **ベンチマーク一覧**：[日本語ベンチマーク一覧](../index.md)
- **総合マスター表**：[50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[Linear MCP（`77,477` tok）](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
