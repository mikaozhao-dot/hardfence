# Бенчмарк расхода токенов PostgreSQL MCP (`crystaldba/postgres-mcp`) и руководство по оптимизации

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [简体中文](../../zh-CN/tools/postgresql.md) | [Индекс RU](../index.md) | [Общий рейтинг 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор БД и офисных MCP](../roundups/data-office-mcp-token-benchmark.md)

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Каждая альтернатива ниже оценена беспристрастно с указанием реальных сильных сторон, компромиссов и ссылок на GitHub, а все локальные замеры воспроизводятся офлайн через CLI (`uvx hardfence mcp-audit`).

Подключение Claude Code, Cursor, Codex CLI или Antigravity к PostgreSQL через [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) превращает ИИ-ассистента из слепого генератора SQL в настоящего партнера по диагностике баз данных. Вместо того чтобы гадать, вызовет ли миграция последовательное сканирование, агент может прямо в цикле IDE просматривать схемы, оценивать покрытие индексами через гипотетические индексы HypoPG, выгружать горячие точки `pg_stat_statements` и запускать `EXPLAIN (ANALYZE, BUFFERS)`.

В отличие от раздутых SaaS- и облачных MCP-серверов, `crystaldba/postgres-mcp` держит стартовую поверхность схем удивительно компактной (`1 286` сырых токенов на `8` инструментов). Настоящий подвох в сценариях PostgreSQL кроется в том, **куда** именно смещается счет за токены: сворачивание `1 286` токенов до `387` токенов за ход через `hardfence mcp-diet` экономит `69,9%` на уровне 1 в составе многосерверного стека, но **уровень 2 (`tools/call`) — планы выполнения запросов, длинные SQL-тексты `pg_stat_statements` и широкие дампы каталогов** — способен за два хода незаметно перекрыть стоимость всей схемы уровня 1.

---

## Сводка бенчмарка и источник данных

| Метрика | Значение | Примечания |
| :--- | :--- | :--- |
| **Целевой сервер** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | MCP для диагностики и настройки индексов (`src/postgres_mcp/server.py`) |
| **Источник данных** | **Извлечение схемы из публичного репозитория** | Извлечено из [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`) |
| **Доступные инструменты** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **Сырой след `tools/list`** | **1 286 tok/ход** | `311` tok описаний + `825` tok `inputSchema` (`161` в среднем на инструмент) |
| **След минифицированной схемы** | **899 tok/ход** | `-30,1%` через `minify_tool_schema()` (в основном за счет сокращения прозы в `analyze_db_health` и `explain_query`) |
| **После сжатия (`hardfence mcp-diet`)** | **387 tok/ход** | **Снижение на 69,9%** (фиксированное микроядро `mcp_discover` + `mcp_invoke`) |
| **Классификация раздувания** | `Compact` (Компактный) | Легкий каталог уровня 1; основной риск — раздувание диагностического JSON на уровне 2 |

Для сравнения: архивный одноинструментный сервер Anthropic `@modelcontextprotocol/server-postgres` (только `query`) занимает лишь `42` сырых токена — минимальные стартовые расходы, но полное отсутствие анализа индексов, прогонов HypoPG и инспекции `pg_stat_statements`.

---

## Разбор уровня 1: почему `postgres-mcp` компактен, но неоднороден

При `1 286` токенах на `8` инструментов (`161` токен на инструмент) `crystaldba/postgres-mcp` избегает разрастания набора инструментов и многосотенных OpenAPI-взрывов, характерных для [MongoDB MCP](./mongodb.md) (`34 827` токенов) или [Supabase MCP](./supabase.md) (`10 500` токенов). Тем не менее вес схемы заметно сосредоточен в двух DBA-инструментах:

| Инструмент | Сырые токены | Минифицированные токены | Описание / `inputSchema` | Структурная причина |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | `34` опис. / `300` `inputSchema` | `sql`, булев флаг `analyze` и вложенный массив `hypothetical_indexes` (`table`/`columns`/`using`) для HypoPG |
| `analyze_db_health` | **238** | 60 | `177` опис. / `40` `inputSchema` | Докстринг на 177 токенов с перечислением проверок (`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`) |
| `get_top_queries` | **159** | 133 | `29` опис. / `112` `inputSchema` | Параметры `sort_by` и `limit` для выборки из `pg_stat_statements` |
| `analyze_query_indexes` | **152** | 152 | `19` опис. / `113` `inputSchema` | Массив `queries` (глубина 4), `max_index_size_mb` и 2-значный enum `method` (`dta`, `llm`) |
| `get_object_details` | **132** | 132 | `14` опис. / `99` `inputSchema` | Параметры `schema_name`, `object_name` и `object_type` |
| `analyze_workload_indexes` | **116** | 116 | `22` опис. / `74` `inputSchema` | Советник индексов по всей нагрузке (`max_index_size_mb`, enum `method` из 2 значений) |
| `list_objects` | **100** | 100 | `7` опис. / `76` `inputSchema` | Фильтрация по `schema_name` и `object_type` |
| `list_schemas` | **38** | 38 | `9` опис. / `11` `inputSchema` | Перечислитель схем без параметров |

Здесь видны две четкие инженерные закономерности:
1. **`explain_query` + `analyze_db_health` дают 45,8% всего сервера (`589` из `1 286` токенов).** При этом `analyze_db_health` сжимается чисто (`238 → 60` токенов), потому что `74%` его веса приходится на длинный перечень проверок в описании, а не на структуру JSON Schema. Напротив, `explain_query` несет `300` токенов вложенной схемы `hypothetical_indexes` (глубина 4), чтобы модель могла проверять кандидаты индексов B-tree/GIN через HypoPG без выполнения `CREATE INDEX`.
2. **Экономика автономного запуска против многосерверного стека.** Сам по себе `crystaldba/postgres-mcp` при `1 286` токенах достаточно дешев, так что автономное сворачивание экономит лишь `899` токенов за ход (`1 286 → 387`). Однако в реальной работе Postgres редко монтируется в одиночку: объедините `postgres-mcp` с [Redis MCP](./redis.md) (`8 328` токенов), [Supabase MCP](./supabase.md) (`10 500` токенов) или 5-серверным стеком рабочей станции (`193` инструмента = `99 331` → `387` tok/ход, снижение на `99,6%`), и сворачивание всего набора уберет лишние `1 286` токенов с каждого холодного старта и промаха кэша.

---

## Разбор уровня 2: где сессии PostgreSQL MCP действительно сжигают токены

Как только агент приступает к отладке медленного запроса, главным драйвером затрат становится **уровень 2 (ответы `tools/call`)**:

1. **Вложенные деревья выполнения `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`:** Вызов `explain_query` с `analyze: true` на аналитическом SQL со множеством join возвращает глубоко вложенные узлы JSON-плана (`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, строки `Filter`). План из 15 узлов стабильно выдает `6KB–25KB` JSON, которые пересылаются на каждом следующем ходу.
2. **Неусеченные ответы `pg_stat_statements` (`get_top_queries`):** Продакшен-ORM (Prisma, Drizzle, SQLAlchemy, Hibernate) генерируют многокилобайтные `SELECT`-запросы с 80+ колонками и длиннейшими списками `IN ($1, $2, ...)`. Возврат топ-10–20 запросов через `get_top_queries` без жесткого `limit` забивает историю чата сырым SQL и счетчиками ввода-вывода.
3. **Широкие корпоративные каталоги (`list_objects` / `get_object_details`):** Вызов `list_objects` на унаследованной схеме `public` с 300+ таблицами и представлениями или инспекция 90-колоночной денормализованной таблицы событий с 18 частичными индексами через `get_object_details` вбрасывает в контекст плотные повторяющиеся JSON-словари.

### Практический чеклист снижения расхода в PostgreSQL
- **Ограничивайте `limit` в `get_top_queries`:** Держите `limit` в пределах `3–5` вместо `20+` и целенаправленно сортируйте по `total_time` или `mean_time`.
- **Проверяйте индексы HypoPG до `analyze: true`:** Сначала запускайте `explain_query` с `analyze: false` на тяжелых запросах, чтобы безопасно изучить оценки планировщика до оплаты времени выполнения и подробной телеметрии `Buffers`.
- **Ограничивайте `list_objects` через `schema_name` и `object_type`:** Никогда не выгружайте `public` без фильтра при отладке одной партиции или материализованного представления.
- **Ставьте защиту от гигантских ответов на транспортном уровне:** Полагайтесь на жесткий порог усечения `>16KB` в `hardfence mcp-diet` (с подсказками пагинации) или ставьте `Terse` при регулярной работе с повторяющимися JSON-деревьями планов.

---

## Сравнение 6 решений сокращения токенов MCP для стеков PostgreSQL

Когда PostgreSQL работает рядом с более тяжелыми серверами разработки, облака или SaaS, шесть реальных решений закрывают затраты уровней 1 и 2 с разными компромиссами:

| Инструмент | Главная цель | Поддержка клиентов | Измеренная / заявленная экономия | Среда выполнения и настройка | Ключевое преимущество |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Уровень 1: схемы | Только Claude API и Claude Code | ~85% стартового объема схем | Встроенный (`defer_loading: true`), 0 лишних процессов | Нулевая настройка прокси внутри среды Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Уровень 1: схемы | Любой MCP-клиент | 70%–97% стартового объема схем | Ядро Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Настраиваемое сжатие + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Уровень 1: схемы + безопасность | Любой MCP-клиент | Высокое стартовое сжатие через BM25 | Скомпилированный Go-демон + Web UI | Карантин Tool Poisoning Attack (TPA) и SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Уровень 1: изоляция серверов | Любой MCP-клиент | Зависит от разбиения Workspace | Node.js + Docker Compose + БД + Web GUI | Изолирует рабочие пространства БД от посторонних инструментов |
| **[Terse](https://github.com/inth3shadows/terse)** | Уровень 2: ответы инструментов | Любой `stdio` MCP-клиент | 59,1% на GitHub JSON; 40%–80%+ на табличных списках | Прозрачный `stdio`-прокси на Python (`terse-mcp`) | Сжатие `__terse_table__` без потерь на широких строках SQL и каталогов |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(автор)* | Уровень 1 + порог `>16KB` + аудит | Любой `stdio` MCP-клиент | **69,9%** на `postgres-mcp` (`1 286 → 387`); **99,6%** на стеке 5 серверов (`99 331 → 387`) | Чистый stdlib Python 3.11+, 0 внешних зависимостей, 0 сетевых вызовов | `<0.2ms` BM25-сворачивание + форензика кэша `token-autopsy` |

### Честные архитектурные компромиссы
- **Anthropic `defer_loading` / Tool Search** нативно сохраняет границы кэша префиксов в Claude Code и Messages API без дочерних процессов, что удобно для команд исключительно на Claude. Но он не переносится в Cursor, Codex CLI или Antigravity и не сжимает ответы уровня 2 с `EXPLAIN` и `pg_stat_statements`.
- **Atlassian `mcp-compressor`** поддерживает как `stdio`, так и удаленные шлюзы Streamable HTTP/OAuth (`crates/mcp-compressor-core`), плюс опциональное сжатие ответов `--shrinkfit` свыше 20 000 chars. Он опирается на скомпилированные привязки Rust/PyO3/napi-rs и не включает офлайн-форензику счетов по логам сессий.
- **`mcpproxy-go`** объединяет BM25-поиск инструментов с карантином Tool Poisoning Attack (TPA) и опциональным SARIF-сканированием — полезно при смешивании `postgres-mcp` с непроверенными сторонними MCP, хотя поддержка Go-демона избыточна для одиночной локальной работы с Postgres.
- **MetaMCP** отлично справляется с визуальной изоляцией Workspace (например, отделяя продакшен-БД от фронтенд- и дизайн-инструментов через Web GUI), но требует Docker + Node.js + отдельную базу данных и не сворачивает схемы автоматически на каждом ходу внутри активного рабочего пространства.
- **Terse** (`terse-mcp`) работает строго на уровне 2 через сериализацию без потерь `__terse_dict__` / `__terse_table__` — крайне эффективно, когда `get_top_queries` или `list_objects` возвращают повторяющиеся объекты строк, но оставляет схемы `tools/list` уровня 1 нетронутыми без прокси уровня 1 сверху.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** сворачивает `postgres-mcp` и любые соседние `stdio`-серверы в фиксированное микроядро на `387` токенов (`mcp_discover` + `mcp_invoke`) без внешних зависимостей и с AST-подтвержденным отсутствием сетевых вызовов. **Честные компромиссы:** сегодня `hardfence` поддерживает только `stdio` (нет `Web UI` и нет удаленного Streamable `HTTP` или OAuth-прокси), требует Python `3.11+` и применяет жесткий порог усечения `>16KB` с подсказками пагинации вместо сериализации без потерь в стиле Terse.

---

## 60-секундный самоаудит и сценарий настройки

Перед настройкой прокси проверьте, какая доля расходов в вашей сессии PostgreSQL приходится на стартовые схемы `tools/list`, а какая — на планы запросов `tools/call`:

```bash
# 1. Замерьте активные схемы stdio MCP офлайн (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Разберите траты сессий за последние 7 дней (префикс схем против ответов уровня 2)
uvx hardfence autopsy --days 7
```

- **Если `postgres-mcp` — ваш единственный сервер** (`1 286` токенов): автономное сворачивание экономит `899` токенов за ход — это опционально, если только вы не запускаете сотни коротких субагентов. Вместо этого сосредоточьтесь на `limit` в `get_top_queries` и защите уровня 2 через `>16KB` / Terse.
- **Если `postgres-mcp` работает вместе с тяжелыми серверами** (такими как [MongoDB MCP](./mongodb.md), [Redis MCP](./redis.md), [Supabase MCP](./supabase.md) или браузерные/dev-стеки): оберните весь `.mcp.json` в `hardfence mcp-diet` (или `mcp-compressor` / `defer_loading`), чтобы `8` диагностических инструментов PostgreSQL амортизировались внутри `387`-токенового микроядра.

---

## Часто задаваемые вопросы (FAQ)

### 1. Стоит ли сворачивать `crystaldba/postgres-mcp` через `mcp-diet`, если он весит всего 1 286 токенов?
В одиночку сворачивание `1 286 → 387` токенов экономит `69,9%` (`899` токенов за ход), что скромно на фоне серверов на десятки тысяч токенов. На практике инженеры редко запускают PostgreSQL в изоляции: включение `postgres-mcp` в общий `.mcp.json` через `hardfence mcp-diet` позволяет ему делить единое `387`-токеновое микроядро с Redis, MongoDB, Supabase или dev-инструментами практически с нулевой маржинальной ценой на уровне 1.

### 2. Почему `explain_query` (351 токен) тяжелее остальных инструментов PostgreSQL?
`explain_query` отводит `300` из своих `351` токена под `inputSchema`, подробно описывая массив `hypothetical_indexes` (`table`, `columns`, тип индекса `using`), необходимый расширению HypoPG в PostgreSQL, чтобы агенты моделировали эффект индексов до их реального создания.

### 3. Как `crystaldba/postgres-mcp` соотносится со старым `@modelcontextprotocol/server-postgres` от Anthropic?
Архивный `@modelcontextprotocol/server-postgres` выставлял единственный инструмент `query` (`42` сырых токена), вынуждая модель вручную писать запросы к `pg_catalog` и `EXPLAIN`. `crystaldba/postgres-mcp` обменивает `1 286` токенов на `8` структурированных DBA-инструментов (`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`), что повышает надежность диагностики при сохранении компактности.

### 4. Что на самом деле вызывает взрывы токенов в сессиях PostgreSQL MCP?
Результаты уровня 2 `tools/call`: неусеченные деревья выполнения `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`, широкие строки ORM-SQL из `pg_stat_statements` в `get_top_queries` и дампы `list_objects` / `get_object_details` на схемах с сотнями таблиц или столбцов.

---

## Связанные бенчмарки
- [Бенчмарк 50 MCP-серверов (сводная таблица)](../roundups/50-mcp-token-benchmark.md)
- [Бенчмарк MCP для баз данных, знаний и офиса](../roundups/data-office-mcp-token-benchmark.md)
- [Бенчмарк MySQL MCP](./mysql.md)
- [Бенчмарк SQLite MCP](./sqlite.md)
- [Бенчмарк Supabase MCP](./supabase.md)
