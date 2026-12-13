[English](../../en/tools/comfy-mcp.md) | [簡体字中国語](../../zh-CN/tools/comfy-mcp.md) | [日本語ベンチマーク一覧](../index.md)

# ComfyUI MCP (`comfy-mcp`) トークン実測ベンチマーク：39ツール、1ターンあたり約19,341トークン、上流が経験した109 KB出力上限クラッシュ

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


`comfy-cli` を MCP サーバーでラップすると、ComfyUI のノードパイプラインがエージェント駆動の画像・動画生成ファクトリーへと変わります。テンプレート検索、`object_info` ノード配線の検査、ワークフロースロットの書き換え、グラフ検証、`prompt_id` ジョブのポーリングまで Claude Code や Cursor から直接実行できます。しかしその代償として、**`comfy-mcp` を有効にするだけで 39 ツール・1 ターンあたり約 19,341 入力トークン**（ツールあたり平均 `496` トークン）が既存 MCP スタックへ上乗せされます。

常駐 5 サーバーのワークステーション基準（`davinci-resolve` `37` / `39,780`、`libtv` `70` / `38,413`、`chrome-devtools` `33` / `9,165`、`editroom` `44` / `8,502`、`gbrain` `9` / `3,471` = **合計 `193` ツール / `99,331` tok/ターン**）に `comfy-mcp` を追加すると、6 サーバー合計は **`232` ツールに達し、1 フレームも生成しないうちに `118,000` トークン（`118,672` tok/ターン）を突破します**。さらに象徴的なのは、`comfy-mcp` 自身のスキーマがレイヤー 2 出力上限の重要性を物語っている点です。かつて `discover` ツールのデフォルト出力が約 `63 KB`（整形後 `~109 KB`）を返して `MAX_MCP_OUTPUT_TOKENS` を突き破り、クライアントをクラッシュさせていた事実が明記されています。

> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence) の開発者です（MITライセンス、PyPI: `hardfence v1.1.3`、Official MCP Registry: `io.github.mikaozhao-dot/hardfence`）。本ベンチマークでは以下のすべての代替ソリューションについて、実際の強み・トレードオフ・リポジトリ URL を公平に評価しています。また、`hardfence` 自身の制約（`stdio` 専用、Python `>=3.11` 要件、Web UI やリモート HTTP/OAuth プロキシ非対応、Terse のような可逆構造化エンコードではなく `16KB` でのハード切り捨てを行う点）も明記しており、すべてのローカル計測値は `uvx hardfence mcp-audit` によりオフラインで再現できます。

---

## 計測出典と二重テレメトリに関する技術注記

- **データソース**：**実機ワークステーション実測**（`local_measured`）
- **根拠リファレンス**：ローカル `stdio` 実測プローブ（`mcp_probe.probe_server` 経由で `comfy_mcp.server:main`、`comfy_mcp` v0.10.0 を実行）を用い、`hardfence` の決定論的トークン推定式（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で計測。
- **肥大化診断タグ**：`Verbose prose`（冗長な自然言語記述）、`Deep schemas`（深いスキーマネスト）、`Metadata noise`（メタデータノイズ）

| メトリクス | 実測値 | 補足 |
| :--- | :---: | :--- |
| **公開ツール数（`tool_count`）** | **39** | `comfy-cli` のテンプレート、`object_info`、スロット、ジョブ、出力をラップ |
| **初回生トークン（固定ベンチマーク値）** | **≈ 19,341 tok/ターン** | R2 ワークステーション基準（ツールあたり平均 `496` tok、6 サーバー構成で `>118,000`） |
| **静的スキーマ最小化後（`minified_tokens`）** | **3,909 tok/ターン** | ローカル `comfy_mcp` v0.10.0 ライブスナップショット基準（実測生値 `17,510` 比 `-77.7%`） |
| **`hardfence mcp-diet` 折り畳み後（`folded_tokens`）** | **387 tok/ターン** | 固定の `mcp_discover` + `mcp_invoke` マイクロカーネル（`19,341` 比 **-98.0%**） |

*テレメトリと計測手法の注記：* 固定化されたワークステーションベンチマークスイートでは、`comfy-mcp` は **`39` ツール ≈ `19,341` tok/ターン**（ツールあたり平均 `496`、折り畳み後 `387` で `-98.0%`、5 サーバー `99,331` トークン構成を `118,672` / `>118,000` tok/ターンへ押し上げ）として計上されています。ローカルにインストールされた `comfy_mcp` v0.10.0 パッケージを再実測すると、同一 `39` ツールで **`17,510` 生トークン（最小化後 `3,909` トークン）**が得られ、下記の最も重いツール Top 5 の数値はこの v0.10.0 ライブスナップショットから直接取得しています。

---

## アーキテクチャ深掘り：`comfy-cli` ラッパー、テンプレートギャラリー、スロット上書き契約

`comfy-mcp` は `comfy-cli` の機能をワークフローライフサイクルに沿って 39 ツールとして公開しています。テンプレート探索（`search_templates`、`get_template`、`fetch_template`、`discover`）、ライブノード検査（`nodes`、`node_dependencies`、`workflow_deps`）、フロントエンド JSON パラメータ化（`list_workflow_slots`、`set_workflow_slot`、`vary_workflow`、`validate_workflow`）、実行・運用（`run_workflow`、`run_template`、`job`、`free_memory`、`get_logs`）、モデル・出力管理（`search_models`、`download_model`、`fetch_outputs`）から構成されます。

構造的 `$defs` が主因の `libtv` とは異なり、`comfy-mcp` のレイヤー 1 肥大化は詳細な `Args:` / `Gotchas:` / `Freshness:` 注意書きを含む長文 docstring と、マルチモード検索パラメータおよび二重の上書きスキーマ（`"ADDR=VALUE"` 文字列と構造化 `$defs` オブジェクト）に起因します。

### `comfy-mcp` で最も重いツール Top 5（`comfy_mcp` v0.10.0 ライブ実測）

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 役割とスキーマ肥大化の要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **`2,401` 文字の docstring** で `comfy templates ls`（約 558 行のギャラリー）をラップ。2 段階のフレーズ/全単語一致、有料の `API` タグ付きクラウドテンプレートを除外する `exclude_api`、24 時間キャッシュ鮮度警告を記述。 |
| 2 | `nodes` | **770** | **259** | マルチモードの `object_info` カタログ検査ツール（`search`、`get`、`list`、`upstream`、`downstream`、`path`、`types`、`categories`）であり、**13 個のパラメータ**（`action`、`query`、`name`、`produces`、`accepts`、`category`、`pack`、`label`、`limit`、`from_type`、`to_type`、`max_depth`、`max_paths`）を持つ。 |
| 3 | `set_workflow_slot` | **719** | **213** | フロントエンド形式ワークフローのスロットを書き換えるツール（`comfy workflow set-slot`）。`json.loads` による型変換が走る `"ADDR=VALUE"` 文字列と、`"true"` や `"123"` を文字列のまま保持する構造化 **`$defs/SlotOverride`**（`address`、`value`）の双方に対応。 |
| 4 | `vary_workflow` | **719** | **237** | フロントエンドワークフロー全体でスロット値リストを組み合わせ、構造化 **`$defs/SlotVariants`**（`address`、`values`）または `"ADDR=[...]"` 経由でバッチ変体 JSON を生成（`comfy workflow vary`）。 |
| 5 | `run_workflow` | **694** | **112** | **`2,013` 文字の docstring** で `comfy run --workflow` をラップ。同期 `wait` と非同期 `prompt_id` ポーリング（`job`）、`110s` クライアントタイムアウト上限、`confirm_spend` 課金確認、`get_logs` による OOM デバッグを解説。 |

---

## 2 レイヤーコスト分解：ComfyUI の実務失敗モード

### レイヤー 1：初回 docstring 課税と重い生成中のキャッシュ失効

**約 `19,341` tok/ターン**（v0.10.0 ライブ実測では `17,510`）の時点で、`comfy-mcp` はワークフローを 1 つ選ぶ前から 200k コンテキストの約 10% を消費します。さらに `run_workflow` には `110s` の待機上限が明記されており、Wan や Flux などの重い動画拡散ワークフローでは **5 分**を日常的に超える非同期 `job` ポーリングへ移行します。生成に 6〜10 分かかったり、VRAM OOM で `restart_comfyui` + `free_memory` が必要になったりすると、上流の 5 分間 Prompt Cache が失効し、次の `job(action="status")` や `get_logs` ターンで `19,341` トークン（6 サーバー構成なら `>118,000` トークン）に対して再びキャッシュ書き込み料金が発生します。

### レイヤー 2：上流ドキュメントが証明した出力上限クラッシュ事故

`comfy-mcp` は、レイヤー 2 の出力上限がいかに重要かを示す MCP エコシステム屈指の一次証言を残しています。`comfy_mcp` v0.10.0 の `discover` ツールの docstring には次のように記されています。

> *「従来のデフォルトでは 35 個のスキーマ本体すべてを返却しており、CLI 生出力で約 63 KB、整形後は約 109 KB に達して標準上限を超過し、デフォルト設定のままではツール自体が呼び出し不能になっていた（`comfy-cli 1.15.0` で計測）。」*

MCP クライアントは `MAX_MCP_OUTPUT_TOKENS`（通常 `25,000` トークン）を超えると JSON の途中で強制切り捨てを行うため、巨大な応答は破損して届きます。さらに日常の ComfyUI セッションでは以下の 3 つのレイヤー 2 リスクが頻発します。

1. **ページネーションなしのカタログ・ノードグラフダンプ**：約 558 行のギャラリーに対する `search_templates` や、多数のカスタムノードパックを入れた環境での `nodes(action="list")`（`object_info`）は、数十キロバイトのノード定義で履歴を埋め尽くします。
2. **インライン base64 画像プレビュー**：`url_only=True` や `out_dir` によるディスク出力ではなく `fetch_outputs(inline_images=True)` を呼ぶと、`_INLINE_IMAGE_MAX_BYTES` 上限まで許容される base64 画像ペイロードが会話履歴へ直接注入されます。
3. **検証の死角によるリトライループ**：`validate_workflow` は 4 つの死角を明示しています。`(1)` 必須入力の欠落、`(2)` `COMFY_DYNAMICCOMBO_V3` サブ入力、`(3)` 旧 UI エクスポート JSON で `non_node_key` 警告を見落とすとノード検査ゼロで `valid: true` になる問題、`(4)` VRAM 確保量・OOM の予測不可、の 4 点です。加えて `set_workflow_slot` の `"6.text=true"` 記法は `$defs/SlotOverride` を使わないと `json.loads` で真偽値へ暗黙変換されるため、肥大化した JSON を抱えたまま複数ターンのやり直しが発生します。

`hardfence mcp-diet` は 39 ツールすべてを `19,341` tok/ターンから **`387` tok/ターン（`-98.0%`）** へ折り畳み、`set_workflow_slot` や `validate_workflow` のスキーマを必要なときだけ完全な形で読み込みます（静的最小化のように `Gotchas:` 警告を消し去りません）。さらに未制限の `object_info` ダンプに対しては `16KB`（`16,384 B`）の決定論的切り捨てレールとページネーションヒントを適用します。

---

## 6 つの MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 転送方式と実行環境 | 実測・公開されている効果 | 主な強み | 率直なトレードオフ |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | レイヤー 1 (`tools/list`) | マネージド API / `mcp_toolset`（ローカルプロキシ不要） | 初回トークンを **約 85%** 削減（[Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)） | ローカルプロキシプロセス不要でサーバー側の Prompt Cache 境界を維持 | Anthropic API と Claude Code 専用（Cursor、Codex CLI、Antigravity 非対応）。レイヤー 2 の応答切り捨て・圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | レイヤー 1 + 任意でレイヤー 2 (`--shrinkfit`) | `stdio`、`streamable-http`、`sse` + OAuth（Rust + Python/TS） | スキーマを **70%–97%** 削減。`--shrinkfit` で `>20,000` 文字を圧縮 | リモート HTTP/SSE/OAuth に対応（クラウド GPU ポッド上の ComfyUI ゲートウェイに有効）。復元可能な `--shrinkfit` | コンパイル済み Rust/PyO3/napi-rs バイナリが必要。オフラインのセッション課金・キャッシュ崩壊診断機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | レイヤー 1 + セキュリティ | `stdio`、`streamable-http`、`sse`（Go デーモン + Web UI） | BM25 による高い初回削減。Cursor 40 ツール上限を回避 | TPA 隔離と SARIF スキャン（サードパーティ製カスタムノード説明文のプロンプト注入対策に有効） | デーモン + Web UI + 隔離承認は個人のローカル生成には重い。レイヤー 2 の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | レイヤー 1（ワークスペース分離） | `stdio`、`streamable-http`、`sse`（Node.js + Docker + DB） | 手動のワークスペース分割粒度に依存 | AIGC/ComfyUI 用とコーディング用を分離できる Web GUI | Docker/Node.js + DB 構成が重い。有効な ComfyUI ワークスペース内では 39 ツールが折り畳まれない。上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **レイヤー 2** (`tools/call`) | `stdio` 専用（Python `terse-mcp`） | GitHub API 応答 **59.1%** 削減、冗長 JSON **40%–80%+** 削減、MCP 結果コスト **22.6%** 削減 | `__terse_dict__` + `__terse_table__` の可逆シリアライズで `search_templates` / `nodes` の反復 JSON 配列を圧縮 | **レイヤー 1 の `tools/list` は折り畳まない**（レイヤー 1 ツールと併用しない限り `19,341` tok/ターンがそのまま残る） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *（著者開発）* | レイヤー 1 + `16KB` 上限 + 監査 | `stdio` 専用（純 Python `>=3.11` 標準ライブラリ、依存関係 0） | `comfy-mcp`（`39` ツール）で **98.0%** 削減（`19,341 → 387`）。5 サーバー環境で **99.6%** 削減（`99,331 → 387`） | 外部依存ゼロかつ AST 監査でネットワーク通信ゼロ。`<0.2ms` BM25 折り畳み + `16KB` 安全上限 + `token-autopsy` | **`stdio` 専用**（Web GUI、Streamable HTTP、OAuth 非対応）。Python `>=3.11` 必須。可逆 Terse エンコードではなく `16KB` ハード切り捨て |

---

## 60 秒セルフ監査とシナリオ別選定ガイド

### ComfyUI MCP の負荷をオフライン計測する

```bash
# 1. comfy-mcp と全ローカルサーバーのコールドスタート tools/list 負荷を計測
uvx hardfence mcp-audit

# 2. 過去ログから、生成中の 5 分キャッシュ TTL 崩壊とレイヤー 2 ダンプのどちらが主因か確認
uvx hardfence autopsy --days 7

# 3. .mcp.json 内のローカル stdio MCP サーバーを 387 tok/ターンへ折り畳む
uvx hardfence mcp-diet enable --config .mcp.json
```

### 選定ガイド

- **リモートクラウド GPU 上の ComfyUI に Streamable HTTP / SSE / OAuth で接続する場合**：**Atlassian Labs `mcp-compressor`**（`--shrinkfit` 有効化）または **`mcpproxy-go`** を選択します。
- **純粋な Claude Code / Anthropic API ワークフローの場合**：`comfy-mcp` に `defer_loading: true` を有効化します。
- **フィールドを一切落とさず大量の `nodes` / `search_templates` JSON を閲覧したい場合**：レイヤー 1 折り畳みプロキシの下に **`Terse`** を重ね、`fetch_outputs` では `inline_images=True` を避けて `url_only=True` または `out_dir` を指定します。
- **Cursor / Claude Code / Codex を使うローカルワークステーション（`comfy-mcp` + DaVinci Resolve + LibTV）の場合**：**`hardfence`（`mcp-diet` + `token-autopsy`）** でマルチサーバー構成全体を `387` トークン/ターンに固定します。

---

## よくある質問（FAQ）

### 1. なぜベンチマーク表では `comfy-mcp` が 39 ツール ≈ 19,341 tok/ターンなのに、v0.10.0 の実測では 17,510 トークンなのですか？
`19,341` tok/ターンは 6 サーバー構成が `118,000` tok/ターンを超える根拠となっている固定ワークステーション R2 基準値です（平均 `496`、折り畳み後 `387` で `-98.0%`）。ローカルに導入された `comfy_mcp` v0.10.0 ホイールを直接再実測すると、リリース間の軽微なスキーマ・docstring 更新により同一 `39` ツールで `17,510` 生トークン（最小化後 `3,909`）が計測されます。

### 2. なぜ `comfy-mcp` に単純な静的最小化だけを使うべきではないのですか？
`validate_workflow`（`1,259` 文字の docstring）や `set_workflow_slot` には、4 つの検証の死角、`110s` タイムアウト、`$defs/SlotOverride` を使わない場合の `json.loads` による文字列から真偽値への暗黙変換など、重要な落とし穴が自然言語で記述されています。`mcp-diet` なら初回コストを `387` トークンに保ちつつ、エージェントが該当ツールを発見したときだけ完全な `Gotchas:` 注記を提供できます。

### 3. 過去に `comfy-mcp` 自身の `discover` ツールが出力上限に衝突したのはなぜですか？
`comfy_mcp` v0.10.0 の説明にある通り、デフォルトで 35 個の CLI スキーマ本体を一括返却すると生データで約 `63 KB`（整形後 `~109 KB`）に達し、`MAX_MCP_OUTPUT_TOKENS`（`25,000`）を超えて JSON が途中で切断されたためです。`hardfence` の `16KB` レールは、`nodes` や `search_templates` での同様の無制限ダンプを未然に防ぎます。

### 4. `run_workflow` と `fetch_outputs` のループでさらにトークン消費を抑えるにはどうすればよいですか？
無料のローカルテンプレートを探す際は必ず `exclude_api=True` を指定し、スロット変更には生文字列ではなく `$defs/SlotOverride` オブジェクトを用い、`fetch_outputs` では base64 肥大化を招く `inline_images=True` ではなく `out_dir` または `url_only=True` を指定してください。さらに初回スキーマを `387` トークンへ折り畳めば、5 分超の拡散レンダリング後でも `19,341+` トークンのキャッシュミス課金を回避できます。

---

## 関連ベンチマークとナビゲーション

- **フラッグシップ総合表**：[50 MCP ツール トークン実測ベンチマーク総覧](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較**：[動画・クリエイティブ系 MCP トークンベンチマーク](../roundups/video-mcp-token-benchmark.md)
- **同カテゴリの AIGC・3D ツール**：[LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **言語切り替え・一覧**：[English](../../en/tools/comfy-mcp.md) | [簡体字中国語](../../zh-CN/tools/comfy-mcp.md) | [日本語ベンチマーク一覧](../index.md)
