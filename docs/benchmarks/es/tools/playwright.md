**Idiomas:** [English](../../en/tools/playwright.md) | [简体中文](../../zh-CN/tools/playwright.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de Playwright MCP (`@playwright/mcp`): prosa escueta, resistencia de `anyOf` y sobrecarga del árbol de accesibilidad

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa siguiente —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúa con equidad mostrando su arquitectura real, ventajas y compromisos, junto con las propias limitaciones de `hardfence` (actualmente solo `stdio`, Python `>=3.11` obligatorio, sin Web UI/HTTP/OAuth y truncamiento estricto de respuestas a `16KB` / `16.384 B`). Todas las cifras de esquema pueden reproducirse sin conexión con `uvx hardfence mcp-audit`.

> **Límite de fuente de datos — Medición local en estación (`local_measured`):** Todas las métricas siguientes provienen de una **Medición local en estación** sobre `stdio` ejecutando `npx -y @playwright/mcp --headless --isolated` (`25` herramientas en vivo capturadas mediante `tools/list`) y evaluadas con el estimador determinista de tokens de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo e instantánea del benchmark

`@playwright/mcp` de Microsoft presenta uno de los esquemas de automatización de navegador más limpios del ecosistema MCP. Con **25 herramientas expuestas**, su huella inicial en `tools/list` es de **`6.049` tokens sin procesar por turno** (una media de **`242` tokens por herramienta**), lo que lo hace un `34,0 %` más pequeño que [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` herramientas = `9.165` tokens), un `90,4 %` más pequeño que [CUA Driver MCP](../tools/cua-driver.md) de GUI nativa macOS (`63` herramientas = `63.122` tokens) y un `88,6 %` menor que [Firecrawl MCP](../tools/firecrawl.md) (`39` herramientas = `52.954` tokens).

Aun así, `@playwright/mcp` exhibe una peculiaridad de optimización contraintuitiva: **la minificación ingenua del esquema apenas lo encoge.** Ejecutar `minify_tool_schema()` reduce Playwright de `6.049` a `3.782` tokens —una caída de solo el **`37,5 %`**, frente al `-69,6 %` en `cua-driver` o `-69,5 %` en `firecrawl`. Como las descripciones de herramientas de Playwright ya son ultrabrevísimas (`499` tokens en total entre 25 herramientas), la mayor parte del peso reside en JSON Schema estructural (enumeraciones nulables `anyOf`, parámetros uniformes `element` + `target`) y en `annotations` MCP (`716` tokens). Plegar `@playwright/mcp` detrás de `hardfence mcp-diet` colapsa las 25 herramientas a **`387` tokens/turno (`-93,6 %`)**.

| Métrica | Valor medido | Contexto técnico |
|---|---:|---|
| **Nivel de medición** | `Medición local en estación` | `npx -y @playwright/mcp --headless --isolated` (`tools/list` en vivo por `stdio`) |
| **Herramientas expuestas (`tools/list`)** | `25` | Navegación, instantánea ARIA, interacción de elementos, emulación multimedia, red/consola, pestañas |
| **Impuesto inicial de esquema sin procesar** | `6.049` tok/turno | Descripciones escuetas de `499` tok compensadas por `716` tok en `annotations` y uniones `anyOf` |
| **Media de tokens / herramienta** | `242` tok | Huella inicial más baja dentro de las herramientas web/navegador de Categoría 2A |
| **Tokens de esquema minificado** | `3.782` tok | Solo **`-37,5 %`** de caída porque las estructuras `anyOf` no pueden eliminarse con seguridad |
| **Tokens tras plegado proxy (`hardfence mcp-diet`)** | `387` tok/turno | **`-93,6 %`** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Etiquetas de sobrecarga detectadas** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations`, repetición de `$schema` + `element`/`target`, uniones `anyOf` |

---

## Anatomía del esquema y desglose de `top_heavy_tools`

Sondear `@playwright/mcp` en vivo revela un contraste marcado frente a servidores cargados de prosa:

1. **Descripciones ultracompactas frente a metadatos uniformes `annotations`:** El texto `description` acumulado en las `25` herramientas suma solo **`499` tokens** (~20 tokens por herramienta). En cambio, las `annotations` MCP (`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`) aparecen en **`25/25` herramientas** y consumen **`716` tokens (`11,8 %` de todo el esquema sin procesar)**, de modo que los metadatos pesan más que las propias descripciones.
2. **Repetición de JSON Schema 2020-12 y parámetros de interacción:** Las `25` herramientas incluyen `"$schema": "https://json-schema.org/draft/2020-12/schema"` y `"additionalProperties": false`, mientras `7` herramientas interactivas repiten idénticos bloques de parámetros `"element"` (etiqueta legible de permiso) y `"target"` (referencia exacta de snapshot o selector).
3. **Las uniones nulables `anyOf` resisten la minificación estructural:** Observa las 5 herramientas más pesadas de `@playwright/mcp`:

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Reducción | Factor principal de peso en el esquema |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47,5 %` | 6 propiedades (`element`, `target`, enum `type` `["png","jpeg","webp"]`, `filename`, `fullPage`, enum `scale` `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18,7 %`** | 5 propiedades (`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`), cada una con `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` anidado |
| 3 | `browser_fill_form` | `350` | `171` | `-51,1 %` | Matriz anidada `fields` de objetos (`element`, `target`, `name`, enum `type` `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55,9 %` | `text`, `regex`, `filename`; documentada explícitamente como `` `"cheaper than capturing the whole snapshot"` `` |
| 5 | `browser_drop` | `325` | `223` | `-31,4 %` | `element`, `target`, matriz `paths` y objeto `data` con restricciones `propertyNames` + `additionalProperties` |

El catálogo completo de 25 herramientas cubre `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs` y `browser_wait_for`. Nótese que `browser_emulate_media` cae solo un `18,7 %` al minificarse (`369 → 300`) porque sus uniones `anyOf` nulables residen a poca profundidad y deben conservarse para validar tipos. También destaca desde el punto de vista de seguridad: `browser_run_code_unsafe` indica explícitamente semántica `"RCE-equivalent"` en su esquema, por lo que conviene restringirla en entornos compartidos.

---

## Mecánica de costes en dos capas: por qué un servidor de 6.049 tokens sigue creciendo en bola de nieve

### Capa 1: tolerancia aislado frente a límites en pila multiservidor
Si `@playwright/mcp` es el único servidor MCP conectado a un agente dedicado de QA, `6.049` tokens/turno (o `3.782` minificados) resulta manejable —aunque plegarlo tras `hardfence mcp-diet` (`387` tokens/turno) recupera `5.662` tokens por turno (`-93,6 %`).

Donde `6.049` tokens y **25 herramientas** duelen de inmediato es en **pilas mixtas de desarrollo**:
- **Tope estricto de 40 herramientas en Cursor:** Montar `@playwright/mcp` (`25` herramientas) junto a `GitHub MCP` (`158` herramientas), o incluso junto a `filesystem` (`16` herramientas) + `docker` (`19` herramientas), rebasa el techo de 40 herramientas de Cursor (`60` en total, o `41` ya con `playwright` + `filesystem`).
- **Radio de impacto en caché de estación:** En nuestra línea base de 5 servidores (`davinci-resolve` 37/`39.780` + `libtv` 70/`38.413` + `chrome-devtools` 33/`9.165` + `editroom` 44/`8.502` + `gbrain` 9/`3.471` = **`193` herramientas / `99.331` tokens/turno**), sumar Playwright sin plegar empuja el Turno 1 por encima de `105k` tokens. Plegar todo detrás de `mcp-diet` mantiene el catálogo combinado fijo en `387` tokens/turno (`-99,6 %` en la línea base de 5 servidores).

### Capa 2: sobrecarga de árbol de accesibilidad y capturas en `tools/call`
El verdadero multiplicador de costes de Playwright está en **Capa 2 (`tools/call`)** durante ejecuciones E2E multipaso:

- **Volcados de árbol `browser_snapshot`:** Playwright sustituye el raspado CSS frágil por instantáneas ARIA estructuradas. En paneles modernos, feeds o tiendas online, una sola llamada `browser_snapshot` sin acotar —especialmente con `boxes: true`— inyecta **10.000–35.000+ tokens** de nodos de accesibilidad en YAML/Markdown dentro de la transcripción, repetidos en cada turno posterior.
- **Capturas en línea y cascadas de red:** Llamar a `browser_take_screenshot` sin `filename` devuelve la imagen directamente en contexto; llamar a `browser_network_requests` con `static: true` o `browser_console_messages` con `all: true` vuelca ruido por cada recurso estático.

**Válvulas de escape nativas de Capa 2 en Playwright:** `@playwright/mcp` ofrece tres defensas sólidas si se configuran o solicitan correctamente:
1. **`browser_find` en lugar de `browser_snapshot`:** Consulta `text` o `regex` contra el árbol de accesibilidad para verificar aserciones sin volcar todo el árbol (`` `"cheaper than capturing the whole snapshot"` ``).
2. **Acotado `depth` y `target` en `browser_snapshot`:** Limita las capturas a un contenedor `target` y una profundidad `depth` acotada en vez de todo el `document`.
3. **Descarga a disco con `filename` en 8 herramientas:** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot` y `browser_snapshot` aceptan un parámetro `filename` para guardar resultados en disco sin repetirlos en el historial de chat.

---

## Matriz comparativa de 6 soluciones para flujos con Playwright

| Solución | Objetivo principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos en `@playwright/mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietario; API de Anthropic / Claude Code (`0` procesos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 en servidor (`tool_search_tool_bm25_20251119`) | **~85 %** de reducción inicial | Solo Claude (no portable a Cursor, Codex CLI ni Antigravity); 0 compresión de instantáneas en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20k chars) | **70 %–97 %** de reducción inicial | Binarios nativos compilados; sin autopsia sin conexión para repetición de instantáneas en Capa 2 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario único Go + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alto ahorro inicial BM25 (supera topes 40/128) | Útil para aislar `browser_run_code_unsafe` mediante puertas de aprobación, aunque pesado para scripts E2E en solitario; sin compresión sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados con interruptores por herramienta y sobrescritura de metadatos | Depende de la granularidad de partición | Muy práctico para desactivar `browser_run_code_unsafe` por Workspace, pero exige Docker/BD y no pliega herramientas activas por turno; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en cargas GitHub; **40 %–80 %+** en JSON verboso | **0 %** plegado de esquemas en Capa 1; sobresale en JSON estructurado (p. ej. `browser_network_requests`), menor impacto sobre texto YAML ARIA |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT; stdlib pura de Python `>=3.11` (`0` deps externas, `0` imports de red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, límite `16KB` + `token-autopsy` | **`93,6 %`** en Playwright (`6.049 → 387`); **`99,6 %`** en pila de 5 servidores (`99.331 → 387`) | **Solo `stdio`** (sin Web UI, HTTP ni OAuth); exige Python `>=3.11`; el truncamiento duro a `16KB` recorta limpiamente salidas grandes de `browser_snapshot` en lugar de comprimirlas sin pérdida |

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Comprueba si tus sesiones de Playwright están pagando impuestos multiservidor de Capa 1 o repetición de instantáneas en Capa 2:

```bash
# 1. Audita los costes de esquema en Turno 1 en todos tus servidores stdio MCP (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Inspecciona 7 días de historiales de sesión buscando bola de nieve de snapshots
uvx hardfence autopsy --days 7

# 3. Pliega Playwright + servidores acompañantes a 387 tok/turno (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guía de decisión
1. **Sesiones E2E aisladas con Playwright y `<30` herramientas en total entre servidores:** Mantén `@playwright/mcp` directo para evitar una llamada adicional de descubrimiento, pero instruye al agente a preferir `browser_find`, acotar `browser_snapshot` con `depth`/`target` y pasar `filename` en capturas y trazas.
2. **Playwright montado junto a `chrome-devtools`, `cua-driver`, `github` o `firecrawl`:** Pliega toda la pila `stdio` tras **`hardfence mcp-diet`** (`387` tokens/turno, `-93,6 %` en Playwright solo y `-99,6 %` en la línea base de 5 servidores) o **`mcp-compressor`**.
3. **Equipos empresariales que necesitan desactivar o exigir aprobación para `browser_run_code_unsafe`:** Usa interruptores por herramienta de **MetaMCP** o aprobaciones de ejecución de **`mcpproxy-go`**.
4. **Flujos exclusivos de Claude Code:** Activa **Anthropic Tool Search (`defer_loading: true`)** con cero dependencias externas.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Es `@playwright/mcp` (`6.049` tokens / 25 herramientas) lo bastante pequeño como para omitir el plegado de esquema?
Si Playwright es tu **único** servidor MCP en una sesión corta, `6.049` tokens/turno resulta relativamente asequible y evitar un paso `mcp_discover` mantiene mínima la latencia. En cuanto montas Playwright junto a otras herramientas de desarrollo —por ejemplo `github` (`158` herramientas / `48.589` tok) o `firecrawl` (`39` herramientas / `52.954` tok)— o chocas con el límite de 40 herramientas de Cursor, plegar detrás de `mcp-diet` (`387` tok/turno, `-93,6 %`) elimina tanto el tope de herramientas como el prefijo inflado del Turno 1.

### 2. ¿Por qué `minify_tool_schema` solo encoge Playwright MCP en un `37,5 %` (`6.049 → 3.782`) mientras `mcp-diet` recorta el `93,6 %` (`→ 387`)?
Los campos `description` de Playwright suman apenas `499` tokens en las 25 herramientas, por lo que podar prosa rinde poco. El peso restante reside en contratos estructurales: `25/25` `annotations` (`716` tokens), matrices anidadas `fields` (`browser_fill_form`) y enumeraciones nulables `anyOf` (`browser_emulate_media` solo baja un `18,7 %`, de `369` a `300`). Únicamente el descubrimiento perezoso (`mcp_discover` + `mcp_invoke`) desacopla el contexto del Turno 1 de toda la superficie de 25 herramientas, bajándolo a `387` tokens.

### 3. `browser_find` frente a `browser_snapshot` frente a `browser_take_screenshot`: ¿cuál quema menos tokens en Capa 2?
`browser_find` quema los menos tokens porque consulta el árbol ARIA vivo por `text` o `regex` sin serializar todo el árbol DOM/a11y. Le sigue `browser_snapshot` cuando se acota con `target` y `depth` (y `boxes: false`), mientras que un `browser_snapshot` sin acotar o un `browser_take_screenshot` en línea (sin descarga a disco con `filename`) consumen entre 10x y 50x más tokens en turnos sucesivos.

### 4. ¿Debo combinar `hardfence mcp-diet` con `Terse` o descarga por `filename` en sesiones E2E de Playwright?
Usar el parámetro integrado `filename` de `@playwright/mcp` en `browser_snapshot`, `browser_take_screenshot`, `browser_network_requests` y `browser_console_messages` es la primera defensa más limpia, ya que los archivos en disco consumen cero tokens de conversación. Combinar `mcp-diet` (que acota respuestas sobredimensionadas en `16KB`) con `filename` cubre tanto Capa 1 como Capa 2; añadir `Terse` ayuda sobre todo al inspeccionar cargas JSON de red grandes devueltas en línea.

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de tokens de Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` herramientas = `9.165` tok/turno)
- [Benchmark de tokens de CUA Driver MCP](../tools/cua-driver.md) (`63` herramientas = `63.122` tok/turno)
- [Benchmark de tokens de Firecrawl MCP](../tools/firecrawl.md) (`39` herramientas = `52.954` tok/turno)
