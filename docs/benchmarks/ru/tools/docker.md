[English](../../en/tools/docker.md) | [简体中文](../../zh-CN/tools/docker.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк стоимости токенов Docker MCP: 19 инструментов, 3 232 токена за ход и почему дампы логов на Layer 2 важнее

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории, а все локальные замеры можно воспроизвести офлайн с помощью `uvx hardfence mcp-audit`.

По сравнению с раздутыми SaaS-каталогами вроде Linear (`77 477` токенов) или Jira (`22 490` токенов), сервер `ckreiling/mcp-server-docker` на первый взгляд кажется обманчиво лёгким: **19 инструментов суммарно занимают 3 232 исходных входных токена за ход**. Почему же тогда Docker всё равно переполняет контекстные окна coding-агентов в реальных DevOps-сессиях?

Извлечённая схема рассказывает чёткую историю из двух частей. Во-первых, **48,0 % стартового веса схем Docker MCP приходится на три скопированные Pydantic-схемы контейнеров**, а удаление текстовых описаний срезает почти ничего (`-2,5 %`). Во-вторых, хотя сворачивание одного только Docker экономит скромные `2 845` токенов за ход (`-88,0 %`), **дампы времени выполнения на Layer 2** (`fetch_container_logs` с `tail="all"` и `list_containers(all=True)`) регулярно вбрасывают десятки и сотни килобайт логов и JSON остановленных контейнеров за один вызов.

---

## Источник данных и сводка бенчмарка

- **Источник данных:** **Извлечение схемы из публичного репозитория** (`public_repo_extracted`)
- **Основание замера (`evidence_ref`):** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **Детерминированная формула подсчёта токенов:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| Метрика | Значение | Примечания |
| :--- | ---: | :--- |
| **Экспонируемые инструменты (`tool_count`)** | **19** | Существенно ниже лимитов Cursor (`40`) и OpenAI/VS Code (`128`) |
| **Исходный вес схем (`raw_tokens`)** | **3 232** ток./ход | `23 868` байт исходного UTF-8 JSON, извлечённого из Pydantic-моделей инструментов |
| **Средний вес (`avg_tokens_per_tool`)** | **170** ток./инструмент | Смещён вверх тремя тяжёлыми инструментами жизненного цикла контейнеров (`495–544` токена каждый) |
| **Вес после `minify_tool_schema()` (`minified_tokens`)** | **3 151** ток./ход | Всего **`-2,5 %`** (`-81` токен) через `minify_tool_schema()` — почти нет лишней прозы и метаданных |
| **Вес микроядра прокси (`folded_tokens`)** | **387** ток./ход | Микроядро `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Итоговое снижение на 1-м ходу (`reduction_pct`)** | **-88,0 %** | `3 232 -> 387` токенов за ход (`2 845` токенов экономии в одиночном режиме) |
| **Теги диагностики раздувания (`bloat_tags`)** | `Deep schemas` | Вложенные блоки Pydantic `anyOf[..., null]` в инструментах создания контейнеров |

### Честная оценка: одиночный Docker против многосерверного стека

Будем предельно откровенны насчёт масштаба: если `mcp-server-docker` — **единственный** MCP-сервер в вашей конфигурации, `3 232` токена за ход не разорят 200k-окно на 1-м ходу (сворачивание сэкономит `2 845` токенов за ход, `-88,0 %`). Его стоимость на Layer 1 становится значимой, когда Docker стоит в одном реальном инженерном стеке рядом с `kubernetes` (`7 094`), `github`, `linear` (`77 477`) или `azure` (`48 933`) — как в нашем эталонном 5-серверном профиле рабочей станции (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 инструмента, 99 331 ток./ход → 387 после сворачивания, `-99,6 %`**, плюс опциональный `comfy-mcp` на `39` инструментов ≈ `19 341` ток./ход). Для самого же Docker **защита ответов на Layer 2** важна ничуть не меньше, чем сворачивание Layer 1.

---

## Почему Docker MCP ведёт себя именно так: двухуровневый разбор затрат

### Layer 1: 48,0 % веса схем в 3 скопированных Pydantic-инструментах контейнеров

Изучение 19 извлечённых схем из `src/mcp_server_docker/server.py` объясняет, почему `minify_tool_schema()` даёт всего `-2,5 %` (`3 232 -> 3 151` токен):

1. **Нулевой шум метаданных фреймворка:** в отличие от серверов на FastMCP или TypeScript SDK, которые добавляют `outputSchema`, `annotations` и `_meta`, `ckreiling/mcp-server-docker` выдаёт **`0/19` `outputSchema`**, **`0/19` `annotations`** и **`0/19` `_meta`**. Суммарный текст `description` по всем 19 инструментам составляет всего **`170` токенов**.
2. **Три дублированные Pydantic-схемы `anyOf` для контейнеров (`1 550 / 3 232 = 48,0 %`):** почти половину всего бюджета сервера съедают `recreate_container` (`544`), `run_container` (`511`) и `create_container` (`495`). Каждый из них повторяет абсолютно те же Pydantic-обёртки union-типов (`anyOf: [{type: ...}, {type: "null"}]`) для `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes` и `labels`. Один параметр `ports` раскрывается в **4-уровневую вложенную схему** (`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`).
3. **Почему обычная минификация здесь бессильна:** поскольку в схемах нет раздутых докстрингов или блоков `outputSchema`, только **ленивое сворачивание инструментов** (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` или `defer_loading`) способно опустить эти `3 232` токена ниже `400`.

#### Топ-5 самых тяжелых инструментов в `ckreiling/mcp-server-docker`

| Место | Инструмент | Исходные токены | После `minify_tool_schema()` | Структурная причина |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | Дублированная Pydantic-конфигурация контейнера (4-уровневый `anyOf` для `ports`, `environment`, `volumes`, `labels`) + опциональный `container_id` |
| 2 | `run_container` | **511** | **511** | Идентичная глубокая схема параметров `anyOf[..., null]`; `0` токенов удаляется минификацией |
| 3 | `create_container` | **495** | **495** | Та же ветка параметров создания контейнера без автозапуска; `0` токенов удаляется минификацией |
| 4 | `list_images` | **208** | **177** | Объект `anyOf` в `filters` (`dangling`, `label`, `reference`) + опции `all`/`name` |
| 5 | `create_network` | **162** | **162** | Допускающие `null` Pydantic-поля `driver`, `internal`, `labels`, `options` |

### Layer 2: контекстные бомбы `fetch_container_logs(tail="all")` и `list_containers(all=True)`

В циклах отладки Docker именно **Layer 2 (вывод `tools/call`) становится главным источником перерасхода**:
- **`fetch_container_logs`:** значения по умолчанию или вызовы с `tail="all"` (или `tail=5000`) на падающем микросервисе сбрасывают гигантские стектрейсы, повторяющиеся строки healthcheck и ANSI-последовательности прямо в историю промпта.
- **`list_containers(all=True)` / `list_images(all=True)`:** на активной рабочей станции или CI-раннере с десятками остановленных контейнеров и зависших сборочных слоёв возврат непагинированных объектов метаданных вбрасывает повторяющиеся JSON-ключи, которые переигрываются на каждом последующем ходу отладки.

---

## Объективное сравнение 6 решений для сокращения токенов MCP

| Решение | Основная цель | Лицензия и ссылка | Среда и транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Layer 1: схемы | Проприетарная ([документация Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Серверный Anthropic API / Claude Code (`0` локальных прокси); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязано к Anthropic API и Claude Code; **не ограничивает и не сжимает выбросы `fetch_container_logs` на Layer 2** |
| **Atlassian Labs `mcp-compressor`** | Layer 1: схемы | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Ядро на Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Фасад `get_tool_schema` + `invoke_tool` + опция `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте; `--shrinkfit` урезает ответы >20k | Зависимости Rust/PyO3/napi-rs; нет офлайн-аудита счетов сессий и диагностики срывов кэша |
| **`mcpproxy-go`** | Layer 1: схемы + безопасность | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Скомпилированный бинарный файл Go (+ Web UI / трей macOS); `stdio`, `streamable-http`, `sse` | Локальный BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + карантин TPA и SARIF | Высокая экономия BM25 в многосерверных стеках | Постоянный демон и подтверждения карантина избыточны для 19-инструментного Docker-сервера; нет сжатия JSON Layer 2 без потерь |
| **MetaMCP** | Layer 1: изоляция | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + БД + Web GUI; `stdio`, `streamable-http`, `sse` | Изоляция серверов в Namespaces/Workspaces с ручным включением инструментов | Зависит от ручной разбивки workspace | **Ироничная зависимость:** сам MetaMCP требует Docker + БД; нет BM25-сворачивания за ход внутри пространства; отмечены задержки сопровождения |
| **Terse** | Layer 2: ответы | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`), прозрачный `stdio`-прокси | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты | **59,1 %** на GitHub API; **40 %–80 %+** на повторяющихся JSON-массивах | Идеально для JSON-массивов `list_containers` / `list_images`, **менее эффективно на неструктурированном тексте `fetch_container_logs`** и не трогает Layer 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Чистая стандартная библиотека Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов); `stdio` | `mcp_discover` + `mcp_invoke` (`387` ток./ход), `<0.2ms` BM25 + ограничитель усечения `16KB` (`16 384 B`) + `token-autopsy` | **88,0 %** на Docker (`3 232 -> 387`); **99,6 %** на 5-серверной станции (`99 331 -> 387`) | **Только `stdio`** (нет Web GUI, HTTP или OAuth); нужен **Python >=3.11**; жёсткое усечение **`16KB`** отбрасывает хвост длинных логов/списков вместо кодирования Terse |

### Выбор правильного предохранителя для Docker

- Если ваша главная боль — **неограниченный текст `fetch_container_logs`**, порог `16KB` (`16 384` байт) в `hardfence mcp-diet` или `mcp-compressor --shrinkfit` (>20k символов) не позволит одному упавшему контейнеру залить 150k токенов в контекст — тогда как `defer_loading` и `MetaMCP` не дают никакой защиты вывода на Layer 2.
- Если вы часто проверяете **крупные структурированные массивы `list_containers` или `list_images`** без усечения, добавьте **Terse** под `mcp-diet` или `mcp-compressor`.

---

## Самоаудит CLI за 60 секунд и руководство по выбору

Проверьте весь ваш локальный стек Docker + DevOps MCP офлайн меньше чем за минуту:

```bash
# 1. Офлайн-оценка всех локальных stdio MCP-схем (Docker + K8s + GitHub и др.)
uvx hardfence mcp-audit

# 2. Проверка, что именно дало перерасход за 7 дней — логи контейнеров или срывы кэша схем
uvx hardfence autopsy --days 7
```

**Практические рекомендации для Docker:**
1. **Подключён только Docker?** Не усложняйте Layer 1 — просто задайте `tail=100` (никогда `"all"`) в `fetch_container_logs` и `all=False` в `list_containers`, либо используйте `hardfence mcp-diet` ради предохранителя вывода `16KB`.
2. **Docker стоит в стеке с `kubernetes`, `aws`, `linear` или `github`?** Сверните весь локальный `stdio`-стек за **`hardfence mcp-diet`** (всего `387` токенов за ход на все серверы) или **`mcp-compressor`**.
3. **Нужны JSON-массивы контейнеров и образов без потерь?** Добавьте **Terse** нижним слоем под прокси Layer 1.

---

## Часто задаваемые вопросы (FAQ)

### 1. Стоит ли сворачивать Docker MCP ради 3 232 токенов за ход?
Сам по себе `ckreiling/mcp-server-docker` при сворачивании экономит `2 845` токенов за ход (`3 232 -> 387`, `-88,0 %`), что скромно на фоне `linear` (`77 477`) или `azure` (`48 933`). Сворачивание Docker становится высокоэффективным в двух случаях: когда он работает рядом с другими тяжёлыми DevOps-серверами (`kubernetes`, `aws`, `github`), и когда вам нужен порог усечения `16KB` в `mcp-diet` для защиты от `fetch_container_logs`.

### 2. Почему `minify_tool_schema()` сократил Docker MCP всего на 2,5 % (`3 232 -> 3 151`)?
Потому что у `ckreiling/mcp-server-docker` уже минимальные описания (`170` токенов суммарно на 19 инструментов) и ноль блоков `outputSchema`/`annotations`/`_meta`. Почти половина его токенов (`1 550 / 3 232 = 48,0 %`) сидит внутри структурных определений Pydantic `anyOf[..., null]`, повторенных в `recreate_container`, `run_container` и `create_container`, которые минификация не может удалить без поломки валидации.

### 3. Какая главная ловушка токенов на Layer 2 в Docker MCP?
Вызовы `fetch_container_logs` с `tail="all"` (или большим числом строк) и `list_containers(all=True)` на хостах со множеством остановленных контейнеров. Один шумный дамп стектрейса переигрывается на каждом следующем ходу до сжатия контекста.

### 4. Эти цифры по Docker получены на живом демоне Docker или извлечены из исходников?
Это метрики категории **Извлечение схемы из публичного репозитория (`public_repo_extracted`)**, вычисленные напрямую по исходному коду `ckreiling/mcp-server-docker` (`src/mcp_server_docker/server.py`, commit `57a7df208fdc2362505835f670e53c66f3717c48`) с помощью детерминированной формулы `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Связанные бенчмарки и навигация
- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Смежные инструменты:** [Kubernetes MCP (`7 094` ток.)](../tools/kubernetes.md) · [AWS MCP (`2 266` ток.)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
