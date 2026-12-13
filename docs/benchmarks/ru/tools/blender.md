[English](../../en/tools/blender.md) | [简体中文](../../zh-CN/tools/blender.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: видео и креатив](../roundups/video-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов Blender MCP (`blender-mcp`): 26 официальных инструментов, раздувание RST-документации и сворачивание на 93,0 %

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Когда инженеры слышат «Blender MCP», многие представляют сторонние плагины для текстур Polyhaven или моделей Sketchfab. Однако прямое зондирование **официального расширения `blender-mcp` от Blender Lab** (`ant.dir.gh.blender.blender-mcp`) раскрывает совершенно иную, ориентированную на инженерию **архитектуру из 26 инструментов**, потребляющую **5 551 сырой токен за ход** (**214 токенов на один инструмент**).

Удивительно, но главный пожиратель токенов на первом ходе в Blender — вовсе не параметры 3D-геометрии: **31,8 % (`1 767` токенов) дают всего три встроенных инструмента RST-документации** (`get_python_api_docs`, `search_manual_docs`, `search_api_docs`), усугублённые метаданными Pydantic (`title`/`outputSchema`/`annotations`) и дублированием интерактивных и CLI-пар. Сворачивание этих 26 инструментов через `hardfence mcp-diet` снижает нагрузку первого хода до **387 токенов/ход (-93,0 %)**.

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все шесть альтернатив ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории; собственные компромиссы `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` вместо сжатия JSON без потерь) указаны явно, а все локальные замеры можно воспроизвести офлайн через `uvx hardfence mcp-audit`.

---

## Источник данных и ключевые метрики

| Метрика | Значение | Примечание |
| :--- | :--- | :--- |
| **Источник данных** | **Локальный замер на рабочей станции** (`local_measured`) | Живой `stdio`-зонд `tools/list` через `mcp_probe.probe_server` |
| **Ссылка на данные** | Расширение Claude Desktop `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), ext `v1.0.1` / pkg `v1.0.0`, `GPL-3.0-or-later`) | Формула: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Количество инструментов** | **26** | Интерактивный + `--background` CLI `bpy`, RST-документация, диагностика `.blend`, сцена/вьюпорт |
| **Сырой объём схемы (Layer 1)** | **5 551 токен/ход** | `1 767` токенов (`31,8 %`) дают 3 инструмента RST-документации |
| **Средний объём на один инструмент** | **214 токенов** | Перекошен за счёт `get_python_api_docs` (`806`) и метаданных FastMCP |
| **После статического сжатия** | **1 982 токена/ход** (`-64,3 %`) | Удаляет `title`, `outputSchema`, `annotations` и длинные RST-описания |
| **После сворачивания `hardfence mcp-diet`** | **387 токенов/ход** (`-93,0 %`) | Фиксированное микроядро `mcp_discover` + `mcp_invoke` |
| **Теги диагностики раздувания** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `56` полей `title`; `24/26` `outputSchema`; `26/26` `annotations`; 22-элементный enum `area_ui_type` |

> **Примечание о границах экосистемы:** Данный бенчмарк измеряет **официальный `blender-mcp` от Blender Lab** (`https://projects.blender.org/lab/blender_mcp`), чьи 26 проверенных инструментов содержат **ноль** интеграций с Polyhaven, Sketchfab, Hyper3D Rodin или Hunyuan3D. Отдельный форк сообщества `ahujasid/blender-mcp` предоставляет инструменты маркетплейсов по другой схеме и не смешивается с этим официальным замером.

---

## Разбор архитектуры: 26 инструментов, CLI-пары и шум метаданных

Официальный `blender-mcp` от Blender Lab организует 26 инструментов в шесть групп:

1. **Выполнение Python (2):** `execute_blender_code` (живой интерактивный аддон Blender `bpy` со словарём `result`) и `execute_blender_code_for_cli` (`blender --background <blend_file>`).
2. **Встроенная RST-документация (3):** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Диагностика `.blend`-файлов — пары интерактив + `*_for_cli` (10):** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 зеркал `*_for_cli`.
4. **Инспекция графа сцены (2):** `get_objects_summary`, `get_object_detail_summary`.
5. **Снимки вьюпорта, макет и рендеры (5):** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **Навигация по рабочему пространству (4):** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### Топ-5 самых тяжелых инструментов в Blender Lab `blender-mcp`

| Место | Инструмент | Сырые | После сжатия | Снижение | Почему раздувается |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90,1 % | **Докстринг на 2 459 символов**, описывающий поиск `*` / `X.*` и 6 вариантов `kind` в ответе (`exact` с порогом `32 KB`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) + `outputSchema` и `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76,5 % | **Докстринг на 1 065 символов** про токенизацию, фильтрацию стоп-слов, `context` и расширение `index` по встроенному RST-руководству + `outputSchema` и `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76,3 % | **Докстринг на 1 074 символов**, дублирующий правила `search_manual_docs` для Python API RST + `outputSchema` и `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33,9 % | **22-элементный enum `area_ui_type`** (от `VIEW_3D` до `PREFERENCES`) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71,0 % | **Докстринг на 345 символов** для `bpy`, словаря `result` и запрета фонового режима + `outputSchema` + `annotations` (`destructiveHint: true`) |

В совокупности три структурных фактора объясняют падение при сжатии `5 551 → 1 982` (`-64,3 %`): руководства по поиску RST (`1 767` токенов = `31,8 %`), метаданные FastMCP (`56` ключей `title`, `24/26` `outputSchema`, `26/26` `annotations`) и шесть пар интерактив/`*_for_cli`.

---

## Двухуровневая модель затрат: Layer 1 (tools/list) и Layer 2 (tools/call)

### Layer 1: мультисерверная нагрузка и обвалы кэша при рендере
Связка Blender (`5 551`) с [`comfy-mcp`](../tools/comfy-mcp.md) (`39` инструментов ≈ `19 341` токенов/ход в базовом ориентире; `17 510` на живом замере v0.10.0) уже превышает `24 800` токенов/ход; рядом с нашим 5-серверным базовым стеком рабочей станции (**193 инструмента = 99 331 → 387 ток/ход, `-99,6 %`**: `davinci-resolve` `37` / `39 780`; `libtv` `70` / `38 413`; `chrome-devtools` `33` / `9 165`; `editroom` `44` / `8 502`; `gbrain` `9` / `3 471`) стартовые схемы уходят за `104 000` токенов. Рендеры вьюпорта Cycles/EEVEE (`render_viewport_to_path`) и фоновые прогоны `.blend` регулярно превышают **5-минутный TTL Prompt Cache**, вызывая полную перезапись кэша.

### Layer 2: снежный ком ответов `tools/call` в `blender-mcp`
- **`get_objects_summary` и `get_object_detail_summary`:** сложные сцены выгружают полное дерево коллекций, трансформации, модификаторы, ограничения и ссылки на материалы/блоки данных.
- **`get_screenshot_of_area_as_image` и `get_screenshot_of_window_as_image`:** оба используют `size_limit_in_bytes=0` по умолчанию, вставляя полные `base64` PNG-кадры в историю. Между итерациями lookdev используйте `render_thumbnail_to_path` или `get_screenshot_of_window_as_json`.
- **`get_python_api_docs` и `search_*_docs`:** возвращают до **32 KB** RST-текста + `examples` (`{path, content}`), либо `max_results=20`, расширенный через `index`.
- **`execute_blender_code`:** неограниченные словари `result` из `bpy`-запросов повторяются на каждом следующем ходе.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Слой и транспорт | Подтверждённый / заявленный эффект | Ключевые преимущества | Реальные ограничения |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | **~85 %** на старте (Anthropic Engineering) | 0 локальных прокси; сохраняет границы кэша; повышает точность выбора | Привязан к Anthropic API и Claude Code (нет в Cursor/Codex/Antigravity); передаёт полный payload для индексации; нет лимита Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** на старте; опция `--shrinkfit` (>20 000 символов) | Ядро на Rust (`Apache-2.0`) + привязки Python/TS; поддержка HTTP/SSE/OAuth; восстанавливаемый `--shrinkfit` | Требует скомпилированных бинарников Rust/PyO3/napi-rs; нет офлайн-аудита сессий и разбора обвалов кэша |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + безопасность (`stdio`, `streamable-http`, `sse`) | Высокое сокращение BM25 top-K (обходит лимиты 40/128) | Бинарник Go + Web UI; карантин Tool Poisoning Attack (TPA) и сканирование SARIF | Жизненный цикл демона и одобрение карантина избыточны для одиночной работы в Blender; нет сжатия JSON Layer 2 без потерь |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 изоляция (`stdio`, `streamable-http`, `sse`) | Зависит от гранулярности разбиения Workspace | Docker/Node.js Web GUI с изолированными пространствами и переключателями инструментов | Нужны Docker + БД; внутри активного пространства нет автоматического BM25-сворачивания; задержки в поддержке апстрима |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`stdio`, Python) | **59,1 %** на GitHub API; **40 %–80 %+** на JSON; **22,6 %** на стоимости MCP-результатов | Сериализация без потерь (`__terse_dict__`, `__terse_table__`); укладывается под Layer 1-прокси | **Не сворачивает стартовые схемы `tools/list`**; одноразовый праймер формата; требует Layer 1-прокси для экономии на 1-м ходе |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит (`stdio`, Python `>=3.11`) | **93,0 %** на Blender (`5 551 → 387`); **99,6 %** на 5-серверном стеке (`99 331 → 387`) | Чистый Python stdlib (0 зависимостей, AST-проверка 0 сети); BM25 `<0.2ms`; порог `16KB` страхует от дампов `32 KB` RST/сцен; офлайн-форензика | **Только `stdio`** (без Web UI, HTTP и OAuth); Python `>=3.11`; жёсткое усечение `16KB` (`16 384 B`) вместо сжатия Terse без потерь |

---

## Самоаудит за 60 секунд и матрица выбора сценария

| Сценарий | Лучший выбор | Обоснование |
| :--- | :--- | :--- |
| **Только Claude Desktop / Claude Code** | **Anthropic Tool Search (`defer_loading`)** | Нативная экономия ~85 % без локальных прокси |
| **Мультиклиент 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Сокращает `blender-mcp` `5 551 → 387` (`-93,0 %`), сочетается с `comfy-mcp` (`39` инструментов, `19 341 → 387`), ставит лимит `16KB` на RST и дампы сцен |
| **Гибрид локального Blender + удалённых HTTP/OAuth API** | **Atlassian Labs `mcp-compressor`** | Поддержка Streamable HTTP, SSE, OAuth и `--shrinkfit` |
| **Непроверенные сторонние 3D/игровые MCP** | **`mcpproxy-go`** | Ленивая загрузка BM25 плюс TPA-карантин и проверки SARIF |
| **Инспекция крупных JSON `get_objects_summary` без потерь** | **Layer 1-сворачивание + `Terse`** | Сворачивает схемы и сжимает JSON коллекций/объектов на 40–80 %+ |

Выполните три офлайн-команды (0 сетевых вызовов) для аудита вашего стека Blender и включения сворачивания:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Часто задаваемые вопросы (FAQ)

### 1. Почему в этом обзоре Blender MCP не измерялись инструменты Polyhaven, Sketchfab или Hyper3D Rodin?
Потому что локально измеренное официальное расширение **Blender Lab `blender-mcp`** (`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`) выставляет **26 инструментов** для выполнения `bpy`, встроенной RST-документации, диагностики `.blend`, сводок сцены, скриншотов/рендеров и переключения вкладок — с **нулевым** набором маркетплейсов. Интеграции с каталогами ассетов принадлежат отдельному форку сообщества `ahujasid/blender-mcp`.

### 2. Почему три инструмента документации потребляют 31,8 % стартовых токенов Blender MCP?
`get_python_api_docs` (`806`), `search_manual_docs` (`481`) и `search_api_docs` (`480`) встраивают правила поискового синтаксиса, списки стоп-слов и шесть вариантов структуры ответа (`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) в докстринги вместе с `outputSchema` и `annotations` (`1 767 / 5 551 = 31,8 %`).

### 3. Зачем в `blender-mcp` нужны дубликаты `*_for_cli` для шести инструментов?
Интерактивные инструменты (`execute_blender_code` и пять `get_blendfile_summary_*`) общаются с работающим аддоном Blender, а зеркала `*_for_cli` принимают `blend_file` и запускают `blender --background`. Дублирование расширяет каталог до 26 инструментов и копирует метаданные Pydantic в каждой паре.

### 4. Какие вызовы Blender MCP дают наибольшее раздувание Layer 2 во время работы?
`get_objects_summary` (дерево коллекций), `get_object_detail_summary` (модификаторы/ограничения/материалы), `get_python_api_docs` (до `32 KB` RST + примеры), `search_*_docs` (`max_results=20`, расширение через `index`) и `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` с `size_limit_in_bytes=0`.

### 5. Сохраняет ли `hardfence mcp-diet` 22-элементное перечисление `area_ui_type` в Blender?
Да. В состоянии покоя `mcp-diet` сворачивает все 26 инструментов с `5 551` до `387` токенов/ход (`-93,0 %`). Запрос `mcp_discover("screenshot area")` возвращает `get_screenshot_of_area_as_image` со всеми 22 значениями перечисления `area_ui_type` (`VIEW_3D` до `PREFERENCES`) по требованию.

---

## Связанные бенчмарки и навигация

- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: видео и креатив](../roundups/video-mcp-token-benchmark.md)
- **Смежные обзоры 3D и AIGC:** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [Unity MCP](../tools/unity.md) · [Unreal Engine MCP](../tools/unreal-engine.md)
- **Индекс локали:** [Индекс RU](../index.md)
