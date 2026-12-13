[English](../../en/tools/cua-driver.md) | [簡体字中国語](../../zh-CN/tools/cua-driver.md) | [日本語ベンチマーク一覧](../index.md)

# CUA Driver MCP（`cua-driver`）トークン消費実測ベンチマーク：63ツール・毎ターン 63,122 トークンと、クライアントキャッシュが 33.7% のスキーマ負荷を隠す理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。以下の各代替案——Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、および Terse——については、それぞれの実際のアーキテクチャ、強み、トレードオフを公平に評価しています。同時に `hardfence` 自身の制約（現在は `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` / `16,384` バイトのハードレスポンス切り詰め）も隠さず開示しています。すべてのスキーマ計測値は `uvx hardfence mcp-audit` でオフライン再現可能です。

> **データソース境界 — 実機ワークステーション実測（`local_measured`）**：本記事のすべての数値は、`cua-driver mcp` をローカル `stdio` 上で直接実行して取得した **実機ワークステーション実測** 値です（ライブ `63` ツール = `63,122` raw tokens；比較のため Antigravity ワークステーションの正規化キャッシュスナップショット `41,836` トークンとの差異も明示しています）。算出式は `hardfence` 共通の `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` です。

---

## エグゼクティブサマリーと実測スナップショット

`cua-driver` は、macOS のアクセシビリティツリー操作、ピクセル座標入力、ウィンドウ／アプリ制御、仮想ディスプレイ（`agent_display`）、カーソルバッジ、操作軌跡録画、内蔵ブラウザ連携など **63個のツール** を公開するネイティブデスクトップ Computer-Use 自動化サーバーです。この広大な機能群は極めて重い第1層コストを伴います。`cua-driver mcp` のライブ `stdio` プローブでは、**Turn 1 だけで `63,122` raw tokens**（ツールあたり平均 **`1,002` トークン**）を消費しており、`Firecrawl MCP`（`52,954` トークン）を上回り、[Playwright MCP](../tools/playwright.md)（`6,049` トークン）、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`9,165` トークン）、[Filesystem MCP](../tools/filesystem.md)（`16` ツール = `5,769` トークン）を合算した約3倍に相当します。

`cua-driver` 内のわずか1つのツール——`get_window_state`（**`3,995` トークン**）——だけで、当社の5サーバー常駐ベンチマーク（`davinci-resolve`：`37`/`39,780`、`libtv`：`70`/`38,413`、`chrome-devtools`：`33`/`9,165`、`editroom`：`44`/`8,502`、`gbrain`：`9`/`3,471` — **`193` ツール = `99,331` トークン/ターン → 折り畳み後 `387` トークン/ターン、`-99.6%`**）における `gbrain` の全9ツール合計（`3,471` トークン）よりも重くなります。幸い `cua-driver` はスキーマの **55%以上** が `outputSchema`、詳細な運用 docstring、およびカスタムメタデータで構成されているため、`hardfence mcp-diet` で折り畳めば全63ツールが一気に **`387` トークン/ターン（`-99.4%`）** まで縮小します。

| 評価項目 | 実測値 | 技術的補足 |
|---|---:|---|
| **データソース** | `実機ワークステーション実測` | ライブ `cua-driver mcp` `stdio` プローブ（`63` ツール） |
| **公開ツール数（`tools/list`）** | `63` | ネイティブ OS アプリ/ウィンドウ、GUI 入力、クリップボード、カーソル、内蔵ブラウザ、録画・マクロ |
| **生スキーマ初期コスト（ライブ `stdio`）** | `63,122` tok/ターン | `outputSchema`、`annotations`、`risk`、`capabilities` を含む完全な MCP ワイヤペイロード |
| **Antigravity 正規化キャッシュ** | `41,836` tok/ターン | クライアント側で `outputSchema`、`annotations`、`risk`、`capabilities` を除去（`-33.7%`） |
| **ツールあたり平均サイズ** | `1,002` tok | カテゴリ2の中で `firecrawl`（`1,358`）と `sentry`（`1,149`）に次ぐ高密度ツール群 |
| **圧縮後スキーマ（`minified_tokens`）** | `19,211` tok | `minify_tool_schema()` による説明文・出力/メタデータ除去で **`-69.6%`** |
| **折り畳みプロキシ（`hardfence mcp-diet`）** | `387` tok/ターン | **`-99.4%`**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **検出された肥大化タグ（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16,089` tok の `outputSchema` + `15,323` tok の `description` 散文 |

---

## ライブプローブとクライアントキャッシュの差分、および `top_heavy_tools` の内訳

### なぜライブ `cua-driver mcp`（`63,122`）は Antigravity キャッシュ（`41,836`）と異なるのか
ライブの `cua-driver mcp` が返す `tools/list` 応答と、Antigravity ワークステーションのローカルキャッシュを比較すると、クライアント側のキャッシュファイルだけを見てコストを過小評価しがちな理由が数値で判明します。

- **ライブ `stdio` `tools/list`（`63,122` トークン）**：63ツールすべてについて完全な MCP 拡張フィールドを送信します。
  - **`outputSchema`（`34/63` ツール）**：`16,089` トークン（総スキーマの `25.5%`）
  - **`description` 散文（`63/63` ツール）**：`15,323` トークン（`24.3%`）
  - **`annotations`（`63/63` ツール）**：`1,728` トークン（`2.7%`）
  - **`risk` メタデータ（`63/63` ツール）**：`1,629` トークン（`2.6%`）
  - **`capabilities` メタデータ（`63/63` ツール）**：`817` トークン（`1.3%`）
  - **`deprecated` フラグ（`3/63` ツール）+ JSON キー/フレーミングおよび `inputSchema`→`parameters` 正規化差分**：`142` トークン（`0.2%`）+ `881` トークン（`1.4%`；主要4ブロック以外の合計 `1,023` トークン）
- **Antigravity 正規化キャッシュ（`41,836` トークン）**：キャッシュされた63個のツール JSON（`get_window_state.json` など）を確認すると、Antigravity は保存・転送前に定義を `['name', 'description', 'parameters']` へ正規化し、`outputSchema`、`annotations`、`risk`、`capabilities`、`deprecated` を取り除いています（削減合計 `16,089 + 1,728 + 1,629 + 817 + 142 + 881 = 21,286` トークンで、`63,122 - 41,836 = 21,286` と完全に一致）。生の `tools/list` をそのまま転送する標準クライアントやカスタム API ハーネスでは **`63,122` トークン** 全量が課金され、Antigravity 経由でも折り畳み前には毎コールドスタート **`41,836` トークン** が注入されます。

### 重量級上位5ツール（`top_heavy_tools`）

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 削減率 | 主なスキーマ膨張要因 |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3,995` | `685` | `-82.9%` | `20` 個の入力プロパティ（`since`、`query`、`tree_format`、`include_screenshot`、`screenshot_out_file`、`max_depth`、`max_elements` 等）；`description` = `996` tok；`outputSchema` = `1,120` tok |
| 2 | `start_session` | `2,428` | `809` | `-66.7%` | `5` 個の入力プロパティ（`capture_scope`、`cursor_badge`、`cursor_motion`、`cursor_theme`、`session`）；長文解説 + `outputSchema` = `593` tok |
| 3 | `drag` | `2,263` | `761` | `-66.4%` | `17` 個の入力プロパティ（`delivery_mode`、`ui_tree_revision`、`from_x/y`、`to_x/y`、`from_zoom`、`scope`、`post_action_wait`）；`description` = `542` tok；`outputSchema` = `606` tok |
| 4 | `click` | `2,218` | `704` | `-68.3%` | `18` 個の入力プロパティ（`element_token`、`capture_id`、`debug_image_out`、`delivery_mode`、`x`、`y`、`ui_tree_revision`）；`description` = `451` tok；`outputSchema` = `606` tok |
| 5 | `hotkey` | `2,179` | `579` | `-73.4%` | `12` 個の入力プロパティ；`description` = `656` tok；`outputSchema` = `606` tok |

上位5ツール以外にも、`start_recording`（`1,175` トークンの説明文）や `run_steps`（`1,145` トークンの説明文）にはマクロ DSL 構文や座標スケーリング解説が丸ごと組み込まれています。全63ツール（`list_apps`、`list_windows`、`get_window_state`、`verify_state`、`launch_app`、`kill_app`、`agent_display`、`bring_to_front`、`set_window_frame`、`invoke_menu`、`click`、`double_click`、`right_click`、`drag`、`type_text`、`press_key`、`hotkey`、`set_value`、`scroll`、`clipboard_read/write`、`get_screen_size`、`get_desktop_state`、5つの `agent_cursor` ツール、11の `browser_*` ブリッジツール、録画・マクロ群）に対して `minify_tool_schema()` を行っても `63,122 → 19,211` トークン（`-69.6%`）となり、依然として約2万トークンが残ります。`387` トークン/ターン（`-99.4%`）まで抑えるにはオンデマンド折り畳みが必要です。

---

## 2層コストの仕組み：Turn 1 の 6.3万トークン課金 vs. アクセシビリティ＋スクリーンショット雪だるま

### 第1層（Layer 1）：単独で 63ツールに達し、上限突破と多サーバー崩壊を招く
`63` ツール・`63,122` トークン（Antigravity キャッシュ経由でも `41,836` トークン）という規模は、**`cua-driver` 単体で Cursor の40ツール上限を超過**し、Turn 1 で 200k コンテキストの約3分の1近くを占有します。さらに [Filesystem MCP](../tools/filesystem.md)（`16` ツール / `5,769` tok）や当社の5サーバー常駐構成（`193` ツール = `99,331` tok/ターン）と並走させると、5分間以上の GUI 観察待機やサブエージェント起動のたびに膨大なキャッシュ再書き込みが発生します。

### 第2層（Layer 2）：`tools/call` アクセシビリティツリーと Base64 画像の蓄積
GUI 自動化では「状態確認 → 操作 → 再確認」のループごとに **第2層（`tools/call`）** が積み上がります。
- **無制限ツリーダンプ**：`get_window_state` を `full_output: true`（最大 `2,000` UI ノード）や `tree_format: "both"`（Markdown と構造化 JSON の両方を出力）で呼ぶと、1ステップで数万トークンが加算されます。同様にフィルタなしの `list_windows` や `get_desktop_state` は背景の無関係なアプリウィンドウまで大量に返します。
- **インライン Base64 スクリーンショット**：`screenshot_out_file` を指定せず `include_screenshot: true` を渡すと、大容量の PNG データがメッセージ配列に直接入り、後続の全ターンで画像トークンが課金され続けます。

**`cua-driver` 標準の第2層安全制御**：幸い `cua-driver` は `get_window_state` の初期値に優れたトークン衛生設計を取り入れています。
- 既定値が **`tree_format: "markdown"`**、`max_elements: 250`、`max_depth: 25`、**`include_screenshot: false`**。
- **`since: "latest"`**（または `<snapshot_id>`）による差分取得に対応し、クリックごとに全ツリーを再送せずに済む。
- **`query`** 部分一致フィルタで特定のボタン・入力欄・メニューだけを抽出できる。
- **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` により、検証用スクリーンショットをチャット履歴ではなくディスクへ書き出せる。

---

## デスクトップ GUI 自動化における6つのトークン削減手法の比較

| ソリューション | 主な対象 | ライセンス・ランタイム | 対応トランスポート | メカニズムとインターフェース | 検証済み削減効果 | `cua-driver` における正直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（ローカルプロキシ `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + サーバー側正規表現 / BM25（`tool_search_tool_bm25_20251119`） | 初期コスト約 **~85%** 削減 | Claude 専用（Codex CLI、Cursor、Antigravity デスクトップ操作では利用不可）；第2層の差分/切り詰め制御なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階的圧縮 + オプション `--shrinkfit`（>2万文字） | 初期 **70%〜97%** 削減 | ネイティブバイナリ依存；`--shrinkfit` は2万文字超の AX ツリーに効くが、オフラインの `token-autopsy` キャッシュ分析なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | MIT；Go 単一バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 隔離 + SARIF | 高い BM25 削減率（40/128上限を回避） | `kill_app` 等の破壊的 GUI 操作を承認ゲートで保護する用途には有用だが常駐デーモンが重い；第2層の可逆圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：隔離 | MIT；Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグルとメタデータ上書き | ワークスペース分割粒度に依存 | コーディング用 Workspace から `cua-driver` を分離できるが、GUI 用 Workspace 内では全63ツールがフルロードされる；Docker/DB 必須・上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：レスポンス | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**；冗長 JSON で **40%〜80%+** | 第1層削減 **0%**（Turn 1 の `63,122` トークン税がそのまま残る）；JSON 形式の AX 要素配列を取得する際に第1層プロキシ下で併用するのが最適 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0` AST 検証済み） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 上限 + `token-autopsy` | `cua-driver` で **`99.4%`**（`63,122 → 387`）；5サーバー構成で **`99.6%`**（`99,331 → 387`） | **`stdio` 専用**（Web UI・HTTP・OAuth 非対応）；Python `>=3.11` 必須；巨大な AX ツリーは `16KB` でハード切り詰めされるため `since: "latest"` / `query` 併用を推奨 |

---

## 60秒ローカル自己監査とシナリオ別選定ガイド

```bash
# 1. ローカル stdio スキーマ負荷を計測（ネットワーク通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のコスト要因（Turn 1 スキーマ vs. AX ツリー再送）を特定
uvx hardfence autopsy --days 7

# 3. cua-driver の 63 ツールを 387 トークン/ターンへ折り畳む（復元可能）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選定ガイド
1. **ブラウザ完結の作業（macOS Finder や DaVinci Resolve 等のネイティブアプリ操作不要）**：`cua-driver` の63ツールを読み込む代わりに、[Playwright MCP](../tools/playwright.md)（`25` ツール / `6,049` tok）または [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` ツール / `9,165` tok）を選んでください。
2. **Cursor / Codex CLI / Antigravity / Claude Code でネイティブ GUI 自動化を行う場合**：必ず **`hardfence mcp-diet`**（`63,122 → 387` トークン/ターン、**`-99.4%`**）または **`mcp-compressor`** で `cua-driver mcp` をラップし、`since: "latest"`、`query`、`tree_format: "markdown"`、`screenshot_out_file` を徹底してください。
3. **Claude Code のみを利用する場合**：追加ミドルウェアなしで **Anthropic Tool Search（`defer_loading: true`）** を有効化してください。
4. **共有ホストで `kill_app` などに承認制御をかけたい場合**：**`mcpproxy-go`**（`call_tool_destructive` ゲート）または **MetaMCP** のツール単位トグルを利用してください。

---

## よくある質問（FAQ）

### 1. なぜライブの `cua-driver mcp` は `stdio` `tools/list` で 63,122 raw tokens なのに、Antigravity のキャッシュスナップショットでは 41,836 トークンになるのですか？
ライブの `cua-driver mcp` は `63` ツールすべてに完全な MCP メタデータを出力します。内訳は `outputSchema` が `16,089` トークン（`34/63` ツール）、`annotations` が `1,728` トークン、`risk` が `1,629` トークン、`capabilities` が `817` トークン、`deprecated` が `142` トークン（`3/63` ツール）、さらに JSON キー/フレーミングと `inputSchema`→`parameters` 正規化差分が `881` トークン（主要4ブロック以外で合計 `1,023` トークン、総計 `21,286` トークン）です。Antigravity はキャッシュ時に `name`、`description`、`parameters` のみに正規化するため `41,836` トークンに減りますが、生のサーバーカタログを転送する標準 `stdio` クライアントでは `63,122` トークン全量が消費されます。

### 2. なぜ `get_window_state` 単体だけで 3,995 トークンもかかるのですか？ `hardfence mcp-diet` でどれほど削減できますか？
`get_window_state` は `20` 個の入力パラメータ（`since`、`query`、`tree_format`、`screenshot_out_file`、`max_depth`、`max_elements` 等）、`996` トークンの詳細な運用解説 `description`、および `1,120` トークンの `outputSchema` を抱えており、1ツールで `gbrain` の全9ツール合計（`3,471` トークン）を超えています。`hardfence mcp-diet` で折り畳むと、63ツール全体が `387` トークンの `mcp_discover` + `mcp_invoke` マイクロカーネルに置き換わります（**`-99.4%`**）。

### 3. `since: "latest"`、`query`、`screenshot_out_file` はどのように第2層のコンテキスト爆発を防ぎますか？
`since: "latest"` は前回の `get_window_state` スナップショットから変化した UI 要素だけを返し、クリックのたびに 250以上のノードを再送信するのを防ぎます。`query` はシリアライズ前に部分文字列でツリーを絞り込み、`screenshot_out_file`（視覚確認不要時の `include_screenshot: false` と併用）は画像をファイルへ保存してチャット履歴への Base64 トークン混入を完全に防ぎます。

### 4. エージェントが `cua-driver`（`63,122` tok）ではなく `playwright`（`6,049` tok）や `chrome-devtools`（`9,165` tok）を使うべきなのはどんなときですか？
ヘッドレスな Web テストやフォーム自動入力には [Playwright MCP](../tools/playwright.md)、ブラウザ内の DOM/CSS/コンソール/ネットワーク検査には [Chrome DevTools MCP](../tools/chrome-devtools.md) を使ってください。初期トークンが 85%〜90% 少なく、OS のウィンドウフォーカスを奪わずに安定した DOM セレクタで操作できます。`cua-driver` はネイティブ macOS アプリ、システムファイル選択ダイアログ、ブラウザ API で届かないデスクトップ横断ワークフローに限定して呼び出すのが理想です。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウド基盤 MCP トークン横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP トークンベンチマーク](../tools/playwright.md)（`25` ツール = `6,049` tok/ターン）
- [Chrome DevTools MCP トークンベンチマーク](../tools/chrome-devtools.md)（`33` ツール = `9,165` tok/ターン）
- [Filesystem MCP トークンベンチマーク](../tools/filesystem.md)（`16` ツール = `5,769` tok/ターン）
