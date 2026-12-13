# Бенчмарк токенов Supabase MCP (`@supabase/mcp-server-supabase`): 7 доменов, 562 токена инструкций и 12,6% налога на `annotations`

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [简体中文](../../zh-CN/tools/supabase.md) | [Индекс RU](../index.md) | [Общий рейтинг 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор БД и офисных MCP](../roundups/data-office-mcp-token-benchmark.md)

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оценены объективно — с их реальными сильными сторонами, ограничениями и ссылками на GitHub, наряду с честными ограничениями самого `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и удаленного HTTP/OAuth-прокси, жесткое усечение ответов свыше `16KB`). Все локальные замеры можно воспроизвести офлайн через CLI (`uvx hardfence mcp-audit`).

Официальный MCP-сервер Supabase (`@supabase/mcp-server-supabase@latest`) — это далеко не просто обертка над Postgres SQL. Локальный `stdio`-зонд выявляет **37 инструментов в 7 различных операционных доменах** — управление организациями/проектами/расходами, Postgres SQL и миграции, ClickHouse `query_logs`, GraphQL `search_docs`, Edge Functions, Git-подобное ветвление БД (Branching) и аналитические ноутбуки — которые потребляют **10 500 исходных токенов на первом ходу**.

Анализ полученного JSON `tools/list` раскрывает **три взаимоусиливающих источника раздувания Layer 1**: массивный конструктор многоячеечных ноутбуков на базе `oneOf` (`create_notebook` на `1 414` токенов), гигантские встроенные обучающие строки документации (`3 397` токенов суммарно, во главе с GraphQL-туториалом на `562` токена в `search_docs`) и **1 319 токенов (`12,6%`) метаданных MCP `annotations`**, распределенных по всем `37` инструментам. Свёртывание `@supabase/mcp-server-supabase` через `hardfence mcp-diet` снижает стартовый расход с **10 500 → 387 токенов/ход (снижение на 96,3%, экономит 10 113 токенов/ход)**, а флаги `--features` и `--read-only` позволяют отсечь неиспользуемые домены еще на этапе запуска.

---

## Сводка бенчмарка и источник данных

| Метрика | Значение | Примечание |
| :--- | :--- | :--- |
| **Целевой сервер** | `Supabase MCP (@supabase/mcp-server-supabase)` | Полный официальный MCP-сервер Supabase с 7 доменами |
| **Источник данных** | **Локальный замер на рабочей станции** | Живой `stdio`-зонд: `` `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` `` |
| **Экспонировано инструментов** | **37** | Организации/проекты, Postgres SQL/миграции, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **Исходный след `tools/list`** | **10 500 токенов/ход** | `3 397` `description` + `4 967` `inputSchema` + **`1 319` `annotations` (`12,6%`)** (`284` в среднем на инструмент) |
| **После `minify_tool_schema()`** | **5 215 токенов/ход** | `-50,3%` (`10 500 → 5 215` через `minify_tool_schema()`, удаляющую `annotations` и туториалы) |
| **Свёрнутый след (`hardfence mcp-diet`)** | **387 токенов/ход** | **Снижение на 96,3%** (фиксированное микроядро `mcp_discover` + `mcp_invoke`) |
| **Классификация раздувания** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Сочетает `oneOf`-дерево ноутбука на 1 414 токенов, 562-токенный учебник и 12,6% `annotations` |

---

## Разбор Layer 1: три фактора раздувания в 7 операционных доменах

| Инструмент | Исходные токены | После сжатия | Разбивка `description` / `inputSchema` | Структурный драйвер |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1 414** | 1 156 | `200` описание / `1 156` `inputSchema` | **40 свойств**, **7 enum (18 значений)**, `oneOf` для ячеек SQL / Markdown / Chart (логическая глубина `8` / сырой JSON `15`) |
| `query_logs` | **808** | 410 | `203` описание / `549` `inputSchema` | Документация единой таблицы логов ClickHouse + временные метки и SQL-параметры |
| `run_notebook` | **712** | 185 | `479` описание / `176` `inputSchema` | Инструкция на **479 токенов**, регламентирующая правила выполнения многоячеечных ноутбуков |
| `search_docs` | **685** | 81 | `562` описание / `66` `inputSchema` | Учебник по GraphQL на **562 токена** вокруг единственного строкового свойства `graphql_query` (сжатие на `88,2%`!) |
| `deploy_edge_function` | **560** | 269 | `141` описание / `353` `inputSchema` | Массив загрузки `files[]`, `entrypoint_path`, `import_map_path` и `verify_jwt` (глубина `6`) |

Из локального замера следуют три инженерных вывода:
1. **`search_docs` и `run_notebook` — экстремальное текстовое раздувание (`1 041` токен в двух описаниях).** `search_docs` сжимается с `685 → 81` токена при минификации, потому что `562` токена составляет встроенное руководство по GraphQL.
2. **`create_notebook` — чистая структурная плотность (`1 414 → 1 156` токенов).** Даже после сжатия его `oneOf`-массив из 40 свойств почти не поддается очистке — точно так же, как `oneOf`-схемы в [MongoDB MCP](../tools/mongodb.md).
3. **Одни только `annotations` забирают `1 319` токенов (`12,6%`) каждый ход.** По `37` инструментам блоки `readOnlyHint`, `destructiveHint`, `idempotentHint` и `openWorldHint` весят больше, чем весь сервер [PostgreSQL MCP](../tools/postgresql.md) (`1 286` токенов)! При совместном запуске Supabase с 5-серверным базовым стендом рабочей станции (`193` инструмента = `99 331 → 387` токенов/ход, снижение `99,6%`) свертывание Layer 1 становится обязательным.

---

## Разбор Layer 2: логи ClickHouse, генерация `.d.ts` и массивные ответы ноутбуков

Даже после сжатия каталога из `37` инструментов до `387` токенов, **Layer 2 (ответы `tools/call`)** в Supabase способен стремительно перегрузить контекст:

1. **`query_logs` (логи ClickHouse Edge / Auth / Postgres):** запуск `query_logs` без жестких границ `iso_timestamp_start` / `iso_timestamp_end` и малого `LIMIT` в SQL выгружает огромные JSON-массивы HTTP-заголовков, User-Agent и метаданных Auth JWT.
2. **`generate_typescript_types`:** возврат полного файла типов `.d.ts` для промышленной базы Supabase на 60 таблиц вставляет десятки килобайт сгенерированных интерфейсов TypeScript прямо в историю чата — с повторной оплатой на каждом следующем ходу.
3. **`list_tables` (`verbose` + широкие `schemas`) и `run_notebook`:** вызов `list_tables` без фильтра выгружает полные определения колонок и ограничений по `public`, `auth` и `storage`, а `run_notebook` может вернуть до 50 выводов ячеек в одном JSON-блоке.

### Практический чек-лист оптимизации Supabase
- **Сужайте домены флагами `--features` и `--read-only`:** если нужны только SQL-запросы к Postgres и поиск по документации, передавайте `--features database,docs --read-only`, чтобы Branching, Edge Functions и Notebooks вообще не регистрировались.
- **Всегда ограничивайте `query_logs`:** задавайте узкие интервалы `iso_timestamp_start` / `iso_timestamp_end` и `LIMIT 20` внутри SQL для ClickHouse.
- **Фильтруйте `list_tables` по `schemas: ["public"]`:** не выгружайте внутренние схемы `auth` и `storage`, если не отлаживаете триггеры RLS или авторизации.
- **Контролируйте Layer 2 порогом `16KB` или **Terse**:** `hardfence mcp-diet` усекает ответы свыше `16KB` с подсказками пагинации (спасая сессию от полных `.d.ts` или потоков ClickHouse), а **Terse** без потерь сжимает повторяющиеся массивы строк `query_logs` и `execute_sql`.

---

## Сравнение 6 решений для сокращения расхода токенов MCP

| Инструмент | Основная цель | Поддержка клиентов | Измеренная / заявленная экономия | Среда запуска и настройка | Главная сильная сторона |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: схемы | Только Claude API и Claude Code | ~85% экономии на старте | Встроен (`defer_loading: true`), 0 лишних процессов | Отсутствие локальных прокси для рабочих процессов на Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: схемы | Любой MCP-клиент | 70%–97% на старте (`--shrinkfit` >20 тыс. символов) | Ядро на Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Подходит как для локального `stdio`, так и для удаленного HTTP MCP Supabase |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: схемы + безопасность | Любой MCP-клиент | Высокое снижение через BM25 | Скомпилированный Go-демон + Web UI | BM25-поиск по 37 инструментам + карантин TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: изоляция серверов | Любой MCP-клиент | Зависит от разбиения workspace | Node.js + Docker Compose + БД + Web GUI | Изоляция `"Supabase Ops"` от фронтенда и дизайна |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: ответы инструментов | Любой `stdio` MCP-клиент | 59,1% на GitHub JSON; 40%–80%+ на табличном JSON | Прозрачный `stdio`-прокси на Python (`terse-mcp`) | Сжатие без потерь `__terse_table__` для `query_logs` и SQL-строк |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(автор)* | Layer 1 + лимит `>16KB` + аудит | Любой `stdio` MCP-клиент | **96,3%** на Supabase (`10 500 → 387`); **99,6%** на 5-серверном стеке (`99 331 → 387`) | Чистая stdlib Python `3.11+`, 0 внешних зависимостей, 0 сетевых вызовов | BM25-свертывание за `<0.2ms` + лимит `16KB` + `token-autopsy` |

### Честные архитектурные компромиссы
- **Anthropic `defer_loading` / Tool Search** откладывает второстепенные инструменты Supabase в Claude Code / Messages API без локальной прослойки, но не переносится на Cursor, Codex CLI или Antigravity и не ограничивает полезную нагрузку Layer 2 в `query_logs` / `generate_typescript_types`.
- **Atlassian `mcp-compressor`** чисто сжимает прозу `search_docs` и `run_notebook` и поддерживает удаленный Streamable HTTP/OAuth (удобно при подключении к облачному HTTP MCP Supabase вместо локального `stdio`), но требует скомпилированных зависимостей Rust/PyO3 и не дает офлайн-форензики сессий.
- **`mcpproxy-go`** объединяет ленивую загрузку BM25 с карантином атак отравления инструментов (TPA) для локальных и HTTP-серверов, хотя постоянный Go-демон тяжеловесен для одиночного full-stack разработчика.
- **MetaMCP** изолирует Supabase в отдельный Docker/Node.js workspace `"Backend-DB"`, так что задачи по верстке и текстам платят `0` токенов за Supabase; однако внутри активного пространства все `37` инструментов грузятся сразу без свертывания.
- **Terse** (`terse-mcp`) сжимает Layer 2 (`query_logs` и массивы `execute_sql`) через кодирование без потерь `__terse_table__`, но оставляет нетронутыми все `10 500` токенов `tools/list`, если не поставлен за свертывающим прокси Layer 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** сворачивает все `37` инструментов Supabase до `387` токенов/ход (`96,3%` снижения) с нулевыми внешними зависимостями и AST-проверенным отсутствием сетевых вызовов. **Честные компромиссы:** сейчас `hardfence` работает только по `stdio` (без Web UI, без проксирования удаленного Streamable HTTP или OAuth для облачных endpoint Supabase), требует Python `3.11+` и использует жесткий порог усечения `>16KB` вместо структурной сериализации без потерь как в Terse.

---

## Самоаудит за 60 секунд и сценарии настройки

```bash
# 1. Офлайн-оценка реального веса схем Supabase и соседних MCP (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Проверка за 7 дней, доминируют ли в счетах ClickHouse query_logs или префиксы схем
uvx hardfence autopsy --days 7
```

- **Обрезка + свертывание вместе:** передайте `--features database,docs` (или нужный минимум доменов) в `@supabase/mcp-server-supabase` и подключите `hardfence mcp-diet` (`387` токенов/ход) или `mcp-compressor`, чтобы сократить оставшиеся схемы и `annotations` на `96,3%`.
- **Защита `query_logs` и `generate_typescript_types`:** всегда ограничивайте интервалы `iso_timestamp_start`/`end` + `LIMIT` в логах и полагайтесь на порог `16KB` в `mcp-diet` (либо **Terse**) для широких выборок.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `@supabase/mcp-server-supabase` занимает 10 500 токенов — в 8 раз больше `postgres-mcp`?
Если [PostgreSQL MCP](../tools/postgresql.md) (`1 286` токенов) выставляет `8` узкоспециализированных DBA-инструментов, то Supabase экспонирует **37 инструментов в 7 операционных доменах**, включая `oneOf`-схему `create_notebook` на `1 414` токенов, `3 397` токенов встроенных руководств (например, 562-токенный учебник GraphQL в `search_docs`) и `1 319` токенов (`12,6%`) метаданных `annotations`.

### 2. Можно ли сократить расход токенов Supabase MCP без установки прокси?
Частично да. Встроенные флаги Supabase `--features` (например, `--features database,docs`) и `--read-only` отключают неиспользуемые домены вроде Notebooks, Branching и Edge Functions. Но даже после этого связка оставшихся инструментов с `hardfence mcp-diet` (`387` токенов/ход) или `defer_loading` полностью убирает накладные расходы `annotations` и `search_docs`.

### 3. Работает ли `mcp-diet` с удаленным облачным MCP-сервером Supabase?
`hardfence mcp-diet` сейчас поддерживает только транспорт `stdio` (например, `` `npx -y @supabase/mcp-server-supabase` ``). Если вы подключаетесь к удаленному Streamable HTTP/OAuth-серверу вместо локального `stdio`, используйте **Atlassian `mcp-compressor`** или **`mcpproxy-go`**.

### 4. Какая главная ловушка Layer 2 в Supabase MCP?
Неограниченные запросы ClickHouse `query_logs` без `iso_timestamp_start`/`end` и `LIMIT`, а также вызов `generate_typescript_types`, сбрасывающий целые многотабличные файлы `.d.ts` прямо в историю переписки.

---

## Связанные бенчмарки
- [Общий рейтинг 50 MCP-инструментов (сводная таблица)](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для баз данных, знаний и офисных задач](../roundups/data-office-mcp-token-benchmark.md)
- [Бенчмарк PostgreSQL MCP](../tools/postgresql.md)
- [Бенчмарк Redis MCP](../tools/redis.md)
- [Бенчмарк MongoDB MCP](../tools/mongodb.md)
- [Индекс RU](../index.md)
