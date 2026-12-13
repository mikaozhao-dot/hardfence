**言語：** [English](../../en/tools/sentry.md) | [簡体字中国語](../../zh-CN/tools/sentry.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Sentry MCP トークン消費ベンチマーク：79 ツールで毎ターン 90,743 トークンを消費する理由（51.1% が `outputSchema`）

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリリンクを公平に評価しており、`hardfence` 自身の制約（`stdio` 専用でリモート HTTP/OAuth 非対応、Python `>=3.11` 必須、`16KB` ハード切り詰めなど）も隠さず記載しています。ローカル実測値はすべて `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

Sentry を Claude Code、Cursor、Codex CLI、または Antigravity に接続すれば、AI エージェントはコードベースの隣で本番環境のスタックトレース、トレーススパン、アラートルール、Seer AI インサイトを直接参照できます。しかし、[`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) をローカルの `stdio` で実測すると、全 50 ツールの中でも最も衝撃的な数値が浮かび上がります。**わずか `79` 個のツールが、毎ターン `90,743` トークン（ツールあたり平均 `1,149` トークン）を消費するのです**。

これはつまり、**Sentry MCP サーバー 1 つだけで、5 サーバー構成のプロダクション用ワークステーション全体**（`davinci-resolve`、`libtv`、`chrome-devtools`、`editroom`、`gbrain` の合計 `193` ツール = `99,331` tok/ターン）に匹敵するトークンを消費し、`comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）の **`4.69` 倍**に達することを意味します。さらに驚くべきことに、**Sentry の `90,743` トークンのうち半分以上（`46,344` トークン、全体の `51.1%`）は、79 ツール中 72 ツールに付与された `outputSchema` 戻り値型定義**に由来しています。たとえば `get_issue_details` は単一ツールだけで `outputSchema` に **`4,837` トークン**を費やしています。

---

## データソース境界と実測サマリー

- **データソース**：**`実機ワークステーション実測`**（`local_measured`）
- **検証根拠（`evidence_ref`）**：ローカル `stdio` プローブ（`mcp_probe.probe_server`）：`npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **決定論的トークン計算式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（コンパクト UTF-8 JSON に対して算出、本マトリクス全 50 ツール共通）
- **クライアント上限の注記**：`@sentry/mcp-server` は `79` ツールを抱えているため、Git やファイルシステム、ブラウザ系サーバーを 1 つも追加しない段階から **Cursor の `40` ツール上限（`1.98` 倍）**を即座に超過します。

| 実測指標 | 数値 | エンジニアリング上の意味 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **79** | 単体で Cursor の `40` ツール上限の約 `2` 倍に達する |
| **生スキーマ重量（`raw_tokens`）** | **90,743** tok/ターン | Turn 1 時点で `292,632` バイトのコンパクト JSON（200k ウィンドウの約 `45%`） |
| **1 ツールあたり平均（`avg_tokens_per_tool`）** | **1,149** tok/ツール | `davinci-resolve`（`37` ツール = `39,780` tok、ツールあたり `1,075` tok）を上回るツール密度 |
| **最小化後重量（`minified_tokens`）** | **29,804** tok/ターン | `minify_tool_schema()` で `outputSchema` 等を剥離し **-67.2%** 削減してもなお約 `29.8k` が残存 |
| **折り畳みプロキシ重量（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 総削減率（`reduction_pct`）** | **-99.6%** | `90,743 -> 387` トークン/ターン |
| **肥大化診断タグ（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `72/79` ツールの `outputSchema` だけで `46,344` tok（`51.1%`）を占有 |

基準となる 5 サーバー構成ワークステーション（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **5 サーバー合計 193 ツール、99,331 tok/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**）と並べると、Sentry（`90,743` tok）は単一サーバーだけでその 5 サーバー基準全体の **`91.4%`** に達します。

---

## なぜ Sentry MCP は毎ターン 90,743 トークンを消費するのか：`outputSchema` 爆発と第 2 層ダンプ

### 第 1 層：`outputSchema`（`51.1%`）＋ 深さ 6 のアラート・モニター入力定義

`@sentry/mcp-server` の `90,743` 生トークンをトップレベル JSON キー別に分解すると、正確な原因が浮かび上がります。

- **`outputSchema`：`46,344` トークン（`51.1%`）** — **79 ツール中 72 ツール**に付与されており、Sentry API レスポンスオブジェクト（`issue`、`event`、`seer`、`replays`、`suspectCommit`、`sideQuests` など）の網羅的な JSON Schema ミラーを含みます。
- **`inputSchema`：`34,148` トークン（`37.6%`）** — 深さ 5〜6 層のアラートルール、メトリクスモニター、トレース検索スキーマが大部分を占めます。
- **`description`：`5,648` トークン（`6.2%`）**（約 `71` トークン/ツール）。
- **`annotations`：`1,710` トークン（`1.9%`）**、**`title`：`422` トークン**、**`name`：`408` トークン**、**`_meta`：`62` トークン**（2 ツール）。

`minify_tool_schema()` は `inputSchema` の引数定義を `100%` 維持したまま `outputSchema`、`annotations`、`title`、`_meta`、`$schema` メタデータを剥離するため、最小化だけで Sentry のボリュームを **-67.2%（`90,743 -> 29,804` トークン）**削減できます。しかし **`79` ツール分の `29,804` トークンでも毎ターン 200k ウィンドウの約 `15%` を消費し続け**、Cursor の 40 ツール上限にも依然として引っかかります。`outputSchema` の重みと `29.8k` の `inputSchema` カタログを同時に消し去るには、BM25 遅延折り畳み（`hardfence mcp-diet` → `387` トークン/ターン、`-99.6%`）が不可欠です。

#### `@sentry/mcp-server` の最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン | 最小化後トークン | 構造的な肥大化要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5,295** | **308** | `inputSchema` はわずか `321` tok に対し、**`outputSchema` 単体で `4,837` tok（`91.3%`、`16,322` 文字）**を消費し、11 個のネストされた戻り値オブジェクト（`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`）を定義 |
| 2 | `get_alert_rule` | **2,966** | **279** | `inputSchema` `333` tok に対し、`outputSchema` が `2,513` tok |
| 3 | `get_issue_activity` | **2,304** | **257** | `inputSchema` `258` tok に対し、`outputSchema` が `1,957` tok |
| 4 | `get_agent_conversation_details` | **2,209** | **332** | `inputSchema` `345` tok に対し、`outputSchema` が `1,705` tok |
| 5 | `update_alert_rule` | **2,207** | **1,033** | **二重肥大化**：深さ 6 の `inputSchema`（`1,241` tok：`triggers`, `actionFilters`, `addProjectSlugs` 等）**＋** `outputSchema`（`786` tok） |

上位 5 ツールの直後にも約 `2,000` トークン級の重いツールが 5 つ続きます：`get_replay_details`（生 `2,084` / 最小化後 `451`）、`search_traces`（`2,058` / `694`、深さ 5）、`create_alert_rule`（`2,003` / `809`、深さ 6）、`update_metric_monitor`（`1,977` / `954`、深さ 6）、`create_metric_monitor`（`1,956` / `923`、深さ 6）。通常のバグ修正ループでは、ローカルでの再現やテスト再実行に 6 分待つだけで 5 分間の Prompt Cache TTL が失効し、第 1 層が折り畳まれていなければ次のプロンプトで再び `90,743` トークン全額のキャッシュ書き込み課金が発生します。

### 第 2 層：スタックトレース、ブレッドクラム、トレース、リプレイの JSON ダンプ

Sentry は **第 2 層（`tools/call` レスポンス）**でも同様に強烈な負荷を生みます。`get_issue_details`、`get_event_stacktrace`、`get_issue_breadcrumbs`、`search_issue_events`、`get_trace_details`、`get_replay_details`、`get_profile_details` を呼び出して本番エラーを調査すると、深くネストされたスタックフレーム、ソースコード前後行、リクエストヘッダー、ブレッドクラム配列、Seer/スパンツリーが一気に返却されます。一度トランスクリプトに追加された数 KB〜数十 KB の JSON ダンプは、コンパクションまで毎回のコード修正ターンで再送され続けます。

---

## 主要 6 つの MCP トークン削減ツールの公平な比較（Sentry MCP 編）

| ソリューション | 主な対象層 | ライセンスと出典 | ランタイムとトランスポート | 仕組みと公開インターフェース | 検証済み削減効果 | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ（[Anthropic 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code サーバー側（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Anthropic API & Claude Code 専用（Cursor の 40 上限や Codex CLI では使えない）；第 2 層のスタックトレース圧縮はなし |
| **Atlassian Labs `mcp-compressor`** | 第 1 層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード；段階的圧縮 + `--shrinkfit`（20,000 文字超） | 初期ロードを **70%–97%** 削減 | ネイティブ Rust/PyO3/napi-rs 依存；オフラインの非 MCP セッション監査やキャッシュ崩壊診断はなし |
| **`mcpproxy-go`** | 第 1 層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 単一 Go バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 隔離 & SARIF | BM25 による高い削減効果（40 ツール上限を回避） | 常駐デーモン + 隔離承認フローにより運用がやや重くなる；第 2 層の可逆 JSON 圧縮はなし |
| **MetaMCP** | 第 1 層：ワークスペース分離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 単位の分離とツール単位トグル（アラート/モニター CRUD の非表示化など） | 手動分割・トグル粒度に依存 | Docker/Node.js + DB が必要；アクティブワークスペース内で毎ターンの BM25 自動折り畳みは行わない；メンテナンス遅延の注記あり |
| **Terse** | 第 2 層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`、往復検証済み）+ 差分送信 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | **第 1 層スキーマを折り畳まない** — 第 1 層ツールと併用しない限り、Sentry の `90,743` トークン（`outputSchema` `46,344` 含む）は毎回読み込まれる |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリのみ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 制限 + `token-autopsy` | Sentry を **99.6%** 削減（`90,743 -> 387`）、5 サーバー構成で **99.6%**（`99,331 -> 387`） | **`stdio` 専用**（Sentry のリモート HTTP/OAuth `mcp.sentry.dev/mcp` にはプロキシ不可）；**Python `>=3.11`** 必須；可逆エンコードではなく **`16KB`（`16,384 B`）ハード切り詰め** |

### リモート Sentry HTTP/OAuth（`mcp.sentry.dev`）とローカル `stdio`（`@sentry/mcp-server`）の使い分け

Sentry はローカル `stdio` サーバー（`npx -y @sentry/mcp-server --access-token=...`）とリモートホスト型 HTTP/OAuth MCP サーバー（`https://mcp.sentry.dev/mcp`）の両方を提供しています。`hardfence mcp-diet` は**現時点で `stdio` 専用**であり Streamable HTTP や OAuth フローを処理しないため、リモートホスト版 Sentry エンドポイントを利用するチームには **Atlassian Labs `mcp-compressor`**、**`mcpproxy-go`**、または **Anthropic `defer_loading`**（Claude 専用の場合）が適しています。一方、ローカル `stdio` で `@sentry/mcp-server` を運用するチームであれば、`hardfence mcp-diet` により外部依存ゼロで `-99.6%` の第 1 層圧縮（`90,743 -> 387` トークン/ターン）と巨大スタックトレース・ブレッドクラムの `16KB` 自動切り詰めを同時に得られ、必要に応じて `16KB`〜`50KB` 未満の反復的なトレース/イベント JSON 配列を可逆圧縮するために **Terse** を下段に重ねることもできます。

---

## 60 秒 CLI セルフ監査と意思決定マトリクス

トークン消費の主因が Sentry の `outputSchema` 肥大化にあるのか、第 2 層のスタックトレースダンプにあるのかをローカルで監査します。

```bash
# 1. 有効な stdio MCP スキーマをオフラインで計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費の内訳を特定（スキーマプレフィックス vs トレース/スタックトレース再送）
uvx hardfence autopsy --days 7
```

**Sentry 実践判断プレイブック：**
1. **Cursor / Claude Code / Codex / Antigravity でローカル `stdio`（`npx -y @sentry/mcp-server`）を使う場合**：**`hardfence mcp-diet`** でラップし（`90,743 -> 387` tok/ターン、`-99.6%`）、`46,344` トークンの `outputSchema` をすべて排除して Cursor の `40` ツール上限を回避しつつ、暴走トレースダンプを `16KB` で抑えます。
2. **Sentry のリモートホスト型 HTTP/OAuth MCP（`mcp.sentry.dev`）を使う場合**：**Atlassian Labs `mcp-compressor`** または **`mcpproxy-go`**（Claude Code 単体なら Anthropic `defer_loading: true`）を選択してください。
3. **長いマルチスパントレースやイベント一覧を `16KB` 切り詰めなしで調査したい場合**：第 1 層プロキシの下段に **`Terse`** を重ねるか、20,000 文字超の出力を復元可能な `mcp-compressor --shrinkfit` を利用してください。

---

## よくある質問（FAQ）

### 1. `@sentry/mcp-server` はわずか 79 ツールなのに、なぜ 90,743 トークン（平均 1,149/ツール、5 サーバー構成ワークステーション全体に匹敵）も消費するのですか？
ローカルの `stdio` 実測では、**Sentry の `90,743` トークン消費のうち `46,344` トークン（`51.1%`）が `79` ツール中 `72` ツールに付属する `outputSchema` 定義**に由来しています。たとえば `get_issue_details` は単体で **`5,295` 生トークン**に達し、そのうち **`4,837` トークン（`91.3%`）が 11 個のネストされた戻り値オブジェクト（`issue`, `event`, `seer`, `replays`, `suspectCommit` 等）を記述する `outputSchema`** で、`inputSchema` はわずか `321` トークンです。

### 2. なぜ `minify_tool_schema()` で Sentry を `90,743` から `29,804` トークン（`-67.2%`）へ減らしても不十分なことが多いのですか？
`minify_tool_schema()` は `inputSchema` を `100%` 保持したまま `outputSchema`、`annotations`（`1,710` tok）、`title`（`422` tok）、`_meta`、冗長なメタデータを除去するため、即座に `60,939` トークンを削減できます。しかし残った `79` ツール分の深さ 5〜6 層の `inputSchema`（`update_alert_rule` は最小化後も `1,033` tok、`update_metric_monitor` は `954` tok）だけで毎ターン 200k ウィンドウの約 `15%`（`29,804` トークン）を消費し、Cursor の 40 ツール上限にも違反したままです。`mcp_discover` + `mcp_invoke`（`387` トークン、`-99.6%`）へ折り畳むことで、Turn 1 の肥大化を両面から完全に解消できます。

### 3. Sentry のスタックトレース、ブレッドクラム、トレース、リプレイによる第 2 層のコンテキスト爆発をどう防ぎますか？
まず `get_issue_details`、`get_event_stacktrace`、`get_issue_breadcrumbs`、`search_issue_events`、`get_trace_details`、`get_replay_details` を厳格なフィルタや件数制限なしで呼ばないことが基本です。その上で、ローカル `stdio` なら **`hardfence mcp-diet`**（ページネーションヒント付き `16KB` / `16,384 B` ハード上限）、あるいは **`mcp-compressor --shrinkfit`**（20k 文字超の復元可能切り詰め）を導入するか、**`Terse`** を重ねて反復的な JSON スパン/フレーム配列を `40%–80%+` 可逆圧縮してください。

### 4. Sentry MCP で `mcp-compressor` / `mcpproxy-go` と `hardfence mcp-diet` をどう選び分けるべきですか？
Python `>=3.11` 環境で `@sentry/mcp-server` をローカル `stdio` 実行し、外部依存ゼロ・固定 `387` トークン折り畳み（`-99.6%`）・オフラインの `token-autopsy` 課金診断を求める場合は **`hardfence mcp-diet`** を選んでください。一方、`hardfence` は現時点で `stdio` 専用のため、Sentry のリモートホスト型 HTTP/OAuth MCP エンドポイント（`mcp.sentry.dev`）に接続する場合は、Streamable HTTP と OAuth にネイティブ対応した **`mcp-compressor`** または **`mcpproxy-go`** を選んでください。

---

## 関連ベンチマーク
- **ベンチマーク一覧**：[日本語ベンチマーク一覧](../index.md)
- **総合マスター表**：[50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[GitHub MCP（`48,589` tok）](../tools/github.md) · [Cloudflare MCP（`55,112` tok）](../tools/cloudflare.md) · [Linear MCP（`77,477` tok）](../tools/linear.md)
