# Бенчмарк токенов HubSpot MCP (`@hubspot/mcp-server`): аудит 11 753 токенов/ход и риск непагинированного чтения

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [简体中文](../../zh-CN/tools/hubspot.md) | [Индекс RU](../index.md) | [Общий рейтинг 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор БД и офисных MCP](../roundups/data-office-mcp-token-benchmark.md)

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Каждая альтернатива ниже оценена объективно — с реальными сильными сторонами, компромиссами и ссылками на GitHub, а все локальные замеры можно воспроизвести офлайн через CLI (`uvx hardfence mcp-audit`).

Официальный сервер `@hubspot/mcp-server` от HubSpot позволяет ИИ-агентам в Claude Code, Cursor, Codex CLI или Antigravity запрашивать объекты CRM, пакетно создавать записи и связи, редактировать кастомные свойства CRM, логировать взаимодействия и проверять рабочие процессы напрямую по локальному `stdio`.

Зондирование живого сервера выявляет **21 инструмент, потребляющий 11 753 исходных токена за ход** (в среднем **560 токенов на инструмент**). Этот след складывается из характерного сочетания структурированных emoji-блоков промпт-инжиниринга в описаниях инструментов, пакетных схем связей **глубиной 13**, дублированных перечислений типов свойств и — что наиболее опасно на уровне Layer 2 — **8 из 12 инструментов чтения поставляются вообще без параметров пагинации `limit` или `page`**.

---

## Источник данных и ключевые метрики

| Метрика | Значение | Примечание |
| :--- | :--- | :--- |
| **Источник данных** | **Локальный замер на рабочей станции** | Прямой локальный `stdio`-зонд `tools/list` (`mcp_probe.probe_server`) |
| **Целевой сервер** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **Экспонировано инструментов** | **21** | Объекты, поиск, пакетные операции, связи, свойства, активности, рабочие процессы |
| **Исходный след схемы (ход 1)** | **11 753 токена/ход** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Средний вес инструмента** | **560 токенов/инструмент** | Обусловлен `inputSchema` (`58,0%`) и структурированными блоками описаний |
| **После `minify_tool_schema()`** | **5 037 токенов/ход** | `-57,1%` после удаления шаблонных промпт-блоков и `annotations` |
| **Свернутый след (`hardfence mcp-diet`)** | **387 токенов/ход** | **Снижение на 96,7%** (микроядро `mcp_discover` + `mcp_invoke`, экономит `11 366` токенов/ход) |
| **Классификация раздувания** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `inputSchema` = `6 816` токенов; макс. глубина `13`; `144` свойства; `10` перечислений (`57` значений) |

---

## Анатомия Layer 1: структурированные emoji-ограничители и CRM-деревья глубиной 13

Анализ ответа `tools/list` от `@hubspot/mcp-server` выделяет три конкретных паттерна раздувания Layer 1 на 21 инструменте (все 21 инструмент также прикрепляют `annotations` MCP и в сумме содержат 18 значений `default`):

1. **Блоки промпт-инжиниринга с emoji в описаниях (`3 576` токенов):** почти каждый инструмент встраивает многосекционные инструкции `🎯 Purpose`, `📋 Prerequisites` и `🛡️ Guardrails` (`Data Modification Warning...`) внутрь верхнего поля `description`, достигая **1 439 символов** у `hubspot-search-objects`, **1 073 символов** у `hubspot-create-property` и **1 043 символов** у `hubspot-create-engagement`.
2. **Пакетные деревья глубиной 13 и поисковые AST глубиной 10 (`6 816` токенов = 58,0% в `inputSchema`):** `hubspot-batch-create-objects` достигает **глубины JSON 13** по пути `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`. В то же время `hubspot-search-objects` (**1 252 исходных токена**) уходит на **глубину 10** для AST `filterGroups -> filters -> operator` (с **13-значным перечислением операторов**: `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN` и т. д.).
3. **Дублированные перечисления схем свойств:** `hubspot-create-property` (**1 180 исходных токенов**) и `hubspot-update-property` (**918 исходных токенов**) дублируют идентичные 6-значный `type` и 10-значный `fieldType` enum в определениях обоих инструментов.

### Топ-5 самых тяжелых инструментов в `@hubspot/mcp-server`

| Ранг | Инструмент | Исходные токены | После `minify_tool_schema()` | Основной драйвер схемы |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1 252** | 503 | Текст Purpose/Guardrails на 1 439 символов + `filterGroups` глубиной 10 (13 операторов) |
| 2 | `hubspot-create-property` | **1 180** | 624 | Описание на 1 073 символа + 6-значный `type` и 10-значный `fieldType` enum |
| 3 | `hubspot-update-property` | **918** | 544 | Дублирует DDL-перечисления `type` и `fieldType` для свойств |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | Вложенная схема пакетных связей + защитные инструкции |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | Дерево `inputs -> associations -> types -> associationCategory` **глубиной 13** |

Даже после того как минификация сжимает объем с `11 753` до `5 037` токенов (`-57,1%`), остаток в 5 037 токенов остается тяжелым рядом с серверами разработки и рабочего пространства. Свертывание через `hardfence mcp-diet` сжимает все 21 инструмент до **387 токенов/ход (-96,7%)**.

---

## Риски Layer 2: 8 из 12 инструментов чтения без пагинации (дампы свойств `>50KB`)

Риск **Layer 2 (`tools/call`)** у HubSpot MCP структурно серьезен, поскольку **8 из 12 его инструментов чтения не имеют ни параметров `limit`, ни `page`** в своей `inputSchema`:

1. **Неограниченные дампы схем и свойств (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`):** на любом зрелом портале HubSpot с сотнями кастомных свойств Contact/Deal/Company вызов `hubspot-list-properties` возвращает за один раз все определения свойств портала и массивы выпадающих опций (**легко превышая 50KB**), а `hubspot-get-workflow` выгружает целые многоветвевые деревья действий автоматизации.
2. **Массивы объектов CRM без проекции (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`):** вызов запросов объектов без явного минимального списка `properties` возвращает раздутые объекты CRM с метками времени, флагами `archived` и вложенными `associations`, которые переотправляются на каждом последующем ходу.

### Практические правила гигиены для HubSpot

- **Предпочитайте точечное чтение свойства:** вызывайте `hubspot-get-property` при проверке конкретного поля вместо выгрузки полного каталога портала через `hubspot-list-properties`.
- **Всегда передавайте `properties` + `limit` + `after`:** в `hubspot-search-objects` и `hubspot-list-objects` задавайте только нужные 3–5 имен `properties`, небольшой `limit` (например, `10`–`25`) и пагинацию через `after`.
- **Включите потолок ответа `16KB`:** защитите сессии от случайных взрывов `hubspot-list-properties` или `hubspot-get-workflow` с помощью порога усечения `16KB` в `mcp-diet`.

---

## Сравнение 6 решений для сокращения расхода токенов MCP

На нагруженных рабочих станциях (где базовый стек из 5 серверов на **193 инструмента = 99 331 токен/ход** сжимается до **387 токенов/ход**, `-99,6%`) или в стеках CRM и маркетинговых операций шесть реальных решений решают раздувание HubSpot под разными углами:

| Инструмент | Основная цель | Поддержка клиентов | Измеренная / заявленная экономия | Среда запуска и настройка | Главная сильная сторона |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: схемы | Только Anthropic API и Claude Code | ~85% экономии на старте | Встроен (`defer_loading: true`), 0 лишних прокси | Нулевые накладные расходы локального прокси внутри Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: схемы + опц. лимит | Claude Code, Cursor, Codex, Antigravity | 70%–97% экономии схем | Ядро Rust + CLI на Python / TS / Rust | Поддержка `stdio`, Streamable HTTP, OAuth и `--shrinkfit` (>20 тыс. символов) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: схемы + безопасность | Любой MCP-клиент | Высокая экономия через BM25 | Скомпилированный Go-демон + Web UI | Ленивый поиск BM25 + карантин Tool Poisoning Attack (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: изоляция серверов | Любой MCP-клиент | Зависит от разбиения workspace | Node.js + Docker + БД + Web GUI | Визуальная изоляция пространств (например, Growth/CRM vs Engineering) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: ответы инструментов | Любой `stdio` MCP-клиент | 40%–80%+ (59,1% на GitHub API JSON) | Прозрачный прокси Python `terse-mcp` | Сжатие без потерь `__terse_table__` для массивов записей и свойств CRM |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + лимит `16KB` + аудит | Любой `stdio` MCP-клиент | **96,7%** на HubSpot (11 753 → **387** токенов/ход) | Чистая stdlib Python 3.11+, 0 внешних зависимостей | BM25-свертывание за `<0.2ms`, потолок `16KB` от дампов свойств `>50KB`, офлайн-форензика |

### Разбор решений и честные компромиссы

1. **Anthropic Tool Search (`defer_loading`):** откладывает загрузку DDL свойств и инструментов рабочих процессов внутри Claude Code (~85% экономии на старте). *Компромисс:* привязан к Anthropic API / Claude Code; не работает в Cursor или Codex CLI и не ограничивает ответы `hubspot-list-properties` на 50KB.
2. **Atlassian Labs `mcp-compressor`:** убирает emoji-ограничители и перечисления HubSpot за `get_tool_schema` + `invoke_tool`, а его опция `--shrinkfit` (>20 000 символов) перехватывает неуправляемые дампы `hubspot-list-properties`. *Компромисс:* требует скомпилированных нативных пакетов и не содержит офлайн-форензики биллинга сессий.
3. **`mcpproxy-go`:** отличный вариант для команд, запускающих HubSpot рядом с серверами сообщества, которым нужны **карантин TPA** и локальный Go-демон. *Компромисс:* дополнительное управление демоном для индивидуальных разработчиков и отсутствие сжатия JSON Layer 2 без потерь.
4. **MetaMCP:** отделяет `"HubSpot RevOps"` от `"Code"` через пространства имен Web GUI. *Компромисс:* требует Docker/Node.js + базу данных и по-прежнему загружает все 11 753 токена HubSpot на старте внутри активного CRM workspace.
5. **Terse:** сжимает повторяющиеся массивы свойств CRM в HubSpot и наборы результатов `hubspot-search-objects` без потерь через `__terse_table__`. *Компромисс:* не снижает налог схемы первого хода в 11 753 токена, если не поставлен за свертывающим прокси Layer 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** сворачивает все 21 инструмент HubSpot с **11 753 → 387 токенов/ход (-96,7%)**, останавливает непагинированные дампы `>50KB` от `hubspot-list-properties` или `hubspot-get-workflow` порогом `16KB` (`16 384` байта) и отслеживает историческое раздувание при переотправке через `token-autopsy`. *Честные компромиссы:* сегодня работает только по `stdio` (без Web UI и без прокси для удаленного Streamable HTTP или OAuth), требует **Python 3.11+** и применяет жесткое усечение `>16KB` вместо кодирования без потерь в стиле Terse.

---

## Самоаудит за 60 секунд и план снижения нагрузки HubSpot

```bash
# 1. Измерьте стоимость схем HubSpot + соседних MCP офлайн
uvx hardfence mcp-audit

# 2. Проверьте последние 7 дней на дампы списков свойств или срывы prompt cache
uvx hardfence autopsy --days 7
```

- **Уберите стартовый налог в 11 753 токена:** оберните `@hubspot/mcp-server` в **`hardfence mcp-diet`** (или **`mcp-compressor`** / **`defer_loading`**), чтобы DDL-схемы свойств и пакетные связи загружались только по мере необходимости.
- **Остановите непагинированные взрывы Layer 2:** используйте `hubspot-get-property` вместо `hubspot-list-properties`, задавайте проекцию `properties` + `limit` в вызовах поиска/списков и добавьте **Terse** под `mcp-diet`, если обрабатываете крупные выгрузки CRM.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `@hubspot/mcp-server` достигает 11 753 токенов всего на 21 инструменте?
Складываются два фактора: структурированный emoji-промптинг (`🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`) добавляет `3 576` токенов текста, а `inputSchema` (`6 816` токенов = 58,0%) включает вложенные пакетные объекты связей глубиной 13, поисковые `filterGroups` глубиной 10 и дублирующиеся перечисления `type`/`fieldType` в `hubspot-create-property` и `hubspot-update-property`.

### 2. Почему инструменты чтения HubSpot склонны к переполнению контекста на Layer 2?
Потому что **8 из 12 инструментов чтения** (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow` и др.) не содержат параметров `limit` или `page` в своей схеме. На зрелых порталах вызов `hubspot-list-properties` выгружает свыше 50KB JSON кастомных свойств за один ход.

### 3. Поддерживает ли `hubspot-search-objects` в HubSpot фильтрацию и пагинацию?
Да — `hubspot-search-objects` поддерживает `filterGroups`, `properties`, `limit` и `after`. Всегда передавайте узкий массив `properties` и небольшой `limit`, чтобы возвращаемые объекты CRM оставались компактными.

### 4. Что лучше использовать для HubSpot — `Terse` или `hardfence mcp-diet`?
Начните с `hardfence mcp-diet` (или `mcp-compressor` / `defer_loading`), чтобы срезать схемы первого хода на **96,7%** (`11 753 → 387` токенов) и ограничить непагинированное чтение на уровне `16KB`. Добавьте `Terse` ниже по цепочке, если ваш рабочий процесс регулярно забирает многострочные списки поиска CRM объемом `16KB`–`50KB` с сильным повторением ключей.

---

## Связанные бенчмарки

- [Главная страница бенчмарков](../index.md)
- [Сводная таблица бенчмарка 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для баз данных, знаний и офисных SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Смежные бенчмарки CRM и операций: [Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
