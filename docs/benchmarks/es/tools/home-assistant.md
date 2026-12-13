# Benchmark de tokens de Home Assistant MCP (`homeassistant-ai/ha-mcp`): 87 herramientas, 88.301 tokens/turno y 403 bloques anulables `anyOf`

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [简体中文](../../zh-CN/tools/home-assistant.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

`homeassistant-ai/ha-mcp` posee el **esquema #1 más grande de toda la Categoría 3 y Categoría 4**, y es el **servidor #2 más grande de todo nuestro benchmark de 50 herramientas**. En una **Extracción de esquema de repositorio público** de su catálogo predeterminado (`ENABLE_TOOL_SEARCH=false`), `ha-mcp` registra **87 herramientas** que suman **88.301 tokens por turno** (`1.015` tokens por herramienta de promedio).

Ese único servidor consume **el 44 % de una ventana estándar de 200k en el Turno 1** antes de consultar una sola entidad de domótica, y duplica con creces el límite de 40 herramientas de Cursor. Cabe destacar que los mantenedores de `ha-mcp` reconocieron este impacto y añadieron un modo nativo `ENABLE_TOOL_SEARCH=true` (`/catalog/search`); mientras tanto, envolver `ha-mcp` (junto a otros servidores `stdio`) dentro de `hardfence mcp-diet` comprime toda la huella inicial a **387 tokens/turno** (**-99,6 %**).

---

## Fuente de datos y resumen cuantitativo

| Métrica | Valor extraído | Notas de evidencia y metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extracción estática del catálogo completo FastMCP (`ENABLE_TOOL_SEARCH=false` predeterminado) |
| **Repositorio objetivo** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp` (`commit 8a94fece772e99be34ad539462a459c8659f5d7e`, `src/ha_mcp/tools/*.py` + `server.py`) |
| **Herramientas expuestas** | `87` | Automatización multidominio, copias de seguridad, registros, apps, integraciones y entidades |
| **Tokens de esquema sin procesar** | `88.301` tok/turno | `38.960` `description` superior (44,1 %) + `46.645` `inputSchema` (52,8 %) |
| **Promedio por herramienta** | `1.015` tok | Mayor esquema total en M3 (`88.301`) y #2 global entre las 50 herramientas evaluadas |
| **Tokens tras minificación (`minify_tool_schema()`)** | `30.336` tok/turno | `-65,6 %`, aunque `30.336` sigue eclipsando a stacks enteros |
| **Tokens plegados (`hardfence mcp-diet`)** | **`387`** tok/turno | **Reducción del 99,6 %** mediante micronúcleo `mcp_discover` + `mcp_invoke` |
| **Factores principales de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `403` bloques `anyOf` `T \| None` de Pydantic + docstrings monolíticos multikilobyte |

---

## Por qué `homeassistant-ai/ha-mcp` alcanza 88.301 tokens (análisis de Capa 1)

Inspeccionar `src/ha_mcp/tools/*.py` revela tres factores estructurales acumulativos detrás de la factura de `88.301` tokens en el Turno 1:

1. **Docstrings multimodo monolíticos (`38.960` tokens superiores = 44,1 %):** En lugar de separar acciones pequeñas en herramientas ligeras, `ha-mcp` empaqueta matrices extensas de acciones dentro de un único docstring. Solo `ha_manage_backup` alcanza **`4.208` tokens sin procesar** debido a un **docstring superior de 10.176 chars (`2.795` tokens)** que explica 3 ámbitos × 9 acciones de respaldo. De igual modo, `ha_config_set_helper` incrusta `4.136` chars, `ha_set_integration` incrusta `4.018` chars y `ha_search` incrusta `3.457` chars.
2. **403 envoltorios anulables `anyOf` `T | None` de FastMCP/Pydantic (`46.645` tokens en `inputSchema`):** Entre `635` propiedades (profundidad máx. `9`, `41` enumeraciones con `154` valores, `167` valores `default`), el tipado Python `Optional[...]` genera **`411` bloques `anyOf`, de los cuales `403` son código repetitivo `anyOf: [..., {"type": "null"}]`**. Sumado a descripciones gigantes de parámetros (`ha_manage_app` lleva `8.670` chars; `ha_get_logs` lleva `7.367` chars; `ha_get_integration` lleva `5.811` chars), incluso **la minificación deja `ha-mcp` en `30.336` tokens**.
3. **Modo nativo `ENABLE_TOOL_SEARCH=true` frente a plegado multiservidor:** `ha-mcp` incluye la bandera opcional `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) específicamente para mitigar este catálogo de más de 80k tokens. Sin embargo, `ENABLE_TOOL_SEARCH=true` solo cubre a `ha-mcp`; si tu agente de hogar inteligente también monta GitHub, PostgreSQL, Obsidian o Playwright, el plegado externo (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` o `defer_loading`) unifica cada servidor detrás de una única capa de descubrimiento (`387` tokens en total).

### Las 5 herramientas más pesadas en `homeassistant-ai/ha-mcp`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4.208` | `1.021` | Docstring superior de `10.176` chars (`2.795` tok) para 3 ámbitos × 9 acciones |
| `ha_manage_app` | `3.585` | `1.175` | Profundidad `9`, `30` props, `23` uniones `anyOf`, `8.670` chars de descripción |
| `ha_get_logs` | `3.146` | `1.017` | `7.367` chars de prosa de parámetros entre modos de logs del sistema/núcleo/supervisor |
| `ha_get_integration` | `3.054` | `1.133` | `5.811` chars de descripción + banderas de truncamiento y filtrado de diagnóstico |
| `ha_set_integration` | `2.706` | `842` | Docstring superior de `4.018` chars + argumentos anidados de configuración |

---

## Riesgo de coste en Capa 2: volcados de 500–2.000 estados de entidad y lecturas sin límites

Incluso con `ENABLE_TOOL_SEARCH=true` o `mcp-diet` reduciendo la Capa 1 de `88.301` a `387` tokens, la **Capa 2 (explosiones de carga en `tools/call`)** puede llenar una ventana de contexto en dos turnos dentro de una instancia real de Home Assistant:

- **Catálogos masivos de entidades (`ha_get_overview`, `ha_get_state`, `ha_get_history`, `ha_get_logs`, `ha_get_automation_traces`):** Los hogares reales con Home Assistant gestionan habitualmente entre **500 y 2.000+ entidades** (sensores Zigbee, luces, medidores eléctricos, entidades meteorológicas, reproductores). Llamar a `ha_get_overview`, a un `ha_get_state` sin filtros o a un `ha_get_history` / `ha_get_logs` sin límites inyecta decenas de kilobytes de atributos de entidad, marcas temporales ISO y árboles de trazas; y `ha_get_camera_image` / `ha_get_dashboard_screenshot` pueden adjuntar cargas binarias o de imagen pesadas.
- **14 herramientas de lectura sin parámetros `limit`/`offset`:** Herramientas como `ha_get_app`, `ha_config_get_automation`, `ha_config_get_dashboard`, `ha_config_get_script`, `ha_get_entity`, `ha_list_files`, `ha_config_get_yaml` y `ha_get_zone` no exponen límites de paginación en sus esquemas, devolviendo configuraciones YAML/JSON completas de forma literal.

### Mitigaciones prácticas de Capa 2 integradas en `ha-mcp` + controles de proxy

1. **Pasa siempre las banderas compactas/resumen integradas de `ha-mcp`:** Usa `ha_get_logs(source="system", compact=true, limit=20)`, `ha_get_history(summary=true, limit=50, fields=...)` y `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)` en lugar de volcados completos por defecto.
2. **Busca de forma acotada antes de leer entidades:** Usa consultas `ha_search` filtradas por dominio o área en vez de volcar `ha_get_overview` en cada turno.
3. **Activa `ENABLE_TOOL_SEARCH=true` o envuelve con `mcp-diet`:** Nunca expongas el modo predeterminado `ENABLE_TOOL_SEARCH=false` directamente a tu LLM (`88.301` tok/turno). Envolver `ha-mcp` tras `hardfence mcp-diet` rebaja el Turno 1 a **387 tokens** (**-99,6 %**) y aplica una barrera dura de truncamiento `>16KB` frente a volcados desbocados de `ha_get_history` / `ha_get_logs` (apila **Terse** si necesitas comprimir sin pérdida tablas de estado `>16KB`).

---

## Comparativa de 6 herramientas de reducción de tokens MCP para Home Assistant

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Claude API y Claude Code | ~85 % menos inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local al usar Claude Code para YAML y automatizaciones HA |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % menos inicial | Núcleo Rust; CLI Python / TS / Rust + HTTP | Soporta tanto `stdio` local como instancias HA remotas Streamable HTTP (`--shrinkfit` >20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local compilado en Go + Web UI | Supera el techo de 40 herramientas de Cursor + seguridad TPA y aprobación |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + Web GUI | Separa `"Smart Home Ops"` de programación vía GUI (sigue en `88k` dentro del workspace salvo plegado) |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en JSON verboso (59,1 % GitHub API) | Proxy transparente Python `terse-mcp` | Comprime arreglos JSON repetitivos de 500 entidades; no recorta los `88.301` tok de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **99,6 %** en HA (`88.301 → 387`); **99,6 %** en base 5 servidores (`193` herramientas, `99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas | Colapsa 87 herramientas (`88.301`) a `387` tok + tope `>16KB` y `token-autopsy` offline |

### Compromisos arquitectónicos honestos de `hardfence` en Home Assistant

- **Solo `stdio` local (sin proxy HTTP/OAuth remoto ni Web UI):** Muchas instalaciones de Home Assistant ejecutan `ha-mcp` en un NAS remoto o como Add-on de Home Assistant sobre HTTP/SSE en lugar de `stdio` local. `hardfence mcp-diet` requiere Python `3.11+` y solo envuelve comandos `stdio` locales; para puentes remotos HTTP/OAuth, usa **Atlassian `mcp-compressor`**, **`mcpproxy-go`** o el propio **`ENABLE_TOOL_SEARCH=true` de `ha-mcp`**.
- **Truncamiento duro `>16KB` frente a arreglos de entidades sin pérdida:** `hardfence` trunca respuestas superiores a `16KB` con guías de paginación en vez de aplicar deduplicación sin pérdida al estilo de **Terse** sobre tablas de cientos de entidades.

---

## Guía de autoauditoría en 60 segundos y manual de configuración

```bash
# 1. Comprueba si ha-mcp corre con ENABLE_TOOL_SEARCH=false (88.301 tok/turno, sin red)
uvx hardfence mcp-audit

# 2. Revisa los últimos 7 días por impuesto de 88k o historiales masivos de entidades
uvx hardfence autopsy --days 7
```

- **Stack de domótica + automatización:** Combinar `homeassistant-ai/ha-mcp` (`88.301` tok) con [n8n MCP](../tools/n8n.md) (`13.530` tok) u [Obsidian MCP](../tools/obsidian.md) (`2.714` tok) supera los `104.545` tokens sin procesar; envolverlos en `mcp-diet` baja el Turno 1 a **387 tokens/turno**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `homeassistant-ai/ha-mcp` consume 88.301 tokens por turno?
Tres factores se acumulan en sus `87` herramientas: docstrings multimodo gigantes (`38.960` tokens, encabezados por `ha_manage_backup` con `4.208` tokens y una descripción de `10.176` chars), `635` propiedades repartidas en `46.645` tokens de `inputSchema`, y **`403` envoltorios anulables `anyOf` `T | None` de Pydantic** inyectados por FastMCP.

### 2. ¿No tiene `ha-mcp` ya `ENABLE_TOOL_SEARCH=true`?
Sí: cuando configuras `ENABLE_TOOL_SEARCH=true`, `ha-mcp` cambia a su modo `/catalog/search` para evitar volcar los `87` esquemas al principio (ya que el valor predeterminado `ENABLE_TOOL_SEARCH=false` cuesta `88.301` tokens). Sin embargo, la búsqueda nativa solo cubre a `ha-mcp`; si ejecutas varios servidores MCP juntos, `hardfence mcp-diet`, `mcp-compressor` o `mcpproxy-go` unifican todos los catálogos bajo un único presupuesto de descubrimiento (`387` tokens en `mcp-diet`).

### 3. ¿Basta la minificación de esquemas por sí sola para arreglar `homeassistant-ai/ha-mcp`?
No es suficiente. La minificación (`minify_tool_schema()`) rebaja `ha-mcp` un `65,6 %` (`88.301 → 30.336` tokens), pero `30.336` tokens entre `87` herramientas siguen superando el tope de 40 herramientas de Cursor y desperdiciando 30k tokens en cada arranque en frío. Se requiere plegado perezoso (`387` tokens, **-99,6 %**).

### 4. ¿Cómo evito que `ha_get_state` y `ha_get_logs` desborden el contexto de Capa 2?
Pasa `compact=true` y `limit=20` en `ha_get_logs`, `summary=true` y `fields` en `ha_get_history`, usa filtros estrechos en `ha_search` antes de leer entidades individuales y aplica un tope de truncamiento `>16KB` (`hardfence mcp-diet`) o compresión JSON sin pérdida (**Terse**).

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Herramientas pares: [n8n MCP](../tools/n8n.md) | [Obsidian MCP](../tools/obsidian.md) | [WordPress MCP](../tools/wordpress.md) | [Notion MCP](../tools/notion.md)
