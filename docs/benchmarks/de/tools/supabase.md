# Supabase MCP (`@supabase/mcp-server-supabase`) Token-Verbrauch-Benchmark & Optimierungsleitfaden

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [简体中文](../../zh-CN/tools/supabase.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Supabases offizieller MCP-Server (`@supabase/mcp-server-supabase@latest`) ist weit mehr als ein Postgres-SQL-Wrapper. Eine direkte Messung über den lokalen `stdio`-Server liefert **`37` Tools über 7 separate Betriebsbereiche** – Organizations/Projects/Cost, Postgres SQL/Migrations, ClickHouse `query_logs`, GraphQL `search_docs`, Edge Functions, Git-ähnliches Database Branching und Analytics Notebooks – mit **`10.500` Roh-Tokens bereits in Runde 1**.

Die Prüfung des erfassten `tools/list`-JSON zeigt **drei sich verstärkende Treiber für Layer-1-Schema-Bloat**: ein massiver `oneOf`-Multi-Zellen-Notebook-Builder (`create_notebook` mit `1.414` Tokens), riesige eingebettete Anleitungs-Docstrings (`3.397` Tokens insgesamt, angeführt vom `562`-Token-GraphQL-Tutorial in `search_docs`) sowie **`1.319` Tokens (`12,6 %`) an MCP-`annotations`-Metadaten** über alle `37` Tools. Das Falten von `@supabase/mcp-server-supabase` per `hardfence mcp-diet` drückt den Runde-1-Overhead von **`10.500 → 387` Tokens/Runde (`96,3 %` Reduktion)**, während die CLI-Flags `--features` und `--read-only` ganze ungenutzte Domänen direkt an der Quelle abschalten.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `Supabase MCP (@supabase/mcp-server-supabase)` | Offizieller Supabase-MCP-Server über alle 7 Betriebsbereiche |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-Probe: `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **Bereitgestellte Tools** | **37** | Orgs/Projects/Cost, Postgres SQL/Migrations, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **Roh-`tools/list`-Footprint** | **10.500 Tok/Runde** | `3.397` Beschreibungs-Tokens + `4.967` `inputSchema`-Tokens + **`1.319` `annotations`-Tokens (12,6 %)** (`284` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **5.215 Tok/Runde** | `-50,3 %` via `minify_tool_schema()` (entfernt `annotations` + GraphQL-/Notebook-Tutorials) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **96,3 % Reduktion** (`mcp_discover` + `mcp_invoke` fester Mikrokernel) |
| **Bloat-Klassifikation** | `Ausführliche Prosa`, `Tiefe Schemas`, `Redundante Enums` | Kombiniert 1.414-Token-`oneOf`-Notebook-ASTs mit 562-Token-Tutorials und 12,6 % `annotations` |

---

## Layer-1-Analyse: 3 sich verstärkende Treiber über 7 Domänen

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1.414** | 1.156 | `200` Beschr. / `1.156` `inputSchema` | **40 Properties**, **7 Enums (18 Werte)**, `oneOf` Multi-Zellen-SQL-/Markdown-/Chart-Blöcke (logische Tiefe `8` / `15` rohes JSON) |
| `query_logs` | **808** | 410 | `203` Beschr. / `549` `inputSchema` | Einheitliche ClickHouse-Log-Tabellenschema-Doku + Timestamp-/SQL-Parameter |
| `run_notebook` | **712** | 185 | `479` Beschr. / `176` `inputSchema` | **479-Token**-Anleitungsdocstring für Multi-Zellen-Ausführungsregeln |
| `search_docs` | **685** | 81 | `562` Beschr. / `66` `inputSchema` | **562-Token**-GraphQL-Schema-Tutorial rund um eine einzige `graphql_query`-String-Eigenschaft (`88,2 %` Rückgang nach `minify_tool_schema()`!) |
| `deploy_edge_function` | **560** | 269 | `141` Beschr. / `353` `inputSchema` | Multi-Datei-`files[]`-Upload-Schema, `entrypoint_path`, `import_map_path` und `verify_jwt` (Tiefe `6`) |

Aus der lokalen Messung ergeben sich drei technische Erkenntnisse:
1. **`search_docs` und `run_notebook` sind extremer Prosa-Bloat (`1.041` Tokens allein in zwei Beschreibungen).** `search_docs` schrumpft unter `minify_tool_schema()` von `685 → 81` Tokens, weil `562` Tokens aus einem eingebetteten GraphQL-Tutorial bestehen.
2. **`create_notebook` ist reine Schema-Dichte (`1.414 → 1.156` Tokens).** Selbst nach Bereinigung widersteht das 40-Property-`oneOf`-Zellen-Array der Kürzung – ganz ähnlich wie die `oneOf`-ASTs von [MongoDB MCP](./mongodb.md).
3. **`annotations` allein kosten jede Runde `1.319` Tokens (`12,6 %`).** Über `37` Tools hinweg verbrauchen `readOnlyHint`, `destructiveHint`, `idempotentHint` und `openWorldHint` mehr Tokens als der gesamte [PostgreSQL MCP](./postgresql.md)-Server (`1.286` Tokens)! Montiert man Supabase zusammen mit der 5-Server-Workstation-Basis (`193` Tools = `99.331` → `387` Tokens/Runde, `99,6 %` Reduktion), wird Layer-1-Faltung unverzichtbar.

---

## Layer-2-Analyse: ClickHouse-Logs, TypeScript-`.d.ts`-Generierung & Notebook-Blobs

Selbst nach dem Falten des `37`-Tool-Katalogs auf `387` Tokens kann **Layer 2 (`tools/call`-Antworten)** bei Supabase den Kontext schnell aufblähen:

1. **`query_logs` (ClickHouse Edge- / Auth- / Postgres-Logs):** Ein Aufruf von `query_logs` ohne enge Grenzen bei `iso_timestamp_start` / `iso_timestamp_end` und kleinem SQL-`LIMIT` dumpt riesige JSON-Arrays voller HTTP-Header, User-Agents und Auth-JWT-Metadaten.
2. **`generate_typescript_types`:** Das Zurückgeben der kompletten `.d.ts`-Datenbanktypdatei in einem produktiven Supabase-Projekt mit 60 Tabellen injiziert Dutzende Kilobyte generierter TypeScript-Interfaces direkt in den Chatverlauf – und wiederholt sie in jeder Folgerunde.
3. **`list_tables` (`verbose` + breite `schemas`) & `run_notebook`:** Ein ungefiltertes `list_tables` dumpt vollständige Spalten- und Constraint-Definitionen über `public`, `auth` und `storage`, während `run_notebook` bis zu 50 Zellenausgaben in einem JSON-Blob zurückliefern kann.

### Praktische Supabase-Checkliste gegen Token-Bloat
- **Domänen nativ mit `--features` und `--read-only` eingrenzen:** Wenn Sie nur Postgres abfragen und Doku lesen, übergeben Sie `--features database,docs --read-only`, sodass Branching, Edge Functions und Notebooks gar nicht erst registriert werden.
- **`query_logs` immer begrenzen:** Übergeben Sie enge Zeitfenster via `iso_timestamp_start` / `iso_timestamp_end` und `LIMIT 20` im ClickHouse-SQL.
- **`list_tables` nach `schemas: ["public"]` filtern:** Vermeiden Sie Dumps der internen Schemas `auth` und `storage`, sofern Sie nicht gezielt RLS-/Auth-Trigger debuggen.
- **Layer 2 mit `16KB`-Kappung oder `Terse` schützen:** `hardfence mcp-diet` kappt Ausgaben `>16KB` (`16.384 B`) mit Paginierungshinweisen (und rettet Sitzungen vor vollen `.d.ts`- oder ClickHouse-Fluten), während `Terse` repetitive `query_logs`-/`execute_sql`-Zeilenarrays verlustfrei komprimiert.

---

## 6 MCP-Lösungen zur Token-Reduktion für Supabase-Stacks im Vergleich

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % vorab bei großen Katalogen | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Kein Zusatzprozess für reine Claude-Supabase-Workflows |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % vorab (`--shrinkfit` >20k Zeichen) | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Funktioniert sowohl für lokales `stdio` als auch Supabases Remote-HTTP-MCP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | BM25-Suche über 37 Tools + TPA-Quarantäne |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Isoliert `"Supabase Ops"` von Frontend-/Design-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; 40 %–80 %+ auf tabellarischem JSON | Python (`terse-mcp`) transparenter `stdio`-Proxy | Verlustfreie `__terse_table__`-Kompression auf `query_logs` & SQL-Zeilen |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **96,3 %** auf Supabase (`10.500 → 387`); **99,6 %** auf 5-Server-Stack (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | `<0,2 ms` BM25-Faltung + `16KB`-Dump-Cap + `token-autopsy` |

### Ehrliche architektonische Kompromisse
- **Anthropic `defer_loading` / Tool Search** verschiebt nicht benötigte Supabase-Tools in Claude Code / der Messages API ohne lokale Middleware, lässt sich aber nicht in Cursor, Codex CLI oder Antigravity teilen und begrenzt keine `query_logs`-/`generate_typescript_types`-Layer-2-Payloads.
- **Atlassian `mcp-compressor`** komprimiert Prosa in `search_docs` und `run_notebook` sauber und unterstützt Remote Streamable HTTP/OAuth (praktisch bei Supabases gehostetem HTTP-MCP statt lokalem `stdio`), benötigt aber kompilierte Rust-/PyO3-Abhängigkeiten und liefert keine Offline-Abrechnungs-Autopsie.
- **`mcpproxy-go`** kombiniert BM25-Lazy-Discovery mit Tool-Poisoning-Attack-(TPA-)Quarantäne über lokale und HTTP-Server hinweg, ist durch den persistenten Go-Daemon für Solo-Full-Stack-Entwickler jedoch etwas schwergewichtiger.
- **MetaMCP** hält Supabase sauber in einem `"Backend-DB"`-Docker-/Node.js-Workspace isoliert, sodass UI-/Copy-Aufgaben `0` Supabase-Tokens zahlen; innerhalb dieses Workspace laden allerdings alle `37` Tools vorab, solange keine Faltung pro Runde ergänzt wird.
- **Terse** (`terse-mcp`) optimiert Layer 2 (`query_logs`- und `execute_sql`-Zeilenarrays) per verlustfreiem `__terse_table__`-Encoding, lässt das `10.500`-Token-`tools/list`-Schema jedoch unangetastet, falls kein Layer-1-Proxy vorgeschaltet wird.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** faltet alle `37` Supabase-Tools ohne externe Abhängigkeiten und mit AST-geprüft null Netzwerkpaketen auf `387` Tokens/Runde (`96,3 %` Reduktion). **Ehrliche Kompromisse:** `hardfence` unterstützt heute nur `stdio` (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy für gehostete Supabase-MCP-Endpunkte), benötigt Python `>=3.11` und erzwingt eine harte `>16KB`-Kappung (`16.384 B`) mit Paginierungshinweisen statt verlustfreier struktureller Serialisierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

```bash
# 1. Aktive Supabase- + Begleit-MCP-Schemas offline messen (0 Netzwerkpakete)
uvx hardfence mcp-audit

# 2. Prüfen, ob ClickHouse-query_logs oder Schema-Präfixe Ihre Sitzungskosten treiben
uvx hardfence autopsy --days 7
```

- **Prunen + Falten kombinieren:** Übergeben Sie `--features database,docs` (oder Ihre benötigte Teilmenge) an `@supabase/mcp-server-supabase` und falten Sie über `hardfence mcp-diet` (`387` Tokens/Runde) oder `mcp-compressor`, sodass die verbleibenden Schemas + `annotations` um bis zu `96,3 %` sinken.
- **`query_logs` & `generate_typescript_types` absichern:** Begrenzen Sie Logs stets über `iso_timestamp_start`/`end` + `LIMIT` und nutzen Sie die `16KB`-Grenze von `mcp-diet` (oder `Terse`) für breite Ergebnismengen.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `@supabase/mcp-server-supabase` 10.500 Tokens – 8× mehr als `postgres-mcp`?
Während [PostgreSQL MCP](./postgresql.md) (`1.286` Tokens) nur `8` fokussierte DBA-Tools bereitstellt, exponiert Supabase **`37` Tools über 7 Betriebsbereiche**, darunter ein `1.414`-Token-`create_notebook`-AST, `3.397` Tokens an Anleitungsdocstrings (etwa das `562`-Token-GraphQL-Tutorial in `search_docs`) sowie `1.319` Tokens (`12,6 %`) an MCP-`annotations`.

### 2. Kann ich Supabase-MCP-Tokens ohne Installation eines Proxys senken?
Teilweise. Mit Supabases nativen Flags `--features` (z. B. `--features database,docs`) und `--read-only` entfallen ungenutzte Domänen wie Notebooks, Branching und Edge Functions. Selbst dann beseitigt erst die Kombination mit `hardfence mcp-diet` (`387` Tokens/Runde) oder `defer_loading` den verbleibenden `annotations`- und `search_docs`-Overhead vollständig.

### 3. Funktioniert `mcp-diet` auch mit Supabases gehostetem Remote-MCP-Endpunkt?
`hardfence mcp-diet` unterstützt aktuell ausschließlich `stdio`-Transport (z. B. `npx -y @supabase/mcp-server-supabase`). Verbinden Sie sich statt mit lokalem `stdio` mit einem entfernten Streamable-HTTP-/OAuth-Endpunkt, nutzen Sie **Atlassian `mcp-compressor`** oder **`mcpproxy-go`**.

### 4. Was ist die größte Layer-2-Token-Falle bei Supabase MCP?
Unbegrenzte `query_logs`-ClickHouse-Abfragen ohne `iso_timestamp_start`/`end` und `LIMIT` sowie `generate_typescript_types`, das komplette `.d.ts`-Dateien über Dutzende Tabellen direkt in den Konversationsverlauf dumpt.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL-MCP-Token-Benchmark](./postgresql.md)
- [Redis-MCP-Token-Benchmark](./redis.md)
- [MongoDB-MCP-Token-Benchmark](./mongodb.md)
