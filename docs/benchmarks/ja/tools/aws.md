**言語：** [English](../../en/tools/aws.md) | [簡体字中国語](../../zh-CN/tools/aws.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# AWS MCP（`awslabs/mcp` — `aws-api-mcp-server`）トークン消費ベンチマーク：プロンプト解説肥大化、Monorepo 拡散、バッチ CLI ペイロード

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・GitHub リンクを公平に評価しています。`hardfence` 自身も現時点では厳密に `stdio` 専用（Web GUI、リモート Streamable HTTP、OAuth プロキシ非対応）、Python `>=3.11` 必須、可逆 JSON シリアライズではなく `16KB`（`16,384` バイト）のハードレスポンス切り詰めを適用するといった制約があります。すべてのスキーマ計測値は `uvx hardfence mcp-audit` によりオフラインで監査可能です。

> **データソース境界 — 公開リポジトリスキーマ抽出（`public_repo_extracted`）**：クラウドインフラ系 MCP は有効なクラウド認証情報がないとライブ呼び出しができないため、本ベンチマークの AWS MCP トークン値はすべて上流の公開リポジトリ [`awslabs/mcp`](https://github.com/awslabs/mcp)（commit `6c9aade7988bd352dd7a77427e60efbc087e078a`、`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`）から直接抽出し、`hardfence` の決定論的トークン計算式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出しています。

---

## エグゼクティブサマリーとベンチマークスナップショット

一見すると、`aws-api-mcp-server` は巨大なマルチエンドポイント型クラウド MCP サーバーに比べて驚くほど小規模に見えます。AWS Labs はサービスごと・API アクションごとに 1 ツールを登録する代わりに、AWS CLI 全体を **3 つのメタツール**（`suggest_aws_commands`、`call_aws`、`get_execution_plan`）の背後に集約しているためです。

しかし、その **3 ツールだけでも毎ターン `2,266` 生トークンを消費します**。**1 ツールあたり平均 `755` トークン**という数値は、[Azure MCP](../tools/azure.md)（`368` tok/ツール）や [Cloudflare MCP](../tools/cloudflare.md)（`320` tok/ツール）の 2 倍以上の密度です。さらに興味深いことに、決定論的スキーマ最小化（`minify_tool_schema()`）を実行するだけでその重量の **85.4%**（`2,266 → 331` トークン）が削ぎ落とされます。つまり `aws-api-mcp-server` の初期コストのほぼすべては、パラメータの複雑さではなく**プロンプトエンジニアリング用の長文解説**なのです。

| 指標 | 数値 | 補足 |
|---|---:|---|
| **データソース** | `公開リポジトリスキーマ抽出` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **公開ツール数（`tools/list`）** | `3` | `suggest_aws_commands`、`call_aws`、`get_execution_plan` |
| **生初期スキーマ負荷** | `2,266` tok/ターン | Turn 1 およびキャッシュミスごとに毎回再注入 |
| **1 ツールあたり平均トークン** | `755` tok | クラウド MCP の中でツールあたりの記述密度が最も高い |
| **最小化後スキーマトークン** | `331` tok | 説明文・docstring の削除だけで **`-85.4%`** 削減 |
| **折り畳みプロキシトークン（`hardfence mcp-diet`）** | `387` tok/ターン | `mcp_discover` + `mcp_invoke` 固定マイクロカーネル（`-82.9%`） |
| **検出された肥大化タグ** | `Verbose prose`, `Deep schemas` | 重複した非推奨バナー ＋ インライン CLI マニュアル |

単体サーバーでの損益計算を率直にお伝えすると、`.mcp.json` に登録されている MCP サーバーが `aws-api-mcp-server` **だけ**の場合、`hardfence mcp-diet` で折り畳むと `2,266 → 387` トークン/ターン（`-82.9%`、1 ターンあたり `1,879` トークン節約）になりますが、純粋なスキーマ最小化（`331` トークン）より `56` トークン重く、発見用のラウンドトリップも 1 回増えます。したがって `aws` 単体での折り畳みは劇的ではなく、同じモノレポ内の `aws-iac-mcp-server`（`8` ツール、`4,770` 生トークン）、[Kubernetes MCP](../tools/kubernetes.md)（デフォルト `23` ツール、`7,094` 生トークン）、[Azure MCP](../tools/azure.md)（`133` ツール、`48,933` 生トークン）、[Cloudflare MCP](../tools/cloudflare.md)（`172` ツール、`55,112` 生トークン）といった実戦の DevOps スタックと並べて運用するときに真価を発揮します。5 サーバー構成の基準ワークステーション（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471` = **193 ツール = 99,331 tok/ターン**、参考の `comfy-mcp` `39` ツール ≈ `19,341` tok/ターン）でも、`mcp-diet` は全体の初期フットプリントを **`387` トークン/ターン（`-99.6%`）**に固定します。

---

## アーキテクチャ、非推奨通知、`top_heavy_tools` の内訳

`aws-api-mcp-server` が公開する全 3 ツールの正確なトークン内訳は以下のとおりです。

| ツール名 | 生トークン | 最小化後トークン | 最小化削減率 | 主な肥大化メカニズム |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89.9%` | `3,000` 文字のプロンプトマニュアル ＋ 9 件の自然言語クエリ例 |
| `call_aws` | `907` | `152` | `-83.2%` | `2,791` 文字の構文ガイド、シェル制約、`anyOf` ユニオン型 |
| `get_execution_plan` | `424` | `85` | `-80.0%` | `1,305` 文字のワークフロー強制指示 ＋ 非推奨ヘッダー |
| **合計（`3` ツール）** | **`2,266`** | **`331`** | **`-85.4%`** | **プロンプト長文がスキーマ重量の 85% 超を占有** |

抽出した `server.py` のスキーマを直接検証すると、3 つの構造的な特徴が明らかになります。

1. **同一の `DEPRECATION NOTICE` が 3/3 ツールにコピーされている**：全ツール（`suggest_aws_commands`、`call_aws`、`get_execution_plan`）の冒頭にまったく同じ 3 行の `DEPRECATION NOTICE` が埋め込まれており、`aws-api-mcp-server` が開発終了フェーズに入り、会話の最後に `src/aws-api-mcp-server/MIGRATION.md` へのリンクをユーザーへ案内する（新しい統合版 AWS MCP Server への移行を推奨する）よう LLM に指示しています。この定型文が毎ターン 3 回ずつ課金されます。
2. **Description に偽装されたインラインプロンプトマニュアル**：`suggest_aws_commands` の `inputSchema` は単一の `query` 文字列（`maxLength: 2000`）にすぎないにもかかわらず、`description` には `IMPORTANT`、`DO NOT use`、`Best practices for query formulation`、`CRITICAL: Query Granularity`、4 ステップの EC2/EBS 分解手順、そして **9 件の完全なクエリ例**（合計 `3,000` 文字）が詰め込まれています。同様に `call_aws` も単発 vs バッチ実行、`--region *`、禁止シェル演算子（`|`, `grep`, `awk`, `>`, `$()`）の解説に `2,791` 文字を費やし、`cli_command` を `anyOf[string, array<string>]`、`max_results` を `anyOf[integer, null]` でラップしています。
3. **`awslabs/mcp` モノレポ内部の拡張**：チームは `aws-api-mcp-server` だけで止まりません。同じ `awslabs/mcp` モノレポ内には `aws-iac-mcp-server`（`8` ツール、**`4,770` 生トークン**）、`ccapi-mcp-server`（`14` ツール）、さらに IAM、EKS、S3、Lambda、CloudWatch、CDK などを扱う数十個のサービス別サーバーが存在します。`aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` をマウントしただけで、Kubernetes や Git サーバーを追加する前から 25 ツール・10,000 トークン超が積み上がります。

---

## 2 層コストメカニズム：なぜ `aws-api-mcp-server` でもコンテキストを浪費するのか

### 第 1 層：Prompt Cache 崩壊とモノレポ多重積み上げ
`55,112` トークンの巨大カタログと並ぶと `2,266` トークンは小さく見えるため、エンジニアは `.mcp.json` 内の AWS を見落としがちです。しかし第 1 層の浪費は 2 つの場面で増幅します。
- **マルチサーバーのプレフィックス感度**：`awslabs/mcp` のサービス別サーバーを追加または切り替えるたびに統合ツールリストのプレフィックス順序・内容が変化し、会話全体の Anthropic / OpenAI Prompt Cache が無効化されます。
- **Terraform / CloudFormation 適用中の 5 分間 TTL 失効**：インフラ作業ではスタックの収束待ちや CI チェック待ちで頻繁に手が止まります。5 分を超える待機が発生するとキャッシュ済みプレフィックスが失効し、次のステータス確認で接続済みの全 DevOps スキーマに対して再びキャッシュ書き込みが発生します。

### 第 2 層：`tools/call` ペイロードスノーボール（`--region *` とバッチ展開）
`aws-api-mcp-server` でより大きな危険が潜むのは **第 2 層（`tools/call`）**です。`call_aws` の説明文はモデルに対して明示的に以下を指示しています。
- リージョンごとにループするのではなく、`--region *` を使って**有効な全 AWS リージョン**に対してコマンドを一括実行すること。
- 可能な限り複数の独立したコマンドを配列で `cli_command` に渡し、バッチ実行すること。

この設計はラウンドトリップを減らせる一方で、巨大なレスポンス爆弾を生み出します。フィルタなしの `call_aws(cli_command="aws ec2 describe-instances --region *")`、IAM ポリシーツリーのダンプ、CloudWatch ログの tail を 1 回実行するだけで、1 回のツール応答に **20KB〜100KB 以上のネストされた AWS JSON** が出力されます。会話履歴に書き込まれたそのペイロードは、コンテキストコンパクションが発動するまで以降のすべてのターンで再送され続けます。

---

## クラウド・DevOps MCP スタック向け 6 ソリューション比較マトリクス

現在アクティブにメンテナンスされている 6 つの MCP トークン削減ソリューションは、AWS ワークフローに対してそれぞれ異なるアプローチをとります。

| ソリューション | 主な対象層 | ライセンス / ランタイム | トランスポート | 仕組みとインターフェース | 検証済み削減効果 | AWS チームにとっての率直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（プロキシプロセス `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Claude API / Claude Code にロックイン；Cursor、Codex CLI、Antigravity では使用不可；第 2 層 JSON 圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階設定 `low/medium/high/max`；オプション `--shrinkfit`（20k 文字超） | 初期ロードを **70%–97%** 削減 | コンパイル済みネイティブバイナリが必要；オフラインの非 MCP セッション課金監査やキャッシュ崩壊診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | MIT；コンパイル済み Go バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`）+ TPA 隔離 + SARIF | 高い初期 BM25 削減（40/128 上限を回避） | デーモン管理＋隔離承認フローにより運用負担が増加；第 2 層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | MIT；Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグル、メタデータ上書き | ワークスペース分割粒度に依存 | 重厚な Docker/DB スタックが必要；アクティブワークスペース内で毎ターンの BM25 折り畳みなし；上流でメンテナンス遅延を注記 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | 第 1 層スキーマ折り畳みは **0%**；初回フォーマット説明のオーバーヘッドあり；第 1 層の折り畳みプロキシとの併用が必要 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0`） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 切り詰め + `token-autopsy` | 5 サーバー基準で **`99.6%`**（`99,331 → 387`）、`aws` 単体で **`82.9%`** 削減 | **`stdio` 専用**（Web UI、Streamable HTTP、OAuth 非対応）；Python `>=3.11` 必須；`16KB` ハード切り詰めにより超過行が省略される |

### AWS において各ツールが優位に立つ（または劣る）場面
- **`Terse` が輝く場面**：AWS CLI の JSON（`Reservations`、`Instances`、`SecurityGroups`、`Tags`）は同じキーを何百回も繰り返すため、`Terse` は 1 つの ARN やタグも失わずに `call_aws` 応答を **40%–80%+** 圧縮できます。これに対し `hardfence` のハード `16KB` 切り詰めは末尾のインスタンスをカットするため、`--query` やページネーションとの併用が前提になります。
- **`mcp-compressor` や `mcpproxy-go` が勝る場面**：`MIGRATION.md` に従ってリモートの Streamable HTTP / OAuth エンドポイントへ移行する場合や、信頼できない docstring を含む多数のコミュニティ IaC サーバーを組み合わせる場合は、`mcp-compressor` の HTTP/OAuth 対応や `mcpproxy-go` の TPA 隔離・`call_tool_destructive` 分類が、`stdio` 専用の `hardfence` では対処できない領域をカバーします。
- **`hardfence` が勝る場面**：サードパーティ PyPI 依存ゼロでローカル `stdio` の AWS、IaC、Kubernetes、Git サーバーを Cursor、Claude Code、Codex CLI 間で共通利用し、`mcp-diet` でスタック全体を `387` トークン/ターンに平坦化しつつ、`token-autopsy` で CLI 出力とキャッシュ失効のどちらが課金急増の原因かを検証したい場合に最適です。

---

## 60 秒 CLI セルフ監査とシナリオ別意思決定ガイド

ネットワーク通信ゼロで、実際の AWS + DevOps MCP フットプリントを 1 分以内にオフライン計測できます。

```bash
# 1. 設定済みのすべての stdio MCP サーバーの Turn 1 スキーマ負荷を検査
uvx hardfence mcp-audit

# 2. 過去 7 日間の実際のセッション消費要因を特定（スキーマ vs 第 2 層ペイロード vs キャッシュミス）
uvx hardfence autopsy --days 7

# 3. 重いマルチサーバー stdio スタックを 387 トークンマイクロカーネル配下へ折り畳み（可逆）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### AWS エンジニア向け意思決定マトリクス
1. **`aws-api-mcp-server`（3 ツール）だけを単体で使う場合**：そのまま直結し、`--query`（JMESPath フィルタ）と `max_results` を徹底したうえで、`call_aws` の出力が履歴を圧迫するなら **Terse** でラップしてください。
2. **`aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes / Cloudflare をローカル `stdio` で同時運用する場合**：**`hardfence mcp-diet`**（または **`mcp-compressor`**）を有効にしてスタック全体を `387` トークン/ターン前後へ圧縮し、可逆な AWS JSON ペイロードが必要なら下段に **Terse** を重ねてください。
3. **Claude Code のみに標準化している場合**：追加プロキシなしで **Anthropic Tool Search（`defer_loading: true`）** を使用してください。
4. **リモート HTTP/OAuth AWS MCP エンドポイントや未監査のサードパーティ IaC サーバーへ移行する場合**：**`mcp-compressor`**（HTTP/OAuth + `--shrinkfit`）または **`mcpproxy-go`**（TPA 隔離 + 破壊的操作ゲート）を選んでください。
5. **GUI 上で AWS 本番運用とフロントエンド開発を明確に分離したい場合**：**MetaMCP** のワークスペース分離を使い、無関係なタスク時に AWS ツールが読み込まれないようにしてください。

---

## よくある質問（FAQ）

### 1. なぜ `aws-api-mcp-server` は 3 ツールしかないのに 1 ツールあたり平均 755 トークンにもなるのですか？
`2,266` トークン全体の **85% 超**が `description` フィールドに埋め込まれたプロンプト解説文に由来するためです。3 ツールすべてが同じ 3 行の `DEPRECATION NOTICE` を繰り返し、`suggest_aws_commands` は 9 つの自然言語クエリ例と粒度ルール（`3,000` 文字）、`call_aws` はバッチ・シェル制約（`2,791` 文字）を内蔵しています。`minify_tool_schema()` を実行すると `2,266` から `331` トークン（`-85.4%`）まで削減されます。

### 2. `aws-api-mcp-server` 単体をプロキシで折り畳む価値はありますか？
単体では、`hardfence mcp-diet` により `aws-api-mcp-server` を `2,266 → 387` トークン/ターン（`-82.9%`）に減らして `1,879` トークン/ターン節約できますが、発見呼び出しが 1 回増えるうえ、純粋な最小化（`331` トークン）よりは `387` トークンの方がわずかに大きくなります。折り畳みの効果が明確に出るのは、`aws-api-mcp-server` を `aws-iac-mcp-server`（`4,770` tok）、`ccapi-mcp-server`（`14` ツール）、Kubernetes、Azure、Cloudflare と同じ `.mcp.json` に並べる場合です。

### 3. AWS MCP ワークフローにおける第 2 層トークン爆発の原因は何ですか？
`call_aws` が `--region *`（マルチリージョン展開）と CLI コマンドの配列バッチ実行を明示的に推奨しているためです。有効な全リージョンに対してフィルタなしの `describe-*` やログコマンドを実行すると、1 ターンで 20KB〜100KB 以上の AWS JSON が返却され、AWS CLI の `--query` / `max_results` による絞り込み、`Terse` による可逆圧縮、または `mcp-diet` の `16KB` 上限で抑えない限り以降の全ターンで再送されます。

### 4. `aws-api-mcp-server` は現在も活発に機能アップデートされていますか？
いいえ。抽出したコミット（`6c9aade7988bd352dd7a77427e60efbc087e078a`）の全 3 ツールのスキーマ冒頭に `DEPRECATION NOTICE: The AWS API MCP server is entering end of development` と明記されており、新しい AWS MCP Server への移行ガイドとして `src/aws-api-mcp-server/MIGRATION.md` が案内されています。

---

## 関連ベンチマーク
- [日本語ベンチマーク一覧](../index.md)
- [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Azure MCP（`Azure/azure-mcp`）トークンベンチマーク](../tools/azure.md)
- [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）トークンベンチマーク](../tools/cloudflare.md)
- [Kubernetes MCP（`containers/kubernetes-mcp-server`）トークンベンチマーク](../tools/kubernetes.md)
