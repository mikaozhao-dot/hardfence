[English](../../en/tools/libtv.md) | [简体中文](../../zh-CN/tools/libtv.md) | [Benchmark de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens de LibTV MCP: 70 herramientas de lienzo, 38.413 tokens/turno y por qué los esquemas `$defs`/`oneOf` resisten la minificación

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar un agente de IA a LibTV convierte la producción audiovisual multiplano —guionización, síntesis de voz, cableado de nodos de storyboard, generación de vídeo y exportación de línea de tiempo— en un único lienzo programático. Sin embargo, en una estación de trabajo creativa real, **`libtv` expone 70 herramientas distintas que suman 38.413 tokens de entrada en cada turno 1** (`549` tokens por herramienta de media).

Lo que distingue arquitectónicamente a `libtv` frente a `davinci-resolve` (`39.780` tokens brutos) es **lo mal que funciona sobre él la minificación estática de esquemas**. Mientras que `davinci-resolve` se encoge un `91,4 %` al recortar docstrings (`39.780 → 3.411`), **`libtv` permanece obstinadamente pesado en 23.787 tokens minificados desde sus 38.413 tokens brutos —apenas una reducción de `-38,1 %`, todavía `61×` mayor que el micronúcleo plegado de `387` tokens de `hardfence`**. Su inflado es estructural: bloques `$defs` estrictos generados con Pydantic, discriminadores de operación `oneOf`, expresiones regulares de revisión `sha256` y contratos de formularios multiopción incrustados directamente en JSON Schema.

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación se evalúan de forma imparcial con sus ventajas reales, compromisos y enlaces a repositorios; las propias limitaciones de `hardfence` (transporte exclusivamente `stdio`, sin Web UI ni proxy HTTP/OAuth remoto, requisito de Python `>=3.11` y truncamiento estricto a `16KB` en lugar de re-codificación JSON sin pérdida) se declaran explícitamente, y todas las mediciones locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

---

## Procedencia de la medición y métricas principales

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** Caché MCP de estación de trabajo Antigravity (`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`, 70 definiciones de herramientas en caché), evaluadas de forma determinista con el estimador de tokens de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Etiquetas de diagnóstico de inflado:** `Verbose prose`, `Deep schemas`, `Redundant enums`

| Métrica | Valor medido | Notas |
| :--- | :---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **70** | Superficie completa de storyboard, grafo de nodos, voz, agente y exportación |
| **Tokens brutos iniciales (`raw_tokens`)** | **38.413 tok/turno** | 2.º servidor más pesado en la pila diaria de 5 servidores de estación |
| **Promedio de tokens por herramienta (`avg_tokens_per_tool`)** | **549 tok** | Impulsado por `$defs` anidados y contratos de mutación del grafo |
| **Esquema minificado estático (`minified_tokens`, vía `minify_tool_schema()`)** | **23.787 tok/turno** (desde **38.413**) | Solo **`-38,1 %`** ahorrado: el JSON Schema estructural resiste la minificación |
| **Plegado con `hardfence mcp-diet` (`folded_tokens`)** | **387 tok/turno** | Micronúcleo fijo `mcp_discover` + `mcp_invoke` (**`-99,0 %`** desde `38.413`) |

En la línea base medida sin conexión de **5 servidores residentes en estación** (`193` herramientas en total = **`99.331` tok/turno** → **`387` tok/turno**, `-99,6 %` plegado), `libtv` (`70` / `38.413`) y `davinci-resolve` (`37` / `39.780`) explican casi cuatro quintas partes del presupuesto en frío junto a `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) y `gbrain` (`9` / `3.471`). Añadir `comfy-mcp` local (`39` herramientas ≈ `19.341` tok/turno) eleva la pila de 6 servidores por encima de `118.000` tokens por turno (`232` herramientas).

---

## Análisis arquitectónico: grafo de lienzo, `$defs` y orquestación asíncrona durable

A diferencia de los servidores multiplexores de acciones que esconden la lógica en prosa, `libtv` expone **70 herramientas JSON Schema fuertemente tipadas estilo Pydantic** repartidas en cinco capas funcionales:

1. **Proyecto, guion y continuidad (`create_project`, `create_script_v2`, `write_screenplay`, `check_continuity`, `read_project_context`)**
2. **Grafo de nodos de lienzo y aristas (`create_node`, `update_node`, `delete_node`, `read_node`, `manage_group`, `apply_asset_to_canvas`)**
3. **Descubrimiento de modelos, voz y generación (`search_models`, `get_model`, `generate_video`, `generation_submit`, `design_voice`, `synthesize_speech`)**
4. **Supervisión de agente headless y tarjetas interactivas (`run_agent`, `get_agent_status`, `steer_agent_run`, `ask_followup_questions`, `answer_agent_questions`)**
5. **Ensamblado de línea de tiempo y entrega durable (`apply_timeline_edit`, `export_readiness`, `export_video`, `prepare_project_delivery`)**

Como `libtv` valida las mutaciones del grafo y los trabajos multimedia estrictamente dentro del esquema —usando `$defs`, variantes `oneOf`, restricciones `minLength`/`maxLength` y regex como `sha256-[a-f0-9]{64}` para `expectedRevision` e `idempotencyKey`—, eliminar las descripciones apenas reduce su peso central.

### Las 5 herramientas más pesadas en `libtv`

| Puesto | Herramienta | Tokens brutos | Minificados (`minify_tool_schema()`) | Rol y factores estructurales de inflado |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2.049** | **1.466** | Renderiza tarjetas de formulario interactivas estructuradas (hasta 3 preguntas, vistas previas visuales, muestras de voz, acciones secundarias omitir/actualizar, `skill_template_selection` con 12 candidatos). Define **6 `$defs` anidados** (`FollowupAction`, `FollowupContext`, `FollowupFieldInput`, `FollowupOption`, `SecondaryAction`, `SkillTemplateIdentity`) con límites estrictos de longitud, manteniéndose en `1.466` tokens tras minificar. |
| 2 | `export_video` | **1.994** | **1.306** | Envía trabajos idempotentes durables de composición/exportación (`clips`, `audio_tracks`, `subtitles`, `reuse_clip_node_key`, `resume_task_id`) mediante **5 `$defs` anidados** (`ExportAudioTrack`, `ExportClip`, `ExportTransition`, `SubtitleCue`, `SubtitleTrack`), normalización a milisegundos, mínimos de transición `>=0.2s` y validación de marcas ASS de `0.01s`. |
| 3 | `update_node` | **1.740** | **693** | Muta atómicamente parámetros del nodo, nombre visible, contenido y **aristas direccionales del grafo** (`leftAdd`, `leftEnsure`, `leftRemove`, `rightAdd`, `rightEnsure`, `rightRemove`) protegidas por `expectedRevision`, `idempotencyKey` y ejecución durable `run=true`. |
| 4 | `create_node` | **1.609** | **618** | Crea un nodo en el lienzo, aristas de referencia `left`/`right` y coordenadas del grupo padre (`x`/`y`, `nodeType`, `model`, `params`, `idempotencyKey`, `run`), exigiendo llamadas previas a `search_models` + `get_model` para satisfacer `inputContract`. |
| 5 | `generate_video` | **1.385** | **689** | Valida (`run=false`) o lanza (`run=true`) generación durable de vídeo con `startFrameNode`, `endFrameNode`, `referenceAudioNodes`, `referenceImageNodes`, `referenceVideoNodes` e interpolación de prompts `{{Node <nodeId>}}`. |

*(Justo detrás del top 5 aplicando `minify_tool_schema()` frente a los `38.413` brutos totales del servidor: `prepare_project_delivery` con `1.343` brutos / `950` min; `run_agent` con `1.318` / `881`; `export_readiness` con `1.187` / `866`; y `apply_timeline_edit` con `1.166` / `1.046`, empaquetando 10 esquemas `oneOf` distintos para edición de clips por lo que la minificación solo recorta 120 tokens.)*

---

## Desglose de costes en dos capas: por qué `libtv` sangra antes y durante la generación

### Capa 1: Por qué los `$defs` estructurales exigen plegado y no minificación

Incluso después de ejecutar `minify_tool_schema()`, las 70 herramientas de `libtv` siguen ocupando **23.787 tokens** (desde `38.413` brutos, `~12 %` de una ventana de contexto de 200k) en cada turno. Eso sucede porque `ask_followup_questions` (`1.466` min), `export_video` (`1.306` min), `apply_timeline_edit` (`1.046` min) y `prepare_project_delivery` (`950` min) mantienen intactos sus árboles profundos `$defs` y `oneOf`. Solo el plegado diferido BM25 (`hardfence mcp-diet`, top-k=4 esquemas por intención) colapsa el turno 1 de `38.413` a **`387` tokens (`-99,0 %`)** devolviendo la estructura `$defs` completa bajo demanda mediante `mcp_discover` para que nunca fallen las validaciones de `expectedRevision` o `ExportClip`.

Y al igual que los NLE de escritorio, los **TTL de 5 minutos de Prompt Caching colapsan durante las esperas de generación AIGC**: aguardar entre 5 y 8 minutos por un lote multipista de `generate_video` o una ejecución de `run_agent` caduca la caché del prefijo, obligando a la siguiente comprobación de estado a reescribir `38.413` (o `99.331` multiservidor) tokens de esquema.

### Capa 2: Sondeo de bloqueo de escritor único y bola de nieve por proyección del grafo

La arquitectura en tiempo de ejecución de `libtv` amplifica el crecimiento del historial `tools/call` en Capa 2 mediante tres bucles:

1. **Bloqueo de escritor único y sondeo de tareas durables:** `run_agent` se ejecuta sin interfaz y mantiene un bloqueo de escritor único sobre el lienzo, obligando a los clientes a sondear `get_agent_status`, `task_status` o `get_web_operation_status` (reconciliando recibos de escritura `cop_` contra IDs de tarea durables). Cada respuesta de sondeo se añade al historial.
2. **Volcados completos de proyección de lienzo:** Llamar a `read_project` o `get_project_snapshot` devuelve grafos de nodos, listas direccionales de aristas, disposiciones de grupos, hashes de revisión y URLs multimedia persistidas. Releer instantáneas tras editar el grafo repite kilobytes de JSON de nodos en todos los turnos restantes.
3. **Consultas de contratos y paquetes de entrega:** Las llamadas obligatorias `search_models` + `get_model` (descubrimiento de `inputContract`) antes de `create_node`, `ask_followup_questions` (hasta 12 candidatos de plantilla) y `prepare_project_delivery` (hasta 100 elementos y un presupuesto de texto UTF-8 de `1 MiB`) acumulan respuestas estructuradas voluminosas a mitad de sesión.

---

## Comparativa de 6 soluciones de reducción de tokens MCP

| Solución | Objetivo principal | Transportes y entorno | Impacto medido / reportado | Fortalezas clave | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`tools/list`) | Managed API / `mcp_toolset` (0 proxies locales) | **~85 %** de reducción inicial ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Cero configuración de proxy local; preserva límites de caché en servidor | Acoplado a Anthropic API y Claude Code (sin soporte en Cursor, Codex CLI ni Antigravity); no reduce volcados de lienzo/sondeo en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Capa 1 + Capa 2 opcional (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** de reducción inicial; `--shrinkfit` recorta `>20.000` chars | Ideal si tu endpoint MCP remoto corre sobre Streamable HTTP/SSE + OAuth; `--shrinkfit` recuperable | Requiere binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión ni diagnóstico de colapso de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad | `stdio`, `streamable-http`, `sse` (Demonio Go + Web UI) | Alta reducción inicial vía BM25; supera topes de 40 en Cursor y 128 en OpenAI | Evita el techo de 40 herramientas de Cursor (`libtv` solo ya tiene **70** herramientas); cuarentena TPA + escaneo SARIF | El demonio + Web UI + aprobaciones de cuarentena añaden peso operativo para creadores en solitario; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1 (Aislamiento por Workspace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BD) | Depende de la granularidad manual de workspaces | Web GUI limpia que separa workspaces de Storyboard/AIGC frente a Coding | Pila pesada Docker/Node.js + BD; dentro de un workspace activo las **70** herramientas de `libtv` (`38.413` tok) siguen cargándose completas; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Capa 2** (`tools/call`) | Solo `stdio` (Python `terse-mcp`) | **59,1 %** en cargas GitHub API; **40 %–80 %+** en JSON verboso; **22,6 %** en coste de resultados MCP | Serialización sin pérdida `__terse_dict__` + `__terse_table__` que encoge arreglos repetitivos de `get_project_snapshot` / `search_models` | **No** pliega esquemas iniciales `tools/list` (`38.413` tok/turno siguen intactos salvo que se apile bajo un plegador de Capa 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Capa 1 + tope `16KB` + Auditoría | Solo `stdio` (Python puro `>=3.11` stdlib, 0 deps) | **99,0 %** en LibTV (`70` herramientas, `38.413 → 387`); **99,6 %** en pila de 5 servidores (`99.331 → 387`) | 0 deps externas y AST auditado con 0 importaciones de red; plegado BM25 `<0,2ms` + forense `token-autopsy` | **Solo `stdio`** (si conectas a LibTV por HTTP/SSE remoto sin puente stdio, usa `mcp-compressor` o `mcpproxy-go`); Python `>=3.11`; truncamiento estricto a `16KB` en lugar de re-codificación sin pérdida Terse |

*Nota sobre el límite de 40 herramientas de Cursor:* Como `libtv` expone **70 herramientas** por sí solo, montarlo directamente junto a cualquier otro servidor supera de inmediato los límites de herramientas del cliente (como el umbral de 40 en Cursor). Envolver `libtv` tras un proxy plegador (`mcp-diet`, `mcp-compressor` o `mcpproxy-go`) reduce las herramientas expuestas a 2–5 metaherramientas.

---

## Autoauditoría en 60 segundos y guía de decisión por escenario

### Mide tu huella de LibTV y multiservidor sin conexión

```bash
# 1. Inspeccionar la sobrecarga tools/list por servidor y esquemas más pesados
uvx hardfence mcp-audit

# 2. Comprobar si duelen más los colapsos TTL de 5 min durante generación de vídeo o los volcados de lienzo
uvx hardfence autopsy --days 7

# 3. Plegar servidores locales stdio en .mcp.json a 387 tok/turno
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guía de decisión

- **LibTV conectado por Streamable HTTP / SSE / OAuth remoto:** Elige **Atlassian Labs `mcp-compressor`** o **`mcpproxy-go`** (`hardfence` solo proxifica transportes `stdio` actualmente).
- **Flujo puro en Claude Code / Anthropic API:** Activa `defer_loading: true` sobre `libtv` para evitar procesos proxy locales.
- **Arreglos JSON frecuentes de `get_project_snapshot` / `search_models` en sesiones largas de storyboard:** Apila **`Terse`** debajo de tu proxy plegador de Capa 1 para comprimir listas del grafo de nodos sin pérdida.
- **Pila creativa local `stdio` (LibTV + DaVinci Resolve + EditRoom) en Cursor / Claude Code / Codex:** Usa **`hardfence`** para colapsar las 193 herramientas residentes de `99.331` a `387` tokens/turno (`-99,6 %`) con cero dependencias externas.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué la minificación estática de esquemas solo reduce `libtv` de 38.413 a 23.787 tokens (-38,1 %)?
Porque `libtv` codifica sus reglas de dominio de forma estructural dentro de `$defs` de JSON Schema (`FollowupFieldInput`, `ExportClip`, `SubtitleCue`), discriminadores `oneOf` (`apply_timeline_edit`), listas enum y regex de revisión `sha256` en lugar de solo prosa. La minificación preserva los campos estructurales, bajando de `38.413` tokens brutos a `23.787` tokens minificados, por lo que requiere plegado diferido BM25 (`387` tokens/turno) para alcanzar una reducción de `-99,0 %`.

### 2. ¿Plegar `libtv` en `mcp_discover` + `mcp_invoke` rompe validaciones `$defs` como `expectedRevision` o `ExportClip`?
No. Cuando el agente consulta `mcp_discover` para `"export video"` o `"update canvas node"`, `mcp-diet` devuelve el esquema completo (incluidos `$defs` anidados y regex de `idempotencyKey`) únicamente para las herramientas más relevantes en lugar de precargar las 70 herramientas en cada turno.

### 3. ¿Por qué queman tokens las sesiones multiplano de LibTV incluso cuando el modelo solo llama a `get_agent_status`?
Se acumulan dos mecanismos: cada espera de `run_agent` o render de `generate_video` superior a 5 minutos caduca la Prompt Cache ascendente, volviendo a facturar `38.413` tokens de esquema (o `99.331` en una pila de 5 servidores); mientras tanto, las respuestas JSON repetidas de `read_project` / `get_project_snapshot` y sondeos de estado se reenvían en cada turno posterior.

### 4. ¿Qué ocurre si `read_project` o `prepare_project_delivery` supera el límite de `16KB` de `hardfence`?
`hardfence mcp-diet` trunca la salida de herramienta de forma determinista a `16KB` (`16.384 B`) añadiendo guías de paginación o acotado (por ejemplo, inspeccionar un único nodo mediante `read_node` en lugar de volcar todo el lienzo). Si necesitas explícitamente compresión JSON completa y sin pérdida por encima de `16KB`, combina un plegador de Capa 1 con **Terse** o `mcp-compressor --shrinkfit` de Atlassian.

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Benchmark de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumen de categoría:** [Benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks hermanos de creatividad y AIGC:** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Índice de idioma:** [Índice de benchmarks en español](../index.md)
