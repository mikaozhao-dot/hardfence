[English](../../en/tools/cloudflare.md) | [简体中文](../../zh-CN/tools/cloudflare.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de Cloudflare MCP (`cloudflare/mcp-server-cloudflare`): 172 herramientas, sobrecarga estructural y evolución a Code Mode

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor del proyecto de código abierto [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licencia MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación se evalúan con imparcialidad, indicando sus fortalezas reales, compromisos y enlaces de GitHub. Actualmente `hardfence` es estrictamente solo `stdio` (sin Web GUI, sin Streamable HTTP remoto ni proxy OAuth), exige Python `>=3.11` y aplica un tope estricto de truncamiento de `16KB` (`16.384` B) en lugar de serialización JSON sin pérdida. Todas las huellas de esquema pueden auditarse sin conexión mediante `uvx hardfence mcp-audit`.

> **Fuente de datos — Extracción de esquema de repositorio público (`public_repo_extracted`)**: Dado que los workers MCP en vivo de Cloudflare requieren tokens de cuenta y sesiones OAuth remotas, todas las métricas de este benchmark se extrajeron directamente del repositorio oficial [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) en el commit `a21972e219289337731a066befb5c66886b9ce7b` (`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`) y se calcularon con el estimador determinista de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo y ficha del benchmark

Agregando todos los workers de dominio en [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare), el conjunto completo de Cloudflare expone **172 herramientas** que cubren Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL y URL Scanner.

Ese **catálogo de 172 herramientas consume `55.112` tokens brutos por turno** (un promedio de **`320` tokens por herramienta**), superando tanto **el límite de 40 herramientas de Cursor (4,3×)** como **el tope de 128 herramientas de OpenAI/VS Code (1,34×)**. De forma reveladora, la sobrecarga de Cloudflare **no** nace principalmente de docstrings largos: `get_http_data` tiene una descripción de apenas **29 chars** y aun así consume **`1.496` tokens brutos** debido a sus arrays profundamente anidados, **`584` elementos enum** en el catálogo (hasta `47` entradas en un solo enum) y metadatos Zod duplicados.

| Métrica | Valor | Notas |
|---|---:|---|
| **Fuente de datos** | `Extracción de esquema de repositorio público` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **Herramientas expuestas (`tools/list`)** | `172` | Agregadas entre todas las apps worker de dominio + compartidas |
| **Peso bruto inicial del esquema** | `55.112` tok/turno | Rompe límites de 40 (Cursor) y 128 (OpenAI / VS Code) |
| **Promedio por herramienta** | `320` tok | Impulsado por arrays anidados, 584 enum y descripciones raíz duplicadas |
| **Esquema tras `minify_tool_schema()`** | `30.560` tok | `-44,5 %`, pero conserva 172 herramientas y >30k tok/turno |
| **Tokens plegados (`hardfence mcp-diet`)** | `387` tok/turno | Micronúcleo fijo `mcp_discover` + `mcp_invoke` (**`-99,3 %`**) |
| **Etiquetas de sobrecarga detectadas** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Incluso descripciones de 29 chars rondan los 1.500 tokens |

Como referencia en estación de trabajo, nuestro banco local de 5 servidores (`davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502`, `gbrain` `9`/`3.471`) sumó **`193` herramientas = `99.331` tokens/turno** antes de plegarse a **`387` tokens/turno (`-99,6 %`)**. La suite completa de `cloudflare/mcp-server-cloudflare` por sí sola cuesta más de la mitad de esa pila de 5 servidores —y el propio Cloudflare reconoció este muro de escala lanzando un nuevo servidor [`cloudflare/mcp`](https://github.com/cloudflare/mcp) que condensa el acceso API en una **fachada Code Mode de 2 herramientas**.

---

## Arquitectura, contexto de Code Mode y desglose `top_heavy_tools`

Las cinco herramientas más pesadas en `cloudflare/mcp-server-cloudflare` muestran por qué las descripciones breves ya no garantizan esquemas ligeros:

| Herramienta | Tokens brutos | Tokens minificados | Delta | Longitud descripción | Mecanismo principal de sobrecarga |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1.997` | `745` | `-62,7 %` | `1.597` chars | Ejemplos JSON estilo ClickHouse + esquema profundo `query` |
| `get_bots_data` | `1.506` | `694` | `-53,9 %` | `148` chars | 13 arrays anidados de filtro (`bot*`, `asn`, `dimension`) + enums grandes |
| `get_http_data` | `1.496` | `558` | `-62,7 %` | **`29` chars** | Árbol profundo de arrays/objetos + listas enum en 9 propiedades |
| `get_netflows_data` | `1.477` | `503` | `-65,9 %` | `151` chars | 11 parámetros Radar anidados (`product`, `normalization`, `dimension`, etc.) |
| `observability_keys` | `1.385` | `486` | `-64,9 %` | `344` chars | Objeto anidado `keysQuery` + definiciones enum de filtro y claves |

Inspeccionar los esquemas TypeScript/Zod extraídos revela cuatro impulsores concretos de sobrecarga:

1. **Sobrecarga estructural sin prosa verbosa**: `get_http_data` demuestra que resumir la descripción no ahorra tokens cuando el árbol de parámetros es profundo. Con apenas `29` chars de descripción, sus 9 propiedades de arrays y enums (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`) inflan la definición a `1.496` tokens brutos (`558` minificados). En todo el catálogo los enums aportan **`584` elementos enum** (con un máximo de **`47`** valores en un único enum), y los endpoints de Radar copian repetidamente las mismas descripciones posicionales entre 17 y 34 herramientas.
2. **46 cadenas raíz `inputSchema.description` duplicadas**: En **46 de 172 herramientas** (como `auditlogs_by_account_id`, `search` y `ai_search`), el campo raíz `inputSchema.description` duplica literalmente la descripción de la última propiedad (por ejemplo, `"Pagination cursor for fetching the next set of results."` o `"Query to search for. Can be a URL, a title, or a snippet."`), pagando doble por el mismo texto dentro del mismo JSON.
3. **Topes estrictos de herramientas y límites de la minificación**: `minify_tool_schema()` recorta `55.112 -> 30.560` tokens (`-44,5 %`), pero mantiene **172 herramientas** en `tools/list` y **>30.500 tokens/turno** en cada turno 1. Ni Cursor (`40` herramientas) ni OpenAI/VS Code (`128` herramientas) pueden registrar el conjunto completo sin un proxy de descubrimiento, división por worker o el nuevo servidor Code Mode de 2 herramientas.
4. **Por qué `cloudflare/mcp` pasó a Code Mode de 2 herramientas**: La arquitectura más reciente `cloudflare/mcp` converge exactamente en el mismo principio que el plegado de Capa 1: exponer una superficie mínima fija (`search` + `execute` en Code Mode, análogo a `mcp_discover` + `mcp_invoke` con `387` tokens/turno) en lugar de volcar 172 esquemas de endpoints en cada prefijo.

---

## Mecánica de costes en dos capas: enums de Radar frente a cargas HAR y HTML

### Capa 1: Dispersión multi-worker y multiplicadores por fallo de caché
Los equipos suelen emparejar workers de Cloudflare con [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md) o [Docker MCP](../tools/docker.md). Incluso montando solo un subconjunto de `cloudflare/mcp-server-cloudflare` (Workers + Browser Rendering + Radar + Audit Logs), se superan rápido las 40 herramientas y 15k–30k tokens. Cualquier pausa de 5 minutos esperando una compilación de Workers, propagación DNS o rastreo de Browser Rendering caduca la caché de prompts y vuelve a cobrar todo el bloque inicial.

### Capa 2: Avalancha de respuestas `tools/call` (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
Cuando un agente llama a herramientas de observabilidad o navegador, la Capa 2 hace estallar el contexto mucho más rápido que la Capa 1:
- **Browser Rendering y URL Scanner**: `get_url_html_content`, `get_url_markdown`, `get_url_snapshot` y `get_url_scan_har` pueden volcar árboles DOM completos, recursos base64 o trazas completas HTTP Archive (HAR), superando con facilidad decenas o cientos de kilobytes en una sola llamada.
- **Audit Logs y Worker Logs**: `auditlogs_by_account_id` acepta `limit` de hasta **`1000`** registros por llamada, mientras `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs` y `get_post` devuelven grandes arrays JSON de logs, scripts empaquetados o cargas HTML enteras que se reinyectan cada turno hasta la compactación.

---

## Matriz comparativa de 6 soluciones para flujos Cloudflare MCP

| Solución | Capa principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos para equipos Cloudflare |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietaria; API de Anthropic / Claude Code (`0` procesos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Acoplado a Claude API / Claude Code; no arregla topes de 40 en Cursor ni 128 en OpenAI; sin compresión de Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20k chars) | **70 %–97 %** inicial | Requiere binario nativo Rust/PyO3/napi-rs; sin autopsia de sesiones sin conexión ni análisis de fallos de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario compilado Go + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alta reducción BM25 (supera topes 40/128 limpiamente) | Daemon + flujo de cuarentena añaden peso operativo; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker Compose + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados + interruptores y reemplazos de metadatos | Depende de la división manual de workers | Requiere Docker/BD; **sin plegado BM25 por turno** dentro de un espacio Cloudflare; el repositorio oficial señala retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; proxy transparente Python (`terse-mcp==0.52.2`) | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en API GitHub; **40 %–80 %+** en JSON verboso | **0 %** de reducción en Capa 1 (mantiene las 172 herramientas y 55.112 tok); debe apilarse tras un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + Límite `16KB` + Auditoría | MIT; stdlib pura Python `>=3.11` (`0` deps externas, `0` red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, truncamiento `16KB` + `token-autopsy` | **`99,3 %`** en Cloudflare (`55.112 -> 387`); **`99,6 %`** en banco de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (no puede envolver directamente workers OAuth/Streamable HTTP remotos); Python `>=3.11`; truncamiento estricto a `16KB` |

### Nota crítica sobre transporte: OAuth remoto de Cloudflare frente a `stdio` local
Muchas aplicaciones MCP de Cloudflare se ejecutan como **workers remotos Streamable HTTP / SSE con OAuth** (`mcp-remote` o URLs remotas directas). Esa distinción determina qué optimizador sirve:
- **Limitación de `hardfence` (`stdio`-only)**: Como `hardfence` solo admite servidores locales `stdio` (entradas `"command"` en `.mcp.json`), funciona sin problemas con procesos locales o puentes `mcp-remote`, **pero no puede terminar de forma nativa Streamable HTTP remoto ni gestionar flujos OAuth**.
- **Dónde ganan `mcp-compressor` y `mcpproxy-go`**: Ambos soportan **`streamable-http` y `sse`** de forma nativa (`mcp-compressor` también gestiona OAuth directamente), lo que los hace adecuados para endpoints alojados de Cloudflare, mientras `--shrinkfit` (>20k chars) o `Terse` ayudan a contener salidas extensas HAR o de logs.

---

## Autoevaluación CLI en 60 segundos y matriz de decisión

Comprueba sin conexión tu `.mcp.json` local o configuración de Cursor/Claude en 60 segundos:

```bash
# 1. Medir los tokens de esquema del turno 1 en cada servidor MCP stdio configurado
uvx hardfence mcp-audit

# 2. Revisar sesiones históricas en busca de fallos de caché frente a volcados grandes de respuesta
uvx hardfence autopsy --days 7

# 3. Plegar catálogos stdio locales tras un micronúcleo fijo de 387 tokens (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matriz de decisión para equipos Cloudflare
1. **Conectas directamente al nuevo servidor Code Mode `cloudflare/mcp`**: Ya dispones de una fachada de 2 herramientas; céntrate en acotar consultas y mantener limitadas las salidas de Capa 2.
2. **Conectas a workers remotos Streamable HTTP / OAuth (`cloudflare/mcp-server-cloudflare`)**: Usa **Atlassian `mcp-compressor`** (HTTP + OAuth + `--shrinkfit`) o **`mcpproxy-go`** (HTTP/SSE + cuarentena TPA + superación de topes 40/128).
3. **Operas pilas locales `stdio` de Cloudflare + Docker + AWS en Cursor / Claude / Codex**: Usa **`hardfence mcp-diet`** (`55.112 -> 387` tok/turno, `-99,3 %`) más `token-autopsy` para detectar roturas de caché y cargas enormes de `get_url_*` o `auditlogs`.
4. **Consultas grandes JSON tabulares de observabilidad/auditoría (`query_worker_observability`, `auditlogs_by_account_id`)**: Apila **Terse** debajo del plegador de Capa 1 para compresión sin pérdida del 40 %–80 %+.
5. **Usas exclusivamente Claude Code**: Habilita **Anthropic Tool Search (`defer_loading: true`)** sin procesos adicionales.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Cómo puede `get_http_data` costar 1.496 tokens si su descripción tiene solo 29 chars?
Porque el coste de tokens en `cloudflare/mcp-server-cloudflare` procede de **la estructura del esquema, no de la prosa**. `get_http_data` define 9 parámetros profundamente anidados de arrays y enums (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`), aportando al total de `584` elementos enum del catálogo (hasta `47` valores por enum) y alcanzando `1.496` tokens brutos (`558` minificados).

### 2. ¿Por qué `minify_tool_schema()` solo redujo un 44,5 % (`55.112 -> 30.560`) en Cloudflare?
La minificación elimina descripciones verbosas (como la guía de `1.597` chars de `query_worker_observability`) y limpia los `46` campos raíz duplicados `inputSchema.description`, pero conserva las estructuras anidadas de parámetros, los valores enum y las **172 entradas de herramientas**, dejando >30k tokens/turno y rompiendo igualmente los topes de `40` en Cursor y `128` en OpenAI.

### 3. ¿Puede `hardfence` hacer de proxy para workers MCP remotos con OAuth de Cloudflare?
No directamente sobre HTTP/OAuth: `hardfence mcp-diet` es estrictamente solo **`stdio`** hoy. Si te conectas a workers alojados de Cloudflare mediante Streamable HTTP/SSE con OAuth (sin envolverlos en un puente local `stdio` como `mcp-remote`), elige **`mcp-compressor`** o **`mcpproxy-go`**.

### 4. ¿Qué herramientas de Cloudflare MCP disparan más rápido el contexto en Capa 2?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id` (hasta `limit: 1000`), `query_worker_observability`, `workers_get_worker_code` y `workers_builds_get_build_logs`. Mantén `limit` ajustado, prioriza Markdown frente a HTML/HAR completo cuando sea posible y aplica `--shrinkfit`, `Terse` o el límite de respuesta de `16KB` de `mcp-diet`.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Benchmark de Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Benchmark de Docker MCP (`ckreiling/mcp-server-docker`)](../tools/docker.md)
