[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [簡体字中国語](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# データベース・ナレッジ・オフィス/SaaS MCPトークン消費ベンチマーク（23サーバー）：77から88,301トークンまでの両極端と6ツール比較

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：本記事の筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。データ基盤や業務自動化チームの判断を誤らせないよう、Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、Terse を含むすべての比較対象について、検証済みの強み、適用境界、一次リポジトリおよび公式ドキュメントへのリンクを公平に掲載しています。`hardfence` 自身の制約（`mysql` のような単一超軽量ツールでは単独折りたたみが **-402.6%** の逆効果になる事実を含め、現時点ではローカル `stdio` 専用、Web UI なし、リモート HTTP/OAuth プロキシ非対応、Python `>=3.11` 必須、`16KB` の応答ハード切り捨てでロスレスJSON再エンコードを行わない点）についても同様に率直に開示しています。また、本記事のローカル実測値はすべて `uvx hardfence mcp-audit` により完全オフライン環境で再現可能です。

データベース接続ブリッジとオフィス・SaaS 連携は、エンタープライズ AI エージェントの静かな基盤であると同時に、Model Context Protocol エコシステム全体で最も広い **トークン密度の振り幅** を持つ領域です。[50種MCPツール完全ベンチマーク総覧](./50-mcp-token-benchmark.md) で監査した **カテゴリ3とカテゴリ4の計23サーバー** を合算すると、上流ツール数は **703個**、1ターンあたりの生スキーマ消費量は **329,366 トークン**（構造的ミニファイ後でも **169,619 トークン**）に達します。

- **カテゴリ3 — データベース・データウェアハウス（7サーバー）**：**166ツール**、**57,944 生トークン/ターン**（ミニファイ後 **28,957**）。最小は1ツール `77` トークンの [`mysql`](../tools/mysql.md) から、最大は `34,827` トークンの [`mongodb`](../tools/mongodb.md) まで広がります。
- **カテゴリ4 — オフィス・ナレッジベース・SaaS・自動化（16サーバー）**：**537ツール**、**271,422 生トークン/ターン**（ミニファイ後 **140,662**）。[`obsidian`](../tools/obsidian.md)（`2,714` tok）や [`gbrain`](../tools/gbrain.md)（`9` ツール、`3,471` tok）から、[`home-assistant`](../tools/home-assistant.md)（`88,301` tok）および [`google-drive`](../tools/google-drive.md)（`42,764` tok）まで分布します。

この領域における最軽量（`77` トークン）と最重量（`88,301` トークン）の差は **1,146倍以上** に達します。この極端な二極化は、経験則だけで一律にプロキシを導入するのではなく、事前に正確なスキーマ重量を計測して「マイナスROIの過剰ラッピング」を避けるべき明確な証拠です。

---

## データソースと計測境界

すべての数値は `hardfence` の決定論的計算式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）で算出しています。23サーバーのデータソース階層は以下のとおりです。

- **実機ワークステーション実測（`local_measured` — 12サーバー）**：macOS ワークステーション上でライブ `stdio` プローブ（`mcp_probe.probe_server`）または Antigravity ワークステーション MCP スキーマキャッシュから直接計測しました（データベース2製品 + オフィス/SaaS 10製品。ローカルのホームディレクトリパスは伏せています）。
- **公開リポジトリスキーマ抽出（`public_repo_extracted` — 11サーバー）**：固定された GitHub リポジトリまたは公開済み npm パッケージビルドからツール定義を直接抽出しました（データベース5製品 + オフィス/SaaS 6製品）。

なお、[`gbrain`](../tools/gbrain.md)（`9` ツール = `3,471` tok/ターン）は、固定された **5サーバー常駐ワークステーション基準**（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 → **`193` ツール = `99,331` tok/ターン → `387` tok/ターン `-99.6%`**；これに `comfy-mcp` `39` ツール ≈ `19,341` tok/ターン（v0.10.0 ライブ実測 `17,510` tok）を加えると `232` ツール / `118,672` tok/ターン）を構成する知識メモリノードです。

---

## カテゴリ3：データベース・データウェアハウスMCPベンチマーク（7サーバー）

| 順位 | サーバー（`slug`） | データソース | ツール数 | 生トークン | 平均 / ツール | ミニファイ後 | 折りたたみ後 | 削減率 | 最重ツール（生トークン / ミニファイ後）＆モード注記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | 公開リポジトリ抽出 | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | `atlas-streams-build` (5,495 / 2,180); `export` (3,590 / 954); `explain` (3,578 / 1,017). *全49ツール（Atlas認証情報なし時はコア27ツールのみ登録）* |
| 2 | [`supabase`](../tools/supabase.md) | 実機実測 | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | `create_notebook` (1,414 / 1,156); `query_logs` (808 / 410); `run_notebook` (712 / 185) |
| 3 | [`redis`](../tools/redis.md) | 公開リポジトリ抽出 | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | `scan_keys` (530 / 103); `hybrid_search` (518 / 173); `create_vector_index_hash` (351 / 130) |
| 4 | [`bigquery`](../tools/bigquery.md) | 公開リポジトリ抽出 | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | `analyze_contribution` (544 / 295); `search_catalog` (305 / 275); `ask_data_insights` (217 / 151) |
| 5 | [`postgresql`](../tools/postgresql.md) | 公開リポジトリ抽出 | 8 | 1,286 | 161 | 899 | 387 | 69.9% | `explain_query` (351 / 168); `analyze_db_health` (238 / 60); `get_top_queries` (159 / 133). *`crystaldba/postgres-mcp`；アーカイブ済み1ツール版 `@modelcontextprotocol/server-postgres` は 42 tok* |
| 6 | [`sqlite`](../tools/sqlite.md) | 実機実測 | 8 | 962 | 120 | 742 | 387 | 59.8% | `update_records` (179 / 151); `read_records` (152 / 124); `delete_records` (135 / 108). *`jparkerweb/mcp-sqlite` を計測；公式Python版 `mcp-server-sqlite==2025.4.25` は Python 3.14 / `mcp` 2.x 環境で起動エラー* |
| 7 | [`mysql`](../tools/mysql.md) | 公開リポジトリ抽出 | 1 | 77 | 77 | 77 | 387 | **-402.6%** | `mysql_query` (77 / 77). *下記の損益分岐点に関する注意を参照* |
| **—** | **カテゴリ3 小計** | **2 実機実測 / 5 リポジトリ抽出** | **166** | **57,944** | **349** | **28,957** | **387 / プロキシ** | **—** | **`mongodb` 単体でデータベース領域全体の 60.1% を占有** |

### 損益分岐点の率直な検証：なぜ `mysql` は単独折りたたみで `-402.6%` になるのか

順位7位の [`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）は、わずか **77 生トークン** の `mysql_query` ツール1個だけを公開しています（アーカイブ済みの Anthropic 1ツール PostgreSQL MCP の `42` トークンに次ぐ軽さです）。一方、遅延検索プロキシ側には固定のマイクロカーネルオーバーヘッド（`hardfence mcp-diet` の `mcp_discover` + `mcp_invoke` で `387` トークン）が存在します。77トークンのサーバーに専用の387トークンプロキシを被せると、初期負荷は **+310 トークン（`-402.6%`）増加** します。

この計測結果から導かれる実務ルールは次の2点です。
1. **単一ツールの軽量 SQL サーバーを単独でラップしない**：`benborla/mcp-server-mysql`（`77` tok）や1ツール版 Postgres（`42` tok）だけを使う場合はプロキシなしで直接接続し、他の重量級サーバーと **複数サーバー統合スタック** へまとめる場合のみ共有の `387` トークンプロキシ配下に収容してください。
2. **多ツール型 SQL パッケージとの違いに注意する**：対照的に `googleapis/mcp-toolbox` の `mysql.yaml` は **11個の型付き MySQL ツール**（`execute_sql`、`list_tables` 等）を定義しており、[`mongodb`](../tools/mongodb.md)（`34,827` tok）や [`supabase`](../tools/supabase.md)（`10,500` tok）のような本格DBプラットフォームはプロキシの損益分岐点を `27倍〜90倍` 上回ります。

---

## カテゴリ4：オフィス・ナレッジ・SaaS・自動化MCPベンチマーク（16サーバー）

| 順位 | サーバー（`slug`） | データソース | ツール数 | 生トークン | 平均 / ツール | ミニファイ後 | 折りたたみ後 | 削減率 | 最重ツール（生トークン / ミニファイ後）＆モード注記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | 公開リポジトリ抽出 | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | `ha_manage_backup` (4,208 / 1,021); `ha_manage_app` (3,585 / 1,175); `ha_get_logs` (3,146 / 1,017). *デフォルト `ENABLE_TOOL_SEARCH=false`；`=true` で内蔵 `/catalog/search` が有効化* |
| 2 | [`google-drive`](../tools/google-drive.md) | 公開リポジトリ抽出 | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | `applyParagraphStyle` (1,863 / 1,412); `formatGoogleDocParagraph` (1,793 / 1,412); `styleDocTable` (1,433 / 1,061). *Drive、Docs、Sheets、Slides、Calendar、管理ツールを同梱* |
| 3 | [`notion`](../tools/notion.md) | 実機実測 | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | `API-update-page-markdown` (1,794 / 1,330); `API-post-search` (1,459 / 1,047); `API-patch-page` (1,215 / 1,075) |
| 4 | [`gmail`](../tools/gmail.md) | 公開リポジトリ抽出 | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | `draft_gmail_message` (3,899 / 1,004); `send_gmail_message` (3,601 / 796); `get_gmail_message_content` (1,395 / 347) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | 実機実測 | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | `im_v1_chat_create` (2,299 / 853); `bitable_v1_appTable_create` (2,142 / 782); `im_v1_message_create` (1,262 / 271). *デフォルトプリセット19ツール；`-t preset.all` で100超のツールを展開* |
| 6 | [`confluence`](../tools/confluence.md) | 実機実測 | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | `confluence_create_page` (844 / 451); `confluence_update_page` (818 / 474); `confluence_upload_attachment` (785 / 277). *`sooperset/mcp-atlassian` で Confluence のみ有効化* |
| 7 | [`n8n`](../tools/n8n.md) | 公開リポジトリ抽出 | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | `n8n_test_workflow` (995 / 561); `n8n_manage_datatable` (987 / 708); `n8n_workflow_versions` (846 / 452) |
| 8 | [`hubspot`](../tools/hubspot.md) | 実機実測 | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | `hubspot-search-objects` (1,252 / 503); `hubspot-create-property` (1,180 / 624); `hubspot-update-property` (918 / 544) |
| 9 | [`wordpress`](../tools/wordpress.md) | 公開リポジトリ抽出 | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | `wp_create_post` (592 / 351); `wp_update_post` (581 / 367); `wp_list_posts` (456 / 282). *`docdyhr/mcp-wordpress`（73ツール）vs 公式 `WordPress/mcp-adapter`（3メタツール）* |
| 10 | [`shopify`](../tools/shopify.md) | 実機実測 | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | `learn_shopify_api` (4,209 / 326); `validate` (1,167 / 555); `feedback` (1,006 / 417). *全50サーバー中で1ツール平均が最高（1,492 tok）* |
| 11 | [`salesforce`](../tools/salesforce.md) | 実機実測 | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | `salesforce_aggregate_query` (899 / 308); `salesforce_search_all` (836 / 406); `salesforce_manage_field` (799 / 673) |
| 12 | [`stripe`](../tools/stripe.md) | 実機実測 | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | `create_coupon` (602 / 284); `update_subscription` (599 / 239); `update_dispute` (570 / 268). *`@stripe/mcp@0.2.5 --tools=all`；`0.3.x` からリモートホスト版 `mcp.stripe.com` へ移行* |
| 13 | [`slack`](../tools/slack.md) | 公開リポジトリ抽出 | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | `conversations_search_messages` (821 / 464); `conversations_unreads` (414 / 257); `conversations_add_message` (402 / 234) |
| 14 | [`airtable`](../tools/airtable.md) | 実機実測 | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | `list_records` (528 / 287); `describe_table` (471 / 153); `list_tables` (449 / 123) |
| 15 | [`gbrain`](../tools/gbrain.md) | 実機実測 | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | `remember` (736 / 621); `context_pack` (632 / 576); `recall` (613 / 587). *5サーバー常駐基準に含まれる* |
| 16 | [`obsidian`](../tools/obsidian.md) | 実機実測 | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | `obsidian_complex_search` (575 / 73); `obsidian_patch_content` (352 / 228); `obsidian_search_by_tag` (215 / 111) |
| **—** | **カテゴリ4 小計** | **10 実機実測 / 6 リポジトリ抽出** | **537** | **271,422** | **505** | **140,662** | **387 / プロキシ** | **—** | **カテゴリ3+4 合計 = 23サーバー、703ツール、329,366 生tok（ミニファイ後 169,619）** |

### データ・オフィス系MCPに見られる3つの構造的特徴

1. **ツール数が少なくてもトークン消費は小さくない**：[`shopify`](../tools/shopify.md)（`@shopify/dev-mcp`）はわずか **5ツール** でありながら **7,459 トークン（平均 `1,492` tok/ツール）** を消費し、全50サーバー中で最高のツール単価となっています（`learn_shopify_api` 単体で `4,209` トークン）。[`gmail`](../tools/gmail.md)（`14` ツール、`14,167` トークン）も同様に平均 `1,012` トークン/ツールに達しており、`draft_gmail_message`（`3,899`）や `send_gmail_message`（`3,601`）が大量の HTML/MIME ガイドラインを抱えています。
2. **スイート一括バンドル型と単機能フォーカス型の対比**：[`google-drive`](../tools/google-drive.md)（`piotr-agier/google-drive-mcp`）は Drive、Docs、Sheets、Slides、Calendar、マルチアカウント管理を1サーバーへまとめ **131ツール（`42,764` トークン）** に膨張し、Cursor の40ツール上限と OpenAI の128関数上限を両方突破します。同様に [`wordpress`](../tools/wordpress.md)（`docdyhr/mcp-wordpress`、`73` ツール、`10,384` トークン）も、3つの検索メタツールで事前ロードを防ぐ公式 `WordPress/mcp-adapter` とは対照的な構造です。
3. **SaaS・DBでは第2層（`tools/call`）の肥大化リスクが極めて高い**：無条件の MongoDB コレクション検索、500行の Airtable/Google スプレッドシート取得、長大な Gmail/Slack/Confluence スレッドの読み込みを行うと、数万トークンの JSON や HTML ペイロードが会話履歴へ蓄積し、以降のすべてのターンで再送信されます。

---

## 6つのMCPトークン削減ソリューション公平比較

| ソリューション | 主な対象層 | 対応トランスポート・クライアント | 検証済み削減効果 | ランタイム / ライセンス | 正直なトレードオフ・制約 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search（`defer_loading`）](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | マネージド API および Claude Code 専用 | 初期トークン約 **85%** 削減（[Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)） | サーバー側正規表現 / BM25（`defer_loading: true`）（プロプライエタリ） | Claude API と Claude Code にロックイン。Cursor・Codex・Antigravity では利用不可。第2層レスポンス圧縮もなし。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ + `--shrinkfit` | `stdio`、`streamable-http`、`sse`、OAuth。あらゆる MCP クライアント | 初期スキーマ **70%〜97%** 削減 | コンパイル済み Rust コア + Python（`mcp-compressor==0.40.3`）/ TS バインディング（Apache-2.0） | ネイティブコンパイルバイナリに依存。ホスト型 OAuth SaaS（`mcp.stripe.com` や Confluence Cloud 等）を扱う際に重要だが、オフラインのセッション再送 `autopsy` はなし。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | `stdio`、`streamable-http`、`sse`。あらゆる MCP クライアント | BM25 による高い初期削減。40/128上限を回避 | コンパイル済み Go デーモン + Web UI + TPA 隔離（MIT） | 個人のDBやメモ環境にはデーモンと隔離承認ワークフローが重め。第2層のロスレス JSON 圧縮はなし。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：ワークスペース分離 | `stdio`、`streamable-http`、`sse`。あらゆる MCP クライアント | 手動のワークスペース分割粒度に依存 | Docker Compose + Node.js + DB + Web GUI（MIT） | アクティブな `"Data & CRM"` ワークスペース内のツールは全量ロードされる。Docker/DB 構成が必要で、上流 README にメンテナンス遅延の注記あり。 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | `stdio` 透過プロキシ | GitHub ペイロード **59.1%** 削減、冗長 JSON 配列 **40%〜80%+** 削減、MCP 結果コスト **22.6%** 削減（セッション全体では 0.71%） | Python `terse-mcp==0.52.2`（ロスレス `__terse_dict__` + `__terse_table__`）（MIT） | 初期 `tools/list` スキーマを折りたたまないため、単体では `home-assistant`（`88,301`）や `google-drive`（`42,764`）が減らない。第1層ツールとの併用が必要。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *（筆者開発）* | 第1層 + `16KB` 上限 + 監査 | `stdio` 専用。Claude Code、Cursor、Codex CLI、Antigravity | 5サーバー基準で **99.6%** 削減（`99,331 → 387`）、93ツールデモで **98.62%** 削減（`28,050 → 387`）（※単体 `mysql` では **-402.6%**） | `mcp-diet`（`mcp_discover` + `mcp_invoke` = `387` tok/ターン）+ `token-autopsy`；純 Python `>=3.11` 標準ライブラリ、外部依存0、AST 検証済み完全非通信（MIT；PyPI `hardfence v1.1.3`） | 現時点では `stdio` 専用（Web UI なし、リモート HTTP/OAuth プロキシ非対応のためホスト版 `mcp.stripe.com` 等は直接プロキシ不可）。Python `>=3.11` 必須。ロスレスJSON再エンコードではなく `16KB`（`16,384 B`）ハード切り捨て。 |

ドキュメント参照：[Anthropic Tool Search ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` ドキュメント](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` ドキュメント](https://docs.mcpproxy.app/) · [MetaMCP ドキュメント](https://docs.metamcp.com) · [Terse リポジトリ](https://github.com/inth3shadows/terse) · [`hardfence` リポジトリ](https://github.com/mikaozhao-dot/hardfence)

---

## 60秒CLI監査と選定マトリクス

```bash
# 1. 利用中の DB / オフィス / SaaS MCP のスキーマ消費量をオフライン計測（非通信・認証情報送信なし）
uvx hardfence mcp-audit

# 2. 過去7日間の請求額がスキーマ再送と巨大DB/SaaSクエリ結果のどちらに起因するかを分析
uvx hardfence autopsy --days 7
```

- **400トークン未満の単一ツールサーバー（[`mysql`](../tools/mysql.md) `77` tok や1ツール Postgres `42` tok）を単独で折りたたまない**：複数サーバー統合スタックに含める場合のみプロキシへ組み込みます。
- **ホスト型リモート Streamable HTTP / OAuth エンドポイント（ホスト版 Stripe `0.3.x` や Atlassian Cloud 等）を含むオフィス/SaaS スタック**：**Atlassian Labs `mcp-compressor`** を選択してください。
- **ローカルDB ＋ サードパーティ SaaS サーバーを集約し、TPA 隔離や SARIF 検査が欲しい場合**：**`mcpproxy-go`** が適しています。
- **Web GUI でワークスペース分離（`Finance & CRM` vs `Read-Only Analytics`）とツール単位トグルを管理したい場合**：**MetaMCP** を採用してください。
- **SQL / MongoDB / Airtable / Google Sheets のクエリが反復的な行配列を返し、`16KB` 切り捨てではなくロスレス圧縮（`40%〜80%+`）したい場合**：第1層折りたたみツールの下段に **Terse** を併用してください。
- **ローカル `stdio` スタック（`home-assistant`、`google-drive`、`mongodb`、`notion`、`feishu-lark`、`gbrain`、`obsidian`）を依存ゼロで `387` トークンへ集約し、`16KB` 暴走抑止とオフライン監査を行いたい場合**：**`hardfence`（`mcp-diet` + `token-autopsy`）** が最適です。

---

## よくある質問（FAQ）

### 1. データベース MCP サーバーはどの条件を満たすと折りたたみプロキシで実際にトークンを節約できますか？
元のスキーマ消費量がプロキシのマイクロカーネル固定費（`hardfence mcp-diet` で `387` トークン）を上回る場合、または他サーバーと同一プロキシを共有する場合にのみ純減となります。[`mongodb`](../tools/mongodb.md)（`34,827 → 387`、`-98.9%`）、[`supabase`](../tools/supabase.md)（`10,500 → 387`、`-96.3%`）、[`redis`](../tools/redis.md)（`8,328 → 387`、`-95.4%`）は単体でも大きく削減できますが、[`mysql`](../tools/mysql.md)（`77` トークン）は単独折りたたみで `-402.6%` の増加になります。

### 2. プロキシを使わずに `home-assistant`（`88,301` トークン）や `feishu-lark`（`14,153` → `100+` ツール）を削減する方法はありますか？
どちらもサーバー内蔵の制御フラグを備えています。`ha-mcp` は `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）を設定することで全 `87` スキーマの初期読み込みを回避できます。また `@larksuiteoapi/lark-mcp` は `-t preset.all` を指定しない限り `19` ツールの標準プリセットが適用されます。複数サーバーを併用する場合は、第1層プロキシで単一の `387` トークン表面にまとめるのが確実です。

### 3. なぜ `notion` は構造的ミニファイ後でも 22,030 トークンも残るのですか？
[`notion`](../tools/notion.md)（`@notionhq/notion-mcp-server`、`24` ツール、`23,921` 生トークン）の重量の大半は冗長な自然言語ではなく、深くネストされたブロック・プロパティ・リッチテキストの JSON Schema 木構造（例：`API-update-page-markdown` は生 `1,794` / ミニファイ後 `1,330`）に由来するためです。真の削減には遅延検索が不可欠です。

### 4. `@stripe/mcp` と `mcp-server-sqlite` のバージョン互換性には何に気をつけるべきですか？
`@stripe/mcp@0.2.5 --tools=all` がローカル `stdio` 動作の最終リリース（`22` ツール、`6,357` トークン）であり、`@stripe/mcp@0.3.x` ではリモートホスト版 `https://mcp.stripe.com` へ移行しています（`mcp-compressor` や `mcpproxy-go` のような HTTP/OAuth 対応プロキシが必要です）。SQLite では `jparkerweb/mcp-sqlite`（`8` ツール、`962` トークン）が正常に動作する一方、古い公式 Python 版 `mcp-server-sqlite==2025.4.25` は Python 3.14 / `mcp` 2.x 環境下で起動エラーを起こします。

### 5. カテゴリ3〜4 全23サーバーの個別ベンチマークはどこで確認できますか？
上記のデータベース表・オフィス/SaaS表内の各リンク（[`mongodb`](../tools/mongodb.md)、[`mysql`](../tools/mysql.md)、[`home-assistant`](../tools/home-assistant.md)、[`google-drive`](../tools/google-drive.md)、[`notion`](../tools/notion.md)、[`feishu-lark`](../tools/feishu-lark.md)、[`shopify`](../tools/shopify.md)、[`gbrain`](../tools/gbrain.md) など）から単体レポートを参照できます。全体ランキングは [50種MCPツールのトークン消費ベンチマーク総覧](./50-mcp-token-benchmark.md) および [日本語ベンチマーク一覧](../index.md) をご覧ください。

---

## ナビゲーション＆関連リンク

- **総覧・他領域レポート**：[50種MCPツール実測総覧](./50-mcp-token-benchmark.md) · [日本語ベンチマーク一覧](../index.md) · [動画・クリエイティブ MCP 横断評価](./video-mcp-token-benchmark.md) · [ブラウザ・開発・クラウド基盤 MCP 横断評価](./dev-cloud-mcp-token-benchmark.md)
- **言語切り替え**：[English](../../en/roundups/data-office-mcp-token-benchmark.md) · [簡体字中国語](../../zh-CN/roundups/data-office-mcp-token-benchmark.md)
- **比較ソリューション一次リンク**：[Anthropic Tool Search ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究報告](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian `mcp-compressor` ドキュメント](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` ドキュメント](https://docs.mcpproxy.app/) · [MetaMCP ドキュメント](https://docs.metamcp.com) · [Terse リポジトリ](https://github.com/inth3shadows/terse) · [`hardfence` リポジトリ](https://github.com/mikaozhao-dot/hardfence)
