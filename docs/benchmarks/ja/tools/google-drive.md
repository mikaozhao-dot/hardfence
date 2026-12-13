# Google Drive MCP トークンベンチマーク：`42,764` トークン、131 ツール複合バンドルの乱立、重複エイリアススキーマ

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [簡体字中国語](../../zh-CN/tools/google-drive.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

軽量なファイルブラウザを期待して `piotr-agier/google-drive-mcp`（`@piotr-agier/google-drive-mcp@2.14.1`）をインストールすると、すぐに衝撃を受けることになります――1 ターン目から **131 ツール** を登録し、**42,764 tokens/ターン** を消費するからです。`createMcpServer()` の完全なスキーマを抽出・解析すると、**3 つの複合的なアンチパターン** が浮かび上がります。すなわち、「Drive を装った 5 製品の Google Workspace 複合バンドル」、一字一句同じ「文字通りの重複エイリアススキーマ」、そして Cursor の 40 ツール上限と OpenAI の 128 関数上限の両方を静かに破壊するツール数です。

---

## 計測元とベースライン指標

| 評価項目 | 抽出値 | 補足説明 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出** | `piotr-agier/google-drive-mcp`（コミット `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`、npm `@piotr-agier/google-drive-mcp@2.14.1`、`InMemoryTransport` 経由の `createMcpServer()`） |
| **公開ツール数** | **131** | Cursor の 40 ツール上限（3.3 倍）および OpenAI の 128 関数ハード上限を超過 |
| **生スキーマ消費量（第1層）** | **42,764 tok/ターン** | ツールあたり平均 **326 トークン**（`inputSchema` `34,754`、`description` `5,597`） |
| **スキーマ最小化後** | **29,624 tok/ターン** | 最小化で `-30.7%` 削減されるものの、依然として約 30k トークンが初期ロード |
| **折り畳み後（`mcp-diet`）** | **387 tok/ターン** | 第1層を **99.1%** 削減（毎ターン `42,377` トークン節約） |
| **主な肥大化タグ** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 最大ネスト深さ `9`、`75` 列挙型（`294` 列挙値） |

---

## 第1層スキーマ診断：3 つの複合的なアンチパターン

`piotr-agier/google-drive-mcp` から抽出した全 131 ツールの定義を精査すると、`google-drive` がオフィス・SaaS カテゴリ全体で最重量級の単一サーバーの 1 つとなっている理由が明確になります。

1. **5 つの Workspace 製品を 1 サーバーへバンドル（131 ツール）**：`google-drive` というサーバー名の下に、**Google Drive（30 ツール）**、**Google Docs（36 ツール）**、**Google Sheets（34 ツール）**、**Google Slides（25 ツール）**、**Google Calendar（6 ツール）** が同居しています。エージェントに Drive 内の PDF を探すよう頼むだけで、34 個のスプレッドシート書式設定スキーマと 25 個のスライドレイアウトスキーマが同時に 1 ターン目へ注入されます。
2. **文字通りの重複エイリアススキーマ（1 操作に約 `3,656` トークン）**：いくつかの便利エイリアスが、非推奨名を隠したりスキーマを共有したりせず、まったく同じ巨大スキーマを二重登録しています。
   - `formatGoogleDocParagraph`（**1,793** トークン）は説明文に `"Alias for applyParagraphStyle"`（**1,863** トークン）と明記されており、まったく同一の 28 プロパティ・8 列挙型（`34` 値）の段落書式 `inputSchema` を二重に重複させています。
   - 同様に `formatGoogleDocText`（**648** トークン）は `applyTextStyle` を重複させ、`addSheet`（**160** トークン）は `addSpreadsheetSheet` をそのままエイリアスしています。
3. **クライアント上限のサイレント超過（40 ツール・128 関数制限）**：**131 ツール** の時点で、2 つ目のサーバーを追加する前から `piotr-agier/google-drive-mcp` 単体で OpenAI の 128 関数 API 上限を突破し、Cursor の 40 ツール推奨値も 3 倍以上超過しています。

### `piotr-agier/google-drive-mcp` で最も重い上位 5 ツール

| ツール名 | 生トークン数 | 最小化後トークン数 | 主なスキーマ肥大化要因 |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1,863** | 1,412 | 28 プロパティの Docs 段落配置・罫線・網掛け、および 8 列挙型（34 値） |
| `formatGoogleDocParagraph` | **1,793** | 1,412 | `applyParagraphStyle` と同一の `inputSchema` を持つ完全重複エイリアス |
| `styleDocTable` | **1,433** | 1,061 | ネストされた Google Docs セル余白、罫線 RGB カラー、テーブル範囲構造体 |
| `updateGoogleSheetIfUnchanged` | **1,083** | 414 | 条件付き範囲チェック解説と A1 セルグリッド更新マトリクス |
| `getGoogleSheetCells` | **756** | 407 | マルチ範囲 A1 表記仕様、値レンダリングモード、グリッドメタデータ切替 |

---

## 第2層の応答肥大化リスク（`tools/call`）

エージェントが Workspace のドキュメントやスプレッドシートを読み始めると、第2層のペイロードも急速に膨れ上がります。

- **セル単位のスプレッドシート爆発（`getGoogleSheetCells`）**：書式付きセルグリッドを返却すると、広い範囲の各セルに対して A1 座標、数式、`formattedValue`、セルスタイル構造体が含まれるため、運用中のシートでは容易に `20KB–80KB` を超えます。
- **ドキュメント・プレゼンテーション全体の JSON ツリー（`getGoogleDocContent`, `getGoogleSlidesContent`）**：ページネーションなしで Docs や Slides のペイロードを取得すると、構造要素ツリー、インラインスタイルラン、発表者ノートが履歴へ丸ごと流し込まれます。
- **無制限の Drive 走査（`listFolder`, `search`）**：厳格な `pageSize` / `query` フィルタを伴わない広範な検索では、所有者や権限配列を伴う数百件のファイルメタデータレコードが返却されます。

**実践的な第2層対策**：
- Docs にはページ分割リーダー（`readGoogleDocPaginated` / `getGoogleDocContentPaginated`）を使い、Sheets には狭い A1 範囲（`Sheet1!A1:F50`）を指定します。
- `listFolder` と `search` には狭い `q` クエリと小さな `pageSize` 上限を渡します。
- `mcp-diet` の `>16KB` 切り詰めレールを有効に保ちます（反復的な Sheets 行配列を処理する場合は **Terse** を併用します）。

---

## MCP トークン削減ソリューション 6 選の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロセス 0 | 巨大カタログに対する Anthropic ネイティブ遅延ロード |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | 任意の MCP クライアント | 初期スキーマを 70–97% 削減 | Rust コア、Python / TS / Rust パッケージ + CLI | マルチクライアント圧縮 + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go ローカルプロキシデーモン + Web UI | 40/128 ツール上限回避 + TPA 隔離 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ツール単位トグル・分割に依存 | Docker / Node.js ゲートウェイ + バックエンド DB + Web GUI | ツール単位トグルで不要な Docs/Slides ツールを手動無効化可能 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の stdio MCP クライアント | 冗長 JSON 出力を 40–80%+ 削減 | Python `terse-mcp` 透過型 `stdio` プロキシ | `getGoogleSheetCells` に対する可逆 `__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第1層 + `>16KB` 上限 + 監査 | 任意の stdio MCP クライアント | Google Drive で **99.1%**（`42,764 → 387` tok/ターン） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0 | 131 ツールを 2 メタツール（`387` tok）へ圧縮 + `16KB` 上限 + 監査 |

### Google Drive MCP 導入時のトレードオフ

- **Anthropic Tool Search（`defer_loading`）**：Claude Code 内の初期雑音を削減できますが、Cursor や OpenAI 互換の 128 ツール上限クライアントまでは保護できません。
- **Atlassian `mcp-compressor`**：優れたクロスプラットフォームドロップインプロキシであり、131 ツールの表面積を `get_tool_schema` + `invoke_tool` の背後に折り畳み、大きな Sheets 読み取り向けに `--shrinkfit`（20k 文字超）も備えています。
- **`mcpproxy-go`**：BM25 検索によって Cursor の 40 ツール上限と OpenAI の 128 関数ハード上限の両方を明確に解消しつつ、未検証のサードパーティツール説明を隔離します。
- **MetaMCP**：ゲートウェイ側で 25 個の Slides ツールと 6 個の Calendar ツールを永久にオフにしたい場合、ツール単位トグル UI が非常に便利です。ただし残る 100 個の Drive/Docs/Sheets ツールには依然として遅延 BM25 折り畳みが必要です。
- **Terse**：`getGoogleSheetCells` や `listFolder` が反復的な表形式 JSON 配列を返す下流で力を発揮しますが、`42,764` トークンの 1 ターン目上限突破に対しては単独では無力です。
- **`hardfence`（`mcp-diet` + `token-autopsy`）**：131 ツールすべてを `mcp_discover` + `mcp_invoke`（**387 トークン/ターン、-99.1%**）へ折り畳み、依存ゼロの単一 `stdio` ラッパーでトークン肥大化と 40/128 ツール上限の両方を一挙に解決します。**率直な制約事項**：現在 `stdio` 専用（Web UI およびリモート Streamable HTTP / OAuth プロキシ非対応）であり、**Python 3.11+** を必須とし、Terse 式の可逆エンコーディングではなくページネーションヒント付きのハードな **`>16KB`** 応答上限を適用します。

---

## 60 秒 CLI セルフ監査とプレイブック

お使いの Google Drive サーバーがすでに 40k トークンを超過したりクライアントのツール数制限を突破したりしていないか計測します：

```bash
# 1. 第1層スキーマ消費量とツール数の上限超過リスクをオフライン確認
uvx hardfence mcp-audit
```

過去のセッションを確認し、1 ターン目 `42,764` トークンのキャッシュミスと巨大な `getGoogleSheetCells` / `getGoogleDocContent` ペイロードを切り分けます：

```bash
# 2. 過去 7 日間のセッション支出内訳を監査
uvx hardfence autopsy --days 7
```

1. **必須の第1層対策**：`piotr-agier/google-drive-mcp` を `mcp-diet`（`387` tok/ターン）、`mcp-compressor`、`mcpproxy-go`、または Claude `defer_loading` の背後に折り畳みます。
2. **第2層の衛生管理**：Docs の読み取りは常にページ分割し、Sheets の A1 範囲を厳しく制限します。ワイドで可逆性が必要なスプレッドシートグリッドを引く場合は **Terse** を重ねます。

---

## よくある質問（FAQ）

### 1. Google Drive MCP はなぜ 131 ツール・42,764 トークンも登録するのですか？
`piotr-agier/google-drive-mcp` は実際には 5 製品の Workspace スイートであり、Drive（30）、Docs（36）、Sheets（34）、Slides（25）、Calendar（6）を単一サーバーへ同梱しているうえ、`formatGoogleDocParagraph`（`1,793` tok）と `applyParagraphStyle`（`1,863` tok）のように別名で巨大スキーマまで重複登録しているためです。

### 2. なぜ `piotr-agier/google-drive-mcp` は OpenAI や Cursor で失敗したりツールが欠落したりするのですか？
**131 ツール** あるため、OpenAI の 128 関数ハード API 上限を静かに超過し、Cursor の 40 ツール上限も大きく上回るからです。`hardfence mcp-diet`（`387` tok/ターン）や `mcpproxy-go` のような 2 ツールプロキシの背後に折り畳めば、モデルへ見せるツール数を 2〜5 個に抑えつつ BM25 経由で全 131 機能を利用可能にできます。

### 3. スキーマ最小化だけで Google Drive MCP は解決しますか？
最小化で **-30.7%**（`42,764 → 29,624` トークン）は削減できますが、**131 ツールすべてが登録されたまま** であるため約 30k トークンの初期負荷と 128 関数上限違反は解消されません。`387` トークンへ落とす第1層の遅延折り畳み（**-99.1%**）が必要です。

### 4. Google Drive MCP は Gmail MCP とどう違いますか？
`piotr-agier/google-drive-mcp` が 131 ツールというマルチサーフェスの乱立（`42,764` トークン、ツールあたり平均 `326` tok）で膨張しているのに対し、[Gmail MCP](../tools/gmail.md)（`14` ツール = `14,167` トークン、ツールあたり平均 `1,012` tok）は 7,500 文字の docstring と Pydantic `anyOf` 共用体によって膨張しています。いずれも `mcp-diet` で折り畳むことで 97%–99% 超の削減を達成できます。

---

## 関連ベンチマークとナビゲーション

- **総合一覧表：** [50 MCP ツール実測トークンベンチマーク](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ横並び比較：** [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- **関連ワークスペース・ドキュメントベンチマーク：** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **ディレクトリ：** [日本語ベンチマーク一覧](../index.md)
