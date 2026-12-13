# Benchmark de consumo de tokens de EditRoom MCP: 44 herramientas, dispersión plana de parámetros y plegado del 95,4 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/editroom.md) | [简体中文](../../zh-CN/tools/editroom.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

> **Divulgación:** Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Todas las alternativas comparadas a continuación se evalúan con imparcialidad indicando sus fortalezas reales, compromisos y enlaces a repositorios; las propias limitaciones de `hardfence` (`stdio` exclusivamente, requisito de Python `3.11+`, sin Web UI ni proxy HTTP remoto y truncamiento estricto a `16KB` en lugar de re-codificación JSON sin pérdida) se declaran explícitamente, y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

A primera vista, **EditRoom MCP** parece engañosamente ligero frente a puentes monolíticos de posproducción como DaVinci Resolve MCP. Sus descripciones promedian apenas 167 chars y sus definiciones de estación carecen por completo de ruido de metadatos `$schema`, `title`, `outputSchema` o `annotations`. Aun así, al sondear EditRoom localmente se comprueba que sus **44 herramientas consumen 8.502 tokens por turno**, y la minificación estática de esquemas (`minify_tool_schema()`) apenas recorta un **20,1 %** (`6.792` tokens desde `8.502`).

¿Por qué un servidor NLE conciso resiste la minificación estática? EditRoom reparte su superficie de edición en 44 endpoints dedicados con listas de parámetros anchas y planas (solo `set_transform` empaqueta 24 propiedades) y opera junto a servidores creativos más pesados en producción diaria. Comprender esa huella —junto con los volcados en Capa 2 de línea de tiempo y cuadrículas de fotogramas— explica por qué el plegado diferido BM25 supera al recorte de prosa sobre esquemas NLE planos.

---

## Procedencia de la medición y métricas principales

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** (`local_measured`) | Sondeado directamente desde definiciones MCP locales de estación |
| **Referencia de evidencia** | `Antigravity workstation MCP cache (~/.gemini/antigravity/mcp/editroom/*.json, 44 definiciones de herramientas)` | Fórmula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Herramientas expuestas** | **44** | Biblioteca multimedia, línea de tiempo, transform/efectos/color/subtítulos, exportación |
| **Coste bruto de esquema (Capa 1)** | **8.502 tokens / turno** | Inyectado en el prefijo del sistema en cada turno |
| **Promedio de tokens / herramienta** | **193 tokens** | Media moderada por herramienta, multiplicada por dispersión de 44 herramientas |
| **Coste de esquema minificado (`minify_tool_schema()`)** | **6.792 tokens / turno** (desde `8.502`, `-20,1 %`) | La minificación estática solo ahorra 1.710 tokens |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tokens / turno** (`-95,4 %` desde `8.502`) | Micronúcleo fijo `mcp_discover` + `mcp_invoke` |
| **Etiquetas de inflado diagnosticadas** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Impulsado por superficies anchas de parámetros y 44 herramientas |

### Contexto multiservidor en estación (línea base de 5 servidores residentes)

EditRoom rara vez funciona aislado. En nuestra estación diaria de vídeo en macOS, forma parte de una pila de **5 servidores residentes**:

| Servidor MCP | Rol en la pila | Herramientas | Tokens brutos / turno | Media / herram. |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Línea de tiempo DaVinci Resolve, Color, Media Pool, Deliver | 37 | 39.780 | 1.075 |
| [`libtv`](../tools/libtv.md) | Storyboard generativo, lienzo de nodos, vídeo/imagen asíncrono | 70 | 38.413 | 549 |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Inspección en navegador, depuración DOM/CSS, publicación | 33 | 9.165 | 278 |
| **`editroom`** | **Ensamblado NLE rápido, subtítulos, audio y exportación** | **44** | **8.502** | **193** |
| `gbrain` | Base de conocimiento persistente de proyecto y memoria de guion | 9 | 3.471 | 386 |
| **Total 5 servidores residentes** | **Línea base estándar diaria de estación** | **193** | **99.331** | **515** |
| **Plegado (`hardfence mcp-diet`)** | **Micronúcleo de 2 herramientas para los 5 servidores** | **2** | **387** | **-99,6 %** |

Añadir `comfy-mcp` local (**39 herramientas ≈ 19.341 tok/turno** línea base bloqueada; la sonda en vivo de `comfy_mcp` v0.10.0 arroja `17.510` tokens brutos) lleva la pila creativa de 6 servidores a **232 herramientas** y **118.672 tokens/turno (>118.000)** antes de comenzar el turno 1.

---

## Desglose arquitectónico: 44 herramientas y por qué minificar solo recorta el 20,1 %

EditRoom divide sus 44 herramientas en cuatro grupos funcionales:

1. **Biblioteca multimedia, búsqueda e inspección IA (8):** `import_media`, `download_media`, `list_media`, `analyze_media`, `look_at_media`, `note_media`, `search_media`, `get_transcript`.
2. **Operaciones de línea de tiempo y clips (13):** `add_clip`, `add_solid`, `add_title`, `add_track`, `delete_clips`, `detach_audio`, `duplicate_clip`, `freeze_frame`, `move_clip`, `reverse_clip`, `split_clip`, `trim_clip`, `auto_edit`.
3. **Transformación, efectos, color, audio y subtítulos (12):** `list_looks`, `set_audio`, `set_captions`, `set_effects`, `set_grade`, `set_solid_color`, `set_speed`, `set_speed_ramp`, `set_title_style`, `set_transform`, `set_transition`, `set_track`.
4. **Proyecto, secuencia, marcadores, reproducción y exportación (11):** `get_project`, `save_project`, `history`, `set_sequence`, `set_in_out`, `set_marker`, `delete_markers`, `playback`, `get_frame`, `export`, `export_status`.

A diferencia de `davinci-resolve` —que canaliza 55+ acciones mediante multiplexores `{action, params}` e incrusta manuales de 21.000 chars en descripciones—, EditRoom asigna a cada acción un endpoint propio con argumentos planos. Eso crea un **suelo duro de minificación estática**: no hay metadatos Pydantic (`title`, `outputSchema`, `annotations`) que recortar, y las listas anchas de parámetros (`set_transform` 24 props, `set_title_style` 16 props, `export` 12 props, `set_grade` 12 props) no pueden acortarse sin romper el esquema.

### Las 5 herramientas más pesadas en EditRoom MCP

| Puesto | Herramienta | Bruto | Minificado | Caída | Estructura de esquema y parámetros |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1.109** | **862** | -22,3 % | **24 propiedades planas** (`clip_id`, `focus_x/y`, `from_focus_x/y`, `reset`, `scale`, `x/x_from/x_move/x_seconds/x_smooth/x_start`, `y/y_from/y_move/y_seconds/y_smooth/y_start`, `zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`) + 3 enums (`["in","in_out","out","off"]`) |
| 2 | `set_effects` | **727** | **251** | -65,5 % | **6 propiedades** (`clip_id` + 5 bloques `object` sin tipo: `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`); las subclaves y rangos viven en prosa (`desc_len=931`) |
| 3 | `export` | **520** | **408** | -21,5 % | **12 propiedades** (`codec`, `format`, `height`, `include_audio`, `loudness`, `name`, `quality`, `range_only`, `reframe_x/y`, `shape`, `wait`) + 4 enums + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38,0 % | **7 propiedades** (`clip_ids`, `edit`, `hidden`, `highlight`, `position`, `remove`, `size`); `edit` es un arreglo de objetos `{at, text}` (profundidad de esquema `3`) |
| 5 | `set_title_style` | **488** | **465** | -4,7 % | **16 propiedades** (`bold`, `clip_id`, `color`, `font`, `outline*`, `shadow*`, `size`, `text`, `x`, `y`), `desc_len=58`: puro esqueleto de parámetros |

Fíjate en la trampa de `set_effects`: la minificación recorta `727 → 251` tokens *únicamente* borrando la prosa que define claves anidadas (`green_screen.threshold`, `levels.midtones`, `mask.corners`, `voice_isolation.amount`), dejando muñones `object` sin tipo. El descubrimiento diferido (`mcp_discover`) mantiene las 44 herramientas plegadas en **387 tokens (`-95,4 %`)** y devuelve el esquema sin truncar de `set_effects` o `set_transform` solo cuando se necesita.

---

## Análisis de costes en dos capas: acantilados de caché frente a cargas multimedia

### Capa 1: Impuesto inicial `tools/list` y dinámica de colapso de caché
Por sí solo, el coste de `8.502` tokens/turno de EditRoom es moderado, pero dentro de la pila de 5 servidores contribuye a fijar un piso de `99.331` tokens en el turno 1. Entretanto, `export(wait=true)` puede bloquearse hasta ~4 minutos mientras `analyze_media`, `get_transcript` y `voice_isolation` procesan en segundo plano en Mac. Cualquier pausa de revisión superior a **5 minutos** caduca los prefijos de Prompt Caching, convirtiendo el siguiente recorte breve en un cobro completo de prefijo sin caché o escritura de caché.

### Capa 2: Bola de nieve en cargas `tools/call` de EditRoom
Una vez que empieza la edición, cinco herramientas de EditRoom inflan el historial conversacional:
- **`get_project`:** Vuelca toda la especificación de secuencia, todas las pistas y **cada clip** (`id`, `track`, `times`, `source`, `grade`, `sound`, `transition`). Comprobaciones repetidas en ediciones multipista reenvían miles de tokens JSON en cada turno.
- **`get_transcript(words=true)`:** Emite **cada palabra hablada con marcas de inicio/fin** de todo el archivo. Mantén `words=false` (nivel frase/pausa) o filtra primero con `search_media`.
- **`list_media`:** Devuelve cada activo de la biblioteca (`id`, `name`, `kind`, `folder`, `length`, `size`, `fps`, `what it shows`, `whether people talk`, `notes` guardadas).
- **`look_at_media` y `get_frame`:** `look_at_media` devuelve hasta **12 fotogramas** en cuadrícula; `get_frame` devuelve una imagen de 640px en el cabezal, inflando el historial multimodal.
- **`set_captions` y `analyze_media`:** Devuelven arreglos completos de subtítulos o momentos puntuados y compases/pulsos musicales.

---

## Comparativa imparcial: 6 soluciones de reducción de tokens MCP

| Solución | Capa y transporte | Ahorro verificado / reportado | Fortalezas | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`managed-api`, `mcp_toolset`) | **~85 %** de reducción inicial (Anthropic Engineering) | Cero proxies locales; preserva límites de caché; mejora precisión de selección | Acoplado a Anthropic API y Claude Code (no Cursor/Codex/Antigravity); transmite carga completa para indexación; sin tope en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Capa 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** inicial; `--shrinkfit` opcional (>20k chars) | Núcleo Rust (`Apache-2.0`) + bindings Python/TS; soporta HTTP/SSE/OAuth; `--shrinkfit` recuperable | Requiere binarios compilados Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión ni diagnóstico de colapso de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad (`stdio`, `streamable-http`, `sse`) | Alta reducción top-K BM25 (supera topes 40/128) | Binario Go + Web UI; cuarentena Tool Poisoning Attack (TPA) y escaneo SARIF | Ciclo de vida del demonio y aprobaciones de cuarentena añaden sobrecarga para edición en solitario; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Aislamiento Capa 1 (`stdio`, `streamable-http`, `sse`) | Depende de la granularidad de workspaces | Web GUI Docker/Node.js con Workspaces aislados e interruptores por herramienta | Requiere Docker + BD; sin plegado BM25 automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Capa 2 (`stdio`, Python) | **59,1 %** en GitHub; **40 %–80 %+** JSON; **22,6 %** coste de resultados MCP | Serialización estructural sin pérdida (`__terse_dict__`, `__terse_table__`); se apila bajo plegadores de Capa 1 | **Sin plegado `tools/list` en Capa 1**; sobrecarga inicial de cebador; requiere plegador de Capa 1 para ahorrar en el turno 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Capa 1 + Tope `16KB` + Auditoría (`stdio`, Python `>=3.11`) | **95,4 %** EditRoom (`44` herramientas, `8.502 → 387`); **99,6 %** 5 servidores (`99.331 → 387`) | Python stdlib puro (0 deps, AST cero red); plegado BM25 `<0,2ms`; `mcp-audit` y `token-autopsy` sin conexión | **Solo `stdio`** (sin Web GUI, HTTP ni OAuth); Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de compactación sin pérdida Terse |

---

## Matriz de decisión por escenario y auditoría CLI en 60 segundos

| Escenario | Mejor elección | Justificación |
| :--- | :--- | :--- |
| **Solo Claude Code / Anthropic API** | **Anthropic Tool Search (`defer_loading`)** | Ahorro inicial nativo de ~85 % sin proxies |
| **Multicliente (Cursor + Claude + Codex), cero deps** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduce EditRoom (`44` herramientas, `8.502 → 387`, `-95,4 %`) y la pila de 5 servidores `99.331 → 387` (`-99,6 %`) sin conexión |
| **Mezcla de EditRoom local con MCPs remotos HTTP/OAuth** | **Atlassian Labs `mcp-compressor`** | Soporta Streamable HTTP, SSE, OAuth y `--shrinkfit` |
| **Plugins creativos de terceros no confiables** | **`mcpproxy-go`** | Carga diferida BM25 más cuarentena TPA y comprobaciones SARIF |
| **Repetición pesada de JSON de `get_project` / `get_transcript`** | **Plegador de Capa 1 + `Terse`** | Pliega esquemas a ~387 tokens mientras comprime JSON de Capa 2 en 40–80 %+ |

Ejecuta estos tres comandos sin conexión (cero llamadas de red) para medir tu pila local y activar el plegado:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué la minificación estática solo recorta EditRoom MCP en un 20,1 %?
EditRoom ya omite el ruido de metadatos (`$schema`, `title`, `outputSchema`, `annotations`) y utiliza descripciones concisas (`avg_desc=167,1` chars). La mayor parte de sus `8.502` tokens reside en superficies planas y anchas de propiedades (`set_transform` 24 props / `862` minificado con `minify_tool_schema()`; `set_title_style` 16 props / `465` minificado). Solo el plegado diferido BM25 (`8.502 → 387`, `-95,4 %`) elimina los esquemas sin usar del turno 1.

### 2. ¿`hardfence mcp-diet` descarta los subparámetros de `set_effects` al plegar?
No. La minificación estática recorta `set_effects` (`727 → 251`, dentro de los `8.502` brutos totales de EditRoom) borrando la prosa que documenta claves anidadas dentro de `green_screen`, `hue_saturation`, `levels`, `mask` y `voice_isolation`. `mcp_discover` de `mcp-diet` devuelve el esquema íntegro bajo demanda al editar efectos.

### 3. ¿Qué llamadas de EditRoom provocan los mayores picos de tokens en Capa 2?
`get_project` (arreglo completo de clips/pistas), `get_transcript(words=true)` (marca de tiempo de cada palabra), `list_media` (todos los activos y notas), `look_at_media` (hasta 12 fotogramas) y `get_frame` (PNG de 640px). Usar por defecto `words=false` y `search_media` mantiene las sesiones ligeras.

### 4. ¿Cuánto añade EditRoom a una estación de vídeo multiservidor?
En solitario cuesta `8.502` tokens (`44` herramientas, `193` de media). Dentro de la línea base de 5 servidores de estación junto a `davinci-resolve` (`39.780`), `libtv` (`38.413`), `chrome-devtools` (`9.165`) y `gbrain` (`3.471`), la carga inicial total alcanza **193 herramientas = 99.331 tok/turno**, plegada a **387 tok/turno (-99,6 %)**.

### 5. ¿Puedo apilar `Terse` con `hardfence mcp-diet` sobre EditRoom?
Sí. `mcp-diet` pliega la Capa 1 (`tools/list`), mientras que `Terse` compacta sin pérdida arreglos JSON de Capa 2 (`tools/call`) por debajo de 16KB–50KB, recortando tanto el impuesto inicial de esquemas como la repetición en mitad de sesión.

---

## Benchmarks relacionados
- [Benchmark maestro de consumo de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumen de benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de DaVinci Resolve MCP](../tools/davinci-resolve.md)
- [Benchmark de tokens de Jianying / CapCut MCP](../tools/jianying-capcut.md)
- [Benchmark de tokens de Final Cut Pro MCP](../tools/final-cut-pro.md)
- [Índice completo de benchmarks](../index.md)
