[English](../../en/tools/final-cut-pro.md) | [簡体字中国語](../../zh-CN/tools/final-cut-pro.md) | [動画・クリエイティブ横並び比較](../roundups/video-mcp-token-benchmark.md) | [50 MCP ツール総合ベンチマーク](../roundups/50-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# Final Cut Pro MCP (`fcp-mcp-server`) トークン実測ベンチマーク：なぜ15個の統合ツールが9,171トークンを消費するのか

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: `io.github.mikaozhao-dot/hardfence`、[GitHub](https://github.com/mikaozhao-dot/hardfence)）。以下の数値はすべて再現可能なローカル `tools/list` 実測から得られたものです。`hardfence` には実際のトレードオフ（`stdio` 専用、Python `>=3.11` 必須、Web UI や HTTP/OAuth プロキシ非対応、可逆 JSON シリアライズではなく `16KB` でのハード応答切り捨てを行う点）があり、全 6 種の代替ソリューションを公平に評価しています。

macOS 上で動作する **Final Cut Pro MCP (`fcp-mcp-server`)** は、壊れやすい CEP パネルブリッジを避けてディスク上の FCPXML および `.fcpxmld` バンドルを直接編集し、数十の操作を **15 個のアクションルーティングツール**へ統合しています。しかしコンパクトな公開面とは裏腹に、ローカルライブ実測では **1 ターンあたり 9,171 生トークン**（**611 トークン/ツール**）を消費し、その半分以上が単一ツールに集中しています。

**データソース**：**実機ワークステーション実測**（`local_measured`）—— ライブローカル `stdio` プローブ（`mcp_probe.probe_server` で `uvx fcp-mcp-server` を実行）により取得し、`hardfence` の決定論的トークン推定式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で算出しました。

---

## 主要実測メトリクスとワークステーション基準

| メトリクス | 実測値 | 補足 |
| :--- | :---: | :--- |
| **データソース** | **実機ワークステーション実測** | ライブローカル `stdio` `tools/list` キャプチャ |
| **根拠リファレンス** | `uvx fcp-mcp-server` | `fcp-mcp-server` PyPI `stdio` サーバー |
| **公開ツール数** | **15** | 粗粒度なアクションルーティング型マルチプレクサ |
| **生スキーマトークン / ターン** | **9,171** | 大半を `edit`（`4,798` トークン）が占有 |
| **ツールあたり平均トークン数** | **611** | `libtv`（`549`）や `after-effects`（`390`）よりツールあたり平均が高い |
| **最小化後スキーマトークン** | **6,762**（−26.3%） | `edit` は `4,798 → 4,596`（−4.2%）しか縮まない |
| **折り畳み後トークン（`hardfence mcp-diet`）** | **387** | 待機時の初回スキーマを `mcp_discover` + `mcp_invoke` へ折り畳み |
| **初回スキーマ削減率** | **95.8%** | `9,171 → 387` トークン/ターン |
| **肥大化診断タグ** | `Verbose prose`、`Redundant enums` | `edit` 内部の条件付き `allOf` / `if-then` スキーマ重複 |

単体では `9,171` トークンは [Premiere Pro MCP](../tools/premiere-pro.md)（`38,042`）や [DaVinci Resolve MCP](../tools/davinci-resolve.md)（`39,780`）より控えめに見えます。しかし常駐 5 サーバーの本番ワークステーション——`davinci-resolve`（`37` / `39,780`）、`libtv`（`70` / `38,413`）、`chrome-devtools`（`33` / `9,165`）、`editroom`（`44` / `8,502`）、`gbrain`（`9` / `3,471`）——では **193 ツールが `99,331` tok/ターン**を消費し、`hardfence mcp-diet` で **387 tok/ターン（-99.6%）** へ折り畳まれます。ここに `comfy-mcp`（**39 ツール ≈ 19,341 tok/ターン**、ローカル `v0.10.0` 実測では `17,510`）と `fcp-mcp-server`（`+9,171` tok/ターン）を重ねると、1 ターン目の負荷は **127,800 トークン**を超過します。

---

## アーキテクチャ：FCPXML ファイルファーストの安全性と `edit` で統合が失敗した理由

1,609 行の `fcp-mcp-server` スキーマスナップショットからは、設計上の重要な教訓が 2 つ読み取れます。

1. **FCPXML / `.fcpxmld` ファイルファーストエンジン + `expected_sha256` ロック**：[Premiere Pro MCP](../tools/premiere-pro.md) や [After Effects MCP](../tools/after-effects.md) とは異なり、`fcp-mcp-server` は稼働中のデスクトップ UI へ ExtendScript を注入しません。すべての書き込みは **番号付きの新しい兄弟ファイル** を出力し（元のファイルをインプレース変更しない）、`organize.undo`（`undone/` ジャーナル）とローカル SQLite 解析キャッシュ（`index.db`、`FCP_MCP_INDEX=off` で無効化可）で保護されます。ほぼすべての `filepath` 操作が **`expected_sha256`** を受け取り、書き込み結果や `inspect.analyze_timeline` が返したハッシュと照合して古いファイルへの編集を拒否します。往復納品には `deliver.push_to_fcp`（`confirm_unreviewed=true` でない限りプレビュー確認必須）と `watch`（`Cmd-E` XML 出力を監視する `watch_start`/`watch_pull`）が使われます。
2. **なぜ 15 個のルーターツールで依然 `9,171` トークンを消費するのか（`edit` が 52.3%）**：`fcp-mcp-server` は全機能を 15 ルーター（`inspect`、`diagnose`、`edit`、`mark`、`generate`、`transcript`、`deliver`、`preview`、`watch`、`index`、`scenes`、`organize`、`find`、`view`、`gen`）へ集約していますが、**`edit` 単体で `4,798` 生トークン（最小化後 `4,596`）——サーバー全体の 52.3%——を消費しており**、最小化してもわずか **4.2%** しか減りません。`edit` は `action.enum` 内に **27 アクション**を多重化し、6 つのキーフレーム/速度アクション（`set_animation_curve`、`set_keyframes`、`delete_keyframes`、`batch_keyframes`、`set_speed_curve`、`reset_speed`）向けに Draft-07/2020-12 の **`allOf` / `if-then`** ツリーを埋め込んでいます。さらに悪いことに、`set_keyframes` と `batch_keyframes` の双方の内部でネストされた `allOf` が 5 つの `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` 分岐をそれぞれ反復し、同一の `interp`/`curve`（`["linear"]`）や `not` 規則、ベジェ `control_in`/`control_out`、有理時間正規表現（`^\d+(?:/[1-9]\d*)?s$`）、`tolerance` を繰り返しています。説明文を削る最小化処理では構造キーワード `allOf`/`if`/`then`/`not` を除去できません。
3. **マルチモーダルビュー、文字起こし、生成補完**：`view` は MCP Apps UI `_meta.ui.resourceUri: "ui://fcp/timeline"` を公開し、`preview` は 720p `burn_in` プロキシ、`phone` コンタクトシート、`look` カットフレームを描画します。`transcript` はテキストベース編集向けのローカル音声認識を実行し、`scenes` は `PySceneDetect` または `ffmpeg` を用います。また `gen` は `quote_id + confirm=true`、`FCP_MCP_GEN_MAX_USD`（既定 `$5`）、`ffprobe` で保護された「見積もり後確認」方式の生成補完（`fal`: `kling-2.5`/`wan-2.5`、`gemini`: `veo-3.1`）を実装しています。

### 最も重いツール Top 5（`fcp-mcp-server`）

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 占有率 | 主なスキーマ要因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4,798** | **4,596** | **52.3%** | 27 アクションの列挙型 + ネストされた `allOf`/`if-then` キーフレーム・速度曲線ツリー |
| 2 | `inspect` | **587** | **442** | 6.4% | 15 個の読み取りアクション + `list_keyframes` と `list_speed_points` の `allOf` 分岐 |
| 3 | `gen` | **386** | **114** | 4.2% | 見積もり後確認オプションと `fal`/`gemini` モデル解説 |
| 4 | `organize` | **363** | **124** | 4.0% | バンドル管理、`undo`、兄弟ファイル整理の解説 |
| 5 | `find` | **331** | **113** | 3.6% | クリップ横断・文字起こし検索パラメータ |

---

## レイヤー 1 (`tools/list`) とレイヤー 2 (`tools/call`) のコスト分析

- **レイヤー 1（折り畳みで `9,171 → 387`、−95.8%）**：`fcp-mcp-server` は、1 つのマルチプレクサが条件付き `allOf`/`if-then` ツリーを抱えていれば、ツール数を減らすだけではレイヤー 1 肥大化を防げないことを証明しています。`hardfence mcp-diet` は待機時の 1 ターン目コストを `9,171 → 387` トークンへ削減します。**実行時の率直な注意点**：エージェントが一度 `mcp_discover("edit")` を呼ぶと、`edit` の条件スキーマはこれ以上圧縮できないため、そのターンでは `edit` の **`4,596` トークン最小化済みスキーマ**がオンデマンドで読み込まれます。
- **レイヤー 2（`tools/call`）**：`view.view_timeline`（レーン、マーカー、キャッシュ単語、フィルムストリップ）、`inspect`（`list_clips`、`list_keyframes`）、`preview` のインライン画像、`transcript` 配列が会話履歴を急速に膨らませます。**Terse** を併用すれば反復的な `list_clips` JSON を可逆圧縮でき、`hardfence` の `16KB` 切り捨てガードレールを補完できます。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 転送方式 / クライアント | 仕組みと削減効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1 | Claude API & Claude Code 専用 | サーバー側正規表現/BM25。初回コスト **約 85%** 削減 | ローカルプロキシ不要。Claude キャッシュプレフィックスを維持 | Anthropic にロックイン。Cursor/Codex/Antigravity 非対応。レイヤー 2 圧縮なし |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | レイヤー 1 | 任意の MCP（`stdio`、Streamable HTTP、SSE、OAuth） | Rust コア（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`。**70%–97%** 削減 | リモート HTTP/SSE/OAuth + `stdio` に対応。圧縮強度を調整可能 | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインセッション課金診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ | 任意の MCP（`stdio`、HTTP、SSE） | Go デーモン + BM25（`retrieve_tools`、`describe_tool`、`call_tool_*`）+ TPA | TPA 隔離と SARIF スキャン。40/128 ツール上限を解消 | ソロの macOS FCP 編集者にはデーモン/Web UI 運用が重い。可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1 分離 | 任意の MCP（`stdio`、HTTP、SSE） | Docker/Node.js + DB + Web GUI による名前空間・ワークスペース分割 | `"FCP Editing"` と `"Coding"` スタックを視覚的に分離 | 有効ワークスペース内での自動ターン毎折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **レイヤー 2** | 任意の `stdio` クライアント | 可逆構造化 JSON（`__terse_dict__` + `__terse_table__`）。GitHub **59.1%** / 冗長 JSON **40%–80%+** 削減 | `inspect.list_clips` や `transcript` 配列を可逆圧縮 | レイヤー 1 削減 **0%**（`edit` の `4,798` スキーマを縮めない）。レイヤー 1 ツールとの併用が必須 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`、*著者開発*) | レイヤー 1 + `16KB` 上限 + 監査 | 任意の `stdio` クライアント | 純 Python `>=3.11` 標準ライブラリで `<0.2ms` BM25（`387` tok/ターン）+ `16KB`（`16,384 B`）上限 + `token-autopsy`。FCP **95.8%**（5 サーバー **99.6%**）削減 | 外部依存ゼロ。AST 検証済み通信ゼロ。折り畳みとキャッシュ解析を一体化 | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）。**Python `>=3.11`** 必須。可逆 JSON シリアライズではなく `16KB` ハード切り捨て |

---

## 60 秒セルフ監査と選定マトリクス

```bash
# 1. 有効な MCP スキーマ重量をオフライン計測（外部通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のエージェントログからキャッシュ崩壊と巨大タイムライン返却を特定
uvx hardfence autopsy --days 7
```

| Final Cut Pro ワークフロー | 推奨構成 | 理由 |
| :--- | :--- | :--- |
| **Claude Code のみ + FCP 単体** | Anthropic `defer_loading: true` | ローカルプロキシなしで編集ターンまで `edit` を遅延ロード |
| **macOS マルチサーバー構成（`FCP` + `Resolve` + `AE` + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/ターン） | すべてのローカル `stdio` サーバーを横断して `100k+` の初回ベースラインを解消 |
| **長編ドキュメンタリーのタイムライン（`list_clips` + `transcript`）** | レイヤー 1 折り畳み + **Terse** 併用 | 1 ターン目のスキーマを削減しつつ反復クリップ JSON を可逆圧縮 |
| **リモート HTTP/OAuth MCP や TPA セキュリティ規約が混在するチーム** | `mcp-compressor` または `mcpproxy-go` | ネイティブ Streamable HTTP/OAuth または TPA 隔離に対応 |

---

## よくある質問（FAQ）

### 1. なぜ `fcp-mcp-server` は 15 ツールしかないのに 9,171 トークンも消費するのですか？
**`edit` 単体で 4,798 生トークン（サーバー全体の 52.3%）** を消費しているためです。ネストされた Draft-07/2020-12 の `allOf` / `if-then` 検証ブロックの下に 27 個のアクションを多重化しています。

### 2. なぜスキーマ最小化で `edit` は 4.2%（4,798 → 4,596）しか減らなかったのですか？
最小化が削るのは `description` の自然言語部分ですが、`edit` の大部分は構造キーワード（`allOf`、`if`、`then`、`not`）、有理時間正規表現、および `set_keyframes` と `batch_keyframes` 双方の内部で 5 回繰り返されるプロパティ分岐で構成されているためです。

### 3. `uvx hardfence mcp-audit` を実行するには Final Cut Pro を起動しておく必要がありますか？
いいえ。`fcp-mcp-server` は FCPXML / `.fcpxmld` ファイルファーストのサーバーであるため、FCP の GUI が閉じていても `tools/list` プローブに即座に応答します。

### 4. 編集ターン中に `mcp-diet` が `edit` を発見（discover）するとどうなりますか？
非編集ターンの合計は `387` トークンに保たれます。エージェントが `mcp_discover("edit")` を呼ぶと、`mcp-diet` はそのターンに限りオンデマンドで `edit` の `4,596` トークン最小化済みスキーマを提供します。

---

## 関連ベンチマークとナビゲーション

- **フラッグシップ総合表**：[50 MCP ツール実測ベンチマーク総覧](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[動画・クリエイティブ系 MCP トークンベンチマーク](../roundups/video-mcp-token-benchmark.md)
- **同カテゴリのポストプロダクションツール**：[DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **言語切り替え・一覧**：[English](../../en/tools/final-cut-pro.md) | [簡体字中国語](../../zh-CN/tools/final-cut-pro.md) | [日本語ベンチマーク一覧](../index.md)
