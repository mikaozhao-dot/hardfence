# Benchmark de consumo de tokens de Jianying / CapCut MCP (`jianying-mcp`): 20 herramientas, trampas de diccionarios en docstrings y plegado del 94,2 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/jianying-capcut.md) | [简体中文](../../zh-CN/tools/jianying-capcut.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

> **Divulgación:** Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Todas las alternativas comparadas a continuación se evalúan con imparcialidad indicando sus fortalezas reales, compromisos y enlaces a repositorios; las propias limitaciones de `hardfence` (`stdio` exclusivamente, requisito de Python `3.11+`, sin Web UI ni proxy HTTP remoto y truncamiento estricto a `16KB` en lugar de re-codificación JSON sin pérdida) se declaran explícitamente, y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

En la automatización de vídeo corto en chino, **Jianying / CapCut MCP** ([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)) conecta la redacción de guiones en lenguaje natural con la generación local de JSON de borradores de Jianying. La extracción determinista sobre el AST de Python del repositorio público confirma **20 herramientas registradas que consumen 6.718 tokens brutos por turno** (una media de **336 tokens por herramienta**).

Ese titular de `6.718` tokens esconde un antipatrón clásico de FastMCP: solo `add_text_segment` quema **1.434 tokens** (`21,3 %` del servidor) porque su docstring en chino incrusta 30 claves de diccionario anidadas dentro de la prosa mientras deja sus parámetros JSON Schema como bloques `object` sin tipo. Minificar agresivamente los docstrings hasta `2.347` tokens (`-65,1 %`) rompe la corrección de los parámetros salvo que uses recuperación de esquemas bajo demanda (`mcp_discover`), que colapsa la carga inicial a **387 tokens/turno (-94,2 %)** devolviendo las especificaciones completas cuando se requieren.

---

## Procedencia de la medición y métricas principales

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** (`public_repo_extracted`) | Extracción AST determinista de definiciones `@mcp.tool()` de FastMCP |
| **Referencia de evidencia** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (commit `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | Fórmula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Herramientas expuestas** | **20** | Repartidas en 6 módulos (`draft`, `track`, `video`, `text`, `audio`, `utility`) |
| **Coste bruto de esquema (Capa 1)** | **6.718 tokens / turno** | Docstrings en chino UTF-8 multibyte elevan el conteo ponderado por bytes |
| **Promedio de tokens / herramienta** | **336 tokens** | Sesgado por `add_text_segment` (1.434) y `add_video_segment` (937) |
| **Coste de esquema minificado (`minify_tool_schema()`)** | **2.347 tokens / turno** (`-65,1 %`) | **Inseguro por sí solo**: elimina contratos de diccionarios anidados incrustados en prosa |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tokens / turno** (`-94,2 %`) | `mcp_discover` + `mcp_invoke` devuelve el esquema íntegro bajo demanda |
| **Etiquetas de inflado diagnosticadas** | `Verbose prose`, `Deep schemas` | `avg_desc=518,3` chars (18/20 multipárrafo); profundidad máxima de esquema `4` |

> **Verificación factual de alcance:** La inspección directa de `jianyingdraft/server.py` y `jianyingdraft/tool/*.py` en el commit `f312beac6091c9580e85edb4094878916b7b983d` confirma **20 herramientas implementadas** y **cero herramientas de stickers**. Aunque el `README.md` de origen enumera `add_text_bubble` y `add_text_effect`, ninguna de las dos funciones existe en `jianyingdraft/tool/text_tool.py` ni está registrada por el servidor.

---

## Desglose arquitectónico: 20 herramientas verificadas y la trampa de la minificación

En `jianyingdraft/tool/*.py`, el servidor implementa una API secuencial de ensamblado de borradores:

- **`draft_tool.py` (3):** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1):** `create_track`
- **`video_tool.py` (8):** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2):** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4):** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2):** `find_effects_by_type`, `parse_media_info`

### Las 5 herramientas más pesadas en `jianying-mcp`

| Puesto | Herramienta | Bruto | Minificado | Caída | Mecanismo de inflado en esquema y docstring |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1.434** | **182** | -87,3 % | Docstring en chino de `2.984` chars que incrusta 4 diccionarios Python por defecto (`style` 12 claves, `clip_settings` 7 claves, `border`/`stroke_style` 3 claves, `background` 8 claves = **30 claves anidadas**) + 4 `Examples:`; el esquema tipa los 4 diccionarios solo como `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79,3 % | Docstring de `1.815` chars que documenta reglas de solapamiento `target_start_end` vs `source_start_end`, dict `clip_settings`, forma `ToolResponse` y 4 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80,5 % | Docstring de `975` chars que lista 11 opciones `property_name` (`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`) + reglas de exclusión mutua mientras el esquema de `property_name` es `string` plano |
| 4 | `add_audio_segment` | **463** | **174** | -62,4 % | Docstring de `599` chars cubriendo `target_start_end`, `source_start_end`, `speed`, `volume` y `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55,1 % | Docstring de `469` chars + 10 parámetros (`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### Por qué la minificación estática rompe `jianying-mcp`
1. **La trampa del docstring `Dict[str, Any]` (`add_text_segment`: `1.434 → 182`):** Como `font`, `style`, `clip_settings`, `border` y `background` usan `Optional[Dict[str, Any]]`, FastMCP emite `{"anyOf": [{"type": "object"}, {"type": "null"}]}` sin **ningún esquema de propiedades anidadas**. Las 30 claves (`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, RGB `[0,1]` frente a `#RRGGBB`) existen *únicamente* dentro del docstring de 2.984 chars. Truncar descripciones elimina `-87,3 %` de tokens a costa de romper las llamadas de estilo.
2. **Anidamiento `anyOf` de profundidad 4:** `add_audio_effect` (`334 → 126`) y `add_video_effect` (`208 → 111`) usan `Optional[List[Optional[float]]]`, expandiéndose a esquemas JSON de profundidad 4 (`anyOf → array → items → anyOf[number, null]`).

El plegado diferido BM25 resuelve ambos problemas limpiamente: `hardfence mcp-diet` mantiene las 20 herramientas en **387 tokens/turno (-94,2 %)**, y `mcp_discover("text segment")` devuelve el **docstring completo y sin truncar de `add_text_segment`** únicamente cuando colocas texto.

---

## Análisis de costes en dos capas: encadenamiento de IDs y catálogos sin cota

### Capa 1: Apilamiento multiservidor y densidad UTF-8
En solitario, `jianying-mcp` usa `6.718` tokens brutos (`336` media/herramienta por la prosa UTF-8 de ~3 bytes en chino). Dentro de una pila creativa multiservidor —por ejemplo, junto a nuestra línea base de estación de 5 servidores (**193 herramientas = 99.331 → 387 tok/turno, `-99,6 %`**: `davinci-resolve` 37/39.780; `libtv` 70/38.413; `chrome-devtools` 33/9.165; `editroom` 44/8.502; `gbrain` 9/3.471) o `comfy-mcp` (**39 herramientas ≈ 19.341 tok/turno**)—, los esquemas sin plegar disparan rápidamente el inflado del turno 1 y las expiraciones de TTL de 5 minutos en Prompt Cache.

### Capa 2: Bola de nieve `tools/call` y trampas de `limit=None`
El ensamblado de borradores se encadena secuencialmente entre turnos:
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
Cada paso añade un JSON `ToolResponse` (`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`) al historial. Peor aún, **`find_effects_by_type(limit=None)`** (`381 → 117`) cubre 15 categorías (`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type`, etc.) y fija por defecto `limit=None` (*"None表示返回全部"*), arriesgando volcados masivos del catálogo, mientras que `add_text_animation` devuelve `suggestions: all_suggestions` cuando no hay coincidencia.

---

## Comparativa imparcial: 6 soluciones de reducción de tokens MCP

| Solución | Capa y transporte | Ahorro verificado / reportado | Fortalezas | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`managed-api`, `mcp_toolset`) | **~85 %** de reducción inicial (Anthropic Engineering) | Cero proxies locales; preserva límites de caché; expande la prosa completa de dicts bajo demanda | Acoplado a Anthropic API y Claude Code (no Cursor/Codex/Antigravity); transmite carga completa para indexación; sin tope en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Capa 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** inicial; `--shrinkfit` opcional (>20k chars) | Núcleo Rust (`Apache-2.0`) + bindings Python/TS; soporta HTTP/SSE/OAuth; `--shrinkfit` recuperable | Requiere binarios compilados Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión ni diagnóstico de colapso de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad (`stdio`, `streamable-http`, `sse`) | Alta reducción top-K BM25 (supera topes 40/128) | Binario Go + Web UI; cuarentena Tool Poisoning Attack (TPA) y escaneo SARIF | Ciclo de vida del demonio y aprobaciones de cuarentena añaden sobrecarga para guionado individual; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Aislamiento Capa 1 (`stdio`, `streamable-http`, `sse`) | Depende de la granularidad de workspaces | Web GUI Docker/Node.js con Workspaces aislados e interruptores por herramienta | Requiere Docker + BD; sin plegado BM25 automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Capa 2 (`stdio`, Python) | **59,1 %** en GitHub; **40 %–80 %+** JSON; **22,6 %** coste de resultados MCP | Serialización estructural sin pérdida (`__terse_dict__`, `__terse_table__`); se apila bajo plegadores de Capa 1 | **Sin plegado `tools/list` en Capa 1**; sobrecarga inicial de cebador; requiere plegador de Capa 1 para ahorrar en el turno 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Capa 1 + Tope `16KB` + Auditoría (`stdio`, Python `>=3.11`) | **94,2 %** Jianying (`6.718 → 387`); **99,6 %** 5 servidores (`99.331 → 387`) | Python stdlib puro (0 deps, AST cero red); plegado BM25 `<0,2ms`; tope `16KB` frena volcados `limit=None`; forense sin conexión | **Solo `stdio`** (sin Web GUI, HTTP ni OAuth); Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de compactación sin pérdida Terse |

---

## Matriz de decisión por escenario y auditoría CLI en 60 segundos

| Escenario | Mejor elección | Justificación |
| :--- | :--- | :--- |
| **Solo Claude Code**, cero middleware | **Anthropic Tool Search (`defer_loading`)** | Ahorro inicial nativo de ~85 % con expansión completa de dicts |
| **Edición local de borradores Jianying en Cursor / Codex / Claude Code** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Recorta `6.718 → 387` (`-94,2 %`), preserva documentación completa de `style` en `mcp_discover`, limita volcados `limit=None` a `16KB` |
| **Mezcla de `jianying-mcp` con MCPs remotos HTTP/OAuth** | **Atlassian Labs `mcp-compressor`** | Soporta Streamable HTTP, SSE, OAuth y `--shrinkfit` |
| **MCPs creativos de terceros no confiables** | **`mcpproxy-go`** | Carga diferida BM25 más cuarentena TPA y comprobaciones SARIF |
| **Explorar listas completas `find_effects_by_type` sin truncar** | **Plegador de Capa 1 + `Terse`** | Pliega esquemas mientras comprime sin pérdida arreglos JSON de efectos |

Ejecuta estos tres comandos sin conexión (cero llamadas de red) y pasa argumentos explícitos `keyword` + `limit` a `find_effects_by_type`:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Preguntas frecuentes (FAQ)

### 1. ¿Incluye `hey-jian-wei/jianying-mcp` herramientas de stickers o `add_text_bubble` / `add_text_effect`?
No. Auditar `jianyingdraft/server.py` y `jianyingdraft/tool/*.py` en el commit `f312beac6091c9580e85edb4094878916b7b983d` confirma **20 herramientas implementadas** y **cero herramientas de stickers**. Aunque `README.md` menciona `add_text_bubble` y `add_text_effect`, ninguna existe en `text_tool.py`.

### 2. ¿Por qué no debería usar solo minificación estática agresiva de docstrings en `jianying-mcp`?
`add_text_segment` (`1.434` tokens brutos) tipa `style`, `clip_settings`, `border` y `background` como `Optional[Dict[str, Any]]` sin tipo, documentando las 30 claves anidadas exclusivamente en prosa. El truncamiento estático (`→ 182`) borra esos contratos; `mcp_discover` ahorra **94,2 %** (`6.718 → 387`) inicialmente mientras devuelve la documentación completa del diccionario bajo demanda.

### 3. ¿Qué provoca el inflado de respuestas de Capa 2 en `jianying-mcp`?
El encadenamiento secuencial de IDs en `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` repite objetos `ToolResponse` JSON entre turnos, mientras que `find_effects_by_type` usa por defecto `limit=None` (*"None表示返回全部"*), arriesgando volcados masivos del catálogo.

### 4. ¿Por qué dispara `Deep schemas` `jianying-mcp` con solo 20 herramientas?
FastMCP convierte `Optional[List[Optional[float]]]` (`add_video_effect.params`, `add_audio_effect.params`) en esquemas JSON de profundidad 4 (`anyOf → array → items → anyOf[number, null]`).

### 5. ¿`jianying-mcp` se ha medido localmente o se ha extraído del repositorio público?
Está etiquetado explícitamente como **Extracción de esquema de repositorio público** (`public_repo_extracted`), extraído de forma determinista del repositorio `hey-jian-wei/jianying-mcp` en el commit `f312beac6091c9580e85edb4094878916b7b983d` empleando exactamente la misma fórmula `schema_minifier.py` que nuestras referencias (`193` herramientas = `99.331 → 387` tok/turno).

---

## Benchmarks relacionados
- [Benchmark maestro de consumo de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumen de benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de EditRoom MCP](../tools/editroom.md)
- [Benchmark de tokens de Adobe Premiere Pro MCP](../tools/premiere-pro.md)
- [Benchmark de tokens de DaVinci Resolve MCP](../tools/davinci-resolve.md)
- [Índice completo de benchmarks](../index.md)
