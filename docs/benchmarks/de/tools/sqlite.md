# SQLite MCP (`jparkerweb/mcp-sqlite`) Token-Verbrauch-Benchmark & Optimierungsleitfaden

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [简体中文](../../zh-CN/tools/sqlite.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

SQLite ist die Standard-Persistenzschicht für Prototypen, CLI-Tools, Desktop-Apps und Test-Fixtures – weshalb ein SQLite-MCP-Server oft zu den ersten Datenbank-Brücken gehört, die Entwickler in Claude Code, Cursor, Codex CLI oder Antigravity einbinden. Bei lokalen `stdio`-Probes für diesen Benchmark stießen wir zudem auf ein wichtiges Laufzeit-Detail im Ökosystem: Anthropics älteres Python-Paket (`mcp-server-sqlite==2025.4.25`) stürzt unter modernen Python-3.14- / `mcp`-2.x-Umgebungen sofort ab (`AttributeError: 'Server' object has no attribute 'list_resources'`), wodurch die aktive Node-/TypeScript-Implementierung [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite) (`npx -y mcp-sqlite :memory:`) die funktionierende lokale `stdio`-Referenz darstellt.

Direkt per Live-`stdio`-Probe gemessen, exponiert `jparkerweb/mcp-sqlite` genau **`8` Tools** mit insgesamt **`962` Roh-Tokens/Runde**. Während `hardfence mcp-diet` diese `8` Tools auf `387` Tokens/Runde (`59,8 %` Reduktion) faltet, zeigt das Schema ein subtiles MCP-2025-Protokollartefakt (`execution: {"taskSupport": "forbidden"}`) sowie ein zweigeteiltes CRUD-plus-SQL-Design, dessen reale Kostenrisiken bei **unbegrenzten Tabellenabfragen auf Layer 2 (`tools/call`)** entstehen.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `SQLite MCP (mcp-sqlite)` | Aktiver JS/TS-`stdio`-Server `jparkerweb/mcp-sqlite` |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-Probe: `npx -y mcp-sqlite :memory:` (`mcp_probe.probe_server`) |
| **Bereitgestellte Tools** | **8** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **Roh-`tools/list`-Footprint** | **962 Tok/Runde** | `150` Beschreibungs-Tokens + `577` `inputSchema`-Tokens + `72` `execution`-Metadaten-Tokens (`120` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **742 Tok/Runde** | `-22,9 %` via `minify_tool_schema()` (entfernt `execution`-Metadaten + kürzt Beschreibungen) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **59,8 % Reduktion** (`mcp_discover` + `mcp_invoke` fester Mikrokernel) |
| **Bloat-Klassifikation** | `Metadaten-Rauschen` | `7,5 %` (`72` Tokens) entfallen auf MCP-2025-`execution`-Metadatenblöcke über alle 8 Tools |

---

## Layer-1-Analyse: CRUD-Aufteilung + MCP-2025-`execution`-Metadaten-Rauschen

Anders als Ein-Tool-SQL-Wrapper wie [MySQL MCP](./mysql.md) (`77` Tokens, nur `mysql_query`) trennt `jparkerweb/mcp-sqlite` strukturiertes Tabellen-CRUD (`create_record`, `read_records`, `update_records`, `delete_records`) von rohem SQL (`query`) und Katalog-Inspektion (`db_info`, `list_tables`, `get_table_schema`):

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | `15` Beschr. / `133` `inputSchema` | `table`, `data`-Objekt und `conditions`-Filterobjekt (Tiefe `5`, `3` Properties) |
| `read_records` | **152** | 124 | `19` Beschr. / `103` `inputSchema` | `table`, `conditions`, `limit` und `offset` (Tiefe `5`, `4` Properties) |
| `delete_records` | **135** | 108 | `16` Beschr. / `89` `inputSchema` | `table` und `conditions`-Objekt (Tiefe `5`, `2` Properties) |
| `create_record` | **130** | 103 | `15` Beschr. / `86` `inputSchema` | `table` und `data`-Objekt (Tiefe `5`, `2` Properties) |
| `query` | **116** | 89 | `21` Beschr. / `68` `inputSchema` | Parametrisierter `sql`-String und `values`-Array (Tiefe `5`, `2` Properties) |
| `get_table_schema` | **95** | 67 | `20` Beschr. / `44` `inputSchema` | Einzelner `tableName`-Parameter |
| `db_info` | **80** | 53 | `25` Beschr. / `27` `inputSchema` | Parameterlose Prüfung auf Datenbankpfad, Größe und Tabellenanzahl |
| `list_tables` | **75** | 47 | `19` Beschr. / `27` `inputSchema` | Parameterloser Enumerator der Nutzertabellen |

Zentrale Layer-1-Befunde aus dem gemessenen `tools/list`-JSON:
1. **`execution: {"taskSupport": "forbidden"}` erzeugt `72` Tokens (`7,5 %`) reines Metadaten-Rauschen.** Jedes einzelne der `8` Tools emittiert ein identisches `execution`-Objekt (~9 Tokens pro Tool). Auch wenn `72` Tokens isoliert gering wirken, erklärt dies, warum `minify_tool_schema()` direkt `962 → 742` Tokens senkt (`-220` Tokens über `execution` + Wortfülle), ohne einen einzigen Parameternamen zu verändern.
2. **Moderater Solo-ROI vs. starker Bundle-ROI.** Isoliertes Falten von `sqlite` (`962 → 387`, Ersparnis `575` Tokens/Runde) bringt `59,8 %` Reduktion – nützlich in langen 30-Runden-Sitzungen, wenn auch kleiner als bei [MongoDB MCP](./mongodb.md) (`34.827` Tokens) oder [Redis MCP](./redis.md) (`8.328` Tokens). Sitzt `sqlite` jedoch in einem Multi-Server-Workstation-Stack (etwa der 5-Server-Basis mit `193` Tools = `99.331` → `387` Tokens/Runde, `99,6 %` Reduktion), entfernt das gemeinsame Falten alle `962` Tokens ohne zusätzliche Mikrokernel-Kosten.

---

## Layer-2-Analyse: Unbegrenzte `read_records` und lokaler SQLite-State-Bloat

Im täglichen Agenten-Debugging entstehen SQLite-Token-Spitzen auf **Layer 2 (`tools/call`)** statt in `tools/list`:

1. **`read_records` ohne `limit` / `offset`:** Obwohl `read_records` optionale `limit`- und `offset`-Felder anbietet, ist keines davon im `inputSchema` verpflichtend. Ein Agent, der ohne `limit` eine lokale `cache.db`, `analytics.sqlite` oder einen gescrapten Datensatz abfragt, zieht Tausende Zeilen in einer einzigen JSON-Nutzlast.
2. **Breite BLOB-/JSON-Textspalten über `query`:** Lokale SQLite-Datenbanken speichern häufig serialisierte JSON-Payloads, HTML-Snapshots oder Base64-Blobs in `TEXT`-Spalten. Ein einziges `SELECT * FROM events LIMIT 25` kann `30KB–100KB` an maskierten JSON-Strings in den Konversationsverlauf injizieren.
3. **Wiederholte Schema-Ermittlung (`get_table_schema`):** Bei lokalen App-Datenbanken mit 20–40 Tabellen rufen Agenten oft `list_tables` gefolgt von sequenziellen `get_table_schema`-Calls auf und häufen redundante Spalten-Metadaten über mehrere Runden an.

### Praktische SQLite-Checkliste gegen Token-Bloat
- **Bei `read_records` immer `limit` und `offset` angeben** (z. B. `limit: 20`) oder `query` mit expliziter Spaltenprojektion (`SELECT id, status, created_at` statt `SELECT *`) nutzen.
- **Keine `TEXT`-Payload-Blobs blind dumpen:** Prüfen Sie Feldlängen vorab mit `SELECT id, length(payload) FROM events LIMIT 10`, bevor Sie Rohspalten laden.
- **Übergroße Antworten automatisch kappen:** Lassen Sie die `>16KB`-Kappung (`16.384 B`) von `hardfence mcp-diet` samt Paginierungshinweisen aktiv oder schalten Sie `Terse` vor, wenn breite homogene Zeilenarrays verarbeitet werden.

---

## 6 MCP-Lösungen zur Token-Reduktion für SQLite-Stacks im Vergleich

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % vorab bei großen Katalogen | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine Middleware für reine Claude-Workflows |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % vorab (`--shrinkfit` >20k Zeichen) | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Multi-Client-Kompression + HTTP-/OAuth-Unterstützung |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | TPA-Quarantäne + SARIF-Sicherheitsscan |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Trennt lokale DB-Tools von schweren SaaS-/Video-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; 40 %–80 %+ auf Zeilen-Arrays | Python (`terse-mcp`) transparenter `stdio`-Proxy | Verlustfreie `__terse_table__`-Deduplizierung auf `read_records` / `query` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **59,8 %** auf `mcp-sqlite` (`962 → 387`); **99,6 %** auf 5-Server-Stack (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | Abhängigkeitsfreie BM25-Faltung + `16KB`-Cap + `token-autopsy` |

### Ehrliche architektonische Kompromisse
- **Anthropic `defer_loading` / Tool Search** vermeidet jeden lokalen Wrapper-Prozess in Claude Code und der Anthropic API, lässt sich jedoch nicht in Cursor, Codex CLI oder Antigravity nutzen und komprimiert keine Layer-2-SQLite-Dumps.
- **Atlassian `mcp-compressor`** entfernt Schema-Rauschen und bietet optionales `--shrinkfit` (>20k Zeichen) über `stdio` und Streamable HTTP/OAuth – zum Preis kompilierter Rust-/PyO3-/napi-rs-Abhängigkeiten und ohne Sitzungs-Kostenforensik.
- **`mcpproxy-go`** ergänzt Tool-Poisoning-Attack-(TPA-)Quarantäne und eine eingebettete Web UI – hilfreich beim Betrieb von Drittanbieter-Servern, aber schwerer als nötig, wenn `mcp-sqlite` Ihr primärer lokaler Server ist.
- **MetaMCP** isoliert lokale DB-Server in eigene Web-GUI-Workspaces; Docker + Node.js + Backend-Datenbank sind für eine leichte lokale SQLite-Datei jedoch überdimensioniert, sofern Sie MetaMCP nicht ohnehin zentral betreiben.
- **Terse** (`terse-mcp`) zielt ausschließlich auf Layer 2 – ideal, wenn `read_records` oder `query` große Arrays gleichförmiger Objekte zurückgeben, schrumpft aber allein nicht das `962`-Token-Layer-1-Schema.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** faltet `mcp-sqlite` zusammen mit anderen `stdio`-Tools ohne Abhängigkeiten und ohne Netzwerkpakete auf `387` Tokens/Runde. **Ehrliche Kompromisse:** `hardfence` unterstützt heute nur `stdio` (keine Web UI und kein Remote-Streamable-HTTP- oder OAuth-Proxy), erfordert Python `>=3.11` und erzwingt eine harte `>16KB`-Kappung (`16.384 B`) mit Paginierungshinweisen statt verlustfreier struktureller Serialisierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

```bash
# 1. Lokales SQLite + Begleit-MCP-Schemas offline messen (0 Netzwerkpakete)
uvx hardfence mcp-audit

# 2. Prüfen, ob query/read_records-Payloads oder Schema-Präfixe Ihre Rechnung treiben
uvx hardfence autopsy --days 7
```

- **Isoliertes SQLite (`962` Tokens):** Das Falten spart `575` Tokens/Runde (`59,8 %`); achten Sie ebenso konsequent auf `limit` + `offset` bei `read_records` und halten Sie `TEXT`-Blob-Spalten aus `SELECT *` heraus.
- **Multi-Server-Workspace:** Bündeln Sie `mcp-sqlite` innerhalb von `hardfence mcp-diet` (oder `mcp-compressor` / `defer_loading`), sodass alle `8` SQLite-Tools im gemeinsamen `387`-Token-Mikrokernel aufgehen und von der `>16KB`-Schutzgrenze profitieren.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum wurde `jparkerweb/mcp-sqlite` statt des offiziellen Python-Pakets `mcp-server-sqlite` gemessen?
Bei der lokalen `stdio`-Messung stürzte das PyPI-Paket `mcp-server-sqlite==2025.4.25` unter Python 3.14 / `mcp` 2.x sofort ab (`AttributeError: 'Server' object has no attribute 'list_resources'`). Die aktive JS/TS-Variante `jparkerweb/mcp-sqlite` (`npx -y mcp-sqlite :memory:`) initialisiert sauber über `stdio` und bildet den produktiven Einsatz ab.

### 2. Was bedeutet das Tag `Metadaten-Rauschen` im SQLite-MCP-Benchmark?
Alle `8` Tools in `jparkerweb/mcp-sqlite` enthalten einen MCP-2025-Block `execution: {"taskSupport": "forbidden"}`, der `72` Tokens (`7,5 %` des gesamten `962`-Token-Servers) verbraucht, ohne dem Modell irgendeine nutzbare Parameter-Information für den SQLite-Aufruf zu liefern.

### 3. Spart `mcp-diet` bei `mcp-sqlite` genug, um sich zu lohnen?
Allein auf `mcp-sqlite` (`962 → 387` Tokens, `59,8 %` Reduktion) spart es `575` Tokens/Runde und ergänzt die `>16KB`-Kappung als Schutz vor unbegrenzten `read_records`-Aufrufen. Der Nutzen steigt drastisch, sobald sich `sqlite` den `387`-Token-Mikrokernel mit größeren Datenbank-, Browser- oder SaaS-Servern teilt.

### 4. Sollte ich `read_records` oder `query` nutzen, um Layer-2-Tokens zu minimieren?
Nutzen Sie `read_records` mit explizitem `limit` und `offset` für einfache gefilterte Abfragen und wechseln Sie zu `query`, sobald Sie Spaltenprojektion (zum Ausschließen breiter `TEXT`- oder JSON-Spalten) oder Vorabprüfungen mit `COUNT(*)` / `length()` benötigen.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL-MCP-Token-Benchmark](./postgresql.md)
- [MySQL-MCP-Token-Benchmark](./mysql.md)
- [MongoDB-MCP-Token-Benchmark](./mongodb.md)
