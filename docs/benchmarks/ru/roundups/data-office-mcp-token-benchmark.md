[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк MCP для баз данных, баз знаний и офиса/SaaS (23 сервера): 703 инструмента, 329 366 токенов за ход и сравнение 6 решений

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Коннекторы баз данных и интеграции офиса/SaaS составляют тихий фундамент корпоративных ИИ-агентов — и демонстрируют самый широкий **разброс плотности токенов** во всей экосистеме Model Context Protocol. По **23 серверам Категорий 3 и 4** из нашего [главного бенчмарка 50 серверов](./50-mcp-token-benchmark.md) совокупный след достигает **703 исходных инструментов** и **329 366 сырых токенов схем за ход** (**169 619 токенов** после минификации):

- **Категория 3 — Базы данных и хранилища (7 серверов):** **166 инструментов**, **57 944 сырых токена за ход** (**28 957 после минификации**), от 1-инструментной обертки [`mysql`](../tools/mysql.md) на `77` токенов до [`mongodb`](../tools/mongodb.md) на `34 827` токенов.
- **Категория 4 — Офис, знания, SaaS и автоматизация (16 серверов):** **537 инструментов**, **271 422 сырых токена за ход** (**140 662 после минификации**), от [`obsidian`](../tools/obsidian.md) (`2 714` tok) и [`gbrain`](../tools/gbrain.md) (`9` инструментов, `3 471` tok) до [`home-assistant`](../tools/home-assistant.md) (`88 301` tok) и [`google-drive`](../tools/google-drive.md) (`42 764` tok).

Этот экстремальный разброс — более **1 146×** между самым легким (`77` токенов) и самым тяжелым (`88 301` токен) сервером в обзоре — доказывает, почему слепые эвристики не работают и почему точный замер веса схем до установки прокси предотвращает сворачивание с отрицательной окупаемостью.

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Каждая альтернатива ниже — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse — оценена беспристрастно с указанием подтвержденных сильных сторон, честных компромиссов и ссылок на первоисточники. Ограничения самого `hardfence` — включая отрицательную окупаемость (`-402,6%`) при автономном сворачивании сверхмалого `mysql`, поддержку только транспорта `stdio`, отсутствие `Web UI` и удаленного `HTTP`/OAuth-прокси, требование Python `>=3.11` и жесткое усечение ответов на пороге `16KB` — раскрыты с той же прозрачностью, а все локальные замеры воспроизводятся офлайн командой `uvx hardfence mcp-audit`.

---

## Методология и источник данных

Все подсчеты выполнены детерминированно функцией `estimate_tokens()` из `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Среди этих 23 серверов:
- **12 серверов (Локальный замер на рабочей станции / `local_measured`)** измерены напрямую на рабочей станции macOS с помощью живых `stdio`-зондов (`mcp_probe.probe_server`) или кэшей MCP-схем Antigravity (`2` сервера БД + `10` офисных/SaaS-серверов; локальные пути домашних каталогов скрыты).
- **11 серверов (Извлечение схемы из публичного репозитория / `public_repo_extracted`)** извлечены напрямую из зафиксированных репозиториев GitHub или опубликованных сборок npm-пакетов (`5` серверов БД + `6` офисных/SaaS-серверов).

Отметим, что [`gbrain`](../tools/gbrain.md) (`9` инструментов = `3 471` tok/ход) также входит в зафиксированный **базис из 5 серверов рабочей станции** (`davinci-resolve` 37 / 39 780, `libtv` 70 / 38 413, `chrome-devtools` 33 / 9 165, `editroom` 44 / 8 502, `gbrain` 9 / 3 471 → **`193` инструмента = `99 331` tok/ход → `387` tok/ход, `-99,6%`**; плюс `comfy-mcp` `39` инструментов ≈ `19 341` tok/ход с живой телеметрией v0.10.0 `17 510` tok, что дает `232` инструмента / `118 672` tok/ход).

---

## Категория 3: бенчмарк MCP для баз данных и хранилищ (7 серверов)

| Место | Сервер (`slug`) | Источник данных | Инструменты | Сырые токены | Среднее / инструмент | Минифицированные | Сжато | Снижение | Самые тяжелые инструменты и примечания |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | Извлечение из репозитория | 49 | 34 827 | 711 | 16 233 | 387 | 98,9% | `atlas-streams-build` (5 495); `export` (3 590); `explain` (3 578). *Полный каталог 49 инструментов; без учетных данных Atlas регистрируются 27 базовых.* |
| 2 | [`supabase`](../tools/supabase.md) | Локальный замер | 37 | 10 500 | 284 | 5 215 | 387 | 96,3% | `create_notebook` (1 414); `query_logs` (808); `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | Извлечение из репозитория | 54 | 8 328 | 154 | 4 262 | 387 | 95,4% | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | Извлечение из репозитория | 9 | 1 964 | 218 | 1 529 | 387 | 80,3% | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | Извлечение из репозитория | 8 | 1 286 | 161 | 899 | 387 | 69,9% | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`; архивный 1-инструментный `@modelcontextprotocol/server-postgres` весит 42 tok.* |
| 6 | [`sqlite`](../tools/sqlite.md) | Локальный замер | 8 | 962 | 120 | 742 | 387 | 59,8% | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite`; официальный Python `mcp-server-sqlite==2025.4.25` падает в Python 3.14 / `mcp` 2.x.* |
| 7 | [`mysql`](../tools/mysql.md) | Извлечение из репозитория | 1 | 77 | 77 | 77 | 387 | **-402,6%** | `mysql_query` (77). *См. разбор точки безубыточности ниже.* |
| **—** | **Подытог Кат. 3** | **2 локальных / 5 репо** | **166** | **57 944** | **349** | **28 957** | **387 / прокси** | **—** | **`mongodb` в одиночку = 60,1% всех токенов схем БД** |

### Честная оговорка о безубыточности: почему `mysql` показывает `-402,6%` при автономном сворачивании

Обратите внимание на строку `#7` ([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`): сервер предоставляет ровно один инструмент `mysql_query`, потребляющий всего **77 сырых токенов**. Любой прокси ленивого поиска несет фиксированный след микроядра (`387` токенов для `mcp_discover` + `mcp_invoke` в `hardfence mcp-diet`). Оборачивание 77-токенового сервера за выделенным 387-токеновым прокси увеличивает стартовый расход на **+310 токенов (`-402,6%`)**.

Из этого замера следуют два практических правила:
1. **Не оборачивайте одноинструментный SQL-сервер в одиночку.** Оставляйте `benborla/mcp-server-mysql` (`77` tok) или архивный 1-инструментный Postgres-сервер Anthropic (`42` tok) без обертки, если он единственный — либо объединяйте его в **мультисерверный стек**, где `387`-токеновый прокси уже амортизирован более тяжелыми соседями.
2. **Учитывайте многоинструментные SQL-пакеты:** В отличие от него, `mysql.yaml` из `googleapis/mcp-toolbox` определяет **11 типизированных инструментов MySQL** (`execute_sql`, `list_tables` и др.), а полноценные платформы баз данных вроде [`mongodb`](../tools/mongodb.md) (`34 827` tok) или [`supabase`](../tools/supabase.md) (`10 500` tok) перекрывают порог окупаемости прокси в `27×–90×`.

---

## Категория 4: бенчмарк MCP для офиса, знаний, SaaS и автоматизации (16 серверов)

| Место | Сервер (`slug`) | Источник данных | Инструменты | Сырые токены | Среднее / инструмент | Минифицированные | Сжато | Снижение | Самые тяжелые инструменты и примечания |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | Извлечение из репозитория | 87 | 88 301 | 1 015 | 30 336 | 387 | 99,6% | `ha_manage_backup` (4 208); `ha_manage_app` (3 585); `ha_get_logs` (3 146). *По умолчанию `ENABLE_TOOL_SEARCH=false`; режим `=true` включает `/catalog/search`.* |
| 2 | [`google-drive`](../tools/google-drive.md) | Извлечение из репозитория | 131 | 42 764 | 326 | 29 624 | 387 | 99,1% | `applyParagraphStyle` (1 863); `formatGoogleDocParagraph` (1 793); `styleDocTable` (1 433). *Объединяет Drive, Docs, Sheets, Slides, Calendar и админ-инструменты.* |
| 3 | [`notion`](../tools/notion.md) | Локальный замер | 24 | 23 921 | 997 | 22 030 | 387 | 98,4% | `API-update-page-markdown` (1 794); `API-post-search` (1 459); `API-patch-page` (1 215) |
| 4 | [`gmail`](../tools/gmail.md) | Извлечение из репозитория | 14 | 14 167 | 1 012 | 3 890 | 387 | 97,3% | `draft_gmail_message` (3 899); `send_gmail_message` (3 601); `get_gmail_message_content` (1 395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | Локальный замер | 19 | 14 153 | 745 | 6 190 | 387 | 97,3% | `im_v1_chat_create` (2 299); `bitable_v1_appTable_create` (2 142); `im_v1_message_create` (1 262). *Профиль по умолчанию 19; `-t preset.all` открывает 100+ инструментов.* |
| 6 | [`confluence`](../tools/confluence.md) | Локальный замер | 35 | 13 784 | 394 | 6 345 | 387 | 97,2% | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`sooperset/mcp-atlassian` только для Confluence.* |
| 7 | [`n8n`](../tools/n8n.md) | Извлечение из репозитория | 29 | 13 530 | 467 | 8 989 | 387 | 97,1% | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | Локальный замер | 21 | 11 753 | 560 | 5 037 | 387 | 96,7% | `hubspot-search-objects` (1 252); `hubspot-create-property` (1 180); `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | Извлечение из репозитория | 73 | 10 384 | 142 | 8 623 | 387 | 96,3% | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73) против официального `WordPress/mcp-adapter` (3 метаинструмента).* |
| 10 | [`shopify`](../tools/shopify.md) | Локальный замер | 5 | 7 459 | 1 492 | 1 764 | 387 | 94,8% | `learn_shopify_api` (4 209); `validate` (1 167); `feedback` (1 006). *Самое высокое среднее на инструмент (1 492 tok) среди всех 50 серверов.* |
| 11 | [`salesforce`](../tools/salesforce.md) | Локальный замер | 15 | 7 351 | 490 | 3 685 | 387 | 94,7% | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | Локальный замер | 22 | 6 357 | 289 | 3 031 | 387 | 93,9% | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; версия `0.3.x` переехала на хостинг `mcp.stripe.com`.* |
| 13 | [`slack`](../tools/slack.md) | Извлечение из репозитория | 22 | 5 744 | 261 | 3 693 | 387 | 93,3% | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | Локальный замер | 16 | 5 569 | 348 | 2 541 | 387 | 93,1% | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | Локальный замер | 9 | 3 471 | 386 | 3 095 | 387 | 88,9% | `remember` (736); `context_pack` (632); `recall` (613). *Часть базиса 5 серверов рабочей станции.* |
| 16 | [`obsidian`](../tools/obsidian.md) | Локальный замер | 15 | 2 714 | 181 | 1 789 | 387 | 85,7% | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| **—** | **Подытог Кат. 4** | **10 локальных / 6 репо** | **537** | **271 422** | **505** | **140 662** | **387 / прокси** | **—** | **Итого Кат. 3+4 = 23 сервера, 703 инструмента, 329 366 raw tok (169 619 min)** |

### Ключевые закономерности в MCP для данных и офиса

1. **Малое число инструментов ≠ малый счет за токены:** [`shopify`](../tools/shopify.md) (`@shopify/dev-mcp`) регистрирует всего **5 инструментов**, но сжигает **7 459 токенов (`1 492` tok на инструмент)** за счет `learn_shopify_api` (`4 209` токенов) — это самый высокий средний вес на инструмент среди всех 50 серверов. [`gmail`](../tools/gmail.md) (`14` инструментов, `14 167` токенов) в среднем берет `1 012` токенов на инструмент, так как `draft_gmail_message` (`3 899`) и `send_gmail_message` (`3 601`) упаковывают крупные блоки инструкций HTML/MIME.
2. **Комбайны-пакеты против сфокусированных серверов:** [`google-drive`](../tools/google-drive.md) (`piotr-agier/google-drive-mcp`) объединяет Drive, Docs, Sheets, Slides, Calendar и мультиаккаунтное администрирование в **131 инструмент (`42 764` токена)**, нарушая оба лимита — Cursor на 40 инструментов и OpenAI на 128 функций. В то же время [`wordpress`](../tools/wordpress.md) (`docdyhr/mcp-wordpress`, `73` инструмента, `10 384` токена) резко контрастирует с официальным `WordPress/mcp-adapter`, избегающим стартового раздувания через 3 метаинструмента поиска.
3. **Риск уровня 2 (`tools/call`) в SaaS и БД крайне велик:** Запрос нефильтрованной коллекции MongoDB, выгрузка 500 строк таблицы Airtable/Google Sheet или чтение длинных тредов Gmail/Slack/Confluence вбрасывает в историю чата огромные JSON- или HTML-ответы, пересылаемые на каждом следующем ходу.

---

## Честное сравнение 6 решений сокращения токенов MCP

| Решение | Главная цель | Транспорт и клиенты | Подтвержденная экономия | Среда выполнения / лицензия | Честные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Уровень 1: схемы | Только Managed API и Claude Code | **~85%** на старте ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Серверный regex/BM25 (`defer_loading: true`) (проприетарный) | Привязан к Claude API и Claude Code; не переносится в Cursor/Codex/Antigravity; не сжимает ответы уровня 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Уровень 1: схемы + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; любой MCP-клиент | **70%–97%** стартового объема схем | Ядро Rust + привязки Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Нативные скомпилированные бинарные зависимости; важен при работе с облачными OAuth SaaS-серверами (`mcp.stripe.com`, Confluence Cloud), но не имеет офлайн-разбора `autopsy`. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Уровень 1: схемы + безопасность | `stdio`, `streamable-http`, `sse`; любой MCP-клиент | Высокое сжатие BM25 на старте; обход лимитов 40/128 | Go-демон + Web UI + карантин TPA (MIT) | Демон и апрув карантина утяжеляют простые личные базы данных и заметки; нет сжатия JSON уровня 2 без потерь. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Уровень 1: изоляция пространств | `stdio`, `streamable-http`, `sse`; любой MCP-клиент | Зависит от ручного разбиения Workspace | Docker Compose + Node.js + БД + Web GUI (MIT) | Инструменты внутри активного рабочего пространства данных и CRM все равно грузятся целиком; нагрузка Docker/БД; в README указаны задержки сопровождения. |
| **[Terse](https://github.com/inth3shadows/terse)** | Уровень 2: ответы инструментов | Прозрачный `stdio`-прокси | **59,1%** на payload GitHub; **40%–80%+** на многословных JSON-массивах; **22,6%** стоимости результатов MCP (0,71% общего счета) | Python `terse-mcp==0.52.2` через `__terse_dict__` + `__terse_table__` без потерь (MIT) | Не сворачивает стартовые схемы `tools/list` (`home-assistant` `88 301` или `google-drive` `42 764` остаются целиком); добавляет праймер формата; стекируется с прокси уровня 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(автор)* | Уровень 1 + порог `16KB` + аудит | Только `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6%** на стеке 5 серверов (`99 331 → 387`); **98,62%** на демо 93 инструментов (`28 050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/ход) + `token-autopsy`; чистый stdlib Python `>=3.11`, 0 зависимостей, AST 0-сетевых вызовов (MIT; PyPI `hardfence v1.1.3`) | Сегодня только `stdio` (нет `Web UI`, нет удаленного `HTTP`/OAuth-прокси — нельзя напрямую проксировать облачный `mcp.stripe.com`); требуется Python `>=3.11`; жесткое усечение `16KB` (`16 384 B`) вместо перекодирования JSON без потерь. |

Ссылки на документацию: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-секундный CLI-аудит и матрица выбора

```bash
# 1. Измерьте вес схем активных БД/офисных/SaaS MCP офлайн
uvx hardfence mcp-audit

# 2. Проверьте, что формирует 7-дневный счет: повтор схем или крупные ответы БД/SaaS
uvx hardfence autopsy --days 7
```

- **Пропустите автономное сворачивание для одноинструментных серверов `<400` токенов**, таких как [`mysql`](../tools/mysql.md) (`77` tok) или 1-инструментный Postgres (`42` tok); сворачивайте их только при мультиплексировании внутри многосерверного стека.
- **Выбирайте Atlassian Labs `mcp-compressor`**, когда ваш офисный/SaaS-стек опирается на удаленные конечные точки **Streamable HTTP / OAuth** (например, хостинговый Stripe `0.3.x` или Atlassian Cloud).
- **Выбирайте `mcpproxy-go`**, когда агрегируете локальные базы данных и сторонние SaaS-серверы с карантином TPA и проверками SARIF.
- **Выбирайте MetaMCP**, когда командам нужна управляемая через GUI изоляция пространств (финансы и CRM против аналитики только для чтения) с переключателями по каждому инструменту.
- **Ставьте Terse под прокси уровня 1**, когда запросы SQL/MongoDB/Airtable/Sheets возвращают крупные повторяющиеся массивы строк, которые нужно сжать без потерь (`40%–80%+`), а не усекать на `16KB`.
- **Выбирайте `hardfence` (`mcp-diet` + `token-autopsy`)** для локальных `stdio`-стеков (`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`), которым нужны беззависимое сворачивание до `387` токенов, ограничитель раздутых запросов на `16KB` и офлайн-форензика расходов.

---

## Часто задаваемые вопросы (FAQ)

### 1. Когда MCP-сервер базы данных действительно экономит токены за сворачивающим прокси?
Только когда его сырой объем схем превышает стоимость микроядра прокси (`387` токенов в `hardfence mcp-diet`) либо когда он делит один прокси с другими серверами. [`mongodb`](../tools/mongodb.md) (`34 827` → `387`, `-98,9%`), [`supabase`](../tools/supabase.md) (`10 500` → `387`, `-96,3%`) и [`redis`](../tools/redis.md) (`8 328` → `387`, `-95,4%`) дают огромную экономию даже в одиночку; [`mysql`](../tools/mysql.md) (`77` токенов) теряет токены (`-402,6%`) при изолированном сворачивании.

### 2. Как сократить `home-assistant` (`88 301` токен) или `feishu-lark` (`14 153` → `100+` инструментов) без прокси?
Оба сервера предлагают встроенные флаги: `ha-mcp` поддерживает `ENABLE_TOOL_SEARCH=true` (`/catalog/search`), чтобы не загружать все `87` схем сразу, а `@larksuiteoapi/lark-mcp` по умолчанию берет пресет из `19` инструментов, если не передан флаг `-t preset.all`. При одновременном запуске нескольких серверов используйте прокси уровня 1, чтобы все они разделяли единую поверхность в `387` токенов.

### 3. Почему у `notion` сохранилось 22 030 токенов даже после структурной минификации?
[`notion`](../tools/notion.md) (`@notionhq/notion-mcp-server`, `24` инструмента, `23 921` сырой токен) набирает большую часть веса за счет глубоко вложенных деревьев JSON Schema для блоков, свойств и rich-text (`API-update-page-markdown` `1 794` сырых / `1 330` минифицированных), а не за счет многословной прозы — поэтому ленивое обнаружение здесь обязательно.

### 4. Что произошло с совместимостью `@stripe/mcp` и `mcp-server-sqlite`?
`@stripe/mcp@0.2.5 --tools=all` — последний локальный `stdio`-релиз (`22` инструмента, `6 357` токенов); в `@stripe/mcp@0.3.x` определения перенесены на хостинговый `https://mcp.stripe.com` (требующий поддержки HTTP/OAuth, например через `mcp-compressor` или `mcpproxy-go`). Для SQLite стабильно работает `jparkerweb/mcp-sqlite` (`8` инструментов, `962` токена), тогда как старый официальный Python-пакет `mcp-server-sqlite==2025.4.25` падает в среде Python 3.14 / `mcp` 2.x.

### 5. Где посмотреть отдельные бенчмарки для всех 23 инструментов Категорий 3–4?
Перейдите по любой ссылке в таблицах баз данных или офиса/SaaS выше — например, [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md) или [`gbrain`](../tools/gbrain.md) — либо вернитесь к [главному бенчмарку 50 серверов](./50-mcp-token-benchmark.md) и [индексу RU](../index.md).
