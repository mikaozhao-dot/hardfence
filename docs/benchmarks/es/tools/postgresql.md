# Benchmark de consumo de tokens de PostgreSQL MCP (`crystaldba/postgres-mcp`) y guía de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [简体中文](../../zh-CN/tools/postgresql.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de manera imparcial con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Conectar Claude Code, Cursor, Codex CLI o Antigravity a PostgreSQL mediante [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) transforma al asistente de programación en un verdadero socio de diagnóstico de bases de datos en lugar de un generador ciego de SQL. En vez de adivinar si una migración provocará un escaneo secuencial, el agente puede inspeccionar definiciones de esquema, evaluar cobertura de índices con índices hipotéticos HypoPG, extraer puntos calientes de `pg_stat_statements` y ejecutar `EXPLAIN (ANALYZE, BUFFERS)` directamente dentro del IDE.

A diferencia de los servidores MCP SaaS o de nube inflados, `crystaldba/postgres-mcp` mantiene su superficie de esquema inicial sorprendentemente disciplinada (`1.286` tokens brutos en `8` herramientas). El verdadero detalle en flujos PostgreSQL es **dónde** cae realmente la factura de tokens: plegar `1.286` tokens hasta `387` tokens/turno con `hardfence mcp-diet` ahorra un `69,9 %` en Capa 1 al montarlo en una pila multi-servidor, pero **los planes de consulta de Capa 2 (`tools/call`), textos SQL de `pg_stat_statements` y volcados amplios de catálogo** pueden eclipsar todo el coste de esquema de Capa 1 en dos turnos.

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | MCP de diagnóstico y ajuste de índices (`src/postgres_mcp/server.py`) |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído de [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`) |
| **Herramientas expuestas** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **Huella bruta `tools/list`** | **1.286 tok/turno** | `311` tok de descripción + `825` tok de `inputSchema` (`161` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **899 tok/turno** | `-30,1 %` recortando principalmente prosa de `analyze_db_health` y `explain_query` |
| **Plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 69,9 %** (micronúcleo fijo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Compact` | Catálogo ligero en Capa 1; el riesgo principal reside en JSON de diagnóstico en Capa 2 |

Como contraste, el antiguo servidor archivado de una sola herramienta de Anthropic `@modelcontextprotocol/server-postgres` (solo `query`) mide apenas `42` tokens brutos: gasto inicial mínimo, pero sin análisis de índices, simulaciones HypoPG ni inspección de `pg_stat_statements`.

---

## Desglose de Capa 1: por qué `postgres-mcp` es compacto pero no trivial

Con `1.286` tokens repartidos en `8` herramientas (`161` tokens/herramienta), `crystaldba/postgres-mcp` evita la proliferación de herramientas y explosiones OpenAPI de cientos de propiedades que vemos en servidores como [MongoDB MCP](./mongodb.md) (`34.827` tokens) o [Supabase MCP](./supabase.md) (`10.500` tokens). Aun así, su peso de esquema se concentra fuertemente en dos herramientas orientadas a DBA:

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | `34` desc / `300` `inputSchema` | `sql`, booleano `analyze` y array anidado `hypothetical_indexes` (tabla/columnas/método) para HypoPG |
| `analyze_db_health` | **238** | 60 | `177` desc / `40` `inputSchema` | Docstring de 177 tokens enumerando comprobaciones (`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`) |
| `get_top_queries` | **159** | 133 | `29` desc / `112` `inputSchema` | Parámetros `sort_by` y `limit` orientados a `pg_stat_statements` |
| `analyze_query_indexes` | **152** | 152 | `19` desc / `113` `inputSchema` | Array `queries` (profundidad 4), `max_index_size_mb` y enum `method` de 2 valores (`dta`, `llm`) |
| `get_object_details` | **132** | 132 | `14` desc / `99` `inputSchema` | `schema_name`, `object_name` y `object_type` |
| `analyze_workload_indexes` | **116** | 116 | `22` desc / `74` `inputSchema` | Asesor global de índices por carga (`max_index_size_mb`, enum `method`) |
| `list_objects` | **100** | 100 | `7` desc / `76` `inputSchema` | Filtro `schema_name` y `object_type` |
| `list_schemas` | **38** | 38 | `9` desc / `11` `inputSchema` | Enumerador de esquemas sin argumentos |

Destacan dos patrones de ingeniería claros:
1. **`explain_query` + `analyze_db_health` representan el 45,8 % del servidor (`589` de `1.286` tokens).** `analyze_db_health` se comprime con facilidad (`238 -> 60` tokens) porque el `74 %` de su peso es una lista de verificación en texto plano más que JSON Schema estructural. Por el contrario, `explain_query` carga `300` tokens del esquema anidado `hypothetical_indexes` (`depth 4`) para simular índices B-tree/GIN con HypoPG sin ejecutar `CREATE INDEX`.
2. **Economía en solitario frente a pila multi-servidor.** Ejecutar `crystaldba/postgres-mcp` totalmente aislado a `1.286` tokens ya es bastante económico, por lo que envolverlo solo ahorra `899` tokens/turno (`1.286 -> 387`). Sin embargo, los flujos reales rara vez montan Postgres solo: al emparejar `postgres-mcp` con [Redis MCP](./redis.md) (`8.328` tokens), [Supabase MCP](./supabase.md) (`10.500` tokens) o la pila residente de 5 servidores en estación (`193` herramientas = `99.331 -> 387` tok/turno, reducción del `99,6 %`), plegar todo el conjunto elimina otros `1.286` tokens en cada arranque en frío y fallo de caché.

---

## Desglose de Capa 2: dónde queman tokens realmente las sesiones de PostgreSQL MCP

Cuando un agente empieza a depurar una consulta lenta, la **Capa 2 (respuestas de `tools/call`)** pasa a ser el factor dominante de coste:

1. **Árboles anidados `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`**: Llamar a `explain_query` con `analyze: true` sobre consultas analíticas con múltiples joins devuelve nodos JSON profundamente anidados (`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, cadenas `Filter`). Un plan de 15 nodos genera habitualmente `6KB–25KB` de JSON que se reenvía en cada turno posterior.
2. **Cargas sin truncar de `pg_stat_statements` (`get_top_queries`)**: Los ORM en producción (Prisma, Drizzle, SQLAlchemy, Hibernate) generan sentencias `SELECT` de varios kilobytes con más de 80 columnas proyectadas y enormes cláusulas `IN ($1, $2, ...)`. Devolver las 10–20 consultas principales vía `get_top_queries` sin ajustar `limit` inunda la transcripción con SQL bruto y contadores de E/S.
3. **Catálogos empresariales amplios (`list_objects` / `get_object_details`)**: Ejecutar `list_objects` sobre un esquema `public` heredado con más de 300 tablas/vistas, o inspeccionar una tabla de eventos de 90 columnas con 18 índices parciales y claves foráneas mediante `get_object_details`, inyecta diccionarios JSON repetitivos muy densos.

### Lista práctica de mitigación para PostgreSQL
- **Acota `get_top_queries`**: Mantén `limit` entre `3` y `5` en lugar de `20+`, ordenando intencionadamente por `total_time` o `mean_time`.
- **Prueba índices HypoPG antes de `analyze: true`**: Ejecuta `explain_query` con `analyze: false` primero en consultas costosas para inspeccionar estimaciones del planificador antes de pagar tiempo de ejecución y telemetría verbosa `Buffers`.
- **Delimita `list_objects` por `schema_name` y `object_type`**: Nunca vuelques `public` sin filtros al depurar una única partición o vista materializada.
- **Protege salidas grandes en la capa de transporte**: Apóyate en el límite de truncamiento `>16KB` de `hardfence mcp-diet` (con pistas de paginación) o apila `Terse` al iterar árboles JSON repetitivos de `EXPLAIN`.

---

## 6 soluciones de reducción de tokens MCP comparadas para pilas PostgreSQL

Cuando PostgreSQL convive con servidores de desarrollo, nube o SaaS más pesados, seis soluciones reales abordan Capa 1 y Capa 2 con compromisos distintos:

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % de reducción inicial de esquema | Integrado (`defer_loading: true`), 0 procesos extra | Cero configuración de proxy local en Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % de reducción inicial | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Compresión ajustable + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon Go compilado + Web UI | Cuarentena contra Tool Poisoning Attack (TPA) y SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Aísla espacios de BD respecto a herramientas ajenas |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; 40 %–80 %+ en listas tabulares | Proxy transparente `stdio` en Python (`terse-mcp`) | Compresión sin pérdida `__terse_table__` en filas SQL amplias |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **69,9 %** en `postgres-mcp` (`1.286 -> 387`); **99,6 %** en pila de 5 servidores (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Plegado BM25 `<0.2ms` + análisis forense `token-autopsy` |

### Compromisos arquitectónicos honestos
- **Anthropic `defer_loading` / Tool Search** preserva los límites nativos de caché de prompts dentro de Claude Code y la Messages API sin subprocesos, pero no es portátil a Cursor, Codex CLI ni Antigravity, y no reduce cargas de Capa 2 de `EXPLAIN` o `pg_stat_statements`.
- **Atlassian `mcp-compressor`** soporta tanto `stdio` como puertas de enlace remotas Streamable HTTP/OAuth (`crates/mcp-compressor-core`), además de recorte opcional `--shrinkfit` por encima de 20.000 chars. Depende de enlaces compilados Rust/PyO3/napi-rs y no incluye autopsia de facturación sin conexión.
- **`mcpproxy-go`** combina descubrimiento BM25 con cuarentena TPA y escaneo SARIF opcional: útil si mezclas `postgres-mcp` con MCPs comunitarios no auditados, aunque mantener un daemon Go añade peso para un único desarrollador local.
- **MetaMCP** destaca en el aislamiento visual por Workspaces (por ejemplo, separar servidores de BD de producción respecto a herramientas frontend mediante Web GUI), pero requiere Docker + Node.js + base de datos de respaldo y no pliega esquemas por turno dentro de un espacio activo.
- **Terse** (`terse-mcp`) actúa estrictamente sobre Capa 2 mediante serialización sin pérdida `__terse_dict__` / `__terse_table__`, muy eficaz cuando `get_top_queries` o `list_objects` devuelven arrays homogéneos repetitivos, dejando intactos los esquemas `tools/list` salvo que se apile bajo un plegador de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** pliega `postgres-mcp` y cualquier servidor `stdio` comontado a un micronúcleo fijo de `387` tokens (`mcp_discover` + `mcp_invoke`) sin dependencias externas y con cero llamadas de red auditadas por AST. **Compromisos honestos:** actualmente `hardfence` es solo `stdio` (sin Web UI ni proxy remoto Streamable HTTP u OAuth), requiere Python `3.11+` y aplica un límite estricto de truncamiento `>16KB` con pistas de paginación en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

Antes de ajustar proxies, verifica cuánto gasto en tus sesiones PostgreSQL proviene de esquemas `tools/list` frente a planes de consulta `tools/call`:

```bash
# 1. Medir esquemas MCP stdio activos sin conexión (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Atribuir el gasto de los últimos 7 días (prefijo de esquemas frente a cargas de Capa 2)
uvx hardfence autopsy --days 7
```

- **Si `postgres-mcp` es tu único servidor montado** (`1.286` tokens): plegarlo en solitario ahorra `899` tokens/turno; es opcional salvo que lances cientos de subagentes breves. Céntrate sobre todo en `limit` dentro de `get_top_queries` y en protecciones `>16KB` o `Terse` para Capa 2.
- **Si `postgres-mcp` convive con servidores pesados** (como [MongoDB MCP](./mongodb.md), [Redis MCP](./redis.md), [Supabase MCP](./supabase.md) o pilas de navegador/desarrollo): envuelve todo tu `.mcp.json` con `hardfence mcp-diet` (o `mcp-compressor` / `defer_loading`) para amortizar las `8` herramientas diagnósticas de PostgreSQL dentro del micronúcleo de `387` tokens.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Merece la pena plegar `crystaldba/postgres-mcp` con `mcp-diet` si solo cuesta 1.286 tokens?
En solitario, plegar `1.286 -> 387` tokens ahorra un `69,9 %` (`899` tokens/turno), una cifra modesta frente a servidores de decenas de miles de tokens. En la práctica, rara vez se ejecuta PostgreSQL aislado: agrupar `postgres-mcp` dentro de un `.mcp.json` multi-servidor con `hardfence mcp-diet` permite compartir el único micronúcleo de `387` tokens junto a Redis, MongoDB, Supabase o herramientas dev a coste marginal cero en Capa 1.

### 2. ¿Por qué `explain_query` (351 tokens) pesa más que las demás herramientas PostgreSQL?
`explain_query` dedica `300` de sus `351` tokens a `inputSchema`, definiendo en particular el array `hypothetical_indexes` (`table`, `columns`, tipo de índice `using`) necesario para la extensión HypoPG de PostgreSQL, de modo que el agente simule índices antes de crearlos realmente.

### 3. ¿Cómo se compara `crystaldba/postgres-mcp` con el antiguo `@modelcontextprotocol/server-postgres` de Anthropic?
El archivado `@modelcontextprotocol/server-postgres` exponía una sola herramienta `query` (`42` tokens brutos), obligando al modelo a redactar a mano consultas sobre `pg_catalog` y `EXPLAIN`. `crystaldba/postgres-mcp` intercambia `1.286` tokens por `8` herramientas estructuradas de DBA (`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`), mejorando la fiabilidad diagnóstica mientras sigue siendo compacto.

### 4. ¿Qué provoca realmente las explosiones de tokens en sesiones PostgreSQL MCP?
Los resultados de Capa 2 en `tools/call`: árboles de ejecución sin truncar de `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`, sentencias SQL extensas generadas por ORM desde `get_top_queries` y volcados de `list_objects` o `get_object_details` en esquemas con cientos de tablas o columnas.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de MySQL MCP](./mysql.md)
- [Benchmark de SQLite MCP](./sqlite.md)
- [Benchmark de Supabase MCP](./supabase.md)
