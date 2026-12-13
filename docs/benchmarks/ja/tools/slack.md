# Slack MCP（`korotovsky/slack-mcp-server`）トークンベンチマーク：`5,744` tok/ターン スキーマ監査と 6 つの最適化ツール比較

> 証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [簡体字中国語](../../zh-CN/tools/slack.md) | [日本語ベンチマーク一覧](../index.md) | [50ツール実測総表](../roundups/50-mcp-token-benchmark.md) | [DB・オフィス横並び比較](../roundups/data-office-mcp-token-benchmark.md)

> **利害関係の開示**：筆者はオープンソースプロジェクト `hardfence`（MIT ライセンス、PyPI `hardfence v1.1.3`、Official MCP Registry `io.github.mikaozhao-dot/hardfence`）の開発者です。本記事の評価は実務上の公平性を保つため、すべての競合ツールの強みと制約を事実ベースで記載し、自社ツールである `hardfence` の制限事項も隠さず開示しています。ローカル環境の実測値は CLI（`uvx hardfence mcp-audit`）を使ってオフラインで再現できます。

コーディングや運用のエージェントを `korotovsky/slack-mcp-server` 経由で Slack に直結すると、チャット履歴が検索可能なエンジニアリングコンテキストへと変わります。Claude Code、Cursor、Codex CLI、Antigravity を離れることなく、インシデントスレッドのトリアージ、チャンネル横断の未読メンション確認、ユーザー ID の解決、ステータス更新の投稿が行えます。

**22 ツール** で **1 ターンあたり `5,744` raw tokens** という数字は、40k トークン級の IDE やスマートホーム系サーバーと比べれば控えめに見えます。しかし Jira、GitHub、Chrome DevTools、CRM コネクタと併用すれば、この 5,744 トークンの初期スキーマはコールドスタートやキャッシュミスのたびに積み上がります。さらに **第2層（`tools/call`）** のメッセージ検索や添付ファイル取得ペイロードは、わずか 3 回の呼び出しでコンテキストウィンドウを溢れさせる危険性を抱えています。

---

## 監査プロベナンスと主要指標

| 指標項目 | 数値 | 補足説明 |
| :--- | :--- | :--- |
| **データソース** | **公開リポジトリスキーマ抽出** | ライブ Slack ワークスペースのトークンを使わずソース定義から抽出 |
| **対象リポジトリ** | `korotovsky/slack-mcp-server` | コミット `b88c0de3f706f4f07337c9eda7133c736d1c9524`（`pkg/server/server.go`） |
| **公開ツール数** | **22** | チャンネル、会話、リアクション、ユーザーグループ、保存アイテム、添付ファイル |
| **生スキーマコスト（1 ターン目）** | **5,744 tok/ターン** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` で決定的に算出 |
| **ツールあたり平均トークン** | **261 tok/ツール** | 深い JSON ネストではなくパラメータレベルの散文が主因 |
| **最小化後スキーマコスト** | **3,693 tok/ターン** | 深さ階層付き説明文トリミングにより `-35.7%` |
| **折り畳み後（`hardfence mcp-diet`）** | **387 tok/ターン** | **93.3% 削減**（`mcp_discover` + `mcp_invoke` マイクロカーネル） |
| **肥大化分類タグ** | `Verbose prose`（冗長な散文） | `inputSchema` が `4,224` tok（全体の **73.5%**）を消費 |

---

## 第1層の解剖：なぜ `korotovsky/slack-mcp-server` は 5,744 トークンになるのか

15 階層の JSON ネストや何十もの列挙リストで膨張するエンタープライズ OpenAPI 自動生成型 MCP サーバーとは異なり、`korotovsky/slack-mcp-server` は **列挙型（enum）0 個**、**`anyOf` 共用体 0 個**、**MCP `annotations` 0 個** であり、全 **78 プロパティ**（うち `default` 値 24 個）を通じた `inputSchema` の最大深さもわずか **3** に収まっています。

それにもかかわらず Slack MCP の第1層コストが膨らむ理由は、ほぼ完全に **`inputSchema` 内部のパラメータレベル解説文** にあります。

- トップレベルのツール `description` フィールドは合計 **1,110 トークン**（1 ツールあたり約 50 トークン）と比較的簡潔です。
- 一方、`inputSchema` 内のパラメータ説明がスキーマブロックを **4,224 トークン（サーバー全体の 73.5%）** まで押し上げています。
- `conversations_search_messages` 1 ツールだけで、12 個のフィルタパラメータ（`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor`, `limit`）にわたり **1,920 文字ものスキーマ説明テキスト** を埋め込み、チャンネル接頭辞（`#general`）、DM 解決、日付構文 `YYYY-MM-DD` をインラインで解説しています。

### `korotovsky/slack-mcp-server` で最も重い上位 5 ツール

| 順位 | ツール名 | 生トークン数 | 最小化後トークン数 | 主なスキーマ肥大化要因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 1,920 文字の構文例を含む 12 個の検索・フィルタプロパティ |
| 2 | `conversations_unreads` | **414** | 257 | マルチチャンネル集約フィルタ（`include_messages`, `max_channels`, `max_messages_per_channel`） |
| 3 | `conversations_add_message` | **402** | 234 | チャンネル・スレッド指定、`payload`、`content_type` の Markdown/テキスト規約 |
| 4 | `conversations_replies` | **390** | 246 | スレッドタイムスタンプ `thread_ts`、`cursor`、範囲ページネーション仕様 |
| 5 | `channels_list` | **371** | 198 | `channel_types` のカンマ区切り形式とソート・カーソル規約 |

スキーマ最小化だけではパラメータ説明を圧縮して `5,744 → 3,693` トークン（`-35.7%`）にとどまるのに対し、`hardfence mcp-diet` で遅延折り畳みを行えば常駐する 1 ターン目のフットプリントを **387 トークン（`-93.3%`）** まで落とせます。

---

## 第2層のリスク：セッション中盤で Slack が実際にコンテキストを燃やす場所

単独では 5,744 トークンで済むとしても、チャットログは冗長で反復的かつ無制限になりやすいため、Slack の会話は深刻な **第2層（`tools/call` レスポンス）肥大化** を引き起こします。

1. **マルチチャンネル未読一括取得（`conversations_unreads`）**：活発な企業ワークスペースで大きな `max_channels` と `max_messages_per_channel` を指定して `include_messages` を有効にすると、1 回の呼び出しで `user_id`、`username`、`channel`、`ts`、`thread_ts`、Block Kit メタデータが繰り返されるネスト済みメッセージ配列が返却されます。
2. **スレッドと履歴のダンプ（`conversations_search_messages`, `conversations_history`, `conversations_replies`）**：インシデントチャンネルや CI アラート Bot は長大な JSON 添付、スタックトレース、複数段落の返信を出力します。`tools/call` の出力はコンパクションされるまで履歴に残り、後続ターンごとに再送されます。
3. **無制限の添付ファイル取得（`attachment_get_data`）**：抽出したスキーマを検査すると、`attachment_get_data` の `inputSchema` には **ページネーションやバイト・サイズ上限のパラメータが一切存在しない** ことが分かります。つまり添付 ID で巨大なログファイルや CSV 断片を取得すると、数十キロバイトがそのままモデルコンテキストへ流し込まれます。

### 実践的な Slack 運用衛生ルール

- **検索スコープを厳しく絞る**：`conversations_search_messages` と `conversations_history` では常に `filter_in_channel`、`filter_date_after`、小さな `limit`（例：`10`–`20`）を組み合わせ、必要なときだけ `cursor` でページ送りします。
- **`conversations_unreads` に上限を設ける**：初期トリアージでは `include_messages=false` にするか、厳格な `max_channels` と `max_messages_per_channel` を渡します。
- **添付ファイル読み取りを保護する**：ファイルサイズを知らずに盲目的に `attachment_get_data` を呼ばないよう運用し、プロキシの安全レールまたは第2層シリアライザで `16KB` のレスポンス上限を強制します。

---

## MCP トークン削減ソリューション 6 選の比較

Slack MCP を重いエンジニアリング系サーバー群（5 サーバー構成ワークステーション基準では **193 ツール = 99,331 tok/ターン** を折り畳みで **387 tok/ターン** へ **99.6%** 削減）と同居させる場合でも、CRM・ワークスペース連携と組み合わせる場合でも、6 つの実在ツールがそれぞれ異なる層を解決します。

| ツール | 主な対象層 | 対応クライアント | 実測 / 公称削減率 | ランタイムと導入要件 | 際立った強み |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第1層：スキーマ | Anthropic API と Claude Code のみ | 初期スキーマを約 85% 削減 | サーバー側組み込み（`defer_loading: true`）、プロキシ 0 | 追加ローカルプロセス不要、ネイティブなキャッシュ接頭辞安定性 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第1層：スキーマ + 任意上限 | Claude Code, Cursor, Codex, Antigravity | 初期スキーマを 70%–97% 削減 | Rust コア + Python / TS / Rust CLI | `stdio`, Streamable HTTP, SSE, OAuth, `--shrinkfit`（2万文字超）対応 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第1層：スキーマ + セキュリティ | 任意の MCP クライアント | BM25 により初期ロードを大幅削減 | コンパイル済み Go ローカルデーモン + Web UI | Tool Poisoning Attack（TPA）隔離と SARIF セキュリティ検査 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第1層：サーバー分離 | 任意の MCP クライアント | ワークスペース分割粒度に依存 | Node.js + Docker + DB + Web GUI | 視覚的なワークスペース分離（例：連絡系 vs 本番 DB） |
| **[Terse](https://github.com/inth3shadows/terse)** | 第2層：ツール応答 | 任意の `stdio` MCP クライアント | 40%–80%+（GitHub API JSON で 59.1%） | Python `terse-mcp` 透過型プロキシ | メッセージ配列に対する可逆 `__terse_dict__`/`__terse_table__` 圧縮 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(開発者)*（`mcp-diet` + `token-autopsy`） | 第1層 + `16KB` 上限 + 監査 | 任意の `stdio` MCP クライアント | Slack で **93.3%**（`5,744 → 387` tok/ターン） | 純粋な Python 3.11+ 標準ライブラリ、外部依存 0 | `<0.2ms` BM25 折り畳み、`16KB` 応答レール、オフラインセッション解析 |

### ソリューション別解説と率直なトレードオフ

1. **Anthropic Tool Search（`defer_loading`）**：非コア MCP ツールに `defer_loading: true` を付け、Slack の検索やユーザーグループスキーマをオンデマンド読み込みします。*トレードオフ*：Anthropic API と Claude Code 専用であり、Cursor、Codex CLI、Antigravity へは移行できず、第2層の Slack メッセージ配列も圧縮しません。
2. **Atlassian Labs `mcp-compressor`**：`korotovsky/slack-mcp-server` を `get_tool_schema` + `invoke_tool` でラップし、調整可能な圧縮と、`conversations_search_messages` が 20,000 文字を超えた際のオプトイン `--shrinkfit` 復元を提供します。*トレードオフ*：コンパイル済みネイティブ Rust / PyO3 / napi-rs 依存を要し、オフラインのセッション課金診断機能はありません。
3. **`mcpproxy-go`**：BM25 検索に加えて **TPA 隔離** を備えた Go デーモンを動かし、メッセージや docstring インジェクションが懸念される未検証のコミュニティ製 MCP と Slack を併用する場合に有効です。*トレードオフ*：個人開発者にはデーモン管理がやや重く、第2層の可逆 JSON 圧縮も行いません。
4. **MetaMCP**：Web GUI 名前空間を通じて「Comms & Support」（Slack, Gmail, HubSpot）を「Code & Infra」から分離できます。*トレードオフ*：Docker / Node.js + データベースコンテナが必要であり、アクティブなワークスペース内でのターンごとの自動 BM25 折り畳みは行いません。
5. **Terse**：Slack の **第2層** の痛点を直接解決し、`conversations_search_messages` や `conversations_replies` の JSON ペイロードに含まれる反復的な `channel`、`user`、`ts`、`text` キーを 1 文字も失わずに `__terse_table__` で重複排除します。*トレードオフ*：第1層折り畳みツールの配下に重ねない限り、5,744 トークンの第1層スキーマはそのまま残ります。
6. **`hardfence`（`mcp-diet` + `token-autopsy`）**：純粋な Python 標準ライブラリの BM25（`<0.2ms`）を用いて Slack の 22 ツールを **5,744 → 387 トークン/ターン（-93.3%）** へ圧縮し、暴走する `attachment_get_data` や未読ダンプをページネーションヒント付きで `16KB`（`16,384` バイト）に制限し、`token-autopsy` で過去のキャッシュ崩壊を診断します。*率直なトレードオフ*：現在 `stdio` 専用（Web UI およびリモート Streamable HTTP / OAuth プロキシ非対応）であり、**Python 3.11+** を必須とし、Terse 式の可逆構造シリアライズではなく **`>16KB`** のハード切り詰め上限を適用します。

---

## 60 秒セルフ監査と Slack 軽減プレイブック

ミドルウェアを追加する前に、実際の MCP フットプリントを計測します。

```bash
# 1. ローカルの全 stdio サーバーにおける初期 tools/list スキーマ重量をオフライン検査
uvx hardfence mcp-audit

# 2. 過去 7 日間のログでキャッシュ崩壊と巨大ツール応答のどちらが主因か確認
uvx hardfence autopsy --days 7
```

- **Slack が唯一の MCP サーバー**（`5,744` tok/ターン）であり、主な消費源が繰り返されるマルチチャンネルスレッドダンプである場合は、**Terse** と厳密な `limit`/`filter_date_after` パラメータから始めてください。
- **Slack を Notion、HubSpot、Salesforce、Chrome DevTools などと併用している場合** は、スタック全体を **`hardfence mcp-diet`**（または **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**）で折り畳み、さらに 1 回の `attachment_get_data` 呼び出しでセッションが壊れないよう `16KB` 切り詰めを有効に保ってください。

---

## よくある質問（FAQ）

### 1. Slack MCP 単体でも 5,744 トークンを折り畳む価値はありますか？
短い 5 ターンのチャットで Slack だけをマウントするなら 5,744 トークンは控えめです。しかし [Feishu / Lark MCP](./feishu-lark.md)（`14,153` tok）、[Gmail MCP](./gmail.md)（`14,167` tok）、[HubSpot MCP](./hubspot.md)（`11,753` tok）などと並ぶマルチサーバー環境では、共有の `387` トークン `mcp-diet` マイクロカーネルに Slack を組み込むだけで `<0.2ms` の BM25 検索遅延のもとに毎ターン 5,357 トークンの恒久的な接頭辞オーバーヘッドを削減できます。

### 2. なぜ `conversations_search_messages` は列挙型がないのに 821 トークンもあるのですか？
`korotovsky/slack-mcp-server` が 12 個のフィルタプロパティ（`filter_in_channel`, `filter_date_during`, `filter_users_with` など）の内部に 1,920 文字ものインライン構文例を埋め込んでいるためです。深さ階層付き最小化では `821` から `464` トークンへ縮み、遅延折り畳みを使えばエージェントが実際に Slack を検索するまで隠せます。

### 3. なぜ `attachment_get_data` はコンテキスト爆発のリスクがあるのですか？
抽出した `attachment_get_data` のスキーマには `limit`、`offset`、`max_bytes` パラメータが存在しません。アップロードされた巨大なデバッグログやエクスポートに対して呼び出すと、生ペイロードがメッセージ履歴に直接書き込まれ、以後の全ターンで再送され続けます。

### 4. Slack に対して `hardfence mcp-diet` と `Terse` を併用できますか？
はい、可能です。`mcp-diet`（または `mcp-compressor`）の配下で `korotovsky/slack-mcp-server` を `Terse` でラップすれば、第1層スキーマを `387` トークン/ターンに抑えつつ、`16KB` 未満の反復的な `conversations_history` や `conversations_replies` JSON 配列をロスなく圧縮できます。

---

## 関連ベンチマーク

- [日本語ベンチマーク一覧](../index.md)
- [50 MCP ツール実測トークンベンチマーク（総合一覧表）](../roundups/50-mcp-token-benchmark.md)
- [データベース・ナレッジ・オフィス系 MCP トークンベンチマーク](../roundups/data-office-mcp-token-benchmark.md)
- 関連コミュニケーション・CRM ベンチマーク：[Feishu / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
