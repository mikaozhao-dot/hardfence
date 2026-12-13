# Benchmark de consumo de tokens de Supabase MCP (`@supabase/mcp-server-supabase`) y guía de optimización

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [简体中文](../../zh-CN/tools/supabase.md) | [Índice de benchmarks](../index.md) | [Benchmark maestro de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y oficina](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas las alternativas comparadas abajo se evalúan de forma imparcial con sus fortalezas reales, compromisos y enlaces de GitHub, y todas las cifras locales pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

El servidor MCP oficial de Supabase (`@supabase/mcp-server-supabase@latest`) es mucho más que un envoltorio SQL para Postgres. Al sondear en vivo el servidor local `stdio` se revelan **`37` herramientas repartidas en 7 dominios operativos distintos** —Organizaciones/Proyectos/Coste, Postgres SQL/Migraciones, `query_logs` en ClickHouse, `search_docs` en GraphQL, Edge Functions, ramificación tipo Git de bases de datos (Branching) y Notebooks analíticos—, consumiendo **`10.500` tokens brutos en el turno 1**.

Inspeccionar el JSON `tools/list` sondeado muestra **tres fuentes acumulativas de sobrecarga de esquema en Capa 1**: un enorme constructor de notebooks multicelda con `oneOf` (`create_notebook` con `1.414` tokens), docstrings instructivos gigantes (`3.397` tokens en total, encabezados por el tutorial GraphQL de `562` tokens en `search_docs`) y **`1.319` tokens (`12,6 %`) de metadatos `annotations` MCP** repartidos por las `37` herramientas. Plegar `@supabase/mcp-server-supabase` con `hardfence mcp-diet` reduce el gasto inicial de **`10.500 -> 387` tokens/turno (`96,3 %` de reducción)**, mientras que las opciones CLI `--features` y `--read-only` permiten podar dominios enteros sin uso desde el origen.

---

## Ficha del benchmark y fuente de datos

| Métrica | Valor | Notas |
| :--- | :--- | :--- |
| **Servidor evaluado** | `Supabase MCP (@supabase/mcp-server-supabase)` | Servidor MCP oficial completo de 7 dominios |
| **Fuente de datos** | **Medición local en estación** | Sonda `stdio` en vivo: `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **Herramientas expuestas** | **37** | Orgs/Proyectos/Coste, Postgres SQL/Migraciones, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **Huella bruta `tools/list`** | **10.500 tok/turno** | `3.397` tok descripción + `4.967` tok `inputSchema` + **`1.319` tok `annotations` (12,6 %)** (`284` promedio/herramienta) |
| **Huella tras `minify_tool_schema()`** | **5.215 tok/turno** | `-50,3 %` al eliminar `annotations` y tutoriales GraphQL/notebook |
| **Plegado (`hardfence mcp-diet`)** | **387 tok/turno** | **Reducción del 96,3 %** (micronúcleo fijo `mcp_discover` + `mcp_invoke`) |
| **Clasificación de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Combina ASTs `oneOf` de 1.414 tok con tutoriales de 562 tok y 12,6 % de `annotations` |

---

## Desglose de Capa 1: 3 factores acumulativos en 7 dominios operativos

| Herramienta | Tokens brutos | Tokens minificados | Reparto descripción / esquema | Factor estructural |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1.414** | 1.156 | `200` desc / `1.156` `inputSchema` | **40 propiedades**, **7 enums (18 valores)**, bloques multicelda `oneOf` SQL / Markdown / Chart (`depth 8` lógica / `15` JSON bruto) |
| `query_logs` | **808** | 410 | `203` desc / `549` `inputSchema` | Documentación de esquema unificado ClickHouse + parámetros de marca temporal/SQL |
| `run_notebook` | **712** | 185 | `479` desc / `176` `inputSchema` | Docstring instructivo de **479 tokens** que detalla reglas de ejecución multicelda |
| `search_docs` | **685** | 81 | `562` desc / `66` `inputSchema` | Tutorial GraphQL de **562 tokens** envolviendo una única propiedad `graphql_query` (`-88,2 %` al minificar) |
| `deploy_edge_function` | **560** | 269 | `141` desc / `353` `inputSchema` | Esquema multiarchivo `files[]`, `entrypoint_path`, `import_map_path` y `verify_jwt` (`depth 6`) |

Tres conclusiones técnicas surgen de la medición local:
1. **`search_docs` y `run_notebook` son inflación pura de prosa (`1.041` tokens solo en dos descripciones).** `search_docs` cae de `685 -> 81` tokens al minificar porque `562` tokens son un tutorial GraphQL incrustado.
2. **`create_notebook` es densidad estructural pura (`1.414 -> 1.156` tokens).** Incluso tras minificar, su array multicelda `oneOf` de 40 propiedades resiste el recorte, igual que los AST `oneOf` de [MongoDB MCP](./mongodb.md).
3. **Solo `annotations` cobra `1.319` tokens (`12,6 %`) cada turno.** A lo largo de las `37` herramientas, los bloques `readOnlyHint`, `destructiveHint`, `idempotentHint` y `openWorldHint` consumen más tokens que todo el servidor [PostgreSQL MCP](./postgresql.md) (`1.286` tok). Al comontar Supabase junto a la pila residente de 5 servidores en estación (`193` herramientas = `99.331 -> 387` tok/turno, `99,6 %` de reducción), el plegado de Capa 1 resulta imprescindible.

---

## Desglose de Capa 2: registros ClickHouse, generación `.d.ts` TypeScript y bloques de Notebook

Incluso tras plegar el catálogo de `37` herramientas hasta `387` tokens, la **Capa 2 (respuestas de `tools/call`)** en Supabase puede inflar el contexto rápidamente:

1. **`query_logs` (registros Edge / Auth / Postgres en ClickHouse)**: Ejecutar `query_logs` sin acotar estrechamente `iso_timestamp_start` / `iso_timestamp_end` y un `LIMIT` SQL pequeño vuelca arrays JSON masivos con cabeceras HTTP, user-agents y metadatos JWT de Auth.
2. **`generate_typescript_types`**: Devolver el archivo completo `.d.ts` de tipos en un proyecto Supabase de 60 tablas inyecta decenas de kilobytes de interfaces TypeScript generadas directo en la transcripción, reenviándose en cada turno siguiente.
3. **`list_tables` (`verbose` + `schemas` amplios) y `run_notebook`**: Un `list_tables` sin filtrar vuelca definiciones completas de columnas y restricciones en `public`, `auth` y `storage`, mientras `run_notebook` puede devolver hasta 50 salidas de celda en un único bloque JSON.

### Lista práctica de mitigación para Supabase
- **Acota dominios de origen con `--features` y `--read-only`**: Si solo consultas Postgres y revisas documentación, pasa `--features database,docs --read-only` para que Branching, Edge Functions y Notebooks ni se registren.
- **Acota siempre `query_logs`**: Pasa ventanas estrechas `iso_timestamp_start` / `iso_timestamp_end` y `LIMIT 20` dentro del SQL ClickHouse.
- **Filtra `list_tables` con `schemas: ["public"]`**: Evita volcar esquemas internos `auth` y `storage` salvo que depures triggers RLS o de autenticación.
- **Protege Capa 2 con truncamiento `16KB` o `Terse`**: `hardfence mcp-diet` trunca salidas `>16KB` con pistas de paginación (salvando sesiones frente a volcados `.d.ts` o ClickHouse completos), mientras `Terse` comprime sin pérdida arrays repetitivos de `query_logs` y `execute_sql`.

---

## 6 soluciones de reducción de tokens MCP comparadas para pilas Supabase

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Capa 1: Esquemas | Solo Anthropic API y Claude Code | ~85 % inicial de esquema | Integrado (`defer_loading: true`), 0 procesos extra | Cero procesos adicionales en flujos solo Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % inicial (`--shrinkfit` >20k chars) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Funciona tanto en `stdio` local como en el MCP HTTP remoto de Supabase |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Daemon Go compilado + Web UI | Búsqueda BM25 en 37 herramientas + cuarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + BD + Web GUI | Aísla `"Supabase Ops"` de espacios frontend/diseño |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 59,1 % en JSON GitHub; 40 %–80 %+ en JSON tabular | Proxy transparente `stdio` en Python (`terse-mcp`) | Compresión sin pérdida `__terse_table__` en `query_logs` y filas SQL |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Capa 1 + Límite `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **96,3 %** en Supabase (`10.500 -> 387`); **99,6 %** en pila de 5 servidores (`99.331 -> 387`) | Stdlib pura Python 3.11+, 0 deps externas, 0 llamadas de red | Plegado BM25 `<0.2ms` + tope `16KB` + `token-autopsy` |

### Compromisos arquitectónicos honestos
- **Anthropic `defer_loading` / Tool Search** difiere herramientas no esenciales de Supabase dentro de Claude Code / Messages API sin middleware local, aunque no puede compartirse con Cursor, Codex CLI ni Antigravity y no acota cargas de Capa 2 de `query_logs` o `generate_typescript_types`.
- **Atlassian `mcp-compressor`** comprime limpiamente la prosa de `search_docs` y `run_notebook` y soporta Streamable HTTP/OAuth remoto (útil si conectas al endpoint HTTP alojado de Supabase), a costa de dependencias compiladas Rust/PyO3 y sin autopsia de facturación sin conexión.
- **`mcpproxy-go`** combina descubrimiento perezoso BM25 con cuarentena TPA en servidores locales y HTTP, aunque gestionar un daemon Go persistente resulta más pesado para desarrolladores full-stack individuales.
- **MetaMCP** mantiene Supabase aislado en un espacio `"Backend-DB"` en Docker/Node.js para que tareas de UI paguen `0` tokens de Supabase, aunque las `37` herramientas se cargan completas al entrar en ese espacio salvo que se combine con plegado por turno.
- **Terse** (`terse-mcp`) optimiza Capa 2 (`query_logs` y filas de `execute_sql`) mediante codificación sin pérdida `__terse_table__`, dejando intacto el esquema de `10.500` tokens en `tools/list` salvo que se apile tras un plegador de Capa 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** pliega las `37` herramientas de Supabase hasta `387` tokens/turno (`96,3 %` de reducción) con cero dependencias externas y cero llamadas de red verificadas por AST. **Compromisos honestos:** hoy `hardfence` es solo `stdio` (sin Web UI ni proxy remoto Streamable HTTP u OAuth para endpoints alojados de Supabase), requiere Python `3.11+` y aplica un techo estricto de truncamiento `>16KB` en lugar de serialización estructural sin pérdida estilo Terse.

---

## Autoevaluación en 60 segundos y guía de configuración

```bash
# 1. Medir sin conexión tus esquemas activos de Supabase + MCP compañeros (0 llamadas de red)
uvx hardfence mcp-audit

# 2. Comprobar si los query_logs de ClickHouse o los prefijos de esquema dominan tus facturas
uvx hardfence autopsy --days 7
```

- **Poda y pliega en conjunto**: Pasa `--features database,docs` (o tu subconjunto exacto) en `@supabase/mcp-server-supabase`, y pliega con `hardfence mcp-diet` (`387` tok/turno) o `mcp-compressor` para bajar esquemas restantes + `annotations` hasta un `96,3 %`.
- **Vigila `query_logs` y `generate_typescript_types`**: Limita siempre `iso_timestamp_start`/`end` + `LIMIT` en registros y apóyate en el tope `16KB` de `mcp-diet` (o `Terse`) para conjuntos amplios.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `@supabase/mcp-server-supabase` consume 10.500 tokens —8× más que `postgres-mcp`?
Mientras [PostgreSQL MCP](./postgresql.md) (`1.286` tok) expone `8` herramientas DBA centradas, Supabase expone **`37` herramientas en 7 dominios operativos**, incluyendo un AST `create_notebook` de `1.414` tokens, `3.397` tokens de docstrings instructivos (como el tutorial GraphQL de `562` tokens en `search_docs`) y `1.319` tokens (`12,6 %`) de `annotations` MCP.

### 2. ¿Puedo reducir los tokens de Supabase MCP sin instalar ningún proxy?
Parcialmente. Pasar la opción nativa `--features` (p. ej., `--features database,docs`) y `--read-only` elimina dominios sin uso como Notebooks, Branching y Edge Functions. Aun así, emparejar las herramientas restantes con `hardfence mcp-diet` (`387` tok/turno) o `defer_loading` elimina por completo el lastre de `annotations` y `search_docs`.

### 3. ¿Funciona `mcp-diet` con el endpoint MCP remoto alojado de Supabase?
Actualmente `hardfence mcp-diet` soporta únicamente transporte `stdio` (p. ej., `npx -y @supabase/mcp-server-supabase`). Si te conectas a un endpoint remoto Streamable HTTP/OAuth en vez de `stdio` local, usa **Atlassian `mcp-compressor`** o **`mcpproxy-go`**.

### 4. ¿Cuál es la mayor trampa de tokens en Capa 2 dentro de Supabase MCP?
Consultas `query_logs` en ClickHouse sin `iso_timestamp_start`/`end` ni `LIMIT`, además de `generate_typescript_types` volcando archivos `.d.ts` multitabla completos directo en el historial de conversación.

---

## Benchmarks relacionados
- [Benchmark maestro de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de bases de datos, conocimiento y oficina](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de PostgreSQL MCP](./postgresql.md)
- [Benchmark de Redis MCP](./redis.md)
- [Benchmark de MongoDB MCP](./mongodb.md)
