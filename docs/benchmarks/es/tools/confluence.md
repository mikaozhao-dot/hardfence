# Benchmark de tokens de Confluence MCP (`sooperset/mcp-atlassian`): 13.784 tokens, ruido de metadatos FastMCP y `mcp-compressor` frente a `mcp-diet`

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [简体中文](../../zh-CN/tools/confluence.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Montar `sooperset/mcp-atlassian` con credenciales de Confluence registra **35 herramientas `confluence_*`** que consumen **13.784 tokens/turno** en el Turno 1; y si habilitas Jira junto a Confluence en el mismo servidor, la huella combinada salta a **98 herramientas (36.274 tokens/turno)**. Diseccionar la salida real `tools/list` revela un culpable llamativo de FastMCP: casi el **20 % (`2.737` tokens)** de toda la carga útil de Confluence es puro envoltorio y metadatos de protocolo (`outputSchema`, `_meta`, `annotations`, `title`) antes siquiera de que empiecen los parámetros.

---

## Fuente de datos y métricas clave

| Métrica | Valor medido | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | `mcp_probe.probe_server`: `CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **Herramientas expuestas** | **35** | Modo solo Confluence (`confluence_*`); Jira + Confluence combinados alcanzan 98 herramientas (`36.274` tok) |
| **Huella de esquema sin procesar (Capa 1)** | **13.784 tokens / turno** | Promedio de **394 tokens / herramienta** (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) |
| **Huella tras minificación (`minify_tool_schema()`)** | **6.345 tokens / turno** | Reducción del **-54,0 %** al retirar ruido de metadatos y prosa extensa |
| **Huella plegada (`hardfence mcp-diet`)** | **387 tokens / turno** | **Reducción del 97,2 %** en Capa 1 (ahorra `13.397` tokens/turno) |
| **Etiquetas principales de sobrecarga** | `Verbose prose`, `Tool sprawl` | Más `2.737` tokens (**19,9 %**) en FastMCP `outputSchema`/`_meta`/`annotations`/`title` |

---

## Diagnóstico de esquema en Capa 1: 19,9 % de metadatos FastMCP + dispersión de 35 herramientas

A diferencia de [Notion MCP](../tools/notion.md) (`93,8 %` dentro de `inputSchema`), el servidor Confluence `sooperset/mcp-atlassian` pierde un **54,0 % de su volumen (`13.784 → 6.345` tokens)** solo con la minificación de esquemas, porque casi la mitad de su peso inicial son metadatos no estructurales y docstrings multipárrafo:

1. **`2.737` tokens (19,9 %) de ruido de envoltorio FastMCP:** En las 35 herramientas, FastMCP inyecta cuatro campos ajenos a la entrada en cada definición:
   - `outputSchema` (`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`): **`1.152` tokens** únicamente para declarar que cada herramienta devuelve una cadena envuelta.
   - `_meta.fastmcp.tags`: **`855` tokens** de arreglos internos de etiquetas.
   - `annotations`: **`556` tokens** de booleanos de pista.
   - `title`: **`174` tokens** de títulos de visualización duplicados.
2. **`2.109` tokens de prosa + dispersión de 35 herramientas:** Las descripciones superiores consumen `2.109` tokens mientras `inputSchema` ocupa `7.679` tokens (profundidad máx. 4, 1 `enum` / 5 valores). Herramientas de adjuntos, restricciones, comentarios, plantillas, historial y etiquetas cargan todas al inicio aunque solo quieras leer un documento de diseño.
3. **El multiplicador Jira + Confluence:** Ejecutar `mcp-atlassian` con Jira y Confluence habilitados monta `63 + 35 = 98` herramientas (`36.274` tokens/turno), superando el límite de 40 herramientas de Cursor en casi 2,5×.

### Las 5 herramientas más pesadas en `sooperset/mcp-atlassian` (modo Confluence)

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | Guía de formato de contenido, reglas de padre/espacio + envoltorio `outputSchema`/`_meta` |
| `confluence_update_page` | **818** | 474 | Avisos de incremento de versión, banderas de edición menor y notas de formato |
| `confluence_upload_attachment` | **785** | 277 | Instrucciones multipart/ruta de archivo y metadatos (`-64,7 %` al minificar) |
| `confluence_get_attachments` | **699** | 244 | Descripciones de paginación/filtro más envoltorio `outputSchema` y `_meta` |
| `confluence_search` | **644** | 165 | Ejemplos de sintaxis CQL en prosa (`-74,4 %` al retirar docstrings y metadatos) |

---

## Riesgos de sobrecarga de respuesta en Capa 2 (`tools/call`)

Las wikis empresariales de Confluence conllevan riesgos severos en Capa 2 una vez invocadas las herramientas:

1. **Formato de almacenamiento XHTML e inflación por macros (`confluence_get_page`):** Las páginas de Confluence almacenan diseños ricos, macros de listas Jira, insignias de estado, tablas HTML anchas y marcas de comentarios en línea en verboso formato XHTML Storage. Un único RFC de arquitectura supera con facilidad `25KB–60KB`.
2. **Volcados recursivos de árbol y diferencias (`confluence_get_space_page_tree`, `confluence_get_page_history`, `confluence_get_page_diff`):** Recuperar todo el árbol de páginas de un espacio o un historial de múltiples revisiones inunda el historial de conversación con cientos de IDs de página, cadenas de ancestros y fragmentos HTML de diferencias.

**Mitigaciones prácticas en Capa 2:**
- Pasa `include_content=false` en llamadas de árbol o búsqueda mientras identificas los IDs de página objetivo.
- Pagina estrictamente `confluence_get_attachments` y `confluence_get_comments`, e inspecciona `confluence_get_page_children` de forma incremental en lugar de volcar árboles enteros.
- Mantén activa la barrera de truncamiento `>16KB` de `mcp-diet` (o Atlassian `mcp-compressor --shrinkfit` a >20k chars) para que páginas XHTML llenas de macros no desborden el historial.

---

## Comparativa de 6 soluciones para reducir tokens MCP

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local; preserva la caché de prompts de Claude |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70–97 % menos en esquema inicial | Núcleo Rust; paquetes Python / TS / Rust + CLI | Soporte nativo Streamable HTTP/OAuth + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Cuarentena contra Tool Poisoning Attack (TPA) y escaneo SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Pasarela Docker / Node.js + BD + Web GUI | Aísla servidores wiki de Atlassian de los workspaces de código |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40–80 %+ en salidas JSON verbosas | Proxy `stdio` transparente Python `terse-mcp` | Compresión estructural sin pérdida en listas JSON de búsqueda/adjuntos |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **97,2 %** en Confluence (`13.784 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms` sin deps + tope `16KB` + `token-autopsy` |

### `mcp-compressor` frente a `hardfence mcp-diet` para Confluence

Atlassian Labs creó `mcp-compressor` precisamente pensando en catálogos empresariales extensos como Confluence y Jira, por lo que esta comparativa resulta especialmente nítida:

- **Elige Atlassian `mcp-compressor`** si te conectas a **Atlassian Cloud / Rovo mediante Streamable HTTP, SSE u OAuth remoto**, o si quieres compresión multinivel respaldada por Rust más truncamiento recuperable `--shrinkfit` (>20.000 chars) tanto en endpoints locales como remotos.
- **Elige `hardfence` (`mcp-diet` + `token-autopsy`)** si ejecutas `sooperset/mcp-atlassian` en local sobre `stdio`, prefieres cero binarios o dependencias externas (Python 3.11+ stdlib puro), necesitas plegado del **97,2 %** (`13.784 → 387` tok/turno) junto al resto de tus MCPs locales y buscas análisis forense offline con `token-autopsy`. **Compromisos honestos:** hoy `mcp-diet` es solo **`stdio`** (sin Web GUI, sin proxy remoto Streamable HTTP ni OAuth), requiere **Python 3.11+** y aplica una barrera dura de truncamiento `>16KB` en lugar de codificación sin pérdida al estilo de Terse.
- **Las otras 4 opciones:** **Anthropic Tool Search (`defer_loading`)** encaja con usuarios exclusivos de Claude; **`mcpproxy-go`** añade cuarentena TPA para catálogos mixtos de terceros; **MetaMCP** mantiene Confluence fuera de perfiles puros de programación vía Web GUI; **Terse** se empareja aguas abajo si consultas grandes arreglos CQL estructurados (teniendo en cuenta que reduce estructuras JSON mejor que bloques XHTML completos, y por sí solo deja intactos los `13.784` tokens de Capa 1).

---

## Autoauditoría CLI en 60 segundos y guía de acción

Mide tu peso local de esquema `mcp-atlassian` (solo Confluence o Jira + Confluence) sin conexión:

```bash
# 1. Mide el peso de esquema de mcp-atlassian sin conexión
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días por sobrecarga de esquema vs. volcados XHTML
uvx hardfence autopsy --days 7
```

1. **Acción en Capa 1:** Pliega `mcp-atlassian` mediante `mcp-diet` (`387` tok/turno), `mcp-compressor` (para Streamable HTTP/OAuth) o Claude `defer_loading`.
2. **Acción en Capa 2:** Usa `include_content=false` en búsquedas y árboles y mantén activos los límites de respuesta (`16KB` o `--shrinkfit`) al abrir páginas cargadas de macros.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué minificar Confluence MCP recorta el 54,0 % (13.784 → 6.345) antes incluso del plegado?
`sooperset/mcp-atlassian` está construido con FastMCP, que adjunta `outputSchema` (`1.152` tokens), `_meta.fastmcp.tags` (`855` tokens), `annotations` (`556` tokens) y `title` (`174` tokens) a las 35 herramientas —sumando **2.737 tokens (19,9 %)** de puro ruido de envoltorio— más `2.109` tokens de prosa instructiva. Plegar mediante `mcp-diet` llega aún más lejos, recortando el **97,2 %** hasta **387 tokens/turno**.

### 2. ¿Qué pasa si activo tanto Confluence como Jira en `mcp-atlassian`?
El número de herramientas salta de 35 (`13.784` tokens) a **98 herramientas (`36.274` tokens/turno)**, rompiendo el límite de 40 herramientas de Cursor salvo que pase por un proxy de plegado BM25 como `mcp-diet`, `mcp-compressor` o `mcpproxy-go`.

### 3. ¿Debo elegir Atlassian `mcp-compressor` o `hardfence mcp-diet` para Confluence?
Usa **`mcp-compressor`** si te conectas a servidores remotos Atlassian Streamable HTTP/OAuth o necesitas `--shrinkfit` recuperable (>20k chars). Usa **`hardfence mcp-diet`** si ejecutas `uvx mcp-atlassian` localmente sobre `stdio`, prefieres cero dependencias externas en Python 3.11+ y quieres diagnóstico unificado de sesiones con `token-autopsy`.

### 4. ¿Por qué llamadas individuales a `confluence_get_page` siguen consumiendo tantos tokens tras plegar esquemas?
Confluence devuelve formato XHTML Storage sin procesar con etiquetas de maquetación, macros de Jira/estado incrustadas y grandes tablas HTML. Acota siempre primero las búsquedas CQL (`include_content=false`) y mantén activado el truncamiento de `16KB` para frenar volcados gigantes.

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pares de conocimiento y colaboración:** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **Directorio:** [Índice de benchmarks](../index.md)
