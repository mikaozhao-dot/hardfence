**Idiomas:** [English](../../en/tools/figma.md) | [简体中文](../../zh-CN/tools/figma.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de tokens de Figma MCP (`GLips/Figma-Context-MCP`): por qué un esquema de 1.141 tokens sigue desbordando el contexto en Capa 2

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada solución siguiente se evalúa con equidad y sus compromisos reales —incluido dónde `hardfence` ofrece bajo retorno en solitario y sus límites reales (`stdio` únicamente, Python `>=3.11`, sin Web UI/HTTP/OAuth y truncamiento estricto a `16KB`)—, y todas las cifras medidas en local pueden reproducirse sin conexión con `uvx hardfence mcp-audit`.

Si solo observas el peso del esquema en el Turno 1, [`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP) (`figma-developer-mcp`) parece el servidor creativo más limpio de todo nuestro benchmark de 50 herramientas. Sondeado en vivo por `stdio` local, expone únicamente **2 herramientas** que suman **1.141 tokens sin procesar por turno** (**570 tokens de media por herramienta**).

Eso conduce directamente a una conclusión técnica honesta: **si ejecutas Figma MCP en solitario, plegar el esquema en Capa 1 aporta un retorno modesto** —colapsar `1.141 → 387` tokens ahorra solo **754 tokens por turno (`-66,1 %`)**, lo que apenas compensa un viaje adicional de `mcp_discover`. El verdadero devorador de contexto de Figma reside casi por completo en **Capa 2 (`tools/call`)**: recorridos sin cota del árbol de nodos en `get_figma_data` y cadenas de sobrescritura de instancias que inundan las sesiones de código con decenas de miles de tokens de árboles JSON de diseño repetitivos.

---

## Alcance de medición y fuente de datos

| Campo | Valor verificado |
| :--- | :--- |
| **Fuente de datos** | **Medición local en estación** (`local_measured`) |
| **Referencia de evidencia** | Sonda `stdio` local (`mcp_probe.probe_server`): `npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **Herramientas expuestas** | **2 herramientas** |
| **Tokens de esquema sin procesar / turno** | **1.141 tokens** (**570 tokens de media por herramienta**) |
| **Tokens de esquema minificado** | **541 tokens** (`47,4 %` del original; `-52,6 %`) |
| **Plegado (`hardfence mcp-diet`)** | **387 tokens/turno** (**`-66,1 %`** frente al esquema sin procesar) |
| **Etiquetas de diagnóstico** | `Deep schemas` |
| **Fórmula de estimación de tokens** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`schema_minifier.py` de `hardfence`) |

> **Límite de procedencia:** A diferencia de las estimaciones estáticas sobre código fuente, las métricas de `figma` anteriores son de **Medición local en estación** capturadas directamente de la respuesta JSON-RPC `tools/list` en vivo de `figma-developer-mcp` sobre macOS.

---

## Desglose de Capa 1: modestia en solitario frente a economía en pila multiservidor

Aquí tienes el desglose completo de las 2 herramientas extraído de la instantánea `figma.json`:

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | % retenido | Estructura de esquema y notas |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45,5 %` | Objeto anidado de elementos `nodes[]` con 8 propiedades (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, matriz 2D `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), patrones regex, `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52,1 %` | Solo 3 parámetros (`fileKey`, `nodeId`, `depth`); superficie minúscula en Capa 1, radio de impacto enorme en Capa 2 |

### Cuándo compensa —y cuándo no— plegar la Capa 1 en Figma
- **Sesión de Figma en solitario:** Plegar `1.141` tokens a `387` elimina apenas **754 tokens/turno**. En un servidor de 2 herramientas, añadir un paso de indirección `mcp_discover` solo para ahorrar 754 tokens rara vez compensa el turno extra salvo en presupuestos locales extremadamente ajustados.
- **Pila multiservidor en estación de trabajo:** Figma casi nunca se ejecuta solo durante la ingeniería de interfaces o traspasos diseño-motor. En nuestra línea base de 5 servidores (`davinci-resolve`: 37 / `39.780`, `libtv`: 70 / `38.413`, `chrome-devtools`: 33 / `9.165`, `editroom`: 44 / `8.502`, `gbrain`: 9 / `3.471`), **193 herramientas consumen 99.331 tokens/turno** antes de añadir `comfy-mcp` (`39` herramientas ≈ `19.341` tokens/turno; `17.510` en telemetría viva v0.10.0) o [`unity`](../tools/unity.md) (`32.856` tokens). Dentro de un proxy multiservidor `mcp-diet`, añadir Figma suma **0 tokens marginales en Capa 1** porque todos los servidores comparten el mismo micronúcleo de **387 tokens** (`-99,6 %` en la línea base de 5 servidores).

---

## Anatomía de Capa 2: el verdadero asesino del contexto en `get_figma_data`

Aunque declarar `get_figma_data` cuesta solo **338 tokens sin procesar**, su esquema contiene dos decisiones de diseño que provocan con frecuencia **explosiones de contexto en Capa 2 (`tools/call`)** en flujos frontend, Unity UI Toolkit y After Effects:

1. **`depth` se desaconseja explícitamente en el propio prompt:**
   En `figma.json`, `get_figma_data.inputSchema.properties.depth.description` dice literalmente:
   > `` `OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree.` ``
   Como el esquema indica al modelo de IA que *no* pase `depth` salvo petición expresa, llamar a `get_figma_data` sobre una página de Figma multipantalla o un sistema de componentes denso dispara un **recorrido recursivo sin límite del árbol de nodos**.
2. **Cadenas profundamente anidadas de sobrescritura de instancias (`nodeId`):**
   `nodeId` acepta identificadores estándar (`1234:5678`) además de rutas de sobrescritura separadas por punto y coma (`I5666:180910;1:10515;1:10336`). Los marcos complejos llenos de instancias anidadas, reglas de auto-layout, rellenos, trazos, tipografías y geometría vectorial devuelven árboles JSON masivos en una sola respuesta `tools/call`, y cada edición posterior en CSS, React o Unity UXML vuelve a reproducir toda esa carga útil en el historial.

### Mitigación en tres pasos para flujos diseño-a-código en Figma
1. **Pasa un `nodeId` concreto desde la URL + `depth` bajo:** Evita llamar a `get_figma_data` solo con `fileKey`. Extrae `node-id=...` de la URL, empieza por `depth: 2` y obtén los marcos hoja de forma individual.
2. **Comprime árboles de nodos sin pérdida con `Terse`:** Dado que el JSON de Figma repite claves (`id`, `name`, `type`, `layout`, `fills`, `strokes`, `style`, `children`), **Terse** (`__terse_dict__` / `__terse_table__`) recorta las cargas en un **40 %–80 %+** sin perder colores hexadecimales ni espaciados.
3. **Usa el límite de `16KB` (`16.384 B`) de `hardfence` como disyuntor:** Impide que un volcado descontrolado de página completa envenene una ventana de 200k, con el compromiso honesto de que los nodos finales recortados exigen llamadas `nodeId` posteriores en lugar de retención sin pérdida.

---

## Comparativa imparcial: 6 soluciones de reducción de tokens MCP para Figma

| Solución | Capa principal | Soporte de clientes y transporte | Relevancia para Figma MCP | Compromisos honestos y requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 (`tools/list`) | Solo API de Anthropic y Claude Code | Útil solo en catálogos multiservidor enormes de Claude; **no frena los volcados en Capa 2 de `get_figma_data`** | Exclusivo de Anthropic; cero compresión de respuestas en Capa 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Capa 1 + límite opcional | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | Plegado multiservidor en Capa 1 (`70 %–97 %`) + **`--shrinkfit` opcional** (límite recuperable >20k chars) | Depende de binarios compilados Rust/PyO3/napi-rs; sin diagnóstico sin conexión `token-autopsy` de repetición de sesiones |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Capa 1 + Seguridad | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`) | Agregación BM25 + cuarentena de seguridad TPA para pilas mixtas de diseño y desarrollo | El daemon en Go + Web UI resulta pesado para uso individual con Figma; sin compresión sin pérdida en Capa 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Capa 1 (aislamiento de Workspace) | Cualquier cliente MCP (`stdio`, `streamable-http`, `sse`) | Mantiene Figma fuera de Workspaces de backend; **no reduce el JSON de `get_figma_data`** | Exige Docker/Node.js + base de datos; sin plegado por turno ni compresión de Capa 2; mantenimiento ralentizado |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Capa 2 (`tools/call`)** | Cualquier cliente `stdio` MCP (apilable) | **Mayor retorno individual para Figma**: compresión sin pérdida del **40 %–80 %+** sobre árboles JSON de `get_figma_data` | No pliega esquemas de Capa 1 (problema menor en Figma aislado con 1.141 tok, relevante en pilas multiservidor salvo apilamiento) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | Cualquier cliente `stdio` MCP | `0` impuesto marginal en Capa 1 en pilas multiservidor (`387` tok/turno, `-66,1 %` aislado) + **disyuntor `16KB`** + autopsia de sesión | **Solo `stdio`** (sin Web UI/HTTP/OAuth); exige **Python >=3.11**; el truncamiento duro a `16KB` recorta nodos finales de Figma en lugar de compresión sin pérdida estilo Terse |

---

## Autoauditoría de 60 segundos y matriz de decisión

```bash
# 1. Comprueba si Figma es un componente menor de Capa 1 dentro de una pila MCP mayor
uvx hardfence mcp-audit

# 2. Verifica si las respuestas de Capa 2 de get_figma_data dominan tu gasto de tokens
uvx hardfence autopsy --days 7
```

| Tu flujo de trabajo con Figma MCP | Herramientas recomendadas |
| :--- | :--- |
| **Figma MCP en solitario** (`1.141` tok) convirtiendo marcos multicapa complejos a código UI | **Terse** (compresión sin pérdida en Capa 2) + acotado estricto de `nodeId` / `depth` |
| **Figma + pila pesada de diseño/código** (`Chrome DevTools`, `Playwright`, `Unity`, `GitHub`) | **Plegador de Capa 1 (`hardfence mcp-diet` / `mcp-compressor`) + `Terse`** apilados |
| **Barrera de seguridad `stdio` aislada y sin dependencias** frente a volcados accidentales completos | **`hardfence`** (límite `16KB` + análisis forense `token-autopsy`, Python puro `>=3.11`) |
| **Pasarela de diseño remota HTTP/SSE** que necesita truncamiento recuperable | **`Atlassian mcp-compressor --shrinkfit`** |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Debo envolver `figma-developer-mcp` en `hardfence mcp-diet` si Figma es mi único servidor MCP?
Por lo general no, si solo buscas ahorro en Capa 1. Plegar `1.141 → 387` ahorra apenas `754` tokens/turno mientras añade una consulta `mcp_discover` adicional en el primer uso. Envuelve Figma en `mcp-diet` sobre todo cuando conviva con servidores pesados (como `unity` `32.856` o `chrome-devtools` `9.165`) o cuando quieras explícitamente la barrera dura de seguridad de `16KB`.

### 2. ¿Por qué `download_figma_images` (`803` tokens) pesa más del doble en Capa 1 que `get_figma_data` (`338` tokens)?
`download_figma_images` declara un esquema anidado de matriz `nodes[]` con 8 propiedades (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, matriz 2D `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), reglas regex de validación y metadatos `$schema`, mientras que `get_figma_data` solo necesita `fileKey`, `nodeId` y `depth`.

### 3. ¿Por qué `get_figma_data` sigue desbordando mi ventana de contexto si su esquema solo mide 338 tokens?
Porque el esquema advierte al modelo `` `Do NOT use [depth] unless explicitly requested` ``; así, los agentes solicitan con frecuencia marcos enteros o cadenas profundas de sobrescritura (`I5666:180910;1:10515;1:10336`) sin limitar profundidad, inyectando árboles JSON enormes en el historial `tools/call` que se repiten en cada turno posterior.

### 4. ¿Debo usar `Terse` o `hardfence` para las respuestas en Capa 2 de Figma?
Si necesitas **preservar sin pérdida cada nodo hijo anidado** dentro de un árbol grande de componentes, **Terse** encaja mejor en Capa 2 (`40 %–80 %+` de compresión estructural sin pérdida). Si buscas un **techo de seguridad absoluto de `16KB` (`16.384 B`)** más seguimiento sin conexión con `token-autopsy` en una pila `stdio` multiservidor, usa **`hardfence`** (o apila ambos).

---

## Benchmarks relacionados
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de MCP de vídeo y diseño creativo](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de tokens de Unity MCP](../tools/unity.md)
- [Benchmark de tokens de After Effects MCP](../tools/after-effects.md)
- [Benchmark de tokens de Blender MCP](../tools/blender.md)
- [Índice de benchmarks en español](../index.md)
