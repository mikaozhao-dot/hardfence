# Benchmark de consumo de tokens de BigQuery MCP (`googleapis/mcp-toolbox`) y guía de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [简体中文](../../zh-CN/tools/bigquery.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de forma imparcial con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

La herramienta oficial de Google Cloud [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (configuración predefinida `bigquery.yaml`) adopta un enfoque disciplinado para el diseño de esquemas en Capa 1. A lo largo de **`9` herramientas analíticas y de catálogo**, su huella bruta `tools/list` es de apenas **`1.964` tokens por turno**, con bloques `description` de nivel superior que suman solo **`144` tokens en todo el servidor**. Plegar BigQuery tras `hardfence mcp-diet` reduce el gasto del turno 1 en un **`80,3 %`** (`1.964 -> 387` tokens/turno).

Sin embargo, cualquiera que haya conectado un agente de IA a un almacén de datos Google BigQuery en producción sabe que `1.964` tokens en Capa 1 rara vez provocan el susto en la factura. **La Capa 2 (respuestas de `tools/call`) domina el gasto de tokens en BigQuery MCP**: una única llamada a `get_table_info` sobre una tabla ancha de eventos con campos anidados `RECORD`/`STRUCT`, o un volcado sin acotar de `list_table_ids` / `execute_sql`, inyecta habitualmente **10×–50×** más tokens que todo el catálogo de Capa 1.

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `BigQuery MCP (googleapis/mcp-toolbox)` | Conjunto preconfigurado de BigQuery (`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`) |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído de [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`commit a06773c5df4df550eec0bc52e43f3d336a70c5b5`) |
| **Herramientas expuestas** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **Huella bruta `tools/list`** | **1.964 tok/turno** | `144` tok de descripción + `1.660` tok de `inputSchema` (`218` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **1.529 tok/turno** | `-22,1 %` (las descripciones ya eran mínimas) |
| **Plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 80,3 %** (micronúcleo fijo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Compact` | Esquemas ligeros en Capa 1; **domina la Capa 2 (`RECORD`/`STRUCT` y filas SQL)** |

---

## Desglose de Capa 1: esquemas compactos de BI y ML (`1.964` tokens)

A diferencia de [Redis MCP](./redis.md) (`57,2 %` de prosa) o [MongoDB MCP](./mongodb.md) (`34.827` tok de ASTs), `googleapis/mcp-toolbox` mantiene descripciones concisas (`144` tok en total entre 9 herramientas) y concentra el `84,5 %` (`1.660` tok) en parámetros analíticos tipados dentro de `inputSchema`:

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | `27` desc / `498` `inputSchema` | 6 propiedades multidimensionales de análisis de contribución BigQuery ML (`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | `20` desc / `267` `inputSchema` | 8 propiedades de filtrado Dataplex/catálogo (`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize`, etc.) |
| `ask_data_insights` | **217** | 151 | `36` desc / `163` `inputSchema` | Prompt analítico conversacional + array `table_references` |
| `forecast` | **202** | 202 | `12` desc / `174` `inputSchema` | Parámetros de series temporales BigQuery ML (`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | `8` desc / `158` `inputSchema` | Filtros `project`, `dataset`, `limit` y `prefix` |

Las cuatro herramientas restantes —`list_dataset_ids` (`155` tok), `get_table_info` (`127` tok), `execute_sql` (`118` tok) y `get_dataset_info` (`112` tok)— son notablemente ligeras. Un detalle práctico: **plegar `bigquery` con `hardfence mcp-diet` recorta el `80,3 %` (`1.964 -> 387` tokens/turno)**, lo que resulta rentable de inmediato cuando BigQuery comparte `.mcp.json` con servidores de nube, navegador o bases de datos (como referencia, la pila de estación de 5 servidores baja `193` herramientas de `99.331 -> 387` tok/turno, `-99,6 %`).

---

## Desglose de Capa 2: por qué el gasto de BigQuery MCP explota en tiempo de ejecución

En almacenes BigQuery, la **Capa 2 (respuestas de `tools/call`)** es el verdadero devorador de presupuesto:

1. **Esquemas de tabla anidados `RECORD` / `STRUCT` (`get_table_info`)**: Las tablas empresariales de BigQuery (exportaciones GA4, facturación, telemetría) definen con frecuencia **100–400+ columnas con subcampos anidados `RECORD` (`REPEATED` / `STRUCT`)**. Llamar a `get_table_info` devuelve el árbol completo de esquema JSON —nombres, campos anidados, descripciones, modos y particionado—, consumiendo fácilmente `15KB–80KB` por tabla.
2. **Conjuntos de datos con miles de tablas (`list_table_ids` / `search_catalog`)**: Llamar a `list_table_ids` sin `limit` ni `prefix` estricto (especialmente en tablas particionadas por fecha `events_YYYYMMDD`) o a `search_catalog` sin un `pageSize` pequeño inunda el contexto con miles de identificadores.
3. **Resultados analíticos anchos (`execute_sql`)**: Lanzar `execute_sql` sin ejecutar primero `dry_run: true` —o devolver agregaciones anchas sin `LIMIT`— introduce tanto inflación de tokens como riesgo de coste por bytes escaneados en BigQuery.

### Lista práctica de mitigación para BigQuery
- **Ejecuta primero `execute_sql(..., dry_run=true)`**: BigQuery MCP expone explícitamente un booleano `dry_run` en `execute_sql`; valida sintaxis SQL y bytes estimados antes de ejecutar.
- **Consulta `INFORMATION_SCHEMA.COLUMNS` con `SELECT column_name, data_type` en lugar de `get_table_info` ciego en megatablas**: Filtra por prefijo o columnas de nivel superior cuando solo necesites unos pocos campos anidados.
- **Pasa siempre `prefix` + `limit` en `list_table_ids` y `pageSize` en `search_catalog`**: Evita que tablas particionadas `events_2026*` inunden el turno 2.
- **Protege las cargas de Capa 2**: Apóyate en el límite de truncamiento `>16KB` de `hardfence mcp-diet` como cortacircuitos de seguridad, y apila `Terse` (`__terse_table__`) si tu flujo extrae tablas analíticas multifila por debajo de 50KB que requieran deduplicación sin pérdida.

---

## 6 soluciones de reducción de tokens MCP comparadas para pilas BigQuery

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % inicial en catálogos grandes | Integrado (`defer_loading: true`), 0 procesos extra | Cero procesos adicionales para analítica solo en Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial (`--shrinkfit` >20k chars) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Gran encaje si ejecutas `mcp-toolbox` sobre Streamable HTTP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon Go compilado + Web UI | Soporta HTTP/SSE remoto + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Aísla herramientas `"BI / Warehouse"` en un espacio dedicado |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; **40 %–80 %+ en filas tabulares** | Proxy transparente `stdio` en Python (`terse-mcp`) | **Mayor ROI en Capa 2 para JSON de `execute_sql` y `get_table_info`** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **80,3 %** en BigQuery (`1.964 -> 387`); **99,6 %** en pila de 5 servidores (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Plegado BM25 sin deps + tope `16KB` + `token-autopsy` |

### Compromisos arquitectónicos honestos
- **Anthropic `defer_loading` / Tool Search** difiere las herramientas ML/BI de BigQuery dentro de Claude Code sin proxy, pero es exclusivo de Anthropic y no comprime respuestas anchas de `execute_sql` ni `get_table_info`.
- **Atlassian `mcp-compressor`** resulta especialmente atractivo si despliegas `googleapis/mcp-toolbox` como servicio remoto Streamable HTTP / OAuth (`--shrinkfit` recorta además respuestas >20.000 chars), aunque añade dependencias compiladas Rust/PyO3 y carece de análisis forense sin conexión.
- **`mcpproxy-go`** funciona tanto en despliegues `stdio` como HTTP/SSE remotos de `mcp-toolbox` con descubrimiento BM25 y cuarentena TPA, a costa de mantener un daemon Go persistente.
- **MetaMCP** aísla limpiamente BigQuery de espacios de ingeniería de software mediante Docker + Web GUI, aunque dentro del espacio activo no pliega esquemas ni comprime salidas SQL de Capa 2.
- **Terse** (`terse-mcp`) ataca el dolor real de BigQuery (**Capa 2**), deduplicando sin pérdida filas analíticas repetitivas de `execute_sql` y arrays anidados de `get_table_info` en `__terse_table__`, dejando intacta la Capa 1 salvo que se apile bajo un plegador de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** pliega `bigquery` junto a servidores locales `stdio` a `387` tokens/turno (`80,3 %` de reducción) y aplica un techo de truncamiento `>16KB`. **Compromisos honestos:** hoy `hardfence` es solo `stdio` (sin Web UI ni proxy remoto Streamable HTTP/OAuth para instancias `mcp-toolbox` alojadas), exige Python `3.11+` y trunca salidas `>16KB` con pistas de paginación en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

```bash
# 1. Medir sin conexión la huella de Capa 1 de BigQuery + MCP compañeros (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Comprobar si volcados execute_sql / get_table_info de Capa 2 dominan tu gasto
uvx hardfence autopsy --days 7
```

- **Si ejecutas `mcp-toolbox` por `stdio` local**: Agrupa BigQuery dentro de `hardfence mcp-diet` (`1.964 -> 387` tok/turno, `80,3 %` de reducción) para obtener plegado en Capa 1 + límite de seguridad `>16KB`, y apila opcionalmente **Terse** para comprimir `execute_sql` tabular sin pérdida.
- **Si conectas a un endpoint remoto Streamable HTTP `mcp-toolbox`**: Elige **Atlassian `mcp-compressor`** o **`mcpproxy-go`**, ya que `hardfence` actualmente solo admite transporte `stdio`.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué BigQuery MCP tiene la etiqueta `Compact` con 1.964 tokens si las facturas en data warehouse son tan altas?
Porque `bigquery.yaml` en `googleapis/mcp-toolbox` mantiene las cadenas `description` en apenas `144` tokens entre `9` herramientas (`1.964` tokens brutos en total). El gran consumo de tokens en BigQuery ocurre en **Capa 2 (`tools/call`)** cuando `get_table_info` vuelca columnas anidadas `RECORD`/`STRUCT` o `execute_sql` devuelve tablas analíticas anchas.

### 2. ¿Cuál es la mejor práctica SQL para ahorrar tokens en BigQuery MCP?
Pasa `dry_run: true` en `execute_sql` antes de lanzar consultas exploratorias, evita `SELECT *` sobre tablas `RECORD` anchas y consulta `INFORMATION_SCHEMA.COLUMNS` con filtros estrechos `WHERE table_name = ...` en lugar de descargar árboles `get_table_info` de 400 columnas innecesariamente.

### 3. ¿Funciona `mcp-diet` si ejecuto `googleapis/mcp-toolbox` sobre Streamable HTTP remoto?
No: `hardfence mcp-diet` soporta únicamente transporte `stdio` por ahora. Si tu instancia `mcp-toolbox` corre de forma remota sobre Streamable HTTP u OAuth, utiliza **Atlassian `mcp-compressor`** o **`mcpproxy-go`**, o bien lanza `mcp-toolbox --stdio` localmente detrás de `mcp-diet`.

### 4. ¿Conviene combinar un plegador de Capa 1 con `Terse` para analítica en BigQuery?
Sí, si devuelves con frecuencia 20–100+ filas uniformes desde `execute_sql`. Apilar `Terse` (`__terse_table__`) en Capa 2 con un plegador de Capa 1 (`mcp-diet` / `mcp-compressor`) resuelve tanto el esquema de `1.964` tokens como las claves repetidas en filas analíticas.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de PostgreSQL MCP](./postgresql.md)
- [Benchmark de MySQL MCP](./mysql.md)
- [Benchmark de MongoDB MCP](./mongodb.md)
