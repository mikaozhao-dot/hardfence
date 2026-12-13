[English](../../en/tools/unreal-engine.md) | [簡体字中国語](../../zh-CN/tools/unreal-engine.md) | [日本語ベンチマーク一覧](../index.md)

# Unreal Engine MCP（`flopperam/unreal-engine-mcp`）トークン消費詳細ベンチマーク：Blueprint 内蔵 QA チェックリスト、手続き的生成ツールの肥大化、およびグラフダンプの罠

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。客観性と中立性を保つため、以下の6つのトークン削減ツールすべてについて技術的メリットと実際の制約（`hardfence` の `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` ハードトランケーションを含む）を包み隠さず評価しており、計測値はすべて `uvx hardfence mcp-audit` でローカル検証可能です。

**43個のツール**で合計 **11,588 raw tokens**（ツールあたり平均 **269 トークン**）という数字だけを見ると、[`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) は 3万〜4万トークン級の動画・NLE 系 MCP サーバーよりも控えめに見えます。しかし、抽出したスキーマを詳しく分解すると、1つのサーバーの中に極めて典型的な2種類の MCP アンチパターンが同居していることが分かります。すなわち、**Blueprint ツールの docstring に埋め込まれた開発者向け QA 検証チェックリスト**と、**12個以上並んだ単一用途のプロシージャル建築ツール**です。さらに実行時には、デフォルトで全フラグが有効なグラフ取得ツールが第2層で大量の JSON を吐き出します。

コントラクトを保持したスキーマ圧縮を適用すると、Unreal MCP の初回スキーマは **6,193 トークン（残存率 `53.4%`）** まで縮小します（Unity の `67.9%` より圧縮しやすい構造です）。さらにオンデマンド BM25 折り畳みを適用すれば、毎ターン **387 トークン/ターン（`-96.7%`）** まで収束します。

---

## 計測範囲とデータソース境界

| 評価項目 | 検証済み数値 / 出典 |
| :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出**（`public_repo_extracted`） |
| **根拠リファレンス（`evidence_ref`）** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp)（commit `b1b495b7c396002108ecf5fed7853e5799be834c`、`Python/unreal_mcp_server_advanced.py`） |
| **公開ツール数（`tool_count`）** | **43 ツール** |
| **生スキーマ消費量 / ターン（`raw_tokens`）** | **11,588 トークン/ターン**（ツールあたり平均 **269 トークン**） |
| **圧縮後スキーマ（`minified_tokens`）** | **6,193 トークン**（元の **`53.4%`** が残存、削減率 `-46.6%`） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 トークン/ターン**（生スキーマ比 **`-96.7%`**） |
| **肥大化診断タグ（`bloat_tags`）** | `Verbose prose`（冗長な散文）、`Tool sprawl`（ツールの乱立） |
| **トークン統一算出式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **データ出処の境界について**：`unreal-engine` の指標は、Unreal エディターを動かしたローカルプローブではなく、上記固定コミットの `Python/unreal_mcp_server_advanced.py` から直接ツール定義を抽出して算出した**公開リポジトリスキーマ抽出**データです。

複数サーバーを常駐させるクリエイティブワークステーションでは、当社の5サーバー基準構成（`davinci-resolve`：37 / `39,780`、`libtv`：70 / `38,413`、`chrome-devtools`：33 / `9,165`、`editroom`：44 / `8,502`、`gbrain`：9 / `3,471`）だけで **193 ツール = 99,331 トークン/ターン**（折り畳み後 `387` tok/ターン、`-99.6%`）に達し、`comfy-mcp`（**39 ツール ≈ 19,341 トークン/ターン**、v0.10.0 ライブプローブ `17,510` tok）を加えると 11.8万トークンを超えます。Unreal の `11,588` トークンは、このすでに逼迫したプレフィックスにそのまま上乗せされます。

---

## 第1層（Layer 1）の構造解剖：43ツールに潜む2つのスキーマ肥大化要因

`unreal-engine.json` に含まれる全43ツールを精査すると、**上位わずか3つの Blueprint グラフ操作ツールだけで 11,588 raw tokens のうち 4,374 トークン（サーバー全体の `37.7%`）を占めている**極端な偏りが見えてきます。

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 残存率 | 構造的肥大化の要因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1,888** | **522** | `27.6%` | 4,823文字の docstring 内に開発者用 QA 状態ログ（`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`）を埋め込み + 23プロパティ（20箇所の `anyOf`） |
| 2 | `add_node` | **1,277** | **201** | `15.7%` | 3,771文字の docstring 内に6カテゴリ・23種の `K2Node` 型カタログをインライン記載 |
| 3 | `set_node_property` | **1,209** | **304** | `25.1%` | 3,157文字の docstring に Phase 1–3 のセマンティック操作と4つのコード例を記載 + 14プロパティ（10箇所の `anyOf`） |
| 4 | `create_suspension_bridge` | **548** | **296** | `54.0%` | 960文字の説明文 + 13個の構造パラメータ（`span_length`、`cable_sag_ratio`、`dry_run` 等） |
| 5 | `create_aqueduct` | **529** | **277** | `52.4%` | 963文字の説明文 + 13個の高架水路パラメータ（`arches`、`tiers`、`pier_width`、`dry_run` 等） |

### 要因 1：docstring への社内 QA チェックリストと `K2Node` マニュアル直書き
Unity の `manage_physics`（散文圧縮でわずか 7.3% 減）とは対照的に、Unreal の上位3ツールが重い主因は長大な説明文です。特に `set_blueprint_variable_properties` は、内部テストの合格ログや未解決メモ（`✅ PASS`、`⚠️ NOT returned by get_variable_details()`、`❌ UNRESOLVED`、`/Script/...` 列挙パス）まで `4,823` 文字にわたって説明文へ埋め込んでおり、毎ターン約2,000トークンを浪費しています。圧縮によりこれら3ツールは **4,374 トークンから 1,027 トークン（`-76.5%`）** まで減りますが、残る40ツールと合わせて依然 **6,193 トークン（`53.4%`）** がコンテキストに固定されます。

### 要因 2：プロシージャル建築ツールの乱立とレガシー引数
43ツールの中には、`create_pyramid`、`create_wall`、`create_tower`、`create_staircase`、`construct_house`、`construct_mansion`、`create_arch`、`create_maze`、`create_town`、`create_castle_fortress`、`create_suspension_bridge`（`548` raw）、`create_aqueduct`（`529` raw）といった単一用途の建築ジェネレーターが十数個並び、一部にはデモ用の宣伝文句（`"perfect for dramatic TikTok reveals"`）や `get_actors_in_level` 上の古い無意味な `random_string` 引数まで残存しています。BM25 によるオンデマンド折り畳みを適用すれば、全43ツールを **387 トークン/ターン（`-96.7%`）** に抑え、実際に使うときだけ必要なツールを呼び出せます。

---

## 第2層（Layer 2）のコスト機構：Blueprint グラフダンプの「デフォルト全開」問題

実際の UE5 開発セッションでは、Turn 1 の `11,588` トークン以上に **`tools/call` レスポンスの肥大化** が深刻になります。

- **`read_blueprint_content`（`322` raw tokens）**：5つの boolean フラグ（`include_event_graph`、`include_functions`、`include_variables`、`include_components`、`include_interfaces`）が **すべてデフォルト `true`** になっており、明示的にオフにしない限りブループリント全体のノード情報を吐き出します。
- **`analyze_blueprint_graph`（`287` raw tokens）**：`include_node_details`、`include_pin_connections`、`trace_execution_flow` も **すべて `default: true`** です。大規模なプロジェクトのブループリントでは数百個の `K2Node` とピン接続配列が返り、以降の全ターンで履歴リプレイされ続けます。
- **`get_blueprint_function_details`（`include_graph: true` が初期値）と無制限の `get_actors_in_level`**：フィルタなしで呼ぶと大量の反復 JSON がウィンドウを一気に埋めます。

**実践的な対策**：エージェントの指示プロンプトで必要なフラグだけを有効化（`include_event_graph=false` 等）したうえで、反復配列を `40%〜80%+` 可逆圧縮する **Terse** か、上限で強制停止する **`hardfence` の `16KB`（`16,384 B`）ガードレール** を組み合わせるのが有効です。

---

## 6つの主要な MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 対応クライアントとトランスポート | 削減効果・メカニズム | 正直なトレードオフと前提条件 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層（`tools/list`） | Anthropic API と Claude Code のみ | `defer_loading: true` で初期コスト約 **~85%** 削減 | Claude 専用で Cursor / Codex / Antigravity には使えない；第2層グラフレスポンスの圧縮機能なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`、Apache-2.0） | 第1層 + オプション上限 | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`、OAuth） | `get_tool_schema` + `invoke_tool` で **70%〜97%** 削減；`--shrinkfit`（>20k文字） | Rust/PyO3/napi-rs のネイティブバイナリに依存；オフラインのキャッシュ崩壊監査機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第1層 + セキュリティ | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`） | BM25 遅延検索 + Tool Poisoning Attack（TPA）隔離および SARIF スキャン | Go デーモン・Web UI・承認ゲートが個人開発にはやや過剰；第2層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 第1層（ワークスペース隔離） | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`） | Web GUI で UE5 MCP を専用 Workspace に隔離 | Docker / Node.js と DB が必須；同一 Workspace 内のターンごと自動折り畳みなし；上流の開発ペース低下の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`、MIT） | **第2層（`tools/call`）** | 任意の `stdio` クライアント（多段接続可） | 可逆 JSON 圧縮 **40%〜80%+**（`__terse_dict__` / `__terse_table__`；GitHub API で `59.1%`） | **第1層スキーマを折り畳まない**ため、単独では UE5 の `11,588` トークンが毎ターン残る |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`、MIT、`v1.1.3`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | **`11,588 → 387` tok/ターン（`-96.7%`）**、`<0.2ms` BM25 + `16KB` ガードレール + オフライン監査 | **現在は `stdio` 専用**（Web UI、リモート HTTP/OAuth 非対応）；**Python >=3.11** 必須；超過時は可逆圧縮ではなく `16KB` ハードトランケーション |

### UE5 開発におけるツール選定のポイント

- **Blueprint デバッグ中心のセッション**：`read_blueprint_content` や `analyze_blueprint_graph` はノードとピンの反復配列を大量に返すため、**第1層折り畳みプロキシ（`hardfence mcp-diet` または `mcp-compressor`）の下流に `Terse` を連結する構成**により、初期 `387` トークン化と第2層 `40%〜80%+` 可逆圧縮を両立できます。
- **Cursor + Claude Code を併用する依存ゼロのローカル `stdio` 構成**：**`hardfence`** は Python `>=3.11` 標準ライブラリのみ（外部依存 `0`）で Unreal の第1層負荷を `96.7%` 削減し、暴走アクター一覧を `16KB` で安全に食い止めます。

---

## 60秒ローカル自己監査と選定マトリクス

```bash
# 1. Unreal Engine および他サーバーの第1層コールドスタート消費量をオフラインで確認
uvx hardfence mcp-audit

# 2. 過去 7 日間のログからキャッシュ崩壊と Blueprint グラフダンプの比率を特定
uvx hardfence autopsy --days 7
```

| Unreal Engine MCP 利用シナリオ | 推奨セットアップ |
| :--- | :--- |
| Claude Code 専用でローカルプロキシを導入したくない | **Anthropic `defer_loading: true`**（`read_blueprint_content` のフラグ制御を併用） |
| Cursor / Claude Code / Antigravity を併用するローカル `stdio` 環境 | **`hardfence`**（`387` tok/ターン + `16KB` 上限 + `token-autopsy`）または **`mcp-compressor`** |
| 巨大な Blueprint グラフやアクター一覧を末尾欠損なしで読み取りたい | **第1層折り畳み（`mcp-diet` / `mcp-compressor`）+ `Terse`** |
| リモート HTTP/SSE や未検証コミュニティ MCP を含む共有ゲートウェイ | **`Atlassian mcp-compressor`**（HTTP/OAuth）または **`mcpproxy-go`**（TPA 隔離） |

---

## よくある質問（FAQ）

### 1. なぜわずか3つの Blueprint ツールが `unreal-engine-mcp` 全体の 37.7% もの生トークンを占めているのですか？
`set_blueprint_variable_properties`（`1,888` raw）、`add_node`（`1,277` raw）、`set_node_property`（`1,209` raw）の3ツールが、数千文字規模の社内 QA 検証メモ（`✅ PASS` / `⚠️ NOT returned`）、`K2Node` カタログ、インラインコード例をそのまま `description` に含めているため、合計 `4,374` / `11,588` トークン（`37.7%`）に達しています。

### 2. 第1層スキーマを折り畳んでも、UE5 ブループリント調査中にコンテキストがあふれるのはなぜですか？
`read_blueprint_content` の5つのブール値スイッチと `analyze_blueprint_graph` の3つのトレースフラグがすべて初期値 `true` のため、1回の呼び出しでイベントグラフ全体が会話履歴に注入されるからです。不要なフラグを明示的にオフにしつつ、**Terse** または `hardfence` の `16KB` 制限を組み合わせることが重要です。

### 3. Unreal Engine MCP は Unity MCP や Blender MCP と比べて重いですか？
第1層の生スキーマでは、`unreal-engine`（**11,588** トークン / 43ツール）は [Blender MCP](../tools/blender.md)（**5,551** トークン / 26ツール）と [Unity MCP](../tools/unity.md)（**32,856** トークン / 50ツール）の中間に位置します。`hardfence mcp-diet` で折り畳めば、3つとも一律 **387 トークン/ターン** に収まります。

### 4. `uvx hardfence mcp-audit` を実行する際、Unreal Editor を起動しておく必要がありますか？
設定されたサーバーが UE5 ソケット接続前に Python スクリプト（`unreal_mcp_server_advanced.py`）単体でツールを登録するタイプであれば、エディター未起動でも即座に `tools/list` を監査できます。エディター側のソケット応答後に動的登録する改変版をお使いの場合は、UE5 エディターを起動した状態で実行してください。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークン横並び比較](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP トークンベンチマーク](../tools/unity.md)
- [Blender MCP トークンベンチマーク](../tools/blender.md)
- [After Effects MCP トークンベンチマーク](../tools/after-effects.md)
- [日本語ベンチマーク一覧](../index.md)
