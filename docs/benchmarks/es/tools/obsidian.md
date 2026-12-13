# Benchmark de tokens de Obsidian MCP (`mcp-obsidian`): 2.714 tokens sin procesar, prosa JsonLogic y barreras para bóvedas

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [简体中文](../../zh-CN/tools/obsidian.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

`mcp-obsidian` es el servidor dedicado de base de conocimiento más ligero de este benchmark: **15 herramientas** que suman **2.714 tokens/turno**, promediando apenas **181 tokens por herramienta**. Sin embargo, su desglose interno revela un antipatrón clásico de MCP: casi **un tercio (30,7 %)** de su esquema consiste en prosa instructiva, incluido un único tutorial de JsonLogic + `glob` que infla `obsidian_complex_search` hasta **575 tokens** antes de que la minificación lo colapse a **73**. Mientras tanto, los volcados completos de archivos de la bóveda representan un riesgo en Capa 2 mucho mayor que el propio esquema del Turno 1.

---

## Fuente de datos y métricas clave

| Métrica | Valor medido | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | `mcp_probe.probe_server`: `OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **Herramientas expuestas** | **15** | Conjunto completo `obsidian_*` de Local REST API |
| **Huella de esquema sin procesar (Capa 1)** | **2.714 tokens / turno** | Promedio de **181 tokens / herramienta** (media más baja en bases de conocimiento) |
| **Huella tras minificación (`minify_tool_schema()`)** | **1.789 tokens / turno** | Caída del **-34,1 %** principalmente al retirar docstrings verbosos |
| **Huella plegada (`hardfence mcp-diet`)** | **387 tokens / turno** | **Reducción del 85,7 %** en Capa 1 (ahorra `2.327` tokens/turno) |
| **Etiqueta principal de sobrecarga** | `Verbose prose` | `832` de `2.714` tokens (**30,7 %**) residen en texto `description` |

---

## Diagnóstico de esquema en Capa 1: por qué `obsidian_complex_search` cae un 87,3 % al minificar

Comparar `mcp-obsidian` frente a adaptadores pesados basados en OpenAPI como [Notion MCP](../tools/notion.md) (`23.921` tokens, 93,8 % en `inputSchema`) muestra por qué la sobrecarga de esquemas varía radicalmente entre servidores de conocimiento:

- **La prosa domina las herramientas más pesadas:** Entre las 15 herramientas, `inputSchema` consume `1.552` tokens (profundidad máxima 4, apenas 5 bloques `enum` / 18 valores) con cero ruido de envoltorios `outputSchema` o `_meta`. En cambio, `832` tokens (**30,7 %**) viven dentro de cadenas `description`.
- **El caso atípico de `obsidian_complex_search`:** `obsidian_complex_search` acapara **575 tokens sin procesar** (el 21,2 % de todo el servidor) únicamente porque su descripción incrusta un manual de ~301 tokens explicando operadores JsonLogic `var`/`glob` y ejemplos. Cuando el minificador de esquemas de `hardfence` retira la prosa no esencial, `obsidian_complex_search` cae de **575 → 73 tokens (-87,3 %)**.

### Las 5 herramientas más pesadas en `mcp-obsidian`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | Instrucciones largas de sintaxis JsonLogic + `glob` incrustadas en `description` |
| `obsidian_patch_content` | **352** | 228 | Enumeraciones de destino para título/bloque/frontmatter y banderas de operación |
| `obsidian_search_by_tag` | **215** | 111 | Explicación de sintaxis de búsqueda por etiquetas más pistas opcionales de límite/formato |
| `obsidian_put_content` | **200** | 118 | Semántica de sobrescritura de archivos y reglas de normalización de rutas en docstring |
| `obsidian_get_periodic_note` | **184** | 147 | Enumeración de periodo (`daily`, `weekly`, `monthly`, `quarterly`, `yearly`) y metadatos |

*(Herramientas ligeras de lectura como `obsidian_list_files_in_vault` con `59` tokens y `obsidian_get_file_contents` con `89` tokens permanecen limpias y pequeñas.)*

---

## Riesgos de sobrecarga de respuesta en Capa 2 (`tools/call`)

Para los usuarios de Obsidian, **las respuestas en tiempo de ejecución de Capa 2 son el verdadero destructor de contexto**, a menudo órdenes de magnitud mayores que el esquema de `2.714` tokens del Turno 1:

1. **Listados de bóveda sin límite (`obsidian_list_files_in_vault`):** Las bóvedas personales o de equipo suelen alojar entre **2.000 y 10.000+ notas Markdown**, lienzos Excalidraw y adjuntos. Invocar `obsidian_list_files_in_vault` vuelca todo el arreglo de rutas al historial en el Turno 2 y lo reenvía en cada turno posterior.
2. **Concatenación de múltiples notas (`obsidian_batch_get_file_contents`):** Recuperar un lote de 10–20 notas concatena cuerpos Markdown completos más frontmatter YAML, bloques incrustados y tablas en una sola carga útil de `30KB–100KB+`.

**Mitigaciones prácticas en Capa 2:**
- Usa `obsidian_list_files_in_dir` acotado a una carpeta concreta (`dirpath`) en lugar de `obsidian_list_files_in_vault`.
- Revisa `obsidian_get_frontmatter` o fragmentos de `obsidian_simple_search` *antes* de invocar `obsidian_batch_get_file_contents`.
- Apóyate en la **barrera determinista de truncamiento `>16KB`** de `mcp-diet` para que un listado accidental de toda la bóveda nunca sature tu ventana de contexto.

---

## Comparativa de 6 soluciones para reducir tokens MCP

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local dentro del ecosistema Claude |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70–97 % menos en esquema inicial | Núcleo Rust; paquetes Python / TS / Rust + CLI | Compresión multinivel + `--shrinkfit` (>20k chars) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Cuarentena contra Tool Poisoning Attack (TPA) y escaneo SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Pasarela Docker / Node.js + BD + Web GUI | Separa visualmente servidores PKM/escritura de stacks de programación |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40–80 %+ en salidas JSON verbosas | Proxy `stdio` transparente Python `terse-mcp` | Serialización estructural sin pérdida en arreglos JSON de búsqueda |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **85,7 %** en Obsidian (`2.714 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms` sin deps + barrera `16KB` de bóveda + `token-autopsy` |

### Compromisos al desplegar con `mcp-obsidian`

- **Anthropic Tool Search (`defer_loading`):** Funciona sin fricciones si solo ejecutas Claude Code sobre tu bóveda, aunque pierdes portabilidad entre Cursor o Codex CLI y no cuentas con un tope `16KB` para listados gigantes.
- **Atlassian `mcp-compressor`:** Gran elección multiplataforma, y su bandera `--shrinkfit` complementa muy bien a `mcp-obsidian` al capturar volcados de notas >20k chars (especialmente si además conectas servidores HTTP remotos).
- **`mcpproxy-go`:** Útil si `mcp-obsidian` convive en un catálogo `.mcp.json` grande y no confiable donde quieras cuarentena TPA, aunque un demonio en Go puede resultar pesado para un flujo ligero en bóveda local.
- **MetaMCP:** Forma limpia de apagar un workspace `"Obsidian Writing"` mientras programas, aunque dentro de ese workspace los `2.714` tokens permanecen cargados sin descubrimiento perezoso.
- **Terse:** Ayuda moderada sobre texto Markdown sin formato (`obsidian_get_file_contents`), mayor eficacia en arreglos JSON estructurados de `obsidian_simple_search` / `obsidian_list_files_in_vault`; deja intactos los `2.714` tokens de Capa 1 salvo que se apile bajo un plegador de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Pliega `mcp-obsidian` (`2.714 → 387`, **85,7 %**) dentro del micronúcleo compartido junto a servidores más pesados y protege contra volcados desbocados mediante su barrera de truncamiento `>16KB`. **Compromisos honestos:** hoy es solo **`stdio`** (sin Web UI ni proxy HTTP/OAuth), exige **Python 3.11+** y trunca respuestas `>16KB` con pistas de paginación en lugar de codificación sin pérdida al estilo de Terse.

---

## Autoauditoría CLI en 60 segundos y guía de acción

Mide tu peso real de esquema en Turno 1 para Obsidian y el resto de servidores sin conexión:

```bash
# 1. Mide el peso de esquema de Obsidian junto a otros servidores (sin red)
uvx hardfence mcp-audit

# 2. Comprueba si sesiones previas gastaron más en esquemas o en obsidian_batch_get_file_contents
uvx hardfence autopsy --days 7
```

- **¿Ejecutas `mcp-obsidian` en solitario?** `2.714` tokens es relativamente ligero; prioriza la disciplina en Capa 2 (alcance por `dirpath`, vistas previas con `obsidian_get_frontmatter` y topes `>16KB`).
- **¿Convive con servidores de código, navegador o vídeo?** Pliega todo el stack `.mcp.json` con `mcp-diet` (`387` tok/turno) o `defer_loading` para que las herramientas inactivas de Obsidian tengan coste marginal cero en el Turno 1.

---

## Preguntas frecuentes (FAQ)

### 1. Con solo 2.714 tokens, ¿debería molestarme en plegar `mcp-obsidian`?
En aislamiento completo, 2.714 tokens es manejable frente a [Notion MCP](../tools/notion.md) (`23.921` tokens) o [Google Drive MCP](../tools/google-drive.md) (`42.764` tokens). Sin embargo, la mayoría de usuarios PKM mantienen Obsidian montado junto a servidores de programación, navegador y memoria: plegarlo en un proxy compartido `mcp-diet` de **387 tokens** elimina el 100 % de su coste marginal inicial y añade una barrera vital de `16KB` contra volcados completos de la bóveda.

### 2. ¿Por qué `obsidian_complex_search` pasa de 575 a 73 tokens al minificar?
Casi toda su huella procede de una explicación en prosa de ~301 tokens sobre operadores JsonLogic y `glob` dentro de `description`. En cuanto `hardfence` retira ejemplos verbosos y recorta `description`, solo queda la firma estructural compacta de 73 tokens.

### 3. ¿Qué herramienta de Obsidian MCP provoca los peores picos de contexto a mitad de sesión?
`obsidian_list_files_in_vault` en bóvedas grandes (miles de rutas) y `obsidian_batch_get_file_contents` al recuperar decenas de notas Markdown completas a la vez. Acota siempre a subdirectorios (`obsidian_list_files_in_dir`) e inspecciona primero el frontmatter.

### 4. ¿Cómo se compara `mcp-obsidian` con `gbrain` en eficiencia de tokens?
`mcp-obsidian` usa menos tokens en el Turno 1 (`2.714` entre 15 herramientas frente a los `3.471` en 9 herramientas de [GBrain MCP](../tools/gbrain.md)), principalmente porque Obsidian pasa rutas Markdown y texto simples en vez de árboles de `parameters` profundamente anidados para entidades y afirmaciones (`85,4 %` de la huella de GBrain).

---

## Benchmarks relacionados y navegación

- **Tabla maestra insignia:** [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativa de categoría:** [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pares de conocimiento:** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **Directorio:** [Índice de benchmarks](../index.md)
