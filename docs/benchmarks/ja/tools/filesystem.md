**言語：** [English](../../en/tools/filesystem.md) | [簡体字中国語](../../zh-CN/tools/filesystem.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Filesystem MCP トークン消費ベンチマーク：5,769 初期スキーマトークンの裏で第 2 層ファイル再送がセッションを爆破する理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリリンクを公平に評価しており、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 必須、`16KB` ハード切り詰めなど）も隠さず記載しています。ローカル実測値はすべて `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

一見すると、公式リファレンス実装の [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) は、開発系 MCP の中で最も軽量かつ節度ある設計に見えます。ローカルの `stdio` 実測でも、**`16` 個のツールが 1 ターンあたりに消費するトークンは `5,769` tok（ツールあたり平均 `361` tok）**にとどまり、`sentry`（`90,743` tok）や `github`（`48,589` tok）と比べると圧倒的に小規模です。

しかし `@modelcontextprotocol/server-filesystem` を詳細に分解すると、AI エンジニアリングチームが見落としがちな **2 つの重要な教訓**が浮かび上がります。第 1 に、**第 1 層（`tools/list`）**において、`5,769` トークンの半分以上は入力パラメータ定義ではなく、説明文 `description`（`1,503` tok）、`outputSchema`（`1,024` tok）、`annotations`（`437` tok）、`title`（`71` tok）といった非入力メタデータです。そのため `minify_tool_schema()` による決定論的スキーマ最小化だけでも **`-67.7%`**（`1,863` トークン）まで削減でき、`hardfence mcp-diet` で全 16 ツールを折り畳むと **`387` トークン（`-93.3%`）**に圧縮されます。第 2 に、`filesystem` は典型的な**「第 1 層は穏やかだが、第 2 層で爆発する」**サーバーです。`head`/`tail` 指定なしの `read_text_file`、base64 を返す `read_media_file`、除外設定なしの `directory_tree` を 1 回呼び出すだけで、数十 KB から数 MB のデータが開話履歴に固定され、以降すべてのターンで再送され続けます。

---

## データソース境界と実測サマリー

- **データソース**：**`実機ワークステーション実測`**（`local_measured`）
- **検証根拠（`evidence_ref`）**：ローカル `stdio` プローブ（`mcp_probe.probe_server`）：`npx -y @modelcontextprotocol/server-filesystem /tmp`
- **決定論的トークン計算式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（コンパクト UTF-8 JSON に対して算出、本マトリクス全 50 ツール共通）
- **非推奨ツール残存の注記**：`@modelcontextprotocol/server-filesystem` は合計 `16` ツールしか登録していませんが、現在も非推奨の重複ツール `read_file`（生 `302` / 最小化後 `150` tok、説明文に `DEPRECATED: Use read_text_file instead.` と記載）が新版 `read_text_file`（生 `401` / 最小化後 `157` tok）と並存しています。

| 実測指標 | 数値 | エンジニアリング上の意味 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **16** | 単体では Cursor（`40`）および OpenAI（`128`）の上限内に余裕で収まる |
| **生スキーマ重量（`raw_tokens`）** | **5,769** tok/ターン | ファイルを開く前の Turn 1 で `19,634` バイトのコンパクト JSON を送信 |
| **1 ツールあたり平均（`avg_tokens_per_tool`）** | **361** tok/ツール | 説明文と `outputSchema` により `github`（`308`）よりツールあたり平均が重い |
| **最小化後重量（`minified_tokens`）** | **1,863** tok/ターン | `minify_tool_schema()` で **-67.7%** 削減（全ベンチマーク中でも屈指の削減率） |
| **折り畳みプロキシ重量（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 総削減率（`reduction_pct`）** | **-93.3%** | `5,769 -> 387` トークン/ターン |
| **肥大化診断タグ（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Metadata noise` | 非入力メタデータ（`3,035` tok）が `inputSchema`（`2,259` tok）を上回る |

基準となる 5 サーバー構成のワークステーション実測値（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **5 サーバー合計 193 ツール、99,331 tok/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**）と比較すると、`filesystem` の Turn 1 占有量はわずか `5.8%` であり、`comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）の 3 分の 1 未満です。それでも `github` や `sentry` などの重い開発系 MCP と併用する際は、この `5,769` トークンを削るだけでなく、第 2 層の暴走を防ぐ対策がはるかに重要になります。

---

## Filesystem MCP がセッションを消費する仕組み：メタデータ重量と第 2 層スノーボール

### 第 1 層：なぜスキーマ最小化だけで `-67.7%`（`5,769 -> 1,863` トークン）も削れるのか

`@modelcontextprotocol/server-filesystem` の生 `tools/list` ペイロードをトップレベルキー別に分解すると、`361` tok/ツールという平均値の正体がはっきり見えます。

- **`inputSchema`：`2,259` トークン（`39.2%`）** — 16 ツール全体の引数定義（`path`、`head`、`tail`、`edits`、`pattern`、`excludePatterns`）自体は非常に簡潔です。
- **`description`：`1,503` トークン（`26.1%`）** — 複数文にわたる挙動指示や非推奨案内（1 ツールあたり平均約 `94` トークン）。
- **`outputSchema`：`1,024` トークン（`17.8%`）** — `read_media_file` などを大きく膨らませている構造化戻り値コントラクト。
- **`annotations`：`437` トークン（`7.6%`）** + **`title`：`71` トークン（`1.2%`）** + **`name`：`68` トークン（`1.2%`）**。

`description` + `outputSchema` + `annotations` + `title` の 4 項目を合計すると **`3,035` トークン（`52.6%`）**に達し、`inputSchema` 全体（`2,259` トークン）を上回ります。だからこそ、BM25 折り畳みを実行する前の `minify_tool_schema()` だけで **-67.7%（`5,769 -> 1,863` トークン）**が削れ、`hardfence mcp-diet` で非推奨の `read_file` を含む全 16 ツールを `387` トークン/ターン（`-93.3%`）へ圧縮できます。

#### `@modelcontextprotocol/server-filesystem` の最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン | 最小化後トークン | 構造的な肥大化要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | 深さ 3 のスキーマ（`path`、`{oldText, newText}` 配列の `edits`、`dryRun`）に長文の挙動ガイダンスと `outputSchema` が付加 |
| 2 | `directory_tree` | **517** | **176** | 深さ 2 のスキーマ（`path`、`excludePatterns`、`depth`）と冗長な JSON 出力コントラクト |
| 3 | `search_files` | **499** | **170** | 深さ 2 の glob 検索パラメータ（`path`、`pattern`、`excludePatterns`）+ `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | `inputSchema` がわずか `88` tok なのに対し、**`outputSchema` 単体で `229` tok（51% 超）**を消費。実行時は base64 画像/音声ブロックを返却 |
| 5 | `read_text_file` | **401** | **157** | `path`・`head`・`tail` 引数に `outputSchema` と長文説明が付加（非推奨 `read_file` `302` / `150` と並存） |

### 第 2 層：コンテキスト再送スノーボール（`read_text_file`、`directory_tree`、`read_media_file`）

`@modelcontextprotocol/server-filesystem` において、**API 課金とコンテキストウィンドウを破壊する主犯は第 2 層（`tools/call` レスポンス）**です。

1. **無制限のファイル読み込み（`read_text_file`、`read_file`、`read_multiple_files`）**：`package-lock.json`、`.map` ソースマップ、バンドル済み `.min.js`、あるいは 4,000 行の自動生成モジュールに対して `head`/`tail` を指定せずに `read_text_file` を呼ぶと、1 回で数万トークンが会話履歴に流れ込みます。
2. **Base64 メディアブロブ（`read_media_file`）**：画像や音声アセットを読むと、base64 エンコードされたバイナリブロックが MCP ツール出力としてそのままコンテキストに埋め込まれます。
3. **除外指定なしのディレクトリツリー（`directory_tree`、`search_files`）**：モノレポで `excludePatterns`（`node_modules`、`.git`、`dist` など）や `depth` を省略すると、数千ノード分の JSON ツリーが一気に返却されます。

ターミナルのスクロールバックとは異なり、`tools/call` の出力はすべてセッション履歴に残り、**以降のすべてのターンで再送（リプレイ）されます**。これが入力課金を雪だるま式に膨張させ、早期のコンパクションや Prompt Cache 崩壊を引き起こします。

ここでは **`hardfence` の 2 段防御と `Terse`** がそれぞれの境界で補完し合います。
- **`mcp-diet`（`16KB` レスポンスガード）**：`mcp_invoke` を経由するすべての MCP ツール応答を **`16KB`（`16,384 B`）**で上限管理し、超過時は切り詰めメタデータとページネーション/スライス用ヒント（`limit`、`page`、`cursor`、`offset` / `head`・`tail` / `depth`）を自動付与します。
- **`token-autopsy`（`autopsy --days 7`、`--fix`、`32KB` Read-Guard）**：過去の Claude Code / Cursor / Codex セッションログを監査して `lockfile` / `sourcemap` / `minified` / `large_file` の再送原因を特定し、`--fix` で `.claudeignore` / `.cursorignore` を自動パッチします。さらにネイティブのファイル読み取りツール（`read`、`read_file`、`view_file`、`fileread`、`cat`）に対しては決定論的 PreToolUse `read_guard_hook`（`32KB` / `32,768 B` しきい値、超過時は `<500` トークン・最大 `1,650` 文字の AST シンボル骨格を返却）を適用します。一方、MCP 経由の `mcp__filesystem__read_text_file` や `mcp_invoke` に対しては `mcp-diet` の `16KB` 上限と明示的な `head`/`tail`/`depth` スライスが保護線になります。
- **`Terse`**：上限未満の構造化 JSON 出力（`directory_tree` や `list_directory_with_sizes` の配列など）を可逆で **`40%–80%+`** 圧縮します（ただし生テキストやソースコード、base64 メディアは圧縮できません）。

---

## 主要 6 つの MCP トークン削減ツールの公平な比較（Filesystem MCP 編）

| ソリューション | 主な対象層 | ライセンスと出典 | ランタイムとトランスポート | 仕組みと公開インターフェース | 検証済み削減効果 | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ（[Anthropic 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code サーバー側（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Anthropic/Claude Code 専用；**第 2 層の巨大ファイルやツリー出力には一切関与しない** |
| **Atlassian Labs `mcp-compressor`** | 第 1 層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード；段階的圧縮 + `--shrinkfit`（20,000 文字超） | 初期ロードを **70%–97%** 削減 | ネイティブコンパイル依存が必要；オフラインの非 MCP セッション監査や `.claudeignore` 自動修正機能はない |
| **`mcpproxy-go`** | 第 1 層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 単一 Go バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 隔離 & SARIF | BM25 による高い削減効果（40/128 上限を回避） | `filesystem`（`5,769` tok）単体運用には常駐デーモンがやや重厚；第 2 層 JSON 圧縮はなし |
| **MetaMCP** | 第 1 層：ワークスペース分離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離とツール単位トグル（非推奨 `read_file` 等の手動無効化が可能） | 手動分割・トグル粒度に依存 | Docker/Node.js + DB が必須；ターンごとの自動 BM25 折り畳みや第 2 層ファイル切り詰め機能はない |
| **Terse** | **第 2 層：レスポンス** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`、往復検証済み）+ 差分送信 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | `directory_tree` 等の構造化 JSON には有効だが、**生テキストや base64 メディアは圧縮不可**、第 1 層スキーマも折り畳まない |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリのみ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）+ `16KB` 制限 + `token-autopsy` + `32KB` Read-Guard & `.claudeignore` パッチャー | Filesystem を **-93.3%**（`5,769 -> 387`）、5 サーバー構成で **-99.6%** 削減 | **`stdio` 専用**（Web UI や HTTP/OAuth 非対応）；**Python `>=3.11`** 必須；**`16KB`（`16,384 B`）ハード切り詰め**のため長大ファイルは `head`/`tail` での分割読み取りが必要 |

### `filesystem` 単体の折り畳みが過剰装備になる場面・必須になる場面

構成に応じて率直に判断する必要があります。クライアントに組み込まれた MCP サーバーが `@modelcontextprotocol/server-filesystem`（`16` ツール、`5,769` tok）**だけ**であり、かつ Claude Code や Cursor のように組み込みファイルツールを既に備えている環境なら、`5,769` トークンを `387` トークンへ折り畳んで 1 ターンあたり `5,382` トークン（`-93.3%`）節約しても、`mcp_discover` の 1 ラウンドトリップが増えます。単一サーバー構成では、第 1 層の折り畳みよりも `token-autopsy`（`autopsy --days 7` + `.claudeignore` + `32KB` Read-Guard）や `--shrinkfit` / `16KB` 上限による第 2 層対策の方がコスト削減効果は大きくなります。一方、`github`、`sentry`、`docker`、`linear` など重量級サーバーと併用する場合には、`mcp-diet` 配下にまとめて入れることで第 1 層の総量削減と第 2 層の暴走読み込み防止を同時に達成できます。

---

## 60 秒 CLI セルフ監査と意思決定マトリクス

設定を変更する前に、ファイル関連のトークン消費が `tools/list` スキーマ由来なのか第 2 層のファイル再送由来なのかをオフラインで確認しましょう。

```bash
# 1. 有効な stdio MCP スキーマを計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッションログから lockfile / sourcemap / 大規模ファイル再送を特定
uvx hardfence autopsy --days 7
```

**Filesystem 運用判断プレイブック：**
1. **Claude Code や Cursor のネイティブ Read/Edit ツールを併用している場合**：そもそも `@modelcontextprotocol/server-filesystem` をマウントする必要があるか見直し、併用する場合は `uvx hardfence autopsy --days 7` で巨大な `lockfile`/`sourcemap`/`large_file` の再送を検出し、`.claudeignore` / `.cursorignore` を修正してください。
2. **複数の `stdio` サーバー（`github` + `sentry` + `filesystem` 等）を同時接続する場合**：すべての `stdio` サーバーを **`hardfence mcp-diet`** 配下に集約してください（合計 `387` tok/ターン固定、`16KB` レスポンス安全ガード付き）。
3. **モノレポの巨大な `directory_tree` や `list_directory_with_sizes` JSON を切り詰めずに取得したい場合**：**`Terse`**（可逆 JSON 圧縮）と明示的な `depth` / `excludePatterns` 引数を併用するか、20,000 文字超の出力を復元可能な **`mcp-compressor --shrinkfit`** を利用してください。

---

## よくある質問（FAQ）

### 1. `@modelcontextprotocol/server-filesystem` は 16 ツールで 5,769 トークン（折り畳み後 `387`、`-93.3%`）しかないのに、なぜトークン浪費の元凶になりやすいのですか？
主戦場が第 1 層（`tools/list`）ではなく **第 2 層（`tools/call` レスポンスのスノーボール）**にあるためです。`head`/`tail` 指定なしの `read_text_file`、base64 データを返す `read_media_file`、`excludePatterns` 指定なしの再帰的 `directory_tree` を 1 回実行するだけで、数十 KB〜数 MB が会話履歴に残り、以降のすべてのターンで再送されます。

### 2. なぜスキーマ最小化だけで `filesystem` が `-67.7%`（`5,769 -> 1,863` トークン）も削減されるのですか？
`@modelcontextprotocol/server-filesystem` では、説明文 `description`（`1,503` tok）、`outputSchema`（`1,024` tok）、`annotations`（`437` tok）、`title`（`71` tok）の合計が `3,035` トークンに達し、`inputSchema`（`2,259` tok）を上回っているからです。`minify_tool_schema()` は引数コントラクトを維持したままこれらの非入力メタデータを剥離して `-67.7%` 削減し、`mcp-diet` は非推奨の `read_file`（`302` tok）を含む全 16 ツールを `387` トークン（`-93.3%`）へ折り畳みます。

### 3. `mcp-diet` の `16KB` 制限、`token-autopsy` の `32KB` Read-Guard・`.claudeignore` パッチャー、`Terse` はどう使い分けるべきですか？
三者は異なる境界をカバーします。**`mcp-diet`** は `mcp_invoke` の結果に対して `16KB`（`16,384 B`）の上限を強制し、`head`/`tail`/`depth` によるページネーションヒントを返します。**`token-autopsy`** は過去ログの再送浪費を診断（`--days 7`）して `.claudeignore`/`.cursorignore` を修正し、ネイティブのファイル読み取りツール（`read`、`read_file`、`view_file`、`fileread`、`cat`）に対して `32KB` AST 骨格 Read-Guard フックを適用します。**`Terse`** は `directory_tree` などの構造化 JSON ペイロードを切り詰めなしで `40%–80%+` 可逆圧縮します（ただし生テキストや base64 ブロブは圧縮しません）。

### 4. `5,769` トークンのサーバーを `387` トークン（`-93.3%`）に折り畳むのは、いつ有効でいつ過剰ですか？
短いセッションで `filesystem` **だけ**を使う場合、1 ターンあたり `5,382` トークンの削減効果よりも `mcp_discover` の 1 手間が勝ることがあるため、まずは `token-autopsy` と `.claudeignore` による第 2 層対策を優先してください。一方、`github`、`sentry`、`docker`、`linear` などの重いサーバーと併用したりサブエージェントを頻繁に起動したりする場合は、最初から `mcp-diet`（`387` tok/ターン）または `defer_loading` で全体を折り畳むことで、第 1 層削減と `16KB` 暴走防止の両方を即座に得られます。

---

## 関連ベンチマーク
- **ベンチマーク一覧**：[日本語ベンチマーク一覧](../index.md)
- **総合マスター表**：[50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[GitHub MCP（`48,589` tok）](../tools/github.md) · [Docker MCP（`3,232` tok）](../tools/docker.md) · [Chrome DevTools MCP（`9,165` tok）](../tools/chrome-devtools.md)
