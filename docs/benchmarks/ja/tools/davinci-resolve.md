[English](../../en/tools/davinci-resolve.md) | [簡体字中国語](../../zh-CN/tools/davinci-resolve.md) | [日本語ベンチマーク一覧](../index.md)

# DaVinci Resolve MCP トークン実測ベンチマーク：37個のマルチプレクサ、1ターンあたり39,780トークン、そして静的最小化が破綻する理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Blackmagic Design の DaVinci Resolve に AI エージェントを直接接続すると、ポストプロダクションの自動化は劇的に変わります。使い捨ての `DaVinciResolveScript` ボイラープレートを手書きすることなく、32 トラックにわたるクリップ属性の照会、FCPXML インポートの検証、Color ページのグレード複製、Fairlight オーディオマッピングの検査まで実行できます。しかし、トークンメーターを確認した瞬間に現実を突きつけられます。**実際の macOS 編集ワークステーションでは、`davinci-resolve` 単体（わずか 37 ツール）だけで初回ターンに 39,780 入力トークンを消費します**。ツールあたりの平均は **1,075 トークン**に達し、50 ツールの MCP ベンチマーク全体でも屈指の高密度スキーマとなっています。

さらに重要な点として、`davinci-resolve` には安易なトークン削減アドバイスを破綻させる罠が潜んでいます。**スキーマ肥大化の原因は JSON Schema の `$defs` や構造的ネストではなく、英語の `description` 文字列に詰め込まれた巨大なアクション解説カタログにある**のです。説明文を機械的に切り捨ててしまうと、モデルが Resolve を安全に操作するために不可欠な `action` 名やパラメータ規則まで失われてしまいます。

> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence) の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: `io.github.mikaozhao-dot/hardfence`）。本ベンチマークでは以下のすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリ URL を公平に評価しています。また、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 要件、Web UI やリモート HTTP/OAuth プロキシ非対応、Terse のような可逆構造化エンコードではなく `16KB` でのハード切り捨てを行う点）も明記しており、すべてのローカル計測値は `uvx hardfence mcp-audit` によりオフラインで再現できます。

---

## 計測出典と主要実測メトリクス

- **データソース**：**実機ワークステーション実測**（`local_measured`）
- **根拠リファレンス**：Antigravity ワークステーションのローカル MCP キャッシュ（`~/.gemini/antigravity/mcp/davinci-resolve/*.json`、キャッシュ済み 37 ツール定義）を対象に、`hardfence` の決定論的トークン推定式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で計測。
- **肥大化診断タグ**：`Verbose prose`（冗長な自然言語記述）、`Metadata noise`（メタデータノイズ）、`Tool sprawl`（ツールの乱立）

| メトリクス | 実測値 | 補足 |
| :--- | :---: | :--- |
| **公開ツール数（`tool_count`）** | **37** | ドメイン別に統合された 37 個のアクションマルチプレクサ |
| **生スキーマ初回コスト（`raw_tokens`）** | **39,780 tok/ターン** | キャッシュ未命中または新規セッション時に毎ターン先頭へ注入 |
| **ツールあたり平均（`avg_tokens_per_tool`）** | **1,075 tok** | 常駐 5 サーバー構成の中でツールあたり平均が最大 |
| **静的スキーマ最小化後（`minified_tokens`）** | **3,411 tok/ターン** | 生サイズ比 `-91.4%` だが、*description 内の action 解説が消滅* |
| **`hardfence mcp-diet` 折り畳み後（`folded_tokens`）** | **387 tok/ターン** | 固定の `mcp_discover` + `mcp_invoke` マイクロカーネル（**-99.0%**） |

実際の編集現場では、DaVinci Resolve が単独で動くことは稀です。オフライン実測した **常駐 5 サーバーのワークステーション基準**（合計 **193 ツール = `99,331` tok/ターン → `387` tok/ターン、`99.6%` 削減**）では、`davinci-resolve`（`37` ツール / `39,780` tok）と `libtv`（`70` ツール / `38,413` tok）の 2 つだけでコールドスタート負荷の約 79% を占めており、残りを `chrome-devtools`（`33` ツール / `9,165` tok）、`editroom`（`44` ツール / `8,502` tok）、`gbrain`（`9` ツール / `3,471` tok）が構成します。さらにローカルの `comfy-mcp`（`39` ツール ≈ `19,341` tok/ターン）を追加すると、1 クリップも検査しないうちに 1 ターン目の負荷が **118,000 トークン**を突破します。

---

## アーキテクチャ深掘り：説明文にマニュアルを詰め込んだマルチプレクサ

1 操作ごとに 1 エンドポイントを登録する細粒度 CRUD 型 MCP サーバーとは異なり、`davinci-resolve` は数百もの Resolve Scripting API 呼び出しを **37 個のドメイン別マルチプレクサ**（`timeline`、`resolve_control`、`media_analysis`、`media_pool`、`timeline_item_color`、`fusion_comp`、`render`、`gallery_stills` ほか 29 ツール）に集約しています。ほぼすべてのツールが、以下の共通した 2 フィールド構成をとります。

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

`params` が型指定のない `object | null` ラッパーであるため、JSON Schema のプロパティ構造自体にはパラメータ情報がほとんど含まれません。その代わり、サーバー実装者は有効なアクション一覧、戻り値オブジェクトの形式、Resolve 19.x と 21.x の挙動差、安全上の注意事項まで、すべて各ツールの `description` 文字列へ直接埋め込んでいます。

### `davinci-resolve` で最も重いツール Top 5

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 役割と肥大化の根本原因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6,142** | **96** | **21,677 文字に及ぶ超長文 docstring**。約 55 以上のタイムライン操作（トラック追加/削除/ロック、`clip_where`、非破壊編集 `create_variant_from_ranges` / `ripple_insert`、文字起こしベースカット `get_transcript` / `propose_cuts` / `apply_cuts`、XML/AAF/FCPXML/DRP 読み込み `import_timeline_checked`、Fairlight 音声確認 `safe_set_audio_properties`、SMPTE フレームレート警告）を内包。 |
| 2 | `resolve_control` | **3,342** | **88** | アプリのライフサイクル管理（`launch(headless?)`、`runtime_mode`、`get_version`）、バックグラウンドの `job_status` ポーリング、`api_truth` バージョン別仕様照会、UI ページ切り替えを担当。 |
| 3 | `media_analysis` | **3,036** | **94** | プロジェクト単位のメディア解析、ビジョン・文字起こし上限管理（`get_caps`、`set_caps_preset`、`get_ai_governance`）、永続バッチ処理（`start_batch_job`、`run_batch_job_slice`）、`commit_vision`、知覚レイヤー（`strata_run`、`take_diff`、`cut_candidates`）、ストーリービート計画（`plan_story_beats`）。 |
| 4 | `media_pool` | **2,605** | **94** | メディアプール階層管理、Resolve 21.1 ネイティブのマルチカム生成（`create_multicam_clip`）、最大 32 トラックのタイムライン構築（`create_timeline_from_clips`）、フォルダ削除、保護付き `safe_*` / `*_checked` ラッパー群。 |
| 5 | `timeline_item_color` | **2,242** | **98** | Color ページのグレーディング操作（`grade_evidence_base`、`safe_set_cdl`、`safe_copy_grade`、`safe_apply_drx`、`apply_trace_plan`、`safe_export_lut`）、Magic Mask v2 の HITL 介入（`create_magic_mask`）、カラーグループ、1 始まりの `NodeIndex` と 0 始まりの `item_index` の混同防止警告。 |

*（次点のツール群も依然として重厚です：`fusion_comp` が生 `1,899` / 最小化後 `88`、`render` が `1,838` / `93`、`timeline_frame` が `1,649` / `99`、`timeline_item` が `1,623` / `98`、`media_pool_item` が `1,510` / `86` となっています。）*

### 静的最小化のパラドックス：なぜ `39,780 → 3,411` で実用性が壊れるのか

静的スキーマ最小化（`minify_tool_schema()`）を適用すると、`davinci-resolve` は **91.4%** も圧縮されます（`39,780 → 3,411` トークン、`timeline` は `6,142` から `96` トークンへ縮小）。**しかし、この数値を鵜呑みにしてはいけません。** 静的最小化が `description` を約 120 文字に切り詰めると、`timeline` は単なる `{action: string, params: object}` になり、有効な `action` 名のリストが完全に消滅します。結果としてエージェントはアクション名を推測するしかなくなり、エラー調査のために余計なターンを大量消費してしまいます。

対照的に、遅延 BM25 折り畳み（`hardfence mcp-diet`）は 37 ツールすべてを **387 トークン**の 2 ツール構成マイクロカーネル（`mcp_discover` + `mcp_invoke`）の背後に格納します。エージェントが実際にタイムライン編集を行うときだけ、`mcp_discover` が **切り詰めなしの完全な `timeline` スキーマ**をオンデマンドで取得します。さらにサーバー自体が `timeline(action="action_help", params={"name": "<action>"})` による詳細な引数ヘルプと実例提供を備えているため、モデルを盲目にすることなく初回コストをほぼゼロに抑えられます。

---

## 2 レイヤーコスト分解と Resolve 実務ワークフローの破綻パターン

### レイヤー 1：初回スキーマ課税と 5 分間の Prompt Cache 崩壊

Anthropic や OpenAI の Prompt Caching を有効にしていても、インタラクティブな DaVinci Resolve セッションではキャッシュ局所性が日常的に崩壊します。

1. **Deliver 書き出しや AI ジョブ中の TTL 失効**：標準的なプロンプトキャッシュは **5 分間**操作がないと期限切れになります。ProRes の書き出し待ち、`transcribe_audio` の実行、あるいは `detect_scene_cuts` の完了を待つだけで 5 分は容易に超過し、キャッシュ済みだった `39,780` トークン（または 5 サーバー構成の `99,331` トークン）のプレフィックスが無効化されます。次の 1 行の指示で全額キャッシュ書き込み課金が再発生します。
2. **ホスト再起動とヘッドレスモード切り替え**：フリーズ後の Resolve 再起動や `resolve_control` でのモード変更によってブリッジが再初期化されると、ツール登録のわずかな変化でプレフィックスハッシュが一致しなくなります。
3. **サブエージェントの並列起動**：文字起こし確認やレンダープリセット検査のためにサブエージェントを起動するたび、各サブエージェントが `39,780` トークンのコールドスタートを毎回やり直すことになります。

### レイヤー 2：実行時 `tools/call` ペイロードの雪だるま現象と API の癖

ツール呼び出しが始まると、Resolve の状態ダンプと API 固有の制約が会話履歴を急速に膨張させます。

- **Base64 と DRX のレスポンス埋め込み**：`gallery_stills.grab_and_export` のスキーマには、ファイルデータがレスポンスへ直接インライン展開されること（`DRX` はテキスト、画像は `base64`）と、再生中は `PLAYBACK_ACTIVE` で拒否されることが明記されています。
- **巨大なタイムライン配列と文字起こし配列**：`timeline.get_items`、`timeline.probe_timeline_structure`、`timeline.get_transcript`、`folder.get_clips` はクリップ境界、マーカーメタデータ、単語単位の文字起こしを含む巨大な配列を返し、それが後続のすべてのターンで再送信されます。
- **サイレントな Resolve API の癖によるリトライループ**：`timeline.safe_set_audio_properties` には Resolve のスクリプティング API が Volume・Pan・EQ の書き込みを無言で無視し `known_limitation` を返すことが警告されています。また `timeline.probe_timeline_structure` は WAV 音声の読み込みがタイムライン fps とは無関係にプロジェクトの読み込みフレームレートを固定してしまう罠を警告し、`timeline_item_color.create_magic_mask` は手動 UI クリックを要する `needs_hitl` を返します。仕様を誤解するたびに、巨大なスキーマと履歴を抱えたまま複数ターンのデバッグループが発生します。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

ローカル NLE ブリッジからリモート SaaS 連携まで、すべての制約を単一ツールで満たせるわけではありません。実在し検証可能な 6 つのアプローチの比較は以下のとおりです。

| ソリューション | 主な対象レイヤー | 転送方式と実行環境 | 実測・公開されている効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1 (`tools/list`) | マネージド API / `mcp_toolset`（ローカルプロキシ不要） | 初回トークンを **約 85%** 削減（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | ローカルプロキシ管理が不要で、サーバー側の Prompt Cache 境界を維持 | Anthropic API と Claude Code 専用（Cursor、Codex CLI、Antigravity では利用不可）。レイヤー 2 の返却圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | レイヤー 1 + 任意でレイヤー 2 (`--shrinkfit`) | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | スキーマを **70%–97%** 削減。`--shrinkfit` で `>20,000` 文字を圧縮 | リモート HTTP/SSE/OAuth に対応。`low`/`medium`/`high`/`max` の調整や復元可能な `--shrinkfit` | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインのセッション課金診断やキャッシュ崩壊解析機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ | `stdio`、`streamable-http`、`sse`（Go デーモン + Web UI） | BM25 による高い初回削減。クライアントの 40/128 ツール上限を回避 | Tool Poisoning Attack (TPA) 隔離や SARIF スキャン連携。`stdio` と HTTP/SSE を統合 | デーモン管理、Web UI、隔離承認フローはソロ編集者には運用負荷が重い。レイヤー 2 の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1（ワークスペース分離） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 手動でのワークスペース分割粒度に依存 | Resolve 編集用とコーディング用などを分離できる Web GUI とツール単位トグル | Docker / Node.js + DB 構成が重い。有効なワークスペース内での自動ターン毎 BM25 折り畳みなし。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **レイヤー 2** (`tools/call`) | `stdio` 専用（Python `terse-mcp`） | GitHub API 応答 **59.1%** 削減、冗長 JSON **40%–80%+** 削減、MCP 結果コスト **22.6%** 削減 | `__terse_dict__` + `__terse_table__` による完全可逆シリアライズでクリップ/マーカー項目を 100% 保持 | **レイヤー 1 の `tools/list` は折り畳まない**（`39,780` tok/ターンはそのまま残るため、レイヤー 1 ツールとの併用が前提） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（著者開発）* | レイヤー 1 + `16KB` 上限 + 監査 | `stdio` 専用（純 Python `>=3.11` 標準ライブラリ、依存関係 0） | Resolve で **99.0%** 削減（`39,780 → 387`）。5 サーバー環境で **99.6%** 削減（`99,331 → 387`） | 外部依存ゼロかつ AST 監査でネットワーク通信ゼロ。`<0.2ms` BM25 折り畳み + `token-autopsy` キャッシュ解析 | **`stdio` 専用**（Web GUI、Streamable HTTP、OAuth 非対応）。Python `>=3.11` 必須。Terse 型可逆エンコードではなく `16KB` でのハード切り捨て |

*エンジニアリング上のヒント：* `davinci-resolve` の `timeline.get_items` や `media_analysis` は反復構造の濃い配列を返すため、**レイヤー 1 折り畳みツール（`mcp-diet` や `mcp-compressor`）の下に `Terse` を重ねる構成**にすると、初回コストを `387` トークンに抑えつつ巨大なタイムライン JSON 応答も可逆かつコンパクトに保てます。

---

## 60 秒セルフ監査とシナリオ別選定ガイド

### オフライン 60 秒で Resolve 環境を計測する

ローカルで DaVinci Resolve を起動した状態（MCP ブリッジが `tools/list` に応答できる状態）で、以下の読み取り専用コマンド（外部ネットワーク通信ゼロ）を実行してください。

```bash
# 1. サーバー別・ツール別のコールドスタート tools/list トークン負荷を計測
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費内訳を特定（キャッシュ崩壊 vs レイヤー 2 肥大化）
uvx hardfence autopsy --days 7

# 3. 任意：.mcp.json 内のローカル stdio サーバーを 387 tok/ターンへ折り畳む
uvx hardfence mcp-diet enable --config .mcp.json
```

### 選定ガイド

- **Claude Code / Anthropic API のみを使い、中間プロセスを増やしたくない場合**：`davinci-resolve` や補助クリエイティブサーバーに `defer_loading: true` を設定します。
- **ローカルの Resolve とリモート HTTP/OAuth チームサーバーを併用する場合**：**Atlassian Labs `mcp-compressor`**（大きなタイムライン照会向けに `--shrinkfit` を有効化）を採用します。
- **信頼性の未検証なコミュニティ製 MCP プラグインと混在させる場合**：BM25 折り畳みと TPA 隔離を兼ね備えた **`mcpproxy-go`** を使用します。
- **30 ターン以上にわたる `timeline.get_items` や文字起こしループが重い場合**：レイヤー 1 折り畳みプロキシと **`Terse`** を併用するか、タイムライン全体のダンプではなく `clip_where` で条件絞り込みを行います。
- **ローカルの複数クライアント環境（Cursor + Claude Code + Codex）で依存なし `stdio` 折り畳みとキャッシュ崩壊診断を行いたい場合**：**`hardfence`（`mcp-diet` + `token-autopsy`）** を使用します。

---

## よくある質問（FAQ）

### 1. なぜ `davinci-resolve` はわずか 37 ツールで 39,780 トークン（平均 1,075）も消費するのですか？
37 ツールすべてが `{action, params}` 形式のアクションマルチプレクサになっており、約 55 以上のサブコマンド、パラメータ仕様、バージョン注記、安全ガードレールが長い自然言語の `description` 文字列へ詰め込まれているためです。`timeline` 単体でも `21,677` 文字（`6,142` トークン）に達し、上位 5 ツールだけでサーバー全体の生トークン `39,780` のうち `17,367` トークンを占めています。

### 2. 静的最小化で 39,780 → 3,411 トークン（-91.4%）に減らせるなら、そのまま最小化すればよいのでは？
静的最小化は `davinci-resolve` が有効な `action` 名や `params` キーを記載している自然言語の `description` ブロックごと削除してしまいます。`mcp_discover` や `get_tool_schema` による遅延 BM25 検出を使えば、普段の初回コストを `387` トークンに抑えつつ、実際に編集やカラーグレーディングを行うときだけ `timeline` や `timeline_item_color` の完全な非切り詰めドキュメントを読み込めます。

### 3. Prompt Caching を有効にしているのに、Resolve セッションが上限に達しやすいのはなぜですか？
長時間の Deliver 書き出し、`transcribe_audio` のバッチ処理、あるいは Color ページでの手動グレーディング作業は、Prompt Cache の 5 分間 TTL を容易に超えてしまいます。キャッシュが切れるか Resolve の再起動でツール状態が変わると、次のプロンプトで `39,780` トークン（5 サーバー環境では `99,331` トークン）に対して再びキャッシュ書き込み料金が発生します。

### 4. `hardfence mcp-diet` は base64 スチル書き出しや巨大な `get_transcript` ダンプによるコンテキスト溢れを防げますか？
はい、ハード上限によって防止できます。`mcp-diet` は肥大化した `tools/call` 結果に対して決定論的な `16KB`（`16,384 B`）の切り捨てガードレールとページネーションヒントを適用します。ただし、`16KB–50KB` 規模のタイムライン配列を 100% 可逆で完全保持したい場合は、**Terse** を併用するか、インライン base64 スチルではなく `folder_path` によるファイル書き出しを指定してください。

---

## 関連ベンチマークとナビゲーション

- **フラッグシップ総合表**：[50 MCP ツール トークン実測ベンチマーク総覧](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[動画・クリエイティブ系 MCP トークンベンチマーク](../roundups/video-mcp-token-benchmark.md)
- **同カテゴリの NLE・制作ツール**：[EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **言語切り替え・一覧**：[English](../../en/tools/davinci-resolve.md) | [簡体字中国語](../../zh-CN/tools/davinci-resolve.md) | [日本語ベンチマーク一覧](../index.md)
