[English](../../en/tools/after-effects.md) | [简体中文](../../zh-CN/tools/after-effects.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: видео и креатив](../roundups/video-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов Adobe After Effects MCP: 57 инструментов, 22 250 токенов и почему схемы ключевых кадров не сжимаются

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Автоматизация **Adobe After Effects** через Model Context Protocol (MCP) позволяет AI-агенту собирать композиции, привязывать шаблоны данных, настраивать кривые Безье и запускать безголовый рендер `aerender`. При этом After Effects обладает одной из самых плотных структурных схем среди креативных инструментов: на 57 инструментах `after-effects-mcp@1.13.0` сжигает **22 250 токенов за ход**, а удаление текстовых описаний сжимает её лишь незначительно.

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все шесть альтернатив ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории; собственные компромиссы `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` вместо сжатия JSON без потерь) указаны явно, а все локальные замеры можно воспроизвести офлайн через `uvx hardfence mcp-audit`.

---

## Источник данных и ключевые метрики

- **Источник данных:** **Локальный замер на рабочей станции** (`local_measured`)
- **Ссылка на данные:** Живой локальный `stdio`-зонд (`mcp_probe.probe_server` с `npx -y after-effects-mcp@1.13.0`, пакет npm `after-effects-mcp@1.13.0`, репозиторий `a-y-ibrahim/after-effects-mcp`), расчёт по детерминированной формуле `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.
- **Теги диагностики раздувания:** `Verbose prose`, `Deep schemas`, `Redundant enums`

| Метрика | Измеренное значение | Примечание |
| :--- | :---: | :--- |
| **Количество инструментов** | **57** | Сравните с `Dakkshin/after-effects-mcp` (1 003★): 13 `server.tool()` в `src/index.ts` |
| **Сырой объём схемы / ход (`raw_tokens`)** | **22 250** | Превышает лимит Cursor в 40 инструментов |
| **Средний объём на один инструмент** | **390** | Раздут схемами Безье, аудио и шаблонов |
| **После статического сжатия (`minify_tool_schema()`)** | **16 355** (−26,5 %) | Схемы `keyframeOptions` сопротивляются обрезке описаний |
| **После сворачивания `hardfence mcp-diet`** | **387** | Консолидировано в `mcp_discover` + `mcp_invoke` |
| **Сокращение стартовой схемы** | **98,3 %** | `22 250 → 387` токенов/ход |

На нашей эталонной 5-серверной рабочей станции — `davinci-resolve` (`37` инструментов / `39 780` ток/ход), `libtv` (`70` инструментов / `38 413` ток/ход), `chrome-devtools` (`33` инструмента / `9 165` ток/ход), `editroom` (`44` инструмента / `8 502` ток/ход) и `gbrain` (`9` инструментов / `3 471` ток/ход) — эти **193 инструмента потребляют 99 331 токенов/ход**, а после сворачивания `hardfence mcp-diet` снижаются до **387 токенов/ход (-99,6 %)**. Наслоение `comfy-mcp` (**39 инструментов ≈ 19 341 токенов/ход**, или `17 510` в локальном зонде `v0.10.0`) и `after-effects` (`+22 250` токенов/ход) выводит нагрузку первого хода за **140 000 токенов**.

---

## Архитектура и почему `22 250 → 16 355` упирается в стену сжатия

Изучение `3 024`-строчного снимка схемы `after-effects-mcp@1.13.0` раскрывает архитектуру IPC и причины буксования сжатия текста:

1. **CEP Bridge Panel + общая папка моста + очередь `aerender`:** `check-bridge` проверяет панель AE MCP Bridge и *общую папку моста* для файлового IPC ExtendScript. `execute-script` оборачивает произвольный ExtendScript (`app`, `app.project`) в `app.beginUndoGroup`, а `run-script` и `get-results` отвечают за инспекцию только на чтение. Для рендера `start-render` блокирует интерфейс After Effects, тогда как `render-aerender` сохраняет `.aep` (`saveFirst: true`) и запускает безголовый процесс `aerender`, отслеживаемый по PID через `render-status`.
2. **Почему `keyframeOptions` сопротивляется сжатию (−26,5 % всего, <15 % на ключевых кадрах):** `set-effect-property` (`1 303 → 1 115`, **−14,4 %**) и `set-effect-keyframe` (`1 261 → 1 074`, **−14,8 %**) встраивают вложенные временные и пространственные схемы Безье **`keyframeOptions`**: `easyEase`, `easyEaseInfluence` (`0.1–100`), `interpolationIn`/`interpolationOut` (`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier` и объединения **`anyOf`** для `easeIn`/`easeOut` (одиночный объект `{speed, influence}` или поосевой массив `[{speed, influence}]`). Структурные ключевые слова JSON Schema и числовые границы нельзя удалить обрезкой описаний. `animate-to-audio` (`1 634` / `1 108`) и `animate-from-data` (`1 592` / `1 114`) дублируют `keyframeOptions` вместе с опциями нормализации (`outputMin`, `outputMax`, `curve`, `smoothingWindow`, `peakDecaySeconds`). Как и в [Premiere Pro MCP](../tools/premiere-pro.md), `analyze-audio-waveform` и `animate-to-audio` читают WAV нативно и вызывают `ffmpeg` (`AE_FFMPEG_PATH`) для MP3/M4A/AAC или видеодорожек.
3. **Привязка 500 строк данных и расхождение пакетов:** `populate-template` (`1 355` / `582`) привязывает до `500` `rows` во вложенных прекомпозициях через рекурсивные массивы `path` и разделяет автоопределение арабского/RTL (`direction: auto|rtl|ltr`) с `create-text-layer` и `localize-comp` (`819` сырых). Обратите внимание на расхождение в экосистеме: `Dakkshin/after-effects-mcp` (1 003★ на GitHub) объявляет **13** записей `server.tool()` в `src/index.ts`, тогда как пакет npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) открывает **57** инструментов.

### Топ-5 самых тяжелых инструментов (`after-effects-mcp@1.13.0`)

| Место | Инструмент | Сырые токены | Сжатые токены | Снижение | Структурный драйвер |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1 634** | **1 108** | −32,2 % | Параметры частот/сглаживания + дубликат `keyframeOptions` |
| 2 | `animate-from-data` | **1 592** | **1 114** | −30,0 % | Нормализация массива данных + объединение `anyOf` в `keyframeOptions` |
| 3 | `populate-template` | **1 355** | **582** | −57,0 % | Рекурсивные привязки `path` прекомпозиций, пакеты по 500 строк, RTL |
| 4 | `set-effect-property` | **1 303** | **1 115** | **−14,4 %** | Временное и пространственное дерево Безье `keyframeOptions` |
| 5 | `set-effect-keyframe` | **1 261** | **1 074** | **−14,8 %** | Идентичный блок `keyframeOptions` + спецификации `matchName` эффектов |

---

## Двухуровневая модель затрат: Layer 1 (tools/list) и Layer 2 (tools/call)

- **Layer 1 (`22 250 → 16 355` после сжатия):** поскольку статическое сжатие упирается в потолок `16 355` токенов, только ленивое обнаружение устраняет перерасход на первом ходе. `hardfence mcp-diet` сворачивает все 57 инструментов в **`387` токенов/ход (−98,3 %)**, загружая `set-effect-property` (`1 115` сжатых) лишь по запросу `mcp_discover` — предотвращая штрафы записи кэша на `22 250` (или `100k+`) токенов, когда превью в RAM или `aerender` превышают 5-минутный TTL.
- **Layer 2 (`tools/call`):** AE страдает от двойного раздувания во время работы: гигантских JSON DOM и эффектов (`list-available-effects` по умолчанию имеет `maxResults: 5000`, потолок `20000`; `list-project-items` — до `2000`; `list-layer-effects` с `maxDepth: 8`; `inspect-layer` — до `500` ключевых кадров на свойство) плюс мультимодальных вставок кадров (`see-frame` до `4096px`, `contact-sheet` до `64` кадров, карты отличий `match-reference`).

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Целевой слой | Транспорты и клиенты | Механизм и эффект | Ключевые преимущества | Реальные ограничения |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 | Только Claude API и Claude Code | Серверный regex/BM25; **~85 %** экономии на старте | 0 локальных прокси; сохраняет префикс кэша Claude | Привязан к Anthropic; недоступен в Cursor/Codex/Antigravity; нет сжатия Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 | Любой MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Ядро Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** | Удалённый HTTP/SSE/OAuth + `stdio`; настраиваемое сжатие | Скомпилированные бинарники Rust/PyO3/napi-rs; нет офлайн-форензики биллинга |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + безопасность | Любой MCP (`stdio`, HTTP, SSE) | Go-демон + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Карантин Tool Poisoning Attack (TPA) и SARIF-сканы; обход лимитов 40/128 | Тяжёлый демон/Web UI для одиночного моушн-дизайнера; нет сжатия JSON без потерь |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 изоляция | Любой MCP (`stdio`, HTTP, SSE) | Docker/Node.js + БД + Web GUI разделение по пространствам | Визуальное разделение стеков «Motion» и «Dev» | Нет автоматического BM25-сворачивания внутри активного пространства; задержки поддержки апстримом |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** | Любой `stdio`-клиент | Структурный JSON без потерь (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON | Сжимает массивы `list-available-effects` и `inspect-comp` без потерь; легко стекируется | **0 %** сжатия схем Layer 1; добавляет небольшой праймер; нужен Layer 1-прокси |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`, *проект автора*) | Layer 1 + лимит `16KB` + аудит | Любой `stdio`-клиент | Чистый Python >=3.11 stdlib `<0.2ms` BM25 (`387` ток/ход) + порог `16KB` (`16 384 B`) + `token-autopsy`; **98,3 %** на AE (**99,6 %** на 5 серверах) | 0 внешних зависимостей; AST-аудит 0 сетевых импортов; сворачивание и форензика кэша | **Только `stdio`** (без Web UI, HTTP и OAuth); требует **Python >=3.11**; жёсткое усечение `16KB` вместо сериализации JSON без потерь |

---

## Самоаудит за 60 секунд и матрица выбора сценария

```bash
# 1. Проверить живые stdio-схемы офлайн (держите After Effects и панель Bridge открытыми)
uvx hardfence mcp-audit

# 2. Проверить логи агента за 7 дней на обвалы кэша и гигантские ответы инструментов
uvx hardfence autopsy --days 7
```

| Сценарий After Effects | Рекомендуемое решение | Почему |
| :--- | :--- | :--- |
| **Только Claude Code + лёгкий сервер `Dakkshin` на 13 инструментов** | Anthropic `defer_loading: true` | Не требует локального прокси |
| **Мультиклиентная станция моушна (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` ток/ход) | Сворачивание `stdio` с 0 зависимостей для всех креативных серверов + порог `16KB` |
| **Интенсивная инспекция JSON `populate-template` / `inspect-comp`** | Layer 1-прокси + **Terse** в связке | Срезает налог `keyframeOptions` на 1-м ходе и сжимает JSON-массивы без потерь |
| **Удалённый HTTP/OAuth или ненадёжные плагины сообщества** | `mcp-compressor` или `mcpproxy-go` | Удалённый транспорт с авторизацией или TPA-карантин |

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему статическое сжатие (`minify_tool_schema()`) сокращает `after-effects-mcp@1.13.0` всего на 26,5 % (`22 250 → 16 355`)?
Такие инструменты, как `set-effect-property` (`1 303 → 1 115`, −14,4 %) и `set-effect-keyframe` (`1 261 → 1 074`, −14,8 %), несут плотные структурные схемы `keyframeOptions` (`anyOf` для скалярного или поосевого сглаживания, пространственные касательные, числовые ограничения), которые обрезка текста не может удалить.

### 2. Почему в некоторых бенчмарках для After Effects MCP указано 13 инструментов вместо 57?
`Dakkshin/after-effects-mcp` (1 003★ на GitHub) определяет **13** записей `server.tool()` в `src/index.ts`, тогда как опубликованный пакет npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`), замеренный здесь, выставляет **57** инструментов (`22 250` сырых токенов).

### 3. Ломает ли порог `16KB` в `hardfence` вызов `list-available-effects`?
Вывод свыше `16 384` байт аккуратно усекается с подсказками по пагинации, поэтому случайный вызов с `maxResults: 5000` не обрушит контекст. Задавайте консервативное значение `maxResults` (`50`–`100`) или подключайте **Terse** для компактного JSON без потерь.

### 4. Что лучше вызывать агенту: `start-render` или `render-aerender`?
Предпочитайте `render-aerender`: он запускает фоновый безголовый процесс `aerender` для сохранённого `.aep` и позволяет `render-status` опрашивать прогресс без блокировки интерфейса After Effects или панели CEP Bridge.

---

## Связанные бенчмарки и навигация

- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: видео и креатив](../roundups/video-mcp-token-benchmark.md)
- **Смежные инструменты постпродакшена:** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Индекс локали:** [Индекс RU](../index.md)
