# EditRoom MCP トークン実測ベンチマーク：44ツール、フラットなワイドパラメータ膨張、95.4%折り畳み

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/editroom.md) | [簡体字中国語](../../zh-CN/tools/editroom.md) | [日本語ベンチマーク一覧](../index.md) | [50 MCP ツール総合ベンチマーク](../roundups/50-mcp-token-benchmark.md) | [動画・クリエイティブ横並び比較](../roundups/video-mcp-token-benchmark.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)、GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。本ベンチマークではすべての競合ソリューションについて実際の強み・トレードオフ・リポジトリ URL を公平に評価しており、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 要件、Web UI やリモート HTTP/OAuth プロキシ非対応、可逆 JSON 再エンコードではなく `16KB` でのハード切り捨てを行う点）も明記しています。すべてのローカル実測値は `uvx hardfence mcp-audit` によりオフラインで再現できます。

一見すると、**EditRoom MCP** は DaVinci Resolve MCP のような巨大なポストプロダクション連携ブリッジに比べて驚くほど軽量に見えます。ツールの説明文は平均わずか 167 文字であり、ワークステーション上の定義にも `$schema`、`title`、`outputSchema`、`annotations` といったメタデータノイズが含まれていません。しかし EditRoom をローカルで実測してみると、**44 ツールで 1 ターンあたり 8,502 トークンを消費しており**、静的スキーマ最小化を適用しても **20.1%（`6,792` トークン）** しか削減できません。

記述がこれほど簡潔な NLE サーバーでなぜ静的最小化が効かないのでしょうか。それは EditRoom が編集機能を 44 個の専用エンドポイントへ分割し、横に広いフラットなパラメータリスト（`set_transform` 単体でも 24 プロパティ）を持たせているうえ、日常制作ではより重いクリエイティブ系サーバーと並行して常駐するためです。この構造とレイヤー 2 のタイムライン・フレームグリッド返却を理解すれば、フラットな NLE スキーマにおいて説明文削除よりも遅延 BM25 折り畳みが優れている理由が明確になります。

---

## 計測出典と主要実測メトリクス

| メトリクス | 実測値 | 補足 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測**（`local_measured`） | ローカルワークステーションの MCP 定義から直接計測 |
| **根拠リファレンス** | Antigravity ワークステーションの MCP キャッシュ（`~/.gemini/antigravity/mcp/editroom/*.json`、44 ツール定義） | 計算式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **公開ツール数** | **44** | メディアライブラリ、タイムライン、変形/エフェクト/カラー/字幕、書き出し |
| **生スキーマコスト（レイヤー 1）** | **8,502 tok/ターン** | 毎ターンのシステムプレフィックスに注入 |
| **ツールあたり平均トークン数** | **193 トークン** | 単体平均は中程度だが、44 ツールへの分散で肥大化 |
| **最小化後スキーマコスト** | **6,792 tok/ターン**（`-20.1%`） | 静的最小化ではわずか 1,710 トークンしか削減不可 |
| **折り畳み後コスト（`hardfence mcp-diet`）** | **387 tok/ターン**（`-95.4%`） | 固定の `mcp_discover` + `mcp_invoke` マイクロカーネル |
| **肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Tool sprawl` | 広いパラメータ面と 44 ツールへの分散が主因 |

### マルチサーバーワークステーション環境（常駐 5 サーバー基準）

EditRoom は単独で動くことはほとんどありません。日常的な macOS 動画制作ワークステーションでは、以下の常駐 5 サーバー構成の一部として稼働します。

| MCP サーバー | スタック内の役割 | ツール数 | 生トークン / ターン | ツールあたり平均 |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | DaVinci Resolve のタイムライン、Color、Media Pool、Deliver | 37 | 39,780 | 1,075 |
| `libtv` | 生成系絵コンテ、ノードキャンバス、非同期動画・画像 | 70 | 38,413 | 549 |
| `chrome-devtools` | ブラウザ検査、DOM/CSS デバッグ、公開操作 | 33 | 9,165 | 278 |
| **`editroom`** | **高速 NLE 組み立て、字幕、音声、書き出し** | **44** | **8,502** | **193** |
| `gbrain` | プロジェクト知識ベースとスクリプト記憶の永続管理 | 9 | 3,471 | 386 |
| **常駐 5 サーバー合計** | **標準的な日常ワークステーション基準** | **193** | **99,331** | **515** |
| **折り畳み後（`hardfence mcp-diet`）** | **全 5 サーバーを統合する 2 ツール・マイクロカーネル** | **2** | **387** | **-99.6%** |

さらにローカルの `comfy-mcp`（固定基準 **39 ツール ≈ 19,341 tok/ターン**、ローカル `comfy_mcp` v0.10.0 実測は `17,510` 生トークン）を追加すると、6 サーバーのクリエイティブスタックは 1 ターン目の開始前に **232 ツール**、**118,672 tok/ターン（>118,000）** に到達します。

---

## アーキテクチャ内訳：44 ツールと最小化が 20.1% に留まる理由

EditRoom は 44 ツールを 4 つの機能グループに分けて公開しています。

1. **メディアライブラリ・検索・AI 検査（8）**：`import_media`、`download_media`、`list_media`、`analyze_media`、`look_at_media`、`note_media`、`search_media`、`get_transcript`
2. **タイムラインとクリップ操作（13）**：`add_clip`、`add_solid`、`add_title`、`add_track`、`delete_clips`、`detach_audio`、`duplicate_clip`、`freeze_frame`、`move_clip`、`reverse_clip`、`split_clip`、`trim_clip`、`auto_edit`
3. **変形・エフェクト・カラー・音声・字幕（12）**：`list_looks`、`set_audio`、`set_captions`、`set_effects`、`set_grade`、`set_solid_color`、`set_speed`、`set_speed_ramp`、`set_title_style`、`set_transform`、`set_transition`、`set_track`
4. **プロジェクト・シーケンス・マーカー・再生・書き出し（11）**：`get_project`、`save_project`、`history`、`set_sequence`、`set_in_out`、`set_marker`、`delete_markers`、`playback`、`get_frame`、`export`、`export_status`

55 以上の操作を `{action, params}` マルチプレクサに集約して 21,000 文字超のマニュアルを説明文へ埋め込む `davinci-resolve` とは異なり、EditRoom は各操作に専用エンドポイントとフラットな引数を割り当てています。そのため削除できる Pydantic メタデータ（`title`、`outputSchema`、`annotations`）が存在せず、横に広いパラメータ骨格（`set_transform` は 24 プロパティ、`set_title_style` は 16 プロパティ、`export` は 12 プロパティ、`set_grade` は 12 プロパティ）はスキーマを壊さずに縮めることができません。

### EditRoom MCP で最も重いツール Top 5

| 順位 | ツール名 | 生トークン | 最小化後 | 削減率 | スキーマおよびパラメータ構造 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1,109** | **862** | -22.3% | **24 個のフラットなプロパティ**（`clip_id`、`focus_x/y`、`from_focus_x/y`、`reset`、`scale`、`x/x_from/x_move/x_seconds/x_smooth/x_start`、`y/y_from/y_move/y_seconds/y_smooth/y_start`、`zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`）+ 3 つの列挙型（`["in","in_out","out","off"]`） |
| 2 | `set_effects` | **727** | **251** | -65.5% | **6 個のプロパティ**（`clip_id` + 5 つの型なし `object` ブロック：`green_screen`、`hue_saturation`、`levels`、`mask`、`voice_isolation`）。サブキーと範囲は自然言語記述（`desc_len=931`）に依存 |
| 3 | `export` | **520** | **408** | -21.5% | **12 個のプロパティ**（`codec`、`format`、`height`、`include_audio`、`loudness`、`name`、`quality`、`range_only`、`reframe_x/y`、`shape`、`wait`）+ 4 列挙型 + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38.0% | **7 個のプロパティ**（`clip_ids`、`edit`、`hidden`、`highlight`、`position`、`remove`、`size`）。`edit` は `{at, text}` オブジェクト配列（スキーマ深度 `3`） |
| 5 | `set_title_style` | **488** | **465** | -4.7% | **16 個のプロパティ**（`bold`、`clip_id`、`color`、`font`、`outline*`、`shadow*`、`size`、`text`、`x`、`y`）、`desc_len=58` の純粋なパラメータ骨格 |

`set_effects` の罠に注意してください。最小化で `727 → 251` トークンへ減るのは、ネストされたキー仕様（`green_screen.threshold`、`levels.midtones`、`mask.corners`、`voice_isolation.amount`）を記した説明文を削り落とし、型のない空の `object` スタブだけを残すためです。遅延探索（`mcp_discover`）であれば 44 ツールすべてを **387 トークン（`-95.4%`）** に折り畳んだまま、必要なときだけ非切り詰めの `set_effects` や `set_transform` スキーマを返却できます。

---

## 2 レイヤーコスト分析：レイヤー 1 のキャッシュ崖 vs レイヤー 2 のメディアペイロード

### レイヤー 1：初回 `tools/list` 課税とキャッシュ崩壊の力学

単体では EditRoom の `8,502` トークン/ターンは中程度ですが、5 サーバー構成の中では `99,331` トークンの初回ベースラインを押し上げる要因となります。さらに `export(wait=true)` は最大約 4 分ブロックすることがあり、`analyze_media`、`get_transcript`、`voice_isolation` は Mac のバックグラウンドで処理を実行します。レビューや書き出し待ちで **5 分**を超えると Prompt Caching のプレフィックスが失効し、次の 1 行のトリム指示で全プレフィックスへのキャッシュ書き込み課金が再発生します。

### レイヤー 2：EditRoom における `tools/call` ペイロードの雪だるま現象

編集が始まると、次の 5 つの EditRoom ツールが会話履歴を膨張させます。
- **`get_project`**：シーケンス全体、全トラック、**全クリップ**（`id`、`track`、`times`、`source`、`grade`、`sound`、`transition`）を丸ごと返します。マルチトラック編集中に繰り返し確認すると、毎ターン数キロトークンの JSON が再送されます。
- **`get_transcript(words=true)`**：ファイル全体の発話について **すべての単語の開始・終了タイムスタンプ** を出力します。通常は `words=false`（文・ポーズ単位）を保つか、先に `search_media` で絞り込むのが効果的です。
- **`list_media`**：ライブラリ内の全アセット（`id`、`name`、`kind`、`folder`、`length`、`size`、`fps`、`what it shows`、`whether people talk`、保存済み `notes`）を返します。
- **`look_at_media` と `get_frame`**：`look_at_media` は最大 **12 フレーム**のグリッド画像を返し、`get_frame` は再生ヘッド位置の 640px 画像を返すため、マルチモーダル履歴を膨らませます。
- **`set_captions` と `analyze_media`**：字幕配列全体や、スコア付きハイライト・ビート配列を返却します。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 対象レイヤーと転送方式 | 実測・報告されている削減効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1（`managed-api`、`mcp_toolset`） | 初回コスト **約 85%** 削減（Anthropic Engineering） | ローカルプロキシ不要。Prompt Cache 境界を維持し選択精度を向上 | Anthropic API と Claude Code 専用（Cursor/Codex/Antigravity 非対応）。索引化のため定義自体は送信。レイヤー 2 上限なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | レイヤー 1（`stdio`、`streamable-http`、`sse` + OAuth） | 初回 **70%–97%** 削減。任意で `--shrinkfit`（2 万文字超） | Rust コア（`Apache-2.0`）+ Python/TS バインディング。HTTP/SSE/OAuth と復元可能な `--shrinkfit` | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインのセッション課金・キャッシュ崩壊診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ（`stdio`、`streamable-http`、`sse`） | BM25 top-K による高い削減（40/128 ツール上限を回避） | Go バイナリ + Web UI。Tool Poisoning Attack (TPA) 隔離と SARIF スキャン | ソロ編集者にはデーモン管理と隔離承認の手間が重い。レイヤー 2 の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1 分離（`stdio`、`streamable-http`、`sse`） | ワークスペース分割粒度に依存 | Docker/Node.js 製 Web GUI でワークスペース分離とツール単位トグルを提供 | Docker + DB が必要。有効ワークスペース内での自動ターン毎 BM25 折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | レイヤー 2（`stdio`、Python） | GitHub ペイロード **59.1%** 削減、JSON **40%–80%+** 削減、MCP 結果コスト **22.6%** 削減 | 可逆構造化シリアライズ（`__terse_dict__`、`__terse_table__`）。レイヤー 1 折り畳みの下に重ねられる | **レイヤー 1 の `tools/list` 折り畳みなし**。初回フォーマット説明コストがあり、初回削減にはレイヤー 1 ツールが別途必要 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（著者開発）* | レイヤー 1 + `16KB` 上限 + 監査（`stdio`、Python `>=3.11`） | EditRoom（`44` ツール）**95.4%** 削減（`8,502 → 387`）。5 サーバー **99.6%** 削減（`99,331 → 387`） | 純 Python 標準ライブラリ（依存 0、AST 監査で通信 0）。`<0.2ms` BM25 折り畳み、オフライン `mcp-audit` & `token-autopsy` | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）。Python `>=3.11` 要件。可逆 Terse 圧縮ではなく `16KB`（`16,384 B`）ハード切り捨て |

---

## シナリオ別選定マトリクスと 60 秒 CLI 監査

| シナリオ | 最適な選択 | 選定理由 |
| :--- | :--- | :--- |
| **Claude Code / Anthropic API のみ** | **Anthropic Tool Search (`defer_loading`)** | プロキシ不要でネイティブに初回約 85% 削減 |
| **複数クライアント（Cursor + Claude + Codex）、依存ゼロ** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | EditRoom（`44` ツール、`8,502 → 387`、`-95.4%`）と 5 サーバー構成 `99,331 → 387`（`-99.6%`）をオフライン実現 |
| **ローカル EditRoom とリモート HTTP/OAuth MCP を混在** | **Atlassian Labs `mcp-compressor`** | Streamable HTTP、SSE、OAuth、`--shrinkfit` に対応 |
| **信頼性不明のサードパーティ製クリエイティブプラグイン** | **`mcpproxy-go`** | BM25 遅延読み込みに加え TPA 隔離と SARIF 検査を実施 |
| **大量の `get_project` / `get_transcript` JSON 再送が重い** | **レイヤー 1 折り畳み + `Terse`** | スキーマを約 387 トークンへ折り畳みつつレイヤー 2 JSON を 40–80%+ 圧縮 |

以下の 3 つのオフラインコマンド（外部通信ゼロ）を実行してローカル構成を計測し、折り畳みを有効化できます。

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

### 1. なぜ静的最小化では EditRoom MCP を 20.1% しか削減できないのですか？
EditRoom は元からメタデータノイズ（`$schema`、`title`、`outputSchema`、`annotations`）を持たず、説明文も簡潔（平均 `167.1` 文字）だからです。`8,502` トークンの大部分は横に広いフラットなプロパティ面（`set_transform` が 24 プロパティ / 最小化後 `862`、`set_title_style` が 16 プロパティ / `465`）に存在するため、遅延 BM25 折り畳み（`8,502 → 387`、`-95.4%`）によってのみ未使用スキーマを 1 ターン目から取り除けます。

### 2. `hardfence mcp-diet` で折り畳むと `set_effects` のサブパラメータ説明が消えませんか？
いいえ。静的最小化で `set_effects` を `727 → 251` へ縮めると、`green_screen`、`hue_saturation`、`levels`、`mask`、`voice_isolation` の内部キー説明まで削除されてしまいますが、`mcp-diet` の `mcp_discover` はエフェクト編集時に完全な非切り詰めスキーマをオンデマンドで返却します。

### 3. EditRoom で最大のレイヤー 2 トークン急増を引き起こす呼び出しは何ですか？
`get_project`（全クリップ・全トラック配列）、`get_transcript(words=true)`（全単語タイムスタンプ）、`list_media`（全アセットとメモ）、`look_at_media`（最大 12 枚のフレームグリッド）、`get_frame`（640px PNG）です。`words=false` を既定にし、`search_media` で絞り込むことでセッションを軽量に保てます。

### 4. マルチサーバーの動画ワークステーションにおける EditRoom の比重はどの程度ですか？
単体では `8,502` トークン（`44` ツール、平均 `193`）です。`davinci-resolve`（`39,780`）、`libtv`（`38,413`）、`chrome-devtools`（`9,165`）、`gbrain`（`3,471`）と並ぶ常駐 5 サーバーワークステーション基準では合計 **193 ツール = `99,331` tok/ターン**となり、折り畳みにより **387 tok/ターン（-99.6%）** へ削減されます。

### 5. EditRoom で `Terse` と `hardfence mcp-diet` を併用できますか？
はい。`mcp-diet` がレイヤー 1（`tools/list`）を折り畳み、`Terse` が 16KB–50KB 未満のレイヤー 2（`tools/call`）JSON 配列を可逆圧縮するため、初回スキーマ課税とセッション中盤の再送肥大化を同時に抑えられます。

---

## 関連ベンチマーク
- [50 MCP ツール トークン消費マスターベンチマーク](../roundups/50-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークンベンチマーク総括](../roundups/video-mcp-token-benchmark.md)
- [DaVinci Resolve MCP トークンベンチマーク](../tools/davinci-resolve.md)
- [剪映 / CapCut MCP トークンベンチマーク](../tools/jianying-capcut.md)
- [Final Cut Pro MCP トークンベンチマーク](../tools/final-cut-pro.md)
- [English](../../en/tools/editroom.md) | [簡体字中国語](../../zh-CN/tools/editroom.md) | [日本語ベンチマーク一覧](../index.md)
