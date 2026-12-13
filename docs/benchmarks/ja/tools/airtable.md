# Airtable MCP トークンベンチマーク：5,569 トークン、36.2% の `outputSchema` メタデータ負荷と列プロジェクション実践

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/airtable.md) | [簡体字中国語](../../zh-CN/tools/airtable.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

一見すると `airtable-mcp-server` は非常に節度ある設計に見えます。**16 ツール** で合計 **5,569 トークン/ターン**（**1 ツールあたり平均 348 トークン**）、サーバー全体の説明文合計はわずか **200 トークン** に抑えられているためです。しかし実際の `tools/list` ペイロードを解析すると、本ベンチマークのナレッジ・SaaS カテゴリの中で **最も高いメタデータ対テキスト比率** を持つことが判明しました。1 ターン目予算の実に **36.2%（`2,015` トークン）** が入力以外のプロトコルオーバーヘッド（`outputSchema`、`annotations`、`execution`、`title`）であり、`outputSchema` 単体だけで **1,634 トークン（29.3%）** を消費しています。

---

## データソースとベースライン計測値

| 評価項目 | 実測値 | 補足・算出方法 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | `mcp_probe.probe_server`：`AIRTABLE_API_KEY=... npx -y airtable-mcp-server` |
| **公開ツール数** | **16** | `list_records`、`search_records`、`list_bases`、`list_tables`、`describe_table`、`get_record`、`create_record`、`update_records`、`delete_records`、`create_table`、`update_table`、`create_field`、`update_field`、`create_comment`、`list_comments`、`upload_attachment` |
| **生スキーマフットプリント（第 1 層）** | **5,569 トークン / ターン** | **1 ツールあたり平均 348 トークン** |
| **最小化後のスキーマフットプリント** | **2,541 トークン / ターン** | `outputSchema` 等のメタデータ除去のみで **-54.4%** 削減 |
| **折りたたみ後コスト（`mcp-diet`）** | **387 トークン / ターン** | 第 1 層を **93.1%** 削減（毎ターン `5,182` トークン節約） |
| **主な肥大化診断タグ** | `Deep schemas`、`Metadata noise` | `description` 合計は `200` tok なのに対し、メタデータ項目が `2,015` tok（**36.2%**） |

---

## 第 1 層スキーマ診断：200 トークンの説明文 vs 2,015 トークンのメタデータ

`airtable-mcp-server` を説明文重視の [Obsidian MCP](../tools/obsidian.md)（`description` 比率 30.7%）や OpenAPI 型の [Notion MCP](../tools/notion.md)（`inputSchema` 比率 93.8%）と比較すると、まったく異なる肥大化パターンが浮かび上がります。

- **極めて簡潔な説明文（合計 `200` トークン）：** 16 ツール全体の `description` 平均は **12.5 トークン** に過ぎず、`list_records` 自体もわずか 7 トークンの説明文です。
- **`2,015` トークン（36.2%）のプロトコルメタデータ：** `2,821` トークンの `inputSchema`（最大深度 `7`、enum `3` 個 / `8` 値）に加えて、各ツールは `description` と `inputSchema` 以外の 4 つの補助 MCP フィールドを保持しています。
  - `outputSchema`：**`1,634` トークン（サーバー全体の 29.3%）**。多くの MCP クライアントがアクティブなツール呼び出しプロンプトに露出しない JSON 応答構造の記述に使われています。
  - `annotations`：**`175` トークン**（`readOnlyHint`、`destructiveHint` など）。
  - `execution`：**`144` トークン**（`taskSupport` メタデータ）。
  - `title`：**`62` トークン**（重複した表示タイトル）。
- **最小化と折りたたみの削減カーブ：** `minify_tool_schema()` による `outputSchema` とメタデータの除去だけで **-54.4%**（`5,569 → 2,541` トークン）に減少し、`mcp-diet` で折りたたむと **93.1%** 削減の **387 トークン/ターン** になります。

### `airtable-mcp-server` の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | ---: | ---: | :--- |
| `list_records` | **528** | 287 | 7 語の説明文 + フィルタ・ソート用 `inputSchema` + 冗長な `outputSchema` |
| `describe_table` | **471** | 153 | 巨大な `outputSchema` フィールド選択肢定義（メタデータ除去で **-67.5%**） |
| `list_tables` | **449** | 123 | `detailLevel` enum + 肥大化した `outputSchema`（メタデータ除去で **-72.6%**） |
| `upload_attachment` | **444** | 261 | ネストされた添付ペイロード構造と応答メタデータ |
| `list_comments` | **432** | 161 | コメントスレッド `outputSchema` とページネーション項目（最小化で **-62.7%**） |

---

## 第 2 層（`tools/call`）の応答肥大化リスク

実運用の Airtable Base では、第 2 層の応答ダンプが第 1 層の `5,569` トークンをたちまち上回ります。

1. **列プロジェクションなしの `list_records` ダンプ：** `fields[]`、`maxRecords`、`filterByFormula` を指定せずに `list_records` を呼ぶと、複数行のリッチテキスト、サムネイルメタデータ付き添付 URL 配列、リンクレコード ID 配列を含む 100 行以上の全レコードが返され、全レコードで同一のカラム名が繰り返されます。
2. **全量 `detailLevel` スキーマダンプ（`list_tables`）：** 複数テーブルを持つ Base で詳細レベルを最大にして要求すると、すべての単一選択/複数選択オプションの ID、カラー、フィールド設定 JSON オブジェクトが一度に返されます。

**実践的な第 2 層対策：**
- `list_records` / `search_records` では、必ず `fields` プロジェクション配列、小さな `maxRecords`（例：`10〜25`）、および `filterByFormula` 条件式を指定します。
- Base 探索時はまず軽量な `list_tables` でテーブルを特定してから、対象テーブル単体に対して `describe_table` を呼び出します。
- `mcp-diet` の `>16KB` 切り詰めガードを有効のままにするか、表形式の Airtable レコード一覧を繰り返し取得する場合は **Terse**（`__terse_table__`）を内側に併用します。

---

## MCP トークン削減ソリューション 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | Claude エコシステム内でローカルミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70〜97%** 削減 | Rust コア、Python / TS / Rust パッケージ + CLI | 段階的圧縮 + `--shrinkfit`（>20k 文字）+ HTTP/OAuth 対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルプロキシデーモン + Web UI | Tool Poisoning Attack（TPA）隔離と承認ゲート |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Docker / Node.js ゲートウェイ + バックエンド DB + Web GUI | CRM/Ops データベースをコーディング用ワークスペースから分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON 出力を **40〜80%+** 削減 | Python `terse-mcp` 透過 `stdio` プロキシ | `list_records` 配列に対する可逆 `__terse_table__` 重複排除 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Airtable で **93.1%** 削減（`5,569 → 387` tok/ターン） | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | `outputSchema` 肥大化を除去（`387` tok）+ `16KB` 上限 + `token-autopsy` |

### Airtable MCP 導入時のトレードオフ

- **Anthropic Tool Search（`defer_loading`）：** Claude Code 専用環境なら手軽ですが、反復する `list_records` の第 2 層 JSON 行は圧縮されず、Cursor や Codex CLI へも持ち越せません。
- **Atlassian `mcp-compressor`：** ローカルの Airtable 操作とリモートの HTTP/OAuth MCP を組み合わせる場合に優れたクロスプラットフォーム選択肢となり、`--shrinkfit` が 20,000 文字超の `list_records` ダンプを捕捉します。
- **`mcpproxy-go`：** 同一 `.mcp.json` カタログ内で TPA 隔離が必要な未監査コミュニティツールと Airtable を共存させる場合に有用です。
- **MetaMCP：** 純粋なコーディング作業中に `"Ops & Airtable"` ワークスペースをオフに切り替えられますが、有効化中は BM25 折りたたみなしで `5,569` トークンすべてが読み込まれます。
- **Terse：** Airtable の第 2 層出力に対して極めて高い効果を発揮します。`list_records` は同一構造の `{id, createdTime, fields: {...}}` オブジェクトを多数返すため、Terse の `__terse_table__` 圧縮により重複フィールド名を可逆的に除去できます。ただし `5,569` トークンのスキーマ税も消すために第 1 層折りたたみプロキシの配下に重ねて使用してください。
- **`hardfence`（`mcp-diet` + `token-autopsy`）：** 依存関係ゼロで `2,015` トークンの `outputSchema`/メタデータ負荷を一掃し、Airtable を **5,569 → 387 トークン/ターン（-93.1%）** に圧縮します。**率直なトレードオフ：** 現時点では `stdio` 専用（Web GUI、リモート Streamable HTTP、OAuth プロキシ非対応）、**Python 3.11+** 必須であり、Terse のような可逆エンコードではなく `>16KB` のハード切り詰めガードを適用します。

---

## 60 秒 CLI セルフ監査と実践プレイブック

Airtable の 1 ターン目スキーマとメタデータの占有量をオフラインで実測します。

```bash
uvx hardfence mcp-audit
```

過去のセッションを監査し、トークン消費の主因が 1 ターン目スキーマ負荷か、列未指定 `list_records` の再送かを切り分けます。

```bash
uvx hardfence autopsy --days 7
```

1. **第 1 層の整理：** `airtable-mcp-server` を `mcp-diet`（`387` tok/ターン）、`mcp-compressor`、`mcpproxy-go`、または Claude `defer_loading` で折りたたみます。
2. **第 2 層の最適化：** `list_records` では必ず `fields[]` + `maxRecords` + `filterByFormula` を指定し、列数の多いテーブルを繰り返し照会する場合は **Terse** を併用します。

---

## よくある質問（FAQ）

### 1. 説明文がごく短いのに、なぜ Airtable MCP は最小化で 54.4%（5,569 → 2,541）も削減されるのですか？
16 ツールの `description` 合計はわずか `200` トークン（`list_records` はたった 7 トークン）ですが、**36.2%（`2,015` トークン）** が入力以外の MCP メタデータ——主に `outputSchema`（`1,634` トークン）、`annotations`（`175`）、`execution`（`144`）、`title`（`62`）——に費やされているためです。最小化でこれらを即座に剥離でき、`mcp-diet` 折りたたみでは **93.1%** 削減の **387 トークン/ターン** になります。

### 2. 第 1 層では 528 トークンしかない `list_records` が、なぜトークン予算にとって危険なのですか？
`fields[]` プロジェクションや `maxRecords` を指定せずに呼ぶと、`list_records` の第 2 層応答が添付ファイル URL やリッチテキスト、重複カラムキーを含む 100 行以上のレコードを返却し、それが後続の毎ターンで再送され続けるためです。

### 3. `airtable-mcp-server` と `Terse` の相性は良いですか？
はい、非常に良好です。Airtable の均一な `{id, createdTime, fields}` レコード配列は、`Terse` の第 2 層可逆 `__terse_table__` シリアライズに最適であり、特に `hardfence mcp-diet` や `mcp-compressor` といった第 1 層の折り畳みプロキシの背後に配置すると高い効果が得られます。

### 4. Airtable MCP は Notion MCP や Supabase MCP と比べてどのくらいの規模ですか？
Airtable（`16` ツール、`5,569` トークン）は初期負荷が [Notion MCP](../tools/notion.md)（`24` ツール、`23,921` トークン）の 4 分の 1 未満、[Supabase MCP](../tools/supabase.md)（`37` ツール、`10,500` トークン）の約半分ですが、[Confluence MCP](../tools/confluence.md) と同様に `outputSchema`/メタデータ肥大化（`36.2%` vs `19.9%`）の傾向を共有しています。

---

## 関連ベンチマーク・ナビゲーション

- **フラッグシップ総表：** [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ別横断比較：** [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク：** [Notion MCP](../tools/notion.md) ・ [Supabase MCP](../tools/supabase.md) ・ [Google Drive MCP](../tools/google-drive.md)
- **ディレクトリ：** [日本語ベンチマーク一覧](../index.md)
