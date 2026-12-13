# Benchmark de consumo de tokens de Notion MCP: 23.921 tokens, densidad `inputSchema` de OpenAPI y límites de la minificación

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [简体中文](../../zh-CN/tools/notion.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de manera justa con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Conectar `@notionhq/notion-mcp-server` a Claude Code, Cursor, Codex CLI o Antigravity parece engañosamente sencillo: registra apenas **24 herramientas**. Sin embargo, una sonda `stdio` en vivo revela **23.921 tokens/turno** en el turno 1, promediando **997 tokens por herramienta**. Más importante aún: como el **93,8 %** de ese peso reside dentro de cargas `inputSchema` generadas desde OpenAPI en lugar de descripciones verbosas, la minificación ingenua de esquemas apenas lo araña (**-7,9 %**), haciendo indispensable el plegado por descubrimiento perezoso (**-98,4 %**).

---

## Fuente de datos y métricas base medidas

| Métrica | Valor medido | Notas |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | `mcp_probe.probe_server`: `NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **Herramientas expuestas** | **24** | Endpoints `API-*` derivados de OpenAPI (`API-post-search`, `API-patch-page`, `API-query-data-source`, etc.) |
| **Huella bruta del esquema (Capa 1)** | **23.921 tokens / turno** | Promedio de **997 tokens / herramienta** (mayor densidad por herramienta en sondas locales de conocimiento) |
| **Huella tras `minify_tool_schema()`** | **22.030 tokens / turno** | La minificación solo ahorra **-7,9 %** (`1.891` tokens) |
| **Huella plegada (`mcp-diet`)** | **387 tokens / turno** | **98,4 %** de reducción en Capa 1 (ahorra `23.534` tokens/turno) |
| **Etiqueta principal de sobrecarga** | `Deep schemas` | `22.445` de `23.921` tokens viven dentro de `inputSchema` |

---

## Diagnóstico de esquema en Capa 1: por qué la generación OpenAPI derrota a la minificación

A diferencia de servidores con mucha prosa como [Obsidian MCP](../tools/obsidian.md) (donde el 30,7 % de los tokens son instrucciones), `@notionhq/notion-mcp-server` tiene **descripciones superiores diminutas (`521` tokens en total entre las 24 herramientas)** y `annotations` modestas (`375` tokens). En su lugar, **22.445 tokens (93,8 %)** quedan atrapados dentro de grafos `inputSchema` profundamente anidados generados directamente desde la especificación OpenAPI REST de Notion:

- **Árboles profundos de uniones y propiedades**: Los esquemas alcanzan **profundidad de anidación 10** y empaquetan **100 definiciones enum (129 valores)** que cubren tipos de bloque de Notion, formato de texto enriquecido, paletas de color, operadores compuestos de filtro (`and`/`or`) y uniones de parches Markdown.
- **La minificación choca contra un muro**: Podar docstrings y espacios solo rebaja el catálogo de `23.921` a **`22.030` tokens (-7,9 %)**. Incluso minificado, el conjunto de 24 herramientas de Notion sigue ocupando más del 11 % de una ventana de 200k en cada turno nuevo o subagente, mientras que plegar tras `mcp_discover` + `mcp_invoke` baja la carga del turno 1 a **387 tokens/turno (-98,4 %)**.

### Las 5 herramientas más pesadas en `@notionhq/notion-mcp-server`

| Herramienta | Tokens brutos | Tokens minificados | Por qué sigue siendo pesada tras minificar |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1.794** | 1.330 | Esquema de unión de profundidad 5 con 20 propiedades para búsqueda/reemplazo Markdown y actualización de páginas |
| `API-post-search` | **1.459** | 1.047 | Filtros de búsqueda en espacio de trabajo, uniones de ordenación y cursores de paginación |
| `API-patch-page` | **1.215** | 1.075 | Mapas anidados de propiedades de página, uniones de icono/portada y banderas de archivo |
| `API-post-page` | **1.114** | 994 | Uniones de objeto padre (`page_id` / `database_id` / `data_source_id`), propiedades y arrays de bloques hijos |
| `API-query-data-source` | **1.051** | 1.029 | AST compuesto de filtros de base de datos (`and`/`or`/predicados de tipo) y ordenaciones multiclave |

Fíjate en `API-query-data-source`: la minificación elimina apenas **22 tokens** (`1.051 -> 1.029`) porque casi cada byte es JSON Schema estructural.

---

## Riesgos de sobrecarga en Capa 2 (`tools/call`)

Las respuestas REST de Notion son notoriamente verbosas en sesiones multironda, agravando los costes de Capa 1:

1. **Inflación JSON del árbol de bloques (`API-get-block-children`, `API-retrieve-a-block`)**: Cada párrafo, encabezado, viñeta o aviso devuelve arrays `rich_text[]` anidados, objetos `annotations`, punteros `parent` y bloques UUID `created_by` / `last_edited_by`. Una especificación mediana de 1.500 palabras puede expandirse a `20KB–45KB` de JSON bruto de bloques.
2. **Volcados anchos de filas de base de datos (`API-query-data-source`)**: Devolver 100 filas de base de datos sin filtro de propiedades vuelca diccionarios completos de columnas (opciones select, arrays de IDs de relación, objetos fecha y objetos usuario) por cada fila.

**Mitigaciones prácticas en Capa 2:**
- Prioriza `API-retrieve-page-markdown` sobre `API-get-block-children` siempre que solo necesites texto legible de página en lugar de UUIDs de bloque.
- Pasa siempre límites estrechos `page_size` y `filter_properties` en `API-query-data-source` / `API-retrieve-a-page`.
- Mantén activo el tope de truncamiento `>16KB` de `mcp-diet` (o apila **Terse** delante si ejecutas consultas estructuradas repetitivas que deban conservarse sin pérdida).

---

## 6 soluciones de reducción de tokens MCP comparadas

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % inicial de esquema | Integrado (`defer_loading: true`), 0 procesos extra | Cero proxy local; integración nativa de caché de prompts |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial de esquema | Núcleo Rust; paquetes Python / TS / Rust + CLI | Compresión configurable + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon proxy local Go compilado + Web UI | Cuarentena TPA y puertas de aprobación |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Pasarela Docker / Node.js + BD + Web GUI | Límites visuales por workspace entre proyectos |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en salidas JSON verbosas | Proxy transparente `stdio` Python `terse-mcp` | Compresión sin pérdida `__terse_table__` en arrays de filas/bloques Notion |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **98,4 %** en Notion (`23.921 -> 387` tok/turno) | Stdlib pura Python 3.11+, 0 deps externas | Plegado BM25 `<0.2ms` sin deps + análisis forense `token-autopsy` |

### Compromisos al desplegar con Notion MCP

- **Anthropic Tool Search (`defer_loading`)**: Excelente para flujos exclusivamente Claude, eliminando la mayor parte del impuesto inicial de `23.921` tokens de Notion sin envoltorios locales, aunque no ayuda en Cursor ni Codex CLI ni encoge respuestas de `API-get-block-children`.
- **Atlassian `mcp-compressor`**: Proxy multicliente sólido; utiliza el modo de plegado máximo en lugar de minificación solo de descripciones, ya que las descripciones de Notion suman solo `521` tokens. Útil si además conectas servidores HTTP/OAuth remotos.
- **`mcpproxy-go`**: Fuerte opción si Notion convive con MCP comunitarios y deseas carga perezosa BM25 más cuarentena de seguridad TPA en un único daemon Go.
- **MetaMCP**: Permite aislar Notion en un espacio `"Docs & PM"` para mantener ligeras las sesiones de código, pero dentro de ese espacio los `23.921` tokens siguen cargándose salvo que se combine con descubrimiento perezoso.
- **Terse**: Como las respuestas de bloques y bases de datos de Notion repiten claves idénticas (`rich_text`, `annotations`, `plain_text`, `type`) decenas de veces por llamada, **Terse** brilla como compañero de Capa 2; simplemente nunca dependas solo de él porque deja intactos los `23.921` tokens de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**: Pliega las 24 herramientas `API-*` hasta **387 tokens/turno (-98,4 %)** con cero dependencias externas. **Compromisos honestos:** hoy es solo `stdio` (sin Web UI ni proxy remoto HTTP/OAuth), exige **Python 3.11+** y aplica un límite estricto de respuesta `>16KB` con pistas de paginación en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación CLI en 60 segundos y guía práctica

Verifica el coste real en tokens de Notion dentro de tu configuración de cliente (solo lectura, cero llamadas de red):

```bash
uvx hardfence mcp-audit
```

Inspecciona transcripciones históricas para comprobar si dominan tu factura las escrituras de esquema del turno 1 o las respuestas de `API-get-block-children` / `API-query-data-source`:

```bash
uvx hardfence autopsy --days 7
```

1. **Solución inmediata en Capa 1**: Envuelve `@notionhq/notion-mcp-server` con `mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` o `defer_loading` de Claude.
2. **Higiene en Capa 2**: Usa `API-retrieve-page-markdown` por defecto para lecturas, pasa `page_size` + `filter_properties` en consultas de bases de datos y apila **Terse** si extraes grandes conjuntos de filas sin pérdida.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué Notion MCP cuesta 23.921 tokens con solo 24 herramientas?
`@notionhq/notion-mcp-server` autogenera esquemas `API-*` directamente desde la especificación OpenAPI de Notion, incrustando filtros de propiedades de 10 niveles de anidación, objetos de texto enriquecido y **100 bloques enum** dentro de `inputSchema`, lo que eleva el peso medio a **997 tokens/herramienta**.

### 2. ¿Por qué la compresión/minificación de esquemas no redujo mucho a Notion MCP?
Porque el **93,8 % (`22.445` tokens)** de la huella de Notion corresponde a campos estructurales `inputSchema` y uniones anidadas en lugar de docstrings largos (`521` tokens en total). Minificar espacios y descripciones recorta solo **-7,9 %** (`23.921 -> 22.030`), mientras que el plegado perezoso recorta un **98,4 %** hasta **387 tokens/turno**.

### 3. ¿Debo usar `API-retrieve-page-markdown` en lugar de `API-get-block-children`?
Sí, para leer contenido de páginas. `API-get-block-children` devuelve JSON verboso por bloque (UUIDs, `rich_text[]`, `annotations`, referencias de usuario) que infla la repetición en Capa 2, mientras que la recuperación en Markdown se mantiene compacta salvo que necesites explícitamente IDs de bloque para editar bloques concretos.

### 4. ¿Puedo combinar `hardfence mcp-diet` con `Terse` en Notion MCP?
Sí. El plegado en Capa 1 (`mcp-diet` / `mcp-compressor` / `defer_loading`) elimina la tasa inicial de `23.921` tokens, mientras `Terse` comprime cargas JSON repetitivas de Capa 2 en `API-query-data-source` y listas de bloques antes de alcanzar el techo de truncamiento de `16KB`.

---

## Benchmarks relacionados y navegación

- **Tabla maestra**: [Benchmark real de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría**: [Benchmark MCP de bases de datos, conocimiento y oficina/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pares de conocimiento y SaaS**: [Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **Directorio**: [Índice de benchmarks](../index.md)
