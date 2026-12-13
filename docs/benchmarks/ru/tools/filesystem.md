[English](../../en/tools/filesystem.md) | [简体中文](../../zh-CN/tools/filesystem.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк стоимости токенов Filesystem MCP: 5 769 токенов схемы (и почему повторная передача файлов на Layer 2 всё равно сжигает сессии)

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оцениваются объективно с указанием их реальных преимуществ, компромиссов и ссылок на репозитории, а все локальные замеры можно воспроизвести офлайн с помощью `uvx hardfence mcp-audit`.

На первый взгляд эталонный сервер [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) выглядит образцом компактного дизайна MCP. При живом локальном замере по `stdio` его **`16` инструментов потребляют `5 769` токенов за ход (`361` токен на инструмент)** — намного меньше, чем `sentry` (`90 743` токена) или `github` (`48 589` токенов).

Однако `@modelcontextprotocol/server-filesystem` преподносит **два критических урока**, которые регулярно застают команды ИИ-инженерии врасплох. Во-первых, на **уровне Layer 1 (`tools/list`)** более половины из этих `5 769` токенов составляют вовсе не входные параметры: текстовые блоки `description` (`1 503` токена), `outputSchema` (`1 024` токена), `annotations` (`437` токенов) и `title` (`71` токен) перевешивают `inputSchema` (`2 259` токенов), поэтому детерминированная минификация (`minify_tool_schema()`) сокращает объём на **-67,7 %** до `1 863` токенов, а `hardfence mcp-diet` сворачивает все 16 инструментов до **`387` токенов (`-93,3 %`)**. Во-вторых, `filesystem` — это классический сервер с **«низким Layer 1 и взрывным Layer 2»**: один неосторожный вызов `read_text_file`, `read_media_file` или `directory_tree` без ограничений способен внедрить в контекст от десятков килобайт до мегабайтов данных, которые будут повторно передаваться на каждом следующем ходу.

---

## Источник данных и сводка бенчмарка

- **Источник данных:** **Локальный замер на рабочей станции** (`local_measured`)
- **Основание замера (`evidence_ref`):** `Local stdio probe (mcp_probe.probe_server): npx -y @modelcontextprotocol/server-filesystem /tmp`
- **Детерминированная формула подсчёта токенов:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` для компактного UTF-8 JSON (единая методика для всех 50 инструментов матрицы)
- **Примечание о составе каталога:** Несмотря на то что `@modelcontextprotocol/server-filesystem` регистрирует всего `16` инструментов, в нём до сих пор сохраняется устаревший дубликат: `read_file` (`302` исходных / `150` минифицированных токенов) с описанием `Read the complete contents of a file as text. DEPRECATED: Use read_text_file instead.` сосуществует рядом с `read_text_file` (`401` исходный / `157` минифицированных токенов).

| Метрика | Значение | Инженерное влияние |
| :--- | ---: | :--- |
| **Экспонируемые инструменты (`tool_count`)** | **16** | Свободно укладывается в лимиты Cursor (`40`) и OpenAI (`128`) при одиночном подключении |
| **Исходный вес схем (`raw_tokens`)** | **5 769** ток./ход | `19 634` байт компактного JSON отправляются уже на 1-м ходу до открытия любого файла |
| **Средний вес (`avg_tokens_per_tool`)** | **361** ток./инструмент | Выше показателя на инструмент у `github` (`308`) из-за текстовых описаний и `outputSchema` |
| **Вес после `minify_tool_schema()` (`minified_tokens`)** | **1 863** ток./ход | **-67,7 %** благодаря `minify_tool_schema()` — одно из самых сильных сокращений в матрице |
| **Вес микроядра прокси (`folded_tokens`)** | **387** ток./ход | Микроядро `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Итоговое снижение на 1-м ходу (`reduction_pct`)** | **-93,3 %** | `5 769 -> 387` токенов за ход |
| **Теги диагностики раздувания (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | Невходные метаданные (`3 035` токенов) превышают `inputSchema` (`2 259` токенов) |

В сравнении с эталонным 5-серверным профилем рабочей станции (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 инструмента, 99 331 ток./ход → 387 после сворачивания, `-99,6 %`**) на долю `filesystem` приходится лишь `5,8 %` стартового объёма (и меньше трети от `comfy-mcp` с его `39` инструментами ≈ `19 341` ток./ход). Однако в связке с тяжёлыми серверами разработки вроде `github` или `sentry` устранение `5 769` токенов `filesystem` всё равно помогает разгрузить холодный старт — а защита на Layer 2 оказывается ещё важнее.

---

## Почему Filesystem MCP сжигает сессии: вес метаданных против снежного кома Layer 2

### Layer 1: почему `minify_tool_schema()` сокращает объём на `-67,7 %` (`5 769 -> 1 863` токена)

Разбор исходного ответа `tools/list` от `@modelcontextprotocol/server-filesystem` показывает, почему среднее значение `361` токен на инструмент оказывается обманчиво высоким:

- **`inputSchema`: `2 259` токенов (`39,2 %`)** на `16` инструментов — компактные контракты аргументов (`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description`: `1 503` токена (`26,1 %`)** — многострочные поведенческие инструкции и уведомления об устаревании (`~94` токена на инструмент).
- **`outputSchema`: `1 024` токена (`17,8 %`)** — подробные контракты возвращаемых данных, которые раздувают инструменты вроде `read_media_file`, не помогая модели заполнять параметры.
- **`annotations`: `437` токенов (`7,6 %`)** + **`title`: `71` токен (`1,2 %`)** + **`name`: `68` токенов (`1,2 %`)**.

В сумме **`description` + `outputSchema` + `annotations` + `title` занимают `3 035` токенов (`52,6 %`)** — больше, чем весь слой `inputSchema` (`2 259` токенов). Именно поэтому `minify_tool_schema()` даёт снижение на **-67,7 %** (`5 769 -> 1 863` токена) ещё до запуска BM25-сворачивания, а `mcp-diet` урезает расход на `-93,3 %` до `387` токенов за ход.

#### Топ-5 самых тяжелых инструментов в `@modelcontextprotocol/server-filesystem`

| Место | Инструмент | Исходные токены | После `minify_tool_schema()` | Основной источник раздувания |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | Схема глубины 3 (`path`, массив `edits` с `{oldText, newText}`, `dryRun`), обёрнутая в длинные инструкции и `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | Схема глубины 2 (`path`, `excludePatterns`, `depth`) + подробный JSON-контракт ответа |
| 3 | `search_files` | **499** | **170** | Параметры glob-поиска глубины 2 (`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | Один только `outputSchema` занимает **`229` токенов (>51 %)** при `88` токенах `inputSchema`; возвращает base64-блоки изображений и аудио |
| 5 | `read_text_file` | **401** | **157** | Аргументы `path`, `head`, `tail` вместе с `outputSchema` и текстовыми инструкциями (сосуществует с устаревшим `read_file` на `302` / `150` токенов) |

### Layer 2: снежный ком повторной передачи контекста (`read_text_file`, `directory_tree`, `read_media_file`)

Для `@modelcontextprotocol/server-filesystem` именно **Layer 2 (ответы `tools/call`) является главным убийцей бюджета и контекстного окна**:

1. **Чтение файлов без ограничения диапазона (`read_text_file`, `read_file`, `read_multiple_files`):** вызов `read_text_file` без `head`/`tail` на `package-lock.json`, файле `.map`, собранном `.min.js` или сгенерированном модуле на 4 000 строк мгновенно вбрасывает десятки тысяч токенов в историю диалога.
2. **Бинарные медиаблоки в Base64 (`read_media_file`):** чтение изображения или аудиофайла возвращает base64-данные прямо в ответе MCP-инструмента.
3. **Нефильтрованные деревья каталогов (`directory_tree`, `search_files`):** пропуск `excludePatterns` (например, `node_modules`, `.git`, `dist`) или параметра `depth` в монорепозитории заливает контекст тысячами узлов JSON-дерева.

В отличие от буфера прокрутки терминала, каждый ответ `tools/call` остаётся в истории сессии и **повторно передаётся на каждом последующем ходу**, раздувая суммарные входные счета (эффект снежного кома) и доводя сессию до преждевременного сжатия или срыва Prompt Cache.

Здесь органично стыкуются **двухуровневая защита `hardfence` и `Terse`**:
- **`mcp-diet` (ограничение ответов `16KB`):** каждый ответ MCP-инструмента через `mcp_invoke` жёстко ограничивается порогом **`16KB` (`16 384 B`)**, автоматически добавляя метаданные усечения и подсказки по пагинации и нарезке (`limit`, `page`, `cursor`, `offset` / `head` и `tail` / `depth`).
- **`token-autopsy` (`autopsy --days 7`, `--fix` и `32KB` Read-Guard):** проверяет журналы сессий Claude Code / Cursor / Codex на утечки повторного чтения (`lockfile`, `sourcemap`, `minified`, `large_file`), обновляет `.claudeignore`/`.cursorignore` (`--fix`) и включает детерминированный PreToolUse-хук `read_guard_hook` (порог `32KB` / `32 768 B`, возвращающий AST-скелет символов объёмом `<500` токенов и до `1 650` символов) для встроенных клиентских инструментов чтения (`read`, `read_file`, `view_file`, `fileread`, `cat`). Граница действия чёткая: встроенные клиентские чтения и `read_file` перехватываются `32KB` AST Read-Guard, тогда как вызовы MCP через `mcp__filesystem__read_text_file` или `mcp_invoke` контролируются порогом `16KB` в `mcp-diet` и явными `head`/`tail`/`depth`.
- **`Terse`:** без потерь сжимает структурированные JSON-ответы ниже потолка — например, массивы `directory_tree` или `list_directory_with_sizes` — на `40 %–80 %+`, хотя не способен сжать обычный исходный текст или base64-блоки.

---

## Объективное сравнение 6 решений для сокращения токенов MCP на примере Filesystem MCP

| Решение | Основная цель | Лицензия и ссылка | Среда и транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: схемы | Проприетарная ([документация Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API и Claude Code (`0` локальных прокси); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязано только к Anthropic и Claude Code; **никак не ограничивает гигантские чтения файлов и деревьев на Layer 2** |
| **Atlassian Labs `mcp-compressor`** | Layer 1: схемы | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Ядро на Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Фасад `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Требует скомпилированных нативных библиотек; нет офлайн-аудита повторов сессий и автоисправления `.claudeignore` |
| **`mcpproxy-go`** | Layer 1: схемы + безопасность | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Скомпилированный бинарный файл Go (+ Web UI / трей macOS); `stdio`, `streamable-http`, `sse` | Локальный BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + карантин TPA и SARIF | Высокое сокращение через BM25 (обходит лимиты 40/128) | Постоянный демон избыточен, если `filesystem` (`5 769` токенов) — ваш главный сервер; нет JSON-сжатия Layer 2 |
| **MetaMCP** | Layer 1: изоляция | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + БД + Web GUI; `stdio`, `streamable-http`, `sse` | Изоляция в Namespaces/Workspaces с ручным отключением инструментов (например, `read_file` или `read_media_file`) | Зависит от ручной разбивки | Требует Docker/Node.js и БД; нет автоматического BM25-сворачивания за ход и усечения больших файлов на Layer 2 |
| **Terse** | Layer 2: ответы | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`), прозрачный `stdio`-прокси | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`, проверка round-trip) + дельты | **59,1 %** на ответах GitHub API; **40 %–80 %+** на подробном JSON | Помогает для структурированного JSON `directory_tree` / `list_directory_with_sizes`, **но не сжимает текстовые файлы, base64 и схемы Layer 1** |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Чистая стандартная библиотека Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов); `stdio` | `mcp_discover` + `mcp_invoke` (`387` ток./ход) + лимит `16KB` + `token-autopsy` + `32KB` Read-Guard и патчер `.claudeignore` | **93,3 %** на Filesystem (`5 769 -> 387`); **99,6 %** на 5-серверной станции (`99 331 -> 387`) | **Только `stdio`** (нет Web UI, HTTP или OAuth); нужен **Python >=3.11**; жёсткое усечение **`16KB` (`16 384 B`)** отбрасывает хвост без пагинации через `head`/`tail` |

### Когда сворачивание `filesystem` избыточно, а когда необходимо

Оценим расклад честно: если `@modelcontextprotocol/server-filesystem` (`16` инструментов, `5 769` токенов) — **единственный** MCP-сервер в вашем клиенте, а сам клиент (Claude Code или Cursor) уже имеет встроенные файловые инструменты, то сворачивание `5 769` токенов до `387` экономит `5 382` токена за ход (`-93,3 %`) ценой одного дополнительного шага `mcp_discover`. В такой одиночной конфигурации `token-autopsy` (`autopsy --days 7` + `.claudeignore` + `32KB` Read-Guard) и `--shrinkfit` / лимит `16KB` на ответы дают гораздо больше реальной экономии, чем одно лишь сворачивание Layer 1. Но как только `filesystem` работает в связке с тяжёлыми серверами (`github`, `sentry`, `docker`, `linear`), включение его в `mcp-diet` одним движением убирает и `5 769` токенов схем, и бесконтрольные чтения на Layer 2.

---

## Самоаудит CLI за 60 секунд и матрица выбора

Перед изменением конфигураций проверьте, откуда именно идёт перерасход токенов при работе с файлами — из схем `tools/list` или из повторного чтения на Layer 2:

```bash
# 1. Замер активных локальных stdio MCP-схем (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Сканирование логов сессий за последние 7 дней на снежный ком от lockfile/sourcemap/крупных файлов
uvx hardfence autopsy --days 7
```

**Практический чек-лист для Filesystem MCP:**
1. **Работаете в Claude Code или Cursor со встроенными инструментами Read/Edit?** Проверьте, нужен ли вообще подключённый `@modelcontextprotocol/server-filesystem`; если да — запустите `uvx hardfence autopsy --days 7`, найдите чтения `lockfile`/`sourcemap`/`large_file` и обновите `.claudeignore`/`.cursorignore`.
2. **Используете `filesystem` в многосерверном `stdio`-стеке (`github` + `sentry` + `filesystem`)?** Сверните все `stdio`-серверы за **`hardfence mcp-diet`** (всего `387` токенов за ход плюс предохранитель `16KB` на ответы).
3. **Запрашиваете крупные JSON-деревья `directory_tree` или `list_directory_with_sizes` без усечения?** Совместите **`Terse`** (сжатие JSON без потерь) с явными `depth` и `excludePatterns` или используйте **`mcp-compressor --shrinkfit`** для восстанавливаемых ответов свыше 20 000 символов.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `@modelcontextprotocol/server-filesystem` занимает всего 5 769 токенов на 16 инструментах (`387` после сворачивания, `-93,3 %`), но всё равно разоряет сессии?
Потому что главная стоимость сосредоточена на **Layer 2 (снежный ком ответов `tools/call`)**, а не на Layer 1 (`tools/list`). Один вызов `read_text_file` без `head`/`tail` для lockfile или бандла, вызов `read_media_file` с base64-данными или рекурсивный `directory_tree` без `excludePatterns` вносит от десятков килобайт до мегабайт в историю диалога, после чего этот объём перечитывается на каждом следующем ходу.

### 2. Почему простая минификация схем сокращает `filesystem` на `-67,7 %` (`5 769 -> 1 863` токена)?
В `@modelcontextprotocol/server-filesystem` текстовые блоки `description` (`1 503` токена), `outputSchema` (`1 024` токена), `annotations` (`437` токенов) и `title` (`71` токен) в сумме дают `3 035` токенов — больше, чем весь `inputSchema` (`2 259` токенов). Функция `minify_tool_schema()` удаляет эти невходные метаданные с сохранением контрактов аргументов (`-67,7 %`), а `mcp-diet` сворачивает все 16 инструментов (включая устаревший `read_file` на `302` токена) до `387` токенов (`-93,3 %`).

### 3. Как взаимодействуют лимит `16KB` в `mcp-diet`, `32KB` Read-Guard с патчером `.claudeignore` в `token-autopsy` и `Terse`?
Они закрывают смежные контуры. **`mcp-diet`** ставит жёсткий порог `16KB` (`16 384 B`) на ответы `mcp_invoke` с подсказками по пагинации (`head`/`tail`/`depth`). **`token-autopsy`** находит исторические потери в сессиях (`--days 7`), обновляет `.claudeignore`/`.cursorignore` и применяет хук `32KB` AST-скелета к встроенным клиентским инструментам чтения (`read`, `read_file`, `view_file`, `fileread`, `cat`). **`Terse`** без потерь сжимает структурированные JSON-ответы (например, `directory_tree` или `list_directory_with_sizes`) на `40 %–80 %+` без усечения, но не сжимает обычный текст и base64.

### 4. Когда сворачивание сервера на `5 769` токенов в `387` токенов (`-93,3 %`) оправдано, а когда излишне?
Если `filesystem` — ваш **единственный** MCP-сервер в короткой сессии, экономия `5 382` токенов за ход может не окупать лишний шаг `mcp_discover` — тогда приоритетнее `token-autopsy` и порядок в `.claudeignore`. Но как только вы объединяете `filesystem` с более тяжёлыми серверами (`github`, `sentry`, `docker`, `linear`) или активно запускаете субагентов, сворачивание всего стека через `mcp-diet` (`387` ток./ход) или `defer_loading` окупается с первого хода и добавляет предохранитель `16KB`.

---

## Связанные бенчмарки и навигация
- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Смежные инструменты:** [GitHub MCP (`48 589` ток.)](../tools/github.md) · [Docker MCP (`3 232` ток.)](../tools/docker.md) · [Chrome DevTools MCP (`9 165` ток.)](../tools/chrome-devtools.md)
