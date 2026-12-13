[English](../../en/tools/jira.md) | [简体中文](../../zh-CN/tools/jira.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк стоимости токенов Jira MCP: 63 инструмента, 22 490 токенов за ход и раздувание метаданных FastMCP

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории, а все локальные замеры можно воспроизвести офлайн с помощью `uvx hardfence mcp-audit`.

Jira находится в центре корпоративного планирования спринтов, разбора инцидентов и контроля релизов — поэтому `sooperset/mcp-atlassian` стал одним из самых устанавливаемых MCP-серверов в инженерных командах. Однако локальный замер `mcp-atlassian` только с учётными данными Jira выявляет скрытый налог на 1-м ходу: **63 инструмента потребляют 22 490 входных токенов на каждом ходу** ещё до выполнения первого JQL-запроса. Это сразу пробивает потолок Cursor в `40` инструментов, а если добавить в тот же процесс ключи Confluence, сервер монтирует ещё `35` инструментов `confluence_*` (плюс `13 784` токена, выводя один процесс за `36 200` токенов за ход).

---

## Источник данных и сводка бенчмарка

- **Источник данных:** **Локальный замер на рабочей станции** (`local_measured`)
- **Основание замера (`evidence_ref`):** Local stdio probe (`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **Детерминированная формула подсчёта токенов:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Примечание о вариантах сервера:** Измерен `sooperset/mcp-atlassian` только с учётными данными **Jira** (`63` инструмента `jira_*`). Передача ключей Confluence в тот же процесс `mcp-atlassian` добавляет `35` инструментов `confluence_*` (`13 784` исходных токенов). Официальный удалённый Rovo MCP Server от Atlassian работает по удалённому Streamable HTTP с OAuth, а не через локальный `stdio`.

| Метрика | Значение | Примечания |
| :--- | ---: | :--- |
| **Экспонируемые инструменты (`tool_count`)** | **63** | Превышает лимит Cursor в 40 инструментов (`1,58x`), но ниже лимита OpenAI/VS Code в 128 |
| **Исходный вес схем (`raw_tokens`)** | **22 490** ток./ход | `112 762` байт исходного UTF-8 JSON на 1-м ходу |
| **Средний вес (`avg_tokens_per_tool`)** | **357** ток./инструмент | Раздут обёрточными метаданными FastMCP и многоабзацными докстрингами |
| **Вес после `minify_tool_schema()` (`minified_tokens`)** | **11 249** ток./ход | `-50,0 %` через `minify_tool_schema()`, но в каталоге всё ещё остаются 63 инструмента |
| **Вес микроядра прокси (`folded_tokens`)** | **387** ток./ход | Микроядро `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Итоговое снижение на 1-м ходу (`reduction_pct`)** | **-98,3 %** | `22 490 -> 387` токенов за ход |
| **Теги диагностики раздувания (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | `>4 500` токенов метаданных FastMCP + `3 004` токена описаний |

На фоне эталонного 5-серверного профиля рабочей станции (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 инструмента, 99 331 ток./ход → 387 после сворачивания, `-99,6 %`**) даже Jira-версия `mcp-atlassian` без Confluence (`22 490` токенов) превосходит целый локальный сервер `comfy-mcp` (`39` инструментов ≈ `19 341` ток./ход).

---

## Почему Jira MCP сжигает 22 490 токенов за ход: двухуровневый разбор затрат

### Layer 1: шаблонный код FastMCP, RST-докстринги и 16 групп инструментов

В отличие от `linear`, где раздувание почти целиком создаёт `outputSchema`, `sooperset/mcp-atlassian` распределяет свой вес в `22 490` токенов по трём отдельным механизмам:

1. **Метаданные фреймворка FastMCP (`>4 500` токенов на 63 инструментах):** поскольку `mcp-atlassian` построен на FastMCP, почти каждый инструмент несёт повторяющиеся служебные блоки:
   - `outputSchema` с `x-fastmcp-wrap-result: true` на **`61/63` инструментах (`2 196` токенов)**
   - `_meta.fastmcp.tags` на **`63/63` инструментах (`1 295` токенов)**
   - `annotations` (`readOnlyHint`, `destructiveHint` и др.) на **`63/63` инструментах (`1 006` токенов)**
   - строки `title` на **`63/63` инструментах**
2. **Подробные докстринги и встроенные справочники синтаксиса (`3 004` токена описаний):** описания инструментов работают как мини-руководства по Jira. `jira_update_proforma_form_answers` содержит reStructuredText/Markdown-докстринг длиной `1 854` символов с примером Python-нагрузки и блоком `⚠️ KNOWN LIMITATION - DATETIME fields`, расходуя `829` исходных токенов (`167` минифицированных — падение на `80 %` только за счёт урезания текста). `jira_update_issue` (`4 286` байт) включает примеры wiki-разметки (`{expand:Title}...{expand}`), `customfield_10014` и инструкции по `attachments_base64` на 12 параметрах.
3. **16 административных контуров `toolset:jira_*`:** каталог охватывает `jira_issues` (`10` инструментов), `jira_projects` (`10`), `jira_agile` (`8`), `jira_service_desk` (`6`), `jira_links` (`5`), `jira_forms` (`3`), `jira_watchers` (`3`), `jira_versions`, `jira_changelogs` и `jira_dev_info`. Даже если агент только читает и переводит статусы задач спринта, каждый ход подгружает схемы форм ProForma и очередей Jira Service Desk.

#### Топ-5 самых тяжелых инструментов в `sooperset/mcp-atlassian` (только Jira)

| Место | Инструмент | Исходные токены | После `minify_tool_schema()` | Основной источник стоимости |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1 210** | **497** | Схема на `4 286` байт с 12 параметрами (`fields`, `additional_fields`, `attachments`, wiki-разметка `{expand}`) + обёртка FastMCP |
| 2 | `jira_get_issue` | **1 030** | **482** | Докстринг на `501` символов + 10 параметров (`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | RST/Markdown-докстринг на `1 854` символов с фрагментом Python и предупреждением о полях даты (`-79,9 %` после минификации) |
| 4 | `jira_search` | **674** | **354** | Примеры синтаксиса JQL, опции `fields`/`expand`/`projects_filter` и FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | Многопольная схема создания задачи, инструкции по custom fields и метаданные FastMCP |

Рабочие процессы с ожиданием (запуск сборки, проверка статуса CI или ожидание PR-ревью дольше 5 минут) сбрасывают TTL Prompt Cache в Anthropic/OpenAI, превращая `22 490` токенов в повторяющиеся списания за запись кэша, а пользователи Cursor упираются в порог `40` инструментов сразу при старте.

### Layer 2: раздувание ответов `tools/call` через JQL, ADF и `*all`

Layer 2 срабатывает, как только агент вызывает `jira_search` или `jira_get_issue`. Передача `fields="*all"` (или пропуск фильтра `fields`) возвращает громоздкие JSON-документы Jira с деревьями Atlassian Document Format (ADF), отрендеренным HTML, полными объектами пользователей с аватарами и часовыми поясами, массивами переходов workflow, таймерами SLA и десятками ключей `customfield_*`. Вызов `jira_batch_get_changelogs` или нефильтрованная страница поиска JQL добавляют `10 000–50 000+` токенов повторяющегося JSON, который переигрывается на каждом следующем ходу.

---

## Объективное сравнение 6 решений для сокращения токенов MCP

Здесь есть примечательная ирония экосистемы: сама **Atlassian Labs** создала `mcp-compressor` именно для решения проблемы гигантских наборов инструментов вроде Jira и Confluence. Вот как выглядят все шесть реальных решений в прямом сравнении:

| Решение | Основная цель | Лицензия и ссылка | Среда и транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: схемы | Проприетарная ([документация Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Серверный Anthropic API / Claude Code (`0` локальных прокси); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязано к Anthropic API и Claude Code (нет Cursor, Codex CLI, Antigravity); не сжимает ответы Layer 2 |
| **Atlassian Labs `mcp-compressor`** | Layer 1: схемы | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Ядро на Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Фасад `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + опция `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Нативные зависимости Rust/PyO3/napi-rs; нет офлайн-аудита счетов не-MCP сессий и разбора срывов Prompt Cache |
| **`mcpproxy-go`** | Layer 1: схемы + безопасность | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Скомпилированный бинарный файл Go (+ Web UI / трей macOS); `stdio`, `streamable-http`, `sse` | Локальный BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + карантин атак отравления инструментов (TPA) и SARIF | Высокое сокращение BM25 (обходит лимит 40 Cursor) | Жизненный цикл демона и согласование карантина утяжеляют настройку; нет сжатия JSON Layer 2 без потерь |
| **MetaMCP** | Layer 1: изоляция | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + БД + Web GUI; `stdio`, `streamable-http`, `sse` | Изоляция серверов в Namespaces/Workspaces с ручным включением инструментов и переопределением метаданных | Зависит от ручной разбивки и переключателей | Требует Docker/Node.js и БД; нет BM25-сворачивания за ход внутри рабочего пространства; отмечены задержки сопровождения |
| **Terse** | Layer 2: ответы | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`), прозрачный `stdio`-прокси | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`, проверка round-trip) + межкадровые дельты | **59,1 %** на ответах GitHub API; **40 %–80 %+** на подробном JSON | **Не сворачивает схемы Layer 1** (все 63 инструмента Jira / `22 490` токенов загружаются на старте без прокси Layer 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Чистая стандартная библиотека Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов); `stdio` | `mcp_discover` + `mcp_invoke` (`387` ток./ход) через `<0.2ms` Okapi BM25 + `minify_tool_schema()` + лимит `16KB` + `token-autopsy` | **98,3 %** на Jira (`22 490 -> 387`); **99,6 %** на 5-серверной станции (`99 331 -> 387`) | **Только `stdio`** (не проксирует удалённый эндпоинт Atlassian Rovo HTTP/OAuth); требует **Python >=3.11**; жёсткое усечение **`16KB`** вместо сериализации Terse без потерь |

### Честное разграничение транспорта: локальный `mcp-atlassian` против удалённого Atlassian Rovo MCP

- Если вы запускаете **`sooperset/mcp-atlassian` локально по `stdio`** (`uvx mcp-atlassian`), **`hardfence mcp-diet`** сворачивает все 63 инструмента (или 98 инструментов с включённым Confluence) до `387` токенов за ход (`-98,3 %` для одного Jira) без внешних зависимостей и ограничивает бесконтрольные JQL-дампы порогом `16KB`.
- Если ваша организация стандартизирована на **официальном удалённом Rovo MCP от Atlassian (`Streamable HTTP` + `OAuth`)**, **`hardfence` сейчас не может встать перед ним**, так как `mcp-diet` работает строго по `stdio`. В такой архитектуре правильным выбором будут **Atlassian Labs `mcp-compressor`** (нативный HTTP/OAuth + `--shrinkfit`) или **`mcpproxy-go`**.

---

## Самоаудит CLI за 60 секунд и руководство по выбору

Выполните локальный аудит без сетевых вызовов, чтобы точно измерить ваш профиль `mcp-atlassian` (особенно если также переданы ключи Confluence или Bitbucket):

```bash
# 1. Офлайн-замер активных локальных stdio MCP-схем
uvx hardfence mcp-audit

# 2. Проверка логов сессий за 7 дней на срывы кэша схем и гигантские JQL-ответы
uvx hardfence autopsy --days 7
```

**Практический чек-лист по снижению расходов на Jira:**
1. **Сузьте Layer 1:** задайте `--enabled-tools` / `ENABLED_TOOLS` в `mcp-atlassian`, если не используете Service Desk или формы ProForma, либо оберните полный сервер в **`hardfence mcp-diet`**, **`mcp-compressor`** или **`mcpproxy-go`**, чтобы Cursor видел `2–5` инструментов вместо `63`.
2. **Ограничьте Layer 2 в промптах и вызовах:** пропишите агенту передачу явных `fields` (например, `summary,status,assignee,priority`) вместо `*all` в `jira_search` и `jira_get_issue`, а при выгрузке больших досок спринтов без потерь добавляйте **Terse**.
3. **Удалённый Rovo HTTP/OAuth:** применяйте **`Atlassian Labs mcp-compressor`** (с включённым `--shrinkfit`) или **`defer_loading: true`** (только для Claude).

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `sooperset/mcp-atlassian` потребляет 22 490 токенов, если для Jira нужно всего несколько операций с задачами?
Наш локальный замер охватил `63` инструмента `jira_*` в 16 группах `toolset:jira_*` (спринты Agile, очереди Service Desk, формы ProForma, наблюдатели, версии и история изменений). Более `4 500` токенов приходятся исключительно на обёрточные метаданные FastMCP (`outputSchema` с `x-fastmcp-wrap-result`, `_meta.fastmcp.tags`, `annotations` и `title` почти на каждом инструменте) наряду с `3 004` токенами многоабзацных докстрингов вроде RST-руководства на `1 854` символов у `jira_update_proforma_form_answers`.

### 2. Насколько вырастет `mcp-atlassian`, если дополнительно включить Confluence?
Показатель в `22 490` токенов (`63` инструмента) отражает конфигурацию только с учётными данными Jira. Добавление ключей Confluence в тот же процесс `mcp-atlassian` раскрывает ещё `35` инструментов `confluence_*` (`13 784` исходных токенов), доводя объединённый сервер до `98+` инструментов и `36 200+` токенов за ход до сворачивания.

### 3. Работает ли `hardfence` с официальным удалённым сервером Atlassian Rovo MCP?
Нет. Прокси `mcp-diet` в составе `hardfence` поддерживает только `stdio` и требует Python `>=3.11`, поэтому подходит для локального `uvx mcp-atlassian` (`stdio`), но не для удалённых эндпоинтов Streamable HTTP + OAuth. Для удалённого Rovo MCP используйте Atlassian Labs `mcp-compressor` или `mcpproxy-go`, которые нативно поддерживают Streamable HTTP и OAuth.

### 4. Почему один только `jira_update_issue` стоит 1 210 токенов?
`jira_update_issue` (`4 286` байт в исходном виде) объединяет 12 параметров (`issue_key`, `fields`, `additional_fields`, `attachments` и др.), встроенные инструкции по разметке Jira и синтаксису JSON-строк (`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`), а также метаданные FastMCP `outputSchema`/`_meta`/`annotations`. Минификация сокращает его на `58,9 %` (`1 210 -> 497`), а ленивое сворачивание через прокси полностью убирает его из контекста 1-го хода до момента реального редактирования задачи.

---

## Связанные бенчмарки и навигация
- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Смежные инструменты:** [Linear MCP (`77 477` ток.)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
