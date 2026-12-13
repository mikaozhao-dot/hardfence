[English](../../en/tools/azure.md) | [简体中文](../../zh-CN/tools/azure.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de Azure MCP (`Azure/azure-mcp`): 133 herramientas, 40,1 % de repetición de plantilla y ruptura de límites de cliente

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor del proyecto de código abierto [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licencia MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación se evalúan de manera justa con sus fortalezas reales, compromisos y enlaces de GitHub. Actualmente `hardfence` es estrictamente solo `stdio` (sin Web GUI, sin Streamable HTTP remoto ni proxy OAuth), requiere Python `>=3.11` y aplica un tope estricto de truncamiento de `16KB` (`16.384` B) en lugar de serialización JSON sin pérdida. Todas las huellas de esquema pueden auditarse sin conexión vía `uvx hardfence mcp-audit`.

> **Fuente de datos — Extracción de esquema de repositorio público (`public_repo_extracted`)**: Dado que invocar herramientas de Azure MCP en vivo exige suscripciones autenticadas de Azure, todas las métricas de este benchmark se extrajeron directamente del repositorio oficial [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) en el commit `54f04ab1ade20b4adc4955cffea0833788307596` (`areas/*/src/*/Commands/**/*Command.cs` + `*Setup.cs` + `*OptionDefinitions.cs`) y se calcularon con la fórmula determinista de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo y ficha del benchmark

Ejecutar [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) en modo de operación completo (`--mode all`, cargado mediante `CommandFactoryToolLoader`) expone **133 herramientas individuales en 32 áreas de servicio de Azure** (`storage`, `keyvault`, `loadtesting`, `monitor`, `mysql`, `postgres`, `appconfig`, `kusto`, `deploy`, `servicebus`, `sql`, `workbooks`, `cosmos`, `foundry`, `redis`, `search` y más).

En el turno 1, esas **133 herramientas inyectan `48.933` tokens brutos** en el prefijo del sistema: alrededor de **`368` tokens por herramienta**, casi una cuarta parte de una ventana de contexto de 200k antes de procesar un solo prompt. Peor aún, `133` herramientas **supera de inmediato el límite de 40 herramientas de Cursor, el tope de 128 funciones de OpenAI y el límite de 128 herramientas de VS Code**; precisamente por eso Microsoft incluye por defecto un modo `namespace` (`ServerToolLoader`) que colapsa la superficie en ~32 herramientas enrutadoras.

| Métrica | Valor | Notas |
|---|---:|---|
| **Fuente de datos** | `Extracción de esquema de repositorio público` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **Herramientas expuestas (`--mode all`)** | `133` | `32` áreas de servicio (el modo `namespace` baja a ~32 enrutadores) |
| **Peso bruto inicial del esquema** | `48.933` tok/turno | Supera los límites de 40 (Cursor) y 128 (OpenAI / VS Code) |
| **Promedio por herramienta** | `368` tok | Inflado por indicadores repetidos de autenticación y suscripción |
| **Esquema tras `minify_tool_schema()`** | `26.976` tok | `-44,9 %` al quitar prosa, pero mantiene las 133 herramientas |
| **Tokens plegados (`hardfence mcp-diet`)** | `387` tok/turno | Micronúcleo fijo `mcp_discover` + `mcp_invoke` (**`-99,2 %`**) |
| **Etiquetas de sobrecarga detectadas** | `Verbose prose`, `Deep schemas`, `Redundant enums` | El `40,1 %` (`19.645` tok) repite 3 opciones compartidas |

Para situar `48.933` tokens en perspectiva de estación de trabajo: en nuestro banco local de 5 servidores residentes (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502 y `gbrain` 9/3.471), **193 herramientas sumaron `99.331` tokens/turno** antes de plegarse a **`387` tokens/turno (`-99,6 %`)**. Un solo servidor Azure MCP en `--mode all` consume casi la mitad de ese presupuesto completo de 5 servidores, dejando margen cero si convive con [Cloudflare MCP](../tools/cloudflare.md) (`55.112` tokens brutos), [Kubernetes MCP](../tools/kubernetes.md) (`7.094` tokens brutos) o [AWS MCP](../tools/aws.md) (`2.266` tokens brutos).

---

## Arquitectura, matices del modo `namespace` y desglose `top_heavy_tools`

Las cinco herramientas más pesadas de `Azure/azure-mcp` (`--mode all`) muestran dos patrones claros de inflación: esquemas JSON completos incrustados dentro de cadenas y esquemas densos de consulta de telemetría:

| Herramienta | Tokens brutos | Tokens minificados | Delta | Mecanismo principal de sobrecarga |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1.397` | `309` | `-77,9 %` | Incrusta un JSON Schema completo como texto dentro de `state.description` |
| `azmcp_deploy_architecture_diagram_generate` | `1.188` | `582` | `-51,0 %` | Instrucciones extensas de escaneo de espacio de trabajo + topología compleja |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42,4 %` | Configuración multiparámetro + opciones compartidas de autenticación y suscripción |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53,0 %` | Guía de consultas KQL + parámetros de recurso/espacio + opciones compartidas |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25,6 %` | Esquema denso de filtros/agregaciones métricas + opciones repetidas |

Al inspeccionar las definiciones de comandos C# extraídas queda claro por qué `azure` alcanza `48.933` tokens y por qué **la minificación por sí sola no basta**:

1. **`40,1 %` (`19.645` tokens) gastados en repetir 3 parámetros idénticos**: Como cada comando hereda las definiciones compartidas de opciones CLI de Azure, `resource-group` aparece en **`132/133` herramientas**, `auth-method` (`'credential'`, `'key'`, `'connectionString'`) aparece en **`128/133` herramientas** y `subscription` aparece en **`115/133` herramientas**. Esos tres objetos de propiedad idénticos queman **`19.645` tokens** en el catálogo.
2. **Antipatrón de esquema dentro de una cadena**: En `azmcp_cloudarchitect_design`, la propiedad `state` tiene tipo `"string"`, pero `state.description` incrusta un esquema JSON multinivel completo (`architectureComponents`, `architectureTiers`, `requirements.explicit/implicit/assumed`, `confidenceFactors`). Eso lleva una sola herramienta a `1.397` tokens brutos (`309` minificados).
3. **`--mode all` frente al modo predeterminado `namespace`**: El `ServerToolLoader` predeterminado de Azure MCP expone ~32 enrutadores de espacio de nombres precisamente para quedarse bajo el tope de 128 herramientas de VS Code. Eso evita el error duro del cliente, pero sacrifica descubrimiento directo: el modelo sigue pagando tokens por ~32 enrutadores y debe dar un paso adicional antes de ver los argumentos hoja. En cambio, el plegado perezoso por BM25 (`hardfence mcp-diet`) mantiene buscables las 133 operaciones finales fijando el coste inicial en **`387` tokens/turno (`-99,2 %`)**.
4. **Por qué `minify_tool_schema()` no basta por sí solo**: Minificar reduce de `48.933 -> 26.976` tokens (`-44,9 %`). Aunque ayuda, `26.976` tokens por turno sigue siendo enorme y **las 133 herramientas siguen en `tools/list`**, por lo que Cursor (`40`) y OpenAI/VS Code (`128`) siguen rechazando o truncando el servidor.

---

## Mecánica de costes en dos capas: repetición de esquemas frente a cargas de telemetría

### Capa 1: Límites de arranque en frío y ruptura de caché
En flujos Azure, la Capa 1 falla tanto estructural como económicamente:
- **Rechazo duro por capacidad**: Los clientes con topes de 40 o 128 herramientas rechazan `--mode all` o descartan silenciosamente operaciones de `storage` (15 herramientas), `keyvault` (10), `monitor` (8), `loadtesting` (8), `mysql` (8) y `postgres` (8).
- **Invalidación del TTL de caché de prompts**: Aprovisionar cuentas Cosmos DB, ejecutar pruebas de Azure Load Testing o esperar despliegues `azd` supera habitualmente los 5 minutos de TTL de caché. Al reanudar, todo el catálogo de `48.933` tokens (`26.976` minificado) dispara una escritura completa en caché.

### Capa 2: Avalancha de respuestas `tools/call`
En cuanto el agente invoca herramientas de diagnóstico o plano de datos, la Capa 2 eclipsa a la Capa 1:
- **`azmcp_deploy_app_logs_get`**: Usa por defecto **`limit: 200` filas de log**, advirtiendo en su propia descripción de esquema usar `limit` *"to avoid the retrieved logs from reaching token limit"*.
- **`azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query` y `azmcp_kusto_*`**: Consultas KQL sin acotar y matrices de series temporales emiten decenas de kilobytes de tablas JSON anidadas por llamada.
- **`azmcp_cosmos_database_container_item_query` y `azmcp_role_assignment_list`**: Listar asignaciones RBAC amplias o documentos Cosmos sin proyección inyecta arrays de metadatos verbosos que se reinyectan en cada turno siguiente.

---

## Matriz comparativa de 6 soluciones para despliegues Azure MCP

| Solución | Capa principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos para equipos Azure |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietaria; API de Anthropic / Claude Code (`0` procesos locales) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Acoplado a Claude API / Claude Code; no resuelve topes de 40 en Cursor ni 128 en OpenAI; sin compresión de Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión ajustable + `--shrinkfit` opcional (>20k chars) | **70 %–97 %** inicial | Requiere binarios nativos compilados; sin autopsia de sesiones sin conexión ni análisis de fallos de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario Go compilado + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alto ahorro BM25 (supera topes 40/128 limpiamente) | La gestión del daemon y aprobaciones de cuarentena añaden peso; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker Compose + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados + interruptores y reemplazos por herramienta | Depende de la granularidad de división | Exige Docker/BD; **sin plegado BM25 por turno** dentro de un espacio Azure activo; mantenimiento ralentizado |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; proxy transparente Python (`terse-mcp==0.52.2`) | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en API GitHub; **40 %–80 %+** en JSON verboso | **0 %** de reducción en Capa 1 (mantiene las 133 herramientas y 48.933 tok); debe apilarse bajo un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + Límite `16KB` + Auditoría | MIT; stdlib pura Python `>=3.11` (`0` deps externas, `0` red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, tope `16KB` + `token-autopsy` | **`99,2 %`** en Azure (`48.933 -> 387`); **`99,6 %`** en banco de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (sin Web GUI, Streamable HTTP ni OAuth); requiere Python `>=3.11`; el truncamiento `16KB` recorta filas KQL/Cosmos sobrantes |

### Criterio arquitectónico honesto en Azure
- **Por qué MetaMCP por sí solo no basta**: Aislar Azure en su propio workspace de MetaMCP evita que infle tu perfil frontend, pero dentro de ese workspace todas las `133` herramientas de `--mode all` siguen cargándose completas (`48.933` tokens) salvo que se combinen con plegado BM25 o `--mode namespace`.
- **Dónde superan `mcp-compressor` y `mcpproxy-go` a `hardfence`**: Ambos manejan limpiamente transportes remotos Streamable HTTP / SSE y OAuth. Si tu organización aloja Azure MCP de forma remota tras Entra ID / OAuth en lugar de `stdio` local, o exige cuarentena TPA y separación de lectura/escritura/destructiva (`call_tool_destructive`), elige `mcp-compressor` o `mcpproxy-go`.
- **Dónde destaca `hardfence` + `Terse`**: Para `azure-mcp` local por `stdio` junto a Kubernetes, AWS o Git, `hardfence mcp-diet` colapsa el catálogo de 133 herramientas de `48.933 -> 387` tokens/turno (`-99,2 %`) y elimina los límites de `40` en Cursor y `128` en VS Code. Apilar `Terse` debajo comprime sin pérdida arrays repetitivos de KQL, Cosmos y RBAC cuando no puedes permitir truncamiento a `16KB`.

---

## Autoevaluación CLI en 60 segundos y matriz de decisión

Audita sin conexión tu pila local de Azure + nube en 60 segundos:

```bash
# 1. Medir la carga real de tokens del turno 1 por servidor (cero llamadas de red)
uvx hardfence mcp-audit

# 2. Comprobar si los esquemas del turno 1 o las respuestas KQL/logs impulsan el gasto
uvx hardfence autopsy --days 7

# 3. Plegar catálogos stdio de 133 herramientas a 387 tokens/turno (totalmente reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matriz de decisión
1. **Usas Cursor (tope `40`) u OpenAI/VS Code (tope `128`) con `azure-mcp --mode all`**: Plegado obligatorio de Capa 1 mediante **`hardfence mcp-diet`**, **`mcpproxy-go`** o **`mcp-compressor`** (o cambia Azure a `--mode namespace` si prefieres no usar proxy).
2. **Conectas a endpoints remotos HTTP/OAuth de Azure MCP**: Elige **`mcp-compressor`** o **`mcpproxy-go`**.
3. **Extraes conjuntos amplios JSON en `azmcp_monitor_*`, `azmcp_kusto_*` o `azmcp_cosmos_*`**: Apila **Terse** debajo del plegador para comprimir telemetría tabular un 40 %–80 %+ sin pérdida.
4. **Usas exclusivamente Claude Code**: Activa **Anthropic Tool Search (`defer_loading: true`)**.
5. **Operas pilas DevOps locales por `stdio` con cero dependencias externas + diagnóstico de facturación**: Usa **`hardfence`** (`mcp-diet` + `token-autopsy`).

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `Azure/azure-mcp` sube hasta 48.933 tokens en 133 herramientas?
En `--mode all`, `CommandFactoryToolLoader` registra 133 operaciones individuales en 32 servicios de Azure (`storage`, `keyvault`, `monitor`, `loadtesting`, `cosmos`, etc.). Casi el **40,1 % (`19.645` tokens)** procede únicamente de repetir definiciones idénticas de `resource-group` (`132/133`), `auth-method` (`128/133`) y `subscription` (`115/133`), agravado por herramientas como `azmcp_cloudarchitect_design` (`1.397` tokens brutos) que incrustan un esquema JSON completo en `state.description`.

### 2. ¿Por qué Azure MCP tiene un modo `namespace` y cómo se compara con el plegado por proxy?
El modo predeterminado `namespace` (`ServerToolLoader`) colapsa 133 operaciones en ~32 enrutadores de espacio de nombres precisamente para evitar el tope de 128 herramientas de VS Code. Sin embargo, esos ~32 enrutadores siguen consumiendo tokens iniciales y ocultan los esquemas hoja tras llamadas intermedias, mientras que el plegado BM25 (`hardfence mcp-diet`) mantiene buscables las 133 operaciones dentro de un micronúcleo fijo de **`387` tokens (`-99,2 %`)**.

### 3. ¿Por qué `minify_tool_schema()` no resuelve Azure MCP por sí solo?
La minificación recorta de `48.933 -> 26.976` tokens (`-44,9 %`), podando prosa y el exceso de `azmcp_cloudarchitect_design` (`1.397 -> 309`), pero mantiene **las 133 herramientas** expuestas en `tools/list`. Sigues rebasando los topes de 40 en Cursor y 128 en OpenAI/VS Code y pagando ~27k tokens/turno.

### 4. ¿Qué herramientas de Azure MCP provocan las peores explosiones en Capa 2?
`azmcp_deploy_app_logs_get` (predeterminado en `limit: 200` filas), `azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query`, `azmcp_kusto_*`, `azmcp_cosmos_database_container_item_query` y `azmcp_role_assignment_list`. Acota siempre `limit` y rangos temporales, usa `Terse` para JSON tabular sin pérdida o aplica el límite de truncamiento de `16KB` de `mcp-diet`.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Benchmark de Cloudflare MCP (`cloudflare/mcp-server-cloudflare`)](../tools/cloudflare.md)
- [Benchmark de Kubernetes MCP (`containers/kubernetes-mcp-server`)](../tools/kubernetes.md)
