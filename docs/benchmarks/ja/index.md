[ルートハブ](../../index.md) | [llms.txt](./llms.txt) | [完全カタログ (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# hardfence 50+4 MCP トークン消費ベンチマーク総覧（日本語インデックス）

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 50種のMCPサーバーを収録（2,453ツール、1,070,315 raw tok/ターン、最小化後 522,162 tok/ターン；実機ワークステーション実測 30件 / 公開リポジトリスキーマ抽出 20件）。常駐5サーバー基準：193ツール = 99,331 → 387 tok/ターン（-99.6%）；`comfy-mcp`：39ツール ≈ 19,341 tok/ターン（ローカル v0.10.0 実測 17,510 tok）。
>
> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の作者です。Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、Terse と公平に比較し、`hardfence` の制約（`stdio` 専用、Python `>=3.11` 必須、`16KB` 応答ハード切り詰め、Web UI・リモート HTTP/OAuth 非対応）も明示しています。`uvx hardfence mcp-audit` でオフライン再現可能です。

## 4本の横断まとめ記事

| Slug | 横断記事タイトル | 対象範囲 |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [50種MCPツールのトークン消費ベンチマーク総覧：2,453ツール・1,070,315トークン/ターンの肥大化実態と6つの削減アーキテクチャ比較](./roundups/50-mcp-token-benchmark.md) | 総合ベンチマーク：50サーバー比較・193ツール基準・6アーキテクチャ評価 |
| `video-mcp-token-benchmark` | [動画・3D・クリエイティブ制作MCPトークン消費ベンチマーク（12サーバー）：686ツール・233,353トークン/ターンの実態と6つの削減ツール比較](./roundups/video-mcp-token-benchmark.md) | 動画・クリエイティブ 12サーバー（686ツール・233,353 tok/ターン） |
| `dev-cloud-mcp-token-benchmark` | [ブラウザ・開発・クラウド基盤MCPトークン消費ベンチマーク（15サーバー）：1,064ツール・507,596トークン/ターンの肥大化分析と6ツール比較](./roundups/dev-cloud-mcp-token-benchmark.md) | ブラウザ・開発・クラウド 15サーバー（1,064ツール・507,596 tok/ターン） |
| `data-office-mcp-token-benchmark` | [データベース・ナレッジ・オフィス/SaaS MCPトークン消費ベンチマーク（23サーバー）：77から88,301トークンまでの両極端と6ツール比較](./roundups/data-office-mcp-token-benchmark.md) | データベース・オフィス/SaaS 23サーバー（703ツール・329,366 tok/ターン） |

## 50本の個別ツール詳細ベンチマーク

### 1. 動画・3D・クリエイティブ制作（12サーバー）

| MCPサーバー | 詳細ベンチマーク | データ出典 | ツール数 | 生トークン/ターン | 最小化後 | 折畳後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [DaVinci Resolve MCP トークン実測ベンチマーク：37個のマルチプレクサ、1ターンあたり39,780トークン、そして静的最小化が破綻する理由](./tools/davinci-resolve.md) | 実機ワークステーション実測 | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [LibTV MCP トークン実測ベンチマーク：70個のキャンバスツール、1ターンあたり38,413トークン、`$defs`/`oneOf` スキーマが静的最小化に耐える理由](./tools/libtv.md) | 実機ワークステーション実測 | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [ComfyUI MCP (`comfy-mcp`) トークン実測ベンチマーク：39ツール、1ターンあたり約19,341トークン、上流が経験した109 KB出力上限クラッシュ](./tools/comfy-mcp.md) | 実機ワークステーション実測 | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [EditRoom MCP トークン実測ベンチマーク：44ツール、フラットなワイドパラメータ膨張、95.4%折り畳み](./tools/editroom.md) | 実機ワークステーション実測 | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [剪映 / CapCut MCP（`jianying-mcp`）トークン消費ベンチマーク：20ツール、docstring辞書トラップ、94.2%折り畳み](./tools/jianying-capcut.md) | 公開リポジトリスキーマ抽出 | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Blender MCP（`blender-mcp`）トークン消費ベンチマーク：公式26ツール、RSTドキュメント肥大化、93.0%折り畳み](./tools/blender.md) | 実機ワークステーション実測 | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Adobe Premiere Pro MCP トークン実測ベンチマーク：283ツール、38,042トークン、検索モードの落とし穴](./tools/premiere-pro.md) | 実機ワークステーション実測 | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Adobe After Effects MCP トークン実測ベンチマーク：57ツール、22,250トークン、キーフレームスキーマが最小化に抵抗する理由](./tools/after-effects.md) | 実機ワークステーション実測 | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Final Cut Pro MCP (`fcp-mcp-server`) トークン実測ベンチマーク：なぜ15個の統合ツールが9,171トークンを消費するのか](./tools/final-cut-pro.md) | 実機ワークステーション実測 | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Unity MCP（`CoplayDev/unity-mcp`）トークン消費詳細ベンチマーク：50個のメガツール、446箇所の `anyOf` ラッパー、および第2層シーンの罠](./tools/unity.md) | 公開リポジトリスキーマ抽出 | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Unreal Engine MCP（`flopperam/unreal-engine-mcp`）トークン消費詳細ベンチマーク：Blueprint 内蔵 QA チェックリスト、手続き的生成ツールの肥大化、およびグラフダンプの罠](./tools/unreal-engine.md) | 公開リポジトリスキーマ抽出 | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Figma MCP（`GLips/Figma-Context-MCP`）トークン消費詳細ベンチマーク：わずか 1,141 トークンの極小スキーマでも第2層でコンテキストが爆発する理由](./tools/figma.md) | 実機ワークステーション実測 | 2 | 1,141 | 541 | 387 | 66.1% |

### 2. ブラウザ・開発・クラウド基盤（15サーバー）

| MCPサーバー | 詳細ベンチマーク | データ出典 | ツール数 | 生トークン/ターン | 最小化後 | 折畳後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Chrome DevTools MCP トークン消費実測ベンチマーク：33ツール・毎ターン 9,165 トークンの構造解剖と多サーバー構成での累積コスト](./tools/chrome-devtools.md) | 実機ワークステーション実測 | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Playwright MCP（`@playwright/mcp`）トークン消費実測ベンチマーク：簡潔な説明文、`anyOf` による圧縮耐性、およびアクセシビリティツリー肥大化](./tools/playwright.md) | 実機ワークステーション実測 | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [CUA Driver MCP（`cua-driver`）トークン消費実測ベンチマーク：63ツール・毎ターン 63,122 トークンと、クライアントキャッシュが 33.7% のスキーマ負荷を隠す理由](./tools/cua-driver.md) | 実機ワークステーション実測 | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Firecrawl MCP（`firecrawl-mcp`）トークン消費実測ベンチマーク：39ツール・毎ターン 52,954 トークンと、`outputSchema` が Turn 1 の 43.2% を食い潰す仕組み](./tools/firecrawl.md) | 実機ワークステーション実測 | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [GitHub MCP トークン消費詳細ベンチマーク：なぜ 158ツールが毎ターン 48,589 トークンを消費し、スキーマ圧縮では 27.3% しか減らないのか](./tools/github.md) | 公開リポジトリスキーマ抽出 | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [GitLab MCP トークン消費実測ベンチマーク：デフォルト 40ツールで 14,601 トークン（動的ツールセット有効化で最大 288ツールへ膨張する理由）](./tools/gitlab.md) | 実機ワークステーション実測 | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Filesystem MCP トークン消費ベンチマーク：5,769 初期スキーマトークンの裏で第 2 層ファイル再送がセッションを爆破する理由](./tools/filesystem.md) | 実機ワークステーション実測 | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Sentry MCP トークン消費ベンチマーク：79 ツールで毎ターン 90,743 トークンを消費する理由（51.1% が `outputSchema`）](./tools/sentry.md) | 実機ワークステーション実測 | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Linear MCP トークン消費ベンチマーク：198 ツールが毎ターン 77,477 トークンを消費する理由と 99.5% 削減する方法](./tools/linear.md) | 実機ワークステーション実測 | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Jira MCP トークン消費ベンチマーク：63 ツールで毎ターン 22,490 トークンと FastMCP メタデータ肥大化の解剖](./tools/jira.md) | 実機ワークステーション実測 | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Docker MCP トークン消費ベンチマーク：19 ツールで毎ターン 3,232 トークン、本当に効くのは第 2 層ログダンプ対策](./tools/docker.md) | 公開リポジトリスキーマ抽出 | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Kubernetes MCP トークン消費ベンチマーク：デフォルト 23 ツール（7,094 tok/ターン）、オプションツールセット、API オブジェクト肥大化](./tools/kubernetes.md) | 公開リポジトリスキーマ抽出 | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [AWS MCP（`awslabs/mcp` — `aws-api-mcp-server`）トークン消費ベンチマーク：プロンプト解説肥大化、Monorepo 拡散、バッチ CLI ペイロード](./tools/aws.md) | 公開リポジトリスキーマ抽出 | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Azure MCP（`Azure/azure-mcp`）トークン消費ベンチマーク：133 ツール、40.1% の定型フラグ重複とツール上限突破](./tools/azure.md) | 公開リポジトリスキーマ抽出 | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）トークン消費ベンチマーク：172 ツール、構造的スキーマ肥大化、Code Mode への進化](./tools/cloudflare.md) | 公開リポジトリスキーマ抽出 | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 3. データベース・データウェアハウス（7サーバー）

| MCPサーバー | 詳細ベンチマーク | データ出典 | ツール数 | 生トークン/ターン | 最小化後 | 折畳後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [PostgreSQL MCP（`crystaldba/postgres-mcp`）トークン消費ベンチマークと最適化ガイド](./tools/postgresql.md) | 公開リポジトリスキーマ抽出 | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [MySQL MCP（`benborla/mcp-server-mysql`）トークン消費ベンチマークと `-402.6%` 負のオーバーヘッド分析](./tools/mysql.md) | 公開リポジトリスキーマ抽出 | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [SQLite MCP（`jparkerweb/mcp-sqlite`）トークン消費ベンチマークと最適化ガイド](./tools/sqlite.md) | 実機ワークステーション実測 | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Redis MCP（`redis/mcp-redis`）トークン消費ベンチマークと最適化ガイド](./tools/redis.md) | 公開リポジトリスキーマ抽出 | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [MongoDB MCP（`mongodb-js/mongodb-mcp-server`）トークン消費ベンチマークと最適化ガイド](./tools/mongodb.md) | 公開リポジトリスキーマ抽出 | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [BigQuery MCP（`googleapis/mcp-toolbox`）トークン消費ベンチマークと最適化ガイド](./tools/bigquery.md) | 公開リポジトリスキーマ抽出 | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Supabase MCP（`@supabase/mcp-server-supabase`）トークン消費ベンチマークと最適化ガイド](./tools/supabase.md) | 実機ワークステーション実測 | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 4. オフィス・ナレッジ・SaaS・自動化（16サーバー）

| MCPサーバー | 詳細ベンチマーク | データ出典 | ツール数 | 生トークン/ターン | 最小化後 | 折畳後 | 削減率 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [GBrain MCP トークンベンチマーク：`3,471` Raw Tokens、`parameters` スキーマ構造、5 サーバーワークステーション基準](./tools/gbrain.md) | 実機ワークステーション実測 | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Notion MCP トークンベンチマーク：`23,921` トークン、OpenAPI `inputSchema` 密度、最小化の限界](./tools/notion.md) | 実機ワークステーション実測 | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Slack MCP（`korotovsky/slack-mcp-server`）トークンベンチマーク：`5,744` tok/ターン スキーマ監査と 6 つの最適化ツール比較](./tools/slack.md) | 公開リポジトリスキーマ抽出 | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [Feishu / Lark MCP（`@larksuiteoapi/lark-mcp`）トークンベンチマーク：`14,153` tok/ターン プリセット監査と深さ 18 OpenAPI スキーマ分析](./tools/feishu-lark.md) | 実機ワークステーション実測 | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Google Drive MCP トークンベンチマーク：`42,764` トークン、131 ツール複合バンドルの乱立、重複エイリアススキーマ](./tools/google-drive.md) | 公開リポジトリスキーマ抽出 | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Gmail MCP（`taylorwilsdon/google_workspace_mcp`）トークンベンチマーク：14,167 tok/ターン監査と Pydantic `anyOf` 肥大化分析](./tools/gmail.md) | 公開リポジトリスキーマ抽出 | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Airtable MCP トークンベンチマーク：5,569 トークン、36.2% の `outputSchema` メタデータ負荷と列プロジェクション実践](./tools/airtable.md) | 実機ワークステーション実測 | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Salesforce MCP（`@tsmztech/mcp-server-salesforce`）トークンベンチマーク：7,351 tok/ターン監査と企業向け SObject ペイロードリスク](./tools/salesforce.md) | 実機ワークステーション実測 | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [HubSpot MCP（`@hubspot/mcp-server`）トークンベンチマーク：11,753 tok/ターン監査とページング無し読み取りリスク](./tools/hubspot.md) | 実機ワークステーション実測 | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Stripe MCP（`@stripe/mcp@0.2.5`）トークンベンチマーク：22 の決済ツールが毎ターン 6,357 トークンを消費する理由と 93.9% 削減の方法](./tools/stripe.md) | 実機ワークステーション実測 | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Shopify Dev MCP（`@shopify/dev-mcp@1.19.6`）トークンベンチマーク：5 ツールで毎ターン 7,459 トークンを消費する構造と `learn_shopify_api` が請求額の 56.4% を占める理由](./tools/shopify.md) | 実機ワークステーション実測 | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [WordPress MCP（`docdyhr/mcp-wordpress`）トークンベンチマーク：73 のフラット REST ツール vs 3 メタツール設計と 10,384 トークンを 96.3% 削減する方法](./tools/wordpress.md) | 公開リポジトリスキーマ抽出 | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Home Assistant MCP（`homeassistant-ai/ha-mcp`）トークンベンチマーク：87 ツール、88,301 トークン/ターンと 403 個の `anyOf` Nullable ブロック](./tools/home-assistant.md) | 公開リポジトリスキーマ抽出 | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Obsidian MCP トークンベンチマーク：2,714 生トークン、JsonLogic 説明文の肥大化と Vault ガードレール](./tools/obsidian.md) | 実機ワークステーション実測 | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Confluence MCP トークンベンチマーク：13,784 トークン、FastMCP メタデータ負荷と `mcp-compressor` vs `mcp-diet`](./tools/confluence.md) | 実機ワークステーション実測 | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [n8n MCP（`czlonkowski/n8n-mcp`）トークンベンチマーク：ワークフローグラフスキーマ、46 個の enum と 13,530 トークンを 97.1% 削減する方法](./tools/n8n.md) | 公開リポジトリスキーマ抽出 | 29 | 13,530 | 8,989 | 387 | 97.1% |
