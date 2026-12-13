# Benchmark de tokens de Gmail MCP (`taylorwilsdon/google_workspace_mcp`): auditoría de 14.167 tokens/turno y análisis de `anyOf` en Pydantic

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [简体中文](../../zh-CN/tools/gmail.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Integrar Gmail en un flujo de IA mediante `taylorwilsdon/google_workspace_mcp` (`gmail/*.py`) otorga a Claude Code, Cursor, Codex CLI o Antigravity acceso directo a búsqueda en bandeja de entrada, lectura de mensajes e hilos, inspección por lotes, creación de borradores, envío de correos, adjuntos, etiquetas y filtros.

Incluso aislado en sus **14 herramientas de Gmail** (sin montar Calendar, Docs ni Drive de la misma suite), el módulo de Gmail consume **14.167 tokens por turno**, una media de **1.012 tokens por herramienta**. Sorprendentemente, **el 52,9 % de todo ese presupuesto** procede de apenas dos herramientas de redacción repletas de manuales docstring de varias páginas y código repetitivo `anyOf` anulable de Pydantic.

---

## Fuente de datos y métricas clave

| Métrica | Valor | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído directamente de las definiciones Python FastMCP del repositorio |
| **Repositorio objetivo** | `taylorwilsdon/google_workspace_mcp` | Commit `519111dd6ab9e25c210827065185b0485f84ca4d` (`gmail/*.py`) |
| **Herramientas expuestas** | **14** | Subconjunto Gmail de `google_workspace_mcp` (búsqueda, lectura, lotes, redacción, etiquetas, filtros) |
| **Coste de esquema sin procesar (Turno 1)** | **14.167 tok/turno** | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Promedio por herramienta** | **1.012 tok/herramienta** | Promedio por herramienta más alto entre las 5 herramientas de mensajería y CRM auditadas aquí |
| **Coste tras minificación (`minify_tool_schema()`)** | **3.890 tok/turno** | `-72,5 %` inmediato al eliminar docstrings masivos y ruido `anyOf` |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 97,3 %** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose`, `Deep schemas` | Descripciones superiores = `8.401` tok (`59,3 %`); `50` bloques `anyOf` (`44` anulables `T \| None`) |

---

## Anatomía de Capa 1: docstrings de redacción de 7.500 tokens y 44 uniones `anyOf` anulables

Al inspeccionar los JSON Schemas extraídos de `gmail/*.py` emergen dos mecanismos acumulativos en Capa 1 que empujan un servidor de 14 herramientas por encima de 14k tokens:

1. **Concentración de docstrings en dos herramientas (`59,3 %` en `description` de nivel superior):** Las cadenas `description` de nivel superior consumen **8.401 de 14.167 tokens (59,3 %)**, mientras que `inputSchema` ocupa **5.247 tokens** entre 112 propiedades y 13 enumeraciones (37 valores). Solo dos herramientas —`draft_gmail_message` (**3.899 tokens sin procesar**, descripción de **7.667 chars**) y `send_gmail_message` (**3.601 tokens sin procesar**, descripción de **7.442 chars**)— acaparan **7.500 tokens (el 52,9 % de todo el servidor)** al incrustar reglas completas de formato HTML, manejo de firmas, encabezados de respuesta de hilos y ejemplos de uso directamente en sus docstrings.
2. **Inflación de esquema `anyOf` `T | None` de Pydantic:** En las 14 herramientas, FastMCP/Pydantic emite **50 bloques de unión `anyOf`**, de los cuales **44 son simples envoltorios anulables `Optional[T]` (`T | None`)** (`anyOf: [..., {"type": "null"}]`). Solo `draft_gmail_message` contiene **17 bloques `anyOf`** y `send_gmail_message` contiene **13**, elevando el anidamiento del esquema a **profundidad 5–7**.

### Las 5 herramientas más pesadas en `taylorwilsdon/google_workspace_mcp` (`gmail/`)

| Puesto | Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3.899** | 1.004 | Manual docstring de 7.667 chars + 17 bloques anulables `anyOf` de Pydantic |
| 2 | `send_gmail_message` | **3.601** | 796 | Manual docstring de 7.442 chars + 13 bloques anulables `anyOf` de Pydantic |
| 3 | `get_gmail_message_content` | **1.395** | 347 | Guía extensa de extracción HTML vs. texto plano y parámetros de formato |
| 4 | `get_gmail_thread_content` | **721** | 211 | Opciones de formato de carga de hilo y docstrings de parámetros |
| 5 | `manage_gmail_label` | **668** | 259 | Enumeraciones de acción de etiqueta (`create`/`update`/`delete`), visibilidad y docs |

Dado que la prosa domina en `gmail/`, la minificación de esquemas por sí sola baja el servidor de **14.167 → 3.890 tokens (`-72,5 %`)**, y el plegado perezoso tras `hardfence mcp-diet` lo comprime hasta **387 tokens/turno (`-97,3 %`)**.

---

## Riesgos de Capa 2: cascadas HTML de cadenas de respuesta y endpoints por lotes sin límites

Cuando el agente comienza a leer tu bandeja de entrada, la **Capa 2 (`tools/call`)** eclipsa rápidamente el coste de 14k en Capa 1:

1. **Cascadas HTML en lotes e hilos (`get_gmail_messages_content_batch`, `get_gmail_threads_content_batch`, `get_gmail_thread_content`):** Obtener hilos o lotes de mensajes con `body_format="html"` o `"raw"` devuelve encabezados MIME completos, bloques `<style>` de boletines, marcado de seguimiento y cadenas de respuestas citadas repetidas en cada mensaje del hilo.
2. **Falta de límites de esquema en adjuntos y listas de metadatos (`get_gmail_attachment_content`, `list_gmail_labels`, `list_gmail_filters`):** Ninguna de esas tres herramientas define límites `page_size` o `format` en su `inputSchema`, y `get_gmail_attachment_content` puede volcar cargas decodificadas o base64 enormes directamente en el historial de la sesión.

### Reglas prácticas de higiene para Gmail

- **Prioriza texto y metadatos primero:** Llama a `get_gmail_message_content` con `format="metadata"` o `body_format="text"` antes de solicitar HTML o MIME sin procesar.
- **Evita barridos ciegos con `*_batch`:** Pagina `search_gmail_messages` con valores `page_size` pequeños e inspecciona mensajes individuales selectivamente en vez de volcar hilos de 20 mensajes en una sola llamada por lotes.
- **Protege las lecturas de adjuntos:** Nunca obtengas adjuntos grandes de forma incondicional; mantén habilitado un tope de truncamiento de respuesta de `16KB`.

---

## Comparativa de 6 soluciones para reducir tokens MCP

En una estación completa (donde 5 servidores residentes que suman **193 herramientas = 99.331 tok/turno** se pliegan a **387 tok/turno**, `-99,6 %`) o en una configuración de automatización de correo + CRM, seis soluciones reales abordan de forma distinta la sobrecarga de esquema y carga útil de Gmail:

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 proxies extra | Cero procesos proxy locales dentro de Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + tope opcional | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % menos en esquema inicial | Núcleo Rust + CLI Python / TS / Rust | Soporta `stdio`, Streamable HTTP, OAuth y `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio Go compilado + Web UI | Descubrimiento perezoso BM25 + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker + BD + Web GUI | Aislamiento visual de workspaces (p. ej., Email Ops vs. Dev) |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ (59,1 % en JSON de GitHub API) | Proxy transparente Python `terse-mcp` | Serialización sin pérdida `__terse_dict__`/`__terse_table__` en listas repetitivas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente MCP `stdio` | **97,3 %** en Gmail (`14.167 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms`, tope `16KB` para adjuntos/hilos y análisis forense offline |

### Análisis de soluciones y compromisos honestos

1. **Anthropic Tool Search (`defer_loading`):** Difiere `draft_gmail_message` y `send_gmail_message` dentro de Claude Code (~85 % de ahorro inicial). *Compromiso:* Limitado a Anthropic API / Claude Code; no protege Cursor ni Codex CLI y no limita volcados de hilos HTML.
2. **Atlassian Labs `mcp-compressor`:** Recorta docstrings verbosos en varios niveles de compresión y ofrece recuperación `--shrinkfit` (>20.000 chars) para cargas excesivas de `get_gmail_thread_content`. *Compromiso:* Requiere paquetes nativos compilados en Rust/PyO3/napi-rs y no ofrece análisis forense histórico de facturación.
3. **`mcpproxy-go`:** Útil al conectar Gmail junto a servidores de terceros no confiables porque su **cuarentena TPA** detecta descripciones modificadas y exige aprobación. *Compromiso:* Gestión más pesada de demonio en Go y sin compresión JSON sin pérdida en Capa 2.
4. **MetaMCP:** Te permite aislar `"Inbox & CRM"` de `"Code"` mediante espacios de nombres en su Web GUI. *Compromiso:* Requiere Docker/Node.js + base de datos y sigue cargando los 14.167 tokens de Gmail al inicio siempre que el workspace `"Inbox & CRM"` esté activo.
5. **Terse:** Comprime campos estructurados repetitivos en respuestas por lotes de Gmail y listas de etiquetas sin perder datos. *Compromiso:* Deja cargados en el Turno 1 los docstrings de redacción de 7.500 tokens salvo que se empareje con un plegador de Capa 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa las 14 herramientas de Gmail de **14.167 → 387 tokens/turno (-97,3 %)**, frena hilos HTML desbocados o cargas de `get_gmail_attachment_content` en `16KB` (`16.384` B) y te permite inspeccionar picos históricos de fallos de caché offline mediante `token-autopsy`. *Compromisos honestos:* Hoy es solo **`stdio`** (sin Web UI y sin proxy remoto Streamable HTTP ni OAuth), requiere **Python 3.11+** y aplica truncamiento duro `>16KB` en lugar de codificación sin pérdida al estilo de Terse.

---

## Guía de autoauditoría en 60 segundos y mitigación para Gmail

```bash
# 1. Mide el coste de esquema de Gmail y servidores MCP co-montados sin conexión
uvx hardfence mcp-audit

# 2. Comprueba si en los últimos 7 días dominaron cargas HTML o fallos de caché de prefijo
uvx hardfence autopsy --days 7
```

- **Saca el impuesto de redacción del Turno 1:** Pliega `taylorwilsdon/google_workspace_mcp` detrás de **`hardfence mcp-diet`** (o **`mcp-compressor`** / **`defer_loading`**) para que `draft_gmail_message` (`3.899` tok) y `send_gmail_message` (`3.601` tok) solo se carguen al redactar o enviar correo realmente.
- **Detén la hinchazón de hilos en Capa 2:** Fuerza `body_format="text"`, evita llamadas `*_batch` en hilos largos de boletines y mantén activa la barrera de respuesta de `16KB`.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué solo dos herramientas de Gmail consumen el 52,9 % de los tokens del servidor?
`draft_gmail_message` (`3.899` tok) y `send_gmail_message` (`3.601` tok) incrustan manuales de instrucciones de 7.400–7.600+ chars en sus docstrings más 30 envoltorios anulables combinados `anyOf: [..., {"type": "null"}]` de Pydantic. Juntas suman `7.500` de los `14.167` tokens sin procesar del servidor.

### 2. ¿Por qué la minificación recorta Gmail un 72,5 % mientras apenas reduce algunos servidores OpenAPI?
Porque el `59,3 %` (`8.401` tok) de Gmail MCP es prosa de nivel superior y `44` de sus `50` uniones `anyOf` son envoltorios anulables redundantes `T | None` —ambos elementos que `minify_tool_schema()` limpia con precisión (`14.167 → 3.890` tok)—. El plegado perezoso (`mcp-diet`) completa el camino hasta `387` tokens/turno (`-97,3 %`).

### 3. ¿Esta cifra de 14.167 tokens incluye Google Drive, Docs y Calendar de `google_workspace_mcp`?
No: `14.167` tokens cubre únicamente las **14 herramientas de Gmail** (`gmail/*.py`) en `taylorwilsdon/google_workspace_mcp`. Activar la suite completa multiservicio de Google Workspace multiplica aún más el coste inicial de esquema, haciendo todavía más crítico el plegado perezoso.

### 4. ¿Cómo evito que `get_gmail_thread_content` desborde mi ventana de contexto?
Pasa `body_format="text"` en lugar de `"html"` o `"raw"`, inspecciona primero mensajes individuales vía `get_gmail_message_content(format="metadata")` y ejecuta detrás de la protección de truncamiento `16KB` de `mcp-diet` (o Atlassian `--shrinkfit`).

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pares de mensajería y espacios de trabajo: [Slack MCP](../tools/slack.md) | [Feishu / Lark MCP](../tools/feishu-lark.md) | [Google Drive MCP](../tools/google-drive.md) | [Salesforce MCP](../tools/salesforce.md) | [HubSpot MCP](../tools/hubspot.md)
