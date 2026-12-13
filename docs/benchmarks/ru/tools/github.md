[English](../../en/tools/github.md) | [简体中文](../../zh-CN/tools/github.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: браузер, разработка и облако](../roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк MCP GitHub: оценка размера схемы, оптимизация и проверяемые источники

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все альтернативы ниже оценены честно с указанием их сильных сторон, компромиссов и ссылок на репозитории, а все локальные измерения можно воспроизвести офлайн через `uvx hardfence mcp-audit`.

GitHub обычно становится самым первым MCP-сервером, который команда разработки подключает к Claude Code, Cursor, Codex CLI или Antigravity. Прямой доступ агента к pull request, ревью кода, логам GitHub Actions, задачам, правилам репозитория и оповещениям Dependabot превращает переключение между окнами в единый диалог.

Официальные снимки GitHub MCP содержат 158 уникальных инструментов. Оценка каталога tools/list — 48 589 токенов схемы, после минификации — 35 342 (снижение на 27,3%). Около 80,2% приходится на inputSchema. Это не измеренные расходы за ход. [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## Источник данных и ключевые метрики

- **Источник данных:** **Извлечение схемы из публичного репозитория** (`public_repo_extracted`)
- **Ссылка на артефакт (`evidence_ref`):** `https://github.com/github/github-mcp-server` (коммит `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, исключая 7 файлов `*_output.snap`)
- **Детерминированная формула подсчёта:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` на компактном UTF-8 JSON (единая для всех 50 инструментов матрицы)
- **Примечание о снимках и флагах:** `158` уникальных инструментов извлечены из `159` файлов в `pkg/github/__toolsnaps__/*.snap` (без 7 тестовых снимков выходных схем `*_output.snap`). Инструмент `get_job_logs` имеет два взаимоисключающих варианта под флагами (`get_job_logs.snap` и `get_job_logs_actions.snap`). Фактическое число инструментов зависит от `--toolsets`.

| Метрика | Значение | Инженерное влияние |
| :--- | ---: | :--- |
| **Количество инструментов (`tool_count`)** | **158** | Превышает лимит Cursor в `40` инструментов (`3,95x`) и предел OpenAI/VS Code в `128` функций (`1,23x`) |
| **Исходный вес схемы (`raw_tokens`)** | **48 589** токенов/ход | `162 821` байт компактного JSON в системном префиксе первого хода |
| **Средний вес на один инструмент (`avg_tokens_per_tool`)** | **308** токенов | Умеренный средний размер маскируется огромной шириной каталога |
| **Сжатая схема (`minified_tokens`)** | **35 342** токена/ход | Снижение лишь на **-27,3 %** через `minify_tool_schema()`; `inputSchema` остаётся массивной |
| **Свёрнутое микроядро (`folded_tokens`)** | **387** токенов/ход | Микроядро `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Итоговое сокращение (`reduction_pct`)** | **-99,2 %** | `48 589 → 387` токенов/ход |
| **Теги раздувания (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80,2 %` (`38 972` токена) приходится на параметры `inputSchema` |

Для понимания масштаба: наш базовый стенд из 5 постоянных серверов (`davinci-resolve` `37` инструментов / `39 780` токенов, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471`) суммарно даёт **193 инструмента = 99 331 токен/ход** (`387` токенов/ход в свёрнутом виде, **`-99,6 %`**). Один только GitHub MCP забирает почти половину (`48,9 %`) бюджета всей пятерки — и в `2,51` раза больше, чем автономный `comfy-mcp` (**39 инструментов ≈ 19 341 токен/ход**).

---

## Почему GitHub MCP сжигает 48 589 токенов/ход: анатомия и два слоя затрат

### Слой 1: плотность параметров `inputSchema` (`80,2 %`) и клиентские лимиты

В отличие от [Sentry MCP](../tools/sentry.md) (`51,1 %` объёма приходится на `outputSchema`) или `filesystem` (преобладают текст и метаданные), снимки `github/github-mcp-server` несут **ноль токенов в `outputSchema` и ноль в `annotations`**. Разбивка `48 589` исходных токенов по ключам верхнего уровня объясняет слабый эффект минификации:

- **`inputSchema`: `38 972` токена (`80,2 %`)** на `158` инструментах — глубокие фильтры, полиморфные диспетчеры `method` и огромные перечисления GitHub REST/GraphQL.
- **`description`: `6 542` токена (`13,5 %`)** — лаконичные описания (~`41` токен на инструмент).
- **`name`: `951` токен (`2,0 %`)** — оставшиеся `2 124` токена приходятся на структурную JSON-обвязку 158 записей.

Поскольку `80,2 %` байт зашиты в деревьях свойств `inputSchema`, очистка описаний и метаданных снижает `48 589` лишь до `35 342` токенов (`-27,3 %`). В контексте всё равно остаются **158 инструментов** и **35k+ токенов** — это немедленно пробивает **лимит Cursor в 40 инструментов** и **порог OpenAI / VS Code в 128 функций**, заставляя клиент либо отвергнуть сервер, либо молча обрезать конец каталога.

Каталог покрывает больше дюжины направлений: GitHub Actions (`actions_*`, `get_job_logs`), Issues и зависимости, Pull Requests и ветки ревью, Projects v2, Repository Rulesets, Custom Properties, сканирование безопасности и уязвимостей, назначение и ревью Copilot (`assign_copilot_to_issue`, `request_copilot_review`), Automations, Discussions, Gists и уведомления — хотя в обычной сессии вызывается 4–6 инструментов.

#### Топ-5+1 самых тяжёлых инструментов в `github/github-mcp-server`

| Место | Инструмент | Исходные токены | После сжатия | Главная причина раздувания |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2 125** | **1 259** | `inputSchema` глубиной 4 с полиморфным `method` из 10 значений (`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter` и `field_name` |
| 2 | `custom_properties_write` | **1 176** | **524** | Вложенная на 6 уровней схема `properties` (`enterprise`, `level`, `org`, `owner`, `properties`, `repo`) |
| 3 | `issue_write` | **1 138** | **627** | 3-уровневая схема, мультиплексирующая `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method` и `milestone` |
| 4 | `repository_ruleset_read` | **1 005** | **626** | Многоуровневый поиск правил (`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | Схема управления правилами глубиной 3 (`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(показательно)* | `actions_list` | **782** | **593** | Содержит **enum `event` из 32 значений** внутри `workflow_runs_filter` (`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch` и др.) + 4 значения `method` |

Кэширование промптов не отменяет этот налог. Переключение веток, ожидание сборки CI дольше 5 минут (сброс TTL кэша), запуск параллельных субагентов (каждый платит заново за `48 589` токенов) и компактификация контекста постоянно вызывают дорогие промахи и перезапись кэша.

### Слой 2: снежный ком ответов `tools/call` на данных GitHub API

Когда агент вызывает инструмент, подключается **второй слой (раздувание ответов)**. Чтение диффа крупного PR через `pull_request_read`, запросы `list_issues` или `search_code` без жёсткой пагинации, а также сырые логи CI из `get_job_logs` вбрасывают в историю десятки килобайт однотипного GitHub REST/GraphQL JSON (`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`). Не случайно **Terse** провёл отдельный бенчмарк именно на GitHub API и зафиксировал **сокращение токенов на `59,1 %`** только за счёт дедупликации повторяющихся ключей и таблиц.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Целевой слой | Лицензия и ссылка | Среда и транспорты | Механизм и интерфейс | Подтверждённая экономия | Реальные ограничения |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Слой 1: схемы | Проприетарный ([документация Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API и Claude Code (`0` локальных прокси); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** на старте | Привязан к Anthropic API и Claude Code (не решает лимит 40 в Cursor и не работает в Codex CLI); нет сжатия Layer 2 |
| **Atlassian Labs `mcp-compressor`** | Слой 1: схемы | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Ядро Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Фасад `get_tool_schema` + `invoke_tool`; многоуровневое сжатие + `--shrinkfit` (>20 000 символов) | **70 %–97 %** на старте | Требует скомпилированных бинарников Rust/PyO3/napi-rs; нет офлайн-форензики сессий и срывов кэша |
| **`mcpproxy-go`** | Слой 1: схемы + безопасность | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Единый бинарник Go (+ Web UI / трей macOS); `stdio`, `streamable-http`, `sse` | Локальный BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + карантин TPA и SARIF | Высокое сжатие BM25 (обходит лимиты 40/128) | Постоянный демон и подтверждение карантина усложняют настройку; нет сжатия Layer 2 без потерь |
| **MetaMCP** | Слой 1: изоляция | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + БД + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces с поинструментными переключателями | Зависит от ручной разбивки | Нужны Docker/Node.js + БД; нет автоматического пошагового BM25-свёртывания в активном workspace; замедление поддержки |
| **Terse** | Слой 2: ответы | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Прозрачный `stdio`-прокси на Python (`terse-mcp==0.52.2`) | Структурная сериализация без потерь (`__terse_dict__` + `__terse_table__`) + дельты | **59,1 %** на GitHub API; **40 %–80 %+** на подробном JSON | **Не сворачивает схемы первого слоя** — все 158 инструментов (`48 589` токенов) остаются на старте без прокси Слой 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(проект автора)* | Слой 1 + лимит `16KB` + аудит | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Чистая stdlib Python `>=3.11` (`0` внешних зависимостей, `0` сетевых импортов); `stdio` | `mcp_discover` + `mcp_invoke` (`387` токенов/ход) через `<0.2ms` BM25 + `minify_tool_schema()` + порог `16KB` + `token-autopsy` | **99,2 %** на GitHub (`48 589 → 387`); **99,6 %** на 5-серверном стеке (`99 331 → 387`) | **Только `stdio`** (не проксирует удалённые HTTP/OAuth GitHub MCP); требует **Python >=3.11**; жёсткое усечение **`16KB` (`16 384 B`)** вместо сериализации без потерь как в Terse |

### Флаг `--toolsets` vs. свёртывающий прокси vs. каскад с `Terse`

`github/github-mcp-server` поддерживает флаг CLI `--toolsets` (например, `--toolsets repos,issues,pull_requests`), отключающий ненужные домены вроде `projects` или `security_advisories` при старте. Для статичного сценария это полезно, но даже срез из 3 наборов часто оставляет 45–60 инструментов (пробивая потолок Cursor в 40) и сохраняет тяжёлую схему `issue_write` (`1 138` токенов).

Для локального `stdio` (`docker run -i ghcr.io/github/github-mcp-server` или бинарник `github-mcp-server stdio`) обёртка **`hardfence mcp-diet`** сжимает все 158 инструментов до `387` токенов/ход (`-99,2 %`) и ставит предел `16KB` на длинные логи `get_job_logs`. Если вы часто выгружаете списки `list_issues` или `pull_request_read` размером `16KB–50KB`, где потеря хвоста критична, **поставьте Terse под `mcp-diet` (или `mcp-compressor`)** ради комбинации `-99,2 %` на первом слое и `59,1 %` сжатия GitHub API на втором. При работе с **удалённым HTTP/OAuth-эндпоинтом GitHub MCP** выбирайте **Atlassian Labs `mcp-compressor`** или **`mcpproxy-go`**, так как `hardfence` сейчас работает только по `stdio`.

---

## Самоаудит за 60 секунд и матрица выбора сценария

Измерьте след вашего GitHub MCP офлайн до правки конфигов:

```bash
# 1. Аудит только для чтения локальных stdio-серверов (0 сетевых вызовов)
uvx hardfence mcp-audit

# 2. Разбор расходов за последние 7 дней (схемы первого слоя vs. ответы vs. срывы кэша)
uvx hardfence autopsy --days 7
```

**Рекомендации для GitHub MCP:**
1. **Только Claude Code / Anthropic API:** включите `defer_loading: true` ради ~85 % экономии без прокси и сузьте `--toolsets`, если не работаете с Projects и Rulesets.
2. **Cursor (лимит `40`) или OpenAI/VS Code (лимит `128`) по локальному `stdio`:** оберните `github-mcp-server` в **`hardfence mcp-diet`** (`387` токенов/ход, ноль внешних зависимостей), **`mcpproxy-go`** (если нужен TPA-карантин) или **`mcp-compressor`**.
3. **Удалённый HTTP / OAuth-эндпоинт GitHub MCP:** используйте **`mcp-compressor`** или **`mcpproxy-go`** (`hardfence` работает только по `stdio`).
4. **Интенсивный обзор PR и сортировка задач:** добавьте **`Terse`** под прокси первого слоя для сжатия ответов GitHub REST/GraphQL на `59,1 %` без усечения.

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему `github/github-mcp-server` потребляет 48 589 токенов на 158 инструментах, а минификация (`35 342` токена) убирает лишь 27,3 %?
Потому что `80,2 %` (`38 972` токена) веса GitHub MCP сидят внутри параметров `inputSchema`, а не в описаниях (`13,5 %`) или `outputSchema` (`0` токенов). Инструменты вроде `projects_write` (`2 125` исходных / `1 259` сжатых), 6-уровневого `custom_properties_write` (`1 176` / `524`) и `actions_list` с 32 значениями `event` сохраняют основную массу байт после очистки пробелов и текста. Убрать оставшиеся `35 342` токена способно только ленивое BM25-свёртывание (`mcp-diet` → `387` токенов, `-99,2 %`) или `defer_loading`.

### 2. Можно ли ужать GitHub MCP одним флагом `--toolsets` без прокси, и когда всё равно нужен `mcp-diet`?
Да — `--toolsets repos,issues,pull_requests` убирает домены вроде Projects v2, Rulesets и Dependabot. Но даже урезанный набор открывает десятки схем на каждом ходу, легко пробивает лимит `40` инструментов Cursor в паре с 2–3 серверами и требует перезапуска при внезапной необходимости логов Actions. BM25-прокси (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) держит все `158` инструментов доступными при фиксированном старте.

### 3. Как дополняют друг друга `hardfence` (`387` токенов, только `stdio`) и `Terse` (`-59,1 %` на GitHub API)?
Они закрывают ортогональные слои. `hardfence mcp-diet` сжимает заголовок `tools/list` с `48 589` до `387` токенов/ход (`-99,2 %`) и ставит ограничитель `16KB` (`16 384 B`) на гигантские логи вроде `get_job_logs`. `Terse` работает на ответах `tools/call` без свёртывания схем, сжимая без потерь повторяющиеся ключи JSON (`user`, `labels`, `html_url`) на `59,1 %`. Каскад обоих инструментов минимизирует и стартовый налог, и рост истории сессии.

### 4. Почему 158 инструментов GitHub ломают лимиты Cursor (40) и OpenAI (128) и какие прокси это исправляют?
Клиенты задают жёсткие лимиты на число определений инструментов в одном запросе инференса (`40` в Cursor, `128` в OpenAI/VS Code). Один лишь `github/github-mcp-server` (`158` инструментов) нарушает оба порога. Прокси, заменяющие каталог на 2–5 мета-инструментов поиска и вызова — `hardfence mcp-diet` (`mcp_discover` + `mcp_invoke`), Atlassian `mcp-compressor` (`get_tool_schema` + `invoke_tool`) и `mcpproxy-go` (`retrieve_tools`, `describe_tool`, `call_tool_*`) — удерживают счётчик в пределах единиц при сохранении доступа ко всем `158` операциям GitHub.

---

## Связанные бенчмарки и навигация
- **Мастер-таблица:** [Сводная таблица 50 MCP-инструментов](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор MCP для браузера, разработки и облака](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Соседние бенчмарки:** [GitLab MCP (`14 601` токен)](../tools/gitlab.md) · [Sentry MCP (`90 743` токена)](../tools/sentry.md) · [Linear MCP (`77 477` токенов)](../tools/linear.md)
- **Навигация:** [Индекс бенчмарков на русском](../index.md)
