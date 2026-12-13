**Idiomas:** [English](../../en/tools/linear.md) | [简体中文](../../zh-CN/tools/linear.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de coste de tokens de Linear MCP: por qué 198 herramientas queman 77.477 tokens/turno y cómo recortarlo un 99,5 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de manera imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites propios de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

Conectar un agente de código con IA directamente a Linear convierte el triaje de sprints, el desglose de incidencias, el seguimiento de lanzamientos y la actualización de documentación técnica en un flujo cerrado. Sin embargo, cuando los equipos conectan el popular servidor `@tacticlaunch/mcp-linear` a Claude Code, Cursor, Codex CLI o Antigravity, se topan de inmediato con dos sorpresas costosas: **cada turno conversacional arranca con 77.477 tokens de sobrecarga estática de esquema `tools/list`**, y los clientes con límites estrictos de herramientas —como el techo de 40 en Cursor y el límite de 128 funciones en OpenAI/VS Code— rechazan o truncan silenciosamente el catálogo antes de consultar una sola incidencia.

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** Sonda `stdio` local (`mcp_probe.probe_server`): `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (idéntica en cada benchmark de esta matriz)
- **Nota sobre variantes del servidor:** Las mediciones siguientes cubren `@tacticlaunch/mcp-linear` (`198` herramientas). Alternativas más ligeras o alojadas presentan huellas muy distintas: [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) expone solo `5` herramientas básicas de incidencias, mientras que el MCP oficial alojado de Linear corre por HTTP remoto en `https://mcp.linear.app/mcp`.

| Métrica | Valor | Notas |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **198** | Supera el límite de 40 herramientas de Cursor (4,95x) y el de 128 de OpenAI/VS Code (1,55x) |
| **Peso de esquema sin procesar (`raw_tokens`)** | **77.477** tok/turno | `583.744` bytes JSON UTF-8 sin procesar enviados en el Turno 1 antes de la entrada del usuario |
| **Peso medio (`avg_tokens_per_tool`)** | **391** tok/herramienta | Impulsado por esquemas de respuesta más que por prosa |
| **Peso minificado (`minified_tokens`)** | **29.473** tok/turno | `-62,0 %` vía `minify_tool_schema()`, aunque deja 198 herramientas en `tools/list` |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-99,5 %** | `77.477 -> 387` tokens/turno |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Solo `outputSchema` representa el `50,3 %` del peso sin procesar |

Para poner `77.477` tokens/turno en perspectiva: en una estación de trabajo de referencia de 5 servidores creativos/desarrollo (`davinci-resolve` `37` herramientas / `39.780` tok, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471`), cinco servidores completos suman **193 herramientas = 99.331 tok/turno** (`387` tok/turno plegado, `-99,6 %`). Montar `@tacticlaunch/mcp-linear` por sí solo consume el **78 % de todo ese presupuesto de cinco servidores** y cuadruplica un servidor `comfy-mcp` aislado (`39` herramientas ≈ `19.341` tok/turno).

---

## Por qué Linear quema 77.477 tokens/turno: desglose de costes en dos capas

### Capa 1: inflación del esquema `tools/list` y duplicación de metadatos

Inspeccionar la carga útil bruta `tools/list` de `@tacticlaunch/mcp-linear` revela un culpable poco habitual. La mayoría de servidores MCP inflados sufren por docstrings multipárrafo; en `@tacticlaunch/mcp-linear`, las descripciones suman apenas **2.749 tokens** en las 198 herramientas (~14 tokens por herramienta). La explosión real de `77.477` tokens procede de tres fuentes estructurales:

1. **`outputSchema` en 198/198 herramientas (`38.938` tokens — `50,3 %` del peso sin procesar):** Cada herramienta declara un verboso `outputSchema` JSON describiendo objetos anidados de retorno, estados y marcas temporales, aunque los bucles estándar de llamada a herramientas en LLM inspeccionan sobre todo `inputSchema` para rellenar argumentos.
2. **`annotations` en 198/198 herramientas (`5.435` tokens — `7,0 %` del peso sin procesar):** Cada herramienta repite bloques `readOnlyHint`, `destructiveHint`, `idempotentHint` y `openWorldHint`. Juntos, `outputSchema` + `annotations` consumen **44.373 tokens (`57,3 %`)** antes de definir un solo parámetro de entrada.
3. **Dispersión en 19+ dominios y árboles de filtros profundos (`24`+ superficies administrativas):** El catálogo abarca `Issue` (`33` herramientas), `Project` (`18`), `Customer` (`14`), `Document` (`13`), `Initiative` (`13`), `Team` (`12`), `OAuth` (`10`, incluyendo `linear_createManagedOAuthApplication` y rotación de secretos), `Cycle` (`7`), `Webhook` (`6`), `Roadmap` (`5`), `Release` / `ReleasePipeline` y `AuditEvents`. La mayoría de sesiones de código tocan 4–6 herramientas de incidencias/comentarios, pero cada turno paga por administración OAuth y CRUD de clientes.

#### Las 5 herramientas más pesadas en `@tacticlaunch/mcp-linear`

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Factor estructural principal |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2.098** | **731** | Esquema de `7.305` bytes que incrusta un objeto `dates` de 7 ramas (`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`), cada una repitiendo subesquemas `{after, before, on}` |
| 2 | `linear_updateDocument` | **1.134** | **455** | Espejo completo de `outputSchema` + metadatos multicampo de documento y parámetros de cuerpo Markdown |
| 3 | `linear_createManagedOAuthApplication` | **1.016** | **556** | Matrices de ámbitos OAuth administrativos, validación de URI de retorno y contrato verboso de salida |
| 4 | `linear_createDocument` | **971** | **380** | Campos anidados de enlace proyecto/iniciativa/equipo más `outputSchema` completo del documento |
| 5 | `linear_getDocuments` | **920** | **301** | Paginación, predicados de filtro y `outputSchema` anidado de lista de documentos |

¿Por qué el **Prompt Caching** del proveedor no borra este coste? Aunque la caché descuenta turnos rápidos consecutivos, los flujos de ingeniería rompen repetidamente el TTL de 5 minutos: cambiar de rama, esperar ejecuciones de CI o suites locales de pruebas, lanzar subagentes (cada uno arrancando en frío el prefijo de `77.477` tokens) o alcanzar compactación de contexto fuerzan cargas completas sin caché o recargos de escritura. Peor aún, `198` esquemas activos permanecen dentro de la ventana de atención del modelo, diluyendo la precisión de parámetros y rompiendo los topes de cliente (`40` en Cursor, `128` en OpenAI/VS Code).

### Capa 2: bola de nieve en respuestas `tools/call`

En cuanto el agente consulta incidencias o documentos, **toma el control la Capa 2**. Llamadas sin acotar a `linear_searchIssues`, `linear_getIssues`, `linear_getProjectIssues` o `linear_getDocuments` devuelven matrices JSON ricas derivadas de GraphQL —con descripciones Markdown completas, objetos anidados de asignado/creador, metadatos de estado, matrices de etiquetas e historiales de comentarios. Cada carga añadida a la transcripción **se repite en cada turno posterior** hasta la compactación. Incluso una secuencia modesta de tres llamadas (`searchIssues` -> `getIssueById` -> `getComments`) puede añadir `15.000–40.000` tokens de historial persistente.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP

Elegir la mitigación adecuada depende de tu mezcla de clientes MCP, transporte (`stdio` frente a HTTP alojado) y de si predominan esquemas de Capa 1 o cargas JSON de Capa 2 en tu factura:

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code en servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Atado a API Anthropic y Claude Code (sin Cursor, Codex CLI ni Antigravity); sin compresión de respuestas en Capa 2 |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20.000 chars) | **70 %–97 %** de reducción inicial | Dependencias binarias nativas Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación de sesiones ni análisis de colapsos de caché |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena contra Tool Poisoning Attack (TPA) y SARIF | Alta reducción inicial BM25 (supera topes 40/128) | Daemon persistente + flujo de aprobación de cuarentena añaden peso operativo; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Aísla servidores en Namespaces/Workspaces con interruptores por herramienta y puntos finales unificados | Depende de partición/interruptores manuales | Exige Docker/Node.js + BD; sin plegado BM25 automático por turno dentro de un Workspace; README señala retrasos de mantenimiento |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`, verificada ida y vuelta) + deltas entre llamadas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | **No pliega esquemas de Capa 1** (las 198 herramientas de Linear y `77.477` tokens siguen al inicio salvo apilamiento con plegador de Capa 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) vía Okapi BM25 `<0.2ms` + `minify_tool_schema()` + límite `16KB` + `token-autopsy` | **99,5 %** en Linear (`77.477 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (sin Web UI, Streamable HTTP ni proxy OAuth para `mcp.linear.app/mcp`); exige **Python >=3.11**; **truncamiento duro a `16KB` (`16.384 B`)** en lugar de serialización sin pérdida estilo Terse |

### Dónde superan las alternativas a `hardfence` en Linear

Conviene ser pragmático con los límites de transporte y capacidad:
- Si tu equipo se conecta al **HTTP MCP oficial alojado de Linear (`https://mcp.linear.app/mcp`)** con OAuth en lugar de `stdio` local (`npx @tacticlaunch/mcp-linear`), `hardfence` no puede proxificarlo hoy porque `mcp-diet` es estrictamente solo `stdio`. Usa **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** o **Anthropic `defer_loading`** (si es solo Claude).
- Si mantienes `@tacticlaunch/mcp-linear` sobre `stdio` y lanzas consultas pesadas `linear_searchIssues` donde truncar a `16KB` cortaría incidencias finales, **apila Terse debajo de un plegador de Capa 1** (`mcp-diet` o `mcp-compressor`) para comprimir sin pérdida claves JSON repetidas en un `40 %–80 %+`.

---

## Autoauditoría CLI de 60 segundos y guía de decisión

Mide tu configuración MCP viva sin conexión antes de cambiar nada:

```bash
# 1. Auditoría de solo lectura de servidores MCP stdio locales configurados (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Atribuye los últimos 7 días de gasto de sesión (esquemas vs. cargas de herramientas vs. caducidad de caché)
uvx hardfence autopsy --days 7
```

**Guía práctica de decisión para Linear:**
1. **¿Solo necesitas lectura/creación/comentario básico de incidencias?** Valora cambiar del servidor `@tacticlaunch/mcp-linear` de 198 herramientas a `jerhadf/linear-mcp-server` de 5 herramientas, o desactivar dominios administrativos sin uso (OAuth/Customers/Initiatives) mediante interruptores por herramienta de **MetaMCP**.
2. **¿Necesitas toda la superficie de 198 herramientas dentro de Cursor u OpenAI/VS Code (límites `40` / `128`)?** Envuelve `@tacticlaunch/mcp-linear` tras **`hardfence mcp-diet`**, **`mcpproxy-go`** o **`mcp-compressor`** para colapsar `198` herramientas (`77.477` tok) en `2` herramientas de descubrimiento/invocación (`387` tok bajo `mcp-diet`, `-99,5 %`).
3. **¿Usas el punto final alojado HTTP/OAuth de Linear (`mcp.linear.app/mcp`)?** Elige **`mcp-compressor`** o **`mcpproxy-go`** (o **`defer_loading: true`** en Claude Code).

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué Linear MCP choca con el límite de 40 herramientas de Cursor y el de 128 funciones de OpenAI?
`@tacticlaunch/mcp-linear` registra `198` herramientas distintas en `19+` dominios de producto (desde incidencias y ciclos hasta aplicaciones OAuth gestionadas y necesidades de clientes). Eso supera casi `5x` el techo de `40` herramientas de Cursor y en `70` herramientas el límite de `128` funciones de OpenAI/VS Code. Envolver el servidor en un proxy perezoso BM25 (`hardfence mcp-diet`, `mcpproxy-go` o `mcp-compressor`) presenta solo `2–5` metaherramientas al cliente, sorteando esos límites sin pérdida de acceso.

### 2. ¿Por qué `outputSchema` es responsable de más de la mitad del peso en tokens de Linear MCP?
En nuestra sonda local de `@tacticlaunch/mcp-linear`, las `198/198` herramientas incluyen definiciones completas JSON `outputSchema` que suman `38.938` tokens (`50,3 %` de la carga de `77.477` tokens), además de `5.435` tokens de `annotations` (`7,0 %`). Como la invocación estándar MCP solo valida argumentos contra `inputSchema`, eliminar `outputSchema` y `annotations` mediante `minify_tool_schema()` recorta el 62 % (`77.477 -> 29.473`), aunque plegar las `198` herramientas detrás de `mcp_discover` + `mcp_invoke` (`387` tokens) sigue siendo necesario para borrar el impuesto restante de `29k` por turno.

### 3. ¿Cuestan también 77.477 tokens `jerhadf/linear-mcp-server` o `https://mcp.linear.app/mcp`?
No. La cifra de `77.477` tokens corresponde específicamente a `@tacticlaunch/mcp-linear` (`198` herramientas) sondeado en local. `jerhadf/linear-mcp-server` expone únicamente `5` herramientas núcleo, y el servidor oficial de Linear en `https://mcp.linear.app/mcp` usa Streamable HTTP remoto con una superficie oficial más acotada. Ejecuta siempre `uvx hardfence mcp-audit` sobre tu propia configuración para verificar tu variante exacta.

### 4. ¿Puedo usar `hardfence` con el MCP HTTP oficial alojado de Linear?
No directamente hoy. El proxy `mcp-diet` de `hardfence` es solo `stdio` y requiere Python `>=3.11` lanzando comandos locales (`npx -y @tacticlaunch/mcp-linear`). Para puntos finales remotos HTTP/OAuth como `https://mcp.linear.app/mcp`, utiliza Atlassian Labs `mcp-compressor`, `mcpproxy-go` o Anthropic `defer_loading` nativo.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [Jira MCP (`22.490` tok)](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
