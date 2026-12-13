[English](../../en/roundups/50-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de consumo de tokens de 50 servidores MCP: 2.453 herramientas, 1.070.315 tokens brutos por turno y comparativa de 6 arquitecturas de reducción

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar servidores de Model Context Protocol (MCP) a Claude Code, Cursor, Codex CLI o Antigravity convierte a un modelo de lenguaje en un operador directo sobre líneas de tiempo de vídeo, planos de control en la nube, paneles de observabilidad, bases de datos y APIs SaaS empresariales. Al mismo tiempo, introduce un impuesto silencioso y recurrente de tokens de entrada en cada turno. Cada cliente MCP consulta `tools/list` al arrancar e inyecta el arreglo completo de esquemas JSON en el prefijo del sistema del modelo, mucho antes de que el usuario escriba una instrucción o abra un archivo.

Para cuantificar ese coste de forma empírica en lugar de depender de estimaciones informales, auditamos **50 servidores MCP reales** repartidos en cuatro dominios operativos: **Vídeo y Creatividad (12)**, **Navegador, Desarrollo e Infraestructura Cloud (15)**, **Bases de Datos y Data Warehouse (7)** y **Ofimática, Conocimiento, SaaS y Automatización (16)**. En conjunto, estos 50 servidores exponen **2.453 herramientas ascendentes** que consumen **1.070.315 tokens brutos de esquema por turno** (**522.162 tokens** incluso tras aplicar minificación estructural JSON). Al enrutarlos detrás de un micronúcleo determinista de descubrimiento diferido de dos herramientas (`hardfence mcp-diet`), la sobrecarga inicial por servidor se reduce a una constante fija de **387 tokens/turno**.

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas evaluadas a continuación —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se analizan con imparcialidad, detallando sus fortalezas verificadas, compromisos reales y enlaces oficiales a repositorios o documentación. Las propias limitaciones de `hardfence` —transporte exclusivamente `stdio`, ausencia de Web UI o proxy remoto HTTP/OAuth, requisito de Python `>=3.11` y truncamiento estricto de respuestas a `16KB` (`16.384 B`) en lugar de re-codificación JSON sin pérdida— se documentan con la misma transparencia, y todas las mediciones locales pueden reproducirse sin conexión con `uvx hardfence mcp-audit`.

---

## Metodología y frontera de procedencia de datos

Cada cifra de este benchmark se calculó de forma determinista a partir de definiciones JSON reales de `tools/list` mediante el estimador sin dependencias de `hardfence` (`schema_minifier.py`, `estimate_tokens()`):

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

Aquí `utf8_bytes` representa la longitud en bytes UTF-8 serializados del nombre, la descripción y los parámetros JSON Schema de la herramienta, mientras que `punct_count` cuenta los signos estructurales JSON (`{}[]:,"`). La minificación estructural se mide mediante `minify_tool_schema()`, que elimina descripciones prolijas, claves de metadatos y sugerencias redundantes conservando nombres de campos obligatorios, tipos y formas superficiales de parámetros.

Para mantener una trazabilidad empírica estricta, las 50 entradas se dividen en dos niveles explícitos de **Fuente de datos**:

1. **Medición local en estación (`local_measured` — 30 servidores):** Capturados directamente desde procesos `stdio` activos de servidores MCP en una estación de trabajo macOS de producción (`mcp_probe.probe_server`) o desde cachés locales persistidas de esquemas MCP de Antigravity. Se omiten los prefijos locales de directorio personal por higiene de la estación, sustituyéndolos por identificadores genéricos de sonda o caché.
2. **Extracción de esquema de repositorio público (`public_repo_extracted` — 20 servidores):** Extraídos directamente de commits fijados en GitHub, archivos oficiales de instantáneas de herramientas o compilaciones publicadas en npm cuando no había disponible un demonio local, credenciales SaaS en la nube o entorno de escritorio. Los SHA exactos de commit y las rutas de archivo fuente figuran en cada análisis individual.

### Resumen por categoría y distribución entre dominios

| Resumen de categoría | Servidores (`Local` / `Repo`) | Herramientas ascendentes | Tokens brutos / turno | Tokens minificados | Proxy plegado (`mcp-diet`) | Servidor más pesado en categoría |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [Vídeo y Creatividad](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233.353 | 123.668 | 387 / proxy | [`davinci-resolve`](../tools/davinci-resolve.md) (37 herramientas, 39.780) |
| [Navegador, Desarrollo e Infraestructura Cloud](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1.064 | 507.596 | 228.875 | 387 / proxy | [`sentry`](../tools/sentry.md) (90.743) |
| [Bases de Datos y Data Warehouse](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57.944 | 28.957 | 387 / proxy | [`mongodb`](../tools/mongodb.md) (34.827) |
| [Ofimática, Conocimiento, SaaS y Automatización](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271.422 | 140.662 | 387 / proxy | [`home-assistant`](../tools/home-assistant.md) (88.301) |
| **Total de los 50 servidores evaluados** | **50 (30 / 20)** | **2.453** | **1.070.315** | **522.162** | **387 / pila** | **`sentry` (90.743)** |

De las cifras agregadas sobresalen tres conclusiones estructurales:

- **Desarrollo, Cloud y SaaS concentran la mayor parte del volumen:** La categoría 2 (`507.596` tokens, `47,4 %` del total) y la categoría 4 (`271.422` tokens, `25,4 %`), sumadas a la categoría 1 (`233.353` tokens, `21,8 %`), generan el **94,6 %** de todo el peso inicial de esquemas.
- **La minificación por sí sola apenas ahorra ~51 %:** Eliminar prosa descriptiva y metadatos reduce el catálogo de 50 servidores de `1.070.315` a `522.162` tokens (`-51,2 %`). Eso sigue dejando más de medio millón de tokens de JSON Schema estático, más de 2,5× una ventana de contexto de 200k.
- **Los límites estrictos de los clientes se activan mucho antes que el límite de contexto:** Cinco servidores de este estudio superan por sí solos el **tope de 40 herramientas de Cursor** ([`premiere-pro`](../tools/premiere-pro.md) con 283, [`linear`](../tools/linear.md) con 198, [`cloudflare`](../tools/cloudflare.md) con 172, [`github`](../tools/github.md) con 158 y [`azure`](../tools/azure.md) con 133), y esos mismos cinco servidores rompen individualmente el **límite de 128 funciones de OpenAI**.

---

## Línea base real en estación de trabajo: 5 servidores residentes (99.331 → 387 tokens/turno)

Antes de examinar los 50 servidores por separado, conviene observar qué ocurre en una estación de trabajo real de ingeniería y producción audiovisual que mantiene cinco servidores MCP activos simultáneamente:

| Servidor MCP | Fuente de datos | Rol en el flujo | Herramientas | Tokens brutos / turno | Media / herram. | Minificados | Plegado (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Medición local en estación | Línea de tiempo NLE, página Color, Media Pool, Deliver | 37 | 39.780 | 1.075 | 3.411 | 387 (-99,0 %) |
| [`libtv`](../tools/libtv.md) | Medición local en estación | Lienzo generativo de vídeo/imagen y storyboards | 70 | 38.413 | 549 | 23.787 | 387 (-99,0 %) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Medición local en estación | Inspección en vivo del navegador y control de publicación | 33 | 9.165 | 278 | 6.073 | 387 (-95,8 %) |
| [`editroom`](../tools/editroom.md) | Medición local en estación | Montaje rápido, subtítulos y utilidades de audio | 44 | 8.502 | 193 | 6.792 | 387 (-95,4 %) |
| [`gbrain`](../tools/gbrain.md) | Medición local en estación | Base de conocimiento del proyecto y memoria persistente | 9 | 3.471 | 386 | 3.095 | 387 (-88,9 %) |
| **Subtotal de 5 servidores residentes** | **Medición local en estación** | **Pila permanente de estación de trabajo** | **193** | **99.331** | **515** | **43.158** | **387 (-99,6 %)** |
| *(Opcional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Medición local en estación | Puente local de flujos de nodos ComfyUI | +39 | ≈ +19.341 | 496 | +3.909 | Incluido en 387 |
| **Pila ampliada de 6 servidores** | **Medición local en estación** | **Estación completa NLE + nodos ComfyUI** | **232** | **118.672 (>118k)** | **512** | **47.067** | **387 (-99,7 %)** |

*(Nota de telemetría sobre [`comfy-mcp`](../tools/comfy-mcp.md): la línea base canónica bloqueada es de `39` herramientas ≈ `19.341` tok/turno; una medición local en vivo mediante `stdio` sobre `comfy_mcp` v0.10.0 arroja `39` herramientas = `17.510` tokens brutos, reflejando un ligero recorte de docstrings en el repositorio manteniendo exactamente las mismas 39 herramientas.)*

Sin plegado diferido, montar esos cinco servidores residentes consume **99.331 tokens de entrada en el turno 1** —casi la mitad de una ventana de contexto de 200k tokens— antes de que el modelo lea una sola línea de código o datos del proyecto. Al multiplexarlos mediante `hardfence mcp-diet`, las 193 herramientas ascendentes quedan detrás de dos herramientas compactas de micronúcleo (`mcp_discover` + `mcp_invoke`), reduciendo el gasto inicial de esquema de **99.331 → 387 tokens/turno (-99,6 %)**.

---

## Tabla maestra completa: benchmark de tokens de los 50 servidores MCP

La siguiente tabla ordena los **50 servidores MCP evaluados** de mayor a menor consumo inicial (`raw_tokens`) por turno. Cada fila enlaza con su análisis individual detallado y recoge el coste plegado (`387`), el porcentaje de reducción frente a la carga directa del servidor, etiquetas de diagnóstico de inflado, las herramientas más pesadas y advertencias críticas de configuración.

| Puesto | Servidor (`slug`) | Categoría | Fuente de datos | Herram. | Tokens brutos | Media / herram. | Minificados | Plegado | Reducción | Etiquetas de inflado | Herramientas más pesadas (tok brutos) y matices de modo |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | Dev & Cloud | Medición local en estación | 79 | 90.743 | 1.149 | 29.804 | 387 | 99,6 % | Verbose prose, Deep schemas, Redundant enums | `get_issue_details` (5.295); `get_alert_rule` (2.966); `get_issue_activity` (2.304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | Office & SaaS | Extracción de esquema de repositorio público | 87 | 88.301 | 1.015 | 30.336 | 387 | 99,6 % | Verbose prose, Deep schemas, Redundant enums | `ha_manage_backup` (4.208); `ha_manage_app` (3.585); `ha_get_logs` (3.146). *Por defecto `ENABLE_TOOL_SEARCH=false`; el modo integrado `=true` lo mitiga.* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | Dev & Cloud | Medición local en estación | 198 | 77.477 | 391 | 29.473 | 387 | 99,5 % | Deep schemas, Redundant enums, Tool sprawl | `linear_searchIssues` (2.098); `linear_updateDocument` (1.134); `linear_createManagedOAuthApplication` (1.016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` tiene 5 herramientas.* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | Dev & Cloud | Medición local en estación | 63 | 63.122 | 1.002 | 19.211 | 387 | 99,4 % | Verbose prose, Deep schemas, Redundant enums | `get_window_state` (3.995); `start_session` (2.428); `drag` (2.263). *Sonda en vivo `63.122` tok frente a instantánea en caché Antigravity de `41.836` tok.* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | Dev & Cloud | Extracción de esquema de repositorio público | 172 | 55.112 | 320 | 30.560 | 387 | 99,3 % | Deep schemas, Redundant enums, Tool sprawl | `query_worker_observability` (1.997); `get_bots_data` (1.506); `get_http_data` (1.496). *Agregado por workers de dominio; el nuevo `cloudflare/mcp` usa fachada Code Mode de 2 herramientas.* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | Dev & Cloud | Medición local en estación | 39 | 52.954 | 1.358 | 16.174 | 387 | 99,3 % | Verbose prose, Deep schemas, Redundant enums | `jobs_search` (3.562); `firecrawl_search` (3.114); `firecrawl_research_lookup_protein` (2.987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | Dev & Cloud | Extracción de esquema de repositorio público | 133 | 48.933 | 368 | 26.976 | 387 | 99,2 % | Verbose prose, Deep schemas, Redundant enums | `azmcp_cloudarchitect_design` (1.397); `azmcp_deploy_architecture_diagram_generate` (1.188). *Extraído `--mode all` (133 comandos); el modo `namespace` por defecto usa ~32 enrutadores.* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | Dev & Cloud | Extracción de esquema de repositorio público | 158 | 48.589 | 308 | 35.342 | 387 | 99,2 % | Deep schemas, Redundant enums, Metadata noise | `projects_write` (2.125); `custom_properties_write` (1.176); `issue_write` (1.138). *158 herramientas únicas desde 159 instantáneas (excluyendo 7 `*_output.snap`).* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | Office & SaaS | Extracción de esquema de repositorio público | 131 | 42.764 | 326 | 29.624 | 387 | 99,1 % | Deep schemas, Redundant enums, Tool sprawl | `applyParagraphStyle` (1.863); `formatGoogleDocParagraph` (1.793); `styleDocTable` (1.433). *Agrupa Drive, Docs, Sheets, Slides, Calendar y administración.* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | Video & Creative | Medición local en estación | 37 | 39.780 | 1.075 | 3.411 | 387 | 99,0 % | Verbose prose, Metadata noise, Tool sprawl | `timeline` (6.142); `resolve_control` (3.342); `media_analysis` (3.036). *Línea base de 5 servidores residentes.* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | Video & Creative | Medición local en estación | 70 | 38.413 | 549 | 23.787 | 387 | 99,0 % | Verbose prose, Deep schemas, Redundant enums | `ask_followup_questions` (2.049); `export_video` (1.994); `update_node` (1.740). *Línea base de 5 servidores residentes.* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | Video & Creative | Medición local en estación | 283 | 38.042 | 134 | 29.280 | 387 | 99,0 % | Deep schemas, Redundant enums, Metadata noise | `build_brand_spot_from_mogrt_and_assets` (1.272); `assemble_product_spot` (1.140). *`PREMIERE_MCP_TOOLSET=full` (283) frente al modo búsqueda por defecto de 5 herramientas (839 tok).* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | Database | Extracción de esquema de repositorio público | 49 | 34.827 | 711 | 16.233 | 387 | 98,9 % | Verbose prose, Deep schemas, Redundant enums | `atlas-streams-build` (5.495); `export` (3.590); `explain` (3.578). *Catálogo completo de 49 herramientas frente a 27 básicas sin credenciales Atlas.* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | Video & Creative | Extracción de esquema de repositorio público | 50 | 32.856 | 657 | 22.309 | 387 | 98,8 % | Verbose prose, Deep schemas, Redundant enums | `manage_physics` (2.332); `manage_ui` (2.081); `manage_graphics` (1.928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | Office & SaaS | Medición local en estación | 24 | 23.921 | 997 | 22.030 | 387 | 98,4 % | Deep schemas | `API-update-page-markdown` (1.794); `API-post-search` (1.459); `API-patch-page` (1.215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | Dev & Cloud | Medición local en estación | 63 | 22.490 | 357 | 11.249 | 387 | 98,3 % | Verbose prose, Tool sprawl | `jira_update_issue` (1.210); `jira_get_issue` (1.030); `jira_update_proforma_form_answers` (829). *`mcp-atlassian` con credenciales solo de Jira.* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | Video & Creative | Medición local en estación | 57 | 22.250 | 390 | 16.355 | 387 | 98,3 % | Verbose prose, Deep schemas, Redundant enums | `animate-to-audio` (1.634); `animate-from-data` (1.592); `populate-template` (1.355). *`a-y-ibrahim/after-effects-mcp@1.13.0`; el fork `Dakkshin` expone 13 herramientas.* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | Video & Creative | Medición local en estación | 39 | 19.341 | 496 | 3.909 | 387 | 98,0 % | Verbose prose, Deep schemas, Metadata noise | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Base canónica 19.341 tok; sonda local v0.10.0 17.510 tok.* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | Dev & Cloud | Medición local en estación | 40 | 14.601 | 365 | 11.068 | 387 | 97,3 % | Deep schemas, Redundant enums, Tool sprawl | `create_merge_request_thread` (1.713); `list_issues` (903); `list_merge_requests` (844). *40 herramientas base por defecto; conjuntos opcionales amplían hasta 288.* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | Office & SaaS | Extracción de esquema de repositorio público | 14 | 14.167 | 1.012 | 3.890 | 387 | 97,3 % | Verbose prose, Deep schemas | `draft_gmail_message` (3.899); `send_gmail_message` (3.601); `get_gmail_message_content` (1.395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | Office & SaaS | Medición local en estación | 19 | 14.153 | 745 | 6.190 | 387 | 97,3 % | Deep schemas, Redundant enums, Metadata noise | `im_v1_chat_create` (2.299); `bitable_v1_appTable_create` (2.142); `im_v1_message_create` (1.262). *Preajuste por defecto 19; `-t preset.all` amplía a más de 100 herramientas.* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | Office & SaaS | Medición local en estación | 35 | 13.784 | 394 | 6.345 | 387 | 97,2 % | Verbose prose, Tool sprawl | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`mcp-atlassian` solo con credenciales de Confluence.* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | Office & SaaS | Extracción de esquema de repositorio público | 29 | 13.530 | 467 | 8.989 | 387 | 97,1 % | Verbose prose, Deep schemas, Redundant enums | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | Office & SaaS | Medición local en estación | 21 | 11.753 | 560 | 5.037 | 387 | 96,7 % | Verbose prose, Deep schemas, Redundant enums | `hubspot-search-objects` (1.252); `hubspot-create-property` (1.180); `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | Video & Creative | Extracción de esquema de repositorio público | 43 | 11.588 | 269 | 6.193 | 387 | 96,7 % | Verbose prose, Tool sprawl | `set_blueprint_variable_properties` (1.888); `add_node` (1.277); `set_node_property` (1.209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | Database | Medición local en estación | 37 | 10.500 | 284 | 5.215 | 387 | 96,3 % | Verbose prose, Deep schemas, Redundant enums | `create_notebook` (1.414); `query_logs` (808); `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | Office & SaaS | Extracción de esquema de repositorio público | 73 | 10.384 | 142 | 8.623 | 387 | 96,3 % | Redundant enums, Tool sprawl | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` frente al oficial `WordPress/mcp-adapter` de 3 metaherramientas.* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | Video & Creative | Medición local en estación | 15 | 9.171 | 611 | 6.762 | 387 | 95,8 % | Verbose prose, Redundant enums | `edit` (4.798); `inspect` (587); `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | Dev & Cloud | Medición local en estación | 33 | 9.165 | 278 | 6.073 | 387 | 95,8 % | Verbose prose, Deep schemas, Redundant enums | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587). *Línea base de 5 servidores residentes.* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | Video & Creative | Medición local en estación | 44 | 8.502 | 193 | 6.792 | 387 | 95,4 % | Verbose prose, Deep schemas, Tool sprawl | `set_transform` (1.109); `set_effects` (727); `export` (520). *Línea base de 5 servidores residentes.* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | Database | Extracción de esquema de repositorio público | 54 | 8.328 | 154 | 4.262 | 387 | 95,4 % | Verbose prose, Deep schemas, Tool sprawl | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | Office & SaaS | Medición local en estación | 5 | 7.459 | 1.492 | 1.764 | 387 | 94,8 % | Verbose prose, Deep schemas, Redundant enums | `learn_shopify_api` (4.209); `validate` (1.167); `feedback` (1.006). *Mayor promedio por herramienta (1.492 tok) de los 50 servidores.* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | Office & SaaS | Medición local en estación | 15 | 7.351 | 490 | 3.685 | 387 | 94,7 % | Verbose prose, Deep schemas, Redundant enums | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | Dev & Cloud | Extracción de esquema de repositorio público | 23 | 7.094 | 308 | 3.818 | 387 | 94,5 % | Verbose prose | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *`core`+`config` por defecto (23); conjuntos opcionales añaden 43+ herramientas.* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | Video & Creative | Extracción de esquema de repositorio público | 20 | 6.718 | 336 | 2.347 | 387 | 94,2 % | Verbose prose, Deep schemas | `add_text_segment` (1.434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | Office & SaaS | Medición local en estación | 22 | 6.357 | 289 | 3.031 | 387 | 93,9 % | Verbose prose, Deep schemas, Redundant enums | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; la rama `0.3.x` pasó a endpoint alojado.* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | Dev & Cloud | Medición local en estación | 25 | 6.049 | 242 | 3.782 | 387 | 93,6 % | Deep schemas, Metadata noise, Tool sprawl | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | Dev & Cloud | Medición local en estación | 16 | 5.769 | 361 | 1.863 | 387 | 93,3 % | Verbose prose, Deep schemas, Metadata noise | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | Office & SaaS | Extracción de esquema de repositorio público | 22 | 5.744 | 261 | 3.693 | 387 | 93,3 % | Verbose prose | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | Office & SaaS | Medición local en estación | 16 | 5.569 | 348 | 2.541 | 387 | 93,1 % | Deep schemas, Metadata noise | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | Video & Creative | Medición local en estación | 26 | 5.551 | 214 | 1.982 | 387 | 93,0 % | Verbose prose, Redundant enums, Metadata noise | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | Office & SaaS | Medición local en estación | 9 | 3.471 | 386 | 3.095 | 387 | 88,9 % | Deep schemas | `remember` (736); `context_pack` (632); `recall` (613). *Línea base de 5 servidores residentes.* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | Dev & Cloud | Extracción de esquema de repositorio público | 19 | 3.232 | 170 | 3.151 | 387 | 88,0 % | Deep schemas | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | Office & SaaS | Medición local en estación | 15 | 2.714 | 181 | 1.789 | 387 | 85,7 % | Verbose prose | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | Dev & Cloud | Extracción de esquema de repositorio público | 3 | 2.266 | 755 | 331 | 387 | 82,9 % | Verbose prose, Deep schemas | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server`; `aws-iac` añade 8 herramientas (4.770 tok) y `ccapi` suma 14.* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | Database | Extracción de esquema de repositorio público | 9 | 1.964 | 218 | 1.529 | 387 | 80,3 % | Compact | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | Database | Extracción de esquema de repositorio público | 8 | 1.286 | 161 | 899 | 387 | 69,9 % | Compact | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp` frente al servidor archivado de Anthropic de 1 herramienta (42 tok).* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | Video & Creative | Medición local en estación | 2 | 1.141 | 570 | 541 | 387 | 66,1 % | Deep schemas | `download_figma_images` (803); `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | Database | Medición local en estación | 8 | 962 | 120 | 742 | 387 | 59,8 % | Metadata noise | `update_records` (179); `read_records` (152); `delete_records` (135). *Medido `jparkerweb/mcp-sqlite`; el paquete Python oficial falla en Python 3.14 / `mcp` 2.x.* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | Database | Extracción de esquema de repositorio público | 1 | 77 | 77 | 77 | 387 | **-402,6 %** | Compact | `mysql_query` (77). *El plegado aislado añade sobrecarga (77 < 387); solo conviene plegar dentro de una pila multiservidor. Compárese con MySQL en `googleapis/mcp-toolbox` (11 herramientas).* |

---

## Por qué se disparan las facturas de tokens: Capa 1 (`tools/list`) frente a Capa 2 (`tools/call`)

Al analizar la distribución de los 50 servidores emerge una distinción de ingeniería decisiva: **resolver los esquemas iniciales no resuelve automáticamente las cargas útiles en tiempo de ejecución**, ni viceversa.

### Capa 1: Impuesto inicial de esquemas y por qué Prompt Caching no te salva

Todo cliente MCP registra las definiciones de `tools/list` dentro del prefijo inmutable del sistema. Dos ejemplos extremos muestran lo rápido que se acumula ese coste:

- **[`sentry`](../tools/sentry.md) (79 herramientas, 90.743 tokens):** Una sola definición de herramienta (`get_issue_details`) consume **5.295 tokens** por sí sola porque incrusta instrucciones exhaustivas en Markdown, enumeraciones anidadas de filtros y reglas de resolución de organización/proyecto.
- **[`home-assistant`](../tools/home-assistant.md) (87 herramientas, 88.301 tokens):** Con `ENABLE_TOOL_SEARCH=false` (su valor predeterminado), cinco herramientas administrativas por sí solas (`ha_manage_backup`, `ha_manage_app`, `ha_get_logs`, `ha_get_integration`, `ha_set_integration`) queman **16.699 tokens** antes de ejecutar un único comando domótico.

Muchos equipos suponen que **Prompt Caching** en Anthropic u OpenAI reduce este gasto a un error de redondeo. En flujos reales, la caché de prompts se invalida continuamente por cuatro puntos de ruptura:

1. **Caducidad de TTL de 5 minutos:** Revisar un pull request, esperar un render ProRes en DaVinci o apartarse a inspeccionar una compilación CI hace expirar la caché, convirtiendo el siguiente prompt de una línea en una escritura completa sin caché sobre 50k–100k tokens de esquema.
2. **Despliegue de subagentes y workers en paralelo:** Cada subagente lanzado o ejecución `cli` sin interfaz paga de forma independiente los costes de arranque en frío del prefijo.
3. **Reinicios de servidor y reordenación de herramientas:** Reconectar un servidor MCP caído o cambiar una variable de entorno altera el hash del prefijo del sistema y fuerza la reconstrucción completa de la caché.
4. **Dilución de atención y topes duros:** Incluso con acierto de caché, entre 150 y 280 esquemas dentro de la ventana activa degradan la precisión de selección de herramientas y chocan contra los muros de 40 herramientas en Cursor o 128 funciones en OpenAI.

En el extremo opuesto se encuentra **[`mysql`](../tools/mysql.md)** (`benborla/mcp-server-mysql`): una única herramienta `mysql_query` que cuesta apenas **77 tokens**. Envolver un servidor de 77 tokens en un proxy independiente de `387` tokens genera un **ahorro negativo de -402,6 %**, un umbral de equilibrio fundamental. El plegado diferido independiente solo resulta rentable cuando un servidor supera ~`400+` tokens de esquema (o cuando varios servidores pequeños se agregan detrás de un único proxy compartido de `387` tokens).

### Capa 2: Efecto bola de nieve en respuestas de ejecución (`tools/call`)

Cuando una herramienta se ejecuta, comienza la **Capa 2**. Llamar a `github` para listar pull requests, a `sentry` para volcar un evento de error, a `google-drive` para leer celdas de hojas de cálculo o a `davinci-resolve` para listar clips de la línea de tiempo inyecta kilobytes de arreglos JSON repetitivos en el historial conversacional. A diferencia de los registros de terminal que desaparecen al desplazarse, cada salida de `tools/call` permanece en el historial de mensajes y se **repite en cada turno posterior** hasta que entra en acción la compactación de contexto.

---

## Comparativa imparcial de 6 soluciones de reducción de tokens MCP

Ninguna arquitectura única resuelve todas las restricciones entre transportes, clientes, seguridad y compresión de cargas útiles de Capa 2. A continuación se presenta una comparativa técnica verificada de los seis enfoques principales.

| Solución | Objetivo principal | Transporte y clientes | Mecanismo e interfaz | Ahorro verificado | Entorno / Licencia | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Managed API y Claude Code | Marca herramientas/`mcp_toolset` con `defer_loading: true`; regex (`tool_search_tool_regex_20251119`) o BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** de reducción inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | API gestionada en servidor (Propietario) | Acoplado a Claude API y Claude Code; no se traslada a Cursor, Codex ni Antigravity; sin compresión de respuestas en Capa 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + tope opcional en Capa 2 | `stdio`, `streamable-http`, `sse`, OAuth; cualquier cliente MCP | Fachada `get_tool_schema` + `invoke_tool` con niveles `low`/`medium`/`high`/`max` + `--shrinkfit` (>20k chars) | **70 %–97 %** de reducción inicial de esquemas | Núcleo compilado en Rust + bindings Python (`mcp-compressor==0.40.3`)/TS (Apache-2.0) | Depende de binarios nativos compilados Rust/PyO3/napi-rs; no ofrece autopsia sin conexión de facturación de sesiones ni diagnóstico de colapso de caché. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | `stdio`, `streamable-http`, `sse`; cualquier cliente MCP | Demonio local en Go con BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`/`write`/`destructive`) + cuarentena TPA y SARIF | Alta reducción inicial vía BM25; evita límites 40/128 | Binario compilado en Go + Web UI / barra de menú macOS (MIT) | El ciclo de vida del demonio y las aprobaciones de cuarentena añaden peso operativo en estaciones individuales; sin compresión JSON sin pérdida en Capa 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento por servidor | `stdio`, `streamable-http`, `sse`; cualquier cliente MCP | Pasarela Web GUI que agrupa servidores en Namespaces y Workspaces (`ServerName__toolName`) + interruptores por herramienta | Depende de la granularidad manual de separación de workspaces | Docker Compose + Node.js + BD de respaldo (MIT) | Sin plegado BM25 automático por turno dentro de un workspace activo; mayor huella de infraestructura; el README oficial señala retrasos de mantenimiento. |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Proxy transparente `stdio`; cualquier cliente stdio | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas (`terse-mcp==0.52.2`) | **59,1 %** en cargas GitHub API; **40 %–80 %+** en JSON verboso; **22,6 %** en coste de resultados MCP (0,71 % del gasto total de sesión) | Paquete Python `terse-mcp` (MIT) | No pliega esquemas iniciales `tools/list` (el impuesto de Capa 1 permanece al 100 %); añade un cebador inicial de formato; debe apilarse bajo un plegador de Capa 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + tope `16KB` + Forense | Solo `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turno, BM25 Okapi `<0,2ms` `k1=1.5, b=0.75`, minificador por profundidad, tope `16KB`) + `token-autopsy` + 3 hooks | **99,6 %** en pila de 5 servidores (`99.331 → 387`); **98,62 %** en demo de 93 herramientas (`28.050 → 387`) | Python puro `>=3.11` stdlib, 0 dependencias, AST cero red (MIT; PyPI `hardfence v1.1.3`) | Solo `stdio` actualmente (sin Web UI ni proxy remoto HTTP/OAuth); requiere Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de re-codificación JSON sin pérdida. |

### Compromisos de arquitectura que conviene destacar

- **Si buscas cero middleware local en Claude:** `defer_loading` de Anthropic es la opción nativa más limpia y preserva de forma natural los límites de caché de prompts, aunque su reducción de **~85 %** queda por detrás del plegado **>99 %** de `mcp-diet` en pilas multiservidor masivas y deja de funcionar en cuanto cambias a Cursor o Codex.
- **Si necesitas Streamable HTTP remoto u OAuth:** [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) de Atlassian Labs (con `--shrinkfit`) y [`mcpproxy-go`](https://docs.mcpproxy.app/) cubren transportes remotos que `hardfence` y `Terse` excluyen deliberadamente de su superficie exclusivamente `stdio`.
- **Si necesitas cuarentena de seguridad para servidores comunitarios no verificados:** [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) combina descubrimiento BM25 con cuarentena frente a Tool Poisoning Attacks (TPA) y escaneo SARIF opcional con Snyk/Semgrep/Trivy, mientras que `hardfence` se centra en hooks locales `egress-shield`, `atomic-edit-guard` y `slop-gate`.
- **Si las cargas de Capa 2 dominan tu factura:** Apila [`Terse`](https://github.com/inth3shadows/terse) debajo de un plegador de Capa 1 (`mcp-diet`, `mcp-compressor` o `defer_loading`). Como señala la propia telemetría de Terse, la compresión de Capa 2 reduce los tokens de resultados MCP en un `22,6 %` (`59,1 %` en listados de GitHub), lo que equivale a un `0,71 %` del gasto total de sesiones en Claude Code cuando predominan turnos con caché de prompt, demostrando la necesidad de auditar *dónde* se queman realmente los tokens antes de optimizar a ciegas.

---

## Guía rápida de auditoría CLI en 60 segundos y matriz de decisión

Antes de instalar cualquier proxy, mide tu configuración local exacta sin conexión y con cero llamadas de red:

```bash
# 1. Medir el peso activo de esquemas MCP por servidor y por herramienta (solo lectura, sin red)
uvx hardfence mcp-audit

# 2. Atribuir 7 días de consumo histórico de sesiones (repetición de esquemas vs colapso de caché vs respuestas)
uvx hardfence autopsy --days 7
```

Aplica dos umbrales empíricos concretos al leer la salida de `mcp-audit`:
- **Umbral de servidor individual (`>5.000 tok/turno`):** Todos los servidores desde el puesto `#1` ([`sentry`](../tools/sentry.md), 90.743) hasta el `#41` ([`blender`](../tools/blender.md), 5.551) superan los `5.000` tokens en el turno 1 y se benefician de inmediato del plegado diferido.
- **Umbral de pila (`>15.000 tok/turno` o `>40 herramientas`):** Incluso servidores compactos como [`postgresql`](../tools/postgresql.md) (`1.286`), [`sqlite`](../tools/sqlite.md) (`962`) y [`mysql`](../tools/mysql.md) (`77`) deben situarse detrás de un proxy multiplexado compartido de `387` tokens cuando se apilan junto a puentes SaaS o cloud pesados; en cambio, plegar [`mysql`](../tools/mysql.md) *en solitario* desperdicia tokens (`-402,6 %`).

### Matriz de decisión por escenario

| Tu restricción operativa | Arquitectura recomendada | Por qué encaja |
| :--- | :--- | :--- |
| Pila exclusiva de Claude Code / Anthropic Messages API | **Anthropic Tool Search (`defer_loading: true`)** | Reducción nativa de ~85 % sin procesos proxy locales |
| Servidores remotos Streamable HTTP / SSE / OAuth entre varios IDEs | **Atlassian Labs `mcp-compressor`** | Núcleo Rust, `stdio` + HTTP + OAuth + `--shrinkfit` |
| MCPs de terceros no confiables que requieren cuarentena TPA y SARIF | **`mcpproxy-go`** | Demonio Go + BM25 + cuarentena contra Tool Poisoning Attack |
| Aislamiento multi-equipo de espacios de trabajo con panel en navegador | **MetaMCP** | Web GUI visual para Namespaces y Workspaces aislados |
| Grandes arreglos JSON repetitivos (`github`, `sentry`, líneas de tiempo) tras plegar Capa 1 | **Terse** (apilado bajo un plegador de Capa 1) | Serialización sin pérdida `__terse_dict__`/`__terse_table__` (59,1 % en GitHub) |
| Pila local `stdio` aislada / sin dependencias + análisis forense de sesiones | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 dependencias externas, techo fijo de `387` tok/turno, tope `16KB`, `autopsy` |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Cuántos tokens consumen 50 servidores MCP populares si se montan juntos?
En los 50 servidores MCP auditados en este conjunto de datos (`30` mediciones locales en estación y `20` extracciones de esquemas de repositorios públicos fijados), el catálogo combinado expone **2.453 herramientas ascendentes** que suman **1.070.315 tokens brutos de esquema por turno** (**522.162 tokens** incluso tras la minificación estructural JSON). Al plegarlos detrás de un proxy BM25 diferido (`hardfence mcp-diet`), la superficie inicial de herramientas se colapsa a **387 tokens/turno**.

### 2. ¿Por qué `mysql` mostró una reducción de `-402,6 %` al plegarse en solitario?
Porque `benborla/mcp-server-mysql` expone una sola herramienta `mysql_query` que pesa apenas **77 tokens**. Cualquier proxy de descubrimiento de dos herramientas (`mcp_discover` + `mcp_invoke`) conlleva una huella fija de micronúcleo (`387` tokens en `hardfence mcp-diet`). Plegar un servidor de `77` tokens de forma aislada añade `310` tokens de sobrecarga (`-402,6 %`). Los proxies diferidos solo generan ahorro neto cuando la suma de esquemas ascendentes supera `387` tokens, idealmente `>1.000–5.000+` tokens o en pilas multiservidor.

### 3. ¿La minificación JSON resuelve el inflado de esquemas MCP sin descubrimiento diferido?
No. En los 50 servidores, la minificación estructural agresiva (`minify_tool_schema()`) reduce los esquemas brutos de `1.070.315` a `522.162` tokens (`-51,2 %`), y en APIs densas como [`notion`](../tools/notion.md) (`23.921 → 22.030`) o [`docker`](../tools/docker.md) (`3.232 → 3.151`), las estructuras de parámetros dejan poca prosa por recortar. Seguirás chocando contra el límite de 40 herramientas de Cursor y el límite de 128 funciones de OpenAI salvo que los esquemas se recuperen bajo demanda.

### 4. ¿Qué categoría MCP quema más tokens por turno?
**Navegador, Desarrollo e Infraestructura Cloud** es la categoría más voluminosa de nuestra auditoría de 50 servidores, sumando **507.596 tokens brutos/turno** entre 15 servidores (`1.064` herramientas) —casi la mitad (`47,4 %`) de todo el conjunto de datos—, encabezada por [`sentry`](../tools/sentry.md) (`90.743`), [`linear`](../tools/linear.md) (`77.477`) y [`cua-driver`](../tools/cua-driver.md) (`63.122`). Consulta el desglose completo en el [Benchmark MCP de Navegador, Desarrollo y Cloud](./dev-cloud-mcp-token-benchmark.md).

### 5. ¿Cómo puedo reproducir estas cifras sobre mi propio `.mcp.json` de forma segura?
Ejecuta `uvx hardfence mcp-audit` en tu terminal. Inspecciona los servidores locales `stdio` configurados en modo de solo lectura usando módulos de la biblioteca estándar de Python `>=3.11` sin llamadas de red salientes (`arena/verify_all.py` verifica cero importaciones de red mediante análisis AST), y después ejecuta `uvx hardfence autopsy --days 7` para comprobar si tu gasto real proviene de la repetición de esquemas, colapsos de caché o respuestas de `tools/call`.

---

## Navegación y análisis por categoría

- **Resumen por categoría:** [Benchmark MCP de Vídeo y Creatividad (12 herramientas)](./video-mcp-token-benchmark.md) · [Benchmark MCP de Navegador, Desarrollo y Cloud (15 herramientas)](./dev-cloud-mcp-token-benchmark.md) · [Benchmark MCP de Bases de Datos y Ofimática/SaaS (23 herramientas)](./data-office-mcp-token-benchmark.md)
- **Índice de benchmarks:** [Índice en español](../index.md) · [English Benchmark Index](../../en/roundups/50-mcp-token-benchmark.md) · [简体中文总表](../../zh-CN/roundups/50-mcp-token-benchmark.md)
