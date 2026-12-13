**Idiomas:** [English](../../en/tools/firecrawl.md) | [简体中文](../../zh-CN/tools/firecrawl.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de Firecrawl MCP (`firecrawl-mcp`): 39 herramientas, 52.954 tokens/turno y por qué `outputSchema` consume el 43,2 % del Turno 1

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa siguiente —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúa de forma imparcial con su arquitectura real, fortalezas y compromisos, junto con las propias restricciones de `hardfence` (actualmente solo `stdio`, requisito de Python `>=3.11`, sin Web UI/HTTP/OAuth y truncamiento estricto de respuestas a `16KB` / `16.384 B`). Todas las cifras de esquema pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

> **Límite de fuente de datos — Medición local en estación (`local_measured`):** Todas las métricas siguientes proceden de una **Medición local en estación** sobre `stdio` ejecutando `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`39` herramientas autenticadas en vivo capturadas mediante `tools/list`; téngase en cuenta que las sesiones sin clave exponen un subconjunto menor solo `web`) y calculadas con el estimador determinista de tokens de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo e instantánea del benchmark

Si montas `firecrawl-mcp` esperando un puñado de primitivas de raspado web, su factura del Turno 1 resulta impactante. A lo largo de **39 herramientas expuestas**, la carga útil `tools/list` en vivo por `stdio` de Firecrawl consume **`52.954` tokens sin procesar por turno** —una media de **`1.358` tokens por herramienta**, lo que le otorga la **mayor densidad de tokens por herramienta** entre todos los servidores de navegador y extracción web de nuestro benchmark, por delante de `CUA Driver MCP` (`1.002` tok/herramienta), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`278` tok/herramienta), [Playwright MCP](../tools/playwright.md) (`242` tok/herramienta) e incluso [GitHub MCP](../tools/github.md) (`158` herramientas = `48.589` tokens, `308` tok/herramienta).

El mayor culpable no es la complejidad de entrada: es **`outputSchema`**. Cada una de las `39/39` herramientas de Firecrawl adjunta un `outputSchema` JSON Schema exhaustivo que suma **`22.865` tokens (`43,2 %` de todo el servidor)**, además de `8.569` tokens de prosa instructiva en `description`. Aunque Firecrawl etiqueta cuatro herramientas núcleo con `_meta: {"anthropic/alwaysLoad": true}` esperando carga diferida gestionada por Anthropic, los clientes `stdio` estándar (Cursor, Codex CLI, Antigravity) ignoran esa pista e inyectan los `52.954` tokens en el Turno 1. Plegar `firecrawl-mcp` tras `hardfence mcp-diet` reduce el catálogo entero de 39 herramientas a **`387` tokens/turno (`-99,3 %`)**.

| Métrica | Valor medido | Contexto técnico |
|---|---:|---|
| **Nivel de medición** | `Medición local en estación` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`stdio`, 39 herramientas autenticadas) |
| **Herramientas expuestas (`tools/list`)** | `39` | 5 grupos empaquetados: scrape/crawl, Alexandria, monitors/jobs, investigación biomédica, verticales |
| **Impuesto inicial de esquema sin procesar** | `52.954` tok/turno | `22.865` tok `outputSchema` (`43,2 %`) + `8.569` tok descripciones + `1.300` tok `annotations` |
| **Media de tokens / herramienta** | `1.358` tok | Media por herramienta más alta de Categoría 2A navegador/web |
| **Tokens de esquema minificado** | `16.174` tok | **`-69,5 %`** mediante `minify_tool_schema()` (elimina `outputSchema`, `annotations`, `_meta` y prosa) |
| **Tokens tras plegado proxy (`hardfence mcp-diet`)** | `387` tok/turno | **`-99,3 %`** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Etiquetas de sobrecarga detectadas** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Bloques `outputSchema` en `39/39` + 5 suites distintas de producto en un solo servidor |

---

## Anatomía del esquema, dispersión en 5 grupos y desglose de `top_heavy_tools`

Sondear `firecrawl-mcp` con clave API revela por qué un "raspador web" creció hasta `52.954` tokens: el paquete agrupa **cinco verticales de producto distintas** dentro de un único catálogo `stdio`:

1. **Scrape, Crawl, Agent e Interact principales (`11` herramientas):** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Biblioteca semántica Alexandria y comentarios (`5` herramientas):** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **Monitores y trabajos programados (`12` herramientas):** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **Investigación biomédica y académica (`5` herramientas):** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **Verticales de búsqueda de dominio y enriquecimiento (`6` herramientas):** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

Como `39/39` herramientas adjuntan tanto `annotations` (`1.300` tok) como enormes definiciones `outputSchema` (`22.865` tok), herramientas con entradas diminutas dominan el top 5 más pesado:

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Reducción | Factor principal de peso en el esquema |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3.562` | `535` | `-85,0 %` | `14` props de entrada; **`outputSchema` = `2.525` tokens (`70,9 %` de la herramienta)** |
| 2 | `firecrawl_search` | `3.114` | `1.367` | `-56,1 %` | `15` props de entrada con `scrapeOptions`, `jsonOptions`, `screenshotOptions`, unión `sources`, enum `categories` anidados; `description` = `545` tok; `outputSchema` = `420` tok |
| 3 | `firecrawl_research_lookup_protein` | `2.987` | `164` | **`-94,5 %`** | Solo recibe **2** argumentos de entrada (`protein`, `organism`). **`outputSchema` = `2.246` tok** + `description` = `450` tok |
| 4 | `shopping_search` | `2.918` | `513` | `-82,4 %` | `13` props de entrada; **`outputSchema` = `1.980` tokens (`67,9 %` de la herramienta)** |
| 5 | `firecrawl_scrape` | `2.701` | `843` | `-68,8 %` | `23` props de entrada (enum `formats` de 11 valores, enum `actions[]` de 9 tipos, `screenshotOptions`, `pdfOptions`, `location`, `profile`, enum `proxy`); `outputSchema` = `1.350` tok |

Fíjate bien en `firecrawl_research_lookup_protein`: un agente que solo pretende extraer una página de documentación sigue pagando **`2.987` tokens en el Turno 1** únicamente para cargar un contrato de respuesta de búsqueda de proteínas (`2.246` tokens de `outputSchema`) que colapsa un `94,5 %` hasta `164` tokens en cuanto `minify_tool_schema()` descarta `outputSchema` y la prosa sobrante.

---

## Mecánica de costes en dos capas: por qué `anthropic/alwaysLoad` no salva a los clientes `stdio`

### Capa 1: punto ciego de `_meta["anthropic/alwaysLoad"]` y acumulación multiservidor
Dentro de `firecrawl-mcp`, exactamente cuatro herramientas (`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`) definen `_meta: {"anthropic/alwaysLoad": true}` para indicar a la capa gestionada de búsqueda de herramientas de Anthropic que difiera las otras 35 herramientas de verticales/monitores/biomedicina.

Sin embargo, **los clientes `stdio` estándar ignoran `_meta["anthropic/alwaysLoad"]`.** En Cursor, Codex CLI, Antigravity o hosts genéricos del SDK MCP, las `39` herramientas (`52.954` tokens) cargan de golpe en el Turno 1, empujando a Cursor contra su tope de 40 herramientas antes siquiera de añadir un servidor adicional. Si combinas `firecrawl` (`52.954` tok) con [GitHub MCP](../tools/github.md) (`158` herramientas / `48.589` tok) o con nuestra línea base de 5 servidores (`davinci-resolve` `37`/`39.780` + `libtv` `70`/`38.413` + `chrome-devtools` `33`/`9.165` + `editroom` `44`/`8.502` + `gbrain` `9`/`3.471` = **`193` herramientas = `99.331` tok/turno → `387` tok/turno plegado, `-99,6 %`**), el contexto sin plegar del Turno 1 supera inmediatamente los `100k–150k` tokens.

### Capa 2: Markdown de rastreo y multiplicación por `scrapeOptions` en `tools/call`
La explosión de costes en **Capa 2 (`tools/call`)** de Firecrawl golpea en cuanto no se acota el alcance de extracción:
- **Inflación de `formats` en `firecrawl_scrape`:** Pedir `rawHtml` o `html` junto a `markdown` y `links` multiplica el tamaño de respuesta por `3x–10x` con barras de navegación, SVG en línea y etiquetas `<script>`, todo repetido en cada turno siguiente.
- **`scrapeOptions` dentro de `firecrawl_search`:** El propio esquema de Firecrawl advierte que activar `scrapeOptions` en la búsqueda descarga y factura cuerpos completos de página para **cada** resultado SERP, metiendo 5–10 páginas web completas en el historial de chat por una sola consulta.
- **`firecrawl_crawl` sin límite:** Rastrear un árbol de documentación sin `limit` y `maxDiscoveryDepth` estrictos arrastra decenas de páginas Markdown a la ventana de contexto.

**Retención en servidor frente a barreras en cliente:** El `outputSchema` de `firecrawl_scrape` documenta la gestión en servidor mediante `inlineTokenBudget` (`delivery: "retained"` con un `workspaceId` cuando la carga supera el presupuesto en línea). Aun así, respuestas en línea de `10KB–50KB` pasan con frecuencia y se acumulan turno tras turno. Exige `onlyMainContent: true`, `formats: ["markdown"]`, omite `scrapeOptions` en el triaje inicial de `firecrawl_search` y combínalo con la barrera `16KB` de `hardfence` o con `Terse` al consultar verticales de búsqueda estructurada.

---

## Matriz comparativa de 6 soluciones para pilas de extracción web e investigación

| Solución | Objetivo principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos en `firecrawl-mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietario; API de Anthropic / Claude Code (`0` procesos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 en servidor (`tool_search_tool_bm25_20251119`) | **~85 %** de reducción inicial | Respeta `anthropic/alwaysLoad` dentro del ecosistema Claude, pero ofrece cero protección en Cursor/Codex CLI/Antigravity y 0 compresión de rastreo en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20k chars) | **70 %–97 %** de reducción inicial | Requiere binarios nativos compilados; `--shrinkfit` acota páginas >20k chars, pero carece de análisis forense sin conexión de facturación `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario único Go + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alto ahorro inicial BM25 (supera topes 40/128) | Buena protección TPA al mezclar raspadores web con MCP no confiables, aunque la configuración del daemon pesa más; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados con interruptores por herramienta y sobrescritura de metadatos | Depende de la granularidad de partición | Permite desactivar manualmente vía GUI las herramientas biomédicas/empleo/monitores, pero exige Docker/BD y no pliega esquemas activos por turno; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en cargas GitHub; **40 %–80 %+** en JSON verboso | **0 %** de reducción en Capa 1 (deja intacto el impuesto de `52.954` tok); destaca en listas JSON (`jobs_search`, `people_company_search`), ganancia mínima en Markdown |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT; stdlib pura de Python `>=3.11` (`0` deps externas, `0` imports de red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, límite `16KB` + `token-autopsy` | **`99,3 %`** en Firecrawl (`52.954 → 387`); **`99,6 %`** en pila de 5 servidores (`99.331 → 387`) | **Solo `stdio`** (sin Web UI, HTTP ni OAuth); exige Python `>=3.11`; el truncamiento duro a `16KB` recorta páginas largas raspadas salvo paginación/reintentos |

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Audita sin conexión si tu gasto de API proviene del esquema de `52.954` tokens de `firecrawl-mcp` o de salidas grandes de `firecrawl_scrape` / `firecrawl_search`:

```bash
# 1. Mide el impuesto de esquema de Firecrawl en Turno 1 sin conexión (0 llamadas de red de hardfence)
uvx hardfence mcp-audit

# 2. Atribuye 7 días de gasto histórico de sesión (impuesto de esquema vs. repetición de crawl)
uvx hardfence autopsy --days 7

# 3. Pliega las 39 herramientas de Firecrawl detrás del micronúcleo de 387 tokens (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guía de decisión
1. **Usando Firecrawl en Cursor, Codex CLI, Antigravity o pilas multiservidor:** Envuelve `firecrawl-mcp` con **`hardfence mcp-diet`** (`52.954 → 387` tokens/turno, **`-99,3 %`**) o **`mcp-compressor`**. Así eliminas de inmediato los `22.865` tokens de `outputSchema` del Turno 1 y mantienes `firecrawl` disponible junto a `playwright` (`25` herramientas, `6.049` tok), `chrome-devtools` (`33` herramientas, `9.165` tok) o `github` (`158` herramientas, `48.589` tok) sin alcanzar límites de herramientas.
2. **Consultas verticales intensivas en JSON (`jobs_search`, `shopping_search`, `people_company_search`):** Apila **Terse** debajo de tu plegador de Capa 1 para comprimir registros JSON repetitivos en un `40 %–80 %+` sin truncar a `16KB`.
3. **SPA interactivas con mucho JS que exigen clics DOM, estado de autenticación o depuración en vivo:** Usa [Playwright MCP](../tools/playwright.md) (`25` herramientas / `6.049` tok) o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` herramientas / `9.165` tok) en vez de las herramientas de raspado en la nube de Firecrawl.
4. **Equipos exclusivos en Claude Code:** Activa **Anthropic Tool Search (`defer_loading: true`)**, que se acopla de forma nativa con las anotaciones `anthropic/alwaysLoad` de Firecrawl.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `firecrawl-mcp` promedia 1.358 tokens por herramienta (`52.954` en total entre 39 herramientas), incluso más que `cua-driver`?
Firecrawl agrupa cinco verticales separadas (raspado/rastreo núcleo, biblioteca Alexandria, monitores/trabajos, investigación biomédica/académica y búsqueda de personas/empleos/compras) y adjunta definiciones `outputSchema` extensas a **todas las `39/39` herramientas** (`22.865` tokens = `43,2 %` del peso total) junto a `8.569` tokens de prosa `description`. En contraste, `CUA Driver MCP` incluye `outputSchema` en `34/63` herramientas (`1.002` tok/herramienta de media) y [GitHub MCP](../tools/github.md) promedia solo `308` tok/herramienta en `158` herramientas.

### 2. ¿Por qué `firecrawl_research_lookup_protein` cuesta 2.987 tokens si solo recibe dos argumentos (`protein` y `organism`)?
Su esquema de entrada es diminuto, pero su `outputSchema` por sí solo consume **`2.246` tokens** y su `description` ocupa **`450` tokens**. Como `minify_tool_schema()` descarta `outputSchema` y recorta docstrings, esa herramienta se encoge un **`94,5 %`** (`2.987 → 164` tokens), y plegarla tras `mcp-diet` la elimina por completo del Turno 1 (`387` tok/turno entre todas las 39 herramientas).

### 3. ¿Protegen los metadatos `anthropic/alwaysLoad` de Firecrawl a usuarios de Cursor, Codex CLI o Antigravity frente al impuesto de 52.954 tokens en Turno 1?
No. `_meta: {"anthropic/alwaysLoad": true}` (presente en `firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search` y `alexandria_library_read`) es una pista específica para clientes de Anthropic. Los clientes `stdio` MCP estándar fuera del entorno nativo Tool Search de Anthropic ignoran `_meta` e inyectan las `39` herramientas (`52.954` tokens) en el Turno 1.

### 4. ¿Cómo controlan `onlyMainContent`, omitir `scrapeOptions` en `firecrawl_search` y la barrera de 16KB de `hardfence mcp-diet` la inflación de rastreo en Capa 2?
Fijar `onlyMainContent: true` con `formats: ["markdown"]` elimina marcos HTML, barras de navegación y scripts antes de entrar en el historial; omitir `scrapeOptions` en llamadas iniciales de `firecrawl_search` evita descargar 5–10 páginas web completas en cada búsqueda; y la barrera determinista de `16KB` de `hardfence mcp-diet` detiene volcados descontrolados de `firecrawl_crawl` o páginas sin filtrar antes de que se acumulen en bola de nieve entre turnos.

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de tokens de Playwright MCP](../tools/playwright.md) (`25` herramientas = `6.049` tok/turno)
- [Benchmark de tokens de Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` herramientas = `9.165` tok/turno)
- [Benchmark de tokens de GitHub MCP](../tools/github.md) (`158` herramientas = `48.589` tok/turno)
