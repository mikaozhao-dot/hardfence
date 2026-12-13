[English](../../en/tools/jianying-capcut.md) | [简体中文](../../zh-CN/tools/jianying-capcut.md) | [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Обзор: видео и креатив](../roundups/video-mcp-token-benchmark.md) | [Индекс RU](../index.md)

# Бенчмарк токенов Jianying / CapCut MCP (`jianying-mcp`): 20 инструментов, ловушка словарей в докстрингах и сворачивание на 94,2 %

> Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


В автоматизации коротких видео на базе Jianying / CapCut проект **Jianying / CapCut MCP** ([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)) связывает генерацию сценариев на естественном языке с локальными черновиками JSON для Jianying. Детерминированный разбор Python AST по исходному коду публичного репозитория подтверждает **20 зарегистрированных инструментов, потребляющих 6 718 сырых токенов за ход** (в среднем **336 токенов на один инструмент**).

За цифрой `6 718` скрывается классический антипаттерн FastMCP: один только инструмент `add_text_segment` сжигает **1 434 токена** (`21,3 %` всего сервера), потому что его китайский докстринг прячет 30 вложенных ключей словарей прямо в тексте, оставляя поля JSON Schema нетипизированными `object`-блоками. Агрессивное сжатие описаний до `2 347` токенов (`-65,1 %`) ломает корректность параметров — в отличие от подгрузки по требованию через `mcp_discover`, которая снижает стартовую нагрузку до **387 токенов/ход (-94,2 %)** с сохранением полной спецификации.

> **Раскрытие информации:** Я являюсь автором проекта [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (открытая лицензия MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Все шесть альтернатив ниже оцениваются объективно с учётом их реальных преимуществ, ограничений и ссылок на репозитории; собственные компромиссы `hardfence` (поддержка только `stdio`, требование Python `>=3.11`, отсутствие Web UI и HTTP/OAuth-прокси, жёсткое усечение ответов свыше `16KB` вместо сжатия JSON без потерь) указаны явно, а все локальные замеры можно воспроизвести офлайн через `uvx hardfence mcp-audit`.

---

## Источник данных и ключевые метрики

| Метрика | Значение | Примечание |
| :--- | :--- | :--- |
| **Источник данных** | **Извлечение схемы из публичного репозитория** (`public_repo_extracted`) | Детерминированный AST-разбор определений FastMCP `@mcp.tool()` |
| **Ссылка на данные** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (коммит `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | Формула: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Зарегистрировано инструментов** | **20** | В 6 модулях (`draft`, `track`, `video`, `text`, `audio`, `utility`) |
| **Сырой объём схемы (Layer 1)** | **6 718 токенов/ход** | Многобайтные UTF-8 докстринги на китайском повышают плотность в байтах |
| **Средний объём на один инструмент** | **336 токенов** | Перекошен за счёт `add_text_segment` (`1 434`) и `add_video_segment` (`937`) |
| **После статического сжатия** | **2 347 токенов/ход** (`-65,1 %`) | **Небезопасно само по себе**: удаляет контракты вложенных словарей |
| **После сворачивания `hardfence mcp-diet`** | **387 токенов/ход** (`-94,2 %`) | `mcp_discover` + `mcp_invoke` отдаёт полную схему по требованию |
| **Теги диагностики раздувания** | `Verbose prose`, `Deep schemas` | `avg_desc=518.3` символов (`18/20` многоабзацные); макс. глубина `4` |

> **Фактическая проверка границ репозитория:** Прямая инспекция `jianyingdraft/server.py` и `jianyingdraft/tool/*.py` в коммите `f312beac6091c9580e85edb4094878916b7b983d` подтверждает наличие ровно **20 реализованных инструментов** и **полное отсутствие инструментов стикеров**. Хотя в `README.md` апстрима упомянуты `add_text_bubble` и `add_text_effect`, ни одна из этих функций не реализована в `jianyingdraft/tool/text_tool.py` и не регистрируется сервером.

---

## Разбор архитектуры: 20 проверенных инструментов и ловушка статического сжатия

В файлах `jianyingdraft/tool/*.py` сервер реализует последовательный API сборки черновика:

- **`draft_tool.py` (3):** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1):** `create_track`
- **`video_tool.py` (8):** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2):** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4):** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2):** `find_effects_by_type`, `parse_media_info`

### Топ-5 самых тяжелых инструментов в `jianying-mcp`

| Место | Инструмент | Сырые | После сжатия | Снижение | Механизм раздувания схемы и докстринга |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1 434** | **182** | -87,3 % | **Докстринг на 2 984 символов** с 4 Python-словарями по умолчанию (`style` 12 ключей, `clip_settings` 7 ключей, `border`/`stroke_style` 3 ключа, `background` 8 ключей = **30 вложенных ключей**) + 4 блока `Examples:`; схема типизирует все 4 словаря только как `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79,3 % | **Докстринг на 1 815 символов**, описывающий правила перекрытия `target_start_end` vs `source_start_end`, словарь `clip_settings`, структуру `ToolResponse` и 4 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80,5 % | **Докстринг на 975 символов** со списком 11 вариантов `property_name` (`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`) и правилами взаимоисключения при простом типе `string` в схеме |
| 4 | `add_audio_segment` | **463** | **174** | -62,4 % | **Докстринг на 599 символов**, покрывающий `target_start_end`, `source_start_end`, `speed`, `volume` и `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55,1 % | **Докстринг на 469 символов** + 10 параметров (`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### Почему статическое сжатие ломает `jianying-mcp`
1. **Ловушка `Dict[str, Any]` в докстринге (`add_text_segment`: `1 434 → 182`):** Поскольку `font`, `style`, `clip_settings`, `border` и `background` используют аннотацию `Optional[Dict[str, Any]]`, FastMCP генерирует `{"anyOf": [{"type": "object"}, {"type": "null"}]}` без **вложенных свойств**. Все 30 ключей (`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, диапазоны RGB `[0,1]` против `#RRGGBB`) существуют *только* внутри `2 984`-символьного докстринга. Урезание описаний убирает `-87,3 %` токенов ценой сломанных вызовов оформления текста.
2. **Вложенность `anyOf` глубиной 4:** `add_audio_effect` (`334 → 126`) и `add_video_effect` (`208 → 111`) используют `Optional[List[Optional[float]]]`, разворачивающийся в JSON Schema глубиной 4 уровня (`anyOf → array → items → anyOf[number, null]`).

Ленивое BM25-сворачивание решает обе проблемы: `hardfence mcp-diet` держит все 20 инструментов в **387 токенах/ход (-94,2 %)**, а запрос `mcp_discover("text segment")` возвращает **полный, неурезанный докстринг `add_text_segment`** только при работе с титрами.

---

## Двухуровневая модель затрат: Layer 1 (tools/list) и Layer 2 (tools/call)

### Layer 1: мультисерверное накопление и плотность UTF-8
Сам по себе `jianying-mcp` потребляет `6 718` сырых токенов (`336` в среднем на один инструмент из-за 3-байтовых UTF-8 иероглифов в докстрингах). Внутри многосерверного творческого стека — например, рядом с нашим 5-серверным базовым стеком рабочей станции (**193 инструмента = 99 331 → 387 ток/ход, `-99,6 %`**: `davinci-resolve` `37` / `39 780`; `libtv` `70` / `38 413`; `chrome-devtools` `33` / `9 165`; `editroom` `44` / `8 502`; `gbrain` `9` / `3 471`) или `comfy-mcp` (**39 инструментов ≈ 19 341 ток/ход**) — развёрнутые схемы быстро раздувают первый ход и усугубляют сброс 5-минутного Prompt Cache.

### Layer 2: цепочки ID в `tools/call` и ловушки `limit=None`
Сборка черновика идёт последовательно через ходы:
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
Каждый шаг добавляет в историю JSON-объект `ToolResponse` (`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`). Ещё опаснее **`find_effects_by_type(limit=None)`** (`381 → 117`): инструмент охватывает 15 категорий (`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type` и др.) со значением по умолчанию `limit=None` (*`None表示返回全部`*), что грозит выгрузкой целого каталога, а `add_text_animation` при несовпадении возвращает полный массив `suggestions: all_suggestions`.

---

## Объективное сравнение 6 решений для сокращения расхода токенов MCP

| Решение | Слой и транспорт | Подтверждённый / заявленный эффект | Ключевые преимущества | Реальные ограничения |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | **~85 %** на старте (Anthropic Engineering) | 0 локальных прокси; сохраняет границы кэша; раскрывает полные докстринги словарей по запросу | Привязан к Anthropic API и Claude Code (нет в Cursor/Codex/Antigravity); передаёт полный payload для индексации; нет лимита Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** на старте; опция `--shrinkfit` (>20 000 символов) | Ядро на Rust (`Apache-2.0`) + привязки Python/TS; поддержка HTTP/SSE/OAuth; восстанавливаемый `--shrinkfit` | Требует скомпилированных бинарников Rust/PyO3/napi-rs; нет офлайн-аудита сессий и разбора обвалов кэша |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + безопасность (`stdio`, `streamable-http`, `sse`) | Высокое сокращение BM25 top-K (обходит лимиты 40/128) | Бинарник Go + Web UI; карантин Tool Poisoning Attack (TPA) и сканирование SARIF | Жизненный цикл демона и одобрение карантина избыточны для сольной сборки черновиков; нет сжатия JSON Layer 2 без потерь |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 изоляция (`stdio`, `streamable-http`, `sse`) | Зависит от гранулярности разбиения Workspace | Docker/Node.js Web GUI с изолированными пространствами и переключателями инструментов | Нужны Docker + БД; внутри активного пространства нет автоматического BM25-сворачивания; задержки в поддержке апстрима |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`stdio`, Python) | **59,1 %** на GitHub API; **40 %–80 %+** на JSON; **22,6 %** на стоимости MCP-результатов | Сериализация без потерь (`__terse_dict__`, `__terse_table__`); укладывается под Layer 1-прокси | **Не сворачивает стартовые схемы `tools/list`**; одноразовый праймер формата; требует Layer 1-прокси для экономии на 1-м ходе |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(проект автора)* | Layer 1 + лимит `16KB` + аудит (`stdio`, Python `>=3.11`) | **94,2 %** на Jianying (`6 718 → 387`); **99,6 %** на 5-серверном стеке (`99 331 → 387`) | Чистый Python stdlib (0 зависимостей, AST-проверка 0 сети); BM25 `<0.2ms`; потолок `16KB` страхует от дампов `limit=None`; офлайн-форензика | **Только `stdio`** (без Web UI, HTTP и OAuth); Python `>=3.11`; жёсткое усечение `16KB` (`16 384 B`) вместо сжатия Terse без потерь |

---

## Самоаудит за 60 секунд и матрица выбора сценария

| Сценарий | Лучший выбор | Обоснование |
| :--- | :--- | :--- |
| **Только Claude Code**, 0 прокси | **Anthropic Tool Search (`defer_loading`)** | Нативная экономия ~85 % с полным раскрытием словарей |
| **Локальная сборка Jianying в Cursor / Codex / Claude Code** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Снижает `6 718 → 387` (`-94,2 %`), сохраняет 30 ключей `style` в `mcp_discover`, режет дампы `limit=None` на `16KB` |
| **Смешение `jianying-mcp` с удалёнными HTTP/OAuth MCP** | **Atlassian Labs `mcp-compressor`** | Поддержка Streamable HTTP, SSE, OAuth и `--shrinkfit` |
| **Непроверенные сторонние креативные MCP** | **`mcpproxy-go`** | Ленивая загрузка BM25 плюс TPA-карантин и проверки SARIF |
| **Просмотр полных списков `find_effects_by_type` без усечения** | **Layer 1-сворачивание + `Terse`** | Сворачивает схемы и сжимает JSON-массивы эффектов без потерь |

Выполните три офлайн-команды (0 сетевых запросов) и всегда передавайте явные `keyword` + `limit` в `find_effects_by_type`:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Часто задаваемые вопросы (FAQ)

### 1. Есть ли в `hey-jian-wei/jianying-mcp` инструменты для стикеров или `add_text_bubble` / `add_text_effect`?
Нет. Аудит `jianyingdraft/server.py` и `jianyingdraft/tool/*.py` на коммите `f312beac6091c9580e85edb4094878916b7b983d` подтверждает ровно **20 реализованных инструментов** и **ноль инструментов для стикеров**. Хотя `README.md` упоминает `add_text_bubble` и `add_text_effect`, ни одна из этих функций не существует в `text_tool.py`.

### 2. Почему нельзя применять агрессивное сжатие описаний в одиночку к `jianying-mcp`?
`add_text_segment` (`1 434` сырых токенов) задаёт `style`, `clip_settings`, `border` и `background` как нетипизированные `Optional[Dict[str, Any]]`, документируя все 30 вложенных ключей исключительно в тексте. Статическое урезание (`→ 182`) удаляет эти контракты; `mcp_discover` экономит **94,2 %** (`6 718 → 387`) на старте, возвращая полную документацию словарей по требованию.

### 3. Что вызывает раздувание ответов на Layer 2 в `jianying-mcp`?
Последовательное связывание ID в цепочке `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` прокручивает JSON `ToolResponse` через ходы, а `find_effects_by_type` по умолчанию выставляет `limit=None` (*`None表示返回全部`*), провоцируя огромные выгрузки каталога.

### 4. Почему `jianying-mcp` получает тег `Deep schemas` при всего 20 инструментах?
FastMCP превращает `Optional[List[Optional[float]]]` (`add_video_effect.params`, `add_audio_effect.params`) в JSON Schema глубиной 4 уровня (`anyOf → array → items → anyOf[number, null]`).

### 5. Данные для `jianying-mcp` получены через замер на станции или из публичного репозитория?
Статья явно промаркирована как **Извлечение схемы из публичного репозитория** (`public_repo_extracted`) по коммиту `f312beac6091c9580e85edb4094878916b7b983d` репозитория `hey-jian-wei/jianying-mcp` с применением той же детерминированной формулы `schema_minifier.py`, что и на 5-серверном стеке (`193` инструмента = `99 331 → 387` ток/ход).

---

## Связанные бенчмарки и навигация

- **Сводная таблица:** [Сводная таблица 50 MCP](../roundups/50-mcp-token-benchmark.md)
- **Обзор категории:** [Обзор: видео и креатив](../roundups/video-mcp-token-benchmark.md)
- **Смежные обзоры:** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Индекс локали:** [Индекс RU](../index.md)
