[English](../../en/tools/firecrawl.md) | [簡体字中国語](../../zh-CN/tools/firecrawl.md) | [日本語ベンチマーク一覧](../index.md)

# Firecrawl MCP（`firecrawl-mcp`）トークン消費実測ベンチマーク：39ツール・毎ターン 52,954 トークンと、`outputSchema` が Turn 1 の 43.2% を食い潰す仕組み

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利害関係の開示**：私はオープンソースプロジェクト [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MITライセンス、PyPI：`hardfence v1.1.3`、Official MCP Registry：`io.github.mikaozhao-dot/hardfence`、GitHub：[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）の開発者です。以下の各代替案——Anthropic Tool Search（`defer_loading`）、Atlassian Labs `mcp-compressor`、`mcpproxy-go`、MetaMCP、および Terse——については、それぞれの実際のアーキテクチャ、強み、トレードオフを公平に評価しています。同時に `hardfence` 自身の制約（現在は `stdio` 専用、Python `>=3.11` 必須、Web UI・HTTP・OAuth 非対応、`16KB` / `16,384` バイトのハードレスポンス切り詰め）も隠さず開示しています。すべてのスキーマ計測値は `uvx hardfence mcp-audit` でオフライン再現可能です。

> **データソース境界 — 実機ワークステーション実測（`local_measured`）**：本記事のすべての数値は、`FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` をローカル `stdio` 経由で実行し、認証済み状態で公開される全 `39` ツールをライブの `tools/list` から取得して計測した **実機ワークステーション実測** 値です（なお API キー未設定の匿名モードではより小さい Web 専用サブセットのみが公開されます）。算出式は `hardfence` 共通の `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` です。

---

## エグゼクティブサマリーと実測スナップショット

軽量な Web スクレイピング用プリミティブが数個あるだけだろうと想定して `firecrawl-mcp` を接続すると、Turn 1 のトークン消費量に驚かされます。認証済みの **39個の公開ツール** に対する Firecrawl のライブ `stdio` `tools/list` ペイロードは、**1ターンあたり `52,954` raw tokens**（ツールあたり平均 **`1,358` トークン**）を消費します。これは本ベンチマーク内のすべてのブラウザ・Web 取得サーバーの中で **1ツールあたりのトークン密度が最も高く**、`CUA Driver MCP`（`1,002` tok/ツール）、[Chrome DevTools MCP](../tools/chrome-devtools.md)（`278` tok/ツール）、[Playwright MCP](../tools/playwright.md)（`242` tok/ツール）を上回るだけでなく、ツール数で4倍近い [GitHub MCP](../tools/github.md)（`158` ツール = `48,589` トークン、平均 `308` tok/ツール）の総量すら凌駕します。

この異常な膨張の最大の原因は入力引数ではなく **`outputSchema`** です。Firecrawl の `39/39` 全ツールが網羅的な JSON Schema `outputSchema` を抱えており、それだけで **`22,865` トークン（サーバー全体の `43.2%`）** を占有しています。そこに `8,569` トークンの `description` 散文と `1,300` トークンの `annotations` が加わります。Firecrawl は4つの主要ツールに `_meta: {"anthropic/alwaysLoad": true}` を付けて Anthropic 側の遅延ロードを想定していますが、標準的な `stdio` MCP クライアント（Cursor、Codex CLI、Antigravity）はそのヒントを無視して Turn 1 に全 `52,954` トークンを注入します。`hardfence mcp-diet` で折り畳めば、全39ツールが一律 **`387` トークン/ターン（`-99.3%`）** に収束します。

| 評価項目 | 実測値 | 技術的補足 |
|---|---:|---|
| **データソース** | `実機ワークステーション実測` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`（`stdio`、認証済み `39` ツール） |
| **公開ツール数（`tools/list`）** | `39` | 5つの事業群を統合：スクレイプ/クロール、Alexandria、監視/ジョブ、生物医学研究、特化検索 |
| **生スキーマ初期コスト（`raw_tokens`）** | `52,954` tok/ターン | `outputSchema` `22,865` tok（`43.2%`）+ 説明文 `8,569` tok + `annotations` `1,300` tok |
| **ツールあたり平均サイズ** | `1,358` tok | カテゴリ 2A（ブラウザ・Web 取得）の中で 1ツール平均トークン最大 |
| **圧縮後スキーマ（`minified_tokens`）** | `16,174` tok | `minify_tool_schema()` により `outputSchema`、`annotations`、`_meta`、冗長散文を除去（**`-69.5%`**） |
| **折り畳みプロキシ（`hardfence mcp-diet`）** | `387` tok/ターン | **`-99.3%`**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **検出された肥大化タグ（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `39/39` 全ツールの `outputSchema` + 5製品群の単一サーバー統合 |

---

## スキーマ構造解剖、5つのツールクラスタ、および `top_heavy_tools` の内訳

API キー付きで `firecrawl-mcp` を計測すると、単なる Web スクレイパーがなぜ `52,954` トークンに膨れ上がったのかが分かります。1つの `stdio` カタログに **5つの異なる製品群** が同居しているためです。

1. **コアのスクレイプ・クロール・エージェント・対話（`11` ツール）**：`firecrawl_scrape`、`firecrawl_map`、`firecrawl_search`、`firecrawl_crawl`、`firecrawl_check_crawl_status`、`firecrawl_agent`、`firecrawl_agent_status`、`firecrawl_interact`、`firecrawl_interact_stop`、`firecrawl_parse`、`firecrawl_credit_usage`。
2. **Alexandria セマンティックツールライブラリとフィードバック（`5` ツール）**：`alexandria_library_search`、`alexandria_library_read`、`firecrawl_save_skill`、`firecrawl_search_feedback`、`firecrawl_feedback`。
3. **監視とスケジュールジョブ（`12` ツール）**：`firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`、`firecrawl_job_{create,run,status,export}`。
4. **生物医学・学術リサーチ（`5` ツール）**：`firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`。
5. **特化型検索とエンリッチメント（`6` ツール）**：`firecrawl_developer_search`、`firecrawl_gov_search`、`people_company_search`、`people_company_enrich`、`jobs_search`、`shopping_search`。

全 `39/39` ツールに `annotations`（`1,300` tok）と巨大な `outputSchema`（`22,865` tok）が付与されているため、入力引数がごく少ないツールでも重量級ランキングの上位を占めます。

| 順位 | ツール名 | 生トークン | 圧縮後トークン | 削減率 | 主なスキーマ膨張要因 |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3,562` | `535` | `-85.0%` | `14` 個の入力プロパティ；**`outputSchema` 単体で `2,525` トークン（ツールの `70.9%`！）** |
| 2 | `firecrawl_search` | `3,114` | `1,367` | `-56.1%` | ネストされた `scrapeOptions`、`jsonOptions`、`screenshotOptions`、`sources` ユニオン、`categories` enum を含む `15` プロパティ；`description` = `545` tok；`outputSchema` = `420` tok |
| 3 | `firecrawl_research_lookup_protein` | `2,987` | `164` | **`-94.5%`** | 入力引数はわずか **2個**（`protein`、`organism`）のみ！**`outputSchema` = `2,246` tok** + `description` = `450` tok |
| 4 | `shopping_search` | `2,918` | `513` | `-82.4%` | `13` 個の入力プロパティ；**`outputSchema` 単体で `1,980` トークン（ツールの `67.9%`！）** |
| 5 | `firecrawl_scrape` | `2,701` | `843` | `-68.8%` | `23` 個の入力プロパティ（`formats` 11項目 enum、`actions[]` 9種 enum、`screenshotOptions`、`pdfOptions`、`location`、`profile`、`proxy` enum）；`outputSchema` = `1,350` tok |

第3位の `firecrawl_research_lookup_protein` に注目してください。技術ドキュメントを1ページスクレイプしたいだけのエージェントであっても、Turn 1 では毎回 **`2,987` トークン** のタンパク質検索定義（うち `2,246` トークンが `outputSchema`）を背負わされます。`minify_tool_schema()` で `outputSchema` と長文説明を外せば即座に `94.5%` 縮んで `164` トークンになりますが、オンデマンド折り畳みを使えば使わないツール自体を Turn 1 から完全に排除できます。

---

## 2層コストの仕組み：なぜ `anthropic/alwaysLoad` は `stdio` クライアントを救えないのか

### 第1層（Layer 1）：`_meta["anthropic/alwaysLoad"]` の盲点とマルチサーバー合算
`firecrawl-mcp` では、4つの主力ツール（`firecrawl_scrape`、`firecrawl_search`、`alexandria_library_search`、`alexandria_library_read`）に `_meta: {"anthropic/alwaysLoad": true}` を設定し、Anthropic のマネージドツール検索に対して残り35個の特化・監視・研究ツールを遅延ロードするよう促しています。

しかし現実には、**標準的な `stdio` クライアントは `_meta["anthropic/alwaysLoad"]` を無視します。** Cursor、Codex CLI、Antigravity、汎用 MCP SDK ホストでは全 `39` ツール（`52,954` トークン）が Turn 1 で一括ロードされ、他サーバーを1つも足さないうちから Cursor の40ツール上限ぎりぎりに迫ります。ここに [GitHub MCP](../tools/github.md)（`158` ツール / `48,589` tok）や当社の5サーバー常駐構成（`davinci-resolve` `37`/`39,780` + `libtv` `70`/`38,413` + `chrome-devtools` `33`/`9,165` + `editroom` `44`/`8,502` + `gbrain` `9`/`3,471` = **`193` ツール = `99,331` トークン/ターン → 折り畳み後 `387` tok/ターン、`-99.6%`**）を組み合わせると、非折り畳み時の Turn 1 は即座に `100k〜150k` トークンを超えます。

### 第2層（Layer 2）：`tools/call` のクロール Markdown と `scrapeOptions` による増殖
実行時、抽出スコープを制限しないまま使うと Firecrawl の **第2層（`tools/call`）** も急速に膨張します。
- **`firecrawl_scrape` の `formats` 肥大化**：`markdown` や `links` に加えて `rawHtml` や `html` を要求すると、ナビゲーションバーやインライン SVG、`<script>` タグによってレスポンスが `3〜10倍` に膨れ上がり、後続ターンで毎回リプレイされます。
- **`firecrawl_search` 内の `scrapeOptions`**：Firecrawl 自身のスキーマでも警告されている通り、検索時に `scrapeOptions` を有効にすると **すべての検索結果ヒット** のページ本文を取得・課金してしまい、1回の検索で 5〜10 ページ分の全文が会話履歴に流れ込みます。
- **無制限の `firecrawl_crawl`**：`limit` と `maxDiscoveryDepth` を厳格に絞らずにクロールすると、数十ページ分の Markdown がコンテキストを埋め尽くします。

**サーバー側保持機構 vs. クライアント側ガードレール**：`firecrawl_scrape` の `outputSchema` には、出力がインライン上限を超えた場合に `delivery: "retained"` と `workspaceId` を返すサーバー側 `inlineTokenBudget` 機構が記載されています。それでも日常的な `10KB〜50KB` のページ本文はそのまま返ってくるため、`onlyMainContent: true`、`formats: ["markdown"]`、`firecrawl_search` 初期調査での `scrapeOptions` 省略を徹底し、さらに `hardfence` の `16KB` ガードレールや構造化検索結果向けの `Terse` を併用するのが安全です。

---

## Web 抽出・リサーチ向け MCP スタックにおける6つのトークン削減手法の比較

| ソリューション | 主な対象 | ライセンス・ランタイム | 対応トランスポート | メカニズムとインターフェース | 検証済み削減効果 | `firecrawl-mcp` における正直なトレードオフ |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | プロプライエタリ；Anthropic API / Claude Code（ローカルプロキシ `0`） | `managed-api`, `mcp_toolset` | `defer_loading: true` + サーバー側正規表現 / BM25（`tool_search_tool_bm25_20251119`） | 初期コスト約 **~85%** 削減 | Claude エコシステム内では `anthropic/alwaysLoad` を尊重するが、Cursor・Codex CLI・Antigravity では保護効果ゼロ；第2層クロール圧縮なし |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ | Apache-2.0；Rust コア + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；段階的圧縮 + オプション `--shrinkfit`（>2万文字） | 初期 **70%〜97%** 削減 | ネイティブコンパイル済みバインディング依存；`--shrinkfit` は2万文字超ページを丸めるがオフラインの `token-autopsy` 監査機能なし |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | MIT；Go 単一バイナリ + 内蔵 Web UI | `stdio`, `streamable-http`, `sse` | デーモン BM25（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 隔離 + SARIF | 高い BM25 削減率（40/128上限を回避） | Web スクレイパーと未検証 MCP を混在させる際の TPA 隔離は強力だが、軽量スクリプトにはデーモン運用が重い；第2層の可逆圧縮なし |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：隔離 | MIT；Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespace / Workspace 分離、ツール単位トグルとメタデータ上書き | ワークスペース分割粒度に依存 | GUI で生物医学・求人・監視ツールを手動オフにできるが Docker/DB 必須・ターンごと折り畳みなし；上流で保守遅延の注記あり |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：レスポンス | MIT；Python（`terse-mcp==0.52.2`）透過プロキシ | `stdio` | 可逆構造化シリアライズ（`__terse_dict__` + `__terse_table__`）+ 呼び出し間差分 | GitHub API で **59.1%**；冗長 JSON で **40%〜80%+** | 第1層削減 **0%**（Turn 1 の `52,954` tok がそのまま残る）；`jobs_search` 等の JSON リストには極めて強いが散文 Markdown への効果は限定的 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`）*(作者プロジェクト)* | 第1層 + `16KB` 上限 + 監査 | MIT；純粋 Python `>=3.11` 標準ライブラリ（外部依存 `0`、ネットワーク通信 `0` AST 検証済み） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/ターン）、`<0.2ms` BM25、`minify_tool_schema()`、`16KB` 上限 + `token-autopsy` | Firecrawl で **`99.3%`**（`52,954 → 387`）；5サーバー構成で **`99.6%`**（`99,331 → 387`） | **`stdio` 専用**（Web UI・HTTP・OAuth 非対応）；Python `>=3.11` 必須；長大な抽出ページは `16KB` でハード切り詰めされるためページングや絞り込み併用が必要 |

---

## 60秒ローカル自己監査とシナリオ別選定ガイド

```bash
# 1. Firecrawl の Turn 1 スキーマ負担をオフラインで計測する（hardfence は通信ゼロ）
uvx hardfence mcp-audit

# 2. 過去 7 日間のセッション消費の内訳（スキーマ税 vs. クロール本文再送）を確認する
uvx hardfence autopsy --days 7

# 3. Firecrawl の 39 ツールを 387 トークン/ターンのマイクロカーネルへ折り畳む（復元可能）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 選定ガイド
1. **Cursor、Codex CLI、Antigravity、またはマルチサーバー環境で Firecrawl を使う場合**：**`hardfence mcp-diet`**（`52,954 → 387` トークン/ターン、**`-99.3%`**）または **`mcp-compressor`** でラップしてください。Turn 1 から `22,865` トークンの `outputSchema` を即座に外し、`playwright`（`25` ツール、`6,049` tok）、`chrome-devtools`（`33` ツール、`9,165` tok）、`github`（`158` ツール、`48,589` tok）とツール上限に引っかからず共存できます。
2. **構造化 JSON 検索（`jobs_search`、`shopping_search`、`people_company_search`）を高頻度で回す場合**：第1層折り畳みプロキシの下に **Terse** を連結し、反復する JSON レコードを `16KB` 切り詰めなしで `40%〜80%+` 圧縮してください。
3. **認証状態やライブ DOM 操作・クリックが必要な動的 SPA**：クラウド型スクレイピングではなく [Playwright MCP](../tools/playwright.md)（`25` ツール / `6,049` tok）または [Chrome DevTools MCP](../tools/chrome-devtools.md)（`33` ツール / `9,165` tok）を選んでください。
4. **Claude Code のみを利用するチーム**：Firecrawl の `anthropic/alwaysLoad` 注釈と連携する **Anthropic Tool Search（`defer_loading: true`）** を有効化してください。

---

## よくある質問（FAQ）

### 1. なぜ `firecrawl-mcp` はわずか39ツールで 1ツール平均 1,358 トークン（合計 `52,954` トークン）と、`cua-driver` 以上に高密度なのですか？
Firecrawl が5つの異なる業務領域（スクレイプ/クロール、Alexandria ライブラリ、監視ジョブ、生物医学研究、人物/求人/商品検索）を1つのサーバーに同梱し、さらに **`39/39` 全ツールに詳細な `outputSchema`（`22,865` トークン = 全体の `43.2%`）** と `8,569` トークンの `description` 散文を付与しているためです。対照的に `CUA Driver MCP` は `34/63` ツールのみ `outputSchema` を持ち（平均 `1,002` tok/ツール）、[GitHub MCP](../tools/github.md) は `158` ツールありながら平均 `308` tok/ツールに収まっています。

### 2. なぜ `firecrawl_research_lookup_protein` は引数が2個（`protein` と `organism`）しかないのに 2,987 トークンも消費するのですか？
入力スキーマは極小ですが、**`outputSchema` 単体で `2,246` トークン**、`description` で `450` トークンを消費しているためです。`minify_tool_schema()` で `outputSchema` と長文説明を取り除くと **`94.5%` 縮小して `164` トークン** になり、`mcp-diet` で折り畳めば Turn 1 から完全に除外できます（39ツール全体で `387` トークン/ターン）。

### 3. Firecrawl の `anthropic/alwaysLoad` メタデータは Cursor・Codex CLI・Antigravity ユーザーを 52,954 トークン課金から守ってくれますか？
いいえ、守れません。`_meta: {"anthropic/alwaysLoad": true}`（`firecrawl_scrape`、`firecrawl_search`、`alexandria_library_search`、`alexandria_library_read` に付与）は Anthropic 独自のヒントであり、Anthropic 以外の標準 `stdio` クライアントは `_meta` を無視して全 `39` ツール（`52,954` トークン）を Turn 1 に全量ロードします。

### 4. `onlyMainContent`、`firecrawl_search` での `scrapeOptions` 回避、および `hardfence mcp-diet` の 16KB ガードレールは第2層肥大化をどう防ぎますか？
`onlyMainContent: true` と `formats: ["markdown"]` を指定することで、不要な HTML ナビゲーションやスクリプトを会話履歴に入る前に除外できます。初期の `firecrawl_search` で `scrapeOptions` を省略すれば検索ヒットごとに 5〜10 ページ分の全文を取得する事態を防げます。さらに `hardfence mcp-diet` の決定論的 `16KB` 上限が、暴走した `firecrawl_crawl` 出力を食い止めます。

---

## 関連ベンチマーク
- [50個の MCP ツール実測総表（フラッグシップ総集編）](../roundups/50-mcp-token-benchmark.md)
- [ブラウザ・開発・クラウド基盤 MCP トークン横並び比較](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP トークンベンチマーク](../tools/playwright.md)（`25` ツール = `6,049` tok/ターン）
- [Chrome DevTools MCP トークンベンチマーク](../tools/chrome-devtools.md)（`33` ツール = `9,165` tok/ターン）
- [GitHub MCP トークンベンチマーク](../tools/github.md)（`158` ツール = `48,589` tok/ターン）
