# Benchmark de consumo de tokens de Redis MCP (`redis/mcp-redis`) y guía de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [简体中文](../../zh-CN/tools/redis.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de manera justa con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Redis parece engañosamente simple hasta que conectas un agente al servidor oficial [`redis/mcp-redis`](https://github.com/redis/mcp-redis). En lugar de exponer un comando genérico `redis_command`, `redis/mcp-redis` registra **54 herramientas separadas por estructura de datos y búsqueda vectorial**, consumiendo **`8.328` tokens brutos en el turno 1** antes de inspeccionar una sola clave.

Al extraer las definiciones exactas desde `src/tools/*.py` aparece una **firma de sobrecarga impulsada por docstrings de manual**: el **`57,2 %` de todo el servidor (`4.767` de `8.328` tokens) es prosa inglesa verbosa dentro de bloques `description`**, frente a solo `2.566` tokens en `inputSchema`. Plegar `redis/mcp-redis` tras `hardfence mcp-diet` reduce el gasto inicial de **`8.328 -> 387` tokens/turno (`95,4 %` de reducción)** y añade un límite de seguridad `>16KB` frente a volcados desbocados de `hgetall`, `scan_all_keys` y vectores flotantes.

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `Redis MCP (redis/mcp-redis)` | MCP oficial de Redis en Python para 8 familias de datos/búsqueda (`src/tools/*.py`) |
| **Fuente de datos** | **Extracción de esquema de repositorio público** | Extraído de [`redis/mcp-redis`](https://github.com/redis/mcp-redis) (`commit 31b33bf82fef14bdd7121c08f75832d0b8d003d6`) |
| **Herramientas expuestas** | **54** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, búsqueda vectorial/híbrida e info de servidor |
| **Huella bruta `tools/list`** | **8.328 tok/turno** | `4.767` tok de descripción (`57,2 %`) + `2.566` tok de `inputSchema` (`154` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **4.262 tok/turno** | `-48,8 %` recortando bloques `Args:` / `Returns:` de Python |
| **Plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 95,4 %** (micronúcleo fijo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | También supera el tope de 40 herramientas de Cursor (`54 > 40`) al montarse directo |

---

## Desglose de Capa 1: 54 herramientas por estructura y 57,2 % de prosa en docstrings

Como `redis/mcp-redis` asigna cada primitiva Redis a su propia herramienta FastMCP tipada —Hashes (`hset`, `hget`, `hdel`, `hgetall`, `hexists`), JSON (`json_set`, `json_get`, `json_del`), Lists (`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`), Sets (`sadd`, `srem`, `smembers`), Sorted Sets (`zadd`, `zrange`, `zrem`), Streams (`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`), Pub/Sub (`publish`, `subscribe`, `psubscribe`) y búsqueda vectorial/híbrida de Redis 8—, tanto el conteo de herramientas (`54`) como la verbosidad de docstrings Python crecen con rapidez:

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | `440` desc / `62` `inputSchema` | Docstring de advertencia de 440 tokens (`Args:`, `Returns:`, ejemplos) sobre solo 3 parámetros simples (`pattern`, `count`, `cursor`) |
| `hybrid_search` | **518** | 173 | `360` desc / `132` `inputSchema` | Guía en prosa de 360 tokens + 6 parámetros (`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |
| `create_vector_index_hash` | **351** | 130 | `236` desc / `91` `inputSchema` | Docstring de 236 tokens + 5 parámetros de configuración (`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`) |
| `search_redis_documents` | **341** | 73 | `288` desc / `28` `inputSchema` | Prosa de 288 tokens explicando sintaxis RediSearch alrededor de una sola propiedad `question` |
| `vector_search_hash` | **288** | 165 | `152` desc / `115` `inputSchema` | Consulta KNN vectorial (`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |

Tres conclusiones técnicas resaltan:
1. **Ruptura del límite de 40 herramientas en Cursor**: Con `54` herramientas, montar `redis/mcp-redis` sin envoltorio ya supera el techo de 40 herramientas de Cursor antes incluso de añadir PostgreSQL, GitHub o herramientas de navegador.
2. **La minificación recorta casi la mitad (`8.328 -> 4.262`), el plegado recorta un 95,4 % (`8.328 -> 387`)**: Dado que `scan_keys` gasta `440` tokens en prosa alrededor de un esquema de `62` tokens (`530 -> 103` minificado), podar docstrings ayuda bastante, pero `4.262` tokens repartidos en `54` herramientas siguen contaminando la atención y rebasando topes salvo que se plieguen tras descubrimiento perezoso.
3. **Solapamiento en búsqueda vectorial**: Herramientas como `hybrid_search` y `vector_search_hash` comparten grupos de parámetros casi idénticos, provocando contención innecesaria de atención cuando las `54` coexisten en el prefijo del sistema.

---

## Desglose de Capa 2: escaneos de espacio de claves, `hgetall` y volcados de vectores flotantes

Incluso tras comprimir la Capa 1, la **Capa 2 (respuestas de `tools/call`)** en Redis puede agotar la ventana de contexto en una sola llamada descuidada:

1. **`scan_all_keys` y `scan_keys` sin límite**: Invocar `scan_all_keys` con un comodín amplio (`*`) u omitir prefijos estrechos en una caché con 50.000 claves de sesión inunda la transcripción con miles de nombres de clave.
2. **`hgetall`, `lrange`, `xrange` y `json_get`**: Leer un Redis Stream activo (`xrange`), un Hash de caché completo (`hgetall`) o un documento RedisJSON anidado (`json_get`) sin filtro de campos devuelve megabytes de blobs de sesión o eventos.
3. **Arrays flotantes de embeddings en búsqueda vectorial**: Llamar a `vector_search_hash` o `hybrid_search` sin restringir `return_fields` devuelve a menudo el propio `vector_field` almacenado: arrays de 1.536 dimensiones en punto flotante (`[0.012483, -0.049120, ...]`) por cada documento coincidente directamente al contexto del LLM.

### Lista práctica de mitigación para Redis
- **Pasa siempre `return_fields` en `vector_search_hash` / `hybrid_search`**: Excluye explícitamente la columna del vector de embedding y pide solo IDs y metadatos de texto cortos.
- **Prefiere `scan_keys` basado en cursor frente a `scan_all_keys`**: Usa prefijos estrechos en `pattern` (p. ej., `session:user:*`) y valores pequeños de `count` (`20–50`).
- **Usa `hget` y ventanas acotadas en `lrange` / `xrange`**: Evita `hgetall` sobre hashes anchos de feature-store; acota `lrange` (`start=0, stop=20`) y conteos en `xrange`.
- **Mantén activo un cortacircuitos de Capa 2**: El tope de truncamiento `>16KB` de `hardfence mcp-diet` detiene volcados accidentales de claves o embeddings; para arrays largos y repetitivos por debajo de 50KB, apila `Terse` para deduplicación sin pérdida.

---

## 6 soluciones de reducción de tokens MCP comparadas para pilas Redis

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % de reducción inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero proxy local en pilas exclusivamente Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial (`--shrinkfit` >20k chars) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Limpia eficazmente los docstrings verbosos de `redis/mcp-redis` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon Go compilado + Web UI | Búsqueda BM25 sobre 54 herramientas + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Separa depuración de Redis/caché de espacios de código |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; 40 %–80 %+ en listas estructuradas | Proxy transparente `stdio` en Python (`terse-mcp`) | Comprime JSON extenso de `xrange` / `json_get` / `client_list` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **95,4 %** en `mcp-redis` (`8.328 -> 387`); **99,6 %** en pila de 5 servidores y 193 herramientas (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Plegado BM25 `<0.2ms` + tope `16KB` + `token-autopsy` |

### Compromisos arquitectónicos honestos
- **Anthropic `defer_loading` / Tool Search** elimina ~85 % del catálogo Redis de `8.328` tokens dentro de Claude Code y Messages API sin procesos locales, pero queda atado a Anthropic y no protege frente a `scan_all_keys` o volcados de vectores.
- **Atlassian `mcp-compressor`** brilla en servidores ricos en docstrings como `redis/mcp-redis` (convirtiendo `4.767` tokens de prosa Python en fachadas compactas sobre `stdio` o Streamable HTTP/OAuth), aunque exige paquetes compilados Rust/PyO3/napi-rs y carece de autopsia de facturación sin conexión.
- **`mcpproxy-go`** elimina el límite de 40 herramientas en Cursor sobre las 54 de Redis añadiendo cuarentena contra Tool Poisoning Attack (TPA), a cambio de gestionar un daemon Go en segundo plano y Web UI.
- **MetaMCP** permite aislar Redis en un espacio `"Infra-Debug"` en Docker/Node.js, aunque dentro de ese espacio las `54` herramientas siguen cargándose completas salvo que se empareje con plegado por turno.
- **Terse** (`terse-mcp`) optimiza la Capa 2 (`xrange`, `hgetall`, `client_list`), dejando intactos los `8.328` tokens de Capa 1 salvo que se apile tras un plegador de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** pliega las `54` herramientas de Redis (junto a cualquier MCP comontado de BD/desarrollo) a `387` tokens/turno (`95,4 %` de reducción) sin dependencias externas ni llamadas de red auditadas por AST. **Compromisos honestos:** hoy `hardfence` es solo `stdio` (sin Web UI ni proxy remoto Streamable HTTP/OAuth), requiere Python `3.11+` y aplica un límite estricto de truncamiento `>16KB` en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

```bash
# 1. Verificar sin conexión el peso exacto en Capa 1 de Redis + MCPs compañeros
uvx hardfence mcp-audit

# 2. Revisar últimos 7 días en busca de fallos de caché o volcados grandes de Redis en Capa 2
uvx hardfence autopsy --days 7
```

- **Pliega siempre `redis/mcp-redis` en Capa 1**: Bajar `54` herramientas (`8.328` tok) a `387` tok (`95,4 %`) te mantiene bajo el tope de 40 herramientas de Cursor y elimina la tasa de docstrings.
- **Exige `return_fields` y cursores acotados en Capa 2**: Combina el límite de `16KB` de `mcp-diet` con patrones estrechos en `scan_keys` y `return_fields` explícitos en búsquedas vectoriales.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `redis/mcp-redis` usa 8.328 tokens si los comandos de Redis son cortos?
Porque `redis/mcp-redis` crea **54 herramientas independientes** para Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub y búsqueda vectorial, e incrusta **`4.767` tokens (`57,2 %`) de docstrings verbosos** (`scan_keys` lleva por sí solo una descripción de 440 tokens alrededor de un esquema de 62 tokens).

### 2. ¿Alcanza `redis/mcp-redis` el límite de 40 herramientas de Cursor?
Sí. Con `54` herramientas, `redis/mcp-redis` supera por sí solo el techo de 40 herramientas de Cursor. Envolverlo tras `hardfence mcp-diet` (o `mcp-compressor` / `mcpproxy-go`) reduce el conteo visible para el cliente a `2` metaherramientas (`387` tokens/turno).

### 3. ¿Por qué `vector_search_hash` y `hybrid_search` disparan tan rápido el contexto de Capa 2?
Si omites `return_fields`, Redis devuelve el `vector_field` almacenado en bruto —cientos o miles de números en coma flotante por cada registro coincidente— además de los campos de texto. Pasa siempre `return_fields` excluyendo arrays vectoriales.

### 4. ¿Basta la minificación de esquemas en Redis MCP o sigue siendo necesario el plegado?
La minificación recorta `redis/mcp-redis` casi a la mitad (`8.328 -> 4.262` tokens, `-48,8 %`) podando docstrings, lo cual ayuda, pero deja activas las `54` herramientas. El plegado (`8.328 -> 387`, `95,4 %`) ahorra otros `3.875` tokens/turno y mantiene a tu cliente por debajo de los topes de herramientas.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de PostgreSQL MCP](./postgresql.md)
- [Benchmark de MongoDB MCP](./mongodb.md)
- [Benchmark de Supabase MCP](./supabase.md)
