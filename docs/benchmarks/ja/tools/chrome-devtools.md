[English](../../en/tools/chrome-devtools.md) | [簡体字中国語](../../zh-CN/tools/chrome-devtools.md) | [日本語ベンチマーク一覧](../index.md)

# Chrome DevTools MCP トークン消費実測ベンチマーク：33ツール・毎ターン 9,165 トークンの構造解剖と多サーバー構成での累積コスト

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。以下の各代替案——Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、および Terse——については、それぞれの実際のアーキテクチャ、強み、トレードオフを公平に評価しています。同時に `hardfence` 自身の制約（現在は `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` / `16,384` バイトのハードレスポンス切り詰め）も隠さず開示しています。すべてのスキーマ計測値は `uvx hardfence mcp-audit` でオフライン再現可能です。

> **データソース境界 — 実機ワークステーション実測（`local_measured`）**：本ベンチマークのすべての数値は、Antigravity ワークステーションのローカル MCP キャッシュ（稼働中の Chrome DevTools MCP サーバーから取得した33個の正規化済みツールスキーマ）に対する **実機ワークステーション実測** であり、`hardfence` の決定論的トークン算出式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` を用いて計測しています。

---

## エグゼクティブサマリーと実測スナップショット

単体で見ると、Chrome DevTools MCP の負荷は一見穏やかに映ります。**33個のツール**が消費するコストは **1ターンあたり `9,165` raw tokens**（1ツール平均 **`278` トークン**）であり、[CUA Driver MCP](../tools/cua-driver.md)（`63` ツール = `63,122` トークン）や [Sentry MCP](../tools/sentry.md)（`79` ツール = `90,743` トークン）のような超重量級サーバーよりは大幅に軽量です（ただし E2E 自動化特化の [Playwright MCP](../tools/playwright.md)（`25` ツール = `6,049` トークン）と比べると約 `51.5%` 重くなります）。

しかし実際のエンジニアリングやクリエイティブ制作の現場では、Chrome DevTools MCP が単独で動くことはほとんどありません。当社の5サーバー常駐ワークステーション基準構成では、`chrome-devtools` は他の4つの動画・ナレッジ系サーバー（`davinci-resolve`：`37` ツール / `39,780` トークン、`libtv`：`70` ツール / `38,413` トークン、`chrome-devtools`：`33` ツール / `9,165` トークン、`editroom`：`44` ツール / `8,502` トークン、`gbrain`：`9` ツール / `3,471` トークン）と常時並走しており、**合計 `193` ツール = `99,331` トークン/ターン**に達します。これを `hardfence mcp-diet` で折り畳むと、5サーバー構成全体はもちろん `chrome-devtools` 単体でも、初期負荷が **`387` トークン/ターン** に収束します（5サーバー基準で **`-99.6%`**、`chrome-devtools` 単体で **`-95.8%`**）。

| 評価項目 | 実測値 | 技術的補足 |
|---|---:|---|
| **データソース** | `実機ワークステーション実測` | Antigravity ワークステーション MCP キャッシュ（正規化済み `33` ツールスキーマ） |
| **公開ツール数（`tools/list`）** | `33` | 操作、DOM/CSS、コンソール、ネットワーク、Lighthouse、ヒープ、パフォーマンス計測 |
| **生スキーマ初期コスト（`raw_tokens`）** | `9,165` tok/ターン | `parameters` を `inputSchema` へ正規化；コールドスタートごとに全量注入 |
| **ツールあたり平均サイズ** | `278` tok | CSS・エミュレーション・Logpoint 定義により `playwright`（`242` tok/ツール）より重い |
| **圧縮後スキーマ（`minified_tokens`）** | `6,073` tok | `minify_tool_schema()` による圧縮後の残存サイズ（`9,165` から **`-33.7%`**） |
| **折り畳みプロキシ（`hardfence mcp-diet`）** | `387` tok/ターン | **`-95.8%`**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **検出された肥大化タグ（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,555` トークンの説明文 + 反復する `$schema` と `pageId` 定型句 |

---

## スキーマ構造解剖と `top_heavy_tools` の内訳

取得した Chrome DevTools MCP の全33ツール定義を分析すると、3つの構造的特徴が浮かび上がります。

1. **`outputSchema` と `annotations` はゼロだが、共通パラメータ定型句が反復する**：`chrome-devtools` の `outputSchema` と `annotations` はいずれも `0` であり、`9,165` トークンのすべてがツール名、`1,555` トークンの `description` 散文、および JSON Schema パラメータ定義に費やされています。（これに対し `firecrawl-mcp` は `outputSchema` だけで `22,865` トークン、[Playwright MCP](../tools/playwright.md) は MCP `annotations` で `716` トークンを消費します。）特に `33/33` 全ツールが `"$schema": "https://json-schema.org/draft/2020-12/schema"` と `"additionalProperties": false` を反復し、さらに `31/33` ツールが同一の `"pageId"` オブジェクト定義（`"Targets a specific page by ID."`）を重複して抱えています。
2. **デバッグ系の上位5ツールだけで全体の約3分の1を消費**：最も重い上位5つの `top_heavy_tools` だけで **`2,905` raw tokens（サーバー全体の `31.7%`）** を占めます。

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 削減率 | 主なスキーマ膨張要因 |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39.0%` | 11プロパティ（`viewport`、`geolocation`、`userAgent`、`cpuThrottlingRate`、`extraHttpHeaders` 等）+ 5つの enum 群 |
| 2 | `get_css_styles` | `602` | `266` | `-55.8%` | `description` 単体で **`307` トークン**（カスケード順序、`[overloaded]`、`var()` 解決、ページネーション解説） |
| 3 | `set_logpoints` | `587` | `147` | `-75.0%` | 引数は `logpoints` と `pageId` の2つだけだが、**`248` トークン**の長文解説と構文例を同梱 |
| 4 | `evaluate_script` | `581` | `316` | `-45.6%` | 8プロパティ（`function`、`args`、`format` enum `["function","script"]`、`filePath`、`sourcePath`、`dialogAction`、`waitForStableDom`、`pageId`） |
| 5 | `list_console_messages` | `423` | `355` | `-16.1%` | 6プロパティ（20項目の `types` enum `"log"`, `"debug"`, ..., `"issue"`、`includeStackTraces`、`pageIdx`、`pageSize`） |

全33ツール（`click`、`close_page`、`drag`、`emulate`、`evaluate_script`、`fill`、`fill_form`、`get_console_message`、`get_css_styles`、`get_network_request`、`handle_dialog`、`hover`、`lighthouse_audit`、`list_console_messages`、`list_network_requests`、`list_pages`、`navigate_page`、`new_page`、`performance_analyze_insight`、`performance_start_trace`、`performance_stop_trace`、`press_key`、`resize_page`、`screencast_start`、`screencast_stop`、`select_page`、`set_logpoints`、`take_heapsnapshot`、`take_screenshot`、`take_snapshot`、`type_text`、`upload_file`、`wait_for`）に対して `minify_tool_schema()` を実行すると、`9,165` トークンから圧縮後 `6,073` トークン（`-33.7%`）へ縮小します。しかし `emulate` や `list_console_messages` の必須 enum や深いオブジェクト構造は保持されるため、静的圧縮だけでは 6,000 トークン以上が依然として残ります。

---

## 2層コストの仕組み：常駐スキーマ税 vs. 実行時スノーボール

### 第1層（Layer 1）：常駐マウントによるキャッシュ TTL 切れとツール数上限
単体の `chrome-devtools`（`9,165` トークン）だけなら一見許容範囲に思えますが、実際にはバックエンド開発、DevOps、あるいは当社の [動画 MCP 横並びベンチマーク](../roundups/video-mcp-token-benchmark.md) で記録したポストプロダクションパイプライン（`193` ツール = `99,331` トークン/ターン、`comfy-mcp` の `39` ツール ≈ `19,341` tok/ターンを加えると `232` ツールで `118,000` 超）と同じグローバル MCP 設定に **常時有効化（常駐）** されがちです。

ビルド待ち、Lighthouse 計測、ローカルレンダリングで5分間作業が止まるたびにプロンプトキャッシュの TTL が切れ、次のターンでこれら `9,165` トークン（および同居サーバー全体）に対して高価なキャッシュ再書き込み課金が発生します。さらに Cursor の40ツール上限環境では、`chrome-devtools`（`33` ツール）を `github`（`158` ツール）や他の開発ツールと並べただけで即座に上限を超過します。

### 第2層（Layer 2）：`tools/call` ペイロードの雪だるま式肥大（スナップショット・トレース・コンソール）
第1層を `387` トークンまで折り畳んだ後でも、Chrome DevTools MCP は **第2層（`tools/call`）** のレスポンス肥大によってセッション後半のコンテキストを圧迫する危険があります。

- **アクセシビリティツリーの無制限膨張**：複雑な SPA で `take_snapshot`（特に `verbose: true`）を呼ぶと数千個の UID 付きノードが返ります。さらに注意すべきは、**7つの操作ツール**（`click`、`drag`、`fill`、`fill_form`、`hover`、`press_key`、`upload_file`）が `includeSnapshot` ブール値を備えている点です。`includeSnapshot: true` を渡すと、クリックやキー入力のたびにページ全体のスナップショットが会話履歴へ再注入されます。
- **ページネーションなしのコンソール／ネットワーク洪水**：`includeStackTraces: true` で `list_console_messages` を呼んだり、`pageIdx` / `pageSize` なしで `list_network_requests` を呼んだりすると、サードパーティの計測リクエストや難読化スタックトレースが大量に流れ込みます。
- **重量級の診断データとメディア**：`take_screenshot`、`lighthouse_audit`、`performance_start_trace` / `performance_stop_trace`、`screencast_start`、`take_heapsnapshot` はディスクへ逃がさない限り巨大ペイロードを生成します。

**組み込みの安全パラメータを活用する**：Chrome DevTools MCP 自体が第2層の防壁を持っています。`includeSnapshot: false`（既定値）を維持し、`get_css_styles`・`list_console_messages`・`list_network_requests` では必ず `pageIdx` と `pageSize` を指定してください。そしてディスク出力に対応する **9ツール**（`evaluate_script`、`get_network_request`、`lighthouse_audit`、`performance_start_trace`、`performance_stop_trace`、`screencast_start`、`take_heapsnapshot`、`take_screenshot`、`take_snapshot`）では `filePath` または `outputDirPath` を指定して、巨大データをチャット履歴ではなくローカルファイルへ書き出すべきです。

---

## ブラウザ・開発向け MCP スタックにおける6つのトークン削減手法の比較

| ソリューション | 主な対象 | ライセンス・ランタイム | 対応トランスポート | メカニズムとインターフェース | 検証済み削減効果 | `chrome-devtools` における正直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（ローカルプロキシ `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + サーバー側正規表現 / BM25（`tool_search_tool_bm25_20251119`） | 初期コスト約 **~85%** 削減 | Claude API / Claude Code にロックインされ、Cursor・Codex CLI・Antigravity では利用不可；第2層圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階的圧縮 + オプション `--shrinkfit`（>2万文字） | 初期 **70%〜97%** 削減 | ネイティブコンパイル済みバインディングに依存；オフラインの課金・キャッシュ崩壊診断（autopsy）機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | MIT；Go 単一バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 隔離 + SARIF | 高い BM25 削減率（40/128上限を回避） | 常駐デーモンと Web UI の運用がローカルブラウザデバッグにはやや重厚；第2層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：隔離 | MIT；Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグルとメタデータ上書き | ワークスペース分割粒度に依存 | Docker/DB スタックが必須；アクティブな Workspace 内でのターンごと BM25 折り畳みなし；上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：レスポンス | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**；冗長 JSON で **40%〜80%+** | 第1層スキーマ削減は **0%**（`9,165` tok/ターンがそのまま残る）；初回プライマー消費あり；第1層ツールとの併用向け |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0` AST 検証済み） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 上限 + `token-autopsy` | 単体 **`95.8%`**（`9,165 → 387`）；5サーバー構成 **`99.6%`**（`99,331 → 387`） | **`stdio` 専用**（Web UI・HTTP・OAuth 非対応）；Python `>=3.11` 必須；超過時は可逆圧縮ではなく `16KB` ハードトランケーションで末尾 DOM/ネットワーク行をカット |

### ブラウザデバッグ用途における実践的な使い分け
- **`hardfence` が有利な場面**：`chrome-devtools`（`33` ツール、`9,165` トークン）が5サーバー構成（`193` ツール = `99,331` トークン）の一角として常駐する場合、`mcp-diet` なら外部依存ゼロで Turn 1 全体を `387` トークン（`-99.6%`）に畳み込みつつ、`pageSize` を忘れた `list_network_requests` による暴走も `16KB` 上限で強制停止できます。
- **`Terse` や `filePath` が有利な場面**：数百件のネットワークリクエスト JSON や CSS ルールを末尾欠損なしで分析したい場合は、`40%〜80%+` の可逆圧縮を行う `Terse` が優れています。またトレースやヒープスナップショットには `chrome-devtools` 標準の `filePath` / `outputDirPath` によるディスク保存が最も確実です。
- **`mcp-compressor` / `mcpproxy-go` が有利な場面**：CI コンテナ上のリモート Streamable HTTP 経由でブラウザ操作を行う場合や、未監査のコミュニティ製 MCP と混在させて TPA 隔離を効かせたい場合は、`stdio` 専用の `hardfence` ではなく `mcp-compressor` または `mcpproxy-go` が適しています。

---

## 60秒ローカル自己監査とシナリオ別選定ガイド

```bash
# 1. 設定済みの全 stdio MCP サーバーにおける Turn 1 スキーマ負荷を計測（通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッションログからキャッシュ崩壊と第2層スナップショット肥大化を確認
uvx hardfence autopsy --days 7

# 3. マルチサーバー構成を 387 トークン/ターンへ折り畳む（いつでも復元可能）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選定ガイド
1. **Claude Code のみを利用している場合**：プロキシ不要で初期負荷を約 `85%` 削減できる **Anthropic Tool Search（`defer_loading: true`）** を有効化し、トレースやスクリーンショットには `filePath` を併用してください。
2. **混在するローカル `stdio` ワークステーション（Claude Code、Cursor、Codex CLI、Antigravity）に `chrome-devtools` を常駐させる場合**：`.mcp.json` を **`hardfence mcp-diet`**（5サーバー構成で `99,331 → 387` トークン/ターン）または **`mcp-compressor`**（`70%〜97%`）でラップしてください。
3. **ヘッドレスな UI アサーションとフォーム入力だけが必要な場合（CSS カスケード・Logpoint・ヒープスナップショット不要）**：[Playwright MCP](../tools/playwright.md)（`25` ツール = `6,049` トークン）へ切り替えることで `3,116` トークンを直接節約できるほか、MetaMCP でバックエンド作業中に DevTools を分離しておく運用も有効です。
4. **大規模なネットワーク JSON ログを繰り返し解析する場合**：第1層折り畳みプロキシの下に **Terse** を連結し、`pageIdx` / `pageSize` ページングを徹底してください。

---

## よくある質問（FAQ）

### 1. なぜ Chrome DevTools MCP はわずか33ツールで `9,165` トークンも消費し、5サーバー構成で大きな影響を与えるのですか？
`outputSchema` や `annotations` がゼロであっても、`1,555` トークンの詳細な説明文（`get_css_styles` 単体で `307` トークン、`set_logpoints` で `248` トークン）、多項目 enum（`emulate` が `712` トークン、`list_console_messages` に20項目の `types` enum）、さらに 31〜33 回の `$schema` と `pageId` の反復定義が含まれるためです。5サーバー構成（`davinci-resolve` 37/`39,780` + `libtv` 70/`38,413` + `chrome-devtools` 33/`9,165` + `editroom` 44/`8,502` + `gbrain` 9/`3,471` = `193` ツール / `99,331` トークン）では、常駐するだけで Cursor の40ツール制限を圧迫し、キャッシュ切れごとの再構築コストを押し上げます。

### 2. Chrome DevTools MCP（`9,165` トークン）と Playwright MCP（`6,049` トークン）ではどちらが省エネですか？
第1層の初期スキーマでは [Playwright MCP](../tools/playwright.md) のほうが **34.0% 軽量**（`6,049` vs. `9,165` トークン、`25` ツール vs. `33` ツール）です。ただし Playwright には CDP レベルの `get_css_styles`、`set_logpoints`、`performance_start_trace`、`take_heapsnapshot`、`lighthouse_audit` がありません。通常の E2E テストなら Playwright、ライブ CDP 検査が必要なら Chrome DevTools を選び、併用する場合は `mcp-diet` で `387` トークン/ターンに統合するのが最適です。

### 3. `includeSnapshot: false`、`pageSize`/`pageIdx`、`filePath` はどのように第2層の雪だるま化を止めますか？
`includeSnapshot: false` を維持することで `click`・`fill`・`drag`・`hover` のたびに巨大なアクセシビリティツリーが履歴へ再挿入されるのを防ぎます。`pageIdx` と `pageSize` は `get_css_styles`、`list_console_messages`、`list_network_requests` の返却件数を制限し、`filePath` / `outputDirPath`（9ツール対応）は画像やヒープスナップショット、Lighthouse レポート、トレースをローカルファイルへ退避して毎ターンのリプレイから除外します。

### 4. `defer_loading`、`mcp-compressor`、`hardfence mcp-diet` で折り畳んでも `pageId` や `uid` の追跡は壊れませんか？
壊れません。スキーマ折り畳みプロキシはツール探索時（`mcp_discover` / `get_tool_schema`）の露出面だけを抽象化し、`mcp_invoke` で `select_page`、`take_snapshot`、`click` などを実行する際には `pageId` や `uid` などの JSON 引数とステートフルな Chromium セッションをそのまま背後の Chrome DevTools MCP プロセスへ透過転送します。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウド基盤 MCP トークン横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークン横並び比較](../roundups/video-mcp-token-benchmark.md)
- [Playwright MCP トークンベンチマーク](../tools/playwright.md)（`25` ツール = `6,049` tok/ターン）
- [CUA Driver MCP トークンベンチマーク](../tools/cua-driver.md)（`63` ツール = `63,122` tok/ターン）
- [Sentry MCP トークンベンチマーク](../tools/sentry.md)（`79` ツール = `90,743` tok/ターン）
