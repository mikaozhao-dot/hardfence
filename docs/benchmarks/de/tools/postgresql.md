# PostgreSQL MCP (`crystaldba/postgres-mcp`) Token-Verbrauch-Benchmark & Optimierungsleitfaden

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [简体中文](../../zh-CN/tools/postgresql.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Wer Claude Code, Cursor, Codex CLI oder Antigravity über [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) an PostgreSQL anbindet, macht aus dem KI-Coding-Assistenten einen echten Datenbank-Diagnosepartner statt eines blinden SQL-Generators. Anstatt zu raten, ob eine Migration einen Sequential Scan auslöst, kann der Agent direkt in der IDE Schemadefinitionen prüfen, Indexabdeckung mit hypothetischen HypoPG-Indizes testen, Hotspots aus `pg_stat_statements` abrufen und `EXPLAIN (ANALYZE, BUFFERS)` ausführen.

Im Gegensatz zu aufgeblähten SaaS- oder Cloud-Steuerungs-MCP-Servern hält `crystaldba/postgres-mcp` seine anfängliche Schema-Oberfläche erfreulich diszipliniert (`1.286` Roh-Tokens über `8` Tools). Die eigentliche Tücke in PostgreSQL-Workflows liegt darin, **wo** die Token-Rechnung tatsächlich entsteht: Das Falten von `1.286` auf `387` Tokens/Runde per `hardfence mcp-diet` spart `69,9 %` auf Layer 1 im Multi-Server-Verbund, doch **Layer-2-Abfragepläne (`tools/call`), SQL-Texte aus `pg_stat_statements` und breite Katalog-Dumps** können die gesamten Layer-1-Schema-Kosten in zwei Runden lautlos übertreffen.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | Diagnose- & Index-Tuning-MCP (`src/postgres_mcp/server.py`) |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Extrahiert aus [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`) |
| **Bereitgestellte Tools** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **Roh-`tools/list`-Footprint** | **1.286 Tok/Runde** | `311` Beschreibungs-Tokens + `825` `inputSchema`-Tokens (`161` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **899 Tok/Runde** | `-30,1 %` via `minify_tool_schema()` (kürzt primär Prosa in `analyze_db_health` & `explain_query`) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **69,9 % Reduktion** (`mcp_discover` + `mcp_invoke` fester Mikrokernel) |
| **Bloat-Klassifikation** | `Kompakt` | Schlanker Layer-1-Katalog; Hauptrisiko ist Layer-2-Diagnose-JSON-Bloat |

Zum Vergleich: Anthropics archivierter Ein-Tool-Server `@modelcontextprotocol/server-postgres` (nur `query`) misst lediglich `42` Roh-Tokens – minimaler Vorab-Aufwand, aber völlig ohne Indexanalyse, HypoPG-Probeläufe oder `pg_stat_statements`-Inspektion.

---

## Layer-1-Analyse: Warum `postgres-mcp` kompakt und dennoch nicht trivial ist

Mit `1.286` Tokens über `8` Tools (`161` Tokens pro Tool) vermeidet `crystaldba/postgres-mcp` den Tool-Wildwuchs und OpenAPI-Explosionen mit Hunderten Eigenschaften wie bei [MongoDB MCP](./mongodb.md) (`34.827` Tokens) oder [Supabase MCP](./supabase.md) (`10.500` Tokens). Dennoch konzentriert sich sein Schema-Gewicht stark auf zwei DBA-spezifische Tools:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | `34` Beschr. / `300` `inputSchema` | `sql`, Boolean `analyze` und verschachteltes `hypothetical_indexes`-Array (`table`/`columns`/`using`) für HypoPG |
| `analyze_db_health` | **238** | 60 | `177` Beschr. / `40` `inputSchema` | 177-Token-Docstring mit Aufzählung der Health-Check-Typen (`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`) |
| `get_top_queries` | **159** | 133 | `29` Beschr. / `112` `inputSchema` | Parameter `sort_by` und `limit` für Abfragen auf `pg_stat_statements` |
| `analyze_query_indexes` | **152** | 152 | `19` Beschr. / `113` `inputSchema` | `queries`-Array (Tiefe 4), `max_index_size_mb` und 2-wertiges `method`-Enum (`dta`, `llm`) |
| `get_object_details` | **132** | 132 | `14` Beschr. / `99` `inputSchema` | `schema_name`, `object_name` und `object_type` |
| `analyze_workload_indexes` | **116** | 116 | `22` Beschr. / `74` `inputSchema` | Workload-weiter Index-Berater (`max_index_size_mb`, 2-wertiges `method`-Enum) |
| `list_objects` | **100** | 100 | `7` Beschr. / `76` `inputSchema` | Filter `schema_name` und `object_type` |
| `list_schemas` | **38** | 38 | `9` Beschr. / `11` `inputSchema` | Parameterloser Schema-Enumerator |

Daraus ergeben sich zwei klare technische Muster:
1. **`explain_query` + `analyze_db_health` machen 45,8 % des Servers aus (`589` von `1.286` Tokens).** `analyze_db_health` schrumpft mit `minify_tool_schema()` sauber (`238 → 60` Tokens), weil `74 %` seines Gewichts aus einer langen Docstring-Checkliste statt aus JSON-Schema-Struktur bestehen. Umgekehrt trägt `explain_query` volle `300` Tokens an verschachteltem `hypothetical_indexes`-Schema (Tiefe 4), damit das Modell B-Tree-/GIN-Indizes per HypoPG simulieren kann, ohne `CREATE INDEX` auszuführen.
2. **Einzelbetrieb vs. Multi-Server-Ökonomie.** Allein betrieben ist `crystaldba/postgres-mcp` mit `1.286` Tokens so günstig, dass eine isolierte Faltung nur `899` Tokens/Runde spart (`1.286 → 387`). Produktive Datenbank-Workflows betreiben Postgres jedoch selten allein: Kombinieren Sie `postgres-mcp` mit [Redis MCP](./redis.md) (`8.328` Tokens), [Supabase MCP](./supabase.md) (`10.500` Tokens) oder dem 5-Server-Workstation-Stack (`193` Tools = `99.331` → `387` Tokens/Runde, `99,6 %` Reduktion), entfernt das gemeinsame Falten weitere `1.286` Tokens aus jedem Kaltstart und Cache-Miss.

---

## Layer-2-Analyse: Wo PostgreSQL-MCP-Sitzungen tatsächlich Tokens verbrennen

Sobald ein Agent eine langsame Abfrage analysiert, wird **Layer 2 (`tools/call`-Antworten)** zum dominanten Kostentreiber:

1. **Verschachtelte `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`-Ausführungsbäume:** Ein Aufruf von `explain_query` mit `analyze: true` auf analytischem SQL mit mehreren Joins liefert tief verschachtelte JSON-Planknoten (`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, `Filter`-Strings). Ein 15-Knoten-Join-Plan erzeugt routinemäßig `6KB–25KB` JSON, das in jeder Folgerunde erneut übermittelt wird.
2. **Ungekürzte `pg_stat_statements`-Payloads (`get_top_queries`):** Produktive ORMs (Prisma, Drizzle, SQLAlchemy, Hibernate) generieren kilobytegroße `SELECT`-Statements mit über 80 Spaltenprojektionen und riesigen `IN ($1, $2, ...)`-Listen. Das Abrufen der Top 10–20 Abfragen über `get_top_queries` ohne strenges `limit` flutet den Verlauf mit rohem SQL und I/O-Zählern.
3. **Breite Enterprise-Kataloge (`list_objects` / `get_object_details`):** Ein `list_objects` auf einem historisch gewachsenen `public`-Schema mit über 300 Tabellen/Views – oder die Inspektion einer denormalisierten 90-Spalten-Event-Tabelle samt 18 partiellen Indizes und Fremdschlüsseln via `get_object_details` – injiziert dichte, repetitive JSON-Dictionaries in den Kontext.

### Praktische PostgreSQL-Checkliste gegen Token-Bloat
- **`get_top_queries` begrenzen:** Halten Sie `limit` bei `3` bis `5` statt `20+` und sortieren Sie gezielt nach `total_time` oder `mean_time`.
- **HypoPG-Indizes vor `analyze: true` prüfen:** Rufen Sie `explain_query` bei teuren Abfragen zuerst mit `analyze: false` auf, um Planer-Schätzungen sicher zu prüfen, bevor Ausführungszeit und ausführliche `Buffers`-Telemetrie anfallen.
- **`list_objects` nach `schema_name` und `object_type` filtern:** Dumpen Sie niemals `public` ungefiltert, wenn Sie nur eine einzelne Partition oder Materialized View untersuchen.
- **Übergroße Ausgaben auf Transport-Ebene absichern:** Nutzen Sie die `>16KB`-Antwortkappung (`16.384 B`) von `hardfence mcp-diet` samt Paginierungshinweisen oder schalten Sie `Terse` darunter, wenn Sie wiederholt große JSON-Explain-Bäume auswerten.

---

## 6 MCP-Lösungen zur Token-Reduktion für PostgreSQL-Stacks im Vergleich

Wenn PostgreSQL zusammen mit schwereren Dev-, Cloud- oder SaaS-MCP-Servern läuft, adressieren sechs reale Lösungen Layer-1- und Layer-2-Kosten mit unterschiedlichen Kompromissen:

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % geringere Vorab-Schemas | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Kein lokaler Proxy nötig in reiner Claude-Umgebung |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % geringere Vorab-Schemas | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Einstellbare Kompression + `--shrinkfit` (>20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | Tool-Poisoning-Attack-(TPA-)Quarantäne & SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Trennt DB-Workspaces von fremden Toolsets |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; 40 %–80 %+ auf Tabellenlisten | Python (`terse-mcp`) transparenter `stdio`-Proxy | Verlustfreie `__terse_table__`-Kompression auf breiten SQL-/Katalogzeilen |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **69,9 %** auf `postgres-mcp` (`1.286 → 387`); **99,6 %** auf 5-Server-Stack (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | `<0,2 ms` BM25-Faltung + `token-autopsy`-Cache-Forensik |

### Ehrliche architektonische Kompromisse
- **Anthropic `defer_loading` / Tool Search** hält Prompt-Cache-Grenzen innerhalb von Claude Code und der Messages API ohne Subprozesse nativ stabil – ideal für reine Claude-Teams. Auf Cursor, Codex CLI oder Antigravity lässt es sich jedoch nicht übertragen und verkleinert keine `EXPLAIN`- oder `pg_stat_statements`-Layer-2-Payloads.
- **Atlassian `mcp-compressor`** unterstützt sowohl `stdio` als auch entfernte Streamable-HTTP-/OAuth-MCP-Gateways (`crates/mcp-compressor-core`) sowie optionales `--shrinkfit` ab 20.000 Zeichen. Es benötigt kompilierte Rust-/PyO3-/napi-rs-Bindings und bietet keine Offline-Abrechnungs-Autopsie für Sitzungslogs.
- **`mcpproxy-go`** kombiniert BM25-Tool-Discovery mit Tool-Poisoning-Attack-(TPA-)Quarantäne und optionalem SARIF-Scan – wertvoll, wenn `postgres-mcp` neben ungeprüften Community-MCPs läuft, bringt jedoch für lokale Einzelplatz-Postgres-Setups einen Go-Daemon samt Web UI mit.
- **MetaMCP** punktet bei visueller Workspace-Isolation (z. B. Produktiv-DB-Server per Web GUI von Frontend-/Design-Tools trennen), erfordert aber Docker + Node.js + eine Backend-Datenbank und faltet Schemas innerhalb eines aktiven Workspace nicht automatisch pro Runde.
- **Terse** (`terse-mcp`) setzt rein auf Layer 2 über verlustfreie `__terse_dict__`-/`__terse_table__`-Serialisierung – sehr wirksam, wenn `get_top_queries` oder `list_objects` repetitive Zeilenobjekte liefern, lässt aber Layer-1-`tools/list`-Schemas unangetastet, sofern kein Layer-1-Proxy vorgeschaltet wird.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** faltet `postgres-mcp` und alle mitlaufenden `stdio`-Server auf einen festen `387`-Token-Mikrokernel (`mcp_discover` + `mcp_invoke`) ohne externe Abhängigkeiten und mit AST-geprüft null Netzwerkpaketen. **Ehrliche Kompromisse:** `hardfence` unterstützt heute nur `stdio` (keine Web UI und kein Remote-Streamable-HTTP- oder OAuth-Proxy), benötigt Python `>=3.11` und erzwingt eine harte `>16KB`-Kappung (`16.384 B`) mit Paginierungshinweisen statt verlustfreier struktureller Serialisierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

Prüfen Sie vor dem Proxy-Tuning, welcher Anteil Ihrer PostgreSQL-Sitzungskosten aus anfänglichen `tools/list`-Schemas versus `tools/call`-Abfrageplänen stammt:

```bash
# 1. Aktive stdio-MCP-Schemas offline messen (0 Netzwerkpakete)
uvx hardfence mcp-audit

# 2. Sitzungsverbrauch der letzten 7 Tage aufschlüsseln (Schema-Präfix vs. Layer-2-Payloads)
uvx hardfence autopsy --days 7
```

- **Wenn `postgres-mcp` Ihr einziger eingebundener Server ist** (`1.286` Tokens): Einzelfaltung spart `899` Tokens/Runde – optional, außer Sie starten Hunderte kurzer Subagenten. Priorisieren Sie stattdessen `limit` in `get_top_queries` sowie `>16KB`- / Terse-Schutz für Layer 2.
- **Wenn `postgres-mcp` neben schweren Servern läuft** (wie [MongoDB MCP](./mongodb.md), [Redis MCP](./redis.md), [Supabase MCP](./supabase.md) oder Browser-/Dev-Stacks): Verpacken Sie Ihre gesamte `.mcp.json` hinter `hardfence mcp-diet` (oder `mcp-compressor` / `defer_loading`), sodass die `8` Diagnose-Tools von PostgreSQL kostenlos im `387`-Token-Mikrokernel aufgehen.

---

## Häufig gestellte Fragen (FAQ)

### 1. Lohnt sich das Falten von `crystaldba/postgres-mcp` mit `mcp-diet`, wenn es nur 1.286 Tokens kostet?
Isoliert betrachtet spart das Falten von `1.286 → 387` Tokens immerhin `69,9 %` (`899` Tokens/Runde) – moderat im Vergleich zu Multi-Zehntausend-Token-Servern. In der Praxis läuft PostgreSQL jedoch selten allein: Bündelt man `postgres-mcp` in einer Multi-Server-`.mcp.json` über `hardfence mcp-diet`, teilt es sich denselben `387`-Token-Mikrokernel mit Redis, MongoDB, Supabase oder Dev-Tools bei effektiv null marginalen Layer-1-Kosten.

### 2. Warum ist `explain_query` (351 Tokens) größer als die übrigen PostgreSQL-Tools?
`explain_query` widmet `300` seiner `351` Tokens dem `inputSchema`, konkret der Definition des `hypothetical_indexes`-Arrays (`table`, `columns`, `using`-Indextyp) für PostgreSQLs HypoPG-Erweiterung, damit Agenten Indexeffekte simulieren können, bevor reale Indizes angelegt werden.

### 3. Wie schlägt sich `crystaldba/postgres-mcp` gegen Anthropics altes `@modelcontextprotocol/server-postgres`?
Das archivierte `@modelcontextprotocol/server-postgres` bot nur ein einziges `query`-Tool (`42` Roh-Tokens), sodass das Modell `pg_catalog`- und `EXPLAIN`-Abfragen jedes Mal manuell schreiben musste. `crystaldba/postgres-mcp` investiert `1.286` Tokens für `8` strukturierte DBA-Tools (`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`), was die Diagnosequalität stark verbessert und dennoch kompakt faltbar bleibt.

### 4. Was verursacht in PostgreSQL-MCP-Sitzungen tatsächlich Token-Explosionen?
Layer-2-`tools/call`-Ergebnisse: ungekürzte `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`-Ausführungsbäume, lange ORM-SQL-Strings aus `pg_stat_statements` via `get_top_queries` sowie `list_objects`-/`get_object_details`-Dumps auf Schemas mit Hunderten Tabellen oder Spalten.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [MySQL-MCP-Token-Benchmark](./mysql.md)
- [SQLite-MCP-Token-Benchmark](./sqlite.md)
- [Supabase-MCP-Token-Benchmark](./supabase.md)
