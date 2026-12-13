[English](../../en/tools/davinci-resolve.md) | [简体中文](../../zh-CN/tools/davinci-resolve.md) | [Benchmark de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens de DaVinci Resolve MCP: 37 multiplexores, 39.780 tokens/turno y por qué la minificación estática lo rompe

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar un agente de IA directamente a DaVinci Resolve de Blackmagic Design transforma la automatización de posproducción: puedes consultar propiedades de clips en 32 pistas, verificar importaciones FCPXML, copiar gradaciones de la página Color o inspeccionar asignaciones de audio Fairlight sin escribir código repetitivo desechable de `DaVinciResolveScript`. Después miras el contador de tokens. En una estación de edición macOS real, **`davinci-resolve` consume por sí solo 39.780 tokens de entrada en el turno 1 a través de solo 37 herramientas**, un promedio de **1.075 tokens por herramienta**, lo que lo sitúa entre las densidades de esquema por herramienta más altas de todo el benchmark de 50 herramientas MCP.

Más importante aún, `davinci-resolve` expone una trampa que invalida los consejos ingenuos de ahorro de tokens: **su inflado de esquema reside dentro de catálogos gigantes de acciones en inglés incrustados en las descripciones en prosa**, no dentro de bloques `$defs` ni de anidamiento estructural JSON Schema. Recortar las descripciones a ciegas elimina precisamente los nombres de acción y las reglas de parámetros que el modelo necesita para operar Resolve de forma segura.

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación se evalúan de forma imparcial con sus ventajas reales, compromisos y enlaces a repositorios; las propias limitaciones de `hardfence` (transporte exclusivamente `stdio`, sin Web UI ni proxy HTTP/OAuth, requisito de Python `>=3.11` y truncamiento estricto de respuestas a `16KB` en lugar de re-codificación JSON sin pérdida) se declaran explícitamente, y todas las mediciones locales pueden reproducirse sin conexión con `uvx hardfence mcp-audit`.

---

## Procedencia de la medición y métricas principales

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** Caché MCP de estación de trabajo Antigravity (`~/.gemini/antigravity/mcp/davinci-resolve/*.json`, 37 definiciones de herramientas en caché), evaluadas de forma determinista con el estimador de tokens de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Etiquetas de diagnóstico de inflado:** `Verbose prose`, `Metadata noise`, `Tool sprawl`

| Métrica | Valor medido | Notas |
| :--- | :---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **37** | 37 endpoints multiplexores de acciones por dominio |
| **Tokens brutos iniciales (`raw_tokens`)** | **39.780 tok/turno** | Inyectados en el contexto del sistema en cada turno sin caché |
| **Promedio de tokens por herramienta (`avg_tokens_per_tool`)** | **1.075 tok** | Mayor promedio por herramienta de la pila diaria de 5 servidores |
| **Esquema minificado estático (`minified_tokens`, vía `minify_tool_schema()`)** | **3.411 tok/turno** (desde **39.780**) | `-91,4 %` de tamaño bruto, *pero elimina la documentación inline de acciones* |
| **Plegado con `hardfence mcp-diet` (`folded_tokens`)** | **387 tok/turno** | Micronúcleo fijo `mcp_discover` + `mcp_invoke` (`-99,0 %` desde `39.780`) |

En la práctica, Resolve rara vez funciona aislado en una estación de posproducción. En la línea base medida sin conexión de **5 servidores residentes en estación** (`193` herramientas en total = **`99.331` tok/turno** → **`387` tok/turno**, `-99,6 %` plegado), `davinci-resolve` (`37` / `39.780`) y `libtv` (`70` / `38.413`) generan juntos casi el 79 % de la sobrecarga de arranque en frío junto con `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) y `gbrain` (`9` / `3.471`). Añadir `comfy-mcp` local (`39` herramientas ≈ `19.341` tok/turno) eleva el turno 1 por encima de los `118.000` tokens antes de inspeccionar un solo clip.

---

## Análisis arquitectónico: el multiplexor de acciones sobrecargado de prosa

A diferencia de los servidores MCP CRUD granulares que registran un endpoint por operación, `davinci-resolve` consolida cientos de llamadas de la Resolve Scripting API en **37 multiplexores de dominio** (`timeline`, `resolve_control`, `media_analysis`, `media_pool`, `timeline_item_color`, `fusion_comp`, `render`, `gallery_stills` y 29 más). Casi todas las herramientas comparten exactamente la misma firma de dos campos:

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

Como `params` es un envoltorio no tipado `object | null`, las propiedades JSON Schema apenas contienen detalle estructural. En su lugar, el autor del servidor incrusta todo el catálogo de acciones, la forma de los objetos devueltos, advertencias de comportamiento entre Resolve 19.x y 21.x y barandillas de seguridad directamente dentro de la cadena `description` de cada herramienta.

### Las 5 herramientas más pesadas en `davinci-resolve`

| Puesto | Herramienta | Tokens brutos | Minificados (`minify_tool_schema()`) | Rol y causa raíz del inflado |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6.142** | **96** | **Docstring de 21.677 chars** que abarca ~55+ acciones de línea de tiempo: añadir/borrar/bloquear pistas, `clip_where`, `create_variant_from_ranges` / `ripple_insert` no destructivos, corte por transcripción (`get_transcript`, `propose_cuts`, `apply_cuts`), importación XML/AAF/FCPXML/DRP (`import_timeline_checked`), sondas de audio Fairlight (`safe_set_audio_properties`) y advertencias SMPTE de tasa de fotogramas. |
| 2 | `resolve_control` | **3.342** | **88** | Ciclo de vida de la aplicación (`launch(headless?)`, `runtime_mode`, `get_version`), sondeo en segundo plano `job_status`, consultas `api_truth` por versión y cambio de página en la interfaz. |
| 3 | `media_analysis` | **3.036** | **94** | Análisis de medios por proyecto, límites de visión/transcripción (`get_caps`, `set_caps_preset`, `get_ai_governance`), trabajos por lotes persistentes (`start_batch_job`, `run_batch_job_slice`), `commit_vision`, estratos de percepción (`strata_run`, `take_diff`, `cut_candidates`) y puntos de historia (`plan_story_beats`). |
| 4 | `media_pool` | **2.605** | **94** | Jerarquía de carpetas del Media Pool, creación multicámara nativa en Resolve 21.1 (`create_multicam_clip`), `create_timeline_from_clips` (hasta 32 pistas), eliminación de carpetas y envoltorios protegidos `safe_*` / `*_checked`. |
| 5 | `timeline_item_color` | **2.242** | **98** | Etalonaje en página Color (`grade_evidence_base`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`), Magic Mask v2 HITL (`create_magic_mask`), grupos de color y advertencias de indexación `NodeIndex` (base 1) frente a `item_index` (base 0). |

*(El siguiente escalón sigue siendo pesado tras aplicar `minify_tool_schema()`: `fusion_comp` con `1.899` brutos / `88` min, `render` con `1.838` / `93`, `timeline_frame` con `1.649` / `99`, `timeline_item` con `1.623` / `98` y `media_pool_item` con `1.510` / `86`.)*

### La paradoja de la minificación: por qué `39.780 → 3.411` rompe la usabilidad

Los minificadores estáticos (`minify_tool_schema()`) aplastan `davinci-resolve` en un **91,4 %** (`39.780 → 3.411` tokens; `timeline` se reduce de `6.142` a `96` tokens). **No confíes en esa cifra a ciegas.** Cuando un minificador estático trunca las cadenas `description` a ~120 chars, `timeline` queda reducida a `{action: string, params: object}` sin ninguna lista de nombres `action` válidos. El agente se ve obligado a adivinar cadenas de acción o quemar turnos adicionales sondeando errores.

Por el contrario, el plegado diferido BM25 (`hardfence mcp-diet`) mantiene las 37 herramientas detrás de un micronúcleo de **387 tokens** (`mcp_discover` + `mcp_invoke`). Cuando el agente necesita realmente editar una línea de tiempo, `mcp_discover` recupera el esquema **sin truncar** de `timeline` bajo demanda —y el propio servidor expone `timeline(action="action_help", params={"name": "<action>"})` para ayuda extensa y ejemplos prácticos—, pagando un coste inicial casi nulo sin cegar al modelo.

---

## Desglose en dos capas y fallos reales en flujos de Resolve

### Capa 1: Inflado inicial de esquemas y colapsos de caché de 5 minutos

Incluso con Prompt Caching de Anthropic u OpenAI activado, las sesiones interactivas de DaVinci Resolve rompen la localidad de caché de forma habitual:

1. **Expiración de TTL durante renders en Deliver y tareas de IA:** Las cachés estándar caducan tras **5 minutos** de inactividad. Esperar un export ProRes en Deliver, ejecutar `transcribe_audio` o dejar terminar `detect_scene_cuts` supera con facilidad los 5 minutos, invalidando el prefijo cacheado de `39.780` tokens (o `99.331` tokens en la pila multiservidor) y cobrando una escritura completa de caché en tu siguiente prompt breve.
2. **Reinicios del host y cambios de modo headless:** Reiniciar Resolve tras un bloqueo o alternar modos en `resolve_control` reinicializa el puente; cualquier cambio mínimo en el registro de herramientas rompe el hash del prefijo.
3. **Lanzamiento de subagentes:** Crear un subagente trabajador para revisar transcripciones o preajustes de render repite el arranque en frío de `39.780` tokens por cada subagente.

### Capa 2: Bola de nieve en cargas `tools/call` y peculiaridades de la API

Una vez que el agente empieza a invocar herramientas, los volcados de estado y las limitaciones de la API de Resolve multiplican el historial:

- **Respuestas Base64 y DRX incrustadas:** `gallery_stills.grab_and_export` documenta en su propio esquema que los archivos pueden devolverse en línea (`DRX` como texto e imágenes en `base64`) y rechaza ejecutarse con `PLAYBACK_ACTIVE` si el transporte está en reproducción.
- **Arreglos pesados de línea de tiempo y transcripción:** `timeline.get_items`, `timeline.probe_timeline_structure`, `timeline.get_transcript` y `folder.get_clips` devuelven grandes arreglos de límites de clips, marcadores y transcripciones por palabra que se repiten en cada turno posterior.
- **Peculiaridades silenciosas que provocan bucles de reintento:** `timeline.safe_set_audio_properties` advierte que la API de scripting de Resolve ignora en silencio las escrituras de Volumen, Pan y EQ (devolviendo `known_limitation`), mientras que `timeline.probe_timeline_structure` alerta de que importar audio WAV puede fijar la tasa de importación del proyecto lejos del fps de la línea de tiempo, y `timeline_item_color.create_magic_mask` devuelve `needs_hitl` exigiendo clics manuales en la interfaz. Cada peculiaridad mal entendida dispara bucles de depuración cargando todo el historial.

---

## Comparativa de 6 soluciones de reducción de tokens MCP

Ninguna herramienta única resuelve todas las restricciones entre puentes NLE locales y flujos SaaS remotos. Así comparan las seis soluciones reales y activamente documentadas:

| Solución | Objetivo principal | Transportes y entorno | Impacto medido / reportado | Fortalezas clave | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`tools/list`) | Managed API / `mcp_toolset` (0 proxies locales) | **~85 %** de reducción inicial ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Cero procesos proxy locales; preserva límites de caché en servidor | Acoplado a Anthropic API y Claude Code (no disponible en Cursor, Codex CLI ni Antigravity); sin compresión en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Capa 1 + Capa 2 opcional (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** de reducción inicial; `--shrinkfit` recorta `>20.000` chars | Soporte remoto HTTP/SSE/OAuth; compresión ajustable `low`/`medium`/`high`/`max` + `--shrinkfit` recuperable | Requiere binarios nativos compilados Rust/PyO3/napi-rs; sin análisis forense sin conexión de facturación ni colapso de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad | `stdio`, `streamable-http`, `sse` (Demonio Go + Web UI) | Alta reducción inicial vía BM25; supera límites 40/128 | Cuarentena Tool Poisoning Attack (TPA) + escaneo SARIF Snyk/Semgrep/Trivy; agrega stdio + HTTP/SSE | El ciclo de vida del demonio, Web UI y aprobaciones de cuarentena añaden peso operativo para editores en solitario; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1 (Aislamiento por Workspace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BD) | Depende de la granularidad manual de workspaces | Web GUI limpia con workspaces aislados estilo RBAC (p. ej. Resolve Video vs Coding) e interruptores por herramienta | Pila pesada Docker/Node.js + BD; sin plegado BM25 automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Capa 2** (`tools/call`) | Solo `stdio` (Python `terse-mcp`) | **59,1 %** en cargas GitHub API; **40 %–80 %+** en JSON verboso; **22,6 %** en coste de resultados MCP | Serialización sin pérdida `__terse_dict__` + `__terse_table__` que conserva el 100 % de campos de clips y marcadores | **No** pliega esquemas iniciales `tools/list` (`39.780` tok/turno siguen intactos salvo que se apile bajo un plegador de Capa 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Capa 1 + tope `16KB` + Auditoría | Solo `stdio` (Python puro `>=3.11` stdlib, 0 deps) | **99,0 %** en Resolve (`39.780 → 387`); **99,6 %** en pila de 5 servidores (`99.331 → 387`) | 0 deps externas y AST auditado con 0 importaciones de red; plegado BM25 `<0,2ms` + forense `token-autopsy` | **Solo `stdio`** (sin Web UI, Streamable HTTP ni OAuth); requiere Python `>=3.11`; truncamiento estricto a `16KB` en lugar de serialización sin pérdida estilo Terse |

*Consejo de ingeniería:* Dado que `timeline.get_items` y `media_analysis` en `davinci-resolve` devuelven arreglos densos y repetitivos, apilar **`Terse` debajo de un plegador de Capa 1** (`mcp-diet` o `mcp-compressor`) permite pagar `387` tokens iniciales manteniendo las respuestas largas de línea de tiempo compactas y sin pérdida.

---

## Autoauditoría en 60 segundos y guía de decisión por escenario

### Mide tu configuración de Resolve sin conexión en 60 segundos

Con DaVinci Resolve abierto localmente (para que el puente MCP responda a `tools/list`), ejecuta estos comandos de solo lectura (`0` llamadas de red salientes):

```bash
# 1. Medir el gasto de arranque en frío tools/list por servidor y herramienta
uvx hardfence mcp-audit

# 2. Atribuir los últimos 7 días de consumo de sesión (colapsos de caché vs volcados Capa 2)
uvx hardfence autopsy --days 7

# 3. Opcional: plegar servidores locales stdio en .mcp.json a 387 tok/turno
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guía de decisión

- **Solo Claude Code / Anthropic API, sin middleware local:** Activa `defer_loading: true` en `davinci-resolve` y servidores creativos secundarios.
- **Mezcla de Resolve local + servidores remotos HTTP/OAuth de equipo:** Usa **Atlassian Labs `mcp-compressor`** (con `--shrinkfit` activado para consultas largas de línea de tiempo).
- **Combinación de Resolve con plugins MCP comunitarios no auditados:** Usa **`mcpproxy-go`** para plegado BM25 más cuarentena TPA.
- **Bucles intensos de `timeline.get_items` / transcripciones en más de 30 turnos:** Combina un plegador de Capa 1 con **`Terse`**, o solicita rangos filtrados mediante `clip_where` en lugar de volcados completos.
- **Estación local multicliente (Cursor + Claude Code + Codex) que necesita plegado `stdio` sin dependencias + diagnóstico de colapsos:** Usa **`hardfence` (`mcp-diet` + `token-autopsy`)**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `davinci-resolve` consume 39.780 tokens (1.075 de media) con solo 37 herramientas?
Porque las 37 herramientas son multiplexores de acciones (`{action, params}`) que empaquetan ~55+ subcomandos, contratos de parámetros, notas de versión y advertencias de seguridad dentro de extensas cadenas `description`. Solo `timeline` abarca `21.677` chars (`6.142` tokens), y las 5 herramientas principales concentran `17.367` de los `39.780` tokens brutos del servidor.

### 2. Si `minify_tool_schema()` reduce `davinci-resolve` de 39.780 a 3.411 tokens (-91,4 %), ¿por qué no minificar simplemente?
Porque la minificación estática recorta los bloques en prosa `description` donde `davinci-resolve` documenta los nombres válidos de `action` y claves de `params`. El descubrimiento diferido BM25 (`mcp_discover` o `get_tool_schema`) mantiene el coste inicial en `387` tokens mientras carga la documentación completa y sin truncar de `timeline` o `timeline_item_color` únicamente cuando realmente editas o etalonas.

### 3. ¿Por qué siguen agotando el límite de tokens las sesiones de DaVinci Resolve incluso con Prompt Caching activo?
Los renders largos en Deliver, lotes de `transcribe_audio` o sesiones manuales en la página Color superan habitualmente el TTL de 5 minutos de Prompt Cache. Cuando caduca la caché —o Resolve se reinicia y cambia el estado de herramientas—, tu siguiente prompt vuelve a pagar tarifas de escritura de caché sobre `39.780` tokens (o `99.331` tokens en la pila de 5 servidores).

### 4. ¿Puede `hardfence mcp-diet` evitar que exportaciones base64 o volcados de `get_transcript` inunden el contexto?
Sí, mediante un techo estricto: `mcp-diet` aplica un carril determinista de truncamiento a `16KB` (`16.384 B`) con pistas de paginación sobre resultados `tools/call` sobredimensionados. No obstante, si necesitas retención JSON completa al 100 % sin pérdida para arreglos de tamaño medio (`16KB–50KB`), apila **Terse** o pasa rutas `folder_path` en disco en lugar de fotogramas base64 en línea.

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Benchmark de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumen de categoría:** [Benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks hermanos de NLE y creatividad:** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **Índice de idioma:** [Índice de benchmarks en español](../index.md)
