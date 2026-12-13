# Benchmark de tokens de Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`): auditoría del perfil de 14.153 tokens/turno y análisis OpenAPI de profundidad 18

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [简体中文](../../zh-CN/tools/feishu-lark.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces a GitHub, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

El servidor oficial `@larksuiteoapi/lark-mcp` de ByteDance conecta directamente a los agentes de programación y operaciones con chats grupales de Feishu / Lark, Bitable (tablas multidimensionales), Docs, nodos Wiki, Contactos y permisos de Drive. Es una pieza habitual en flujos bilingües de ingeniería y operaciones en Claude Code, Cursor, Codex CLI y Antigravity.

Como `@larksuiteoapi/lark-mcp` incluye un **perfil predeterminado curado de 19 herramientas**, muchos equipos asumen que su coste de contexto es ligero. Sondear el servidor en vivo sobre `stdio` local cuenta otra historia: incluso el **perfil reducido de 19 herramientas** consume **14.153 tokens por turno** (una media de **745 tokens/herramienta**), impulsado por árboles `inputSchema` derivados de OpenAPI con **profundidad 18**. Activar el catálogo OpenAPI completo `-t preset.all` supera las **100+ herramientas** y rebasa ~75.000 tokens por turno.

---

## Fuente de datos y métricas clave

| Métrica | Valor medido | Notas de metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | Sonda `stdio` en vivo de `tools/list` (`mcp_probe.probe_server`) |
| **Objetivo y comando** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **Herramientas expuestas** | **19** *(perfil predeterminado)* | Se expande a **100+ herramientas** con `-t preset.all` o banderas OpenAPI personalizadas |
| **Coste de esquema sin procesar (Turno 1)** | **14.153 tok/turno** | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Promedio por herramienta** | **745 tok/herramienta** | Mayor densidad de esquema entre los servidores de mensajería y colaboración del lote |
| **Coste tras minificación (`minify_tool_schema()`)** | **6.190 tok/turno** | `-56,3 %` tras recortar descripciones y metadatos por niveles |
| **Coste plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 97,3 %** (tanto el perfil de 19 como `100+` herramientas convergen a 387 tok) |
| **Clasificación de sobrecarga** | `Deep schemas`, `Redundant enums`, `Metadata noise` | Solo `inputSchema` = `12.830` tok (**90,7 %** del total) |

---

## Anatomía de Capa 1: árboles OpenAPI de profundidad 18 y matrices de enumeraciones

La inspección del esquema capturado de 19 herramientas explica por qué `@larksuiteoapi/lark-mcp` promedia 745 tokens por herramienta mientras los campos `description` de nivel superior apenas suman **701 tokens**:

1. **Dominio extremo de `inputSchema` (`12.830` de `14.153` tokens = 90,7 %):** Casi cada endpoint refleja la envoltura anidada `path` + `params` + `data` de la OpenAPI de Feishu. Entre las 19 herramientas, `inputSchema` empaqueta **209 propiedades**, **31 enumeraciones (135 valores `enum`)** y una clave adicional de metadatos `execution` (`Metadata noise`).
2. **Anidamiento JSON de profundidad 18 (`bitable_v1_appTable_create`):** Alcanzando **2.142 tokens sin procesar**, `bitable_v1_appTable_create` anida 43 propiedades y 4.152 chars de descripciones hasta profundidad 18 (`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`).
3. **Explosión de enumeraciones y matrices de permisos:** `im_v1_chat_create` (**2.299 tokens sin procesar**) agrupa 30 propiedades, 9 enumeraciones (19 valores) y 5.630 chars de documentación de esquema; `drive_v1_permissionMember_create` (**1.055 tokens**) codifica 5 enumeraciones con un total de 30 valores (`8` variantes de `member_type`, `7` variantes de `type` y roles de permiso).
4. **La trampa de `-t preset.all`:** Mientras el perfil predeterminado de 19 herramientas cuesta 14.153 tokens/turno, activar `-t preset.all` expone más de 100 endpoints OpenAPI y supera de golpe el límite de 40 herramientas de Cursor y más de ~75.000 tokens por turno.

### Las 5 herramientas más pesadas en `@larksuiteoapi/lark-mcp` (perfil de 19 herramientas)

| Puesto | Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2.299** | 853 | 30 propiedades, 9 enumeraciones (19 valores) y 5.630 chars de docs anidados |
| 2 | `bitable_v1_appTable_create` | **2.142** | 782 | Árbol Bitable de **profundidad 18** (43 propiedades, 4.152 chars de descripción) |
| 3 | `im_v1_message_create` | **1.262** | 271 | Guías extensas de mensajería y tarjetas dentro de `inputSchema` |
| 4 | `bitable_v1_appTableRecord_search` | **1.087** | 561 | AST de filtro de **profundidad 11** con `enum` de 12 operadores y ordenación |
| 5 | `drive_v1_permissionMember_create` | **1.055** | 494 | 5 enumeraciones de permisos y miembros (30 valores `enum` en total) |

Incluso después de una minificación agresiva que recorta `14.153 → 6.190` tokens (`-56,3 %`), el AST OpenAPI residual sigue consumiendo más de 6.000 tokens por turno. El plegado mediante `hardfence mcp-diet` reduce tanto el perfil de 19 herramientas como la configuración completa `-t preset.all` de 100+ herramientas a **387 tokens/turno (`-97,3 %`)**.

---

## Riesgos de Capa 2: paginación anidada y volcados Bitable de 500 filas

`@larksuiteoapi/lark-mcp` también introduce trampas sutiles de sobrecarga en **Capa 2 (`tools/call`)**:

1. **Parámetros de paginación ocultos (`params.page_size` frente a `limit` de nivel superior):** Ninguna de las 10 herramientas de lectura/listado expone `limit` ni `page` en el nivel superior. En su lugar, la paginación reside anidada dentro de `params` o `data` (`page_size`, `page_token`), y `bitable_v1_appTableRecord_search` permite hasta **500 filas por consulta**. Invocarla sin un `page_size` pequeño explícito ni proyección `field_names` devuelve arreglos JSON masivos de texto enriquecido, personas y objetos adjuntos.
2. **Volcados completos de documentos e historial de chat:** `docx_v1_document_rawContent` devuelve todo el texto y la estructura sin procesar de un Feishu Doc en una sola carga, mientras que `im_v1_message_list` puede devolver tarjetas multiusuario densas e hilos completos que se reenvían en cada turno posterior.

### Reglas prácticas de higiene para Feishu / Lark

- **Acota las proyecciones en Bitable:** Especifica siempre `params.page_size` (por ejemplo, `20`–`50`) y `data.field_names` en `bitable_v1_appTableRecord_search`, junto con condiciones `filter` estrechas.
- **Pagina mensajes y búsquedas Wiki:** Pasa ventanas explícitas de `page_size` y `start_time`/`end_time` a `im_v1_message_list` en lugar de escanear historiales completos de grupo.
- **Limita la lectura de documentos sin procesar:** Protege `docx_v1_document_rawContent` tras una barrera de truncamiento de `16KB` para que especificaciones de miles de palabras no inunden el contexto activo.

---

## Comparativa de 6 soluciones para reducir tokens MCP

Tanto en estaciones de trabajo exigentes (donde un stack residente de 5 servidores con **193 herramientas = 99.331 tok/turno** se pliega a **387 tok/turno**, `-99,6 %`) como en entornos bilingües de Lark/Feishu, seis soluciones reales abordan Capa 1 y Capa 2 de distinta forma:

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % menos en esquema inicial | Integrado (`defer_loading: true`), 0 proxies extra | Cero configuración de proxy local dentro de Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas + tope opcional | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % menos en esquema inicial | Núcleo Rust + CLI Python / TS / Rust | Soporta `stdio`, Streamable HTTP, OAuth y `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio Go compilado + Web UI | Supera límites de 40/128 herramientas con cuarentena TPA y SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker + BD + Web GUI | Separación visual limpia entre Lark Ops y programación |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ (59,1 % en JSON de GitHub API) | Proxy transparente Python `terse-mcp` | Serialización sin pérdida `__terse_table__` para JSON Bitable de 500 filas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente MCP `stdio` | **97,3 %** en perfil Lark (`14.153 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Plegado BM25 `<0.2ms` en 19 o 100+ herramientas OpenAPI + barrera `16KB` |

### Análisis de soluciones y compromisos honestos

1. **Anthropic Tool Search (`defer_loading`):** Permite a Claude Code diferir esquemas `bitable_*` y `drive_*` hasta que se necesiten, ahorrando ~85 % inicial. *Compromiso:* Ligado exclusivamente a la API de Claude/Anthropic; no funciona en Cursor ni Codex CLI y deja sin comprimir las respuestas de `docx_v1_document_rawContent`.
2. **Atlassian Labs `mcp-compressor`:** Excelente opción si expones `@larksuiteoapi/lark-mcp` sobre Streamable HTTP o necesitas recuperación `--shrinkfit` (>20k chars) para consultas grandes en Bitable. *Compromiso:* Depende de enlaces nativos compilados y carece de análisis forense offline de sesiones.
3. **`mcpproxy-go`:** Imprescindible si buscas un demonio Go central con **cuarentena TPA** y recuperación BM25 en los 100+ endpoints de `-t preset.all`. *Compromiso:* El ciclo de vida del demonio y las aprobaciones añaden peso operativo para usuarios individuales, y no deduplica claves JSON de Bitable en Capa 2.
4. **MetaMCP:** Separa `"Feishu Ops"` de `"Backend Dev"` mediante espacios de nombres en su Web GUI. *Compromiso:* Requiere Docker/Node.js más base de datos y **no** realiza plegado BM25 por turno dentro de un workspace activo de Lark (los 14.153 tokens del perfil siguen cargándose juntos).
5. **Terse:** Compañero ideal de **Capa 2** cuando `bitable_v1_appTableRecord_search` o `im_v1_message_list` devuelven arreglos repetitivos de objetos JSON, comprimiendo claves y estructuras sin pérdida mediante `__terse_table__`. *Compromiso:* Deja intactos los 14.153 tokens de Capa 1 salvo que se combine con un plegador de Capa 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Pliega `@larksuiteoapi/lark-mcp` de **14.153 → 387 tokens/turno (-97,3 %)** —y mantiene exactamente el mismo techo de **387 tokens** incluso si activas `-t preset.all` (100+ herramientas)— mientras aplica una barrera de respuesta `16KB` (`16.384` B) y diagnóstico offline con `token-autopsy`. *Compromisos honestos:* Hoy es solo **`stdio`** (sin Web UI y sin proxy remoto Streamable HTTP u OAuth), requiere **Python 3.11+** y trunca respuestas `>16KB` con pistas de paginación en lugar de usar codificación sin pérdida estilo Terse.

---

## Guía de autoauditoría en 60 segundos y manual para Feishu / Lark

Audita tu configuración local sin conexión antes de cambiar de perfil:

```bash
# 1. Mide el peso real del esquema en Turno 1 entre lark-mcp y servidores co-montados
uvx hardfence mcp-audit

# 2. Atribuye el consumo de los últimos 7 días (fallos de caché de esquema vs. volcados Bitable/Doc)
uvx hardfence autopsy --days 7
```

- **Si quieres toda la capacidad de `-t preset.all` (100+ herramientas) sin superar el límite de 40 herramientas de Cursor ni quemar ~75k+ tok/turno:** Envuelve `@larksuiteoapi/lark-mcp` detrás de **`hardfence mcp-diet`** (o **`mcp-compressor`** / **`mcpproxy-go`**) para que solo queden **387 tokens** residentes.
- **Si consultas grandes tablas Bitable de forma repetida:** Apila **Terse** debajo de `mcp-diet` y pasa `params.page_size` + `data.field_names` explícitos.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué el perfil de 19 herramientas de Feishu / Lark cuesta 14.153 tokens por turno?
Porque el 90,7 % (`12.830` tokens) reside dentro de árboles `inputSchema` generados desde OpenAPI —incluidos constructores de campos Bitable anidados a profundidad 18 (`bitable_v1_appTable_create` con `2.142` tok), 31 enumeraciones (135 valores) y `im_v1_chat_create` (`2.299` tok)—. Incluso la minificación deja `6.190` tokens, por lo que el plegado perezoso resulta mucho más eficaz.

### 2. ¿Qué ocurre si activo `-t preset.all` en `@larksuiteoapi/lark-mcp`?
Activar `-t preset.all` expone más de 100 endpoints OpenAPI de Feishu, superando el límite de 40 herramientas de Cursor y más de ~75.000 tokens por turno salvo que se coloque detrás de un proxy de plegado BM25 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) o Anthropic `defer_loading`.

### 3. ¿Por qué no aparecen filtros `limit` de nivel superior en las herramientas de lectura de Feishu?
En `@larksuiteoapi/lark-mcp`, los parámetros de paginación (`page_size`, `page_token`) están anidados dentro de objetos `params` o `data` en lugar de ser argumentos de nivel superior. Los agentes que pasan por alto esa paginación anidada pueden extraer accidentalmente hasta 500 registros Bitable en una sola llamada a `bitable_v1_appTableRecord_search`.

### 4. ¿Cómo gestiona `hardfence` los volcados de `docx_v1_document_rawContent`?
`hardfence mcp-diet` aplica un límite determinista de truncamiento de respuesta de `16KB` (`16.384` B) con guía de paginación, evitando que volcados de documentos o chats de varios megabytes inflen permanentemente los turnos posteriores de la conversación.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pares de mensajería y espacios de trabajo: [Slack MCP](../tools/slack.md) | [Gmail MCP](../tools/gmail.md) | [Notion MCP](../tools/notion.md) | [Google Drive MCP](../tools/google-drive.md) | [Confluence MCP](../tools/confluence.md)
