[English](../../en/tools/kubernetes.md) | [简体中文](../../zh-CN/tools/kubernetes.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de Kubernetes MCP: 23 herramientas predeterminadas (7.094 tok/turno), conjuntos opcionales y sobrecarga de objetos API

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor del proyecto de código abierto [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación se evalúan de forma justa con sus fortalezas reales, compromisos y enlaces de repositorio, y todas las métricas locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

`containers/kubernetes-mcp-server` es un servidor MCP de alto rendimiento escrito en Go para inspeccionar clústeres, consultar registros de pods, revisar métricas de recursos y aplicar manifiestos. Con su configuración predeterminada (`["core", "config"]`), registra **23 herramientas que consumen 7.094 tokens de entrada sin procesar por turno**. Sin embargo, al activar sus conjuntos de herramientas opcionales (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`), el catálogo suma **43+ herramientas adicionales (`66+` en total)**, superando de inmediato el límite de `40` herramientas de Cursor mientras inyecta volcados masivos de JSON de la API de Kubernetes (`managedFields`, `last-applied-configuration` y flujos sin acotar de `pods_log`) en el historial de conversación.

---

## Fuente de datos y resumen del benchmark

- **Fuente de datos**: **Extracción de esquema de repositorio público** (`public_repo_extracted`)
- **Referencia de evidencia**: [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **Fórmula determinista de tokens**: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Alcance de herramientas**: Se extrajeron los conjuntos predeterminados `["core", "config"]` (`23` herramientas según `pkg/config/config.go`). Activar los conjuntos opcionales (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) añade `43+` herramientas adicionales.

| Métrica | Valor | Notas técnicas |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **23** | Predeterminado `["core", "config"]`; sube a `66+` con conjuntos opcionales |
| **Peso bruto del esquema (`raw_tokens`)** | **7.094** tok/turno | `31.754` B JSON UTF-8 sin procesar en el turno 1 |
| **Peso promedio por herramienta (`avg_tokens_per_tool`)** | **308** tok/herramienta | Impulsado por descripciones y patrones regex duplicados |
| **Peso tras `minify_tool_schema()` (`minified_tokens`)** | **3.818** tok/turno | **`-46,2 %`** incluso con cero bloques `outputSchema` |
| **Peso plegado en proxy (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en turno 1 (`reduction_pct`)** | **-94,5 %** | `7.094 -> 387` tokens/turno (mayor aún con conjuntos opcionales activos) |
| **Etiquetas de sobrecarga (`bloat_tags`)** | `Verbose prose` | Duplicación raíz/propiedad y bloques repetidos de `fieldSelector`/`limit`/`continue` |

En un entorno real de nube y DevOps —similar a nuestro banco de pruebas de 5 servidores residentes en estación (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 herramientas, 99.331 tok/turno -> 387 plegados, -99,6 %**, o `comfy-mcp` `39` herramientas ≈ `19.341` tok/turno)— Kubernetes (`7.094` tok predeterminado, `~20k+` con conjuntos opcionales) se combina con Docker, AWS, Azure y GitHub formando un prefijo inicial muy pesado.

---

## Por qué Kubernetes MCP consume tanto contexto: desglose en dos capas

### Capa 1: Duplicación entre raíz y propiedades + prosa repetida de paginación

Al examinar las `23` definiciones en Go extraídas aparece un rasgo llamativo. `containers/kubernetes-mcp-server` emite **`0/23` `outputSchema`**, **`0/23` `annotations`** y **`0/23` `_meta`**, pero `minify_tool_schema()` aun así recorta un **46,2 % (`7.094 -> 3.818` tokens)**. ¿Por qué?

1. **Cadenas `description` y `pattern` duplicadas en la raíz `inputSchema` (`depth=0`) y dentro de `properties.*` (`depth=1`)**: En herramientas como `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list` y `resources_list`, el generador de esquemas en Go eleva la descripción y la expresión regular de validación (`^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`) al objeto raíz `inputSchema` *y además* mantiene exactamente los mismos textos dentro de `properties.*`.
2. **Textos largos repetidos para `fieldSelector`, `limit` y `continue` (`1.273` tokens en descripciones)**: Siete herramientas de listado y métricas (`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`) repiten bloques idénticos de varias frases explicando `limit` (`max_backend_response_bytes`), tokens opacos `continue` y enlaces de documentación sobre `fieldSelector`.
3. **Salto brusco al activar conjuntos opcionales (`23 -> 66+` herramientas)**: Habilitar `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol` y `kcp` añade `43+` herramientas, superando el tope de `40` herramientas en Cursor y duplicando o triplicando el gasto inicial.

#### Las 5 herramientas más pesadas en `containers/kubernetes-mcp-server` (predeterminado `core` + `config`)

| Puesto | Herramienta | Tokens brutos | Tokens minificados | Factor estructural principal |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | `pattern` duplicado en raíz/propiedad + prosa extensa de `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` |
| 2 | `pods_top` | **545** | **278** | Regex y descripciones duplicadas + parámetros `all_namespaces`/`namespace`/`name`/`label_selector` |
| 3 | `pods_list_in_namespace` | **521** | **257** | Lista duplicada de campos compatibles con `fieldSelector` + textos largos de paginación `limit`/`continue` |
| 4 | `pods_list` | **519** | **221** | Misma repetición de `fieldSelector`/`labelSelector`/`limit`/`continue` en todos los namespaces |
| 5 | `events_list` | **477** | **220** | Descripción raíz duplicada de `namespace` + lista de 11 campos `fieldSelector` + paginación |

### Capa 2: `managedFields`, `last-applied-configuration` y volcados de registros (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

La **Capa 2 (respuestas de `tools/call`)** en Kubernetes MCP es notoriamente explosiva al depurar clústeres en producción:
- **Objetos API con metadatos gigantes**: `pods_list`, `pods_list_in_namespace`, `pods_get` y `resources_list` devuelven recursos JSON/YAML completos con `metadata.managedFields` (a menudo más largo que la especificación del propio contenedor), `status.conditions` y anotaciones enormes de `kubectl.kubernetes.io/last-applied-configuration`. Listar `50` pods en un namespace activo inyecta fácilmente `40.000–120.000+` tokens en una sola respuesta.
- **Límites abiertos y flujos de logs sin acotar**: El propio esquema advierte que omitir `limit` o fijar `limit: 0` intenta listar todo (*"fails if the response exceeds max_backend_response_bytes"*). En registros, `nodes_log` usa `tailLines` (`Optional, 0 means all logs`), mientras que `pods_log` usa `tail` (`Optional, default: 100`): pasar `nodes_log(tailLines=0)` o un `tail` desmedido en `pods_log` puede volcar megabytes de logs al historial de mensajes.

---

## Comparativa justa: 6 soluciones para reducir tokens MCP

| Solución | Capa principal | Licencia y referencia | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietaria ([Docs de Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API de Anthropic / Claude Code en servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Acoplado a Anthropic API y Claude Code; **no frena volcados de Capa 2 en `pods_list` o `pods_log`** |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool` + `--shrinkfit` opcional (>20.000 chars) | **70 %–97 %** inicial; `--shrinkfit` recorta >20k | Dependencias nativas compiladas en Rust/PyO3/napi-rs; ideal para HTTP remoto en clúster; sin autopsia de sesiones sin conexión |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado en Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción inicial con BM25 (supera topes de 40/128) | El ciclo del daemon y las aprobaciones de cuarentena añaden peso operativo; sin compresión JSON sin pérdida en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Aísla servidores en Namespaces/Workspaces con interruptores por herramienta | Depende de la segmentación manual | Exige Docker/Node.js y base de datos; no realiza plegado BM25 por turno dentro de un espacio activo; el README oficial señala retrasos de mantenimiento |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` en Python (`terse-mcp==0.52.2`) | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en API de GitHub; **40 %–80 %+** en JSON repetitivo | Excelente para arrays JSON repetitivos de `pods_list` o `events_list`, pero **no pliega esquemas de Capa 1** y aporta poco en logs de texto plano |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + Límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Biblioteca estándar Python `>=3.11` (`0` deps externas, `0` importaciones de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) vía BM25 `<0.2ms` + `minify_tool_schema()` + tope `16KB` + `token-autopsy` | **94,5 %** en K8s (`7.094 -> 387`); **99,6 %** en banco de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (no puede envolver `kubernetes-mcp-server` remoto por HTTP/SSE); requiere **Python `>=3.11`**; el truncamiento estricto a **`16KB`** recorta listas largas en lugar de serializar sin pérdida como Terse |

### HTTP remoto en clúster frente a `kubeconfig` local por `stdio`

Dado que `containers/kubernetes-mcp-server` puede ejecutarse **localmente sobre `stdio`** (leyendo `~/.kube/config`) o **de forma remota mediante Streamable HTTP/SSE** dentro de un clúster o bastión, conviene elegir según el transporte:
- **Modo `stdio` local**: `hardfence mcp-diet` pliega `23` (o `66+`) herramientas a `387` tokens/turno (`-94,5 %`) y limita desbordamientos accidentales de `pods_list` o `pods_log` a `16KB`. Apila **Terse** debajo si necesitas tablas extensas de pods sin pérdida.
- **Endpoint remoto HTTP/SSE en clúster**: `hardfence` funciona hoy únicamente sobre `stdio`; usa **Atlassian Labs `mcp-compressor`** (con `--shrinkfit` activado) o **`mcpproxy-go`**.

---

## Autoevaluación CLI en 60 segundos y guía de decisión

```bash
# 1. Medir esquemas MCP stdio locales sin conexión (verificar si hay conjuntos K8s opcionales activos)
uvx hardfence mcp-audit

# 2. Atribuir el gasto de tokens de 7 días (fallos de caché de esquemas frente a volcados pods_list / pods_log)
uvx hardfence autopsy --days 7
```

**Lista de control de costes en Kubernetes:**
1. **Desactiva conjuntos opcionales que no uses** salvo que necesites activamente `tekton`, `kcp`, `otelcol` o `alertmanagement`: mantener `["core", "config"]` limita el esquema bruto a `23` herramientas (`7.094` tok) en lugar de `66+`.
2. **Fuerza siempre `limit` (p. ej., `20–50`), `tail` en `pods_log` (predeterminado `100`; evita valores altos) y `tailLines` en `nodes_log` (p. ej., `100`, nunca `0`)** en las instrucciones del agente para evitar volcados completos de estado o megabytes de registros.
3. **Combina capas de defensa**: emplea **`hardfence mcp-diet`** (`387` tok/turno + tope `16KB`) en flujos locales `stdio` con `kubeconfig`, **`mcp-compressor`** para endpoints HTTP remotos y apila **Terse** al inspeccionar tablas estructuradas amplias sin pérdida.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `minify_tool_schema()` recorta Kubernetes MCP un 46,2 % (`7.094 -> 3.818`) si no tiene `outputSchema`?
`containers/kubernetes-mcp-server` genera cadenas `description` y patrones regex `pattern` duplicados tanto en la raíz de `inputSchema` (`depth=0`) como dentro de `properties.*` (`depth=1`), además de repetir prosa de paginación `fieldSelector`, `limit` y `continue` en siete herramientas. Eliminar la duplicación raíz y compactar textos largos ahorra `3.276` tokens (`-46,2 %`), mientras que el plegado BM25 reduce los `7.094` tokens iniciales a `387` (`-94,5 %`).

### 2. ¿Cuántas herramientas expone `kubernetes-mcp-server` con los conjuntos opcionales activos?
La base de `23` herramientas (`7.094` tokens) cubre solo los conjuntos predeterminados `["core", "config"]` (`pkg/config/config.go`). Activar conjuntos opcionales (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) añade `43+` herramientas adicionales, superando las `66` herramientas y rebasando el límite de `40` en Cursor.

### 3. ¿Por qué `pods_list` y `resources_list` consumen tantos tokens incluso después de plegar esquemas?
Por la sobrecarga de respuesta en Capa 2: los objetos de la API de Kubernetes incluyen `metadata.managedFields` extensos, `status.conditions` y anotaciones `last-applied-configuration`. Pasa siempre `limit` y filtros `labelSelector`/`fieldSelector`, evita `nodes_log(tailLines=0)` y valores grandes de `pods_log(tail=...)`, y usa un tope de `16KB` (`hardfence mcp-diet`) o `--shrinkfit` (`mcp-compressor`) como red de seguridad.

### 4. ¿Puede `hardfence` actuar como proxy para un `kubernetes-mcp-server` remoto por HTTP dentro de un clúster?
No. El proxy `mcp-diet` de `hardfence` funciona exclusivamente sobre `stdio` y requiere Python `>=3.11`. Sirve cuando `kubernetes-mcp-server` corre localmente por `stdio`; para despliegues remotos por Streamable HTTP o SSE conviene utilizar `Atlassian Labs mcp-compressor` o `mcpproxy-go`.

---

## Benchmarks relacionados
- **Tabla maestra**: [Benchmark de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría**: [Benchmark MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares**: [Docker MCP (`3.232` tok)](../tools/docker.md) · [AWS MCP (`2.266` tok)](../tools/aws.md) · [Azure MCP (`48.933` tok)](../tools/azure.md)
