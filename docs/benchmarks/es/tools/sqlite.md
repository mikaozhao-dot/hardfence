# Benchmark de consumo de tokens de SQLite MCP (`jparkerweb/mcp-sqlite`) y guía de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [简体中文](../../zh-CN/tools/sqlite.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de forma justa con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

SQLite es la capa de persistencia local predeterminada para prototipos, herramientas CLI, aplicaciones de escritorio y datos de prueba, lo que convierte a un servidor SQLite MCP en uno de los primeros puentes de base de datos que los desarrolladores montan en Claude Code, Cursor, Codex CLI o Antigravity. Al sondear servidores `stdio` locales para nuestro benchmark descubrimos además un detalle clave del ecosistema: el paquete Python heredado de Anthropic (`mcp-server-sqlite==2025.4.25`) falla en entornos modernos Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`), lo que convierte a la implementación activa en Node/TypeScript [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite) (`npx -y mcp-sqlite :memory:`) en la línea base `stdio` funcional.

Medido directamente mediante una sonda `stdio` en vivo, `jparkerweb/mcp-sqlite` expone **`8` herramientas** que suman **`962` tokens brutos/turno**. Aunque `hardfence mcp-diet` pliega esas `8` herramientas hasta `387` tokens/turno (`59,8 %` de reducción), el esquema exhibe un artefacto sutil del protocolo MCP 2025 (`execution: {"taskSupport": "forbidden"}`) y un diseño dividido CRUD+SQL cuyos verdaderos riesgos de coste surgen en **lecturas de tabla sin límite en Capa 2 (`tools/call`)**.

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `SQLite MCP (mcp-sqlite)` | Servidor `stdio` activo en JS/TS `jparkerweb/mcp-sqlite` |
| **Fuente de datos** | **Medición local en estación** | Sonda `stdio` en vivo: `npx -y mcp-sqlite :memory:` (`mcp_probe.probe_server`) |
| **Herramientas expuestas** | **8** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **Huella bruta `tools/list`** | **962 tok/turno** | `150` tok de descripción + `577` tok de `inputSchema` + `72` tok de metadatos `execution` (`120` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **742 tok/turno** | `-22,9 %` al eliminar metadatos `execution` y recortar descripciones |
| **Plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 59,8 %** (micronúcleo fijo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Metadata noise` | `7,5 %` (`72` tok) gastado en bloques `execution` MCP 2025 en las 8 herramientas |

---

## Desglose de Capa 1: división CRUD + ruido de metadatos `execution` MCP 2025

A diferencia de envoltorios SQL de herramienta única como [MySQL MCP](./mysql.md) (`77` tok, solo `mysql_query`), `jparkerweb/mcp-sqlite` separa el CRUD tabular estructurado (`create_record`, `read_records`, `update_records`, `delete_records`) del SQL sin procesar (`query`) y de la introspección de catálogo (`db_info`, `list_tables`, `get_table_schema`):

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | `15` desc / `133` `inputSchema` | `table`, objeto `data` y objeto de filtro `conditions` (`depth 5`, `3` props) |
| `read_records` | **152** | 124 | `19` desc / `103` `inputSchema` | `table`, `conditions`, `limit` y `offset` (`depth 5`, `4` props) |
| `delete_records` | **135** | 108 | `16` desc / `89` `inputSchema` | `table` y objeto `conditions` (`depth 5`, `2` props) |
| `create_record` | **130** | 103 | `15` desc / `86` `inputSchema` | `table` y objeto `data` (`depth 5`, `2` props) |
| `query` | **116** | 89 | `21` desc / `68` `inputSchema` | Cadena `sql` parametrizada y array `values` (`depth 5`, `2` props) |
| `get_table_schema` | **95** | 67 | `20` desc / `44` `inputSchema` | Parámetro único `tableName` |
| `db_info` | **80** | 53 | `25` desc / `27` `inputSchema` | Sonda sin argumentos de ruta, tamaño y conteo de tablas |
| `list_tables` | **75** | 47 | `19` desc / `27` `inputSchema` | Enumerador de tablas de usuario sin argumentos |

Hallazgos clave de Capa 1 al inspeccionar el JSON bruto de `tools/list`:
1. **`execution: {"taskSupport": "forbidden"}` añade `72` tokens (`7,5 %`) de ruido puro de metadatos.** Cada una de las `8` herramientas emite un objeto `execution` idéntico (~9 tokens por herramienta). Aunque `72` tokens parezca menor de forma aislada, explica por qué la minificación baja de inmediato `962 -> 742` tokens (`-220` tokens entre `execution` y frases verbosas) sin cambiar un solo nombre de parámetro.
2. **ROI moderado en solitario frente a ROI fuerte en paquete.** Plegar `sqlite` en solitario (`962 -> 387`, ahorrando `575` tok/turno) logra un `59,8 %` de reducción, útil en sesiones de 30 turnos aunque menor que plegar [MongoDB MCP](./mongodb.md) (`34.827` tok) o [Redis MCP](./redis.md) (`8.328` tok). Cuando `sqlite` forma parte de una pila multi-servidor (como la línea base de 5 servidores de `193` herramientas = `99.331 -> 387` tok/turno, `99,6 %` de reducción), el plegado elimina los `962` tokens sin coste marginal de micronúcleo.

---

## Desglose de Capa 2: `read_records` sin límites e inflación de estado local en SQLite

En la depuración cotidiana, los picos de tokens en SQLite nacen en **Capa 2 (`tools/call`)** más que en `tools/list`:

1. **`read_records` sin `limit` / `offset`**: Aunque `read_records` expone propiedades opcionales `limit` y `offset`, ninguna es obligatoria en `inputSchema`. Un agente que inspecciona un `cache.db`, `analytics.sqlite` o conjunto extraído local sin `limit` descarga miles de filas en una única carga JSON.
2. **Columnas amplias `TEXT` con BLOB/JSON mediante `query`**: Las bases SQLite locales almacenan con frecuencia cargas JSON serializadas, capturas HTML o cadenas base64 dentro de columnas `TEXT`. Un único `SELECT * FROM events LIMIT 25` puede inyectar `30KB–100KB` de cadenas JSON escapadas en el historial.
3. **Descubrimiento repetido de esquemas (`get_table_schema`)**: En bases locales con 20–40 tablas, los agentes suelen ejecutar `list_tables` seguido de llamadas secuenciales a `get_table_schema`, acumulando turnos de metadatos redundantes.

### Lista práctica de mitigación para SQLite
- **Pasa siempre `limit` y `offset` en `read_records`** (p. ej., `limit: 20`), o usa `query` con proyección explícita de columnas (`SELECT id, status, created_at` en lugar de `SELECT *`).
- **Evita volcar blobs en columnas `TEXT`**: Inspecciona primero tamaños con `SELECT id, length(payload) FROM events LIMIT 10` antes de leer columnas completas.
- **Limita automáticamente salidas grandes**: Mantén activo el tope de truncamiento `>16KB` de `hardfence mcp-diet` (con pistas de paginación) o antepón `Terse` al iterar arrays homogéneos amplios de filas.

---

## 6 soluciones de reducción de tokens MCP comparadas para pilas SQLite

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % inicial en catálogos grandes | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware para flujos exclusivamente Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial (`--shrinkfit` >20k chars) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Compresión multicliente + soporte HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon Go compilado + Web UI | Cuarentena TPA + escaneo de seguridad SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Aísla herramientas de BD local frente a espacios SaaS/vídeo pesados |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; 40 %–80 %+ en arrays de filas | Proxy transparente `stdio` en Python (`terse-mcp`) | Deduplicación sin pérdida `__terse_table__` en `read_records` / `query` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **59,8 %** en `mcp-sqlite` (`962 -> 387`); **99,6 %** en pila de 5 servidores (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Plegado BM25 sin deps + tope `16KB` + `token-autopsy` |

### Compromisos arquitectónicos honestos
- **Anthropic `defer_loading` / Tool Search** evita procesos envoltorio locales en Claude Code y la API de Anthropic, aunque no se transfiere a Cursor, Codex CLI ni Antigravity y deja sin comprimir los volcados SQLite de Capa 2.
- **Atlassian `mcp-compressor`** elimina ruido de esquema y ofrece `--shrinkfit` opcional (>20k chars) sobre `stdio` y Streamable HTTP/OAuth, a costa de dependencias compiladas Rust/PyO3/napi-rs y sin análisis forense de facturación de sesiones.
- **`mcpproxy-go`** aporta cuarentena TPA y Web UI integrada, útil cuando convive con servidores comunitarios de terceros, aunque más pesado de lo necesario si `mcp-sqlite` es tu único servidor local.
- **MetaMCP** aísla servidores de BD local en espacios dedicados por Web GUI, aunque Docker + Node.js + BD de respaldo resulta excesivo para un archivo SQLite ligero salvo que ya operes MetaMCP centralmente.
- **Terse** (`terse-mcp`) actúa exclusivamente en Capa 2 —ideal cuando `read_records` o `query` devuelven grandes arrays de objetos uniformes—, aunque nunca reduce por sí solo los `962` tokens del esquema en Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** pliega `mcp-sqlite` junto con tus demás herramientas `stdio` a `387` tokens/turno sin dependencias ni llamadas de red. **Compromisos honestos:** actualmente `hardfence` soporta solo `stdio` (sin Web UI ni proxy remoto Streamable HTTP u OAuth), requiere Python `3.11+` y aplica un techo estricto de truncamiento `>16KB` con pistas de paginación en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

```bash
# 1. Medir sin conexión tus esquemas locales SQLite + MCP compañeros (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Identificar si las cargas query/read_records o los prefijos de esquema dominan tus facturas
uvx hardfence autopsy --days 7
```

- **SQLite aislado (`962` tok)**: Plegarlo ahorra `575` tokens/turno (`59,8 %`); pon igual atención en pasar `limit` + `offset` a `read_records` y dejar columnas `TEXT` pesadas fuera de `SELECT *`.
- **Espacio multi-servidor**: Incluye `mcp-sqlite` dentro de `hardfence mcp-diet` (o `mcp-compressor` / `defer_loading`) para que las `8` herramientas de SQLite se plieguen en el micronúcleo compartido de `387` tokens y hereden el límite de seguridad `>16KB`.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué sondeasteis `jparkerweb/mcp-sqlite` en lugar del `mcp-server-sqlite` oficial en Python?
Durante las sondas locales por `stdio`, el paquete PyPI `mcp-server-sqlite==2025.4.25` falló inmediatamente bajo Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`). La implementación activa en JS/TS `jparkerweb/mcp-sqlite` (`npx -y mcp-sqlite :memory:`) se inicializa limpiamente por `stdio` y refleja el uso real actual.

### 2. ¿Qué significa la etiqueta `Metadata noise` en el benchmark de SQLite MCP?
Las `8` herramientas de `jparkerweb/mcp-sqlite` incluyen un bloque `execution: {"taskSupport": "forbidden"}` de MCP 2025 que consume `72` tokens (`7,5 %` de todo el servidor de `962` tokens) sin aportar ninguna información de esquema necesaria para que el modelo invoque SQLite.

### 3. ¿Ahorra `mcp-diet` lo suficiente en `mcp-sqlite` para merecer la pena?
Solo sobre `mcp-sqlite` (`962 -> 387` tokens, `59,8 %` de reducción), ahorra `575` tokens/turno además de añadir el límite de seguridad `>16KB` frente a llamadas `read_records` sin acotar. Su ROI sube drásticamente cuando `sqlite` comparte el micronúcleo de `387` tokens con servidores de bases de datos, navegador o SaaS más pesados.

### 4. ¿Conviene usar `read_records` o `query` para minimizar tokens de Capa 2?
Usa `read_records` con `limit` y `offset` explícitos para consultas filtradas sencillas, y cambia a `query` siempre que necesites proyección de columnas (para excluir columnas anchas `TEXT` o JSON) o comprobaciones previas con `COUNT(*)` / `length()`.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de PostgreSQL MCP](./postgresql.md)
- [Benchmark de MySQL MCP](./mysql.md)
- [Benchmark de MongoDB MCP](./mongodb.md)
