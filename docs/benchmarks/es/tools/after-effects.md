[English](../../en/tools/after-effects.md) | [简体中文](../../zh-CN/tools/after-effects.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens de Adobe After Effects MCP: 57 herramientas, 22.250 tokens y por qué los esquemas de keyframes resisten la minificación

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación:** Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Todas las cifras siguientes proceden de sondas locales reproducibles de `tools/list`. `hardfence` tiene compromisos reales (`stdio` exclusivamente, requisito de Python `>=3.11`, sin Web UI ni proxy HTTP/OAuth, y truncamiento estricto de salidas a `16KB` en lugar de serialización JSON sin pérdida), y las seis alternativas se evalúan con imparcialidad.

Automatizar **Adobe After Effects** mediante Model Context Protocol (MCP) permite a un agente de IA construir composiciones, vincular plantillas dirigidas por datos, esculpir curvas Bezier y lanzar trabajos `aerender` sin interfaz. Sin embargo, After Effects expone uno de los esquemas estructurales más densos del entorno creativo: a lo largo de 57 herramientas, `after-effects-mcp@1.13.0` quema **22.250 tokens por turno**, y recortar la prosa apenas lo encoge.

**Fuente de datos:** **Medición local en estación** (`local_measured`) — capturada mediante sonda local `stdio` en vivo (`mcp_probe.probe_server` ejecutando `npx -y after-effects-mcp@1.13.0`) utilizando el estimador determinista de tokens de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Métricas principales y contexto de estación de trabajo

| Métrica | Valor | Notas |
| :--- | :---: | :--- |
| **Fuente de datos** | **Medición local en estación** | Captura local en vivo `stdio` de `tools/list` |
| **Referencia de evidencia** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) |
| **Herramientas expuestas** | **57** | Compárese con `Dakkshin/after-effects-mcp` (1.003★): 13 `server.tool()` en `src/index.ts` |
| **Tokens brutos de esquema / turno** | **22.250** | Supera el techo de 40 herramientas de Cursor |
| **Promedio de tokens / herramienta** | **390** | Impulsado por esquemas de curvas Bezier, audio y plantillas |
| **Tokens de esquema minificado (`minify_tool_schema()`)** | **16.355** (−26,5 %) | Los esquemas `keyframeOptions` resisten el recorte de descripciones |
| **Tokens plegados (`hardfence mcp-diet`)** | **387** | Consolidado en `mcp_discover` + `mcp_invoke` |
| **Reducción inicial de esquema** | **98,3 %** | `22.250 → 387` tokens/turno |
| **Etiquetas de inflado** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Uniones `keyframeOptions` replicadas y especificaciones de enlace de plantillas |

En nuestra estación de producción de referencia de **5 servidores** —`davinci-resolve` (`37` herramientas / `39.780` tok/turno), `libtv` (`70` herramientas / `38.413` tok/turno), `chrome-devtools` (`33` herramientas / `9.165` tok/turno), `editroom` (`44` herramientas / `8.502` tok/turno) y `gbrain` (`9` herramientas / `3.471` tok/turno)— esas **193 herramientas consumen 99.331 tok/turno**, plegadas por `hardfence mcp-diet` a **387 tok/turno (-99,6 %)**. Superponer `comfy-mcp` (**39 herramientas ≈ 19.341 tok/turno**, o `17.510` en sonda local `v0.10.0`) y `after-effects` (`+22.250` tok/turno) eleva la sobrecarga del turno 1 por encima de **140.000 tokens**.

---

## Arquitectura y por qué `22.250 → 16.355` choca contra un muro de minificación

Inspeccionar la instantánea de esquema de 3.024 líneas de `after-effects-mcp@1.13.0` revela su arquitectura IPC y por qué se estanca la minificación de prosa:

1. **Panel Bridge CEP + carpeta puente compartida + cola `aerender`:** `check-bridge` verifica el panel CEP AE MCP Bridge y una *carpeta puente compartida* para IPC ExtendScript basado en archivos. `execute-script` envuelve ExtendScript arbitrario (`app`, `app.project`) dentro de `app.beginUndoGroup`, mientras `run-script` y `get-results` gestionan inspecciones de solo lectura. Para renderizar, `start-render` bloquea la interfaz de After Effects, mientras que `render-aerender` guarda el `.aep` (`saveFirst: true`) y lanza un worker `aerender` headless seguido por PID mediante `render-status`.
2. **Por qué `keyframeOptions` resiste la minificación (−26,5 % total, <15 % en herramientas de keyframes):** `set-effect-property` (`1.303 → 1.115`, **−14,4 %**) y `set-effect-keyframe` (`1.261 → 1.074`, **−14,8 %**) incrustan esquemas temporales y espaciales Bezier anidados **`keyframeOptions`**: `easyEase`, `easyEaseInfluence` (`0.1–100`), `interpolationIn`/`interpolationOut` (`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier` y uniones **`anyOf`** en `easeIn`/`easeOut` (objeto único `{speed, influence}` o arreglo por dimensión `[{speed, influence}]`). Las palabras clave estructurales JSON Schema y cotas numéricas no pueden eliminarse mediante minificadores de descripciones. `animate-to-audio` (`1.634` / `1.108`) y `animate-from-data` (`1.592` / `1.114`) replican `keyframeOptions` junto con opciones de normalización (`outputMin`, `outputMax`, `curve`, `smoothingWindow`, `peakDecaySeconds`). Igual que [Premiere Pro MCP](../tools/premiere-pro.md), `analyze-audio-waveform` y `animate-to-audio` leen WAV de forma nativa y llaman a `ffmpeg` (`AE_FFMPEG_PATH`) para MP3/M4A/AAC o pistas de vídeo.
3. **Enlace de datos de 500 filas y divergencia de paquetes:** `populate-template` (`1.355` / `582`) enlaza hasta `500` `rows` en precomposiciones anidadas mediante arreglos recursivos `path` y comparte autodetección árabe/RTL (`direction: auto|rtl|ltr`) con `create-text-layer` y `localize-comp` (`819` brutos). Ten presente la división del ecosistema: `Dakkshin/after-effects-mcp` (1.003★ en GitHub) define **13** entradas `server.tool()` en `src/index.ts`, mientras que el paquete npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) expone **57** herramientas.

### Las 5 herramientas más pesadas (`after-effects-mcp@1.13.0`)

| Puesto | Herramienta | Tokens brutos | Minificados | Caída | Factor estructural |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1.634** | **1.108** | −32,2 % | Parámetros de banda/suavizado de audio + `keyframeOptions` replicado |
| 2 | `animate-from-data` | **1.592** | **1.114** | −30,0 % | Normalización de arreglos de datos + unión `anyOf` en `keyframeOptions` |
| 3 | `populate-template` | **1.355** | **582** | −57,0 % | Enlaces recursivos `path` de precomp, lotes de 500 filas, opciones RTL |
| 4 | `set-effect-property` | **1.303** | **1.115** | **−14,4 %** | Árbol `keyframeOptions` temporal y espacial Bezier |
| 5 | `set-effect-keyframe` | **1.261** | **1.074** | **−14,8 %** | `keyframeOptions` idéntico + especificaciones `matchName` de efectos |

---

## Análisis de costes Capa 1 (`tools/list`) frente a Capa 2 (`tools/call`)

- **Capa 1 (`22.250 → 16.355` minificados):** Dado que la minificación topa con un piso de `16.355` tokens, únicamente el descubrimiento diferido elimina el desperdicio del turno 1. `hardfence mcp-diet` pliega las 57 herramientas en **`387` tokens/turno (−98,3 %)**, cargando `set-effect-property` (`1.115` minificados) solo cuando `mcp_discover` lo solicita —evitando penalizaciones de escritura en caché de `22.250` tokens (o `100k+`) cada vez que las previsualizaciones RAM o `aerender` superan los TTL de 5 minutos.
- **Capa 2 (`tools/call`):** AE sufre un doble inflado en tiempo de ejecución: JSON masivo de DOM/efectos (`list-available-effects` usa por defecto `maxResults: 5000`, tope `20000`; `list-project-items` hasta `2000`; `list-layer-effects` `maxDepth: 8`; `inspect-layer` hasta `500` keyframes/propiedad) sumado a inyecciones multimodales de imagen (`see-frame` hasta `4096px`, `contact-sheet` hasta `64` fotogramas, mapas de diferencia `match-reference`).

---

## Comparativa de 6 soluciones de reducción de tokens MCP

| Solución | Capa principal | Transportes / Clientes | Mecanismo y ahorro | Fortalezas | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 | Solo Claude API y Claude Code | Regex/BM25 en servidor; **~85 %** de ahorro inicial | Cero proxy local; preserva prefijo de caché en Claude | Acoplado a Anthropic; no disponible en Cursor/Codex/Antigravity; sin compresión en Capa 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Capa 1 | Cualquier MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Núcleo Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** ahorro | HTTP/SSE/OAuth remoto + `stdio`; compresión ajustable | Binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia forense de facturación sin conexión |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad | Cualquier MCP (`stdio`, HTTP, SSE) | Demonio Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Cuarentena Tool Poisoning Attack (TPA) y escaneos SARIF; supera límites 40/128 | Configuración más pesada de demonio/Web UI para diseñadores motion en solitario; sin compresión JSON sin pérdida |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Aislamiento Capa 1 | Cualquier MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BD + Web GUI división por namespace/workspace | Separación visual entre pilas `"Motion"` y `"Dev"` | Sin plegado automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Capa 2** | Cualquier cliente `stdio` | JSON estructural sin pérdida (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON verboso | Encoge sin pérdida arreglos JSON de `list-available-effects` e `inspect-comp` | **0 %** de reducción de esquemas en Capa 1; añade pequeño cebador; requiere plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *autor*) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente `stdio` | Python puro >=3.11 stdlib BM25 `<0,2ms` (`387` tok/turno) + carril `16KB` (`16.384 B`) + `token-autopsy`; **98,3 %** en AE (**99,6 %** 5 servidores) | Cero dependencias externas; AST verificado 0 llamadas de red; combina plegado con forense de caché | **Solo `stdio`** (sin Web GUI, HTTP ni OAuth); requiere **Python >=3.11**; truncamiento estricto a `16KB` en lugar de serialización JSON sin pérdida |

---

## Autoauditoría en 60 segundos y matriz de decisión

```bash
# 1. Auditar esquemas stdio en vivo sin conexión (mantener After Effects + panel Bridge abiertos)
uvx hardfence mcp-audit

# 2. Revisar 7 días de registros de agente buscando colapsos de caché y respuestas sobredimensionadas
uvx hardfence autopsy --days 7
```

| Flujo en After Effects | Configuración recomendada | Por qué |
| :--- | :--- | :--- |
| **Solo Claude Code + servidor ligero `Dakkshin` de 13 herramientas** | Anthropic `defer_loading: true` | Cero middleware local necesario |
| **Estación motion multicliente (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/turno) | Plegado `stdio` sin dependencias en todos los servidores creativos + tope `16KB` |
| **Inspección JSON pesada de `populate-template` / `inspect-comp`** | Plegador de Capa 1 + **Terse** apilado | Recorta el impuesto inicial de `keyframeOptions` y encoge arreglos JSON sin pérdida |
| **HTTP/OAuth remoto o plugins comunitarios no confiables** | `mcp-compressor` o `mcpproxy-go` | Transporte remoto autenticado o cuarentena TPA |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué la minificación recorta `after-effects-mcp@1.13.0` solo en un 26,5 % (22.250 → 16.355)?
Herramientas como `set-effect-property` (`1.303 → 1.115`, −14,4 %) y `set-effect-keyframe` (`1.261 → 1.074`, −14,8 %) llevan densos esquemas JSON estructurales `keyframeOptions` (`anyOf` escalar frente a arreglo de easing, tangentes espaciales, cotas numéricas) que los recortadores de prosa no pueden eliminar.

### 2. ¿Por qué algunos benchmarks citan 13 herramientas para After Effects MCP en lugar de 57?
`Dakkshin/after-effects-mcp` (1.003★ en GitHub) define **13** entradas `server.tool()` en `src/index.ts`, mientras que el paquete npm publicado `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) sondeado aquí expone **57** herramientas (`22.250` tokens brutos).

### 3. ¿El truncamiento de `16KB` de `hardfence` rompe `list-available-effects`?
Las salidas que superan `16.384` bytes se truncan limpiamente con pistas de paginación para que una llamada desprotegida con `maxResults: 5000` no bloquee el contexto. Mantén `maxResults` conservador (`50`–`100`) o apila **Terse** para JSON compacto sin pérdida.

### 4. ¿Deberían los agentes llamar a `start-render` o a `render-aerender`?
Prefiere `render-aerender`: lanza un proceso en segundo plano headless `aerender` sobre el `.aep` guardado y permite que `render-status` sondee el progreso sin bloquear la interfaz de After Effects ni el panel CEP Bridge.

---

## Benchmarks relacionados y navegación

- **Benchmark insignia:** [Benchmark real de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumen de categoría:** [Benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- **Herramientas hermanas de posproducción:** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Directorio completo:** [Índice de benchmarks en español](../index.md)
