[English](../../en/tools/premiere-pro.md) | [簡体字中国語](../../zh-CN/tools/premiere-pro.md) | [動画・クリエイティブ横並び比較](../roundups/video-mcp-token-benchmark.md) | [50 MCP ツール総合ベンチマーク](../roundups/50-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# Adobe Premiere Pro MCP トークン実測ベンチマーク：283ツール、38,042トークン、検索モードの落とし穴

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: `io.github.mikaozhao-dot/hardfence`、[GitHub](https://github.com/mikaozhao-dot/hardfence)）。以下の数値はすべて再現可能なローカル `tools/list` 実測から得られたものです。`hardfence` には実際のトレードオフ（`stdio` 専用、Python `>=3.11` 必須、Web UI や HTTP/OAuth プロキシ非対応、可逆 JSON 圧縮ではなく `16KB` でのハード切り捨てを行う点）があり、全 6 種の代替ソリューションを検証済みエンジニアリング事実に即して公平に評価しています。

AI エージェントを Model Context Protocol (MCP) 経由で **Adobe Premiere Pro** に接続すると、タイムライン組み立て、クリップのトリミング、オーディオダッキング、`.mogrt` テキストオーバーレイまでを決定論的なツール呼び出しへ変えられます。しかし実務のポストプロダクション構成で `hetpatel-11/Adobe_Premiere_Pro_MCP` をフルツールセットモードへ切り替えると、1 ターン目のコンテキスト予算は瞬時に消費されます。

**データソース**：**実機ワークステーション実測**（`local_measured`）—— ライブローカル `stdio` プローブ（`mcp_probe.probe_server` で `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` を実行）により取得し、`hardfence` の決定論的トークン推定式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で算出しました。

---

## 主要実測メトリクスとワークステーション基準

| メトリクス | 実測値 | 補足 |
| :--- | :---: | :--- |
| **データソース** | **実機ワークステーション実測** | ライブローカル `stdio` `tools/list` キャプチャ |
| **根拠リファレンス** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP`（`full` モード） |
| **公開ツール数（`full` モード）** | **283** | デフォルト検索モードでは **5** 個のメタツール（**839** 生トークン）を公開 |
| **生スキーマトークン / ターン** | **38,042** | `full` モードでは毎ターンシステムコンテキストへ注入 |
| **ツールあたり平均トークン数** | **134** | 168 個の極小操作スタブが平均値を引き下げ |
| **最小化後スキーマトークン** | **29,280**（−23.0%） | 構造的配列と列挙型が説明文削除後も残存 |
| **折り畳み後トークン（`hardfence mcp-diet`）** | **387** | 固定の 2 ツール構成マイクロカーネル（`mcp_discover` + `mcp_invoke`） |
| **初回スキーマ削減率** | **99.0%** | `38,042 → 387` トークン/ターン |
| **肥大化診断タグ** | `Deep schemas`、`Redundant enums`、`Metadata noise` | 複合スポットビルダー + トランジション・MOGRT オプション |

Premiere Pro が単独で動くことは稀です。基準となる常駐 5 サーバーの本番ワークステーション——`davinci-resolve`（`37` ツール / `39,780` tok/ターン）、`libtv`（`70` ツール / `38,413` tok/ターン）、`chrome-devtools`（`33` ツール / `9,165` tok/ターン）、`editroom`（`44` ツール / `8,502` tok/ターン）、`gbrain`（`9` ツール / `3,471` tok/ターン）——では、**193 ツールが `99,331` tok/ターン**を消費し、`hardfence mcp-diet` で **387 tok/ターン（-99.6%）** へ折り畳まれます。ここに `comfy-mcp`（**39 ツール ≈ 19,341 tok/ターン**、ローカル `v0.10.0` 実測では `17,510`）と `full` モードの Premiere Pro（`+38,042` tok/ターン）を重ねると、1 ターン目のスキーマ負荷は **156,000 トークン**を超えます。

---

## アーキテクチャとスキーマ監査：283 ツール、168 個のスタブ、CEP IPC

ツールあたり `134` トークンという数字だけを見ると、`adobe-premiere-pro-mcp` は `davinci-resolve`（`37` ツール、`39,780` トークン、ツールあたり平均 `1,075`）や `after-effects`（平均 `390`）より軽量に見えます。しかし 5,924 行に及ぶ `tools/list` スキーマスナップショットは、その平均値がミスリードである理由を浮かび上がらせます。

1. **CEP パネルのハートビート + ファイルベース ExtendScript IPC**：`verify_premiere_connection` は Premiere Pro を起動または検出し、**CEP パネル**の MCP Bridge ハートビートを待機します。個々の変更はファイルベースの IPC 往復を経て ExtendScript へ渡るため、`add_to_timeline_batch`（生 `578` / 最小化後 `232`）には「1 クリップごとにファイル往復する代わりに 1 回の ExtendScript パス内でループするため約 50 倍高速」と明記されており、`apply_audio_effect_to_all_clips` も 1 回の ExtendScript 呼び出しでシーケンス内の全アクティブクリップへ一括適用する設計になっています。
2. **組み込み検索ファサード対 `full` モードの上限超過**：`PREMIERE_MCP_TOOLSET=full`（`283` ツール、`38,042` トークン）でさえ、先頭の 1〜3 番目のツールは自前の遅延探索レイヤーになっています。具体的には `search_tools`（ツール名、説明、カテゴリ、引数名に対する BM25 + 大文字小文字区別なしの正規表現検索）、`get_tool_schema`、`invoke_tool` です。デフォルトの検索モードは Cursor の 40 ツール上限や OpenAI の 128 関数上限を下回るよう **5 メタツール（`839` 生トークン）** を公開しますが、`full` モードを有効にすると **283 ツール**が露出し、Cursor の上限を **7 倍以上**、OpenAI の上限を **2.2 倍以上**超過します。
3. **重いスポットビルダーを覆い隠す 168 個の最小スタブ**：**283 ツールのうち実に 168 個**が `"Premiere Pro expanded operation: ..."` で始まり `"additionalProperties": {}` を持つ最小スタブ（`set_uniform_scale`、`freeze_frame`、`nest_clips`、`consolidate_and_transfer` など）です。これらが平均値を押し下げる一方で、複合ビルダーは大きく膨れ上がっています。
4. **スキーマ内に記された ExtendScript の回避策**：
   - **`detect_silence` の `ffmpeg` 回避策**：Premiere の ExtendScript API には音声レベルや RMS を読み取る機能がありません（オーディオツールはゲイン書き込みのみでメーター読み取り不可）。そのため `detect_silence` は `child_process` 経由でローカルの `ffmpeg`（`silencedetect`）を呼び出し、その後に `split_clip`、`ripple_delete`、`razor_timeline_at_time` でカットします。
   - **必須の `.mogrt` オーバーレイ**：`add_text_overlay`（生 `601` / 最小化後 `422`）は、Premiere が生のテキストだけではタイトルを作成できないため `.mogrt`（`mogrtPath`）が必須であり、`AE.ADBE Text` スロット（`text`〜`text4`）を駆動する旨を明記しています。

### 最も重いツール Top 5（`PREMIERE_MCP_TOOLSET=full`）

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 重くなる理由 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1,272** | **873** | ネストされた `clipPlan` 配列、MOGRT スロット、トランジション列挙型、`applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1,140** | **732** | マルチ素材のタイムライン計画、ペーシング、音声・タイトル設定 |
| 3 | `add_text_overlay` | **601** | **422** | 必須の `mogrtPath`、4 つのテキストスロット、配置およびタイミングパラメータ |
| 4 | `add_to_timeline_batch` | **578** | **232** | 単一パス ExtendScript 実行向けのバッチクリップ配列 |
| 5 | `setup_ducking` | **500** | **334** | `duckingWindows` エントリごとに 4 キーフレームを打つ `add_audio_keyframes` ラッパー |

---

## レイヤー 1 (`tools/list`) とレイヤー 2 (`tools/call`) のコスト分析

- **レイヤー 1（生 `38,042` / 最小化後 `29,280`）**：説明文の最小化では **−23.0%** しか削れません。Premiere 単体であればデフォルトの 5 ツール検索モードで `839` トークンまで下げられますが、DaVinci Resolve（`37` ツール / `39,780` tok）、After Effects（`57` ツール / `22,250` tok）、LibTV（`70` ツール / `38,413` tok）などを併用するマルチサーバーのワークステーションでは、統合しない限り各サーバー独自の検索ファサードが重複して積み上がります。
  `hardfence mcp-diet` は設定された **すべての** ローカル `stdio` サーバーを単一の **387 トークン** マイクロカーネル（`mcp_discover` + `mcp_invoke`）へ集約するため、Media Encoder のレンダリングが 5 分間の Prompt Cache TTL を超えたり CEP パネルが再起動したりしても、`100k+` トークンのキャッシュミス課金を根本から防げます。
- **レイヤー 2（`tools/call`）**：`list_project_items`（`includeBins: true, includeMetadata: true`）、`list_sequence_tracks`（すべてのクリップ GUID とエフェクト属性）、および `apply_audio_effect_to_all_clips` のクリップ単位返却配列が、後続の毎ターンで会話履歴へ再送されます。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 転送方式 / クライアント | 仕組みと削減効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1 | Claude API & Claude Code 専用 | サーバー側正規表現/BM25。初回コスト **約 85%** 削減 | ローカル中間プロセス不要。Claude の Prompt Cache を維持 | Anthropic にロックイン。Cursor/Codex/Antigravity 非対応。レイヤー 2 圧縮なし |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | レイヤー 1 | 任意の MCP（`stdio`、Streamable HTTP、SSE、OAuth） | Rust コア（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`。**70%–97%** 削減 | リモート HTTP/SSE/OAuth と `stdio` に対応。圧縮強度を調整可能 | コンパイル済み Rust/PyO3/napi-rs ネイティブバイナリが必要。オフラインセッション課金解析なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ | 任意の MCP（`stdio`、HTTP、SSE） | Go デーモン + BM25（`retrieve_tools`、`describe_tool`、`call_tool_*`）+ TPA | Tool Poisoning Attack (TPA) 隔離と SARIF スキャン。40/128 上限を回避 | ソロ編集者にはデーモン/Web UI 運用が重い。可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1 分離 | 任意の MCP（`stdio`、HTTP、SSE） | Docker/Node.js + DB + Web GUI による名前空間・ワークスペース分割 | `"Video"` と `"Coding"` プロファイルを GUI で明快に分離 | 有効ワークスペース内での自動ターン毎折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **レイヤー 2** | 任意の `stdio` クライアント | 可逆構造化 JSON（`__terse_dict__` + `__terse_table__`）。GitHub **59.1%** / 冗長 JSON **40%–80%+** 削減 | `list_project_items` やトラック配列を可逆圧縮。他ツールと自然に積層可能 | レイヤー 1 スキーマ削減は **0%**。初回説明オーバーヘッドがあり、レイヤー 1 ツールとの併用が必須 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`、*著者開発*) | レイヤー 1 + `16KB` 上限 + 監査 | 任意の `stdio` クライアント | 純 Python `>=3.11` 標準ライブラリで `<0.2ms` BM25（`387` tok/ターン）+ `16KB`（`16,384 B`）上限 + `token-autopsy`。PR **99.0%**（5 サーバー **99.6%**）削減 | 外部依存ゼロ。AST 検証済み通信ゼロ。折り畳みとキャッシュ解析を一体化 | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）。**Python `>=3.11`** 必須。可逆 JSON 圧縮ではなく `16KB` ハード切り捨て |

---

## 60 秒セルフ監査と選定マトリクス

```bash
# 1. コールドスタート時のスキーマ負荷をオフライン計測（Premiere Pro と CEP パネルを起動した状態で実行）
uvx hardfence mcp-audit

# 2. 過去 7 日間のエージェントログからキャッシュ崩壊と巨大返却を特定
uvx hardfence autopsy --days 7
```

| Premiere Pro ワークフロー | 推奨構成 | 理由 |
| :--- | :--- | :--- |
| **Claude Code のみ、Premiere 単体サーバー** | Premiere 検索モード（`839` tok）または Anthropic `defer_loading` | 追加プロキシ不要でツール上限を十分に下回る |
| **マルチサーバー NLE 構成（`PR` + `AE` + `Resolve` + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/ターン）または `mcp-compressor` | すべてのローカル `stdio` サーバーを 1 つのマイクロカーネルへ統合 |
| **長編編集での重いビン・トラック JSON ダンプ** | レイヤー 1 折り畳み + **Terse** 併用 | 1 ターン目のスキーマを削りつつクリップ・トラック配列を可逆圧縮 |
| **リモート HTTP/OAuth MCP または信頼性不明プラグイン** | `mcp-compressor` または `mcpproxy-go` | ネイティブ HTTP/OAuth 転送または TPA 隔離に対応 |

---

## よくある質問（FAQ）

### 1. なぜ Premiere Pro MCP はツールあたり平均 134 トークンなのに合計 38,042 トークンも消費するのですか？
`full` モードの 283 ツールのうち **168 個**が空の `additionalProperties: {}` スキーマを持つ最小スタブ（`"Premiere Pro expanded operation: ..."`）であるためです。これらが平均値を引き下げる一方で、`build_brand_spot_from_mogrt_and_assets`（`1,272` tok）や `assemble_product_spot`（`1,140` tok）のような複合ビルダーが全体カタログを `38,042` トークンへ押し上げ、Cursor (40) や OpenAI (128) の上限を超過させます。

### 2. Premiere Pro に 5 ツール検索モード（839 トークン）が内蔵されているのに、なぜ `mcp-diet`（387 トークン）を使うのですか？
Premiere を単独で使う場合は内蔵検索モードが有効です。しかし `davinci-resolve`（`39,780`）、`after-effects`（`22,250`）、`libtv`（`38,413`）を同時に動かすマルチサーバー環境では、サーバーごとの検索ファサードが乱立してメタツールが増殖します。`mcp-diet` はすべてのローカル `stdio` サーバーを共有の `387` トークンインターフェース 1 つに統合します。

### 3. なぜ `detect_silence` は Premiere のオーディオメーターを読まずに `ffmpeg` を呼び出すのですか？
Premiere Pro の ExtendScript API は音声レベルの書き込み（`adjust_audio_levels`、`setup_ducking`）のみに対応しており、RMS やレベル読み取り API を提供していないためです。そのため `detect_silence` はローカルの `ffmpeg`（`silencedetect`）を実行し、ExtendScript のタイムラインコマンドでカットを行います。

### 4. `mcp-audit` はプロジェクトデータをアップロードせずに Premiere Pro MCP を計測できますか？
はい。ローカルの `stdio` サーバーが完全なカタログを返せるよう Premiere Pro と CEP パネルを開いた状態で `uvx hardfence mcp-audit` を実行してください。純粋な Python 標準ライブラリのみで動作し、外部依存ゼロ・ネットワーク通信ゼロで計測します。

---

## 関連ベンチマークとナビゲーション

- **フラッグシップ総合表**：[50 MCP ツール実測ベンチマーク総覧](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[動画・クリエイティブ系 MCP トークンベンチマーク](../roundups/video-mcp-token-benchmark.md)
- **同カテゴリのポストプロダクションツール**：[Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **言語切り替え・一覧**：[English](../../en/tools/premiere-pro.md) | [簡体字中国語](../../zh-CN/tools/premiere-pro.md) | [日本語ベンチマーク一覧](../index.md)
