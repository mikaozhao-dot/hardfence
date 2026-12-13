**Idiomas:** [English](../../en/tools/sentry.md) | [简体中文](../../zh-CN/tools/sentry.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de coste de tokens de Sentry MCP: por qué 79 herramientas queman 90.743 tokens/turno (el 51,1 % es `outputSchema`)

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de manera imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites propios de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

Conectar Sentry a Claude Code, Cursor, Codex CLI o Antigravity permite que un agente extraiga stacktraces de producción, tramos de trazas, reglas de alerta e información de Seer AI directamente junto a tu repositorio. Sin embargo, una sonda local en vivo por `stdio` sobre [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) destapa uno de los mayores choques de tokens de todo el benchmark de 50 herramientas: **`79` herramientas queman `90.743` tokens en cada turno (`1.149` tokens/herramienta de media)**.

Eso significa que **un único servidor Sentry MCP consume casi tantos tokens como toda una estación de producción de cinco servidores** (`193` herramientas = `99.331` tok/turno entre `davinci-resolve`, `libtv`, `chrome-devtools`, `editroom` y `gbrain`), y supera a `comfy-mcp` (`39` herramientas ≈ `19.341` tok/turno) en **`4,69x`**. Más sorprendente aún: **más de la mitad de los `90.743` tokens de Sentry (`46.344` tokens, o `51,1 %`) proceden de definiciones de tipo de retorno `outputSchema`** adjuntas a 72 de sus 79 herramientas, incluida una sola herramienta, `get_issue_details`, cuyo `outputSchema` por sí solo pesa **`4.837` tokens**.

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** ``Sonda `stdio` local (`mcp_probe.probe_server`): `npx -y @sentry/mcp-server --access-token=sntrys_dummy` ``
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sobre JSON UTF-8 compacto (idéntica en las 50 herramientas de esta matriz)
- **Nota sobre límite de cliente:** Con `79` herramientas, `@sentry/mcp-server` supera de inmediato **el límite de `40` herramientas de Cursor (`1,98x`)** antes incluso de añadir ningún servidor Git, de archivos o de navegador.

| Métrica | Valor | Impacto de ingeniería |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **79** | Casi `2x` el techo de `40` herramientas de Cursor por sí solo |
| **Peso de esquema sin procesar (`raw_tokens`)** | **90.743** tok/turno | `292.632` bytes JSON compactos (`~45 %` de una ventana de 200k) en el Turno 1 |
| **Peso medio (`avg_tokens_per_tool`)** | **1.149** tok/herramienta | Más denso por herramienta que `davinci-resolve` (`1.075` tok/herramienta) |
| **Peso minificado (`minified_tokens`)** | **29.804** tok/turno | **-67,2 %** mediante `minify_tool_schema()` eliminando `outputSchema` y metadatos, aunque `29,8k` sigue siendo muy pesado |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-99,6 %** | `90.743 -> 387` tokens/turno |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `46.344` tok (`51,1 %`) corresponde a `outputSchema` en 72/79 herramientas |

Colocado junto a nuestra estación base de referencia de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 herramientas, 99.331 tok/turno → 387 plegado, `-99,6 %`**), Sentry (`90.743` tok) alcanza el **91,4 % de toda esa línea base de cinco servidores** en un único servidor.

---

## Por qué Sentry MCP quema 90.743 tokens/turno: explosión de `outputSchema` y volcados en Capa 2

### Capa 1: `outputSchema` (`51,1 %`) + entradas de reglas y monitores de profundidad 6

Descomponer los `90.743` tokens sin procesar de `@sentry/mcp-server` por clave JSON superior revela la causa raíz exacta:

- **`outputSchema`: `46.344` tokens (`51,1 %`)** en **72 de 79 herramientas**: espejos JSON Schema exhaustivos de objetos de respuesta de la API de Sentry (`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests`, etc.).
- **`inputSchema`: `34.148` tokens (`37,6 %`)** en `79` herramientas: impulsados por esquemas de profundidad 5 y profundidad 6 para reglas de alerta, monitores de métricas y búsqueda de trazas.
- **`description`: `5.648` tokens (`6,2 %`)** (`~71` tokens/herramienta).
- **`annotations`: `1.710` tokens (`1,9 %`)**, **`title`: `422` tokens**, **`name`: `408` tokens** y **`_meta`: `62` tokens** (en 2 herramientas).

Como `minify_tool_schema()` elimina `outputSchema`, `annotations`, `title`, `_meta` y metadatos `$schema` dejando intacto el `100 %` de los contratos `inputSchema`, la minificación recorta Sentry un **-67,2 %** (`90.743 -> 29.804` tokens). Aun así, **`29.804` tokens en `79` herramientas siguen consumiendo ~15 % de una ventana de 200k en cada turno** y siguen rompiendo el techo de 40 herramientas de Cursor. Solo el plegado perezoso BM25 (`hardfence mcp-diet` → `387` tokens/turno, `-99,6 %`) colapsa a la vez el peso de `outputSchema` y el catálogo `inputSchema` de `29,8k`.

#### Las 5+ herramientas más pesadas en `@sentry/mcp-server`

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Factor estructural de sobrecarga |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5.295** | **308** | **Solo `outputSchema` ocupa `4.837` tokens (`91,3 %`, `16.322` chars)** cubriendo 11 objetos de retorno anidados (`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`), mientras `inputSchema` mide solo `321` tokens |
| 2 | `get_alert_rule` | **2.966** | **279** | `outputSchema` = `2.513` tokens frente a `inputSchema` = `333` tokens |
| 3 | `get_issue_activity` | **2.304** | **257** | `outputSchema` = `1.957` tokens frente a `inputSchema` = `258` tokens |
| 4 | `get_agent_conversation_details` | **2.209** | **332** | `outputSchema` = `1.705` tokens frente a `inputSchema` = `345` tokens |
| 5 | `update_alert_rule` | **2.207** | **1.033** | **Doble sobrecarga**: `inputSchema` de profundidad 6 (`1.241` tok: `triggers`, `actionFilters`, `addProjectSlugs`, etc.) **más** `outputSchema` (`786` tok) |

Justo detrás del top cinco aparecen otras cinco herramientas en torno a `~2.000` tokens: `get_replay_details` (`2.084` sin procesar / `451` minificado), `search_traces` (`2.058` / `694`, profundidad 5), `create_alert_rule` (`2.003` / `809`, profundidad 6), `update_metric_monitor` (`1.977` / `954`, profundidad 6) y `create_metric_monitor` (`1.956` / `923`, profundidad 6). En un ciclo normal de corrección de errores, esperar 6 minutos para reproducir un fallo en local o reejecutar pruebas hace caducar el TTL de 5 minutos del Prompt Cache, volviendo a cobrar `90.743` tokens en el siguiente prompt salvo que la Capa 1 esté plegada.

### Capa 2: volcados JSON de stacktraces, breadcrumbs, trazas y replays

Sentry resulta igual de letal en **Capa 2 (respuestas `tools/call`)**. Inspeccionar un error real de producción mediante `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details` o `get_profile_details` devuelve marcos de pila profundamente anidados, líneas de contexto fuente, cabeceras de petición, breadcrumbs y árboles de spans/Seer. Una vez añadidos a la transcripción, esos volcados JSON de varios kilobytes se repiten en cada turno de edición hasta la compactación.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP para Sentry MCP

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Atado a API Anthropic y Claude Code (no ayuda al límite 40 de Cursor ni a Codex CLI); sin compresión de stacktraces en Capa 2 |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` (>20.000 chars) | **70 %–97 %** de reducción inicial | Dependencias nativas Rust/PyO3/napi-rs; sin autopsia sin conexión de sesiones ni análisis forense de colapsos de caché |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción BM25 (supera tope de 40 herramientas) | Daemon persistente + flujo de cuarentena añaden peso operativo; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces con interruptores por herramienta (p. ej. ocultar CRUD de monitores/alertas) | Depende de interruptores/particiones manuales | Exige Docker/Node.js + BD; sin plegado BM25 automático por turno dentro de un Workspace activo; retrasos de mantenimiento |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`, verificada ida y vuelta) + deltas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | **No pliega esquemas de Capa 1**: los `90.743` tokens de Sentry (`46.344` en `outputSchema`) siguen cargando al inicio salvo apilamiento bajo un plegador de Capa 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) vía BM25 `<0.2ms` + `minify_tool_schema()` + límite `16KB` + `token-autopsy` | **99,6 %** en Sentry (`90.743 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (no puede proxificar el punto final remoto HTTP/OAuth `mcp.sentry.dev/mcp`); exige **Python >=3.11**; **truncamiento duro a `16KB` (`16.384 B`)** en lugar de codificación JSON sin pérdida |

### Sentry remoto HTTP/OAuth (`mcp.sentry.dev`) frente a `stdio` local (`@sentry/mcp-server`)

Sentry ofrece tanto un servidor local `stdio` (`npx -y @sentry/mcp-server --access-token=...`) como un servidor MCP remoto alojado HTTP/OAuth (`https://mcp.sentry.dev/mcp`). Dado que `hardfence mcp-diet` es **actualmente solo `stdio`** y no gestiona flujos Streamable HTTP ni OAuth, los equipos que utilicen el punto final remoto alojado de Sentry deben emplear **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** o **Anthropic `defer_loading`** (si usan solo Claude). Quienes ejecuten `@sentry/mcp-server` en local por `stdio` obtienen `-99,6 %` de compresión en Capa 1 (`90.743 -> 387` tokens/turno) y truncamiento automático a `16KB` de volcados masivos de stacktrace/breadcrumbs con `hardfence mcp-diet` sin dependencias externas, pudiendo apilar **Terse** debajo si desean compresión sin pérdida de matrices JSON repetitivas de trazas/eventos entre `16KB` y `50KB`.

---

## Autoauditoría CLI de 60 segundos y matriz de decisión

Audita si la inflación de `outputSchema` de Sentry o los volcados de stacktrace en Capa 2 impulsan tu consumo de tokens:

```bash
# 1. Mide los esquemas stdio MCP activos sin conexión (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Atribuye los últimos 7 días de gasto (prefijo de esquema vs. repetición de trazas/stacktraces)
uvx hardfence autopsy --days 7
```

**Guía práctica de decisión para Sentry:**
1. **¿Usas `stdio` local (`npx -y @sentry/mcp-server`) en Cursor / Claude Code / Codex / Antigravity?** Envuélvelo en **`hardfence mcp-diet`** (`90.743 -> 387` tok/turno, `-99,6 %`) para eliminar los `46.344` tokens de `outputSchema`, superar el tope de `40` herramientas de Cursor y acotar volcados de trazas a `16KB`.
2. **¿Usas el MCP remoto alojado HTTP/OAuth de Sentry (`mcp.sentry.dev`)?** Despliega **Atlassian Labs `mcp-compressor`** o **`mcpproxy-go`** (o Anthropic `defer_loading: true` en Claude Code).
3. **¿Investigas trazas largas multitramo o listas de eventos donde el truncamiento a `16KB` corta marcos necesarios?** Apila **`Terse`** detrás de tu proxy de Capa 1, o usa `mcp-compressor --shrinkfit` para respuestas recuperables >20.000 chars.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `@sentry/mcp-server` consume 90.743 tokens con solo 79 herramientas (`1.149` de media/herramienta, casi igualando a toda una estación de 5 servidores)?
En nuestra sonda `stdio` en vivo, **`46.344` tokens (`51,1 %`) de la huella de `90.743` tokens de Sentry proceden de definiciones `outputSchema`** presentes en `72` de las `79` herramientas. Por ejemplo, `get_issue_details` por sí sola pesa **`5.295` tokens sin procesar**, de los cuales **`4.837` tokens (`91,3 %`) son su `outputSchema`** que describe 11 objetos de retorno anidados (`issue`, `event`, `seer`, `replays`, `suspectCommit`, etc.), frente a solo `321` tokens de `inputSchema`.

### 2. ¿Por qué `minify_tool_schema()` recorta Sentry de `90.743` a `29.804` tokens (`-67,2 %`), y por qué `29.804` sigue siendo demasiado alto?
`minify_tool_schema()` elimina `outputSchema`, `annotations` (`1.710` tok), `title` (`422` tok), `_meta` y metadatos redundantes preservando el `100 %` de `inputSchema`. Eso quita `60.939` tokens de inmediato, pero `29.804` tokens de parámetros `inputSchema` de profundidad 5–6 en `79` herramientas (`update_alert_rule` `1.033` tok minificados, `update_metric_monitor` `954` tok minificados) siguen quemando ~15 % de una ventana de 200k por turno y rompiendo el techo de 40 herramientas de Cursor. Plegarlo en `mcp_discover` + `mcp_invoke` (`387` tokens, `-99,6 %`) elimina ambas capas de sobrecarga en el Turno 1.

### 3. ¿Cómo evitar que stacktraces, breadcrumbs, trazas y replays de Sentry disparen el contexto en Capa 2?
Primero, evita llamadas sin acotar a `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details` y `get_replay_details` sin filtros ni límites estrictos. Segundo, envuelve el Sentry `stdio` detrás de **`hardfence mcp-diet`** (techo duro de `16KB` / `16.384 B` con pistas de paginación), **`mcp-compressor --shrinkfit`** (truncamiento recuperable >20k chars), o apila **`Terse`** para comprimir sin pérdida matrices JSON repetitivas de spans/marcos en un `40 %–80 %+`.

### 4. ¿Cuándo debe un equipo elegir `mcp-compressor` / `mcpproxy-go` frente a `hardfence mcp-diet` para Sentry MCP?
Elige **`hardfence mcp-diet`** cuando ejecutes `@sentry/mcp-server` en local por `stdio` con Python `>=3.11` y quieras cero dependencias externas, plegado fijo a `387` tokens (`-99,6 %`) y diagnóstico de facturación sin conexión `token-autopsy`. Elige **`mcp-compressor`** o **`mcpproxy-go`** cuando te conectes al punto final remoto alojado HTTP/OAuth de Sentry (`mcp.sentry.dev`), ya que `hardfence` es exclusivamente `stdio` hoy.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [GitHub MCP (`48.589` tok)](../tools/github.md) · [Cloudflare MCP (`55.112` tok)](../tools/cloudflare.md) · [Linear MCP (`77.477` tok)](../tools/linear.md)
