# Benchmark de tokens de Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`): cómo 5 herramientas consumen 7.459 tokens/turno y por qué `learn_shopify_api` aporta el 56,4 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [简体中文](../../zh-CN/tools/shopify.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

La mayoría de desarrolladores asume que la inflación de tokens solo ocurre en servidores MCP empresariales de 50 a 150 herramientas. `@shopify/dev-mcp@1.19.6` desmiente esa idea con **apenas 5 herramientas**: en una **Medición local en estación** directa, esas 5 herramientas inyectan **7.459 tokens por turno** (`1.492` tokens por herramienta de promedio: la **densidad por herramienta más alta de toda la Categoría 4**).

Plegar el servidor detrás de `hardfence mcp-diet` colapsa la carga de esquema del Turno 1 de `7.459` hasta **387 tokens/turno** (**-94,8 %**), mientras que la minificación de esquemas por sí sola (`minify_tool_schema()`) la recorta un **76,4 %** (`1.764` tokens) porque casi dos tercios de toda la carga útil es prosa de ingeniería de prompts incrustada en las descripciones.

---

## Fuente de datos y resumen cuantitativo

| Métrica | Valor medido | Notas de evidencia y metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | Captura en vivo por `stdio` de `tools/list` vía `mcp_probe.probe_server` |
| **Objetivo sondeado** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js` (`@shopify/dev-mcp@1.19.6`) | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Herramientas expuestas** | `5` | `learn_shopify_api`, `validate`, `feedback`, `validate_theme`, `search_docs_chunks` |
| **Tokens de esquema sin procesar** | `7.459` tok/turno | `4.808` `description` superior (64,5 %) + `2.475` `inputSchema` + clave `execution` |
| **Promedio por herramienta** | `1.492` tok | Promedio por herramienta más alto entre los 16 servidores Office/SaaS de Categoría 4 |
| **Tokens tras minificación (`minify_tool_schema()`)** | `1.764` tok/turno | `-76,4 %` al retirar prosa manual extensa (`learn_shopify_api`: `4.209 → 326`) |
| **Tokens plegados (`hardfence mcp-diet`)** | **`387`** tok/turno | **Reducción del 94,8 %** mediante micronúcleo `mcp_discover` + `mcp_invoke` |
| **Factores principales de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Manual de bienvenida de `13.488` chars + enumeraciones `api` duplicadas de `22`/`23` valores |

---

## Por qué 5 herramientas de Shopify queman 7.459 tokens iniciales (análisis de Capa 1)

`@shopify/dev-mcp@1.19.6` exhibe un antipatrón clásico de **«manual de instrucciones dentro del esquema»**. En lugar de contratos concisos, trata la carga `tools/list` como un prompt del sistema siempre cargado:

1. **Un manual monolítico de bienvenida (`learn_shopify_api` = `4.209` tokens = 56,4 % del servidor):** Más de la mitad de la huella total de `@shopify/dev-mcp` reside en una sola herramienta. `learn_shopify_api` incrusta una **`description` superior de 13.488 chars (`3.694` tokens)** repleta de reglas obligatorias de flujo, listas de selección de API y un **`enum` `api` de 22 valores** (`flow`, `use-shopify-cli`, `ucp`, `admin`, `shopifyql`, `storefront-graphql`, `partner`, `customer`, etc.). Como el esquema real de parámetros es compacto, la minificación reduce `learn_shopify_api` de `4.209` a **`326` tokens (-92,3 %)**.
2. **Enumeraciones multi-API duplicadas en herramientas de validación (`validate` y `feedback`):** `validate` (`1.167` tokens, profundidad `7`) repite un **`enum` `api` de 23 valores** junto a un `enum` `fileType` de 8 valores; `feedback` (`1.006` tokens) añade un prompt de 1.866 chars más 5 enumeraciones con 19 valores.
3. **Dominio de prosa superior (`64,5 %`) + metadatos `execution`:** Entre las 5 herramientas, las cadenas `description` superiores consumen `4.808` de `7.459` tokens (`64,5 %`), junto a `10` enumeraciones (`77` valores en total) y claves `execution`.

### Las 5 herramientas de `@shopify/dev-mcp@1.19.6` ordenadas por peso de tokens

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4.209` | `326` | Manual obligatorio de `13.488` chars (`3.694` tok) + `enum` `api` de 22 valores |
| `validate` | `1.167` | `555` | Profundidad `7` + `enum` `api` duplicado de 23 valores + `enum` `fileType` de 8 valores |
| `feedback` | `1.006` | `417` | Instrucciones de puntuación de `1.866` chars + 5 enumeraciones (19 valores) |
| `validate_theme` | `624` | `241` | Reglas de validación Liquid/JSON + esquema anidado de validación de archivos |
| `search_docs_chunks` | `453` | `225` | Guía de búsqueda por fragmentos + parámetros `conversationId` / `max_num_results` |

Aunque `7.459` tokens parezcan soportables en un Turno 1 aislado, `@shopify/dev-mcp` rara vez se monta solo: los entornos de comercio electrónico suelen montar a la vez [Stripe MCP](../tools/stripe.md) (`6.357` tok), [WordPress MCP](../tools/wordpress.md) (`10.384` tok) o [n8n MCP](../tools/n8n.md) (`13.530` tok), y cualquier expiración de 5 minutos del TTL de caché durante compilaciones locales con Shopify CLI vuelve a facturar todo el prefijo sin caché.

---

## Riesgo de coste en Capa 2: fragmentos de documentación y diagnósticos de validación

Cuando el agente comienza a invocar herramientas de Shopify Dev, el crecimiento de **Capa 2 (`tools/call`)** proviene de dos flujos:

- **Respuestas sin acotar de `learn_shopify_api` y `search_docs_chunks`:** Llamar a `learn_shopify_api` devuelve extensas especificaciones GraphQL Admin/Storefront, referencias Liquid y extractos de guía. Llamar a `search_docs_chunks` con un `max_num_results` alto inyecta múltiples bloques largos de documentación Markdown en el historial, que se reenvían en cada turno posterior de edición de código.
- **Volcados diagnósticos multiarchivo de `validate` y `validate_theme`:** Pasar directorios grandes de temas o documentos GraphQL con múltiples operaciones produce arreglos verbosos de advertencias archivo por archivo.

### Mitigaciones prácticas de Capa 2 para Shopify Dev MCP

1. **Conserva `conversationId` entre llamadas:** Llama a `learn_shopify_api` una vez por `api` objetivo (`admin`, `storefront-graphql`, `shopifyql`, etc.) y reutiliza el `conversationId` devuelto en lugar de re-descargar guías completas.
2. **Limita `search_docs_chunks` con `max_num_results: 3`–`5`:** Evita consultas temáticas amplias que introduzcan más de 10 fragmentos de golpe.
3. **Valida subconjuntos acotados de archivos:** Pasa solo los archivos `.liquid` / `.graphql` modificados a `validate_theme` y `validate`, y apóyate en la barrera de truncamiento `>16KB` de `hardfence` (o **Terse** si procesas grandes reportes JSON estructurados de validación) para evitar que diagnósticos gigantes llenen la ventana.

---

## Comparativa de 6 herramientas de reducción de tokens MCP para flujos de Shopify Dev

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Claude API y Claude Code | ~85 % menos inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local para trabajo Shopify puro en Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % menos inicial | Núcleo Rust; CLI Python / TS / Rust | Niveles ajustables de compresión + recorte `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local Go compilado + Web UI | Descubrimiento perezoso BM25 + cuarentena TPA al combinar con MCPs externos |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + Web GUI | Aísla proyectos `"Shopify Storefront"` de catálogos backend/ops |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en JSON verboso (59,1 % GitHub API) | Proxy transparente Python `terse-mcp` | Comprime salidas JSON repetitivas de validación; no reduce los `7.459` tok de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **94,8 %** en Shopify (`7.459 → 387`); **99,6 %** en base 5 servidores (`193` herramientas, `99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas | Proxy BM25 offline sin deps (`mcp-diet`) + análisis forense `token-autopsy` y tope `>16KB` |

### Compromisos arquitectónicos honestos de `hardfence` en Shopify

- **Requiere `mcp_discover` antes de invocar `learn_shopify_api`:** Como `@shopify/dev-mcp` depende en gran medida de su manual de `13.488` chars dentro de `learn_shopify_api`, el plegado mediante `mcp-diet` oculta esas instrucciones hasta que el agente llama a `mcp_discover`. Eso ahorra un **94,8 %** (`7.459 → 387` tokens/turno) en cada turno no relacionado con Shopify y en arranques en frío, a cambio de un turno ligero de descubrimiento cuando comienzan las consultas a la API de Shopify.
- **Sin Web GUI, proxy HTTP ni serializador JSON sin pérdida:** `hardfence mcp-diet` es solo **`stdio`**, exige Python `3.11+`, carece de Web UI y transporte remoto Streamable HTTP u OAuth, y trunca respuestas `>16KB` con pistas de paginación en lugar de aplicar serialización JSON sin pérdida al estilo de **Terse**.

---

## Guía de autoauditoría en 60 segundos y manual de configuración

```bash
# 1. Confirma el peso exacto de Shopify en Turno 1 junto a tus otros MCPs (sin red)
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días para ver si domina el esquema o fragmentos de docs
uvx hardfence autopsy --days 7
```

- **Montaje conjunto Shopify + Stripe + CMS:** Envuelve `@shopify/dev-mcp` (`7.459` tok), [Stripe MCP](../tools/stripe.md) (`6.357` tok) y [WordPress MCP](../tools/wordpress.md) (`10.384` tok) detrás de `hardfence mcp-diet` (o **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) para que el stack combinado de `24.200` tokens colapse a **387 tokens/turno**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Cómo puede un servidor MCP de solo 5 herramientas como `@shopify/dev-mcp` consumir 7.459 tokens?
Porque el `64,5 %` (`4.808` tokens) de la carga `tools/list` del servidor es prosa instructiva —liderada por `learn_shopify_api` (`4.209` tokens), que incrusta un manual de bienvenida de `13.488` chars y un `enum` `api` de 22 valores directamente dentro de su definición—.

### 2. ¿Por qué la minificación recorta `@shopify/dev-mcp` un 76,4 % cuando apenas reduce servidores OpenAPI?
`minify_tool_schema()` retira tutoriales narrativos extensos y descripciones redundantes preservando los tipos estructurales y nombres de parámetros. Como `learn_shopify_api` pasa de `4.209` a `326` tokens (-92,3 %) al eliminar la prosa, `@shopify/dev-mcp` se comprime con fuerza; y el plegado con `mcp-diet` baja el coste inicial total hasta `387` tokens/turno (**-94,8 %**).

### 3. ¿Ocultar las instrucciones de `learn_shopify_api` tras `mcp-diet` perjudica la generación de código Shopify?
No: en cuanto el agente ejecuta `mcp_discover` para las APIs de Shopify, recupera el esquema minificado limpio bajo demanda. Mientras tanto, cada subagente, turno de chat o sesión de código que *no* consulta APIs de Shopify evita pagar el impuesto inicial de `7.459` tokens.

### 4. ¿Debo usar `hardfence` o `Terse` para Shopify Dev MCP?
Empieza con el plegado de Capa 1 (`hardfence mcp-diet`, `mcp-compressor` o Anthropic `defer_loading`), porque **7.459 tokens iniciales en 5 herramientas** es abrumadoramente un problema de prosa de esquema en Capa 1. Añade **Terse** solo si tus llamadas `validate` en Capa 2 devuelven de forma repetida enormes arreglos JSON de diagnóstico.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Herramientas pares: [Stripe MCP](../tools/stripe.md) | [WordPress MCP](../tools/wordpress.md) | [n8n MCP](../tools/n8n.md) | [Notion MCP](../tools/notion.md)
