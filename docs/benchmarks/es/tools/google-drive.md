# Benchmark de tokens de Google Drive MCP (`piotr-agier/google-drive-mcp`): 42.764 tokens, paquete de 131 herramientas y esquemas alias duplicados

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [简体中文](../../zh-CN/tools/google-drive.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Instalar `piotr-agier/google-drive-mcp` (`@piotr-agier/google-drive-mcp@2.14.1`) esperando un explorador ligero de archivos depara una sorpresa inmediata: registra **131 herramientas** que consumen **42.764 tokens/turno** en el Turno 1. Extraer y analizar su definición completa de `createMcpServer()` revela **tres antipatrones acumulativos**: un paquete de cinco productos de Google Workspace disfrazado de Drive, esquemas alias duplicados literalmente y un número de herramientas que supera silenciosamente tanto el límite de 40 herramientas de Cursor como el límite duro de 128 funciones de OpenAI.

---

## Fuente de datos y métricas clave

| Métrica | Valor extraído | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | `piotr-agier/google-drive-mcp` (commit `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`, npm `@piotr-agier/google-drive-mcp@2.14.1`, `createMcpServer()` vía `InMemoryTransport`) |
| **Herramientas expuestas** | **131** | Supera el tope de 40 herramientas de Cursor (3,3×) y el límite duro de 128 funciones de OpenAI |
| **Huella de esquema sin procesar (Capa 1)** | **42.764 tokens / turno** | Promedio de **326 tokens / herramienta** (`34.754` en `inputSchema`, `5.597` en `description`) |
| **Huella tras minificación (`minify_tool_schema()`)** | **29.624 tokens / turno** | La minificación ahorra `-30,7 %`, pero deja casi 30.000 tokens iniciales |
| **Huella plegada (`hardfence mcp-diet`)** | **387 tokens / turno** | **Reducción del 99,1 %** en Capa 1 (ahorra `42.377` tokens/turno) |
| **Etiquetas principales de sobrecarga** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Profundidad máxima `9`; `75` enumeraciones (`294` valores `enum`) |

---

## Diagnóstico de esquema en Capa 1: 3 antipatrones acumulativos

Inspeccionar las 131 definiciones de herramientas extraídas de `piotr-agier/google-drive-mcp` explica por qué `google-drive` es uno de los servidores individuales más pesados de toda la categoría de oficina y SaaS:

1. **Cinco productos de Workspace empaquetados en un solo servidor (131 herramientas):** Bajo el nombre `google-drive`, el paquete monta **Google Drive (30 herramientas)**, **Google Docs (36 herramientas)**, **Google Sheets (34 herramientas)**, **Google Slides (25 herramientas)** y **Google Calendar (6 herramientas)**. Pedirle a un agente que busque un PDF en Drive inyecta simultáneamente 34 esquemas de formato de hojas de cálculo y 25 esquemas de maquetación de diapositivas en el Turno 1.
2. **Esquemas alias literalmente duplicados (`~3.656` tokens por una sola operación):** Varios alias de conveniencia vuelven a registrar exactamente el mismo esquema gigante en lugar de compartir u ocultar nombres obsoletos:
   - `formatGoogleDocParagraph` (**1.793** tokens) se documenta explícitamente como `"Alias for applyParagraphStyle"` (**1.863** tokens): ambos duplican exactamente el mismo `inputSchema` de formato de párrafo con 28 propiedades y 8 enumeraciones (`34` valores).
   - `formatGoogleDocText` (**648** tokens) duplica a `applyTextStyle`, y `addSheet` (**160** tokens) envuelve explícitamente a `addSpreadsheetSheet`.
3. **Desbordamiento silencioso de límites de cliente (topes de 40 herramientas y 128 funciones):** Con **131 herramientas**, conectar `piotr-agier/google-drive-mcp` de forma nativa infringe el límite de 128 funciones de la API de OpenAI incluso antes de añadir un segundo servidor, y multiplica por más de 3× la recomendación de 40 herramientas de Cursor.

### Las 5 herramientas más pesadas en `piotr-agier/google-drive-mcp`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1.863** | 1.412 | 28 propiedades de alineación, bordes y sombreado de Docs + 8 enumeraciones (34 valores) |
| `formatGoogleDocParagraph` | **1.793** | 1.412 | Alias duplicado exacto de `applyParagraphStyle` con idéntico `inputSchema` |
| `styleDocTable` | **1.433** | 1.061 | Estructuras anidadas de relleno de celda, color RGB de bordes y rangos de tabla |
| `updateGoogleSheetIfUnchanged` | **1.083** | 414 | Instrucciones de verificación condicional más matrices A1 de actualización de celdas |
| `getGoogleSheetCells` | **756** | 407 | Especificaciones de rangos A1 múltiples, modos de renderizado e interruptores de cuadrícula |

---

## Riesgos de sobrecarga de respuesta en Capa 2 (`tools/call`)

Cuando un agente empieza a leer documentos u hojas de cálculo de Workspace, las cargas útiles de Capa 2 escalan con rapidez:

- **Explosiones por celda en hojas de cálculo (`getGoogleSheetCells`):** Devolver cuadrículas formateadas incluye coordenadas A1, fórmulas, `formattedValue` y estructuras de estilo para cada celda en rangos amplios, superando fácilmente `20KB–80KB` en hojas operativas.
- **Árboles JSON completos de documentos y presentaciones (`getGoogleDocContent`, `getGoogleSlidesContent`):** Extraer cargas de Docs o Slides sin paginación vuelca árboles de elementos estructurales, estilos en línea y notas del orador a la transcripción.
- **Recorridos de Drive sin límite (`listFolder`, `search`):** Consultas amplias sin filtros estrictos de `pageSize` o `query` devuelven cientos de registros de archivos con arreglos de propietarios y permisos.

**Mitigaciones prácticas en Capa 2:**
- Usa lectores paginados de documentos (`readGoogleDocPaginated` / `getGoogleDocContentPaginated`) y rangos A1 acotados (`Sheet1!A1:F50`) en Sheets.
- Pasa consultas `q` estrechas y límites `pageSize` pequeños en `listFolder` y `search`.
- Mantén activa la barrera de truncamiento `>16KB` de `mcp-diet` (o apila **Terse** al procesar arreglos repetitivos de filas de Sheets).

---

## Comparativa de 6 soluciones para reducir tokens MCP

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 procesos extra | Carga perezosa nativa en Anthropic para catálogos enormes |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70–97 % menos en esquema inicial | Núcleo Rust; paquetes Python / TS / Rust + CLI | Compresión multicliente + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Supera límites de 40/128 herramientas + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de interruptores/división | Pasarela Docker / Node.js + BD + Web GUI | Interruptores por herramienta para desactivar Docs/Slides manualmente |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40–80 %+ en salidas JSON verbosas | Proxy `stdio` transparente Python `terse-mcp` | Compresión sin pérdida `__terse_table__` en `getGoogleSheetCells` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **99,1 %** en Google Drive (`42.764 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Colapsa 131 herramientas a 2 metaherramientas (`387` tok) + tope `16KB` + auditoría |

### Compromisos al desplegar con Google Drive MCP

- **Anthropic Tool Search (`defer_loading`):** Recorta el desorden inicial dentro de Claude Code, aunque deja desprotegidos a Cursor y a los clientes compatibles con OpenAI de 128 herramientas.
- **Atlassian `mcp-compressor`:** Gran proxy multiplataforma; colapsa la superficie de 131 herramientas detrás de `get_tool_schema` + `invoke_tool` y añade `--shrinkfit` (>20k chars) para lecturas grandes de Sheets.
- **`mcpproxy-go`:** Resuelve explícitamente los límites duros de 40 herramientas en Cursor y 128 funciones en OpenAI mediante recuperación BM25, a la vez que pone en cuarentena descripciones de herramientas no confiables.
- **MetaMCP:** Su interfaz de interruptores por herramienta resulta práctica si deseas apagar de forma permanente las 25 herramientas de Slides y las 6 de Calendar en la pasarela, aunque para las 100 herramientas restantes de Drive/Docs/Sheets seguirás necesitando plegado perezoso BM25.
- **Terse:** Muy valioso aguas abajo cuando `getGoogleSheetCells` o `listFolder` devuelven arreglos JSON tabulares repetitivos, pero inútil por sí solo frente al desbordamiento inicial de `42.764` tokens en Turno 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa las 131 herramientas en `mcp_discover` + `mcp_invoke` (**387 tokens/turno, -99,1 %**), resolviendo tanto el gasto de tokens como el límite de 40/128 herramientas en un único envoltorio `stdio` sin dependencias. **Compromisos honestos:** hoy es solo **`stdio`** (sin Web GUI, sin proxy remoto Streamable HTTP ni OAuth), exige **Python 3.11+** y aplica un límite duro de respuesta `>16KB` con pistas de paginación en lugar de codificación sin pérdida al estilo de Terse.

---

## Autoauditoría CLI en 60 segundos y guía de acción

Comprueba si tu servidor de Google Drive ya supera los 40k tokens o rompe los límites de herramientas de tu cliente:

```bash
# 1. Mide el peso exacto en Turno 1 de tus servidores stdio locales (sin red)
uvx hardfence mcp-audit

# 2. Separa fallos de caché de 42.764 tokens de cargas grandes de Sheets/Docs
uvx hardfence autopsy --days 7
```

1. **Corrección obligatoria en Capa 1:** Pliega `piotr-agier/google-drive-mcp` detrás de `mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` o Claude `defer_loading`.
2. **Higiene en Capa 2:** Pagina siempre las lecturas de Docs y acota los rangos A1 en Sheets; apila **Terse** si extraes cuadrículas amplias sin pérdida.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué Google Drive MCP registra 131 herramientas y 42.764 tokens?
`piotr-agier/google-drive-mcp` es en realidad una suite de 5 productos de Workspace: empaqueta Drive (30), Docs (36), Sheets (34), Slides (25) y Calendar (6) en un único servidor, e incluso duplica esquemas gigantes bajo nombres alias como `formatGoogleDocParagraph` (`1.793` tok) frente a `applyParagraphStyle` (`1.863` tok).

### 2. ¿Por qué `piotr-agier/google-drive-mcp` falla o descarta herramientas en OpenAI y Cursor?
Con **131 herramientas**, supera silenciosamente el límite duro de 128 funciones de la API de OpenAI y desborda el techo de 40 herramientas de Cursor. Plegarlo detrás de un proxy de 2 herramientas como `hardfence mcp-diet` (`387` tok/turno) o `mcpproxy-go` hace que las 131 capacidades sean descubribles por BM25 exponiendo solo de 2 a 5 herramientas al modelo.

### 3. ¿La minificación de esquemas soluciona Google Drive MCP?
La minificación (`minify_tool_schema()`) recorta un **-30,7 %** (`42.764 → 29.624` tokens), pero **las 131 herramientas siguen registradas**, dejando ~30k tokens iniciales y manteniendo roto el límite de 128 funciones. Se necesita plegado perezoso en Capa 1 (**-99,1 %** hasta `387` tokens).

### 4. ¿Cómo se compara Google Drive MCP con Gmail MCP?
`piotr-agier/google-drive-mcp` explota por dispersión multiproducto de 131 herramientas (`42.764` tokens, media de `326`/herramienta), mientras que [Gmail MCP](../tools/gmail.md) (`14` herramientas = `14.167` tokens, media de `1.012`/herramienta) se infla por docstrings de 7.500 chars y uniones `anyOf` de Pydantic. Ambos logran ahorros del >97 %–99 % al plegarse detrás de `mcp-diet`.

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pares de colaboración y documentos:** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **Directorio:** [Índice de benchmarks](../index.md)
