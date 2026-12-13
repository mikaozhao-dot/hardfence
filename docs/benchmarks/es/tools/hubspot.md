# Benchmark de tokens de HubSpot MCP (`@hubspot/mcp-server`): auditoría de 11.753 tokens/turno y riesgo de lecturas sin paginación

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [简体中文](../../zh-CN/tools/hubspot.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

El servidor oficial `@hubspot/mcp-server` de HubSpot permite a los agentes en Claude Code, Cursor, Codex CLI o Antigravity consultar objetos CRM, crear registros y asociaciones en lote, editar propiedades personalizadas, registrar interacciones y revisar flujos de trabajo directamente sobre `stdio` local.

Al sondear el servidor en vivo se observan **21 herramientas que consumen 11.753 tokens sin procesar por turno** (una media de **560 tokens/herramienta**). Esa huella proviene de una mezcla singular de bloques de ingeniería de prompts con emojis dentro de las descripciones, esquemas por lotes de **profundidad 13**, enumeraciones duplicadas de tipos de propiedad y —lo más peligroso en Capa 2— **8 de 12 herramientas de lectura sin parámetro alguno de paginación `limit` o `page`**.

---

## Fuente de datos y métricas clave

| Métrica | Valor medido | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | Sonda `stdio` en vivo de `tools/list` (`mcp_probe.probe_server`) |
| **Objetivo y comando** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **Herramientas expuestas** | **21** | Objetos, búsqueda, lotes, asociaciones, propiedades, interacciones y flujos |
| **Coste de esquema sin procesar (Turno 1)** | **11.753 tok/turno** | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Promedio por herramienta** | **560 tok/herramienta** | Impulsado por `inputSchema` (`58,0 %`) y bloques de descripción estructurados |
| **Coste tras minificación (`minify_tool_schema()`)** | **5.037 tok/turno** | `-57,1 %` tras recortar bloques de prompts y `annotations` |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 96,7 %** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `inputSchema` = `6.816` tok; prof. máx. `13`; `144` props; `10` enums (`57` valores) |

---

## Anatomía de Capa 1: guías con emojis y árboles CRM de profundidad 13

Inspeccionar la respuesta en vivo `tools/list` de `@hubspot/mcp-server` destaca tres patrones concretos de sobrecarga en Capa 1 en sus 21 herramientas (todas adjuntan también `annotations` MCP y 18 valores `default`):

1. **Bloques estructurados de prompt-engineering con emojis en descripciones (`3.576` tok):** Casi cada herramienta incrusta secciones de propósito, prerrequisitos y advertencias de modificación de datos en su `description` superior —alcanzando **1.439 chars** en `hubspot-search-objects`, **1.073 chars** en `hubspot-create-property` y **1.043 chars** en `hubspot-create-engagement`—.
2. **Árboles por lotes de profundidad 13 y ASTs de búsqueda de profundidad 10 (`6.816` tok = 58,0 % en `inputSchema`):** `hubspot-batch-create-objects` llega a **profundidad JSON 13** en `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`. Mientras tanto, `hubspot-search-objects` (**1.252 tokens sin procesar**) alcanza **profundidad 10** en su AST `filterGroups -> filters -> operator` (con una **enumeración de 13 operadores**: `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN`, etc.).
3. **Enumeraciones duplicadas de esquemas de propiedades:** `hubspot-create-property` (**1.180 tokens sin procesar**) y `hubspot-update-property` (**918 tokens sin procesar**) duplican exactamente las mismas enumeraciones `type` de 6 valores y `fieldType` de 10 valores en ambas definiciones.

### Las 5 herramientas más pesadas en `@hubspot/mcp-server`

| Puesto | Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1.252** | 503 | Prosa estructurada de 1.439 chars + `filterGroups` prof. 10 (13 operadores) |
| 2 | `hubspot-create-property` | **1.180** | 624 | Descripción de 1.073 chars + enums `type` (6 valores) y `fieldType` (10 valores) |
| 3 | `hubspot-update-property` | **918** | 544 | Duplica las enumeraciones DDL `type` y `fieldType` de propiedad |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | Esquema anidado de asociaciones en lote + prosa de advertencia |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | Árbol de **profundidad 13** `inputs -> associations -> types -> associationCategory` |

Incluso después de que la minificación reduzca `11.753 → 5.037` tokens (`-57,1 %`), 5.037 tokens siguen pesando junto a servidores de desarrollo. El plegado mediante `hardfence mcp-diet` comprime las 21 herramientas a **387 tokens/turno (`-96,7 %`)**.

---

## Riesgos de Capa 2: 8 de 12 herramientas de lectura carecen de paginación (volcados `>50KB`)

El riesgo de **Capa 2 (`tools/call`)** en HubSpot MCP es estructuralmente severo porque **8 de sus 12 herramientas de lectura no exponen parámetro `limit` ni `page`** en su `inputSchema`:

1. **Volcados sin límite de esquemas y propiedades (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`):** En cualquier portal maduro de HubSpot con cientos de propiedades personalizadas de Contact/Deal/Company, `hubspot-list-properties` devuelve todas las definiciones y arreglos de opciones desplegables del portal de golpe (**superando fácilmente 50KB**), mientras `hubspot-get-workflow` vuelca árboles completos de acciones multipaso.
2. **Arreglos CRM sin proyección (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`):** Ejecutar consultas sin una lista mínima explícita en `properties` devuelve objetos CRM inflados de marcas temporales, banderas `archived` y `associations` anidadas que se reenvían en cada turno siguiente.

### Reglas prácticas de higiene para HubSpot

- **Prefiere la consulta de propiedad individual:** Llama a `hubspot-get-property` al inspeccionar un campo específico en vez de volcar todo el catálogo del portal con `hubspot-list-properties`.
- **Proyecta siempre `properties` + `limit` + `after`:** En `hubspot-search-objects` y `hubspot-list-objects`, pasa únicamente los 3–5 nombres de propiedad necesarios, un `limit` pequeño (`10`–`25`) y pagina mediante `after`.
- **Aplica un tope de respuesta de `16KB`:** Protege tus sesiones frente a explosiones accidentales de `hubspot-list-properties` o `hubspot-get-workflow` usando la barrera de truncamiento `16KB` de `mcp-diet`.

---

## Comparativa de 6 soluciones para reducir tokens MCP

Tanto en estaciones de trabajo completas (donde una referencia de 5 servidores con **193 herramientas = 99.331 tok/turno** se pliega a **387 tok/turno**, `-99,6 %`) como en stacks de CRM y operaciones de marketing, seis soluciones abordan la sobrecarga de HubSpot desde ángulos complementarios:

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 proxies extra | Cero sobrecarga de proxy local dentro de Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + tope opcional | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % menos en esquema inicial | Núcleo Rust + CLI Python / TS / Rust | Soporta `stdio`, Streamable HTTP, OAuth y `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio Go compilado + Web UI | Recuperación perezosa BM25 + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker + BD + Web GUI | Aislamiento visual de workspaces (p. ej., Growth/CRM vs. Ingeniería) |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ (59,1 % en JSON de GitHub API) | Proxy transparente Python `terse-mcp` | Compresión sin pérdida `__terse_table__` para arreglos CRM y propiedades |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente MCP `stdio` | **96,7 %** en HubSpot (`11.753 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms`, tope `16KB` ante volcados `>50KB` y análisis offline |

### Análisis de soluciones y compromisos honestos

1. **Anthropic Tool Search (`defer_loading`):** Difiere herramientas DDL de propiedades y flujos dentro de Claude Code (~85 % menos al inicio). *Compromiso:* Limitado a Anthropic API / Claude Code; no cubre Cursor ni Codex CLI y no limita respuestas `hubspot-list-properties` de 50KB.
2. **Atlassian Labs `mcp-compressor`:** Retira las guías y enumeraciones detrás de `get_tool_schema` + `invoke_tool`, y su opción `--shrinkfit` (>20.000 chars) captura volcados desbocados de `hubspot-list-properties`. *Compromiso:* Exige paquetes nativos compilados y carece de análisis forense offline de sesiones.
3. **`mcpproxy-go`:** Muy útil para equipos que combinan HubSpot con MCPs comunitarios y desean **cuarentena TPA** más un demonio local en Go. *Compromiso:* Gestión extra del demonio para usuarios individuales y sin compactación JSON sin pérdida en Capa 2.
4. **MetaMCP:** Separa `"HubSpot RevOps"` de `"Code"` mediante espacios de nombres en su Web GUI. *Compromiso:* Requiere Docker/Node.js + base de datos y sigue cargando los 11.753 tokens de HubSpot al inicio dentro del workspace CRM activo.
5. **Terse:** Comprime sin pérdida los arreglos repetitivos de propiedades CRM y resultados de `hubspot-search-objects` mediante `__terse_table__`. *Compromiso:* No reduce el impuesto inicial de 11.753 tokens en Turno 1 salvo que se apile detrás de un plegador de Capa 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Pliega las 21 herramientas de HubSpot de **11.753 → 387 tokens/turno (-96,7 %)**, frena volcados sin paginación `>50KB` de `hubspot-list-properties` o `hubspot-get-workflow` en `16KB` (`16.384` B) y rastrea la sobrecarga histórica mediante `token-autopsy`. *Compromisos honestos:* Hoy es solo **`stdio`** (sin Web UI y sin proxy remoto Streamable HTTP ni OAuth), exige **Python 3.11+** y aplica truncamiento duro `>16KB` en lugar de codificación sin pérdida al estilo de Terse.

---

## Guía de autoauditoría en 60 segundos y mitigación para HubSpot

```bash
# 1. Mide el coste de esquema de HubSpot y MCPs co-montados sin conexión
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días por volcados de listas de propiedades o colapsos de caché
uvx hardfence autopsy --days 7
```

- **Elimina el impuesto de 11.753 tokens del Turno 1:** Envuelve `@hubspot/mcp-server` detrás de **`hardfence mcp-diet`** (o **`mcp-compressor`** / **`defer_loading`**) para que los esquemas DDL de propiedades y asociaciones por lotes se carguen solo cuando se requieran.
- **Frena explosiones sin paginación en Capa 2:** Usa `hubspot-get-property` antes que `hubspot-list-properties`, fuerza proyección `properties` + `limit` en búsquedas/listados y apila **Terse** debajo de `mcp-diet` si procesas exportaciones CRM grandes.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `@hubspot/mcp-server` alcanza 11.753 tokens con solo 21 herramientas?
Dos factores acumulativos: la ingeniería de prompts estructurada con emojis añade `3.576` tokens de prosa, mientras que `inputSchema` (`6.816` tok = 58,0 %) incrusta objetos de asociación por lotes de profundidad 13, `filterGroups` de búsqueda de profundidad 10 y enumeraciones duplicadas `type`/`fieldType` entre `hubspot-create-property` y `hubspot-update-property`.

### 2. ¿Por qué las herramientas de lectura de HubSpot son propensas a desbordar el contexto en Capa 2?
Porque **8 de 12 herramientas de lectura** (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`, etc.) no exponen ningún parámetro `limit` ni `page` en su esquema. En portales maduros, llamar a `hubspot-list-properties` vuelca más de 50KB de JSON de propiedades personalizadas en un solo turno.

### 3. ¿Admite filtrado y paginación `hubspot-search-objects`?
Sí: `hubspot-search-objects` admite `filterGroups`, `properties`, `limit` y `after`. Pasa siempre un arreglo `properties` acotado y un `limit` pequeño para mantener compactos los objetos CRM devueltos.

### 4. ¿Debo usar `Terse` o `hardfence mcp-diet` para HubSpot?
Empieza con `hardfence mcp-diet` (o `mcp-compressor` / `defer_loading`) para recortar los esquemas del Turno 1 un **96,7 %** (`11.753 → 387` tok) y frenar en `16KB` las lecturas sin paginación. Añade `Terse` debajo si tu flujo extrae con frecuencia listas de búsqueda CRM de `16KB`–`50KB` con alta repetición de claves.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pares de CRM y operaciones: [Salesforce MCP](../tools/salesforce.md) | [Slack MCP](../tools/slack.md) | [Gmail MCP](../tools/gmail.md) | [Stripe MCP](../tools/stripe.md) | [Airtable MCP](../tools/airtable.md)
