**Idiomas:** [English](../../en/tools/unity.md) | [简体中文](../../zh-CN/tools/unity.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de tokens de Unity MCP (`CoplayDev/unity-mcp`): 50 megaherramientas, 446 envoltorios `anyOf` y trampas de escena en Capa 2

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Las seis soluciones de reducción de tokens analizadas a continuación se evalúan de forma imparcial con sus ventajas y limitaciones reales (incluidos los límites de `hardfence`: actualmente solo `stdio`, requisito de Python `>=3.11`, sin Web UI ni proxy remoto HTTP/OAuth, y truncamiento estricto a `16KB`), y cada cifra de este benchmark puede auditarse sin conexión mediante `uvx hardfence mcp-audit`.

Conectar un agente de programación con IA al editor de Unity mediante MCP permite que Claude Code, Cursor, Codex CLI o Antigravity inspeccionen escenas, ajusten volúmenes URP/HDRP, configuren matrices de física, ensamblen diseños de UI Toolkit y enlacen activos con Blender. Sin embargo, los equipos que integran [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) descubren enseguida un fenómeno contraintuitivo: su esquema resiste la minificación ingenua. Sus **50 megaherramientas despachadas por `action`** consumen **32.856 tokens sin procesar por turno** (**657 tokens de media por herramienta**), y la minificación que preserva el contrato aún deja **22.309 tokens (`67,9 %`)** fijos en contexto. Comprender por qué exige analizar cómo Pydantic/FastMCP serializa los parámetros opcionales y cómo `batch_execute`, las URI `mcpforunity://` y las capturas en tiempo de ejecución multiplican el gasto de sesión.

---

## Alcance de medición y fuente de datos

| Campo | Valor verificado |
| :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** (`public_repo_extracted`) |
| **Referencia de evidencia** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) (rama `beta`, commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`, `Server/src/services/tools/*.py`) |
| **Herramientas expuestas** | **50 herramientas** |
| **Tokens de esquema sin procesar / turno** | **32.856 tokens** (**657 tokens de media por herramienta**) |
| **Tokens de esquema minificado** | **22.309 tokens** (`67,9 %` del original; `-32,1 %`) |
| **Plegado (`hardfence mcp-diet`)** | **387 tokens/turno** (**`-98,8 %`** frente al esquema sin procesar) |
| **Etiquetas de diagnóstico** | `Verbose prose`, `Deep schemas`, `Redundant enums` |
| **Fórmula de estimación de tokens** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`schema_minifier.py` de `hardfence`) |

> **Límite de procedencia:** A diferencia de las pruebas directas por `stdio` sobre aplicaciones de escritorio instaladas, las métricas de `unity` corresponden a **Extracción de esquema de repositorio público** calculada de forma determinista directamente sobre el commit fijado en la rama `beta` de `CoplayDev/unity-mcp` (`Server/src/services/tools/*.py`) mediante el estimador determinista de `hardfence`.

En estaciones de trabajo creativas con múltiples servidores, Unity rara vez se ejecuta en solitario. En nuestra línea base residente de 5 servidores (`davinci-resolve`: 37 herramientas / `39.780` tok; `libtv`: 70 herramientas / `38.413` tok; `chrome-devtools`: 33 herramientas / `9.165` tok; `editroom`: 44 herramientas / `8.502` tok; `gbrain`: 9 herramientas / `3.471` tok), **193 herramientas residentes ya consumen 99.331 tokens/turno** antes de añadir `comfy-mcp` (`39` herramientas ≈ `19.341` tokens/turno; `17.510` en telemetría viva v0.10.0) o los `32.856` tokens de Unity. Al plegar el catálogo con BM25 bajo demanda, el `tools/list` inicial colapsa a **387 tokens/turno** (`-99,6 %` en la pila de 5 servidores; `-98,8 %` para Unity).

---

## Anatomía de Capa 1: por qué 50 megaherramientas siguen consumiendo 32.856 tokens (y resisten la minificación)

A primera vista, `CoplayDev/unity-mcp` evita la dispersión de más de 200 herramientas agrupando operaciones detrás de una enumeración `action` dentro de 50 megaherramientas por dominio (`manage_physics`, `manage_ui`, `manage_graphics`, `manage_camera`, `manage_gameobject`, `manage_prefabs`, `manage_probuilder`, `manage_sprite`, `blender_bridge`). No obstante, inspeccionar los esquemas extraídos revela por qué consolidar en 50 megaherramientas simplemente traslada la inflamación desde el **recuento de herramientas** hacia la **densidad de uniones de parámetros**:

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | % retenido | Factor estructural de sobrecarga |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2.332** | **2.162** | `92,7 %` | 53 propiedades, **52 envoltorios `anyOf[..., null]`**, enum `action` de 21 elementos, descripción superior compacta de 501 chars |
| 2 | `manage_ui` | **2.081** | **1.246** | `59,9 %` | 30 propiedades, **29 envoltorios `anyOf`**, 14 enums `action`, docstring de UI Toolkit de 1.469 chars |
| 3 | `manage_graphics` | **1.928** | **1.549** | `80,3 %` | 42 propiedades, **41 envoltorios `anyOf`** cubriendo volúmenes URP/HDRP, skybox, horneado de luz y estadísticas |
| 4 | `manage_camera` | **1.721** | **903** | `52,5 %` | 19 propiedades, **18 envoltorios `anyOf`**, guía de Cinemachine y capturas multivista de 2.200 chars |
| 5 | `blender_bridge` | **1.592** | **880** | `55,3 %` | 20 propiedades, **19 envoltorios `anyOf`**, 10 enums `action`, flujo de socket con Blender de 2.145 chars |

Fijémonos en `manage_physics`: minificar la prosa apenas la reduce de `2.332` a `2.162` tokens, un escaso **7,3 %**. En todo el conjunto de 50 herramientas, `unity.json` contiene **446 envoltorios `anyOf`** (`52` en `manage_physics`, `41` en `manage_graphics`, `29` en `manage_ui`, `28` en `manage_gameobject`, `19` en `blender_bridge`, `18` en `manage_camera`). Como FastMCP/Pydantic serializa `Optional[T]` como `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}`, los minificadores que preservan el contrato conservan claves de propiedades, uniones, enumeraciones y pistas de profundidad 2, dejando **22.309 tokens (`67,9 %`)** fijados en cada turno. Solo el **plegado bajo demanda (`387` tokens, `-98,8 %`)** mantiene fuera del Turno 1 las megaherramientas que no se usan. Mientras tanto, `blender_bridge` (`1.592` sin procesar) se conecta por socket (`127.0.0.1:9876`) a BlenderMCP para exportar GLB/FBX y capturas comparativas, un flujo estrechamente ligado a nuestro [benchmark de Blender MCP](../tools/blender.md).

---

## Mecánica de costes de Capa 2: mitigaciones integradas frente a trampas restantes

`CoplayDev/unity-mcp` incluye tres mitigaciones inteligentes de Capa 2:
1. **`batch_execute` (`324` tokens sin procesar):** Empaqueta `commands[]` (`parallel`, `fail_fast`, `max_parallelism`) en una sola llamada MCP, reduciendo de 10x a 100x los viajes de ida y vuelta y la repetición del historial.
2. **`find_gameobjects` (`353` tokens sin procesar):** Devuelve identificadores paginados (`page_size` 50, `cursor`) en lugar de árboles completos de componentes.
3. **URI `mcpforunity://` y límites de profundidad:** Delega la inspección en `mcpforunity://editor/state`, `mcpforunity://path/Assets/...`, `mcpforunity://scene/gameobject/{id}`, `.../components` y `.../component/{name}`, mientras `manage_scene` expone `max_nodes`, `max_depth`, `max_children_per_node` y `page_size`.

Aun así, cuatro **trampas de respuesta en Capa 2** siguen disparando el consumo de sesión: capturas multivista de `manage_camera` (`include_image=true`, `batch='surround'` de 6 ángulos o cuadrículas `'orbit'`), `manage_ui` (`render_ui` con PNG en base64 / `get_visual_tree`), `manage_scene(action='get_hierarchy')` sin acotar y las instantáneas de memoria/contadores de `manage_profiler`.

---

## Comparativa imparcial: 6 soluciones de reducción de tokens MCP para Unity

Ninguna herramienta elimina por sí sola tanto el peso del esquema en el Turno 1 como la inflación de cargas útiles en Capa 2 en todos los clientes. Así se comparan seis soluciones reales y verificables:

| Solución | Capa principal | Soporte de clientes y transporte | Ahorro / Mecanismo | Compromisos honestos y requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`tools/list`) | Solo API de Anthropic y Claude Code | **~85 %** de reducción inicial mediante `defer_loading: true` con regex/BM25 en servidor | Atado al ecosistema Anthropic; no se traslada a Cursor/Codex/Antigravity; sin compresión de respuestas en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Capa 1 + límite opcional | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** inicial mediante `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Depende de binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia sin conexión de colapsos de caché en sesiones |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Capa 1 + Seguridad | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`) | Descubrimiento perezoso BM25 + cuarentena contra Tool Poisoning Attack (TPA) y SARIF | El daemon en Go + Web UI integrada + aprobaciones de cuarentena añaden carga operativa para un desarrollador en solitario; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Capa 1 (aislamiento de Workspace) | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`) | Aísla las herramientas de Unity en un Workspace dedicado mediante Web GUI | Requiere Docker/Node.js + base de datos; sin plegado por turno *dentro* de un Workspace activo; el repositorio señala retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Capa 2 (`tools/call`)** | Cualquier cliente `stdio` MCP (apilable) | **40 %–80 %+** de compresión JSON sin pérdida (`__terse_dict__` / `__terse_table__`; 59,1 % en GitHub API) | **No pliega esquemas de Capa 1**: los 32.856 tokens iniciales de Unity permanecen intactos salvo que se apile bajo un plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | Cualquier cliente `stdio` MCP | **`32.856 → 387` tok/turno (`-98,8 %`)** vía BM25 `<0.2ms` + límite `16KB` + autopsia sin conexión | **Solo `stdio`** (sin Web UI, sin HTTP remoto/OAuth); exige **Python >=3.11**; truncamiento duro a `16KB` en lugar de serialización sin pérdida estilo Terse |

### Conclusiones de arquitectura para equipos de Unity

- **`stdio` local en Cursor, Claude Code, Codex CLI o Antigravity:** Tanto `mcp-compressor` como `hardfence` (`mcp-diet`) colapsan los `32.856` tokens de Unity en un micronúcleo compacto de descubrimiento e invocación (`387` tokens/turno en `hardfence`, cero dependencias externas sobre Python `>=3.11`).
- **HTTP/SSE remoto, OAuth o cuarentena TPA:** Elige **Atlassian `mcp-compressor`** (Streamable HTTP + OAuth) o **`mcpproxy-go`** (daemon Go + cuarentena TPA).
- **Jerarquías profundas de escena o JSON de Profiler:** Apila **Terse** debajo de tu plegador de Capa 1 para lograr un `40 %–80 %+` de compresión sin pérdida, mientras que `hardfence` aplica un tope de truncamiento de `16KB` (`16.384 B`) con pistas de paginación.

---

## Autoauditoría de 60 segundos y matriz de decisión

```bash
# 1. Mide el coste de esquema en Turno 1 de Unity y todos los servidores stdio conectados
uvx hardfence mcp-audit

# 2. Comprueba si sesiones pasadas gastaron presupuesto por colapsos de caché o salidas gigantes
uvx hardfence autopsy --days 7
```

| Tu escenario de trabajo en Unity | Configuración recomendada |
| :--- | :--- |
| Desarrollador en solitario de Unity + Blender solo en Claude Code | **Anthropic `defer_loading: true`** (sin proxy) o **`hardfence mcp-diet`** si alternas con Cursor/Codex |
| Estudio multicliente (`Cursor` + `Claude Code` + `Antigravity`) en `stdio` local | **`hardfence`** (`387` tok/turno + barrera `16KB` + `token-autopsy`) o **`mcp-compressor`** |
| Unity local combinado con servidores HTTP/OAuth remotos de equipo | **`Atlassian mcp-compressor`** o **`mcpproxy-go`** (si conectas MCP comunitarios no auditados) |
| Sesiones intensivas de inspección JSON con `manage_scene` / `manage_profiler` | **Plegador de Capa 1 + `Terse`** (compresión sin pérdida en Capa 2) + `batch_execute` + URI `mcpforunity://` |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué consolidar en 50 herramientas en `CoplayDev/unity-mcp` no eliminó el peso de Capa 1?
Agrupar acciones en 50 megaherramientas mantuvo bajo el recuento de herramientas, pero empaquetó entre 19 y 53 argumentos opcionales por herramienta bajo **446 uniones `anyOf[..., null]`**. La minificación conserva **22.309 tokens (`67,9 %`)**, por lo que el plegado perezoso con BM25 (`387` tokens, `-98,8 %`) resulta mucho más eficaz que recortar descripciones.

### 2. ¿Plegar Unity MCP rompe `batch_execute` o las URI `mcpforunity://`?
No. Una vez que `mcp_discover` recupera `batch_execute` o `find_gameobjects`, `mcp_invoke` reenvía exactamente los mismos parámetros JSON y los recursos `mcpforunity://scene/gameobject/{id}` siguen accesibles sin cargar los 50 esquemas desde el inicio.

### 3. ¿Cuándo debo usar `Terse` frente a `hardfence` con Unity MCP?
Usa `hardfence mcp-diet` (o `mcp-compressor` / `defer_loading`) para reducir **32.856 tokens de Capa 1** a **387 tokens/turno**. Apila **Terse** cuando extraigas grandes árboles JSON de `manage_profiler` o `manage_scene` en los que la compresión sin pérdida supere el límite de truncamiento de `16KB` de `hardfence`.

### 4. ¿Cómo se compara Unity MCP con Unreal Engine MCP en peso de tokens?
`CoplayDev/unity-mcp` es casi **3 veces más pesado** al inicio que `flopperam/unreal-engine-mcp` (**32.856** tokens / 50 herramientas frente a **11.588** tokens / 43 herramientas) debido a las densas uniones `anyOf` de Unity. Consulta nuestro [benchmark de Unreal Engine MCP](../tools/unreal-engine.md).

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de MCP de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de Unreal Engine MCP](../tools/unreal-engine.md)
- [Benchmark de tokens de Blender MCP](../tools/blender.md)
- [Benchmark de tokens de Figma MCP](../tools/figma.md)
- [Índice de benchmarks en español](../index.md)
