[English](../../en/tools/playwright.md) | [简体中文](../../zh-CN/tools/playwright.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов Playwright MCP (`@playwright/mcp`): лаконичные описания, устойчивость `anyOf` и раздувание ARIA-дерева

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse — оцениваются объективно с их реальной архитектурой, сильными сторонами и компромиссами, наряду с ограничениями `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` / `16 384 B`). Все значения схем воспроизводятся офлайн через `uvx hardfence mcp-audit`.

> **Источник данных — Локальный замер на рабочей станции (`local_measured`):** Все метрики получены через **Локальный замер на рабочей станции** по каналу `stdio` при запуске `npx -y @playwright/mcp --headless --isolated` (25 живых инструментов из ответа `tools/list`) с расчётом по детерминированной формуле `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Исполнительное резюме и сводка замеров

Пакет Microsoft `@playwright/mcp` обладает одной из самых чистых схем автоматизации браузера в экосистеме MCP. На **25 экспонированных инструментах** его исходный `tools/list` занимает **6 049 токенов за ход** (в среднем **242 токена на один инструмент**) — на `34,0 %` меньше, чем [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` инструмента = `9 165` токенов), на `90,4 %` меньше нативного GUI-сервера [CUA Driver MCP](../tools/cua-driver.md) (`63` инструмента = `63 122` токена) и на `88,6 %` меньше [Firecrawl MCP](../tools/firecrawl.md) (`39` инструментов = `52 954` токена).

При этом `@playwright/mcp` демонстрирует неожиданный эффект оптимизации: **обычная минификация схемы сжимает его слабо.** Вызов `minify_tool_schema()` уменьшает Playwright с `6 049` до `3 782` токенов — всего на **`37,5 %`**, тогда как `cua-driver` падает на `-69,6 %`, а `firecrawl` — на `-69,5 %`. Поскольку описания инструментов в Playwright уже предельно кратки (`499` токенов на все 25 инструментов), основной вес сидит в структурном JSON Schema (`anyOf` для nullable-перечислений, повторяющиеся параметры `element` и `target`) и метаданных `annotations` (`716` токенов). Свёртывание `@playwright/mcp` через `hardfence mcp-diet` снижает весь каталог из 25 инструментов до **387 токенов/ход (`-93,6 %`)**.

| Метрика | Измеренное значение | Технический контекст |
|---|---:|---|
| **Источник данных** | **Локальный замер на рабочей станции** | `npx -y @playwright/mcp --headless --isolated` (живой `tools/list` по `stdio`) |
| **Экспонировано инструментов (`tools/list`)** | `25` | Навигация, ARIA-снимки, взаимодействие, эмуляция медиа, сеть/консоль, вкладки |
| **Исходный налог схемы (`raw_tokens`)** | `6 049` токенов/ход | Короткие описания `499` токенов + `716` токенов `annotations` и объединения `anyOf` |
| **Средний вес на один инструмент** | `242` токена | Минимальный стартовый след среди браузерных и веб-инструментов категории 2A |
| **Сжатая схема (`minified_tokens`)** | `3 782` токена | Снижение лишь на **`-37,5 %`**, так как структуры `anyOf` нельзя удалять безопасно |
| **Свёрнутый прокси (`hardfence mcp-diet`)** | `387` токенов/ход | **`-93,6 %`** (микроядро `mcp_discover` + `mcp_invoke`) |
| **Теги раздувания (`bloat_tags`)** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` блоков `annotations`, повторяющиеся `$schema` + `element`/`target`, `anyOf` |

---

## Анатомия схемы и разбор `top_heavy_tools`

Живой замер `@playwright/mcp` показывает резкий контраст с серверами, раздутыми документацией:

1. **Сверхкраткие описания против сплошного покрытия `annotations`:** суммарный текст `description` по всем `25` инструментам составляет всего **`499` токенов** (~20 токенов на инструмент). Зато блоки `annotations` (`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`) присутствуют у **`25/25` инструментов** и занимают **`716` токенов (`11,8 %` всей исходной схемы)** — метаданные весят больше самих описаний.
2. **Повтор JSON Schema 2020-12 и шаблона взаимодействия:** все `25` инструментов содержат `"$schema": "https://json-schema.org/draft/2020-12/schema"` и `"additionalProperties": false`, а `7` интерактивных инструментов дублируют идентичные определения `"element"` и `"target"`.
3. **Объединения `anyOf` сопротивляются статической минификации:** ниже приведена пятёрка самых тяжёлых инструментов `@playwright/mcp`:

| Место | Инструмент | Исходные токены | После сжатия | Сокращение | Главный источник веса |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47,5 %` | 6 свойств (`element`, `target`, `type` enum `["png","jpeg","webp"]`, `filename`, `fullPage`, `scale` enum `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18,7 %`** | 5 свойств (`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`), каждое вложено в `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` |
| 3 | `browser_fill_form` | `350` | `171` | `-51,1 %` | Вложенный массив объектов `fields` (`element`, `target`, `name`, `type` enum `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55,9 %` | `text`, `regex`, `filename`; прямо указано как `` `"cheaper than capturing the whole snapshot"` `` |
| 5 | `browser_drop` | `325` | `223` | `-31,4 %` | `element`, `target`, массив `paths` и объект `data` с ограничениями `propertyNames` + `additionalProperties` |

Полный набор из 25 инструментов включает `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs` и `browser_wait_for`. Примечательно, что `browser_emulate_media` после сжатия уменьшается лишь на `18,7 %` (`369 → 300`), так как его обнуляемые `anyOf` находятся на малой глубине. С точки зрения безопасности важно отметить, что `browser_run_code_unsafe` в описании прямо предупреждает о семантике `"RCE-equivalent"`, поэтому в общих средах его стоит ограничивать.

---

## Двухуровневая модель затрат: почему даже сервер на 6 049 токенов вызывает перерасход

### Слой 1: терпимость в одиночку vs. лимиты мультисерверных стеков
Если `@playwright/mcp` — единственный MCP-сервер выделенного QA-агента, `6 049` токенов/ход (или `3 782` после сжатия) вполне приемлемы, хотя свёртывание через `hardfence mcp-diet` (`387` токенов/ход) всё равно возвращает `5 662` токена за ход (`-93,6 %`).

Сложности с `6 049` токенами и **25 инструментами** начинаются мгновенно в **смешанных стеках разработки**:
- **Жёсткий лимит Cursor на 40 инструментов:** подключение `@playwright/mcp` (`25` инструментов) вместе с `GitHub MCP` (`158` инструментов) или даже с парой `filesystem` (`16`) + `docker` (`19`) пробивает потолок Cursor в 40 инструментов (`60` всего, а `playwright` + `filesystem` дают `41`).
- **Масштаб кэша промптов на рабочей станции:** на нашем 5-серверном стенде (`davinci-resolve` `37`/`39 780` + `libtv` `70`/`38 413` + `chrome-devtools` `33`/`9 165` + `editroom` `44`/`8 502` + `gbrain` `9`/`3 471` = **193 инструмента / 99 331 токен/ход → 387 в свёрнутом виде, `-99,6 %`**) добавление несвёрнутого Playwright выносит старт за `105k` токенов, тогда как под `mcp-diet` единый каталог остаётся фиксированным на `387` токенах/ход.

### Слой 2: раздувание ARIA-дерева и скриншотов в `tools/call`
Главный множитель расходов Playwright работает на **втором слое (`tools/call`)** при пошаговых E2E-сценариях:

- **Дампы `browser_snapshot`:** Playwright заменяет хрупкие CSS-селекторы структурированными ARIA-снимками. На современных дашбордах, лентах или интернет-магазинах один нефильтрованный вызов `browser_snapshot` — особенно с `boxes: true` — добавляет в переписку **10 000–35 000+ токенов** YAML/markdown-узлов, которые затем повторяются на каждом ходу.
- **Встроенные скриншоты и сетевые водопады:** вызов `browser_take_screenshot` без `filename` отправляет изображение прямо в контекст, а `browser_network_requests` (`static: true`) или `browser_console_messages` (`all: true`) засоряют историю запросами статики.

**Три встроенных ограничителя Layer 2 в Playwright:** `@playwright/mcp` даёт агентам сильные штатные средства экономии:
1. **`browser_find` вместо `browser_snapshot`:** поиск по `text` или `regex` без выгрузки всего дерева (`` `"cheaper than capturing the whole snapshot"` ``).
2. **Ограничение `depth` и `target` в `browser_snapshot`:** сужение снимка до нужного контейнера `target` и малой глубины `depth` вместо всего `document`.
3. **Выгрузка на диск через `filename` в 8 инструментах:** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot` и `browser_snapshot` принимают параметр `filename` для записи вывода в файл.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Целевой слой | Лицензия и среда | Транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные ограничения для `@playwright/mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Слой 1: схемы | Проприетарный; Anthropic API / Claude Code (`0` прокси-процессов) | `managed-api`, `mcp_toolset` | `defer_loading: true` + серверный regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** на старте | Только Claude (не работает в Cursor, Codex CLI и Antigravity); `0` сжатия снимков на втором слое |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Слой 1: схемы | Apache-2.0; ядро Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Требует нативных бинарников; нет офлайн-аудита сессий на предмет повторов снимков |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Слой 1: схемы + безопасность | MIT; единый Go-бинарник + встроенный Web UI | `stdio`, `streamable-http`, `sse` | Демон BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + карантин TPA + SARIF | Высокая экономия по BM25 (обходит лимиты 40/128) | Удобно изолировать `browser_run_code_unsafe` через подтверждение, но тяжело для одиночных E2E-скриптов; нет сжатия Layer 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Слой 1: изоляция | MIT; Node.js + Docker + БД + Web GUI | `stdio`, `streamable-http`, `sse` | Изолированные Namespaces/Workspaces с переключателями на инструмент и переопределением описаний | Зависит от нарезки Workspace | Удобно выключать `browser_run_code_unsafe` для workspace, но требует Docker/БД и не сворачивает активные инструменты на каждом ходу; замедленная поддержка |
| **[Terse](https://github.com/inth3shadows/terse)** | Слой 2: ответы | MIT; прозрачный Python-прокси (`terse-mcp==0.52.2`) | `stdio` | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты | **59,1 %** на GitHub; **40 %–80 %+** на подробном JSON | **0 %** сжатия схем Слой 1; эффективен на JSON (`browser_network_requests`), слабее на чистом YAML-тексте ARIA |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Слой 1 + лимит `16KB` + аудит | MIT; чистая stdlib Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` токенов/ход), `<0.2ms` BM25, `minify_tool_schema()`, лимит `16KB` + `token-autopsy` | **`93,6 %`** на Playwright (`6 049 → 387`); **`99,6 %`** на 5-серверном стеке (`99 331 → 387`) | **Только `stdio`** (нет Web UI, HTTP или OAuth); нужен Python `>=3.11`; жёсткое усечение `16KB` обрезает крупные `browser_snapshot` вместо сжатия без потерь |

---

## Самоаудит за 60 секунд и матрица выбора сценария

Проверьте, уходит ли бюджет ваших Playwright-сессий на мультисерверный налог Слой 1 или на повтор снимков Слой 2:

```bash
# 1. Замерить стартовый вес схем настроенных stdio-серверов (0 сетевых запросов)
uvx hardfence mcp-audit

# 2. Проверить логи сессий за 7 дней на снежный ком снимков
uvx hardfence autopsy --days 7

# 3. Свернуть Playwright + соседние серверы до 387 токенов/ход (обратимо)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Матрица решений
1. **Одиночные короткие E2E-сессии с `<30` инструментами всего:** можно подключать `@playwright/mcp` напрямую без лишнего поиска, но требуйте от агента использовать `browser_find`, ограничивать `browser_snapshot` через `depth`/`target` и передавать `filename` для скриншотов и трассировок.
2. **Playwright рядом с `chrome-devtools`, `cua-driver`, `github` или `firecrawl`:** сверните весь `stdio`-стек за **`hardfence mcp-diet`** (`387` токенов/ход, `-93,6 %` на Playwright и `-99,6 %` на 5-серверном стеке `99 331 → 387`) или **`mcp-compressor`**.
3. **Корпоративные команды, которым нужно запретить или модерировать `browser_run_code_unsafe`:** используйте поинструментные переключатели **MetaMCP** или подтверждения в **`mcpproxy-go`**.
4. **Пайплайны только на Claude Code:** включите **Anthropic Tool Search (`defer_loading: true`)** без лишних прослоек.

---

## Часто задаваемые вопросы (FAQ)

### 1. Достаточно ли мал `@playwright/mcp` (`6 049` токенов / 25 инструментов), чтобы обойтись без свёртывания?
Если Playwright — ваш **единственный** MCP-сервер в короткой сессии, `6 049` токенов/ход допустимы, а отказ от шага `mcp_discover` снижает задержку. Но как только рядом появляются `github` (`158` инструментов / `48 589` токенов) или `firecrawl` (`39` инструментов / `52 954` токена) либо упирается лимит Cursor в 40 инструментов, свёртывание в `mcp-diet` (`387` токенов/ход, `-93,6 %`) убирает и потолок инструментов, и стартовый раздутый префикс.

### 2. Почему `minify_tool_schema` сжимает Playwright MCP только на `37,5 %` (`6 049 → 3 782`), тогда как `mcp-diet` убирает `93,6 %` (`→ 387`)?
Описания `description` во всех 25 инструментах Playwright весят всего `499` токенов, поэтому обрезка текста даёт мало. Остальной объём сидит в структурных контрактах — `25/25` блоках `annotations` (`716` токенов), вложенных массивах `fields` (`browser_fill_form`) и nullable-объединениях `anyOf` (`browser_emulate_media` сжимается всего на `18,7 %`, с `369` до `300`). Только ленивый поиск (`mcp_discover` + `mcp_invoke`) отвязывает первый ход от всех 25 схем и снижает налог до `387` токенов.

### 3. `browser_find`, `browser_snapshot` или `browser_take_screenshot`: что тратит меньше токенов на втором слое?
Меньше всех тратит `browser_find`, так как запрашивает живое ARIA-дерево по `text` или `regex` без сериализации всей страницы. Далее идёт `browser_snapshot` с ограничениями `target`, `depth` и `boxes: false`. Неограниченный `browser_snapshot` и встроенный `browser_take_screenshot` (без выгрузки в `filename`) расходуют в 10–50 раз больше токенов на последующих ходах.

### 4. Стоит ли сочетать `hardfence mcp-diet` с `Terse` или выгрузкой через `filename` в E2E-сессиях Playwright?
Использование встроенного `filename` в `browser_snapshot`, `browser_take_screenshot`, `browser_network_requests` и `browser_console_messages` — самый чистый первый шаг, так как файлы на диске стоят ноль токенов диалога. Связка `mcp-diet` (защита порогом `16KB`) и выгрузки `filename` закрывает оба слоя; добавлять `Terse` стоит при инспекции больших встроенных JSON-ответов `browser_network_requests`.

---

## Связанные бенчмарки и навигация
- [Сводная таблица 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для браузера, разработки и облака](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Бенчмарк токенов Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` инструмента = `9 165` токенов/ход)
- [Бенчмарк токенов CUA Driver MCP](../tools/cua-driver.md) (`63` инструмента = `63 122` токена/ход)
- [Бенчмарк токенов Firecrawl MCP](../tools/firecrawl.md) (`39` инструментов = `52 954` токена/ход)
- [Индекс бенчмарков на русском](../index.md)
