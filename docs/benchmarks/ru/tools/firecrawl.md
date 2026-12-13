[English](../../en/tools/firecrawl.md) | [简体中文](../../zh-CN/tools/firecrawl.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов Firecrawl MCP (`firecrawl-mcp`): 39 инструментов, 52 954 токена/ход и почему `outputSchema` съедает 43,2 % старта

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse — оцениваются объективно с их реальной архитектурой, сильными сторонами и компромиссами, наряду с ограничениями `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` / `16 384 B`). Все цифры схем воспроизводятся офлайн через `uvx hardfence mcp-audit`.

> **Источник данных — Локальный замер на рабочей станции (`local_measured`):** Все метрики получены через **Локальный замер на рабочей станции** по каналу `stdio` при выполнении `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`39` живых авторизованных инструментов в `tools/list`; без API-ключа сервер отдаёт меньшее подмножество) с расчётом по детерминированной формуле `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Исполнительное резюме и сводка замеров

Многие подключают `firecrawl-mcp`, ожидая пару простых функций веб-скрапинга, и сталкиваются с шокирующим счётом на первом ходу. На **39 экспонированных инструментах** живой ответ `tools/list` по `stdio` потребляет **52 954 исходных токена за ход** — в среднем **1 358 токенов на один инструмент**. Это **наивысшая плотность на инструмент** среди всех браузерных и веб-экстракторных серверов нашего бенчмарка: выше, чем у [CUA Driver MCP](../tools/cua-driver.md) (`1 002` токена на инструмент), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`278` токенов на инструмент), [Playwright MCP](../tools/playwright.md) (`242` токена на инструмент) и даже [GitHub MCP](../tools/github.md) (`158` инструментов = `48 589` токенов, `308` токенов на инструмент).

Главный виновник — не входные параметры, а **`outputSchema`**. Каждый из `39/39` инструментов Firecrawl несёт исчерпывающее описание выходной схемы на **`22 865` токенов (`43,2 %` всего сервера)**, плюс `8 569` токенов прозы `description` и `1 300` токенов `annotations`. Хотя Firecrawl помечает 4 основных инструмента тегом `_meta: {"anthropic/alwaysLoad": true}` в расчёте на отложенную загрузку Anthropic, обычные `stdio`-клиенты (Cursor, Codex CLI, Antigravity) игнорируют этот флаг и загружают все `52 954` токена на первом ходу. Свёртывание `firecrawl-mcp` через `hardfence mcp-diet` снижает весь каталог из 39 инструментов до **387 токенов/ход (`-99,3 %`)**.

| Метрика | Измеренное значение | Технический контекст |
|---|---:|---|
| **Источник данных** | **Локальный замер на рабочей станции** | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`stdio`, `39` авторизованных инструментов) |
| **Экспонировано инструментов (`tools/list`)** | `39` | 5 групп: скрапинг/краулинг, Alexandria, мониторы/задачи, биомедицина, вертикали |
| **Исходный налог схемы (`raw_tokens`)** | `52 954` токенов/ход | `22 865` токенов `outputSchema` (`43,2 %`) + `8 569` описаний + `1 300` `annotations` |
| **Средний вес на один инструмент** | `1 358` токенов | Рекордная плотность среди браузерных и веб-серверов категории 2A |
| **Сжатая схема (`minified_tokens`)** | `16 174` токена | **`-69,5 %`** через `minify_tool_schema()` (удаляет `outputSchema`, `annotations`, `_meta` и текст) |
| **Свёрнутый прокси (`hardfence mcp-diet`)** | `387` токенов/ход | **`-99,3 %`** (микроядро `mcp_discover` + `mcp_invoke`) |
| **Теги раздувания (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `39/39` блоков `outputSchema` + 5 продуктовых линеек в одном сервере |

---

## Анатомия схемы, 5 кластеров и разбор `top_heavy_tools`

Снимок `firecrawl-mcp` с активным ключом объясняет, почему «веб-скрапер» вырос до `52 954` токенов — пакет объединяет **пять разных продуктовых направлений** в одном `stdio`-каталоге:

1. **Ядро скрапинга, краулинга и агента (`11` инструментов):** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Семантическая библиотека Alexandria и отзывы (`5` инструментов):** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **Мониторы и планировщик (`12` инструментов):** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **Биомедицинские и научные исследования (`5` инструментов):** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **Вертикальный поиск и обогащение (`6` инструментов):** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

Поскольку все `39/39` инструментов несут `annotations` (`1 300` токенов) и огромные `outputSchema` (`22 865` токенов), рейтинг самых тяжёлых определений возглавляют инструменты даже с минимальным числом аргументов:

| Место | Инструмент | Исходные токены | После сжатия | Сокращение | Главный источник веса |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3 562` | `535` | `-85,0 %` | `14` входных полей; **`outputSchema` = `2 525` токенов (`70,9 %` инструмента!)** |
| 2 | `firecrawl_search` | `3 114` | `1 367` | `-56,1 %` | `15` входных полей, включая вложенные `scrapeOptions`, `jsonOptions`, `screenshotOptions`, объединение `sources`, enum `categories`; `description` = `545`; `outputSchema` = `420` |
| 3 | `firecrawl_research_lookup_protein` | `2 987` | `164` | **`-94,5 %`** | Всего **2** входных аргумента (`protein`, `organism`)! **`outputSchema` = `2 246` токенов** + `description` = `450` |
| 4 | `shopping_search` | `2 918` | `513` | `-82,4 %` | `13` входных полей; **`outputSchema` = `1 980` токенов (`67,9 %` инструмента!)** |
| 5 | `firecrawl_scrape` | `2 701` | `843` | `-68,8 %` | `23` входных поля (`formats` из 11 enum, `actions[]` из 9 типов, `screenshotOptions`, `pdfOptions`, `location`, `profile`, `proxy`); `outputSchema` = `1 350` |

Показателен №3 `firecrawl_research_lookup_protein`: даже если агент хочет просто скачать страницу документации, он платит на первом ходу **`2 987` токенов** ради контракта ответа поиска белков (`2 246` токенов `outputSchema`), который сжимается на `94,5 %` до `164` токенов, как только `minify_tool_schema()` удаляет `outputSchema` и лишнюю прозу.

---

## Двухуровневая модель затрат: почему `anthropic/alwaysLoad` не спасает `stdio`-клиентов

### Слой 1: слепое пятно `_meta["anthropic/alwaysLoad"]` и мультисерверное наложение
Внутри `firecrawl-mcp` ровно четыре инструмента (`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`) задают `_meta: {"anthropic/alwaysLoad": true}`, рассчитывая на серверную отложенную загрузку Anthropic для остальных 35 инструментов.

Однако **стандартные `stdio`-клиенты игнорируют `_meta["anthropic/alwaysLoad"]`.** В Cursor, Codex CLI, Antigravity и обычных MCP-хостах все `39` инструментов (`52 954` токена) грузятся на первом ходу целиком — сразу подводя Cursor вплотную к лимиту в 40 инструментов. Если объединить `firecrawl` (`52 954` токена) с [GitHub MCP](../tools/github.md) (`158` инструментов / `48 589` токенов) или с нашим базовым 5-серверным стеком (`davinci-resolve` `37`/`39 780` + `libtv` `70`/`38 413` + `chrome-devtools` `33`/`9 165` + `editroom` `44`/`8 502` + `gbrain` `9`/`3 471` = **193 инструмента = 99 331 токен/ход → 387 токенов/ход в свёрнутом виде, `-99,6 %`**), несвёрнутый контекст мгновенно превышает 100k–150k токенов.

### Слой 2: раздувание Markdown-краулинга и умножение через `scrapeOptions` в `tools/call`
Расход на **втором слое (`tools/call`)** в Firecrawl резко возрастает при отсутствии ограничений:
- **Раздувание `formats` в `firecrawl_scrape`:** запрос `rawHtml` или `html` вместе с `markdown` и `links` увеличивает ответ в `3–10` раз за счёт меню навигации, встроенных SVG и тегов `<script>` — и всё это повторяется на каждом ходу.
- **`scrapeOptions` внутри `firecrawl_search`:** сама схема Firecrawl предупреждает, что включение `scrapeOptions` при поиске загружает и тарифицирует полные страницы для **каждого** результата выдачи, превращая один поиск в 5–10 полных сайтов в истории чата.
- **Неограниченный `firecrawl_crawl`:** обход дерева документации без жёстких `limit` и `maxDiscoveryDepth` затягивает десятки Markdown-страниц.

**Серверный лимит vs. клиентские предохранители:** в `outputSchema` для `firecrawl_scrape` описан серверный `inlineTokenBudget` (`delivery: "retained"` с `workspaceId`), но на практике ответы по `10KB–50KB` свободно проходят в контекст и накапливаются в истории. Всегда задавайте `onlyMainContent: true`, `formats: ["markdown"]`, отключайте `scrapeOptions` при первичном поиске `firecrawl_search` и используйте барьер `16KB` (`16 384 B`) в `hardfence` или сжатие `Terse` на табличных вертикалях.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Целевой слой | Лицензия и среда | Транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные ограничения для `firecrawl-mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Слой 1: схемы | Проприетарный; Anthropic API / Claude Code (`0` прокси-процессов) | `managed-api`, `mcp_toolset` | `defer_loading: true` + серверный regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** на старте | Учитывает `anthropic/alwaysLoad` внутри Claude, но не даёт защиты в Cursor/Codex CLI/Antigravity и `0` сжатия краулинга Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Слой 1: схемы | Apache-2.0; ядро Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Требует скомпилированных бинарников; `--shrinkfit` ограничивает страницы >20 000 символов, но нет офлайн-аудита `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Слой 1: схемы + безопасность | MIT; единый Go-бинарник + встроенный Web UI | `stdio`, `streamable-http`, `sse` | Демон BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + карантин TPA + SARIF | Высокая экономия по BM25 (обходит лимиты 40/128) | Надёжный TPA-карантин при смешивании скрейперов с недоверенными MCP, но демон тяжелее в настройке; нет сжатия Layer 2 без потерь |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Слой 1: изоляция | MIT; Node.js + Docker + БД + Web GUI | `stdio`, `streamable-http`, `sse` | Изолированные Namespaces/Workspaces с переключателями на инструмент и переопределением метаданных | Зависит от нарезки Workspace | Позволяет вручную отключить биомедицинские/мониторные инструменты в GUI, но требует Docker/БД и не сворачивает активные схемы на каждом ходу; замедленная поддержка |
| **[Terse](https://github.com/inth3shadows/terse)** | Слой 2: ответы | MIT; прозрачный Python-прокси (`terse-mcp==0.52.2`) | `stdio` | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты | **59,1 %** на GitHub; **40 %–80 %+** на подробном JSON | **0 %** сжатия первого слоя (`52 954` токена на старте остаются); силён на JSON-списках (`jobs_search`, `people_company_search`), слаб на сплошном Markdown |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Слой 1 + лимит `16KB` + аудит | MIT; чистая stdlib Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` токенов/ход), `<0.2ms` BM25, `minify_tool_schema()`, лимит `16KB` + `token-autopsy` | **`99,3 %`** на Firecrawl (`52 954 → 387`); **`99,6 %`** на 5-серверном стеке (`99 331 → 387`) | **Только `stdio`** (нет Web UI, HTTP или OAuth); нужен Python `>=3.11`; жёсткое усечение `16KB` отрезает хвост длинных страниц без пагинации |

---

## Самоаудит за 60 секунд и матрица выбора сценария

Проверьте офлайн, что именно съедает бюджет — схема `firecrawl-mcp` на `52 954` токена или ответы `firecrawl_scrape` / `firecrawl_search`:

```bash
# 1. Измерить стартовый налог Firecrawl офлайн (0 сетевых вызовов со стороны hardfence)
uvx hardfence mcp-audit

# 2. Проверить расходы за 7 дней (налог схем vs. повтор скачанных страниц)
uvx hardfence autopsy --days 7

# 3. Свернуть все 39 инструментов Firecrawl за микроядро на 387 токенов (обратимо)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Матрица решений
1. **Использование Firecrawl в Cursor, Codex CLI, Antigravity или мультисерверных стеках:** оберните `firecrawl-mcp` в **`hardfence mcp-diet`** (`52 954 → 387` токенов/ход, **`-99,3 %`**) или **`mcp-compressor`**. Это сразу уберёт `22 865` токенов `outputSchema` с первого хода и освободит слоты для `playwright` (`25` инструментов = `6 049` токенов), `chrome-devtools` (`33` инструмента = `9 165` токенов) или `github` (`158` инструментов = `48 589` токенов).
2. **Тяжёлые JSON-запросы к вертикалям (`jobs_search`, `shopping_search`, `people_company_search`):** поставьте **Terse** под прокси первого слоя, чтобы сжимать повторяющиеся поля JSON на `40 %–80 %+` без усечения на `16KB`.
3. **Интерактивные JS-приложения, требующие кликов DOM, авторизации или живой отладки:** берите [Playwright MCP](../tools/playwright.md) (`25` инструментов / `6 049` токенов) или [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` инструмента / `9 165` токенов) вместо облачного скрапинга.
4. **Команды только на Claude Code:** включите **Anthropic Tool Search (`defer_loading: true`)**, который нативно учитывает `anthropic/alwaysLoad`.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `firecrawl-mcp` весит в среднем 1 358 токенов на один инструмент (`52 954` за 39 инструментов) — даже больше, чем `cua-driver`?
Firecrawl объединяет пять независимых линеек (краулинг, библиотека Alexandria, мониторы/задачи, биомедицина и поиск людей/вакансий/товаров) и прикрепляет подробные `outputSchema` ко **всем 39/39 инструментам** (`22 865` токенов = `43,2 %` всего веса) плюс `8 569` токенов прозы `description`. Для сравнения: [CUA Driver MCP](../tools/cua-driver.md) содержит `outputSchema` на `34/63` инструментах (`1 002` токена на инструмент), а [GitHub MCP](../tools/github.md) в среднем занимает всего `308` токенов на инструмент при `158` инструментах.

### 2. Почему `firecrawl_research_lookup_protein` стоит 2 987 токенов при всего двух аргументах (`protein` и `organism`)?
Его входная схема крошечная, но одна только `outputSchema` занимает **`2 246` токенов**, а `description` — **`450` токенов**. Поскольку `minify_tool_schema()` удаляет `outputSchema` и сокращает описания, этот инструмент сжимается на **`94,5 %`** (`2 987 → 164` токена), а `mcp-diet` полностью убирает его с первого хода (`387` токенов/ход на все 39 инструментов).

### 3. Защищает ли метатег `anthropic/alwaysLoad` пользователей Cursor, Codex CLI или Antigravity от налога 52 954 токена?
Нет. Поле `_meta: {"anthropic/alwaysLoad": true}` (на `firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search` и `alexandria_library_read`) является подсказкой только для среды Anthropic. Стандартные `stdio`-клиенты игнорируют `_meta` и загружают все `39` инструментов (`52 954` токена) на первом ходу.

### 4. Как `onlyMainContent`, отказ от `scrapeOptions` в `firecrawl_search` и порог `16KB` в `hardfence mcp-diet` останавливают раздувание Layer 2?
Установка `onlyMainContent: true` и `formats: ["markdown"]` отсекает навигацию HTML и скрипты до попадания в историю; отключение `scrapeOptions` при первичном поиске `firecrawl_search` не даёт скачивать по 5–10 полных сайтов за запрос; а барьер `16KB` (`16 384 B`) в `hardfence mcp-diet` страхует от случайных лавинообразных дампов `firecrawl_crawl`.

---

## Связанные бенчмарки и навигация
- [Сводная таблица 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- [Обзор MCP для браузера, разработки и облака](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Бенчмарк токенов Playwright MCP](../tools/playwright.md) (`25` инструментов = `6 049` токенов/ход)
- [Бенчмарк токенов Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` инструмента = `9 165` токенов/ход)
- [Бенчмарк токенов GitHub MCP](../tools/github.md) (`158` инструментов = `48 589` токенов/ход)
- [Индекс бенчмарков на русском](../index.md)
