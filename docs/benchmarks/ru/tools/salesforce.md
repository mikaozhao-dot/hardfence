# Бенчмарк токенов Salesforce MCP (`@tsmztech/mcp-server-salesforce`): аудит 7 351 токена/ход и риски корпоративных SObject-ответов

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [简体中文](../../zh-CN/tools/salesforce.md) | [Индекс RU](../index.md) | [Общий рейтинг 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор БД и офисных MCP](../roundups/data-office-mcp-token-benchmark.md)

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Каждая альтернатива ниже оценена объективно — с реальными сильными сторонами, компромиссами и ссылками на репозитории, а все локальные замеры можно воспроизвести офлайн через CLI (`uvx hardfence mcp-audit`).

Подключение ИИ-агента к Salesforce через `@tsmztech/mcp-server-salesforce` позволяет RevOps-инженерам и разработчикам Apex просматривать кастомные объекты, выполнять запросы SOQL и SOSL, управлять полями и правами доступа, разворачивать триггеры и анализировать журналы отладки прямо из Claude Code, Cursor, Codex CLI или Antigravity.

При **15 инструментах и 7 351 исходном токене за ход** (в среднем **490 токенов на инструмент**) Salesforce MCP занимает средний уровень по весу схем Layer 1. Однако его схема сочетает встроенные руководства по JSON/SOQL с плотными DDL-перечислениями администрирования, а в реальных корпоративных средах Salesforce его ответы **Layer 2 (`tools/call`)** — в частности дампы `describe` на 300–800+ полей, неограниченный поиск SOSL и сырые журналы отладки Apex — способны исчерпать контекстное окно практически мгновенно.

---

## Источник данных и ключевые метрики

| Метрика | Значение | Примечание |
| :--- | :--- | :--- |
| **Источник данных** | **Локальный замер на рабочей станции** | Прямой локальный `stdio`-зонд `tools/list` (`mcp_probe.probe_server`) |
| **Целевой сервер** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **Экспонировано инструментов** | **15** | Метаданные SObject, SOQL/SOSL, DML, классы/триггеры Apex, логи отладки |
| **Исходный след схемы (ход 1)** | **7 351 токен/ход** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Средний вес инструмента** | **490 токенов/инструмент** | Почти поровну между верхним описанием (`48,9%`) и `inputSchema` |
| **После `minify_tool_schema()`** | **3 685 токенов/ход** | Снижение на `-49,9%` после удаления встроенных JSON-примеров и инструкций |
| **Свернутый след (`hardfence mcp-diet`)** | **387 токенов/ход** | **Снижение на 94,7%** (микроядро `mcp_discover` + `mcp_invoke`, экономит `6 964` токена/ход) |
| **Классификация раздувания** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Верхние описания = `3 593` токена; `15` перечислений (`72` значения); макс. глубина `7` |

---

## Анатомия Layer 1: встроенные руководства SOQL/SOSL и DDL-перечисления на 17 значений

Зондирование `@tsmztech/mcp-server-salesforce` выявляет двусоставный налог Layer 1 на 15 инструментах (всего 91 свойство, метаданные `annotations` присутствуют у 7 из 15 инструментов):

1. **Встроенные JSON-примеры и учебники по SOQL/SOSL (`3 593` токена = 48,9% от общего объема):** пять инструментов встраивают многоабзацные руководства и примеры JSON-нагрузки прямо в верхнеуровневое поле `description`: `salesforce_aggregate_query` (1 989 символов), `salesforce_manage_debug_logs` (1 471 символ с JSON-примерами), `salesforce_execute_anonymous` (1 263 символа), `salesforce_query_records` (1 121 символ) и `salesforce_search_all` (1 076 символов с примерами SOSL JSON).
2. **DDL-перечисления администратора и деревья SOSL глубиной 7 (`3 199` токенов в `inputSchema`):** `salesforce_manage_field` (**799 исходных / 673 минифицированных токена**) содержит 20 свойств, включая **17-значное перечисление `type` для полей Salesforce** (`Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail` и др.) и перечисление `deleteConstraint`, поэтому минификация сжимает его слабо (`-15,8%`). При этом `salesforce_search_all` достигает **глубины JSON 7** (`objects.items.properties.fields.items.type`) и несет 7-значный enum `withClauses.type`.

### Топ-5 самых тяжелых инструментов в `@tsmztech/mcp-server-salesforce`

| Ранг | Инструмент | Исходные токены | После `minify_tool_schema()` | Основной драйвер схемы |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | Руководство на 1 989 символов по `GROUP BY` / агрегациям SOQL и примеры |
| 2 | `salesforce_search_all` | **836** | 406 | Пример SOSL JSON на 1 076 символов + схема `objects`/`withClauses` глубиной 7 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 свойств + **17-значный** enum `type` DDL Salesforce + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | Описание на 1 471 символ с JSON-примерами для управления логами отладки |
| 5 | `salesforce_query_records` | **536** | 214 | Справочник SOQL на 1 121 символ и правила `fields`/`whereClause`/`orderBy` |

Минификация схемы (`minify_tool_schema()`) урезает объем с `7 351` до `3 685` токенов (`-49,9%`) за счет очистки встроенных руководств, а ленивое свертывание через `hardfence mcp-diet` сжимает весь каталог из 15 инструментов до **387 токенов/ход (-94,7%)**.

---

## Риски Layer 2: взрывы SObject на 800 полей, поиск SOSL без лимита и мегабайтные логи Apex

В промышленных CRM-инстансах ответы **Layer 2 (`tools/call`)** у Salesforce MCP легко затмевают схему объемом 7 351 токен:

1. **Лавина метаданных корпоративного `describe` (`salesforce_describe_object`, `salesforce_search_objects`):** зрелые объекты `Account`, `Opportunity` или `Contact` в Salesforce нередко содержат **300–800+ кастомных полей**. Вызов `salesforce_describe_object` выгружает весь словарь метаданных — включая массивы значений picklist, формулы и связи — в одном JSON-ответе на десятки килобайт.
2. **Отсутствие `limit` в `salesforce_search_all` и гигантские логи отладки Apex (`salesforce_manage_debug_logs`):** проверка зондированной схемы подтверждает, что у **`salesforce_search_all` нет параметра верхнего уровня `limit`**, а вызов `salesforce_manage_debug_logs` с флагом `includeBody=true` возвращает многомегабайтные трассировки выполнения Apex прямо в контекст модели.
3. **Массивы записей SOQL без проекции полей (`salesforce_query_records`):** выборка широкого списка `fields` по сотням записей CRM добавляет повторяющиеся вложенные атрибуты JSON, которые переотправляются на каждом следующем ходу.

### Практические правила гигиены для Salesforce MCP

- **Агрегируйте до выборки списков:** сначала запускайте `salesforce_aggregate_query` (`COUNT()`, `SUM()`, сгруппированные сводки), а затем вызывайте `salesforce_query_records` со строгой проекцией `fields` и малым `limit`.
- **Оставляйте `includeBody=false` на первом шаге:** получите список ID логов через `salesforce_manage_debug_logs` с `includeBody=false`, затем запрашивайте только нужный `logId` под защитой порога усечения `16KB`.
- **Ограничивайте `salesforce_describe_object`:** учитывайте огромный объем ответов по `Account`/`Opportunity` и опирайтесь на потолок ответов `16KB` (или структурную сериализацию `Terse` для повторяющихся списков SOQL).

---

## Сравнение 6 решений для сокращения расхода токенов MCP

В многосерверном инженерном стеке (где 5 резидентных серверов на **193 инструмента = 99 331 токен/ход** сжимаются до **387 токенов/ход**, `-99,6%`) или в связке CRM и серверов разработки шесть реальных инструментов дают разные компромиссы:

| Инструмент | Основная цель | Поддержка клиентов | Измеренная / заявленная экономия | Среда запуска и настройка | Главная сильная сторона |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: схемы | Только Anthropic API и Claude Code | ~85% экономии на старте | Встроен (`defer_loading: true`), 0 лишних прокси | Нативная ленивая загрузка без прокси внутри Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: схемы + опц. лимит | Claude Code, Cursor, Codex, Antigravity | 70%–97% экономии схем | Ядро Rust + CLI на Python / TS / Rust | Поддержка `stdio`, Streamable HTTP, OAuth и `--shrinkfit` (>20 тыс. символов) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: схемы + безопасность | Любой MCP-клиент | Высокая экономия через BM25 | Скомпилированный Go-демон + Web UI | Обнаружение BM25 + карантин Tool Poisoning Attack (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: изоляция серверов | Любой MCP-клиент | Зависит от разбиения workspace | Node.js + Docker + БД + Web GUI | Визуальное разделение рабочих пространств CRM Admin и Coding |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: ответы инструментов | Любой `stdio` MCP-клиент | 40%–80%+ (59,1% на GitHub API JSON) | Прозрачный прокси Python `terse-mcp` | Дедупликация без потерь `__terse_table__` для записей SOQL и списков полей |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + лимит `16KB` + аудит | Любой `stdio` MCP-клиент | **94,7%** на Salesforce (7 351 → **387** токенов/ход) | Чистая stdlib Python 3.11+, 0 внешних зависимостей | BM25-свертывание за `<0.2ms`, потолок `16KB` для Apex-логов и `describe`, офлайн-форензика |

### Разбор решений и честные компромиссы

1. **Anthropic Tool Search (`defer_loading`):** откладывает загрузку тяжелых DDL/Apex-инструментов (`salesforce_manage_field`, `salesforce_write_apex`) до момента запроса в Claude Code (~85% экономии на старте). *Компромисс:* привязан к Claude/Anthropic API и не сжимает дампы `describe` на 800 полей.
2. **Atlassian Labs `mcp-compressor`:** аккуратно убирает встроенные руководства SOQL/SOSL и предлагает `--shrinkfit` (>20 000 символов) с восстанавливаемым сжатием при переполнении `salesforce_describe_object`. *Компромисс:* опирается на скомпилированные нативные бинарники и не имеет офлайн-форензики биллинга сессий.
3. **`mcpproxy-go`:** сильный выбор для корпоративных команд RevOps, совмещающих Salesforce с серверами сообщества, благодаря **карантину TPA** и проверкам SARIF. *Компромисс:* накладные расходы на сопровождение демона и отсутствие сжатия Layer 2 JSON для строк SOQL без потерь.
4. **MetaMCP:** разделяет `"Salesforce Ops"` и `"Frontend/Backend Dev"` через пространства имен Web GUI, чтобы не тащить 7 351 токен CRM при написании стороннего кода. *Компромисс:* требует Docker/Node.js + базу данных и **не** сворачивает схемы внутри активного workspace.
5. **Terse:** бьет прямо по повторениям **Layer 2** в Salesforce — сжимает сотни однотипных объектов полей в `salesforce_describe_object` или записей в `salesforce_query_records` через `__terse_table__` без потери ни одного имени поля. *Компромисс:* сам по себе не уменьшает налог схемы первого хода в 7 351 токен.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** сжимает 15 инструментов Salesforce с **7 351 → 387 токенов/ход (-94,7%)**, останавливает многомегабайтные логи отладки Apex с `includeBody=true` или дампы `describe` на 800 полей порогом `16KB` (`16 384` байта) и выявляет прошлые срывы кеша через `token-autopsy`. *Честные компромиссы:* сейчас работает только по `stdio` (нет Web UI и нет прокси для удаленного Streamable HTTP или OAuth), требует **Python 3.11+** и применяет жесткое усечение `>16KB` с подсказками пагинации вместо кодирования без потерь в стиле Terse.

---

## Самоаудит за 60 секунд и план действий для Salesforce

```bash
# 1. Измерьте стоимость схем Salesforce + соседних MCP офлайн (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Проверьте последние 7 дней на снежный ком ответов describe / логов Apex
uvx hardfence autopsy --days 7
```

- **Уберите DDL-схемы администратора с первого хода:** оберните `@tsmztech/mcp-server-salesforce` за **`hardfence mcp-diet`** (либо **`mcp-compressor`** / **`defer_loading`**), чтобы `salesforce_manage_field` (`799` токенов) и `salesforce_aggregate_query` (`899` токенов) загружались только по требованию.
- **Контролируйте корпоративные инстансы:** всегда сочетайте потолок `16KB` в `mcp-diet` с предварительным `salesforce_aggregate_query`, параметром `includeBody=false` для журналов отладки и **Terse** при тяжелых многострочных выгрузках SOQL.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `@tsmztech/mcp-server-salesforce` потребляет в среднем 490 токенов на инструмент при всего 15 инструментах?
Почти половина (`3 593` из `7 351` токена = `48,9%`) — это встроенные учебники по SOQL/SOSL и примеры JSON внутри описаний инструментов (один `salesforce_aggregate_query` занимает 1 989 символов), тогда как `inputSchema` (`3 199` токенов) содержит деревья поиска глубиной 7 и 17-значное перечисление `type` поля Salesforce в `salesforce_manage_field`.

### 2. Почему `salesforce_describe_object` так опасен в реальных инстансах Salesforce?
Промышленные объекты `Account`, `Opportunity` и `Contact` часто накапливают 300–800+ кастомных полей и длинные массивы списков выбора. Один неограниченный вызов `salesforce_describe_object` возвращает десятки килобайт JSON-метаданных, которые затем переотправляются на каждом следующем ходу.

### 3. Поддерживает ли `salesforce_search_all` пагинацию или параметр `limit`?
Нет — проверка его `inputSchema` показывает, что в `salesforce_search_all` отсутствует параметр верхнего уровня `limit`. Используйте `salesforce_query_records` (который поддерживает `limit` и явную проекцию `fields`), когда нужны ограниченные результаты, и держите включенным порог усечения `16KB`.

### 4. Стоит ли комбинировать `Terse` с `hardfence mcp-diet` для Salesforce?
Да, если ваш сценарий регулярно анализирует крупные массивы запросов SOQL (`salesforce_query_records`) или метаданные кастомных полей объемом `16KB`–`50KB`. `mcp-diet` срезает схемы первого хода на `94,7%` (`7 351 → 387` токенов), а `Terse` без потерь дедуплицирует повторяющиеся ключи CRM в ответах Layer 2.

---

## Связанные бенчмарки

- [Главная страница бенчмарков](../index.md)
- [Сводная таблица бенчмарка 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для баз данных, знаний и офисных SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Смежные бенчмарки CRM и операций: [HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
