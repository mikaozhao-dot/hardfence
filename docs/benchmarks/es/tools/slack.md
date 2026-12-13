# Benchmark de tokens de Slack MCP (`korotovsky/slack-mcp-server`): auditoría de esquema de 5.744 tokens/turno y comparativa de 6 herramientas de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [简体中文](../../zh-CN/tools/slack.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Conectar un agente de programación u operaciones directamente a Slack mediante `korotovsky/slack-mcp-server` convierte el historial de conversaciones en contexto de ingeniería consultable: clasificar hilos de incidentes, revisar menciones no leídas entre canales, resolver identificadores de usuario y publicar actualizaciones de estado sin salir de Claude Code, Cursor, Codex CLI o Antigravity.

Con **5.744 tokens sin procesar por turno** repartidos en **22 herramientas**, Slack MCP parece moderado frente a servidores de IDE o domótica que superan los 40.000 tokens. Sin embargo, cuando se monta junto con conectores de Jira, GitHub, DevTools o CRM, esos 5.744 tokens iniciales de esquema siguen acumulándose en cada arranque en frío y en cada fallo de caché; y además, sus cargas útiles de **Capa 2 (`tools/call`)** al buscar mensajes o descargar adjuntos pueden desbordar una ventana de contexto en apenas tres llamadas.

---

## Fuente de datos y métricas clave

| Métrica | Valor | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído de las definiciones en código fuente sin tokens de un espacio de trabajo Slack en vivo |
| **Repositorio objetivo** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524` (`pkg/server/server.go`) |
| **Herramientas expuestas** | **22** | Canales, conversaciones, reacciones, grupos de usuarios, elementos guardados y adjuntos |
| **Coste de esquema sin procesar (Turno 1)** | **5.744 tok/turno** | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Promedio por herramienta** | **261 tok/herramienta** | Impulsado por prosa instructiva en parámetros más que por anidamiento JSON profundo |
| **Coste tras minificación (`minify_tool_schema()`)** | **3.693 tok/turno** | `-35,7 %` mediante recorte por niveles de descripciones de parámetros |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 93,3 %** (micronúcleo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose` | `inputSchema` consume `4.224` tokens (**73,5 %** del total) |

---

## Anatomía de Capa 1: por qué `korotovsky/slack-mcp-server` cuesta 5.744 tokens

A diferencia de los servidores MCP generados desde OpenAPI empresariales que explotan mediante 15 niveles de anidamiento JSON o decenas de listas `enum`, `korotovsky/slack-mcp-server` tiene **cero `enum`**, **cero uniones `anyOf`**, **cero `annotations` MCP** y una profundidad máxima de `inputSchema` de apenas **3** entre **78 propiedades totales** (con 24 valores `default`).

En realidad, el coste de Capa 1 de Slack MCP proviene casi por completo de la **prosa instructiva a nivel de parámetro dentro de `inputSchema`**:

- Los campos `description` de nivel superior suman **1.110 tokens** (~50 tokens por herramienta), una cifra razonablemente concisa.
- Las descripciones de parámetros dentro de `inputSchema` elevan el bloque de esquema hasta **4.224 tokens (el 73,5 % de todo el servidor)**.
- Una sola herramienta, `conversations_search_messages`, incrusta **1.920 chars de texto descriptivo** repartidos en 12 parámetros de filtro (`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor` y `limit`), explicando en línea los prefijos de canal (`#general`), la resolución de mensajes directos y la sintaxis de fecha `YYYY-MM-DD`.

### Las 5 herramientas más pesadas en `korotovsky/slack-mcp-server`

| Puesto | Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 propiedades de búsqueda/filtro con 1.920 chars de ejemplos de sintaxis |
| 2 | `conversations_unreads` | **414** | 257 | Filtros de agregación multicanal (`include_messages`, `max_channels`, `max_messages_per_channel`) |
| 3 | `conversations_add_message` | **402** | 234 | Destino de canal/hilo, `payload` y reglas de `content_type` en markdown o texto |
| 4 | `conversations_replies` | **390** | 246 | Marca temporal `thread_ts`, `cursor` y semántica de paginación por rango |
| 5 | `channels_list` | **371** | 198 | Formato de cadena separada por comas `channel_types` y reglas de ordenación/cursor |

Observa cómo la minificación de esquemas por sí sola recorta `5.744 → 3.693` tokens (`-35,7 %`) al compactar descripciones de parámetros, mientras que el plegado perezoso tras `hardfence mcp-diet` rebaja la huella persistente del Turno 1 a **387 tokens/turno (`-93,3 %`)**.

---

## Riesgos de Capa 2: dónde quema contexto Slack a mitad de sesión

Aunque 5.744 tokens resulten manejables de forma aislada, las conversaciones de Slack generan una severa **sobrecarga de respuestas en Capa 2 (`tools/call`)** porque los registros de chat son verbosos, repetitivos y a menudo carecen de límites estrictos:

1. **Barridos de no leídos multicanal (`conversations_unreads`):** Cuando se activa `include_messages` con valores amplios en `max_channels` y `max_messages_per_channel` dentro de un espacio de trabajo activo, una sola llamada devuelve arreglos anidados de mensajes con campos repetidos (`user_id`, `username`, `channel`, `ts`, `thread_ts`) y metadatos de Block Kit.
2. **Volcados de hilos e historial (`conversations_search_messages`, `conversations_history`, `conversations_replies`):** Los canales de incidentes y bots de alertas CI emiten largos adjuntos JSON, trazas de pila y respuestas extensas. Cada salida de `tools/call` permanece en la transcripción y se reenvía en cada turno posterior hasta la compactación.
3. **Descargas de adjuntos sin límite (`attachment_get_data`):** La inspección del esquema extraído muestra que `attachment_get_data` no expone **ningún parámetro de paginación ni límite de bytes/tamaño** en su `inputSchema`, lo que implica que un archivo de registro grande o un CSV recuperado por ID de adjunto puede volcar decenas de kilobytes directamente al contexto del modelo.

### Reglas prácticas de higiene para Slack MCP

- **Acota las búsquedas al máximo:** Combina siempre `filter_in_channel`, `filter_date_after` y un `limit` pequeño (por ejemplo, `10`–`20`) en `conversations_search_messages` y `conversations_history`, paginando con `cursor` solo cuando sea indispensable.
- **Limita `conversations_unreads`:** Mantén `include_messages=false` para el triaje inicial o fija límites estrictos en `max_channels` y `max_messages_per_channel`.
- **Protege las lecturas de adjuntos:** Evita llamadas ciegas a `attachment_get_data` sin conocer el tamaño del archivo y aplica un tope de respuesta de `16KB` mediante una barrera de proxy o un serializador de Capa 2.

---

## Comparativa de 6 soluciones para reducir tokens MCP

Ya sea que Slack MCP esté montado junto a servidores de ingeniería pesados (en un stack de referencia de estación con 5 servidores que suman **193 herramientas = 99.331 tok/turno**, el plegado reduce los esquemas iniciales a **387 tok/turno**, una reducción del **99,6 %**) o emparejado con puentes de CRM y ofimática, seis herramientas reales resuelven distintas capas del problema:

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado en servidor (`defer_loading: true`), 0 proxies | Cero procesos locales adicionales y estabilidad nativa de prefijo de caché |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + tope opcional | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % menos en esquema inicial | Núcleo Rust + CLI Python / TS / Rust | Soporta `stdio`, Streamable HTTP, SSE, OAuth y `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Cuarentena contra Tool Poisoning Attack (TPA) y escaneo SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker + BD + Web GUI | Separación visual de espacios de trabajo (p. ej., Comms vs. BD de producción) |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ (59,1 % en JSON de GitHub API) | Proxy transparente Python `terse-mcp` | Compresión sin pérdida `__terse_dict__`/`__terse_table__` para listas de mensajes |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente MCP `stdio` | **93,3 %** en Slack (`5.744 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms`, barrera de respuesta `16KB` y análisis forense offline |

### Análisis de soluciones y compromisos honestos

1. **Anthropic Tool Search (`defer_loading`):** Marca herramientas MCP no esenciales con `defer_loading: true` para que Claude cargue esquemas de búsqueda o grupos de usuarios en Slack solo bajo demanda. *Compromiso:* Está limitado a la API de Anthropic y Claude Code; no se traslada a Cursor, Codex CLI ni Antigravity, y no comprime arreglos de mensajes Slack en Capa 2.
2. **Atlassian Labs `mcp-compressor`:** Envuelve `korotovsky/slack-mcp-server` detrás de `get_tool_schema` + `invoke_tool` con compresión ajustable y recuperación opcional `--shrinkfit` cuando `conversations_search_messages` supera los 20.000 chars. *Compromiso:* Depende de binarios nativos compilados en Rust/PyO3/napi-rs y carece de análisis forense offline de facturación de sesiones.
3. **`mcpproxy-go`:** Ejecuta un demonio en Go con descubrimiento BM25 y **cuarentena TPA**, útil si combinas Slack con servidores MCP comunitarios no confiables donde preocupe la inyección en mensajes o docstrings. *Compromiso:* El ciclo de vida del demonio resulta más pesado para un desarrollador individual y no realiza compactación JSON sin pérdida en Capa 2.
4. **MetaMCP:** Permite a los equipos aislar `"Comms & Support"` (Slack, Gmail, HubSpot) de `"Code & Infra"` mediante espacios de nombres en su Web GUI. *Compromiso:* Requiere contenedores Docker/Node.js más base de datos y **no** ejecuta plegado BM25 automático por turno dentro de un workspace activo.
5. **Terse:** Ataca directamente el dolor de **Capa 2** en Slack, deduplicando claves repetidas (`channel`, `user`, `ts`, `text`) en respuestas JSON de `conversations_search_messages` y `conversations_replies` mediante `__terse_table__` sin perder ni un carácter. *Compromiso:* Deja intactos los 5.744 tokens de esquema de Capa 1 salvo que se apile detrás de un plegador de Capa 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Comprime las 22 herramientas de Slack de **5.744 → 387 tokens/turno (-93,3 %)** usando BM25 en stdlib pura de Python (`<0.2ms`), frena volcados descontrolados de `attachment_get_data` o no leídos en `16KB` (`16.384` B) con pistas de paginación y diagnostica colapsos históricos de caché mediante `token-autopsy`. *Compromisos honestos:* Hoy solo funciona sobre **`stdio`** (sin Web UI y sin proxy remoto Streamable HTTP ni OAuth), exige **Python 3.11+** y aplica un límite duro de truncamiento `>16KB` en lugar de serialización estructural sin pérdida al estilo de Terse.

---

## Guía de autoauditoría en 60 segundos y mitigación para Slack

Mide tu huella real de MCP antes de añadir middleware:

```bash
# 1. Inspecciona el peso inicial de esquemas tools/list en servidores stdio locales (sin conexión)
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días de sesiones para detectar colapsos de caché frente a respuestas gigantes
uvx hardfence autopsy --days 7
```

- **Si Slack es tu único servidor MCP** (`5.744` tok/turno) y tu consumo principal proviene de volcados repetidos de hilos multicanal, empieza con **Terse** más parámetros estrictos de `limit`/`filter_date_after`.
- **Si Slack convive con Notion, HubSpot, Salesforce o herramientas de navegador**, pliega todo el conjunto detrás de **`hardfence mcp-diet`** (o **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) y mantén activo el truncamiento `16KB` para que una sola llamada a `attachment_get_data` nunca sature tu sesión.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Merece la pena plegar Slack MCP si solo ocupa 5.744 tokens?
Si Slack es el único servidor montado en un chat breve de 5 turnos, 5.744 tokens es una cifra moderada. En configuraciones multiservidor —por ejemplo junto a [Feishu / Lark MCP](../tools/feishu-lark.md) (`14.153` tok), [Gmail MCP](../tools/gmail.md) (`14.167` tok) o [HubSpot MCP](../tools/hubspot.md) (`11.753` tok)—, integrar Slack en el micronúcleo compartido de `387` tokens de `mcp-diet` elimina 5.357 tokens de sobrecarga fija por turno con una latencia de búsqueda BM25 inferior a `0.2ms`.

### 2. ¿Por qué `conversations_search_messages` alcanza 821 tokens sin tener ningún `enum`?
Porque `korotovsky/slack-mcp-server` incrusta 1.920 chars de ejemplos de sintaxis en línea dentro de sus 12 propiedades de filtro (`filter_in_channel`, `filter_date_during`, `filter_users_with`, etc.). La minificación por niveles (`minify_tool_schema()`) lo reduce de `821` a `464` tokens, mientras que el plegado perezoso lo oculta hasta que el agente consulta Slack realmente.

### 3. ¿Por qué `attachment_get_data` supone un riesgo de explosión de contexto?
El esquema extraído para `attachment_get_data` no contiene parámetros `limit`, `offset` ni `max_bytes`. Invocarlo sobre un registro de depuración grande o una exportación voluminosa inserta la carga útil sin procesar directamente en la transcripción de mensajes, donde se reenvía en cada turno futuro.

### 4. ¿Puedo combinar `hardfence mcp-diet` con `Terse` para Slack?
Sí. Envolver `korotovsky/slack-mcp-server` con `Terse` por debajo de `mcp-diet` (o `mcp-compressor`) recorta los esquemas de Capa 1 a `387` tokens/turno mientras comprime sin pérdida los arreglos JSON repetitivos de `conversations_history` y `conversations_replies` por debajo de `16KB`.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pares de mensajería y CRM: [Feishu / Lark MCP](../tools/feishu-lark.md) | [Gmail MCP](../tools/gmail.md) | [Salesforce MCP](../tools/salesforce.md) | [HubSpot MCP](../tools/hubspot.md) | [Notion MCP](../tools/notion.md)
