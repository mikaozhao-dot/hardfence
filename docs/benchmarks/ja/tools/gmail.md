# Gmail MCP（`taylorwilsdon/google_workspace_mcp`）トークンベンチマーク：14,167 tok/ターン監査と Pydantic `anyOf` 肥大化分析

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [簡体字中国語](../../zh-CN/tools/gmail.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

`taylorwilsdon/google_workspace_mcp` の Gmail モジュール（`gmail/*.py`）を Claude Code、Cursor、Codex CLI、または Antigravity に接続すると、受信トレイの検索、メッセージおよびスレッドの取得、バッチ一括検査、下書き作成、メール送信、添付ファイル、ラベル、フィルタの管理が可能になります。

同一スイートのカレンダー、Docs、Drive を有効にせず **14 個の Gmail ツール** だけに限定してマウントした場合でも、Gmail モジュール単体で **14,167 トークン/ターン**（**1 ツールあたり平均 1,012 トークン**）を消費します。さらに驚くべきことに、**全体予算の 52.9%** は、複数ページ分に相当する長大な docstring マニュアルと Pydantic の Nullable な `anyOf` ボイラープレートを詰め込んだ、わずか 2 つのメール作成系ツールによって占められています。

---

## データソースと計測指標の境界

| 評価項目 | 計測値 / 結論 | 算出根拠・補足 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出** | 公開リポジトリの FastMCP Python 定義から直接抽出 |
| **対象リポジトリ** | `taylorwilsdon/google_workspace_mcp` | コミット `519111dd6ab9e25c210827065185b0485f84ca4d`（`gmail/*.py`） |
| **公開ツール数** | **14** | 検索、単一・バッチ取得、下書き、送信、添付ファイル、ラベル、フィルタを網羅 |
| **生スキーマコスト（1 ターン目）** | **14,167 tok/ターン** | 確定式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で算出 |
| **1 ツールあたり平均トークン** | **1,012 tok/ツール** | 今回評価した 5 つのコミュニケーション・CRM ツールの中で最大値 |
| **最小化後のスキーマコスト** | **3,890 tok/ターン** | 長大な docstring と `anyOf` ノイズの除去のみで **-72.5%** 削減 |
| **折りたたみ後コスト（`hardfence mcp-diet`）** | **387 tok/ターン** | **97.3% 削減**（`mcp_discover` + `mcp_invoke` マイクロカーネルに集約） |
| **肥大化診断タグ** | `Verbose prose`、`Deep schemas` | トップレベル `description` が `8,401` tok（**59.3%**）、`anyOf` ブロック `50` 個（うち Nullable `T \| None` が `44` 個） |

---

## 第 1 層（Layer 1）の解剖：7,500 トークンのメール作成 Docstring と 44 個の Nullable `anyOf`

抽出された `gmail/*.py` の JSON Schema を精査すると、わずか 14 ツールのサーバーが 14,000 トークン超に達する背景には、複合的な 2 つの第 1 層メカニズムが存在します。

1. **2 つの作成ツールへの Docstring 一極集中（トップレベル `description` 比率 59.3%）：** 14 ツール全体のトップレベル `description` は **8,401 / 14,167 トークン（59.3%）** を消費し、`inputSchema` は 112 個のプロパティと 13 個の enum（37 値）で **5,247 トークン** を占めています。特に `draft_gmail_message`（**生トークン 3,899**、**7,667 文字** の説明文）と `send_gmail_message`（**生トークン 3,601**、**7,442 文字** の説明文）の 2 つだけで、HTML 書式ルール、署名処理、スレッド返信ヘッダー、使用例を docstring に直接埋め込んでいるため、**合計 7,500 トークン（サーバー全体の 52.9%）** を消費しています。
2. **Pydantic `T | None` による `anyOf` スキーマ膨張：** 14 ツール全体で FastMCP/Pydantic が **50 個の `anyOf` ユニオンブロック** を出力しており、そのうち **44 個は単なる `Optional[T]`（`T | None`）の Nullable ラッパー**（`anyOf: [..., {"type": "null"}]`）です。`draft_gmail_message` 単体で **17 個**、`send_gmail_message` で **13 個** の `anyOf` を含み、スキーマのネスト深度は **5〜7 階層** に達しています。

### `taylorwilsdon/google_workspace_mcp`（`gmail/`）の重いツール Top 5

| 順位 | ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3,899** | 1,004 | 7,667 文字の操作マニュアル級 docstring + 17 個の Pydantic Nullable `anyOf` |
| 2 | `send_gmail_message` | **3,601** | 796 | 7,442 文字の操作マニュアル級 docstring + 13 個の Pydantic Nullable `anyOf` |
| 3 | `get_gmail_message_content` | **1,395** | 347 | 冗長な HTML/プレーンテキスト本文抽出ガイドとフォーマット指定パラメータ |
| 4 | `get_gmail_thread_content` | **721** | 211 | スレッドペイロードの整形オプションとパラメータ docstring |
| 5 | `manage_gmail_label` | **668** | 259 | ラベル操作 enum（`create`/`update`/`delete`）、可視性 enum、長文説明 |

`gmail/` はテキスト記述と Nullable ラッパーの割合が高いため、`minify_tool_schema()` によるスキーマ最小化だけでも **14,167 → 3,890 トークン（-72.5%）** まで削減でき、さらに `hardfence mcp-diet` で遅延折りたたみを行えば **387 トークン/ターン（-97.3%）** に抑えられます。

---

## 第 2 層（Layer 2）のリスク：HTML 返信チェーンの連鎖と無制限バッチ取得

エージェントが実際に受信トレイを読み始めると、**第 2 層（`tools/call` 応答ペイロード）** の消費量は第 1 層の 14k スキーマコストをあっという間に上回ります。

1. **バッチおよびスレッド API による HTML 連鎖膨張（`get_gmail_messages_content_batch`、`get_gmail_threads_content_batch`、`get_gmail_thread_content`）：** `body_format="html"` または `"raw"` でスレッドやバッチメールを取得すると、完全な MIME ヘッダー、ニュースレターのインライン `<style>` ブロック、トラッキング用マークアップ、何重にもネストされた引用返信チェーンがスレッド内の全メッセージにわたって重複返却されます。
2. **添付ファイルとメタデータ一覧に対するスキーマ上限の欠如（`get_gmail_attachment_content`、`list_gmail_labels`、`list_gmail_filters`）：** これら 3 ツールの `inputSchema` には `page_size` や `format` の制限定義がなく、`get_gmail_attachment_content` はデコード済みまたは Base64 エンコードされた巨大な添付ペイロードをそのままセッション履歴に流し込む危険があります。

### 実践的な Gmail 運用ガードレール

- **まずテキストとメタデータを優先する：** HTML や生 MIME を要求する前に、`get_gmail_message_content` を `format="metadata"` または `body_format="text"` で呼び出します。
- **無制限の `*_batch` 一括取得を避ける：** `search_gmail_messages` を小さな `page_size` でページングし、20 通のスレッドを一括ダンプするのではなく必要なメッセージだけを個別に取得します。
- **添付ファイル読み取りをガードする：** 巨大な添付ファイルを無条件に取得せず、`16KB` 応答切り詰め上限を有効にしておきます。

---

## MCP トークン削減ソリューション 6 種の比較

フル構成のワークステーション（5 つの常駐サーバー合計 **193 ツール = 99,331 tok/ターン** を **387 tok/ターン**、**-99.6%** へ折りたたむ構成）や、メール + CRM 自動化環境において、6 つの実在ソリューションは Gmail のスキーマとペイロード負荷をそれぞれ異なるアプローチで処理します。

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第 1 層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロキシ不要 | Claude Code 内でローカルプロキシ不要で導入可能 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ + 任意上限 | Claude Code、Cursor、Codex、Antigravity | 初期スキーマ **70%〜97%** 削減 | Rust コア + Python / TS / Rust CLI | `stdio`、Streamable HTTP、OAuth、および `--shrinkfit`（>20k 文字）に対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索により初期トークンを大幅削減 | コンパイル済み Go デーモン + Web UI | BM25 遅延検出 + Tool Poisoning Attack（TPA）隔離機能 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker + DB + Web GUI | メール運用と開発作業を視覚的にワークスペース分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 40%〜80%+（GitHub API JSON で 59.1%） | Python `terse-mcp` 透過プロキシ | メッセージ一覧の反復 JSON に対する可逆 `__terse_dict__`/`__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`） | 第 1 層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Gmail で **97.3%** 削減（14,167 → **387** tok/ターン） | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | `<0.2ms` BM25 折りたたみ、`16KB` 添付・スレッド上限、オフライン履歴監査 |

### 各ソリューションの仕組みと率直なトレードオフ

1. **Anthropic Tool Search（`defer_loading`）：** Claude Code 内で `draft_gmail_message` と `send_gmail_message` を遅延ロードし、初期負担を約 85% 削減します。*トレードオフ：* Anthropic API / Claude Code 専用であり、Cursor や Codex CLI では利用できず、HTML メールスレッドの肥大化も制限しません。
2. **Atlassian Labs `mcp-compressor`：** 冗長な docstring を各圧縮レベルで削ぎ落とし、肥大化した `get_gmail_thread_content` 応答に対して `--shrinkfit`（20,000 文字超）による復元可能な短縮を提供します。*トレードオフ：* コンパイル済み Rust/PyO3/napi-rs パッケージが必要で、過去のセッション課金監査（autopsy）機能はありません。
3. **`mcpproxy-go`：** 信頼できないサードパーティ製サーバーと Gmail を併用する際、**TPA 隔離機能** がツール説明文の改ざんを検知して承認ゲートを強制できるため有効です。*トレードオフ：* 個人用途では Go デーモン管理が重く、第 2 層の可逆 JSON 圧縮は行いません。
4. **MetaMCP：** Web GUI を使って「Inbox & CRM」と「Code」の名前空間を分離できます。*トレードオフ：* Docker/Node.js + データベースが必要で、「Inbox & CRM」ワークスペースを有効にしている間は 14,167 トークン全量が初期ロードされます。
5. **Terse：** バッチ Gmail 応答やラベル一覧の繰り返し構造フィールドをデータを欠損させずに圧縮します。*トレードオフ：* 第 1 層の折りたたみプロキシと併用しない限り、7,500 トークンのメール作成 docstring は 1 ターン目からそのまま読み込まれます。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）：** Gmail の 14 ツールを **14,167 → 387 トークン/ターン（-97.3%）** へ折りたたみ、暴走する HTML スレッドや `get_gmail_attachment_content` の応答を `16KB`（`16,384` バイト）で遮断し、`token-autopsy` でキャッシュミス急増をオフライン検証できます。*率直なトレードオフ：* 現時点ではローカル `stdio` 専用（Web GUI なし、リモート Streamable HTTP や OAuth プロキシ非対応）であり、**Python 3.11+** を必須とし、`16KB` 超の応答に対しては Terse のような可逆エンコードではなくページングヒント付きのハード切り詰めを行います。

---

## 60 秒セルフ監査と Gmail 負荷軽減プレイブック

```bash
# 1. Gmail と併用中の MCP スキーマコストをオフラインで計測
uvx hardfence mcp-audit

# 2. 直近 7 日間で HTML スレッド応答とプレフィックスキャッシュミスのどちらが支配的かを確認
uvx hardfence autopsy --days 7
```

- **1 ターン目からメール作成 docstring 税を外す：** `taylorwilsdon/google_workspace_mcp` を **`hardfence mcp-diet`**（または **`mcp-compressor`** / **`defer_loading`**）で折りたたみ、`draft_gmail_message`（`3,899` tok）と `send_gmail_message`（`3,601` tok）を実際に下書き・送信を行うときだけ取得するようにします。
- **第 2 層のスレッド膨張を止める：** `body_format="text"` を既定にし、長いニュースレタースレッドへの `*_batch` 呼び出しを避け、`16KB` 応答上限を有効にしておきます。

---

## よくある質問（FAQ）

### 1. なぜ Gmail MCP ではわずか 2 つのツールだけでサーバー全体の 52.9% を消費しているのですか？
`draft_gmail_message`（`3,899` tok）と `send_gmail_message`（`3,601` tok）の docstring 内に 7,400〜7,600 文字超の操作マニュアルが埋め込まれており、さらに合計 30 個の Pydantic `anyOf: [..., {"type": "null"}]` Nullable ラッパーが含まれているためです。この 2 ツールだけでサーバー全体の生トークン `14,167` のうち `7,500` トークンを占めています。

### 2. 一部の OpenAPI サーバーでは効きにくいスキーマ最小化が、Gmail MCP ではなぜ 72.5% も削減できるのですか？
Gmail MCP の **59.3%（8,401 tok）** がトップレベルの解説文であり、50 個の `anyOf` ユニオンのうち 44 個が冗長な `T | None` Nullable ラッパーであるためです。`hardfence` のスキーマ最小化はこれらを安全に除去し、`14,167 → 3,890` tok へ削減します。さらに遅延折りたたみ（`mcp-diet`）を適用すれば `387` トークン/ターン（**-97.3%**）まで圧縮できます。

### 3. この 14,167 トークンという数値には `google_workspace_mcp` の Google Drive、Docs、Calendar も含まれていますか？
いいえ、`14,167` トークンは `taylorwilsdon/google_workspace_mcp` の **14 個の Gmail ツール**（`gmail/*.py`）のみを対象としています。マルチサービス版 Google Workspace スイート全体を有効にすると初期スキーマコストはさらに何倍にも増大するため、遅延折りたたみの重要性が一層高まります。

### 4. `get_gmail_thread_content` によってコンテキストウィンドウが溢れるのを防ぐにはどうすればよいですか？
`"html"` や `"raw"` ではなく `body_format="text"` を指定し、まず `get_gmail_message_content(format="metadata")` で単一メッセージのメタデータを確認したうえで、`mcp-diet` の `16KB` 切り詰めガード（または Atlassian `--shrinkfit`）配下で実行してください。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリのベンチマーク：[Slack MCP](../tools/slack.md) | [Feishu / Lark MCP](../tools/feishu-lark.md) | [Google Drive MCP](../tools/google-drive.md) | [Salesforce MCP](../tools/salesforce.md) | [HubSpot MCP](../tools/hubspot.md)
