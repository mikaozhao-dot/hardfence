[English](../../en/tools/aws.md) | [简体中文](../../zh-CN/tools/aws.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark de consumo de tokens de AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`): exceso de manuales en prompts, proliferación en monorepo y cargas CLI por lotes

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor del proyecto de código abierto [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licencia MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de forma imparcial con sus fortalezas reales, compromisos y enlaces de GitHub. Actualmente `hardfence` es estrictamente solo `stdio` (sin Web GUI, sin Streamable HTTP remoto ni proxy OAuth), exige Python `>=3.11` y aplica un límite estricto de truncamiento de `16KB` (`16.384` B) en lugar de serialización JSON sin pérdida. Todos los conteos de esquemas pueden auditarse sin conexión mediante `uvx hardfence mcp-audit`.

> **Fuente de datos — Extracción de esquema de repositorio público (`public_repo_extracted`)**: A diferencia de las sondas locales que requieren credenciales activas en la nube, todos los conteos de tokens de AWS MCP en este benchmark se extrajeron directamente del repositorio público oficial [`awslabs/mcp`](https://github.com/awslabs/mcp) en el commit `6c9aade7988bd352dd7a77427e60efbc087e078a` (`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`) y se midieron con el estimador determinista de `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumen ejecutivo y ficha del benchmark

A primera vista, `aws-api-mcp-server` parece engañosamente compacto frente a otros servidores MCP en la nube con cientos de operaciones. En lugar de registrar una herramienta MCP por cada servicio o acción de API de AWS, AWS Labs condensó toda la superficie de AWS CLI detrás de **3 metaherramientas** (`suggest_aws_commands`, `call_aws` y `get_execution_plan`).

Sin embargo, esas **3 herramientas consumen igualmente `2.266` tokens brutos por turno**, un promedio de **`755` tokens por herramienta**: más del doble de densidad por herramienta que [Azure MCP](../tools/azure.md) (`368` tok/herramienta) y [Cloudflare MCP](../tools/cloudflare.md) (`320` tok/herramienta). Más revelador aún: ejecutar la minificación determinista de esquemas (`minify_tool_schema()`) elimina el **85,4 %** de ese peso (`2.266 -> 331` tokens), demostrando que casi toda la tasa inicial de `aws-api-mcp-server` proviene de **prosa de ingeniería de prompts**, no de complejidad estructural en los parámetros.

| Métrica | Valor | Notas |
|---|---:|---|
| **Fuente de datos** | `Extracción de esquema de repositorio público` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **Herramientas expuestas (`tools/list`)** | `3` | `suggest_aws_commands`, `call_aws`, `get_execution_plan` |
| **Peso bruto inicial del esquema** | `2.266` tok/turno | Se reinyecta en cada turno 1 y en cada fallo de caché |
| **Promedio por herramienta** | `755` tok | Mayor densidad de prosa por herramienta entre los MCP de nube |
| **Esquema tras `minify_tool_schema()`** | `331` tok | **`-85,4 %`** solo recortando prosa y docstrings |
| **Tokens plegados (`hardfence mcp-diet`)** | `387` tok/turno | Micronúcleo fijo `mcp_discover` + `mcp_invoke` (`-82,9 %`) |
| **Etiquetas de sobrecarga detectadas** | `Verbose prose`, `Deep schemas` | Avisos de obsolescencia repetidos + manuales CLI incrustados |

Conviene ser transparentes con las matemáticas en solitario: si `aws-api-mcp-server` es el **único** servidor MCP en tu `.mcp.json`, plegarlo tras `hardfence mcp-diet` baja el gasto de `2.266 -> 387` tokens/turno (`-82,9 %`, ahorrando `1.879` tokens/turno), pero resulta `56` tokens más pesado que la minificación pura (`331` tokens) y añade un viaje de descubrimiento. Plegar `aws` de forma aislada no es transformador; cobra verdadero sentido cuando `aws-api-mcp-server` convive dentro de una pila DevOps real junto a `aws-iac-mcp-server` (`8` herramientas, `4.770` tokens brutos), [Kubernetes MCP](../tools/kubernetes.md) (`23` herramientas predeterminadas, `7.094` tokens brutos), [Azure MCP](../tools/azure.md) (`133` herramientas, `48.933` tokens brutos) y [Cloudflare MCP](../tools/cloudflare.md) (`172` herramientas, `55.112` tokens brutos). En nuestra referencia de estación de 5 servidores (`193` herramientas = `99.331` tok/turno entre `davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502 y `gbrain` 9/3.471), `mcp-diet` mantiene la huella total plana en **`387` tokens/turno (`-99,6 %`)**.

---

## Arquitectura, aviso de obsolescencia y desglose `top_heavy_tools`

Cada herramienta expuesta por `aws-api-mcp-server` presenta el siguiente coste exacto en tokens:

| Herramienta | Tokens brutos | Tokens minificados | Delta | Mecanismo principal de sobrecarga |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89,9 %` | Manual de prompt de `3.000` chars + 9 ejemplos de consultas en lenguaje natural |
| `call_aws` | `907` | `152` | `-83,2 %` | Guía sintáctica de `2.791` chars, restricciones de shell y uniones `anyOf` |
| `get_execution_plan` | `424` | `85` | `-80,0 %` | Reglas de flujo de `1.305` chars + cabecera de aviso de obsolescencia |
| **Total (`3` herramientas)** | **`2.266`** | **`331`** | **`-85,4 %`** | **La prosa del prompt representa >85 % del peso del esquema** |

Tres hallazgos estructurales destacan al revisar directamente el esquema extraído de `server.py`:

1. **`DEPRECATION NOTICE` idéntico copiado 3/3 veces**: Cada una de las tres herramientas (`suggest_aws_commands`, `call_aws` y `get_execution_plan`) abre exactamente con las mismas 3 líneas de `DEPRECATION NOTICE` advirtiendo que `aws-api-mcp-server` entra en fin de desarrollo e instruyendo al modelo a avisar al usuario al final de la conversación con un enlace a `src/aws-api-mcp-server/MIGRATION.md`. Repetir esa plantilla en las tres herramientas desperdicia tokens en cada turno.
2. **Manuales de operación incrustados como descripciones**: `suggest_aws_commands` incrusta secciones `IMPORTANT`, `DO NOT use`, reglas de granularidad, un desglose en 4 pasos de EC2/EBS y **9 consultas completas de ejemplo** (`3.000` chars en total), aunque su `inputSchema` es una única cadena `query` (`maxLength: 2000`). De modo similar, `call_aws` dedica `2.791` chars a explicar invocación simple frente a lotes, `--region *` y operadores prohibidos (`|`, `grep`, `awk`, `>`, `$()`), mientras envuelve `cli_command` en `anyOf[string, array<string>]` y `max_results` en `anyOf[integer, null]`.
3. **Proliferación dentro del monorepo `awslabs/mcp`**: Los equipos rara vez montan solo `aws-api-mcp-server`. En el mismo monorepo coexisten `aws-iac-mcp-server` (`8` herramientas, **`4.770` tokens brutos**), `ccapi-mcp-server` (`14` herramientas) y decenas de servidores específicos por servicio (IAM, EKS, S3, Lambda, CloudWatch, CDK). Montar apenas tres de ellos apila más de 25 herramientas y >10.000 tokens antes de añadir Kubernetes o Git.

---

## Mecánica de costes en dos capas: por qué `aws-api-mcp-server` sigue quemando contexto

### Capa 1: Ruptura de caché de prompts y apilado de monorepo
Como `2.266` tokens parecen modestos frente a catálogos de `55.112` tokens, muchos ingenieros ignoran AWS en `.mcp.json`. Sin embargo, el desperdicio en Capa 1 se multiplica en dos puntos:
- **Sensibilidad del prefijo multi-servidor**: Añadir o alternar cualquier subservidor de `awslabs/mcp` reordena o altera el prefijo combinado de herramientas, invalidando la caché de prompts en toda la conversación.
- **Expiración del TTL de 5 minutos durante despliegues**: Los flujos de infraestructura esperan con frecuencia a que converjan pilas Terraform/CloudFormation o comprobaciones de CI. Cualquier pausa mayor a 5 minutos caduca la caché y obliga a reescribir todos los esquemas DevOps en el siguiente sondeo.

### Capa 2: Avalancha de cargas `tools/call` (`--region *` y abanico por lotes)
El peligro mayor de `aws-api-mcp-server` reside en la **Capa 2 (`tools/call`)**. En `call_aws`, la descripción instruye explícitamente al modelo:
- Usar `--region *` para ejecutar un comando en **todas las regiones de AWS habilitadas** en lugar de iterar región por región.
- Pasar **arrays de comandos independientes** en `cli_command` en modo por lotes siempre que sea posible.

Ese diseño ahorra turnos, pero genera bombas de respuesta enormes. Un `call_aws(cli_command="aws ec2 describe-instances --region *")` sin filtro JMESPath, un volcado de políticas IAM o registros de CloudWatch emite fácilmente **20KB–100KB+ de JSON anidado** en una única respuesta que se repite en cada turno posterior.

---

## Matriz comparativa de 6 soluciones para pilas Cloud y DevOps

| Solución | Capa principal | Licencia / Entorno | Transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos para equipos AWS |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Propietaria; API de Anthropic / Claude Code (`0` procesos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Acoplado a Claude API / Claude Code; inutilizable en Cursor, Codex CLI o Antigravity; sin compresión JSON en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compresión `low/medium/high/max`; `--shrinkfit` opcional (>20k chars) | **70 %–97 %** inicial | Requiere binarios nativos compilados; sin autopsia de sesiones sin conexión ni análisis de fallos de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | MIT; binario compilado Go + Web UI integrada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + cuarentena TPA + SARIF | Alto ahorro inicial vía BM25 (supera límites 40/128) | El ciclo de vida del daemon y aprobaciones de cuarentena añaden peso; sin compresión sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | MIT; Node.js + Docker Compose + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces aislados con interruptores por herramienta | Depende de la granularidad de división | Pila pesada con Docker/BD; sin plegado BM25 por turno dentro de un espacio activo; mantenimiento ralentizado según el repositorio oficial |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | MIT; proxy transparente Python (`terse-mcp==0.52.2`) | `stdio` | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`) + deltas entre llamadas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | **0 %** de plegado en Capa 1; sobrecarga única de formato inicial; debe apilarse bajo un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + Límite `16KB` + Auditoría | MIT; stdlib pura Python `>=3.11` (`0` deps externas, `0` red) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, truncamiento `16KB` + `token-autopsy` | **`99,6 %`** en referencia de 5 servidores (`99.331 -> 387`); **`82,9 %`** en `aws` solo | **Solo `stdio`** (sin Web GUI, Streamable HTTP ni OAuth); exige Python `>=3.11`; el truncamiento a `16KB` recorta filas sobrantes |

### Dónde gana (y dónde pierde) cada competidor en AWS
- **Cuándo destaca `Terse`**: Dado que el JSON de AWS CLI (`Reservations`, `Instances`, `SecurityGroups`, `Tags`) repite claves idénticas cientos de veces, `Terse` comprime respuestas de `call_aws` un **40 %–80 %+** sin perder ni un ARN ni etiqueta, a diferencia del truncamiento estricto de `16KB` en `hardfence`.
- **Cuándo ganan `mcp-compressor` o `mcpproxy-go`**: Si tu migración sigue `MIGRATION.md` hacia endpoints remotos Streamable HTTP / OAuth o combinas decenas de servidores IaC comunitarios que requieren cuarentena TPA y clasificación `call_tool_destructive`, el soporte HTTP/OAuth de `mcp-compressor` o la cuarentena de `mcpproxy-go` resuelven casos fuera del alcance de `hardfence` (`stdio`).
- **Cuándo gana `hardfence`**: Cuando ejecutas servidores locales `stdio` de AWS, IaC, Kubernetes y Git en Cursor, Claude Code y Codex CLI sin dependencias PyPI de terceros, y buscas aplanar toda la pila a `387` tokens/turno con `token-autopsy` para auditar el origen de tu gasto.

---

## Autoevaluación CLI en 60 segundos y guía de decisión por escenario

Mide sin conexión tu huella real de AWS + DevOps MCP en menos de un minuto (cero llamadas de red):

```bash
# 1. Inspeccionar la carga de esquema en el turno 1 de cada servidor MCP stdio configurado
uvx hardfence mcp-audit

# 2. Atribuir el consumo real de los últimos 7 días (esquemas frente a cargas de Capa 2 y fallos de caché)
uvx hardfence autopsy --days 7

# 3. Plegar pilas stdio multi-servidor tras el micronúcleo de 387 tokens (reversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matriz de decisión para ingenieros AWS
1. **Solo ejecutas `aws-api-mcp-server` (3 herramientas)**: Déjalo directo, exige filtros JMESPath `--query` y `max_results`, y envuélvelo con **Terse** si las salidas de `call_aws` inflan el historial.
2. **Ejecutas `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes/Cloudflare localmente por `stdio`**: Activa **`hardfence mcp-diet`** (o **`mcp-compressor`**) para reducir toda la pila a `387` tokens/turno, y apila **Terse** debajo para cargas JSON sin pérdida.
3. **Estandarizado únicamente en Claude Code**: Utiliza **Anthropic Tool Search (`defer_loading: true`)** sin procesos proxy adicionales.
4. **Migración a endpoints HTTP/OAuth remotos o servidores IaC de terceros**: Elige **`mcp-compressor`** (HTTP/OAuth + `--shrinkfit`) o **`mcpproxy-go`** (cuarentena TPA + controles destructivos).
5. **Separar operaciones de producción AWS del desarrollo frontend en interfaz gráfica**: Usa espacios de trabajo de **MetaMCP**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `aws-api-mcp-server` promedia 755 tokens por herramienta teniendo solo 3 herramientas?
Más del **85 %** de sus `2.266` tokens proviene de prosa de prompts dentro de los campos `description`: las 3 herramientas repiten un aviso idéntico de 3 líneas (`DEPRECATION NOTICE`), `suggest_aws_commands` incrusta 9 ejemplos y reglas de granularidad (`3.000` chars) y `call_aws` incrusta restricciones de lotes y shell (`2.791` chars). Ejecutar `minify_tool_schema()` reduce el servidor de `2.266` a `331` tokens (`-85,4 %`).

### 2. ¿Merece la pena añadir un proxy solo para plegar `aws-api-mcp-server` en solitario?
En solitario, `hardfence mcp-diet` baja `aws-api-mcp-server` de `2.266 -> 387` tokens/turno (`-82,9 %`, ahorrando `1.879` tokens/turno) a cambio de una llamada de descubrimiento (`387` queda ligeramente por encima de los `331` tokens de minificación pura). El plegado aporta su verdadero valor cuando convive con `aws-iac-mcp-server` (`4.770` tok), `ccapi-mcp-server` (`14` herramientas), Kubernetes, Azure o Cloudflare en un mismo `.mcp.json`.

### 3. ¿Qué provoca las explosiones de tokens de Capa 2 en flujos AWS MCP?
`call_aws` fomenta explícitamente el uso de `--region *` (ejecución multirregión) y arrays por lotes. Ejecutar comandos `describe-*` o consultas de logs sin filtros devuelve con facilidad 20KB–100KB+ de JSON de AWS por turno, que se reinyecta en turnos posteriores salvo que se filtre con `--query` / `max_results`, se comprima sin pérdida con `Terse` o se acote a `16KB` con `mcp-diet`.

### 4. ¿Sigue recibiendo mejoras funcionales `aws-api-mcp-server`?
No: cada esquema en el commit extraído (`6c9aade7988bd352dd7a77427e60efbc087e078a`) comienza con `DEPRECATION NOTICE: The AWS API MCP server is entering end of development` y dirige a los usuarios a `src/aws-api-mcp-server/MIGRATION.md` para migrar al nuevo servidor unificado de AWS.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Benchmark de Cloudflare MCP (`cloudflare/mcp-server-cloudflare`)](../tools/cloudflare.md)
- [Benchmark de Kubernetes MCP (`containers/kubernetes-mcp-server`)](../tools/kubernetes.md)
