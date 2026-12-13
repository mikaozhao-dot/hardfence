**言語：** [English](../../en/tools/cloudflare.md) | [簡体字中国語](../../zh-CN/tools/cloudflare.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）トークン消費ベンチマーク：172 ツール、構造的スキーマ肥大化、Code Mode への進化

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・GitHub リンクを公平に評価しています。`hardfence` 自身も現時点では厳密に `stdio` 専用（Web GUI、リモート Streamable HTTP、OAuth プロキシ非対応）、Python `>=3.11` 必須、可逆 JSON シリアライズではなく `16KB`（`16,384` バイト）のハードレスポンス切り詰めを適用するといった制約があります。すべてのスキーマフットプリントは `uvx hardfence mcp-audit` によりオフラインで監査可能です。

> **データソース境界 — 公開リポジトリスキーマ抽出（`public_repo_extracted`）**：ライブの Cloudflare MCP Worker にはアカウントトークンとリモート OAuth セッションが必要なため、本ベンチマークの数値はすべて上流リポジトリ [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare)（commit `a21972e219289337731a066befb5c66886b9ce7b`、`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`）から直接抽出し、`hardfence` の決定論的トークン計算式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出しています。

---

## エグゼクティブサマリーとベンチマークスナップショット

[`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) 内のすべてのドメイン別 Worker を合算すると、Cloudflare スイート全体では Workers、KV、R2、D1、DNS/Zones、Hyperdrive、Containers、Browser Rendering、Radar、DEX、AI Gateway、AutoRAG、Audit Logs、Logpush、GraphQL、URL Scanner にまたがる **172 ツール**が公開されます。

この **172 ツールのカタログは毎ターン `55,112` 生トークン**（**1 ツールあたり平均 `320` トークン**）を消費し、**Cursor の 40 ツール上限（`4.3` 倍）**と **OpenAI / VS Code の 128 ツール上限（`1.34` 倍）**の両方を大きく上回ります。重要な点として、Cloudflare の肥大化の主因は冗長な docstring **ではありません**。たとえば `get_http_data` の説明文はわずか **29 文字**しかないにもかかわらず、深いネスト配列スキーマ、カタログ全体で **584 個の列挙項目**（単一 enum で最大 `47` 項目）、そして Zod 生成スキーマメタデータの重複により、単一ツールで **`1,496` 生トークン**も消費します。

| 指標 | 数値 | 補足 |
|---|---:|---|
| **データソース** | `公開リポジトリスキーマ抽出` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **公開ツール数（`tools/list`）** | `172` | 全ドメイン Worker アプリ ＋ 共有ツールを合算 |
| **生初期スキーマ負荷** | `55,112` tok/ターン | 40 ツール（Cursor）および 128 ツール（OpenAI / VS Code）の上限を超過 |
| **1 ツールあたり平均トークン** | `320` tok | ネスト配列、584 個の列挙項目、重複したルート説明文が主因 |
| **最小化後スキーマトークン** | `30,560` tok | `-44.5%` 削減しても 172 ツール・毎ターン `>30k` tok が残存 |
| **折り畳みプロキシトークン（`hardfence mcp-diet`）** | `387` tok/ターン | `mcp_discover` + `mcp_invoke` 固定マイクロカーネル（**`-99.3%`**） |
| **検出された肥大化タグ** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 29 文字の説明文でも約 `1,500` トークンに達する |

ワークステーション規模で比較すると、5 サーバー構成の基準テスト環境（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`）は合計 **`193` ツール = `99,331` トークン/ターン**（折り畳み後 **`387` トークン/ターン、`-99.6%`**、参考の `comfy-mcp` は `39` ツール ≈ `19,341` tok/ターン）でした。`cloudflare/mcp-server-cloudflare` のフルセット単体だけでその 5 サーバー構成の半分以上を消費しており、まさにこのスケーリングの壁を認識した結果として、Cloudflare 自身も API アクセスを **2 ツールの Code Mode ファサード**へ集約した新しい [`cloudflare/mcp`](https://github.com/cloudflare/mcp) サーバーを導入しています。

---

## アーキテクチャ、Code Mode への背景、`top_heavy_tools` の内訳

`cloudflare/mcp-server-cloudflare` の最も重い上位 5 ツールは、短い説明文でも軽量なスキーマが保証されない理由を明確に示しています。

| ツール名 | 生トークン | 最小化後トークン | 最小化削減率 | 説明文の長さ | 主な肥大化メカニズム |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1,997` | `745` | `-62.7%` | `1,597` 文字 | ClickHouse 風 JSON クエリ例 ＋ 深い `query` スキーマ |
| `get_bots_data` | `1,506` | `694` | `-53.9%` | `148` 文字 | 13 個のネストされたフィルタ配列（`bot*`, `asn`, `dimension`）＋ 大型 enum |
| `get_http_data` | `1,496` | `558` | `-62.7%` | **`29` 文字** | 9 プロパティにわたる深い配列/オブジェクトパラメータ木 ＋ enum リスト |
| `get_netflows_data` | `1,477` | `503` | `-65.9%` | `151` 文字 | 11 個のネストされた Radar パラメータ（`product`, `normalization`, `dimension` 等） |
| `observability_keys` | `1,385` | `486` | `-64.9%` | `344` 文字 | ネストされた `keysQuery` オブジェクト ＋ フィルタ/キーセット enum 定義 |

抽出した TypeScript / Zod スキーマを検査すると、4 つの具体的な肥大化要因が浮かび上がります。

1. **冗長な文章なしでも発生する構造的スキーマ肥大化**：`get_http_data` は、パラメータ木が深い場合は短い説明文でもトークンを節約できないことの証明です。説明文はわずか `29` 文字ですが、9 個の配列・列挙型プロパティ（`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`）が定義を `1,496` 生トークン（最小化後 `558`）まで押し上げています。カタログ全体では enum が **`584` 個の列挙項目**（単一 enum 最大 **`47`** 件）を占め、Radar 系エンドポイントは 17〜34 ツールにわたって同一の位置パラメータ説明を繰り返しています。
2. **46 箇所の重複したルート `inputSchema.description`**：**172 ツール中 46 ツール**（`auditlogs_by_account_id`、`search`、`ai_search` 等）で、ルートの `inputSchema.description` が末尾プロパティの説明文（例：`Pagination cursor for fetching the next set of results.` や `Query to search for. Can be a URL, a title, or a snippet.`）を一字一句そのまま重複コピーしており、同じ JSON オブジェクト内で同じ文言に二重課金しています。
3. **ツール数上限と最小化の限界**：`minify_tool_schema()` を実行すると `55,112 → 30,560` トークン（`-44.5%`）に減りますが、それでも `tools/list` には **172 ツール**が残り、毎ターン **30,500 トークン超**が発生します。ディスカバリープロキシ、Worker 単位の分割、または Cloudflare の新しい 2 ツール Code Mode サーバーを使わない限り、Cursor（`40` ツール）も OpenAI / VS Code（`128` ツール）もフルスイートを登録することすらできません。
4. **なぜ `cloudflare/mcp` は 2 ツール Code Mode へ移行したのか**：Cloudflare の新しい `cloudflare/mcp` アーキテクチャは、第 1 層プロキシ折り畳みとまったく同じ発想に到達しています。すなわち、172 個のエンドポイントスキーマを毎回のプロンプトプレフィックスに流し込むのではなく、極小の固定ツール面（Code Mode の `search` + `execute`、対して `mcp-diet` の `mcp_discover` + `mcp_invoke` は `387` トークン/ターン）だけを公開する設計です。

---

## 2 層コストメカニズム：Radar 列挙値 vs. HAR・HTML ペイロード

### 第 1 層：マルチ Worker 拡散とキャッシュミス乗数
実際の開発チームでは、Cloudflare Worker を [AWS MCP](../tools/aws.md)、[Azure MCP](../tools/azure.md)、あるいは [Docker MCP](../tools/docker.md) と組み合わせて使います。`cloudflare/mcp-server-cloudflare` の一部アプリ（Workers + Browser Rendering + Radar + Audit Logs）だけをマウントしても、すぐに 40 ツール・15k〜30k トークンを超えます。Workers のビルド、DNS 伝播確認、Browser Rendering のクロール待ちで 5 分間の小休止が入るたびに Prompt Cache は失効し、次のターンで初期スキーマ全体に再課金されます。

### 第 2 層：`tools/call` ペイロードスノーボール（`get_url_scan_har`、`auditlogs_by_account_id`、`query_worker_observability`）
エージェントが Cloudflare の可観測性・ブラウザ系ツールを呼び出すと、第 2 層は第 1 層よりはるかに速くコンテキストを爆破します。
- **Browser Rendering と URL Scanner**：`get_url_html_content`、`get_url_markdown`、`get_url_snapshot`、`get_url_scan_har` は、DOM ツリー全体、base64 アセット、完全な HTTP Archive（HAR）トレースを吐き出し、1 回の呼び出しで数十〜数百 KB を容易に超えます。
- **監査ログと Worker ログ**：`auditlogs_by_account_id` は 1 回の呼び出しで最大 `limit: 1000` 件を受け付け、`query_worker_observability`、`workers_get_worker_code`、`workers_builds_get_build_logs`、`get_post` も巨大な JSON ログ配列、バンドル済み Worker スクリプト、フル HTML ペイロードを返却し、コンパクションまで毎ターン再送され続けます。

---

## Cloudflare MCP ワークフロー向け 6 ソリューション比較マトリクス

| ソリューション | 主な対象層 | ライセンス / ランタイム | トランスポート | 仕組みとインターフェース | 検証済み削減効果 | Cloudflare チームにとっての率直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（プロキシプロセス `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Claude API / Claude Code にロックイン；Cursor 40 や OpenAI 128 上限を他クライアントで解決不可；第 2 層圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階的圧縮 + オプション `--shrinkfit`（20k 文字超） | 初期ロードを **70%–97%** 削減 | ネイティブ Rust/PyO3/napi-rs バイナリが必要；オフラインの非 MCP セッション課金監査やキャッシュ崩壊診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | MIT；コンパイル済み Go バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`）+ TPA 隔離 + SARIF | 高い BM25 削減（40/128 上限を確実に回避） | デーモン＋隔離フローにより運用負担が増加；第 2 層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | MIT；Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離 ＋ ツール単位トグルとメタデータ上書き | 手動 Worker 分割粒度に依存 | Docker/DB が必要；Cloudflare ワークスペース内で**ターンごとの BM25 折り畳みなし**；上流でメンテナンス遅延を注記 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | 第 1 層削減は **0%**（全 172 ツール・55,112 tok が初期ロードに残る）；第 1 層の折り畳みプロキシの下段に重ねる必要あり |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0`） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 切り詰め + `token-autopsy` | Cloudflare で **`99.3%`**（`55,112 → 387`）、5 サーバー基準で **`99.6%`**（`99,331 → 387`） | **`stdio` 専用**（Cloudflare のリモート OAuth/Streamable HTTP エンドポイントを直接ラップ不可）；Python `>=3.11` 必須；`16KB` ハード切り詰め |

### トランスポートの重要な注意点：リモート Cloudflare OAuth vs. ローカル `stdio`
多くの Cloudflare MCP アプリは **OAuth 付きのリモート Streamable HTTP / SSE Worker**（`mcp-remote` または直接のリモート URL）として稼働しています。この違いが最適な最適化ツールを直接左右します。
- **`hardfence`（`stdio` 専用）の制約**：`hardfence` はローカルの `stdio` サーバー（`.mcp.json` 内の `"command"` エントリ）のみをサポートするため、ローカル `stdio` サーバーや `mcp-remote` サブプロセス経由のブリッジであれば問題なく動作しますが、**リモート Streamable HTTP をネイティブに終端したり OAuth フローを処理したりすることはできません**。
- **`mcp-compressor` と `mcpproxy-go` が優位に立つ場面**：両者は **`streamable-http` と `sse`** をネイティブにサポートしており（`mcp-compressor` は OAuth も直接処理可能）、ホスト版 Cloudflare MCP エンドポイントに最適です。さらに `mcp-compressor` の `--shrinkfit`（20k 文字超）や `Terse` を使えば巨大な HAR・ログ出力も抑えられます。

---

## 60 秒 CLI セルフ監査と意思決定マトリクス

ローカルの `.mcp.json` や Cursor / Claude 設定を 60 秒でオフライン診断できます。

```bash
# 1. 設定済みのすべての stdio MCP サーバーの Turn 1 スキーマトークンを計測
uvx hardfence mcp-audit

# 2. 過去ログから Prompt Cache 崩壊 vs 巨大レスポンスダンプを診断
uvx hardfence autopsy --days 7

# 3. ローカル stdio カタログを固定 387 トークンのマイクロカーネル配下へ折り畳み（可逆）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Cloudflare チーム向け意思決定マトリクス
1. **Cloudflare の新しい `cloudflare/mcp` Code Mode サーバーに直接接続する場合**：すでに 2 ツールファサードになっているため、クエリ範囲の絞り込みと第 2 層出力の上限管理に注力してください。
2. **リモート Streamable HTTP / OAuth 版 Cloudflare Worker（`cloudflare/mcp-server-cloudflare`）に接続する場合**：**Atlassian `mcp-compressor`**（HTTP + OAuth + `--shrinkfit`）または **`mcpproxy-go`**（HTTP/SSE + TPA 隔離 + 40/128 上限回避）を使用してください。
3. **Cursor / Claude / Codex 間でローカル `stdio` の Cloudflare + Docker + AWS スタックを運用する場合**：**`hardfence mcp-diet`**（`55,112 → 387` tok/ターン、`-99.3%`）と `token-autopsy` を使ってキャッシュ崩壊や巨大な `get_url_*` / `auditlogs` ペイロードを検出してください。
4. **表形式の巨大な可観測性・監査 JSON（`query_worker_observability`、`auditlogs_by_account_id`）を取得する場合**：第 1 層の折り畳みプロキシの下段に **Terse** を重ねて `40%–80%+` の可逆レスポンス圧縮を行ってください。
5. **Claude Code のみを使用している場合**：追加プロセスなしで **Anthropic Tool Search（`defer_loading: true`）** を有効にしてください。

---

## よくある質問（FAQ）

### 1. 説明文が 29 文字しかないのに、なぜ `get_http_data` は 1,496 トークンも消費するのですか？
`cloudflare/mcp-server-cloudflare` のトークンコストは文章量ではなく**スキーマ構造**に由来するためです。`get_http_data` は 9 個の深くネストされた配列/enum パラメータ（`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`）を定義しており、カタログ全体で `584` 個の enum 項目（1 enum あたり最大 `47` 値）に貢献し、`1,496` 生トークン（最小化後 `558`）を消費しています。

### 2. なぜ Cloudflare では `minify_tool_schema()` で 44.5%（`55,112 → 30,560`）しか削減できないのですか？
最小化処理は冗長な説明文（`query_worker_observability` の `1,597` 文字ガイドなど）と `46` 箇所の重複したルート `inputSchema.description` フィールドを整理しますが、ネストされたパラメータ構造、enum 値、そして **172 ツールすべてのエントリ**は保持されるためです。その結果、毎ターン 30k トークン超が残り、Cursor の `40` ツール上限や OpenAI / VS Code の `128` 関数上限にも依然として抵触します。

### 3. `hardfence` は Cloudflare のリモート OAuth MCP Worker をプロキシできますか？
HTTP/OAuth 経由で直接プロキシすることはできません。`hardfence mcp-diet` は現時点で厳密に **`stdio` 専用**です。`mcp-remote` のようなローカル `stdio` ブリッジでラップせず、OAuth 付きの Streamable HTTP/SSE 経由で Cloudflare のホスト版 Worker に接続する場合は、**`mcp-compressor`** または **`mcpproxy-go`** を選択してください。

### 4. Cloudflare MCP で第 2 層コンテキストを最も速く爆破するツールはどれですか？
`get_url_scan_har`、`get_url_html_content`、`get_url_markdown`、`get_url_snapshot`、`auditlogs_by_account_id`（最大 `limit: 1000`）、`query_worker_observability`、`workers_get_worker_code`、`workers_builds_get_build_logs` です。`limit` を厳しく抑え、可能な限り生の HTML/HAR より Markdown を選び、`--shrinkfit`、`Terse`、または `mcp-diet` の `16KB` レスポンス上限を適用してください。

---

## 関連ベンチマーク
- [日本語ベンチマーク一覧](../index.md)
- [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP（`awslabs/mcp`）トークンベンチマーク](../tools/aws.md)
- [Azure MCP（`Azure/azure-mcp`）トークンベンチマーク](../tools/azure.md)
- [Docker MCP（`ckreiling/mcp-server-docker`）トークンベンチマーク](../tools/docker.md)
