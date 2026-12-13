**Idiomas:** [English](../../en/tools/unreal-engine.md) | [简体中文](../../zh-CN/tools/unreal-engine.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de tokens de Unreal Engine MCP (`flopperam/unreal-engine-mcp`): prosa de QA en Blueprints, dispersión procedural y trampas de volcado de grafos

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Las seis herramientas de reducción de tokens analizadas a continuación se evalúan de forma imparcial con sus puntos fuertes y limitaciones reales (incluidos los límites de `hardfence`: actualmente solo `stdio`, requisito de Python `>=3.11`, sin Web UI ni HTTP/OAuth, y tope estricto de `16KB`), y todas las mediciones pueden auditarse localmente mediante `uvx hardfence mcp-audit`.

Con **11.588 tokens sin procesar** distribuidos en **43 herramientas** (**269 tokens de media por herramienta**), [`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) parece moderado frente a los puentes de vídeo/NLE de 30k–40k tokens. Sin embargo, inspeccionar su esquema extraído revela dos antipatrones MCP muy instructivos concentrados en un mismo servidor: **listas de verificación internas de QA incrustadas en los docstrings de Blueprint** y **más de 12 herramientas procedurales de un solo propósito para construir mundos**, agravados por **volcados completos de grafos Blueprint** en tiempo de ejecución.

Cuando la minificación elimina la prosa redundante, el esquema inicial de Unreal cae a **6.193 tokens (`53,4 %` retenido)** —mejor que el `67,9 %` de Unity—, pero sigue superando los seis mil tokens pagados en cada Turno 1 salvo que se pliegue tras un descubrimiento perezoso (**387 tokens/turno**, **`-96,7 %`**).

---

## Alcance de medición y fuente de datos

| Campo | Valor verificado |
| :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** (`public_repo_extracted`) |
| **Referencia de evidencia** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) (commit `b1b495b7c396002108ecf5fed7853e5799be834c`, `Python/unreal_mcp_server_advanced.py`) |
| **Herramientas expuestas** | **43 herramientas** |
| **Tokens de esquema sin procesar / turno** | **11.588 tokens** (**269 tokens de media por herramienta**) |
| **Tokens de esquema minificado** | **6.193 tokens** (`53,4 %` del original; `-46,6 %`) |
| **Plegado (`hardfence mcp-diet`)** | **387 tokens/turno** (**`-96,7 %`** frente al esquema sin procesar) |
| **Etiquetas de diagnóstico** | `Verbose prose`, `Tool sprawl` |
| **Fórmula de estimación de tokens** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`schema_minifier.py` de `hardfence`) |

> **Límite de procedencia:** Las métricas de `unreal-engine` corresponden a **Extracción de esquema de repositorio público** calculada de manera determinista a partir de `Python/unreal_mcp_server_advanced.py` en el commit fijado arriba, en lugar de una captura `stdio` en vivo contra un Unreal Editor local en ejecución.

En una estación de trabajo multiherramienta —donde nuestra línea base de 5 servidores (`davinci-resolve`: 37 / `39.780`, `libtv`: 70 / `38.413`, `chrome-devtools`: 33 / `9.165`, `editroom`: 44 / `8.502`, `gbrain`: 9 / `3.471`) ya consume **99.331 tokens/turno entre 193 herramientas** (`387` plegado, `-99,6 %`) y `comfy-mcp` (`39` herramientas ≈ `19.341` tokens/turno; `17.510` en vivo v0.10.0) empuja el total por encima de 118k— los `11.588` tokens de Unreal agravan un prefijo ya pesado.

---

## Anatomía de Capa 1: dos defectos distintos de esquema en un servidor de 43 herramientas

Examinar las 43 herramientas de `unreal-engine.json` muestra una distribución muy sesgada en la que **solo tres herramientas de grafos Blueprint generan 4.374 de los 11.588 tokens sin procesar (`37,7 %` de todo el servidor)**:

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | % retenido | Factor estructural de sobrecarga |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1.888** | **522** | `27,6 %` | Docstring de 4.823 chars con estados QA en línea (`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`) + 23 props (`20 anyOf`) |
| 2 | `add_node` | **1.277** | **201** | `15,7 %` | Docstring de 3.771 chars que cataloga en línea 23 tipos de `K2Node` en 6 categorías |
| 3 | `set_node_property` | **1.209** | **304** | `25,1 %` | Docstring de 3.157 chars con acciones semánticas de Fase 1–3 + 4 ejemplos de código + 14 props (`10 anyOf`) |
| 4 | `create_suspension_bridge` | **548** | **296** | `54,0 %` | Docstring de 960 chars + 13 parámetros estructurales (`span_length`, `cable_sag_ratio`, `dry_run`, etc.) |
| 5 | `create_aqueduct` | **529** | **277** | `52,4 %` | Docstring de 963 chars + 13 parámetros estructurales (`arches`, `tiers`, `pier_width`, `dry_run`, etc.) |

### Problema 1: listas de verificación QA y manuales `K2Node` dentro de los docstrings
A diferencia de `manage_physics` en Unity, las tres herramientas principales de Blueprint en Unreal están infladas por la prosa. `set_blueprint_variable_properties` incrusta **4.823 chars** de registros de estado QA (`✅ PASS`, `⚠️ NOT returned by get_variable_details()`, `❌ UNRESOLVED`, enums `/Script/...`) en cada turno, mientras que `add_node` y `set_node_property` insertan catálogos `K2Node` y ejemplos en línea. La minificación recorta esas tres herramientas de **4.374 a 1.027 tokens (`-76,5 %`)**, pero las 40 herramientas restantes siguen fijando **6.193 tokens (`53,4 %`)** en contexto.

### Problema 2: dispersión de construcción procedural y artefactos heredados
Más de una docena de herramientas son constructores geométricos de un solo propósito (`create_pyramid`, `create_wall`, `create_tower`, `create_staircase`, `construct_house`, `construct_mansion`, `create_arch`, `create_maze`, `create_town`, `create_castle_fortress`, `create_suspension_bridge` `548`, `create_aqueduct` `529`), junto con artefactos heredados como `random_string` en `get_actors_in_level`. El plegado perezoso con BM25 colapsa las 43 herramientas a **387 tokens/turno (`-96,7 %`)** hasta que se solicitan explícitamente.

---

## Mecánica de costes de Capa 2: trampas de volcado de grafos Blueprint

En tiempo de ejecución, **la sobrecarga de respuestas en Capa 2 (`tools/call`)** supera a la Capa 1:
- **`read_blueprint_content` (`322` sin procesar):** Las cinco banderas booleanas (`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`) tienen como valor predeterminado **`true`**, volcando el Blueprint completo salvo desactivación explícita.
- **`analyze_blueprint_graph` (`287` sin procesar):** Fija `include_node_details`, `include_pin_connections` y `trace_execution_flow` a **`default: true`**, inundando el contexto con matrices de `K2Node` y conexiones de pines.
- **`get_blueprint_function_details` (`include_graph: true` por defecto) y `get_actors_in_level` sin paginar:** Devuelven JSON denso y repetitivo que se reproduce en cada turno.

Combina el acotado estricto de banderas (`include_event_graph=false`) con compresión sin pérdida **Terse** (`40 %–80 %+` sobre matrices repetitivas) o con el **límite de `16KB` (`16.384 B`) de `hardfence`**.

---

## Comparativa imparcial: 6 soluciones de reducción de tokens MCP para Unreal Engine

| Solución | Capa principal | Soporte de clientes y transporte | Ahorro / Mecanismo | Compromisos honestos y requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`tools/list`) | Solo API de Anthropic y Claude Code | **~85 %** de reducción inicial mediante `defer_loading: true` | Atado al ecosistema Claude; no se traslada a Cursor/Codex/Antigravity; cero compresión de respuestas en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Capa 1 + límite opcional | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** inicial mediante `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Depende de binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia sin conexión de facturación de sesiones ni colapsos de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Capa 1 + Seguridad | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`) | Descubrimiento perezoso BM25 + cuarentena contra Tool Poisoning Attack (TPA) y SARIF | El daemon en Go + Web UI integrada + puertas de cuarentena añaden carga operativa; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Capa 1 (aislamiento de Workspace) | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`) | Aísla el MCP de UE5 en su propio Workspace mediante Web GUI | Exige Docker/Node.js + base de datos; sin plegado automático por turno dentro de un Workspace activo; mantenimiento ralentizado según su repositorio |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Capa 2 (`tools/call`)** | Cualquier cliente `stdio` MCP (apilable) | **40 %–80 %+** de compresión JSON sin pérdida (`__terse_dict__` / `__terse_table__`; 59,1 % en GitHub API) | **No pliega esquemas de Capa 1**; la superficie inicial de 11.588 tokens de UE5 sigue sin reducirse salvo que se combine con un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | Cualquier cliente `stdio` MCP | **`11.588 → 387` tok/turno (`-96,7 %`)** vía BM25 `<0.2ms` + barrera `16KB` + autopsia sin conexión | **Solo `stdio`** (sin Web UI, sin HTTP remoto/OAuth); requiere **Python >=3.11**; truncamiento duro a `16KB` en vez de serialización sin pérdida estilo Terse |

### Dónde encaja mejor cada herramienta en el desarrollo con UE5

- **Sesiones de depuración centradas en Blueprints:** Como `read_blueprint_content` y `analyze_blueprint_graph` devuelven matrices repetitivas de nodos y pines, **apilar `Terse` debajo de un plegador de Capa 1 (`hardfence mcp-diet` o `mcp-compressor`)** ofrece simultáneamente plegado inicial a `387` tokens y compresión sin pérdida del `40 %–80 %+` en grafos Blueprint.
- **Configuración `stdio` independiente sin dependencias entre Cursor y Claude Code:** **`hardfence`** elimina el `96,7 %` de la sobrecarga de Capa 1 de Unreal usando solo la biblioteca estándar de Python `>=3.11` (`0` dependencias externas), mientras acota volcados descontrolados de actores o grafos a `16KB`.

---

## Autoauditoría de 60 segundos y matriz de decisión

```bash
# 1. Comprueba sin conexión la huella de arranque en frío en Capa 1 de Unreal Engine y tu pila
uvx hardfence mcp-audit

# 2. Inspecciona transcripciones de 7 días para separar colapsos de caché del volcado de Blueprints
uvx hardfence autopsy --days 7
```

| Escenario de Unreal Engine MCP | Configuración recomendada |
| :--- | :--- |
| Flujo UE5 exclusivo en Claude Code sin proxy local | **Anthropic `defer_loading: true`** (recuerda acotar las banderas de `read_blueprint_content`) |
| `stdio` local multicliente (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` tok/turno + límite `16KB` + `token-autopsy`) o **`mcp-compressor`** |
| Inspecciones extensas de grafos Blueprint y listas de actores en UE5 sin truncamiento | **Plegador de Capa 1 (`mcp-diet` / `mcp-compressor`) + `Terse`** |
| Pasarela compartida de equipo con HTTP/SSE remoto o MCP comunitarios no confiables | **`Atlassian mcp-compressor`** (HTTP/OAuth) o **`mcpproxy-go`** (cuarentena TPA) |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué solo tres herramientas de Blueprint representan el 37,7 % de los tokens sin procesar de `unreal-engine-mcp`?
`set_blueprint_variable_properties` (`1.888` sin procesar), `add_node` (`1.277` sin procesar) y `set_node_property` (`1.209` sin procesar) incrustan listas de verificación QA de varios miles de chars (`✅ PASS`, `⚠️ NOT returned`), catálogos `K2Node` y ejemplos de código directamente dentro de sus descripciones: un total de `4.374` de los `11.588` tokens sin procesar.

### 2. ¿Por qué `read_blueprint_content` dispara el contexto a mitad de sesión incluso si la Capa 1 está plegada?
Porque `include_event_graph`, `include_functions`, `include_variables`, `include_components` e `include_interfaces` vienen activados por defecto en `true` (y `analyze_blueprint_graph` también activa por defecto todas las banderas de traza en `true`). Desactiva siempre las banderas innecesarias o combínalo con **Terse** o con la barrera de truncamiento de `16KB` de `hardfence`.

### 3. ¿Es Unreal Engine MCP más ligero que Unity MCP y Blender MCP?
En tokens de esquema sin procesar en Capa 1, `unreal-engine` (**11.588** tokens, 43 herramientas) se sitúa entre [`blender`](../tools/blender.md) (**5.551** tokens, 26 herramientas) y [`unity`](../tools/unity.md) (**32.856** tokens, 50 herramientas). Tras plegar con `hardfence mcp-diet`, los tres colapsan al mismo valor de **387 tokens/turno**.

### 4. ¿Exige `hardfence` tener Unreal Editor abierto durante `uvx hardfence mcp-audit`?
Si tu servidor MCP envuelve un script Python independiente (`unreal_mcp_server_advanced.py`) que registra las herramientas antes de conectarse al socket del plugin C++ de Unreal, `mcp-audit` lee `tools/list` de inmediato. Si tu servidor retrasa el registro hasta que responde el socket del editor, mantén Unreal Editor abierto durante la auditoría.

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de MCP de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de Unity MCP](../tools/unity.md)
- [Benchmark de tokens de Blender MCP](../tools/blender.md)
- [Benchmark de tokens de After Effects MCP](../tools/after-effects.md)
- [Índice de benchmarks en español](../index.md)
