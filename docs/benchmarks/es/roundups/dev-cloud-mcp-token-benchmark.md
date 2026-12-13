[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens MCP para Navegador, Desarrollo e Infraestructura Cloud (15 servidores): 1.064 herramientas, 507.596 tokens/turno y 6 herramientas comparadas

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Los servidores MCP de navegador, herramientas de desarrollo e infraestructura en la nube concentran la mayor cuota de inflado inicial de contexto de todo el ecosistema Model Context Protocol. En los **50 servidores MCP** auditados en nuestro [Benchmark maestro de 50 servidores](./50-mcp-token-benchmark.md), los **15 servidores de la Categoría 2** registran por sí solos **1.064 herramientas ascendentes** y consumen **507.596 tokens brutos de esquema por turno** (**228.875 tokens** incluso tras la minificación estructural JSON), lo que supone el **47,4 %** de todo el peso inicial de esquemas entre los cuatro dominios combinados.

Más importante aún para los flujos diarios de ingeniería: la Categoría 2 es donde primero se rompen los límites estrictos de los clientes. Cuatro servidores de desarrollo y nube ([`linear`](../tools/linear.md) con 198 herramientas, [`cloudflare`](../tools/cloudflare.md) con 172, [`github`](../tools/github.md) con 158 y [`azure`](../tools/azure.md) con 133) superan por sí solos el **techo de 40 herramientas de Cursor** y el **límite de 128 funciones de OpenAI**, mientras que [`gitlab`](../tools/gitlab.md) puede expandirse de 40 herramientas base hasta 288 cuando se activan conjuntos opcionales.

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúan con imparcialidad, indicando sus puntos fuertes verificados, compromisos reales y enlaces oficiales a repositorios o documentación. Las limitaciones propias de `hardfence` —transporte exclusivamente `stdio`, ausencia de Web UI o proxy HTTP/OAuth remoto, requisito de Python `>=3.11` y truncamiento estricto a `16KB` (`16.384 B`)— se documentan con la misma transparencia, y todas las mediciones locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

---

## Metodología y Fuente de datos

Todos los pesos en tokens se midieron de forma determinista con la fórmula `estimate_tokens()` de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`), contabilizando bytes UTF-8 y signos de puntuación estructural JSON (`{}[]:,"`). Dentro de la Categoría 2:

- **9 servidores (`Medición local en estación` / `local_measured`)** se midieron directamente en una estación de ingeniería macOS mediante sondas `stdio` en vivo (`mcp_probe.probe_server`) o cachés MCP de Antigravity (con rutas locales redactadas por higiene).
- **6 servidores (`Extracción de esquema de repositorio público` / `public_repo_extracted`)** —[`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md) y [`aws`](../tools/aws.md)— se extrajeron directamente de commits fijados en GitHub y artefactos oficiales de instantáneas.

Como referencia frente a una estación diaria real, [`chrome-devtools`](../tools/chrome-devtools.md) (`33` herramientas = `9.165` tok/turno) forma parte de la **línea base bloqueada de 5 servidores residentes** (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502, `gbrain` 9/3.471 → **`193` herramientas = `99.331` tok/turno → `387` tok/turno `-99,6 %`**; más `comfy-mcp` `39` herramientas ≈ `19.341` tok/turno, con telemetría en vivo v0.10.0 de `17.510` tok, alcanzando `232` herramientas / `118.672` tok/turno).

---

## Benchmark completo de los 15 servidores MCP de Navegador, Desarrollo y Cloud

| Puesto | Servidor (`slug`) | Fuente de datos | Herramientas | Tokens brutos | Media / herram. | Minificados | Plegado | Reducción | Herramientas más pesadas (tok brutos) y matices |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | Medición local en estación | 79 | 90.743 | 1.149 | 29.804 | 387 | 99,6 % | `get_issue_details` (5.295); `get_alert_rule` (2.966); `get_issue_activity` (2.304) |
| 2 | [`linear`](../tools/linear.md) | Medición local en estación | 198 | 77.477 | 391 | 29.473 | 387 | 99,5 % | `linear_searchIssues` (2.098); `linear_updateDocument` (1.134); `linear_createManagedOAuthApplication` (1.016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` expone 5 herramientas.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | Medición local en estación | 63 | 63.122 | 1.002 | 19.211 | 387 | 99,4 % | `get_window_state` (3.995); `start_session` (2.428); `drag` (2.263). *Binario vivo `cua-driver mcp` 63.122 tok frente a caché Antigravity 41.836 tok.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | Extracción de esquema de repositorio público | 172 | 55.112 | 320 | 30.560 | 387 | 99,3 % | `query_worker_observability` (1.997); `get_bots_data` (1.506); `get_http_data` (1.496). *Workers por dominio agregados; el nuevo `cloudflare/mcp` usa fachada Code Mode de 2 herramientas.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | Medición local en estación | 39 | 52.954 | 1.358 | 16.174 | 387 | 99,3 % | `jobs_search` (3.562); `firecrawl_search` (3.114); `firecrawl_research_lookup_protein` (2.987) |
| 6 | [`azure`](../tools/azure.md) | Extracción de esquema de repositorio público | 133 | 48.933 | 368 | 26.976 | 387 | 99,2 % | `azmcp_cloudarchitect_design` (1.397); `azmcp_deploy_architecture_diagram_generate` (1.188). *Extraído `--mode all` (133 comandos); modo `namespace` usa ~32 enrutadores bajo el tope de 128 de VS Code.* |
| 7 | [`github`](../tools/github.md) | Extracción de esquema de repositorio público | 158 | 48.589 | 308 | 35.342 | 387 | 99,2 % | `projects_write` (2.125); `custom_properties_write` (1.176); `issue_write` (1.138). *158 herramientas únicas de 159 instantáneas (excluyendo 7 `*_output.snap`; `get_job_logs` tiene 2 variantes excluyentes).* |
| 8 | [`jira`](../tools/jira.md) | Medición local en estación | 63 | 22.490 | 357 | 11.249 | 387 | 98,3 % | `jira_update_issue` (1.210); `jira_get_issue` (1.030); `jira_update_proforma_form_answers` (829). *`sooperset/mcp-atlassian` con credenciales solo de Jira.* |
| 9 | [`gitlab`](../tools/gitlab.md) | Medición local en estación | 40 | 14.601 | 365 | 11.068 | 387 | 97,3 % | `create_merge_request_thread` (1.713); `list_issues` (903); `list_merge_requests` (844). *40 herramientas base por defecto; `USE_PIPELINE`, `USE_GITLAB_WIKI`, etc. amplían a 288.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | Medición local en estación | 33 | 9.165 | 278 | 6.073 | 387 | 95,8 % | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | Extracción de esquema de repositorio público | 23 | 7.094 | 308 | 3.818 | 387 | 94,5 % | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *`core`+`config` por defecto (23); conjuntos `helm`, `metrics`, `logs` suman 43+.* |
| 12 | [`playwright`](../tools/playwright.md) | Medición local en estación | 25 | 6.049 | 242 | 3.782 | 387 | 93,6 % | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | Medición local en estación | 16 | 5.769 | 361 | 1.863 | 387 | 93,3 % | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | Extracción de esquema de repositorio público | 19 | 3.232 | 170 | 3.151 | 387 | 88,0 % | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | Extracción de esquema de repositorio público | 3 | 2.266 | 755 | 331 | 387 | 82,9 % | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server` (3); `aws-iac-mcp-server` suma 8 (4.770 tok) y `ccapi-mcp-server` añade 14.* |
| **—** | **Total (15 servidores)** | **9 Local / 6 Repo** | **1.064** | **507.596** | **477** | **228.875** | **387 / proxy** | **—** | **47,4 % de la huella total bruta de los 50 servidores** |

---

## Análisis de ingeniería: cuatro mecánicas de inflado en MCPs de Desarrollo y Cloud

### 1. Colisiones contra límites de herramientas de cliente (`40` y `128`)
Si montas [`linear`](../tools/linear.md) (`198`), [`cloudflare`](../tools/cloudflare.md) (`172`), [`github`](../tools/github.md) (`158`), [`azure`](../tools/azure.md) (`133`) o [`gitlab`](../tools/gitlab.md) (`40` base, hasta `288` completo), chocarás de inmediato contra los límites rígidos de IDEs y modelos. Los propios autores de origen han empezado a introducir rodeos internos: el modo `namespace` por defecto de Azure (~32 herramientas enrutadoras frente a 133 en `--mode all`) esquiva explícitamente el tope de 128 herramientas de VS Code, y el nuevo `cloudflare/mcp` consolida `172` herramientas de workers en una fachada Code Mode de 2 herramientas. Un proxy BM25 de Capa 1 aplica ese mismo patrón de manera universal a *todos* los servidores ascendentes sin esperar a que cada proveedor reescriba su esquema.

### 2. Contraste en automatización de navegador y GUI (`63.122` frente a `9.165` frente a `6.049`)
Compara los tres puentes de automatización de la Categoría 2:
- **[`playwright`](../tools/playwright.md)** (`25` herramientas, `6.049` tokens brutos, `242` media/herramienta) mantiene los parámetros compactos alrededor de acciones DOM (`browser_take_screenshot`, `browser_fill_form`).
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33` herramientas, `9.165` tokens brutos, `278` media/herramienta) añade enumeraciones de red, CSS, logpoints y emulación de dispositivos.
- **[`cua-driver`](../tools/cua-driver.md)** (`63` herramientas, `63.122` tokens brutos, `1.002` media/herramienta en sonda stdio en vivo frente a `41.836` en caché de estación) opera sobre árboles de accesibilidad nativos de macOS/Windows/Linux, geometría de ventanas y coordenadas, lo que exige enumeraciones extensas (`get_window_state` consume `3.995` tokens por sí sola).

### 3. Extremos de prosa en una sola herramienta (`sentry` y `firecrawl`)
[`sentry`](../tools/sentry.md) (`79` herramientas, `90.743` tokens) es el servidor #1 más pesado de todo el benchmark de 50 herramientas, impulsado por `get_issue_details` (`5.295` tokens brutos → `308` minificados). [`firecrawl`](../tools/firecrawl.md) (`39` herramientas, `52.954` tokens) registra el mayor promedio por herramienta de la Categoría 2 (`1.358` tokens/herramienta), donde cinco endpoints de búsqueda/extracción (`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`) rondan entre `2.700` y `3.560` tokens cada uno.

### 4. Inflado de respuestas en Capa 2 y exposición de seguridad
Los servidores de desarrollo y nube generan enormes cargas útiles en **Capa 2 (`tools/call`)**: listados de PR/incidencias en GitHub, trazas de pila de Sentry, listas de pods/eventos en Kubernetes y extracciones Markdown de Firecrawl disparan las conversaciones en decenas de miles de tokens por llamada. Paralelamente, montar MCPs de desarrollo de terceros amplía la superficie de inyección de prompts y fuga de credenciales, haciendo operativamente valiosos tanto la **cuarentena contra Tool Poisoning Attack (TPA)** (`mcpproxy-go`) como los hooks locales `egress-shield` y `slop-gate` (`hardfence`).

---

## Comparativa imparcial de 6 soluciones de reducción de tokens MCP

| Solución | Objetivo principal | Transporte y clientes | Ahorro verificado | Entorno / Licencia | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Managed API y Claude Code | **~85 %** inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Regex/BM25 en servidor (`defer_loading: true`) (Propietario) | Acoplado a Claude API y Claude Code; no protege a Cursor/Codex/Antigravity frente a límites 40/128; sin compresión en Capa 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; cualquier cliente MCP | **70 %–97 %** de reducción inicial de esquemas | Núcleo Rust compilado + bindings Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Dependencias nativas compiladas Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación de sesiones ni diagnóstico de colapso de caché. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | `stdio`, `streamable-http`, `sse`; cualquier cliente MCP | Alta reducción inicial vía BM25; evita límites 40 de Cursor y 128 de OpenAI | Demonio Go compilado + Web UI + cuarentena SARIF/TPA (MIT) | El demonio y las aprobaciones de cuarentena añaden peso en flujos individuales; sin compresión JSON sin pérdida en Capa 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de Namespaces | `stdio`, `streamable-http`, `sse`; cualquier cliente MCP | Depende de la división manual de workspaces | Docker Compose + Node.js + BD + Web GUI (MIT) | Las herramientas dentro de un workspace activo `"Backend"` o `"Cloud Ops"` cargan completas; pila pesada; el README oficial señala retrasos de mantenimiento. |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Proxy transparente `stdio` | **59,1 %** menos tokens en cargas GitHub API; **40 %–80 %+** en JSON verboso; **22,6 %** en coste de resultados MCP (0,71 % de sesión total) | Python `terse-mcp==0.52.2` mediante `__terse_dict__` + `__terse_table__` sin pérdida (MIT) | Deja intactos al 100 % los esquemas `tools/list` de Capa 1 (p. ej. `github` `48.589` tok); requiere apilarse con un plegador de Capa 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + tope `16KB` + Forense | Solo `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6 %** en línea base de 5 servidores (`99.331 → 387`); **98,62 %** en demo de 93 herramientas (`28.050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turno) + `token-autopsy`; Python puro `>=3.11` stdlib, 0 deps, AST cero red (MIT; PyPI `hardfence v1.1.3`) | Solo `stdio` actualmente (sin Web UI ni proxy remoto HTTP/OAuth); Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de serialización estructural sin pérdida. |

Documentación oficial: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Repositorio Terse](https://github.com/inth3shadows/terse) · [Repositorio `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Auditoría CLI en 60 segundos y matriz de decisión de ingeniería

```bash
# Auditar todos los servidores locales stdio de Desarrollo/Cloud en modo solo lectura (cero llamadas de red)
uvx hardfence mcp-audit

# Revisar 7 días de registros históricos para detectar repetición de esquemas y colapsos de caché
uvx hardfence autopsy --days 7
```

| Restricción de la pila Dev/Cloud | Mejor elección | Justificación |
| :--- | :--- | :--- |
| Solo Claude Code / Anthropic API | **Anthropic Tool Search (`defer_loading: true`)** | Ahorro inicial nativo de ~85 % sin configurar proxies |
| MCPs SaaS remotos por Streamable HTTP / OAuth (GitHub/Linear/Jira alojados) | **Atlassian Labs `mcp-compressor`** | Soporta `streamable-http` + OAuth + `--shrinkfit` |
| Equipos sensibles a seguridad que montan MCPs DevOps comunitarios | **`mcpproxy-go`** | BM25 evita límites 40/128 + cuarentena TPA y SARIF |
| Aislamiento multi-equipo (`Prod` frente a `Staging`) | **MetaMCP** | Namespaces vía Web GUI + control granular por herramienta |
| Listados JSON pesados de GitHub/Sentry/Kubernetes tras plegar Capa 1 | **Terse** (apilado bajo un plegador de Capa 1) | Reducción verificada del **59,1 %** en cargas GitHub API |
| Pila local `stdio` de Desarrollo/Cloud + barandillas de seguridad sin dependencias | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Proxy de `387` tok/turno + tope `16KB` + `autopsy` sin conexión |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué los servidores MCP de Desarrollo y Cloud activan tan rápido el límite de 40 herramientas de Cursor?
Las plataformas SaaS empresariales y cloud exponen decenas de endpoints por tipo de recurso: [`linear`](../tools/linear.md) registra `198` herramientas, [`cloudflare`](../tools/cloudflare.md) `172`, [`github`](../tools/github.md) `158` y [`azure`](../tools/azure.md) `133` en `--mode all`. Incluso un único servidor rompe el techo de 40 herramientas de Cursor salvo que se pliegue tras un proxy BM25 (`mcp-diet`, `mcpproxy-go`, `mcp-compressor`) o un modo namespace del fabricante.

### 2. ¿Por qué figura `cua-driver` con 63.122 tokens cuando las instantáneas en caché muestran 41.836?
Ambas mediciones reflejan fielmente versiones distintas: sondear el binario local vivo `cua-driver mcp` devuelve `63` herramientas que suman `63.122` tokens brutos, mientras que una instantánea anterior de caché MCP de Antigravity contenía `41.836` tokens. Vuelve a ejecutar `uvx hardfence mcp-audit` siempre que actualices binarios locales.

### 3. ¿De verdad AWS MCP (`aws-api-mcp-server`) solo usa 2.266 tokens?
Sí, porque el servidor insignia [`aws-api-mcp-server`](../tools/aws.md) de `awslabs/mcp` utiliza un patrón de enrutador de comandos de 3 herramientas (`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2.266` tokens brutos, `331` minificados). Sin embargo, añadir servidores hermanos del mismo monorepo (`aws-iac-mcp-server` con `8` herramientas / `4.770` tokens, `ccapi-mcp-server` con `14` herramientas) eleva rápidamente el peso de esquema.

### 4. ¿Debería usar Terse sobre `github` o `sentry` sin un proxy de Capa 1?
No. Terse comprime las respuestas de **Capa 2 (`tools/call`)** (logrando un **59,1 %** de ahorro en cargas GitHub API), pero deja intacto al 100 % el esquema `tools/list` de `48.589` tokens de `github` o de `90.743` tokens de `sentry`. Combina Terse debajo de un plegador de Capa 1 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` o `defer_loading`).

### 5. ¿Dónde están los benchmarks individuales de los 15 servidores de la Categoría 2?
Haz clic en cualquier servidor de la tabla superior —como [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md) o [`kubernetes`](../tools/kubernetes.md)— o explora el [Benchmark maestro de 50 servidores](./50-mcp-token-benchmark.md) y el [Índice de benchmarks](../index.md).
