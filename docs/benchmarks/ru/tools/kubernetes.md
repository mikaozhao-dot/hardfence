[English](../../en/tools/kubernetes.md) | [简体中文](../../zh-CN/tools/kubernetes.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк стоимости токенов Kubernetes MCP: 23 инструмента по умолчанию (7 094 ток./ход), опциональные наборы и раздувание объектов API

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории, а все локальные замеры можно воспроизвести офлайн с помощью `uvx hardfence mcp-audit`.

`containers/kubernetes-mcp-server` — это высокопроизводительный Go-сервер MCP для инспекции кластеров, чтения логов подов, проверки метрик ресурсов и применения манифестов. В конфигурации по умолчанию (`["core", "config"]`) он регистрирует **23 инструмента суммарным весом 7 094 исходных входных токена за ход**. Однако стоит включить опциональные наборы инструментов (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`), как каталог вырастает на **43+ дополнительных инструмента (итого `66+`)** — немедленно пробивая лимит Cursor в `40` инструментов и вбрасывая в историю диалога массивные JSON-дампы Kubernetes API (`managedFields`, `last-applied-configuration` и неограниченные потоки `pods_log`).

---

## Источник данных и сводка бенчмарка

- **Источник данных:** **Извлечение схемы из публичного репозитория** (`public_repo_extracted`)
- **Основание замера (`evidence_ref`):** [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **Детерминированная формула подсчёта токенов:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Примечание о составе наборов:** Извлечены включённые по умолчанию наборы инструментов `["core", "config"]` (`23` инструмента согласно `pkg/config/config.go`). Включение опциональных наборов (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) добавляет ещё `43+` инструмента.

| Метрика | Значение | Примечания |
| :--- | ---: | :--- |
| **Экспонируемые инструменты (`tool_count`)** | **23** | По умолчанию `["core", "config"]`; расширяется до `66+` при включении опциональных наборов |
| **Исходный вес схем (`raw_tokens`)** | **7 094** ток./ход | `31 754` байт исходного UTF-8 JSON на 1-м ходу |
| **Средний вес (`avg_tokens_per_tool`)** | **308** ток./инструмент | Сформирован дублированием корневых и свойственных описаний и regex-шаблонов |
| **Вес после `minify_tool_schema()` (`minified_tokens`)** | **3 818** ток./ход | **`-46,2 %`** через `minify_tool_schema()` даже при полном отсутствии `outputSchema` |
| **Вес микроядра прокси (`folded_tokens`)** | **387** ток./ход | Микроядро `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Итоговое снижение на 1-м ходу (`reduction_pct`)** | **-94,5 %** | `7 094 -> 387` токенов за ход (ещё сильнее при активных опциональных наборах) |
| **Теги диагностики раздувания (`bloat_tags`)** | `Verbose prose` | Дублирование корня и свойств плюс повторяющиеся блоки `fieldSelector`/`limit`/`continue` |

В многосерверном облачном или DevOps-стеке — аналогично нашему эталонному 5-серверному профилю рабочей станции (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 инструмента, 99 331 ток./ход → 387 после сворачивания, `-99,6 %`**, или `comfy-mcp` `39` инструментов ≈ `19 341` ток./ход) — Kubernetes (`7 094` токена по умолчанию, `~20k+` с опциональными наборами) складывается с Docker, AWS, Azure и GitHub в тяжёлый стартовый префикс.

---

## Почему Kubernetes MCP сжигает контекст: двухуровневый разбор затрат

### Layer 1: дублирование корня/свойств и повторяющаяся проза пагинации

Анализ `23` извлечённых определений Go-инструментов выявляет любопытную особенность схемы. `containers/kubernetes-mcp-server` генерирует **`0/23` `outputSchema`**, **`0/23` `annotations`** и **`0/23` `_meta`** — но при этом `minify_tool_schema()` всё равно убирает **46,2 % (`7 094 -> 3 818` токенов)**. Почему?

1. **Дублирование строк `description` и `pattern` на корне `inputSchema` (`depth=0`) и внутри `properties.*` (`depth=1`):** в таких инструментах, как `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list` и `resources_list`, генератор Go-схем поднимает `description` и regex-шаблон валидации (например, `` `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$` ``) на корневой объект `inputSchema`, *одновременно* оставляя ровно те же строки внутри `properties.*`.
2. **Повторяющиеся эссе про `fieldSelector`, `limit` и `continue` (`1 273` токена описаний):** семь инструментов списков и метрик (`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`) повторяют одинаковую многострочную документацию про `limit` (`max_backend_response_bytes`), непрозрачные курсоры пагинации `continue` и ссылки `kubernetes.io/docs/.../field-selectors/`.
3. **Обрыв на 40 инструментах при включении опциональных наборов (`23 -> 66+`):** активация `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol` и `kcp` добавляет `43+` инструмента, выталкивая `tools/list` за порог `40` инструментов Cursor и удваивая-утраивая расход на 1-м ходу.

#### Топ-5 самых тяжелых инструментов в `containers/kubernetes-mcp-server` (по умолчанию `core` + `config`)

| Место | Инструмент | Исходные токены | После `minify_tool_schema()` | Структурная причина |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | Дублированный `pattern` корня/свойств + проза `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` |
| 2 | `pods_top` | **545** | **278** | Дублированные regex и описания корня/свойств + параметры `all_namespaces`/`namespace`/`name`/`label_selector` |
| 3 | `pods_list_in_namespace` | **521** | **257** | Дублированный перечень поддерживаемых полей `fieldSelector` + эссе по пагинации `limit`/`continue` |
| 4 | `pods_list` | **519** | **221** | То же повторение `fieldSelector`/`labelSelector`/`limit`/`continue` по всем namespace |
| 5 | `events_list` | **477** | **220** | Дублированное корневое описание `namespace` + список из 11 полей `fieldSelector` + `limit`/`continue` |

### Layer 2: `managedFields`, `last-applied-configuration` и дампы логов (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

Потери Kubernetes MCP на **Layer 2 (вывод `tools/call`)** особенно опасны при отладке продакшен-кластеров:
- **Раздутые API-объекты:** `pods_list`, `pods_list_in_namespace`, `pods_get` и `resources_list` возвращают сырые ресурсы YAML/JSON Kubernetes с `metadata.managedFields` (часто длиннее всей спецификации контейнера), `status.conditions` и гигантскими аннотациями `kubectl.kubernetes.io/last-applied-configuration`. Список из `50` подов в нагруженном namespace легко вбрасывает `40 000–120 000+` токенов за один ответ.
- **Неограниченные выборки и потоки логов:** сама схема предупреждает, что пропуск `limit` или передача `limit: 0` пытается вернуть всё (`fails if the response exceeds max_backend_response_bytes`). Для логов `nodes_log` использует `tailLines` (`Optional, 0 means all logs`), а `pods_log` — `tail` (`Optional, default: 100`): передача `nodes_log(tailLines=0)` или слишком большого `pods_log(tail=...)` способна сбросить мегабайты вывода kubelet или crashloop прямо в историю диалога.

---

## Объективное сравнение 6 решений для сокращения токенов MCP

| Решение | Основная цель | Лицензия и ссылка | Среда и транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: схемы | Проприетарная ([документация Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Серверный Anthropic API / Claude Code (`0` локальных прокси); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязано к Anthropic API и Claude Code; **не защищает от дампов `pods_list` / `pods_log` на Layer 2** |
| **Atlassian Labs `mcp-compressor`** | Layer 1: схемы | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Ядро на Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Фасад `get_tool_schema` + `invoke_tool` + опция `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте; `--shrinkfit` режет ответы >20k | Зависимости Rust/PyO3/napi-rs; удобен для удалённого `kubernetes-mcp-server` по HTTP; нет офлайн-аудита сессий |
| **`mcpproxy-go`** | Layer 1: схемы + безопасность | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Скомпилированный бинарный файл Go (+ Web UI / трей macOS); `stdio`, `streamable-http`, `sse` | Локальный BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + карантин TPA и SARIF | Высокое сокращение BM25 (обходит лимиты 40/128) | Демон и подтверждения карантина добавляют операционный вес; нет сжатия JSON Layer 2 без потерь |
| **MetaMCP** | Layer 1: изоляция | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + БД + Web GUI; `stdio`, `streamable-http`, `sse` | Изоляция серверов в Namespaces/Workspaces с ручным включением инструментов | Зависит от ручной разбивки | Требует Docker/Node.js и БД; нет BM25-сворачивания за ход внутри рабочего пространства; отмечены задержки сопровождения |
| **Terse** | Layer 2: ответы | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`), прозрачный `stdio`-прокси | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты | **59,1 %** на GitHub API; **40 %–80 %+** на повторяющемся JSON | Отлично сжимает повторяющиеся массивы `pods_list` / `events_list`, **но не сворачивает схемы Layer 1** и слабее помогает с неструктурированным текстом `pods_log` |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Чистая стандартная библиотека Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов); `stdio` | `mcp_discover` + `mcp_invoke` (`387` ток./ход) через `<0.2ms` BM25 + `minify_tool_schema()` + лимит `16KB` + `token-autopsy` | **94,5 %** на K8s (`7 094 -> 387`); **99,6 %** на 5-серверной станции (`99 331 -> 387`) | **Только `stdio`** (не умеет проксировать удалённый внутрикластерный HTTP/SSE `kubernetes-mcp-server`); требует **Python >=3.11**; жёсткое усечение **`16KB`** обрезает длинные списки подов и логи вместо сериализации Terse |

### Удалённый кластерный HTTP против локального `kubeconfig` `stdio`

Поскольку `containers/kubernetes-mcp-server` может работать как **локально по `stdio`** (читая ваш `~/.kube/config`), так и **удалённо по Streamable HTTP/SSE** внутри кластера или на бастион-хосте, выбирайте по транспорту:
- **Локальный режим `stdio`:** `hardfence mcp-diet` сворачивает `23` (или `66+`) инструмента до `387` токенов за ход (`-94,5 %`) и ограничивает случайные выбросы `pods_list` / `pods_log` на `16KB`. Добавьте **Terse** ниже, если нужны крупные таблицы подов без потерь.
- **Удалённый кластерный HTTP/SSE-эндпоинт:** `hardfence` сегодня поддерживает только `stdio`; используйте **Atlassian Labs `mcp-compressor`** (с `--shrinkfit`) или **`mcpproxy-go`**.

---

## Самоаудит CLI за 60 секунд и руководство по выбору

```bash
# 1. Офлайн-замер локальных stdio MCP-схем (проверьте, включены ли опциональные наборы K8s)
uvx hardfence mcp-audit

# 2. Атрибуция перерасхода за 7 дней (промахи кэша схем против дампов pods_list / pods_log)
uvx hardfence autopsy --days 7
```

**Чек-лист контроля расходов на Kubernetes:**
1. **Отключите неиспользуемые опциональные наборы**, если вы не работаете регулярно с `tekton`, `kcp`, `otelcol` или `alertmanagement` — сохранение `["core", "config"]` удерживает исходные схемы на `23` инструментах (`7 094` токена) вместо `66+`.
2. **Всегда жёстко задавайте `limit` (например, `20–50`), `tail` в `pods_log` (по умолчанию `100`; избегайте больших значений) и `tailLines` в `nodes_log` (например, `100`, никогда `0`)** в инструкциях агента, чтобы `pods_list`, `pods_log` и `nodes_log` не выгружали весь кластер или многомегабайтные потоки логов.
3. **Сворачивайте Layer 1 + защищайте Layer 2:** используйте **`hardfence mcp-diet`** (`387` ток./ход + порог `16KB`) для локальных `stdio`-процессов с `kubeconfig`, **`mcp-compressor`** для удалённых HTTP-эндпоинтов, и добавляйте **Terse** для инспекции крупных таблиц кластера без потерь.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `minify_tool_schema()` сокращает Kubernetes MCP на 46,2 % (`7 094 -> 3 818`), хотя у него нет `outputSchema`?
`containers/kubernetes-mcp-server` генерирует дублирующиеся строки `description` и regex-шаблоны `pattern` как на корневом уровне `inputSchema` (`depth=0`), так и внутри отдельных `properties.*` (`depth=1`), наряду с повторяющейся прозой пагинации `fieldSelector`, `limit` и `continue` в семи инструментах списков и метрик. Очистка корневого дублирования и сокращение длинных описаний убирает `3 276` токенов (`-46,2 %`), а BM25-сворачивание опускает все `7 094` токена до `387` (`-94,5 %`).

### 2. Сколько инструментов экспонирует `kubernetes-mcp-server`, если включить опциональные наборы?
Базовый показатель `23` инструмента (`7 094` токена) охватывает только наборы по умолчанию `["core", "config"]` (`pkg/config/config.go`). Включение опциональных наборов (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) добавляет `43+` дополнительных инструмента — выводя каталог за `66` инструментов и нарушая лимит Cursor в `40` инструментов.

### 3. Почему `pods_list` и `resources_list` сжигают так много токенов даже после сворачивания схем?
Из-за раздувания ответов на Layer 2: объекты Kubernetes API содержат длинные блоки `metadata.managedFields`, `status.conditions` и аннотации `last-applied-configuration`. Всегда передавайте `limit` и фильтры `labelSelector`/`fieldSelector`, избегайте `nodes_log(tailLines=0)` и огромных значений `pods_log(tail=...)` (по умолчанию `100`) и используйте предохранитель `16KB` (`hardfence mcp-diet`) или `--shrinkfit` (`mcp-compressor`).

### 4. Может ли `hardfence` проксировать `kubernetes-mcp-server`, развёрнутый удалённо по HTTP внутри кластера?
Нет. Прокси `mcp-diet` из `hardfence` работает строго по `stdio` и требует Python `>=3.11`. Он подходит для локального запуска `kubernetes-mcp-server` через `stdio`, тогда как для удалённых развёртываний Streamable HTTP или SSE следует выбрать `Atlassian Labs mcp-compressor` или `mcpproxy-go`.

---

## Связанные бенчмарки и навигация
- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Смежные инструменты:** [Docker MCP (`3 232` ток.)](../tools/docker.md) · [AWS MCP (`2 266` ток.)](../tools/aws.md) · [Azure MCP (`48 933` ток.)](../tools/azure.md)
