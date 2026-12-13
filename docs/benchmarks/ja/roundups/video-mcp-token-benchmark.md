[English](../../en/roundups/video-mcp-token-benchmark.md) | [簡体字中国語](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# 動画・3D・クリエイティブ制作MCPトークン消費ベンチマーク（12サーバー）：686ツール・233,353トークン/ターンの実態と6つの削減ツール比較

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：本記事の筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。映像編集・3Dエンジン・AI制作エンジニアリングチームの実際の選定に役立つよう、Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、Terse を含むすべての比較対象について、検証済みの強み、一次リポジトリまたは公式ドキュメントへのリンク、適用境界を公平に掲載しています。`hardfence` 自身の制約（現時点ではローカル `stdio` トランスポート専用、Web UI なし、リモート HTTP/OAuth プロキシ非対応、Python `>=3.11` 必須、`16KB` の応答ハード切り捨てでありロスレスJSON再エンコードは行わない点）についても同様に率直に開示しています。また、本記事のローカル実測値はすべて `uvx hardfence mcp-audit` により完全オフライン環境で再現可能です。

Model Context Protocol（MCP）を通じて、Claude Code、Cursor、Codex CLI、Antigravity などのAIエージェントをノンリニア編集ソフト（NLE）、モーショングラフィックス・コンポジター、3Dシーングラフ、あるいはノードベースのAI生成パイプラインへ直結すると、クリエイティブ制作の自動化は劇的に変わります。ExtendScript スニペットや Python コンソールのコマンドを手動でコピペする代わりに、AIエージェントが単一ループ内でタイムラインを検査し、クリップをコンフォームし、DaVinci Resolve のカラーノードを調整し、ComfyUI ワークフローを実行し、Blender・Unity・Unreal のシーンを操作して書き出しまで完結できるようになります。

ところが API 利用明細を確認した瞬間、多くのチームが同じ壁にぶつかります。**5つの常駐 MCP サーバーを起動した実機 macOS 動画制作ワークステーションでは、ユーザーが `"hi"` と1語入力する前の第1ターン目から、毎回 99,331 入力トークンが消費されます。** さらにローカルの ComfyUI ブリッジ（`comfy-mcp`、`39` ツール ≈ `19,341` トークン/ターン）を加えると、コールドスタートの基準値は **118,672 トークン（>118,000 トークン/ターン）** まで跳ね上がります。[50種MCPツール完全ベンチマーク総覧](./50-mcp-token-benchmark.md) で監査した **動画・クリエイティブ系 MCP サーバー全12製品** に範囲を広げると、上流ツール総数は **686個**、1ターンあたりの生スキーマ消費量は **233,353 トークン**（JSON ミニファイ後でも **123,668 トークン**）に達します。

---

## データソースと計測境界

本まとめ記事のトークン指標はすべて、`hardfence` の決定論的推定式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で算出しています。監査対象となった12の動画・クリエイティブ MCP サーバーのデータソース内訳は以下のとおりです。

- **実機ワークステーション実測（`local_measured` — 9サーバー）**：ローカルのライブ `stdio` プローブ（`mcp_probe.probe_server`）または Antigravity ワークステーションの MCP スキーマキャッシュから直接取得した数値です（ローカルファイルシステムのパス接頭辞は匿名化しています）。
- **公開リポジトリスキーマ抽出（`public_repo_extracted` — 3サーバー）**：[`unity`](../tools/unity.md)、[`unreal-engine`](../tools/unreal-engine.md)、[`jianying-capcut`](../tools/jianying-capcut.md) の3製品については、固定された上流 GitHub コミットからツール定義を直接抽出しています。

---

## 実機ワークステーション基準：常駐5サーバー（99,331 → 387 トークン/ターン）

実際の映像制作現場では、NLE ブリッジ単体ではなく、生成型絵コンテキャンバス、タイムライン補助ツール、公開チェック用のブラウザ操作、そしてプロジェクト知識ベースを同時に常駐させるケースが一般的です。

| MCPサーバー | データソース | 制作パイプライン上の役割 | ツール数 | 生トークン / ターン | 平均 / ツール | ミニファイ後 | 折りたたみ後（`387`） |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 実機ワークステーション実測 | NLEタイムライン、カラーページ、メディアプール、書き出し | 37 | 39,780 | 1,075 | 3,411 | 387 (-99.0%) |
| [`libtv`](../tools/libtv.md) | 実機ワークステーション実測 | 生成動画・画像キャンバス＆絵コンテ制作 | 70 | 38,413 | 549 | 23,787 | 387 (-99.0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | 実機ワークステーション実測 | ブラウザ検証・公開管理画面の確認 | 33 | 9,165 | 278 | 6,073 | 387 (-95.8%) |
| [`editroom`](../tools/editroom.md) | 実機ワークステーション実測 | タイムラインのカット組み立て・字幕・音声補助 | 44 | 8,502 | 193 | 6,792 | 387 (-95.4%) |
| [`gbrain`](../tools/gbrain.md) | 実機ワークステーション実測 | プロジェクト知識ベース・台本メモリ検索 | 9 | 3,471 | 386 | 3,095 | 387 (-88.9%) |
| **5サーバー常駐合計** | **実機ワークステーション実測** | **標準的な本番制作スタック** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** |
| *(追加オプション)* [`comfy-mcp`](../tools/comfy-mcp.md) | 実機ワークステーション実測 | ローカル ComfyUI ノードワークフロー実行 | +39 | ≈ +19,341 | 496 | +3,909 | 387 に統合 |
| **6サーバー拡張合計（6-server expanded）** | **実機ワークステーション実測** | **フルローカル NLE + ノード生成スタック** | **232** | **118,672 (>118k)** | **512** | **47,067** | **387 (-99.7%)** |

*（[`comfy-mcp`](../tools/comfy-mcp.md) の計測注記：正準ベースラインは `39` ツール ≈ `19,341` トークン/ターンです。ローカル環境の `comfy_mcp` v0.10.0 に対するライブ `stdio` プローブでは `39` ツール = `17,510` 生トークンが計測されています。）*

---

## 動画・クリエイティブMCP 12サーバー完全ベンチマーク表

5サーバーの実機基準から、映像・NLE・3D・ゲームエンジン・デザイン領域の **全12サーバー** へと調査対象を広げると、合計 **686ツール**・**233,353 生トークン/ターン** となります。

| 順位 | サーバー（`slug`） | データソース | ツール数 | 生トークン | 平均 / ツール | ミニファイ後 | 折りたたみ後 | 削減率 | 最重ツール（生トークン / ミニファイ後）＆モード注記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | 実機実測 | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | `timeline` (6,142 / 96); `resolve_control` (3,342 / 88); `media_analysis` (3,036 / 94) |
| 2 | [`libtv`](../tools/libtv.md) | 実機実測 | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | `ask_followup_questions` (2,049 / 1,466); `export_video` (1,994 / 1,306); `update_node` (1,740 / 693) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | 実機実測 | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | `build_brand_spot_from_mogrt_and_assets` (1,272 / 873); `assemble_product_spot` (1,140 / 732). *`PREMIERE_MCP_TOOLSET=full`（283ツール）vs デフォルト5ツール検索モード（839生tok）* |
| 4 | [`unity`](../tools/unity.md) | 公開リポジトリ抽出 | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | `manage_physics` (2,332 / 2,162); `manage_ui` (2,081 / 1,246); `manage_graphics` (1,928 / 1,549) |
| 5 | [`after-effects`](../tools/after-effects.md) | 実機実測 | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | `animate-to-audio` (1,634 / 1,108); `animate-from-data` (1,592 / 1,114); `populate-template` (1,355 / 582). *`a-y-ibrahim/after-effects-mcp@1.13.0`（57ツール）を計測；`Dakkshin/after-effects-mcp` は13ツールを公開* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | 実機実測 | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | `search_templates` (867 / 153); `nodes` (770 / 259); `set_workflow_slot` (719 / 213). *正準 19,341 tok（ローカル v0.10.0 ライブプローブ 17,510 tok）* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | 公開リポジトリ抽出 | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | `set_blueprint_variable_properties` (1,888 / 522); `add_node` (1,277 / 201); `set_node_property` (1,209 / 304) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | 実機実測 | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | `edit` (4,798 / 4,596); `inspect` (587 / 442); `gen` (386 / 114) |
| 9 | [`editroom`](../tools/editroom.md) | 実機実測 | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | `set_transform` (1,109 / 862); `set_effects` (727 / 251); `export` (520 / 408) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | 公開リポジトリ抽出 | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | `add_text_segment` (1,434 / 182); `add_video_segment` (937 / 194); `add_video_keyframe` (522 / 102) |
| 11 | [`blender`](../tools/blender.md) | 実機実測 | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | `get_python_api_docs` (806 / 80); `search_manual_docs` (481 / 113); `search_api_docs` (480 / 114) |
| 12 | [`figma`](../tools/figma.md) | 実機実測 | 2 | 1,141 | 570 | 541 | 387 | 66.1% | `download_figma_images` (803 / 365); `get_figma_data` (338 / 176) |
| **—** | **合計（12サーバー）** | **9 実機実測 / 3 リポジトリ抽出** | **686** | **233,353** | **340** | **123,668** | **387 / プロキシ** | **—** | **上位3サーバー（`davinci-resolve`、`libtv`、`premiere-pro`）だけで 116,235 tok（49.8%）** |

### クリエイティブ系MCPデータから見える4つの設計パターン

1. **ツール数が少なくても巨大なモノリシックツールが潜む**：[`final-cut-pro`](../tools/final-cut-pro.md) は公開ツール数こそ15個ですが、単一ツール `edit` だけで **4,798 トークン**（サーバー全体予算の `52.3%`）を消費します。同様に [`davinci-resolve`](../tools/davinci-resolve.md)（`37` ツール、`39,780` tok/ターン）の `timeline` ツールは **6,142 トークン** に達し、全50ベンチマーク中最重の単一ツール定義となっています（冗長な SMPTE 安全注意書きやサブコマンド解説をミニファイすると `96` トークンまで縮みます）。
2. **全量ツールセットと検索ファサードの乖離**：[`premiere-pro`](../tools/premiere-pro.md)（`hetpatel-11/Adobe_Premiere_Pro_MCP`）は `PREMIERE_MCP_TOOLSET=full` モードで **283ツール（38,042 トークン）** まで膨れ上がり、Cursor の40ツール上限の7倍を超えますが、デフォルトの検索ファサードモードでは5つのメタツール（`839` トークン）に抑えられています。[`after-effects`](../tools/after-effects.md) でも機能網羅型の npm パッケージ `after-effects-mcp@1.13.0`（`57` ツール、`22,250` トークン）と軽量な13ツール版の `Dakkshin/after-effects-mcp` へと分岐しています。
3. **ゲームエンジン連携はエディタのインスペクタを丸ごと JSON 化する**：[`unity`](../tools/unity.md)（`32,856` トークン）や [`unreal-engine`](../tools/unreal-engine.md)（`11,588` トークン）は、物理演算・UI・グラフィックス・カメラ・Blueprint プロパティのスキーマを網羅するため、説明文を削るミニファイを施しても削減しきれません（`unity` はミニファイ後も `22,309` トークンが残ります）。
4. **軽量な連携ブリッジも複数同時接続すれば統合折りたたみが必要**：[`figma`](../tools/figma.md)（`2` ツール、`1,141` トークン）や [`blender`](../tools/blender.md)（`26` ツール、`5,551` トークン）は単体では控えめですが、Resolve + LibTV + EditRoom + Blender + Figma を一括接続すると、単一の遅延検索マイクロカーネルで折りたたまない限り第1ターンの初期負荷は `93,000+` トークンに達します。

---

## 動画・クリエイティブMCPのトークン消費が膨張する2層構造

### 第1層：初期スキーマ税とキャッシュ崩壊の崖

標準の MCP クライアントは `tools/list` 配列全体をシステムプレフィックスへ注入します。多くのチームは **Prompt Caching（プレフィックスキャッシュ）** でこのコストが無効化できると考えますが、映像制作や3Dワークフローはキャッシュが連続的に失効しやすい条件が揃っています。

- **書き出しやレンダリング待機による5分 TTL 失効**：DaVinci Resolve の ProRes 書き出し待ち、カラースコープ確認、ComfyUI サンプラー実行、Blender Cycles レンダリングで6分間手を離すだけで5分キャッシュ TTL が切れ、次の1行プロンプトで **99,331 トークンのキャッシュ書き込み課金** が再発生します。
- **並列サブエージェントとホスト再起動**：レビュー用サブエージェントを起動したり、無応答になった NLE ブリッジを再接続したりするたびに、上流ツール定義全体に対してコールドスタート料金が課されます。
- **アテンション希薄化とクライアント上限**：`premiere-pro`（`283` ツール）や `libtv`（`70` ツール）を直接マウントすると Cursor の40ツール上限を超過し、使わないアニメーションや物理パラメータがモデルの手順選択精度を鈍らせます。

### 第2層：実行時レスポンスの雪だるま式増大（`tools/call`）

編集作業が始まると、**第2層** のコストが積み上がります。動画タイムラインや3Dシーングラフは深くネストされたオブジェクト配列です。
- タイムライン取得ツールを呼ぶと、数百個のクリップ構造体（ソースパス、フレームオフセット、トラック番号、トランジションメタデータ）が返ります。
- After Effects のコンポジション検査では、レイヤー階層、変換マトリクス、エクスプレッション、キーフレーム配列が一括ダンプされます。
- Unity/Unreal のシーン階層や ComfyUI ノードグラフを取得すると、数十キロバイトもの反復 JSON キーが会話履歴へ追加され、コンテキスト圧縮が発動するまで **以降のあらゆるターンで繰り返し再送信・課金** されます。

---

## 6つのMCPトークン削減ツール比較

| ソリューション | 主な対象層 | 対応クライアント | 検証済み削減効果 | ランタイム＆セットアップ | 正直なトレードオフ・制約 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search（`defer_loading`）](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Claude API ＆ Claude Code 専用 | 初期トークン約 **85%** 削減（[Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)） | 組み込み機能（`defer_loading: true`）、追加プロセス0（プロプライエタリ） | Claude API と Claude Code にロックイン。Cursor・Codex CLI・Antigravity では利用不可。第2層のレスポンス圧縮はなし。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ + 任意 `--shrinkfit` | あらゆる MCP クライアント（`stdio`、`streamable-http`、`sse`、OAuth） | 初期スキーマ **70%〜97%** 削減 | コンパイル済み Rust コア + Python（`mcp-compressor==0.40.3`）/ TS バインディング（Apache-2.0） | ネイティブ Rust/PyO3/napi-rs バイナリに依存。オフラインの非MCPセッション課金監査やキャッシュ崩壊フォレンジックはなし。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | あらゆる MCP クライアント（`stdio`、HTTP/SSE） | BM25 による高い初期削減効果。40/128上限を回避 | コンパイル済み Go デーモン + Web UI + macOS メニューバーアプリ（MIT） | 個人のクリエイティブワークステーションではデーモン管理や TPA 隔離承認の手間が重め。第2層のロスレス JSON 圧縮はなし。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：ワークスペース分離 | あらゆる MCP クライアント（`stdio`、HTTP/SSE） | 手動のワークスペース分割粒度に依存 | Docker Compose + Node.js + DB + Web GUI（MIT） | アクティブな `"Video Production"` ワークスペース内のツールは遅延検索を組み合わせない限り全量ロードされる。上流 README にメンテナンス遅延の注記あり。 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | あらゆる `stdio` MCP クライアント | GitHub ペイロード **59.1%** 削減、冗長 JSON **40%〜80%+** 削減、MCP 結果コスト **22.6%** 削減（セッション全体では 0.71%） | Python `terse-mcp==0.52.2` 透過プロキシ（ロスレス `__terse_dict__` + `__terse_table__`）（MIT） | `tools/list` スキーマを折りたたまないため、単体では `99,331` トークンの初期負荷がそのまま残る。初回フォーマット案内オーバーヘッドあり、第1層ツールとの併用が必須。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *（筆者開発）* | 第1層 + `16KB` 上限 + 監査 | あらゆる `stdio` MCP クライアント | 5サーバー基準で **99.6%** 削減（`99,331 → 387`）、93ツールデモで **98.62%** 削減 | `mcp-diet`（`mcp_discover` + `mcp_invoke` = `387` tok/ターン）+ `token-autopsy`；純 Python `>=3.11` 標準ライブラリ、外部依存0、AST 検証済み完全非通信（MIT；PyPI `hardfence v1.1.3`） | 現時点では `stdio` 専用（Web UI なし、リモート HTTP/OAuth プロキシ非対応）。Python `>=3.11` 必須。ロスレス JSON 再エンコードではなく `16KB`（`16,384 B`）ハード切り捨てを採用。 |

公式ドキュメント参照：[Anthropic Tool Search ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` ドキュメント](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` ドキュメント](https://docs.mcpproxy.app/) · [MetaMCP ドキュメント](https://docs.metamcp.com) · [Terse リポジトリ](https://github.com/inth3shadows/terse) · [`hardfence` リポジトリ](https://github.com/mikaozhao-dot/hardfence)

---

## 60秒CLI監査プレイブックと選定マトリクス

設定を書き換える前に、まずは外部通信ゼロのオフラインコマンドでクリエイティブワークステーションの実測消費量を確認してください（DaVinci、PR、AE、Blender などのホストアプリ連携 MCP を監査する際は、対象ソフトを起動した状態で実行してください）。

```bash
# 1. NLE / 3D / AIGC 各サーバーのリアルタイム初期スキーマ負荷をオフライン監査
uvx hardfence mcp-audit

# 2. 過去7日間のセッション消費要因（キャッシュ崩壊 vs 第2層タイムラインダンプ）を分析
uvx hardfence autopsy --days 7
```

実務上の導入判断ライン：
- **単一サーバー `>5,000 tok/ターン`**：本ランキング上位11製品（`davinci-resolve`、`libtv`、`premiere-pro`、`unity`、`after-effects`、`comfy-mcp`、`unreal-engine`、`final-cut-pro`、`editroom`、`jianying-capcut`、`blender`）がすべて該当します。毎ターン必ず全ツールを使うのでない限り、折りたたみ対象にすべきです。
- **常駐合計 `>15,000 tok/ターン`**：即座に統合折りたたみプロキシ配下へ集約し、同時にソフト側が提供する検索モード（例：`premiere-pro` のデフォルト5ツールモード）も活用してください。

- **Claude Code / Anthropic Messages API のみを使う場合**：追加プロセス不要の **Anthropic Tool Search（`defer_loading: true`）** が最適です。
- **複数 IDE からリモートの Streamable HTTP / OAuth 制作サーバーへ接続する場合**：**Atlassian Labs `mcp-compressor`** がリモートプロトコルと `--shrinkfit` の両方をカバーします。
- **未検証のコミュニティ製 3D・編集 MCP を多数導入し、TPA 隔離が必要な場合**：BM25 検索と Tool Poisoning Attack（TPA）隔離を備えた **`mcpproxy-go`** を選んでください。
- **Web 管理画面で「動画編集」と「バックエンド開発」のワークスペースを明確に分けたい場合**：**MetaMCP** が有効です（ただし同一制作ワークスペース内では別途折りたたみと併用してください）。
- **長尺編集でクリップ・キーフレーム・シーン配列が `16KB〜50KB` 規模になり、切り捨てずにロスレス圧縮したい場合**：第1層折りたたみツールの下段に **Terse** を連結してください。
- **ローカル `stdio` 制作環境（`davinci-resolve`、`libtv`、`comfy-mcp`、`editroom`、`premiere-pro`、`blender`）を外部依存ゼロで `99,331 → 387` トークン/ターンへ圧縮し、キャッシュ崩壊も診断したい場合**：**`hardfence`（`mcp-diet` + `token-autopsy`）** が最もシンプルに機能します。

---

## よくある質問（FAQ）

### 1. なぜ DaVinci Resolve、Premiere Pro、After Effects の MCP はこれほど多くのトークンを消費するのですか？
動画・3D系サーバーは `37〜283` 個もの幅広い API を公開しており、SMPTE タイムコード、トラック番号、LUT/CDL カラーパラメータ、キーフレーム、レンダーコーデックなどを扱うため JSON Schema のネストが深くなりがちです。[`davinci-resolve`](../tools/davinci-resolve.md)（`37` ツール、`39,780` tok/ターン；`timeline` 単体 `6,142` トークン）や [`final-cut-pro`](../tools/final-cut-pro.md) の `edit`（`4,798` トークン）のようなモノリシックツールは、第1ターンから数千トークンの安全注意書きと Enum 値をロードします。

### 2. `premiere-pro` は README に5ツールと記載されているのに、なぜ283ツールとして計測されているのですか？
`hetpatel-11/Adobe_Premiere_Pro_MCP` には2つのモードが用意されています。デフォルトの検索ファサードモードでは `5` つのメタツール（`839` 生トークン）のみを公開し、`PREMIERE_MCP_TOOLSET=full` を指定すると **283個の具象ツール（`38,042` トークン）** がすべて展開されます。`.mcp.json` でどちらの環境変数が渡されているかを必ず確認してください。

### 3. Prompt Caching を有効にすれば、99,331 トークンのワークステーション固定費は消えますか？
いいえ。Resolve の書き出し、ComfyUI のサンプリング、Cycles のレンダリングを6分間待つだけで標準の5分間キャッシュ TTL が切れるため、次のプロンプトで再びフルのキャッシュ書き込み課金が発生します。並列サブエージェント起動やホストアプリ再起動時にも同じコールドスタートペナルティを受けます。

### 4. 動画系 MCP で `hardfence mcp-diet` と `Terse` を併用できますか？
はい、第2層対策が必要な場面では有効な組み合わせです。`mcp-diet` が第1層のスキーマ肥大化（`99,331 → 387` トークン/ターン）を解消して暴走レスポンスを `16KB`（`16,384 B`）でページネーション案内付き切り捨てする一方、`Terse` は `tools/call` ペイロード内の反復的な JSON オブジェクト配列をロスレスで `40%〜80%+` 圧縮します。

### 5. 全12サーバーの個別ベンチマーク詳細や50サーバー全体のデータはどこで確認できますか？
上表の各ツールリンク（[`davinci-resolve`](../tools/davinci-resolve.md)、[`libtv`](../tools/libtv.md)、[`premiere-pro`](../tools/premiere-pro.md)、[`unity`](../tools/unity.md)、[`comfy-mcp`](../tools/comfy-mcp.md) など）から単体レポートへ進めます。全体像は [50種MCPツールのトークン消費ベンチマーク総覧](./50-mcp-token-benchmark.md) および [日本語ベンチマーク一覧](../index.md) をご覧ください。

---

## ナビゲーション＆関連リンク

- **総覧・他領域レポート**：[50種MCPツール実測総覧](./50-mcp-token-benchmark.md) · [日本語ベンチマーク一覧](../index.md) · [ブラウザ・開発・クラウド基盤 MCP 横断評価](./dev-cloud-mcp-token-benchmark.md) · [データベース・オフィス/SaaS MCP 横断評価](./data-office-mcp-token-benchmark.md)
- **言語切り替え**：[English](../../en/roundups/video-mcp-token-benchmark.md) · [簡体字中国語](../../zh-CN/roundups/video-mcp-token-benchmark.md)
- **比較ソリューション一次リンク**：[Anthropic Tool Search ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究報告](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian `mcp-compressor` ドキュメント](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` ドキュメント](https://docs.mcpproxy.app/) · [MetaMCP ドキュメント](https://docs.metamcp.com) · [Terse リポジトリ](https://github.com/inth3shadows/terse) · [`hardfence` リポジトリ](https://github.com/mikaozhao-dot/hardfence)
