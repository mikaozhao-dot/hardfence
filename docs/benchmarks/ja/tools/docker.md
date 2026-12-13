**言語：** [English](../../en/tools/docker.md) | [簡体字中国語](../../zh-CN/tools/docker.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Docker MCP トークン消費ベンチマーク：19 ツールで毎ターン 3,232 トークン、本当に効くのは第 2 層ログダンプ対策

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリリンクを公平に評価しており、`hardfence` 自身の制約（`stdio` 専用で Web UI や HTTP/OAuth 非対応、Python `>=3.11` 必須、`16KB` ハード切り詰めなど）も隠さず記載しています。ローカル基準値はすべて `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

Linear（`77,477` トークン）や Jira（`22,490` トークン）のような巨大な SaaS カタログに比べると、`ckreiling/mcp-server-docker` は一見すると非常に軽量に見えます。**19 ツール合計で 1 ターンあたり 3,232 生入力トークン**にすぎないからです。それなのに、なぜ実際の DevOps セッションでは Docker MCP がコーディングエージェントのコンテキストウィンドウを頻繁に溢れさせるのでしょうか。

スキーマ抽出の結果は、2 つの明確な事実を示しています。第 1 に、**Docker MCP の初期スキーマ重量の 48.0% はコピー＆ペーストされた 3 つのコンテナ用 Pydantic スキーマに由来しており**、説明文の最小化ではほとんど減りません（`-2.5%`）。第 2 に、Docker *単体*を折り畳んで節約できるのは `2,845` トークン/ターン（`-88.0%`）にとどまる一方、**第 2 層のランタイムダンプ**（`tail="all"` 指定の `fetch_container_logs` や `list_containers(all=True)`）が 1 回の呼び出しで数十〜数百 KB ものログや停止コンテナ JSON をコンテキストへ送り込んでしまいます。

---

## データソース境界とベンチマークサマリー

- **データソース**：**`公開リポジトリスキーマ抽出`**（`public_repo_extracted`）
- **検証根拠（`evidence_ref`）**：[`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker)（commit `57a7df208fdc2362505835f670e53c66f3717c48`、`src/mcp_server_docker/server.py`）
- **決定論的トークン計算式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| 指標 | 数値 | 補足 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **19** | Cursor の 40 ツール上限および OpenAI / VS Code の 128 関数上限を大きく下回る |
| **生スキーマ重量（`raw_tokens`）** | **3,232** tok/ターン | Pydantic ツールモデルから抽出した `23,868` バイトの生 UTF-8 JSON |
| **1 ツールあたり平均（`avg_tokens_per_tool`）** | **170** tok/ツール | コンテナライフサイクル用 3 ツール（各 `495–544` tok）が平均を押し上げ |
| **最小化後重量（`minified_tokens`）** | **3,151** tok/ターン | `minify_tool_schema()` でわずか **`-2.5%`**（`-81` tok） — 削れる冗長説明やメタデータがほぼない |
| **折り畳みプロキシ重量（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 総削減率（`reduction_pct`）** | **-88.0%** | `3,232 -> 387` トークン/ターン（単体で `2,845` tok 削減） |
| **肥大化診断タグ（`bloat_tags`）** | `Deep schemas` | コンテナ作成系ツールにまたがるネストされた Pydantic `anyOf[..., null]` ブロック |

### 単体運用 vs. マルチサーバー構成での率直な評価

規模感については率直に評価すべきです。`mcp-server-docker` が `.mcp.json` に登録された**唯一**の MCP サーバーである場合、`3,232` トークン/ターンが Turn 1 で 200k コンテキストウィンドウを圧迫し切ることはなく、折り畳みによる節約も `2,845` トークン/ターン（`-88.0%`）です。Docker の第 1 層コストが効いてくるのは、`kubernetes`（`7,094`）、`github`、`linear`（`77,477`）、`azure`（`48,933`）などと共に実際の開発スタックに組み込まれるときです。基準となる 5 サーバー構成ワークステーション（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **5 サーバー合計 193 ツール、99,331 tok/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**、および参考の `comfy-mcp` `39` ツール ≈ `19,341` tok/ターン）と同様に、複数サーバーを一括で `387` トークンに抑えつつ、Docker 特有の**第 2 層出力安全ガード**を効かせる場面で真価を発揮します。

---

## なぜ Docker MCP はこの構造になるのか：2 層コスト分解

### 第 1 層：3 つの複製された Pydantic コンテナツールに集中する `48.0%` のスキーマ重量

`src/mcp_server_docker/server.py` から抽出した 19 個のスキーマを調べると、`minify_tool_schema()` が `-2.5%`（`3,232 -> 3,151` トークン）しか削れない理由が明確になります。

1. **フレームワークのメタデータノイズがゼロ**：`outputSchema`、`annotations`、`_meta` を出力する FastMCP や TypeScript SDK 製サーバーとは異なり、`ckreiling/mcp-server-docker` は `outputSchema`（**`0/19`**）、`annotations`（**`0/19`**）、`_meta`（**`0/19`**）を一切含みません。19 ツール全体の `description` テキストも合計わずか **`170` トークン**です。
2. **3 つの重複した Pydantic `anyOf` コンテナスキーマ（`1,550 / 3,232 = 48.0%`）**：サーバー全体のトークン占有量のほぼ半分は `recreate_container`（`544`）、`run_container`（`511`）、`create_container`（`495`）の 3 つが占めています。各ツールは `name`、`entrypoint`、`command`、`network`、`environment`、`ports`、`volumes`、`labels` に対して Pydantic が生成したまったく同じ null 許容ユニオンラッパー（`anyOf: [{type: ...}, {type: "null"}]`）を重複定義しています。`ports` パラメータ単体でも **4 階層のネストスキーマ**（`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`）に展開されます。
3. **最小化が効かず折り畳みが必要な理由**：削れる冗長 docstring や `outputSchema` ブロックが存在しないため、これら `3,232` トークンを `400` 未満へ圧縮できるのは**遅延ツール折り畳み**（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、`defer_loading`）だけです。

#### `ckreiling/mcp-server-docker` の最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン | 最小化後トークン | 構造的要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | 重複した Pydantic コンテナ設定（4 階層 `ports` `anyOf`、`environment`、`volumes`、`labels`）＋ 任意の `container_id` |
| 2 | `run_container` | **511** | **511** | 同一の深いネスト `anyOf[..., null]` パラメータスキーマ（最小化で削減可能なトークンは `0`） |
| 3 | `create_container` | **495** | **495** | 自動起動なしの同一コンテナパラメータツリー（最小化で削減可能なトークンは `0`） |
| 4 | `list_images` | **208** | **177** | `filters` の `anyOf` オブジェクト（`dangling`, `label`, `reference`）＋ `all`/`name` オプション |
| 5 | `create_network` | **162** | **162** | `driver`、`internal`、`labels`、`options` の null 許容 Pydantic フィールド |

### 第 2 層：`fetch_container_logs(tail="all")` と `list_containers(all=True)` のコンテキスト爆弾

Docker のデバッグループにおいて、**真の課金キラーは第 2 層（`tools/call` 出力）**です。
- **`fetch_container_logs`**：クラッシュしているマイクロサービスに対して `tail="all"`（または `tail=5000` など大きな値）を指定すると、膨大なスタックトレース、繰り返されるヘルスチェックログ、ANSI カラーシーケンスがそのままプロンプト履歴に注入されます。
- **`list_containers(all=True)` / `list_images(all=True)`**：数十個の停止済みコンテナやダングリングビルドレイヤーが残っている開発機や CI ランナー上で、ページネーションなしの全コンテナ/イメージメタデータ JSON を返すと、反復的な JSON キーが以降のすべてのデバッグターンで再送され続けます。

---

## 主要 6 つの MCP トークン削減ツールの公平な比較

| ソリューション | 主な対象層 | ライセンスと出典 | ランタイムとトランスポート | 仕組みと公開インターフェース | 検証済み削減効果 | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ（[Anthropic 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code サーバー側（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Anthropic API & Claude Code にロックイン；**`fetch_container_logs` による第 2 層の巨大ログ爆撃を制限も圧縮もしない** |
| **Atlassian Labs `mcp-compressor`** | 第 1 層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード + オプション `--shrinkfit`（20,000 文字超） | 初期 **70%–97%** 削減；`--shrinkfit` で 20k 超出力に対応 | ネイティブ Rust/PyO3/napi-rs 依存；オフラインセッション課金監査やキャッシュ崩壊診断なし |
| **`mcpproxy-go`** | 第 1 層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 単一 Go バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 隔離 & SARIF | マルチサーバー環境で高い初期 BM25 削減 | 19 ツールのローカル Docker サーバー単体には常駐デーモン＋隔離承認フローが重厚；第 2 層可逆 JSON 圧縮なし |
| **MetaMCP** | 第 1 層：ワークスペース分離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離とツール単位トグル | 手動分割粒度に依存 | **皮肉な依存関係**：MetaMCP 自体が Docker + DB を要求；ワークスペース内で毎ターンの BM25 自動折り畳みなし；上流 README でメンテナンス遅延を記載 |
| **Terse** | 第 2 層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**、反復 JSON 配列で **40%–80%+** 削減 | `list_containers` / `list_images` の JSON 配列には最適だが、**非構造化の生 `fetch_container_logs` テキストには効きにくく**、第 1 層も削減しない |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリのみ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25 + `16KB`（`16,384 B`）切り詰めガード + `token-autopsy` | Docker で **88.0%** 削減（`3,232 -> 387`）、5 サーバー構成で **99.6%**（`99,331 -> 387`） | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）；**Python `>=3.11`** 必須；Terse 型可逆エンコードではなく **`16KB` ハード切り詰め**のため長大ログ/リストの末尾行が切れる |

### Docker に適したガードの選び方

- 主な課題が **無制限の `fetch_container_logs` テキスト出力**である場合、`hardfence mcp-diet` の `16KB`（`16,384` バイト）上限または `mcp-compressor --shrinkfit`（20k 文字超）を使えば、クラッシュした 1 コンテナが 150k トークンをコンテキストに流し込む事故を防げます（一方 `defer_loading` と `MetaMCP` には第 2 層出力保護がありません）。
- 切り詰めなしで **巨大な構造化 `list_containers` / `list_images` 配列を頻繁に確認する**場合は、`mcp-diet` や `mcp-compressor` の下段に **Terse** を重ねてください。

---

## 60 秒 CLI セルフ監査と意思決定ガイド

1 分以内にローカルで Docker + DevOps MCP スタック全体を監査できます。

```bash
# 1. ローカル stdio MCP スキーマ全体をオフラインで計測（Docker + K8s + GitHub 等）
uvx hardfence mcp-audit

# 2. 過去 7 日間の消費原因がコンテナログかスキーマキャッシュミスかを確認
uvx hardfence autopsy --days 7
```

**実践的な Docker 運用推奨事項：**
1. **Docker のみをマウントしている場合**：第 1 層を過剰に作り込む必要はありません。`fetch_container_logs` に `tail=100`（決して `"all"` を使わない）、`list_containers` に `all=False` を指定するよう制御するか、`16KB` 出力ガード目的で `hardfence mcp-diet` を使用してください。
2. **Docker を `kubernetes`、`aws`、`linear`、`github` と併用している場合**：ローカル `stdio` スタック全体を **`hardfence mcp-diet`**（全サーバー合計で `387` tok/ターン固定）または **`mcp-compressor`** 配下に折り畳んでください。
3. **コンテナ/イメージ一覧 JSON 配列を欠損なく取得したい場合**：第 1 層プロキシの下段に **Terse** を重ねてください。

---

## よくある質問（FAQ）

### 1. Docker MCP は 3,232 トークン/ターンしかないのに、単体で折り畳む価値はありますか？
単体で `ckreiling/mcp-server-docker` を折り畳んだ場合の節約量は `2,845` トークン/ターン（`3,232 -> 387`、`-88.0%`）であり、`linear`（`77,477`）や `azure`（`48,933`）に比べると控えめです。Docker の折り畳みが大きな価値を持つのは、他の重い DevOps MCP（`kubernetes`、`aws`、`github`）と併用するとき、そして `fetch_container_logs` を監視する `mcp-diet` の `16KB` レスポンス切り詰めガードが欲しいときの 2 ケースです。

### 2. なぜ `minify_tool_schema()` では Docker MCP を 2.5%（`3,232 -> 3,151`）しか減らせなかったのですか？
`ckreiling/mcp-server-docker` はすでに説明文が最小限（19 ツール合計でわずか `170` トークン）であり、`outputSchema`/`annotations`/`_meta` ブロックもゼロだからです。トークンのほぼ半分（`1,550 / 3,232 = 48.0%`）は `recreate_container`、`run_container`、`create_container` に重複定義された構造的な Pydantic `anyOf[..., null]` 定義の内部にあり、最小化処理では型検証を壊さずに削除することができません。

### 3. Docker MCP で最大の「第 2 層トークンの罠」は何ですか？
`tail="all"`（または大きな行数）を指定した `fetch_container_logs` と、多数の終了済みコンテナが残ったホスト上での `list_containers(all=True)` です。たった 1 回のノイジーなスタックトレースダンプが、コンテキストコンパクションまで毎ターン再送され続けます。

### 4. これらの Docker の数値は稼働中の Docker デーモンで計測したものですか、それともソース抽出ですか？
**公開リポジトリスキーマ抽出（`public_repo_extracted`）**による計測値です。`ckreiling/mcp-server-docker`（`src/mcp_server_docker/server.py`、commit `57a7df208fdc2362505835f670e53c66f3717c48`）から直接抽出し、決定論的計算式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出しています。

---

## 関連ベンチマーク
- **ベンチマーク一覧**：[日本語ベンチマーク一覧](../index.md)
- **総合マスター表**：[50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[Kubernetes MCP（`7,094` tok）](../tools/kubernetes.md) · [AWS MCP（`2,266` tok）](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
