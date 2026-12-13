# Benchmark de tokens de Salesforce MCP (`@tsmztech/mcp-server-salesforce`): auditoría de 7.351 tokens/turno y riesgos de cargas SObject empresariales

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [简体中文](../../zh-CN/tools/salesforce.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Conectar un agente de IA a Salesforce mediante `@tsmztech/mcp-server-salesforce` permite a ingenieros de RevOps y desarrolladores Apex inspeccionar objetos personalizados, ejecutar consultas SOQL/SOSL, gestionar campos y permisos personalizados, desplegar disparadores Apex y seguir registros de depuración directamente desde Claude Code, Cursor, Codex CLI o Antigravity.

Con **15 herramientas y 7.351 tokens sin procesar por turno** (una media de **490 tokens/herramienta**), Salesforce MCP se sitúa en el tramo medio de peso de esquema en Capa 1. No obstante, su esquema combina tutoriales JSON/SOQL en línea con densas enumeraciones DDL administrativas, y en organizaciones reales de Salesforce sus cargas útiles de **Capa 2 (`tools/call`)** —en concreto volcados `describe` de 300–800+ campos, búsquedas SOSL sin `limit` y logs Apex sin procesar— pueden agotar la ventana de contexto casi al instante.

---

## Fuente de datos y métricas clave

| Métrica | Valor medido | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | Sonda `stdio` en vivo de `tools/list` (`mcp_probe.probe_server`) |
| **Objetivo y comando** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **Herramientas expuestas** | **15** | Metadatos SObject, SOQL/SOSL, DML, clases/triggers Apex y logs de depuración |
| **Coste de esquema sin procesar (Turno 1)** | **7.351 tok/turno** | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Promedio por herramienta** | **490 tok/herramienta** | Repartido casi por igual entre descripciones (`48,9 %`) e `inputSchema` |
| **Coste tras minificación (`minify_tool_schema()`)** | **3.685 tok/turno** | `-49,9 %` tras recortar ejemplos JSON en línea y docstrings |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 94,7 %** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Descripciones = `3.593` tok; `15` enumeraciones (`72` valores); profundidad máx. `7` |

---

## Anatomía de Capa 1: manuales SOQL/SOSL en línea y enumeraciones DDL de 17 valores

Sondear `@tsmztech/mcp-server-salesforce` revela un impuesto de Capa 1 en dos partes a través de sus 15 herramientas (91 propiedades totales, con `annotations` presentes en 7 de las 15 herramientas):

1. **Ejemplos JSON en línea y tutoriales SOQL/SOSL (`3.593` tok = 48,9 % del total):** Cinco herramientas incrustan manuales de uso multipárrafo y ejemplos JSON directamente dentro de su `description` superior: `salesforce_aggregate_query` (1.989 chars), `salesforce_manage_debug_logs` (1.471 chars con ejemplos JSON), `salesforce_execute_anonymous` (1.263 chars), `salesforce_query_records` (1.121 chars) y `salesforce_search_all` (1.076 chars con ejemplos SOSL JSON).
2. **Enumeraciones DDL de administración y árboles SOSL de profundidad 7 (`3.199` tok en `inputSchema`):** `salesforce_manage_field` (**799 sin procesar / 673 minificados**) agrupa 20 propiedades que incluyen un **`enum` `type` de 17 valores** de campos Salesforce (`Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail`, etc.) más un `enum` `deleteConstraint`, por lo que la minificación apenas lo reduce (`-15,8 %`). Mientras tanto, `salesforce_search_all` alcanza **profundidad JSON 7** (`objects.items.properties.fields.items.type`) con una enumeración `withClauses.type` de 7 valores.

### Las 5 herramientas más pesadas en `@tsmztech/mcp-server-salesforce`

| Puesto | Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | Tutorial SOQL `GROUP BY` / agregados de 1.989 chars y ejemplos en línea |
| 2 | `salesforce_search_all` | **836** | 406 | Ejemplo SOSL JSON de 1.076 chars + esquema `objects`/`withClauses` de profundidad 7 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 propiedades + **`enum` DDL de 17 valores** para `type` + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | Descripción de 1.471 chars con ejemplos JSON de usuario/nivel/log |
| 5 | `salesforce_query_records` | **536** | 214 | Guía de consulta SOQL de 1.121 chars y reglas de `fields`/`whereClause`/`orderBy` |

La minificación de esquemas recorta `7.351 → 3.685` tokens (`-49,9 %`) al retirar los tutoriales en línea, mientras que el plegado perezoso con `hardfence mcp-diet` rebaja todo el catálogo de 15 herramientas a **387 tokens/turno (`-94,7 %`)**.

---

## Riesgos de Capa 2: explosiones SObject de 800 campos, SOSL sin límite y logs Apex de megabytes

En entornos CRM en producción, la salida de **Capa 2 (`tools/call`)** de Salesforce MCP supera fácilmente su esquema de 7.351 tokens:

1. **Explosiones `describe` empresariales (`salesforce_describe_object`, `salesforce_search_objects`):** Los objetos maduros `Account`, `Opportunity` o `Contact` suelen acumular **300–800+ campos personalizados**. Invocar `salesforce_describe_object` vuelca todo el diccionario de metadatos de campos —incluido cada arreglo de valores picklist, banderas de fórmula y relaciones— en una sola respuesta JSON de decenas de kilobytes.
2. **Ausencia de `limit` en `salesforce_search_all` y logs Apex gigantes (`salesforce_manage_debug_logs`):** La inspección del esquema confirma que **`salesforce_search_all` no posee ningún parámetro `limit` de nivel superior**, y llamar a `salesforce_manage_debug_logs` con `includeBody=true` devuelve trazas de ejecución Apex sin procesar de varios megabytes directamente al contexto.
3. **Arreglos de registros SOQL sin proyección (`salesforce_query_records`):** Consultar arreglos amplios `fields` entre cientos de registros CRM inyecta atributos JSON anidados repetitivos que se reenvían en cada turno posterior.

### Reglas prácticas de higiene para Salesforce

- **Agrega antes de listar:** Ejecuta primero `salesforce_aggregate_query` (`COUNT()`, `SUM()`, resúmenes agrupados) y luego llama a `salesforce_query_records` con una proyección estricta en `fields` y un `limit` pequeño.
- **Mantén `includeBody=false` al inicio:** Lista los IDs de logs de depuración con `salesforce_manage_debug_logs` usando `includeBody=false`, y después recupera únicamente el `logId` exacto tras una barrera de truncamiento de `16KB`.
- **Protege `salesforce_describe_object`:** Prevé salidas masivas en `Account`/`Opportunity` y apóyate en un tope de respuesta de `16KB` (o serialización estructural **Terse** para listas repetitivas de registros SOQL).

---

## Comparativa de 6 soluciones para reducir tokens MCP

En un stack de ingeniería multiservidor (donde 5 servidores residentes que suman **193 herramientas = 99.331 tok/turno** se pliegan a **387 tok/turno**, `-99,6 %`) o en un entorno CRM + desarrollo, seis herramientas reales ofrecen distintos compromisos:

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 proxies extra | Carga perezosa nativa sin proxy en Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + tope opcional | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % menos en esquema inicial | Núcleo Rust + CLI Python / TS / Rust | Soporta `stdio`, Streamable HTTP, OAuth y `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio Go compilado + Web UI | Descubrimiento BM25 + cuarentena contra Tool Poisoning Attack (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker + BD + Web GUI | Separación visual entre CRM Admin y Programación |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ (59,1 % en JSON de GitHub API) | Proxy transparente Python `terse-mcp` | Deduplicación sin pérdida `__terse_table__` en arreglos SOQL y campos |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente MCP `stdio` | **94,7 %** en Salesforce (`7.351 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms`, tope `16KB` para logs Apex/describe y análisis forense offline |

### Análisis de soluciones y compromisos honestos

1. **Anthropic Tool Search (`defer_loading`):** Difiere herramientas pesadas DDL/Apex (`salesforce_manage_field`, `salesforce_write_apex`) hasta que se soliciten en Claude Code (~85 % de ahorro inicial). *Compromiso:* Atado estrictamente a la API de Claude/Anthropic y deja sin comprimir los volcados `describe` de 800 campos.
2. **Atlassian Labs `mcp-compressor`:** Limpia los tutoriales SOQL/SOSL en línea de Salesforce y ofrece `--shrinkfit` (>20.000 chars) recuperable cuando `salesforce_describe_object` se desborda. *Compromiso:* Depende de binarios nativos compilados y carece de análisis forense offline de sesiones.
3. **`mcpproxy-go`:** Sólida opción para equipos RevOps que combinan Salesforce con MCPs comunitarios gracias a su **cuarentena TPA** y verificaciones SARIF. *Compromiso:* Sobrecarga de gestión del demonio Go y sin compresión JSON sin pérdida en Capa 2.
4. **MetaMCP:** Separa `"Salesforce Ops"` de `"Frontend/Backend Dev"` mediante espacios de nombres en su Web GUI para no arrastrar 7.351 tokens de CRM al escribir código no relacionado. *Compromiso:* Requiere Docker/Node.js + base de datos y **no** pliega esquemas dentro de un workspace activo.
5. **Terse:** Ataca directamente la repetición de **Capa 2** en Salesforce, comprimiendo cientos de objetos de campo idénticos en `salesforce_describe_object` o registros en `salesforce_query_records` vía `__terse_table__` sin perder ni un nombre de campo. *Compromiso:* No reduce por sí solo el impuesto de 7.351 tokens del Turno 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa las 15 herramientas de Salesforce de **7.351 → 387 tokens/turno (-94,7 %)**, detiene en `16KB` (`16.384` B) logs Apex de varios megabytes con `includeBody=true` o volcados `describe` de 800 campos y detecta colapsos históricos de caché mediante `token-autopsy`. *Compromisos honestos:* Hoy es solo **`stdio`** (sin Web UI ni proxy remoto Streamable HTTP u OAuth), requiere **Python 3.11+** y aplica un techo duro de truncamiento `>16KB` en lugar de codificación sin pérdida al estilo de Terse.

---

## Guía de autoauditoría en 60 segundos y mitigación para Salesforce

```bash
# 1. Mide el coste de esquema de Salesforce y MCPs co-montados sin conexión (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días en busca de bolas de nieve de describe SObject o logs Apex
uvx hardfence autopsy --days 7
```

- **Saca los esquemas DDL administrativos del Turno 1:** Envuelve `@tsmztech/mcp-server-salesforce` detrás de **`hardfence mcp-diet`** (o **`mcp-compressor`** / **`defer_loading`**) para que `salesforce_manage_field` (`799` tok) y `salesforce_aggregate_query` (`899` tok) se carguen solo cuando hagan falta.
- **Controla organizaciones empresariales grandes:** Combina siempre el tope `16KB` de `mcp-diet` con `salesforce_aggregate_query` primero, `includeBody=false` en logs de depuración y **Terse** si realizas exportaciones SOQL multifila pesadas.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `@tsmztech/mcp-server-salesforce` promedia 490 tokens/herramienta con solo 15 herramientas?
Casi la mitad (`3.593` de `7.351` tokens = `48,9 %`) son tutoriales SOQL/SOSL en línea y ejemplos JSON incrustados en las descripciones (`salesforce_aggregate_query` tiene 1.989 chars por sí sola), mientras que `inputSchema` (`3.199` tok) lleva árboles de búsqueda de profundidad 7 y un `enum` `type` de 17 valores en `salesforce_manage_field`.

### 2. ¿Por qué `salesforce_describe_object` es tan peligroso en organizaciones reales de Salesforce?
Los objetos `Account`, `Opportunity` y `Contact` en producción suelen acumular entre 300 y 800+ campos personalizados y largas listas picklist. Una sola llamada sin protección a `salesforce_describe_object` devuelve decenas de kilobytes de metadatos JSON que siguen reenviándose en cada turno posterior.

### 3. ¿Soporta paginación o `limit` la herramienta `salesforce_search_all`?
No: sondear su `inputSchema` demuestra que `salesforce_search_all` carece de parámetro `limit` en el nivel superior. Usa `salesforce_query_records` (que admite `limit` y proyección explícita `fields`) cuando necesites resultados acotados y mantén activa una barrera de truncamiento de `16KB`.

### 4. ¿Conviene apilar `Terse` con `hardfence mcp-diet` para Salesforce?
Sí, si tu flujo inspecciona repetidamente arreglos amplios de consultas SOQL (`salesforce_query_records`) o metadatos de campos entre `16KB` y `50KB`. `mcp-diet` recorta los esquemas del Turno 1 un `94,7 %` (`7.351 → 387` tok), mientras que `Terse` deduplica sin pérdida las claves CRM repetidas en las salidas de Capa 2.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pares de CRM y operaciones: [HubSpot MCP](../tools/hubspot.md) | [Slack MCP](../tools/slack.md) | [Gmail MCP](../tools/gmail.md) | [Stripe MCP](../tools/stripe.md) | [PostgreSQL MCP](../tools/postgresql.md)
