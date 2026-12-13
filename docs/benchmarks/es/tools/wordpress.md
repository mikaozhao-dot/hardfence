# Benchmark de tokens de WordPress MCP (`docdyhr/mcp-wordpress`): 73 herramientas REST planas frente a adaptadores de 3 metaherramientas y cómo recortar 10.384 tokens un 96,3 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [简体中文](../../zh-CN/tools/wordpress.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Los puentes para WordPress ilustran una bifurcación arquitectónica fundamental de MCP mejor que casi cualquier otro ecosistema CMS. En una **Extracción de esquema de repositorio público** de `docdyhr/mcp-wordpress` (`mcp-wordpress@4.2.20`), exponer cada endpoint REST de WordPress como una herramienta plana individual crea **73 herramientas** que suman **10.384 tokens por turno**, aunque el promedio por herramienta sea relativamente ligero (`142` tokens/herramienta).

De forma crucial, como esas `73` herramientas carecen de docstrings extensos multipárrafo, la simple minificación de esquemas apenas mueve la aguja (`10.384 → 8.623` tokens, **-17,0 %**). En su lugar, recortar la factura del Turno 1 exige plegado estructural: ya sea cambiar a una arquitectura como la oficial GPL-2.0 `WordPress/mcp-adapter` (que expone apenas **3 metaherramientas**) o envolver `docdyhr/mcp-wordpress` detrás de `hardfence mcp-diet` para bajar la carga inicial a **387 tokens/turno** (**-96,3 %**).

---

## Fuente de datos y resumen cuantitativo

| Métrica | Valor extraído | Notas de evidencia y metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extracción estática desde el repositorio publicado y artefactos npm |
| **Repositorio objetivo** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress` (`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`, `mcp-wordpress@4.2.20` `dist/tools/index.js`) |
| **Herramientas expuestas** | `73` | Catálogo plano de un endpoint REST por herramienta (supera el tope de 40 en Cursor) |
| **Tokens de esquema sin procesar** | `10.384` tok/turno | `2.584` `description` superior + `6.405` `inputSchema` + `9` campos `title` |
| **Promedio por herramienta** | `142` tok | Tamaño unitario bajo, pero alta **dispersión de herramientas** en 73 endpoints |
| **Tokens tras minificación (`minify_tool_schema()`)** | `8.623` tok/turno | Solo `-17,0 %` al minificar, demostrando que recortar texto no resuelve la dispersión |
| **Tokens plegados (`hardfence mcp-diet`)** | **`387`** tok/turno | **Reducción del 96,3 %** mediante micronúcleo `mcp_discover` + `mcp_invoke` |
| **Factores principales de sobrecarga** | `Redundant enums`, `Tool sprawl` | 73 endpoints REST planos + enumeraciones repetidas de estado de entrada/página/comentario |

---

## Por qué 73 herramientas planas de WordPress resisten la minificación (análisis de Capa 1)

A diferencia de servidores cargados de documentación como [Shopify Dev MCP](../tools/shopify.md) (donde la minificación elimina el `76,4 %` de prosa), `docdyhr/mcp-wordpress` sufre de **dispersión horizontal de herramientas**:

1. **Fragmentación de un endpoint REST por herramienta (`73` herramientas):** El catálogo `dist/tools/index.js` divide la administración de WordPress en `11` herramientas `wp_seo_*`, `6` `wp_performance_*`, `7` `wp_list_*`, `6` de entradas, `7` de comentarios, `6` de páginas, `6` de usuarios, `5` de medios, `5` de categorías, `5` de etiquetas, `4` de caché, `3` de autenticación y `3` de contraseñas de aplicación. A través de `178` propiedades (profundidad máx. `5`), `inputSchema` suma `6.405` tokens (`61,7 %`), mientras las descripciones ocupan apenas `2.584` tokens (`24,9 %`).
2. **Enumeraciones repetidas de estado y rol (`15` enumeraciones, `70` valores):** `wp_create_post`, `wp_update_post`, `wp_list_posts` y los endpoints equivalentes de páginas y comentarios declaran una y otra vez los mismos `enum` de estado de WordPress (`publish`, `draft`, `pending`, `private`, `future`).
3. **Por qué falla la minificación (`-17,0 %` solamente) y por qué 73 herramientas rompen topes de IDE:** Quitar prosa de 73 herramientas ya concisas deja `8.623` tokens estructurales —todavía demasiado alto, y aún **superando el límite de 40 herramientas de Cursor** (`73 > 40`)—. Solo el plegado en metaherramientas (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` o `defer_loading`) corrige a la vez el peso de tokens y el tope de herramientas.
4. **Contraste arquitectónico con `WordPress/mcp-adapter`:** El repositorio oficial `WordPress/mcp-adapter` (GPL-2.0) evita por completo la dispersión REST al exponer solo **3 metaherramientas de descubrimiento y ejecución** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`), reflejando el mismo patrón que `mcp-diet` aporta externamente a cualquier servidor `stdio`.

### Las 5 herramientas más pesadas en `docdyhr/mcp-wordpress`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | Campos de entrada + `enum` repetidos `status`/`comment_status`/`ping_status` |
| `wp_update_post` | `581` | `367` | Replica el esquema `wp_create_post` + `id` de entrada y arreglos de taxonomía |
| `wp_list_posts` | `456` | `282` | Paginación, rango de fechas, filtros de autor/categoría/etiqueta y ordenación |
| `wp_list_users` | `271` | `120` | Parámetros de filtro por rol/contexto sin campos de paginación `per_page`/`page` |
| `wp_switch_auth_method` | `265` | `229` | Esquema de cambio multi-autenticación (`app-password`, `jwt`, `cookie`, etc.) |

---

## Riesgo de coste en Capa 2: ausencia de paginación y volcados HTML de Gutenberg

Incluso tras plegar el esquema de `10.384` tokens hasta `387` tokens, la **Capa 2 (sobrecarga de respuesta `tools/call`)** puede saturar rápidamente una sesión de edición en WordPress:

- **19 herramientas de lectura/listado carecen de límites `per_page`/`page` en el esquema:** Herramientas como `wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_get_page_revisions` y `wp_seo_site_audit` no exponen topes `per_page` ni `page` en su `inputSchema`. En sitios maduros con decenas de plugins, cientos de usuarios o largos historiales de revisión, una sola llamada vuelca un arreglo JSON sin acotar.
- **HTML renderizado + bloques Gutenberg (`wp_list_posts`, `wp_get_post`, `wp_get_post_revisions`):** Los objetos REST de WordPress devuelven tanto campos sin procesar como renderizados (`content.rendered`, `excerpt.rendered`), comentarios verbosos de bloques `<!-- wp:paragraph -->`, bloques SEO y arreglos hipermedia `_links` HAL en cada entrada.
- **Invalidación de caché durante vistas previas:** Alternar entre revisiones en el panel de WordPress, ajustes CSS o pruebas de plugins supera fácilmente la ventana TTL de 5 minutos, refacturando por completo las cargas REST acumuladas en el historial.

### Mitigaciones prácticas de Capa 2 para WordPress MCP

1. **Acota siempre `per_page` (p. ej., `5`–`10`) y filtra por `status`:** En `wp_list_posts` y otros endpoints paginados, mantén `per_page` bajo en vez de traer lotes predeterminados de 10–100 entradas.
2. **Evita auditorías completas y volcados de revisiones a mitad de edición:** Trata `wp_get_post_revisions`, `wp_search_site` y `wp_seo_site_audit` como diagnósticos puntuales.
3. **Evalúa `WordPress/mcp-adapter` frente a `mcp-diet` + `Terse`:** Si tu stack soporta la API de capacidades de WordPress 6.8+ mediante `WordPress/mcp-adapter` (GPL-2.0), obtienes descubrimiento nativo en 3 metaherramientas; si usas `docdyhr/mcp-wordpress` sobre `stdio`, envuélvelo con `hardfence mcp-diet` (`10.384 → 387` tok + barrera `>16KB`) y opcionalmente apila **Terse** al leer arreglos estructurados de entradas.

---

## Comparativa de 6 herramientas de reducción de tokens MCP para flujos de WordPress

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Claude API y Claude Code | ~85 % menos inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local en flujos de contenido WordPress dentro de Claude |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % menos inicial | Núcleo Rust; CLI Python / TS / Rust | Sólido al combinar herramientas locales con endpoints remotos HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Supera limpiamente el techo de 40 herramientas de Cursor + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + Web GUI | Aísla servidores `"WordPress CMS"` de herramientas de código en workspaces GUI |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en JSON verboso (59,1 % GitHub API) | Proxy transparente Python `terse-mcp` | Deduplica claves JSON REST repetitivas; no reduce el recuento de 73 herramientas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **96,3 %** en WordPress (`10.384 → 387`); **99,6 %** en base 5 servidores (`193` herramientas, `99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas | Colapsa 73 herramientas por debajo del tope de 40 de Cursor (`387` tok) + tope `>16KB` |

### Compromisos arquitectónicos honestos de `hardfence` en WordPress

- **Requiere transporte `stdio` y Python `3.11+`:** `hardfence mcp-diet` envuelve servidores `stdio` locales como `npx -y mcp-wordpress` de forma limpia, pero carece de Web UI y no actúa como proxy remoto Streamable HTTP / OAuth si alojas WordPress MCP de forma remota para un equipo. Usa **Atlassian `mcp-compressor`**, **`mcpproxy-go`** o **MetaMCP** para endpoints HTTP remotos.
- **Truncamiento duro `>16KB` frente a serialización sin pérdida:** Cuando `wp_list_posts` o `wp_get_post_revisions` devuelven `>16KB` de HTML Gutenberg, `hardfence` trunca con pistas de paginación en lugar de realizar plegado de claves JSON sin pérdida al estilo de **Terse**.

---

## Guía de autoauditoría en 60 segundos y manual de configuración

```bash
# 1. Mide si las 73 herramientas de WordPress rompen tu presupuesto o el tope de 40 (sin red)
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días por colapsos de caché o volcados wp_list_* sin paginar
uvx hardfence autopsy --days 7
```

- **Stack editorial y de comercio electrónico:** Envolver `docdyhr/mcp-wordpress` (`10.384` tok) junto a [Shopify Dev MCP](../tools/shopify.md) (`7.459` tok) y [Stripe MCP](../tools/stripe.md) (`6.357` tok) dentro de `mcp-diet` reduce `100` herramientas originales (`24.200` tokens) a **2 metaherramientas (`387` tokens/turno)**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué la minificación de esquemas solo reduce `docdyhr/mcp-wordpress` un 17,0 %?
Porque cada una de sus `73` herramientas REST ya promedia solo `142` tokens (`2.584` tokens totales de descripción entre 73 herramientas). Quitar prosa deja `8.623` tokens de parámetros REST estructurales, por lo que resulta esencial el **plegado de herramientas** (`10.384 → 387`, **-96,3 %**) o un diseño de 3 metaherramientas (`WordPress/mcp-adapter`).

### 2. ¿Alcanza `docdyhr/mcp-wordpress` el límite de 40 herramientas de Cursor?
Sí. Exponer `73` herramientas activas supera el techo de 40 herramientas de Cursor salvo que desactives grupos manualmente o envuelvas el servidor tras un proxy de plegado BM25 (`hardfence mcp-diet`, `mcpproxy-go` o Atlassian `mcp-compressor`), que expone solo de 2 a 5 metaherramientas al cliente.

### 3. ¿Cómo se compara `docdyhr/mcp-wordpress` con el oficial `WordPress/mcp-adapter`?
`docdyhr/mcp-wordpress` mapea endpoints REST de WordPress directamente a `73` herramientas planas (`10.384` tokens), fácil de configurar vía npm (`mcp-wordpress@4.2.20`) pero pesado en Capa 1. El oficial `WordPress/mcp-adapter` (GPL-2.0) utiliza **3 metaherramientas** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) para lograr descubrimiento progresivo nativo dentro de WordPress.

### 4. ¿Qué herramientas de WordPress MCP provocan las peores explosiones de contexto en Capa 2?
Vigila las `19` herramientas de lectura sin límites `per_page`/`page` (`wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_seo_site_audit`) además de llamadas sin paginación a `wp_list_posts` que devuelven HTML renderizado y comentarios de bloques Gutenberg.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Herramientas pares: [Shopify Dev MCP](../tools/shopify.md) | [Stripe MCP](../tools/stripe.md) | [Notion MCP](../tools/notion.md) | [n8n MCP](../tools/n8n.md)
