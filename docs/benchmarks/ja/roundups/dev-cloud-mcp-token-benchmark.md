[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [簡体字中国語](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [日本語ベンチマーク一覧](../index.md)

# ブラウザ・開発・クラウド基盤MCPトークン消費ベンチマーク（15サーバー）：1,064ツール・507,596トークン/ターンの肥大化分析と6ツール比較

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：本記事の筆者はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）の開発者です。ソフトウェア開発・SRE・プラットフォームエンジニアリングチームの選定判断に資するよう、Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、Terse を含むすべての比較対象について、検証済みの強み、正当なトレードオフ、一次リポジトリおよび公式ドキュメントへのリンクを公平に掲載しています。`hardfence` 自身の制約（現時点ではローカル `stdio` トランスポート専用、Web UI なし、リモート HTTP/OAuth プロキシ非対応、Python `>=3.11` 必須、`16KB` の応答ハード切り捨てでありロスレスJSON再エンコードは行わない点）についても同様に率直に開示しています。また、本記事のローカル実測値はすべて `uvx hardfence mcp-audit` により完全オフライン環境で再現可能です。

ブラウザ自動操作、開発者ツールチェーン、およびクラウドインフラ連携の MCP サーバー群は、Model Context Protocol エコシステム全体の中で最大の初期コンテキスト肥大化要因です。[50種MCPツール完全ベンチマーク総覧](./50-mcp-token-benchmark.md) で監査した **全50サーバー** のうち、**カテゴリ2に属する15サーバー** だけで **1,064個の上流ツール** を公開し、1ターンあたり **507,596 生スキーマトークン**（構造的な JSON ミニファイ後でも **228,875 トークン**）を消費します。これは4領域全体の初期スキーマ重量の **47.4%** に相当します。

さらに日々のエンジニアリング業務で深刻なのは、請求額だけでなく **クライアント側のハード上限への衝突** です。開発・クラウド系の4サーバー（[`linear`](../tools/linear.md) 198ツール、[`cloudflare`](../tools/cloudflare.md) 172ツール、[`github`](../tools/github.md) 158ツール、[`azure`](../tools/azure.md) 133ツール）はいずれも単体で **Cursor の40ツール上限** と **OpenAI の128関数上限** を突破し、[`gitlab`](../tools/gitlab.md) もオプションツール群を有効化すると標準40ツールから最大288ツールまで膨張します。

---

## データソースと計測境界

すべてのトークン重量は、`hardfence` の決定論的計算式 `estimate_tokens()`（`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`）を用いて、UTF-8 バイト長と JSON 構造記号（`{}[]:,"`）から算出しています。カテゴリ2の内訳は以下のとおりです。

- **実機ワークステーション実測（`local_measured` — 9サーバー）**：macOS エンジニアリングワークステーション上で稼働中の `stdio` プローブ（`mcp_probe.probe_server`）または Antigravity ワークステーション MCP キャッシュから直接計測した数値です（環境衛生のためローカルパスは伏せています）。
- **公開リポジトリスキーマ抽出（`public_repo_extracted` — 6サーバー）**：[`cloudflare`](../tools/cloudflare.md)、[`azure`](../tools/azure.md)、[`github`](../tools/github.md)、[`kubernetes`](../tools/kubernetes.md)、[`docker`](../tools/docker.md)、[`aws`](../tools/aws.md) については、固定された上流 GitHub コミットおよび公式スナップショット成果物から直接抽出しています。

日常的な本番ワークステーションとの対照基準として、本領域の [`chrome-devtools`](../tools/chrome-devtools.md)（`33` ツール = `9,165` tok/ターン）は、固定された **5サーバー常駐ワークステーション基準**（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 → **`193` ツール = `99,331` tok/ターン → `387` tok/ターン `-99.6%`**；これに `comfy-mcp` `39` ツール ≈ `19,341` tok/ターン（v0.10.0 ライブ実測 `17,510` tok）を加えると `232` ツール / `118,672` tok/ターン）の構成要素に含まれています。

---

## ブラウザ・開発・クラウド基盤MCP 15サーバー完全ベンチマーク表

| 順位 | サーバー（`slug`） | データソース | ツール数 | 生トークン | 平均 / ツール | ミニファイ後 | 折りたたみ後 | 削減率 | 最重ツール（生トークン / ミニファイ後）＆モード注記 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | 実機実測 | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | `get_issue_details` (5,295 / 308); `get_alert_rule` (2,966 / 279); `get_issue_activity` (2,304 / 257) |
| 2 | [`linear`](../tools/linear.md) | 実機実測 | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | `linear_searchIssues` (2,098 / 731); `linear_updateDocument` (1,134 / 455); `linear_createManagedOAuthApplication` (1,016 / 556). *`@tacticlaunch/mcp-linear` を計測；`jerhadf/linear-mcp-server` は5ツール公開* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | 実機実測 | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | `get_window_state` (3,995 / 685); `start_session` (2,428 / 809); `drag` (2,263 / 761). *実機バイナリ `cua-driver mcp` は 63,122 tok（旧Antigravityキャッシュスナップショットは 41,836 tok）* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | 公開リポジトリ抽出 | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | `query_worker_observability` (1,997 / 745); `get_bots_data` (1,506 / 694); `get_http_data` (1,496 / 558). *ドメインWorker集約版；新版 `cloudflare/mcp` は2ツール Code Mode ファサードへ移行* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | 実機実測 | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | `jobs_search` (3,562 / 535); `firecrawl_search` (3,114 / 1,367); `firecrawl_research_lookup_protein` (2,987 / 164) |
| 6 | [`azure`](../tools/azure.md) | 公開リポジトリ抽出 | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | `azmcp_cloudarchitect_design` (1,397 / 309); `azmcp_deploy_architecture_diagram_generate` (1,188 / 582). *`--mode all`（133コマンド）を抽出；デフォルト `namespace` モードは VS Code 128ツール上限回避のため約32ルーターへ集約* |
| 7 | [`github`](../tools/github.md) | 公開リポジトリ抽出 | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | `projects_write` (2,125 / 1,259); `custom_properties_write` (1,176 / 524); `issue_write` (1,138 / 627). *159スナップショットから重複除外した158ツール（7件の `*_output.snap` は除外、`get_job_logs` に2つの排他的バリアントあり）* |
| 8 | [`jira`](../tools/jira.md) | 実機実測 | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | `jira_update_issue` (1,210 / 497); `jira_get_issue` (1,030 / 482); `jira_update_proforma_form_answers` (829 / 167). *`sooperset/mcp-atlassian` で Jira 認証情報のみ有効化して計測* |
| 9 | [`gitlab`](../tools/gitlab.md) | 実機実測 | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | `create_merge_request_thread` (1,713 / 803); `list_issues` (903 / 743); `list_merge_requests` (844 / 723). *デフォルト40コアツール；オプション群（`USE_PIPELINE`、`USE_GITLAB_WIKI` 等）有効化で288ツールへ拡張* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | 実機実測 | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | `emulate` (712 / 434); `get_css_styles` (602 / 266); `set_logpoints` (587 / 147) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | 公開リポジトリ抽出 | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | `resources_list` (704 / 346); `pods_top` (545 / 278); `pods_list_in_namespace` (521 / 257). *デフォルト `core`+`config`（23ツール）；オプション群（`helm`、`metrics`、`logs` 等）で43ツール以上追加* |
| 12 | [`playwright`](../tools/playwright.md) | 実機実測 | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | `browser_take_screenshot` (476 / 250); `browser_emulate_media` (369 / 300); `browser_fill_form` (350 / 171) |
| 13 | [`filesystem`](../tools/filesystem.md) | 実機実測 | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | `edit_file` (611 / 175); `directory_tree` (517 / 176); `search_files` (499 / 170) |
| 14 | [`docker`](../tools/docker.md) | 公開リポジトリ抽出 | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | `recreate_container` (544 / 534); `run_container` (511 / 511); `create_container` (495 / 495) |
| 15 | [`aws`](../tools/aws.md) | 公開リポジトリ抽出 | 3 | 2,266 | 755 | 331 | 387 | 82.9% | `suggest_aws_commands` (935 / 94); `call_aws` (907 / 152); `get_execution_plan` (424 / 85). *主力 `aws-api-mcp-server`（3ツール）；`aws-iac-mcp-server` が8ツール（4,770 tok）、`ccapi-mcp-server` が14ツール追加* |
| **—** | **合計（15サーバー）** | **9 実機実測 / 6 リポジトリ抽出** | **1,064** | **507,596** | **477** | **228,875** | **387 / プロキシ** | **—** | **50サーバー全体の生トークン消費量の 47.4% を占有** |

---

## 開発・クラウドMCPにおける4つの肥大化メカニズム

### 1. クライアントのツール数ハード上限（`40` および `128` ツール壁）との衝突
[`linear`](../tools/linear.md)（`198`）、[`cloudflare`](../tools/cloudflare.md)（`172`）、[`github`](../tools/github.md)（`158`）、[`azure`](../tools/azure.md)（`133`）、あるいは [`gitlab`](../tools/gitlab.md)（コア `40`、フル `288`）をそのままマウントすると、IDE やモデル側のツール数上限に即座に衝突します。すでに上流プロジェクト側でも回避策の実装が始まっており、Azure のデフォルト `namespace` モード（`--mode all` の133コマンドに対して約32のルーターツールに集約）は VS Code の128ツール上限を回避するための設計であり、Cloudflare の新版 `cloudflare/mcp` は `172` のドメイン Worker ツールを2ツールの Code Mode ファサードへ統合しました。第1層の BM25 遅延検索プロキシは、各ベンダーがスキーマを書き直すのを待たずに、この構造を **あらゆる上流サーバーへ一律に適用** できます。

### 2. ブラウザ＆GUI自動操作のコスト差は10倍（`63,122` vs `9,165` vs `6,049`）
同じブラウザ・GUI操作ブリッジでも、カテゴリ2の3製品ではスキーマ重量が大きく異なります。
- **[`playwright`](../tools/playwright.md)**（`25` ツール、`6,049` 生トークン、平均 `242` / ツール）：DOM 操作（`browser_take_screenshot`、`browser_fill_form`）を中心にパラメータをスリムに保っています。
- **[`chrome-devtools`](../tools/chrome-devtools.md)**（`33` ツール、`9,165` 生トークン、平均 `278` / ツール）：ネットワーク、CSS、ログポイント、デバイスエミュレーション用 Enum が加わります。
- **[`cua-driver`](../tools/cua-driver.md)**（`63` ツール、実機 `stdio` プローブで `63,122` 生トークン・平均 `1,002` / ツール、旧ワークステーションキャッシュで `41,836` トークン）：macOS/Windows/Linux のネイティブアクセシビリティツリー、ウィンドウ座標操作、ドラッグ等を扱うため豊富な Enum 定義が必要となり、`get_window_state` 単体で `3,995` トークンを消費します。

### 3. 単一ツール説明文の極大化（`sentry` と `firecrawl`）
[`sentry`](../tools/sentry.md)（`79` ツール、`90,743` トークン）は50サーバー中で最も重いサーバーであり、`get_issue_details` 単体（`5,295` 生トークン → ミニファイ後 `308`）がその主因です。一方、[`firecrawl`](../tools/firecrawl.md)（`39` ツール、`52,954` トークン）はカテゴリ2最高のツールあたり平均（`1,358` トークン/ツール）を記録しており、検索・スクレイピング系の主要5エンドポイント（`jobs_search`、`firecrawl_search`、`firecrawl_research_lookup_protein`、`shopping_search`、`firecrawl_scrape`）がそれぞれ `2,700〜3,560` トークン前後に達します。

### 4. 第2層レスポンス肥大化・サプライチェーンセキュリティ・非MCPの浪費
開発・クラウド系サーバーは巨大な **第2層（`tools/call`）** ペイロードを生み出します。GitHub の PR/Issue 一覧、Sentry のスタックトレースと Breadcrumbs、Kubernetes の Pod/イベント一覧、Firecrawl の Markdown 全文抽出などは、1回の呼び出しで数万トークン単位の応答を会話履歴へ残し、後続ターンで繰り返し課金されます。さらに、サードパーティ製開発 MCP の接続はプロンプトインジェクションや認証情報漏洩のリスク面も広げるため、トークン削減と並行して **Tool Poisoning Attack（TPA）隔離**（`mcpproxy-go`）や `egress-shield` / `slop-gate` といったローカルフック（`hardfence`）の運用価値が高くなります。また開発現場では、MCP だけでなく `package-lock.json` やソースマップ、巨大ログファイルの丸読みによる非 MCP トークン浪費も同時に監査する必要があります。

---

## 6つのMCPトークン削減ソリューション公平比較

| ソリューション | 主な対象層 | 対応トランスポート・クライアント | 検証済み削減効果 | ランタイム / ライセンス | 正直なトレードオフ・制約 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search（`defer_loading`）](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第1層：スキーマ | マネージド API および Claude Code 専用 | 初期トークン約 **85%** 削減（[Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)） | サーバー側正規表現 / BM25（`defer_loading: true`）（プロプライエタリ） | Claude API と Claude Code に限定。Cursor・Codex・Antigravity を40/128ツール上限から守ることはできず、第2層圧縮もなし。 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ + `--shrinkfit` | `stdio`、`streamable-http`、`sse`、OAuth。あらゆる MCP クライアント | 初期スキーマ **70%〜97%** 削減 | コンパイル済み Rust コア + Python（`mcp-compressor==0.40.3`）/ TS バインディング（Apache-2.0） | ネイティブ Rust/PyO3/napi-rs バイナリに依存。オフラインの非MCPセッション課金監査（ロックファイル丸読み検知等）やキャッシュ崩壊診断はなし。 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | `stdio`、`streamable-http`、`sse`。あらゆる MCP クライアント | BM25 による高い初期削減効果。Cursor 40 / OpenAI 128 上限を回避 | コンパイル済み Go デーモン + Web UI + SARIF/TPA 隔離（MIT） | 個人開発にはデーモン管理と隔離承認フローがやや重い。第2層のロスレス JSON 圧縮はなし。 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：Namespace 分離 | `stdio`、`streamable-http`、`sse`。あらゆる MCP クライアント | ワークスペース分割粒度に依存 | Docker Compose + Node.js + DB + Web GUI（MIT） | アクティブな `"Backend"` や `"Cloud Ops"` ワークスペース内のツールは全量ロードされる。構成が重く、上流 README にメンテナンス遅延の注記あり。 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | `stdio` 透過プロキシ | GitHub API ペイロード **59.1%** 削減、冗長 JSON **40%〜80%+** 削減、MCP 結果コスト **22.6%** 削減（セッション全体では 0.71%） | Python `terse-mcp==0.52.2`（ロスレス `__terse_dict__` + `__terse_table__`）（MIT） | 第1層の `tools/list` スキーマ（例：`github` `48,589` tok）は一切削減されない。第1層折りたたみツールとの併用が前提。 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *（筆者開発）* | 第1層 + `16KB` 上限 + 監査 | `stdio` 専用。Claude Code、Cursor、Codex CLI、Antigravity | 5サーバー基準で **99.6%** 削減（`99,331 → 387`）、93ツールデモで **98.62%** 削減（`28,050 → 387`） | `mcp-diet`（`mcp_discover` + `mcp_invoke` = `387` tok/ターン）+ `token-autopsy`；純 Python `>=3.11` 標準ライブラリ、外部依存0、AST 検証済み完全非通信（MIT；PyPI `hardfence v1.1.3`） | 現時点では `stdio` 専用（Web UI なし、リモート HTTP/OAuth プロキシ非対応）。Python `>=3.11` 必須。ロスレス構造シリアライズではなく `16KB`（`16,384 B`）ハード切り捨てを採用。 |

一次ドキュメント：[Anthropic Tool Search ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` ドキュメント](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` ドキュメント](https://docs.mcpproxy.app/) · [MetaMCP ドキュメント](https://docs.metamcp.com) · [Terse リポジトリ](https://github.com/inth3shadows/terse) · [`hardfence` リポジトリ](https://github.com/mikaozhao-dot/hardfence)

---

## 60秒CLI監査と開発・クラウド向け選定マトリクス

```bash
# 1. ローカル stdio の開発・クラウド MCP すべてを読み取り専用でオフライン監査（非通信）
uvx hardfence mcp-audit

# 2. 過去7日間のセッションログからスキーマ再送・キャッシュ崩壊・巨大ファイル読み込みを分析
uvx hardfence autopsy --days 7
```

| 開発・クラウド基盤の制約条件 | 最適な選択肢 | 選定理由 |
| :--- | :--- | :--- |
| Claude Code / Anthropic API のみを利用 | **Anthropic Tool Search（`defer_loading: true`）** | プロキシ構築不要で初期トークン約85%をネイティブ削減 |
| リモートの Streamable HTTP / OAuth SaaS MCP（ホスト版 GitHub/Linear/Jira 等） | **Atlassian Labs `mcp-compressor`** | `streamable-http` + OAuth + `--shrinkfit` に対応 |
| コミュニティ製 DevOps MCP を利用し、TPA 隔離や SARIF スキャンが必須 | **`mcpproxy-go`** | BM25 による40/128上限回避 ＋ TPA 隔離と SARIF 検証 |
| チーム単位の環境分離（`Prod` vs `Staging` ワークスペース）が必要 | **MetaMCP** | Web GUI による Namespace 分離とツール単位の有効/無効管理 |
| 第1層折りたたみ後、GitHub・Sentry・Kubernetes の長大な JSON リストを圧縮したい | **Terse**（第1層折りたたみツールの下段に併用） | GitHub API ペイロードで検証済み **59.1%** 削減 |
| ローカル `stdio` の開発・クラウド環境 ＋ 依存ゼロの編集/流出ガードレール | **`hardfence`（`mcp-diet` + `token-autopsy`）** | `387` tok/ターン プロキシ + `16KB` 安全弁 + オフライン `autopsy` |

---

## よくある質問（FAQ）

### 1. なぜ開発・クラウド系 MCP は Cursor の40ツール上限にこれほど簡単に引っかかるのですか？
エンタープライズ SaaS やクラウド基盤はリソース種別ごとに多数のエンドポイントを公開するためです。[`linear`](../tools/linear.md) は `198` ツール、[`cloudflare`](../tools/cloudflare.md) は `172` ツール、[`github`](../tools/github.md) は `158` ツール、[`azure`](../tools/azure.md) は `--mode all` で `133` ツールを登録します。BM25 プロキシ（`mcp-diet`、`mcpproxy-go`、`mcp-compressor`）やベンダー側の Namespace モードで折りたたまない限り、わずか1サーバーでも Cursor の40ツール上限を超過します。

### 2. `cua-driver` がキャッシュスナップショットでは 41,836 トークンなのに 63,122 トークンと記載されているのはなぜですか？
どちらもバージョン差を反映した実測値です。ローカルの `cua-driver mcp` バイナリをライブプローブすると `63` ツール・合計 `63,122` 生トークンが返される一方、以前の Antigravity ワークステーション MCP キャッシュスナップショットでは `41,836` トークンでした。ローカルバイナリを更新した後は `uvx hardfence mcp-audit` を再実行して最新値を把握することを推奨します。

### 3. AWS MCP（`aws-api-mcp-server`）は本当に 2,266 トークンしか使わないのですか？
はい。`awslabs/mcp` の主力である [`aws-api-mcp-server`](../tools/aws.md) は汎用コマンドルーター型（`suggest_aws_commands`、`call_aws`、`get_execution_plan` の3ツール = `2,266` 生トークン、ミニファイ後 `331`）を採用しているため軽量です。ただし、同じモノレポ内の兄弟サーバー（`aws-iac-mcp-server` `8` ツール / `4,770` トークン、`ccapi-mcp-server` `14` ツール）を追加するとスキーマ重量は急速に増えます。

### 4. `github` や `sentry` に第1層プロキシなしで `Terse` だけを使うべきですか？
いいえ。`Terse` は **第2層（`tools/call`）** の応答を圧縮するツール（GitHub API ペイロードで **59.1%** 削減、MCP 結果コストを **22.6%** 削減する一方、キャッシュ済み入力が支配的な Claude Code セッション全体では **0.71%** 相当）であり、`github` の `48,589` トークンや `sentry` の `90,743` トークンの `tools/list` スキーマは100%そのまま残ります。必ず第1層折りたたみツール（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、`defer_loading`）の下段に組み合わせてください。

### 5. カテゴリ2 全15サーバーの個別ベンチマークとリポジトリ抽出根拠はどこで見られますか？
上表の各リンク（[`sentry`](../tools/sentry.md)、[`linear`](../tools/linear.md)、[`cua-driver`](../tools/cua-driver.md)、[`cloudflare`](../tools/cloudflare.md)、[`firecrawl`](../tools/firecrawl.md)、[`azure`](../tools/azure.md)、[`github`](../tools/github.md)、[`playwright`](../tools/playwright.md)、[`kubernetes`](../tools/kubernetes.md) など）から単体記事へ進めます。全体比較は [50種MCPツールのトークン消費ベンチマーク総覧](./50-mcp-token-benchmark.md) および [日本語ベンチマーク一覧](../index.md) をご覧ください。

---

## ナビゲーション＆関連リンク

- **総覧・他領域レポート**：[50種MCPツール実測総覧](./50-mcp-token-benchmark.md) · [日本語ベンチマーク一覧](../index.md) · [動画・クリエイティブ MCP 横断評価](./video-mcp-token-benchmark.md) · [データベース・オフィス/SaaS MCP 横断評価](./data-office-mcp-token-benchmark.md)
- **言語切り替え**：[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) · [簡体字中国語](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md)
- **比較ソリューション一次リンク**：[Anthropic Tool Search ドキュメント](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)（[研究報告](https://www.anthropic.com/research/advanced-tool-use)） · [Atlassian `mcp-compressor` ドキュメント](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` ドキュメント](https://docs.mcpproxy.app/) · [MetaMCP ドキュメント](https://docs.metamcp.com) · [Terse リポジトリ](https://github.com/inth3shadows/terse) · [`hardfence` リポジトリ](https://github.com/mikaozhao-dot/hardfence)
