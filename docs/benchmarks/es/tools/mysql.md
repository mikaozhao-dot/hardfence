# Benchmark de consumo de tokens de MySQL MCP (`benborla/mcp-server-mysql`) y análisis honesto de sobrecarga negativa

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [简体中文](../../zh-CN/tools/mysql.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de forma imparcial con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las métricas locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

La mayoría de los benchmarks de tokens MCP se centran en catálogos empresariales inflados de 50 o 100 herramientas. [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) demuestra exactamente la lección de ingeniería opuesta: **cuando un servidor MCP ya es ultraminimalista, envolverlo en solitario detrás de un proxy de plegado de esquemas aumenta tu factura de tokens.**

Medido directamente desde su definición en el código fuente (`index.ts` líneas 51–180), `benborla/mcp-server-mysql` expone **1 herramienta** (`mysql_query`) que consume apenas **`77` tokens brutos** por turno. Como `hardfence mcp-diet` expone un micronúcleo fijo de `387` tokens (`mcp_discover` + `mcp_invoke`), plegar `mysql` de forma aislada añade **`+310` tokens por turno (reducción del `-402,6 %`)**. La ingeniería honesta exige señalar explícitamente las configuraciones de ROI negativo y reservar el plegado de esquemas para paquetes multi-servidor o catálogos tipados más amplios como `googleapis/mcp-toolbox` (`mysql.yaml`, 11 herramientas).

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `MySQL MCP (benborla/mcp-server-mysql)` | Ejecutor SQL de solo lectura de herramienta única (`index.ts:51-180`) |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído de [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) (`commit b9c714e182422b9f18437242b80cf003adf1c7ea`) |
| **Herramientas expuestas** | **1** | `mysql_query` (parámetro único de cadena `sql`) |
| **Huella bruta `tools/list`** | **77 tok/turno** | `22` tok de descripción + `38` tok de `inputSchema` (`77` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **77 tok/turno** | Cambio `0 %` (ya es mínima por diseño) |
| **Plegado en solitario (`hardfence mcp-diet`)** | **387 tok/turno** | **-402,6 % (`+310` tok de sobrecarga si se envuelve solo)** |
| **Clasificación de sobrecarga** | `Compact` | Caso límite negativo para plegado aislado; vigilar resultados SQL de Capa 2 |

---

## Desglose de Capa 1: por qué el plegado aislado cuesta más que la exposición directa

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | `22` desc / `38` `inputSchema` | Única propiedad requerida de cadena `sql` (`depth 3`, `1` prop, `0` enums) |

Todo proxy de plegado de esquemas arrastra un coste base fijo distinto de cero (`387` tokens para `mcp-diet`, y esquemas envoltorio equivalentes para `mcp-compressor` o `mcpproxy-go`). Eso crea un punto matemático exacto de equilibrio:
- **Ejecutar `benborla/mcp-server-mysql` solo**: `mysql_query` sin proxy cuesta `77` tokens/turno; envolverlo aislado en `mcp-diet` cuesta `387` tokens/turno —**una pérdida neta de `310` tokens (`-402,6 %`)**, además de un viaje extra `mcp_discover` antes de lanzar la primera consulta. **Nunca pliegues en solitario un servidor de 1 herramienta y `77` tokens.**
- **Agrupar `mysql` dentro de una pila `.mcp.json` multi-servidor**: Cuando montas `mysql` junto a servidores más pesados —como [MongoDB MCP](./mongodb.md) (`34.827` tok), [Supabase MCP](./supabase.md) (`10.500` tok), [Redis MCP](./redis.md) (`8.328` tok) o la pila de estación de 5 servidores (`193` herramientas = `99.331 -> 387` tok/turno, `99,6 %` de reducción)— el micronúcleo de `387` tokens ya está amortizado por sus vecinos pesados. Añadir `mysql_query` al índice BM25 compartido suma **`0` tokens marginales en Capa 1**, ahorrando los `77` tokens en turnos que ni siquiera tocan MySQL.
- **Servidor MySQL alternativo tipado de 11 herramientas**: Por contraste, `googleapis/mcp-toolbox` ofrece `mysql.yaml` con `11` herramientas tipadas (`execute_sql`, `list_tables`, etc.), donde el esquema de Capa 1 entra en cuatro cifras y el plegado sí ofrece ahorro neto positivo.

---

## Desglose de Capa 2: dónde siguen quemando contexto los servidores MySQL MCP mínimos

Como `benborla/mcp-server-mysql` canaliza *toda* inspección de metadatos y lectura de datos a través de un único `mysql_query` genérico (sin parámetros dedicados `list_tables`, `describe_table` ni `limit` obligatorio en el esquema), **el 100 % del desperdicio real ocurre en Capa 2 (`tools/call`)**:

1. **Consultas `SELECT *` sin límite**: Sin un campo `limit` obligatorio en `inputSchema`, los agentes lanzan con frecuencia `SELECT * FROM orders` o `SELECT * FROM users` durante la exploración, volcando cientos de objetos JSON anchos en la transcripción.
2. **Volcados ruidosos de `INFORMATION_SCHEMA.COLUMNS`**: Al no existir una herramienta compacta `describe_table` (a diferencia de `get_object_details` en [PostgreSQL MCP](./postgresql.md) o `get_table_schema` en [SQLite MCP](./sqlite.md)), los modelos consultan `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...`, recibiendo decenas de columnas redundantes (`PRIVILEGES`, `CHARACTER_SET_NAME`, `COLLATION_NAME`, `EXTRA`, `GENERATION_EXPRESSION`) por cada columna de la base de datos.
3. **Claves JSON repetidas por fila**: Devolver 50 filas MySQL como array JSON de objetos repite cada nombre de columna 50 veces en texto plano durante cada turno posterior.

### Lista práctica de mitigación para MySQL
- **Proyecta `INFORMATION_SCHEMA` explícitamente**: Instruye a los agentes (en `CLAUDE.md` o reglas del proyecto) para seleccionar solo `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY` en lugar de `SELECT *`.
- **Exige `LIMIT` + proyección de columnas**: Requiere listas explícitas de columnas y `LIMIT 20` (o `COUNT(*)` previo) en llamadas exploratorias de `mysql_query`.
- **Mantén guardias en Capa 2 incluso sin plegar Capa 1**: Si `mysql` integra un paquete multi-servidor `mcp-diet`, el límite de truncamiento `>16KB` de `hardfence` evita que un `SELECT *` desbocado envenene la sesión; si procesas tablas amplias por debajo de 50KB sin truncar, apila `Terse` (`__terse_table__`) para deduplicar columnas sin pérdida.

---

## 6 soluciones de reducción de tokens MCP comparadas para flujos MySQL

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % en catálogos grandes (innecesario solo para 77 tok) | Integrado (`defer_loading: true`), 0 procesos extra | Mantiene `mysql_query` cargado y difiere servidores pesados |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % en catálogos grandes (`--shrinkfit` >20k chars) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Adecuado para paquetes multi-servidor o HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial en pilas multi-servidor | Daemon Go compilado + Web UI | Cuarentena TPA al mezclar MySQL con MCP comunitarios |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Aísla perfiles MySQL de conjuntos pesados ajenos |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; 40 %–80 %+ en arrays de filas | Proxy transparente `stdio` en Python (`terse-mcp`) | **Mayor ROI en solitario para `mysql_query`**, comprimiendo filas anchas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **-402,6 % en solitario** (`77 -> 387`); **99,6 %** en paquete de 5 servidores (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Auditoría honesta (`mcp-audit`) detecta microservidores + tope `16KB` |

### Compromisos arquitectónicos honestos
- **Por qué `Terse` gana en solitario aquí**: Como `benborla/mcp-server-mysql` tiene prácticamente cero sobrecarga en Capa 1 (`77` tokens), **Terse** (`terse-mcp`) es la única herramienta de la matriz que ofrece ahorro positivo en solitario en una sesión pura de MySQL, deduplicando nombres de columna repetidos en `__terse_table__` sin añadir una fachada de 387 tokens.
- **Anthropic `defer_loading` / Tool Search** funciona mejor dejando `mysql_query` *sin diferir* mientras difiere servidores compañeros más pesados, aunque sigue ligado a Claude Code y la API de Anthropic.
- **Atlassian `mcp-compressor` y `mcpproxy-go`** comparten la misma física de equilibrio en servidor único que `mcp-diet`: agrupa `mysql` tras ellos únicamente cuando haya otros servidores `stdio` o HTTP/OAuth pesados activos.
- **MetaMCP** permite crear un espacio de trabajo mínimo `"Solo-SQL"` en Docker/Node.js para no arrastrar servidores ajenos, aunque añade infraestructura de Docker/BD.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** incluye la comprobación sin conexión `mcp-audit` que advierte de inmediato cuando un servidor pesa menos de `387` tokens. **Compromisos honestos:** `mcp-diet` es solo `stdio` hoy (sin Web UI ni proxy remoto HTTP/OAuth), exige Python `3.11+`, añade `+310` tokens si se envuelve `mysql` en solitario y aplica un tope estricto de truncamiento `>16KB` en lugar de codificación tabular sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

Comprueba si tu servidor MySQL corre aislado o escondido dentro de un cuello de botella multi-servidor:

```bash
# 1. Inspeccionar sin conexión todos los servidores MCP de tu configuración (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Comprobar si las respuestas SELECT * de Capa 2 inflan tus sesiones de MySQL
uvx hardfence autopsy --days 7
```

- **Si `benborla/mcp-server-mysql` es tu único MCP (`77` tokens)**: Déjalo sin envoltorio en Capa 1 y coloca opcionalmente **Terse** (`terse-mcp`) delante si extraes arrays repetitivos grandes.
- **Si `mysql` convive con servidores pesados** (p. ej., [Redis MCP](./redis.md), [MongoDB MCP](./mongodb.md) o [BigQuery MCP](./bigquery.md)): inclúyelo en un único paquete `hardfence mcp-diet` para pagar `387` tokens en total en lugar de `Σ(todos) + 77`, ganando además el tope de truncamiento `16KB` frente a volcados `SELECT *` accidentales.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `hardfence mcp-diet` reporta `-402,6 %` de reducción en `benborla/mcp-server-mysql`?
Porque `benborla/mcp-server-mysql` expone una única herramienta `mysql_query` de solo `77` tokens brutos, mientras que el micronúcleo `mcp_discover` + `mcp_invoke` de `mcp-diet` ocupa `387` tokens fijos. Envolver un servidor de `77` tokens por separado añade `310` tokens (`-402,6 %`). Solo obtienes ahorro neto cuando `mysql` comparte ese micronúcleo de `387` tokens con servidores MCP más pesados.

### 2. ¿Todos los servidores MySQL MCP ocupan solo ~77 tokens?
No. `benborla/mcp-server-mysql` es intencionadamente un envoltorio minimalista de herramienta única. Otras implementaciones —como `mysql.yaml` en `googleapis/mcp-toolbox`— definen `11` herramientas tipadas (`execute_sql`, `list_tables`, etc.), comportándose mucho más cerca de [PostgreSQL MCP](./postgresql.md) (`1.286` tok) o [BigQuery MCP](./bigquery.md) (`1.964` tok).

### 3. ¿Qué herramienta de reducción de tokens ayuda realmente en una instalación aislada de `benborla/mcp-server-mysql`?
**Terse** (`inth3shadows/terse`), porque el `100 %` de la sobrecarga en un servidor SQL de una sola herramienta sucede en Capa 2 (arrays de filas `tools/call` y salidas de `INFORMATION_SCHEMA`), no en Capa 1 (`tools/list`).

### 4. ¿Cómo evito que un agente vuelque toda una tabla MySQL mediante `mysql_query`?
Exige `LIMIT` y proyección explícita de columnas en las instrucciones del agente, evita `SELECT *` sobre `INFORMATION_SCHEMA.COLUMNS` y emplea un cortacircuitos `>16KB` (`hardfence mcp-diet` dentro de una pila multi-servidor) o `mcp-compressor --shrinkfit`.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de PostgreSQL MCP](./postgresql.md)
- [Benchmark de SQLite MCP](./sqlite.md)
- [Benchmark de BigQuery MCP](./bigquery.md)
