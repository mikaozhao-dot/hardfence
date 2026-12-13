# Benchmark de consumo de tokens de Blender MCP (`blender-mcp`): 26 herramientas oficiales, inflado de documentación RST y plegado del 93,0 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/blender.md) | [简体中文](../../zh-CN/tools/blender.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

> **Divulgación:** Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Todas las alternativas comparadas a continuación se evalúan con imparcialidad indicando sus fortalezas reales, compromisos y enlaces a repositorios; las propias limitaciones de `hardfence` (`stdio` exclusivamente, requisito de Python `3.11+`, sin Web UI ni proxy HTTP remoto y truncamiento estricto a `16KB` en lugar de re-codificación JSON sin pérdida) se declaran explícitamente, y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

Cuando los ingenieros creativos escuchan "Blender MCP", muchos piensan en plugins comunitarios de marketplace para texturas de Polyhaven o modelos de Sketchfab. Sondear la **extensión oficial `blender-mcp` de Blender Lab** (`ant.dir.gh.blender.blender-mcp`) revela una **arquitectura de 26 herramientas** completamente distinta y orientada a ingeniería que consume **5.551 tokens brutos por turno** (**214 tokens/herramienta**).

Sorprendentemente, el mayor devorador inicial de tokens en Blender no son los parámetros de geometría 3D en absoluto: el **31,8 % (`1.767` tokens)** procede únicamente de **tres herramientas integradas de documentación RST** (`get_python_api_docs`, `search_manual_docs`, `search_api_docs`), agravado por ruido de metadatos Pydantic (`title`/`outputSchema`/`annotations`) y pares duales interactivo frente a CLI. Plegar esas 26 herramientas mediante `hardfence mcp-diet` reduce la carga del turno 1 a **387 tokens/turno (-93,0 %)**.

---

## Procedencia de la medición y métricas principales

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** (`local_measured`) | Sonda `stdio` `tools/list` en vivo mediante `mcp_probe.probe_server` |
| **Referencia de evidencia** | Extensión Claude Desktop `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), ext `v1.0.1` / pkg `v1.0.0`, `GPL-3.0-or-later`) | Fórmula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Herramientas expuestas** | **26** | `bpy` interactivo + CLI `--background`, docs RST, diagnóstico `.blend`, escena/visor |
| **Coste bruto de esquema (Capa 1)** | **5.551 tokens / turno** | `1.767` tokens (`31,8 %`) solo desde 3 herramientas de documentación RST |
| **Promedio de tokens / herramienta** | **214 tokens** | Sesgado por `get_python_api_docs` (806) y metadatos FastMCP |
| **Coste de esquema minificado (`minify_tool_schema()`)** | **1.982 tokens / turno** (`-64,3 %`) | Elimina `title`, `outputSchema`, `annotations` y prosa extensa RST |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tokens / turno** (`-93,0 %`) | Micronúcleo fijo `mcp_discover` + `mcp_invoke` |
| **Etiquetas de inflado diagnosticadas** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `56` campos `title`; `24/26` `outputSchema`; `26/26` `annotations`; enum `area_ui_type` de 22 valores |

> **Nota de alcance del ecosistema:** Este benchmark mide la **extensión oficial `blender-mcp` de Blender Lab** (`https://projects.blender.org/lab/blender_mcp`), cuyas 26 herramientas verificadas contienen **cero** integraciones de Polyhaven, Sketchfab, Hyper3D Rodin o Hunyuan3D. El fork comunitario independiente `ahujasid/blender-mcp` expone herramientas de marketplace sobre una superficie de esquema distinta y no se mezcla con esta medición oficial de 26 herramientas.

---

## Desglose arquitectónico: 26 herramientas, pares duales CLI e inflado de metadatos

El `blender-mcp` de Blender Lab organiza 26 herramientas en seis grupos:

1. **Ejecución Python (2):** `execute_blender_code` (addon interactivo `bpy` en Blender vivo con diccionario `result`) y `execute_blender_code_for_cli` (`blender --background <blend_file>`).
2. **Documentación RST integrada (3):** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Diagnóstico de archivos `.blend` — Pares duales interactivo + `*_for_cli` (10):** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 espejos `*_for_cli`.
4. **Inspección del grafo de escena (2):** `get_objects_summary`, `get_object_detail_summary`.
5. **Capturas de visor, diseño y renders (5):** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **Navegación del espacio de trabajo (4):** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### Las 5 herramientas más pesadas en `blender-mcp` de Blender Lab

| Puesto | Herramienta | Bruto | Minificado | Caída | Por qué se infla |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90,1 % | Docstring de `2.459` chars que cubre descubrimiento `*` / `X.*` y 6 variantes `kind` de respuesta (`exact` corte 32 KB, `namespace`, `definition`, `partial`, `suggestions`, `missing`) + `outputSchema` y `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76,5 % | Docstring de `1.065` chars sobre tokenización por espacios, filtrado de palabras vacías, `context` y ampliación `index` sobre RSTs del manual integrados + `outputSchema` y `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76,3 % | Docstring de `1.074` chars paralelo a `search_manual_docs` sobre RSTs de la API Python + `outputSchema` y `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33,9 % | **Enum `area_ui_type` de 22 elementos** (de `VIEW_3D` a `PREFERENCES`) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71,0 % | Docstring de `345` chars para `bpy`, diccionario `result` y rechazo en background + `outputSchema` + `annotations` (`destructiveHint: true`) |

En conjunto, tres factores estructurales explican la caída de `5.551 → 1.982` (`-64,3 %`) al minificar: guías de búsqueda RST (`1.767` tokens = `31,8 %`), metadatos FastMCP (`56` claves `title`, `24/26` `outputSchema`, `26/26` `annotations`) y seis pares duales interactivo/`*_for_cli`.

---

## Análisis de costes en dos capas: apilamiento multiservidor y volcados de escena/imagen

### Capa 1: Presión de contexto multiservidor y colapsos de caché durante renders
Combinar Blender (`5.551`) con [`comfy-mcp`](../tools/comfy-mcp.md) (`39` herramientas ≈ `19.341` tok/turno línea base bloqueada; `17.510` en vivo v0.10.0) ya supera los `24.800` tokens/turno; junto a nuestra línea base de 5 servidores de estación (**193 herramientas = 99.331 → 387 tok/turno, `-99,6 %`**: `davinci-resolve` 37/39.780; `libtv` 70/38.413; `chrome-devtools` 33/9.165; `editroom` 44/8.502; `gbrain` 9/3.471), los esquemas iniciales rebasan los `104.000` tokens. Los renders de visor en Cycles/EEVEE (`render_viewport_to_path`) y ejecuciones `.blend` en segundo plano superan habitualmente el **TTL de 5 minutos de Prompt Cache**, disparando recargas completas de escritura en caché.

### Capa 2: Bola de nieve `tools/call` en `blender-mcp`
- **`get_objects_summary` y `get_object_detail_summary`:** Las escenas grandes vuelcan árboles completos de colecciones, transformaciones, modificadores, restricciones y referencias a materiales/bloques de datos.
- **`get_screenshot_of_area_as_image` y `get_screenshot_of_window_as_image`:** Ambas fijan por defecto `size_limit_in_bytes=0`, inyectando cargas completas PNG en base64 al historial. Conviene preferir `render_thumbnail_to_path` o `get_screenshot_of_window_as_json` entre iteraciones de lookdev.
- **`get_python_api_docs` y `search_*_docs`:** Devuelven hasta **32 KB** de texto RST + `examples` (`{path, content}`), o `max_results=20` ampliado mediante `index`.
- **`execute_blender_code`:** Los diccionarios `result` sin acotar procedentes de consultas `bpy` se repiten en cada turno posterior.

---

## Comparativa imparcial: 6 soluciones de reducción de tokens MCP

| Solución | Capa y transporte | Ahorro verificado / reportado | Fortalezas | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`managed-api`, `mcp_toolset`) | **~85 %** de reducción inicial (Anthropic Engineering) | Cero proxies locales; preserva límites de caché; mejora precisión de selección | Acoplado a Anthropic API y Claude Code (no Cursor/Codex/Antigravity); transmite carga completa para indexación; sin tope en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Capa 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** inicial; `--shrinkfit` opcional (>20k chars) | Núcleo Rust (`Apache-2.0`) + bindings Python/TS; soporta HTTP/SSE/OAuth; `--shrinkfit` recuperable | Requiere binarios compilados Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión ni diagnóstico de colapso de caché |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad (`stdio`, `streamable-http`, `sse`) | Alta reducción top-K BM25 (supera topes 40/128) | Binario Go + Web UI; cuarentena Tool Poisoning Attack (TPA) y escaneo SARIF | Ciclo de vida del demonio y aprobaciones de cuarentena añaden sobrecarga para scripting en solitario en Blender; sin compresión JSON sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Aislamiento Capa 1 (`stdio`, `streamable-http`, `sse`) | Depende de la granularidad de workspaces | Web GUI Docker/Node.js con Workspaces aislados e interruptores por herramienta | Requiere Docker + BD; sin plegado BM25 automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Capa 2 (`stdio`, Python) | **59,1 %** en GitHub; **40 %–80 %+** JSON; **22,6 %** coste de resultados MCP | Serialización estructural sin pérdida (`__terse_dict__`, `__terse_table__`); se apila bajo plegadores de Capa 1 | **Sin plegado `tools/list` en Capa 1**; sobrecarga inicial de cebador; requiere plegador de Capa 1 para ahorrar en el turno 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Capa 1 + Tope `16KB` + Auditoría (`stdio`, Python `>=3.11`) | **93,0 %** Blender (`5.551 → 387`); **99,6 %** 5 servidores (`99.331 → 387`) | Python stdlib puro (0 deps, AST cero red); plegado BM25 `<0,2ms`; tope `16KB` frena volcados de 32 KB RST/escena; forense sin conexión | **Solo `stdio`** (sin Web GUI, HTTP ni OAuth); Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de compactación sin pérdida Terse |

---

## Matriz de decisión por escenario y auditoría CLI en 60 segundos

| Escenario | Mejor elección | Justificación |
| :--- | :--- | :--- |
| **Solo Claude Desktop / Claude Code** | **Anthropic Tool Search (`defer_loading`)** | Ahorro inicial nativo de ~85 % sin proxies locales |
| **Multicliente 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Recorta `blender-mcp` `5.551 → 387` (`-93,0 %`), empareja con `comfy-mcp` (`39` herramientas, `19.341 → 387`), limita volcados gigantes RST/escena a `16KB` |
| **Blender híbrido + APIs remotas HTTP/OAuth** | **Atlassian Labs `mcp-compressor`** | Soporta Streamable HTTP, SSE, OAuth y `--shrinkfit` |
| **MCPs comunitarios 3D/motores no confiables** | **`mcpproxy-go`** | Carga diferida BM25 más cuarentena TPA y comprobaciones SARIF |
| **Inspeccionar JSON grande de `get_objects_summary` sin pérdida** | **Plegador de Capa 1 + `Terse`** | Pliega esquemas mientras comprime JSON de colecciones/objetos en 40–80 %+ |

Ejecuta estos tres comandos sin conexión (cero llamadas de red) para auditar tu pila de Blender y activar el plegado:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué no midió este benchmark herramientas de Polyhaven, Sketchfab o Hyper3D Rodin en Blender MCP?
Porque la extensión oficial sondeada localmente **Blender Lab `blender-mcp`** (`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`) expone **26 herramientas** para ejecución `bpy`, documentación RST integrada, diagnóstico `.blend`, resúmenes de escena, capturas/renders y saltos de espacio de trabajo, con **cero** herramientas de marketplace. Esas integraciones pertenecen al fork comunitario independiente `ahujasid/blender-mcp`.

### 2. ¿Por qué tres herramientas de documentación consumen el 31,8 % de los tokens iniciales de Blender MCP?
`get_python_api_docs` (`806`), `search_manual_docs` (`481`) y `search_api_docs` (`480`) incrustan guías de sintaxis de búsqueda, listas de palabras vacías y seis variantes de esquema de respuesta (`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) dentro de los docstrings junto con `outputSchema` y `annotations` (`1.767 / 5.551 = 31,8 %`).

### 3. ¿Por qué `blender-mcp` tiene duplicados `*_for_cli` para seis herramientas?
Las herramientas interactivas (`execute_blender_code` y cinco `get_blendfile_summary_*`) se comunican con un addon de Blender en ejecución, mientras que los espejos `*_for_cli` reciben `blend_file` y ejecutan `blender --background`. Duplicarlos eleva el catálogo a 26 herramientas y repite los metadatos Pydantic en cada pareja.

### 4. ¿Qué llamadas de Blender MCP provocan el mayor inflado de tokens en tiempo de ejecución (Capa 2)?
`get_objects_summary` (árbol de colecciones), `get_object_detail_summary` (modificadores/restricciones/materiales), `get_python_api_docs` (hasta `32 KB` RST + ejemplos), `search_*_docs` (`max_results=20`, ampliación `index`) y `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` con `size_limit_in_bytes=0`.

### 5. ¿Puede `hardfence mcp-diet` preservar el enum `area_ui_type` de 22 valores de Blender?
Sí. En reposo, `mcp-diet` pliega las 26 herramientas de `5.551` a `387` tokens/turno (`-93,0 %`). Al consultar `mcp_discover("screenshot area")`, devuelve `get_screenshot_of_area_as_image` con los 22 valores del enum `area_ui_type` (de `VIEW_3D` a `PREFERENCES`) bajo demanda.

---

## Benchmarks relacionados
- [Benchmark maestro de consumo de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumen de benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md)
- [Benchmark de tokens de Unity MCP](../tools/unity.md)
- [Benchmark de tokens de Unreal Engine MCP](../tools/unreal-engine.md)
- [Índice completo de benchmarks](../index.md)
