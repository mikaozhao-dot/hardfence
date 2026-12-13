**言語：** [English](../../en/tools/azure.md) | [簡体字中国語](../../zh-CN/tools/azure.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Azure MCP（`Azure/azure-mcp`）トークン消費ベンチマーク：133 ツール、40.1% の定型フラグ重複とツール上限突破

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・GitHub リンクを公平に評価しています。`hardfence` 自身も現時点では厳密に `stdio` 専用（Web GUI、リモート Streamable HTTP、OAuth プロキシ非対応）、Python `>=3.11` 必須、可逆 JSON シリアライズではなく `16KB`（`16,384` バイト）のハードレスポンス切り詰めを適用するといった制約があります。すべてのスキーマフットプリントは `uvx hardfence mcp-audit` によりオフラインで監査可能です。

> **データソース境界 — 公開リポジトリスキーマ抽出（`public_repo_extracted`）**：Azure MCP のライブ実行には認証済み Azure サブスクリプションが必要なため、本ベンチマークの数値はすべて上流リポジトリ [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp)（commit `54f04ab1ade20b4adc4955cffea0833788307596`、`areas/*/src/*/Commands/**/*Command.cs` + `*Setup.cs` + `*OptionDefinitions.cs`）から直接抽出し、`hardfence` の決定論的トークン計算式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出しています。

---

## エグゼクティブサマリーとベンチマークスナップショット

[`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) をフル操作モード（`--mode all`、`CommandFactoryToolLoader` 経由）で起動すると、32 の Azure サービス領域（`storage`、`keyvault`、`loadtesting`、`monitor`、`mysql`、`postgres`、`appconfig`、`kusto`、`deploy`、`servicebus`、`sql`、`workbooks`、`cosmos`、`foundry`、`redis`、`search` 等）にまたがる **133 個の個別ツール**が公開されます。

Turn 1 の時点で、これら **133 ツールが `48,933` 生トークン**（**1 ツールあたり約 `368` トークン**）をシステムプレフィックスへ注入し、プロンプトを 1 文字も処理しないうちから 200k トークンコンテキストウィンドウの約 4 分の 1 を占有します。さらに致命的なことに、`133` ツールという数は **Cursor の 40 ツール上限、OpenAI の 128 関数上限、VS Code の 128 ツール上限をすべて即座に突破**します。Microsoft がデフォルトで ~32 個の名前空間ルーターツールへ集約する `namespace` モード（`ServerToolLoader`）を搭載しているのも、まさにこの 128 ツール上限を回避するためです。

| 指標 | 数値 | 補足 |
|---|---:|---|
| **データソース** | `公開リポジトリスキーマ抽出` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **公開ツール数（`--mode all`）** | `133` | `32` サービス領域（`namespace` モードでは約 32 ルーターに縮小） |
| **生初期スキーマ負荷** | `48,933` tok/ターン | 40 ツール（Cursor）および 128 ツール（OpenAI / VS Code）の上限を超過 |
| **1 ツールあたり平均トークン** | `368` tok | 認証・サブスクリプションフラグの反復定義で大幅に肥大化 |
| **最小化後スキーマトークン** | `26,976` tok | 説明文削除で `-44.9%` 削減しても 133 ツールが残存 |
| **折り畳みプロキシトークン（`hardfence mcp-diet`）** | `387` tok/ターン | `mcp_discover` + `mcp_invoke` 固定マイクロカーネル（**`-99.2%`**） |
| **検出された肥大化タグ** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `40.1%`（`19,645` tok）が 3 つの共通フラグの反復に消費 |

`48,933` トークンをワークステーション規模に当てはめてみると、5 サーバー基準テスト環境（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`）では **193 ツール合計 = `99,331` トークン/ターン**（折り畳み後 **`387` トークン/ターン、`-99.6%`**、参考の `comfy-mcp` は `39` ツール ≈ `19,341` tok/ターン）でした。つまり `--mode all` の Azure MCP サーバー 1 つだけで、その 5 サーバー構成ワークステーション予算のほぼ半分を消費してしまい、[Cloudflare MCP](../tools/cloudflare.md)（`55,112` 生トークン）、[Kubernetes MCP](../tools/kubernetes.md)（`7,094` 生トークン）、[AWS MCP](../tools/aws.md)（`2,266` 生トークン）と組み合わせると即座に余裕がなくなります。

---

## アーキテクチャ、`namespace` モードの注意点、`top_heavy_tools` の内訳

`Azure/azure-mcp`（`--mode all`）における最も重い上位 5 ツールは、文字列埋め込み JSON スキーマと冗長な可観測性クエリスキーマという 2 つの肥大化パターンを鮮明に示しています。

| ツール名 | 生トークン | 最小化後トークン | 最小化削減率 | 主な肥大化メカニズム |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1,397` | `309` | `-77.9%` | `state.description` 内に生の JSON Schema 文字列全体を組み込み |
| `azmcp_deploy_architecture_diagram_generate` | `1,188` | `582` | `-51.0%` | 長大なワークスペース走査プロンプト指示 ＋ 多彩なトポロジ入力 |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42.4%` | 多パラメータの負荷テスト設定 ＋ 共通認証・サブスクリプションフラグ |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53.0%` | KQL クエリガイド ＋ リソース/ワークスペースパラメータ ＋ 共通フラグ |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25.6%` | 高密度なメトリクスフィルタ/集計スキーマ ＋ 反復オプション定型句 |

抽出した C# コマンド定義を精査すると、`azure` が `48,933` トークンに達する理由と、**最小化だけでは解決しない理由**がわかります。

1. **`40.1%`（`19,645` トークン）が 3 つの同一パラメータの反復に消費されている**：全コマンドが共通の Azure CLI オプション定義を継承しているため、`resource-group` が **`132/133` ツール**、`auth-method`（`'credential'`, `'key'`, `'connectionString'`）が **`128/133` ツール**、`subscription` が **`115/133` ツール**で繰り返し定義されています。これら 3 つのまったく同じプロパティ定義だけでカタログ全体の **`19,645` トークン**を浪費しています。
2. **文字列内にスキーマを埋め込むアンチパターン**：`azmcp_cloudarchitect_design` では `state` プロパティの型が `"string"` であるにもかかわらず、`state.description` の中に多階層の完全な JSON Schema 文字列（`architectureComponents`、`architectureTiers`、`requirements.explicit/implicit/assumed`、`confidenceFactors`）が埋め込まれており、1 ツールで `1,397` 生トークン（最小化後 `309`）に達しています。
3. **`--mode all` vs. デフォルト `namespace` モード**：Azure MCP のデフォルト `ServerToolLoader` は VS Code の 128 ツール上限を避けるため約 32 個の名前空間ルーターツールに集約します。これによりクライアントのハードエラーは防げますが、約 32 個のルーターツール分の初期トークンは依然として支払う必要があり、末端の引数へ辿り着く前に 1 段階余計なルーティングを挟むことになります。対照的に、BM25 遅延折り畳み（`hardfence mcp-diet`）は 133 個すべての末端操作を直接検索可能に保ったまま、初期コストを **`387` トークン/ターン（`-99.2%`）**に固定します。
4. **なぜ `minify_tool_schema()` だけでは不十分なのか**：最小化により `48,933 → 26,976` トークン（`-44.9%`）まで削れますが、それでも毎ターン `26,976` トークンは重く、かつ **`tools/list` 上の 133 ツールは 1 つも減らない**ため、Cursor（`40`）と OpenAI / VS Code（`128`）は依然としてサーバーを拒否または切り捨てます。

---

## 2 層コストメカニズム：スキーマ反復 vs. テレメトリペイロード

### 第 1 層：コールドスタート上限とキャッシュ崩壊
Azure ワークフローにおいて、第 1 層はコスト面と機能面の双方で破綻します。
- **能力の強制拒否**：40 ツールまたは 128 ツール上限を課すクライアントでは、`--mode all` が拒否されるか、`storage`（15 ツール）、`keyvault`（10）、`monitor`（8）、`loadtesting`（8）、`mysql`（8）、`postgres`（8）などの操作がサイレントに欠落します。
- **Prompt Cache の 5 分間 TTL 失効**：Cosmos DB アカウントのプロビジョニング、Azure Load Testing スイートの実行、`azd` デプロイの完了待ちは容易に 5 分間の Prompt Cache TTL を超えます。セッションが再開されるたび、`48,933` トークン（最小化時でも `26,976` トークン）全体に対して新規キャッシュ書き込みが発生します。

### 第 2 層：`tools/call` ペイロードスノーボール
エージェントが診断系・データプレーン系ツールを呼び出すと、第 2 層が第 1 層を凌ぐ負荷になります。
- **`azmcp_deploy_app_logs_get`**：デフォルトが **`limit: 200` ログ行**であり、スキーマ説明自体にも `to avoid the retrieved logs from reaching token limit.`（取得ログがトークン上限に達するのを防ぐため `limit` を調整するよう）警告が書かれています。
- **`azmcp_monitor_resource_log_query`、`azmcp_monitor_metrics_query`、`azmcp_kusto_*`**：境界を指定しない KQL クエリや時系列メトリクス配列は、1 回の呼び出しで数十 KB のネストされたテーブル JSON を出力します。
- **`azmcp_cosmos_database_container_item_query` と `azmcp_role_assignment_list`**：広範な RBAC 割り当て一覧やプロジェクションなしの Cosmos JSON ドキュメント取得は、冗長なメタデータ配列を履歴に注入し、以降の全ターンで再送され続けます。

---

## Azure MCP 向け 6 ソリューション比較マトリクス

| ソリューション | 主な対象層 | ライセンス / ランタイム | トランスポート | 仕組みとインターフェース | 検証済み削減効果 | Azure チームにとっての率直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（ローカルプロセス `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Claude API / Claude Code にロックイン；Cursor 40 や OpenAI 128 上限を他クライアントで解決不可；第 2 層圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階的圧縮 + オプション `--shrinkfit`（20k 文字超） | 初期ロードを **70%–97%** 削減 | コンパイル済みネイティブバイナリが必要；オフラインの非 MCP セッション課金監査やキャッシュ崩壊診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | MIT；コンパイル済み Go バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`）+ TPA 隔離 + SARIF | 高い BM25 削減（40/128 上限を確実に回避） | デーモン運用＋隔離承認により導入負荷が増加；第 2 層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | MIT；Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離 ＋ ツール単位トグルと上書き | ワークスペース分割粒度に依存 | Docker/DB が必要；アクティブな Azure ワークスペース内で**ターンごとの BM25 折り畳みなし**；上流でメンテナンス遅延を注記 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | 第 1 層削減は **0%**（133 ツール・48,933 tok がそのまま残る）；第 1 層の折り畳みプロキシの下段に重ねる必要あり |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0`） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 上限 + `token-autopsy` | Azure で **`99.2%`**（`48,933 → 387`）、5 サーバー基準で **`99.6%`**（`99,331 → 387`） | **`stdio` 専用**（Web GUI、Streamable HTTP、OAuth 非対応）；Python `>=3.11` 必須；`16KB` ハード切り詰めで超過 KQL/Cosmos 行がカットされる |

### Azure における率直なアーキテクチャ選定指針
- **MetaMCP 単体では不十分な理由**：Azure を専用の MetaMCP ワークスペースに分離すればフロントエンド作業時の肥大化は防げますが、いったんその Azure ワークスペースに入れば `--mode all` の `133` ツール（`48,933` トークン）がすべて読み込まれるため、BM25 折り畳みまたは Azure の `--mode namespace` との併用が欠かせません。
- **`mcp-compressor` や `mcpproxy-go` が `hardfence` に勝る場面**：どちらもリモートの Streamable HTTP / SSE と OAuth トランスポートをネイティブに扱えます。ローカル `stdio`（`npx @azure/mcp`）ではなく Entra ID / OAuth 配下で Azure MCP をリモートホストしている組織や、TPA 隔離と読み書き/破壊的操作の分離（`call_tool_destructive`）が必須の組織では、`mcp-compressor` または `mcpproxy-go` をお選びください。
- **`hardfence` + `Terse` が最適な場面**：Kubernetes、AWS、Git サーバーと並べてローカル `stdio` の `azure-mcp` を動かす場合、`hardfence mcp-diet` は 133 ツールのカタログを `48,933 → 387` トークン/ターン（`-99.2%`）へ圧縮し、Cursor の `40` ツール制限と VS Code の `128` ツール制限を解消します。`16KB` の行切り詰めを許容できない反復的な KQL・Cosmos・RBAC JSON 配列を扱うときは、下段に `Terse` を重ねて可逆圧縮してください。

---

## 60 秒 CLI セルフ監査と意思決定マトリクス

ローカルの Azure + クラウド MCP スタックを 60 秒以内にオフライン監査できます。

```bash
# 1. サーバーごとの実際の Turn 1 トークン負荷を計測（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. Turn 1 スキーマと KQL/ログペイロードのどちらが消費を押し上げているか確認
uvx hardfence autopsy --days 7

# 3. 133 ツールの stdio カタログを 387 トークン/ターンへ折り畳み（完全に復元可能）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 意思決定マトリクス
1. **Cursor（`40` ツール上限）または OpenAI / VS Code（`128` ツール上限）で `azure-mcp --mode all` を使う場合**：**`hardfence mcp-diet`**、**`mcpproxy-go`**、または **`mcp-compressor`** による第 1 層折り畳みが必須です（プロキシなしを好む場合は Azure を `--mode namespace` に切り替えてください）。
2. **リモート HTTP/OAuth の Azure MCP エンドポイントを使う場合**：**`mcp-compressor`** または **`mcpproxy-go`** を選択してください。
3. **巨大な `azmcp_monitor_*`、`azmcp_kusto_*`、`azmcp_cosmos_*` JSON 結果セットを取得する場合**：第 1 層の折り畳みプロキシの下段に **Terse** を重ねて表形式テレメトリを 40%–80%+ 可逆圧縮してください。
4. **Claude Code のみを専任で使用する場合**：**Anthropic Tool Search（`defer_loading: true`）** を有効にしてください。
5. **外部依存ゼロのローカル `stdio` DevOps スタック ＋ セッション課金診断が欲しい場合**：**`hardfence`**（`mcp-diet` + `token-autopsy`）をご利用ください。

---

## よくある質問（FAQ）

### 1. なぜ `Azure/azure-mcp` は 133 ツールで 48,933 トークンにも跳ね上がるのですか？
`--mode all` では、`CommandFactoryToolLoader` が 32 の Azure サービス（`storage`, `keyvault`, `monitor`, `loadtesting`, `cosmos` 等）にわたる 133 の個別操作を登録するためです。そのうち約 **40.1%（`19,645` トークン）** は `resource-group`（`132/133`）、`auth-method`（`128/133`）、`subscription`（`115/133`）の同一定義を 100 回以上繰り返していることによる消費であり、さらに `azmcp_cloudarchitect_design`（`1,397` 生トークン）のように `state.description` の内部に生の JSON Schema 文字列全体を埋め込むツールが拍車をかけています。

### 2. なぜ Azure MCP には `namespace` モードがあるのですか？プロキシ折り畳みとはどう違いますか？
Azure MCP のデフォルト `namespace` モード（`ServerToolLoader`）は、VS Code の 128 ツール上限を回避するために 133 操作を約 32 個の名前空間ルーターツールへ集約します。ただし ~32 個のルーターツール分の初期トークンは消費し続け、末端のスキーマもルーター呼び出しの裏に隠れます。一方 BM25 プロキシ折り畳み（`hardfence mcp-diet`）は、固定 **`387` トークン**のマイクロカーネル（`-99.2%`）の内部から 133 操作すべてを検索可能に保ちます。

### 3. `minify_tool_schema()` だけで Azure MCP の問題は解決しませんか？
最小化は `48,933 → 26,976` トークン（`-44.9%`）に削減し、冗長な解説や `azmcp_cloudarchitect_design` のスキーマ肥大化（`1,397 → 309`）を抑えますが、**133 ツールすべて**が `tools/list` に残ります。そのため Cursor の 40 ツール上限と OpenAI / VS Code の 128 ツール上限は依然として超過し、毎ターン約 27k トークンを消費し続けます。

### 4. Azure MCP で第 2 層コンテキスト爆破を最も引き起こしやすいツールはどれですか？
`azmcp_deploy_app_logs_get`（デフォルトで `limit: 200` ログ行を取得）、`azmcp_monitor_resource_log_query`、`azmcp_monitor_metrics_query`、`azmcp_kusto_*`、`azmcp_cosmos_database_container_item_query`、`azmcp_role_assignment_list` です。常に `limit` と時間範囲を絞り、可逆な表形式 JSON 圧縮には `Terse`、あるいは `mcp-diet` の `16KB` 切り詰めガードを併用してください。

---

## 関連ベンチマーク
- [日本語ベンチマーク一覧](../index.md)
- [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP（`awslabs/mcp`）トークンベンチマーク](../tools/aws.md)
- [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）トークンベンチマーク](../tools/cloudflare.md)
- [Kubernetes MCP（`containers/kubernetes-mcp-server`）トークンベンチマーク](../tools/kubernetes.md)
