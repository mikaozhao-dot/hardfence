**Idiomas:** [English](../../en/tools/gitlab.md) | [简体中文](../../zh-CN/tools/gitlab.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de coste de tokens de GitLab MCP: 14.601 tokens en 40 herramientas núcleo (y por qué los toolsets dinámicos escalan hasta 288)

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de forma imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

Los flujos de GitLab abarcan revisiones de código en merge requests, hilos de comentarios sobre diffs, depuración de pipelines CI/CD, triaje de incidencias, lanzamientos y wikis internas. A primera vista, el popular servidor MCP [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) parece mucho más contenido que las integraciones de más de 150 herramientas: en su configuración predeterminada expone **`40` herramientas núcleo que suman `14.601` tokens por turno**, justo en el límite de 40 herramientas de Cursor.

Sin embargo, una sonda local en vivo sobre `@zereight/mcp-gitlab` revela dos matices críticos ocultos detrás de esa línea base. Primero, **`14.601` tokens/turno (`365` tokens/herramienta)** sigue siendo pesado —impulsado en un `78,6 %` por objetos `inputSchema` profundos como `create_merge_request_thread` (`1.713` tokens)—, de modo que minificar el esquema solo recorta un `24,2 %` (`11.068` tokens). Segundo, `@zereight/mcp-gitlab` está controlado por variables de entorno (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`) que amplían su superficie **desde `40` herramientas hasta `288` herramientas**, multiplicando la sobrecarga en el Turno 1 salvo que se pliegue tras un proxy de descubrimiento.

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** ``Sonda `stdio` local (`mcp_probe.probe_server`): `GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab` ``
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sobre JSON UTF-8 compacto (idéntica en las 50 herramientas de esta matriz)
- **Nota sobre expansión de toolsets:** La medición de `40` herramientas / `14.601` tokens refleja el perfil núcleo predeterminado de `@zereight/mcp-gitlab`. Activar conjuntos opcionales (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) amplía el catálogo **hasta `288` herramientas** en 23 categorías. Cabe destacar que la propia descripción de `discover_tools` en el servidor advierte explícitamente contra `GITLAB_TOOLSETS=all` (`` `"(loads ~all schemas)"` ``).

| Métrica | Valor | Impacto de ingeniería |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **40** (predeterminado) | Se sitúa justo en el techo de `40` herramientas de Cursor; crece hasta **288** al activar todos los toolsets |
| **Peso de esquema sin procesar (`raw_tokens`)** | **14.601** tok/turno | `48.794` bytes JSON compactos enviados al inicio del Turno 1 |
| **Peso medio (`avg_tokens_per_tool`)** | **365** tok/herramienta | Densidad por herramienta superior a `github` (`308` tok/herramienta) |
| **Peso minificado (`minified_tokens`)** | **11.068** tok/turno | Solo **-24,2 %** vía `minify_tool_schema()` porque el `78,6 %` es `inputSchema` |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-97,3 %** | `14.601 -> 387` tokens/turno (y ahorros aún mayores con toolsets opcionales) |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Objetos de posicionamiento de diffs de profundidad 6 + expansión potencial a 288 herramientas |

En comparación con nuestra estación base de referencia de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 herramientas, 99.331 tok/turno → 387 plegado, `-99,6 %`**), el perfil predeterminado de 40 herramientas de GitLab (`14.601` tok) es menor que `comfy-mcp` (`39` herramientas ≈ `19.341` tok/turno) y aproximadamente un `30 %` de `github` (`158` herramientas = `48.589` tok/turno), hasta que se activan pipelines CI/CD, wikis o lanzamientos.

---

## Por qué GitLab MCP quema 14.601+ tokens/turno: arquitectura y coste en dos capas

### Capa 1: profundidad de `inputSchema` (`78,6 %`) y límites de `discover_tools` integrado

Inspeccionar la instantánea `tools/list` sondeada de `@zereight/mcp-gitlab` muestra un desglose nítido en sus 40 herramientas predeterminadas:

- **`inputSchema`: `11.480` tokens (`78,6 %`)**: posicionamiento de diffs profundamente anidado y objetos de consulta multifiltro.
- **`description`: `1.731` tokens (`11,9 %`)**: guía concisa por herramienta (`~43` tokens/herramienta).
- **`annotations`: `472` tokens (`3,2 %`)** y **`name`: `209` tokens (`1,4 %`)**, con cero `outputSchema`.

Curiosamente, `@zereight/mcp-gitlab` incluye dos metaherramientas integradas —`discover_tools` y `help`— que cubren **23 categorías internas** (`core`, `merge_requests`, `issues`, `repositories`, `branches`, `projects`, `labels`, `ci`, `groups`, `pipelines`, `milestones`, `wiki`, `releases`, `tags`, `snippets`, `users`, `workitems`, `webhooks`, `search`, `variables`, `dependency_proxy`, `vulnerabilities`, `orbit`). Además, **las `40/40` herramientas incrustan un parámetro `jmespath`** para que el modelo solicite proyección JSON en servidor sobre las respuestas.

¿Por qué sigue costando `14.601` tokens/turno de serie? Porque las 40 herramientas núcleo permanecen registradas de inicio en `tools/list`, y `discover_tools` es un asistente de ejecución dentro de la sesión, no un proxy que colapse esas 40 definiciones en un micronúcleo de 387 tokens. En el momento en que activas `USE_PIPELINE` o `GITLAB_TOOLSETS=all` (`288` herramientas), tanto el consumo de tokens como los fallos por límite de herramientas en Cursor/OpenAI se disparan, y montar incluso un servidor hermano junto a las `40` herramientas predeterminadas de GitLab supera el techo de 40 herramientas de Cursor.

#### Las 5 herramientas más pesadas en `@zereight/mcp-gitlab` (perfil predeterminado de 40 herramientas)

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Factor estructural de sobrecarga |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1.713** | **803** | Estructura `position` anidada a profundidad 6 (`base_sha`, `start_sha`, `head_sha`, `position_type`, `new_path`, `old_path`, `new_line`, `old_line` y coordenadas multilínea `line_range` inicio/fin) |
| 2 | `list_issues` | **903** | **743** | Enum `order_by` de 10 valores, `issue_type` (`issue`, `incident`, `test_case`, `task`), `scope`, `state`, `sort`, más de 15 filtros y `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | Filtros exhaustivos de MR (`reviewer_id`, `approved_by_usernames`, `my_reaction_emoji`, `wip`, etc.) y `jmespath` |
| 4 | `list_projects` | **518** | **472** | Opciones de visibilidad, pertenencia, estadísticas y predicados de búsqueda |
| 5 | `update_issue` | **499** | **412** | Carga útil multicampo de mutación de incidencia (`state_event`, `labels`, `assignee_ids`, `milestone_id`, `due_date`) |

Igual que en otros servidores del ciclo de desarrollo, el Prompt Caching de 5 minutos ayuda durante ediciones rápidas seguidas, pero caduca en cuanto un desarrollador espera un pipeline de GitLab CI, cambia de rama, lanza subagentes de revisión en paralelo o alcanza la compactación, obligando a reescribir el prefijo de `14.601` tokens (o `288` herramientas).

### Capa 2: inflación de carga en `tools/call`, `jmespath`, barreras `16KB` y `Terse`

En **Capa 2**, los puntos finales `list_merge_requests`, `get_merge_request_diffs`, `list_issues` y trazas de trabajos de pipeline de GitLab pueden devolver enormes matrices JSON llenas de metadatos de autor, avatares, fragmentos diff y registros de CI. `@zereight/mcp-gitlab` incorpora `jmespath` en 40/40 herramientas precisamente para mitigarlo si el modelo recuerda pasar una expresión JMESPath concisa (p. ej. `[].{iid:iid,title:title,state:state}`). Cuando el modelo omite `jmespath`, las cargas sin filtrar hinchan el historial de conversación en cada turno siguiente.

Aquí, **las herramientas de Capa 2 interactúan de forma distinta**:
- **`hardfence mcp-diet`** impone un **techo estricto de truncamiento de `16KB` (`16.384 B`)** en cada resultado de `mcp_invoke` con pistas de paginación y filtrado, evitando que un `get_merge_request_diffs` sin filtrar vuelque 150KB en el contexto.
- **`Terse`** comprime sin pérdida matrices JSON estructuradas (`list_issues`, `list_merge_requests`) en un `40 %–80 %+` sin perder registros finales, resultando especialmente útil si el modelo omite `jmespath` y necesitas listas completas de incidencias sin truncamiento.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP para GitLab MCP

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Atado a API Anthropic y Claude Code (sin Cursor, Codex CLI ni Antigravity); sin compresión de cargas en Capa 2 |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compresión multinivel + `--shrinkfit` (>20.000 chars) | **70 %–97 %** de reducción inicial | Dependencias nativas Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación de sesión ni análisis de lecturas fuera de MCP |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción BM25 (supera topes 40/128) | Daemon persistente + aprobaciones de cuarentena añaden carga operativa; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces con interruptores por herramienta y puntos finales HTTP/SSE unificados | Depende de partición manual de Workspace | Exige Docker/Node.js + BD; sin plegado BM25 automático por turno dentro de un Workspace activo; retrasos de mantenimiento señalados |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`, verificada ida y vuelta) + deltas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | **No pliega esquemas de Capa 1** (`14.601` tokens núcleo —o 288 herramientas— siguen al inicio salvo apilamiento con plegador de Capa 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) vía BM25 `<0.2ms` + `minify_tool_schema()` + límite `16KB` + `token-autopsy` | **97,3 %** en GitLab por defecto (`14.601 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (no puede proxificar servidores MCP de GitLab remotos/autoalojados por HTTP/OAuth); exige **Python >=3.11**; **truncamiento duro a `16KB`** en lugar de codificación JSON sin pérdida |

### Verificación realista de transporte y despliegue (`stdio` frente a GitLab MCP remoto autoalojado)

Muchas instancias empresariales de GitLab corren tras VPC privadas con puntos finales MCP remotos sobre Streamable HTTP o protegidos por OAuth, en vez de subprocesos locales `npx -y @zereight/mcp-gitlab`. Como `hardfence mcp-diet` es **actualmente solo `stdio`**, no puede envolver directamente una pasarela HTTP/OAuth remota de GitLab MCP; en esa arquitectura despliega **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** o **Anthropic `defer_loading`** (si es solo Claude). Por el contrario, en configuraciones locales `stdio` de `@zereight/mcp-gitlab` donde necesitas herramientas de pipeline, wiki y vulnerabilidades accesibles sin pagar `14.601+` tokens por turno, `mcp-diet` pliega incluso conjuntos ampliados a `387` tokens/turno con cero dependencias externas.

---

## Autoauditoría CLI de 60 segundos y matriz de decisión

Comprueba el peso real de tu GitLab MCP local —especialmente si activaste `USE_PIPELINE` o `USE_GITLAB_WIKI`— antes de cambiar proxies:

```bash
# 1. Mide el peso en vivo de tools/list entre tus MCP stdio configurados (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Audita 7 días de gasto histórico de sesión (impuesto de esquema vs. repetición de diffs/logs de MR)
uvx hardfence autopsy --days 7
```

**Matriz práctica de decisión para GitLab:**
1. **Perfil predeterminado de 40 herramientas + solo Claude Code:** Activa Anthropic **`defer_loading: true`** o mantén activo el `discover_tools` integrado de `@zereight/mcp-gitlab` mientras instruyes al agente a pasar filtros `jmespath` en `list_issues` y `list_merge_requests`.
2. **`stdio` local multicliente (límite `40` de Cursor + otros servidores MCP, o modo `USE_PIPELINE` / `288` herramientas):** Envuelve `@zereight/mcp-gitlab` con **`hardfence mcp-diet`** (`14.601 -> 387` tok/turno, `-97,3 %`) o **`mcpproxy-go`**.
3. **GitLab MCP remoto autoalojado HTTP / OAuth:** Usa **Atlassian Labs `mcp-compressor`** o **`mcpproxy-go`**.
4. **Volcados pesados de listas de MR/incidencias sin filtrar donde truncar perjudica:** Apila **`Terse`** debajo de tu plegador de Capa 1 junto con proyecciones `jmespath`.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Cuántos tokens cuesta `@zereight/mcp-gitlab` por defecto (`40` herramientas = `14.601` tokens) frente a activar `USE_PIPELINE`, `USE_GITLAB_WIKI` o `GITLAB_TOOLSETS=all` (`288` herramientas)?
En nuestra sonda local `stdio`, el perfil núcleo predeterminado expone **`40` herramientas = `14.601` tokens sin procesar/turno** (`365` tok/herramienta; `11.068` minificado). Sin embargo, `@zereight/mcp-gitlab` utiliza banderas de entorno (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) en 23 categorías que amplían el catálogo **hasta `288` herramientas**. Incluso la descripción de `discover_tools` del propio servidor desaconseja `GITLAB_TOOLSETS=all` porque carga casi todos los esquemas desde el inicio, multiplicando la sobrecarga del Turno 1 muy por encima de los límites del cliente.

### 2. `@zereight/mcp-gitlab` ya incluye `discover_tools` y `jmespath`: ¿por qué seguiría haciendo falta anteponer `mcp-diet` (`387` tokens), `mcp-compressor` o `defer_loading`?
Porque el `discover_tools` integrado de `@zereight/mcp-gitlab` es un activador dinámico a nivel de sesión, no un micronúcleo `tools/list`: las `40` herramientas núcleo predeterminadas —incluyendo `create_merge_request_thread` (`1.713` tokens sin procesar) y `list_issues` (`903` tokens sin procesar)— siguen consumiendo **`14.601` tokens en cada turno** de partida, dejando cero margen bajo el límite de `40` herramientas de Cursor si montas cualquier segundo servidor MCP. Envolverlo en `mcp-diet` colapsa la huella inicial de `tools/list` a `387` tokens/turno (`-97,3 %`), y `jmespath` sigue disponible dentro de `mcp_invoke`.

### 3. ¿Cómo afecta la diferencia entre despliegue `stdio` y GitLab MCP remoto/OAuth a la elección de herramienta (`hardfence` frente a `mcp-compressor` / `mcpproxy-go`)?
`hardfence` (`mcp-diet`) es solo `stdio` y exige Python `>=3.11`, por lo que resulta idóneo para flujos locales `npx -y @zereight/mcp-gitlab` donde importan cero dependencias externas y la auditoría sin conexión `token-autopsy`. Si tu organización se conecta por Streamable HTTP remoto, SSE u OAuth a una pasarela alojada de GitLab MCP, `hardfence` no puede proxificarla: elige **Atlassian Labs `mcp-compressor`** o **`mcpproxy-go`**.

### 4. ¿Cómo interactúa la proyección `jmespath` con `Terse` y la barrera de truncamiento de `16KB` de `hardfence` en `list_merge_requests` y `get_merge_request_diffs`?
`jmespath` (incrustado en las `40/40` herramientas de GitLab) permite al modelo pedir a GitLab MCP que devuelva solo campos seleccionados antes de serializar. Cuando el modelo omite `jmespath` o solicita un diff enorme, **`hardfence mcp-diet`** aplica un **techo duro de truncamiento de `16KB` (`16.384 B`)** con pistas de paginación/filtro para que un diff masivo de MR no reviente la transcripción. Si prefieres mantener matrices JSON completas multirregistro compactas sin truncar, **`Terse`** comprime claves JSON repetitivas sin pérdida un `40 %–80 %+` y se apila limpiamente bajo un plegador de Capa 1.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [GitHub MCP (`48.589` tok)](../tools/github.md) · [Jira MCP (`22.490` tok)](../tools/jira.md) · [Kubernetes MCP (`7.094` tok)](../tools/kubernetes.md)
