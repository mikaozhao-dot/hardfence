[English](../../en/roundups/video-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens MCP para Vídeo y Creatividad (12 servidores): 686 herramientas, 233.353 tokens/turno y 6 herramientas de optimización comparadas

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar un agente de codificación por IA directamente a un editor no lineal (NLE), un compositor de motion graphics, un grafo de escena 3D o un generador de IA por nodos mediante Model Context Protocol (MCP) transforma los flujos de automatización creativa. En lugar de copiar y pegar manualmente fragmentos de ExtendScript o comandos en consola de Python, un agente en Claude Code, Cursor, Codex CLI o Antigravity puede inspeccionar líneas de tiempo, conformar clips, ajustar nodos de color en DaVinci Resolve, lanzar flujos en ComfyUI, manipular escenas en Blender/Unity/Unreal y exportar entregables dentro de un único bucle.

Luego revisas tu panel de consumo de API. En una estación de trabajo real de producción de vídeo en macOS con cinco servidores MCP residentes, cada sesión nueva consume **99.331 tokens de entrada en el turno 1**, antes incluso de escribir `"hola"`. Añade un puente local para ComfyUI (`comfy-mcp`, `39` herramientas ≈ `19.341` tokens/turno) y la línea base en frío sube a **118.672 tokens (>118.000 tokens/turno)**. Al ampliar el alcance a los **12 servidores MCP de Vídeo y Creatividad** auditados en nuestro [Benchmark maestro de 50 servidores](./50-mcp-token-benchmark.md), el catálogo combinado abarca **686 herramientas ascendentes** y **233.353 tokens brutos de esquema por turno** (**123.668 tokens** incluso tras la minificación JSON).

> **Divulgación:** Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas a continuación —Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP y Terse— se evalúan con imparcialidad, indicando sus puntos fuertes verificados, compromisos reales y enlaces oficiales a repositorios o documentación. Las limitaciones propias de `hardfence` —transporte exclusivamente `stdio`, ausencia de Web UI o proxy HTTP/OAuth remoto, requisito de Python `>=3.11` y truncamiento estricto a `16KB` (`16.384 B`)— se documentan con la misma transparencia, y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

---

## Metodología y Fuente de datos

Todas las métricas de tokens en este resumen se calculan de forma determinista con `estimate_tokens()` de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). De los 12 servidores MCP de Vídeo y Creatividad evaluados aquí:

- **9 servidores (`Medición local en estación` / `local_measured`)** se capturaron directamente mediante sondas locales `stdio` en vivo (`mcp_probe.probe_server`) o desde cachés locales de esquemas MCP de Antigravity (con rutas de usuario redactadas).
- **3 servidores (`Extracción de esquema de repositorio público` / `public_repo_extracted`)** —[`unity`](../tools/unity.md), [`unreal-engine`](../tools/unreal-engine.md) y [`jianying-capcut`](../tools/jianying-capcut.md)— se extrajeron directamente de commits fijados en repositorios públicos de GitHub.

---

## La línea base real en estación de trabajo: 5 servidores residentes (99.331 → 387 tokens/turno)

En producción real, una estación creativa rara vez monta únicamente un puente NLE. Trabaja de forma simultánea con un lienzo generativo de storyboard, un asistente de línea de tiempo, inspección en navegador para controles de publicación y una base de conocimiento persistente de proyecto:

| Servidor MCP | Fuente de datos | Rol en el flujo creativo | Herramientas | Tokens brutos / turno | Media / herram. | Minificados | Plegado (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Medición local en estación | Línea de tiempo NLE, página Color, Media Pool, Deliver | 37 | 39.780 | 1.075 | 3.411 | 387 (-99,0 %) |
| [`libtv`](../tools/libtv.md) | Medición local en estación | Lienzo generativo de vídeo/imagen y storyboards | 70 | 38.413 | 549 | 23.787 | 387 (-99,0 %) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Medición local en estación | Inspección en navegador y verificación de publicación | 33 | 9.165 | 278 | 6.073 | 387 (-95,8 %) |
| [`editroom`](../tools/editroom.md) | Medición local en estación | Ensamblado rápido, subtítulos y utilidades de audio | 44 | 8.502 | 193 | 6.792 | 387 (-95,4 %) |
| [`gbrain`](../tools/gbrain.md) | Medición local en estación | Base de conocimiento de proyecto y memoria de guiones | 9 | 3.471 | 386 | 3.095 | 387 (-88,9 %) |
| **Subtotal de 5 servidores residentes** | **Medición local en estación** | **Pila estándar de producción** | **193** | **99.331** | **515** | **43.158** | **387 (-99,6 %)** |
| *(Opcional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Medición local en estación | Ejecución local de flujos de nodos ComfyUI | +39 | ≈ +19.341 | 496 | +3.909 | Incluido en 387 |
| **Total ampliado de 6 servidores** | **Medición local en estación** | **Pila completa NLE local + generación por nodos** | **232** | **118.672 (>118k)** | **512** | **47.067** | **387 (-99,7 %)** |

*(Nota de telemetría sobre [`comfy-mcp`](../tools/comfy-mcp.md): la línea base canónica es `39` herramientas ≈ `19.341` tok/turno; una sonda `stdio` en vivo contra `comfy_mcp` v0.10.0 local arroja `39` herramientas = `17.510` tokens brutos.)*

---

## Benchmark completo de los 12 servidores MCP de Vídeo y Creatividad

Al extender la medición desde esa estación de 5 servidores hasta los **12 servidores MCP de Vídeo, NLE, 3D, Motores de Juego y Diseño** se alcanzan **686 herramientas** y **233.353 tokens brutos/turno**:

| Puesto | Servidor (`slug`) | Fuente de datos | Herramientas | Tokens brutos | Media / herram. | Minificados | Plegado | Reducción | Herramientas más pesadas (tok brutos) y matices |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | Medición local en estación | 37 | 39.780 | 1.075 | 3.411 | 387 | 99,0 % | `timeline` (6.142); `resolve_control` (3.342); `media_analysis` (3.036) |
| 2 | [`libtv`](../tools/libtv.md) | Medición local en estación | 70 | 38.413 | 549 | 23.787 | 387 | 99,0 % | `ask_followup_questions` (2.049); `export_video` (1.994); `update_node` (1.740) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | Medición local en estación | 283 | 38.042 | 134 | 29.280 | 387 | 99,0 % | `build_brand_spot_from_mogrt_and_assets` (1.272); `assemble_product_spot` (1.140). *`PREMIERE_MCP_TOOLSET=full` (283) frente al modo búsqueda por defecto de 5 herramientas (839 tok brutos).* |
| 4 | [`unity`](../tools/unity.md) | Extracción de esquema de repositorio público | 50 | 32.856 | 657 | 22.309 | 387 | 98,8 % | `manage_physics` (2.332); `manage_ui` (2.081); `manage_graphics` (1.928) |
| 5 | [`after-effects`](../tools/after-effects.md) | Medición local en estación | 57 | 22.250 | 390 | 16.355 | 387 | 98,3 % | `animate-to-audio` (1.634); `animate-from-data` (1.592); `populate-template` (1.355). *Medido `a-y-ibrahim/after-effects-mcp@1.13.0` (57 herramientas); `Dakkshin/after-effects-mcp` registra 13.* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | Medición local en estación | 39 | 19.341 | 496 | 3.909 | 387 | 98,0 % | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Canónico 19.341 tok; sonda local v0.10.0 17.510 tok.* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | Extracción de esquema de repositorio público | 43 | 11.588 | 269 | 6.193 | 387 | 96,7 % | `set_blueprint_variable_properties` (1.888); `add_node` (1.277); `set_node_property` (1.209) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | Medición local en estación | 15 | 9.171 | 611 | 6.762 | 387 | 95,8 % | `edit` (4.798); `inspect` (587); `gen` (386) |
| 9 | [`editroom`](../tools/editroom.md) | Medición local en estación | 44 | 8.502 | 193 | 6.792 | 387 | 95,4 % | `set_transform` (1.109); `set_effects` (727); `export` (520) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | Extracción de esquema de repositorio público | 20 | 6.718 | 336 | 2.347 | 387 | 94,2 % | `add_text_segment` (1.434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 11 | [`blender`](../tools/blender.md) | Medición local en estación | 26 | 5.551 | 214 | 1.982 | 387 | 93,0 % | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 12 | [`figma`](../tools/figma.md) | Medición local en estación | 2 | 1.141 | 570 | 541 | 387 | 66,1 % | `download_figma_images` (803); `get_figma_data` (338) |
| **—** | **Total (12 servidores)** | **9 Local / 3 Repo** | **686** | **233.353** | **340** | **123.668** | **387 / proxy** | **—** | **Solo los 3 primeros (`davinci-resolve`, `libtv`, `premiere-pro`) = 116.235 tok (49,8 %)** |

### Cuatro patrones arquitectónicos revelados por los datos creativos

1. **Megaherramientas monolíticas ocultas bajo conteos bajos:** [`final-cut-pro`](../tools/final-cut-pro.md) solo expone 15 herramientas, pero su única herramienta `edit` absorbe **4.798 tokens** (`52,3 %` de todo el presupuesto del servidor). De modo análogo, la herramienta `timeline` de [`davinci-resolve`](../tools/davinci-resolve.md) (`37` herramientas, `39.780` tok/turno) pesa **6.142 tokens** —la definición individual más pesada de los 50 servidores auditados—, impulsada por advertencias SMPTE prolijas y documentación anidada de subcomandos (que cae a `96` tokens tras `minify_tool_schema()`).
2. **Divergencia entre conjunto completo y fachada de búsqueda:** [`premiere-pro`](../tools/premiere-pro.md) (`hetpatel-11/Adobe_Premiere_Pro_MCP`) se dispara a **283 herramientas (`38.042` tokens)** en modo `PREMIERE_MCP_TOOLSET=full` —7× el límite de 40 herramientas de Cursor—, mientras que su fachada de búsqueda por defecto expone 5 metaherramientas (`839` tokens). [`after-effects`](../tools/after-effects.md) muestra una brecha paralela entre el paquete npm completo `after-effects-mcp@1.13.0` (`57` herramientas, `22.250` tokens) y el servidor más ligero de 13 herramientas `Dakkshin/after-effects-mcp`.
3. **Los puentes de motores replican inspectores del editor en JSON:** [`unity`](../tools/unity.md) (`32.856` tokens) y [`unreal-engine`](../tools/unreal-engine.md) (`11.588` tokens) exponen esquemas de físicas, interfaz, gráficos, cámaras y propiedades Blueprint que resisten la minificación (`unity` retiene `22.309` tokens incluso tras recortar la prosa).
4. **Incluso los puentes ligeros pertenecen a una pila multiplexada:** [`figma`](../tools/figma.md) (`2` herramientas, `1.141` tokens) y [`blender`](../tools/blender.md) (`26` herramientas, `5.551` tokens) parecen modestos por separado, pero al conectar Resolve + LibTV + EditRoom + Blender + Figma juntos, el gasto bruto en el turno 1 supera los `93.000+` tokens salvo que se plieguen detrás de un único micronúcleo de descubrimiento.

---

## Por qué se disparan las facturas MCP en Vídeo y Creatividad: Capa 1 frente a Capa 2

### Capa 1: Impuesto inicial de esquemas y acantilados de caché

Los clientes MCP estándar inyectan todo el arreglo `tools/list` en el prefijo del sistema. Muchos equipos dan por hecho que **Prompt Caching** neutraliza este coste, pero los flujos de vídeo y 3D invalidan continuamente las cachés:

- **Expiración de TTL de 5 minutos durante renders y previsualizaciones RAM:** Esperar 6 minutos un export ProRes en DaVinci Resolve, revisar osciloscopios de color o aguardar un muestreador de ComfyUI o un render Cycles de Blender caduca la caché de prompt, convirtiendo tu siguiente instrucción breve en otra escritura completa de **99.331 tokens** sin caché.
- **Subagentes en paralelo y reinicios del host:** Lanzar un subagente de revisión o reiniciar un puente NLE vuelve a cobrar tarifas de arranque en frío por cada esquema ascendente.
- **Dilución de atención y topes de cliente:** Montar `premiere-pro` (`283` herramientas) o `libtv` (`70` herramientas) rompe el techo de 40 herramientas de Cursor y diluye la selección de herramientas entre decenas de parámetros de animación o físicas sin usar.

### Capa 2: Bola de nieve en respuestas (`tools/call`)

En cuanto arranca la edición, la **Capa 2** multiplica la factura. Las líneas de tiempo de vídeo y los grafos 3D son arreglos profundamente anidados de objetos:
- Consultar la línea de tiempo devuelve cientos de estructuras de clips con rutas de origen, desplazamientos de fotograma, índices de pista y metadatos de transición.
- Inspeccionar una composición de After Effects vuelca árboles de capas, matrices de transformación, expresiones y arreglos de fotogramas clave.
- Listar jerarquías de escena de Unity/Unreal o grafos de nodos de ComfyUI añade decenas de kilobytes de claves JSON repetitivas que se **vuelven a enviar en cada turno posterior** hasta que actúa la compactación.

---

## Comparativa de 6 herramientas de reducción de tokens MCP

| Solución | Objetivo principal | Soporte de clientes | Ahorro verificado | Entorno e instalación | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Claude API y Claude Code | **~85 %** inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Integrado (`defer_loading: true`), 0 procesos extra (Propietario) | Bloqueado a Claude API y Claude Code; no funciona en Cursor, Codex CLI ni Antigravity; sin compresión de respuestas en Capa 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + `--shrinkfit` opcional | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** de reducción inicial de esquemas | Núcleo Rust compilado + bindings Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Depende de binarios nativos Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión ni diagnóstico de colapso de caché. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP (`stdio`, HTTP/SSE) | Alta reducción inicial vía BM25; supera límites 40/128 | Demonio Go compilado + Web UI + barra macOS (MIT) | El demonio y las aprobaciones de cuarentena TPA añaden peso operativo en estaciones individuales; sin compresión JSON sin pérdida en Capa 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento por Workspace | Cualquier cliente MCP (`stdio`, HTTP/SSE) | Depende de la división manual de workspaces | Docker Compose + Node.js + BD + Web GUI (MIT) | Las herramientas dentro de un workspace `"Video Production"` activo siguen cargándose completas salvo que se combine con búsqueda diferida; retrasos de mantenimiento en origen. |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | **59,1 %** en cargas GitHub; **40 %–80 %+** en JSON verboso; **22,6 %** en coste de resultados MCP (0,71 % de sesión total) | Proxy transparente Python `terse-mcp==0.52.2` mediante `__terse_dict__` + `__terse_table__` sin pérdida (MIT) | No pliega esquemas `tools/list` (la línea base de 99.331 tokens queda intacta por sí sola); añade cebador inicial; requiere apilarse con un plegador de Capa 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + tope `16KB` + Auditoría | Cualquier cliente MCP `stdio` | **99,6 %** en pila de 5 servidores (`99.331 → 387`); **98,62 %** en demo de 93 herramientas | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/turno) + `token-autopsy`; Python puro `>=3.11` stdlib, 0 deps, AST cero red (MIT; PyPI `hardfence v1.1.3`) | Solo `stdio` actualmente (sin Web GUI ni proxy HTTP/OAuth remoto); requiere Python `>=3.11`; truncamiento estricto a `16KB` (`16.384 B`) en lugar de re-codificación JSON sin pérdida. |

Referencias oficiales: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Repositorio Terse](https://github.com/inth3shadows/terse) · [Repositorio `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Auditoría CLI en 60 segundos y matriz de decisión

Mide tu estación creativa sin conexión y con cero llamadas de red antes de modificar configuraciones:

```bash
# Inspeccionar la sobrecarga en el turno 1 por servidor NLE/3D/AIGC
uvx hardfence mcp-audit

# Atribuir 7 días de consumo histórico (colapsos de caché frente a volcados de línea de tiempo)
uvx hardfence autopsy --days 7
```

- **Usa Anthropic Tool Search (`defer_loading: true`)** si permaneces al 100 % dentro de Claude Code / Anthropic Messages API y no deseas procesos locales.
- **Usa Atlassian Labs `mcp-compressor`** si combinas herramientas NLE locales `stdio` con pasarelas creativas remotas por Streamable HTTP / OAuth entre múltiples IDEs.
- **Usa `mcpproxy-go`** si instalas servidores MCP creativos de terceros sin auditar y necesitas descubrimiento BM25 junto con cuarentena contra Tool Poisoning Attack (TPA).
- **Usa MetaMCP** si buscas una Web UI visual para separar espacios de trabajo de `"Video Editing"` y `"Backend Coding"`.
- **Añade Terse** debajo de un plegador de Capa 1 cuando las ediciones largas devuelvan arreglos JSON de varios kilobytes de clips, fotogramas clave o escenas entre `16KB–50KB` que no conviene truncar.
- **Usa `hardfence` (`mcp-diet` + `token-autopsy`)** si ejecutas una pila creativa local `stdio` (`davinci-resolve`, `libtv`, `comfy-mcp`, `editroom`, `premiere-pro`, `blender`) y buscas un proxy en biblioteca estándar Python sin dependencias que colapse `99.331 → 387` tokens/turno más diagnóstico sin conexión de colapsos de caché.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué consumen tantos tokens los servidores MCP de DaVinci Resolve, Premiere Pro y After Effects?
Los servidores de vídeo y 3D exponen superficies de API extensas (`37–283` herramientas) con esquemas JSON profundamente anidados para códigos de tiempo SMPTE, índices de pista, parámetros de color LUT/CDL, fotogramas clave y códecs de renderizado. Herramientas monolíticas individuales como [`davinci-resolve`](../tools/davinci-resolve.md) (`37` herramientas, `39.780` tok/turno; `timeline` `6.142` tokens) y `edit` de [`final-cut-pro`](../tools/final-cut-pro.md) (`4.798` tokens) cargan miles de tokens en instrucciones de seguridad y enumeraciones en el turno 1.

### 2. ¿Por qué alcanzó `premiere-pro` 283 herramientas si su README menciona 5 herramientas?
`hetpatel-11/Adobe_Premiere_Pro_MCP` incluye dos modos: una fachada de búsqueda por defecto que expone `5` metaherramientas (`839` tokens brutos) y `PREMIERE_MCP_TOOLSET=full` que expone las **283 herramientas concretas (`38.042` tokens)**. Comprueba siempre qué modo pasa tu `.mcp.json` antes de asumir un consumo bajo.

### 3. ¿Prompt Caching elimina el coste de 99.331 tokens en la estación de trabajo?
No. Esperar 6 minutos por un export de Resolve, un muestreador de ComfyUI o un render de Cycles supera el TTL estándar de 5 minutos, forzando una nueva escritura completa sin caché en el siguiente prompt. Los subagentes en paralelo y los reinicios del host provocan la misma penalización en frío.

### 4. ¿Puedo combinar `hardfence mcp-diet` con `Terse` en MCPs de vídeo?
Sí, cuando lo necesite la Capa 2. `mcp-diet` elimina el inflado de esquemas de Capa 1 (`99.331 → 387` tokens/turno) y limita respuestas desbordadas a `16KB` (`16.384 B`) con pistas de paginación, mientras que `Terse` comprime sin pérdida arreglos JSON repetitivos (`40 %–80 %+`) dentro de las cargas de `tools/call`.

### 5. ¿Dónde puedo consultar los desgloses individuales y la tabla completa de los 50 servidores?
Sigue los enlaces individuales de la tabla superior —como [`davinci-resolve`](../tools/davinci-resolve.md), [`libtv`](../tools/libtv.md), [`premiere-pro`](../tools/premiere-pro.md), [`unity`](../tools/unity.md) y [`comfy-mcp`](../tools/comfy-mcp.md)— o regresa al [Benchmark maestro de 50 servidores](./50-mcp-token-benchmark.md) y al [Índice de benchmarks](../index.md).
