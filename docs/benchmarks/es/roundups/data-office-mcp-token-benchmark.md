[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens MCP para Bases de Datos, Conocimiento y Ofimática/SaaS (23 servidores): 703 herramientas, 329.366 tokens/turno y 6 herramientas comparadas

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Los conectores de bases de datos y las integraciones de ofimática/SaaS forman la columna vertebral silenciosa de los agentes empresariales de IA, y exponen el **rango de densidad de tokens** más amplio de todo el ecosistema Model Context Protocol. En los **23 servidores de las Categorías 3 y 4** auditados en nuestro [Benchmark maestro de 50 servidores](./50-mcp-token-benchmark.md), la huella total alcanza **703 herramientas ascendentes** y **329.366 tokens brutos de esquema por turno** (**169.619 tokens** minificados):

- **Categoría 3 — Bases de Datos y Data Warehouse (7 servidores):** **166 herramientas**, **57.944 tokens brutos/turno** (**28.957 minificados**), abarcando desde un envoltorio de 1 herramienta y `77` tokens en [`mysql`](../tools/mysql.md) hasta [`mongodb`](../tools/mongodb.md) con `34.827` tokens.
- **Categoría 4 — Ofimática, Conocimiento, SaaS y Automatización (16 servidores):** **537 herramientas**, **271.422 tokens brutos/turno** (**140.662 minificados**), desde [`obsidian`](../tools/obsidian.md) (`2.714` tok) y [`gbrain`](../tools/gbrain.md) (`9` herramientas, `3.471` tok) hasta [`home-assistant`](../tools/home-assistant.md) (`88.301` tok) y [`google-drive`](../tools/google-drive.md) (`42.764` tok).

Esta dispersión extrema —más de **1.146×** entre el servidor más ligero (`77` tokens) y el más pesado (`88.301` tokens) de este resumen— demuestra por qué fallan las reglas empíricas ciegas y por qué medir pesos exactos antes de desplegar un proxy evita envoltorios con retorno negativo.

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúan con imparcialidad, detallando sus fortalezas verificadas, compromisos reales y enlaces oficiales a repositorios o documentación. Las limitaciones propias de `hardfence` —transporte exclusivamente `stdio`, ausencia de Web UI o proxy HTTP/OAuth remoto, requisito de Python `>=3.11` y truncamiento estricto a `16KB` (`16.384 B`)— se documentan con la misma transparencia, y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

---

## Metodología y Fuente de datos

Todos los conteos se calculan de forma determinista con `estimate_tokens()` de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Entre estos 23 servidores:
- **12 servidores (`Medición local en estación` / `local_measured`)** se midieron directamente en una estación macOS mediante sondas `stdio` en vivo (`mcp_probe.probe_server`) o cachés MCP de Antigravity (`2` servidores de bases de datos + `10` de ofimática/SaaS; rutas de directorio personal redactadas).
- **11 servidores (`Extracción de esquema de repositorio público` / `public_repo_extracted`)** se extrajeron directamente de repositorios GitHub fijados o compilaciones publicadas en npm (`5` de bases de datos + `6` de ofimática/SaaS).

Ten en cuenta que [`gbrain`](../tools/gbrain.md) (`9` herramientas = `3.471` tok/turno) también forma parte de la **línea base bloqueada de 5 servidores de estación** (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502, `gbrain` 9/3.471 → **`193` herramientas = `99.331` tok/turno → `387` tok/turno `-99,6 %`**; más `comfy-mcp` `39` herramientas ≈ `19.341` tok/turno, con telemetría viva v0.10.0 de `17.510` tok, llegando a `232` herramientas / `118.672` tok/turno).

---

## Categoría 3: Benchmark MCP de Bases de Datos y Data Warehouse (7 servidores)

| Puesto | Servidor (`slug`) | Fuente de datos | Herramientas | Tokens brutos | Media / herram. | Minificados | Plegado | Reducción | Herramientas más pesadas (tok brutos) y matices |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | Extracción de esquema de repositorio público | 49 | 34.827 | 711 | 16.233 | 387 | 98,9 % | `atlas-streams-build` (5.495); `export` (3.590); `explain` (3.578). *Catálogo completo de 49 herramientas; 27 básicas se registran sin credenciales Atlas API.* |
| 2 | [`supabase`](../tools/supabase.md) | Medición local en estación | 37 | 10.500 | 284 | 5.215 | 387 | 96,3 % | `create_notebook` (1.414); `query_logs` (808); `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | Extracción de esquema de repositorio público | 54 | 8.328 | 154 | 4.262 | 387 | 95,4 % | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | Extracción de esquema de repositorio público | 9 | 1.964 | 218 | 1.529 | 387 | 80,3 % | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | Extracción de esquema de repositorio público | 8 | 1.286 | 161 | 899 | 387 | 69,9 % | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`; el archivado `@modelcontextprotocol/server-postgres` de 1 herramienta mide 42 tok.* |
| 6 | [`sqlite`](../tools/sqlite.md) | Medición local en estación | 8 | 962 | 120 | 742 | 387 | 59,8 % | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite`; el paquete oficial Python `mcp-server-sqlite==2025.4.25` falla bajo Python 3.14 / `mcp` 2.x.* |
| 7 | [`mysql`](../tools/mysql.md) | Extracción de esquema de repositorio público | 1 | 77 | 77 | 77 | 387 | **-402,6 %** | `mysql_query` (77). *Véase la advertencia de equilibrio abajo.* |
| **—** | **Subtotal Cat 3** | **2 Local / 5 Repo** | **166** | **57.944** | **349** | **28.957** | **387 / proxy** | **—** | **`mongodb` por sí solo = 60,1 % de todos los tokens de esquema de bases de datos** |

### Advertencia honesta de equilibrio: por qué `mysql` muestra `-402,6 %` al plegarse en solitario

Observa la fila `#7` ([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`): expone una sola herramienta `mysql_query` que consume apenas **77 tokens brutos**. Todo proxy de descubrimiento diferido tiene una huella fija de micronúcleo (`387` tokens para `mcp_discover` + `mcp_invoke` en `hardfence mcp-diet`). Envolver un servidor de 77 tokens detrás de un proxy dedicado de 387 tokens incrementa la sobrecarga inicial en **+310 tokens (`-402,6 %`)**.

De esa medición se desprenden dos reglas prácticas:
1. **No envuelvas en solitario un servidor SQL de una sola herramienta.** Deja `benborla/mcp-server-mysql` (`77` tok) o el servidor Postgres archivado de 1 herramienta de Anthropic (`42` tok) sin envoltorio si es tu único servidor, o agrúpalo dentro de una **pila multiplexada multiservidor** donde el proxy de `387` tokens ya quede amortizado entre servidores más pesados.
2. **Vigila los paquetes SQL multiherramienta:** Por el contrario, `mysql.yaml` de `googleapis/mcp-toolbox` define **11 herramientas MySQL tipadas** (`execute_sql`, `list_tables`, etc.), y plataformas completas como [`mongodb`](../tools/mongodb.md) (`34.827` tok) o [`supabase`](../tools/supabase.md) (`10.500` tok) superan el punto de equilibrio del proxy entre `27×` y `90×`.

---

## Categoría 4: Benchmark MCP de Ofimática, Conocimiento, SaaS y Automatización (16 servidores)

| Puesto | Servidor (`slug`) | Fuente de datos | Herramientas | Tokens brutos | Media / herram. | Minificados | Plegado | Reducción | Herramientas más pesadas (tok brutos) y matices |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | Extracción de esquema de repositorio público | 87 | 88.301 | 1.015 | 30.336 | 387 | 99,6 % | `ha_manage_backup` (4.208); `ha_manage_app` (3.585); `ha_get_logs` (3.146). *Por defecto `ENABLE_TOOL_SEARCH=false`; fijar `=true` activa `/catalog/search` integrado.* |
| 2 | [`google-drive`](../tools/google-drive.md) | Extracción de esquema de repositorio público | 131 | 42.764 | 326 | 29.624 | 387 | 99,1 % | `applyParagraphStyle` (1.863); `formatGoogleDocParagraph` (1.793); `styleDocTable` (1.433). *Agrupa Drive, Docs, Sheets, Slides, Calendar y administración.* |
| 3 | [`notion`](../tools/notion.md) | Medición local en estación | 24 | 23.921 | 997 | 22.030 | 387 | 98,4 % | `API-update-page-markdown` (1.794); `API-post-search` (1.459); `API-patch-page` (1.215) |
| 4 | [`gmail`](../tools/gmail.md) | Extracción de esquema de repositorio público | 14 | 14.167 | 1.012 | 3.890 | 387 | 97,3 % | `draft_gmail_message` (3.899); `send_gmail_message` (3.601); `get_gmail_message_content` (1.395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | Medición local en estación | 19 | 14.153 | 745 | 6.190 | 387 | 97,3 % | `im_v1_chat_create` (2.299); `bitable_v1_appTable_create` (2.142); `im_v1_message_create` (1.262). *Preajuste por defecto 19; `-t preset.all` expone 100+ herramientas.* |
| 6 | [`confluence`](../tools/confluence.md) | Medición local en estación | 35 | 13.784 | 394 | 6.345 | 387 | 97,2 % | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`sooperset/mcp-atlassian` solo Confluence.* |
| 7 | [`n8n`](../tools/n8n.md) | Extracción de esquema de repositorio público | 29 | 13.530 | 467 | 8.989 | 387 | 97,1 % | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | Medición local en estación | 21 | 11.753 | 560 | 5.037 | 387 | 96,7 % | `hubspot-search-objects` (1.252); `hubspot-create-property` (1.180); `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | Extracción de esquema de repositorio público | 73 | 10.384 | 142 | 8.623 | 387 | 96,3 % | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73) frente al oficial `WordPress/mcp-adapter` (3 metaherramientas).* |
| 10 | [`shopify`](../tools/shopify.md) | Medición local en estación | 5 | 7.459 | 1.492 | 1.764 | 387 | 94,8 % | `learn_shopify_api` (4.209); `validate` (1.167); `feedback` (1.006). *Mayor promedio por herramienta (1.492 tok) entre los 50 servidores.* |
| 11 | [`salesforce`](../tools/salesforce.md) | Medición local en estación | 15 | 7.351 | 490 | 3.685 | 387 | 94,7 % | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | Medición local en estación | 22 | 6.357 | 289 | 3.031 | 387 | 93,9 % | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` migró al endpoint alojado `mcp.stripe.com`.* |
| 13 | [`slack`](../tools/slack.md) | Extracción de esquema de repositorio público | 22 | 5.744 | 261 | 3.693 | 387 | 93,3 % | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | Medición local en estación | 16 | 5.569 | 348 | 2.541 | 387 | 93,1 % | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | Medición local en estación | 9 | 3.471 | 386 | 3.095 | 387 | 88,9 % | `remember` (736); `context_pack` (632); `recall` (613). *Parte de la línea base de 5 servidores de estación.* |
| 16 | [`obsidian`](../tools/obsidian.md) | Medición local en estación | 15 | 2.714 | 181 | 1.789 | 387 | 85,7 % | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| **—** | **Subtotal Cat 4** | **10 Local / 6 Repo** | **537** | **271.422** | **505** | **140.662** | **387 / proxy** | **—** | **Combinado Cat 3+4 = 23 servidores, 703 herramientas, 329.366 tok brutos (169.619 min)** |

### Patrones clave en MCPs de Datos y Ofimática

1. **Pocas herramientas no equivale a factura baja:** [`shopify`](../tools/shopify.md) (`@shopify/dev-mcp`) registra solo **5 herramientas**, pero quema **7.459 tokens (`1.492` tok/herramienta)**, liderado por `learn_shopify_api` (`4.209` tokens), el mayor promedio por herramienta de los 50 servidores. [`gmail`](../tools/gmail.md) (`14` herramientas, `14.167` tokens) promedia de forma similar `1.012` tokens/herramienta porque `draft_gmail_message` (`3.899`) y `send_gmail_message` (`3.601`) empaquetan extensas guías HTML/MIME.
2. **Empaquetadores de suite frente a servidores enfocados en una aplicación:** [`google-drive`](../tools/google-drive.md) (`piotr-agier/google-drive-mcp`) agrupa Drive, Docs, Sheets, Slides, Calendar y administración multicuenta en **131 herramientas (`42.764` tokens)**, superando tanto el límite de 40 herramientas de Cursor como el de 128 funciones de OpenAI. Por su parte, [`wordpress`](../tools/wordpress.md) (`docdyhr/mcp-wordpress`, `73` herramientas, `10.384` tokens) contrasta claramente con el oficial `WordPress/mcp-adapter`, que evita el inflado inicial mediante 3 metaherramientas de descubrimiento.
3. **El riesgo de Capa 2 (`tools/call`) es extremo en SaaS y Bases de Datos:** Consultar una colección MongoDB sin filtros, volcar un rango de 500 filas en Airtable/Google Sheets o leer hilos largos de Gmail/Slack/Confluence inyecta cargas masivas en JSON o HTML al historial, reenviadas en cada turno posterior.

---

## Comparativa imparcial de 6 soluciones de reducción de tokens MCP

| Solución | Objetivo principal | Transporte y clientes | Ahorro verificado | Entorno / Licencia | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Managed API y Claude Code | **~85 %** inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Regex/BM25 en servidor (`defer_loading: true`) (Propietario) | Bloqueado a Claude API y Claude Code; no se traslada a Cursor/Codex/Antigravity; sin compresión de respuestas en Capa 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; cualquier cliente MCP | **70 %–97 %** de reducción inicial de esquemas | Núcleo Rust compilado + bindings Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Dependencias nativas compiladas; clave cuando se usan servidores SaaS alojados con OAuth (`mcp.stripe.com`, Confluence Cloud), pero carece de `autopsy` sin conexión de repetición de sesiones. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | `stdio`, `streamable-http`, `sse`; cualquier cliente MCP | Alta reducción inicial vía BM25; evita límites 40/128 | Demonio Go compilado + Web UI + cuarentena TPA (MIT) | El demonio y las aprobaciones de cuarentena añaden peso para configuraciones personales simples de BD/notas; sin compresión JSON sin pérdida en Capa 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento por Workspace | `stdio`, `streamable-http`, `sse`; cualquier cliente MCP | Depende de la división manual de workspaces | Docker Compose + Node.js + BD + Web GUI (MIT) | Las herramientas dentro de un workspace `"Data & CRM"` activo siguen cargando completas; huella de Docker/BD; el README oficial señala retrasos de mantenimiento. |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Proxy transparente `stdio` | **59,1 %** en cargas GitHub; **40 %–80 %+** en arreglos JSON verbosos; **22,6 %** en coste de resultados MCP (0,71 % de sesión total) | Python `terse-mcp==0.52.2` mediante `__terse_dict__` + `__terse_table__` sin pérdida (MIT) | No pliega esquemas iniciales `tools/list` (`home-assistant` `88.301` o `google-drive` `42.764` quedan intactos por sí solos); añade cebador; apilar con un plegador de Capa 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + tope `16KB` + Forense | Solo `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6 %** en pila de 5 servidores (`99.331 → 387`); **98,62 %** en demo de 93 herramientas (`28.050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turno) + `token-autopsy`; Python puro `>=3.11` stdlib, 0 deps, AST cero red (MIT; PyPI `hardfence v1.1.3`) | Solo `stdio` actualmente (sin Web UI ni proxy remoto HTTP/OAuth — no puede proxificar directamente `mcp.stripe.com` alojado); Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de re-codificación JSON sin pérdida. |

Enlaces a documentación: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Repositorio Terse](https://github.com/inth3shadows/terse) · [Repositorio `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Auditoría CLI en 60 segundos y matriz de decisión

```bash
# 1. Medir la huella activa de esquemas DB/Ofimática/SaaS sin conexión
uvx hardfence mcp-audit

# 2. Comprobar si la repetición de esquemas o consultas gigantes dominan tu factura de 7 días
uvx hardfence autopsy --days 7
```

- **Omite el plegado aislado en servidores de una sola herramienta con `<400` tokens** como [`mysql`](../tools/mysql.md) (`77` tok) o Postgres de 1 herramienta (`42` tok); pliégalos únicamente al multiplexarlos dentro de una pila multiservidor.
- **Elige Atlassian Labs `mcp-compressor`** cuando tu pila de Ofimática/SaaS dependa de endpoints remotos **Streamable HTTP / OAuth** (como Stripe alojado `0.3.x` o Atlassian Cloud).
- **Elige `mcpproxy-go`** al agregar bases de datos locales junto a servidores SaaS de terceros con cuarentena TPA y comprobaciones SARIF.
- **Elige MetaMCP** cuando los equipos necesiten aislamiento de workspaces gobernado por Web GUI (`Finance & CRM` frente a `Read-Only Analytics`) con interruptores por herramienta.
- **Apila Terse debajo de un plegador de Capa 1** cuando consultas SQL/MongoDB/Airtable/Sheets devuelvan grandes arreglos repetitivos de filas que necesites comprimir sin pérdida (`40 %–80 %+`) en lugar de truncar a `16KB`.
- **Elige `hardfence` (`mcp-diet` + `token-autopsy`)** para pilas locales `stdio` (`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`) que requieran plegado sin dependencias a `387` tokens, disyuntor de `16KB` para consultas desbocadas y análisis forense de facturación sin conexión.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Cuándo ahorra realmente tokens un servidor MCP de base de datos detrás de un proxy plegador?
Únicamente cuando su huella de esquema bruto supera el coste de micronúcleo del proxy (`387` tokens en `hardfence mcp-diet`) o cuando comparte un proxy con otros servidores. [`mongodb`](../tools/mongodb.md) (`34.827` → `387`, `-98,9 %`), [`supabase`](../tools/supabase.md) (`10.500` → `387`, `-96,3 %`) y [`redis`](../tools/redis.md) (`8.328` → `387`, `-95,4 %`) ahorran notablemente incluso solos; [`mysql`](../tools/mysql.md) (`77` tokens) pierde tokens (`-402,6 %`) si se pliega en solitario.

### 2. ¿Cómo puedo reducir `home-assistant` (`88.301` tokens) o `feishu-lark` (`14.153` → `100+` herramientas) sin un proxy?
Ambos exponen indicadores propios del servidor: `ha-mcp` soporta `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) para evitar cargar los `87` esquemas de entrada, mientras que `@larksuiteoapi/lark-mcp` arranca por defecto con un preajuste de `19` herramientas salvo que pases `-t preset.all`. Usa un proxy de Capa 1 cuando montes varios servidores juntos para compartir una única superficie de `387` tokens.

### 3. ¿Por qué mantuvo `notion` 22.030 tokens incluso tras la minificación estructural?
[`notion`](../tools/notion.md) (`@notionhq/notion-mcp-server`, `24` herramientas, `23.921` tokens brutos) obtiene casi todo su peso de árboles JSON Schema profundamente anidados para bloques, propiedades y texto enriquecido (`API-update-page-markdown` `1.794` brutos / `1.330` minificados), no de prosa extensa, por lo que el descubrimiento diferido resulta indispensable para lograr ahorros reales.

### 4. ¿Qué ocurrió con la compatibilidad de `@stripe/mcp` y `mcp-server-sqlite`?
`@stripe/mcp@0.2.5 --tools=all` es la última versión local `stdio` (`22` herramientas, `6.357` tokens); `@stripe/mcp@0.3.x` trasladó las definiciones al endpoint alojado `https://mcp.stripe.com` (exigiendo soporte HTTP/OAuth como `mcp-compressor` o `mcpproxy-go`). En SQLite, `jparkerweb/mcp-sqlite` (`8` herramientas, `962` tokens) funciona sin problemas, mientras que el antiguo paquete oficial Python `mcp-server-sqlite==2025.4.25` falla bajo Python 3.14 / `mcp` 2.x.

### 5. ¿Dónde puedo consultar los benchmarks individuales de las 23 herramientas de las Categorías 3 y 4?
Haz clic en cualquier enlace de las tablas anteriores —como [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md) o [`gbrain`](../tools/gbrain.md)— o regresa al [Benchmark maestro de 50 servidores](./50-mcp-token-benchmark.md) y al [Índice de benchmarks](../index.md).
