**言語：** [English](../../en/tools/linear.md) | [簡体字中国語](../../zh-CN/tools/linear.md) | [日本語ベンチマーク一覧](../index.md) · **ナビゲーション：** [開発・クラウド横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)

# Linear MCP トークン消費ベンチマーク：198 ツールが毎ターン 77,477 トークンを消費する理由と 99.5% 削減する方法

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT ライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本記事ではすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリリンクを公平に評価しており、`hardfence` 自身の制約（`stdio` 専用でリモート HTTP/OAuth 非対応、Python `>=3.11` 必須、`16KB` ハード切り詰めなど）も隠さず記載しています。ローカル実測値はすべて `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

AI コーディングエージェントを Linear に直接接続すると、スプリントのトリアージ、Issue 分解、リリース追跡、技術ドキュメント更新を閉ループで自動化できます。しかし、広く使われている `@tacticlaunch/mcp-linear` を Claude Code、Cursor、Codex CLI、または Antigravity に接続したチームは、初日から 2 つの厳しい現実に直面します。**1 件の Issue も検索しないうちから毎ターン `77,477` トークンの静的 `tools/list` スキーマ負荷が発生**し、さらに Cursor の 40 ツール上限や OpenAI / VS Code の 128 ツール上限といったクライアント側の制約に即座に引っかかり、カタログが拒否またはサイレントに切り捨てられてしまうのです。

---

## データソース境界と実測サマリー

- **データソース**：**`実機ワークステーション実測`**（`local_measured`）
- **検証根拠（`evidence_ref`）**：ローカル `stdio` プローブ（`mcp_probe.probe_server`）：`LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **決定論的トークン計算式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（本マトリクス全ベンチマーク共通）
- **サーバー変種の注記**：以下の実測値は `@tacticlaunch/mcp-linear`（`198` ツール）を対象としています。軽量実装やホスト版ではフットプリントが大きく異なり、たとえば [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) はわずか `5` 個の基本 Issue ツールのみを公開し、Linear 公式のホスト版 MCP は `https://mcp.linear.app/mcp` でリモート HTTP 経由で動作します。

| 実測指標 | 数値 | 補足 |
| :--- | ---: | :--- |
| **公開ツール数（`tool_count`）** | **198** | Cursor 40 ツール上限の 4.95 倍、OpenAI / VS Code 128 ツール上限の 1.55 倍 |
| **生スキーマ重量（`raw_tokens`）** | **77,477** tok/ターン | ユーザー入力前の Turn 1 で `583,744` バイトの生 UTF-8 JSON を送信 |
| **1 ツールあたり平均（`avg_tokens_per_tool`）** | **391** tok/ツール | 説明文ではなくレスポンススキーマ定義が主因 |
| **最小化後重量（`minified_tokens`）** | **29,473** tok/ターン | `minify_tool_schema()` で `-62.0%` 削減しても `tools/list` には 198 ツールが残存 |
| **折り畳みプロキシ重量（`folded_tokens`）** | **387** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネル（`hardfence mcp-diet`） |
| **Turn 1 総削減率（`reduction_pct`）** | **-99.5%** | `77,477 -> 387` トークン/ターン |
| **肥大化診断タグ（`bloat_tags`）** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `outputSchema` 単体で生重量の `50.3%` を占有 |

`77,477` トークン/ターンの重みを基準構成と比較すると、クリエイティブ/開発用 5 サーバー基準ワークステーション（`davinci-resolve` `37` ツール / `39,780` tok、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471`）は 5 サーバー全体で **193 ツール = 99,331 tok/ターン**（折り畳み後 `387` tok/ターン、`-99.6%`）です。つまり `@tacticlaunch/mcp-linear` を単体でマウントするだけで**その 5 サーバー予算全体の 78%** を消費し、ローカル単体実測の `comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）の `4` 倍に達します。

---

## なぜ Linear は毎ターン 77,477 トークンを消費するのか：2 層コスト分解

### 第 1 層：`tools/list` スキーマ肥大化とメタデータ重複

`@tacticlaunch/mcp-linear` の生 `tools/list` ペイロードを検査すると、意外な原因が判明します。多くの肥大化した MCP サーバーは長文のプロンプト解説が原因ですが、`@tacticlaunch/mcp-linear` の 198 ツール合計の `description` はわずか **2,749 トークン**（1 ツールあたり約 14 トークン）にすぎません。`77,477` トークン爆発の正体は次の 3 つの構造的要因です。

1. **198/198 ツールすべてに付与された `outputSchema`（`38,938` トークン — 生重量の `50.3%`）**：通常の LLM ツール呼び出しループは引数組み立てに主に `inputSchema` を参照するにもかかわらず、全ツールがネストされた戻り値オブジェクトやステータス・タイムスタンプラッパーを網羅した冗長な JSON `outputSchema` を宣言しています。
2. **198/198 ツールすべての `annotations`（`5,435` トークン — 生重量の `7.0%`）**：各ツールが `readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint` ブロックを繰り返します。`outputSchema` と `annotations` を合わせるだけで、入力パラメータを定義する前から **44,373 トークン（`57.3%`）**を消費しています。
3. **19 以上の業務ドメインへのツール拡散と深いフィルタツリー（`24` 以上の管理サーフェス）**：カタログには `Issue`（`33` ツール）、`Project`（`18`）、`Customer`（`14`）、`Document`（`13`）、`Initiative`（`13`）、`Team`（`12`）、`OAuth`（`10`：`linear_createManagedOAuthApplication` やシークレットローテーション等を含む）、`Cycle`（`7`）、`Webhook`（`6`）、`Roadmap`（`5`）、`Release` / `ReleasePipeline`、`AuditEvents` まで網羅されています。通常のコーディング作業で使うのは 4〜6 個の Issue/コメント用ツールだけなのに、毎ターン OAuth アプリ管理や顧客管理 CRUD のスキーマまで読み込まされます。

#### `@tacticlaunch/mcp-linear` の最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン | 最小化後トークン | 主な構造的要因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2,098** | **731** | `7,305` バイトのスキーマ内に 7 種の `dates` オブジェクト（`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`）を埋め込み、各々が `{after, before, on}` サブスキーマを反復 |
| 2 | `linear_updateDocument` | **1,134** | **455** | 完全な `outputSchema` ミラー＋複数フィールドのドキュメントメタデータと Markdown 本文パラメータ |
| 3 | `linear_createManagedOAuthApplication` | **1,016** | **556** | 管理用 OAuth スコープ配列、コールバック URI バリデーション、冗長な出力コントラクト |
| 4 | `linear_createDocument` | **971** | **380** | ネストされたプロジェクト/イニシアチブ/チーム連携フィールド＋完全なドキュメント `outputSchema` |
| 5 | `linear_getDocuments` | **920** | **301** | ページネーション、フィルタ述語、ネストされたドキュメント一覧の `outputSchema` |

プロバイダーの **Prompt Caching** があってもこのコストは消えません。連続ターンでは割引が効くものの、開発作業ではブランチ切り替え、CI やローカルテストの完了待ち（5 分間のキャッシュ TTL を超過）、サブエージェント起動（毎回 `77,477` トークンのプレフィックスをコールドスタート）、コンテキストコンパクションが頻繁に発生し、そのたびに非キャッシュ入力または高額なキャッシュ書き込み課金が再発生します。さらに `198` 個のツールスキーマがアテンションウィンドウ内に常駐するため、パラメータ選択精度が低下し、クライアント制限（Cursor `40`、OpenAI / VS Code `128`）にも抵触します。

### 第 2 層：`tools/call` レスポンスのスノーボール

エージェントが Issue やドキュメントを検索すると、次は **第 2 層**がコストを押し上げます。絞り込みが不十分な `linear_searchIssues`、`linear_getIssues`、`linear_getProjectIssues`、`linear_getDocuments` を呼び出すと、完全な Markdown 本文、ネストされた担当者/作成者オブジェクト、状態メタデータ、ラベル配列、コメント履歴を含む GraphQL 由来のリッチな JSON 配列が返ります。会話トランスクリプトに追加されたペイロードはコンパクションまで**以降の全ターンで再送される**ため、`searchIssues` -> `getIssueById` -> `getComments` のわずか 3 回のトリアージだけでも `15,000–40,000` トークンの固定履歴が積み上がります。

---

## 主要 6 つの MCP トークン削減ツールの公平な比較

最適な対策は、MCP クライアントの構成、トランスポート（ローカル `stdio` かホスト版 HTTP か）、および課金の主因が第 1 層スキーマと第 2 層 JSON ペイロードのどちらにあるかによって決まります。

| ソリューション | 主な対象層 | ライセンスと出典 | ランタイムとトランスポート | 仕組みと公開インターフェース | 検証済み削減効果 | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第 1 層：スキーマ | プロプライエタリ（[Anthropic 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code サーバー側（ローカルプロキシ `0`）；`managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初期ロードを約 **~85%** 削減 | Anthropic API & Claude Code にベンダーロックイン（Cursor、Codex CLI、Antigravity 非対応）；第 2 層レスポンス圧縮なし |
| **Atlassian Labs `mcp-compressor`** | 第 1 層：スキーマ | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust コア + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ファサード；段階的圧縮 + オプション `--shrinkfit`（20,000 文字超） | 初期ロードを **70%–97%** 削減 | ネイティブ Rust/PyO3/napi-rs バイナリ依存；オフラインの非 MCP セッション課金監査やキャッシュ崩壊診断機能なし |
| **`mcpproxy-go`** | 第 1 層：スキーマ + セキュリティ | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 単一 Go バイナリ（+ Web UI / macOS トレイ）；`stdio`, `streamable-http`, `sse` | ローカル BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ Tool Poisoning Attack (TPA) 隔離 & SARIF | 高い初期 BM25 削減（40/128 上限を回避） | 常駐デーモン + 隔離承認フローにより運用負担が増加；第 2 層の可逆 JSON 圧縮なし |
| **MetaMCP** | 第 1 層：ワークスペース分離 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + DB + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 単位でサーバーを分離しツール単位トグルと統合エンドポイントを提供 | 手動分割・トグル粒度に依存 | Docker/Node.js + DB が必要；ワークスペース内で毎ターンの BM25 自動折り畳みなし；上流 README でメンテナンス遅延を記載 |
| **Terse** | 第 2 層：レスポンス | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透過 `stdio` プロキシ | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`、往復検証済み）+ 呼び出し間差分 | GitHub API で **59.1%**、冗長 JSON で **40%–80%+** 削減 | **第 1 層スキーマを折り畳まない**（第 1 層ツールと併用しない限り Linear の 198 ツール・`77,477` トークンが毎ターン残存） |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(開発者)* | 第 1 層 + `16KB` 上限 + 監査 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 純粋 Python `>=3.11` 標準ライブラリのみ（外部依存 `0`、ネットワーク通信 `0`）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 制限 + `token-autopsy` | Linear を **99.5%** 削減（`77,477 -> 387`）、5 サーバー構成で **99.6%**（`99,331 -> 387`） | **`stdio` 専用**（`mcp.linear.app/mcp` 向け Web GUI・Streamable HTTP・OAuth プロキシ非対応）；**Python `>=3.11`** 必須；Terse 風可逆シリアライズではなく **`16KB`（`16,384 B`）ハード切り詰め** |

### Linear において代替ツールが `hardfence` を上回るケース

トランスポートと機能の境界を現実的に見極めることが重要です。
- ローカル `stdio`（`npx @tacticlaunch/mcp-linear`）ではなく、OAuth 認証付きで Linear の**公式ホスト版 HTTP MCP（`https://mcp.linear.app/mcp`）**に接続する場合、`mcp-diet` は厳密に `stdio` 専用であるため `hardfence` はプロキシできません。この場合は **Atlassian Labs `mcp-compressor`**、**`mcpproxy-go`**、または **Anthropic `defer_loading`**（Claude 専用）を使用してください。
- `@tacticlaunch/mcp-linear` を `stdio` で使い続けつつ、重い `linear_searchIssues` クエリで `16KB` 切り詰めによる末尾 Issue の欠落を避けたい場合は、第 1 層折り畳みプロキシ（`mcp-diet` または `mcp-compressor`）の下段に **Terse** を重ね、反復的な Issue JSON キーを `40%–80%+` 可逆圧縮してください。

---

## 60 秒 CLI セルフ監査と意思決定ガイド

設定を変更する前に、現在の MCP 構成が消費している正確な量をオフラインで計測しましょう。

```bash
# 1. 設定済みローカル stdio MCP サーバーの読み取り専用監査（ネットワーク通信 0）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費内訳を特定（スキーマ vs ツール出力 vs キャッシュ崖）
uvx hardfence autopsy --days 7
```

**Linear 実践判断プレイブック：**
1. **基本的な Issue の参照・作成・コメントだけが必要な場合**：198 ツールの `@tacticlaunch/mcp-linear` から 5 ツールの `jerhadf/linear-mcp-server` へ切り替えるか、**MetaMCP** のツール単位トグルで不要な管理系ドメイン（OAuth / Customer / Initiative）を無効化することを検討してください。
2. **Cursor（`40` 上限）または OpenAI / VS Code（`128` 上限）内で 198 ツールすべてを使いたい場合**：`@tacticlaunch/mcp-linear` を **`hardfence mcp-diet`**、**`mcpproxy-go`**、または **`mcp-compressor`** でラップし、`198` ツール（`77,477` tok）を `2–5` 個の探索/実行ツールへ集約してください（`mcp-diet` では `387` tok/ターン、`-99.5%`）。
3. **Linear のホスト版 HTTP/OAuth エンドポイント（`mcp.linear.app/mcp`）を使う場合**：**`mcp-compressor`** または **`mcpproxy-go`**（Claude Code なら **`defer_loading: true`**）を選択してください。

---

## よくある質問（FAQ）

### 1. なぜ Linear MCP は Cursor の 40 ツール上限や OpenAI の 128 関数上限に引っかかるのですか？
`@tacticlaunch/mcp-linear` は Issue やサイクルからマネージド OAuth アプリ、顧客要望まで `19+` のプロダクト領域にまたがる `198` 個の個別ツールを登録しているためです。これは Cursor の `40` ツール上限の約 `5` 倍、OpenAI / VS Code の `128` 関数上限を `70` ツールも超過します。BM25 遅延プロキシ（`hardfence mcp-diet`、`mcpproxy-go`、`mcp-compressor`）でラップすればクライアント側には `2–5` 個のメタツールだけが見えるため、これらハード上限を確実に回避できます。

### 2. なぜ Linear MCP のトークン重量の半分以上を `outputSchema` が占めているのですか？
`@tacticlaunch/mcp-linear` のローカル実測では、`198/198` ツールすべてが合計 `38,938` トークン（`77,477` トークン全体の `50.3%`）に及ぶ完全な JSON `outputSchema` 定義と、`5,435` トークンの `annotations`（`7.0%`）を含んでいます。通常の MCP ツール呼び出しでは引数検証に `inputSchema` のみを使うため、`minify_tool_schema()` で `outputSchema` と `annotations` を削るだけで 62%（`77,477 -> 29,473`）削減できますが、残る約 `29k` の毎ターン課金をなくすには全 `198` ツールを `mcp_discover` + `mcp_invoke`（`387` トークン）へ折り畳む必要があります。

### 3. `jerhadf/linear-mcp-server` や公式の `https://mcp.linear.app/mcp` も 77,477 トークン消費しますか？
いいえ。`77,477` トークンという数値はローカル実測した `@tacticlaunch/mcp-linear`（`198` ツール）固有の値です。`jerhadf/linear-mcp-server` はわずか `5` 個の基本ツールのみを公開しており、Linear 公式の `https://mcp.linear.app/mcp` はより絞られた公式ツール構成でリモート Streamable HTTP を提供しています。ご自身の構成における正確な値は、必ず `uvx hardfence mcp-audit` で確認してください。

### 4. Linear の公式ホスト版 HTTP MCP で `hardfence` を使えますか？
現時点では直接利用できません。`hardfence` の `mcp-diet` プロキシは `stdio` 専用であり、Python `>=3.11` でローカルコマンド（`npx -y @tacticlaunch/mcp-linear`）を起動する構成を前提としています。`https://mcp.linear.app/mcp` のようなリモート HTTP/OAuth エンドポイントには、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、または Anthropic ネイティブの `defer_loading` をご利用ください。

---

## 関連ベンチマーク
- **ベンチマーク一覧**：[日本語ベンチマーク一覧](../index.md)
- **総合マスター表**：[50 MCP ツール実測総合表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[ブラウザ・開発・クラウドインフラ MCP 横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク**：[Jira MCP（`22,490` tok）](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
