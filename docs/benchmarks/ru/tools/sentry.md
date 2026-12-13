[English](../../en/tools/sentry.md) | [简体中文](../../zh-CN/tools/sentry.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк стоимости токенов Sentry MCP: почему 79 инструментов сжигают 90 743 токена за ход (и 51,1 % из них — `outputSchema`)

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории, а все локальные замеры можно воспроизвести офлайн с помощью `uvx hardfence mcp-audit`.

Подключение Sentry к Claude Code, Cursor, Codex CLI или Antigravity позволяет агенту напрямую вытягивать продакшен-стектрейсы, спаны трассировки, правила алертов и подсказки Seer AI прямо рядом с вашим репозиторием. Однако живой локальный `stdio`-замер [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) выявляет один из самых резких перекосов во всей матрице из 50 инструментов: **`79` инструментов потребляют `90 743` токена на каждом ходу (в среднем `1 149` токенов на инструмент)**.

Это означает, что **один только сервер Sentry MCP расходует почти столько же токенов, сколько вся эталонная рабочая станция из пяти серверов** (`193` инструмента = `99 331` ток./ход для `davinci-resolve`, `libtv`, `chrome-devtools`, `editroom` и `gbrain`), и превосходит `comfy-mcp` (`39` инструментов ≈ `19 341` ток./ход) в **`4,69` раза**. Ещё поразительнее то, что **больше половины от `90 743` токенов Sentry (`46 344` токена, или `51,1 %`) приходится на определения `outputSchema`**, прикреплённые к 72 из 79 инструментов — включая один инструмент `get_issue_details`, чья `outputSchema` в одиночку весит **`4 837` токенов**.

---

## Источник данных и сводка бенчмарка

- **Источник данных:** **Локальный замер на рабочей станции** (`local_measured`)
- **Основание замера (`evidence_ref`):** `Local stdio probe (mcp_probe.probe_server): npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **Детерминированная формула подсчёта токенов:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` для компактного UTF-8 JSON (единая методика для всех 50 инструментов матрицы)
- **Примечание о лимитах клиентов:** При `79` инструментах `@sentry/mcp-server` сразу превышает **лимит Cursor в `40` инструментов (`1,98x`)** ещё до подключения серверов Git, файловой системы или браузера.

| Метрика | Значение | Инженерное влияние |
| :--- | ---: | :--- |
| **Экспонируемые инструменты (`tool_count`)** | **79** | Почти в `2` раза выше потолка Cursor в `40` инструментов сам по себе |
| **Исходный вес схем (`raw_tokens`)** | **90 743** ток./ход | `292 632` байт компактного JSON (`~45 %` окна на 200k токенов) уже на 1-м ходу |
| **Средний вес (`avg_tokens_per_tool`)** | **1 149** ток./инструмент | Выше плотности на инструмент у `davinci-resolve` (`1 075` ток./инструмент) |
| **Вес после `minify_tool_schema()` (`minified_tokens`)** | **29 804** ток./ход | **-67,2 %** за счёт удаления `outputSchema` и метаданных через `minify_tool_schema()`, но `29,8k` всё ещё слишком много |
| **Вес микроядра прокси (`folded_tokens`)** | **387** ток./ход | Микроядро `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Итоговое снижение на 1-м ходу (`reduction_pct`)** | **-99,6 %** | `90 743 -> 387` токенов за ход |
| **Теги диагностики раздувания (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `46 344` токена (`51,1 %`) приходятся на `outputSchema` у 72 из 79 инструментов |

В сравнении с эталонной 5-серверной рабочей станцией (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 инструмента, 99 331 ток./ход → 387 после сворачивания, `-99,6 %`**) один Sentry (`90 743` токенов) достигает **91,4 % от всего пятисерверного бюджета**.

---

## Почему Sentry MCP сжигает 90 743 токена за ход: взрыв `outputSchema` и дампы на Layer 2

### Layer 1: `outputSchema` (`51,1 %`) + параметры правил и мониторов глубины 6

Разложение `90 743` исходных токенов `@sentry/mcp-server` по ключам JSON верхнего уровня вскрывает точную причину перерасхода:

- **`outputSchema`: `46 344` токена (`51,1 %`)** у **72 из 79 инструментов** — исчерпывающие JSON Schema-зеркала ответных объектов Sentry API (`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests` и др.).
- **`inputSchema`: `34 148` токенов (`37,6 %`)** на `79` инструментов — в основном из-за схем правил алертинга, мониторов метрик и поиска трассировок глубиной 5–6 уровней.
- **`description`: `5 648` токенов (`6,2 %`)** (`~71` токен на инструмент).
- **`annotations`: `1 710` токенов (`1,9 %`)**, **`title`: `422` токена**, **`name`: `408` токенов** и **`_meta`: `62` токена** (на 2 инструментах).

Поскольку `minify_tool_schema()` удаляет `outputSchema`, `annotations`, `title`, `_meta` и служебное поле `$schema`, сохраняя `100 %` контрактов `inputSchema`, минификация урезает Sentry на **-67,2 %** (`90 743 -> 29 804` токена). Но даже **`29 804` токена на `79` инструментах продолжают сжигать ~15 % окна на 200k на каждом ходу** и по-прежнему нарушают лимит Cursor в 40 инструментов. Лишь ленивое BM25-сворачивание (`hardfence mcp-diet` → `387` токенов за ход, `-99,6 %`) одновременно убирает и массу `outputSchema`, и каталог `inputSchema` на `29,8k`.

#### Топ-5+ самых тяжелых инструментов в `@sentry/mcp-server`

| Место | Инструмент | Исходные токены | После `minify_tool_schema()` | Основной источник раздувания |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5 295** | **308** | **Одна только `outputSchema` весит `4 837` токенов (`91,3 %`, `16 322` символов)** для 11 вложенных объектов (`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`), при `inputSchema` всего на `321` токен |
| 2 | `get_alert_rule` | **2 966** | **279** | `outputSchema` = `2 513` токенов против `inputSchema` = `333` токена |
| 3 | `get_issue_activity` | **2 304** | **257** | `outputSchema` = `1 957` токенов против `inputSchema` = `258` токенов |
| 4 | `get_agent_conversation_details` | **2 209** | **332** | `outputSchema` = `1 705` токенов против `inputSchema` = `345` токенов |
| 5 | `update_alert_rule` | **2 207** | **1 033** | **Двойное раздувание**: `inputSchema` глубины 6 (`1 241` токен: `triggers`, `actionFilters`, `addProjectSlugs` и др.) **плюс** `outputSchema` (`786` токенов) |

Сразу за первой пятёркой идут ещё пять инструментов весом около `2 000` токенов каждый: `get_replay_details` (`2 084` исходных / `451` минифицированных), `search_traces` (`2 058` / `694`, глубина 5), `create_alert_rule` (`2 003` / `809`, глубина 6), `update_metric_monitor` (`1 977` / `954`, глубина 6) и `create_metric_monitor` (`1 956` / `923`, глубина 6). В обычном цикле отладки пауза в 6 минут на локальное воспроизведение ошибки или прогон тестов сбрасывает 5-минутный TTL Prompt Cache — и следующий запрос снова оплачивает запись `90 743` токенов, если Layer 1 не свёрнут.

### Layer 2: дампы стектрейсов, breadcrumbs, трассировок и Replay JSON

Sentry не менее затратен и на **Layer 2 (ответы `tools/call`)**. Запрос реального инцидента через `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details` или `get_profile_details` возвращает глубоко вложенные кадры стека, фрагменты исходного кода, заголовки запросов, цепочки breadcrumbs и деревья Seer/спанов. Попав в историю сообщений, эти многокилобайтные JSON-дампы переигрываются на каждом последующем ходу правки кода вплоть до сжатия контекста.

---

## Объективное сравнение 6 решений для сокращения токенов MCP на примере Sentry MCP

| Решение | Основная цель | Лицензия и ссылка | Среда и транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: схемы | Проприетарная ([документация Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API и Claude Code (`0` локальных прокси); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязано к Anthropic API и Claude Code (не решает лимит 40 в Cursor или Codex CLI); не сжимает стектрейсы Layer 2 |
| **Atlassian Labs `mcp-compressor`** | Layer 1: схемы | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Ядро на Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Фасад `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Зависит от скомпилированных нативных модулей Rust/PyO3/napi-rs; нет офлайн-аудита сессий и разбора срывов кэша |
| **`mcpproxy-go`** | Layer 1: схемы + безопасность | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Скомпилированный бинарный файл Go (+ Web UI / трей macOS); `stdio`, `streamable-http`, `sse` | Локальный BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + карантин TPA и SARIF | Высокое сокращение через BM25 (обходит лимит 40) | Постоянный демон и процедура карантина утяжеляют эксплуатацию; нет сжатия JSON Layer 2 без потерь |
| **MetaMCP** | Layer 1: изоляция | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + БД + Web GUI; `stdio`, `streamable-http`, `sse` | Изоляция Namespaces/Workspaces с ручным переключением инструментов (например, скрытие CRUD алертов/мониторов) | Зависит от ручного деления | Нужны Docker/Node.js и БД; нет автоматического BM25-сворачивания внутри рабочего пространства; отмечены задержки сопровождения |
| **Terse** | Layer 2: ответы | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`), прозрачный `stdio`-прокси | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`, проверка round-trip) + дельты | **59,1 %** на ответах GitHub API; **40 %–80 %+** на подробном JSON | **Не сворачивает схемы Layer 1** — `90 743` токена Sentry (`46 344` в `outputSchema`) по-прежнему загружаются на старте без прокси Layer 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Чистая стандартная библиотека Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов); `stdio` | `mcp_discover` + `mcp_invoke` (`387` ток./ход) через `<0.2ms` BM25 + `minify_tool_schema()` + лимит `16KB` + `token-autopsy` | **99,6 %** на Sentry (`90 743 -> 387`); **99,6 %** на 5-серверной станции (`99 331 -> 387`) | **Только `stdio`** (не умеет проксировать удалённый HTTP/OAuth-эндпоинт `mcp.sentry.dev/mcp`); требует **Python >=3.11**; жёсткое усечение **`16KB` (`16 384 B`)** вместо сериализации без потерь |

### Удалённый Sentry HTTP/OAuth (`mcp.sentry.dev`) против локального `stdio` (`@sentry/mcp-server`)

Sentry предоставляет как локальный `stdio`-сервер (`npx -y @sentry/mcp-server --access-token=...`), так и удалённый размещённый HTTP/OAuth MCP-сервер (`https://mcp.sentry.dev/mcp`). Поскольку `hardfence mcp-diet` **на сегодняшний день работает только по `stdio`** и не поддерживает потоки Streamable HTTP или OAuth, командам на удалённом размещённом эндпоинте Sentry следует выбирать **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** или **Anthropic `defer_loading`** (если используется только Claude). Команды на локальном `stdio` `@sentry/mcp-server` получают сжатие Layer 1 на `-99,6 %` (`90 743 -> 387` токенов за ход) и автоматическое усечение гигантских дампов стектрейсов и breadcrumbs на `16KB` без внешних зависимостей — и при желании могут поставить **Terse** ниже по стеку для сжатия повторяющихся JSON-массивов трассировок и событий в пределах `16KB`–`50KB` без потерь.

---

## Самоаудит CLI за 60 секунд и матрица выбора

Проверьте, что именно формирует ваши счета в Sentry — раздутый `outputSchema` или дампы стектрейсов на Layer 2:

```bash
# 1. Офлайн-замер активных локальных stdio MCP-схем (0 сетевых запросов)
uvx hardfence mcp-audit

# 2. Разбор расходов сессий за последние 7 дней (префикс схем против повторов трассировок/стектрейсов)
uvx hardfence autopsy --days 7
```

**Практический план выбора для Sentry:**
1. **Используете локальный `stdio` (`npx -y @sentry/mcp-server`) в Cursor / Claude Code / Codex / Antigravity?** Оберните сервер в **`hardfence mcp-diet`** (`90 743 -> 387` ток./ход, `-99,6 %`), чтобы убрать все `46 344` токена `outputSchema`, обойти лимит Cursor в `40` инструментов и ограничить дампы трассировок порогом `16KB`.
2. **Подключаетесь к удалённому размещённому HTTP/OAuth MCP (`mcp.sentry.dev`)?** Используйте **Atlassian Labs `mcp-compressor`** или **`mcpproxy-go`** (либо `defer_loading: true` в Claude Code).
3. **Анализируете длинные многоспановые трассировки или списки событий, где усечение на `16KB` отрезает нужные кадры?** Поставьте **`Terse`** под прокси Layer 1 или используйте `mcp-compressor --shrinkfit` для восстанавливаемых ответов свыше 20 000 символов.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `@sentry/mcp-server` потребляет 90 743 токена на 79 инструментах (`1 149` в среднем на инструмент — почти как вся 5-серверная рабочая станция)?
В нашем живом `stdio`-замере **`46 344` токена (`51,1 %`) из `90 743`-токенного профиля Sentry приходятся на определения `outputSchema`**, присутствующие у `72` из `79` инструментов. Например, один `get_issue_details` весит **`5 295` исходных токенов**, из которых **`4 837` токенов (`91,3 %`) занимает его `outputSchema`** для 11 вложенных возвращаемых объектов (`issue`, `event`, `seer`, `replays`, `suspectCommit` и др.) против всего `321` токена у `inputSchema`.

### 2. Почему `minify_tool_schema()` сокращает Sentry с `90 743` до `29 804` токенов (`-67,2 %`), но `29 804` всё равно слишком много?
`minify_tool_schema()` удаляет `outputSchema`, `annotations` (`1 710` токенов), `title` (`422` токена), `_meta` и избыточные метаданные, сохраняя `100 %` `inputSchema`. Это сразу убирает `60 939` токенов, но `29 804` токена параметров `inputSchema` глубины 5–6 на `79` инструментах (`update_alert_rule` — `1 033` минифицированных токенов, `update_metric_monitor` — `954`) всё ещё занимают ~15 % окна на 200k на каждом ходу и нарушают потолок Cursor в 40 инструментов. Сворачивание в `mcp_discover` + `mcp_invoke` (`387` токенов, `-99,6 %`) устраняет оба источника перегрузки на 1-м ходу.

### 3. Как остановить переполнение контекста Layer 2 стектрейсами, breadcrumbs, трассировками и replay-дампами Sentry?
Во-первых, избегайте неограниченных вызовов `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details` и `get_replay_details` без жёстких фильтров и лимитов. Во-вторых, оберните `stdio` Sentry в **`hardfence mcp-diet`** (жёсткий потолок `16KB` / `16 384 B` с подсказками по пагинации), используйте **`mcp-compressor --shrinkfit`** (восстанавливаемое усечение >20 000 символов) или добавьте **`Terse`** для сжатия повторяющихся JSON-массивов спанов и кадров на `40 %–80 %+` без потерь.

### 4. Когда для Sentry MCP выбрать `mcp-compressor` / `mcpproxy-go`, а когда `hardfence mcp-diet`?
Выбирайте **`hardfence mcp-diet`**, если запускаете `@sentry/mcp-server` локально по `stdio` на Python `>=3.11` и хотите ноль внешних зависимостей, фиксированное сворачивание до `387` токенов (`-99,6 %`) и офлайн-диагностику расходов через `token-autopsy`. Выбирайте **`mcp-compressor`** или **`mcpproxy-go`**, если подключаетесь к удалённому размещённому HTTP/OAuth-эндпоинту Sentry (`mcp.sentry.dev`), поскольку `hardfence` сейчас поддерживает только `stdio`.

---

## Связанные бенчмарки и навигация
- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Смежные инструменты:** [GitHub MCP (`48 589` ток.)](../tools/github.md) · [Cloudflare MCP (`55 112` ток.)](../tools/cloudflare.md) · [Linear MCP (`77 477` ток.)](../tools/linear.md)
