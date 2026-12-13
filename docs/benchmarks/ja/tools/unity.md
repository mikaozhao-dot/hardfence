[English](../../en/tools/unity.md) | [簡体字中国語](../../zh-CN/tools/unity.md) | [日本語ベンチマーク一覧](../index.md)

# Unity MCP（`CoplayDev/unity-mcp`）トークン消費詳細ベンチマーク：50個のメガツール、446箇所の `anyOf` ラッパー、および第2層シーンの罠

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。客観性と実用性を担保するため、以下では6つのトークン削減ソリューションすべての技術的な強みと制約（`hardfence` 自身の制約である `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` ハードトランケーションを含む）を公平に評価しています。また、ローカル環境におけるすべての計測値は `uvx hardfence mcp-audit` によりオフラインで再現検証できます。

Claude Code、Cursor、Codex CLI、Antigravity などの AI コーディングエージェントを MCP 経由で Unity エディターに接続すると、シーンの検査、URP/HDRP ボリュームの調整、物理演算の配線、UI Toolkit レイアウトの構築、さらには Blender アセットとの連携まで自動化できるようになります。しかし、[`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) を導入した開発チームはすぐに直感に反する現象に直面します。**多数の操作を50個のツールに集約しているにもかかわらず、通常の静的スキーマ縮小では初回ターンのサイズをほとんど削減できない**のです。

ソースコードから抽出したスキーマを検証すると、**50個のアクション振り分け型メガツール**は1ターンあたり **32,856 raw tokens**（1ツール平均 **657 トークン**）を消費しており、コントラクト保持型のスキーマ圧縮（`minify_tool_schema()`）を適用しても **22,309 トークン（残存率 `67.9%`）** が残ります。なぜこれほど削減しにくいのかを理解するには、Pydantic/FastMCP が Nullable パラメータをどのようにシリアライズしているか、そして `batch_execute`、`mcpforunity://` URI、実行時キャプチャがセッションの消費量にどう影響するかを解剖する必要があります。

---

## 計測範囲とデータソース境界

| 評価項目 | 検証済み数値 / 出典 |
| :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出**（`public_repo_extracted`） |
| **根拠リファレンス（`evidence_ref`）** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp)（`beta` ブランチ、commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`、`Server/src/services/tools/*.py`） |
| **公開ツール数（`tool_count`）** | **50 ツール** |
| **生スキーマ消費量 / ターン（`raw_tokens`）** | **32,856 トークン/ターン**（ツールあたり平均 **657 トークン**） |
| **圧縮後スキーマ（`minified_tokens`）** | **22,309 トークン**（元の **`67.9%`** が残存、削減率 `-32.1%`） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 トークン/ターン**（生スキーマ比 **`-98.8%`**） |
| **肥大化診断タグ（`bloat_tags`）** | `Verbose prose`（冗長な説明文）、`Deep schemas`（深いネスト構造）、`Redundant enums`（冗長な列挙型） |
| **トークン統一算出式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **データ出処の境界について**：本記事の `unity` に関する数値は、対象リポジトリの固定コミット（`Server/src/services/tools/*.py`）から完全な JSON Schema を直接抽出して決定論的に算出した**公開リポジトリスキーマ抽出**値であり、インストール済みアプリに対するローカルプローブ計測とは区別されます。

実際の制作ワークステーションでは、Unity が単独で動作することは稀です。当社の常駐5サーバー構成ベンチマーク（`davinci-resolve`：37ツール / `39,780` tok、`libtv`：70ツール / `38,413` tok、`chrome-devtools`：33ツール / `9,165` tok、`editroom`：44ツール / `8,502` tok、`gbrain`：9ツール / `3,471` tok）では、**193個の常駐ツールだけで毎ターン 99,331 トークン**を消費しています（`hardfence mcp-diet` 適用後は **387 トークン/ターン、`-99.6%`**）。ここに `comfy-mcp`（**39 ツール ≈ 19,341 トークン/ターン**、v0.10.0 ライブプローブでは `17,510` tok）と Unity の `32,856` トークンが重なると、最初のプロンプトを送る前からコンテキストウィンドウの大半が埋まってしまいます。

---

## 第1層（Layer 1）の構造解剖：50個の「メガツール」に集約しても 32,856 トークンを消費する理由

`CoplayDev/unity-mcp` は、ツール数が200以上に膨れ上がるのを防ぐため、サブシステムごとの多数の操作を単一ツールの `action` 列挙型（enum）とオプショナル引数にまとめる **Action ディスパッチ型メガツール** アーキテクチャを採用しています（`manage_physics`、`manage_ui`、`manage_graphics`、`manage_camera`、`manage_gameobject`、`manage_prefabs`、`manage_probuilder`、`manage_sprite`、`blender_bridge` など）。しかし上位の重量級ツールを精査すると、この集約は「ツール数の肥大化」を「パラメータユニオン密度の肥大化」へ置き換えたに過ぎないことが分かります。

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 残存率 | 構造的肥大化の要因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2,332** | **2,162** | `92.7%` | 53個のプロパティ、**52箇所の `anyOf[..., null]`** ラッパー、21項目の `action` enum、冒頭説明は501文字と比較的簡潔 |
| 2 | `manage_ui` | **2,081** | **1,246** | `59.9%` | 30個のプロパティ、**29箇所の `anyOf`**、14項目の `action` enum、1,469文字の UI Toolkit docstring |
| 3 | `manage_graphics` | **1,928** | **1,549** | `80.3%` | 42個のプロパティ、**41箇所の `anyOf`**（URP/HDRP ボリューム、スカイボックス、ベイク、統計を網羅） |
| 4 | `manage_camera` | **1,721** | **903** | `52.5%` | 19個のプロパティ、**18箇所の `anyOf`**、2,200文字の Cinemachine およびマルチビュースクリーンショット解説 |
| 5 | `blender_bridge` | **1,592** | **880** | `55.3%` | 20個のプロパティ、**19箇所の `anyOf`**、10項目の `action` enum、2,145文字の Blender ソケット連携手順 |

最も顕著な例が第1位の `manage_physics` です。冒頭の説明文はもともと長くなく、スキーマ圧縮で冗長な文章を取り除いても **2,162 トークン（元の `92.7%` が残存、削減はわずか 7.3%）** しか減りません。50ツール全体のスキーマには合計 **446箇所の `anyOf` ユニオン型ラッパー**が含まれており、`manage_physics`（52）、`manage_graphics`（41）、`manage_ui`（29）、`manage_gameobject`（28）、`blender_bridge`（19）、`manage_camera`（18）だけで約200箇所を占めています。

この原因は、FastMCP / Pydantic が Python の `Optional[T]` をすべて `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}` としてシリアライズする仕様にあります。契約を壊さない圧縮ツールはプロパティ名、型ユニオン、enum 値、深さ2のヒントを保持せざるを得ないため、**22,309 トークン（`67.9%`）** の骨格は削れません。したがって Unity MCP では静的な文言圧縮ではなく、**オンデマンド検索による折り畳み（`387` トークン、`-98.8%`）** によって使わないメガツールを Turn 1 のコンテキストから外すことが不可欠です。なお、`blender_bridge`（`1,592` raw tokens）はローカルソケット（ポート 9876）経由で BlenderMCP と連携し、GLB/FBX エクスポートや比較スクリーンショットを行う設計となっており、両者を併用する場合は [Blender MCP ベンチマーク](../tools/blender.md) もあわせて参照してください。

---

## 第2層（Layer 2）のコスト機構：組み込みの軽減策と残存する罠

設計面で評価すべき点として、`CoplayDev/unity-mcp` はプロトコル内に3つの優れた第2層（`tools/call`）負荷軽減策をあらかじめ組み込んでいます。

1. **`batch_execute`（`324` raw tokens）**：複数オブジェクトの生成やコンポーネント付与を1回の `commands[]` 呼び出しにまとめ（`parallel`、`fail_fast`、`max_parallelism` 対応）、個別呼び出しと比較して往復回数と履歴リプレイコストを **10〜100倍** 削減します。
2. **`find_gameobjects` のページング ID 返却（`353` raw tokens）**：全コンポーネントツリーを一度に返さず、`page_size=50` と `cursor` を用いて軽量なインスタンス ID のみを返します。
3. **`mcpforunity://` リソース URI と深度上限**：詳細な検査を `mcpforunity://editor/state`、`mcpforunity://path/Assets/...`、`mcpforunity://scene/gameobject/{id}`、`.../components`、`.../component/{name}` へ分離し、`manage_scene` にも `max_nodes`、`max_depth`、`max_children_per_node`、`page_size` を備えています。

それでも実運用では、次の4つの **第2層レスポンスの罠** がセッションのトークン消費を急増させます。

- **`manage_camera` のマルチビュー撮影**：`include_image=true` で `batch='surround'`（6方向）や `'orbit'` グリッド撮影を実行すると、複数の base64 画像が会話履歴に蓄積します。
- **`manage_ui` の `render_ui` と `get_visual_tree`**：UI Toolkit の完全なビジュアルツリーや base64 PNG 画像を頻繁に取得すると、毎ターンのリプレイ負荷が跳ね上がります。
- **上限未指定の `manage_scene(action='get_hierarchy')`**：大規模プロジェクトで `max_depth` や `max_nodes` を緩めると、1回の呼び出しで数万文字のネスト JSON が返ります。
- **`manage_profiler` のメモリ・フレームスナップショット**：プロファイラの反復的なキー配列は構造圧縮または厳格な上限設定と相性が良い領域です。

---

## 6つの主要な MCP トークン削減ソリューションの公平な比較

単一のツールで Turn 1 のスキーマ重量と第2層ペイロード肥大化の両方をすべてのクライアントで完全に解消できるわけではありません。実在する6つの検証可能なアプローチを比較します。

| ソリューション | 主な対象レイヤー | 対応クライアントとトランスポート | 削減効果・メカニズム | 正直なトレードオフと前提条件 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層（`tools/list`） | Anthropic API と Claude Code のみ | サーバー側正規表現 / BM25 による `defer_loading: true` で初期コスト約 **~85%** 削減 | Anthropic エコシステム専用で Cursor / Codex / Antigravity には持ち込めない；第2層レスポンス圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`、Apache-2.0） | 第1層 + オプション上限 | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`、OAuth） | `get_tool_schema` + `invoke_tool` で初期 **70%〜97%** 削減；`--shrinkfit`（>20k文字）対応 | コンパイル済み Rust/PyO3/napi-rs ネイティブバイナリに依存；オフラインのキャッシュ崩壊診断（autopsy）機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第1層 + セキュリティ | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`） | BM25 遅延検索 + Tool Poisoning Attack（TPA）隔離および SARIF スキャン | Go デーモン＋内蔵 Web UI＋承認フローは個人開発の Unity 環境にはやや重い；第2層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 第1層（ワークスペース隔離） | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`） | Web GUI で Unity ツールを専用 Workspace に分離し、他領域の不要ツールを排除 | Docker / Node.js と DB が必要；アクティブな Unity Workspace 内のターンごと自動折り畳みなし；上流でメンテナンス遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`、MIT） | **第2層（`tools/call`）** | 任意の `stdio` クライアント（多段接続可） | 可逆構造化 JSON 圧縮 **40%〜80%+**（`__terse_dict__` / `__terse_table__`；GitHub API で `59.1%`） | **第1層スキーマを一切折り畳まない**——単独利用では Unity の 32,856 トークンがそのまま残る |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`、MIT、`v1.1.3`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | **`32,856 → 387` tok/ターン（`-98.8%`）**、`<0.2ms` BM25 + `16KB` ガードレール + オフライン監査 | **現在はローカル `stdio` 専用**（Web UI、リモート HTTP/OAuth 非対応）；**Python >=3.11** 必須；超過時は Terse 型の可逆圧縮ではなく `16KB` ハードトランケーション |

### Unity 開発チーム向けの設計上の使い分け

- **Cursor、Claude Code、Codex CLI、Antigravity を併用するローカル `stdio` 環境**：`mcp-compressor` または `hardfence`（`mcp-diet`）により、Unity の `32,856` トークンを軽量な検索・実行マイクロカーネルへ圧縮できます（`hardfence` では Python `>=3.11` 標準ライブラリのみで依存ゼロ・`387` トークン/ターン）。
- **リモート HTTP/SSE・OAuth や TPA セキュリティ隔離が必須の場合**：**Atlassian `mcp-compressor`**（Streamable HTTP + OAuth）または **`mcpproxy-go`**（Go デーモン + TPA 隔離）を選択してください。
- **深いシーン階層やプロファイラ JSON を扱う場合**：第1層折り畳みプロキシの下流に **Terse** を連結すると `40%〜80%+` の可逆圧縮が得られます。一方、`hardfence` は `16KB`（`16,384 B`）の切り詰め上限とページネーションヒントでコンテキスト爆発を防ぎます。

---

## 60秒ローカル自己監査と選定マトリクス

既存の設定ファイルを変更せず、ローカル端末で読み取り専用の監査コマンドを実行できます（ネットワーク通信ゼロ）。

```bash
# 1. Unity および接続中の全 stdio MCP サーバーの Turn 1 スキーマ負荷を計測する
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション履歴からキャッシュ崩壊と巨大出力の比率を特定する
uvx hardfence autopsy --days 7
```

| Unity ワークフローのシナリオ | 推奨構成 |
| :--- | :--- |
| Claude Code / Anthropic API のみを利用し、ローカルプロキシを置きたくない | **Anthropic ネイティブ `defer_loading: true`**（Cursor 等と併用するなら **`hardfence mcp-diet`**） |
| Cursor / Claude Code / Codex / Antigravity を混在させるローカル `stdio` スタック | **`hardfence`**（`387` tok/ターン + `16KB` ガードレール + `token-autopsy`）または **`mcp-compressor`** |
| リモート HTTP/SSE ゲートウェイや未検証のコミュニティ製 MCP を併用するチーム | **`Atlassian mcp-compressor`**（HTTP/OAuth）または **`mcpproxy-go`**（TPA 隔離） |
| `manage_scene` / `manage_profiler` の巨大な階層 JSON を欠損なく読み取るセッション | **第1層折り畳みプロキシ + `Terse`**（可逆第2層圧縮）+ `batch_execute` + `mcpforunity://` URI |

---

## よくある質問（FAQ）

### 1. なぜ `CoplayDev/unity-mcp` は50個のツールに統合したのに、圧縮後も 22,309 トークン残るのですか？
50個のメガツール内部に **446箇所の `anyOf[..., null]`** ラッパーと大量の enum パラメータが詰め込まれているためです（`manage_physics` 単体でも53プロパティ・52箇所の `anyOf` を持ちます）。説明文の圧縮では型の骨格を残すため `32.1%` しか削減できず、BM25 によるオンデマンド折り畳み（`387` トークン/ターン、`-98.8%`）が最も効果的です。

### 2. Unity MCP を折り畳むと `batch_execute` や `mcpforunity://` URI が使えなくなりませんか？
いいえ、問題なく動作します。モデルが `mcp_discover` で `batch_execute` や `find_gameobjects` を取得した後、`mcp_invoke` が同じ JSON パラメータをそのまま透過転送します。また、`mcpforunity://scene/gameobject/{id}` などのリソース URI も全50スキーマを事前ロードせずに利用できます。

### 3. Unity MCP では `Terse` と `hardfence` をどのように使い分けるべきですか？
Turn 1 における **32,856 トークン** の第1層負担を消すには `hardfence mcp-diet`（または `mcp-compressor` / `defer_loading`）を用いて `387` トークン/ターンへ削減します。一方、`manage_profiler` や `manage_scene` の数万バイトに及ぶ JSON ツリーを `16KB` で切らずに全要素読みたい場合は、下流に **Terse** を直列接続するのが最適です。

### 4. Unity MCP は Unreal Engine MCP と比べてどの程度トークンを消費しますか？
`CoplayDev/unity-mcp` の初期スキーマ（**32,856** トークン / 50ツール）は、`flopperam/unreal-engine-mcp`（**11,588** トークン / 43ツール）の約 **2.8倍** の重さがあり、圧縮後の残存率も Unity（`67.9%`）のほうが Unreal（`53.4%`）より高くなります。詳細は [Unreal Engine MCP ベンチマーク](../tools/unreal-engine.md) をご覧ください。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークン横並び比較](../roundups/video-mcp-token-benchmark.md)
- [Unreal Engine MCP トークンベンチマーク](../tools/unreal-engine.md)
- [Blender MCP トークンベンチマーク](../tools/blender.md)
- [Figma MCP トークンベンチマーク](../tools/figma.md)
- [日本語ベンチマーク一覧](../index.md)
