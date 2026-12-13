[English](../../en/tools/github.md) | [簡体字中国語](../../zh-CN/tools/github.md) | [日本語ベンチマーク一覧](../index.md)

# GitHub MCP ベンチマーク：ツールスキーマの推定サイズ、最適化と検証可能な資料

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。以下の各代替案については、実際の強み、トレードオフ（`hardfence` 自身の `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` ハード切り詰めを含む）、およびリポジトリリンクを公平に評価しています。すべてのローカルベンチマーク数値は `uvx hardfence mcp-audit` によりオフラインで再現可能です。

エンジニアリングチームが Claude Code、Cursor、Codex CLI、または Antigravity に最初に接続する MCP（Model Context Protocol）サーバーは、多くの場合 GitHub です。Pull Request の差分確認、コードレビュー、GitHub Actions の実行ログ取得、Issue 管理、リポジトリルールセットや Dependabot アラートの照会を単一の会話ループに統合できるためです。

公式 GitHub MCP のスナップショットには158種類のツールがある。本文の式による tools/list の推定スキーマサイズは48,589トークン、圧縮後は35,342（27.3%減）。推定値の約80.2%は inputSchema に由来する。実際の各ターンの消費量や請求額ではない。 [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## データソース境界とベンチマーク総覧

- **データソース**：**公開リポジトリスキーマ抽出**（`public_repo_extracted`）
- **根拠リファレンス（`evidence_ref`）**：`https://github.com/github/github-mcp-server`（commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`、`pkg/github/__toolsnaps__/*.snap`、7件の `*_output.snap` を除外）
- **決定論的トークン算出式**：コンパクト UTF-8 JSON に対する `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（全50ツール共通）
- **スナップショットおよびフラグに関する注記**：`158` 個のユニークツールは `pkg/github/__toolsnaps__/*.snap` 内の `159` 個のスナップショットファイルから抽出しています（出力テスト用の7つの `*_output.snap` は除外）。`get_job_logs` には機能フラグで排他選択される2つのバリアント（`get_job_logs.snap` と `get_job_logs_actions.snap`）が存在します。実行時に `--toolsets` でモジュールを絞った場合は公開ツール数が変動します。

| 評価項目 | 数値 | エンジニアリングへの影響 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **158** | Cursor の `40` ツール上限（`3.95倍`）および OpenAI/VS Code の `128` 関数上限（`1.23倍`）を即座に超過 |
| **生スキーマ重量（`raw_tokens`）** | **48,589** tok/ターン | `162,821` バイトのコンパクト JSON が Turn 1 のシステムコンテキストに注入 |
| **1ツールあたり平均（`avg_tokens_per_tool`）** | **308** tok/ツール | 1ツール単体は中程度だが、158ツールの広範なカタログが合算されて巨大化 |
| **圧縮後重量（`minified_tokens`）** | **35,342** tok/ターン | `minify_tool_schema()` でも **-27.3%** 減に留まり、`inputSchema` が依然巨大 |
| **折り畳み後（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 合計削減率（`reduction_pct`）** | **-99.2%** | `48,589 → 387` トークン/ターン |
| **肥大化診断タグ（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80.2%`（`38,972` tok）が `inputSchema` パラメータに存在 |

ワークステーション全体の文脈で見ると、当社の常駐5サーバー構成基準（`davinci-resolve` `37` ツール / `39,780` tok、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471`）は合計 **193 ツール = 99,331 トークン/ターン**（折り畳み後 `387` tok/ターン、`-99.6%`）です。全量 GitHub MCP 単体だけでこの5サーバー予算のほぼ半分（`48.9%`）を消費し、単独計測の `comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）の約 **`2.51` 倍** に相当します。

---

## なぜ GitHub MCP は毎ターン 48,589 トークンを消費するのか：2層コスト解剖

### 第1層（Layer 1）：`tools/list` のパラメータ密度（`inputSchema` `80.2%`）とクライアント上限

`sentry`（`outputSchema` が `51.1%`）や `filesystem`（説明文とメタデータが中心）とは異なり、`github/github-mcp-server` のツールスナップショットには **`outputSchema` も `annotations` もゼロ** です。`48,589` raw tokens をトップレベル JSON キー別に分解すると、静的圧縮が効きにくい理由が明確になります。

- **`inputSchema`：`38,972` トークン（`80.2%`）**（`158` ツール合計）— 深いネストのフィルタ、多態的な `method` ディスパッチャ、網羅的な GitHub REST/GraphQL の enum 群。
- **`description`：`6,542` トークン（`13.5%`）** — ツールあたり平均約 `41` トークンの簡潔な要約。
- **`name`：`951` トークン（`2.0%`）** — 残る `2,124` トークンは158エントリ分の JSON 構造ラッパー。

バイト数の8割以上が `inputSchema` のプロパティツリーに存在するため、説明文やメタデータを削っても `48,589` トークンから `35,342` トークン（`-27.3%`）にしかなりません。毎ターン `3.5万` トークン以上が残り続けるうえ **`158` ツール** という数も変わらないため、**Cursor の40ツール上限** や **OpenAI / VS Code の128関数上限** をそのまま突破し、クライアントがサーバーを拒否したりカタログ末尾のツールをサイレントに切り捨てたりする原因になります。

対象機能は GitHub Actions（`actions_*`、`get_job_logs`）、Issues / Sub-issues / 依存関係、Pull Request とレビュースレッド、Projects v2、Repository Rulesets、Custom Properties、コード/シークレット/Dependabot セキュリティスキャン、Copilot アサイン/レビュー（`assign_copilot_to_issue`、`request_copilot_review`）、Discussions、Gists、通知まで十数領域に及びますが、通常のコーディングセッションで実際に呼ぶのは PR・Issue・Actions の 4〜6 ツール程度です。

#### `github/github-mcp-server` の重量級上位 5+1 ツール（`top_heavy_tools`）

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 構造的肥大化の要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2,125** | **1,259** | 深さ4階層の `inputSchema` と10値の多態 `method` enum（`add_project_item`、`update_project_item`、`update_project_items`、`delete_project_item`、`create_project_status_update`、`create_project_view`、`update_project_view`、`delete_project_view`、`create_project`、`create_iteration_field`）、`filter`、`field_name` |
| 2 | `custom_properties_write` | **1,176** | **524** | `enterprise`、`level`、`org`、`owner`、`properties`、`repo` に跨る深さ6階層のネストされた `properties` スキーマ |
| 3 | `issue_write` | **1,138** | **627** | `assignees`、`body`、`duplicate_of`、`issue_fields`、`issue_number`、`labels`、`method`、`milestone` を多重化した深さ3階層スキーマ |
| 4 | `repository_ruleset_read` | **1,005** | **626** | マルチスコープ検索スキーマ（`actor_name`、`branch`、`enterprise`、`evaluate_status`、`includes_parents`、`level`、`method`、`org`） |
| 5 | `create_repository_ruleset` | **965** | **548** | 深さ3階層のルール管理スキーマ（`bypass_actors`、`conditions`、`enforcement`、`enterprise`、`level`、`name`、`org`、`owner`） |
| 6 *(注目例)* | `actions_list` | **782** | **593** | `workflow_runs_filter` 内に **32項目の `event` enum**（`branch_protection_rule`、`check_run`、`pull_request_target`、`workflow_dispatch` 等）+ 4値の `method` enum を内蔵 |

プロンプトキャッシュもこの第1層負担を完全には消せません。Git ブランチの切り替え、CI パイプラインやテスト待機による5分間の TTL 失効、並列サブエージェントの起動（各エージェントが新たに `48,589` トークンのプレフィックスを読み込む）、あるいはコンテキスト圧縮（compaction）のたびに、高価なキャッシュ再書き込みが発生し続けます。

### 第2層（Layer 2）：GitHub ペイロードにおける `tools/call` の雪だるま膨張

ツールを呼び出した後は、**第2層（レスポンス肥大化）** が消費を加速させます。複数ファイルの PR 差分を取得する `pull_request_read`、ページングを絞らない `list_issues` や `search_code`、あるいは長大な CI 失敗ログを返す `get_job_logs` を実行すると、反復的な GitHub REST/GraphQL JSON（`user`、`avatar_url`、`html_url`、`node_id`、`reactions`、`labels`）が数十 KB 単位で履歴に書き込まれ、その後の毎ターンでリプレイされます。実際、**Terse** は GitHub API の JSON ペイロードを独自に計測し、重複したオブジェクトキーと構造を除去するだけで **`59.1%` のトークン削減** を達成しており、GitHub レスポンス内の構造的冗長性が極めて高いことを裏付けています。

---

## GitHub MCP における6つのトークン削減手法の公平な比較

| ソリューション | 主な対象 | ライセンスと出典 | ランタイムとトランスポート | メカニズムとインターフェース | 検証済み削減効果 | 正直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第1層：スキーマ | プロプライエタリ（[Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API & Claude Code（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期約 **~85%** 削減 | Anthropic API / Claude Code にロックイン（Cursor の40ツール上限や Codex CLI では不可）；第2層圧縮なし |
| **Atlassian Labs `mcp-compressor`** | 第1層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード；多段階圧縮 + `--shrinkfit`（>20,000文字） | 初期 **70%〜97%** 削減 | コンパイル済み Rust/PyO3/napi-rs ネイティブバイナリ依存；オフラインの課金監査や非 MCP 読み込み分析なし |
| **`mcpproxy-go`** | 第1層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | Go 単一バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 隔離・SARIF | 高い BM25 削減（40/128上限を回避） | 常駐デーモンと承認フローの導入負荷あり；第2層の可逆 JSON 圧縮なし |
| **MetaMCP** | 第1層：隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグルと統合エンドポイント | 手動の分割・トグル粒度に依存 | Docker/Node.js + DB が必須；アクティブな Workspace 内でのターンごと BM25 折り畳みなし；保守遅延の注記あり |
| **Terse** | 第2層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`、ラウンドトリップ検証済み）+ 差分 | GitHub API ペイロードで **59.1%**；冗長 JSON で **40%〜80%+** | **第1層スキーマを折り畳まない**——第1層の折り畳みプロキシと併用しない限り `158` ツール（`48,589` tok）が初期ロードされる |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `<0.2ms` BM25 による `mcp_discover` + `mcp_invoke`（`387` tok/ターン）+ `minify_tool_schema()` + `16KB` 上限 + `token-autopsy` | GitHub で **99.2%**（`48,589 → 387`）；5サーバー構成で **99.6%**（`99,331 → 387`） | **`stdio` 専用**（リモート HTTP/OAuth GitHub Copilot MCP エンドポイントはプロキシ不可）；**Python >=3.11** 必須；Terse 型の可逆圧縮ではなくハード **`16KB`（`16,384 B`）トランケーション** |

### 上流の `--toolsets` フラグ vs. 折り畳みプロキシ vs. `Terse` 多段構成

`github/github-mcp-server` は起動時に `--toolsets` フラグ（例：`--toolsets repos,issues,pull_requests`）を指定して `projects`、`custom_properties`、`security_advisories` などの使わない領域を切り落とす機能を備えています。静的な作業では第一歩として有効ですが、3ツールセットだけでも 45〜60個のツールが残り（Cursor の40ツール上限を依然超過）、`issue_write`（`1,138` tok）のような重いスキーマも残存します。

ローカル `stdio` 構成（`docker run -i ghcr.io/github/github-mcp-server` やバイナリの `github-mcp-server stdio`）では、**`hardfence mcp-diet`** でラップすることで全158ツールを `387` トークン/ターン（`-99.2%`）に収めつつ、巨大な `get_job_logs` 出力を `16KB` 上限で止められます。もし `list_issues` や `pull_request_read` で `16KB〜50KB` 規模の多件数 JSON リストを末尾欠損なく取得したい場合は、**`mcp-diet`（または `mcp-compressor`）の下流に `Terse` を連結**することで、`-99.2%` の第1層削減と GitHub API 向け `59.1%` の第2層圧縮を同時に享受できます。逆にローカル `stdio` ではなく **リモート HTTP/OAuth の GitHub MCP エンドポイント** を使う場合は、`hardfence` は非対応のため **Atlassian Labs `mcp-compressor`** または **`mcpproxy-go`** を選択してください。

---

## 60秒ローカル自己監査と選定マトリクス

```bash
# 1. 設定済みローカル stdio MCP サーバーの読み取り専用監査（ネットワーク通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費内訳（第1層スキーマ vs. 第2層ペイロード vs. キャッシュ失効）を特定
uvx hardfence autopsy --days 7
```

**GitHub MCP シナリオ別プレイブック：**
1. **Claude Code / Anthropic API のみ**：プロキシなしで約85%削減できる `defer_loading: true` を有効化し、Projects や Rulesets を使わないなら `--toolsets` も併用します。
2. **ローカル `stdio` 上の Cursor（`40` ツール上限）または OpenAI/VS Code（`128` ツール上限）**：**`hardfence mcp-diet`**（依存ゼロ・`387` tok/ターン）、**`mcpproxy-go`**（サードパーティサーバーの TPA 隔離も必要な場合）、または **`mcp-compressor`** でラップします。
3. **リモート HTTP / OAuth の GitHub MCP エンドポイント**：**`mcp-compressor`** または **`mcpproxy-go`** を選択します（`hardfence` は `stdio` 専用です）。
4. **高頻度の PR レビュー・Issue トリアージループ**：第1層プロキシの下に **`Terse`** を重ね、GitHub REST/GraphQL の反復 JSON を切り詰めなしで `59.1%` 圧縮します。

---

## よくある質問（FAQ）

### 1. なぜ `github/github-mcp-server` は 158ツールで 48,589 トークンも消費し、スキーマ圧縮（`35,342` トークン）でも 27.3% しか減らないのですか？
GitHub MCP のスキーマ容量のうち **`80.2%`（`38,972` トークン）** が `inputSchema` パラメータ定義に存在し、文字の説明文（`13.5%`）や `outputSchema`（`0` トークン）ではないためです。`projects_write`（生 `2,125` / 圧縮後 `1,259`）、深さ6階層の `custom_properties_write`（`1,176` / `524`）、32値の `event` enum を持つ `actions_list`（`782` / `593`）などは空白や docstring を削っても重量が残るため、BM25 遅延ロード（`mcp-diet` → `387` トークン、`-99.2%`）や `defer_loading` で残りの `35,342` トークンを排除する必要があります。

### 2. `--toolsets` フラグを使えばプロキシなしで縮小できますか？ それでも `mcp-diet` や `mcp-compressor` が必要なのはなぜですか？
`--toolsets repos,issues,pull_requests` のように絞れば Projects v2 や Rulesets、Dependabot 等を外せます。ただしそれでも数十個のスキーマが毎ターン露出し、他の MCP を 2〜3個足すだけで Cursor の `40` ツール上限を突破するうえ、急に Actions ログやセキュリティ警告を見たいときに設定変更と再起動が必要になります。BM25 プロキシ（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`）なら全 `158` ツールを検索可能なまま Turn 1 コストを一定に保てます。

### 3. `hardfence`（`387` トークン、`stdio` 専用）と `Terse`（GitHub API ペイロード `59.1%` 削減）はどのように補完し合いますか？
両者は直交する別々のレイヤーに対処します。`hardfence mcp-diet` は第1層の `tools/list` を `48,589` トークンから `387` トークン/ターン（`-99.2%`）へ折り畳み、`get_job_logs` の巨大ダンプを `16KB`（`16,384 B`）で止めます。一方 `Terse` は第2層の `tools/call` レスポンスを対象に、重複する GitHub JSON キー（`user`、`labels`、`html_url`）を可逆で `59.1%` 圧縮します。両者を連結すれば初期負荷とセッション中盤の履歴膨張を同時に抑えられます。

### 4. なぜ 158個の GitHub ツールは Cursor の40ツール上限や OpenAI の128関数上限を壊すのですか？ どのプロキシで解決できますか？
クライアント側は1回の推論リクエストに含められるツール定義数にハードリミット（Cursor は `40`、OpenAI / VS Code は `128`）を設けているため、`github/github-mcp-server` 単体（`158` ツール）を接続しただけで即座に上限を超過します。`hardfence mcp-diet`（`mcp_discover` + `mcp_invoke`）、Atlassian Labs `mcp-compressor`（`get_tool_schema` + `invoke_tool`）、`mcpproxy-go`（`retrieve_tools`, `describe_tool`, `call_tool_*`）のように上流ツールを2〜5個のメタツールへ集約するプロキシを挟むことで、全 `158` 操作を使えるままクライアント側ツール数を1桁に抑えられます。

---

## 関連ベンチマーク
- **全体総表**：[50個の MCP ツール実測総表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ別総集編**：[ブラウザ・開発・クラウド基盤 MCP トークン横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[GitLab MCP（`14,601` tok）](../tools/gitlab.md) ・ [Sentry MCP（`90,743` tok）](../tools/sentry.md) ・ [Linear MCP（`77,477` tok）](../tools/linear.md)
