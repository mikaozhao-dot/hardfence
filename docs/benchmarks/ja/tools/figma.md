[English](../../en/tools/figma.md) | [簡体字中国語](../../zh-CN/tools/figma.md) | [日本語ベンチマーク一覧](../index.md)

# Figma MCP（`GLips/Figma-Context-MCP`）トークン消費詳細ベンチマーク：わずか 1,141 トークンの極小スキーマでも第2層でコンテキストが爆発する理由

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。絶対的な客観性を保つため、以下では6つのソリューションすべてについて実際のメリットと限界を公平に評価するとともに、「Figma MCP だけを単体で使う場合は `hardfence` の第1層折り畳みの投資対効果（ROI）が低い」という事実も率直に明記しています（`hardfence` 自体の制約である `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` 切り詰め仕様も含みます）。ローカルプローブによる全計測値は `uvx hardfence mcp-audit` でオフライン再現可能です。

Turn 1 のスキーマ重量だけを見るならば、[`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP)（`figma-developer-mcp`）は全50ツールのベンチマーク中で最も簡潔なクリエイティブ系 MCP サーバーに見えます。ローカル `stdio` での実機プローブでは、公開ツール数はわずか **2個**、合計でも **1,141 raw tokens/ターン**（ツールあたり平均 **570 トークン**）に過ぎません。

しかし、この事実から導かれる正直なエンジニアリング上の結論は次の通りです。**Figma MCP を単体で動かす場合、第1層のスキーマ折り畳みは ROI が高くありません。** `1,141 → 387` トークンへ折り畳んでも毎ターン **754 トークン（`-66.1%`）** しか節約できず、初回の `mcp_discover` 往復コストをわずかに上回る程度だからです。Figma における真のコンテキストキラーはほぼすべて **第2層（`tools/call`）**、すなわち `get_figma_data` による無制限のノードツリー走査とインスタンスオーバーライドチェーンの巨大 JSON に集中しています。

---

## 計測範囲とデータソース境界

| 評価項目 | 検証済み数値 / 出典 |
| :--- | :--- |
| **データソース** | **実機ワークステーション実測**（`local_measured`） |
| **根拠リファレンス（`evidence_ref`）** | Local stdio probe（`mcp_probe.probe_server`）：`npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **公開ツール数（`tool_count`）** | **2 ツール** |
| **生スキーマ消費量 / ターン（`raw_tokens`）** | **1,141 トークン/ターン**（ツールあたり平均 **570 トークン**） |
| **圧縮後スキーマ（`minified_tokens`）** | **541 トークン**（元の **`47.4%`** が残存、削減率 `-52.6%`） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 トークン/ターン**（生スキーマ比 **`-66.1%`**） |
| **肥大化診断タグ（`bloat_tags`）** | `Deep schemas`（深いネスト構造） |
| **トークン統一算出式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **データ出処の境界について**：本記事の `figma` に関する数値は、macOS ワークステーション上でライブ起動した `figma-developer-mcp` から実際の JSON-RPC `tools/list` 応答を直接取得して算出した**実機ワークステーション実測**値です。

---

## 第1層の内訳：単体利用の控えめさ vs. マルチサーバー環境の「限界費用ゼロ」

実測で取得した `figma.json` スナップショットの2ツールの内訳は以下の通りです。

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 残存率 | スキーマ構造と解説 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45.5%` | 8属性（`nodeId`、`imageRef`、`gifRef`、`fileName`、`needsCropping`、`cropTransform` 2D 行列、`requiresImageDimensions`、`filenameSuffix`）を持つネストされた `nodes[]` 配列 + 正規表現制約 + `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52.1%` | わずか3パラメータ（`fileKey`、`nodeId`、`depth`）；第1層は極小だが第2層の爆発半径が極めて大きい |

### Figma に第1層折り畳みを適用すべきケースと不要なケース
- **Figma 単体セッション（不要なケース）**：`1,141` トークンを `387` に圧縮しても削減幅は **754 トークン/ターン** に留まります。わずか2ツールのために `mcp_discover` の間接呼び出しステップを追加するのは、極限までコンテキストを削りたい場合を除き割に合いません。
- **マルチサーバーのワークステーション構成（有効なケース）**：UI 実装やデザインデータのゲームエンジン引き渡しでは、Figma はフロントエンドやエンジン系ツールと並行稼働します。当社の常駐5サーバー構成ベンチマーク（`davinci-resolve`：37 / `39,780`、`libtv`：70 / `38,413`、`chrome-devtools`：33 / `9,165`、`editroom`：44 / `8,502`、`gbrain`：9 / `3,471`）では **193 ツールで 99,331 トークン/ターン** を消費しており、そこに `comfy-mcp`（**39 ツール ≈ 19,341 トークン/ターン**、v0.10.0 ライブ実測 `17,510` tok）や [Unity MCP](../tools/unity.md)（`32,856` トークン）が加わります。複数サーバーを `mcp-diet` 配下にまとめれば、全サーバーが共通の **387 トークン** のマイクロカーネルを共有するため、**Figma を追加する限界第1層コストは実質 0 トークン**になります（5サーバー基準は `-99.6%`）。

---

## 第2層（Layer 2）の構造解剖：`get_figma_data` が真のコンテキストキラーである理由

`get_figma_data` は宣言だけなら **338 raw tokens** しかかかりませんが、スキーマ内の2つの設計仕様により、フロントエンド開発、Unity UI Toolkit、After Effects 連携の現場で頻繁に **第2層（`tools/call`）のコンテキスト爆発** を引き起こします。

1. **プロンプト内で `depth` 指定を明示的に非推奨にしている**：
   `figma.json` における `get_figma_data.inputSchema.properties.depth.description` の原文には次のように書かれています。
   > `"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."`
   AI モデルに対して「ユーザーから明示的に指示されない限り `depth` を使わないように」と指示しているため、複数画面を含む Figma ページやコンポーネント集の URL を渡すと、デフォルトで **深さ無制限の再帰ツリー走査** が走ります。
2. **深くネストされたインスタンスオーバーライドチェーン（`nodeId`）**：
   `nodeId` は通常の ID（`1234:5678`）だけでなく、セミコロン区切りのインスタンスオーバーライドパス（`I5666:180910;1:10515;1:10336`）も受け付けます。Auto Layout コンテナ、塗り・線・シャドウ配列、タイポグラフィスタイル、ベクタージオメトリが何重にも重なったデザインシステムでは、1回の `tools/call` で数万トークン規模の巨大 JSON ツリーが返却され、その後の React/CSS や Unity UXML 修正のたびに履歴全体がリプレイされ続けます。

### デザインからコード実装ワークフローの3段階対策
1. **URL から抽出した固有の `nodeId` と浅い `depth` を強制する**：`fileKey` だけでファイル全体を取得せず、URL の `node-id=...` を指定し、まず `depth: 2` で骨格を把握してから必要なリーフフレームだけを個別取得します。
2. **`Terse` でノードツリーを可逆圧縮する**：Figma の JSON は `id`、`name`、`type`、`layout`、`fills`、`strokes`、`style`、`children` といったキー名が大量に反復するため、**Terse**（`__terse_dict__` / `__terse_table__`）を使うとカラーコードや余白値を一切欠損させずに **40%〜80%+** 圧縮できます。
3. **`hardfence` の `16KB`（`16,384 B`）上限を最後のブレーカーにする**：誤ってページ全体を取得してしまった場合でも、200k ウィンドウを即座に圧迫するのを防ぎます。ただし、はみ出した末尾ノードは欠損せず可逆保持する Terse とは異なり、分割 `nodeId` 取得を促す形でトランケーションされる点がトレードオフです。

---

## 6つの主要な MCP トークン削減ソリューションの公平な比較

| ソリューション | 主な対象レイヤー | 対応クライアントとトランスポート | Figma MCP に対する実用価値 | 正直なトレードオフと前提条件 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層（`tools/list`） | Anthropic API と Claude Code のみ | 多数の MCP を繋いだ Claude 環境では有用；**`get_figma_data` の第2層肥大化は防げない** | Anthropic 専用；第2層レスポンス圧縮機能ゼロ |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`、Apache-2.0） | 第1層 + オプション上限 | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`、OAuth） | 多サーバー環境の第1層を `70%〜97%` 削減 + **オプション `--shrinkfit`**（>20k文字の復元可能切り詰め） | コンパイル済み Rust/PyO3/napi-rs バイナリに依存；オフラインの `token-autopsy` 履歴監査なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第1層 + セキュリティ | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`） | マルチサーバー構成での BM25 集約と TPA セキュリティ隔離 | Go デーモン＋Web UI は Figma 単体ユーザーには過剰；第2層の可逆 JSON 圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 第1層（ワークスペース隔離） | 全 MCP クライアント（`stdio`、`streamable-http`、`sse`） | バックエンド用 Workspace から Figma を切り離せる；**`get_figma_data` の JSON は縮小しない** | Docker / Node.js と DB が必須；ターンごとの折り畳みや第2層圧縮なし；上流の保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`、MIT） | **第2層（`tools/call`）** | 任意の `stdio` クライアント（多段接続可） | **Figma 単体で最高の ROI**：`get_figma_data` のノードツリーを可逆で **40%〜80%+** 圧縮 | 第1層スキーマを折り畳まない（Figma 単体 1,141 tok なら影響小、多サーバー環境では第1層折り畳みと併用必須） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`、MIT、`v1.1.3`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | 多サーバー構成での第1層限界コスト `0`（共有 `387` tok/ターン、単体 `-66.1%`）+ **`16KB` ブレーカー** + セッション監査 | **`stdio` 専用**（Web UI・HTTP・OAuth 非対応）；**Python >=3.11** 必須；Terse 型の可逆圧縮ではなく `16KB` 硬直切り詰めで末尾ノードをカット |

---

## 60秒ローカル自己監査と選定マトリクス

```bash
# 1. 現在の MCP スタック全体の中で Figma が占める第1層比率をオフライン計測する
uvx hardfence mcp-audit

# 2. 過去 7 日間の消費が第2層の get_figma_data 返却によるものか特定する
uvx hardfence autopsy --days 7
```

| Figma MCP 利用ワークフロー | 推奨ツール構成 |
| :--- | :--- |
| **Figma MCP 単体**（`1,141` tok）で複雑コンポーネントのコード化を行う | **Terse**（第2層ノードツリー可逆圧縮）+ 厳格な `nodeId` / `depth` 指定 |
| **Figma + 重量級デザイン/開発スタック**（`Chrome DevTools`、`Playwright`、`Unity`、`GitHub`） | **第1層折り畳みプロキシ（`hardfence mcp-diet` / `mcp-compressor`）+ `Terse`** の多段構成 |
| **依存ゼロのローカル `stdio` でファイル全体ダンプ事故を防ぐ安全弁** | **`hardfence`**（`16KB` 上限 + `token-autopsy` 監査、純 Python `>=3.11`） |
| **リモート HTTP/SSE デザインゲートウェイで復元可能な切り詰めが必要** | **`Atlassian mcp-compressor --shrinkfit`** |

---

## よくある質問（FAQ）

### 1. Figma MCP しか接続していない場合でも `hardfence mcp-diet` でラップすべきですか？
第1層の節約だけが目的なら通常は不要です。`1,141 → 387` の削減幅は毎ターン `754` トークンに留まり、初回利用時に `mcp_discover` の1往復が追加されるためです。`unity`（`32,856`）や `chrome-devtools`（`9,165`）などの重量級サーバーと並走させて `387` トークン/ターンの枠を共有したい場合、または `16KB` の安全ブレーカーが欲しい場合に導入してください。

### 2. なぜわずか2ツールの中で `download_figma_images`（`803` トークン）は `get_figma_data`（`338` トークン）の2倍以上重いのですか？
`download_figma_images` が `nodes[]` 配列要素内に8個のプロパティ（`nodeId`、`imageRef`、`gifRef`、`fileName`、`needsCropping`、2D `cropTransform` 行列、`requiresImageDimensions`、`filenameSuffix`）と正規表現ルール、`$schema` メタデータを入れ子で定義しているためです。対して `get_figma_data` は `fileKey`、`nodeId`、`depth` の3つのみです。

### 3. スキーマが 338 トークンしかないのに、なぜ `get_figma_data` は数ターンでコンテキストを埋め尽くすのですか？
`depth` の説明文に「ユーザーに明示されない限り使わないこと」と書かれているため、エージェントが深さ制限なしにフレーム全体や深いインスタンスオーバーライドパス（`I5666:180910;1:10515;1:10336`）を一括取得し、巨大な JSON ツリーを `tools/call` 履歴に残して毎ターン再送信するためです。

### 4. Figma の第2層レスポンス対策には `Terse` と `hardfence` のどちらを使うべきですか？
大規模コンポーネントツリー内の**すべての小ノードとスタイル情報を欠損なく保持したい場合**は、可逆構造圧縮（`40%〜80%+`）を行う **Terse** が最適です。一方、マルチサーバー `stdio` 環境で **絶対的な `16KB`（`16,384 B`）の上限ガード** とオフラインの `token-autopsy` コスト監査を行いたい場合は **`hardfence`**（または両者の併用）を選択してください。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [動画・クリエイティブ系 MCP トークン横並び比較](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP トークンベンチマーク](../tools/unity.md)
- [After Effects MCP トークンベンチマーク](../tools/after-effects.md)
- [Blender MCP トークンベンチマーク](../tools/blender.md)
- [日本語ベンチマーク一覧](../index.md)
