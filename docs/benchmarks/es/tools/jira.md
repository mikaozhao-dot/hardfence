**Idiomas:** [English](../../en/tools/jira.md) | [简体中文](../../zh-CN/tools/jira.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de coste de tokens de Jira MCP: 63 herramientas, 22.490 tokens/turno y sobrecarga de metadatos en FastMCP

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de manera imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites propios de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

Jira ocupa el centro de la planificación empresarial de sprints, seguimiento de incidentes y cumplimiento de lanzamientos, convirtiendo a `sooperset/mcp-atlassian` en uno de los servidores MCP más instalados en equipos de ingeniería. Sin embargo, sondear `mcp-atlassian` únicamente con credenciales de Jira revela un impuesto silencioso en el Turno 1: **63 herramientas que consumen 22.490 tokens de entrada en cada turno** antes de ejecutar una sola consulta JQL. Eso supera de inmediato el límite de `40` herramientas de Cursor y, si además proporcionas credenciales de Confluence al mismo servidor, monta `35` herramientas adicionales `confluence_*` (`13.784` tokens más, empujando el binario único más allá de `36.200` tokens/turno).

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** Sonda `stdio` local (`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Nota sobre variantes del servidor:** Se midió `sooperset/mcp-atlassian` con credenciales **solo de Jira** (`63` herramientas `jira_*`). Activar credenciales de Confluence en el mismo proceso `mcp-atlassian` añade `35` herramientas `confluence_*` (`13.784` tokens sin procesar). Por su parte, el servidor remoto oficial Rovo MCP de Atlassian corre sobre Streamable HTTP remoto con OAuth en lugar de `stdio` local.

| Métrica | Valor | Notas |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **63** | Supera el tope de 40 herramientas de Cursor (`1,58x`), aunque queda bajo el tope de 128 de OpenAI/VS Code |
| **Peso de esquema sin procesar (`raw_tokens`)** | **22.490** tok/turno | `112.762` bytes JSON UTF-8 sin procesar en el Turno 1 |
| **Peso medio (`avg_tokens_per_tool`)** | **357** tok/herramienta | Inflado por metadatos envolventes de FastMCP y docstrings multipárrafo |
| **Peso minificado (`minified_tokens`)** | **11.249** tok/turno | `-50,0 %` vía `minify_tool_schema()`, dejando aún 63 herramientas expuestas |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-98,3 %** | `22.490 -> 387` tokens/turno |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | `>4.500` tokens de metadatos FastMCP + `3.004` tokens de descripciones |

Frente a nuestra estación base de referencia de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 herramientas, 99.331 tok/turno -> 387 plegado, -99,6 %**), `mcp-atlassian` solo con Jira ya supera a todo un servidor local de nodos `comfy-mcp` (`39` herramientas ≈ `19.341` tok/turno) antes siquiera de activar las herramientas de Confluence.

---

## Por qué Jira MCP quema 22.490 tokens/turno: desglose de costes en dos capas

### Capa 1: plantilla FastMCP, docstrings RST y 16 grupos de herramientas

A diferencia de `linear` —cuya inflamación proviene abrumadoramente de `outputSchema`—, `sooperset/mcp-atlassian` reparte sus `22.490` tokens de peso de esquema entre tres mecanismos distintos:

1. **Metadatos del framework FastMCP (`>4.500` tokens en 63 herramientas):** Como `mcp-atlassian` está construido con FastMCP, casi todas las herramientas envían bloques repetitivos del framework:
   - `outputSchema` con `x-fastmcp-wrap-result: true` en **`61/63` herramientas (`2.196` tokens)**
   - `_meta.fastmcp.tags` en **`63/63` herramientas (`1.295` tokens)**
   - `annotations` (`readOnlyHint`, `destructiveHint`, etc.) en **`63/63` herramientas (`1.006` tokens)**
   - cadenas `title` en **`63/63` herramientas**
2. **Docstrings verbosos y manuales de sintaxis en línea (`3.004` tokens de descripción):** Los docstrings funcionan como miniguías de usuario de Jira. `jira_update_proforma_form_answers` incrusta un docstring reStructuredText/Markdown de `1.854` chars que incluye un ejemplo de carga Python y un bloque `⚠️ KNOWN LIMITATION - DATETIME fields`, costando `829` tokens sin procesar (`167` minificado, una caída del `80 %` solo al podar prosa). `jira_update_issue` (`4.286` bytes) incorpora ejemplos en línea de wiki-markup (`{expand:Title}...{expand}`), `customfield_10014` e instrucciones de `attachments_base64` en 12 parámetros.
3. **16 superficies administrativas `toolset:jira_*`:** El catálogo cubre `jira_issues` (`10` herramientas), `jira_projects` (`10`), `jira_agile` (`8`), `jira_service_desk` (`6`), `jira_links` (`5`), `jira_forms` (`3`), `jira_watchers` (`3`), `jira_versions`, `jira_changelogs` y `jira_dev_info`. Incluso si un agente solo lee y transiciona tickets de sprint, cada turno carga escritores de formularios ProForma y esquemas de colas de Jira Service Desk.

#### Las 5 herramientas más pesadas en `sooperset/mcp-atlassian` (solo Jira)

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Factor principal de coste |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1.210** | **497** | Esquema de `4.286` bytes con 12 parámetros (`fields`, `additional_fields`, `attachments`, prosa wiki `{expand}`) + envoltorio FastMCP |
| 2 | `jira_get_issue` | **1.030** | **482** | Docstring de `501` chars + 10 parámetros (`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | Docstring RST/Markdown de `1.854` chars con fragmento Python en línea y advertencia de limitación de fechas (`-79,9 %` minificado) |
| 4 | `jira_search` | **674** | **354** | Ejemplos de sintaxis JQL, opciones `fields`/`expand`/`projects_filter` y `outputSchema`/`_meta` de FastMCP |
| 5 | `jira_create_issue` | **646** | **312** | Esquema multicampo de creación de incidencias, guía de campos personalizados y metadatos FastMCP |

Los flujos con esperas frecuentes (ejecutar una compilación, comprobar estado de CI o esperar más de 5 minutos una revisión de PR) hacen caducar los TTL de prompt-cache de Anthropic/OpenAI, convirtiendo `22.490` tokens en cargos repetidos de escritura en caché, mientras los usuarios de Cursor chocan de inmediato con el muro de `40` herramientas.

### Capa 2: inflación de cargas `tools/call` en JQL, ADF y `*all`

La Capa 2 golpea en cuanto el agente llama a `jira_search` o `jira_get_issue`. Pasar `fields="*all"` (u omitir filtros `fields`) devuelve extensos documentos JSON de Jira rellenos de árboles Atlassian Document Format (ADF), HTML renderizado, objetos completos de avatar/zona horaria, matrices de transiciones de flujo, temporizadores SLA y decenas de claves `customfield_*`. Invocar `jira_batch_get_changelogs` o extraer páginas de búsqueda JQL sin filtrar inyecta `10.000–50.000+` tokens de JSON repetitivo que se reproduce en cada turno posterior.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP

Conviene señalar aquí una ironía importante del ecosistema: la propia **Atlassian Labs** creó `mcp-compressor` específicamente para resolver conjuntos masivos de herramientas de Atlassian como Jira y Confluence. Así se comparan las seis soluciones reales:

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code en servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Atado a API Anthropic y Claude Code (sin Cursor, Codex CLI ni Antigravity); sin compresión de respuestas en Capa 2 |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20.000 chars) | **70 %–97 %** de reducción inicial | Dependencias nativas Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación ni análisis forense de colapsos de caché |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción inicial BM25 (supera tope 40 de Cursor) | Ciclo de daemon + aprobaciones de cuarentena añaden peso de configuración; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Aísla servidores en Namespaces/Workspaces con interruptores por herramienta y sobrescritura de metadatos | Depende de partición/interruptores manuales | Exige Docker/Node.js + BD; sin plegado BM25 por turno dentro de un Workspace activo; README señala retrasos de mantenimiento |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`, verificada ida y vuelta) + deltas entre llamadas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | **No pliega esquemas de Capa 1** (las 63 herramientas de Jira / `22.490` tok siguen al inicio salvo apilamiento con plegador de Capa 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) vía Okapi BM25 `<0.2ms` + `minify_tool_schema()` + límite `16KB` + `token-autopsy` | **98,3 %** en Jira (`22.490 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (no puede proxificar el punto final remoto HTTP/OAuth Rovo de Atlassian); exige **Python >=3.11**; **truncamiento duro a `16KB`** en lugar de serialización sin pérdida estilo Terse |

### Nota honesta sobre transporte: `mcp-atlassian` local frente a Atlassian Rovo MCP remoto

- Si ejecutas **`sooperset/mcp-atlassian` en local por `stdio`** (`uvx mcp-atlassian`), **`hardfence mcp-diet`** pliega las 63 herramientas (o 98 herramientas con Confluence activado) a `387` tokens/turno (`-98,3 %` en solo Jira) sin dependencias externas, y acota volcados descontrolados de JQL en `16KB`.
- Si tu organización estandariza sobre el **Rovo MCP remoto oficial de Atlassian (`Streamable HTTP` + `OAuth`)**, **`hardfence` no puede situarse delante hoy** porque `mcp-diet` es estrictamente `stdio`. En esa configuración, **Atlassian Labs `mcp-compressor`** (HTTP/OAuth nativo + `--shrinkfit`) o **`mcpproxy-go`** es la herramienta adecuada.

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Ejecuta una auditoría local sin red para medir tu huella exacta de `mcp-atlassian` (sobre todo si también cargas credenciales de Confluence o Bitbucket):

```bash
# 1. Mide los esquemas stdio MCP locales activos sin conexión
uvx hardfence mcp-audit

# 2. Inspecciona 7 días de registros para distinguir fallos de caché frente a respuestas JQL gigantes
uvx hardfence autopsy --days 7
```

**Lista práctica de mitigación para Jira:**
1. **Acota la Capa 1:** Configura `--enabled-tools` / `ENABLED_TOOLS` en `mcp-atlassian` si nunca tocas Service Desk o formularios ProForma, o envuelve el servidor completo en **`hardfence mcp-diet`**, **`mcp-compressor`** o **`mcpproxy-go`** para que Cursor vea `2–5` herramientas en vez de `63`.
2. **Acota la Capa 2 en prompts y llamadas:** Instruye al agente a pasar `fields` explícitos (p. ej. `summary,status,assignee,priority`) en lugar de `*all` en `jira_search` y `jira_get_issue`, y apila **Terse** si extraes tableros completos de sprint sin pérdida.
3. **Rovo remoto HTTP/OAuth:** Usa **`Atlassian Labs mcp-compressor`** (con `--shrinkfit` activado) o **`defer_loading: true`** (solo Claude).

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `sooperset/mcp-atlassian` consume 22.490 tokens cuando Jira solo necesita unas pocas operaciones de incidencias?
Nuestra sonda local midió `63` herramientas `jira_*` distribuidas en 16 grupos `toolset:jira_*` (sprints Agile, colas de Service Desk, formularios ProForma, observadores, versiones y registros de cambios). Más de `4.500` tokens proceden puramente de metadatos envolventes de FastMCP (`outputSchema` con `x-fastmcp-wrap-result`, `_meta.fastmcp.tags`, `annotations` y `title` en casi todas las herramientas), junto a `3.004` tokens de docstrings multipárrafo como la guía RST de `1.854` chars de `jira_update_proforma_form_answers`.

### 2. ¿Cuánto más grande se vuelve `mcp-atlassian` si también se activa Confluence?
La cifra de `22.490` tokens (`63` herramientas) refleja credenciales solo de Jira. Añadir credenciales de Confluence al mismo proceso `mcp-atlassian` expone `35` herramientas adicionales `confluence_*` (`13.784` tokens sin procesar), empujando el servidor combinado por encima de `98` herramientas y `36.200+` tokens/turno antes de plegar.

### 3. ¿Funciona `hardfence` con el servidor remoto oficial Rovo MCP de Atlassian?
No. El proxy `mcp-diet` de `hardfence` es solo `stdio` y exige Python `>=3.11`, por lo que trabaja con `uvx mcp-atlassian` local (`stdio`), no con puntos finales remotos Streamable HTTP + OAuth. Para Rovo MCP remoto, usa Atlassian Labs `mcp-compressor` o `mcpproxy-go`, ambos compatibles de forma nativa con Streamable HTTP y OAuth.

### 4. ¿Por qué `jira_update_issue` cuesta por sí sola 1.210 tokens?
`jira_update_issue` (`4.286` bytes sin procesar) combina 12 parámetros (`issue_key`, `fields`, `additional_fields`, `attachments`, etc.), instrucciones incrustadas de marcado Jira y cadenas JSON (`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`) y metadatos FastMCP (`outputSchema`/`_meta`/`annotations`). La minificación la recorta un `58,9 %` (`1.210 -> 497`), mientras el plegado perezoso por proxy la retira por completo del contexto del Turno 1 hasta que haga falta una actualización.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [Linear MCP (`77.477` tok)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
