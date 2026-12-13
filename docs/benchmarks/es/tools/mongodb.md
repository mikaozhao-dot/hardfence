# Benchmark de consumo de tokens de MongoDB MCP (`mongodb-js/mongodb-mcp-server`) y guía de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [简体中文](../../zh-CN/tools/mongodb.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de manera justa con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Entre los 7 servidores MCP de bases de datos evaluados en la Categoría 3, el oficial [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`mongodb-mcp-server@3.5.0`) juega en una categoría de peso aparte. Su catálogo completo registra **49 herramientas** que consumen **`34.827` tokens brutos por turno**, promediando **`711` tokens por herramienta**: más de **4×** la huella por herramienta de [PostgreSQL MCP](./postgresql.md) (`161` tok/herramienta) o [Redis MCP](./redis.md) (`154` tok/herramienta), y casi **18×** todo el servidor [BigQuery MCP](./bigquery.md) (`1.964` tok).

Inspeccionar el JSON Schema bruto serializado por `@modelcontextprotocol/server` explica por qué recortar docstrings apenas hace mella: el **`91,0 %` de todo el servidor (`31.700` de `34.827` tokens) vive dentro de `inputSchema`**, no en `description`. Incluso tras ejecutar `minify_tool_schema()`, MongoDB sigue pesando **`16.233` tokens/turno**, más que la mayoría de pilas multi-servidor completas. Solo el plegado completo en Capa 1 mediante `hardfence mcp-diet` reduce el catálogo a **`387` tokens/turno (`98,9 %` de reducción)**.

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | Catálogo completo `AllTools` de `npm mongodb-mcp-server@3.5.0` vía `McpServer.listTools()` |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído de [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`commit e4e0374936e6a3f087a88993513828a758cb71f4`) |
| **Herramientas expuestas** | **49** *(27 núcleo sin credenciales Atlas)* | MongoDB completo + Atlas + Atlas Local + Assistant (`49` > techo de `40` en Cursor) |
| **Huella bruta `tools/list`** | **34.827 tok/turno** | `2.228` tok descripción + **`31.700` tok `inputSchema` (91,0 %)** (`711` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **16.233 tok/turno** | `-53,4 %`, pero aún `>16k` tokens por ASTs `oneOf`/`anyOf` |
| **Plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 98,9 %** (micronúcleo fijo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Una sola herramienta `atlas-streams-build` pesa `5.495` tokens |

Nota sobre configuración en tiempo de ejecución: sin credenciales API de Atlas, `mongodb-mcp-server` registra `27` herramientas centrales de MongoDB por defecto; habilitar los conjuntos completos Atlas + Atlas Local + Assistant eleva el catálogo a `49` herramientas (`34.827` tokens) y supera el tope de 40 herramientas de Cursor.

---

## Desglose de Capa 1: megaherramientas Streams de 89 propiedades y AST profundos de consulta

En `mongodb-mcp-server`, solo seis herramientas concentran más del **64 % (`22.313` de `34.827` tokens)** de todo el catálogo:

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5.495** | 2.180 | `197` desc / `5.279` `inputSchema` | **89 propiedades anidadas**, **15 enums (62 valores)**, 5 esquemas `anyOf` multicloud (Kafka, Cluster, S3, Https, AWSKinesisDataStreams, Databricks OAuth) |
| `export` | **3.590** | 954 | `19` desc / `3.556` `inputSchema` | `oneOf` `exportTarget` incrusta el AST completo de `find` + pipeline `aggregate` + `$vectorSearch` (profundidad JSON `21`, lógica `11`) |
| `explain` | **3.578** | 1.017 | `56` desc / `3.507` `inputSchema` | `oneOf` `method` incrusta AST completo de `find` + `aggregate` + `count` + `$vectorSearch` (`35` props, profundidad JSON `21`) |
| `atlas-streams-manage` | **3.440** | 1.820 | `107` desc / `3.314` `inputSchema` | **79 propiedades**, **11 enums (45 valores)**, 5 bloques `anyOf` para ciclo de vida, autoescalado, checkpoints y DLQ |
| `create-index` | **3.311** | 941 | `9` desc / `3.285` `inputSchema` | **27 propiedades**, `4` enums (`11` valores), ramas `oneOf` para índices clásicos frente a Atlas Search / Vector Search (`depth 14`) |
| `aggregate` | **2.899** | 595 | `13` desc / `2.869` `inputSchema` | `22` propiedades, uniones completas de etapas `$vectorSearch` + `$search` (`depth 14`) |

Analizar estas cifras revela tres hechos críticos para producción:
1. **La caché de prompts es frágil con `34.827` tokens**: Si montas MongoDB junto a una pila modesta ([PostgreSQL MCP](./postgresql.md), [Redis MCP](./redis.md) y GitHub), cualquier expiración TTL de 5 minutos, creación de subagentes o reconexión MCP dispara un fallo masivo de caché; además, con `49` herramientas expuestas, la dilución de atención aumenta las alucinaciones de parámetros dentro de `aggregate` y `create-index`.
2. **La minificación sola no salva a MongoDB**: Incluso tras podar todas las descripciones redundantes (`16.233` tokens minificados), las uniones Zod-a-JSON-Schema `oneOf`/`anyOf` de MongoDB pesan casi la mitad que toda nuestra referencia de estación de 5 servidores (`193` herramientas = `99.331 -> 387` tok/turno, `99,6 %` de reducción). El plegado perezoso por turno es obligatorio.
3. **Podar conjuntos ayuda incluso antes de plegar**: Si nunca utilizas Atlas Streams ni aprovisionamiento de clústeres Atlas, deshabilitar esos conjuntos recorta la superficie de `49` a `27` herramientas base antes de plegar `find`/`aggregate`/`explain` a `387` tokens.

---

## Desglose de Capa 2: documentos BSON sin proyección y árboles de `explain`

La flexibilidad sin esquema de MongoDB crea trampas peligrosas en **Capa 2 (`tools/call`)** incluso cuando existe `responseBytesLimit` en varios esquemas:

1. **`find` y `aggregate` sin proyección**: Los documentos reales suelen incluir arrays incrustados, registros de auditoría, webhooks de Stripe o embeddings vectoriales. Llamar a `find` sin `projection` explícito ni `limit` ajustado devuelve documentos EJSON de varios kilobytes por registro.
2. **Muestreo polimórfico en `collection-schema`**: Ejecutar `collection-schema` con un `sampleSize` alto sobre colecciones heterogéneas produce árboles de tipos enormes con decenas de subcampos opcionales.
3. **`explain` con verbosidad `allPlansExecution`**: Pedir `allPlansExecution` devuelve los árboles completos del plan ganador y de todos los planes rechazados, rangos de índices y estadísticas de etapa.
4. **Cargas accidentales con `export`**: Volcar exportaciones grandes al contexto del modelo en lugar de usar archivos acotados o `responseBytesLimit` supera rápidamente `16KB–50KB`.

### Lista práctica de mitigación para MongoDB
- **Pasa siempre `projection`, `limit` y `responseBytesLimit`**: Restringe `find` y `aggregate` (`$project`, `$limit`) a los campos exactos necesarios.
- **Mantén bajo `sampleSize` en `collection-schema`**: Muestrea `10–25` documentos primero antes de inspeccionar casos atípicos.
- **Usa por defecto `queryPlanner` o `executionStats` en `explain`**: Reserva `allPlansExecution` solo para regresiones activas de selección de índices.
- **Activa salvaguardas de Capa 2**: Mantén el límite de truncamiento `>16KB` de `hardfence mcp-diet` como techo estricto, o apila `Terse` al iterar arrays homogéneos repetitivos de documentos BSON.

---

## 6 soluciones de reducción de tokens MCP comparadas para pilas MongoDB

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % de reducción inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero proxy local en entornos exclusivamente Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial (`--shrinkfit` >20k chars) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Oculta `inputSchema` Zod profundo + soporte HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon Go compilado + Web UI | Supera topes 40/128 + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Mantiene MongoDB (34k tok) fuera de espacios no-BD |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; 40 %–80 %+ en arrays JSON | Proxy transparente `stdio` en Python (`terse-mcp`) | Deduplica arrays BSON/EJSON repetitivos sin pérdida |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **98,9 %** en MongoDB (`34.827 -> 387`); **99,6 %** en pila de 5 servidores (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Plegado BM25 `<0.2ms` + truncamiento `16KB` + `token-autopsy` |

### Compromisos arquitectónicos honestos
- **Anthropic `defer_loading` / Tool Search** difiere limpiamente los `49` esquemas de MongoDB dentro de Claude Code y la API de Anthropic sin procesos locales, pero no sirve en Cursor, Codex CLI ni Antigravity y deja sin comprimir salidas `find`/`aggregate` sin proyección.
- **Atlassian `mcp-compressor`** colapsa el muro de `31.700` tokens de `inputSchema` de `mongodb-mcp-server` tras `get_tool_schema` + `invoke_tool` tanto en `stdio` como en Streamable HTTP/OAuth, aunque introduce dependencias compiladas Rust/PyO3/napi-rs y carece de autopsia de facturación sin conexión.
- **`mcpproxy-go`** indexa las `49` herramientas por BM25 superando el techo de 40 en Cursor y aplicando cuarentena TPA, a costa de mantener un daemon Go persistente y Web UI.
- **MetaMCP** permite aislar MongoDB en un espacio `"NoSQL-Ops"` en Docker/Node.js para que las sesiones cotidianas paguen `0` tokens de MongoDB, aunque dentro de ese espacio los `34.827` tokens siguen cargándose de inicio salvo que se combine con plegado por turno.
- **Terse** (`terse-mcp`) brilla en Capa 2 cuando `find` o `aggregate` devuelven arrays homogéneos de documentos (`__terse_table__`), pero no puede reducir por sí solo los `34.827` tokens iniciales de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** recorta `mongodb-mcp-server` de `34.827` a `387` tokens/turno (`98,9 %` de reducción) sin dependencias externas y con cero llamadas de red verificadas por AST. **Compromisos honestos:** hoy `hardfence` es solo `stdio` (sin Web UI ni proxy remoto Streamable HTTP u OAuth), requiere Python `3.11+` y aplica un techo estricto de truncamiento `>16KB` en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

```bash
# 1. Comprobar si MongoDB corre en modo núcleo de 27 herramientas o Atlas completo de 49
uvx hardfence mcp-audit

# 2. Revisar sesiones históricas en busca de fallos de caché y picos BSON en Capa 2
uvx hardfence autopsy --days 7
```

- **Plegado obligatorio en Capa 1**: Nunca dejes `34.827` tokens (`49` herramientas) sin plegar en `.mcp.json`; pliega con `hardfence mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` o `defer_loading`.
- **Desactiva conjuntos Atlas sin usar + exige proyecciones**: Retira Atlas Streams si no los usas y exige `projection` + `limit` + `responseBytesLimit` en cada llamada `find`/`aggregate`.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `mongodb-mcp-server` pesa 34.827 tokens, mucho más que PostgreSQL o Redis?
A diferencia de [PostgreSQL MCP](./postgresql.md) (`1.286` tok) o [Redis MCP](./redis.md) (`8.328` tok, mayormente docstrings), `mongodb-mcp-server` empaqueta **`31.700` tokens (`91,0 %`) dentro de ASTs `inputSchema` profundamente anidados**: `atlas-streams-build` consume por sí sola `5.495` tokens en `89` propiedades y `15` enums, mientras `export` (`3.590` tok) y `explain` (`3.578` tok) incrustan uniones completas `find`/`aggregate`/`$vectorSearch` en ramas `oneOf`.

### 2. ¿Basta minificar el esquema para resolver el consumo de MongoDB MCP?
No. Incluso tras eliminar espacios y descripciones con `minify_tool_schema()`, MongoDB sigue consumiendo **`16.233` tokens/turno** (`49` herramientas), superando aún el techo de 40 herramientas de Cursor y consumiendo ~42× más tokens que el micronúcleo plegado de `387` tokens de `hardfence mcp-diet`.

### 3. ¿Expone `mongodb-mcp-server` siempre 49 herramientas?
`49` herramientas (`34.827` tokens) corresponde al catálogo completo `AllTools` con Atlas, Atlas Local y Assistant. Si omites credenciales API de Atlas, se registran `27` herramientas básicas por defecto, que siguen incluyendo esquemas pesados como `export`, `explain`, `create-index` y `aggregate` muy beneficiados por el plegado.

### 4. ¿Cómo evito que `find` y `aggregate` desborden mi ventana de contexto?
Especifica siempre `projection` (o `$project`), `limit` y `responseBytesLimit` en las consultas, mantén activado el tope de truncamiento `16KB` de `hardfence mcp-diet` y apila `Terse` si necesitas compresión sin pérdida en arrays homogéneos grandes.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de PostgreSQL MCP](./postgresql.md)
- [Benchmark de Redis MCP](./redis.md)
- [Benchmark de Supabase MCP](./supabase.md)
