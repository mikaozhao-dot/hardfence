[English](../../en/tools/cua-driver.md) | [简体中文](../../zh-CN/tools/cua-driver.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов CUA Driver MCP (`cua-driver`): 63 инструмента, 63 122 токена/ход и почему клиентский кеш скрывает 33,7 % схемы

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse — оцениваются объективно с их реальной архитектурой, сильными сторонами и компромиссами, наряду с ограничениями `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` / `16 384 B`). Все цифры схем воспроизводятся офлайн через `uvx hardfence mcp-audit`.

> **Источник данных — Локальный замер на рабочей станции (`local_measured`):** Все метрики ниже получены через **Локальный замер на рабочей станции** при прямом запуске `cua-driver mcp` по `stdio` (`63` живых инструмента = `63 122` исходных токена; дополнительно сопоставлено с нормализованным кешем рабочей станции Antigravity = `41 836` токенов) по детерминированной формуле `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Исполнительное резюме и сводка замеров

`cua-driver` — нативный десктопный MCP-сервер автоматизации интерфейса (Computer Use), предоставляющий **63 инструмента** для работы с деревом доступности macOS, ввода по координатам пикселей, управления окнами и приложениями, виртуального экрана (`agent_display`), курсора, записи траекторий и встроенного браузерного моста. За такой охват приходится платить колоссальную цену на первом слое: живой замер `cua-driver mcp` по `stdio` выдаёт **63 122 исходных токена схемы на первом ходу** (в среднем **1 002 токена на один инструмент**) — больше, чем `Firecrawl MCP` (`52 954` токена), а также больше, чем [Playwright MCP](../tools/playwright.md) (`6 049` токенов), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`9 165` токенов) и [Filesystem MCP](../tools/filesystem.md) (`16` инструментов = `5 769` токенов) вместе взятые.

Один лишь инструмент в `cua-driver` — `get_window_state` на **`3 995` токенов** — стоит на первом ходу дороже, чем все `9` инструментов `gbrain` (`3 471` токен) из нашего 5-серверного базового стенда (`davinci-resolve`: `37`/`39 780`; `libtv`: `70`/`38 413`; `chrome-devtools`: `33`/`9 165`; `editroom`: `44`/`8 502`; `gbrain`: `9`/`3 471` — **193 инструмента = 99 331 токен/ход → 387 токенов/ход в свёрнутом виде, `-99,6 %`**). Но поскольку **свыше 55 %** схемы `cua-driver` приходится на `outputSchema`, длинные инструкции и метаданные, свёртывание за `hardfence mcp-diet` сжимает все `63 122` токена до **387 токенов/ход (`-99,4 %`)**.

| Метрика | Измеренное значение | Технический контекст |
|---|---:|---|
| **Источник данных** | **Локальный замер на рабочей станции** | Живой `stdio`-замер `cua-driver mcp` (`63` инструмента) |
| **Экспонировано инструментов (`tools/list`)** | `63` | Нативные приложения/окна ОС, GUI-ввод, буфер обмена, курсор, браузер, запись, макросы |
| **Исходный налог схемы (живой `stdio`)** | `63 122` токенов/ход | Полный протокольный ответ с `outputSchema`, `annotations`, `risk` и `capabilities` |
| **Нормализованный кеш Antigravity** | `41 836` токенов/ход | Клиент вырезает `outputSchema`, `annotations`, `risk` и `capabilities` (`-33,7 %`) |
| **Средний вес на один инструмент** | `1 002` токена | Уступает в категории 2 только `firecrawl` (`1 358`) и `sentry` (`1 149`) |
| **Сжатая схема (`minified_tokens`)** | `19 211` токенов | **`-69,6 %`** за счёт `minify_tool_schema()` (очистка текста и метаданных) |
| **Свёрнутый прокси (`hardfence mcp-diet`)** | `387` токенов/ход | **`-99,4 %`** (микроядро `mcp_discover` + `mcp_invoke`) |
| **Теги раздувания (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16 089` токенов в `outputSchema` + `15 323` токена в `description` |

---

## Живой замер vs. расхождение клиентского кеша и разбор `top_heavy_tools`

### Почему живой `cua-driver mcp` (`63 122`) отличается от кеша Antigravity (`41 836`)
Сопоставление живого ответа `tools/list` процесса `cua-driver mcp` и локального кеша MCP рабочей станции Antigravity объясняет расхождение, которое часто упускают при оценке по файлам клиента:

- **Живой `tools/list` по `stdio` (`63 122` токена):** отдаёт все поля спецификации MCP для `63` инструментов:
  - **`outputSchema` (`34/63` инструментов):** `16 089` токенов (`25,5 %` всей схемы)
  - **Текст `description` (`63/63` инструментов):** `15 323` токена (`24,3 %`)
  - **`annotations` (`63/63` инструментов):** `1 728` токенов (`2,7 %`)
  - **`risk` (`63/63` инструментов):** `1 629` токенов (`2,6 %`)
  - **Метаданные `capabilities` (`63/63` инструментов):** `817` токенов (`1,3 %`)
  - **Флаги `deprecated` (`3/63` инструментов) + нормализация `inputSchema`→`parameters` и обёртки JSON:** `142` токена (`0,2 %`) + `881` токен (`1,4 %`, суммарно `1 023` токена вне четырёх главных блоков)
- **Нормализованный кеш Antigravity (`41 836` токенов):** проверка всех `63` закешированных JSON-файлов (например, `get_window_state.json`) показывает, что Antigravity нормализует определения к `['name', 'description', 'parameters']`, удаляя `outputSchema`, `annotations`, `risk`, `capabilities` и `deprecated` (`16 089 + 1 728 + 1 629 + 817 + 142 + 881 = 21 286` токенов, что в точности равно `63 122 - 41 836`). Клиенты, передающие сырой `tools/list`, платят все **`63 122` токена**, но даже в Antigravity без свёртывания остаётся **`41 836` токенов** на каждом холодном старте.

### Пятёрка самых тяжёлых инструментов (`top_heavy_tools`)

| Место | Инструмент | Исходные токены | После сжатия | Сокращение | Главный источник веса |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3 995` | `685` | `-82,9 %` | `20` параметров (`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements` и др.); `description` = `996`; `outputSchema` = `1 120` |
| 2 | `start_session` | `2 428` | `809` | `-66,7 %` | `5` параметров (`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`); длинное описание + `outputSchema` = `593` |
| 3 | `drag` | `2 263` | `761` | `-66,4 %` | `17` параметров (`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`); `description` = `542`; `outputSchema` = `606` |
| 4 | `click` | `2 218` | `704` | `-68,3 %` | `18` параметров (`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`); `description` = `451`; `outputSchema` = `606` |
| 5 | `hotkey` | `2 179` | `579` | `-73,4 %` | `12` параметров; `description` = `656`; `outputSchema` = `606` |

Даже за пределами топ-5 инструменты содержат многоабзацные руководства: `start_recording` включает `1 175` токенов описания, а `run_steps` — `1 145` токенов с синтаксисом макро-DSL, масштабированием координат и эвристиками отката. По всем 63 инструментам (`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, 5 инструментов `agent_cursor`, 11 инструментов `browser_*`, запись/воспроизведение и макросы) одно лишь сжатие `minify_tool_schema()` уменьшает объём `63 122 → 19 211` токенов (`-69,6 %`) — всё равно оставляя почти 20k токенов без свёртывания до `387` токенов/ход (`-99,4 %`).

---

## Двухуровневая модель затрат: налог 63k на старте vs. снежный ком дерева доступности и скриншотов

### Слой 1: пробой лимита 40 инструментов и обвал стека
С `63` инструментами и `63 122` токенами (`41 836` даже после кеш-очистки Antigravity) `cua-driver` **в одиночку** превышает потолок Cursor в 40 инструментов и съедает почти треть окна 200k на первом ходу. В паре с инструментами кода вроде [Filesystem MCP](../tools/filesystem.md) (`16` инструментов / `5 769` токенов) или в 5-серверном стеке (`193` инструмента = `99 331` токен/ход → `387`, `-99,6 %`) любая 5-минутная пауза или запуск субагента порождает массивную перезапись кэша.

### Слой 2: снежный ком дерева доступности и Base64-скриншотов в `tools/call`
В GUI-автоматизации **второй слой (`tools/call`)** срабатывает на каждом цикле «действие → проверка»:
- **Нефильтрованные дампы дерева:** вызов `get_window_state` с `full_output: true` (до `2 000` UI-узлов) или `tree_format: "both"` (вывод и markdown, и JSON) может вернуть десятки тысяч токенов за один шаг. Аналогично `list_windows` и `get_desktop_state` выгружают лишние фоновые окна.
- **Встроенные base64-скриншоты:** `include_screenshot: true` без `screenshot_out_file` вставляет многокилобайтные PNG в массив сообщений, умножая расходы на vision-токены на всех последующих ходах.

**Встроенные средства контроля второго слоя в `cua-driver`:** инженеры заложили правильные настройки по умолчанию прямо в `get_window_state`:
- По умолчанию используется **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25` и **`include_screenshot: false`**.
- Поддерживается **`since: "latest"`** (или `<snapshot_id>`) для инкрементальных UI-диффов вместо повторного чтения всего дерева после каждого клика.
- Поддерживается фильтрация подстрокой **`query`** для изоляции конкретных кнопок, полей или меню.
- Поддерживается **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` для сохранения снимков на диск без раздувания истории чата.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Целевой слой | Лицензия и среда | Транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные ограничения для `cua-driver` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Слой 1: схемы | Проприетарный; Anthropic API / Claude Code (`0` прокси-процессов) | `managed-api`, `mcp_toolset` | `defer_loading: true` + серверный regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** на старте | Только Claude (не помогает десктопным агентам в Codex CLI, Cursor или Antigravity); `0` контроля Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Слой 1: схемы | Apache-2.0; ядро Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Нужны скомпилированные бинарники; `--shrinkfit` ужимает AX-деревья >20 000 символов, но нет офлайн-аудита кэша `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Слой 1: схемы + безопасность | MIT; единый Go-бинарник + встроенный Web UI | `stdio`, `streamable-http`, `sse` | Демон BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + карантин TPA + SARIF | Высокая экономия по BM25 (обходит лимиты 40/128) | Удобно при гейтинге опасных GUI-действий (`kill_app`, `run_script`), но демон утяжеляет настройку; нет сжатия Layer 2 без потерь |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Слой 1: изоляция | MIT; Node.js + Docker + БД + Web GUI | `stdio`, `streamable-http`, `sse` | Изолированные Namespaces/Workspaces с переключателями на инструмент и переопределением метаданных | Зависит от нарезки Workspace | Убирает `cua-driver` из кодинговых пространств, но внутри GUI-пространства грузятся все 63 инструмента; требует Docker/БД; замедленная поддержка |
| **[Terse](https://github.com/inth3shadows/terse)** | Слой 2: ответы | MIT; прозрачный Python-прокси (`terse-mcp==0.52.2`) | `stdio` | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты | **59,1 %** на GitHub; **40 %–80 %+** на подробном JSON | **0 %** сжатия первого слоя (`63 122` токена на старте остаются); лучше ставить под прокси Слой 1 при запросах JSON-массивов |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Слой 1 + лимит `16KB` + аудит | MIT; чистая stdlib Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` токенов/ход), `<0.2ms` BM25, `minify_tool_schema()`, лимит `16KB` + `token-autopsy` | **`99,4 %`** на `cua-driver` (`63 122 → 387`); **`99,6 %`** на 5-серверном стеке (`99 331 → 387`) | **Только `stdio`** (нет Web UI, HTTP или OAuth); нужен Python `>=3.11`; порог `16KB` усекает гигантские AX-дампы, если не использовать `since: "latest"` и `query` |

---

## Самоаудит за 60 секунд и матрица выбора сценария

Проверьте офлайн, платит ли ваша машина `63 122` или `41 836` токенов за `cua-driver`, и найдите утечки деревьев на втором слое:

```bash
# 1. Замерить реальный вес схем по stdio (0 сетевых запросов)
uvx hardfence mcp-audit

# 2. Разбить расходы за 7 дней (схемы первого хода vs. повтор AX-деревьев)
uvx hardfence autopsy --days 7

# 3. Свернуть 63 инструмента cua-driver до 387 токенов/ход (обратимо)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Матрица решений
1. **Задачи только в браузере (без нативного Finder, DaVinci или системных диалогов):** берите [Playwright MCP](../tools/playwright.md) (`25` инструментов / `6 049` токенов) или [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` инструмента / `9 165` токенов) вместо 63 инструментов ОС в `cua-driver`.
2. **Автоматизация нативного GUI в Cursor, Codex CLI, Antigravity или Claude Code:** обязательно оборачивайте `cua-driver mcp` в **`hardfence mcp-diet`** (`63 122 → 387` токенов/ход, **`-99,4 %`**) или **`mcp-compressor`** и используйте `since: "latest"`, `query`, `tree_format: "markdown"` и `screenshot_out_file`.
3. **Только Claude Code:** включите **Anthropic Tool Search (`defer_loading: true`)** без лишних прослоек.
4. **Общие серверы с требованием подтверждать `kill_app` / `run_script`:** используйте **`mcpproxy-go`** (гейты `call_tool_destructive`) или переключатели **MetaMCP**.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `cua-driver mcp` по `stdio` `tools/list` даёт 63 122 токена, а снимок кеша Antigravity — 41 836 токенов?
Живой `cua-driver mcp` отдаёт полные метаданные MCP для `63` инструментов: `16 089` токенов `outputSchema` (на `34/63` инструментах), `1 728` токенов `annotations`, `1 629` токенов `risk`, `817` токенов `capabilities`, `142` токена `deprecated` (`3/63`) и `881` токен на нормализацию `inputSchema`→`parameters` и JSON-обёртку (суммарно `21 286` токенов). Antigravity очищает эти поля при записи в кеш (`name`, `description`, `parameters`), снижая кеш до `41 836` токенов — но обычные `stdio`-клиенты платят все `63 122` токена.

### 2. Почему один `get_window_state` весит 3 995 токенов — и сколько экономит `hardfence mcp-diet` на `cua-driver`?
`get_window_state` упаковывает `20` входных параметров (`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements` и др.), `996` токенов инструкций в `description` и `1 120` токенов `outputSchema`, поэтому один инструмент обходится дороже всех `9` инструментов `gbrain` (`3 471` токен). Свёртывание через `hardfence mcp-diet` заменяет все 63 инструмента на `387`-токеновое микроядро `mcp_discover` + `mcp_invoke` (**`-99,4 %`**).

### 3. Как `since: "latest"`, `query` и `screenshot_out_file` предотвращают взрыв контекста Layer 2 в GUI-автоматизации?
Передача `since: "latest"` возвращает только элементы интерфейса, изменившиеся со времени прошлого снимка `get_window_state`, вместо повторной отправки 250+ узлов; `query` фильтрует дерево по подстроке до сериализации; а `screenshot_out_file` (при `include_screenshot: false`, когда картинка не нужна) исключает вставку base64-скриншотов в текст диалога.

### 4. Когда стоит выбрать `playwright` (`6 049` токенов) или `chrome-devtools` (`9 165` токенов) вместо `cua-driver` (`63 122` токена)?
Используйте [Playwright MCP](../tools/playwright.md) для стабильных headless-тестов и форм, а [Chrome DevTools MCP](../tools/chrome-devtools.md) — для живой инспекции DOM/CSS/консоли/сети: они требуют на `85 %–90 %` меньше стартовых токенов и дают точные DOM-селекторы без захвата фокуса окон ОС. Оставьте `cua-driver` для нативных приложений macOS, системных диалогов файлов и гибридных сценариев.

---

## Связанные бенчмарки и навигация
- [Сводная таблица 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для браузера, разработки и облака](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Бенчмарк токенов Playwright MCP](../tools/playwright.md) (`25` инструментов = `6 049` токенов/ход)
- [Бенчмарк токенов Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` инструмента = `9 165` токенов/ход)
- [Бенчмарк токенов Filesystem MCP](../tools/filesystem.md) (`16` инструментов = `5 769` токенов/ход)
- [Индекс бенчмарков на русском](../index.md)
