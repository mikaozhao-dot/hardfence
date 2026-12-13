[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк MCP для браузера, разработки и облака (15 серверов): 1 064 инструмента, 507 596 токенов за ход и сравнение 6 решений оптимизации

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


MCP-серверы для автоматизации браузера, инструментов разработки и облачной инфраструктуры формируют крупнейшую долю стартового раздувания контекста во всей экосистеме Model Context Protocol. По всем **50 MCP-серверам** в нашем [главном бенчмарке 50 серверов](./50-mcp-token-benchmark.md) на **15 серверов Категории 2** приходится **1 064 исходных инструмента** и **507 596 сырых токенов схем за ход** (**228 875 токенов** даже после структурной минификации JSON) — это **47,4%** всего стартового веса схем по четырем доменам вместе взятым.

Что еще важнее для повседневной разработки, именно в Категории 2 жесткие лимиты клиентов ломаются первыми. Четыре сервера разработки и облака ([`linear`](../tools/linear.md) — 198 инструментов, [`cloudflare`](../tools/cloudflare.md) — 172, [`github`](../tools/github.md) — 158, [`azure`](../tools/azure.md) — 133) сами по себе превышают **потолок Cursor в 40 инструментов** и **лимит OpenAI в 128 функций**, а [`gitlab`](../tools/gitlab.md) при включении опциональных наборов расширяется с 40 базовых инструментов до 288.

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Каждая альтернатива ниже — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse — оценена беспристрастно с указанием подтвержденных сильных сторон, честных компромиссов и ссылок на первоисточники. Ограничения самого `hardfence` — поддержка только транспорта `stdio`, отсутствие `Web UI` и удаленного `HTTP`/OAuth-прокси, требование Python `>=3.11` и жесткое усечение ответов на пороге `16KB` — раскрыты с той же прозрачностью, а все локальные замеры воспроизводятся офлайн командой `uvx hardfence mcp-audit`.

---

## Методология и источник данных

Все веса токенов вычислены детерминированно по формуле `estimate_tokens()` из `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`), учитывающей байты UTF-8 и структурную пунктуацию JSON (`{}[]:,"`). Внутри Категории 2:

- **9 серверов (Локальный замер на рабочей станции / `local_measured`)** измерены напрямую на инженерной рабочей станции macOS с помощью живых `stdio`-зондов (`mcp_probe.probe_server`) или локальных кэшей MCP-схем Antigravity (исходные пути удалены ради гигиены).
- **6 серверов (Извлечение схемы из публичного репозитория / `public_repo_extracted`)** — [`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md) и [`aws`](../tools/aws.md) — извлечены напрямую из зафиксированных коммитов GitHub и официальных файлов снимков.

Для сравнения с реальной ежедневной рабочей станцией [`chrome-devtools`](../tools/chrome-devtools.md) (`33` инструмента = `9 165` tok/ход) входит в зафиксированный **базис из 5 резидентных серверов** (`davinci-resolve` 37 / 39 780, `libtv` 70 / 38 413, `chrome-devtools` 33 / 9 165, `editroom` 44 / 8 502, `gbrain` 9 / 3 471 → **`193` инструмента = `99 331` tok/ход → `387` tok/ход, `-99,6%`**; плюс `comfy-mcp` `39` инструментов ≈ `19 341` tok/ход с живой телеметрией v0.10.0 `17 510` tok, что дает `232` инструмента / `118 672` tok/ход).

---

## Полный бенчмарк 15 серверов браузера, разработки и облака

| Место | Сервер (`slug`) | Источник данных | Инструменты | Сырые токены | Среднее / инструмент | Минифицированные | Сжато | Снижение | Самые тяжелые инструменты и примечания |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | Локальный замер | 79 | 90 743 | 1 149 | 29 804 | 387 | 99,6% | `get_issue_details` (5 295); `get_alert_rule` (2 966); `get_issue_activity` (2 304) |
| 2 | [`linear`](../tools/linear.md) | Локальный замер | 198 | 77 477 | 391 | 29 473 | 387 | 99,5% | `linear_searchIssues` (2 098); `linear_updateDocument` (1 134); `linear_createManagedOAuthApplication` (1 016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` содержит 5 инструментов.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | Локальный замер | 63 | 63 122 | 1 002 | 19 211 | 387 | 99,4% | `get_window_state` (3 995); `start_session` (2 428); `drag` (2 263). *Живой бинарник `cua-driver mcp` 63 122 tok против снимка кэша Antigravity 41 836 tok.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | Извлечение из репозитория | 172 | 55 112 | 320 | 30 560 | 387 | 99,3% | `query_worker_observability` (1 997); `get_bots_data` (1 506); `get_http_data` (1 496). *Агрегация воркеров доменов; новый `cloudflare/mcp` использует фасад Code Mode на 2 инструмента.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | Локальный замер | 39 | 52 954 | 1 358 | 16 174 | 387 | 99,3% | `jobs_search` (3 562); `firecrawl_search` (3 114); `firecrawl_research_lookup_protein` (2 987) |
| 6 | [`azure`](../tools/azure.md) | Извлечение из репозитория | 133 | 48 933 | 368 | 26 976 | 387 | 99,2% | `azmcp_cloudarchitect_design` (1 397); `azmcp_deploy_architecture_diagram_generate` (1 188). *Извлечено `--mode all` (133 команды); режим `namespace` дает ~32 роутера, чтобы уложиться в лимит VS Code 128.* |
| 7 | [`github`](../tools/github.md) | Извлечение из репозитория | 158 | 48 589 | 308 | 35 342 | 387 | 99,2% | `projects_write` (2 125); `custom_properties_write` (1 176); `issue_write` (1 138). *158 уникальных инструментов из 159 снимков (без 7 `*_output.snap`; у `get_job_logs` 2 взаимоисключающих варианта).* |
| 8 | [`jira`](../tools/jira.md) | Локальный замер | 63 | 22 490 | 357 | 11 249 | 387 | 98,3% | `jira_update_issue` (1 210); `jira_get_issue` (1 030); `jira_update_proforma_form_answers` (829). *`sooperset/mcp-atlassian` только с доступом к Jira.* |
| 9 | [`gitlab`](../tools/gitlab.md) | Локальный замер | 40 | 14 601 | 365 | 11 068 | 387 | 97,3% | `create_merge_request_thread` (1 713); `list_issues` (903); `list_merge_requests` (844). *Базовые 40 инструментов; опциональные наборы (`USE_PIPELINE`, `USE_GITLAB_WIKI` и др.) расширяют до 288.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | Локальный замер | 33 | 9 165 | 278 | 6 073 | 387 | 95,8% | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | Извлечение из репозитория | 23 | 7 094 | 308 | 3 818 | 387 | 94,5% | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Базовые `core`+`config` (23); доп. наборы (`helm`, `metrics`, `logs` и др.) добавляют 43+ инструмента.* |
| 12 | [`playwright`](../tools/playwright.md) | Локальный замер | 25 | 6 049 | 242 | 3 782 | 387 | 93,6% | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | Локальный замер | 16 | 5 769 | 361 | 1 863 | 387 | 93,3% | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | Извлечение из репозитория | 19 | 3 232 | 170 | 3 151 | 387 | 88,0% | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | Извлечение из репозитория | 3 | 2 266 | 755 | 331 | 387 | 82,9% | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *Флагманский `aws-api-mcp-server` (3); `aws-iac-mcp-server` добавляет 8 инструментов (4 770 tok), `ccapi-mcp-server` — 14.* |
| **—** | **Итого (15 серверов)** | **9 локальных / 6 репо** | **1 064** | **507 596** | **477** | **228 875** | **387 / прокси** | **—** | **47,4% от общего объема сырых токенов 50 серверов** |

---

## Инженерный разбор: четыре механики раздувания в Dev и Cloud MCP

### 1. Столкновение с лимитами клиентов (`40` и `128` инструментов)
При подключении [`linear`](../tools/linear.md) (`198`), [`cloudflare`](../tools/cloudflare.md) (`172`), [`github`](../tools/github.md) (`158`), [`azure`](../tools/azure.md) (`133`) или [`gitlab`](../tools/gitlab.md) (`40` базовых, до `288` в полном режиме) вы мгновенно упираетесь в жесткие ограничения IDE и моделей. Авторы серверов уже начали внедрять обходные пути на своей стороне: режим `namespace` по умолчанию в Azure (~32 роутера вместо 133 в `--mode all`) обходит потолок VS Code в 128 инструментов, а новый `cloudflare/mcp` сводит `172` доменных инструмента к 2-инструментному фасаду Code Mode. BM25-прокси уровня 1 применяет тот же принцип универсально ко *всем* исходным серверам, не дожидаясь переписывания схем каждым вендором.

### 2. Контраст автоматизации браузера и GUI (`63 122` против `9 165` против `6 049`)
Сравните три моста автоматизации в Категории 2:
- **[`playwright`](../tools/playwright.md)** (`25` инструментов, `6 049` сырых токенов, `242` в среднем на инструмент) держит параметры компактными вокруг DOM-действий (`browser_take_screenshot`, `browser_fill_form`).
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33` инструмента, `9 165` сырых токенов, `278` в среднем на инструмент) добавляет перечисления сети, CSS, логпоинтов и эмуляции устройств.
- **[`cua-driver`](../tools/cua-driver.md)** (`63` инструмента, `63 122` сырых токена, `1 002` в среднем на инструмент в живом `stdio`-зонде против `41 836` в кэше рабочей станции) управляет нативными деревьями доступности macOS/Windows/Linux, геометрией окон и координатными действиями — что требует объемных перечислений в схемах (один только `get_window_state` занимает `3 995` токенов).

### 3. Экстремальная проза в одиночных инструментах (`sentry` и `firecrawl`)
[`sentry`](../tools/sentry.md) (`79` инструментов, `90 743` токена) — самый тяжелый сервер во всем бенчмарке из 50 инструментов, главным образом за счет `get_issue_details` (`5 295` сырых токенов → `308` после `minify_tool_schema()`). [`firecrawl`](../tools/firecrawl.md) (`39` инструментов, `52 954` токена) демонстрирует самый высокий средний вес на инструмент в Категории 2 (`1 358` токенов на инструмент), где пять конечных точек поиска и скрапинга (`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`) весят примерно по `2 700–3 560` токенов каждая.

### 4. Раздувание ответов уровня 2 и риски безопасности
Серверы разработки и облака генерируют огромные ответы **уровня 2 (`tools/call`)**: списки PR и задач GitHub, стектрейсы Sentry, списки подов/событий Kubernetes и Markdown-выгрузки Firecrawl быстро раздувают историю диалога на десятки тысяч токенов за вызов. Одновременно подключение сторонних dev-MCP расширяет поверхность атак через промпт-инъекции и утечку учетных данных — поэтому **карантин Tool Poisoning Attack (TPA)** в `mcpproxy-go` или локальные хуки `egress-shield` и `slop-gate` в `hardfence` полезны на практике наряду с экономией токенов.

---

## Честное сравнение 6 решений сокращения токенов MCP

| Решение | Главная цель | Транспорт и клиенты | Подтвержденная экономия | Среда выполнения / лицензия | Честные компромиссы |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Уровень 1: схемы | Только Managed API и Claude Code | **~85%** на старте ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Серверный regex/BM25 (`defer_loading: true`) (проприетарный) | Привязан к Claude API и Claude Code; не защищает Cursor/Codex/Antigravity от лимитов 40/128 инструментов; нет сжатия уровня 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Уровень 1: схемы + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; любой MCP-клиент | **70%–97%** стартового объема схем | Ядро Rust + привязки Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Нативные бинарные зависимости Rust/PyO3/napi-rs; нет офлайн-аудита логов не-MCP сессий и диагностики срыва кэша. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Уровень 1: схемы + безопасность | `stdio`, `streamable-http`, `sse`; любой MCP-клиент | Высокое стартовое сжатие BM25; обход лимитов Cursor 40 и OpenAI 128 | Go-демон + Web UI + SARIF/карантин TPA (MIT) | Демон и апрув карантина утяжеляют одиночный локальный рабочий процесс; нет сжатия JSON уровня 2 без потерь. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Уровень 1: изоляция пространств | `stdio`, `streamable-http`, `sse`; любой MCP-клиент | Зависит от гранулярности Workspace | Docker Compose + Node.js + БД + Web GUI (MIT) | Инструменты внутри активного Workspace бэкенда или облачной эксплуатации все равно грузятся целиком; тяжелый стек; в README указаны задержки сопровождения. |
| **[Terse](https://github.com/inth3shadows/terse)** | Уровень 2: ответы инструментов | Прозрачный `stdio`-прокси | На **59,1%** меньше токенов на payload GitHub API; **40%–80%+** на многословном JSON; **22,6%** стоимости результатов MCP (0,71% общего счета) | Python `terse-mcp==0.52.2` через `__terse_dict__` + `__terse_table__` без потерь (MIT) | Оставляет схемы `tools/list` уровня 1 (например, `github` `48 589` tok) нетронутыми на 100%; нужно стекировать с прокси уровня 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(автор)* | Уровень 1 + порог `16KB` + форензика | Только `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6%** на базисе 5 серверов (`99 331 → 387`); **98,62%** на демо 93 инструментов (`28 050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/ход) + `token-autopsy`; чистый stdlib Python `>=3.11`, 0 зависимостей, AST 0-сетевых вызовов (MIT; PyPI `hardfence v1.1.3`) | Сегодня только `stdio` (нет `Web UI`, нет удаленного `HTTP`/OAuth-прокси); требуется Python `>=3.11`; жесткое усечение `16KB` (`16 384 B`) вместо структурной сериализации без потерь. |

Основная документация: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-секундный CLI-аудит и инженерная матрица выбора

```bash
# Проверка всех локальных stdio Dev/Cloud-серверов в режиме чтения (0 сетевых вызовов)
uvx hardfence mcp-audit

# Проверка логов сессий за 7 дней на повтор схем и потери из-за срыва кэша
uvx hardfence autopsy --days 7
```

| Ограничение Dev/Cloud-стека | Лучший выбор | Обоснование |
| :--- | :--- | :--- |
| Только Claude Code / Anthropic API | **Anthropic Tool Search (`defer_loading: true`)** | Нативная экономия ~85% на старте без настройки прокси |
| Удаленные SaaS MCP по Streamable HTTP / OAuth (хостинговый GitHub/Linear/Jira) | **Atlassian Labs `mcp-compressor`** | Поддерживает `streamable-http` + OAuth + `--shrinkfit` |
| Команды с повышенными требованиями безопасности при подключении DevOps MCP | **`mcpproxy-go`** | BM25 обходит лимиты 40/128 + карантин TPA и SARIF |
| Изоляция сред для нескольких команд (рабочие пространства прод и стейджинг) | **MetaMCP** | Пространства имен в Web GUI + управление переключателями на инструмент |
| Тяжелые JSON-списки GitHub/Sentry/Kubernetes при уже свернутом уровне 1 | **Terse** (под прокси уровня 1) | Подтвержденная экономия **59,1%** на payload GitHub API |
| Локальный `stdio` Dev/Cloud-стек + беззависимые хуки безопасности и правок | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Прокси на `387` tok/ход + порог `16KB` + офлайн-разбор `autopsy` |

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему Dev и Cloud MCP-серверы так быстро упираются в лимит Cursor в 40 инструментов?
Корпоративные SaaS и облачные платформы открывают десятки конечных точек на каждый тип ресурса: [`linear`](../tools/linear.md) регистрирует `198` инструментов, [`cloudflare`](../tools/cloudflare.md) — `172`, [`github`](../tools/github.md) — `158`, а [`azure`](../tools/azure.md) — `133` в режиме `--mode all`. Даже один такой сервер пробивает потолок Cursor в 40 инструментов, если не свернуть его за BM25-прокси (`mcp-diet`, `mcpproxy-go`, `mcp-compressor`) или встроенным режимом пространств имен.

### 2. Почему `cua-driver` указан с 63 122 токенами, тогда как снимки кэша показывают 41 836?
Оба замера достоверно отражают разные версии: опрос живого локального бинарника `cua-driver mcp` возвращает `63` инструмента суммарно на `63 122` сырых токена, тогда как более ранний снимок кэша рабочей станции Antigravity содержал `41 836` токенов. Всегда перезапускайте `uvx hardfence mcp-audit` после обновления локальных бинарников.

### 3. Неужели AWS MCP (`aws-api-mcp-server`) действительно занимает всего 2 266 токенов?
Да — поскольку флагманский [`aws-api-mcp-server`](../tools/aws.md) из `awslabs/mcp` использует паттерн маршрутизатора команд из 3 инструментов (`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2 266` сырых токенов, `331` после минификации). Однако добавление соседних серверов из того же монорепозитория (`aws-iac-mcp-server` на `8` инструментов / `4 770` токенов, `ccapi-mcp-server` на `14` инструментов) быстро наращивает вес схем.

### 4. Стоит ли использовать Terse для `github` или `sentry` без прокси уровня 1?
Нет. Terse сжимает ответы **уровня 2 (`tools/call`)** (обеспечивая **59,1%** экономии на payload GitHub API), но оставляет схему `tools/list` у `github` (`48 589` токенов) или `sentry` (`90 743` токена) нетронутой на 100%. Ставьте Terse под прокси уровня 1 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` или `defer_loading`).

### 5. Где посмотреть индивидуальные бенчмарки по всем 15 серверам Категории 2?
Нажмите на любой сервер в таблице выше — например, [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md) или [`kubernetes`](../tools/kubernetes.md) — либо перейдите к [главному бенчмарку 50 серверов](./50-mcp-token-benchmark.md) и [индексу RU](../index.md).
