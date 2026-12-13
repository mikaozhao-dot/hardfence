# Blender MCP（`blender-mcp`）トークン消費ベンチマーク：公式26ツール、RSTドキュメント肥大化、93.0%折り畳み

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/blender.md) | [簡体字中国語](../../zh-CN/tools/blender.md) | [日本語ベンチマーク一覧](../index.md) | [50 MCP ツール総合ベンチマーク](../roundups/50-mcp-token-benchmark.md) | [動画・クリエイティブ横並び比較](../roundups/video-mcp-token-benchmark.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)、GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。本ベンチマークではすべての競合ソリューションについて実際の強み・トレードオフ・リポジトリ URL を公平に評価しており、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 要件、Web UI やリモート HTTP/OAuth プロキシ非対応、可逆 JSON 再エンコードではなく `16KB` でのハード切り捨てを行う点）も明記しています。すべてのローカル実測値は `uvx hardfence mcp-audit` によりオフラインで再現できます。

クリエイティブエンジニアが「Blender MCP」と聞くと、Polyhaven テクスチャや Sketchfab モデルを扱うサードパーティ製マーケットプレイス系プラグインを思い浮かべがちです。しかし **Blender Lab 公式の `blender-mcp`** 拡張機能（`ant.dir.gh.blender.blender-mcp`）を実測すると、それとはまったく異なるエンジニアリング志向の **26 ツール構成**が明らかになり、**1 ターンあたり 5,551 生トークン**（**214 トークン/ツール**）を消費しています。

意外なことに、Blender MCP 最大の初回トークン消費源は 3D ジオメトリのパラメータではありません。**全体の 31.8%（`1,767` トークン）がわずか 3 つの同梱 RST ドキュメント検索ツール**（`get_python_api_docs`、`search_manual_docs`、`search_api_docs`）から発生しており、そこに Pydantic の `title`/`outputSchema`/`annotations` メタデータノイズと、対話用対 CLI の二重ペアが上乗せされています。これら 26 ツールを `hardfence mcp-diet` で折り畳むと、1 ターン目の負荷は **387 tok/ターン（-93.0%）** まで低下します。

---

## 計測出典と主要実測メトリクス

| メトリクス | 実測値 | 補足 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測**（`local_measured`） | `mcp_probe.probe_server` によるライブ `stdio` `tools/list` 実測 |
| **根拠リファレンス** | Claude Desktop 拡張 `ant.dir.gh.blender.blender-mcp`（Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp)、ext `v1.0.1` / pkg `v1.0.0`、`GPL-3.0-or-later`） | 計算式：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **公開ツール数** | **26** | 対話 + `--background` CLI `bpy`、RST 文書、`.blend` 診断、シーン・ビューポート |
| **生スキーマコスト（レイヤー 1）** | **5,551 tok/ターン** | 3 つの RST ドキュメントツールだけで `1,767` トークン（`31.8%`） |
| **ツールあたり平均トークン数** | **214 トークン** | `get_python_api_docs`（806）と FastMCP メタデータが平均を押し上げ |
| **最小化後スキーマコスト** | **1,982 tok/ターン**（`-64.3%`） | `title`、`outputSchema`、`annotations` および長い RST 解説を除去 |
| **折り畳み後コスト（`hardfence mcp-diet`）** | **387 tok/ターン**（`-93.0%`） | 固定の `mcp_discover` + `mcp_invoke` マイクロカーネル |
| **肥大化診断タグ** | `Verbose prose`、`Redundant enums`、`Metadata noise` | `title` 56 個、`outputSchema` 24/26 個、`annotations` 26/26 個、22 項目の `area_ui_type` 列挙型 |

> **エコシステム対象範囲の注記：** 本ベンチマークは **Blender Lab 公式の `blender-mcp`**（`https://projects.blender.org/lab/blender_mcp`）を実測したものであり、検証済み 26 ツールには Polyhaven、Sketchfab、Hyper3D Rodin、Hunyuan3D 連携が **一切含まれていません**。コミュニティ製フォークである `ahujasid/blender-mcp` は異なるスキーマ面でアセットマーケットプレイス機能を提供しており、この公式 26 ツール計測とは区別しています。

---

## アーキテクチャ内訳：26 ツール、CLI 二重ペア、メタデータ肥大化

Blender Lab の `blender-mcp` は 26 ツールを 6 グループに整理しています。

1. **Python 実行（2）**：`execute_blender_code`（`result` 辞書を返す稼働中 Blender アドオン向け `bpy` 実行）と `execute_blender_code_for_cli`（`blender --background <blend_file>`）
2. **同梱 RST ドキュメント（3）**：`get_python_api_docs`、`search_manual_docs`、`search_api_docs`
3. **`.blend` ファイル診断 — 対話用 + `*_for_cli` ペア（10）**：`get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 対応する 5 つの `*_for_cli` ミラー
4. **シーングラフ検査（2）**：`get_objects_summary`、`get_object_detail_summary`
5. **ビューポートスクリーンショット・レイアウト・レンダリング（5）**：`get_screenshot_of_area_as_image`、`get_screenshot_of_window_as_image`、`get_screenshot_of_window_as_json`、`render_thumbnail_to_path`、`render_viewport_to_path`
6. **ワークスペース移動（4）**：`jump_to_tab_by_name`、`jump_to_tab_by_space_type`、`jump_to_view3d_object_by_name`、`jump_to_view3d_object_data_by_name`

### Blender Lab `blender-mcp` で最も重いツール Top 5

| 順位 | ツール名 | 生トークン | 最小化後 | 削減率 | 肥大化の理由 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90.1% | `*` / `X.*` 探索と 6 種の `kind` 返却形態（`exact` 32 KB 上限、`namespace`、`definition`、`partial`、`suggestions`、`missing`）を詳述した `2,459` 文字の docstring + `outputSchema` と `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76.5% | 同梱マニュアル RST に対する空白トークン分割、ストップワード除外、`context`、`index` 拡張を記した `1,065` 文字の docstring + `outputSchema` と `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76.3% | 同梱 Python API RST 向けに `search_manual_docs` と同等の検索仕様を記した `1,074` 文字の docstring + `outputSchema` と `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33.9% | **22 項目の `area_ui_type` 列挙型**（`VIEW_3D` から `PREFERENCES` まで）+ `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71.0% | `bpy`、`result` 辞書、バックグラウンド非対応を記した `345` 文字の docstring + `outputSchema` + `annotations`（`destructiveHint: true`） |

これら 3 つの構造要因——RST 検索ガイド（`1,767` トークン = `31.8%`）、FastMCP メタデータ（`title` キー 56 個、`outputSchema` 24/26 個、`annotations` 26/26 個）、および 6 組の対話/`*_for_cli` 二重ペア——が、`5,551 → 1,982`（`-64.3%`）という最小化余地を生み出しています。

---

## 2 レイヤーコスト分析：マルチサーバー積層とシーン/画像ダンプ

### レイヤー 1：マルチサーバーのコンテキスト圧迫とレンダリング中のキャッシュ崩壊
Blender（`5,551`）を [`comfy-mcp`](../tools/comfy-mcp.md)（`39` ツール ≈ `19,341` tok/ターン固定基準、ローカル v0.10.0 実測 `17,510`）と併用するだけで 1 ターンあたり `24,800` トークンを超え、常駐 5 サーバーのワークステーション基準（**193 ツール = `99,331` → `387` tok/ターン、`-99.6%`**：`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471）と合わせると初回スキーマは `104,000` トークンを突破します。Cycles や EEVEE のビューポートレンダリング（`render_viewport_to_path`）やバックグラウンド `.blend` 実行は **5 分間の Prompt Cache TTL** を容易に超過し、全量キャッシュ書き込みをやり直す原因となります。

### レイヤー 2：`blender-mcp` における `tools/call` ペイロードの雪だるま現象
- **`get_objects_summary` と `get_object_detail_summary`**：大規模シーンではコレクション階層ツリー全体、トランスフォーム、モディファイア、コンストレイント、マテリアル・データブロック参照を丸ごと返却します。
- **`get_screenshot_of_area_as_image` と `get_screenshot_of_window_as_image`**：どちらも既定が `size_limit_in_bytes=0` であり、完全な base64 PNG ペイロードを履歴へ直接注入します。ルックデヴの反復間では `render_thumbnail_to_path` や `get_screenshot_of_window_as_json` を優先すべきです。
- **`get_python_api_docs` と `search_*_docs`**：最大 **32 KB** の RST テキスト + `examples`（`{path, content}`）、あるいは `index` 拡張による `max_results=20` 件を返します。
- **`execute_blender_code`**：`bpy` クエリから返された無制限の `result` 辞書が後続の全ターンで再送されます。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 対象レイヤーと転送方式 | 実測・報告されている削減効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1（`managed-api`、`mcp_toolset`） | 初回コスト **約 85%** 削減（Anthropic Engineering） | ローカルプロキシ不要。Prompt Cache 境界を維持し選択精度を向上 | Anthropic API と Claude Code 専用（Cursor/Codex/Antigravity 非対応）。索引化のため定義自体は送信。レイヤー 2 上限なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | レイヤー 1（`stdio`、`streamable-http`、`sse` + OAuth） | 初回 **70%–97%** 削減。任意で `--shrinkfit`（2 万文字超） | Rust コア（`Apache-2.0`）+ Python/TS バインディング。HTTP/SSE/OAuth と復元可能な `--shrinkfit` | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインのセッション課金・キャッシュ崩壊診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ（`stdio`、`streamable-http`、`sse`） | BM25 top-K による高い削減（40/128 ツール上限を回避） | Go バイナリ + Web UI。TPA 隔離と SARIF スキャン | ソロの Blender スクリプティングにはデーモン管理と承認フローが重い。レイヤー 2 の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1 分離（`stdio`、`streamable-http`、`sse`） | ワークスペース分割粒度に依存 | Docker/Node.js 製 Web GUI でワークスペース分離とツール単位トグルを提供 | Docker + DB が必要。有効ワークスペース内での自動ターン毎 BM25 折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | レイヤー 2（`stdio`、Python） | GitHub ペイロード **59.1%** 削減、JSON **40%–80%+** 削減、MCP 結果コスト **22.6%** 削減 | 可逆構造化シリアライズ（`__terse_dict__`、`__terse_table__`）。レイヤー 1 折り畳みの下に重ねられる | **レイヤー 1 の `tools/list` 折り畳みなし**。初回フォーマット説明コストがあり、初回削減にはレイヤー 1 ツールが別途必要 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（著者開発）* | レイヤー 1 + `16KB` 上限 + 監査（`stdio`、Python `>=3.11`） | Blender で **93.0%** 削減（`5,551 → 387`）。5 サーバー **99.6%** 削減（`99,331 → 387`） | 純 Python 標準ライブラリ（依存 0、AST 監査で通信 0）。`<0.2ms` BM25 折り畳み、`16KB` 上限で 32 KB RST/シーンダンプを保護、オフライン診断 | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）。Python `>=3.11` 要件。可逆 Terse 圧縮ではなく `16KB`（`16,384 B`）ハード切り捨て |

---

## シナリオ別選定マトリクスと 60 秒 CLI 監査

| シナリオ | 最適な選択 | 選定理由 |
| :--- | :--- | :--- |
| **Claude Desktop / Claude Code のみ** | **Anthropic Tool Search (`defer_loading`)** | ローカルプロキシなしでネイティブに約 85% 削減 |
| **複数クライアント 3D + AIGC（Cursor + Claude + Codex）** | **`hardfence`（`mcp-diet` + `token-autopsy`）** | `blender-mcp` を `5,551 → 387`（`-93.0%`）へ削減し、`comfy-mcp`（`39` ツール、`19,341 → 387`）と併用しつつ巨大 RST/シーンダンプを `16KB` で抑止 |
| **ローカル Blender とリモート HTTP/OAuth API の混在** | **Atlassian Labs `mcp-compressor`** | Streamable HTTP、SSE、OAuth、`--shrinkfit` に対応 |
| **未検証のコミュニティ製 3D/エンジン MCP** | **`mcpproxy-go`** | BM25 遅延読み込みに加え TPA 隔離と SARIF 検査を実施 |
| **巨大な `get_objects_summary` JSON の可逆検査** | **レイヤー 1 折り畳み + `Terse`** | スキーマを折り畳みつつコレクション・オブジェクト JSON を 40–80%+ 圧縮 |

以下の 3 つのオフラインコマンド（外部通信ゼロ）で Blender スタックを監査し、折り畳みを有効化できます。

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

### 1. なぜこのベンチマークでは Blender MCP の Polyhaven、Sketchfab、Hyper3D Rodin ツールを計測していないのですか？
ローカルで実測した公式 **Blender Lab `blender-mcp`** 拡張（`ant.dir.gh.blender.blender-mcp`、`https://projects.blender.org/lab/blender_mcp`）が公開している **26 ツール**は、`bpy` 実行、同梱 RST ドキュメント、`.blend` 診断、シーンサマリー、スクリーンショット/レンダリング、ワークスペース移動に特化しており、マーケットプレイス系ツールを **一切含まない** ためです。それらの機能は別個のコミュニティフォーク `ahujasid/blender-mcp` に属しています。

### 2. なぜわずか 3 つのドキュメントツールが Blender MCP の初回トークンの 31.8% を占めるのですか？
`get_python_api_docs`（`806`）、`search_manual_docs`（`481`）、`search_api_docs`（`480`）が、検索構文ガイド、ストップワード一覧、6 通りのレスポンス形式（`exact`、`namespace`、`definition`、`partial`、`suggestions`、`missing`）を docstring 内に埋め込み、さらに `outputSchema` と `annotations` が重なるためです（`1,767 / 5,551 = 31.8%`）。

### 3. なぜ `blender-mcp` には 6 ツール分の `*_for_cli` 重複があるのですか？
対話用ツール（`execute_blender_code` と 5 つの `get_blendfile_summary_*` ツール）が稼働中の Blender アドオンと通信するのに対し、`*_for_cli` ミラーは `blend_file` を受け取って `blender --background` を実行します。この重複がツール総数を 26 個へ押し上げ、全ペアで Pydantic メタデータを反復させています。

### 4. Blender MCP で最大のレイヤー 2 トークン肥大化を招く呼び出しは何ですか？
`get_objects_summary`（コレクションツリー）、`get_object_detail_summary`（モディファイア/コンストレイント/マテリアル）、`get_python_api_docs`（最大 `32 KB` の RST + 例）、`search_*_docs`（`max_results=20`、`index` 拡張）、および `size_limit_in_bytes=0` のまま呼ばれる `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` です。

### 5. `hardfence mcp-diet` は Blender の 22 項目の `area_ui_type` 列挙型を保持できますか？
はい。待機状態では `mcp-diet` が全 26 ツールを `5,551` から `387` トークン/ターン（`-93.0%`）へ折り畳み、`mcp_discover("screenshot area")` を照会したときだけ 22 項目すべての `area_ui_type` 列挙値（`VIEW_3D` から `PREFERENCES`）を含む `get_screenshot_of_area_as_image` をオンデマンドで返却します。

---

## 関連ベンチマーク
- [50 MCP ツール トークン消費マスターベンチマーク](../roundups/50-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークンベンチマーク総括](../roundups/video-mcp-token-benchmark.md)
- [ComfyUI MCP (`comfy-mcp`) トークンベンチマーク](../tools/comfy-mcp.md)
- [Unity MCP トークンベンチマーク](../tools/unity.md)
- [Unreal Engine MCP トークンベンチマーク](../tools/unreal-engine.md)
- [English](../../en/tools/blender.md) | [簡体字中国語](../../zh-CN/tools/blender.md) | [日本語ベンチマーク一覧](../index.md)
