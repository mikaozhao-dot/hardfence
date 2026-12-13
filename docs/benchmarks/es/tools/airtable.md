# Benchmark de tokens de Airtable MCP (`airtable-mcp-server`): 5.569 tokens, 36,2 % de sobrecarga `outputSchema` y proyección de registros

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/airtable.md) | [简体中文](../../zh-CN/tools/airtable.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

A primera vista, `airtable-mcp-server` parece disciplinado: **16 herramientas** que suman **5.569 tokens/turno** (`348` tokens/herramienta), con descripciones ultracortas que totalizan apenas **200 tokens** en todo el servidor. Sin embargo, inspeccionar la carga real `tools/list` revela la **mayor proporción de metadatos frente a texto** de todo nuestro lote de Conocimiento y SaaS: el **36,2 % (`2.015` tokens)** del presupuesto inicial de Airtable es sobrecarga de protocolo ajena a la entrada (`outputSchema`, `annotations`, `execution`, `title`), donde solo `outputSchema` consume **1.634 tokens (29,3 %)**.

---

## Fuente de datos y métricas clave

| Métrica | Valor medido | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | `mcp_probe.probe_server`: `AIRTABLE_API_KEY=... npx -y airtable-mcp-server` |
| **Herramientas expuestas** | **16** | `list_records`, `search_records`, `list_bases`, `list_tables`, `describe_table`, `get_record`, `create_record`, `update_records`, `delete_records`, `create_table`, `update_table`, `create_field`, `update_field`, `create_comment`, `list_comments`, `upload_attachment` |
| **Huella de esquema sin procesar (Capa 1)** | **5.569 tokens / turno** | Promedio de **348 tokens / herramienta** (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) |
| **Huella tras minificación (`minify_tool_schema()`)** | **2.541 tokens / turno** | Caída del **-54,4 %** casi por completo al eliminar `outputSchema` y metadatos MCP |
| **Huella plegada (`hardfence mcp-diet`)** | **387 tokens / turno** | **Reducción del 93,1 %** en Capa 1 (ahorra `5.182` tokens/turno) |
| **Etiquetas principales de sobrecarga** | `Deep schemas`, `Metadata noise` | `sum(desc)` es solo `200` tok frente a `2.015` tok (**36,2 %**) de campos de metadatos |

---

## Diagnóstico de esquema en Capa 1: 200 tokens de prosa frente a 2.015 tokens de metadatos

Comparar `airtable-mcp-server` con servidores cargados de texto como [Obsidian MCP](../tools/obsidian.md) (`30,7 %` descripciones) o gigantes OpenAPI como [Notion MCP](../tools/notion.md) (`93,8 %` `inputSchema`) expone una firma de sobrecarga completamente distinta:

- **Descripciones ultracortas (`200` tokens en total):** Entre las 16 herramientas, `description` promedia apenas **12,5 tokens** por herramienta; la propia `list_records` utiliza una descripción de 7 palabras.
- **`2.015` tokens (36,2 %) de metadatos puros de protocolo:** Cada herramienta transporta cuatro campos auxiliares MCP fuera de `description` e `inputSchema`:
  - `outputSchema`: **`1.634` tokens (29,3 % de todo el servidor)** describiendo formas JSON de respuesta que la mayoría de clientes MCP ni siquiera muestran al modelo durante la selección de herramientas.
  - `annotations`: **`175` tokens** (`readOnlyHint`, `destructiveHint`, etc.).
  - `execution`: **`144` tokens** (metadatos `taskSupport`).
  - `title`: **`62` tokens** de títulos de visualización redundantes.
- **Curva resultante de minificación frente a plegado:** Como `outputSchema` y los metadatos dominan junto a `2.821` tokens de `inputSchema` (profundidad máxima `7`, `3` enumeraciones / `8` valores), la minificación por sí sola recorta Airtable un **-54,4 %** (`5.569 → 2.541` tokens), mientras que el plegado vía `mcp-diet` reduce un **93,1 %** hasta **387 tokens/turno**.

### Las 5 herramientas más pesadas en `airtable-mcp-server`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | ---: | ---: | :--- |
| `list_records` | **528** | 287 | Descripción de 7 palabras, `inputSchema` de filtro/ordenación y `outputSchema` extenso |
| `describe_table` | **471** | 153 | Definición extensa de opciones de campo en `outputSchema` (`-67,5 %` sin metadatos) |
| `list_tables` | **449** | 123 | Enumeración `detailLevel` + `outputSchema` sobredimensionado (`-72,6 %` sin metadatos) |
| `upload_attachment` | **444** | 261 | Estructura anidada de carga de adjunto y metadatos de respuesta |
| `list_comments` | **432** | 161 | `outputSchema` de hilos de comentarios y campos de paginación (`-62,7 %` al minificar) |

---

## Riesgos de sobrecarga de respuesta en Capa 2 (`tools/call`)

En bases de Airtable en producción, los volcados de respuesta en Capa 2 eclipsan con rapidez la huella de `5.569` tokens de Capa 1:

1. **Volcados de `list_records` sin proyección:** Llamar a `list_records` sin `fields[]`, `maxRecords` ni `filterByFormula` devuelve más de 100 filas completas —incluidos campos multilínea de texto enriquecido, arreglos de URL de adjuntos con miniaturas y arreglos de IDs enlazados— repitiendo idénticos nombres de columna en cada registro.
2. **Volcados completos de esquema `detailLevel` (`list_tables`):** Solicitar detalle completo en una base multitabla devuelve de una sola vez todos los IDs de opciones de selección única/múltiple, colores y objetos JSON de configuración de campos.

**Mitigaciones prácticas en Capa 2:**
- Pasa siempre arreglos de proyección `fields`, un `maxRecords` estricto (por ejemplo, `10–25`) y predicados `filterByFormula` en `list_records` / `search_records`.
- Empieza la exploración de la base con `list_tables` en detalle bajo antes de llamar a `describe_table` sobre una sola tabla objetivo.
- Mantén activada la barrera de truncamiento `>16KB` de `mcp-diet` —o apila **Terse** (`__terse_table__`) cuando extraigas de forma repetida listas tabulares de registros de Airtable—.

---

## Comparativa de 6 soluciones para reducir tokens MCP

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local dentro del ecosistema Claude |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70–97 % menos en esquema inicial | Núcleo Rust; paquetes Python / TS / Rust + CLI | Compresión configurable + `--shrinkfit` (>20k chars) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Cuarentena contra Tool Poisoning Attack (TPA) y compuertas de aprobación |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Pasarela Docker / Node.js + BD + Web GUI | Aísla bases CRM/Ops de los workspaces de programación |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40–80 %+ en salidas JSON verbosas | Proxy `stdio` transparente Python `terse-mcp` | Deduplicación sin pérdida `__terse_table__` en arreglos `list_records` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **93,1 %** en Airtable (`5.569 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Elimina `outputSchema` (`387` tok) + tope `16KB` + `token-autopsy` |

### Compromisos al desplegar con Airtable MCP

- **Anthropic Tool Search (`defer_loading`):** Muy cómodo si solo usas Claude Code, aunque no comprime las filas JSON repetitivas de `list_records` en Capa 2 ni se traslada a Cursor o Codex CLI.
- **Atlassian `mcp-compressor`:** Excelente opción multiplataforma si combinas operaciones locales de Airtable con MCPs remotos HTTP/OAuth; además `--shrinkfit` captura volcados de `list_records` superiores a 20k chars.
- **`mcpproxy-go`:** Útil cuando Airtable comparte catálogo `.mcp.json` con herramientas comunitarias no confiables que requieren cuarentena TPA.
- **MetaMCP:** Práctico para apagar un workspace `"Ops & Airtable"` durante tareas puras de código, aunque dentro de ese workspace los `5.569` tokens se cargan sin plegado BM25.
- **Terse:** Excepcionalmente eficaz sobre la salida de Capa 2 en Airtable: como `list_records` emite decenas de objetos `{id, createdTime, fields: {...}}` con idéntica estructura, la compresión `__terse_table__` de Terse elimina sin pérdida los nombres de campo repetidos; basta con apilarlo *debajo* de un plegador de Capa 1 para eliminar también el impuesto de `5.569` tokens del esquema.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Elimina de golpe los `2.015` tokens de `outputSchema`/metadatos y colapsa Airtable de **5.569 → 387 tokens/turno (-93,1 %)** sin dependencias externas. **Compromisos honestos:** hoy es solo **`stdio`** (sin Web GUI, sin proxy remoto Streamable HTTP ni OAuth), exige **Python 3.11+** y aplica una barrera dura de truncamiento `>16KB` en lugar de codificación sin pérdida al estilo de Terse.

---

## Autoauditoría CLI en 60 segundos y guía de acción

Mide en vivo la huella de esquema y metadatos de Airtable en el Turno 1 sin conexión:

```bash
# 1. Mide el peso de esquema y metadatos de Airtable (sin red)
uvx hardfence mcp-audit

# 2. Comprueba en los últimos 7 días si domina el esquema o los volcados list_records
uvx hardfence autopsy --days 7
```

1. **Limpieza en Capa 1:** Pliega `airtable-mcp-server` mediante `mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` o Claude `defer_loading`.
2. **Optimización en Capa 2:** Especifica siempre `fields[]` + `maxRecords` + `filterByFormula` en `list_records`, y apila **Terse** al consultar tablas anchas con muchas filas.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué Airtable MCP pierde el 54,4 % de su tamaño (5.569 → 2.541) al minificar si sus descripciones son diminutas?
Las 16 descripciones suman solo `200` tokens (`list_records` tiene apenas 7 palabras). En cambio, el **36,2 % (`2.015` tokens)** reside en metadatos MCP ajenos a la entrada —principalmente `outputSchema` (`1.634` tokens), `annotations` (`175`), `execution` (`144`) y `title` (`62`)—. La minificación elimina esos metadatos de inmediato, mientras que el plegado con `mcp-diet` recorta el **93,1 %** hasta **387 tokens/turno**.

### 2. ¿Por qué `list_records` ocupa solo 528 tokens en Capa 1 y aun así resulta peligroso para el presupuesto?
Las respuestas de Capa 2 de `list_records` crecen rápido cuando se llama sin proyección `fields[]` ni `maxRecords`, volcando más de 100 filas llenas de URLs de adjuntos, texto enriquecido y claves de columna repetidas que se reenvían en cada turno posterior.

### 3. ¿Funciona bien `Terse` junto con `airtable-mcp-server`?
Sí: los arreglos uniformes de registros `{id, createdTime, fields}` de Airtable encajan de maravilla con la serialización sin pérdida `__terse_table__` de Terse en Capa 2, especialmente al apilarlo detrás de un plegador de Capa 1 como `hardfence mcp-diet` o `mcp-compressor`.

### 4. ¿Cómo se compara Airtable MCP con Notion MCP y Supabase MCP?
Airtable (`16` herramientas, `5.569` tokens) es más de 4× menor al inicio que [Notion MCP](../tools/notion.md) (`24` herramientas, `23.921` tokens) y casi la mitad que [Supabase MCP](../tools/supabase.md) (`37` herramientas, `10.500` tokens), aunque comparte con [Confluence MCP](../tools/confluence.md) un fuerte peso de metadatos `outputSchema` (`36,2 %` frente a `19,9 %`).

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pares de datos y oficina:** [Notion MCP](../tools/notion.md) · [Supabase MCP](../tools/supabase.md) · [Google Drive MCP](../tools/google-drive.md)
- **Directorio:** [Índice de benchmarks](../index.md)
