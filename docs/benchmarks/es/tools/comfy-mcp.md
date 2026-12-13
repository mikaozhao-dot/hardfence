[English](../../en/tools/comfy-mcp.md) | [简体中文](../../zh-CN/tools/comfy-mcp.md) | [Benchmark de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens de ComfyUI MCP (`comfy-mcp`): 39 herramientas, ≈ 19.341 tokens/turno y el fallo por tope de salida de 109 KB

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Envolver `comfy-cli` detrás de un servidor MCP convierte los pipelines de nodos de ComfyUI en una fábrica de imágenes y vídeo controlable por agentes: búsqueda de plantillas, inspección de cableado de nodos `object_info`, mutación de ranuras de flujo de trabajo, validación de grafos y sondeo de trabajos `prompt_id` desde Claude Code o Cursor. Sin embargo, activar **`comfy-mcp` añade 39 herramientas ≈ 19.341 tokens de entrada/turno** (`496` tokens por herramienta de media) encima de tu pila MCP actual.

Cuando `comfy-mcp` se monta junto a la línea base de **5 servidores residentes en estación** (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **`193` herramientas / `99.331` tok/turno**), la pila de 6 servidores alcanza **`232` herramientas y supera los `118.000` tokens (`118.672` tok/turno)** antes de que el agente genere un solo fotograma. Más revelador aún, el propio esquema de `comfy-mcp` confiesa por qué importan los topes en Capa 2: su herramienta `discover` bloqueaba antes a los clientes porque su respuesta por defecto devolvía `~63 KB` (`~109 KB` formateado), superando de lleno `MAX_MCP_OUTPUT_TOKENS`.

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación se evalúan de forma imparcial con sus ventajas reales, compromisos y enlaces a repositorios; las propias limitaciones de `hardfence` (transporte exclusivamente `stdio`, sin Web UI ni proxy HTTP/OAuth, requisito de Python `>=3.11` y truncamiento estricto de respuestas a `16KB` en lugar de re-codificación JSON sin pérdida) se declaran explícitamente, y todas las mediciones locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

---

## Procedencia de la medición y nota de telemetría dual

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** Sonda local `stdio` (`mcp_probe.probe_server`) vía `comfy_mcp.server:main` (`comfy_mcp` v0.10.0), puntuada de forma determinista mediante el estimador de tokens de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Etiquetas de diagnóstico de inflado:** `Verbose prose`, `Deep schemas`, `Metadata noise`

| Métrica | Valor medido | Notas |
| :--- | :---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **39** | Envuelve plantillas `comfy-cli`, `object_info`, ranuras de flujo, trabajos y salidas |
| **Tokens iniciales (titular canónico bloqueado)** | **≈ 19.341 tok/turno** | Línea base R2 de estación (`496` tok/herramienta media; eleva la pila de 6 servidores >`118.000`) |
| **Esquema minificado estático (`minified_tokens`, vía `minify_tool_schema()`)** | **3.909 tok/turno** (desde **19.341** canónicos / **17.510** en vivo) | Desde instantánea viva `comfy_mcp` v0.10.0 (`-77,7 %` frente a `17.510` brutos) |
| **Plegado con `hardfence mcp-diet` (`folded_tokens`)** | **387 tok/turno** | Micronúcleo fijo `mcp_discover` + `mcp_invoke` (**`-98,0 %`** frente a `19.341`) |

*Nota de telemetría y metodología:* En la suite de referencia bloqueada de estación, `comfy-mcp` aporta **`39` herramientas ≈ `19.341` tok/turno** (`496` de media, `-98,0 %` al plegarse a `387`, llevando la pila de 5 servidores de `99.331` tokens a `118.672` / `>118.000` tok/turno). Al re-sondear directamente el paquete wheel local `comfy_mcp` v0.10.0 se obtienen **`17.510` tokens brutos (`3.909` tokens minificados con `minify_tool_schema()`, referencia canónica `19.341`)** a través de exactamente las mismas `39` herramientas, y los cinco conteos `top_heavy_tools` siguientes provienen de esta instantánea viva v0.10.0.

---

## Análisis arquitectónico: envoltorio de `comfy-cli`, galerías de plantillas y sobreescritura de ranuras

`comfy-mcp` expone 39 herramientas sobre `comfy-cli` repartidas entre descubrimiento de flujos (`search_templates`, `get_template`, `fetch_template`, `discover`), inspección de nodos en vivo (`nodes`, `node_dependencies`, `workflow_deps`), parametrización JSON de frontend (`list_workflow_slots`, `set_workflow_slot`, `vary_workflow`, `validate_workflow`), ejecución/ciclo de vida (`run_workflow`, `run_template`, `job`, `free_memory`, `get_logs`) y gestión de modelos/activos (`search_models`, `download_model`, `fetch_outputs`).

A diferencia de `libtv` (cuyo inflado proviene sobre todo de `$defs` estructurales), `comfy-mcp` infla la Capa 1 mediante extensos docstrings con secciones `Args:`, `Gotchas:` y `Freshness:` combinados con parámetros multimodo y esquemas duales de sobreescritura (cadenas `"ADDR=VALUE"` frente a objetos `$defs` estructurados).

### Top 5 más pesadas en `comfy-mcp` (sonda en vivo `comfy_mcp` v0.10.0)

| Puesto | Herramienta | Tokens brutos | Minificados (`minify_tool_schema()`) | Rol y factores de inflado de esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **Docstring de `2.401` chars** que envuelve `comfy templates ls` (~558 filas de galería) con coincidencia en dos pasadas (frase y todas las palabras), filtrado `exclude_api` (separando plantillas de pago etiquetadas `API` de las locales gratuitas) y advertencias de frescura de caché de 24 horas. |
| 2 | `nodes` | **770** | **259** | Inspector multimodo del catálogo `object_info` (`search`, `get`, `list`, `upstream`, `downstream`, `path`, `types`, `categories`) con **13 parámetros** (`action`, `query`, `name`, `produces`, `accepts`, `category`, `pack`, `label`, `limit`, `from_type`, `to_type`, `max_depth`, `max_paths`). |
| 3 | `set_workflow_slot` | **719** | **213** | Parametriza ranuras de flujo en formato frontend (`comfy workflow set-slot`) admitiendo cadenas `"ADDR=VALUE"` (que aplican coerción `json.loads`) o **`$defs/SlotOverride`** estructurado (`address`, `value`) para preservar literales como `"true"` o `"123"`. |
| 4 | `vary_workflow` | **719** | **237** | Combina listas de valores de ranuras sobre un flujo frontend (`comfy workflow vary`) para emitir variantes JSON por lotes mediante **`$defs/SlotVariants`** estructurado (`address`, `values`) o `"ADDR=[...]"`. |
| 5 | `run_workflow` | **694** | **112** | **Docstring de `2.013` chars** sobre `comfy run --workflow`: gestiona espera síncrona `wait` frente a sondeo asíncrono por `prompt_id` (`job`), techo de espera del cliente de `110s`, puertas de gasto `confirm_spend` y depuración de fallos OOM mediante `get_logs`. |

---

## Desglose de costes en dos capas y fallos reales de ComfyUI

### Capa 1: Impuesto inicial de docstrings y caducidad de caché en generaciones pesadas

Con **≈ `19.341` tok/turno** (`17.510` en sonda viva v0.10.0), `comfy-mcp` consume casi el 10 % de una ventana de 200k antes incluso de elegir flujo. Peor aún, `run_workflow` documenta explícitamente un techo de espera de `110s` y sondeo asíncrono `job` para renders Wan/Flux/difusión de vídeo que superan habitualmente los **5 minutos**. Cuando una generación en ComfyUI tarda 6–10 minutos o dispara un OOM de VRAM que exige `restart_comfyui` + `free_memory`, la Prompt Cache de 5 minutos caduca en el servidor, obligando al siguiente turno de `job(action="status")` o `get_logs` a volver a pagar escritura completa de caché sobre `19.341` tokens (o `>118.000` tokens en la pila creativa de 6 servidores).

### Capa 2: Evidencia explícita de origen sobre catástrofes por límite de salida

`comfy-mcp` ofrece una de las pruebas mejor documentadas de todo el ecosistema MCP de por qué importan los topes de salida en Capa 2. El docstring de `discover` (`comfy_mcp` v0.10.0) declara literalmente:

> *"The default USED to return all 35 schema bodies — ~63 KB from the CLI and ~109 KB once pretty-printed, which exceeded a standard cap and made the tool uncallable at its own default. Measured on comfy-cli 1.15.0."*

Como los clientes MCP aplican `MAX_MCP_OUTPUT_TOKENS` (habitualmente `25.000` tokens) truncando el JSON a mitad de transmisión, las respuestas desbordadas llegan rotas. Tres riesgos adicionales de Capa 2 golpean a diario las sesiones de ComfyUI:

1. **Volcados sin paginar de catálogos y grafos de nodos:** Llamar a `search_templates` sobre ~558 filas de galería o `nodes(action="list")` en una estación cargada de paquetes de nodos personalizados (`object_info`) inunda el historial con kilobytes de definiciones.
2. **Vistas previas de imagen en base64 en línea:** Llamar a `fetch_outputs(inline_images=True)` inserta cargas de imagen codificadas en base64 (acotadas solo por `_INLINE_IMAGE_MAX_BYTES`) directamente en el historial en lugar de usar `url_only=True` o rutas en disco vía `out_dir`.
3. **Puntos ciegos de validación que provocan bucles de reintento:** `validate_workflow` advierte explícitamente de cuatro puntos ciegos: `(1)` entradas obligatorias faltantes, `(2)` subentradas `COMFY_DYNAMICCOMBO_V3`, `(3)` JSONs exportados desde interfaz legacy que pasan con cero nodos revisados (`valid: true` salvo que captures avisos `non_node_key`) y `(4)` cero estimación de asignación VRAM/OOM. Además, la abreviatura de cadena `"6.text=true"` en `set_workflow_slot` convierte en silencio cadenas vía `json.loads` salvo que se use `$defs/SlotOverride`, disparando bucles de reintento cargando JSONs voluminosos.

`hardfence mcp-diet` pliega las 39 herramientas de `19.341` tok/turno a **`387` tok/turno (`-98,0 %`)**, carga intactos los esquemas de `set_workflow_slot` o `validate_workflow` solo bajo demanda (conservando las advertencias `Gotchas:`, a diferencia del truncamiento estático ciego) y aplica un carril determinista de `16KB` (`16.384 B`) con pistas de paginación si una consulta sin paginar intenta volcar `object_info`.

---

## Comparativa de 6 soluciones de reducción de tokens MCP

| Solución | Objetivo principal | Transportes y entorno | Impacto medido / reportado | Fortalezas clave | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`tools/list`) | Managed API / `mcp_toolset` (0 proxies locales) | **~85 %** de reducción inicial ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Cero procesos proxy locales; preserva límites de caché en servidor | Acoplado a Anthropic API y Claude Code (sin soporte en Cursor, Codex CLI ni Antigravity); sin truncamiento/compresión en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Capa 1 + Capa 2 opcional (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** de reducción inicial; `--shrinkfit` recorta `>20.000` chars | Soporta HTTP/SSE/OAuth remoto (útil para instancias ComfyUI en GPU remota); `--shrinkfit` recuperable | Requiere binarios nativos compilados Rust/PyO3/napi-rs; sin autopsia de facturación ni diagnóstico de colapso de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad | `stdio`, `streamable-http`, `sse` (Demonio Go + Web UI) | Alta reducción inicial vía BM25; supera tope de 40 en Cursor | Cuarentena TPA y escaneo SARIF (útil si descripciones de custom nodes de terceros inyectan prompts) | Demonio + Web UI + aprobaciones de cuarentena añaden peso en estación individual; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1 (Aislamiento por Workspace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BD) | Depende de la granularidad manual de workspaces | Web GUI limpia que separa workspaces AIGC/ComfyUI de Coding | Pila pesada Docker/Node.js + BD; no pliega las 39 herramientas dentro de un workspace ComfyUI activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Capa 2** (`tools/call`) | Solo `stdio` (Python `terse-mcp`) | **59,1 %** en cargas GitHub API; **40 %–80 %+** en JSON verboso; **22,6 %** en coste de resultados MCP | Serialización sin pérdida `__terse_dict__` + `__terse_table__` que encoge arreglos JSON repetitivos de `search_templates` / `nodes` | **No** pliega esquemas iniciales `tools/list` (`19.341` tok/turno siguen intactos salvo que se apile bajo un plegador de Capa 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Capa 1 + tope `16KB` + Auditoría | Solo `stdio` (Python puro `>=3.11` stdlib, 0 deps) | **98,0 %** en `comfy-mcp` (`39` herramientas, `19.341 → 387`); **99,6 %** en pila de 5 servidores (`99.331 → 387`) | 0 deps externas y AST auditado con 0 importaciones de red; plegado BM25 `<0,2ms` + tope `16KB` + `token-autopsy` | **Solo `stdio`** (sin Web UI, Streamable HTTP ni OAuth); requiere Python `>=3.11`; truncamiento estricto a `16KB` en lugar de re-codificación sin pérdida Terse |

---

## Autoauditoría en 60 segundos y guía de decisión por escenario

### Mide tu huella de ComfyUI MCP sin conexión

```bash
# 1. Medir el gasto de arranque en frío tools/list en comfy-mcp y servidores locales
uvx hardfence mcp-audit

# 2. Revisar sesiones históricas en busca de colapsos TTL de 5 min durante renders frente a volcados JSON
uvx hardfence autopsy --days 7

# 3. Plegar servidores locales stdio en .mcp.json a 387 tok/turno
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guía de decisión

- **ComfyUI ejecutándose en GPU cloud remota sobre Streamable HTTP / SSE / OAuth:** Usa **Atlassian Labs `mcp-compressor`** (con `--shrinkfit` activado) o **`mcpproxy-go`**.
- **Flujo puro en Claude Code / Anthropic API:** Activa `defer_loading: true` en `comfy-mcp`.
- **Exploración intensiva de JSON en `nodes` / `search_templates` sin perder campos:** Apila **`Terse`** debajo de un proxy plegador de Capa 1, y pasa siempre `url_only=True` u `out_dir` a `fetch_outputs` en lugar de `inline_images=True`.
- **Estación local (`comfy-mcp` + DaVinci Resolve + LibTV) en Cursor / Claude Code / Codex:** Usa **`hardfence` (`mcp-diet` + `token-autopsy`)** para mantener toda la pila multiservidor fijada en `387` tokens/turno.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué los benchmarks muestran `comfy-mcp` con 39 herramientas ≈ 19.341 tok/turno mientras una sonda reciente v0.10.0 marca 17.510 tokens?
La cifra de `19.341` tok/turno es la línea base R2 bloqueada de estación (`496` de media, `-98,0 %` al plegarse a `387`, llevando la pila de 6 servidores por encima de `118.000` tok/turno). Re-sondear directamente el wheel local `comfy_mcp` v0.10.0 arroja `17.510` tokens brutos (`3.909` minificados mediante `minify_tool_schema()`) sobre las mismas `39` herramientas debido a ligeras actualizaciones de esquema/docstrings entre versiones, manteniéndose `19.341` como referencia canónica.

### 2. ¿Por qué no debería usar minificación estática ciega en `comfy-mcp`?
Herramientas como `validate_workflow` (docstring de `1.259` chars) y `set_workflow_slot` documentan casos límite críticos en prosa, como los 4 puntos ciegos de validación, el timeout de `110s` y la coerción `json.loads` salvo que se use `$defs/SlotOverride`. `mcp-diet` mantiene los tokens iniciales en `387` y entrega la prosa completa `Gotchas:` únicamente cuando el agente descubre esas herramientas.

### 3. ¿Por qué superó los límites de salida en el pasado la propia herramienta `discover` de `comfy-mcp`?
Tal como documenta `comfy_mcp` v0.10.0, devolver por defecto los 35 cuerpos de esquema de la CLI producía `~63 KB` en bruto (`~109 KB` formateado), superando topes del cliente como `MAX_MCP_OUTPUT_TOKENS` (`25.000`) y provocando truncamientos a mitad de JSON. El carril de `16KB` de `hardfence` protege frente a volcados similares sin paginar en `nodes` o `search_templates`.

### 4. ¿Cómo puedo reducir aún más el consumo de tokens en bucles `run_workflow` + `fetch_outputs`?
Fija siempre `exclude_api=True` al buscar plantillas locales gratuitas, usa objetos `$defs/SlotOverride` en lugar de asignaciones en cadena, llama a `fetch_outputs` con `out_dir` o `url_only=True` (evitando el inflado base64 de `inline_images=True`) y pliega los esquemas iniciales a `387` tokens para que los renders de difusión de >5 minutos nunca disparen una penalización por fallo de caché de `19.341+` tokens.

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Benchmark de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumen de categoría:** [Benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks hermanos de AIGC y 3D:** [LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Índice de idioma:** [Índice de benchmarks en español](../index.md)
