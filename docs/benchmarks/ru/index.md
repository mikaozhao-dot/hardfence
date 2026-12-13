[Корневой хаб](../../index.md) | [llms.txt](./llms.txt) | [Полный каталог (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# Матрица бенчмарков токенов MCP hardfence 50+4 — Русский индекс

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 50 MCP-серверов (2 453 инструмента; 1 070 315 сырых токенов за ход; 522 162 после минификации; 30 локальных замеров на станции / 20 извлечений из публичных репозиториев). База из 5 резидентных серверов: 193 инструмента = 99 331 -> 387 токенов/ход (-99,6%) с `hardfence mcp-diet`; `comfy-mcp`: 39 инструментов ≈ 19 341 токен/ход (локальный зонд v0.10.0: 17 510 токенов).
>
> **Раскрытие информации:** Автор проекта `hardfence` (лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Честное сравнение с Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP и Terse. Ограничения `hardfence`: только транспорт `stdio`, Python `>=3.11`, жёсткое усечение ответов на `16KB`, нет Web UI и удалённого HTTP/OAuth-прокси. Локальные данные воспроизводятся офлайн через `uvx hardfence mcp-audit`.

## 4 сводных обзора

| Slug | Заголовок обзора | Охват |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [Бенчмарк потребления токенов для 50 MCP-серверов: 2 453 инструмента, 1 070 315 сырых токенов за ход и сравнение 6 архитектур сокращения контекста](./roundups/50-mcp-token-benchmark.md) | Сводная таблица 50 серверов, база 193 инструментов и 6 архитектур |
| `video-mcp-token-benchmark` | [Бенчмарк MCP-серверов для видео и креатива (12 серверов): 686 инструментов, 233 353 токена за ход и сравнение 6 инструментов оптимизации](./roundups/video-mcp-token-benchmark.md) | Видео и креатив: 12 серверов (686 инструментов, 233 353 токена/ход) |
| `dev-cloud-mcp-token-benchmark` | [Бенчмарк MCP для браузера, разработки и облака (15 серверов): 1 064 инструмента, 507 596 токенов за ход и сравнение 6 решений оптимизации](./roundups/dev-cloud-mcp-token-benchmark.md) | Браузер, разработка и облако: 15 серверов (1 064 инструмента, 507 596 токенов/ход) |
| `data-office-mcp-token-benchmark` | [Бенчмарк MCP для баз данных, баз знаний и офиса/SaaS (23 сервера): 703 инструмента, 329 366 токенов за ход и сравнение 6 решений](./roundups/data-office-mcp-token-benchmark.md) | Базы данных и офис/SaaS: 23 сервера (703 инструмента, 329 366 токенов/ход) |

## 50 детальных разборов отдельных серверов

### 1. Видео и креатив (12 серверов)

| MCP-сервер | Разбор | Источник | Инструменты | Сырые токены/ход | Миниф. | Свёрнуто | Снижение |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [Бенчмарк токенов DaVinci Resolve MCP: 37 мультиплексоров, 39 780 токенов за ход и почему статическое сжатие его ломает](./tools/davinci-resolve.md) | Локальный замер на рабочей станции | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [Бенчмарк токенов LibTV MCP: 70 инструментов холста, 38 413 токенов за ход и устойчивость `$defs`/`oneOf` к статическому сжатию](./tools/libtv.md) | Локальный замер на рабочей станции | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [Бенчмарк токенов ComfyUI MCP (`comfy-mcp`): 39 инструментов, ≈ 19 341 токенов/ход и сбой лимита 109 KB в апстриме](./tools/comfy-mcp.md) | Локальный замер на рабочей станции | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [Бенчмарк токенов EditRoom MCP: 44 инструмента, плоские списки параметров и сворачивание на 95,4 %](./tools/editroom.md) | Локальный замер на рабочей станции | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [Бенчмарк токенов Jianying / CapCut MCP (`jianying-mcp`): 20 инструментов, ловушка словарей в докстрингах и сворачивание на 94,2 %](./tools/jianying-capcut.md) | Извлечение схемы из публичного репозитория | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Бенчмарк токенов Blender MCP (`blender-mcp`): 26 официальных инструментов, раздувание RST-документации и сворачивание на 93,0 %](./tools/blender.md) | Локальный замер на рабочей станции | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Бенчмарк токенов Adobe Premiere Pro MCP: 283 инструмента, 38 042 токенов и ловушка режима поиска](./tools/premiere-pro.md) | Локальный замер на рабочей станции | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Бенчмарк токенов Adobe After Effects MCP: 57 инструментов, 22 250 токенов и почему схемы ключевых кадров не сжимаются](./tools/after-effects.md) | Локальный замер на рабочей станции | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Бенчмарк токенов Final Cut Pro MCP (`fcp-mcp-server`): почему 15 мультиплексоров сжигают 9 171 токен](./tools/final-cut-pro.md) | Локальный замер на рабочей станции | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Бенчмарк токенов Unity MCP (`CoplayDev/unity-mcp`): 50 мега-инструментов, 446 обёрток `anyOf` и ловушки второго слоя сцен](./tools/unity.md) | Извлечение схемы из публичного репозитория | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Бенчмарк токенов Unreal Engine MCP (`flopperam/unreal-engine-mcp`): QA-чеклисты в Blueprint-документации, процедурный спам и дампы графов](./tools/unreal-engine.md) | Извлечение схемы из публичного репозитория | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Бенчмарк токенов Figma MCP (`GLips/Figma-Context-MCP`): почему схема на 1 141 токен всё равно переполняет контекст на втором слое](./tools/figma.md) | Локальный замер на рабочей станции | 2 | 1,141 | 541 | 387 | 66.1% |

### 2. Браузер, разработка и облако (15 серверов)

| MCP-сервер | Разбор | Источник | Инструменты | Сырые токены/ход | Миниф. | Свёрнуто | Снижение |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Бенчмарк токенов Chrome DevTools MCP: 33 инструмента, 9 165 токенов/ход и мультипликация в мультисерверных стеках](./tools/chrome-devtools.md) | Локальный замер на рабочей станции | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Бенчмарк токенов Playwright MCP (`@playwright/mcp`): лаконичные описания, устойчивость `anyOf` и раздувание ARIA-дерева](./tools/playwright.md) | Локальный замер на рабочей станции | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [Бенчмарк токенов CUA Driver MCP (`cua-driver`): 63 инструмента, 63 122 токена/ход и почему клиентский кеш скрывает 33,7 % схемы](./tools/cua-driver.md) | Локальный замер на рабочей станции | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Бенчмарк токенов Firecrawl MCP (`firecrawl-mcp`): 39 инструментов, 52 954 токена/ход и почему `outputSchema` съедает 43,2 % старта](./tools/firecrawl.md) | Локальный замер на рабочей станции | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [Бенчмарк токенов GitHub MCP (`github/github-mcp-server`): почему 158 инструментов сжигают 48 589 токенов/ход и почему минификация сокращает лишь 27,3 %](./tools/github.md) | Извлечение схемы из публичного репозитория | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [Бенчмарк токенов GitLab MCP (`@zereight/mcp-gitlab`): 14 601 токен на 40 базовых инструментах и расширение до 288](./tools/gitlab.md) | Локальный замер на рабочей станции | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Бенчмарк стоимости токенов Filesystem MCP: 5 769 токенов схемы (и почему повторная передача файлов на Layer 2 всё равно сжигает сессии)](./tools/filesystem.md) | Локальный замер на рабочей станции | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Бенчмарк стоимости токенов Sentry MCP: почему 79 инструментов сжигают 90 743 токена за ход (и 51,1 % из них — `outputSchema`)](./tools/sentry.md) | Локальный замер на рабочей станции | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Бенчмарк стоимости токенов Linear MCP: почему 198 инструментов сжигают 77 477 токенов за ход и как сократить это на 99,5 %](./tools/linear.md) | Локальный замер на рабочей станции | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Бенчмарк стоимости токенов Jira MCP: 63 инструмента, 22 490 токенов за ход и раздувание метаданных FastMCP](./tools/jira.md) | Локальный замер на рабочей станции | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Бенчмарк стоимости токенов Docker MCP: 19 инструментов, 3 232 токена за ход и почему дампы логов на Layer 2 важнее](./tools/docker.md) | Извлечение схемы из публичного репозитория | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Бенчмарк стоимости токенов Kubernetes MCP: 23 инструмента по умолчанию (7 094 ток./ход), опциональные наборы и раздувание объектов API](./tools/kubernetes.md) | Извлечение схемы из публичного репозитория | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [Бенчмарк расхода токенов AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`): раздувание промпт-инструкций, монорепозиторий и пакетные CLI-ответы](./tools/aws.md) | Извлечение схемы из публичного репозитория | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Бенчмарк расхода токенов Azure MCP (`Azure/azure-mcp`): 133 инструмента, 40,1 % шаблонного дублирования и превышение лимитов клиентов](./tools/azure.md) | Извлечение схемы из публичного репозитория | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Бенчмарк расхода токенов Cloudflare MCP (`cloudflare/mcp-server-cloudflare`): 172 инструмента, структурное раздувание и переход на Code Mode](./tools/cloudflare.md) | Извлечение схемы из публичного репозитория | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 3. Базы данных и хранилища (7 серверов)

| MCP-сервер | Разбор | Источник | Инструменты | Сырые токены/ход | Миниф. | Свёрнуто | Снижение |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [Бенчмарк расхода токенов PostgreSQL MCP (`crystaldba/postgres-mcp`) и руководство по оптимизации](./tools/postgresql.md) | Извлечение схемы из публичного репозитория | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [Бенчмарк расхода токенов MySQL MCP (`benborla/mcp-server-mysql`) и честный анализ отрицательной окупаемости](./tools/mysql.md) | Извлечение схемы из публичного репозитория | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [Бенчмарк расхода токенов SQLite MCP (`jparkerweb/mcp-sqlite`) и руководство по оптимизации](./tools/sqlite.md) | Локальный замер на рабочей станции | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Бенчмарк расхода токенов Redis MCP (`redis/mcp-redis`) и руководство по оптимизации](./tools/redis.md) | Извлечение схемы из публичного репозитория | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [Бенчмарк расхода токенов MongoDB MCP (`mongodb-js/mongodb-mcp-server`) и руководство по оптимизации](./tools/mongodb.md) | Извлечение схемы из публичного репозитория | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [Бенчмарк токенов BigQuery MCP (`googleapis/mcp-toolbox`): компактный Layer 1 на 1 964 токена и реальные затраты на `RECORD`/`STRUCT` в Layer 2](./tools/bigquery.md) | Извлечение схемы из публичного репозитория | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Бенчмарк токенов Supabase MCP (`@supabase/mcp-server-supabase`): 7 доменов, 562 токена инструкций и 12,6% налога на `annotations`](./tools/supabase.md) | Локальный замер на рабочей станции | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 4. Офис, знания, SaaS и автоматизация (16 серверов)

| MCP-сервер | Разбор | Источник | Инструменты | Сырые токены/ход | Миниф. | Свёрнуто | Снижение |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [Бенчмарк токенов GBrain MCP: 3 471 исходный токен, механика `parameters` и 5-серверный базовый стек](./tools/gbrain.md) | Локальный замер на рабочей станции | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Бенчмарк токенов Notion MCP (`@notionhq/notion-mcp-server`): 23 921 токен, плотность OpenAPI `inputSchema` и предел минификации](./tools/notion.md) | Локальный замер на рабочей станции | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Бенчмарк токенов Slack MCP (`korotovsky/slack-mcp-server`): аудит схем на 5 744 токена/ход и сравнение 6 инструментов оптимизации](./tools/slack.md) | Извлечение схемы из публичного репозитория | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [Бенчмарк токенов Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`): аудит пресета на 14 153 токена/ход и анализ OpenAPI-схем глубины 18](./tools/feishu-lark.md) | Локальный замер на рабочей станции | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Бенчмарк токенов Google Drive MCP (`piotr-agier/google-drive-mcp`): 42 764 токена, комбайн из 131 инструмента и дублирующие псевдонимы](./tools/google-drive.md) | Извлечение схемы из публичного репозитория | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Бенчмарк токенов Gmail MCP (`taylorwilsdon/google_workspace_mcp`): аудит на 14 167 токенов/ход и разбор Pydantic `anyOf`](./tools/gmail.md) | Извлечение схемы из публичного репозитория | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Бенчмарк токенов Airtable MCP (`airtable-mcp-server`): 5 569 токенов, 36,2% метаданных `outputSchema` и проекция записей](./tools/airtable.md) | Локальный замер на рабочей станции | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Бенчмарк токенов Salesforce MCP (`@tsmztech/mcp-server-salesforce`): аудит 7 351 токена/ход и риски корпоративных SObject-ответов](./tools/salesforce.md) | Локальный замер на рабочей станции | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [Бенчмарк токенов HubSpot MCP (`@hubspot/mcp-server`): аудит 11 753 токенов/ход и риск непагинированного чтения](./tools/hubspot.md) | Локальный замер на рабочей станции | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Бенчмарк токенов Stripe MCP (`@stripe/mcp@0.2.5`): почему 22 платежных инструмента стоят 6 357 токенов/ход и как сократить расход на 93,9%](./tools/stripe.md) | Локальный замер на рабочей станции | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Бенчмарк токенов Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`): как 5 инструментов сжигают 7 459 токенов/ход и почему 56,4% счета дает `learn_shopify_api`](./tools/shopify.md) | Локальный замер на рабочей станции | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [Бенчмарк токенов WordPress MCP (`docdyhr/mcp-wordpress`): 73 плоских REST-инструмента против адаптеров из 3 метаинструментов и снижение 10 384 токенов на 96,3%](./tools/wordpress.md) | Извлечение схемы из публичного репозитория | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Бенчмарк токенов Home Assistant MCP (`homeassistant-ai/ha-mcp`): 87 инструментов, 88 301 токен/ход и 403 nullable-блока `anyOf`](./tools/home-assistant.md) | Извлечение схемы из публичного репозитория | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Бенчмарк токенов Obsidian MCP (`mcp-obsidian`): 2 714 исходных токенов, раздувание текстами JsonLogic и защита хранилища](./tools/obsidian.md) | Локальный замер на рабочей станции | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Бенчмарк токенов Confluence MCP (`mcp-atlassian`): 13 784 токена, шум метаданных FastMCP и сравнение `mcp-compressor` против `mcp-diet`](./tools/confluence.md) | Локальный замер на рабочей станции | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [Бенчмарк токенов n8n MCP (`czlonkowski/n8n-mcp`): схемы графов рабочих процессов, 46 перечислений и снижение 13 530 токенов на 97,1%](./tools/n8n.md) | Извлечение схемы из публичного репозитория | 29 | 13,530 | 8,989 | 387 | 97.1% |
