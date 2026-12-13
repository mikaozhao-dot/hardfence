# Home Assistant MCP（`homeassistant-ai/ha-mcp`）トークンベンチマーク：87 ツール、88,301 トークン/ターンと 403 個の `anyOf` Nullable ブロック

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [簡体字中国語](../../zh-CN/tools/home-assistant.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

`homeassistant-ai/ha-mcp` は、**カテゴリ 3 およびカテゴリ 4 全体で最大の総スキーマ容量** を誇り、**50 ツール全体のベンチマーク中でも第 2 位の巨大サーバー** です。デフォルトカタログ（`ENABLE_TOOL_SEARCH=false`）に対する **公開リポジトリスキーマ抽出** では、`ha-mcp` は **87 ツール** を登録し、**毎ターン 88,301 トークン**（**1 ツールあたり平均 1,015 トークン**）を消費します。

つまり、スマートホームのエンティティを 1 つも照会しないうちから、このサーバー単体で **標準的な 200k コンテキストウィンドウの 44%** を 1 ターン目に消費し、Cursor の 40 ツール上限を 2 倍以上超過します。注目すべき点として、`ha-mcp` のメンテナー自身もこの負荷を認識してネイティブの `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）モードを追加しています。一方、`ha-mcp`（および併用する他の `stdio` MCP サーバー）を `hardfence mcp-diet` でラップすれば、初期フットプリント全体を **387 トークン/ターン**（**-99.6%**）へ圧縮できます。

---

## データソースと定量サマリー

| 評価項目 | 抽出値 | 根拠・計測手法 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出** | 全量 FastMCP カタログ（デフォルト `ENABLE_TOOL_SEARCH=false`）からの静的抽出 |
| **対象リポジトリ** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp`（コミット `8a94fece772e99be34ad539462a459c8659f5d7e`、`src/ha_mcp/tools/*.py` + `server.py`） |
| **公開ツール数** | `87` | Home Assistant の自動化、バックアップ、ログ、アプリ、統合設定、エンティティ制御 |
| **生スキーマトークン（初期）** | `88,301` tok/ターン | トップレベル `description` `38,960`（44.1%）+ `inputSchema` `46,645`（52.8%） |
| **1 ツールあたり平均トークン** | `1,015` tok | カテゴリ 3/4 で最大、全 50 ベンチマークツール中でも 2 番目の規模 |
| **最小化後のスキーマトークン** | `30,336` tok/ターン | `minify_tool_schema()` で `-65.6%` になるが、`30,336` でも大部分の他環境より巨大 |
| **折りたたみ後トークン（`mcp-diet`）** | **`387`** tok/ターン | `mcp_discover` + `mcp_invoke` マイクロカーネルにより **99.6% 削減** |
| **主な肥大化診断タグ** | `Verbose prose`、`Deep schemas`、`Redundant enums` | `403` 個の Pydantic `T \| None` `anyOf` ブロック + 数 KB 級の単一ツールマニュアル |

---

## なぜ `homeassistant-ai/ha-mcp` は 88,301 トークンに達するのか（第 1 層分析）

`src/ha_mcp/tools/*.py` を精査すると、1 ターン目 `88,301` トークンという請求額の背後には 3 つの複合的な構造要因があることがわかります。

1. **一枚岩のマルチモード docstring（トップレベル `description` で `38,960` トークン = 44.1%）：** 小さな操作ごとに軽量なツールを分けるのではなく、`ha-mcp` は巨大な操作マトリクスを単一ツールの docstring に詰め込んでいます。`ha_manage_backup` 単体でも **`4,208` 生トークン** に達しており、3 つのスコープ × 9 つのバックアップ操作を説明する **10,176 文字（`2,795` トークン）のトップレベル docstring** を抱えています。同様に、`ha_config_set_helper` は `4,136` 文字、`ha_set_integration` は `4,018` 文字、`ha_search` は `3,457` 文字のトップ docstring を埋め込んでいます。
2. **403 個の FastMCP/Pydantic `T | None` Nullable `anyOf` ラッパー（`inputSchema` で `46,645` トークン）：** `635` プロパティ（最大深度 `9`、`41` 個の enum 計 `154` 値、`167` 個の `default` 値）全体で、Python の `Optional[...]` 型アノテーションが **`411` 個の `anyOf` ブロックを生成しており、そのうち `403` 個が冗長な `anyOf: [..., {"type": "null"}]` ボイラープレート** です。さらに巨大なパラメータ docstring（`ha_manage_app` は `8,670` 文字、`ha_get_logs` は `7,367` 文字、`ha_get_integration` は `5,811` 文字のパラメータ説明文）が重なるため、**スキーマ最小化を行っても `ha-mcp` は `30,336` トークンまでしか下がりません**。
3. **組み込み `ENABLE_TOOL_SEARCH=true` とマルチサーバー統合折りたたみ：** `ha-mcp` 自体は 80k 超のカタログを緩和するためにオプトインの `ENABLE_TOOL_SEARCH=true`（`/catalog/search`）フラグを備えています。しかし `ENABLE_TOOL_SEARCH=true` は `ha-mcp` 内部にしか効きません。スマートホームやホームラボ用エージェントに GitHub、PostgreSQL、[Obsidian MCP](../tools/obsidian.md)、[n8n MCP](../tools/n8n.md) もマウントしている場合、外部折りたたみ（`mcp-diet`、`mcp-compressor`、`mcpproxy-go`、または `defer_loading`）を使うことで、全サーバーを単一の検出レイヤー（合計 `387` トークン）に統合できます。

### `homeassistant-ai/ha-mcp` の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4,208` | `1,021` | 3 スコープ × 9 バックアップ操作を網羅する `10,176` 文字のトップ docstring（`2,795` tok） |
| `ha_manage_app` | `3,585` | `1,175` | 深度 `9`、`30` プロパティ、`23` 個の `anyOf` ユニオン、`8,670` 文字のパラメータ説明 |
| `ha_get_logs` | `3,146` | `1,017` | system/core/supervisor/addon ログモードをまたぐ `7,367` 文字のパラメータ説明 |
| `ha_get_integration` | `3,054` | `1,133` | `5,811` 文字のパラメータ説明 + 診断切り詰め/フィルタリングフラグ |
| `ha_set_integration` | `2,706` | `842` | `4,018` 文字のトップ docstring + ネストされた統合設定フロー引数 |

---

## 第 2 層のコストリスク：500〜2,000 エンティティの状態ダンプと無制限読み取りツール

`ENABLE_TOOL_SEARCH=true` や `mcp-diet` で第 1 層を `88,301` から `387` トークンに縮めても、実際の Home Assistant インスタンスでは **第 2 層（`tools/call` ペイロード爆発）** がわずか 2 ターンでコンテキストウィンドウを埋め尽くす可能性があります。

- **巨大なエンティティカタログ（`ha_get_overview`、`ha_get_state`、`ha_get_history`、`ha_get_logs`、`ha_get_automation_traces`）：** 実運用中の Home Assistant 家庭環境では **500〜2,000 以上のエンティティ**（Zigbee センサー、照明、電力計、気象エンティティ、メディアプレイヤー）を管理するのが一般的です。`ha_get_overview`、フィルタなしの `ha_get_state`、または制約なしの `ha_get_history` / `ha_get_logs` を呼び出すと、数十 KB のエンティティ属性や ISO タイムスタンプ、自動化トレースツリーが注入され、さらに `ha_get_camera_image` / `ha_get_dashboard_screenshot` は大きなバイナリ/画像ペイロードを添付することがあります。
- **`limit`/`offset` パラメータを持たない 14 の読み取りツール：** `ha_get_app`、`ha_config_get_automation`、`ha_config_get_dashboard`、`ha_config_get_script`、`ha_get_entity`、`ha_list_files`、`ha_config_get_yaml`、`ha_get_zone` などのツールはスキーマ上にページネーション上限を持たず、完全な YAML/JSON 設定をそのまま返却します。

### `ha-mcp` 組み込み機能とプロキシ制御による第 2 層対策

1. **必ず `ha-mcp` 組み込みのコンパクト/サマリーフラグを渡す：** デフォルトの全量ダンプではなく、`ha_get_logs(source="system", compact=true, limit=20)`、`ha_get_history(summary=true, limit=50, fields=...)`、および `ha_get_integration` の `diagnostics_truncate_at_bytes` / `diagnostics_data_limit` を活用します。
2. **エンティティ読み取り前に絞り込み検索を行う：** 毎ターン `ha_get_overview` をダンプするのではなく、ドメインやエリアで絞った `ha_search` クエリを実行します。
3. **`ENABLE_TOOL_SEARCH=true` を有効化するか `mcp-diet` でラップする：** デフォルトの `ENABLE_TOOL_SEARCH=false`（`88,301` tok/ターン）のまま LLM に直接公開してはいけません。`ha-mcp` を `hardfence mcp-diet` でラップすれば 1 ターン目は **387 トークン**（**-99.6%**）になり、暴走する `ha_get_history` / `ha_get_logs` ダンプに対する `>16KB` 切り詰めガードも適用されます（`16KB` 超のエンティティ状態テーブルを欠損なく圧縮したい場合は **Terse** を併用してください）。

---

## Home Assistant ワークフロー向け MCP トークン削減ツール 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Claude API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | HA YAML/自動化編集に Claude Code だけを使う場合、追加ミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70%〜97%** 削減 | Rust コア、Python / TS / Rust CLI + HTTP | ローカル `stdio` とリモート Streamable HTTP 版 HA の双方に対応（`--shrinkfit` >20k 文字） |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | Cursor 40 ツール上限の回避 + TPA セキュリティとツール承認制御 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker Compose + Web GUI | `"Smart Home Ops"` と開発用ワークスペースを GUI で分離（未折りたたみ時は HA 内で `88k` 継続） |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON を **40%〜80%+** 削減（GitHub API で 59.1%） | Python `terse-mcp` 透過プロキシ | 500 エンティティの状態/履歴 JSON 配列を圧縮（`88,301` の第 1 層税は削減不可） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | HA で **99.6%**（`88,301 → 387`）、5 サーバー基準（`193` ツール、`99,331 → 387`）で **99.6%** | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | 87 ツール（`88.3k`）を `387` tok へ集約 + `>16KB` 上限 & オフライン `token-autopsy` |

### Home Assistant における `hardfence` の率直なアーキテクチャ上のトレードオフ

- **ローカル `stdio` 専用（リモート HTTP/OAuth プロキシや Web UI は非搭載）：** 多くの Home Assistant 環境では、NAS や Home Assistant Add-on 上でローカル `stdio` ではなく HTTP/SSE 経由で `ha-mcp` を稼働させています。`hardfence mcp-diet` は Python `3.11+` を必須としローカル `stdio` コマンドのみをラップするため、リモート HTTP/OAuth ブリッジには **Atlassian `mcp-compressor`**、**`mcpproxy-go`**、または **`ha-mcp` 自身の `ENABLE_TOOL_SEARCH=true`** を使用してください。
- **ハード `>16KB` 切り詰め vs 可逆エンティティ配列：** `hardfence` は数百エンティティに及ぶ巨大な状態テーブルに対して **Terse** のような可逆重複排除を行うのではなく、`16KB` を超えた応答をページング案内付きで切り詰めます。

---

## 60 秒セルフ監査と設定プレイブック

```bash
# 1. ha-mcp が ENABLE_TOOL_SEARCH=false（88,301 tok/ターン）で動いていないか確認
uvx hardfence mcp-audit

# 2. 直近 7 日間のログから 88k コールドスタート税や巨大なエンティティ履歴ダンプを調査
uvx hardfence autopsy --days 7
```

- **ホームラボ / スマートホーム + 自動化スタック：** `homeassistant-ai/ha-mcp`（`88,301` tok）に [n8n MCP](../tools/n8n.md)（`13,530` tok）や [Obsidian MCP](../tools/obsidian.md)（`2,714` tok）を組み合わせると生トークンは `104,545` を超えますが、`mcp-diet` でラップすれば 1 ターン目が **387 トークン/ターン** に下がります。

---

## よくある質問（FAQ）

### 1. なぜ `homeassistant-ai/ha-mcp` は毎ターン 88,301 トークンも消費するのですか？
`87` ツール全体で 3 つの要因が重なっているためです。巨大なマルチモード docstring（`38,960` トークン、筆頭は `10,176` 文字の説明を持つ `ha_manage_backup` の `4,208` トークン）、`635` 個のプロパティにわたる `46,645` トークンの `inputSchema`、そして FastMCP が生成する **`403` 個の Pydantic `T | None` `anyOf` Nullable ラッパー** が原因です。

### 2. `ha-mcp` にはすでに `ENABLE_TOOL_SEARCH=true` があるのではありませんか？
はい、`ENABLE_TOOL_SEARCH=true` を設定すると `ha-mcp` は `/catalog/search` モードに切り替わり、初期状態で全 `87` スキーマをダンプするのを回避します（デフォルトの `ENABLE_TOOL_SEARCH=false` は `88,301` トークンを消費するためです）。ただしネイティブのツール検索は `ha-mcp` 単体にしか作用しません。複数の MCP サーバーを併用する場合は、`hardfence mcp-diet`、`mcp-compressor`、または `mcpproxy-go` を使うことで全カタログを単一の検出予算（`mcp-diet` なら `387` トークン）に統合できます。

### 3. スキーマ最小化だけでは `homeassistant-ai/ha-mcp` の問題は解決しませんか？
不十分です。最小化によって `ha-mcp` は `65.6%`（`88,301 → 30,336` トークン）減少しますが、それでも `87` ツールで `30,336` トークンは Cursor の 40 ツール上限を突破したままであり、コールドスタートごとに 3 万トークンを浪費します。遅延折りたたみ（`387` トークン、**-99.6%**）が不可欠です。

### 4. `ha_get_state` と `ha_get_logs` による第 2 層コンテキスト爆発を防ぐにはどうすればよいですか？
`ha_get_logs` では `compact=true` と `limit=20` を、`ha_get_history` では `summary=true` と `fields` を指定し、個別エンティティを読む前に絞り込んだ `ha_search` フィルタを使用し、さらに `>16KB` 切り詰め上限（`hardfence mcp-diet`）または可逆 JSON 圧縮（**Terse**）を有効にしてください。

---

## 関連ベンチマーク・参考リンク

- [日本語ベンチマーク一覧](../index.md)
- [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- 同カテゴリのベンチマーク：[n8n MCP](../tools/n8n.md) | [Obsidian MCP](../tools/obsidian.md) | [WordPress MCP](../tools/wordpress.md) | [Notion MCP](../tools/notion.md)
