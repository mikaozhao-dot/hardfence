[English](../../en/roundups/50-mcp-token-benchmark.md) | [簡体字中国語](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# 50種MCPツールのトークン消費ベンチマーク総覧：2,453ツール・1,070,315トークン/ターンの肥大化実態と6つの削減アーキテクチャ比較

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：本記事の筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。本ベンチマークでは、Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、Terse を含むすべての比較対象について、検証済みの強み、正当なトレードオフ、一次リポジトリおよび公式ドキュメントへのリンクを公平に掲載しています。`hardfence` 自身の制約（現時点ではローカル `stdio` トランスポート専用、Web UI なし、リモート HTTP/OAuth プロキシ非対応、Python `>=3.11` 必須、`16KB` の応答ハード切り捨てでありロスレスJSON再エンコードは行わない点）についても同様に率直に開示しています。また、本記事のローカル実測値はすべて `uvx hardfence mcp-audit` により完全オフライン環境で再現可能です。

Claude Code、Cursor、Codex CLI、Antigravity といったAIコーディング・自動化エージェントに Model Context Protocol（MCP）サーバーを接続すると、LLMは動画編集タイムライン、クラウド制御プレーン、監視ダッシュボード、データベース、各種エンタープライズ SaaS API を横断して直接操作できるようになります。しかしその一方で、**あらゆるターンに静かに課される入力トークン税**も発生します。標準的な MCP クライアントは起動時に `tools/list` を問い合わせ、ユーザーがプロンプトを1文字も入力する前、あるいはファイルを1つも開く前に、全ツールの JSON Schema 配列をモデルのシステムプレフィックスへ無条件に注入するためです。

推測や体感に頼らず、この固定コストを定量的に把握するため、私たちは **4つの実務領域にわたる主要MCPサーバー50製品** を体系的に監査しました。対象領域は **動画・3D・クリエイティブ制作（12製品）**、**ブラウザ・開発・クラウド基盤（15製品）**、**データベース・データウェアハウス（7製品）**、**オフィス・ナレッジベース・SaaS・自動化（16製品）** です。これら50サーバーが公開する上流サブツールは合計 **2,453個**、1ターンあたりの生スキーマ消費量は **1,070,315 トークン**（構造的な JSON ミニファイ後でも **522,162 トークン**）に達します。一方、決定論的な2ツール遅延検索マイクロカーネル（`hardfence mcp-diet`）配下へ統合すると、初期スキーマオーバーヘッドは1プロキシあたり固定 **387 トークン/ターン** まで圧縮されます。

---

## データソースと計測境界

本ベンチマークの数値はすべて、`hardfence` の依存ゼロ決定論的トークン推定器 `estimate_tokens()`（`skills/mcp-diet/scripts/schema_minifier.py`）を用いて、`tools/list` から取得した JSON 定義を直接計算したものです。

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

ここで `utf8_bytes` はツール名・説明文・JSON Schema パラメータをシリアライズした UTF-8 バイト長、`punct_count` は JSON 構造記号（`{}[]:,"`）の出現回数を表します。また、構造的ミニファイ値は `minify_tool_schema()` によって計測しており、必須フィールド名・型・浅いパラメータ構造を維持したまま、冗長な自然言語説明文・メタデータキー・重複ラッパー記述を除去したサイズを示しています。

厳格な実証的来歴（プロベナンス）を保つため、50サーバーは明確に区分された2つのデータソース階層に分類しています。

1. **実機ワークステーション実測（`local_measured` — 30サーバー）**：macOS 本番ワークステーション上で稼働中の `stdio` MCP サーバープロセスに対するライブプローブ（`mcp_probe.probe_server`）、またはワークステーション上の永続化された Antigravity MCP スキーマキャッシュから直接取得した数値です（ローカル環境衛生のためホームディレクトリパスは伏せ、汎用プローブまたはキャッシュ識別子のみ記載しています）。
2. **公開リポジトリスキーマ抽出（`public_repo_extracted` — 20サーバー）**：ローカルデーモンやクラウド SaaS 認証情報、デスクトップアプリの実行環境が利用できないサーバーについて、固定された上流 GitHub コミット、公式ツールスナップショットファイル、または公開済み npm/PyPI パッケージからツール定義を直接抽出した数値です。正確なコミット SHA とソースファイルパスは各個別ツールレビュー記事に記録しています。

### 領域別サマリーとクロスドメイン分布

| 領域まとめ記事 | サーバー数（実機実測 / リポジトリ抽出） | 上流ツール総数 | 生トークン / ターン | ミニファイ後 | 折りたたみ後（`mcp-diet`） | 領域内最大消費サーバー |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [動画・クリエイティブ MCP 横断評価](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233,353 | 123,668 | 387 / プロキシ | [`davinci-resolve`](../tools/davinci-resolve.md) (37ツール, 39,780) |
| [ブラウザ・開発・クラウド基盤 MCP 横断評価](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1,064 | 507,596 | 228,875 | 387 / プロキシ | [`sentry`](../tools/sentry.md) (90,743) |
| [データベース・データウェアハウス MCP 横断評価](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57,944 | 28,957 | 387 / プロキシ | [`mongodb`](../tools/mongodb.md) (34,827) |
| [オフィス・ナレッジ・SaaS・自動化 MCP 横断評価](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271,422 | 140,662 | 387 / プロキシ | [`home-assistant`](../tools/home-assistant.md) (88,301) |
| **全50ベンチマーク対象サーバー合計** | **50 (30 / 20)** | **2,453** | **1,070,315** | **522,162** | **387 / スタック** | **`sentry` (90,743)** |

集計データから、直感に反する重要な構造的知見が4点浮かび上がります。

- **開発・クラウド基盤とオフィス/SaaS がスキーマ体積の大半を占める**：カテゴリ2（`507,596` トークン、全体の `47.4%`）とカテゴリ4（`271,422` トークン、`25.4%`）にカテゴリ1（`233,353` トークン、`21.8%`）を加えた3領域だけで、初期スキーマ重量全体の **94.6%** を占めています。
- **1ツールあたりの平均重量差は最大19倍に達する**：[`shopify`](../tools/shopify.md)（`@shopify/dev-mcp`）はツール数がわずか5個であるにもかかわらず、`learn_shopify_api` 単体で **4,209 トークン**、1ツール平均 **1,492 トークン** を消費します。[`firecrawl`](../tools/firecrawl.md) は平均 **1,358 トークン/ツール**、[`sentry`](../tools/sentry.md) は平均 **1,149 トークン/ツール**（`get_issue_details` 単体で **5,295 トークン**）であるのに対し、[`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）は1ツールわずか **77 トークン** です。
- **JSON ミニファイだけでは解決しない**：50サーバーすべての冗長な説明文を削除してパラメータ構造を圧縮しても、合計 **522,162 トークン**（平均削減率 `-51.2%`）が残り、200k コンテキストウィンドウの 2.5 倍を超過します。さらに [`premiere-pro`](../tools/premiere-pro.md)（283ツール）、[`linear`](../tools/linear.md)（198ツール）、[`cloudflare`](../tools/cloudflare.md)（172ツール）、[`github`](../tools/github.md)（158ツール）、[`azure`](../tools/azure.md)（133ツール）の5製品は単体で **Cursor の40ツール上限** および **OpenAI の128関数上限** を突破します。
- **超軽量な単一ツールサーバーを単独で折りたたむのは逆効果**：[`mysql`](../tools/mysql.md)（`benborla/mcp-server-mysql`）は元のスキーマが **77 トークン** しかないため、固定 **387 トークン** の `mcp-diet` プロキシを単独で被せると **-402.6%** の純増となります。プロキシによる遅延折りたたみは、高ツール数・大スキーマ容量のサーバーや複数サーバーの統合構成で初めて効果を発揮します。

---

## 実機ワークステーション常駐5サーバー基準（99,331 → 387 トークン/ターン）

50サーバーを個別に比較する前に、実際のクリエイティブ兼エンジニアリング本番ワークステーションで日常的に常駐起動している5つの MCP サーバーを同時マウントした際の固定コストを確認します。

| MCPサーバー | データソース | パイプライン上の役割 | ツール数 | 生トークン / ターン | 平均 / ツール | ミニファイ後 | 折りたたみ後（`387`） |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 実機ワークステーション実測 | NLEタイムライン、カラーページ、メディアプール、書き出し | 37 | 39,780 | 1,075 | 3,411 | 387 (-99.0%) |
| [`libtv`](../tools/libtv.md) | 実機ワークステーション実測 | 生成動画・画像キャンバス＆絵コンテ制作 | 70 | 38,413 | 549 | 23,787 | 387 (-99.0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | 実機ワークステーション実測 | ライブブラウザ検証・DOM/ネットワーク・公開チェック | 33 | 9,165 | 278 | 6,073 | 387 (-95.8%) |
| [`editroom`](../tools/editroom.md) | 実機ワークステーション実測 | カット編集補助・字幕・音声トラック処理 | 44 | 8,502 | 193 | 6,792 | 387 (-95.4%) |
| [`gbrain`](../tools/gbrain.md) | 実機ワークステーション実測 | プロジェクト知識ベース・永続メモリ検索 | 9 | 3,471 | 386 | 3,095 | 387 (-88.9%) |
| **5サーバー常駐合計** | **実機ワークステーション実測** | **標準常駐ワークステーション構成** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** |
| *(追加オプション)* [`comfy-mcp`](../tools/comfy-mcp.md) | 実機ワークステーション実測 | ローカル ComfyUI ノードワークフロー連携 | +39 | ≈ +19,341 | 496 | +3,909 | 387 に統合 |
| **6サーバー拡張スタック合計（6-server expanded）** | **実機ワークステーション実測** | **フルNLE + ComfyUIノード制作ワークステーション** | **232** | **118,672 (>118k)** | **512** | **47,067** | **387 (-99.7%)** |

*（[`comfy-mcp`](../tools/comfy-mcp.md) の計測注記：正準ベースラインは `39` ツール ≈ `19,341` トークン/ターンに固定されています。ローカル環境上の `comfy_mcp` v0.10.0 に対する実機 `stdio` ライブプローブでは `39` ツール = `17,510` 生トークンが計測されており、同じ39ツール構成を保ったまま上流の docstring 微調整が反映された差異となっています。）*

遅延折りたたみを行わずにこれら5つの常駐サーバーを接続すると、モデルがユーザーのコードやプロジェクトデータを1行も読む前の **第1ターン目で 99,331 入力トークン**（200k コンテキストウィンドウのほぼ半分）が消費されます。`hardfence mcp-diet` で多重化すると、193個の上流ツールすべてが2つの軽量マイクロカーネルツール（`mcp_discover` + `mcp_invoke`）背後に格納され、初期スキーマオーバーヘッドは **99,331 → 387 トークン/ターン（-99.6%）** へと削減されます。

---

## 50種MCPツール完全ベンチマーク総表

以下の総表では、ベンチマーク対象となった **全50個のMCPサーバー** を1ターンあたりの生スキーマ消費量（`raw_tokens`）の降順で並べています。各行は個別ツール詳細レビュー記事へリンクされており、折りたたみ後トークン数（`387`）、削減率（単一サーバー折りたたみ換算）、肥大化診断タグ、最重サブツール名と生トークン数、および重要なモード別注記を明記しています。

| 順位 | サーバー名（`slug`） | カテゴリ | データソース | ツール数 | 生トークン | 平均/ツール | ミニファイ後 | 折りたたみ後 | 削減率 | 肥大化タグ | 最重ツール（生トークン）＆モード注記 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | 開発・クラウド | 実機実測 | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | 冗長説明、深層スキーマ、重複Enum | `get_issue_details` (5,295); `get_alert_rule` (2,966); `get_issue_activity` (2,304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | オフィス・SaaS | 公開リポジトリ抽出 | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | 冗長説明、深層スキーマ、重複Enum | `ha_manage_backup` (4,208); `ha_manage_app` (3,585); `ha_get_logs` (3,146). *デフォルト `ENABLE_TOOL_SEARCH=false`。`=true` 設定で内蔵検索が有効化* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | 開発・クラウド | 実機実測 | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | 深層スキーマ、重複Enum、ツール乱立 | `linear_searchIssues` (2,098); `linear_updateDocument` (1,134); `linear_createManagedOAuthApplication` (1,016). *`@tacticlaunch/mcp-linear` を計測；`jerhadf/linear-mcp-server` は5ツール構成* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | 開発・クラウド | 実機実測 | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | 冗長説明、深層スキーマ、重複Enum | `get_window_state` (3,995); `start_session` (2,428); `drag` (2,263). *実機プローブ 63,122 tok（旧Antigravityキャッシュスナップショットは 41,836 tok）* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | 開発・クラウド | 公開リポジトリ抽出 | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | 深層スキーマ、重複Enum、ツール乱立 | `query_worker_observability` (1,997); `get_bots_data` (1,506); `get_http_data` (1,496). *ドメインWorker集約版；新版 `cloudflare/mcp` は2ツール Code Mode を採用* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | 開発・クラウド | 実機実測 | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | 冗長説明、深層スキーマ、重複Enum | `jobs_search` (3,562); `firecrawl_search` (3,114); `firecrawl_research_lookup_protein` (2,987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | 開発・クラウド | 公開リポジトリ抽出 | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | 冗長説明、深層スキーマ、重複Enum | `azmcp_cloudarchitect_design` (1,397); `azmcp_deploy_architecture_diagram_generate` (1,188). *`--mode all`（133コマンド）を抽出；デフォルト `namespace` モードは約32ルーターに集約* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | 開発・クラウド | 公開リポジトリ抽出 | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | 深層スキーマ、重複Enum、メタデータノイズ | `projects_write` (2,125); `custom_properties_write` (1,176); `issue_write` (1,138). *159スナップショットから重複除外した158ツール（7件の `*_output.snap` は除外）* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | オフィス・SaaS | 公開リポジトリ抽出 | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | 深層スキーマ、重複Enum、ツール乱立 | `applyParagraphStyle` (1,863); `formatGoogleDocParagraph` (1,793); `styleDocTable` (1,433). *Drive、Docs、Sheets、Slides、Calendar、管理機能を単一サーバーへ統合* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | 動画・クリエイティブ | 実機実測 | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | 冗長説明、メタデータノイズ、ツール乱立 | `timeline` (6,142); `resolve_control` (3,342); `media_analysis` (3,036). *5サーバー常駐基準に含まれる* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | 動画・クリエイティブ | 実機実測 | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | 冗長説明、深層スキーマ、重複Enum | `ask_followup_questions` (2,049); `export_video` (1,994); `update_node` (1,740). *5サーバー常駐基準に含まれる* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | 動画・クリエイティブ | 実機実測 | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | 深層スキーマ、重複Enum、メタデータノイズ | `build_brand_spot_from_mogrt_and_assets` (1,272); `assemble_product_spot` (1,140). *`PREMIERE_MCP_TOOLSET=full`（283ツール）vs デフォルト5ツール検索モード（839 tok）* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | データベース | 公開リポジトリ抽出 | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | 冗長説明、深層スキーマ、重複Enum | `atlas-streams-build` (5,495); `export` (3,590); `explain` (3,578). *全49ツール（Atlas認証情報なし時はコア27ツールのみ登録）* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | 動画・クリエイティブ | 公開リポジトリ抽出 | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | 冗長説明、深層スキーマ、重複Enum | `manage_physics` (2,332); `manage_ui` (2,081); `manage_graphics` (1,928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | オフィス・SaaS | 実機実測 | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | 深層スキーマ | `API-update-page-markdown` (1,794); `API-post-search` (1,459); `API-patch-page` (1,215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | 開発・クラウド | 実機実測 | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | 冗長説明、ツール乱立 | `jira_update_issue` (1,210); `jira_get_issue` (1,030); `jira_update_proforma_form_answers` (829). *`mcp-atlassian` で Jira 認証情報のみ有効化して計測* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | 動画・クリエイティブ | 実機実測 | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | 冗長説明、深層スキーマ、重複Enum | `animate-to-audio` (1,634); `animate-from-data` (1,592); `populate-template` (1,355). *`a-y-ibrahim/after-effects-mcp@1.13.0`；`Dakkshin` フォークは13ツール公開* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | 動画・クリエイティブ | 実機実測 | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | 冗長説明、深層スキーマ、メタデータノイズ | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *正準ベースライン 19,341 tok（ローカル v0.10.0 実機プローブは 17,510 tok）* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | 開発・クラウド | 実機実測 | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | 深層スキーマ、重複Enum、ツール乱立 | `create_merge_request_thread` (1,713); `list_issues` (903); `list_merge_requests` (844). *デフォルト40コアツール；オプション群有効化で288ツールまで拡張* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | オフィス・SaaS | 公開リポジトリ抽出 | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | 冗長説明、深層スキーマ | `draft_gmail_message` (3,899); `send_gmail_message` (3,601); `get_gmail_message_content` (1,395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | オフィス・SaaS | 実機実測 | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | 深層スキーマ、重複Enum、メタデータノイズ | `im_v1_chat_create` (2,299); `bitable_v1_appTable_create` (2,142); `im_v1_message_create` (1,262). *デフォルトプリセット19ツール；`-t preset.all` で100超のツールを展開* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | オフィス・SaaS | 実機実測 | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | 冗長説明、ツール乱立 | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`mcp-atlassian` で Confluence 認証情報のみ有効化して計測* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | オフィス・SaaS | 公開リポジトリ抽出 | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | 冗長説明、深層スキーマ、重複Enum | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | オフィス・SaaS | 実機実測 | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | 冗長説明、深層スキーマ、重複Enum | `hubspot-search-objects` (1,252); `hubspot-create-property` (1,180); `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | 動画・クリエイティブ | 公開リポジトリ抽出 | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | 冗長説明、ツール乱立 | `set_blueprint_variable_properties` (1,888); `add_node` (1,277); `set_node_property` (1,209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | データベース | 実機実測 | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | 冗長説明、深層スキーマ、重複Enum | `create_notebook` (1,414); `query_logs` (808); `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | オフィス・SaaS | 公開リポジトリ抽出 | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | 重複Enum、ツール乱立 | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress`（73ツール）vs 公式3メタツール構成 `WordPress/mcp-adapter`* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | 動画・クリエイティブ | 実機実測 | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | 冗長説明、重複Enum | `edit` (4,798); `inspect` (587); `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | 開発・クラウド | 実機実測 | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | 冗長説明、深層スキーマ、重複Enum | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587). *5サーバー常駐基準に含まれる* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | 動画・クリエイティブ | 実機実測 | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | 冗長説明、深層スキーマ、ツール乱立 | `set_transform` (1,109); `set_effects` (727); `export` (520). *5サーバー常駐基準に含まれる* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | データベース | 公開リポジトリ抽出 | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | 冗長説明、深層スキーマ、ツール乱立 | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | オフィス・SaaS | 実機実測 | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | 冗長説明、深層スキーマ、重複Enum | `learn_shopify_api` (4,209); `validate` (1,167); `feedback` (1,006). *全50サーバー中、1ツールあたり平均が最高（1,492 tok）* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | オフィス・SaaS | 実機実測 | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | 冗長説明、深層スキーマ、重複Enum | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | 開発・クラウド | 公開リポジトリ抽出 | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | 冗長説明 | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *デフォルト `core`+`config`（23ツール）；オプションツール群で43以上追加* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | 動画・クリエイティブ | 公開リポジトリ抽出 | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | 冗長説明、深層スキーマ | `add_text_segment` (1,434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | オフィス・SaaS | 実機実測 | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | 冗長説明、深層スキーマ、重複Enum | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`（`0.3.x` からリモートホスト版へ移行）* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | 開発・クラウド | 実機実測 | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | 深層スキーマ、メタデータノイズ、ツール乱立 | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | 開発・クラウド | 実機実測 | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | 冗長説明、深層スキーマ、メタデータノイズ | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | オフィス・SaaS | 公開リポジトリ抽出 | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | 冗長説明 | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | オフィス・SaaS | 実機実測 | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | 深層スキーマ、メタデータノイズ | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | 動画・クリエイティブ | 実機実測 | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | 冗長説明、重複Enum、メタデータノイズ | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | オフィス・SaaS | 実機実測 | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | 深層スキーマ | `remember` (736); `context_pack` (632); `recall` (613). *5サーバー常駐基準に含まれる* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | 開発・クラウド | 公開リポジトリ抽出 | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | 深層スキーマ | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | オフィス・SaaS | 実機実測 | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | 冗長説明 | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | 開発・クラウド | 公開リポジトリ抽出 | 3 | 2,266 | 755 | 331 | 387 | 82.9% | 冗長説明、深層スキーマ | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server`；`aws-iac` は8ツール（4,770 tok）、`ccapi` は14ツール追加* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | データベース | 公開リポジトリ抽出 | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | コンパクト（Compact） | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | データベース | 公開リポジトリ抽出 | 8 | 1,286 | 161 | 899 | 387 | 69.9% | コンパクト（Compact） | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`（アーカイブ済みAnthropic単一ツール版は42 tok）* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | 動画・クリエイティブ | 実機実測 | 2 | 1,141 | 570 | 541 | 387 | 66.1% | 深層スキーマ | `download_figma_images` (803); `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | データベース | 実機実測 | 8 | 962 | 120 | 742 | 387 | 59.8% | メタデータノイズ | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite` を計測（公式Python版は Python 3.14 / `mcp` 2.x でエラー終了）* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | データベース | 公開リポジトリ抽出 | 1 | 77 | 77 | 77 | 387 | **-402.6%** | コンパクト（Compact） | `mysql_query` (77). *単独折りたたみでは純増（77 < 387）。複数サーバー統合スタックでのみ有効。比較：`googleapis/mcp-toolbox` MySQL（11ツール）* |

---

## トークン請求額が急増する構造的理由：第1層（`tools/list`）と第2層（`tools/call`）

50サーバーの分布を詳しく分析すると、エンジニアリング上きわめて重要な区別が見えてきます。**初期スキーマ肥大化（第1層）を解決しても、実行時レスポンス肥大化（第2層）は自動的に解決しない**（その逆も然り）という事実です。

### 第1層：初期スキーマ税と Prompt Caching が機能不全に陥る4つの要因

標準的な MCP クライアントは、毎ターン送信されるシステムプレフィックスにすべての `tools/list` 定義を固定配置します。極端な2例を見ると、その膨張速度は明確です。

- **[`sentry`](../tools/sentry.md)（79ツール、90,743 トークン）**：`get_issue_details` わずか1つのツール定義だけで **5,295 トークン** を消費します。詳細な Markdown ガイド、ネストされたフィルタ Enum、組織・プロジェクト解決ルールがそのままスキーマに埋め込まれているためです。
- **[`home-assistant`](../tools/home-assistant.md)（87ツール、88,301 トークン）**：デフォルト設定の `ENABLE_TOOL_SEARCH=false` では、管理系5ツール（`ha_manage_backup`、`ha_manage_app`、`ha_get_logs`、`ha_get_integration`、`ha_set_integration`）だけで、スマートホーム操作を実行する前に **16,699 トークン** を消費します。

多くのチームは Anthropic や OpenAI の **Prompt Caching（プレフィックスキャッシュ）** でこのコストを相殺できると期待しますが、実際のワークフローでは次の4つの境界条件によってキャッシュが頻繁に崩壊（Cache Collapse）します。

1. **5分間の TTL 失効**：コードレビューの精読、DaVinci ProRes レンダリング待ち、CI ビルド結果の確認などで5分以上間が空くとキャッシュが失効し、次の1行プロンプトで 50k〜100k スキーマトークンのフルキャッシュ書き込み料金が再発生します。
2. **サブエージェントと並列ワーカーの分岐**：サブエージェントやヘッドレス CLI プロセスを起動するたび、コールドスタートのプレフィックス計算コストを個別に支払うことになります。
3. **サーバー再起動とツール順序の微小変化**：クラッシュしたローカル MCP サーバーの再接続や環境フラグの切り替えによって `tools/list` の順序やバイト列がわずかに変化すると、システムプレフィックスのハッシュが変わりキャッシュが全面再構築されます。
4. **アテンション希薄化とクライアント上限**：キャッシュがヒットした状態であっても、150〜280個のスキーマがコンテキスト内に並んでいるとツール選択精度が低下し、Cursor の40ツール上限や OpenAI の128関数上限に抵触します。

対極に位置するのが **[`mysql`](../tools/mysql.md)**（`benborla/mcp-server-mysql`）です。単一の `mysql_query` ツールのみで **77 トークン** しか消費しません。この77トークンのサーバーに単独で `387` トークンのプロキシを被せると **-402.6% の純増（マイナス削減）** になります。単独の遅延折りたたみはスキーマ合計が概ね `400〜1,000+` トークンを超える場合、または複数の軽量サーバーを1つの共有 `387` トークンプロキシへ集約する場合にのみペイします。

### 第2層：実行時レスポンスの雪だるま式増大（`tools/call`）

ツールが実行されると、**第2層** の問題が始まります。`github` で Pull Request 一覧を取得する、`sentry` でエラースタックトレースをダンプする、`google-drive` でスプレッドシートのセルを読み取る、`davinci-resolve` でタイムラインクリップ一覧を出力するといった操作を行うと、数キロバイト〜数十キロバイトの反復的な JSON 配列が会話履歴へ注入されます。コマンドウィンドウから流れて消えるシェルログとは異なり、あらゆる `tools/call` の出力はメッセージ履歴に残り、コンテキスト圧縮（Compaction）が走るまで **以降の全ターンで繰り返し再送信・再課金** されます。

---

## 6つの主要MCPトークン削減ソリューション公平比較

トランスポート、対応クライアント、セキュリティ要件、第2層ペイロード圧縮のすべてを単一のアーキテクチャで満たせるわけではありません。以下に、代表的な6つのアプローチの実証済み特性を整理します。

| ソリューション | 主な対象層 | 対応トランスポート・クライアント | 仕組みと公開インターフェース | 検証済み削減効果 | ランタイム / ライセンス | 正直なトレードオフ・制約 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | マネージド API および Claude Code 専用 | 非コアツールや `mcp_toolset` に `defer_loading: true` を設定し、サーバー側の正規表現（`tool_search_tool_regex_20251119`）または BM25（`tool_search_tool_bm25_20251119`）でオンデマンド展開 | 初期トークン約 **85%** 削減（[Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)） | Anthropic サーバー内蔵 API（プロプライエタリ） | Claude API と Claude Code にベンダーロックインされ、Cursor・Codex CLI・Antigravity では利用不可。第2層のレスポンス圧縮は行わない。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ + 任意の第2層縮小 | `stdio`、`streamable-http`、`sse`、OAuth。あらゆる MCP クライアント | `get_tool_schema` + `invoke_tool` ファサード（`low`/`medium`/`high`/`max` の圧縮段階）＋ オプトイン `--shrinkfit`（20k文字超を縮小・復元） | 初期スキーマ **70%〜97%** 削減 | コンパイル済み Rust コア + Python（`mcp-compressor==0.40.3`）/ TS バインディング（Apache-2.0） | ネイティブコンパイルバイナリ（Rust/PyO3/napi-rs）に依存。オフラインの非MCPセッション課金監査やキャッシュ崩壊フォレンジック機能は備えない。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | `stdio`、`streamable-http`、`sse`。あらゆる MCP クライアント | ローカル Go デーモンによる BM25 検索（`retrieve_tools`、`describe_tool`、`call_tool_read`/`write`/`destructive`）＋ TPA ツールポイズニング隔離＆SARIFスキャン | BM25 により初期定義を大幅削減。40/128ツール上限を回避 | コンパイル済み Go バイナリ + 内蔵 Web UI / macOS メニューバーアプリ（MIT） | 常駐デーモン管理と隔離承認ワークフローが個人ローカル環境ではやや重い。第2層のロスレス JSON 構造圧縮は行わない。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** ([公式ドキュメント](https://docs.metamcp.com)) | 第1層：サーバー分離 | `stdio`、`streamable-http`、`sse`。あらゆる MCP クライアント | Web GUI ゲートウェイでサーバーを Namespace / Workspace ごとに分離（`ServerName__toolName`）＋ ツール単位の有効/無効トグル | ワークスペース分割粒度に依存 | Docker Compose + Node.js + バックエンドDB（MIT） | アクティブな同一ワークスペース内ではターンごとの自動 BM25 折りたたみを行わない。インフラ構成が重く、上流 README にメンテナンス遅延の注記あり。 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | `stdio` 透過プロキシ。あらゆる `stdio` クライアント | ロスレス構造化シリアライズ（`__terse_dict__` + `__terse_table__`）＋ コール間差分抽出（`terse-mcp==0.52.2`） | GitHub API ペイロード **59.1%** 削減、冗長 JSON **40%〜80%+** 削減、MCP 結果コスト **22.6%** 削減（セッション全体請求額では 0.71% 相当） | Python `terse-mcp` パッケージ（MIT） | `tools/list` スキーマは一切折りたたまない（第1層コストは100%残存）。初回フォーマット説明プロンプトが発生し、第1層ツールとの併用が前提。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *（筆者開発）* | 第1層 + `16KB` 上限 + 監査フォレンジック | `stdio` 専用。Claude Code、Cursor、Codex CLI、Antigravity | `mcp-diet`（`mcp_discover` + `mcp_invoke` = `387` tok/ターン、`<0.2ms` Okapi BM25 `k1=1.5, b=0.75`、深度階層ミニファイ、`16KB` 切り捨て）＋ `token-autopsy` ＋ 3種フック | 5サーバー基準で **99.6%** 削減（`99,331 → 387`）、93ツールデモで **98.62%** 削減（`28,050 → 387`） | 純 Python `>=3.11` 標準ライブラリのみ、外部依存0、AST 検証済み完全非通信（MIT；PyPI `hardfence v1.1.3`） | 現時点では `stdio` 専用（Web UI なし、リモート HTTP/OAuth プロキシ非対応）。Python `>=3.11` 必須。ロスレス JSON 再エンコードではなく `16KB`（`16,384 B`）ハード切り捨てを採用。 |

### アーキテクチャ上のトレードオフ判断ポイント

- **Claude 環境でローカルミドルウェアをゼロにしたい場合**：Anthropic の `defer_loading` は最もクリーンな純正選択肢であり、プロンプトキャッシュ境界もネイティブに保持されます。ただし、巨大マルチサーバー構成における削減率（**約85%**）は `mcp-diet` の **99%+** に及ばず、Cursor や Codex へ切り替えた瞬間に使えなくなります。
- **リモートの Streamable HTTP や OAuth が必須の場合**：Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/)（`--shrinkfit` 含む）および [`mcpproxy-go`](https://docs.mcpproxy.app/) は、`hardfence` と `terse` が `stdio` 専用設計として意図的に対象外としているリモートトランスポートをカバーしています。
- **信頼できないコミュニティ製サーバーの隔離が必要な場合**：[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) は BM25 検索に加えて Tool Poisoning Attack（TPA）隔離と Snyk/Semgrep/Trivy による SARIF スキャンを備えています。一方、`hardfence` はローカルの `egress-shield`、`atomic-edit-guard`、`slop-gate` フックに注力しています。
- **第2層ペイロードが請求額の大半を占めている場合**：第1層折りたたみツール（`mcp-diet`、`mcp-compressor`、または `defer_loading`）の下段に [`terse`](https://github.com/inth3shadows/terse) を重ねてください。Terse 自身の計測でも、第2層圧縮は MCP 結果トークンを `22.6%`（GitHub リストで `59.1%`）削減する一方、キャッシュ済みターンが支配的な Claude Code セッション全体では `0.71%` の圧縮に留まることが示されており、闇雲に最適化する前にセッション内のどこでトークンが消費されているかを監査する重要性がわかります。

---

## 60秒CLIセルフ監査プレイブックと選定マトリクス

プロキシを導入する前に、まずは外部ネットワーク通信ゼロのオフライン CLI でローカル設定の実測値を計測してください。

```bash
# 1. 現在設定されている MCP サーバーと各ツールのスキーマ重量をオフライン計測（読み取り専用・非通信）
uvx hardfence mcp-audit

# 2. 過去7日間のローカルセッションログから消費要因（スキーマ再送・キャッシュ崩壊・ツール応答）を特定
uvx hardfence autopsy --days 7
```

`mcp-audit` の出力を確認する際は、次の2つの実証的しきい値を基準にしてください。

- **単一サーバーしきい値（`>5,000 tok/ターン`）**：順位1位の [`sentry`](../tools/sentry.md)（90,743）から41位の [`blender`](../tools/blender.md)（5,551）まですべてが第1ターンで `5,000` トークンを超えており、遅延折りたたみの即効性があります。
- **スタック合計しきい値（`>15,000 tok/ターン` または `>40 ツール`）**：[`postgresql`](../tools/postgresql.md)（`1,286`）、[`sqlite`](../tools/sqlite.md)（`962`）、[`mysql`](../tools/mysql.md)（`77`）のようなコンパクトなサーバーであっても、重い SaaS やクラウド系サーバーと同時マウントする場合は共有の `387` トークン統合プロキシ配下にまとめる方が合理的です（逆に [`mysql`](../tools/mysql.md) を単体で折りたたむと `-402.6%` の損失になります）。

### 運用制約別の選定決定マトリクス

| 運用上の主な制約 | 推奨アーキテクチャ | 選定理由 |
| :--- | :--- | :--- |
| Claude Code / Anthropic Messages API のみを利用 | **Anthropic Tool Search（`defer_loading: true`）** | プロキシプロセス不要で初期約85%削減、キャッシュ境界をネイティブ維持 |
| リモート Streamable HTTP / SSE / OAuth サーバーを複数 IDE から利用 | **Atlassian Labs `mcp-compressor`** | Rust コア、`stdio` + HTTP + OAuth 対応、オプトイン `--shrinkfit` 搭載 |
| 未検証のサードパーティ MCP を含み、TPA 隔離や SARIF 検証が必要 | **`mcpproxy-go`** | Go デーモン + BM25 + Tool Poisoning Attack 隔離機能 |
| ブラウザ管理画面で複数チームのワークスペースを切り替えたい | **MetaMCP** | Web GUI による Namespace / Workspace 単位の物理分離とツール単位トグル |
| 第1層折りたたみ後の巨大な反復 JSON 配列（`github`、`sentry`、タイムライン等）を圧縮したい | **Terse**（第1層折りたたみツールの下段に併用） | ロスレスな `__terse_dict__`/`__terse_table__` 圧縮（GitHub で 59.1% 削減） |
| 外部依存ゼロのローカル `stdio` スタック ＋ セッション消費要因の事後監査 | **`hardfence`（`mcp-diet` + `token-autopsy`）** | 外部依存0・`387` tok/ターン上限・`16KB` 安全弁・オフライン `autopsy` 分析 |

---

## よくある質問（FAQ）

### 1. 人気 MCP サーバー50製品を同時にマウントすると何トークン消費しますか？
本データセットで監査した50サーバー（実機ワークステーション実測 `30` 製品 ＋ 公開リポジトリスキーマ抽出 `20` 製品）の合計は、上流ツール **2,453個**、1ターンあたり **1,070,315 生スキーマトークン**（構造的 JSON ミニファイ後でも **522,162 トークン**）に達します。BM25 遅延検索プロキシ（`hardfence mcp-diet`）配下に集約すると、初期公開インターフェースを **387 トークン/ターン** まで圧縮できます。

### 2. なぜ `mysql` は単独折りたたみ時に `-402.6%` の悪化になるのですか？
`benborla/mcp-server-mysql` が公開しているのはわずか **77 トークン** の `mysql_query` ツール1個だけだからです。一方、2ツール型の遅延検索プロキシ（`mcp_discover` + `mcp_invoke`）には固定のマイクロカーネルオーバーヘッド（`hardfence mcp-diet` の場合は `387` トークン）が存在します。`77` トークンのサーバーを単独でラップすると `310` トークンの純増（`-402.6%`）となります。遅延プロキシで純減を得るには、上流スキーマ合計が `387` トークンを上回る（実務上は `1,000〜5,000+` トークン以上、または複数サーバーの統合構成である）ことが条件となります。

### 3. JSON ミニファイだけで遅延検索なしにスキーマ肥大化は解決できますか？
いいえ。50サーバー全体で積極的な構造的ミニファイ（`minify_tool_schema()`）を適用しても、生スキーマ `1,070,315` から `522,162` トークン（`-51.2%`）までしか減りません。さらに [`notion`](../tools/notion.md)（`23,921 → 22,030`）や [`docker`](../tools/docker.md)（`3,232 → 3,151`）のような高密度APIでは削れる自然言語自体が少なく、オンデマンド検索を導入しない限り Cursor の40ツール上限や OpenAI の128関数上限にも抵触し続けます。

### 4. どの MCP カテゴリが1ターンあたりのトークン消費を最も押し上げていますか？
**ブラウザ・開発・クラウド基盤** が50サーバー中で最大のカテゴリであり、15サーバー（`1,064` ツール）の合計は **507,596 生トークン/ターン** に達し、全データセットの約半分（`47.4%`）を占めています。上位は [`sentry`](../tools/sentry.md)（`90,743`）、[`linear`](../tools/linear.md)（`77,477`）、[`cua-driver`](../tools/cua-driver.md)（`63,122`）です。詳細は [ブラウザ・開発・クラウド基盤 MCP 横断評価](./dev-cloud-mcp-token-benchmark.md) をご参照ください。

### 5. 自分の `.mcp.json` で安全にこれらの数値を再現検証するにはどうすればよいですか？
ターミナルで `uvx hardfence mcp-audit` を実行してください。Python `>=3.11` 標準ライブラリのみを用いて、外部ネットワーク通信を一切行わずに設定済みローカル `stdio` サーバーを読み取り専用で計測します（`arena/verify_all.py` が AST 検査によってネットワーク系モジュールのインポートがゼロであることを検証しています）。続いて `uvx hardfence autopsy --days 7` を実行すると、スキーマ再送・キャッシュ崩壊・`tools/call` 応答のいずれが実際のトークン消費の主因であるかを特定できます。

---

## ナビゲーション＆領域別詳細レポート

- **領域別まとめ記事**：[動画・クリエイティブ MCP 横断評価（12ツール）](./video-mcp-token-benchmark.md) · [ブラウザ・開発・クラウド基盤 MCP 横断評価（15ツール）](./dev-cloud-mcp-token-benchmark.md) · [データベース・オフィス/SaaS MCP 横断評価（23ツール）](./data-office-mcp-token-benchmark.md)
- **ベンチマーク一覧・言語切り替え**：[日本語ベンチマーク一覧](../index.md) · [English](../../en/roundups/50-mcp-token-benchmark.md) · [簡体字中国語](../../zh-CN/roundups/50-mcp-token-benchmark.md)
- **比較対象ソリューション一次リンク**：[Anthropic Tool Search 公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究報告](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)（[ドキュメント](https://atlassian-labs.github.io/mcp-compressor/)） · [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)（[ドキュメント](https://docs.mcpproxy.app/)） · [MetaMCP](https://github.com/metatool-ai/metamcp)（[ドキュメント](https://docs.metamcp.com)） · [Terse](https://github.com/inth3shadows/terse) · [`hardfence`](https://github.com/mikaozhao-dot/hardfence)
