**Idiomas:** [English](../../en/tools/chrome-devtools.md) | [简体中文](../../zh-CN/tools/chrome-devtools.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de Chrome DevTools MCP: 33 herramientas, 9.165 tokens/turno y cómo se acumula en pilas multiservidor

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa siguiente —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúa de manera imparcial con su arquitectura real, fortalezas y compromisos, junto con las propias limitaciones de `hardfence` (actualmente solo `stdio`, requiere Python `>=3.11`, sin Web UI/HTTP/OAuth y truncamiento duro de respuestas a `16KB` / `16.384 B`). Todas las cifras de esquema pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

> **Límite de fuente de datos — Medición local en estación (`local_measured`):** Todas las métricas de este benchmark proceden de una **Medición local en estación** sobre la caché MCP de la estación de trabajo Antigravity (33 esquemas normalizados de herramientas capturados del servidor activo Chrome DevTools MCP) y calculadas con el estimador determinista de tokens de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo y instantánea del benchmark

Visto de forma aislada, Chrome DevTools MCP parece engañosamente moderado: **33 herramientas** consumen **`9.165` tokens sin procesar por turno** (una media de **`278` tokens por herramienta**), situándose muy por debajo de pesos pesados como [CUA Driver MCP](../tools/cua-driver.md) (`63` herramientas = `63.122` tokens) o [Sentry MCP](../tools/sentry.md) (`79` herramientas = `90.743` tokens), aunque alrededor de un `51,5 %` más pesado que [Playwright MCP](../tools/playwright.md) (`25` herramientas = `6.049` tokens).

En flujos reales de ingeniería y creación, sin embargo, Chrome DevTools MCP rara vez corre solo. En nuestra línea base residente de 5 servidores, `chrome-devtools` permanece montado de forma permanente junto a cuatro servidores creativos y de conocimiento (`davinci-resolve`: `37` herramientas / `39.780` tokens; `libtv`: `70` herramientas / `38.413` tokens; `chrome-devtools`: `33` herramientas / `9.165` tokens; `editroom`: `44` herramientas / `8.502` tokens; `gbrain`: `9` herramientas / `3.471` tokens), sumando **`193` herramientas = `99.331` tokens sin procesar/turno**. Plegar el catálogo con `hardfence mcp-diet` reduce toda la pila de 5 servidores —y `chrome-devtools` por sí solo— hasta **`387` tokens/turno** (`-99,6 %` en la línea base de 5 servidores; **`-95,8 %`** en `chrome-devtools` aislado).

| Métrica | Valor medido | Contexto técnico |
|---|---:|---|
| **Nivel de medición** | `Medición local en estación` | Caché MCP de la estación Antigravity (`33` esquemas normalizados) |
| **Herramientas expuestas (`tools/list`)** | `33` | Interacción, DOM/CSS, consola, red, Lighthouse, heap y trazas |
| **Impuesto inicial de esquema sin procesar** | `9.165` tok/turno | `parameters` normalizados a `inputSchema`; inyectados en cada arranque en frío |
| **Media de tokens / herramienta** | `278` tok | Mayor que `playwright` (`242` tok/herramienta) por esquemas de CSS/emulación/logpoint |
| **Tokens de esquema minificado** | `6.073` tok | **`-33,7 %`** mediante `minify_tool_schema()` (`9.165` → `6.073`, recorte de prosa y `$schema`) |
| **Tokens tras plegado proxy (`hardfence mcp-diet`)** | `387` tok/turno | **`-95,8 %`** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Etiquetas de sobrecarga detectadas** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1.555` tokens de descripciones + repetición de `$schema` y `pageId` |

---

## Anatomía del esquema y desglose de `top_heavy_tools`

Inspeccionar las 33 definiciones de herramientas capturadas de Chrome DevTools MCP revela tres características estructurales:

1. **Parámetros normalizados con cero sobrecarga de `outputSchema` o `annotations`:** A diferencia de `Firecrawl MCP` (`22.865` tokens de `outputSchema`) o [Playwright MCP](../tools/playwright.md) (`716` tokens de `annotations` MCP), `chrome-devtools` contiene `0` bloques `outputSchema` y `0` bloques `annotations`. Todos los `9.165` tokens residen en nombres de herramienta, `1.555` tokens de prosa `description` y definiciones JSON Schema de parámetros.
2. **Repetición constante de JSON Schema 2020-12 y `pageId`:** Cada una de las `33` herramientas repite `"$schema": "https://json-schema.org/draft/2020-12/schema"` y `"additionalProperties": false`, mientras `31` de `33` herramientas duplican exactamente el objeto de propiedad `"pageId": {"description": "Targets a specific page by ID.", "type": "number"}`.
3. **Matrices densas de múltiples enumeraciones y manuales operativos en herramientas de depuración:** Solo cinco herramientas concentran **`2.905` tokens sin procesar (`31,7 %` de todo el servidor)**:

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Reducción | Factor principal de peso en el esquema |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39,0 %` | 11 propiedades (`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders`, etc.) + 5 conjuntos de enum |
| 2 | `get_css_styles` | `602` | `266` | `-55,8 %` | `description` de `307` tokens explicando cascada, `[overloaded]`, resolución `var()` y paginación |
| 3 | `set_logpoints` | `587` | `147` | `-75,0 %` | `description` de `248` tokens + ejemplos de sintaxis logpoint en línea entre `logpoints` y `pageId` |
| 4 | `evaluate_script` | `581` | `316` | `-45,6 %` | 8 propiedades (`function`, `args`, `format` enum `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16,1 %` | 6 propiedades incluyendo enum `types` de 20 valores (`"log"`, `"debug"`, `"info"`, ..., `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` |

En toda la superficie de 33 herramientas (`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`), la minificación determinista (`minify_tool_schema()`) recorta `9.165 → 6.073` tokens (`-33,7 %`), principalmente al podar la prosa de `get_css_styles` y `set_logpoints` mientras preserva enumeraciones obligatorias (`emulate`, `list_console_messages`) que siguen dejando más de 6k tokens expuestos.

---

## Mecánica de costes en dos capas: impuesto de esquema frente a bola de nieve en ejecución

### Capa 1: permanencia constante y vulnerabilidad al TTL de caché
Con `9.165` tokens, `chrome-devtools` rara vez dispara alarmas cuando se prueba aislado. El problema es la **permanencia constante**. La inspección del navegador suele quedar activa en configuraciones MCP globales mientras se trabaja en backend, DevOps o —como documentamos en nuestro [benchmark de MCP de vídeo](../roundups/video-mcp-token-benchmark.md)— flujos de posproducción (`193` herramientas = `99.331` tokens/turno; `232` herramientas > `118.000` cuando se montan las `39` herramientas ≈ `19.341` tok/turno de `comfy-mcp`).

Cada pausa de 5 minutos esperando una compilación, una auditoría Lighthouse o un render local hace caducar las cachés de prompt del proveedor, convirtiendo ese bloque de `9.165` tokens (más los servidores coexistentes) en una nueva escritura sin caché. Peor aún: montar `chrome-devtools` (`33` herramientas) junto a un solo servidor grande como `github` (`158` herramientas) supera de inmediato el tope de 40 herramientas de Cursor salvo que se pliegue tras un proxy de descubrimiento.

### Capa 2: bola de nieve de carga útil `tools/call` (instantáneas, trazas y volcados de consola)
Incluso tras plegar la Capa 1 a `387` tokens, Chrome DevTools MCP puede disparar el contexto a mitad de sesión mediante respuestas de **Capa 2 (`tools/call`)**, que se repiten en cada turno posterior del historial:

- **Inflación completa del árbol de accesibilidad:** Llamar a `take_snapshot` sobre una SPA compleja (sobre todo con `verbose: true`) devuelve miles de nodos etiquetados con UID. Peor aún: **7 herramientas de acción** (`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`) exponen una bandera booleana `includeSnapshot`; fijar `includeSnapshot: true` reinyecta un snapshot de accesibilidad completo tras cada clic o pulsación.
- **Torrentes sin paginar de red y consola:** Invocar `list_console_messages` con `includeStackTraces: true` o `list_network_requests` sin paginación `pageIdx` / `pageSize` puede volcar megabytes de peticiones de rastreadores de terceros y trazas minificadas.
- **Diagnósticos pesados y multimedia:** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start` y `take_heapsnapshot` generan cargas enormes salvo que se dirijan a disco.

**Mitigaciones integradas que conviene exigir:** Chrome DevTools MCP ya expone los controles necesarios para contener la Capa 2: mantén `includeSnapshot: false` (su valor predeterminado) salvo que una mutación de UI altere realmente el estado de navegación, pasa siempre `pageIdx` y `pageSize` en `get_css_styles`, `list_console_messages` y `list_network_requests`, y utiliza `filePath` o `outputDirPath` (compatible en **9 herramientas**: `evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`) para que los artefactos grandes permanezcan en disco y no dentro de la transcripción del LLM.

---

## Matriz comparativa de 6 soluciones para pilas MCP de navegador y desarrollo

| Solución | Objetivo principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos en `chrome-devtools` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietario; API de Anthropic / Claude Code (`0` procesos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 en servidor (`tool_search_tool_bm25_20251119`) | **~85 %** de reducción inicial | Atado a API de Claude / Claude Code; no sirve en Cursor, Codex CLI ni Antigravity; 0 compresión en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20k chars) | **70 %–97 %** de reducción inicial | Requiere binarios nativos compilados; sin autopsia sin conexión de facturación ni análisis de colapsos de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario único Go + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alto ahorro inicial BM25 (supera topes 40/128) | El ciclo de daemon + Web UI añaden peso operativo para depuración local de navegador; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados con interruptores por herramienta y sobrescritura de metadatos | Depende de la granularidad de partición | Pila pesada con Docker/BD; sin plegado BM25 automático por turno dentro de un Workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en cargas GitHub; **40 %–80 %+** en JSON verboso | **0 %** de reducción de esquema en Capa 1 (`9.165` tok/turno intactos); sobrecarga inicial de formato; mejor apilado bajo un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT; stdlib pura de Python `>=3.11` (`0` deps externas, `0` imports de red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, límite `16KB` + `token-autopsy` | **`95,8 %`** aislado (`9.165 → 387`); **`99,6 %`** en pila de 5 servidores (`99.331 → 387`) | **Solo `stdio`** (sin Web UI, HTTP ni OAuth); exige Python `>=3.11`; el truncamiento duro a `16KB` recorta filas excedentes de DOM/red en vez de serialización sin pérdida |

### Comparación práctica en cargas de navegador
- **Dónde gana `hardfence`:** Si `chrome-devtools` (`33` herramientas, `9.165` tokens) reside dentro de una línea base de 5 servidores (`193` herramientas = `99.331` tokens), `mcp-diet` reduce toda la superficie del Turno 1 a `387` tokens (`-99,6 %`) sin dependencias externas, mientras su barrera de truncamiento de `16KB` evita que una llamada `take_snapshot` o `list_network_requests` sin paginar dispare la sesión antes de que lo notes.
- **Dónde superan `Terse` o `filePath` a `hardfence`:** El truncamiento estricto a `16KB` recorta limpiamente entradas finales de red o reglas CSS con pistas de paginación, mientras `Terse` conserva el 100 % de las matrices JSON estructuradas (como metadatos de `list_network_requests`) con compresión del `40 %–80 %+`, y el parámetro nativo `filePath` de Chrome DevTools guarda trazas e instantáneas completas en disco para inspección selectiva con `grep`.
- **Dónde ganan `mcp-compressor` / `mcpproxy-go`:** Si tu Chrome DevTools MCP corre sobre Streamable HTTP remoto en un contenedor CI o junto a MCP comunitarios sin auditar que exigen cuarentena TPA, `mcp-compressor` o `mcpproxy-go` cubren transportes y barreras de seguridad que `hardfence` (solo `stdio`) no soporta.

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Ejecuta una auditoría local sin red sobre tu configuración MCP activa en menos de 60 segundos:

```bash
# 1. Mide el peso de esquemas en Turno 1 en todos tus servidores stdio configurados
uvx hardfence mcp-audit

# 2. Revisa 7 días de registros para distinguir colapsos de caché frente a bola de nieve en Capa 2
uvx hardfence autopsy --days 7

# 3. Pliega pilas multiservidor pesadas a 387 tokens/turno (totalmente reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guía de decisión
1. **Usando Claude Code exclusivamente:** Activa **Anthropic Tool Search (`defer_loading: true`)** para lograr ~85 % de reducción inicial sin proxy, y pasa `filePath` en trazas y capturas.
2. **Montando `chrome-devtools` en una estación `stdio` mixta (Claude Code, Cursor, Codex CLI, Antigravity):** Envuelve tu `.mcp.json` con **`hardfence mcp-diet`** (`99.331 → 387` tokens/turno en la línea base de 5 servidores) o **`mcp-compressor`** (`70 %–97 %`).
3. **Solo ejecutando aserciones de interfaz sin cabeza y rellenado de formularios (sin cascada CSS, logpoints ni heap snapshots):** Valora cambiar a [Playwright MCP](../tools/playwright.md) (`25` herramientas = `6.049` tokens) para ahorrar `3.116` tokens iniciales sin procesar, o usa espacios de trabajo de MetaMCP para mantener DevTools desconectado en sesiones puras de backend.
4. **Analizando repetidamente grandes registros de red JSON:** Apila **Terse** debajo de tu proxy plegador de Capa 1 y exige paginación `pageIdx`/`pageSize`.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué Chrome DevTools MCP cuesta 9.165 tokens para solo 33 herramientas y por qué importa tanto en una pila de 5 servidores?
Incluso sin `outputSchema` ni `annotations`, Chrome DevTools MCP incrusta `1.555` tokens de instrucciones extensas (`get_css_styles` usa `307` tokens de prosa; `set_logpoints` usa `248`), matrices densas de enumeraciones (`emulate` con `712` tokens, el enum `types` de 20 elementos en `list_console_messages`) y entre 31 y 33 repeticiones de `$schema` y `pageId`. En una estación real de 5 servidores (`davinci-resolve` 37/`39.780` + `libtv` 70/`38.413` + `chrome-devtools` 33/`9.165` + `editroom` 44/`8.502` + `gbrain` 9/`3.471` = `193` herramientas / `99.331` tokens), mantenerlo activo bloquea la consolidación de caché y acerca a Cursor a su límite de 40 herramientas.

### 2. Chrome DevTools MCP (`9.165` tokens) frente a Playwright MCP (`6.049` tokens): ¿cuál gasta menos tokens?
En esquemas iniciales de Capa 1, [Playwright MCP](../tools/playwright.md) es un **34,0 % más ligero** (`6.049` frente a `9.165` tokens, con `25` herramientas frente a `33`). Sin embargo, Playwright carece de `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot` y `lighthouse_audit` a nivel CDP. Usa Playwright para flujos E2E ligeros y Chrome DevTools cuando necesites inspección CDP en vivo, o pliega ambos tras `mcp-diet` (`387` tokens/turno).

### 3. ¿Cómo frenan `includeSnapshot: false`, `pageSize`/`pageIdx` y `filePath` la bola de nieve de contexto en Capa 2?
Mantener `includeSnapshot: false` impide que `click`, `fill`, `drag` y `hover` vuelvan a volcar todo el árbol de accesibilidad tras cada interacción. Fijar `pageIdx` y `pageSize` acota los fragmentos devueltos por `get_css_styles`, `list_console_messages` y `list_network_requests`. Pasar `filePath` o `outputDirPath` en las 9 herramientas con descarga a disco escribe capturas, volcados heap, informes Lighthouse y trazas de rendimiento directamente en archivos locales para que nunca se repitan en turnos posteriores del LLM.

### 4. ¿Pueden `defer_loading`, `mcp-compressor` o `hardfence mcp-diet` plegar `chrome-devtools` sin romper el seguimiento de `pageId` o `uid`?
Sí. Los proxies de plegado de esquemas solo resumen o recuperan bajo demanda las definiciones en la fase de descubrimiento (`mcp_discover` / `get_tool_schema`); una vez que el agente invoca `select_page`, `take_snapshot` o `click` vía `mcp_invoke`, los argumentos JSON exactos (`pageId`, `uid`) y la sesión con estado de Chromium pasan sin alteración al proceso subyacente de Chrome DevTools MCP.

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de MCP de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de Playwright MCP](../tools/playwright.md) (`25` herramientas = `6.049` tok/turno)
- [Benchmark de tokens de CUA Driver MCP](../tools/cua-driver.md) (`63` herramientas = `63.122` tok/turno)
- [Benchmark de tokens de Sentry MCP](../tools/sentry.md) (`79` herramientas = `90.743` tok/turno)
