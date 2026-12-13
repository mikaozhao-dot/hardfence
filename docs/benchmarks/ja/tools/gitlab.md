[English](../../en/tools/gitlab.md) | [簡体字中国語](../../zh-CN/tools/gitlab.md) | [日本語ベンチマーク一覧](../index.md)

# GitLab MCP トークン消費実測ベンチマーク：デフォルト 40ツールで 14,601 トークン（動的ツールセット有効化で最大 288ツールへ膨張する理由）

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。以下の各代替案については、実際の強み、トレードオフ（`hardfence` 自身の `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` ハード切り詰めを含む）、およびリポジトリリンクを公平に評価しています。すべてのローカルベンチマーク数値は `uvx hardfence mcp-audit` によりオフラインで再現可能です。

GitLab ワークフローは、マージリクエスト（Merge Request）のコードレビュー、インライン差分スレッド、CI/CD パイプラインのデバッグ、Issue トリアージ、リリース管理、社内 Wiki まで多岐にわたります。一見すると、人気の [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) MCP サーバーは 150ツール超の他サーバーよりも規律正しく見えます。デフォルト設定で公開されるのは **`40` 個のコアツール、毎ターン `14,601` トークン** であり、Cursor の40ツール上限のちょうど境界に収まっているからです。

しかし `@zereight/mcp-gitlab` をローカルでライブ実測すると、この基準値の裏に隠れた2つの重要な問題が見えてきます。第1に、**`14,601` トークン/ターン（`365` トークン/ツール）** は依然として重く、その **`78.6%` が `create_merge_request_thread`（`1,713` トークン）のような深い `inputSchema` オブジェクト** に占められているため、スキーマ圧縮を適用しても `24.2%`（`11,068` トークン）しか削れません。第2に、`@zereight/mcp-gitlab` は環境変数フラグ（`USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all`）によって公開ツール数が **`40` ツールから最大 `288` ツールまで一気に拡張される** 設計であり、ディスカバリプロキシで折り畳まない限り Turn 1 のコンテキスト消費が爆発します。

---

## データソース境界とベンチマーク総覧

- **データソース**：**実機ワークステーション実測**（`local_measured`）
- **根拠リファレンス（`evidence_ref`）**：`Local stdio probe (mcp_probe.probe_server): GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **決定論的トークン算出式**：コンパクト UTF-8 JSON に対する `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（全50ツール共通）
- **ツールセット拡張に関する注記**：`40` ツール / `14,601` トークンという実測値は `@zereight/mcp-gitlab` のデフォルトコアプロファイルに基づきます。オプションのツールセット（`USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all` 等）を有効にすると、23カテゴリに跨る **最大 `288` ツール** へ拡張されます。実際、サーバー自身の `discover_tools` 説明文でも `GITLAB_TOOLSETS=all` の使用に対し `"(loads ~all schemas)"` と明示的に警告しています。

| 評価項目 | 数値 | エンジニアリングへの影響 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **40**（デフォルト） | Cursor の `40` ツール上限にぴったり張り付き；全ツールセット有効化で最大 **288** へ拡大 |
| **生スキーマ重量（`raw_tokens`）** | **14,601** tok/ターン | Turn 1 に `48,794` バイトのコンパクト JSON を毎回注入 |
| **1ツールあたり平均（`avg_tokens_per_tool`）** | **365** tok/ツール | `github`（`308` tok/ツール）より 1ツールあたりの密度が高い |
| **圧縮後重量（`minified_tokens`）** | **11,068** tok/ターン | `78.6%` が `inputSchema` のため `minify_tool_schema()` でも **-24.2%** 減に留まる |
| **折り畳み後（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 合計削減率（`reduction_pct`）** | **-97.3%** | `14,601 → 387` トークン/ターン（拡張ツールセット時はさらに高い削減率） |
| **肥大化診断タグ（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 深さ6階層の差分位置指定オブジェクト + 288ツールへの拡張性 |

当社の5サーバー基準ワークステーション（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **193 ツール、99,331 tok/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**）と比較すると、GitLab のデフォルト40ツール構成（`14,601` tok）は `comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）より軽く、`github`（`158` ツール = `48,589` tok/ターン）の約 `30%` に収まります——ただし CI/CD パイプライン、Wiki、リリース機能を有効化した瞬間に急増します。

---

## なぜ GitLab MCP は毎ターン 14,601+ トークンを消費するのか：アーキテクチャと2層コスト

### 第1層（Layer 1）：`inputSchema` の深さ（`78.6%`）と内蔵 `discover_tools` の限界

`@zereight/mcp-gitlab` からプローブ取得した40ツールの `tools/list` 内訳は以下の通りです。
- **`inputSchema`：`11,480` トークン（`78.6%`）** — 深くネストされた差分位置指定構造体と多条件クエリフィルタ。
- **`description`：`1,731` トークン（`11.9%`）** — ツールあたり平均約 `43` トークンの簡潔な案内。
- **`annotations`：`472` トークン（`3.2%`）** および **`name`：`209` トークン（`1.4%`）**、`outputSchema` はゼロ。

興味深いことに、`@zereight/mcp-gitlab` は `discover_tools` と `help` という2つの内蔵メタツールを備えており、**23の内部カテゴリ**（`core`、`merge_requests`、`issues`、`repositories`、`branches`、`projects`、`labels`、`ci`、`groups`、`pipelines`、`milestones`、`wiki`、`releases`、`tags`、`snippets`、`users`、`workitems`、`webhooks`、`search`、`variables`、`dependency_proxy`、`vulnerabilities`、`orbit`）をカバーしています。さらに **40/40 全ツールに `jmespath` パラメータが埋め込まれており**、サーバー側での JSON 射影フィルタをモデルから指定できます。

それでも初期状態で `14,601` トークン/ターンがかかる理由は、40個のコアツール自体が依然 `tools/list` に直接登録されているためです。`discover_tools` はセッション中に追加カテゴリを動的有効化するヘルパーであり、デフォルト40ツールを `387` トークンのマイクロカーネルへ畳み込むプロキシではありません。`USE_PIPELINE` や `GITLAB_TOOLSETS=all`（`288` ツール）を有効化した途端、トークン消費と上限エラーが跳ね上がります。デフォルトの `40` ツールのままであっても、他に `filesystem`（`16` ツール = `5,769` tok）や `chrome-devtools`（`33` ツール = `9,165` tok）を1つ足しただけで Cursor の40ツール上限を超えます。

#### `@zereight/mcp-gitlab` 重量級上位5ツール（デフォルト40ツール構成）

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 構造的肥大化の要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1,713** | **803** | 深さ6階層の `position` 構造体（`base_sha`、`start_sha`、`head_sha`、`position_type`、`new_path`、`old_path`、`new_line`、`old_line`、複数行 `line_range` 開始/終了座標） |
| 2 | `list_issues` | **903** | **743** | 10値の `order_by` enum、`issue_type`（`issue`, `incident`, `test_case`, `task`）、`scope`、`state`、`sort` + 15個以上のフィルタ引数と `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | 網羅的な MR 検索フィルタ（`reviewer_id`、`approved_by_usernames`、`my_reaction_emoji`、`wip` 等）と `jmespath` |
| 4 | `list_projects` | **518** | **472** | 可視性、メンバーシップ、統計、検索述語オプション |
| 5 | `update_issue` | **499** | **412** | マルチフィールド Issue 更新ペイロード（`state_event`、`labels`、`assignee_ids`、`milestone_id`、`due_date`） |

他の開発系サーバーと同様、5分間のプロンプトキャッシュは連続編集には効きますが、GitLab CI パイプラインの完了待ち、ブランチ切り替え、並列レビューサブエージェントの起動、コンテキスト圧縮が起きるたびに失効し、`14,601` トークン（または `288` ツール分）の再書き込みが発生します。

### 第2層（Layer 2）：`tools/call` の肥大化、`jmespath`、`16KB` ガードレール、および `Terse`

**第2層** では、`list_merge_requests`、`get_merge_request_diffs`、`list_issues`、パイプラインジョブのトレース取得などが、ユーザーアバターや差分ハンク、CI ログを大量に含む巨大な JSON 配列を返します。`40/40` 全ツールに `jmespath` が用意されているのはまさにこれを絞るため（例：`[].{iid:iid,title:title,state:state}`）ですが、モデルが `jmespath` を渡し忘れると未フィルタの巨大な応答が会話履歴に蓄積し続けます。ここで2つのツールが明確に異なる役割を果たします。
- **`hardfence mcp-diet`**：すべての `mcp_invoke` 結果にハードな **`16KB`（`16,384 B`）トランケーション上限** を適用し、ページネーション／フィルタリングのヒントを返すことで、`get_merge_request_diffs` 1発で 150KB がコンテキストへ流れ込む事故を阻止します。
- **`Terse`**：レコードを切り詰めずに構造化 JSON 配列（`list_issues`、`list_merge_requests`）を **`40%〜80%+` 可逆圧縮** するため、モデルが `jmespath` を省略した場合でも Issue 一覧を全件保持したい場面で特に有効です。

---

## GitLab MCP における6つのトークン削減手法の公平な比較

| ソリューション | 主な対象 | ライセンスと出典 | ランタイムとトランスポート | メカニズムとインターフェース | 検証済み削減効果 | 正直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第1層：スキーマ | プロプライエタリ（[Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API & Claude Code（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期約 **~85%** 削減 | Anthropic API / Claude Code にロックイン（Cursor、Codex CLI、Antigravity 不可）；第2層圧縮なし |
| **Atlassian Labs `mcp-compressor`** | 第1層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード；多段階圧縮 + `--shrinkfit`（>20,000文字） | 初期 **70%〜97%** 削減 | ネイティブ Rust/PyO3/napi-rs 依存；オフラインの課金監査や非 MCP 読み込み分析なし |
| **`mcpproxy-go`** | 第1層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | Go 単一バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 隔離・SARIF | 高い BM25 削減（40/128上限を回避） | 常駐デーモンと承認ゲートによる運用負荷あり；第2層の可逆 JSON 圧縮なし |
| **MetaMCP** | 第1層：隔離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグルと統合 HTTP/SSE エンドポイント | 手動の Workspace 分割粒度に依存 | Docker/Node.js + DB が必須；アクティブな Workspace 内でのターンごと BM25 折り畳みなし；保守遅延の注記あり |
| **Terse** | 第2層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`、ラウンドトリップ検証済み）+ 差分 | GitHub API ペイロードで **59.1%**；冗長 JSON で **40%〜80%+** | **第1層スキーマを折り畳まない**（デフォルトの `14,601` トークンや 288ツールがそのまま残るため第1層ツールとの併用が必要） |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `<0.2ms` BM25 による `mcp_discover` + `mcp_invoke`（`387` tok/ターン）+ `minify_tool_schema()` + `16KB` 上限 + `token-autopsy` | GitLab デフォルトで **97.3%**（`14,601 → 387`）；5サーバー構成で **99.6%**（`99,331 → 387`） | **`stdio` 専用**（セルフホスト HTTP/OAuth GitLab MCP サーバーはプロキシ不可）；**Python >=3.11** 必須；可逆 JSON 符号化ではなくハード **`16KB` トランケーション** |

### 通信方式と導入環境の現実的な境界（`stdio` vs. リモートのセルフホスト GitLab MCP）

多くの企業の GitLab 環境は、ローカルの `npx -y @zereight/mcp-gitlab` サブプロセスではなく、プライベート VPC 内のリモート Streamable HTTP や OAuth 認証付き MCP エンドポイントとして運用されています。`hardfence mcp-diet` は **現在 `stdio` 専用** であるため、リモート HTTP/OAuth の GitLab MCP ゲートウェイを直接ラップすることはできません。そのような環境では **Atlassian Labs `mcp-compressor`**、**`mcpproxy-go`**、または Claude 専用であれば **Anthropic `defer_loading`** を導入してください。反対に、ローカル `stdio` で `@zereight/mcp-gitlab` を動かし、毎ターン `14,601+` トークンを払わずにパイプラインや Wiki・脆弱性ツールまで手元に置いておきたい場合は、`hardfence mcp-diet` を使えば拡張ツールセットを含めて外部依存ゼロで `387` トークン/ターンへ折り畳めます。

---

## 60秒ローカル自己監査と選定マトリクス

```bash
# 1. 設定済みローカル stdio MCP のライブ tools/list 重量を計測（ネットワーク通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費内訳（スキーマ税 vs. MR 差分 / ログ再送）を監査
uvx hardfence autopsy --days 7
```

**実践的な GitLab MCP 選定マトリクス：**
1. **デフォルト40ツール + Claude Code のみ**：Anthropic **`defer_loading: true`** を有効化するか、`@zereight/mcp-gitlab` 内蔵の `discover_tools` を活かしつつ `list_issues` や `list_merge_requests` で `jmespath` を必ず渡す運用にします。
2. **マルチクライアントのローカル `stdio`（Cursor `40` 上限 + 他サーバー、または `USE_PIPELINE` / `288` ツール構成）**：**`hardfence mcp-diet`**（`14,601 → 387` tok/ターン、`-97.3%`）または **`mcpproxy-go`** で `@zereight/mcp-gitlab` をラップします。
3. **セルフホストのリモート HTTP / OAuth GitLab MCP**：**Atlassian Labs `mcp-compressor`** または **`mcpproxy-go`** を採用します。
4. **切り詰めなしで完全な MR / Issue 一覧 JSON を取得したい場合**：第1層折り畳みプロキシの下流に **`Terse`** を連結し、`jmespath` 射影を併用します。

---

## よくある質問（FAQ）

### 1. `@zereight/mcp-gitlab` はデフォルト（`40` ツール = `14,601` トークン）と、`USE_PIPELINE`・`USE_GITLAB_WIKI`・`GITLAB_TOOLSETS=all` 有効時（`288` ツール）でどれほど違いますか？
ローカル `stdio` 実測では、デフォルトのコア構成は **`40` ツール = `14,601` raw tokens/ターン**（`365` tok/ツール、圧縮後 `11,068` tok）です。しかし `@zereight/mcp-gitlab` は環境変数（`USE_PIPELINE`、`USE_GITLAB_WIKI`、`GITLAB_TOOLSETS=all` 等）で23カテゴリを制御しており、有効化すると **最大 `288` ツール** まで増えます。サーバー自身の `discover_tools` の説明でも、ほぼすべてのスキーマが読み込まれるため `GITLAB_TOOLSETS=all` を使わないよう警告しており、無防備に開くと Turn 1 の負荷とクライアント上限超過が一気に悪化します。

### 2. `@zereight/mcp-gitlab` にはすでに `discover_tools` と `jmespath` があるのに、なぜ手前に `mcp-diet`（`387` トークン）や `mcp-compressor` を置くのですか？
内蔵の `discover_tools` はセッション内で拡張モジュールを追加ロードする機能であり、`tools/list` のマイクロカーネルではないためです。`create_merge_request_thread`（`1,713` raw tokens）や `list_issues`（`903` raw tokens）を含むデフォルトの `40` ツールは初期状態で依然として **毎ターン `14,601` トークン** を消費し、Cursor では他サーバーを1つ足す余裕すら残りません。`mcp-diet` でラップすれば初期 `tools/list` を `387` トークン/ターン（`-97.3%`）へ落とせ、`jmespath` も `mcp_invoke` 経由でそのまま利用できます。

### 3. `stdio` 環境とリモート/OAuth GitLab MCP 環境では選定（`hardfence` vs. `mcp-compressor` / `mcpproxy-go`）がどう変わりますか？
`hardfence`（`mcp-diet`）は `stdio` 専用かつ Python `>=3.11` 必須であり、ローカルの `npx -y @zereight/mcp-gitlab` 環境で外部依存ゼロとオフラインの `token-autopsy` 監査を重視する場合に最適です。組織がホスト型・セルフホスト型のリモート Streamable HTTP / SSE / OAuth ゲートウェイ経由で GitLab MCP に接続している場合、`hardfence` は非対応のため **Atlassian Labs `mcp-compressor`** または **`mcpproxy-go`** を選んでください。

### 4. `list_merge_requests` や `get_merge_request_diffs` において、`jmespath` 射影、`Terse`、`hardfence` の `16KB` 制限はどう連携しますか？
全 `40/40` ツールに搭載された `jmespath` を使えば、シリアライズ前に GitLab MCP 側で必要項目だけを抽出できます。モデルが `jmespath` を指定し忘れたり巨大な MR 差分を要求したりした場合でも、**`hardfence mcp-diet`** が **`16KB`（`16,384 B`）のハードトランケーション上限** とページングヒントでコンテキスト崩壊を防ぎます。一方、複数レコードの JSON 配列を末尾まで欠損なく縮めたい場合は、第1層プロキシの下に **`Terse`** を重ねることで反復キーを可逆で `40%〜80%+` 圧縮できます。

---

## 関連ベンチマーク
- **全体総表**：[50個の MCP ツール実測総表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ別総集編**：[ブラウザ・開発・クラウド基盤 MCP トークン横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[GitHub MCP（`48,589` tok）](../tools/github.md) ・ [Jira MCP（`22,490` tok）](../tools/jira.md) ・ [Kubernetes MCP（`7,094` tok）](../tools/kubernetes.md)
