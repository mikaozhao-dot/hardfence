# 剪映 / CapCut MCP（`jianying-mcp`）トークン消費ベンチマーク：20ツール、docstring辞書トラップ、94.2%折り畳み

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/jianying-capcut.md) | [簡体字中国語](../../zh-CN/tools/jianying-capcut.md) | [日本語ベンチマーク一覧](../index.md) | [50 MCP ツール総合ベンチマーク](../roundups/50-mcp-token-benchmark.md) | [動画・クリエイティブ横並び比較](../roundups/video-mcp-token-benchmark.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)、GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。本ベンチマークではすべての競合ソリューションについて実際の強み・トレードオフ・リポジトリ URL を公平に評価しており、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 要件、Web UI やリモート HTTP/OAuth プロキシ非対応、可逆 JSON 再エンコードではなく `16KB` でのハード切り捨てを行う点）も明記しています。すべてのローカル実測値は `uvx hardfence mcp-audit` によりオフラインで再現できます。

中国語圏のショート動画自動化において、**剪映 / CapCut MCP**（[`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)）は自然言語スクリプトとローカルの剪映ドラフト JSON 生成を橋渡しする代表的な実装です。公開リポジトリのソースコードに対する決定論的 Python AST 抽出により、**実装・登録されている 20 ツールが 1 ターンあたり 6,718 生トークンを消費している**（ツールあたり平均 **336 トークン**）ことが確認されました。

この `6,718` トークンという数字の背後には、典型的な FastMCP のアンチパターンが隠れています。`add_text_segment` 単体で **1,434 トークン**（サーバー全体の `21.3%`）を消費していますが、その原因は JSON Schema パラメータを型なしの `object` ブロックにしたまま、中国語 docstring 内に 30 個ものネストされた辞書キーを自然言語で埋め込んでいる点にあります。docstring を `2,347` トークン（`-65.1%`）まで強引に最小化するとパラメータの正確性が失われますが、オンデマンドのスキーマ検索（`mcp_discover`）を用いれば、必要なときだけ完全仕様を返却しつつ初回負荷を **387 tok/ターン（-94.2%）** へ削減できます。

---

## 計測出典と主要実測メトリクス

| メトリクス | 実測値 | 補足 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出**（`public_repo_extracted`） | FastMCP `@mcp.tool()` 定義の決定論的 AST 抽出 |
| **根拠リファレンス** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)（commit `f312beac6091c9580e85edb4094878916b7b983d`、`jianyingdraft/tool/*.py`） | 計算式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **公開ツール数** | **20** | 6 モジュール（`draft`、`track`、`video`、`text`、`audio`、`utility`）に分散 |
| **生スキーマコスト（レイヤー 1）** | **6,718 tok/ターン** | マルチバイト UTF-8 の中国語 docstring がバイト重み付けトークン数を押し上げ |
| **ツールあたり平均トークン数** | **336 トークン** | `add_text_segment`（1,434）と `add_video_segment`（937）が平均を引き上げ |
| **最小化後スキーマコスト** | **2,347 tok/ターン**（`-65.1%`） | **単体利用は危険**：記述内に埋め込まれたネスト辞書契約が消滅 |
| **折り畳み後コスト（`hardfence mcp-diet`）** | **387 tok/ターン**（`-94.2%`） | `mcp_discover` + `mcp_invoke` が必要なときだけ完全スキーマを返却 |
| **肥大化診断タグ** | `Verbose prose`、`Deep schemas` | 平均説明長 `518.3` 文字（20 中 18 ツールが複数段落）、最大スキーマ深度 `4` |

> **実装スコープの事実確認：** commit `f312beac6091c9580e85edb4094878916b7b983d` 時点の `jianyingdraft/server.py` と `jianyingdraft/tool/*.py` を直接検査したところ、**実装済みツールは厳密に 20 個**であり、**ステッカー関連ツールはゼロ**でした。上流の `README.md` には `add_text_bubble` と `add_text_effect` の記載がありますが、`jianyingdraft/tool/text_tool.py` にはどちらの関数も存在せず、サーバーにも登録されていません。

---

## アーキテクチャ内訳：検証済み 20 ツールと最小化の罠

`jianyingdraft/tool/*.py` にまたがる 6 ファイルは、順次組み立て型のドラフト生成 API を実装しています。

- **`draft_tool.py`（3）**：`rules`、`create_draft`、`export_draft`
- **`track_tool.py`（1）**：`create_track`
- **`video_tool.py`（8）**：`add_video_segment`、`add_video_animation`、`add_video_transition`、`add_video_keyframe`、`add_video_filter`、`add_video_background_filling`、`add_video_mask`、`add_video_effect`
- **`text_tool.py`（2）**：`add_text_segment`、`add_text_animation`
- **`audio_tool.py`（4）**：`add_audio_segment`、`add_audio_effect`、`add_audio_fade`、`add_audio_keyframe`
- **`utility_tool.py`（2）**：`find_effects_by_type`、`parse_media_info`

### `jianying-mcp` で最も重いツール Top 5

| 順位 | ツール名 | 生トークン | 最小化後 | 削減率 | スキーマと docstring の肥大化メカニズム |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1,434** | **182** | -87.3% | `2,984` 文字の中国語 docstring に 4 つの Python 辞書デフォルト値（`style` 12 キー、`clip_settings` 7 キー、`border`/`stroke_style` 3 キー、`background` 8 キー = **計 30 個のネストキー**）+ 4 つの `Examples:` を埋め込み。スキーマ上は 4 辞書とも単なる `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79.3% | `1,815` 文字の docstring に `target_start_end` と `source_start_end` の重複規則、`clip_settings` 辞書、`ToolResponse` 形式、4 つの `Examples:` を記載 |
| 3 | `add_video_keyframe` | **522** | **102** | -80.5% | `975` 文字の docstring に 11 種類の `property_name` 選択肢（`position_x/y`、`rotation`、`scale_x/y`、`uniform_scale`、`alpha`、`saturation`、`contrast`、`brightness`、`volume`）と排他規則を列挙する一方、スキーマ上の `property_name` は単なる `string` |
| 4 | `add_audio_segment` | **463** | **174** | -62.4% | `599` 文字の docstring で `target_start_end`、`source_start_end`、`speed`、`volume`、`change_pitch` を解説 |
| 5 | `add_video_mask` | **439** | **197** | -55.1% | `469` 文字の docstring + 10 個のパラメータ（`video_segment_id`、`mask_type`、`center_x/y`、`size`、`rotation`、`feather`、`invert`、`rect_width`、`round_corner`） |

### なぜ静的最小化で `jianying-mcp` が壊れるのか
1. **`Dict[str, Any]` docstring トラップ（`add_text_segment`: `1,434 → 182`）**：`font`、`style`、`clip_settings`、`border`、`background` が `Optional[Dict[str, Any]]` で定義されているため、FastMCP はネストされたプロパティ定義を一切持たない `{"anyOf": [{"type": "object"}, {"type": "null"}]}` を出力します。30 個のキー（`style.max_line_width`、`clip_settings.transform_y`、`background.round_radius`、RGB `[0,1]` 対 `#RRGGBB`）はすべて `2,984` 文字の docstring の中だけに存在します。説明文を切り詰めると `-87.3%` のトークンが削れる代わりにスタイル指定が壊れます。
2. **深度 4 の `anyOf` ネスト**：`add_audio_effect`（`334 → 126`）や `add_video_effect`（`208 → 111`）は `Optional[List[Optional[float]]]` を使っており、深度 4 の JSON Schema（`anyOf → array → items → anyOf[number, null]`）へ展開されます。

遅延 BM25 折り畳みなら双方をきれいに解決できます。`hardfence mcp-diet` は全 20 ツールを **387 tok/ターン（-94.2%）** に保ちつつ、テキスト配置を行うときだけ `mcp_discover("text segment")` 経由で **切り詰めなしの完全な `add_text_segment` docstring** を返却します。

---

## 2 レイヤーコスト分析：ID 連結と無制限カタログの罠

### レイヤー 1：マルチサーバー構成と UTF-8 密度
`jianying-mcp` 単体では `6,718` 生トークン（中国語 UTF-8 記述の約 3 バイト/文字特性により平均 `336` tok/ツール）ですが、たとえば 5 サーバーのワークステーション基準（**193 ツール = `99,331` → `387` tok/ターン、`-99.6%`**：`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471）や `comfy-mcp`（**39 ツール ≈ 19,341 tok/ターン**）と並べて構成すると、未折り畳みのスキーマは 1 ターン目の肥大化と 5 分間 Prompt Cache TTL 失効を引き起こしやすくなります。

### レイヤー 2：`tools/call` ペイロードの雪だるま現象と `limit=None` の罠
ドラフト組み立てはターンを跨いで直列に連鎖します：`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`。各ステップで `ToolResponse` JSON（`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`）が履歴へ追記されます。さらに危険なのは **`find_effects_by_type(limit=None)`**（`381 → 117`）で、15 カテゴリ（`VIDEO_SCENE`、`TransitionType`、`Font`、`TextIntro`、`filter_type` など）をカバーしながら既定値が `limit=None`（*「None は全件返却を意味する」*）であるため、巨大なカタログを一括返却してしまう恐れがあります。また `add_text_animation` も不一致時に `suggestions: all_suggestions` の全配列を返します。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 対象レイヤーと転送方式 | 実測・報告されている削減効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1（`managed-api`、`mcp_toolset`） | 初回コスト **約 85%** 削減（Anthropic Engineering） | ローカルプロキシ不要。Prompt Cache 境界を維持し必要に応じて辞書解説を展開 | Anthropic API と Claude Code 専用（Cursor/Codex/Antigravity 非対応）。索引化のため定義自体は送信。レイヤー 2 上限なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | レイヤー 1（`stdio`、`streamable-http`、`sse` + OAuth） | 初回 **70%–97%** 削減。任意で `--shrinkfit`（2 万文字超） | Rust コア（`Apache-2.0`）+ Python/TS バインディング。HTTP/SSE/OAuth と復元可能な `--shrinkfit` | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインのセッション課金・キャッシュ崩壊診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ（`stdio`、`streamable-http`、`sse`） | BM25 top-K による高い削減（40/128 ツール上限を回避） | Go バイナリ + Web UI。TPA 隔離と SARIF スキャン | ソロのドラフト作成にはデーモン管理と承認フローが重い。レイヤー 2 の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1 分離（`stdio`、`streamable-http`、`sse`） | ワークスペース分割粒度に依存 | Docker/Node.js 製 Web GUI でワークスペース分離とツール単位トグルを提供 | Docker + DB が必要。有効ワークスペース内での自動ターン毎 BM25 折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | レイヤー 2（`stdio`、Python） | GitHub ペイロード **59.1%** 削減、JSON **40%–80%+** 削減、MCP 結果コスト **22.6%** 削減 | 可逆構造化シリアライズ（`__terse_dict__`、`__terse_table__`）。レイヤー 1 折り畳みの下に重ねられる | **レイヤー 1 の `tools/list` 折り畳みなし**。初回フォーマット説明コストがあり、初回削減にはレイヤー 1 ツールが別途必要 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（著者開発）* | レイヤー 1 + `16KB` 上限 + 監査（`stdio`、Python `>=3.11`） | 剪映 MCP で **94.2%** 削減（`6,718 → 387`）。5 サーバー **99.6%** 削減（`99,331 → 387`） | 純 Python 標準ライブラリ（依存 0、AST 監査で通信 0）。`<0.2ms` BM25 折り畳み、`16KB` 上限で `limit=None` 暴発を防止、オフライン診断 | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）。Python `>=3.11` 要件。可逆 Terse 圧縮ではなく `16KB`（`16,384 B`）ハード切り捨て |

---

## シナリオ別選定マトリクスと 60 秒 CLI 監査

| シナリオ | 最適な選択 | 選定理由 |
| :--- | :--- | :--- |
| **Claude Code のみ**、中間プロセスなし | **Anthropic Tool Search (`defer_loading`)** | 辞書解説を完全展開しつつネイティブに初回約 85% 削減 |
| **Cursor / Codex / Claude Code でのローカル剪映ドラフト作成** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | `6,718 → 387`（`-94.2%`）へ削減し、`mcp_discover` で `style` 辞書解説を保持しつつ `limit=None` ダンプを `16KB` で防止 |
| **`jianying-mcp` とリモート HTTP/OAuth MCP の併用** | **Atlassian Labs `mcp-compressor`** | Streamable HTTP、SSE、OAuth、`--shrinkfit` に対応 |
| **信頼性不明のサードパーティ製クリエイティブ MCP** | **`mcpproxy-go`** | BM25 遅延読み込みに加え TPA 隔離と SARIF 検査を実施 |
| **切り捨てなしで `find_effects_by_type` 全一覧を閲覧** | **レイヤー 1 折り畳み + `Terse`** | スキーマを折り畳みつつエフェクト JSON 配列を可逆圧縮 |

以下の 3 つのオフラインコマンド（外部通信ゼロ）を実行し、`find_effects_by_type` には明示的な `keyword` と `limit` を渡す運用を推奨します。

```bash
# 1. ローカル MCP のコールドスタート消費量を計測
uvx hardfence mcp-audit

# 2. 過去 7 日間のキャッシュ崩壊と巨大返却を特定
uvx hardfence autopsy --days 7

# 3. .mcp.json 内の stdio サーバーを 387 tok/ターンへ折り畳む
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## よくある質問（FAQ）

### 1. `hey-jian-wei/jianying-mcp` にはステッカーツールや `add_text_bubble` / `add_text_effect` が含まれますか？
含まれません。commit `f312beac6091c9580e85edb4094878916b7b983d` における `jianyingdraft/server.py` と `jianyingdraft/tool/*.py` の監査では、**実装済みツールは 20 個**、**ステッカーツールはゼロ**でした。`README.md` には `add_text_bubble` と `add_text_effect` が記載されていますが、どちらも `text_tool.py` に実装されていません。

### 2. なぜ `jianying-mcp` に積極的な静的 docstring 最小化だけを使ってはいけないのですか？
`add_text_segment`（`1,434` 生トークン）は `style`、`clip_settings`、`border`、`background` を型なしの `Optional[Dict[str, Any]]` として定義しており、30 個のネストキーをすべて自然言語で解説しています。静的に切り詰める（`→ 182`）とこれらの契約が消滅するため、普段は **94.2%**（`6,718 → 387`）を削減しつつ必要なときだけ完全な辞書ドキュメントを返す `mcp_discover` が有効です。

### 3. `jianying-mcp` でレイヤー 2 の応答肥大化を引き起こす要因は何ですか？
`create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` と連なる直列 ID 連携で毎ステップ `ToolResponse` JSON が履歴に積み上がる点と、`find_effects_by_type` の既定値 `limit=None`（*「None は全件返却を意味する」*）による大規模カタログダンプのリスクです。

### 4. 20 ツールしかない `jianying-mcp` でなぜ `Deep schemas` が診断されるのですか？
FastMCP が `Optional[List[Optional[float]]]`（`add_video_effect.params`、`add_audio_effect.params`）を深度 4 の JSON Schema（`anyOf → array → items → anyOf[number, null]`）へ展開するためです。

### 5. `jianying-mcp` の数値はローカル実測ですか、それとも公開リポジトリからの抽出ですか？
**公開リポジトリスキーマ抽出**（`public_repo_extracted`）と明示しており、`hey-jian-wei/jianying-mcp`（commit `f312beac6091c9580e85edb4094878916b7b983d`）から、ローカル計測の 5 サーバー基準（`193` ツール = `99,331 → 387` tok/ターン）と同一の `schema_minifier.py` 計算式を用いて決定論的に抽出しています。

---

## 関連ベンチマーク
- [50 MCP ツール トークン消費マスターベンチマーク](../roundups/50-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークンベンチマーク総括](../roundups/video-mcp-token-benchmark.md)
- [EditRoom MCP トークンベンチマーク](../tools/editroom.md)
- [Adobe Premiere Pro MCP トークンベンチマーク](../tools/premiere-pro.md)
- [DaVinci Resolve MCP トークンベンチマーク](../tools/davinci-resolve.md)
- [English](../../en/tools/jianying-capcut.md) | [簡体字中国語](../../zh-CN/tools/jianying-capcut.md) | [日本語ベンチマーク一覧](../index.md)
