[English](../../en/tools/cloudflare.md) | [简体中文](../../zh-CN/tools/cloudflare.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк расхода токенов Cloudflare MCP (`cloudflare/mcp-server-cloudflare`): 172 инструмента, структурное раздувание и переход на Code Mode

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на GitHub. На сегодняшний день `hardfence` работает строго по `stdio` (без Web GUI, удалённого Streamable HTTP или OAuth-прокси), требует Python `>=3.11` и применяет жёсткий порог усечения ответов `16KB` (`16 384` байт) вместо сериализации JSON без потерь. Все профили схем можно проверить офлайн через `uvx hardfence mcp-audit`.

> **Источник данных — Извлечение схемы из публичного репозитория (`public_repo_extracted`):** Поскольку живым воркерам Cloudflare MCP требуются токены аккаунта и удалённые OAuth-сессии, все метрики в этом бенчмарке извлечены напрямую из публичного репозитория [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) на коммите `a21972e219289337731a066befb5c66886b9ce7b` (`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`) и рассчитаны детерминированным оценщиком токенов `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Ключевые выводы и снимок бенчмарка

При агрегации по всем доменным воркерам в [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) полный набор Cloudflare экспонирует **172 инструмента** для Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL и URL Scanner.

Этот **каталог из 172 инструментов сжигает `55 112` исходных токенов за ход** (в среднем **`320` токенов на инструмент**) — превышая и **лимит Cursor в 40 инструментов (`4,3×`)**, и **потолок OpenAI/VS Code в 128 инструментов (`1,34×`)**. Примечательно, что раздувание Cloudflare вызвано **не** многословными докстрингами: у `get_http_data` описание длиной всего **29 символов**, но оно потребляет **`1 496` исходных токенов** из-за глубоко вложенных схем массивов, **`584` элементов enum** по каталогу (до `47` значений в одном перечислении) и дублирования сгенерированных Zod метаданных схемы.

| Метрика | Значение | Примечания |
|---|---:|---|
| **Источник данных** | `Извлечение схемы из публичного репозитория` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **Экспонируемые инструменты (`tools/list`)** | `172` | Суммарно по всем доменным воркерам и общим инструментам |
| **Исходный налог схем на старте** | `55 112` ток./ход | Пробивает лимиты 40 (Cursor) и 128 (OpenAI / VS Code) инструментов |
| **Средний вес на инструмент** | `320` ток. | Вызван вложенными массивами, 584 элементами enum и дублированием корневых описаний |
| **Токены после `minify_tool_schema()`** | `30 560` ток. | `-44,5 %`, но всё ещё остаётся 172 инструмента и >30k токенов за ход |
| **Токены прокси (`hardfence mcp-diet`)** | `387` ток./ход | Фиксированное микроядро `mcp_discover` + `mcp_invoke` (**`-99,3 %`**) |
| **Теги диагностики раздувания** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Даже описания на 29 символов достигают ~1 500 токенов |

Для ориентира по рабочей станции: наша 5-серверная эталонная база (`davinci-resolve` `37`/`39 780`, `libtv` `70`/`38 413`, `chrome-devtools` `33`/`9 165`, `editroom` `44`/`8 502`, `gbrain` `9`/`3 471`) суммарно составляла **`193` инструмента = `99 331` токен за ход** до сворачивания в **`387` токенов за ход (`-99,6 %`)**. Один полный пакет `cloudflare/mcp-server-cloudflare` стоит больше половины всей 5-серверной станции — и примечательно, что сама Cloudflare признала этот предел масштабирования, представив новый сервер [`cloudflare/mcp`](https://github.com/cloudflare/mcp), сворачивающий доступ к API в **2-инструментный фасад Code Mode**.

---

## Архитектура, контекст Code Mode и разбор `top_heavy_tools`

Пять самых тяжелых инструментов в `cloudflare/mcp-server-cloudflare` показывают, почему короткое описание больше не гарантирует лёгкую схему:

| Инструмент | Исходные токены | После `minify_tool_schema()` | Эффект минификации | Длина описания | Основной механизм раздувания |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1 997` | `745` | `-62,7 %` | `1 597` символов | JSON-примеры запросов в стиле ClickHouse + глубокая схема `query` |
| `get_bots_data` | `1 506` | `694` | `-53,9 %` | `148` символов | 13 вложенных массивов фильтров (`bot*`, `asn`, `dimension`) + крупные перечисления |
| `get_http_data` | `1 496` | `558` | `-62,7 %` | **`29` символов** | Глубокое дерево массивов и объектов параметров + списки enum по 9 свойствам |
| `get_netflows_data` | `1 477` | `503` | `-65,9 %` | `151` символов | 11 вложенных параметров Radar (`product`, `normalization`, `dimension` и др.) |
| `observability_keys` | `1 385` | `486` | `-64,9 %` | `344` символов | Вложенный объект `keysQuery` + определения перечислений фильтров и наборов ключей |

Разбор извлечённых схем TypeScript/Zod выявляет четыре конкретных источника раздувания:

1. **Структурное раздувание схем без многословных описаний:** `get_http_data` доказывает, что лаконичный текст не спасает при глубоком дереве параметров. При описании длиной всего `29` символов 9 его свойств с массивами и перечислениями (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`) раздувают определение до `1 496` исходных токенов (`558` после минификации). По всему каталогу перечисления вносят **`584` элемента enum** (максимальная длина одного enum — **`47`**), а эндпоинты Radar копируют одинаковые позиционные описания параметров в 17–34 инструментах.
2. **46 дублированных корневых строк `inputSchema.description`:** в **46 из 172 инструментов** (например, `auditlogs_by_account_id`, `search` и `ai_search`) корневое поле `inputSchema.description` дословно дублирует описание последнего свойства (например, `Pagination cursor for fetching the next set of results.` или `Query to search for. Can be a URL, a title, or a snippet.`), заставляя дважды оплачивать один и тот же текст внутри одного JSON-объекта.
3. **Жёсткие лимиты числа инструментов и предел минификации:** `minify_tool_schema()` сокращает `55 112 → 30 560` токенов (`-44,5 %`), но всё равно оставляет **172 инструмента** в `tools/list` и **>30 500 токенов за ход** на каждом 1-м ходу. Ни Cursor (`40` инструментов), ни OpenAI/VS Code (`128` инструментов) не способны зарегистрировать полный неразделённый набор без прокси обнаружения, разбивки по воркерам или нового 2-инструментного сервера Cloudflare Code Mode.
4. **Почему `cloudflare/mcp` перешёл на 2-инструментный Code Mode:** новая архитектура `cloudflare/mcp` приходит к тому же выводу, что и сворачивание через прокси Layer 1: выставить крошечный фиксированный фасад (`search` + `execute` в Code Mode, аналогично `mcp_discover` + `mcp_invoke` на `387` токенах за ход) вместо выгрузки 172 схем в каждый префикс промпта.

---

## Двухуровневая механика стоимости: перечисления Radar против HAR- и HTML-ответов

### Layer 1: разрастание воркеров и множители промахов кэша
Команды обычно ставят воркеры Cloudflare вместе с [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md) или [Docker MCP](../tools/docker.md). Даже при подключении лишь части приложений из `cloudflare/mcp-server-cloudflare` (Workers + Browser Rendering + Radar + Audit Logs) вы быстро переходите порог в 40+ инструментов и 15k–30k токенов. Любая 5-минутная пауза при сборке Workers, проверке DNS или обходе страниц в Browser Rendering сбрасывает кэш промпта — заново выставляя счёт за весь стартовый блок схем на следующем ходу.

### Layer 2: снежный ком ответов `tools/call` (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
Стоит агенту вызвать инструменты наблюдаемости или браузера Cloudflare, как Layer 2 взрывает контекст намного быстрее, чем Layer 1:
- **Browser Rendering и URL Scanner:** `get_url_html_content`, `get_url_markdown`, `get_url_snapshot` и `get_url_scan_har` могут сбрасывать целые DOM-деревья, base64-ресурсы или полные трассировки HTTP Archive (HAR) — легко превышая десятки и сотни килобайт за один вызов.
- **Audit Logs и логи Workers:** `auditlogs_by_account_id` принимает `limit` до **`1000`** записей за вызов, а `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs` и `get_post` возвращают крупные JSON-массивы логов, собранные скрипты воркеров или полный HTML, который переигрывается на каждом ходу вплоть до сжатия.

---

## Сравнительная матрица 6 решений для рабочих процессов Cloudflare MCP

| Решение | Основная цель | Лицензия / среда | Транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные компромиссы для команд Cloudflare |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: схемы | Проприетарная; Anthropic API / Claude Code (`0` прокси-процессов) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязано к Claude API / Claude Code; не устраняет лимиты 40 Cursor и 128 OpenAI; нет сжатия Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: схемы | Apache-2.0; ядро Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; настраиваемое сжатие + опция `--shrinkfit` (>20k символов) | **70 %–97 %** на старте | Требует нативного бинарника Rust/PyO3/napi-rs; нет офлайн-аудита счетов сессий и диагностики срывов кэша |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: схемы + безопасность | MIT; бинарник Go + встроенный Web UI | `stdio`, `streamable-http`, `sse` | Демон BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + карантин TPA + SARIF | Высокое сокращение BM25 (чисто обходит лимиты 40/128) | Демон и согласования карантина добавляют вес в эксплуатации; нет сжатия JSON Layer 2 без потерь |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: изоляция серверов | MIT; Node.js + Docker Compose + БД + Web GUI | `stdio`, `streamable-http`, `sse` | Изолированные Namespaces/Workspaces + переключатели инструментов и переопределения | Зависит от ручной разбивки воркеров | Нужны Docker/БД; **нет BM25-сворачивания за ход** внутри пространства Cloudflare; отмечены задержки сопровождения |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: ответы инструментов | MIT; Python (`terse-mcp==0.52.2`) прозрачный прокси | `stdio` | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + межкадровые дельты | **59,1 %** на ответах GitHub API; **40 %–80 %+** на подробном JSON | **0 %** сокращения Layer 1 (все 172 инструмента и 55 112 токенов остаются на старте); нужно ставить за прокси Layer 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит | MIT; чистая стандартная библиотека Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` ток./ход), `<0.2ms` BM25, `minify_tool_schema()`, усечение `16KB` + `token-autopsy` | **`99,3 %`** на Cloudflare (`55 112 → 387`); **`99,6 %`** на 5-серверной базе (`99 331 → 387`) | **Только `stdio`** (не может напрямую оборачивать удалённые OAuth/Streamable HTTP воркеры Cloudflare); Python `>=3.11`; жёсткое усечение `16KB` |

### Критический нюанс транспорта: удалённый Cloudflare OAuth против локального `stdio`
Многие приложения Cloudflare MCP работают как **удалённые воркеры Streamable HTTP / SSE с OAuth** (`mcp-remote` или прямые удалённые URL). Это различие напрямую определяет, какой оптимизатор подойдёт:
- **Ограничение `hardfence` (только `stdio`):** поскольку `hardfence` поддерживает исключительно локальные `stdio`-серверы (записи `"command"` в `.mcp.json`), он чисто работает при запуске локальных `stdio`-серверов или мостов через подпроцессы `mcp-remote`, **но не может нативно терминировать удалённый Streamable HTTP или обрабатывать потоки OAuth**.
- **Где выигрывают `mcp-compressor` и `mcpproxy-go`:** оба нативно поддерживают **`streamable-http` и `sse`** (`mcp-compressor` также напрямую работает с OAuth), что делает их правильным выбором для размещённых эндпоинтов Cloudflare MCP, а `--shrinkfit` (>20k символов) или `Terse` помогают укротить гигантские HAR- и лог-ответы.

---

## Самоаудит CLI за 60 секунд и матрица решений

Проверьте локальный `.mcp.json` или конфиг Cursor/Claude офлайн за 60 секунд:

```bash
# 1. Замер стартовых токенов схем по каждому настроенному stdio MCP-серверу
uvx hardfence mcp-audit

# 2. Проверка истории сессий на срывы Prompt Cache против гигантских ответов
uvx hardfence autopsy --days 7

# 3. Сворачивание локальных stdio-каталогов за фиксированным 387-токенным микроядром (обратимо)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Матрица решений для команд Cloudflare
1. **Подключение напрямую к новому серверу `cloudflare/mcp` в режиме Code Mode:** вы уже получаете 2-инструментный фасад; сфокусируйтесь на сужении запросов и ограничении ответов Layer 2.
2. **Подключение к удалённым Streamable HTTP / OAuth воркерам Cloudflare (`cloudflare/mcp-server-cloudflare`):** используйте **Atlassian `mcp-compressor`** (HTTP + OAuth + `--shrinkfit`) или **`mcpproxy-go`** (HTTP/SSE + карантин TPA + обход лимитов 40/128).
3. **Запуск локальных `stdio`-стеков Cloudflare + Docker + AWS в Cursor / Claude / Codex:** используйте **`hardfence mcp-diet`** (`55 112 → 387` ток./ход, `-99,3 %`) плюс `token-autopsy` для отлова срывов кэша и гигантских ответов `get_url_*` / `auditlogs`.
4. **Выгрузка крупных табличных JSON наблюдаемости и аудита (`query_worker_observability`, `auditlogs_by_account_id`):** поставьте **Terse** под прокси Layer 1 для сжатия ответов на 40 %–80 %+ без потерь.
5. **Работа исключительно в Claude Code:** включите **Anthropic Tool Search (`defer_loading: true`)** без лишних процессов.

---

## Часто задаваемые вопросы (FAQ)

### 1. Как `get_http_data` может стоить 1 496 токенов, если его описание всего 29 символов?
Потому что стоимость токенов в `cloudflare/mcp-server-cloudflare` формирует **структура схемы, а не текст**. `get_http_data` определяет 9 глубоко вложенных параметров с массивами и перечислениями (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`), внося вклад в `584` элемента enum каталога (до `47` значений в одном enum) и набирая `1 496` исходных токенов (`558` после минификации).

### 2. Почему `minify_tool_schema()` сократила Cloudflare только на 44,5 % (`55 112 → 30 560`)?
Минификация вырезает длинные описания (вроде руководства на `1 597` символов у `query_worker_observability`) и чистит `46` дублированных корневых полей `inputSchema.description`, но сохраняет вложенные структуры параметров, списки enum и все **172 записи инструментов** — оставляя >30k токенов за ход и по-прежнему ломая лимиты `40` инструментов Cursor и `128` функций OpenAI/VS Code.

### 3. Может ли `hardfence` проксировать удалённые OAuth-воркеры Cloudflare MCP?
Напрямую по HTTP/OAuth — нет: `hardfence mcp-diet` сегодня работает строго только по **`stdio`**. Если вы подключаетесь к размещённым воркерам Cloudflare по Streamable HTTP/SSE с OAuth (без локального `stdio`-моста вроде `mcp-remote`), выбирайте **`mcp-compressor`** или **`mcpproxy-go`**.

### 4. Какие инструменты Cloudflare MCP быстрее всего переполняют контекст Layer 2?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id` (до `limit: 1000`), `query_worker_observability`, `workers_get_worker_code` и `workers_builds_get_build_logs`. Держите `limit` минимальным, предпочитайте Markdown вместо сырого HTML/HAR там, где возможно, и применяйте `--shrinkfit`, `Terse` или порог ответа `16KB` в `mcp-diet`.

---

## Связанные бенчмарки и навигация
- [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Бенчмарк AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Бенчмарк Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Бенчмарк Docker MCP (`ckreiling/mcp-server-docker`)](../tools/docker.md)
