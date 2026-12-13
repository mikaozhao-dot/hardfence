[English](../../en/tools/premiere-pro.md) | [简体中文](../../zh-CN/tools/premiere-pro.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens de Adobe Premiere Pro MCP: 283 herramientas, 38.042 tokens y la trampa del modo de búsqueda

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación:** Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Todas las cifras siguientes proceden de sondas locales reproducibles de `tools/list`. `hardfence` tiene compromisos reales (`stdio` exclusivamente, requisito de Python `>=3.11`, sin Web UI ni proxy HTTP/OAuth, y truncamiento estricto de respuestas a `16KB` en lugar de compresión JSON sin pérdida), y cada alternativa se evalúa con imparcialidad según sus méritos verificados de ingeniería.

Conectar un agente de IA a **Adobe Premiere Pro** mediante Model Context Protocol (MCP) convierte el ensamblado de líneas de tiempo, el recorte de clips, el atenuado de audio (ducking) y las superposiciones de texto `.mogrt` en llamadas deterministas de herramientas. Sin embargo, cambiar `hetpatel-11/Adobe_Premiere_Pro_MCP` al modo de conjunto completo de herramientas dentro de una pila real de posproducción agota los presupuestos de contexto del turno 1 casi al instante.

**Fuente de datos:** **Medición local en estación** (`local_measured`) — capturada mediante sonda local `stdio` en vivo (`mcp_probe.probe_server` ejecutando `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`) usando el estimador determinista de tokens de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Métricas principales y contexto de estación de trabajo

| Métrica | Valor | Notas |
| :--- | :---: | :--- |
| **Fuente de datos** | **Medición local en estación** | Captura local en vivo `stdio` de `tools/list` |
| **Referencia de evidencia** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP` (modo `full`) |
| **Herramientas expuestas (modo `full`)** | **283** | El modo de búsqueda por defecto expone **5** metaherramientas (**839** tokens brutos) |
| **Tokens brutos de esquema / turno** | **38.042** | Inyectados en el contexto del sistema cada turno en modo `full` |
| **Promedio de tokens / herramienta** | **134** | Rebajado por 168 stubs mínimos de operación |
| **Tokens de esquema minificado (`minify_tool_schema()`)** | **29.280** (−23,0 %) | Arreglos estructurales y enumeraciones sobreviven al recorte de prosa |
| **Tokens plegados (`hardfence mcp-diet`)** | **387** | Micronúcleo fijo de 2 herramientas (`mcp_discover` + `mcp_invoke`) |
| **Reducción inicial de esquema** | **99,0 %** | `38.042 → 387` tokens/turno |
| **Etiquetas de inflado** | `Deep schemas`, `Redundant enums`, `Metadata noise` | Constructores compuestos de anuncios + opciones de transición/MOGRT |

Premiere Pro rara vez funciona aislado. En nuestra estación de producción de referencia de **5 servidores** —`davinci-resolve` (`37` herramientas / `39.780` tok/turno), `libtv` (`70` herramientas / `38.413` tok/turno), `chrome-devtools` (`33` herramientas / `9.165` tok/turno), `editroom` (`44` herramientas / `8.502` tok/turno) y `gbrain` (`9` herramientas / `3.471` tok/turno)— esas **193 herramientas consumen 99.331 tok/turno**, plegadas por `hardfence mcp-diet` a **387 tok/turno (-99,6 %)**. Añadir `comfy-mcp` (**39 herramientas ≈ 19.341 tok/turno**, o `17.510` en sonda local `v0.10.0`) y Premiere Pro en modo `full` (`+38.042` tok/turno) dispara la sobrecarga de esquema en el turno 1 por encima de **156.000 tokens**.

---

## Arquitectura y auditoría de esquema: 283 herramientas, 168 stubs e IPC CEP

Con `134` tokens por herramienta, `adobe-premiere-pro-mcp` parece ligero al lado de `davinci-resolve` (`37` herramientas, `39.780` tok, `1.075` de media) o `after-effects` (`390` de media).
La instantánea de esquema `tools/list` de 5.924 líneas revela por qué ese promedio engaña:

1. **Latido del panel CEP + IPC basado en archivos hacia ExtendScript:** `verify_premiere_connection` inicia o detecta Premiere Pro y espera el latido del puente MCP del **panel CEP**. Las mutaciones individuales atraviesan un ciclo IPC basado en archivos hacia ExtendScript —motivo por el que `add_to_timeline_batch` (`578` brutos / `232` minificados) indica explícitamente que es *~50× más rápido porque itera dentro de una única pasada ExtendScript en lugar de un ida y vuelta de archivo por clip*, y por el que `apply_audio_effect_to_all_clips` aplica un efecto de audio a todos los clips de la secuencia activa en una sola llamada ExtendScript.
2. **Fachada de búsqueda integrada frente a ruptura de topes en modo `full`:** Incluso en `PREMIERE_MCP_TOOLSET=full` (`283` herramientas, `38.042` tokens), las herramientas #1–#3 forman una capa propia de descubrimiento diferido: `search_tools` (BM25 + regex insensible a mayúsculas sobre nombre, descripción, categoría y nombres de argumentos), `get_tool_schema` e `invoke_tool`. El modo búsqueda por defecto expone **5 metaherramientas (`839` tokens brutos)** para mantenerse por debajo del techo de 40 herramientas de Cursor y del límite de 128 funciones de OpenAI. Activar el modo `full` expone **283 herramientas**, superando el límite de Cursor en **>7×** y el de OpenAI en **>2,2×**.
3. **168 stubs mínimos que enmascaran constructores pesados:** Exactamente **168 de las 283 herramientas** son stubs mínimos con prefijo `"Premiere Pro expanded operation: ..."` y `"additionalProperties": {}` (p. ej., `set_uniform_scale`, `freeze_frame`, `nest_clips`, `consolidate_and_transfer`), bajando la media mientras los constructores compuestos se disparan.
4. **Rodeos de ExtendScript documentados en el esquema:**
   - **Rodeo con `ffmpeg` en `detect_silence`:** La API ExtendScript de Premiere no dispone de lectura de nivel de audio ni RMS (las herramientas de audio solo escriben ganancia, nunca leen medidores). Por ello, `detect_silence` invoca localmente vía `child_process` a `ffmpeg` (`silencedetect`), y luego corta con `split_clip`, `ripple_delete` o `razor_timeline_at_time`.
   - **Superposiciones obligatorias con `.mogrt`:** `add_text_overlay` (`601` brutos / `422` minificados) advierte de que Premiere no puede crear títulos desde texto sin formato: es obligatorio un `.mogrt` (`mogrtPath`), rellenando ranuras `AE.ADBE Text` (`text`–`text4`).

### Las 5 herramientas más pesadas (`PREMIERE_MCP_TOOLSET=full`)

| Puesto | Herramienta | Tokens brutos | Minificados | Por qué pesa tanto |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1.272** | **873** | Arreglos anidados `clipPlan`, ranuras MOGRT, enums de transición, `applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1.140** | **732** | Plan de línea de tiempo multiactivo, ritmo, audio y configuración de títulos |
| 3 | `add_text_overlay` | **601** | **422** | `mogrtPath` obligatorio, 4 ranuras de texto, parámetros de ubicación y tiempo |
| 4 | `add_to_timeline_batch` | **578** | **232** | Arreglo de lote de clips para ejecución ExtendScript en una sola pasada |
| 5 | `setup_ducking` | **500** | **334** | Envuelve `add_audio_keyframes` con 4 fotogramas clave por cada entrada `duckingWindows` |

---

## Análisis de costes Capa 1 (`tools/list`) frente a Capa 2 (`tools/call`)

- **Capa 1 (`38.042` brutos / `29.280` minificados):** La minificación de prosa recorta apenas **−23,0 %**. Aunque el modo búsqueda por defecto de 5 herramientas reduce Premiere por sí solo a `839` tokens, las estaciones multiservidor que ejecutan Resolve (`39.780`), After Effects (`22.250`) o LibTV (`38.413`) apilan fachadas de descubrimiento separadas salvo que se unifiquen. `hardfence mcp-diet` colapsa **todos** los servidores `stdio` locales configurados en un único micronúcleo de **387 tokens** (`mcp_discover` + `mcp_invoke`), eliminando penalizaciones por fallo de caché de `100k+` tokens cuando los renders de Media Encoder superan los TTL de 5 minutos o se reinicia el panel CEP.
- **Capa 2 (`tools/call`):** `list_project_items` (`includeBins: true, includeMetadata: true`), `list_sequence_tracks` (cada GUID de clip y propiedad de efecto) y los arreglos devueltos por clip de `apply_audio_effect_to_all_clips` se repiten en cada turno posterior del historial.

---

## Comparativa de 6 soluciones de reducción de tokens MCP

| Solución | Capa principal | Transportes / Clientes | Mecanismo y ahorro | Fortalezas | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 | Solo Claude API y Claude Code | Regex/BM25 en servidor; **~85 %** de ahorro inicial | Cero middleware local; preserva la caché de prompts de Claude | Acoplado a Anthropic; sin soporte en Cursor/Codex/Antigravity; sin compresión en Capa 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Capa 1 | Cualquier MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Núcleo Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** ahorro | Soporta HTTP/SSE/OAuth remoto + `stdio`; compresión ajustable | Binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad | Cualquier MCP (`stdio`, HTTP, SSE) | Demonio Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Cuarentena Tool Poisoning Attack (TPA) y escaneos SARIF; supera límites 40/128 | Ciclo de vida pesado de demonio/Web UI para editores en solitario; sin compresión JSON sin pérdida |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Aislamiento Capa 1 | Cualquier MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BD + Web GUI división por namespace/workspace | Separación visual limpia entre perfiles `"Video"` y `"Coding"` | Sin plegado automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Capa 2** | Cualquier cliente `stdio` | JSON estructural sin pérdida (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON verboso | Encoge sin pérdida arreglos de `list_project_items` y pistas; se apila limpio | **0 %** de reducción de esquemas en Capa 1; añade sobrecarga de cebador; necesita un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *autor*) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente `stdio` | Python puro >=3.11 stdlib BM25 `<0,2ms` (`387` tok/turno) + carril `16KB` (`16.384 B`) + `token-autopsy`; **99,0 %** en PR (**99,6 %** 5 servidores) | Cero dependencias externas; AST verificado 0 llamadas de red; combina plegado con forense de caché | **Solo `stdio`** (sin Web GUI, HTTP ni OAuth); requiere **Python >=3.11**; truncamiento estricto a `16KB` en lugar de compresión JSON sin pérdida |

---

## Autoauditoría en 60 segundos y matriz de decisión

```bash
# 1. Medir esquemas en arranque en frío sin conexión (mantener Premiere Pro + panel CEP abiertos)
uvx hardfence mcp-audit

# 2. Revisar 7 días de registros de agente buscando colapsos de caché y respuestas gigantes
uvx hardfence autopsy --days 7
```

| Flujo en Premiere Pro | Configuración recomendada | Por qué |
| :--- | :--- | :--- |
| **Solo Claude Code, servidor único de Premiere** | Modo búsqueda de Premiere (`839` tok) o Anthropic `defer_loading` | Cero proxies extra; muy por debajo de los límites de herramientas |
| **Pila NLE multiservidor (`PR` + `AE` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/turno) o `mcp-compressor` | Colapsa todos los servidores locales `stdio` en un único micronúcleo |
| **Volcados JSON pesados de bins y pistas en ediciones largas** | Plegador de Capa 1 + **Terse** apilado | Recorta esquemas del turno 1 y comprime sin pérdida arreglos de clips/pistas |
| **MCPs remotos HTTP/OAuth o plugins no confiables** | `mcp-compressor` o `mcpproxy-go` | Transporte nativo HTTP/OAuth o cuarentena TPA |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué Premiere Pro MCP promedia 134 tokens/herramienta pero aun así cuesta 38.042 tokens?
Porque **168 de las 283 herramientas** en modo `full` son stubs mínimos `"Premiere Pro expanded operation: ..."` con esquemas vacíos `additionalProperties: {}`. Reducen la media mientras que los constructores compuestos (`build_brand_spot_from_mogrt_and_assets` con `1.272` tok, `assemble_product_spot` con `1.140` tok) elevan el catálogo a `38.042` tokens y superan los límites de Cursor (40) y OpenAI (128).

### 2. ¿Por qué usar `mcp-diet` (387 tokens) si Premiere Pro ya incluye un modo búsqueda de 5 herramientas (839 tokens)?
El modo búsqueda integrado ayuda cuando Premiere funciona solo. En estaciones multiservidor que ejecutan `davinci-resolve` (`39.780`), `after-effects` (`22.250`) y `libtv` (`38.413`), las fachadas de búsqueda independientes multiplican las metaherramientas. `mcp-diet` unifica todos los servidores locales `stdio` tras una única interfaz compartida de `387` tokens.

### 3. ¿Por qué `detect_silence` invoca a `ffmpeg` en lugar de leer medidores de audio de Premiere?
La API ExtendScript de Premiere Pro solo escribe niveles de audio (`adjust_audio_levels`, `setup_ducking`) y no expone ninguna API de lectura RMS o de medidores. Por eso `detect_silence` ejecuta `ffmpeg` local (`silencedetect`) y recorta mediante comandos de línea de tiempo de ExtendScript.

### 4. ¿Puede `mcp-audit` medir Premiere Pro MCP sin subir datos del proyecto?
Sí. Mantén Premiere Pro y su panel CEP abiertos para que el servidor local stdio exponga su catálogo completo y ejecuta `uvx hardfence mcp-audit`: biblioteca estándar pura de Python, cero dependencias externas y cero llamadas de red.

---

## Benchmarks relacionados y navegación

- **Benchmark insignia:** [Benchmark real de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumen de categoría:** [Benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- **Herramientas hermanas de posproducción:** [Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Directorio completo:** [Índice de benchmarks en español](../index.md)
