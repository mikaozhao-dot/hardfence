**Idiomas:** [English](../../en/tools/cua-driver.md) | [简体中文](../../zh-CN/tools/cua-driver.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de CUA Driver MCP (`cua-driver`): 63 herramientas, 63.122 tokens/turno y por qué las cachés de cliente ocultan el 33,7 % de su esquema

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa siguiente —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúa de manera imparcial con su arquitectura real, fortalezas y compromisos, junto con las propias restricciones de `hardfence` (actualmente solo `stdio`, requisito de Python `>=3.11`, sin Web UI/HTTP/OAuth y truncamiento duro de respuestas a `16KB` / `16.384 B`). Todas las cifras de esquema pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

> **Límite de fuente de datos — Medición local en estación (`local_measured`):** Todas las métricas siguientes proceden de una **Medición local en estación** ejecutando `cua-driver mcp` directamente sobre `stdio` (`63` herramientas en vivo = `63.122` tokens sin procesar; comparado de forma transparente frente a la instantánea normalizada en caché de Antigravity = `41.836` tokens) y calculadas con el estimador determinista de tokens de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo e instantánea del benchmark

`cua-driver` es un servidor nativo de automatización de escritorio que expone **63 herramientas** para árboles de accesibilidad de macOS, entrada por coordenadas de píxeles, ciclo de vida de ventanas y apps, pantalla virtual (`agent_display`), insignias de cursor, grabación de trayectorias y puente de navegador embebido. Esa amplitud conlleva una factura extraordinaria en Capa 1: una sonda `stdio` en vivo de `cua-driver mcp` emite **`63.122` tokens de esquema sin procesar en el Turno 1** (una media de **`1.002` tokens por herramienta**), superando a `Firecrawl MCP` (`52.954` tokens), [Playwright MCP](../tools/playwright.md) (`6.049` tokens), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`9.165` tokens) y [Filesystem MCP](../tools/filesystem.md) (`16` herramientas = `5.769` tokens) combinados.

Una sola herramienta en `cua-driver` —`get_window_state` con **`3.995` tokens**— cuesta más en el Turno 1 que las 9 herramientas juntas de `gbrain` (`3.471` tokens) en nuestra línea base de 5 servidores (`davinci-resolve`: `37`/`39.780`; `libtv`: `70`/`38.413`; `chrome-devtools`: `33`/`9.165`; `editroom`: `44`/`8.502`; `gbrain`: `9`/`3.471` — **`193` herramientas = `99.331` tokens/turno → `387` tokens/turno plegado, `-99,6 %`**). Sin embargo, como `cua-driver` empaqueta **más del 55 %** de su esquema en `outputSchema`, docstrings operativos y metadatos propios, plegarlo detrás de `hardfence mcp-diet` colapsa todos los `63.122` tokens hasta **`387` tokens/turno (`-99,4 %`)**.

| Métrica | Valor medido | Contexto técnico |
|---|---:|---|
| **Nivel de medición** | `Medición local en estación` | Sonda `stdio` en vivo de `cua-driver mcp` (`63` herramientas) |
| **Herramientas expuestas (`tools/list`)** | `63` | Aplicaciones/ventanas nativas, entrada GUI, portapapeles, cursor, navegador embebido, grabación, macros |
| **Impuesto inicial sin procesar (`stdio` en vivo)** | `63.122` tok/turno | Carga completa incluyendo `outputSchema`, `annotations`, `risk` y `capabilities` |
| **Instantánea normalizada en caché de Antigravity** | `41.836` tok/turno | El cliente elimina `outputSchema`, `annotations`, `risk` y `capabilities` (`-33,7 %`) |
| **Media de tokens / herramienta** | `1.002` tok | Solo superada por `firecrawl` (`1.358`) y `sentry` (`1.149`) en Categoría 2 |
| **Tokens de esquema minificado** | `19.211` tok | **`-69,6 %`** con `minify_tool_schema()` eliminando prosa y bloques de salida/metadatos |
| **Tokens tras plegado proxy (`hardfence mcp-diet`)** | `387` tok/turno | **`-99,4 %`** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Etiquetas de sobrecarga detectadas** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16.089` tok `outputSchema` + `15.323` tok prosa `description` |

---

## Delta entre sonda en vivo y caché de cliente, más desglose de `top_heavy_tools`

### Por qué `cua-driver mcp` en vivo (`63.122`) difiere de la caché de Antigravity (`41.836`)
Auditar tanto la respuesta `tools/list` en vivo de `cua-driver mcp` como la caché MCP de Antigravity resuelve una discrepancia que suele pasar inadvertida al estimar sobrecarga desde archivos del cliente:

- **`tools/list` en vivo por `stdio` (`63.122` tokens):** Emite todos los campos de la especificación MCP en `63` herramientas:
  - **`outputSchema` (`34/63` herramientas):** `16.089` tokens (`25,5 %` del esquema total)
  - **Prosa `description` (`63/63` herramientas):** `15.323` tokens (`24,3 %`)
  - **`annotations` (`63/63` herramientas):** `1.728` tokens (`2,7 %`)
  - **`risk` (`63/63` herramientas):** `1.629` tokens (`2,6 %`)
  - **Metadatos `capabilities` (`63/63` herramientas):** `817` tokens (`1,3 %`)
  - **Banderas `deprecated` (`3/63` herramientas) + normalización JSON/`inputSchema`→`parameters`:** `142` tokens (`0,2 %`) + `881` tokens (`1,4 %`; `1.023` tokens combinados fuera de los cuatro bloques principales de metadatos)
- **Caché normalizada de Antigravity (`41.836` tokens):** Inspeccionar los `63` JSON cacheados (como `get_window_state.json`) confirma que Antigravity normaliza las definiciones a `['name', 'description', 'parameters']`, descartando `outputSchema`, `annotations`, `risk`, `capabilities` y `deprecated` (`16.089 + 1.728 + 1.629 + 817 + 142 + 881 = 21.286` tokens eliminados, cuadrando con `63.122 - 41.836 = 21.286`). Los clientes que reenvían cargas `tools/list` sin filtrar —o arneses API propios— absorben los **`63.122` tokens completos**, mientras Antigravity sigue absorbiendo **`41.836` tokens** por arranque en frío sin plegado.

### Las 5 herramientas más pesadas (`top_heavy_tools`)

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Reducción | Factor principal de peso en el esquema |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3.995` | `685` | `-82,9 %` | `20` props de entrada (`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.); `description` = `996` tok; `outputSchema` = `1.120` tok |
| 2 | `start_session` | `2.428` | `809` | `-66,7 %` | `5` props de entrada (`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`); prosa extensa + `outputSchema` = `593` tok |
| 3 | `drag` | `2.263` | `761` | `-66,4 %` | `17` props de entrada (`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`); `description` = `542` tok; `outputSchema` = `606` tok |
| 4 | `click` | `2.218` | `704` | `-68,3 %` | `18` props de entrada (`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`); `description` = `451` tok; `outputSchema` = `606` tok |
| 5 | `hotkey` | `2.179` | `579` | `-73,4 %` | `12` props de entrada; `description` = `656` tok; `outputSchema` = `606` tok |

Incluso herramientas fuera del top 5 incluyen manuales multipárrafo: `start_recording` incrusta `1.175` tokens de descripción y `run_steps` incrusta `1.145` tokens explicando sintaxis DSL de macros, escalado de coordenadas y heurísticas de respaldo. Entre las 63 herramientas (`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, 5 herramientas `agent_cursor`, 11 herramientas puente `browser_*`, grabación/reproducción y utilidades de sesión/macros), `minify_tool_schema()` por sí solo baja `63.122 → 19.211` tokens (`-69,6 %`), dejando aún casi `20k` tokens expuestos salvo que se pliegue a `387` tokens/turno (`-99,4 %`).

---

## Mecánica de costes en dos capas: impuesto de 63k en Turno 1 frente a bola de nieve de accesibilidad y capturas

### Capa 1: rupturas del tope con 63 herramientas y colapso multiservidor
Con `63` herramientas y `63.122` tokens (`41.836` incluso tras el recorte en caché de Antigravity), `cua-driver` supera **por sí solo** el límite de 40 herramientas de Cursor y consume casi un tercio de una ventana de 200k en el Turno 1. Cuando se monta junto a herramientas de código o creación —como [Filesystem MCP](../tools/filesystem.md) (`16` herramientas / `5.769` tok) o la línea base de 5 servidores (`193` herramientas = `99.331` tok/turno)— cada pausa de 5 minutos observando la GUI o cada subagente lanzado dispara una escritura masiva de caché.

### Capa 2: bola de nieve de árbol de accesibilidad y capturas Base64 en `tools/call`
En automatización GUI, **Capa 2 (`tools/call`)** se repite en cada ciclo acción-verificación:
- **Volcados de árbol sin filtrar:** Llamar a `get_window_state` con `full_output: true` (hasta `2.000` nodos UI) o `tree_format: "both"` (emitiendo Markdown y elementos JSON estructurados) devuelve decenas de miles de tokens por paso. Igualmente, `list_windows` o `get_desktop_state` entre decenas de apps en segundo plano vuelca metadatos irrelevantes.
- **Capturas Base64 en línea:** Pasar `include_screenshot: true` sin `screenshot_out_file` inyecta cargas PNG base64 de varios kilobytes directamente en la matriz de mensajes, multiplicando el coste de tokens visuales en cada turno posterior.

**Controles integrados de Capa 2 en `cua-driver` (y por qué importan):** Afortunadamente, los desarrolladores de `cua-driver` integraron valores predeterminados sólidos de higiene de tokens dentro de `get_window_state`:
- Predetermina **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25` e **`include_screenshot: false`**.
- Soporta **`since: "latest"`** (o `<snapshot_id>`) para diferencias incrementales de UI en vez de releer todo el árbol tras cada clic.
- Soporta filtrado por subcadena **`query`** para aislar botones, entradas o menús concretos.
- Soporta **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` para guardar imágenes de verificación en disco sin meter bytes base64 en el chat.

---

## Matriz comparativa de 6 soluciones para automatización GUI de escritorio

| Solución | Objetivo principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos en `cua-driver` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietario; API de Anthropic / Claude Code (`0` procesos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 en servidor (`tool_search_tool_bm25_20251119`) | **~85 %** de reducción inicial | Solo Claude (no ayuda a Codex CLI, Cursor ni agentes de escritorio Antigravity); 0 control de diffs/truncamiento en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20k chars) | **70 %–97 %** de reducción inicial | Requiere binarios nativos; `--shrinkfit` acota árboles AX >20k chars, pero carece de autopsia sin conexión de caché `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario único Go + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alto ahorro inicial BM25 (supera topes 40/128) | Útil para restringir acciones GUI destructivas (`kill_app`, `run_script`), aunque el daemon añade peso de configuración; sin compresión sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados con interruptores por herramienta y sobrescritura de metadatos | Depende de la granularidad de partición | Aísla `cua-driver` fuera de Workspaces de código, pero dentro de un Workspace GUI las 63 herramientas siguen cargando completas; exige Docker/BD; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en cargas GitHub; **40 %–80 %+** en JSON verboso | **0 %** de reducción en Capa 1 (deja intacto el impuesto de `63.122` tok); mejor apilado bajo un plegador de Capa 1 al consultar matrices JSON de elementos AX |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT; stdlib pura de Python `>=3.11` (`0` deps externas, `0` imports de red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, límite `16KB` + `token-autopsy` | **`99,4 %`** en `cua-driver` (`63.122 → 387`); **`99,6 %`** en pila de 5 servidores (`99.331 → 387`) | **Solo `stdio`** (sin Web UI, HTTP ni OAuth); exige Python `>=3.11`; el límite duro de `16KB` trunca volcados AX gigantes salvo que uses `since: "latest"` / `query` |

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Comprueba si tu estación está pagando `63.122` o `41.836` tokens en `cua-driver` y detecta fugas por volcados de árbol en Capa 2 sin conexión:

```bash
# 1. Mide el peso de esquema en vivo por stdio (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Atribuye 7 días de costes de sesión (esquemas de Turno 1 vs. repetición de árboles AX)
uvx hardfence autopsy --days 7

# 3. Pliega las 63 herramientas de cua-driver a 387 tokens/turno (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guía de decisión
1. **Tarea solo de navegador (sin Finder nativo de macOS, DaVinci ni cuadros de diálogo del sistema):** Prefiere [Playwright MCP](../tools/playwright.md) (`25` herramientas / `6.049` tok) o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` herramientas / `9.165` tok) en lugar de cargar la superficie de SO de `63` herramientas de `cua-driver`.
2. **Automatización GUI nativa entre Cursor, Codex CLI, Antigravity o Claude Code:** Envuelve siempre `cua-driver mcp` con **`hardfence mcp-diet`** (`63.122 → 387` tokens/turno, **`-99,4 %`**) o **`mcp-compressor`**, y exige `since: "latest"`, `query`, `tree_format: "markdown"` y `screenshot_out_file`.
3. **Exclusivamente Claude Code:** Usa **Anthropic Tool Search (`defer_loading: true`)** sin middleware adicional.
4. **Hosts compartidos de alta seguridad que exigen aprobación sobre `kill_app` / `run_script`:** Usa **`mcpproxy-go`** (puertas `call_tool_destructive`) o interruptores por herramienta de **MetaMCP**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `cua-driver mcp` reporta 63.122 tokens sin procesar en `tools/list` por `stdio` mientras la instantánea en caché de Antigravity muestra 41.836 tokens?
`cua-driver mcp` en vivo emite metadatos MCP completos en `63` herramientas, incluyendo `16.089` tokens de `outputSchema` (en `34/63` herramientas), `1.728` tokens de `annotations`, `1.629` tokens de objetos `risk`, `817` tokens de `capabilities`, `142` tokens de `deprecated` (`3/63` herramientas) y `881` tokens de claves JSON y normalización `inputSchema`→`parameters` (`1.023` tokens combinados fuera de los cuatro bloques principales; `21.286` tokens en total). Antigravity descarta esos campos secundarios al normalizar su caché (`name`, `description`, `parameters`), reduciendo la copia cacheada a `41.836` tokens, mientras los clientes `stdio` que reenvían el catálogo bruto pagan todos los `63.122` tokens.

### 2. ¿Por qué `get_window_state` cuesta por sí sola 3.995 tokens y cuánto ahorra `hardfence mcp-diet` en `cua-driver`?
`get_window_state` empaqueta `20` parámetros de entrada (`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.), `996` tokens de prosa instructiva en `description` y `1.120` tokens de `outputSchema`, haciendo que una sola herramienta pese más que las `9` herramientas de `gbrain` (`3.471` tokens). Plegar `cua-driver` tras `hardfence mcp-diet` sustituye las 63 herramientas por el micronúcleo `mcp_discover` + `mcp_invoke` de `387` tokens (**`-99,4 %`**).

### 3. ¿Cómo evitan `since: "latest"`, `query` y `screenshot_out_file` la explosión de contexto en Capa 2 durante la automatización GUI nativa?
Pasar `since: "latest"` devuelve únicamente los elementos de interfaz que cambiaron desde la instantánea anterior de `get_window_state` en lugar de reenviar 250+ nodos en cada turno; `query` filtra el árbol por subcadena antes de serializarlo; y `screenshot_out_file` (con `include_screenshot: false` cuando no hace falta inspección visual) evita inyectar tokens de imagen base64 en el historial de conversación.

### 4. ¿Cuándo debe un agente usar `playwright` (`6.049` tok) o `chrome-devtools` (`9.165` tok) en lugar de `cua-driver` (`63.122` tok)?
Usa [Playwright MCP](../tools/playwright.md) para pruebas web sin cabeza y automatización determinista de formularios, y [Chrome DevTools MCP](../tools/chrome-devtools.md) para inspección en vivo de DOM/CSS/consola/red: requieren un 85 %–90 % menos de tokens iniciales y aportan selectores DOM fiables sin depender del foco de ventanas del SO. Reserva `cua-driver` para aplicaciones nativas de escritorio macOS, selectores de archivos del sistema o flujos GUI híbridos donde las API del navegador no llegan.

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de tokens de Playwright MCP](../tools/playwright.md) (`25` herramientas = `6.049` tok/turno)
- [Benchmark de tokens de Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` herramientas = `9.165` tok/turno)
- [Benchmark de tokens de Filesystem MCP](../tools/filesystem.md) (`16` herramientas = `5.769` tok/turno)
