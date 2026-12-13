**Idiomas:** [English](../../en/tools/filesystem.md) | [简体中文](../../zh-CN/tools/filesystem.md) | Español · **Navegación:** [Índice de benchmarks](../index.md) | [Comparativa de desarrollo y nube](../roundups/dev-cloud-mcp-token-benchmark.md) | [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)

# Benchmark de coste de tokens de Filesystem MCP: 5.769 tokens de esquema (y por qué la repetición de archivos en Capa 2 sigue disparando las sesiones)

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación**: Soy el autor de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa siguiente se evalúa de manera imparcial con sus fortalezas reales, compromisos y enlaces a repositorios (incluidos los límites propios de `hardfence`: solo `stdio`, Python `>=3.11`, sin Web UI ni HTTP/OAuth y truncamiento estricto a `16KB`), y todas las cifras locales pueden reproducirse sin conexión mediante `uvx hardfence mcp-audit`.

A primera vista, el servidor de referencia oficial [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) parece el ejemplo perfecto de diseño MCP austero. En una sonda `stdio` en vivo, sus **`16` herramientas consumen `5.769` tokens por turno (`361` tokens/herramienta)**, muy por debajo de `sentry` (`90.743` tok) o `github` (`48.589` tok).

Sin embargo, `@modelcontextprotocol/server-filesystem` enseña **dos lecciones críticas** que pillan desprevenidos a los equipos de ingeniería con IA. En primer lugar, en **Capa 1 (`tools/list`)**, más de la mitad de esos `5.769` tokens ni siquiera son parámetros de entrada: los bloques de prosa `description` (`1.503` tok), `outputSchema` (`1.024` tok), `annotations` (`437` tok) y `title` (`71` tok) superan a `inputSchema` (`2.259` tok), permitiendo que la minificación determinista (`minify_tool_schema()`) recorte un **-67,7 %** hasta `1.863` tokens, y que `hardfence mcp-diet` pliegue las 16 herramientas a **`387` tokens (`-93,3 %`)**. En segundo lugar, `filesystem` es el servidor canónico de **"Capa 1 baja, Capa 2 explosiva"**: una sola llamada descuidada a `read_text_file`, `read_media_file` o un `directory_tree` sin acotar puede inyectar de decenas de kilobytes a megabytes de carga persistente que se repite en cada turno posterior.

---

## Alcance de medición y fuente de datos

- **Fuente de datos:** **Medición local en estación** (`local_measured`)
- **Referencia de evidencia:** ``Sonda `stdio` local (`mcp_probe.probe_server`): `npx -y @modelcontextprotocol/server-filesystem /tmp` ``
- **Fórmula determinista de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sobre JSON UTF-8 compacto (idéntica en las 50 herramientas de esta matriz)
- **Nota sobre artefacto del catálogo:** Aunque `@modelcontextprotocol/server-filesystem` solo registra `16` herramientas, conserva un duplicado obsoleto: `read_file` (`302` tokens sin procesar / `150` minificados) mantiene la descripción `` `"Read the complete contents of a file as text. DEPRECATED: Use read_text_file instead."` `` junto a `read_text_file` (`401` sin procesar / `157` minificados).

| Métrica | Valor | Impacto de ingeniería |
| :--- | ---: | :--- |
| **Herramientas expuestas (`tool_count`)** | **16** | Cabe cómodamente en los límites de Cursor (`40`) y OpenAI (`128`) por sí solo |
| **Peso de esquema sin procesar (`raw_tokens`)** | **5.769** tok/turno | `19.634` bytes JSON compactos enviados en el Turno 1 antes de abrir ningún archivo |
| **Peso medio (`avg_tokens_per_tool`)** | **361** tok/herramienta | Media por herramienta superior a `github` (`308`) debido a prosa + `outputSchema` |
| **Peso minificado (`minified_tokens`)** | **1.863** tok/turno | **-67,7 %** vía `minify_tool_schema()`: una de las mayores caídas por minificación del benchmark |
| **Peso tras proxy plegado (`folded_tokens`)** | **387** tok/turno | Micronúcleo `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Reducción total en Turno 1 (`reduction_pct`)** | **-93,3 %** | `5.769 -> 387` tokens/turno |
| **Etiquetas de diagnóstico (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | Los metadatos ajenos a la entrada (`3.035` tok) superan a `inputSchema` (`2.259` tok) |

Frente a nuestra estación base de referencia de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 herramientas, 99.331 tok/turno → 387 plegado, `-99,6 %`**), `filesystem` supone solo el `5,8 %` de esa huella del Turno 1 (y menos de un tercio de las `39` herramientas ≈ `19.341` tok/turno de `comfy-mcp`). Aun así, al acompañarse de servidores pesados como `github` o `sentry`, eliminar los `5.769` tokens de `filesystem` ayuda a mantener ligeros los arranques en frío multiservidor, y su protección en Capa 2 importa mucho más.

---

## Por qué Filesystem MCP quema sesiones: peso de metadatos frente a bola de nieve en Capa 2

### Capa 1: por qué la minificación recorta un `-67,7 %` (`5.769 -> 1.863` tokens)

Desglosar la carga útil bruta `tools/list` de `@modelcontextprotocol/server-filesystem` explica por qué su media de `361` tok/herramienta está engañosamente inflada:

- **`inputSchema`: `2.259` tokens (`39,2 %`)** en `16` herramientas: contratos de argumentos compactos (`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description`: `1.503` tokens (`26,1 %`)**: instrucciones conductuales de varias frases y avisos de obsolescencia (`~94` tokens/herramienta).
- **`outputSchema`: `1.024` tokens (`17,8 %`)**: contratos estructurados de retorno que inflan herramientas como `read_media_file` sin ayudar a rellenar parámetros.
- **`annotations`: `437` tokens (`7,6 %`)** + **`title`: `71` tokens (`1,2 %`)** + **`name`: `68` tokens (`1,2 %`)**.

En conjunto, **`description` + `outputSchema` + `annotations` + `title` suman `3.035` tokens (`52,6 %`)**, más que toda la superficie de `inputSchema` (`2.259` tokens). Por eso `minify_tool_schema()` logra una **reducción del -67,7 %** (`5.769 -> 1.863` tokens) antes siquiera de ejecutar el plegado BM25, y `mcp-diet` recorta un `-93,3 %` hasta `387` tokens/turno.

#### Las 5 herramientas más pesadas en `@modelcontextprotocol/server-filesystem`

| Rango | Nombre de herramienta | Tokens sin procesar | Tokens minificados | Factor estructural de sobrecarga |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | Esquema de profundidad 3 (`path`, matriz `edits` de `{oldText, newText}`, `dryRun`) envuelto en extensa guía de comportamiento + `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | Esquema de profundidad 2 (`path`, `excludePatterns`, `depth`) + contrato verboso de salida JSON |
| 3 | `search_files` | **499** | **170** | Parámetros de búsqueda glob de profundidad 2 (`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | Solo `outputSchema` consume **`229` tokens (>51 %)** frente a apenas `88` tokens de `inputSchema`; devuelve bloques binarios base64 de imagen/audio |
| 5 | `read_text_file` | **401** | **157** | Argumentos `path`, `head` y `tail` junto a `outputSchema` e instrucciones en prosa (coexiste con `read_file` obsoleto en `302` / `150`) |

### Capa 2: la bola de nieve de repetición de archivos (`read_text_file`, `directory_tree`, `read_media_file`)

En `@modelcontextprotocol/server-filesystem`, **la Capa 2 (respuestas `tools/call`) es el principal destructor del presupuesto y de la ventana de contexto**:

1. **Lecturas de archivos sin acotar (`read_text_file`, `read_file`, `read_multiple_files`):** Llamar a `read_text_file` sin `head`/`tail` sobre un `package-lock.json`, un sourcemap `.map`, un paquete `.min.js` o un módulo generado de 4.000 líneas vuelca decenas de miles de tokens en la transcripción.
2. **Blobs multimedia en Base64 (`read_media_file`):** Leer una imagen o un archivo de audio devuelve bloques binarios codificados en base64 directamente dentro de la salida de la herramienta MCP.
3. **Árboles de directorios sin filtrar (`directory_tree`, `search_files`):** Omitir `excludePatterns` (como `node_modules`, `.git`, `dist`) o `depth` en un monorepo inunda el contexto con miles de nodos JSON.

A diferencia del historial de terminal, cada salida de `tools/call` permanece en el historial de sesión y se **reproduce en cada turno posterior**, amplificando la factura total de entrada (repetición en bola de nieve) y empujando las sesiones hacia compactaciones prematuras o colapsos de Prompt Cache.

Aquí encajan con claridad **la defensa en dos piezas de `hardfence` + `Terse`**:
- **`mcp-diet` (barrera de respuesta `16KB`):** Cada respuesta de herramienta MCP devuelta a través de `mcp_invoke` queda acotada a **`16KB` (`16.384 B`)**, emitiendo automáticamente metadatos de truncamiento y pistas de paginación/corte (`limit`, `page`, `cursor`, `offset` / `head` y `tail` / `depth`).
- **`token-autopsy` (`autopsy --days 7`, `--fix` y Read-Guard de `32KB`):** Audita registros históricos de Claude Code / Cursor / Codex buscando archivos que disparan repetición (`lockfile`, `sourcemap`, `minified`, `large_file`), parchea `.claudeignore`/`.cursorignore` (`--fix`) e incluye un hook determinista PreToolUse `read_guard_hook` (umbral de `32KB` / `32.768 B` que devuelve esqueletos de símbolos AST de `<500` tokens hasta `1.650` chars) para herramientas nativas de lectura del cliente (`read`, `read_file`, `view_file`, `fileread`, `cat`). Nótese la frontera exacta: las lecturas nativas del cliente y `read_file` pasan por el hook Read-Guard AST de `32KB`, mientras que las llamadas MCP mediante `mcp__filesystem__read_text_file` o `mcp_invoke` dependen del límite de `16KB` de `mcp-diet` y del corte explícito con `head`/`tail`/`depth`.
- **`Terse`:** Comprime sin pérdida salidas JSON estructuradas por debajo del techo —como matrices de `directory_tree` o `list_directory_with_sizes`— en un `40 %–80 %+`, aunque no puede encoger archivos de texto/código bruto ni blobs base64.

---

## Comparativa imparcial: 6 herramientas de reducción de tokens MCP para Filesystem MCP

| Solución | Objetivo principal | Licencia y ref. | Entorno y transportes | Mecanismo e interfaz | Ahorro verificado | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Capa 1: Esquemas | Propietario ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic y Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de reducción inicial | Solo Anthropic/Claude Code; **no hace nada frente a lecturas enormes de archivos/árboles en Capa 2** |
| **Atlassian Labs `mcp-compressor`** | Capa 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compresión multinivel + `--shrinkfit` (>20.000 chars) | **70 %–97 %** de reducción inicial | Binarios nativos compilados; no incluye autopsia sin conexión de repetición de sesiones ni parcheo de `.claudeignore` |
| **`mcpproxy-go`** | Capa 1: Esquemas + Seguridad | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binario único compilado Go (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + cuarentena TPA y SARIF | Alta reducción BM25 (supera topes 40/128) | Un daemon persistente resulta pesado si `filesystem` (`5.769` tok) es tu servidor principal; sin compresión JSON en Capa 2 |
| **MetaMCP** | Capa 1: Aislamiento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces con interruptores por herramienta (p. ej. ocultar `read_file` obsoleto o `read_media_file`) | Depende de interruptores/particiones manuales | Exige Docker/Node.js + BD; sin plegado BM25 por turno ni truncamiento de lecturas de archivos en Capa 2 |
| **Terse** | Capa 2: Respuestas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) proxy `stdio` transparente | Serialización estructural sin pérdida (`__terse_dict__` + `__terse_table__`, verificada ida y vuelta) + deltas | **59,1 %** en cargas API GitHub; **40 %–80 %+** en JSON verboso | Ayuda en JSON estructurado de `directory_tree` / `list_directory_with_sizes`, **no** en texto bruto, media base64 ni esquemas de Capa 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Capa 1 + límite `16KB` + Auditoría | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib pura Python `>=3.11` (`0` deps externas, `0` imports de red); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) + límite `16KB` + `token-autopsy` + Read-Guard `32KB` y parcheador `.claudeignore` | **93,3 %** en Filesystem (`5.769 -> 387`); **99,6 %** en estación de 5 servidores (`99.331 -> 387`) | **Solo `stdio`** (sin Web UI ni HTTP/OAuth); exige **Python >=3.11**; **truncamiento duro a `16KB` (`16.384 B`)** recorta líneas finales salvo paginación con `head`/`tail` |

### Cuándo plegar `filesystem` en solitario es excesivo frente a cuándo es esencial

Seamos honestos con tu configuración: si `@modelcontextprotocol/server-filesystem` (`16` herramientas, `5.769` tok) es el **único** servidor MCP en tu cliente —y tu cliente es Claude Code o Cursor, que ya incluyen herramientas integradas de archivos—, plegar `5.769` tokens en `387` tokens ahorra `5.382` tokens/turno (`-93,3 %`) a cambio de un viaje adicional de `mcp_discover`. En ese caso monomodal, `token-autopsy` (`autopsy --days 7` + `.claudeignore` + Read-Guard `32KB`) y los topes de respuesta `--shrinkfit` / `16KB` aportan mucho más ahorro económico que plegar solo la Capa 1. En cuanto `filesystem` convive con servidores pesados (`github`, `sentry`, `docker`, `linear`), incluirlo dentro de `mcp-diet` elimina tanto sus `5.769` tokens de esquema como las lecturas descontroladas en Capa 2 de un solo golpe.

---

## Autoauditoría CLI de 60 segundos y matriz de decisión

Antes de modificar configuraciones, verifica si el gasto de tokens relacionado con archivos viene de esquemas `tools/list` o de repetición de lecturas en Capa 2:

```bash
# 1. Mide los esquemas stdio MCP activos (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Analiza los últimos 7 días de registros en busca de bolas de nieve por lockfiles/sourcemaps/archivos grandes
uvx hardfence autopsy --days 7
```

**Guía práctica de decisión para Filesystem:**
1. **¿Usas Claude Code o Cursor junto con sus herramientas nativas de lectura/edición?** Comprueba si realmente necesitas montar `@modelcontextprotocol/server-filesystem`; si lo mantienes, ejecuta `uvx hardfence autopsy --days 7` para detectar lecturas masivas de `lockfile`/`sourcemap`/`large_file` y parchear `.claudeignore`/`.cursorignore`.
2. **¿Ejecutas `filesystem` dentro de una pila `stdio` multiservidor (`github` + `sentry` + `filesystem`)?** Pliega todos los servidores `stdio` bajo **`hardfence mcp-diet`** (`387` tok/turno en total, barrera de seguridad `16KB`).
3. **¿Extraes árboles JSON gigantes de monorepo con `directory_tree` o `list_directory_with_sizes` sin truncamiento?** Combina **`Terse`** (compresión JSON sin pérdida) con argumentos explícitos `depth` y `excludePatterns`, o usa **`mcp-compressor --shrinkfit`** para salidas recuperables >20k chars.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `@modelcontextprotocol/server-filesystem` solo pesa 5.769 tokens en 16 herramientas (`387` plegado, `-93,3 %`) pero sigue siendo un gran foco de consumo?
Porque su coste principal reside en **Capa 2 (bola de nieve en respuestas `tools/call`)**, no en Capa 1 (`tools/list`). Una sola llamada `read_text_file` sin acotar sobre un lockfile o un bundle generado, una llamada `read_media_file` que devuelve blobs base64 o un `directory_tree` recursivo sin `excludePatterns` inyectan de decenas de KB a megabytes en el historial, repitiéndose en cada turno posterior.

### 2. ¿Por qué la minificación de esquema por sí sola recorta `filesystem` en un `-67,7 %` (`5.769 -> 1.863` tokens)?
En `@modelcontextprotocol/server-filesystem`, los bloques de prosa `description` (`1.503` tok), `outputSchema` (`1.024` tok), `annotations` (`437` tok) y `title` (`71` tok) suman `3.035` tokens, superando a `inputSchema` (`2.259` tok). `minify_tool_schema()` elimina esos metadatos ajenos a la entrada manteniendo intactos los contratos de argumentos y recortando un `-67,7 %`, mientras `mcp-diet` pliega las 16 herramientas (incluida la obsoleta `read_file` de `302` tok) hasta `387` tokens (`-93,3 %`).

### 3. ¿Cómo trabajan juntos el límite `16KB` de `mcp-diet`, el Read-Guard `32KB` y parcheador `.claudeignore` de `token-autopsy` y `Terse`?
Cubren fronteras complementarias. **`mcp-diet`** impone un límite duro de `16KB` (`16.384 B`) sobre resultados de `mcp_invoke` con pistas de paginación (`head`/`tail`/`depth`). **`token-autopsy`** diagnostica desperdicio histórico por repetición (`--days 7`), parchea `.claudeignore`/`.cursorignore` y aplica un hook Read-Guard de `32KB` con esqueletos AST sobre herramientas nativas de lectura (`read`, `read_file`, `view_file`, `fileread`, `cat`). **`Terse`** comprime sin pérdida cargas JSON estructuradas (como `directory_tree` o `list_directory_with_sizes`) un `40 %–80 %+` sin truncar, aunque no comprime texto plano ni blobs base64.

### 4. ¿Cuándo compensa plegar un servidor de `5.769` tokens a `387` tokens (`-93,3 %`) frente a cuándo resulta excesivo?
Si `filesystem` es tu **único** servidor MCP en una sesión corta, ahorrar `5.382` tokens/turno puede quedar compensado por el paso extra `mcp_discover`: prioriza primero `token-autopsy` y la higiene de `.claudeignore`. En cuanto combinas `filesystem` con servidores más pesados (`github`, `sentry`, `docker`, `linear`) o lanzas subagentes con frecuencia, plegar todo detrás de `mcp-diet` (`387` tok/turno) o `defer_loading` compensa de inmediato y añade la barrera de `16KB` contra lecturas descontroladas.

---

## Benchmarks relacionados
- **Visión general maestra:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Benchmark de MCP de navegador, desarrollo e infraestructura en la nube](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pares:** [GitHub MCP (`48.589` tok)](../tools/github.md) · [Docker MCP (`3.232` tok)](../tools/docker.md) · [Chrome DevTools MCP (`9.165` tok)](../tools/chrome-devtools.md)
