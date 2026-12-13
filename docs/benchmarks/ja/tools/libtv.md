[English](../../en/tools/libtv.md) | [簡体字中国語](../../zh-CN/tools/libtv.md) | [日本語ベンチマーク一覧](../index.md)

# LibTV MCP トークン実測ベンチマーク：70個のキャンバスツール、1ターンあたり38,413トークン、`$defs`/`oneOf` スキーマが静的最小化に耐える理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


AI エージェントを LibTV に接続すると、脚本作成、音声合成、絵コンテのノード配線、動画生成、タイムライン書き出しに至るマルチショット映像制作が、単一のプログラマブルなキャンバスへ統合されます。しかし、実際のクリエイティブワークステーション上では、**`libtv` 単体で 70 個の独立したツールを公開しており、1 ターン目のたびに 38,413 入力トークンを消費します**（ツールあたり平均 `549` トークン）。

`davinci-resolve`（生トークン `39,780`）とアーキテクチャ上大きく異なるのは、**`libtv` では静的スキーマ最小化がほとんど効かない**という点です。`davinci-resolve` が docstring 除去で `91.4%` 縮小するのに対し、**`libtv` は最小化後でも 23,787 トークンと極めて重いまま（わずか `-38.1%` 削減）で、`hardfence` の `387` トークン折り畳みマイクロカーネルの `61` 倍ものサイズが残ります**。この肥大化は構造的なものであり、Pydantic が生成する厳格な `$defs` ブロック、`oneOf` 操作判別子、`sha256` リビジョン正規表現、複数選択肢フォーム契約が JSON Schema 内部へ直接埋め込まれているためです。

> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence) の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: `io.github.mikaozhao-dot/hardfence`）。本ベンチマークでは以下のすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリ URL を公平に評価しています。また、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 要件、Web UI やリモート HTTP/OAuth プロキシ非対応、Terse のような可逆構造化エンコードではなく `16KB` でのハード切り捨てを行う点）も明記しており、すべてのローカル計測値は `uvx hardfence mcp-audit` によりオフラインで再現できます。

---

## 計測出典と主要実測メトリクス

- **データソース**：**実機ワークステーション実測**（`local_measured`）
- **根拠リファレンス**：Antigravity ワークステーションのローカル MCP キャッシュ（`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`、キャッシュ済み 70 ツール定義）を対象に、`hardfence` の決定論的トークン推定式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で計測。
- **肥大化診断タグ**：`Verbose prose`（冗長な自然言語記述）、`Deep schemas`（深いスキーマネスト）、`Redundant enums`（冗長な列挙型）

| メトリクス | 実測値 | 補足 |
| :--- | :---: | :--- |
| **公開ツール数（`tool_count`）** | **70** | 脚本・ノードグラフ・音声・エージェント・書き出しまで網羅 |
| **生スキーマ初回コスト（`raw_tokens`）** | **38,413 tok/ターン** | 常駐 5 サーバー環境で 2 番目に重いサーバー |
| **ツールあたり平均（`avg_tokens_per_tool`）** | **549 tok** | ネストされた `$defs` とグラフ更新契約によって上昇 |
| **静的スキーマ最小化後（`minified_tokens`）** | **23,787 tok/ターン** | **`-38.1%`** のみ削減——構造化 JSON Schema が静的圧縮に抵抗 |
| **`hardfence mcp-diet` 折り畳み後（`folded_tokens`）** | **387 tok/ターン** | 固定の `mcp_discover` + `mcp_invoke` マイクロカーネル（**-99.0%**） |

オフラインで実測した **常駐 5 サーバーのワークステーション基準**（合計 **193 ツール = `99,331` tok/ターン → `387` tok/ターン、`99.6%` 削減**）において、`libtv`（`70` ツール / `38,413` tok）と `davinci-resolve`（`37` ツール / `39,780` tok）の 2 つがコールドスタート予算の約 5 分の 4 を消費しており、残りを `chrome-devtools`（`33` ツール / `9,165` tok）、`editroom`（`44` ツール / `8,502` tok）、`gbrain`（`9` ツール / `3,471` tok）が占めています。さらにローカルの `comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）を追加すると、6 サーバー構成（`232` ツール）の初回コストは 1 ターンあたり **118,000 トークン**を超えます。

---

## アーキテクチャ深掘り：キャンバスグラフ、`$defs`、永続的非同期オーケストレーション

ロジックを自然言語の解説に隠すマルチプレクサ型サーバーとは異なり、`libtv` は 5 つの機能レイヤーにまたがる **70 個の厳密型付け Pydantic 風 JSON Schema ツール**を公開しています。

1. **プロジェクト・脚本・整合性管理**：`create_project`、`create_script_v2`、`write_screenplay`、`check_continuity`、`read_project_context`
2. **キャンバスノードグラフとエッジ配線**：`create_node`、`update_node`、`delete_node`、`read_node`、`manage_group`、`apply_asset_to_canvas`
3. **モデル検索・音声・生成実行**：`search_models`、`get_model`、`generate_video`、`generation_submit`、`design_voice`、`synthesize_speech`
4. **ヘッドレスエージェント監督と対話カード**：`run_agent`、`get_agent_status`、`steer_agent_run`、`ask_followup_questions`、`answer_agent_questions`
5. **タイムライン組み立てと永続配信**：`apply_timeline_edit`、`export_readiness`、`export_video`、`prepare_project_delivery`

`libtv` はグラフ更新やメディアジョブの検証を `$defs`、`oneOf` バリアント、`minLength`/`maxLength` 制約、`expectedRevision` や `idempotencyKey` 用の `sha256-[a-f0-9]{64}` 正規表現としてスキーマ内部で厳格に行うため、説明文を取り除いても中核となるトークン重量はほとんど減りません。

### `libtv` で最も重いツール Top 5

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 役割と構造的肥大化の要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2,049** | **1,466** | 対話型の構造化フォームカード（最大 3 問、ビジュアルプレビュー、音声サンプル、スキップ/更新の補助アクション、12 候補を含む `skill_template_selection`）を描画。**6 つのネストされた `$defs`**（`FollowupAction`、`FollowupContext`、`FollowupFieldInput`、`FollowupOption`、`SecondaryAction`、`SkillTemplateIdentity`）と厳格な文字数制限を持ち、最小化後も `1,466` トークンが残存。 |
| 2 | `export_video` | **1,994** | **1,306** | 冪等な永続合成・書き出しジョブ（`clips`、`audio_tracks`、`subtitles`、`reuse_clip_node_key`、`resume_task_id`）を送信。**5 つのネストされた `$defs`**（`ExportAudioTrack`、`ExportClip`、`ExportTransition`、`SubtitleCue`、`SubtitleTrack`）、ミリ秒正規化、`>=0.2s` のトランジション下限、`0.01s` の ASS 字幕キュー検証を含む。 |
| 3 | `update_node` | **1,740** | **693** | ノードのパラメータ、表示名、コンテンツ、および**有向キャンバスグラフエッジ**（`leftAdd`、`leftEnsure`、`leftRemove`、`rightAdd`、`rightEnsure`、`rightRemove`）をアトミックに更新。`expectedRevision`、`idempotencyKey`、`run=true` の永続実行によって保護される。 |
| 4 | `create_node` | **1,609** | **618** | キャンバスノード、左右の有向参照エッジ、親グループ座標（`x`/`y`、`nodeType`、`model`、`params`、`idempotencyKey`、`run`）を作成。`inputContract` を満たすため事前に `search_models` + `get_model` の呼び出しが必要。 |
| 5 | `generate_video` | **1,385** | **689** | 永続的な動画生成ジョブを検証（`run=false`）または起動（`run=true`）。`startFrameNode`、`endFrameNode`、`referenceAudioNodes`、`referenceImageNodes`、`referenceVideoNodes`、および `{{Node <nodeId>}}` プロンプト補間に対応。 |

*（Top 5 に続く重量級ツールも構造要因が支配的です：`prepare_project_delivery` が生 `1,343` / 最小化後 `950`、`run_agent` が `1,318` / `881`、`export_readiness` が `1,187` / `866`、`apply_timeline_edit` が `1,166` / `1,046` となっており、`apply_timeline_edit` は 10 種類の `oneOf` クリップ編集スキーマを抱えているため最小化してもわずか 120 トークンしか削れません。）*

---

## 2 レイヤーコスト分解：`libtv` が生成前と生成中の双方で消費を増やす仕組み

### レイヤー 1：なぜ構造的 `$defs` には最小化ではなく折り畳みが必要なのか

`minify_tool_schema()` を実行した後でも、`libtv` の 70 ツールは毎ターン **23,787 トークン**（200k コンテキストウィンドウの約 `12%`）を占有し続けます。これは `ask_followup_questions`（最小化後 `1,466`）、`export_video`（最小化後 `1,306`）、`apply_timeline_edit`（最小化後 `1,046`）、`prepare_project_delivery`（最小化後 `950`）が深い `$defs` や `oneOf` 検証ツリーをそのまま保持するためです。遅延 BM25 折り畳み（`hardfence mcp-diet`、意図ごとに上位 `k=4` スキーマを抽出）のみが、1 ターン目を `38,413` から **`387` トークン（`-99.0%`）** へ圧縮し、必要なときだけ `mcp_discover` で完全な `$defs` 構造を返すことで `expectedRevision` や `ExportClip` の検証を一切壊さずに済みます。

さらにデスクトップ NLE と同様、**AIGC の待機時間中に 5 分間の Prompt Cache TTL が崩壊します**。マルチショットの `generate_video` バッチや `run_agent` の完了を 5〜8 分待つだけでプレフィックスキャッシュが失効し、次のステータス確認で `38,413` トークン（5 サーバー構成なら `99,331` トークン）に対して再びキャッシュ書き込み課金が発生します。

### レイヤー 2：単一ライターロックのポーリングとグラフ射影の雪だるま現象

`libtv` の実行時アーキテクチャは、次の 3 つのループを通じてレイヤー 2 の `tools/call` 履歴膨張を加速させます。

1. **単一ライターロックと永続タスクポーリング**：`run_agent` はヘッドレスで動作しキャンバス上の単一ライターロックを保持するため、呼び出し側は `get_agent_status`、`task_status`、`get_web_operation_status`（`cop_` 書き込みレシートと永続タスク ID の照合）を繰り返しポーリングする必要があります。毎回のポーリング応答 JSON がそのまま履歴へ積み上がります。
2. **全キャンバス射影ダンプ**：`read_project` や `get_project_snapshot` を呼び出すと、全ノードグラフ、有向エッジ一覧、グループレイアウト、リビジョンハッシュ、永続化されたメディア URL が一括返却されます。グラフ変更後にスナップショットを再取得するたび、数キロバイトの重複ノード JSON が残りの全ターンで再送されます。
3. **契約照会と納品バンドル**：`create_node` 前に必須となる `search_models` + `get_model`（`inputContract` 探索）、最大 12 テンプレート候補を返す `ask_followup_questions`、最大 100 アイテム・`1 MiB` UTF-8 テキスト上限の `prepare_project_delivery` が、セッション中盤で大きな構造化レスポンスを蓄積させます。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 転送方式と実行環境 | 実測・公開されている効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1 (`tools/list`) | マネージド API / `mcp_toolset`（ローカルプロキシ不要） | 初回トークンを **約 85%** 削減（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | ローカルプロキシ設定不要でサーバー側の Prompt Cache 境界を維持 | Anthropic API と Claude Code 専用（Cursor、Codex CLI、Antigravity 非対応）。レイヤー 2 のキャンバス/ポーリング応答は縮小されない |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | レイヤー 1 + 任意でレイヤー 2 (`--shrinkfit`) | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | スキーマを **70%–97%** 削減。`--shrinkfit` で `>20,000` 文字を圧縮 | リモートの Streamable HTTP/SSE + OAuth 接続に対応し、復元可能な `--shrinkfit` を搭載 | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインのセッション課金・キャッシュ崩壊診断機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ | `stdio`、`streamable-http`、`sse`（Go デーモン + Web UI） | BM25 による高い初回削減。Cursor 40 ツール / OpenAI 128 ツール上限を回避 | Cursor の 40 ツール上限を回避（`libtv` 単体でも **70** ツール存在）。TPA 隔離と SARIF スキャン | デーモン + Web UI + 隔離承認フローは個人クリエイターには運用負荷が重い。レイヤー 2 の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1（ワークスペース分離） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 手動のワークスペース分割粒度に依存 | 絵コンテ・AIGC 用とコーディング用を分離できる Web GUI | Docker/Node.js + DB 構成が重い。有効ワークスペース内では `libtv` の **70** ツール（`38,413` tok）が全量ロードされる。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **レイヤー 2** (`tools/call`) | `stdio` 専用（Python `terse-mcp`） | GitHub API 応答 **59.1%** 削減、冗長 JSON **40%–80%+** 削減、MCP 結果コスト **22.6%** 削減 | `__terse_dict__` + `__terse_table__` の可逆シリアライズで反復的な `get_project_snapshot` / `search_models` 配列を圧縮 | **レイヤー 1 の `tools/list` は折り畳まない**（レイヤー 1 ツールと併用しない限り `38,413` tok/ターンがそのまま残る） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（著者開発）* | レイヤー 1 + `16KB` 上限 + 監査 | `stdio` 専用（純 Python `>=3.11` 標準ライブラリ、依存関係 0） | LibTV（`70` ツール）で **99.0%** 削減（`38,413 → 387`）。5 サーバー環境で **99.6%** 削減（`99,331 → 387`） | 外部依存ゼロかつ AST 監査でネットワーク通信ゼロ。`<0.2ms` BM25 折り畳み + `token-autopsy` キャッシュ解析 | **`stdio` 専用**（リモート HTTP/SSE へブリッジなしで接続する場合は `mcp-compressor` や `mcpproxy-go` が必要）。Python `>=3.11` 必須。可逆 Terse エンコードではなく `16KB` ハード切り捨て |

*Cursor の 40 ツール上限に関する補足：* `libtv` 単体で **70 ツール**を公開しているため、他サーバーと並べて直接マウントするとクライアント側のツール数上限（Cursor の 40 ツール制限など）を簡単に超過します。折り畳みプロキシ（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`）でラップすることで、公開ツール数を 2〜5 個のメタツールへ抑えられます。

---

## 60 秒セルフ監査とシナリオ別選定ガイド

### LibTV とマルチサーバーの負荷をオフライン計測する

```bash
# 1. サーバー別の tools/list 負荷と最重スキーマを確認
uvx hardfence mcp-audit

# 2. 動画生成中の 5 分間キャッシュ TTL 崩壊とスナップショット肥大化のどちらが大きいかを診断
uvx hardfence autopsy --days 7

# 3. .mcp.json 内のローカル stdio サーバーを 387 tok/ターンへ折り畳む
uvx hardfence mcp-diet enable --config .mcp.json
```

### 選定ガイド

- **LibTV にリモートの Streamable HTTP / SSE / OAuth 経由で接続している場合**：**Atlassian Labs `mcp-compressor`** または **`mcpproxy-go`** を選択します（現在の `hardfence` は `stdio` 転送のみ対応）。
- **純粋な Claude Code / Anthropic API ワークフローの場合**：`libtv` に `defer_loading: true` を設定してローカルプロキシを増やさずに運用します。
- **長い絵コンテ作業で `get_project_snapshot` や `search_models` の JSON 配列を頻繁に扱う場合**：レイヤー 1 折り畳みプロキシの下に **`Terse`** を重ね、ノードグラフ配列を可逆圧縮します。
- **Cursor / Claude Code / Codex でローカル `stdio` クリエイティブ構成（LibTV + DaVinci Resolve + EditRoom）を動かす場合**：外部依存ゼロの **`hardfence`** を使い、常駐 193 ツールを `99,331` から `387` トークン/ターン（`-99.6%`）へ集約します。

---

## よくある質問（FAQ）

### 1. なぜ静的スキーマ最小化では `libtv` を 38,413 から 23,787 トークン（-38.1%）までしか減らせないのですか？
`libtv` は自然言語の説明文だけでなく、JSON Schema の `$defs`（`FollowupFieldInput`、`ExportClip`、`SubtitleCue`）、`oneOf` 判別子（`apply_timeline_edit`）、列挙リスト、`sha256` リビジョン正規表現の中にドメイン規則を構造化して記述しているためです。静的最小化では構造化されたスキーマ定義が残るため `38,413` 生トークンから `23,787` 最小化後トークンへの削減にとどまり、`-99.0%` の削減を達成するには BM25 遅延折り畳み（`387` トークン/ターン）が必要になります。

### 2. `libtv` を `mcp_discover` + `mcp_invoke` に折り畳むと、`expectedRevision` や `$defs` の検証が壊れませんか？
いいえ。エージェントが `mcp_discover` で `"export video"` や `"update canvas node"` を検索すると、`mcp-diet` は全 70 ツールを毎ターン読み込む代わりに、一致した上位ツールについてのみ完全なスキーマ（ネストされた `$defs` と `idempotencyKey` 正規表現を含む）を返却します。

### 3. `get_agent_status` を数回呼ぶだけでもマルチショット LibTV セッションのトークンが急増するのはなぜですか？
2 つの要因が重なります。`run_agent` や `generate_video` の描画待ちが 5 分を超えると上流の Prompt Cache が失効し、`38,413` スキーマトークン（5 サーバー環境では `99,331`）の再課金が発生します。同時に、`read_project` / `get_project_snapshot` やステータスポーリングの応答 JSON が後続の全ターンで再送信され続けます。

### 4. `read_project` や `prepare_project_delivery` の返却が `hardfence` の `16KB` 上限を超えた場合はどうなりますか？
`hardfence mcp-diet` は `16KB`（`16,384 B`）で決定論的に出力を切り捨て、キャンバス全体ではなく `read_node` で単一ノードを参照するなど範囲を絞るためのページネーションヒントを付与します。`16KB` を超えるキャンバス全体の JSON を可逆圧縮で丸ごと保持したい場合は、レイヤー 1 折り畳みツールと **Terse** または Atlassian `mcp-compressor --shrinkfit` を組み合わせてください。

---

## 関連ベンチマークとナビゲーション

- **フラッグシップ総合表**：[50 MCP ツール トークン実測ベンチマーク総覧](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[動画・クリエイティブ系 MCP トークンベンチマーク](../roundups/video-mcp-token-benchmark.md)
- **同カテゴリのクリエイティブ・AIGC ツール**：[ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **言語切り替え・一覧**：[English](../../en/tools/libtv.md) | [簡体字中国語](../../zh-CN/tools/libtv.md) | [日本語ベンチマーク一覧](../index.md)
