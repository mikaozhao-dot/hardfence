[English](../../en/tools/chrome-devtools.md) | [简体中文](../../zh-CN/tools/chrome-devtools.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов Chrome DevTools MCP: 33 инструмента, 9 165 токенов/ход и мультипликация в мультисерверных стеках

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse — оценены объективно с их реальной архитектурой, сильными сторонами и ограничениями, наряду с ограничениями самого `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` / `16 384 B`). Все цифры воспроизводятся офлайн через `uvx hardfence mcp-audit`.

> **Источник данных — Локальный замер на рабочей станции (`local_measured`):** Все метрики в этом бенчмарке получены через **Локальный замер на рабочей станции** по кешу MCP рабочей станции Antigravity (33 нормализованные схемы инструментов активного Chrome DevTools MCP) с расчётом по детерминированной формуле `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Исполнительное резюме и сводка замеров

В отрыве от окружения Chrome DevTools MCP выглядит обманчиво умеренным: **33 инструмента** расходуют **9 165 исходных токенов за ход** (в среднем **278 токенов на один инструмент**). Это заметно ниже тяжеловесов вроде [CUA Driver MCP](../tools/cua-driver.md) (`63` инструмента = `63 122` токена) или [Sentry MCP](../tools/sentry.md) (`79` инструментов = `90 743` токена), хотя примерно на `51,5 %` тяжелее [Playwright MCP](../tools/playwright.md) (`25` инструментов = `6 049` токенов).

Однако в реальной разработке и продюсировании `chrome-devtools` почти никогда не работает в одиночку. На нашем базовом стенде из 5 постоянных серверов он постоянно смонтирован рядом с четырьмя креативными и информационными серверами (`davinci-resolve`: `37` инструментов / `39 780` токенов; `libtv`: `70` инструментов / `38 413` токенов; `chrome-devtools`: `33` инструмента / `9 165` токенов; `editroom`: `44` инструмента / `8 502` токена; `gbrain`: `9` инструментов / `3 471` токен), что суммарно даёт **193 инструмента = 99 331 исходный токен за ход**. Свёртывание каталога через `hardfence mcp-diet` сжимает весь 5-серверный стек — как и сам `chrome-devtools` (`9 165` токенов) — до **387 токенов/ход** (`-99,6 %` по стеку из 5 серверов и **`-95,8 %`** для одного `chrome-devtools`).

| Метрика | Измеренное значение | Технический контекст |
|---|---:|---|
| **Источник данных** | **Локальный замер на рабочей станции** | Кеш MCP рабочей станции Antigravity (`33` нормализованные схемы) |
| **Экспонировано инструментов (`tools/list`)** | `33` | Интерактив, DOM/CSS, консоль, сеть, Lighthouse, снимки кучи и трассировки |
| **Исходный налог схемы (`raw_tokens`)** | `9 165` токенов/ход | `parameters` нормализованы в `inputSchema`; инъекция при каждом холодном старте |
| **Средний вес на один инструмент** | `278` токенов | Выше, чем у `playwright` (`242` токена на один инструмент) из-за схем CSS/эмуляции/logpoints |
| **После сжатия схемы (`minify_tool_schema()`)** | `6 073` токена | С исходных `9 165` до `6 073` (`-33,7 %`) через `minify_tool_schema()` (срезает текст и `$schema`) |
| **Свёрнутый прокси (`hardfence mcp-diet`)** | `387` токенов/ход | **`-95,8 %`** от исходных `9 165` (микроядро `mcp_discover` + `mcp_invoke`) |
| **Теги раздувания (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1 555` токенов описаний внутри `9 165` + повторяющийся шаблон `$schema` и `pageId` |

---

## Анатомия схемы и разбор `top_heavy_tools`

Анализ всех 33 определений инструментов Chrome DevTools MCP выявляет три ключевые структурные особенности:

1. **Ноль накладных расходов на `outputSchema` и `annotations`:** в отличие от `Firecrawl MCP` (`22 865` токенов в `outputSchema`) или [Playwright MCP](../tools/playwright.md) (`716` токенов в `annotations`), в `chrome-devtools` содержится ровно `0` блоков `outputSchema` и `0` блоков `annotations`; все `9 165` исходных токенов сосредоточены в именах, `1 555` токенах `description` (сжатие `minify_tool_schema()` оставляет `6 073` из `9 165`) и JSON Schema параметрах.
2. **Повторяющийся шаблон JSON Schema 2020-12 и `pageId`:** каждый из `33` инструментов дублирует `"$schema": "https://json-schema.org/draft/2020-12/schema"` и `"additionalProperties": false`, а `31` из `33` инструментов повторяют идентичный объект `pageId` со строкой `` `"Targets a specific page by ID."` ``.
3. **Плотные матрицы перечислений и инструкции по отладке:** пять самых тяжёлых инструментов формируют **`2 905` исходных токенов (`31,7 %` от всех `9 165` токенов сервера)**:

| Место | Инструмент | Исходные токены | После `minify_tool_schema()` | Сокращение | Главный источник веса |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39,0 %` | 11 свойств (`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders` и др.) + 5 наборов enum |
| 2 | `get_css_styles` | `602` | `266` | `-55,8 %` | Описание `description` на `307` токенов с разбором каскада, `[overloaded]`, `var()` и пагинации |
| 3 | `set_logpoints` | `587` | `147` | `-75,0 %` | Описание `description` на `248` токенов + встроенные примеры синтаксиса для `logpoints` и `pageId` |
| 4 | `evaluate_script` | `581` | `316` | `-45,6 %` | 8 свойств (`function`, `args`, `format` enum `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16,1 %` | 6 свойств, включая `types` enum на 20 значений (`"log"`, `"debug"`, `"info"`, ..., `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` |

По всему каталогу из 33 инструментов (`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`) функция `minify_tool_schema()` сокращает схему `chrome-devtools` с `9 165 → 6 073` токенов (`-33,7 %`): удаляется проза в `get_css_styles` и `set_logpoints`, но обязательные перечисления (`emulate`, `list_console_messages`) всё равно оставляют свыше шести тысяч токенов.

---

## Двухуровневая модель затрат: налог схемы vs. снежный ком ответов

### Слой 1: постоянное резидентство и уязвимость к TTL кэша
В отрыве от других сервисов `9 165` токенов `chrome-devtools` редко вызывают тревогу. Проблема — в **постоянном резидентстве**. Инспекцию браузера обычно оставляют включённой в глобальном конфиге, пока инженер пишет бэкенд, DevOps-манифесты или — как описано в [обзоре видео-MCP](../roundups/video-mcp-token-benchmark.md) — ведёт монтаж (`193` инструмента = `99 331` токен/ход → `387` в свёрнутом виде, `-99,6 %`; при добавлении `39` инструментов `comfy-mcp` ≈ `19 341` токен/ход общий префикс превышает `118 000` токенов).

Каждая 5-минутная пауза на сборку, Lighthouse-аудит или рендер сбрасывает TTL провайдерского кэша промптов, превращая блок `chrome-devtools` в `9 165` токенов (и соседние серверы) в дорогую незакэшированную запись префикса. Более того, запуск `chrome-devtools` (`33` инструмента) рядом с одним крупным сервером вроде `github` (`158` инструментов) мгновенно пробивает лимит Cursor в 40 инструментов без прокси.

### Слой 2: снежный ком `tools/call` (снимки дерева, трассировки и логи консоли)
Даже при свёртывании первого слоя до `387` токенов `chrome-devtools` может переполнить окно в середине диалога через **ответы второго слоя (`tools/call`)**, которые переигрываются на каждом последующем ходу:

- **Раздувание дерева доступности:** вызов `take_snapshot` на сложном SPA (особенно при `verbose: true`) возвращает тысячи узлов с UID. Ещё опаснее то, что **7 инструментов действия** (`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`) имеют флаг `includeSnapshot`; значение `includeSnapshot: true` заново вставляет полный снимок доступности после каждого клика или нажатия клавиши.
- **Непагинированные потоки сети и консоли:** вызов `list_console_messages` с `includeStackTraces: true` или `list_network_requests` без `pageIdx` / `pageSize` вываливает мегабайты трекеров и минифицированных стектрейсов.
- **Тяжёлая диагностика и медиа:** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start` и `take_heapsnapshot` генерируют огромные ответы, если не перенаправлять их на диск.

**Встроенные ограничители схемы:** в Chrome DevTools MCP уже заложены нужные ручки — оставляйте `includeSnapshot: false` (по умолчанию), пока действие не меняет страницу, всегда передавайте `pageIdx` и `pageSize` в `get_css_styles`, `list_console_messages` и `list_network_requests`, а в **9 инструментах** с поддержкой выгрузки на диск (`evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`) указывайте `filePath` или `outputDirPath`.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Целевой слой | Лицензия и среда | Транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные ограничения для `chrome-devtools` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Слой 1: схемы | Проприетарный; Anthropic API / Claude Code (`0` прокси-процессов) | `managed-api`, `mcp_toolset` | `defer_loading: true` + серверный regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** на старте | Привязан к Claude API / Claude Code; не переносится в Cursor, Codex CLI и Antigravity; `0` сжатия второго слоя |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Слой 1: схемы | Apache-2.0; ядро Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Требует скомпилированных бинарников; нет офлайн-аудита срывов кэша в истории сессий |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Слой 1: схемы + безопасность | MIT; единый Go-бинарник + встроенный Web UI | `stdio`, `streamable-http`, `sse` | Демон BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + карантин TPA + SARIF | Высокая экономия по BM25 (обходит лимиты 40/128) | Демон и Web UI утяжеляют локальную отладку браузера; нет сжатия JSON без потерь на втором слое |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Слой 1: изоляция | MIT; Node.js + Docker + БД + Web GUI | `stdio`, `streamable-http`, `sse` | Изолированные Namespaces/Workspaces с переключателями на инструмент и переопределением метаданных | Зависит от нарезки Workspace | Тяжёлый стек Docker/БД; нет автоматического BM25-свёртывания внутри активного workspace; замедленная поддержка |
| **[Terse](https://github.com/inth3shadows/terse)** | Слой 2: ответы | MIT; прозрачный Python-прокси (`terse-mcp==0.52.2`) | `stdio` | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты между вызовами | **59,1 %** на GitHub; **40 %–80 %+** на подробном JSON | **0 %** сжатия первого слоя (`9 165` токенов/ход остаются); разовый оверхед формата; лучше ставить под прокси Слой 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Слой 1 + лимит `16KB` + аудит | MIT; чистая stdlib Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` токенов/ход), `<0.2ms` BM25, `minify_tool_schema()`, лимит `16KB` + `token-autopsy` | **`95,8 %`** отдельно (`9 165 → 387`); **`99,6 %`** на 5-серверном стеке (`99 331 → 387`) | **Только `stdio`** (нет Web UI, HTTP или OAuth); требуется Python `>=3.11`; жёсткое усечение `16KB` отрезает хвосты DOM/сети вместо сжатия без потерь |

### Практическое сравнение на браузерных нагрузках
- **Где выигрывает `hardfence`:** когда `chrome-devtools` (`33` инструмента, `9 165` токенов) стоит в 5-серверном базовом стеке (`193` инструмента = `99 331` токен → `387`, `-99,6 %`), `mcp-diet` без внешних зависимостей сжимает весь первый ход до `387` токенов, а барьер `16KB` не даёт непагинированному `take_snapshot` или `list_network_requests` взорвать сессию.
- **Где `Terse` или `filePath` выигрывают у `hardfence`:** жёсткое усечение `16KB` отбрасывает хвостовые сетевые запросы с подсказками пагинации, тогда как `Terse` сохраняет `100 %` JSON-массивов со сжатием `40 %–80 %+`, а родной параметр `filePath` оставляет полные трассировки на диске для выборочного `grep`.
- **Где выигрывают `mcp-compressor` / `mcpproxy-go`:** если Chrome DevTools MCP запущен по удалённому Streamable HTTP в CI-контейнере или рядом с недоверенными MCP, нужен карантин TPA или HTTP-прокси, которых нет у `stdio`-версии `hardfence`.

---

## Самоаудит за 60 секунд и матрица выбора сценария

Проведите офлайн-аудит вашей конфигурации браузерных MCP за минуту:

```bash
# 1. Измерить вес схем на первом ходу по всем настроенным stdio MCP (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Проверить логи за 7 дней: срывы prompt cache vs. разрастание снимков/сетевых дамп-ответов
uvx hardfence autopsy --days 7

# 3. Свернуть многосерверный стек до 387 токенов/ход (обратимо)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Матрица решений
1. **Работаете только в Claude Code:** включите **Anthropic Tool Search (`defer_loading: true`)** для ~85 % экономии без прокси и передавайте `filePath` для трассировок и скриншотов.
2. **Используете `chrome-devtools` (`9 165` токенов) в смешанном `stdio`-стеке (Claude Code, Cursor, Codex CLI, Antigravity):** оберните `.mcp.json` в **`hardfence mcp-diet`** (`99 331 → 387` токенов/ход на 5-серверной базе, `-99,6 %`) или **`mcp-compressor`** (`70 %–97 %`).
3. **Нужны только headless-проверки UI и заполнение форм без каскада CSS и дампов кучи:** перейдите на [Playwright MCP](../tools/playwright.md) (`25` инструментов = `6 049` токенов) или изолируйте DevTools в отдельном Workspace через **MetaMCP**.
4. **Регулярно анализируете длинные сетевые JSON-логи:** поставьте **Terse** под прокси первого слоя и задавайте `pageIdx`/`pageSize`.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему Chrome DevTools MCP стоит 9 165 токенов всего за 33 инструмента и почему это критично в стеке из 5 серверов?
Даже при нуле `outputSchema` и `annotations` в `chrome-devtools` (`9 165` исходных токенов) встроены `1 555` токенов длинных инструкций (`get_css_styles` занимает `307` токенов, `set_logpoints` — `248` токенов на инструмент), плотные перечисления (`emulate` на `712` токенов, 20-элементный `types` в `list_console_messages`) и 31–33 повтора `$schema` и `pageId`. В стеке из 5 серверов (`davinci-resolve` `37`/`39 780` + `libtv` `70`/`38 413` + `chrome-devtools` `33`/`9 165` + `editroom` `44`/`8 502` + `gbrain` `9`/`3 471` = `193` инструмента / `99 331` токенов → `387`, `-99,6 %`) постоянное присутствие блокирует консолидацию кэша и подводит Cursor к лимиту в 40 инструментов.

### 2. Chrome DevTools MCP (`9 165` токенов) против Playwright MCP (`6 049` токенов): что расходует меньше?
По стартовым схемам первого слоя [Playwright MCP](../tools/playwright.md) легче на **34,0 %** (`6 049` против `9 165` токенов; `25` инструментов против `33`). Однако у Playwright нет CDP-инструментов `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot` и `lighthouse_audit`. Берите Playwright для лёгкого E2E и Chrome DevTools для глубокой отладки — или сверните оба через `mcp-diet` (`387` токенов/ход).

### 3. Как `includeSnapshot: false`, `pageSize`/`pageIdx` и `filePath` останавливают снежный ком на втором слое?
`includeSnapshot: false` запрещает `click`, `fill`, `drag` и `hover` повторно выгружать всё дерево доступности после каждого клика. Параметры `pageIdx` и `pageSize` ограничивают срезы `get_css_styles`, `list_console_messages` и `list_network_requests`. А `filePath` или `outputDirPath` на 9 инструментах выгрузки сохраняют скриншоты, снимки кучи, отчёты Lighthouse и трассировки в локальные файлы, исключая их повтор в истории LLM.

### 4. Не ломают ли `defer_loading`, `mcp-compressor` или `hardfence mcp-diet` отслеживание `pageId` и `uid`?
Нет. Прокси свёртывания схем лишь выдают определения инструментов по требованию на этапе поиска (`mcp_discover` / `get_tool_schema`); когда агент вызывает `select_page`, `take_snapshot` или `click` через `mcp_invoke`, точные JSON-аргументы (`pageId`, `uid`) и состояние сессии Chromium передаются в Chrome DevTools MCP без изменений.

---

## Связанные бенчмарки и навигация
- [Сводная таблица 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для браузера, разработки и облака](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Обзор MCP для видео и креатива](../roundups/video-mcp-token-benchmark.md)
- [Бенчмарк токенов Playwright MCP](../tools/playwright.md) (`25` инструментов = `6 049` токенов/ход)
- [Бенчмарк токенов CUA Driver MCP](../tools/cua-driver.md) (`63` инструмента = `63 122` токена/ход)
- [Бенчмарк токенов Sentry MCP](../tools/sentry.md) (`79` инструментов = `90 743` токена/ход)
- [Индекс бенчмарков на русском](../index.md)
