**言語：** [English](../../en/tools/kubernetes.md) | [簡体字中国語](../../zh-CN/tools/kubernetes.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Kubernetes MCP トークン消費ベンチマーク：デフォルト 23 ツール（7,094 tok/ターン）、オプションツールセット、API オブジェクト肥大化

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリリンクを公平に評価しており、`hardfence` 自身の制約（`stdio` 専用でクラスタ内リモート HTTP/SSE 非対応、Python `>=3.11` 必須、`16KB` ハード切り詰めなど）も隠さず記載しています。ローカル基準値はすべて `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

`containers/kubernetes-mcp-server` はクラスタ調査、Pod ログのリアルタイム参照、リソースメトリクス確認、マニフェスト適用を行える高性能な Go 製 MCP サーバーです。デフォルト設定（`["core", "config"]`）では **23 ツール合計で 1 ターンあたり 7,094 生入力トークン**を登録します。しかしオプションのツールセット（`helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`）を有効にすると、カタログには **43 個以上の追加ツール（合計 `66+` ツール）**が加わり、即座に Cursor の `40` ツール上限を超過すると同時に、巨大な Kubernetes API JSON ダンプ（`managedFields`、`last-applied-configuration`、無制限の `pods_log` ストリーム）が会話履歴へ流れ込むようになります。

---

## データソース境界とベンチマークサマリー

- **データソース**：**`公開リポジトリスキーマ抽出`**（`public_repo_extracted`）
- **検証根拠（`evidence_ref`）**：[`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server)（commit `d9728455ef83efe770529a3e674412e55de74ad8`、`pkg/toolsets/{core,config}/*.go`）
- **決定論的トークン計算式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **ツールセット範囲の注記**：`pkg/config/config.go` に基づくデフォルト有効ツールセット `["core", "config"]`（`23` ツール）を抽出しました。オプションのツールセット（`helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`）を有効にすると `43+` 個のツールが追加されます。

| 指標 | 数値 | 補足 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **23** | デフォルト `["core", "config"]`；オプション有効時は `66+` ツールに拡大 |
| **生スキーマ重量（`raw_tokens`）** | **7,094** tok/ターン | Turn 1 で `31,754` バイトの生 UTF-8 JSON を送信 |
| **1 ツールあたり平均（`avg_tokens_per_tool`）** | **308** tok/ツール | ルートとプロパティ間の説明文および正規表現の重複が主因 |
| **最小化後重量（`minified_tokens`）** | **3,818** tok/ターン | `outputSchema` がゼロでも `minify_tool_schema()` で **`-46.2%`** 削減 |
| **折り畳みプロキシ重量（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 総削減率（`reduction_pct`）** | **-94.5%** | `7,094 -> 387` トークン/ターン（オプションツールセット有効時は削減幅がさらに拡大） |
| **肥大化診断タグ（`bloat_tags`）** | `Verbose prose` | ルート/プロパティ重複と繰り返される `fieldSelector`/`limit`/`continue` 記述 |

クラウド/DevOps のマルチサーバー構成では、5 サーバー基準ワークステーション（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **5 サーバー合計 193 ツール、99,331 tok/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**、あるいは `comfy-mcp` `39` ツール ≈ `19,341` tok/ターン）と同様に、Kubernetes（デフォルト `7,094` tok、オプション有効時は約 `20k+`）が Docker、AWS、Azure、GitHub と重なって重い Turn 1 プレフィックスを形成します。

---

## なぜ Kubernetes MCP はコンテキストを消費するのか：2 層コスト分解

### 第 1 層：ルート/プロパティ間の重複と繰り返されるページネーション解説

抽出された `23` 個の Go ツール定義を精査すると、特徴的なスキーマの癖が見えてきます。`containers/kubernetes-mcp-server` は `outputSchema`（**`0/23`**）、`annotations`（**`0/23`**）、`_meta`（**`0/23`**）を一切出力しませんが、それでも `minify_tool_schema()` によって **46.2%（`7,094 -> 3,818` トークン）**が削減されます。その理由は次のとおりです。

1. **`inputSchema` ルート（`depth=0`）と `properties.*`（`depth=1`）での `description` と `pattern` 正規表現の重複**：`events_list`、`namespaces_list`、`nodes_log`、`nodes_top`、`pods_list`、`resources_list` などのツールで、Go スキーマ生成器がプロパティの `description` と検証用 `pattern`（例：`^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`）をルート `inputSchema` オブジェクトに引き上げつつ、`properties.*` 内部にも同じ文字列をそのまま残しています。
2. **繰り返される `fieldSelector`、`limit`、`continue` の長文解説（説明文 `1,273` トークン）**：7 つのリスト/トップ系ツール（`events_list`、`namespaces_list`、`pods_list`、`pods_list_in_namespace`、`pods_top`、`nodes_top`、`resources_list`）が、`limit`（`max_backend_response_bytes`）、不透明な `continue` ページネーショントークン、`kubernetes.io/docs/.../field-selectors/` リンクに関するまったく同じ複数文のドキュメントを繰り返しています。
3. **オプションツールセットによる急増（`23 -> 66+` ツール）**：`helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp` を有効にすると `43+` ツールが追加され、`tools/list` は Cursor の `40` ツール上限を突破し、Turn 1 トークンも 2〜3 倍に膨れ上がります。

#### `containers/kubernetes-mcp-server`（デフォルト `core` + `config`）の最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン | 最小化後トークン | 構造的要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | 重複したルート/プロパティ `pattern` ＋ `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` 解説 |
| 2 | `pods_top` | **545** | **278** | 重複したルート/プロパティ正規表現・説明文 ＋ `all_namespaces`/`namespace`/`name`/`label_selector` パラメータ |
| 3 | `pods_list_in_namespace` | **521** | **257** | 重複した `fieldSelector` 対応フィールド一覧 ＋ `limit`/`continue` ページネーション解説 |
| 4 | `pods_list` | **519** | **221** | 全 Namespace 向けに同様の `fieldSelector`/`labelSelector`/`limit`/`continue` 長文を反復 |
| 5 | `events_list` | **477** | **220** | 重複したルート `namespace` 説明 ＋ 11 フィールドの `fieldSelector` 一覧 ＋ `limit`/`continue` |

### 第 2 層：`managedFields`、`last-applied-configuration`、ログダンプ（`nodes_log` `tailLines: 0` / `pods_log` `tail`）

Kubernetes MCP の **第 2 層（`tools/call` 出力）**は、本番クラスタの障害調査で特に爆発しやすい領域です。
- **冗長な API オブジェクトの肥大化**：`pods_list`、`pods_list_in_namespace`、`pods_get`、`resources_list` は、`metadata.managedFields`（しばしばコンテナ spec 全体より長い）、`status.conditions`、巨大な `kubectl.kubernetes.io/last-applied-configuration` アノテーションを含む生の Kubernetes YAML/JSON リソースを返します。忙しい Namespace で `50` Pod を一覧表示するだけで、1 回のレスポンスで `40,000–120,000+` トークンを吐き出すことも珍しくありません。
- **無制限の取得とログストリーム**：スキーマ自体が、`limit` を省略するか `limit: 0` を指定すると全件取得を試みる旨を警告しています（`fails if the response exceeds max_backend_response_bytes`）。ログに関しては、`nodes_log` が `tailLines`（`Optional, 0 means all logs`）を使用する一方、`pods_log` は `tail`（`Optional, default: 100`）を使用します。`nodes_log(tailLines=0)` や大きすぎる `pods_log(tail=...)` を渡すと、数 MB の kubelet ログや CrashLoopBackOff ログが会話履歴へ直行します。

---

## 主要 6 つの MCP トークン削減ツールの公平な比較

| ソリューション | 主な対象層 | ライセンスと出典 | ランタイムとトランスポート | 仕組みと公開インターフェース | 検証済み削減効果 | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ（[Anthropic 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code サーバー側（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Anthropic API & Claude Code にロックイン；**第 2 層の `pods_list` / `pods_log` ダンプは保護しない** |
| **Atlassian Labs `mcp-compressor`** | 第 1 層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード + オプション `--shrinkfit`（20,000 文字超） | 初期 **70%–97%** 削減；`--shrinkfit` で 20k 超出力に上限設定 | ネイティブ Rust/PyO3/napi-rs 依存；`kubernetes-mcp-server` をリモート HTTP で運用する場合に最適；オフラインセッション監査なし |
| **`mcpproxy-go`** | 第 1 層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 単一 Go バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 隔離 & SARIF | 高い初期 BM25 削減（40/128 上限を回避） | デーモン管理＋隔離承認フローにより導入負荷が増加；第 2 層の可逆 JSON 圧縮なし |
| **MetaMCP** | 第 1 層：ワークスペース分離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離とツール単位トグル | 手動分割・トグル粒度に依存 | Docker/Node.js + DB が必須；アクティブワークスペース内で毎ターンの BM25 自動折り畳みなし；上流 README でメンテナンス遅延を記載 |
| **Terse** | 第 2 層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**、反復 JSON で **40%–80%+** 削減 | 反復的な `pods_list` / `events_list` JSON 配列には極めて有効だが、**第 1 層スキーマは折り畳まず**、非構造化 `pods_log` テキストへの効果も限定的 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリのみ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 制限 + `token-autopsy` | K8s で **94.5%** 削減（`7,094 -> 387`）、5 サーバー構成で **99.6%**（`99,331 -> 387`） | **`stdio` 専用**（クラスタ内リモート HTTP/SSE の `kubernetes-mcp-server` にはプロキシ不可）；**Python `>=3.11`** 必須；Terse 型可逆エンコードではなく **`16KB` ハード切り詰め**で長い Pod 一覧・ログをカット |

### リモートクラスタ HTTP vs. ローカル `kubeconfig` `stdio`

`containers/kubernetes-mcp-server` は（手元の `~/.kube/config` を読む）**ローカル `stdio`** でも、クラスタ内や踏み台ホスト上の **リモート Streamable HTTP/SSE** でも稼働できるため、構成に応じて使い分けてください。
- **ローカル `stdio` モード**：`hardfence mcp-diet` が `23`（または `66+`）ツールを `387` トークン/ターン（`-94.5%`）に折り畳み、意図しない `pods_list` / `pods_log` の洪水を `16KB` で止めます。巨大な Pod テーブルを欠損なく扱いたい場合は下段に **Terse** を重ねてください。
- **リモート HTTP/SSE クラスタエンドポイント**：`hardfence` は現時点で `stdio` 専用のため、**Atlassian Labs `mcp-compressor`**（`--shrinkfit` 有効）または **`mcpproxy-go`** を使用してください。

---

## 60 秒 CLI セルフ監査と意思決定ガイド

```bash
# 1. ローカル stdio MCP スキーマをオフラインで計測（オプション K8s ツールセットの有効状態も確認）
uvx hardfence mcp-audit

# 2. 過去 7 日間のトークン消費を分類（スキーマキャッシュミス vs pods_list / pods_log ダンプ）
uvx hardfence autopsy --days 7
```

**Kubernetes コスト管理チェックリスト：**
1. **使わないオプションツールセットを無効化する**：`tekton`、`kcp`、`otelcol`、`alertmanagement` を積極的に使わない限り、`["core", "config"]` のみに留めて生スキーマを `66+` ではなく `23` ツール（`7,094` tok）に抑えてください。
2. **エージェントへの指示で `limit`（例：`20–50`）、`pods_log` の `tail`（デフォルト `100`、過大な `tail` 値を避ける）、`nodes_log` の `tailLines`（例：`100`、決して `0` にしない）を必ず指定させる**：`pods_list`、`pods_log`、`nodes_log` による全クラスタダンプや数 MB ログ出力を防止します。
3. **第 1 層折り畳み ＋ 第 2 層ガード**：ローカル `stdio` の `kubeconfig` ワークフローには **`hardfence mcp-diet`**（`387` tok/ターン ＋ `16KB` ガード）、リモート HTTP エンドポイントには **`mcp-compressor`** を用い、構造化クラスタテーブルを可逆圧縮したいときは **Terse** を重ねてください。

---

## よくある質問（FAQ）

### 1. Kubernetes MCP には `outputSchema` がないのに、なぜ `minify_tool_schema()` で 46.2%（`7,094 -> 3,818`）も削減できるのですか？
`containers/kubernetes-mcp-server` はルート `inputSchema` レベル（`depth=0`）と各 `properties.*` 内部（`depth=1`）の双方に重複した `description` と `pattern` 正規表現を生成しており、さらに 7 つのリスト/トップ系ツール全体で `fieldSelector`、`limit`、`continue` のページネーション説明文を繰り返しているためです。ルートレベルの重複を削り長文説明を圧縮するだけで `3,276` トークン（`-46.2%`）削減でき、BM25 折り畳みを併用すれば `7,094` 全体を `387` トークン（`-94.5%`）まで抑えられます。

### 2. オプションツールセットを有効にすると、`kubernetes-mcp-server` はいくつツールを公開しますか？
`23` ツール（`7,094` トークン）の基準値はデフォルトの `["core", "config"]` ツールセット（`pkg/config/config.go`）のみを対象としています。オプションのツールセット（`helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`）を有効にすると `43+` 個のツールが追加され、`66` ツールを超えて Cursor の `40` ツール上限を突破します。

### 3. スキーマを折り畳んでも、なぜ `pods_list` や `resources_list` で大量のトークンが消費されるのですか？
第 2 層レスポンスの肥大化が原因です。Kubernetes API オブジェクトには冗長な `metadata.managedFields`、`status.conditions`、`last-applied-configuration` アノテーションが含まれます。必ず `limit` と `labelSelector`/`fieldSelector` フィルタを渡し、`nodes_log(tailLines=0)` や過大な `pods_log(tail=...)`（デフォルト `100`）を避け、安全網として `16KB` 切り詰めガード（`hardfence mcp-diet`）や `--shrinkfit`（`mcp-compressor`）を併用してください。

### 4. `hardfence` はクラスタ内でリモート HTTP 公開されている `kubernetes-mcp-server` をプロキシできますか？
いいえ。`hardfence` の `mcp-diet` プロキシは厳密に `stdio` 専用かつ Python `>=3.11` 必須です。`kubernetes-mcp-server` をローカルで `stdio` 実行する場合は利用できますが、リモートの Streamable HTTP や SSE デプロイには `Atlassian Labs mcp-compressor` または `mcpproxy-go` をご使用ください。

---

## 関連ベンチマーク
- **ベンチマーク一覧**：[日本語ベンチマーク一覧](../index.md)
- **総合マスター表**：[50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[Docker MCP（`3,232` tok）](../tools/docker.md) · [AWS MCP（`2,266` tok）](../tools/aws.md) · [Azure MCP（`48,933` tok）](../tools/azure.md)
