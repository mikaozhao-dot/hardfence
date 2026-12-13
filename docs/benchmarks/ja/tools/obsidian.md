# Obsidian MCP トークンベンチマーク：2,714 生トークン、JsonLogic 説明文の肥大化と Vault ガードレール

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [簡体字中国語](../../zh-CN/tools/obsidian.md) | [日本語ベンチマーク一覧](../index.md)

> **利害関係の開示**：私はオープンソースプロジェクト `hardfence` の開発者です（MITライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。エンジニアリングチームにとって実用的なベンチマークとするため、以下の各代替ソリューションについては実際の強み・制約・リポジトリリンクを公平に評価し、自社ツールについても制約（ローカル `stdio` 専用、Python `3.11+` 必須、`16KB` 超の応答はページングヒント付きのハード切り詰め、Web UI やリモート HTTP プロキシ非対応）を率直に明記しています。すべてのローカル計測値は CLI（`uvx hardfence mcp-audit`）でオフライン再現可能です。

`mcp-obsidian` は、本ベンチマークにおける専用ナレッジベースサーバーの中で最も軽量な構成です。**15 ツール** で合計 **2,714 トークン/ターン**、**1 ツールあたり平均 181 トークン** に収まっています。しかし内部の内訳を見ると、典型的な MCP アンチパターンが浮かび上がります。スキーマの **約 3 分の 1（30.7%）** が指示用の散文テキストで構成されており、単一の JsonLogic + `glob` チュートリアル docstring によって `obsidian_complex_search` が **575 トークン** まで膨らみ、最小化すると **73 トークン** に激減します。また実運用では、1 ターン目のスキーマ自体よりも Vault 全体のファイルダンプによる第 2 層リスクの方がはるかに深刻です。

---

## データソースとベースライン計測値

| 評価項目 | 実測値 | 補足・算出方法 |
| :--- | :--- | :--- |
| **データソース** | **実機ワークステーション実測** | `mcp_probe.probe_server`：`OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **公開ツール数** | **15** | Obsidian Local REST API ベースの `obsidian_*` 全ツールセット |
| **生スキーマフットプリント（第 1 層）** | **2,714 トークン / ターン** | **1 ツールあたり平均 181 トークン**（テスト対象 KB サーバー中で最小） |
| **最小化後のスキーマフットプリント** | **1,789 トークン / ターン** | 冗長な docstring の除去を主軸に **-34.1%** 削減 |
| **折りたたみ後コスト（`mcp-diet`）** | **387 トークン / ターン** | 第 1 層を **85.7%** 削減（毎ターン `2,327` トークン節約） |
| **主な肥大化診断タグ** | `Verbose prose` | `2,714` トークンのうち `832` トークン（**30.7%**）が `description` テキスト |

---

## 第 1 層スキーマ診断：`obsidian_complex_search` が最小化で 87.3% も縮む理由

`mcp-obsidian` を OpenAPI 駆動の [Notion MCP](../tools/notion.md)（`23,921` トークン、93.8% が `inputSchema`）と比較すると、ナレッジサーバー間でもスキーマ肥大化の構造が大きく異なることがわかります。

- **メタデータの負担はなく、散文が重いツールを押し上げている：** 全 15 ツールにおいて `inputSchema` の消費は `1,552` トークン（最大深度 4、enum は 5 ブロック / 18 値のみ）であり、`outputSchema` や `_meta` ラッパーノイズはゼロです。その代わり、`832` トークン（**30.7%**）が `description` 文字列に集中しています。
- **突出した `obsidian_complex_search`：** `obsidian_complex_search` 単体で **575 生トークン**（サーバー全体の 21.2%）を占めていますが、その唯一の理由は `description` 内に JsonLogic `var`/`glob` 演算子と使用例を説明する約 301 トークンのマニュアルが埋め込まれているためです。`hardfence` のスキーマ最小化（`minify_tool_schema()`）で不要な散文を除去すると、`obsidian_complex_search` は **575 → 73 トークン（-87.3%）** へと急落します。

### `mcp-obsidian` の重いツール Top 5

| ツール名 | 生トークン | 最小化後トークン | 主なスキーマ肥大化要因 |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | `description` に埋め込まれた長大な JsonLogic + `glob` 構文説明 |
| `obsidian_patch_content` | **352** | 228 | 見出し/ブロック/Frontmatter 挿入先の enum と操作フラグ |
| `obsidian_search_by_tag` | **215** | 111 | タグ検索構文の説明と任意の上限/フォーマット補足 |
| `obsidian_put_content` | **200** | 118 | ファイル上書き仕様とパス正規化ルールの docstring |
| `obsidian_get_periodic_note` | **184** | 147 | 期間 enum（`daily`、`weekly`、`monthly`、`quarterly`、`yearly`）とメタデータ切替 |

*（`obsidian_list_files_in_vault` の `59` トークンや `obsidian_get_file_contents` の `89` トークンのような軽量読み取りツールは、構造自体が非常にコンパクトです。）*

---

## 第 2 層（`tools/call`）の応答肥大化リスク

Obsidian ユーザーにとって **本当にコンテキストを圧迫する犯人は第 2 層（ランタイム応答）** であり、1 ターン目の `2,714` トークンより何桁も大きく膨らみます。

1. **無制限の Vault 一覧取得（`obsidian_list_files_in_vault`）：** 個人やチームの Vault には **2,000〜10,000 件以上の Markdown ノート**、Excalidraw キャンバス、添付ファイルが含まれることが珍しくありません。`obsidian_list_files_in_vault` を呼ぶと 2 ターン目にファイルパス配列全体が会話履歴へ流れ込み、以降の全ターンで再送され続けます。
2. **複数ノートの一括連結（`obsidian_batch_get_file_contents`）：** 10〜20 本のノートをバッチ取得すると、Markdown 本文全体に加えて YAML Frontmatter、埋め込み Base64/Wikilink ブロック、Dataview テーブルが連結され、単一の `30KB〜100KB+` ペイロードになります。

**実践的な第 2 層対策：**
- `obsidian_list_files_in_vault` ではなく、特定フォルダ（`dirpath`）に範囲を絞った `obsidian_list_files_in_dir` を使用します。
- `obsidian_batch_get_file_contents` を呼ぶ前に、まず `obsidian_get_frontmatter` や `obsidian_simple_search` のスニペットで対象を絞り込みます。
- `mcp-diet` の確定的な **`>16KB` 切り詰めガード** を有効のままにし、誤った全 Vault 一覧取得でセッションのコンテキストウィンドウが破綻するのを防ぎます。

---

## MCP トークン削減ソリューション 6 種の比較

| ツール | 主な対象層 | 対応クライアント | 実測 / 報告された削減効果 | ランタイム・導入構成 | 主な強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 第 1 層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマ約 **85%** 削減 | 組み込み（`defer_loading: true`）、追加プロセス不要 | Claude エコシステム内でローカルミドルウェア不要 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第 1 層：スキーマ | 任意の MCP クライアント | 初期スキーマ **70〜97%** 削減 | Rust コア、Python / TS / Rust パッケージ + CLI | 段階的圧縮 + `--shrinkfit`（>20k 文字）+ HTTP/OAuth 対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第 1 層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 検索で初期トークンを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | Tool Poisoning Attack（TPA）隔離と SARIF チェック |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第 1 層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker ゲートウェイ + バックエンド DB + Web GUI | PKM/執筆用サーバーをコーディングスタックから視覚的に分離 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第 2 層：ツール応答 | 任意の `stdio` MCP クライアント | 冗長 JSON 出力を **40〜80%+** 削減 | Python `terse-mcp` 透過 `stdio` プロキシ | JSON/検索配列に対する可逆構造シリアライズ |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)* | 第 1 層 + `>16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Obsidian で **85.7%** 削減（`2,714 → 387` tok/ターン） | 純粋 Python 3.11+ 標準ライブラリのみ（外部依存 0） | 依存ゼロ `<0.2ms` BM25 折りたたみ + `16KB` Vault ダンプ上限 + `token-autopsy` |

### `mcp-obsidian` 導入時のトレードオフ

- **Anthropic Tool Search（`defer_loading`）：** Vault に対して Claude Code のみを使う場合は円滑に動作しますが、Cursor や Codex CLI へのポータビリティはなく、巨大 Vault 一覧に対する `16KB` 上限も付きません。
- **Atlassian `mcp-compressor`：** クロスプラットフォーム用途に優れており、`--shrinkfit` フラグが 20,000 文字超のノートダンプを捕捉するため `mcp-obsidian` と好相性です（リモート HTTP サーバーもブリッジする場合に特に有効です）。
- **`mcpproxy-go`：** 信頼できない大規模 `.mcp.json` カタログの中に `mcp-obsidian` が混在し、TPA 隔離が必要な場合に有用ですが、軽量なローカル Vault 運用には Go デーモンがやや重く感じられることがあります。
- **MetaMCP：** コーディング中に `"Obsidian Writing"` ワークスペースをオフに切り替えられますが、ワークスペース有効時は遅延検出なしで `2,714` トークン全量がロードされます。
- **Terse：** 生の Markdown ノート本文（`obsidian_get_file_contents`）への効果は限定的ですが、構造化された `obsidian_simple_search` / `obsidian_list_files_in_vault` の JSON 配列には有効です。ただし第 1 層の折り畳みプロキシの配下に置かない限り `2,714` トークンの第 1 層スキーマはそのまま残ります。
- **`hardfence`（`mcp-diet` + `token-autopsy`）：** `mcp-obsidian`（`2,714 → 387`、**85.7% 削減**）を他の重いサーバーと共通のマイクロカーネルへ統合折りたたみし、`>16KB` 切り詰めガードによって暴走する Vault 一覧出力を防ぎます。**率直なトレードオフ：** 現時点では `stdio` 専用（Web GUI なし、HTTP/OAuth プロキシ非対応）であり、**Python 3.11+** 必須、また Terse のような可逆エンコードではなくページングヒント付きで `>16KB` 応答を切り詰めます。

---

## 60 秒 CLI セルフ監査と実践プレイブック

Obsidian と併用中の複数サーバーを含む実際の 1 ターン目スキーマ重量をオフラインで計測します。

```bash
uvx hardfence mcp-audit
```

過去のセッションで初期スキーマと `obsidian_batch_get_file_contents` 全文再送のどちらがトークンを多く消費したかを確認します。

```bash
uvx hardfence autopsy --days 7
```

- **`mcp-obsidian` を単体で動かす場合：** `2,714` トークンは比較的軽量なため、第 2 層の規律（`dirpath` でのスコープ限定、`obsidian_get_frontmatter` による事前確認、`>16KB` 上限）を優先してください。
- **コーディング、ブラウザ、動画編集サーバーと併用する場合：** `.mcp.json` スタック全体を `mcp-diet`（`387` tok/ターン）または `defer_loading` で折りたたみ、使っていない Obsidian ツールの限界的な 1 ターン目コストをゼロにします。

---

## よくある質問（FAQ）

### 1. わずか 2,714 トークンなのに、`mcp-obsidian` を折りたたむ意味はありますか？
完全単体であれば [Notion MCP](../tools/notion.md)（`23,921` トークン）や [Google Drive MCP](../tools/google-drive.md)（`42,764` トークン）に比べて管理しやすい規模です。しかし PKM ユーザーの多くはコーディング、ブラウザ、メモリ系サーバーと同時に Obsidian を常駐させています。共有の **387 トークン** `mcp-diet` プロキシに組み込むことで限界的な 1 ターン目コストを 100% 解消し、さらに巨大 Vault ダンプを防ぐ重要な `16KB` ガードレールも手に入ります。

### 2. なぜ `obsidian_complex_search` は最小化すると 575 から 73 トークンへ縮むのですか？
容量のほぼすべてが、`description` 内の JsonLogic と `glob` 演算子に関する約 301 トークンの散文説明で構成されているためです。`hardfence` が冗長な例や `description` を削減すると、コンパクトな 73 トークンの構造シグネチャだけが残ります。

### 3. セッション途中で最もひどいコンテキスト急増を引き起こす Obsidian MCP ツールはどれですか？
数千ファイルのパスを返す大規模 Vault 上での `obsidian_list_files_in_vault` と、数十件の完全な Markdown ノートを一度に取得する `obsidian_batch_get_file_contents` です。必ずサブディレクトリ（`obsidian_list_files_in_dir`）に限定し、まず Frontmatter を確認してください。

### 4. `mcp-obsidian` は `gbrain` と比較してトークン効率はどうですか？
`mcp-obsidian` は 15 ツールで合計 `2,714` トークンと、1 ターン目の初期消費が少なく抑えられています。
一方、[GBrain MCP](../tools/gbrain.md) は `9` ツールで `3,471` トークンであり、これは Obsidian が単純な Markdown パスとテキストを受け渡すのに対し、GBrain が深くネストされたエンティティ/主張の `parameters` ツリー（全体の 85.4%）を定義しているためです。

---

## 関連ベンチマーク・ナビゲーション

- **フラッグシップ総表：** [50個のMCPツール実測総表](../roundups/50-mcp-token-benchmark.md)
- **カテゴリ別横断比較：** [データベース・ナレッジ・オフィスSaaS MCP横断比較](../roundups/data-office-mcp-token-benchmark.md)
- **同カテゴリのベンチマーク：** [GBrain MCP](../tools/gbrain.md) ・ [Notion MCP](../tools/notion.md) ・ [Google Drive MCP](../tools/google-drive.md)
- **ディレクトリ：** [日本語ベンチマーク一覧](../index.md)
