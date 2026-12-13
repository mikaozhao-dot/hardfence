# Feishu / Lark MCP（`@larksuiteoapi/lark-mcp`）トークンベンチマーク：`14,153` tok/ターン プリセット監査と深さ 18 OpenAPI スキーマ分析

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [簡体字中国語](../../zh-CN/tools/feishu-lark.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

ByteDance 公式の `@larksuiteoapi/lark-mcp` サーバーは、AI コーディング・運用エージェントを Feishu / Lark のグループチャット、Bitable（多次元テーブル）、Docs、Wiki ノード、連絡先、Drive 権限へ直接接続し、Claude Code、Cursor、Codex CLI、Antigravity を横断するバイリンガル開発・運用ワークフローで広く使われています。

`@larksuiteoapi/lark-mcp` は厳選された **19 ツールのデフォルトプリセット** を提供しているため、多くのチームはそのコンテキストコストが軽いと思い込みがちです。しかしローカル `stdio` 経由でライブサーバーをプローブしてみると異なる実態が見えてきます。スリムな **19 ツールプリセット** であっても、**深さ 18** に及ぶ OpenAPI 由来の `inputSchema` ツリーにより **1 ターンあたり `14,153` トークン**（ツールあたり平均 **745 トークン**）を消費します。さらに `-t preset.all` で全 OpenAPI カタログを有効にすると **100+ ツール** を超え、1 ターンあたり約 75,000 トークン以上に跳ね上がります。

---

## 監査プロベナンスと主要指標

| 指標項目 | 実測値 | 補足説明 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | ローカル `stdio` `tools/list` ライブプローブ（`mcp_probe.probe_server`） |
| **対象パッケージ・コマンド** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **公開ツール数** | **19** *(デフォルトプリセット)* | `-t preset.all` / カスタム OpenAPI フラグで **100+ ツール** に拡張 |
| **生スキーマコスト（1 ターン目）** | **14,153 tok/ターン** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出 |
| **ツールあたり平均トークン** | **745 tok/ツール** | 本バッチの IM・ワークスペース系サーバー中で最高のスキーマ密度 |
| **最小化後スキーマコスト** | **6,190 tok/ターン** | 深さ階層付き説明・メタデータ削減後でも `-56.3%`（依然 6,190 tok 残存） |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **97.3% 削減**（19 ツールでも 100+ 全量でも `mcp_discover` + `mcp_invoke` で固定） |
| **肥大化分類タグ** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema` 単体で `12,830` tok（全体の **90.7%**）を占有 |

---

## 第1層の解剖：深さ 18 の OpenAPI ツリーと列挙型マトリクス

キャプチャした 19 ツールのスキーマを精査すると、トップレベルの `description` フィールド合計がわずか **701 トークン** しかないにもかかわらず、`@larksuiteoapi/lark-mcp` がツールあたり平均 745 トークンに達する理由が分かります。

1. **圧倒的な `inputSchema` 偏重（`14,153` トークン中 `12,830` トークン = 90.7%）**：ほぼすべてのエンドポイントが Feishu OpenAPI のネストされた `path` + `params` + `data` エンベロープをそのまま反映しています。19 ツールだけで `inputSchema` に **209 プロパティ**、**31 個の列挙型（135 列挙値）**、さらに追加の `execution` メタデータキー（`Metadata noise`）が詰め込まれています。
2. **JSON ネスト深さ 18（`bitable_v1_appTable_create`）**：**2,142 raw tokens** に達する `bitable_v1_appTable_create` は、43 プロパティと 4,152 文字のスキーマ説明を深さ 18 までネストさせています（`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`）。
3. **列挙型と権限マトリクスの爆発**：`im_v1_chat_create`（**2,299 raw tokens**）は 30 プロパティ、9 列挙型（19 値）、5,630 文字のスキーマ説明文を含み、`drive_v1_permissionMember_create`（**1,055 トークン**）は合計 30 値（`8` 種の `member_type`、`7` 種の `type`、権限ロール列挙型）を持つ 5 つの列挙型を符号化しています。
4. **`-t preset.all` の罠**：19 ツールのデフォルトプリセットでも 14,153 トークン/ターンかかりますが、`-t preset.all` を有効にすると 100+ 個の OpenAPI エンドポイントが露出し、Cursor の 40 ツール上限と 1 ターン約 75k+ トークンを一気に突破します。

### `@larksuiteoapi/lark-mcp`（19 ツールプリセット）で最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 主なスキーマ肥大化要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2,299** | 853 | 30 プロパティ、9 列挙型（19 値）、5,630 文字のネストパラメータ解説 |
| 2 | `bitable_v1_appTable_create` | **2,142** | 782 | **深さ 18** の Bitable フィールド・自動採番ツリー（43 プロパティ、4,152 文字説明） |
| 3 | `im_v1_message_create` | **1,262** | 271 | `inputSchema` 内部の長大なメッセージ・カードペイロード指針 |
| 4 | `bitable_v1_appTableRecord_search` | **1,087** | 561 | 12 種の演算子列挙型とソート条件を含む **深さ 11** のフィルタ AST |
| 5 | `drive_v1_permissionMember_create` | **1,055** | 494 | 5 つの権限・メンバー種別列挙型（合計 30 列挙値） |

積極的なスキーマ最小化で `14,153 → 6,190` トークン（`-56.3%`）まで削った後でも、残る OpenAPI AST は毎ターン 6,000 トークン超を消費し続けます。`hardfence mcp-diet` の背後に折り畳めば、19 ツールプリセットも 100+ ツールの `-t preset.all` 構成も一律 **387 トークン/ターン（-97.3%）** へ圧縮できます。

---

## 第2層のリスク：ネストされたページネーションと 500 行 Bitable ダンプ

`@larksuiteoapi/lark-mcp` には見落とされやすい **第2層（`tools/call`）** の肥大化トラップもあります。

1. **隠れたページネーションパラメータ（トップレベル `limit` ではなく `params.page_size`）**：10 個の読み取り・一覧ツールのいずれもトップレベルに `limit` や `page` フィールドを公開していません。ページネーションは `params` または `data` の内部（`page_size`, `page_token`）にネストされており、`bitable_v1_appTableRecord_search` は **1 クエリあたり最大 500 行** を許可します。明示的な小さな `page_size` と `field_names` 射影なしで呼ぶと、リッチテキスト、人物、添付ファイルオブジェクトを含む巨大な JSON 配列が返却されます。
2. **ドキュメント全文とチャット履歴ダンプ**：`docx_v1_document_rawContent` は Feishu Doc 全体の生テキスト・構造を 1 ペイロードで返し、`im_v1_message_list` はマルチユーザーの密なカードやスレッドペイロードを返して後続ターンごとに再送させます。

### 実践的な Feishu / Lark 運用衛生ルール

- **Bitable の射影を厳しく絞る**：`bitable_v1_appTableRecord_search` では常に `params.page_size`（例：`20`–`50`）と `data.field_names`、さらに狭い `filter` 条件を指定します。
- **メッセージと Wiki 検索をページ分割する**：グループ履歴全体を走査する代わりに、明示的な `page_size` と `start_time`/`end_time` ウィンドウを `im_v1_message_list` に渡します。
- **生ドキュメント取得に上限を設ける**：何千語もの仕様書がアクティブコンテキストを溢れさせないよう、`docx_v1_document_rawContent` を `16KB` レスポンス切り詰めレールで保護します。

---

## MCP トークン削減ソリューション 6 選の比較

重いワークステーション構成（5 サーバー構成の **193 ツール = 99,331 tok/ターン** を折り畳みで **387 tok/ターン** へ **-99.6%** 削減）でも、バイリンガルの Lark/Feishu 単独構成でも、6 つの実在ソリューションがそれぞれ異なるアプローチを取ります。

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマを約 85% 削減 | 組み込み（`defer_loading: true`）、追加プロキシ 0 | Claude Code 内でローカルプロキシ構築が不要 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ + 任意上限 | Claude Code, Cursor, Codex, Antigravity | 初期スキーマを 70%–97% 削減 | Rust コア + Python / TS / Rust CLI | `stdio`, Streamable HTTP, OAuth, `--shrinkfit`（2万文字超）対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go デーモン + Web UI | 40/128 ツール上限回避 + TPA 隔離と SARIF 検査 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker + DB + Web GUI | Lark 運用と開発用ワークスペースの明確な視覚的分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の `stdio` MCP クライアント | 40%–80%+（GitHub API JSON で 59.1%） | Python `terse-mcp` 透過型プロキシ | 500 行 Bitable JSON に対する可逆 `__terse_table__` シリアライズ |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)*（`mcp-diet` + `token-autopsy`） | 第1層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Lark プリセットで **97.3%**（`14,153 → 387` tok/ターン） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0 | 19〜100+ の OpenAPI ツールを `<0.2ms` BM25 折り畳み + `16KB` レール |

### ソリューション別解説と率直なトレードオフ

1. **Anthropic Tool Search（`defer_loading`）**：Claude Code が必要になるまで `bitable_*` や `drive_*` スキーマを遅延させ、初期負荷を約 85% 削減します。*トレードオフ*：Claude / Anthropic API に限定され、Cursor や Codex CLI では動作せず、`docx_v1_document_rawContent` のレスポンスも圧縮しません。
2. **Atlassian Labs `mcp-compressor`**：`@larksuiteoapi/lark-mcp` を Streamable HTTP 経由で公開する場合や、大規模な Bitable クエリに `--shrinkfit`（20,000 文字超）復元が必要な場合に好適です。*トレードオフ*：コンパイル済みネイティブバインディングに依存し、オフラインのセッション課金診断機能はありません。
3. **`mcpproxy-go`**：100+ 個の `-t preset.all` エンドポイントに対して **TPA 隔離** と BM25 検索を備えた中央 Go デーモンを立てたい場合に不可欠です。*トレードオフ*：個人ユーザーにはデーモン運用と隔離承認が重く、第2層の Bitable JSON キー重複排除も行いません。
4. **MetaMCP**：Web GUI の名前空間で「Feishu Ops」を「Backend Dev」から分離できます。*トレードオフ*：Docker / Node.js + バックエンド DB が必要であり、アクティブな Lark ワークスペース内ではターンごとの BM25 折り畳みを行いません（14,153 トークンがすべて読み込まれます）。
5. **Terse**：`bitable_v1_appTableRecord_search` や `im_v1_message_list` が反復的な JSON オブジェクト配列を返す場合の理想的な **第2層** の相棒で、`__terse_table__` によりキーと形状を可逆圧縮します。*トレードオフ*：第1層折り畳みツールと組み合わせない限り、14,153 トークンの第1層負荷はそのまま残ります。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：`@larksuiteoapi/lark-mcp` を **14,153 → 387 トークン/ターン（-97.3%）** へ折り畳み――さらに `-t preset.all`（100+ ツール）を有効にしてもまったく同じ **387 トークン** 上限を維持し――同時に `16KB`（`16,384` B）レスポンスレールとオフライン `token-autopsy` 診断を適用します。*率直なトレードオフ*：現在 `stdio` 専用（Web UI およびリモート Streamable HTTP / OAuth プロキシ非対応）であり、**Python 3.11+** を必須とし、Terse 式の可逆エンコーディングではなくページネーションヒント付きの **`>16KB`** 切り詰めを行います。

---

## 60 秒セルフ監査と Feishu / Lark プレイブック

プリセットを変更する前に、ローカル設定をオフラインで監査します。

```bash
# 1. lark-mcp と同居サーバーにおける実際の 1 ターン目スキーマ重量を計測
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費の内訳を解析（スキーマのキャッシュミス vs Bitable/Doc ダンプ）
uvx hardfence autopsy --days 7
```

- **Cursor の 40 ツール上限や ~75k+ tok/ターンを溢れさせずに `-t preset.all`（100+ ツール）のフル機能を使いたい場合**：`@larksuiteoapi/lark-mcp` を **`hardfence mcp-diet`**（または **`mcp-compressor`** / **`mcpproxy-go`**）の背後にラップすれば、常駐する定義を **387 トークン** だけに保てます。
- **大規模な Bitable テーブルを繰り返し照会する場合**：`mcp-diet` の下に **Terse** を重ね、明示的な `params.page_size` + `data.field_names` を渡してください。

---

## よくある質問（FAQ）

### 1. 19 ツールの Feishu / Lark プリセットでも、なぜ 1 ターン 14,153 トークンもかかるのですか？
`90.7%`（`12,830` トークン）が OpenAPI 由来の `inputSchema` ツリー内部にあり、その中には深さ 18 にネストされた Bitable フィールドビルダー（`bitable_v1_appTable_create` が `2,142` tok）、31 列挙型（135 値）、`im_v1_chat_create`（`2,299` tok）が含まれるためです。最小化を行っても `6,190` トークンが残るため、遅延折り畳みのほうが圧倒的に効果的です。

### 2. `@larksuiteoapi/lark-mcp` で `-t preset.all` を有効にするとどうなりますか？
`-t preset.all` を有効にすると 100+ 個の Feishu OpenAPI エンドポイントが公開され、BM25 折り畳みプロキシ（`mcp-diet`, `mcp-compressor`, `mcpproxy-go`）または Anthropic `defer_loading` の背後に置かない限り、Cursor の 40 ツール制限と 1 ターンあたり ~75,000+ トークンを突破します。

### 3. Feishu の読み取りツールでトップレベルの `limit` フィルタが見当たらないのはなぜですか？
`@larksuiteoapi/lark-mcp` では、ページネーションパラメータ（`page_size`, `page_token`）がトップレベル引数ではなく `params` または `data` オブジェクト内にネストされているためです。ネストされたページネーションを見落としたエージェントは、`bitable_v1_appTableRecord_search` 1 回の呼び出しで最大 500 件の Bitable レコードを引き出してしまいます。

### 4. `hardfence` は `docx_v1_document_rawContent` の巨大ダンプをどう処理しますか？
`hardfence mcp-diet` はページネーション案内付きの決定的な `16KB`（`16,384` バイト）レスポンス切り詰め上限を適用し、数メガバイトのドキュメントやチャットダンプが後続の会話ターンを恒久的に肥大化させるのを防ぎます。

---

## 関連ベンチマーク

- [日本語ベンチマーク一覧](../index.md)
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- 関連コミュニケーション・ワークスペースベンチマーク：[Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
