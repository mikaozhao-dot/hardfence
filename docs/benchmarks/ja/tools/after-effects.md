[English](../../en/tools/after-effects.md) | [簡体字中国語](../../zh-CN/tools/after-effects.md) | [動画・クリエイティブ横並び比較](../roundups/video-mcp-token-benchmark.md) | [50 MCP ツール総合ベンチマーク](../roundups/50-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# Adobe After Effects MCP トークン実測ベンチマーク：57ツール、22,250トークン、キーフレームスキーマが最小化に抵抗する理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: `io.github.mikaozhao-dot/hardfence`、[GitHub](https://github.com/mikaozhao-dot/hardfence)）。以下の数値はすべて再現可能なローカル `tools/list` 実測から得られたものです。`hardfence` には実際のトレードオフ（`stdio` 専用、Python `>=3.11` 必須、Web UI や HTTP/OAuth プロキシ非対応、可逆 JSON シリアライズではなく `16KB` でのハード出力切り捨てを行う点）があり、全 6 種の代替ソリューションを公平に評価しています。

Model Context Protocol (MCP) 経由で **Adobe After Effects** を自動化すると、AI エージェントがコンポジション構築、データ駆動テンプレートのバインド、ベジェイージング曲線の調整、ヘッドレス `aerender` ジョブの起動まで実行できるようになります。しかし After Effects はクリエイティブ系ツールの中でも屈指の高密度な構造化スキーマを公開しており、57 ツールで `after-effects-mcp@1.13.0` は **1 ターンあたり 22,250 トークン**を消費し、説明文を削ってもほとんど縮小しません。

**データソース**：**実機ワークステーション実測**（`local_measured`）—— ライブ `stdio` プローブ（`mcp_probe.probe_server` で `npx -y after-effects-mcp@1.13.0` を実行）により取得し、`hardfence` の決定論的トークン推定式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で算出しました。

---

## 主要実測メトリクスとワークステーション基準

| メトリクス | 実測値 | 補足 |
| :--- | :---: | :--- |
| **データソース** | **実機ワークステーション実測** | ライブローカル `stdio` `tools/list` キャプチャ |
| **根拠リファレンス** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`） |
| **公開ツール数** | **57** | 比較：`Dakkshin/after-effects-mcp` (1,003★) は `src/index.ts` に 13 個の `server.tool()` を定義 |
| **生スキーマトークン / ターン** | **22,250** | Cursor の 40 ツール上限を超過 |
| **ツールあたり平均トークン数** | **390** | ベジェイージング、音声、テンプレートスキーマが押し上げ |
| **最小化後スキーマトークン** | **16,355**（−26.5%） | `keyframeOptions` スキーマが説明文除去に抵抗 |
| **折り畳み後トークン（`hardfence mcp-diet`）** | **387** | `mcp_discover` + `mcp_invoke` へ統合 |
| **初回スキーマ削減率** | **98.3%** | `22,250 → 387` トークン/ターン |
| **肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | 反復する `keyframeOptions` 共用体とテンプレートバインド仕様 |

基準となる常駐 5 サーバーの本番ワークステーション——`davinci-resolve`（`37` ツール / `39,780` tok/ターン）、`libtv`（`70` ツール / `38,413` tok/ターン）、`chrome-devtools`（`33` ツール / `9,165` tok/ターン）、`editroom`（`44` ツール / `8,502` tok/ターン）、`gbrain`（`9` ツール / `3,471` tok/ターン）——では、**193 ツールが `99,331` tok/ターン**を消費し、`hardfence mcp-diet` で **387 tok/ターン（-99.6%）** へ折り畳まれます。ここに `comfy-mcp`（**39 ツール ≈ 19,341 tok/ターン**、ローカル `v0.10.0` 実測は `17,510`）と `after-effects`（`+22,250` tok/ターン）を重ねると、1 ターン目の負荷は **140,000 トークン**を突破します。

---

## アーキテクチャと `22,250 → 16,355` が最小化の壁にぶつかる理由

3,024 行の `after-effects-mcp@1.13.0` スキーマスナップショットを解析すると、IPC アーキテクチャと説明文最小化が頭打ちになる理由が見えてきます。

1. **CEP Bridge パネル + 共有ブリッジフォルダ + `aerender` キュー**：`check-bridge` は AE MCP Bridge CEP パネルとファイルベース ExtendScript IPC 用の共有ブリッジフォルダを検証します。`execute-script` は任意の ExtendScript（`app`、`app.project`）を `app.beginUndoGroup` でラップして実行し、`run-script` と `get-results` が読み取り専用検査を担います。レンダリングでは `start-render` が After Effects UI をブロックするのに対し、`render-aerender` は `.aep` を保存（`saveFirst: true`）してからヘッドレス `aerender` ワーカーを起動し、`render-status` 経由で PID 追跡を行います。
2. **なぜ `keyframeOptions` が最小化に抵抗するのか（全体 −26.5%、キーフレーム系は 15% 未満）**：`set-effect-property`（`1,303 → 1,115`、**−14.4%**）と `set-effect-keyframe`（`1,261 → 1,074`、**−14.8%**）は、時間軸・空間ベジェ用のネストされた **`keyframeOptions`** スキーマを内包しています。これには `easyEase`、`easyEaseInfluence`（`0.1–100`）、`interpolationIn`/`interpolationOut`（`linear`/`bezier`/`hold`）、`temporalContinuous`、`temporalAutoBezier`、`roving`、`spatialTangentsIn`/`spatialTangentsOut`、`spatialContinuous`、`spatialAutoBezier`、そして単一オブジェクト `{speed, influence}` または次元配列 `[{speed, influence}]` をとる `easeIn`/`easeOut` の **`anyOf`** 共用体が含まれます。JSON Schema の構造キーワードと数値境界は説明文の最小化では削除できません。`animate-to-audio`（`1,634` / `1,108`）と `animate-from-data`（`1,592` / `1,114`）も正規化オプション（`outputMin`、`outputMax`、`curve`、`smoothingWindow`、`peakDecaySeconds`）とともに `keyframeOptions` を複製しています。[Premiere Pro MCP](../tools/premiere-pro.md) と同様、`analyze-audio-waveform` と `animate-to-audio` は WAV をネイティブで読み込み、MP3/M4A/AAC や動画トラックでは `ffmpeg`（`AE_FFMPEG_PATH`）を外部実行します。
3. **500 行データバインディングとパッケージ分岐**：`populate-template`（`1,355` / `582`）は再帰的 `path` 配列経由でネストしたプリコンポジションへ最大 `500` 行の `rows` をバインドでき、`create-text-layer` や `localize-comp`（生 `819`）とアラビア語/RTL 自動判定（`direction: auto|rtl|ltr`）を共有します。なおエコシステムには分岐があり、GitHub 上の `Dakkshin/after-effects-mcp`（1,003★）が `src/index.ts` で **13** 個の `server.tool()` を定義しているのに対し、本ベンチマークで実測した npm 版 `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`）は **57** ツールを公開しています。

### 最も重いツール Top 5（`after-effects-mcp@1.13.0`）

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 削減率 | 構造的要因 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1,634** | **1,108** | −32.2% | 音声帯域・平滑化パラメータ + 複製された `keyframeOptions` |
| 2 | `animate-from-data` | **1,592** | **1,114** | −30.0% | データ配列正規化 + `keyframeOptions` `anyOf` 共用体 |
| 3 | `populate-template` | **1,355** | **582** | −57.0% | 再帰的プリコンプ `path` バインディング、500 行バッチ、RTL オプション |
| 4 | `set-effect-property` | **1,303** | **1,115** | **−14.4%** | 時間・空間ベジェの `keyframeOptions` ツリー |
| 5 | `set-effect-keyframe` | **1,261** | **1,074** | **−14.8%** | 同一の `keyframeOptions` + エフェクト `matchName` 仕様 |

---

## レイヤー 1 (`tools/list`) とレイヤー 2 (`tools/call`) のコスト分析

- **レイヤー 1（最小化で `22,250 → 16,355`）**：静的最小化が `16,355` トークンの下限で止まるため、1 ターン目の浪費をなくせるのは遅延探索だけです。`hardfence mcp-diet` は 57 ツールすべてを **`387` トークン/ターン（−98.3%）** へ折り畳み、`mcp_discover` が要求したときだけ `set-effect-property`（最小化後 `1,115`）を読み込むため、RAM プレビューや `aerender` 実行が 5 分間の Prompt Cache TTL を超えても `22,250` トークン（あるいは `100k+`）のキャッシュ書き込み課金を防げます。
- **レイヤー 2（`tools/call`）**：AE は実行時の二重肥大化に悩まされます。巨大な DOM・エフェクト JSON（`list-available-effects` は既定 `maxResults: 5000`・上限 `20000`、`list-project-items` は最大 `2000`、`list-layer-effects` は `maxDepth: 8`、`inspect-layer` はプロパティあたり最大 `500` キーフレーム）に加え、マルチモーダル画像注入（最大 `4096px` の `see-frame`、最大 `64` フレームの `contact-sheet`、`match-reference` の差分マップ）が履歴を膨張させます。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 転送方式 / クライアント | 仕組みと削減効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1 | Claude API & Claude Code 専用 | サーバー側正規表現/BM25。初回コスト **約 85%** 削減 | ローカルプロキシ不要。Claude キャッシュプレフィックスを維持 | Anthropic にロックイン。Cursor/Codex/Antigravity 非対応。レイヤー 2 圧縮なし |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | レイヤー 1 | 任意の MCP（`stdio`、Streamable HTTP、SSE、OAuth） | Rust コア（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`。**70%–97%** 削減 | リモート HTTP/SSE/OAuth + `stdio` に対応。圧縮強度を調整可能 | コンパイル済み Rust/PyO3/napi-rs ネイティブバイナリが必要。オフラインセッション課金診断なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ | 任意の MCP（`stdio`、HTTP、SSE） | Go デーモン + BM25（`retrieve_tools`、`describe_tool`、`call_tool_*`）+ TPA | Tool Poisoning Attack (TPA) 隔離と SARIF スキャン。40/128 上限を解消 | ソロのモーションデザイナーにはデーモン/Web UI 運用が重い。可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1 分離 | 任意の MCP（`stdio`、HTTP、SSE） | Docker/Node.js + DB + Web GUI による名前空間・ワークスペース分割 | `"Motion"` と `"Dev"` スタックを視覚的に分離 | 有効ワークスペース内での自動ターン毎折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **レイヤー 2** | 任意の `stdio` クライアント | 可逆構造化 JSON（`__terse_dict__` + `__terse_table__`）。GitHub **59.1%** / 冗長 JSON **40%–80%+** 削減 | `list-available-effects` や `inspect-comp` の JSON 配列を可逆圧縮 | レイヤー 1 スキーマ削減は **0%**。小規模な初期説明があり、レイヤー 1 ツール併用が必須 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`、*著者開発*) | レイヤー 1 + `16KB` 上限 + 監査 | 任意の `stdio` クライアント | 純 Python `>=3.11` 標準ライブラリで `<0.2ms` BM25（`387` tok/ターン）+ `16KB`（`16,384 B`）上限 + `token-autopsy`。AE **98.3%**（5 サーバー **99.6%**）削減 | 外部依存ゼロ。AST 検証済み通信ゼロ。折り畳みとキャッシュ解析を一体化 | **`stdio` 専用**（Web UI、HTTP、OAuth 非対応）。**Python `>=3.11`** 必須。可逆 JSON シリアライズではなく `16KB` ハード切り捨て |

---

## 60 秒セルフ監査と選定マトリクス

```bash
# 1. ライブ stdio スキーマをオフライン監査（After Effects と Bridge パネルを開いた状態で実行）
uvx hardfence mcp-audit

# 2. 過去 7 日間のエージェントログからキャッシュ崩壊と巨大返却を特定
uvx hardfence autopsy --days 7
```

| After Effects ワークフロー | 推奨構成 | 理由 |
| :--- | :--- | :--- |
| **Claude Code のみ + 軽量 `Dakkshin` 13 ツール版** | Anthropic `defer_loading: true` | ローカル中間プロセスが不要 |
| **マルチクライアント動画ワークステーション（`AE` + `PR` + `Resolve` + `ComfyUI`）** | `hardfence mcp-diet`（`387` tok/ターン） | クリエイティブ系サーバー全体の依存ゼロ `stdio` 折り畳み + `16KB` 上限 |
| **重い `populate-template` / `inspect-comp` JSON 検査** | レイヤー 1 折り畳み + **Terse** 併用 | 1 ターン目の `keyframeOptions` 課税を削り、JSON 配列を可逆圧縮 |
| **リモート HTTP/OAuth または未検証コミュニティプラグイン** | `mcp-compressor` または `mcpproxy-go` | リモート認証転送または TPA 隔離に対応 |

---

## よくある質問（FAQ）

### 1. なぜ最小化しても `after-effects-mcp@1.13.0` は 26.5%（22,250 → 16,355）しか縮まないのですか？
`set-effect-property`（`1,303 → 1,115`、−14.4%）や `set-effect-keyframe`（`1,261 → 1,074`、−14.8%）が、説明文除去ツールでは削除できない高密度な構造化 `keyframeOptions` JSON Schema（`anyOf` 単値対配列イージング、空間接線、数値境界）を抱えているためです。

### 2. 一部のベンチマークで After Effects MCP が 57 ツールではなく 13 ツールとされるのはなぜですか？
GitHub 上の `Dakkshin/after-effects-mcp`（1,003★）は `src/index.ts` で **13** 個の `server.tool()` エントリを定義しているのに対し、本記事で実測した公開 npm パッケージ `after-effects-mcp@1.13.0`（`a-y-ibrahim/after-effects-mcp`）は **57** ツール（`22,250` 生トークン）を公開しているためです。

### 3. `hardfence` の `16KB` 切り捨ては `list-available-effects` を壊しませんか？
`16,384` バイトを超える出力はページネーションヒント付きで安全に切り捨てられるため、無防備な `maxResults: 5000` 呼び出しがコンテキストを破壊するのを防げます。`maxResults` を控えめ（`50`–`100`）に保つか、可逆圧縮が必要な場合は **Terse** を併用してください。

### 4. エージェントは `start-render` と `render-aerender` のどちらを呼ぶべきですか？
`render-aerender` を優先してください。保存済み `.aep` に対してバックグラウンドのヘッドレス `aerender` プロセスを起動し、After Effects UI や CEP Bridge パネルをブロックせずに `render-status` で進捗をポーリングできます。

---

## 関連ベンチマークとナビゲーション

- **フラッグシップ総合表**：[50 MCP ツール実測ベンチマーク総覧](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[動画・クリエイティブ系 MCP トークンベンチマーク](../roundups/video-mcp-token-benchmark.md)
- **同カテゴリのポストプロダクションツール**：[Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **言語切り替え・一覧**：[English](../../en/tools/after-effects.md) | [簡体字中国語](../../zh-CN/tools/after-effects.md) | [日本語ベンチマーク一覧](../index.md)
