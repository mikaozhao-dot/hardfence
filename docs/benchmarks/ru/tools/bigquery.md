# Бенчмарк токенов BigQuery MCP (`googleapis/mcp-toolbox`): компактный Layer 1 на 1 964 токена и реальные затраты на `RECORD`/`STRUCT` в Layer 2

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [简体中文](../../zh-CN/tools/bigquery.md) | [Индекс RU](../index.md) | [Общий рейтинг 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор БД и офисных MCP](../roundups/data-office-mcp-token-benchmark.md)

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оценены объективно — с их реальными сильными сторонами, ограничениями и ссылками на GitHub, наряду с честными ограничениями самого `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и удаленного HTTP/OAuth-прокси, жесткое усечение ответов свыше `16KB`). Все локальные замеры можно воспроизвести офлайн через CLI (`uvx hardfence mcp-audit`).

Официальный набор инструментов Google Cloud [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (предустановленная конфигурация `bigquery.yaml`) отличается крайне дисциплинированным проектированием схем первого уровня (Layer 1). На **9 аналитических и каталожных инструментов** суммарный исходный след `tools/list` составляет всего **1 964 токена за ход**, при этом все блоки `description` верхнего уровня занимают лишь **144 токена** на весь сервер. Свёртывание BigQuery через `hardfence mcp-diet` снижает накладные расходы первого хода на **80,3%** (`1 964 → 387` токенов/ход, экономит `1 577` токенов/ход).

Однако любой инженер, подключавший ИИ-агента к промышленному хранилищу Google BigQuery, знает: `1 964` токена первого уровня редко становятся главным источником расходов. **В BigQuery MCP бюджет контекста сжигает второй уровень (Layer 2 — ответы `tools/call`)**: один вызов `get_table_info` для широкой таблицы событий со вложенными полями `RECORD`/`STRUCT` или нелимитированная выгрузка из `list_table_ids` / `execute_sql` легко добавляют в **10–50 раз** больше токенов, чем весь каталог Layer 1 целиком.

---

## Сводка бенчмарка и источник данных

| Метрика | Значение | Примечание |
| :--- | :--- | :--- |
| **Целевой сервер** | `BigQuery MCP (googleapis/mcp-toolbox)` | Предустановленный набор BigQuery (`internal/prebuiltconfigs/tools/bigquery.yaml` и `internal/tools/bigquery/*/*.go`) |
| **Источник данных** | **Извлечение схемы из публичного репозитория** | Извлечено из [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`commit a06773c5df4df550eec0bc52e43f3d336a70c5b5`) |
| **Экспонировано инструментов** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **Исходный след `tools/list`** | **1 964 токена/ход** | `144` токена в `description` + `1 660` токенов в `inputSchema` (в среднем `218` токенов на инструмент) |
| **После `minify_tool_schema()`** | **1 529 токенов/ход** | Снижение на `-22,1%` (`1 964 → 1 529` через `minify_tool_schema()`: описания уже минимальны) |
| **Свёрнутый след (`hardfence mcp-diet`)** | **387 токенов/ход** | **Снижение на 80,3%** (фиксированное микроядро `mcp_discover` + `mcp_invoke`) |
| **Классификация раздувания** | `Compact` | Лаконичные схемы Layer 1; **доминирует Layer 2 (метаданные `RECORD`/`STRUCT` и строки SQL)** |

---

## Разбор Layer 1: компактные схемы BI и ML (1 964 токена)

В отличие от [Redis MCP](../tools/redis.md) (`57,2%` текстовой прозы) или [MongoDB MCP](../tools/mongodb.md) (`34 827` токенов сложных синтаксических деревьев), `googleapis/mcp-toolbox` ограничивает описания `144` токенами на все 9 инструментов и концентрирует `84,5%` (`1 660` токенов) в типизированных аналитических параметрах `inputSchema`:

| Инструмент | Исходные токены | После сжатия | Разбивка `description` / `inputSchema` | Структурный драйвер |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | `27` описание / `498` `inputSchema` | 6 многомерных параметров анализа вклада BigQuery ML (`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | `20` описание / `267` `inputSchema` | 8 параметров фильтрации Dataplex и каталога (`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize` и др.) |
| `ask_data_insights` | **217** | 151 | `36` описание / `163` `inputSchema` | Диалоговый аналитический запрос и массив ссылок `table_references` |
| `forecast` | **202** | 202 | `12` описание / `174` `inputSchema` | Параметры прогнозирования временных рядов BigQuery ML (`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | `8` описание / `158` `inputSchema` | Фильтры `project`, `dataset`, `limit` и `prefix` |

Оставшиеся четыре инструмента — `list_dataset_ids` (`155` токенов), `get_table_info` (`127` токенов), `execute_sql` (`118` токенов) и `get_dataset_info` (`112` токенов) — предельно легки. При этом свёртывание `bigquery` через `hardfence mcp-diet` снижает нагрузку на **80,3%** (`1 964 → 387` токенов/ход), что сразу окупается, когда BigQuery делит `.mcp.json` с облачными, браузерными или другими серверами баз данных (для сравнения: базовый стенд рабочей станции из 5 серверов со `193` инструментами сжимается с `99 331 → 387` токенов/ход, **-99,6%**).

---

## Разбор Layer 2: почему расходы BigQuery MCP взрываются во время выполнения

В аналитических хранилищах BigQuery главный удар по бюджету наносит **Layer 2 (ответы `tools/call`)**:

1. **Вложенные схемы таблиц `RECORD` / `STRUCT` (`get_table_info`):** промышленные таблицы BigQuery (экспорт событий GA4, биллинг, телеметрия) часто содержат **100–400+ колонок со вложенными подполями `RECORD` (`REPEATED` / `STRUCT`)**. Вызов `get_table_info` возвращает полное JSON-дерево схемы — имена колонок, вложенные поля, описания, режимы и метаданные партиционирования, легко потребляя `15KB–80KB` на одну таблицу.
2. **Датасеты с тысячами таблиц (`list_table_ids` / `search_catalog`):** запуск `list_table_ids` без жесткого `limit` и `prefix` (особенно на шардированных таблицах `events_YYYYMMDD`) или `search_catalog` без малого `pageSize` забивает контекст тысячами идентификаторов таблиц.
3. **Широкие аналитические выборки (`execute_sql`):** запуск `execute_sql` без предварительного `dry_run: true` или выгрузка широких агрегаций без `LIMIT` создают двойной риск — вздутие контекста в токенах и перерасход байтов сканирования в самом BigQuery.

### Практический чек-лист оптимизации BigQuery
- **Сначала всегда передавайте `execute_sql(..., dry_run=true)`:** BigQuery MCP явно поддерживает булев флаг `dry_run` в `execute_sql`. Проверяйте синтаксис SQL и объем сканируемых байтов до реального выполнения.
- **Запрашивайте `INFORMATION_SCHEMA.COLUMNS` с `SELECT column_name, data_type` вместо слепого `get_table_info` на широких таблицах:** фильтруйте по префиксу или верхнеуровневым полям, если нужны лишь отдельные вложенные атрибуты.
- **Всегда передавайте `prefix` + `limit` в `list_table_ids` и `pageSize` в `search_catalog`:** не позволяйте ежедневным шардам `events_2026*` переполнить второй ход.
- **Защитите Layer 2:** используйте порог усечения `>16KB` в `hardfence mcp-diet` как предохранитель, а при регулярной выгрузке табличных выборок до 50KB без потери полей добавляйте **Terse** (`__terse_table__`).

---

## Сравнение 6 решений для сокращения расхода токенов MCP

| Инструмент | Основная цель | Поддержка клиентов | Измеренная / заявленная экономия | Среда запуска и настройка | Главная сильная сторона |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: схемы | Только Claude API и Claude Code | ~85% экономии на старте для больших каталогов | Встроен (`defer_loading: true`), 0 лишних процессов | Нулевая настройка прокси для чистого Claude-стека |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: схемы | Любой MCP-клиент | 70%–97% на старте (`--shrinkfit` >20 тыс. символов) | Ядро на Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Отлично подходит при запуске `mcp-toolbox` через Streamable HTTP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: схемы + безопасность | Любой MCP-клиент | Высокое снижение на старте через BM25 | Скомпилированный Go-демон + Web UI | Поддержка удаленного HTTP/SSE и карантин TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: изоляция серверов | Любой MCP-клиент | Зависит от разбиения workspace | Node.js + Docker Compose + БД + Web GUI | Изоляция инструментов `"BI / Warehouse"` в отдельное пространство |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: ответы инструментов | Любой `stdio` MCP-клиент | 59,1% на GitHub JSON; **40%–80%+ на табличных строках** | Прозрачный `stdio`-прокси на Python (`terse-mcp`) | **Максимальный ROI на Layer 2 для JSON из `execute_sql` и `get_table_info`** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(автор)* | Layer 1 + лимит `>16KB` + аудит | Любой `stdio` MCP-клиент | **80,3%** на BigQuery (`1 964 → 387`); **99,6%** на 5-серверном стеке (`99 331 → 387`) | Чистая stdlib Python `3.11+`, 0 внешних зависимостей, 0 сетевых вызовов | BM25-свертывание без зависимостей + лимит `16KB` + `token-autopsy` |

### Честные архитектурные компромиссы
- **Anthropic `defer_loading` / Tool Search** откладывает загрузку ML/BI-инструментов BigQuery внутри Claude Code без локального прокси, но привязан только к экосистеме Anthropic и не сжимает широкие ответы `execute_sql` или `get_table_info`.
- **Atlassian `mcp-compressor`** особенно привлекателен, если `googleapis/mcp-toolbox` развернут как удаленный сервис Streamable HTTP / OAuth (`--shrinkfit` также подрезает ответы свыше `20 000` символов), однако требует скомпилированных бинарных привязок Rust/PyO3 и не дает офлайн-форензики биллинга сессий.
- **`mcpproxy-go`** работает и с локальным `stdio`, и с удаленным HTTP/SSE `mcp-toolbox`, обеспечивая BM25-поиск и карантин TPA, но требует сопровождения постоянного фонового Go-демона.
- **MetaMCP** удобно отделяет BigQuery от рабочих пространств разработки через Docker + Web GUI, но внутри активного рабочего пространства не сворачивает схемы и не сжимает SQL-ответы Layer 2.
- **Terse** (`terse-mcp`) бьет точно в главную боль BigQuery — **Layer 2**, без потерь упаковывая повторяющиеся аналитические строки `execute_sql` и массивы схем `get_table_info` в `__terse_table__`, хотя и оставляет Layer 1 нетронутым без связки со свертывающим прокси.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** сворачивает `bigquery` вместе с локальными `stdio`-серверами до `387` токенов/ход (`80,3%` снижения) и ставит жесткий потолок усечения `>16KB`. **Честные компромиссы:** на сегодня `hardfence` поддерживает только транспорт `stdio` (без Web UI и без удаленного Streamable HTTP/OAuth-прокси для облачных инстансов `mcp-toolbox`), требует Python `3.11+` и усекает ответы `>16KB` с подсказками пагинации вместо структурной сериализации без потерь в стиле Terse.

---

## Самоаудит за 60 секунд и сценарии настройки

```bash
# 1. Офлайн-оценка веса Layer 1 BigQuery и соседних MCP (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Проверка за 7 дней, сжигают ли бюджет ответы execute_sql и get_table_info
uvx hardfence autopsy --days 7
```

- **Если `mcp-toolbox` запущен локально через `stdio`:** оберните BigQuery в `hardfence mcp-diet` (`1 964 → 387` токенов/ход, снижение `80,3%`) ради свертывания Layer 1 и ограничителя `>16KB`, а при частой выгрузке табличных строк добавьте **Terse**.
- **Если вы подключаетесь к удаленному endpoint Streamable HTTP `mcp-toolbox`:** выберите **Atlassian `mcp-compressor`** или **`mcpproxy-go`**, поскольку `hardfence` сейчас работает только по `stdio`.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему BigQuery MCP получил тег `Compact` при 1 964 токенах, если счета на хранилищах данных обычно огромны?
Потому что `bigquery.yaml` из `googleapis/mcp-toolbox` укладывает все описания `description` всего в `144` токена на `9` инструментов (`1 964` исходных токена суммарно). Основной расход токенов в BigQuery происходит на **Layer 2 (`tools/call`)**, когда `get_table_info` выгружает вложенные колонки `RECORD`/`STRUCT` или `execute_sql` возвращает широкие аналитические таблицы.

### 2. Какая единственная SQL-привычка сильнее всего экономит токены в BigQuery MCP?
Передавайте `dry_run: true` в `execute_sql` перед разведочными запросами, избегайте `SELECT *` на широких таблицах `RECORD` и опрашивайте `INFORMATION_SCHEMA.COLUMNS` с узким фильтром `WHERE table_name = ...` вместо выгрузки 400-колоночных деревьев `get_table_info`.

### 3. Работает ли `mcp-diet`, если `googleapis/mcp-toolbox` запущен удаленно по Streamable HTTP?
Нет — `hardfence mcp-diet` пока поддерживает только транспорт `stdio`. Если ваш инстанс `mcp-toolbox` работает удаленно по Streamable HTTP или OAuth, используйте **Atlassian `mcp-compressor`** или **`mcpproxy-go`**, либо запускайте `mcp-toolbox --stdio` локально за `mcp-diet`.

### 4. Стоит ли комбинировать свертывание Layer 1 с `Terse` для аналитики в BigQuery?
Да, если вы регулярно запрашиваете по `20–100+` однотипных строк из `execute_sql`. Связка **Terse** (`__terse_table__`) на Layer 2 и свертывающего прокси на Layer 1 (`mcp-diet` / `mcp-compressor`) решает обе проблемы: и схему на `1 964` токена, и повторяющиеся ключи строк в отчетах.

---

## Связанные бенчмарки
- [Общий рейтинг 50 MCP-инструментов (сводная таблица)](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для баз данных, знаний и офисных задач](../roundups/data-office-mcp-token-benchmark.md)
- [Бенчмарк PostgreSQL MCP](../tools/postgresql.md)
- [Бенчмарк MySQL MCP](../tools/mysql.md)
- [Бенчмарк MongoDB MCP](../tools/mongodb.md)
- [Индекс RU](../index.md)
