# Benchmark de tokens de n8n MCP (`czlonkowski/n8n-mcp`): esquemas de grafos de flujo, 46 enumeraciones y cómo recortar 13.530 tokens un 97,1 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [简体中文](../../zh-CN/tools/n8n.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Automatizar la creación de flujos de trabajo, el descubrimiento de nodos, la búsqueda de plantillas y la depuración de ejecuciones mediante `czlonkowski/n8n-mcp` convierte un asistente de código en un potente orquestador de n8n, pero modelar grafos dirigidos de nodos dentro de JSON Schema conlleva un fuerte impuesto estructural. En una **Extracción de esquema de repositorio público** de `n8n-mcp@2.106.0`, **29 herramientas** consumen **13.530 tokens por turno** (`467` tokens por herramienta de media) antes de inspeccionar un solo flujo.

Como el **75,2 %** (`10.179` tokens) de ese esquema reside dentro de árboles `inputSchema` anidados y `46` enumeraciones en lugar de prosa prescindible, la minificación de esquemas por sí sola únicamente baja la factura un **33,6 %** (`13.530 → 8.989` tokens). Plegar `czlonkowski/n8n-mcp` detrás de `hardfence mcp-diet` comprime la huella fija del Turno 1 a **387 tokens/turno** (**-97,1 %**).

---

## Fuente de datos y resumen cuantitativo

| Métrica | Valor extraído | Notas de evidencia y metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extracción estática del repositorio publicado y artefactos de compilación npm |
| **Repositorio objetivo** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp` (`commit 12fa823e7c5053fb3d739394ac2cb81400688846`, `n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`) |
| **Herramientas expuestas** | `29` | Catálogo de nodos, búsqueda de plantillas, tablas de datos y gestión de flujos |
| **Tokens de esquema sin procesar** | `13.530` tok/turno | `2.800` `description` superior + `10.179` `inputSchema` (75,2 %) en `236` propiedades |
| **Promedio por herramienta** | `467` tok | Impulsado por ASTs de grafos de flujo y `46` enumeraciones (`213` valores `enum`) |
| **Tokens tras minificación (`minify_tool_schema()`)** | `8.989` tok/turno | Solo `-33,6 %` porque dominan las enumeraciones estructurales y grafos |
| **Tokens plegados (`hardfence mcp-diet`)** | **`387`** tok/turno | **Reducción del 97,1 %** mediante micronúcleo `mcp_discover` + `mcp_invoke` |
| **Factores principales de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Esquemas `nodes[]`/`connections{}` prof. 7 + `enum` de 13 acciones en tablas de datos |

---

## Por qué `czlonkowski/n8n-mcp` consume 13.530 tokens iniciales (análisis de Capa 1)

Inspeccionar `dist/mcp/tools.js` y `tools-n8n-manager.js` explica por qué los esquemas de automatización n8n resisten el recorte simple de texto:

1. **Esquemas de grafos de flujo y tablas de datos (`Deep schemas`, `10.179` tokens en `inputSchema`):**
   - `n8n_create_workflow` (`845` sin procesar / `646` minificados) alcanza **profundidad JSON `7`** con **33 propiedades** que definen `nodes[]`, `connections{}` y enumeraciones de `settings` de ejecución.
   - `n8n_manage_datatable` (`987` sin procesar / `708` minificados) también llega a **profundidad `7`**, empaquetando `21` propiedades, enumeraciones tipadas de columnas y un **`enum` `action` de 13 acciones** (`createTable`, `listTables`, `getTable`, `updateTable`, `deleteTable`, `getRows`, `insertRows`, `updateRows`, `upsertRows`, `deleteRows`, etc.).
   - `n8n_test_workflow` (`995` sin procesar / `561` minificados) añade `16` propiedades y `4` enumeraciones (`14` valores) para simular disparadores webhook, chat y formulario.
2. **46 enumeraciones con 213 valores en total (`Redundant enums`):** Incluso herramientas de búsqueda de solo lectura son densas en enumeraciones: `search_templates` (`792` tokens) incrusta `4` enumeraciones que suman **27 valores** (`searchMode`, `fields`, `task`, `complexity`), mientras `n8n_workflow_versions` (`846` tokens) incrusta una descripción de 6 modos de `981` chars (`list`, `get`, `rollback`, `delete`, `prune`, `diff`).
3. **Por qué la minificación se detiene en -33,6 %:** Retirar descripciones narrativas recorta `13.530 → 8.989` tokens, dejando casi `9.000` tokens inevitables de estructura de grafo y valores `enum`. Solo el plegado perezoso (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` o `defer_loading`) baja la carga inicial por debajo de `400` tokens.

### Las 5 herramientas más pesadas en `czlonkowski/n8n-mcp`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` propiedades + `4` enumeraciones de disparador/modo (`14` valores) |
| `n8n_manage_datatable` | `987` | `708` | Profundidad `7`, `21` propiedades, **`enum` de 13 acciones** + columnas tipadas |
| `n8n_workflow_versions` | `846` | `452` | Descripción de `981` chars con 6 modos (`list`/`get`/`rollback`/`delete`/`prune`/`diff`) |
| `n8n_create_workflow` | `845` | `646` | Grafo de flujo prof. `7` (`nodes[]`, `connections{}`, `enum` `settings` en `33` props) |
| `search_templates` | `792` | `592` | `4` enumeraciones con `27` valores (`searchMode`, `fields`, `task`, `complexity`) |

---

## Riesgo de coste en Capa 2: volcados de grafos de nodos de 20–80KB y trazas de ejecución

Para agentes de n8n, la **Capa 2 (cargas útiles de respuesta `tools/call`)** suele ser un multiplicador de tokens aún mayor que la Capa 1:

- **Grafos completos de flujo y plantilla sin filtro (`n8n_get_workflow`, `get_template`):** Ni `n8n_get_workflow` ni `get_template` proporcionan parámetros de proyección `limit` o `fields` en su esquema. Recuperar un solo flujo de producción de 30 nodos o plantilla comunitaria devuelve **todo el grafo JSON de nodos** —`parameters` de cada nodo, referencias de credenciales, notas markdown, coordenadas del lienzo y `typeVersions`— generando de forma habitual **20KB–80KB de JSON** en una sola llamada, que luego se reenvía en cada turno de edición posterior.
- **Cargas sin límite de ejecuciones y metadatos de nodos (`n8n_executions`, `get_node`, `n8n_manage_datatable`):** Invocar `n8n_executions` sin topes estrictos de elementos puede devolver el JSON completo de entrada/salida por nodo de ejecuciones fallidas; `get_node` vuelca catálogos masivos de propiedades salvo que se limiten `detail` y `maxPropertyResults`; `n8n_manage_datatable(action="getRows")` puede volcar arreglos enormes de filas.

### Mitigaciones prácticas de Capa 2 para n8n MCP

1. **Prioriza actualizaciones incrementales (`n8n_update_partial_workflow`):** Lee un flujo con moderación y aplica parches dirigidos con `n8n_update_partial_workflow` en lugar de descargar y reescribir repetidamente grafos JSON completos.
2. **Impón límites estrictos en diagnósticos y tablas:** Pasa `limit`, `itemsLimit` y `errorItemsLimit` en `n8n_executions`; restringe `detail` y `maxPropertyResults` en `get_node`; pasa `fields` + `limit` estrechos en `search_templates`; y utiliza `returnType="id"` o `"count"` con `limit`/`cursor` en `n8n_manage_datatable`.
3. **Protege las transcripciones con truncamiento `16KB` o `Terse`:** Envolver `czlonkowski/n8n-mcp` tras `hardfence mcp-diet` baja el Turno 1 a `387` tokens (`-97,1 %`) y activa un truncamiento de seguridad determinista `>16KB` si llega un volcado inesperado de `n8n_get_workflow`; si inspeccionas con frecuencia tablas de datos multifila o arreglos de ejecución intactos, apila **Terse** para compresión estructural sin pérdida.

---

## Comparativa de 6 herramientas de reducción de tokens MCP para flujos de n8n

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Claude API y Claude Code | ~85 % menos inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local adicional para construir flujos en Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % menos inicial | Núcleo Rust; CLI Python / TS / Rust + HTTP | Gran opción al conectar endpoints HTTP remotos de n8n MCP (`--shrinkfit` >20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Descubrimiento perezoso BM25 + cuarentena TPA al combinar n8n con MCPs externos |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + Web GUI | Aísla `"Automation Ops"` de código vía GUI (mantiene `13.530` tok dentro del workspace) |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en JSON verboso (59,1 % GitHub API) | Proxy transparente Python `terse-mcp` | Deduplica sin pérdida arreglos JSON repetitivos de `n8n_executions` y `n8n_manage_datatable` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **97,1 %** en n8n (`13.530 → 387`); **99,6 %** en base 5 servidores (`193` herramientas, `99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas | Colapsa `13.530` tok (`29` herramientas) a `387` tok + tope `>16KB` y `token-autopsy` offline |

### Compromisos arquitectónicos honestos de `hardfence` en n8n

- **Solo `stdio` local (sin Web GUI ni proxy HTTP remoto):** `hardfence mcp-diet` requiere Python `3.11+` y apunta a servidores `stdio` locales (`npx -y n8n-mcp`); si tu servidor n8n MCP corre en remoto tras autenticación Streamable HTTP / SSE, usa **Atlassian `mcp-compressor`**, **`mcpproxy-go`** o **MetaMCP**.
- **El truncamiento `>16KB` puede recortar JSON de flujos grandes:** Si tu flujo necesita legítimamente un grafo de nodos `n8n_get_workflow` de 40KB en contexto, la barrera dura de `16KB` de `hardfence` lo recortará con una pista de paginación; en ese escenario, combina un plegador de Capa 1 con **Terse** o consulta subflujos específicos / `n8n_update_partial_workflow`.

---

## Guía de autoauditoría en 60 segundos y manual de configuración

```bash
# 1. Mide n8n-mcp junto a tus servidores CRM, CMS y bases de datos (sin red)
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días por reenvíos de grafos n8n_get_workflow de 20-80KB
uvx hardfence autopsy --days 7
```

- **Stack de automatización multisistema:** Montar `czlonkowski/n8n-mcp` (`13.530` tok) junto con [Home Assistant MCP](../tools/home-assistant.md) (`88.301` tok), [HubSpot MCP](../tools/hubspot.md) (`11.753` tok) y [Stripe MCP](../tools/stripe.md) (`6.357` tok) suma **`119.941` tokens sin procesar** en `159` herramientas; plegar todo el conjunto detrás de `mcp-diet` recorta los esquemas del Turno 1 a **387 tokens/turno**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `czlonkowski/n8n-mcp` consume 13.530 tokens con solo 29 herramientas?
Porque el **75,2 %** (`10.179` tokens) vive dentro de grafos `inputSchema` de flujos y tablas profundamente anidados (`nodes[]`, `connections{}` hasta profundidad `7`) y **`46` enumeraciones con `213` valores** en herramientas como `n8n_test_workflow`, `n8n_manage_datatable` y `n8n_create_workflow`.

### 2. ¿Por qué retirar las descripciones no resuelve el coste de esquema de `n8n-mcp`?
Incluso después de eliminar prosa narrativa, `minify_tool_schema()` deja **`8.989` tokens** (-33,6 %) de esquemas JSON estructurales de grafos y listas de enumeraciones. Plegar detrás de `mcp-diet` (`387` tokens, **-97,1 %**) retira por completo esos esquemas no usados del Turno 1.

### 3. ¿Por qué `n8n_get_workflow` provoca picos gigantes de tokens a mitad de sesión?
`n8n_get_workflow` y `get_template` no tienen parámetros `fields` ni `limit` en sus esquemas: descargar un flujo con varias ramas vuelca todo el JSON de grafo de nodos de `20KB–80KB` en el contexto, que luego se reenvía en cada turno posterior. Usa preferentemente `n8n_update_partial_workflow` para editar.

### 4. ¿Qué combinación funciona mejor si edito flujos grandes de n8n e inspecciono logs de ejecución?
Pliega la Capa 1 con `hardfence mcp-diet`, **Atlassian `mcp-compressor`** o Anthropic `defer_loading` para eliminar el impuesto inicial de `13.530` tokens, y pasa límites estrictos `limit` / `itemsLimit` / `detail` (o apila **Terse** encima) al consultar ejecuciones o tablas de datos.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Herramientas pares: [Home Assistant MCP](../tools/home-assistant.md) | [HubSpot MCP](../tools/hubspot.md) | [Stripe MCP](../tools/stripe.md) | [Shopify Dev MCP](../tools/shopify.md)
