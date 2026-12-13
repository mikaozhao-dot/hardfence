# Benchmark de tokens de GBrain MCP: 3.471 tokens brutos, mecánica del esquema `parameters` y la línea base de 5 servidores

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [简体中文](../../zh-CN/tools/gbrain.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de forma imparcial con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

GBrain MCP actúa como la capa persistente de conocimiento de proyecto y memoria episódica dentro de una estación de trabajo de IA multi-servidor. Frente a gigantes adaptadores OpenAPI de SaaS, su superficie parece modesta sobre el papel: apenas **9 herramientas** que suman **3.471 tokens/turno**. Sin embargo, en pilas reales de producción GBrain rara vez opera solo: convive junto a editores de vídeo, inspectores de navegador y asistentes de línea de tiempo, formando parte de una línea base residente en estación de **193 herramientas = 99.331 tokens/turno** que `hardfence mcp-diet` pliega hasta **387 tokens/turno (-99,6 %)**.

---

## Fuente de datos y métricas base medidas

| Métrica | Valor medido | Notas |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | Caché MCP local de estación Antigravity (9 definiciones JSON de herramientas en caché) |
| **Herramientas expuestas** | **9** | `context_pack`, `correct`, `delta`, `entity`, `forget`, `recall`, `remember`, `request_tools`, `synthesize` |
| **Huella bruta del esquema (Capa 1)** | **3.471 tokens / turno** | Promedio de **386 tokens / herramienta** |
| **Huella tras `minify_tool_schema()`** | **3.095 tokens / turno** | Solo **-10,8 %** de reducción sobre los `3.471` tokens mediante minificación |
| **Huella plegada (`mcp-diet`)** | **387 tokens / turno** | **88,9 %** de reducción en Capa 1 (y **-99,6 %** en la pila de 5 servidores de 193 / 99.331 tok) |
| **Etiqueta principal de sobrecarga** | `Deep schemas` | El 85,4 % (`2.963` tok) reside dentro de esquemas estructurados `parameters` |

### Posición en la línea base inmutable de 5 servidores en estación

Debido a que los servidores de base de conocimiento permanecen montados en cada sesión de programación, redacción o edición, el esquema de GBrain se inserta de forma permanente en el prefijo del turno 1 junto a puentes de estación mucho más pesados:

| Servidor MCP | Rol en la pila de estación | Herramientas | Tokens brutos de esquema / turno | Promedio tok / herramienta |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | Línea de tiempo NLE, Color, Media Pool y Deliver | 37 | 39.780 | 1.075 |
| `libtv` | Lienzo generativo de vídeo/imagen y storyboards | 70 | 38.413 | 549 |
| `chrome-devtools` | Inspección del navegador y verificación de publicación | 33 | 9.165 | 278 |
| `editroom` | Montaje en línea de tiempo y utilidades de audio/subtítulos | 44 | 8.502 | 193 |
| `gbrain` | Base de conocimiento de proyecto y memoria de guiones | 9 | 3.471 | 386 |
| **Subtotal (5 servidores activos)** | **Línea base residente inmutable en estación** | **193** | **99.331** | **515** |

Plegar los cinco servidores detrás de `hardfence mcp-diet` reduce el catálogo combinado de **193** herramientas desde **99.331** hasta **387 tokens/turno (-99,6 %)**.

---

## Diagnóstico de esquema en Capa 1: por qué la minificación apenas reduce a GBrain

Inspeccionar las definiciones JSON sin procesar de las 9 herramientas de GBrain revela dos rasgos estructurales que lo diferencian de servidores con prosa extensa como [Obsidian MCP](../tools/obsidian.md):

1. **Prosa ultrabreve y clave `parameters` densa (85,4 % de la carga de esquema)**: A diferencia de servidores MCP estándar que colocan los esquemas bajo `inputSchema`, la caché local de GBrain usa la clave `parameters` (`2.963` tokens de `3.471`, o **85,4 %**), mientras que todas las cadenas `description` de nivel superior suman apenas **369 tokens** entre las 9 herramientas (~41 tokens por herramienta). En todo el catálogo, los esquemas alcanzan **profundidad de anidación 7** con **12 bloques enum (45 valores enum)**. Como casi no hay prosa redundante que recortar, normalizar y minificar con `minify_tool_schema()` apenas reduce un **-10,8 %** (`3.471 -> 3.095` tokens), lo que convierte al plegado perezoso (`3.471 -> 387`, **88,9 %**) en la única palanca significativa de Capa 1.
2. **Divulgación progresiva integrada con `request_tools`**: El propio GBrain expone una herramienta dedicada `request_tools` (`142` tokens) que acepta `{tools: [...]}` o `{surface}` para ampliar bajo demanda más allá de sus 9 verbos centrales de memoria. Incluso un motor de conocimiento de 9 herramientas reconoce que exponer todas las superficies especializadas desde el principio perjudica la eficiencia de contexto y la precisión de selección.

### Las 5 herramientas más pesadas en GBrain MCP

| Herramienta | Tokens brutos | Tokens tras `minify_tool_schema()` | Factor estructural principal |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | Parámetros anidados de escritura entidad/afirmación y enums de tipo/alcance |
| `context_pack` | **632** | 576 | Controles de recuperación multirranura (presupuesto de entidades, hilos abiertos, hechos recientes) |
| `recall` | **613** | 587 | Modo de consulta, filtros temporales/de entidad y selectores enum estructurados |
| `correct` | **474** | 435 | Referencias de revisión, afirmaciones sustitutas y campos de confianza |
| `delta` | **337** | 310 | Límites de diferencia por cursor/timestamp y parámetros de tipo de cambio |

*(Las cuatro herramientas restantes —`entity` con `258`, `forget` con `155`, `request_tools` con `142` y `synthesize` con `124`— completan los `3.471` tokens totales.)*

---

## Riesgos de sobrecarga en Capa 2 (`tools/call`)

Para un servidor de memoria de 9 herramientas, las respuestas de ejecución en Capa 2 superan rápidamente al esquema de `3.471` tokens durante sesiones largas de investigación o edición:

- **Explosiones de entidades en `context_pack`**: Invocar `context_pack` al inicio de la sesión puede empaquetar múltiples fichas de entidad, hilos abiertos y hechos activos en una única carga densa JSON/Markdown que se reenvía en cada turno siguiente.
- **Barridos `recall` sin acotar**: Consultas `recall` amplias sin IDs de entidad ni filtros de tema devuelven fragmentos históricos redundantes de decenas de sesiones pasadas.
- **Salidas multipágina de `synthesize`**: `synthesize` agrega resúmenes citados entre múltiples páginas que superan con facilidad `8KB–20KB` al consultar historiales largos de proyecto.

**Mitigaciones prácticas en Capa 2**: Consulta `entity` o `delta` acotado por cursor antes de lanzar barridos amplios de `context_pack` o `synthesize`, mantén activo el tope determinista `>16KB` de `mcp-diet` como techo de seguridad y evita repetir llamadas `recall` cuando las fichas de entidad previas ya están fijadas en la transcripción.

---

## 6 soluciones de reducción de tokens MCP comparadas

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % de reducción inicial de esquema | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware; alineación nativa con caché de prompts |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial de esquema | Núcleo Rust; paquetes Python / TS / Rust + CLI | Modos de compresión maduros + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon proxy local Go compilado + Web UI | Cuarentena contra Tool Poisoning Attack (TPA) y escaneo SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Pasarela Docker / Node.js + BD + Web GUI | Límites visuales por workspace (p. ej., Vídeo frente a Código) |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en salidas JSON verbosas | Proxy transparente `stdio` Python `terse-mcp` | Serialización sin pérdida `__terse_dict__` / `__terse_table__` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **88,9 %** en GBrain (`3.471 -> 387`); **99,6 %** en pila de 5 servidores (`193` herramientas = `99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas | Plegado BM25 `<0.2ms` sin deps + análisis forense `token-autopsy` |

### Evaluación de compromisos para GBrain y pilas multi-servidor

- **Anthropic Tool Search (`defer_loading`)**: Ideal si ejecutas GBrain únicamente dentro de Claude Code o la Messages API de Anthropic y deseas cero procesos locales. Sin embargo, `defer_loading` no se traslada a Cursor, Codex CLI ni Antigravity, y no protege respuestas de Capa 2.
- **Atlassian Labs `mcp-compressor`**: Sólida opción multicliente cuando combinas servidores locales `stdio` como GBrain con pasarelas remotas Streamable HTTP/OAuth (como [Confluence MCP](../tools/confluence.md)). Su opción `--shrinkfit` también trunca respuestas por encima de 20.000 chars, aunque carece de análisis forense de facturación sin conexión.
- **`mcpproxy-go`**: Merece el ciclo de vida del daemon Go si tu pila con GBrain convive con servidores MCP comunitarios no auditados donde importan la cuarentena TPA y las aprobaciones de ejecución.
- **MetaMCP**: Útil para separar el espacio de conocimiento de GBrain de servidores pesados de código o infraestructura mediante Web GUI, aunque dentro de un espacio activo no realiza plegado automático BM25 por turno.
- **Terse**: Complementario más que solución aislada para GBrain —Terse deja intactos los `3.471` tokens de GBrain (y los `99.331` tokens de los 5 servidores = `193` herramientas que `mcp-diet` reduce en `-99,6 %` a `387`)—, así que apílalo tras un plegador de Capa 1 solo si `recall` o `context_pack` producen grandes arrays JSON repetitivos.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**: Colapsa GBrain (`9` herramientas, `3.471` tok) y sus servidores residentes comontados (`193` herramientas, `99.331` tok) a **387 tokens/turno (-99,6 %)** sin dependencias externas. **Compromisos honestos:** hoy `mcp-diet` es solo `stdio` (sin Web GUI, sin proxy Streamable HTTP ni OAuth), exige **Python 3.11+** y aplica un límite estricto de truncamiento `>16KB` en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación CLI en 60 segundos y guía de decisión

Mide cuánto presupuesto del turno 1 consumen realmente GBrain y sus servidores vecinos en tu entorno (solo lectura, cero llamadas de red):

```bash
uvx hardfence mcp-audit
```

Luego inspecciona tus sesiones históricas para comprobar si los prefijos del turno 1 o las respuestas multipágina de `synthesize` / `context_pack` explican el gasto:

```bash
uvx hardfence autopsy --days 7
```

- **Si GBrain corre en solitario (`9` herramientas, `3.471` tok/turno)**: El plegado ahorra por sí solo **88,9 %** (`3.084` tokens/turno), valioso en flujos con muchos turnos o subagentes, aunque secundario frente a acotar las cargas de `synthesize`.
- **Si corre la pila completa de 5 servidores (`193` herramientas = `99.331` tok/turno)**: Pliega todo el `.mcp.json` de inmediato con `mcp-diet` (`387` tok/turno, **-99,6 %**), `mcp-compressor` o `defer_loading`, eliminando casi 100k tokens de arranque en frío por turno.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Merece la pena plegar GBrain MCP cuando solo tiene 9 herramientas (`3.471` tokens)?
Completamente aislado, `3.471` tokens es moderado; aun así, entre sus 9 herramientas promedia **386 tokens por herramienta**, más del doble que [Obsidian MCP](../tools/obsidian.md) (`181` tok/herramienta). Como está diseñado para permanecer montado junto a servidores más grandes (la línea base de 5 servidores suma **193 herramientas = 99.331 tokens/turno**), plegarlo dentro del micronúcleo compartido de **387 tokens** (`-99,6 %` en toda la pila) elimina el 100 % de su coste marginal del turno 1.

### 2. ¿Por qué `minify_tool_schema()` solo recorta GBrain un 10,8 % (`3.471 -> 3.095`)?
Entre sus 9 herramientas (`3.471` tokens totales), las descripciones ya son concisas (`369` tokens en total), mientras que el **85,4 % (`2.963` de `3.471` tokens)** vive en árboles estructurados `parameters` y 12 definiciones enum en `remember`, `context_pack` y `recall`. Eliminar comentarios y espacios no puede suprimir la estructura de parámetros obligatorios: solo el descubrimiento perezoso (`mcp-diet`, `mcp-compressor` o `defer_loading`) baja el esquema inactivo a `387` tokens/turno.

### 3. ¿Sustituye el `request_tools` integrado de GBrain a un proxy de plegado?
`request_tools` resuelve la divulgación progresiva *dentro* de GBrain al ampliar más allá de sus 9 herramientas base, pero los 9 esquemas centrales (`3.471` tokens) siguen cargándose en el turno 1 y `request_tools` no puede plegar servidores comontados como [Notion MCP](../tools/notion.md) (`23.921` tok) ni `davinci-resolve` (`39.780` tok). Un proxy externo gestiona el plegado multi-servidor de forma uniforme.

### 4. ¿Cómo evito que `context_pack` y `synthesize` desborden el contexto a mitad de sesión?
Acota consultas con `delta` o búsquedas individuales de `entity` antes de pedir paquetes completos `context_pack`, y mantén activado el tope de respuesta de `16KB` de `hardfence mcp-diet` para truncar limpiamente salidas extensas de `synthesize`.

---

## Benchmarks relacionados y navegación

- **Tabla maestra**: [Benchmark real de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría**: [Benchmark MCP de bases de datos, conocimiento y oficina/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pares de conocimiento**: [Obsidian MCP](../tools/obsidian.md) · [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md)
- **Directorio**: [Índice de benchmarks](../index.md)
