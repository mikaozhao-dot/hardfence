**Idiomas:** [English](../../en/tools/docker.md) | [简体中文](../../zh-CN/tools/docker.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de coste de tokens de Docker MCP: 19 herramientas, 3.232 tokens/turno y por qué importan más los volcados de logs en Capa 2

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de manera imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites propios de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

Frente a catálogos SaaS enormes como Linear (`77.477` tokens) o Jira (`22.490` tokens), `ckreiling/mcp-server-docker` parece engañosamente ligero a primera vista: **19 herramientas que suman 3.232 tokens de entrada sin procesar por turno**. Entonces, ¿por qué Docker sigue desbordando las ventanas de contexto de los agentes en sesiones reales de DevOps?

La extracción del esquema cuenta una historia clara en dos partes. Primero, **el 48,0 % del peso inicial del esquema de Docker MCP procede de tres esquemas Pydantic de contenedor copiados y pegados**, y la minificación de prosa no recorta casi nada (`-2,5 %`). Segundo, aunque plegar Docker *por sí solo* ahorra unos modestos `2.845` tokens/turno (`-88,0 %`), **los volcados en ejecución de Capa 2** (`fetch_container_logs` con `tail="all"` y `list_containers(all=True)`) inyectan con frecuencia decenas o cientos de kilobytes de logs y JSON de contenedores detenidos en una sola llamada.

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Extracción de esquema de repositorio público** (`public_repo_extracted`)
- **Referencia de evidencia:** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| Métrica | Valor | Notas |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **19** | Muy por debajo de los topes de 40 herramientas en Cursor y 128 funciones en OpenAI/VS Code |
| **Peso de esquema sin procesar (`raw_tokens`)** | **3.232** tok/turno | `23.868` bytes JSON UTF-8 sin procesar extraídos de modelos Pydantic |
| **Peso medio (`avg_tokens_per_tool`)** | **170** tok/herramienta | Sesgado por 3 herramientas pesadas de ciclo de vida de contenedores (`495–544` tok cada una) |
| **Peso minificado (`minified_tokens`)** | **3.151** tok/turno | Solo **`-2,5 %`** (`-81` tok) vía `minify_tool_schema()`: apenas hay prosa o metadatos que podar |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-88,0 %** | `3.232 -> 387` tokens/turno (`2.845` tok ahorrados en solitario) |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Deep schemas` | Bloques Pydantic anidados `anyOf[..., null]` en las herramientas de creación de contenedores |

### Evaluación honesta en solitario frente a pila multiservidor

Conviene ser completamente honesto sobre la escala: si `mcp-server-docker` es el **único** servidor MCP que ejecutas, `3.232` tokens/turno no arruinarán una ventana de 200k en el Turno 1; plegarlo ahorra `2.845` tokens/turno (`-88,0 %`). Su coste en Capa 1 cobra peso cuando Docker convive en una pila real de ingeniería junto a `kubernetes` (`7.094`), `github`, `linear` (`77.477`) o `azure` (`48.933`), igual que ocurre en nuestra estación de referencia de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 herramientas, 99.331 tok/turno -> 387 plegado, -99,6 %**, con `comfy-mcp` opcional en `39` herramientas ≈ `19.341` tok/turno). Para Docker específicamente, **la seguridad de salida en Capa 2** importa tanto como el plegado en Capa 1.

---

## Por qué Docker MCP se comporta así: desglose de costes en dos capas

### Capa 1: el 48,0 % del peso de esquema en 3 herramientas Pydantic copiadas

Inspeccionar los 19 esquemas extraídos de `src/mcp_server_docker/server.py` explica por qué `minify_tool_schema()` logra solo un `-2,5 %` (`3.232 -> 3.151` tokens):

1. **Cero ruido de metadatos de framework:** A diferencia de servidores FastMCP o SDK TypeScript que emiten `outputSchema`, `annotations` y `_meta`, `ckreiling/mcp-server-docker` emite **`0/19` `outputSchema`**, **`0/19` `annotations`** y **`0/19` `_meta`**. La prosa total de descripciones en las 19 herramientas suma apenas **`170` tokens**.
2. **Tres esquemas de contenedor Pydantic `anyOf` duplicados (`1.550 / 3.232 = 48,0 %`):** Casi la mitad de la huella de todo el servidor proviene de `recreate_container` (`544`), `run_container` (`511`) y `create_container` (`495`). Cada herramienta duplica exactamente los mismos envoltorios de unión opcional generados por Pydantic (`anyOf: [{type: ...}, {type: "null"}]`) para `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes` y `labels`. Solo el parámetro `ports` se expande a un **esquema anidado de 4 niveles** (`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`).
3. **Por qué falla la minificación aquí:** Como no hay docstrings inflados ni bloques `outputSchema` que eliminar, únicamente el **plegado perezoso de herramientas** (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` o `defer_loading`) puede colapsar esos `3.232` tokens por debajo de `400`.

#### Las 5 herramientas más pesadas en `ckreiling/mcp-server-docker`

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Causa estructural |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | Configuración Pydantic de contenedor duplicada (`ports` `anyOf` de 4 niveles, `environment`, `volumes`, `labels`) + `container_id` opcional |
| 2 | `run_container` | **511** | **511** | Idéntico esquema de parámetros `anyOf[..., null]` profundamente anidado; `0` tokens recortables por minificación |
| 3 | `create_container` | **495** | **495** | Idéntico árbol de parámetros de contenedor sin autoarranque; `0` tokens recortables por minificación |
| 4 | `list_images` | **208** | **177** | Objeto `filters` `anyOf` (`dangling`, `label`, `reference`) + opciones `all`/`name` |
| 5 | `create_network` | **162** | **162** | Campos Pydantic nulables `driver`, `internal`, `labels`, `options` |

### Capa 2: bombas de contexto `fetch_container_logs(tail="all")` y `list_containers(all=True)`

En bucles de depuración con Docker, **la Capa 2 (salida de `tools/call`)** es la principal destructora del presupuesto:
- **`fetch_container_logs`:** Valores por defecto o llamadas con `tail="all"` (o `tail=5000`) sobre un microservicio que falla vuelcan trazas de pila masivas, líneas repetidas de healthcheck y secuencias de color ANSI directamente en la transcripción del prompt.
- **`list_containers(all=True)` / `list_images(all=True)`:** En una estación activa o un runner CI con decenas de contenedores detenidos y capas colgadas de compilación, devolver objetos completos de metadatos sin paginar inyecta claves JSON repetitivas que se reproducen en cada turno de depuración posterior.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code en servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Atado a API Anthropic y Claude Code; **no acota ni comprime explosiones de `fetch_container_logs` en Capa 2** |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool` + `--shrinkfit` opcional (>20.000 chars) | **70 %–97 %** inicial; `--shrinkfit` gestiona salidas >20k | Dependencias nativas Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación ni análisis de colapsos de caché |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción inicial BM25 en pilas multiservidor | Daemon persistente + aprobaciones de cuarentena añaden peso para un servidor local de Docker de 19 herramientas; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Aísla servidores en Namespaces/Workspaces con interruptores por herramienta | Depende de partición manual de Workspace | **Dependencia irónica:** el propio MetaMCP exige Docker + BD; sin plegado BM25 por turno dentro de un Workspace; README señala retrasos de mantenimiento |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en API GitHub; **40 %–80 %+** en matrices JSON repetitivas | Idóneo para matrices JSON de `list_containers` / `list_images`, **menos eficaz sobre texto plano no estructurado de `fetch_container_logs`**, y deja intacta la Capa 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms` + barrera de truncamiento `16KB` (`16.384 B`) + `token-autopsy` | **88,0 %** en Docker (`3.232 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (sin Web UI, HTTP ni OAuth); exige **Python >=3.11**; **truncamiento duro a `16KB`** recorta líneas finales en logs/listas gigantes en vez de codificación sin pérdida estilo Terse |

### Elegir la protección adecuada para Docker

- Si tu mayor problema es el **texto sin acotar de `fetch_container_logs`**, el límite de `16KB` (`16.384 B`) de `hardfence mcp-diet` o `mcp-compressor --shrinkfit` (>20k chars) impide que un contenedor caído vuelque 150k tokens al contexto, mientras `defer_loading` y `MetaMCP` ofrecen cero protección de salida en Capa 2.
- Si inspeccionas con frecuencia **grandes matrices estructuradas `list_containers` o `list_images`** sin truncar, apila **Terse** debajo de `mcp-diet` o `mcp-compressor`.

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Audita localmente tu pila Docker + DevOps MCP en menos de un minuto:

```bash
# 1. Mide sin conexión todos los esquemas stdio MCP locales (Docker + K8s + GitHub + etc.)
uvx hardfence mcp-audit

# 2. Comprueba si logs de contenedores o fallos de caché de esquemas impulsaron tu gasto de los últimos 7 días
uvx hardfence autopsy --days 7
```

**Recomendaciones prácticas para Docker:**
1. **¿Docker montado en solitario?** No sobrediseñes la Capa 1: fija `tail=100` (nunca `"all"`) en `fetch_container_logs` y `all=False` en `list_containers`, o ejecuta `hardfence mcp-diet` específicamente por su barrera de salida de `16KB`.
2. **¿Docker apilado con `kubernetes`, `aws`, `linear` o `github`?** Pliega toda la pila `stdio` local detrás de **`hardfence mcp-diet`** (`387` tok/turno en total entre todos los servidores) o **`mcp-compressor`**.
3. **¿Necesitas matrices JSON de contenedores/imágenes sin pérdida?** Apila **Terse** debajo de tu proxy de Capa 1.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Compensa plegar 3.232 tokens/turno de Docker MCP por sí solo?
De forma aislada, plegar `ckreiling/mcp-server-docker` ahorra `2.845` tokens/turno (`3.232 -> 387`, `-88,0 %`), lo cual es modesto frente a `linear` (`77.477`) o `azure` (`48.933`). Plegar Docker cobra alto valor en dos escenarios: cuando Docker convive con otros MCP pesados de DevOps (`kubernetes`, `aws`, `github`) y cuando quieres la barrera de truncamiento de `16KB` de `mcp-diet` vigilando `fetch_container_logs`.

### 2. ¿Por qué `minify_tool_schema()` solo redujo Docker MCP en un 2,5 % (`3.232 -> 3.151`)?
Porque `ckreiling/mcp-server-docker` ya tiene descripciones mínimas (`170` tokens en total entre 19 herramientas) y cero bloques `outputSchema`/`annotations`/`_meta`. Casi la mitad de sus tokens (`1.550 / 3.232 = 48,0 %`) viven dentro de definiciones estructurales Pydantic `anyOf[..., null]` repetidas en `recreate_container`, `run_container` y `create_container`, que la minificación no puede borrar con seguridad sin romper la validación.

### 3. ¿Cuál es la mayor trampa de tokens en Capa 2 dentro de Docker MCP?
`fetch_container_logs` con `tail="all"` (o recuentos grandes de líneas) y `list_containers(all=True)` en hosts con muchos contenedores finalizados. Un único volcado ruidoso de traza de pila se repite en cada turno posterior hasta la compactación del contexto.

### 4. ¿Estas cifras de Docker se midieron sobre un daemon Docker vivo o se extrajeron del código fuente?
Son métricas de **Extracción de esquema de repositorio público (`public_repo_extracted`)** derivadas directamente de `ckreiling/mcp-server-docker` (`src/mcp_server_docker/server.py`, commit `57a7df208fdc2362505835f670e53c66f3717c48`) aplicando la fórmula determinista `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [Kubernetes MCP (`7.094` tok)](../tools/kubernetes.md) · [AWS MCP (`2.266` tok)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
