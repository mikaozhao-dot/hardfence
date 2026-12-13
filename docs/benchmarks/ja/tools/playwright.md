[English](../../en/tools/playwright.md) | [簡体字中国語](../../zh-CN/tools/playwright.md) | [日本語ベンチマーク一覧](../index.md)

# Playwright MCP（`@playwright/mcp`）トークン消費実測ベンチマーク：簡潔な説明文、`anyOf` による圧縮耐性、およびアクセシビリティツリー肥大化

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。以下の各代替案——Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、および Terse——については、それぞれの実際のアーキテクチャ、強み、トレードオフを公平に評価しています。同時に `hardfence` 自身の制約（現在は `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` / `16,384` バイトのハードレスポンス切り詰め）も隠さず開示しています。すべてのスキーマ計測値は `uvx hardfence mcp-audit` でオフライン再現可能です。

> **データソース境界 — 実機ワークステーション実測（`local_measured`）**：本記事のすべての数値は、`npx -y @playwright/mcp --headless --isolated` をローカル `stdio` 経由で実行し、ライブの `tools/list` から25ツールを直接取得して計測した **実機ワークステーション実測** 値です（算出式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）。

---

## エグゼクティブサマリーと実測スナップショット

Microsoft 公式の `@playwright/mcp` は、MCP エコシステムにおけるブラウザ自動化サーバーの中で最も引き締まったスキーマ設計の1つです。**25個の公開ツール**の生の `tools/list` 消費量は **1ターンあたり `6,049` トークン**（ツールあたり平均 **`242` トークン**）に抑えられており、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` ツール = `9,165` トークン）より **`34.0%`** 軽量、ネイティブ macOS GUI 自動化の [CUA Driver MCP](../tools/cua-driver.md)（`63` ツール = `63,122` トークン）より **`90.4%`** 軽量、さらに [Firecrawl MCP](../tools/firecrawl.md)（`39` ツール = `52,954` トークン）より **`88.6%`** 軽量です。

しかし `@playwright/mcp` には直感に反する最適化上の特性があります。それは **単純な静的スキーマ圧縮（minification）ではほとんど縮まない** という点です。`minify_tool_schema()` を適用しても `6,049` から `3,782` トークンへと **`37.5%`** しか減りません（`cua-driver` の `-69.6%` や `firecrawl` の `-69.5%` と対照的です）。Playwright のツール説明文がもともと極端に簡潔（25ツール合計でわずか `499` トークン）である一方、スキーマ容量の大半が構造的な JSON Schema（`anyOf` Nullable 列挙型や共通の `element` + `target` パラメータ）と MCP `annotations`（`716` トークン）に占められているためです。これら25ツール全体を削減するには、`hardfence mcp-diet` で **`387` トークン/ターン（`-93.6%`）** へ折り畳むアプローチが有効です。

| 評価項目 | 実測値 | 技術的補足 |
|---|---:|---|
| **データソース** | `実機ワークステーション実測` | `npx -y @playwright/mcp --headless --isolated`（`stdio` ライブ `tools/list`） |
| **公開ツール数（`tools/list`）** | `25` | ナビゲーション、ARIA スナップショット、要素操作、メディア模擬、ネットワーク/コンソール、タブ管理 |
| **生スキーマ初期コスト（`raw_tokens`）** | `6,049` tok/ターン | 簡潔な `499` tok の説明文に対し、`716` tok の `annotations` と `anyOf` ユニオンが同居 |
| **ツールあたり平均サイズ** | `242` tok | カテゴリ 2A（ブラウザ・Web 取得）の中で最小の初期フットプリント |
| **圧縮後スキーマ（`minified_tokens`）** | `3,782` tok | 浅い階層の `anyOf` 構造を安全に削除できないため **`-37.5%`** 減に留まる |
| **折り畳みプロキシ（`hardfence mcp-diet`）** | `387` tok/ターン | **`-93.6%`**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **検出された肥大化タグ（`bloat_tags`）** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` の `annotations`、反復する `$schema` + `element`/`target`、`anyOf` ユニオン |

---

## スキーマ構造解剖と `top_heavy_tools` の内訳

`@playwright/mcp` の実測スキーマを分解すると、長文説明型の MCP とは明確に異なる構成が見えてきます。

1. **極小の説明文 vs. 全ツールに付与された `annotations` メタデータ**：25ツール全体の `description` は合計わずか **`499` トークン**（1ツールあたり約20トークン）です。これに対し、MCP `annotations`（`title`、`readOnlyHint`、`destructiveHint`、`openWorldHint`）が **`25/25` 全ツール**に付与されており、**`716` トークン（生スキーマ全体の `11.8%`）** を消費しています。つまりメタデータの方が機能説明文より重い逆転現象が起きています。
2. **反復する JSON Schema 2020-12 と操作パラメータ定型句**：全 `25` ツールが `"$schema": "https://json-schema.org/draft/2020-12/schema"` と `"additionalProperties": false` を持ち、さらに `7` つの対話ツールが同一の `"element"`（操作権限の説明ラベル）と `"target"`（スナップショット参照またはセレクタ）定義を繰り返しています。
3. **構造圧縮に強い `anyOf` Nullable ユニオン**：重量級上位5ツールの内訳は以下の通りです。

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 削減率 | 主なスキーマ膨張要因 |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47.5%` | 6プロパティ（`element`、`target`、`type` enum `["png","jpeg","webp"]`、`filename`、`fullPage`、`scale` enum `["css","device"]`） |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18.7%`** | 5プロパティ（`colorScheme`、`reducedMotion`、`forcedColors`、`contrast`、`media`）すべてが `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` 構造 |
| 3 | `browser_fill_form` | `350` | `171` | `-51.1%` | ネストされた `fields` オブジェクト配列（`element`、`target`、`name`、5項目 `type` enum、`value`） |
| 4 | `browser_find` | `349` | `154` | `-55.9%` | `text`、`regex`、`filename`；説明に「スナップショット全体より安価（`"cheaper than capturing the whole snapshot"`）」と明記 |
| 5 | `browser_drop` | `325` | `223` | `-31.4%` | `element`、`target`、`paths` 配列、および `propertyNames` + `additionalProperties` 制約付き `data` オブジェクト |

全25ツールのカタログは `browser_close`、`browser_resize`、`browser_console_messages`、`browser_handle_dialog`、`browser_emulate_media`、`browser_evaluate`、`browser_file_upload`、`browser_drop`、`browser_find`、`browser_fill_form`、`browser_press_key`、`browser_type`、`browser_navigate`、`browser_navigate_back`、`browser_network_requests`、`browser_network_request`、`browser_run_code_unsafe`、`browser_take_screenshot`、`browser_snapshot`、`browser_click`、`browser_drag`、`browser_hover`、`browser_select_option`、`browser_tabs`、`browser_wait_for` で構成されます。注目すべきは `browser_emulate_media` で、浅い階層にある Nullable `anyOf` ユニオンが型整合性のために保持される結果、圧縮してもわずか `18.7%`（`369 → 300`）しか減りません。またセキュリティ監査の観点では、`browser_run_code_unsafe` が自身のスキーマに `"RCE-equivalent"`（リモートコード実行相当）と明記しているため、共有環境では実行制御を検討すべきです。

---

## 2層コストの仕組み：6,049 トークンの軽量サーバーでもコンテキストが溢れる理由

### 第1層（Layer 1）：単独利用の許容範囲 vs. マルチサーバー上限
QA 専用エージェントに `@playwright/mcp` だけを単独で接続する場合、`6,049` トークン/ターン（圧縮後 `3,782`）は比較的手頃です。もちろん `hardfence mcp-diet`（`387` トークン/ターン）で折り畳めば毎ターン `5,662` トークン（`-93.6%`）を取り戻せます。

しかし実務の混合開発スタックでは、`25` ツールという数が即座に2つの壁にぶつかります。
- **Cursor の40ツール上限**：Playwright（`25` ツール）を `GitHub MCP`（`158` ツール）と並べる場合はもちろん、`filesystem`（`16` ツール）を足しただけでも `41` ツールとなり Cursor の40ツール上限を超過します。
- **ワークステーション全体のプレフィックス膨張**：当社の5サーバー常駐構成ベンチマーク（`davinci-resolve` 37/39,780 + `libtv` 70/38,413 + `chrome-devtools` 33/9,165 + `editroom` 44/8,502 + `gbrain` 9/3,471 = **`193` ツール / `99,331` トークン/ターン**）に Playwright を非折り畳みで追加すると Turn 1 が `105k` トークンを突破します。`mcp-diet` 配下に統合すれば全体が `387` トークン/ターンに固定されます（5サーバー基準で `-99.6%`）。

### 第2層（Layer 2）：`tools/call` のアクセシビリティツリーとスクリーンショット肥大化
Playwright における真のコスト増幅要因は、多段階 E2E 実行中の **第2層（`tools/call`）** です。

- **`browser_snapshot` によるツリー全量ダンプ**：Playwright は壊れやすい CSS セレクタの代わりに構造化 ARIA アクセシビリティスナップショットを使います。複雑な管理画面やフィード・EC サイトで制限なしの `browser_snapshot`（特に `boxes: true` を有効化した場合）を呼ぶと、1回で **10,000〜35,000+ トークン** の YAML/Markdown ノードが履歴に注入され、以降の全ターンで再課金されます。
- **インライン画像と静的アセット通信ログ**：`filename` を渡さずに `browser_take_screenshot` を呼ぶと画像ペイロードがコンテキストに直接埋め込まれ、`static: true` の `browser_network_requests` や `all: true` の `browser_console_messages` は大量の静的ファイルノイズを出力します。

**Playwright 標準の第2層回避策（3つの防御手段）：**
1. **`browser_snapshot` の代わりに `browser_find` を使う**：`text` または `regex` でアクセシビリティツリーを部分検索し、全ツリーを直列化せずにアサーションを確認します（スキーマにも `"cheaper than capturing the whole snapshot"` と記載）。
2. **`browser_snapshot` に `depth` と `target` を指定する**：`document` 全体ではなく特定のコンテナ `target` と浅い `depth` に範囲を限定します。
3. **8ツールで `filename` によるディスク保存を使う**：`browser_console_messages`、`browser_evaluate`、`browser_find`、`browser_network_requests`、`browser_network_request`、`browser_run_code_unsafe`、`browser_take_screenshot`、`browser_snapshot` はすべて `filename` パラメータを受け付け、出力をチャット履歴ではなくローカルファイルへ逃がすことができます。

---

## Playwright ワークフローにおける6つのトークン削減手法の比較

| ソリューション | 主な対象 | ライセンス・ランタイム | 対応トランスポート | メカニズムとインターフェース | 検証済み削減効果 | `@playwright/mcp` における正直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（ローカルプロキシ `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + サーバー側正規表現 / BM25（`tool_search_tool_bm25_20251119`） | 初期コスト約 **~85%** 削減 | Claude 専用（Cursor、Codex CLI、Antigravity へ移行不可）；第2層スナップショット圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階的圧縮 + オプション `--shrinkfit`（>2万文字） | 初期 **70%〜97%** 削減 | ネイティブコンパイル済みバイナリが必要；第2層スナップショット再送のオフライン監査なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | MIT；Go 単一バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 隔離 + SARIF | 高い BM25 削減率（40/128上限を回避） | `browser_run_code_unsafe` を承認ゲートで制御するには有用だが個人 E2E スクリプトには重厚；第2層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：隔離 | MIT；Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグルとメタデータ上書き | ワークスペース分割粒度に依存 | Workspace ごとに `browser_run_code_unsafe` をオフにする用途に好適だが Docker/DB 必須・ターンごと折り畳みなし；上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：レスポンス | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**；冗長 JSON で **40%〜80%+** | 第1層スキーマ折り畳み **0%**；`browser_network_requests` 等の構造化 JSON に強い一方、生の ARIA YAML テキストへの効果は限定的 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0` AST 検証済み） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 上限 + `token-autopsy` | Playwright で **`93.6%`**（`6,049 → 387`）；5サーバー構成で **`99.6%`**（`99,331 → 387`） | **`stdio` 専用**（Web UI・HTTP・OAuth 非対応）；Python `>=3.11` 必須；巨大な `browser_snapshot` を可逆圧縮するのではなく `16KB` でハードトランケーション |

---

## 60秒ローカル自己監査とシナリオ別選定ガイド

```bash
# 1. stdio MCP 設定の Turn 1 スキーマ負荷をローカル監査する（ネットワーク通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション履歴からスナップショットの雪だるま肥大化を調べる
uvx hardfence autopsy --days 7

# 3. Playwright と併用サーバーを 387 トークン/ターンへ折り畳む（復元可能）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選定ガイド
1. **全サーバー合計 `<30` ツールで Playwright 単体の短期 E2E セッションを回す場合**：直結のままにして余計な探索ステップを省きつつ、プロンプトで `browser_find` 優先・`browser_snapshot` の `depth`/`target` 制限・`filename` 保存を徹底してください。
2. **Playwright を `chrome-devtools`、`cua-driver`、`github`、`firecrawl` などと併用する場合**：`stdio` スタック全体を **`hardfence mcp-diet`**（Playwright 単体 `-93.6%`・5サーバー構成 `-99.6%` の `387` トークン/ターン）または **`mcp-compressor`** で折り畳んでください。
3. **`browser_run_code_unsafe` を組織的に無効化・承認制にしたい場合**：**MetaMCP** のツール単位トグルまたは **`mcpproxy-go`** の実行承認ゲートを使用してください。
4. **Claude Code 専用パイプラインの場合**：外部依存ゼロの **Anthropic Tool Search（`defer_loading: true`）** を有効化してください。

---

## よくある質問（FAQ）

### 1. `@playwright/mcp`（`6,049` トークン / 25ツール）はスキーマ折り畳み不要なほど小さいですか？
Playwright が**唯一の** MCP サーバーであり短いセッションであれば、`6,049` トークン/ターンは許容範囲で、`mcp_discover` の遅延も避けられます。しかし `github`（`158` ツール / `48,589` tok）や [Firecrawl MCP](../tools/firecrawl.md)（`39` ツール / `52,954` tok）などと並走させたり Cursor の40ツール上限に達したりした場合は、`mcp-diet`（`387` tok/ターン、`-93.6%`）で折り畳むことで上限エラーとコールドスタート税を同時に解消できます。

### 2. なぜ `minify_tool_schema` では Playwright を `37.5%`（`6,049 → 3,782`）しか削れないのに、`mcp-diet` は `93.6%`（`→ 387`）削減できるのですか？
Playwright の `description` 合計が全25ツールで `499` トークンしかないため、文章を削っても減りしろが小さいからです。残りの重量は `25/25` の `annotations`（`716` トークン）、`browser_fill_form` のネストされた `fields` 配列、そして `browser_emulate_media` の `anyOf` Nullable 列挙型（圧縮で `18.7%` しか減らず `369 → 300`）といった構造契約にあります。オンデマンド発見（`mcp_discover` + `mcp_invoke`）で Turn 1 コンテキストから全25スキーマを切り離すことで初めて `387` トークンまで下げられます。

### 3. `browser_find`、`browser_snapshot`、`browser_take_screenshot` のうち第2層消費が最も少ないのはどれですか？
最も少ないのは `browser_find` で、DOM/アクセシビリティツリー全体を直列化せず `text` や `regex` でライブ検索します。次点が `target` と `depth`（および `boxes: false`）で範囲を絞った `browser_snapshot` です。スコープ未指定の `browser_snapshot` や `filename` なしのインライン `browser_take_screenshot` は、以降のターンを含めて 10〜50倍のトークンを消費します。

### 4. Playwright E2E では `hardfence mcp-diet` を `Terse` と `filename` オフロードのどちらと組み合わせるべきですか？
まず `@playwright/mcp` 標準の `filename` パラメータ（`browser_snapshot`、`browser_take_screenshot`、`browser_network_requests`、`browser_console_messages` 等8ツール対応）を使うのが最もクリーンです。ディスク保存された出力は会話トークンを一切消費しません。その上で `hardfence mcp-diet`（`387` tok/ターン + `16KB` 暴走ストッパー）を併用すれば大半の無駄を防げます。巨大な `browser_network_requests` の JSON 配列をインラインで読ませる必要がある場合にのみ `Terse` を追加してください。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウド基盤 MCP トークン横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Chrome DevTools MCP トークンベンチマーク](../tools/chrome-devtools.md)（`33` ツール = `9,165` tok/ターン）
- [CUA Driver MCP トークンベンチマーク](../tools/cua-driver.md)（`63` ツール = `63,122` tok/ターン）
- [Firecrawl MCP トークンベンチマーク](../tools/firecrawl.md)（`39` ツール = `52,954` tok/ターン）
