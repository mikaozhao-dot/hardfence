**Idiomas:** [English](../../en/tools/github.md) | [简体中文](../../zh-CN/tools/github.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark MCP de GitHub: tamaño estimado del esquema, optimización y fuentes verificables

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de manera imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites propios de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

GitHub suele ser el primer servidor Model Context Protocol (MCP) que un equipo de ingeniería conecta a Claude Code, Cursor, Codex CLI o Antigravity. Dar a un agente de código acceso directo a pull requests, revisiones, registros de workflows de Actions, issues, reglas de repositorio y alertas de Dependabot transforma el cambio continuo entre ventanas en un único bucle conversacional.

Las instantáneas oficiales de GitHub MCP contienen 158 herramientas únicas. El catálogo tools/list se estima en 48.589 tokens de esquema, y tras minificarlo, 35.342 (27,3 % menos). Aproximadamente el 80,2 % procede de inputSchema. No es un coste medido por turno. [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Extracción de esquema de repositorio público** (`public_repo_extracted`)
- **Referencia de evidencia:** `https://github.com/github/github-mcp-server` (commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, excluyendo 7 `*_output.snap`)
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sobre JSON UTF-8 compacto (idéntica en las 50 herramientas de esta matriz)
- **Nota sobre instantáneas y banderas:** Las `158` herramientas únicas se extrajeron de `159` archivos de instantánea en `pkg/github/__toolsnaps__/*.snap` (excluyendo 7 instantáneas de prueba de esquema de salida `*_output.snap`). Una herramienta, `get_job_logs`, incluye dos variantes mutuamente excluyentes por bandera de funcionalidad (`get_job_logs.snap` frente a `get_job_logs_actions.snap`). El recuento en ejecución varía si restringes servidores mediante `--toolsets`.

| Métrica | Valor | Impacto de ingeniería |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **158** | Supera el límite de `40` herramientas de Cursor (`3,95x`) y el tope de `128` funciones de OpenAI/VS Code (`1,23x`) |
| **Peso de esquema sin procesar (`raw_tokens`)** | **48.589** tok/turno | `162.821` bytes JSON compactos inyectados en el contexto de sistema del Turno 1 |
| **Peso medio (`avg_tokens_per_tool`)** | **308** tok/herramienta | Media moderada por herramienta enmascarada por la amplitud extrema del catálogo |
| **Peso minificado (`minified_tokens`)** | **35.342** tok/turno | Solo **-27,3 %** vía `minify_tool_schema()`; `inputSchema` sigue siendo masivo |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-99,2 %** | `48.589 -> 387` tokens/turno |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | El `80,2 %` (`38.972` tok) reside en parámetros de `inputSchema` |

Para contextualizar en estación de trabajo, nuestra línea base de referencia de 5 servidores (`davinci-resolve` `37` herramientas / `39.780` tok, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471`) suma **193 herramientas = 99.331 tok/turno** (`387` tok/turno plegado, `-99,6 %`). GitHub MCP por sí solo consume casi la mitad (`48,9 %`) de todo ese presupuesto de cinco servidores, y `2,5x` la huella de un servidor `comfy-mcp` aislado (`39` herramientas ≈ `19.341` tok/turno).

---

## Por qué GitHub MCP quema 48.589 tokens/turno: anatomía y coste en dos capas

### Capa 1: densidad de parámetros en `tools/list` (`80,2 %` `inputSchema`) y límites de cliente

A diferencia de `sentry` (donde `outputSchema` impulsa el 51,1 % de la carga) o `filesystem` (donde dominan descripciones y metadatos), `github/github-mcp-server` lleva **cero tokens de `outputSchema` y cero tokens de `annotations`** en sus instantáneas. Descomponer sus `48.589` tokens sin procesar por clave JSON superior explica por qué recortar texto rinde poco aquí:

- **`inputSchema`: `38.972` tokens (`80,2 %`)** en `158` herramientas: filtros profundamente anidados, despachadores polimórficos `method` y enumeraciones exhaustivas de REST/GraphQL de GitHub.
- **`description`: `6.542` tokens (`13,5 %`)**: resúmenes concisos por herramienta (`~41` tokens/herramienta de media).
- **`name`: `951` tokens (`2,0 %`)**: los `2.124` tokens restantes proceden de envoltorios JSON estructurales en 158 entradas.

Como el 80,2 % de los bytes vive dentro de árboles de propiedades `inputSchema`, minificar descripciones y metadatos baja de `48.589` tokens a `35.342` (`-27,3 %`). Eso sigue dejando **158 herramientas** y **más de 35k tokens** en cada turno, rompiendo de inmediato **el techo de 40 herramientas de Cursor** y **el límite de 128 funciones de OpenAI / VS Code**, obligando a los clientes a rechazar el servidor o truncar herramientas silenciosamente.

El catálogo abarca al menos una docena de áreas funcionales: GitHub Actions (`actions_*`, `get_job_logs`), Issues, Sub-issues y artefactos/dependencias, Pull Requests y hilos de revisión, Projects v2, Repository Rulesets, Custom Properties, escaneo de seguridad Code/Secret/Dependabot y avisos globales, asignación/revisión con Copilot (`assign_copilot_to_issue`, `request_copilot_review`), Automations, Discussions, Gists y Notifications. Sin embargo, una sesión habitual de código solo invoca 4–6 herramientas de PR, issues o Actions.

#### Top 5+1 herramientas más pesadas en `github/github-mcp-server`

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Factor estructural de sobrecarga |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2.125** | **1.259** | `inputSchema` de profundidad 4 con enum polimórfico `method` de 10 valores (`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter` y `field_name` |
| 2 | `custom_properties_write` | **1.176** | **524** | Esquema `properties` anidado a profundidad 6 abarcando `enterprise`, `level`, `org`, `owner`, `properties` y `repo` |
| 3 | `issue_write` | **1.138** | **627** | Esquema de profundidad 3 que multiplexa `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method` y `milestone` |
| 4 | `repository_ruleset_read` | **1.005** | **626** | Esquema de consulta multiámbito (`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | Esquema de gobernanza de reglas de profundidad 3 (`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(destacable)* | `actions_list` | **782** | **593** | Incrusta un **enum `event` de 32 valores** dentro de `workflow_runs_filter` (`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch`, etc.) más un enum `method` de 4 valores |

El Prompt Caching no elimina este impuesto de Capa 1. En sesiones reales de ingeniería, cambiar de rama git, esperar >5 minutos una ejecución de CI o suite de pruebas (expirando los TTL estándar de 5 minutos), lanzar subagentes paralelos (cada uno pagando una carga fresca de `48.589` tokens) o alcanzar compactación de contexto dispara repetidamente lecturas sin caché o recargos de escritura, mientras las 158 definiciones siguen diluyendo la atención al elegir herramienta.

### Capa 2: bola de nieve de respuesta `tools/call` en cargas útiles de GitHub

Cuando el agente invoca una herramienta, **la Capa 2 (inflación de respuestas)** agrava el gasto. Llamar a `pull_request_read` sobre un diff de PR multiarchivo, consultar `list_issues` o `search_code` sin paginación estricta, o descargar fallos de CI mediante `get_job_logs` inyecta decenas de kilobytes de JSON REST/GraphQL repetitivo de GitHub (`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`) en la transcripción. Cada turno posterior repite esa carga hasta la compactación. Significativamente, **Terse** evaluó por separado cargas JSON de la API de GitHub y midió una **reducción de tokens del `59,1 %`** únicamente deduplicando claves y formas repetidas de objetos, demostrando cuánto ruido estructural vive en las respuestas de GitHub.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP para GitHub MCP

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Atado a API Anthropic y Claude Code (no resuelve el límite 40 de Cursor ni Codex CLI); sin compresión de cargas en Capa 2 |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compresión multinivel + `--shrinkfit` (>20.000 chars) | **70 %–97 %** de reducción inicial | Requiere binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación de sesión ni análisis de lecturas fuera de MCP |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción BM25 (supera topes 40/128) | Daemon persistente + aprobaciones de cuarentena añaden carga de configuración; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces con interruptores por herramienta y puntos finales unificados | Depende de partición/interruptores manuales | Exige Docker/Node.js + BD; sin plegado BM25 automático por turno dentro de un Workspace activo; retrasos de mantenimiento señalados |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`, verificada ida y vuelta) + deltas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | **No pliega esquemas de Capa 1**: las 158 herramientas (`48.589` tok) siguen cargando al inicio salvo que se apile con un plegador de Capa 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) vía BM25 `<0.2ms` + `minify_tool_schema()` + límite `16KB` + `token-autopsy` | **99,2 %** en GitHub (`48.589 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (no puede proxificar puntos finales HTTP/OAuth remotos de GitHub Copilot MCP); requiere **Python >=3.11**; **truncamiento duro a `16KB` (`16.384 B`)** en lugar de codificación sin pérdida estilo Terse |

### `--toolsets` de fábrica frente a proxy plegador frente a apilar `Terse`

`github/github-mcp-server` admite una bandera CLI `--toolsets` (p. ej. `--toolsets repos,issues,pull_requests`) que recorta al arrancar dominios sin uso como `projects`, `custom_properties` o `security_advisories`. Ayuda si tu flujo es estático, pero incluso un recorte de 3 conjuntos suele dejar 45–60 herramientas expuestas (rompiendo aún el techo de 40 herramientas de Cursor) y conserva esquemas pesados como `issue_write` (`1.138` tok).

Para configuraciones locales `stdio` (`docker run -i ghcr.io/github/github-mcp-server` o el binario `github-mcp-server stdio`), envolver el servidor en **`hardfence mcp-diet`** colapsa las 158 herramientas a `387` tokens/turno (`-99,2 %`) y aplica un tope de `16KB` sobre volcados descontrolados de `get_job_logs`. Si además consultas listas JSON extensas mediante `list_issues` o `pull_request_read` de `16KB`–`50KB` donde truncar elementos finales perjudica, **apila Terse debajo de `mcp-diet` (o `mcp-compressor`)** para capturar tanto el plegado `-99,2 %` de Capa 1 como el `59,1 %` de compresión de Terse en Capa 2 sobre API de GitHub. Por el contrario, si te conectas al **punto final MCP remoto HTTP/OAuth** de GitHub en vez de `stdio` local, usa **Atlassian Labs `mcp-compressor`** o **`mcpproxy-go`**, ya que `hardfence` no soporta transporte HTTP/OAuth actualmente.

---

## Autoauditoría CLI de 60 segundos y matriz de decisión

Mide tu huella activa de GitHub MCP sin conexión antes de reescribir configuraciones:

```bash
# 1. Auditoría de solo lectura de servidores MCP stdio locales configurados (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Atribuye los últimos 7 días de gasto de sesión (esquemas Capa 1 vs. cargas Capa 2 vs. caducidad de caché)
uvx hardfence autopsy --days 7
```

**Guía práctica de decisión para GitHub MCP:**
1. **Solo Claude Code / API de Anthropic:** Activa `defer_loading: true` para un alivio aproximado del ~85 % en Capa 1 sin middleware, y mantén `--toolsets` acotado si nunca tocas Projects ni Rulesets.
2. **Cursor (límite `40` herramientas) u OpenAI/VS Code (límite `128` funciones) en `stdio` local:** Envuelve `github-mcp-server` con **`hardfence mcp-diet`** (`387` tok/turno, cero dependencias externas), **`mcpproxy-go`** (si además buscas cuarentena TPA sobre servidores de terceros) o **`mcp-compressor`**.
3. **Punto final remoto HTTP / OAuth de GitHub MCP:** Elige **`mcp-compressor`** o **`mcpproxy-go`** (`hardfence` es exclusivamente `stdio`).
4. **Bucles intensivos de revisión de PR y triaje de issues:** Apila **`Terse`** detrás de tu proxy de Capa 1 para encoger el JSON repetitivo de respuesta REST/GraphQL de GitHub un `59,1 %` sin truncamiento.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `github/github-mcp-server` consume 48.589 tokens en 158 herramientas y por qué minificar el esquema (`35.342` tokens) solo recorta el 27,3 %?
Porque el `80,2 %` (`38.972` tokens) de la carga del esquema de GitHub MCP reside dentro de los parámetros `inputSchema`, no en descripciones (`13,5 %`) ni en `outputSchema` (`0` tokens). Herramientas como `projects_write` (`2.125` sin procesar / `1.259` minificado), `custom_properties_write` (`1.176` / `524`, profundidad 6) y `actions_list` (con enum `event` de 32 valores) conservan la mayor parte de sus bytes tras podar espacios y docstrings. Colapsar `tools/list` vía carga perezosa BM25 (`mcp-diet` → `387` tokens, `-99,2 %`) o `defer_loading` es imprescindible para eliminar los `35.342` tokens restantes.

### 2. ¿Pueden las banderas `--toolsets` reducir GitHub MCP sin un proxy, y cuándo sigue haciendo falta `mcp-diet` o `mcp-compressor`?
Sí: pasar `--toolsets repos,issues,pull_requests` elimina dominios sin uso como Projects v2, Rulesets y Dependabot. Sin embargo, `--toolsets` sigue exponiendo decenas de esquemas desde el inicio en cada turno, a menudo rebasa el límite de `40` herramientas de Cursor al combinarse con otros 2–3 servidores MCP y obliga a editar configuraciones a mano cuando de repente necesitas logs de Actions o avisos de seguridad. Un proxy BM25 (`mcp-diet`, `mcp-compressor` o `mcpproxy-go`) mantiene las `158` herramientas buscables bajo demanda dejando plano el coste del Turno 1.

### 3. ¿Cómo se complementan `hardfence` (`387` tokens, solo `stdio`) y `Terse` (`59,1 %` de reducción en cargas de API GitHub)?
Atacan capas ortogonales. `hardfence mcp-diet` colapsa la cabecera de esquema `tools/list` de `48.589` tokens a `387` tokens/turno (`-99,2 %`) y aplica un límite duro de seguridad de `16KB` (`16.384 B`) sobre volcados gigantes como `get_job_logs`. `Terse` opera sobre respuestas `tools/call` sin plegar esquemas, deduplicando sin pérdida claves JSON repetidas de GitHub (`user`, `labels`, `html_url`) en un `59,1 %` sobre cargas de la API de GitHub. Apilar ambos recorta el impuesto inicial y frena el crecimiento de la transcripción a mitad de sesión.

### 4. ¿Por qué 158 herramientas de GitHub rompen los topes de 40 en Cursor y 128 funciones en OpenAI, y qué proxies lo resuelven?
Los clientes imponen límites estrictos al número de declaraciones de herramientas enviadas por petición de inferencia (`40` en Cursor, `128` en OpenAI/VS Code). Cargar `github/github-mcp-server` por sí solo (`158` herramientas) supera ambos límites de inmediato. Los proxies que reemplazan el catálogo origen por 2–5 metaherramientas de descubrimiento e invocación —como `hardfence mcp-diet` (`mcp_discover` + `mcp_invoke`), Atlassian Labs `mcp-compressor` (`get_tool_schema` + `invoke_tool`) y `mcpproxy-go` (`retrieve_tools`, `describe_tool`, `call_tool_*`)— mantienen el recuento en el cliente en un solo dígito preservando el acceso a las `158` operaciones de GitHub.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [GitLab MCP (`14.601` tok)](../tools/gitlab.md) · [Sentry MCP (`90.743` tok)](../tools/sentry.md) · [Linear MCP (`77.477` tok)](../tools/linear.md)
