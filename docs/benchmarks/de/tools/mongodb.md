# MongoDB MCP (`mongodb-js/mongodb-mcp-server`) Token-Verbrauch-Benchmark & Optimierungsleitfaden

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [简体中文](../../zh-CN/tools/mongodb.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Unter allen 7 Datenbank-MCP-Servern der Kategorie 3 spielt das offizielle [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`mongodb-mcp-server@3.5.0`) in einer eigenen Gewichtsklasse. Sein vollständiger Katalog registriert **49 Tools** mit **`34.827` Roh-Tokens pro Runde** – durchschnittlich **`711` Tokens pro Tool**, mehr als das **4-Fache** des Pro-Tool-Footprints von [PostgreSQL MCP](./postgresql.md) (`161` Tokens pro Tool) oder [Redis MCP](./redis.md) (`154` Tokens pro Tool) und fast das **20-Fache** des gesamten [BigQuery MCP](./bigquery.md)-Servers (`1.964` Tokens).

Ein Blick in das von `@modelcontextprotocol/server` serialisierte JSON-Schema erklärt, warum bloßes Kürzen von Docstrings kaum Wirkung zeigt: **`91,0 %` des gesamten Servers (`31.700` von `34.827` Tokens) stecken im `inputSchema`**, nicht in `description`. Selbst nach `minify_tool_schema()` wiegt MongoDB immer noch **`16.233` Tokens/Runde** – schwerer als die meisten kompletten Multi-Server-Stacks. Erst vollständiges Layer-1-Lazy-Discovery über `hardfence mcp-diet` drückt den Katalog auf **`387` Tokens/Runde (`98,9 %` Reduktion)**.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | `npm mongodb-mcp-server@3.5.0` voller `AllTools`-Katalog via `McpServer.listTools()` |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Extrahiert aus [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`commit e4e0374936e6a3f087a88993513828a758cb71f4`) |
| **Bereitgestellte Tools** | **49** *(27 Kern-Tools ohne Atlas-Creds)* | Vollständiges MongoDB + Atlas + Atlas Local + Assistant (`49` > Cursors `40`-Tool-Deckel) |
| **Roh-`tools/list`-Footprint** | **34.827 Tok/Runde** | `2.228` Beschreibungs-Tokens + **`31.700` `inputSchema`-Tokens (91,0 %)** (`711` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **16.233 Tok/Runde** | `-53,4 %` via `minify_tool_schema()`, bleibt aber wegen `oneOf`/`anyOf`-ASTs bei `>16k` Tokens |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **98,9 % Reduktion** (`mcp_discover` + `mcp_invoke` fester Mikrokernel) |
| **Bloat-Klassifikation** | `Ausführliche Prosa`, `Tiefe Schemas`, `Redundante Enums` | Allein das Tool `atlas-streams-build` belegt `5.495` Tokens |

Hinweis zur Laufzeitkonfiguration: Ohne Atlas-API-Zugangsdaten registriert `mongodb-mcp-server` standardmäßig `27` MongoDB-Kern-Tools; das Aktivieren der vollständigen Atlas- + Atlas-Local- + Assistant-Toolsets erhöht den Katalog auf `49` Tools (`34.827` Tokens) und sprengt Cursors 40-Tool-Grenze.

---

## Layer-1-Analyse: 89-Property-Streams-Mega-Tools & tiefe Abfrage-ASTs

In `mongodb-mcp-server` entfällt über **64 % (`22.313` von `34.827` Tokens)** des gesamten Katalogs auf nur sechs Tools:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5.495** | 2.180 | `197` Beschr. / `5.279` `inputSchema` | **89 verschachtelte Properties**, **15 Enums (62 Werte)**, 5 `anyOf`-Multi-Cloud-Verbindungsschemas (Kafka, Cluster, S3, Https, AWSKinesisDataStreams, Databricks OAuth) |
| `export` | **3.590** | 954 | `19` Beschr. / `3.556` `inputSchema` | `oneOf` `exportTarget` bettet den vollständigen `find` + `aggregate`-Pipeline + `$vectorSearch`-AST ein (JSON-Verschachtelungstiefe `21`, logische Tiefe `11`) |
| `explain` | **3.578** | 1.017 | `56` Beschr. / `3.507` `inputSchema` | `oneOf` `method` bettet den vollständigen `find` + `aggregate` + `count` + `$vectorSearch`-AST ein (`35` Props, JSON-Verschachtelungstiefe `21`) |
| `atlas-streams-manage` | **3.440** | 1.820 | `107` Beschr. / `3.314` `inputSchema` | **79 Properties**, **11 Enums (45 Werte)**, 5 `anyOf`-Blöcke für Lebenszyklus, Autoscaling, Checkpoints und DLQ |
| `create-index` | **3.311** | 941 | `9` Beschr. / `3.285` `inputSchema` | **27 Properties**, `4` Enums (`11` Werte), `oneOf`-Zweige für klassische vs. Atlas-Search-/Vector-Search-Indexdefinitionen (Tiefe `14`) |
| `aggregate` | **2.899** | 595 | `13` Beschr. / `2.869` `inputSchema` | `22` Properties, vollständige `$vectorSearch`- + `$search`-Stage-Unions (Tiefe `14`) |

Diese Messwerte legen drei zentrale Fakten für die Praxis offen:
1. **Prompt Caching ist bei `34.827` Tokens fragil:** Betreiben Sie MongoDB zusammen mit einem selbst moderaten Dev-Stack (etwa [PostgreSQL MCP](./postgresql.md), [Redis MCP](./redis.md) und GitHub), löst jeder 5-Minuten-TTL-Ablauf, jeder Subagenten-Start oder jeder MCP-Reconnect einen massiven Cache-Miss aus – und in einem `49`-Tool-Katalog begünstigt Aufmerksamkeitsverdünnung Parameter-Halluzinationen innerhalb von `aggregate` und `create-index`.
2. **Minifizierung allein rettet MongoDB nicht:** Selbst nach dem Entfernen jeder redundanten Beschreibung (`16.233` Tokens nach `minify_tool_schema()`) bleiben die `oneOf`/`anyOf`-Zod-to-JSON-Schema-Unions fast halb so groß wie die gesamte 5-Server-Video-Workstation-Basis (`193` Tools = `99.331` → `387` Tokens/Runde, `99,6 %` Reduktion). Verzögertes Falten pro Runde ist zwingend nötig.
3. **Tool-Pruning hilft schon vor der Faltung:** Wenn Sie Atlas Streams oder Atlas-Cluster-Provisioning nie verwenden, verkleinert das Deaktivieren dieser Toolsets die Oberfläche von `49` auf `27` Kern-Tools, bevor die verbleibenden `find`/`aggregate`/`explain`-ASTs auf `387` Tokens gefaltet werden.

---

## Layer-2-Analyse: Unprojizierte BSON-Dokumente & `explain`-Bäume

Die schemalose Flexibilität von MongoDB schafft gefährliche **Layer-2-Fallen (`tools/call`)**, selbst wenn in mehreren Schemas `responseBytesLimit` existiert:

1. **Unprojizierte `find`- und `aggregate`-Dokumente:** Produktive MongoDB-Dokumente enthalten häufig eingebettete Arrays, Audit-Logs, Stripe-Webhooks oder Vektor-Embeddings. Ein `find` ohne explizite `projection` und enges `limit` liefert kilobytegroße EJSON-Dokumente für jeden Treffer zurück.
2. **Polymorphes `collection-schema`-Sampling:** Ein `collection-schema`-Aufruf mit großem `sampleSize` über heterogene Collections erzeugt ausufernde verschachtelte Typbäume über Dutzende optionale Teilfelder.
3. **`explain` mit maximaler Ausführungsstatistik:** Die Abfrage von `explain` mit `allPlansExecution`-Detailtiefe liefert vollständige Winning-Plan- plus verworfene Kandidaten-Bäume, Index-Bounds und Execution-Stage-Statistiken.
4. **Versehentliche `export`-Nutzlasten:** Das Streamen großer Abfrage-Exporte in den Modellkontext statt in begrenzte Dateien oder `responseBytesLimit`-Caps sprengt schnell `16KB–50KB`.

### Praktische MongoDB-Checkliste gegen Token-Bloat
- **Immer `projection`, `limit` und `responseBytesLimit` übergeben:** Beschränken Sie `find` und `aggregate` (`$project`, `$limit`) strikt auf die benötigten Felder.
- **`sampleSize` bei `collection-schema` klein halten:** Prüfen Sie zunächst `10–25` Dokumente, bevor Sie Randfälle inspizieren.
- **`explain` standardmäßig auf `queryPlanner` oder `executionStats` setzen:** Reservieren Sie `allPlansExecution` nur für akute Index-Auswahl-Regressionen.
- **Layer-2-Schutzschalter nutzen:** Halten Sie die `>16KB`-Kappung (`16.384 B`) von `hardfence mcp-diet` als harte Obergrenze aktiv oder schalten Sie `Terse` darunter, wenn Sie repetitive BSON-Dokument-Arrays auswerten.

---

## 6 MCP-Lösungen zur Token-Reduktion für MongoDB-Stacks im Vergleich

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % geringere Vorab-Schemas | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Kein lokaler Proxy in reinen Claude-Umgebungen |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % vorab (`--shrinkfit` >20k Zeichen) | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Versteckt tiefe Zod-`inputSchema`-Bäume + unterstützt HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | Umgeht 40/128-Tool-Limits + TPA-Quarantäne |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Hält das 34k-Token-MongoDB aus Nicht-DB-Workspaces fern |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; 40 %–80 %+ auf JSON-Arrays | Python (`terse-mcp`) transparenter `stdio`-Proxy | Dedupliziert repetitive BSON-/EJSON-Arrays verlustfrei |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **98,9 %** auf MongoDB (`34.827 → 387`); **99,6 %** auf 5-Server-Stack (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | `<0,2 ms` BM25-Faltung + `16KB`-Kappung + `token-autopsy` |

### Ehrliche architektonische Kompromisse
- **Anthropic `defer_loading` / Tool Search** verschiebt MongoDBs `49` Schemas in Claude Code und der Anthropic API sauber ohne lokale Prozesse, lässt sich aber nicht auf Cursor, Codex CLI oder Antigravity übertragen und lässt unprojizierte `find`/`aggregate`-Ausgaben unkomprimiert.
- **Atlassian `mcp-compressor`** verbirgt die `31.700` Tokens schwere `inputSchema`-Wand von `mongodb-mcp-server` hinter `get_tool_schema` + `invoke_tool` über `stdio` sowie Streamable HTTP/OAuth, bringt dafür kompilierte Rust-/PyO3-/napi-rs-Abhängigkeiten mit und bietet keine Offline-Abrechnungs-Autopsie.
- **`mcpproxy-go`** indexiert alle `49` Tools per BM25, umgeht Cursors 40-Tool-Grenze und wendet TPA-Sicherheitsquarantäne an – zum Preis eines persistenten Go-Daemons samt Web UI.
- **MetaMCP** erlaubt die Isolation von MongoDB in einen eigenen `"NoSQL-Ops"`-Docker-/Node.js-Workspace, sodass normale Coding-Sitzungen `0` MongoDB-Tokens zahlen – innerhalb dieses `"NoSQL-Ops"`-Workspace laden jedoch alle `34.827` Tokens weiterhin vorab, sofern nicht mit Faltung pro Runde kombiniert wird.
- **Terse** (`terse-mcp`) glänzt auf Layer 2, wenn `find` oder `aggregate` homogene Arrays von MongoDB-Dokumenten zurückgeben (`__terse_table__`), kann aber die `34.827`-Token-Steuer in Runde 1 nicht allein reduzieren.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** drückt `mongodb-mcp-server` ohne externe Abhängigkeiten und mit AST-geprüft null Netzwerkpaketen von `34.827` auf `387` Tokens/Runde (`98,9 %` Reduktion). **Ehrliche Kompromisse:** `hardfence` unterstützt heute nur `stdio` (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy), benötigt Python `>=3.11` und erzwingt eine harte `>16KB`-Kappung (`16.384 B`) statt verlustfreier struktureller Serialisierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

```bash
# 1. Prüfen, ob MongoDB im 27-Tool-Kernmodus oder 49-Tool-Voll-Atlas-Modus läuft
uvx hardfence mcp-audit

# 2. Historische Sitzungen auf Prompt-Cache-Misses & Layer-2-BSON-Spitzen prüfen
uvx hardfence autopsy --days 7
```

- **Pflicht-Faltung auf Layer 1:** Lassen Sie niemals `34.827` Tokens (`49` Tools) roh in der `.mcp.json`; falten Sie über `hardfence mcp-diet` (`387` Tokens/Runde), `mcp-compressor`, `mcpproxy-go` oder Claude `defer_loading`.
- **Ungenutzte Atlas-Toolsets deaktivieren + Projektionen erzwingen:** Entfernen Sie Atlas Streams, falls ungenutzt, und schreiben Sie bei jedem `find`/`aggregate`-Aufruf `projection` + `limit` + `responseBytesLimit` vor.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum ist `mongodb-mcp-server` 34.827 Tokens groß – so viel schwerer als PostgreSQL oder Redis?
Anders als [PostgreSQL MCP](./postgresql.md) (`1.286` Tokens) oder [Redis MCP](./redis.md) (`8.328` Tokens, überwiegend Docstrings) packt `mongodb-mcp-server` volle **`31.700` Tokens (91,0 %) in tief verschachtelte `inputSchema`-ASTs**: Allein `atlas-streams-build` benötigt `5.495` Tokens über `89` Properties und `15` Enums, während `export` (`3.590` Tokens) und `explain` (`3.578` Tokens) komplette `find`/`aggregate`/`$vectorSearch`-Unions in `oneOf`-Zweigen einbetten.

### 2. Reicht Schema-Minifizierung allein gegen den MongoDB-MCP-Token-Bloat?
Nein. Selbst nachdem `minify_tool_schema()` Leerzeichen und Beschreibungen entfernt hat, verbraucht MongoDB immer noch **`16.233` Tokens/Runde** (`49` Tools) – überschreitet weiterhin Cursors 40-Tool-Grenze und verbraucht rund 42× mehr Tokens als der `387`-Token-Mikrokernel von `hardfence mcp-diet`.

### 3. Exponiert `mongodb-mcp-server` immer 49 Tools?
`49` Tools (`34.827` Tokens) sind der vollständige `AllTools`-Katalog inklusive Atlas-, Atlas-Local- und Assistant-Modulen. Ohne Atlas-API-Zugangsdaten registrieren standardmäßig `27` MongoDB-Kern-Tools – die weiterhin schwere `export`-, `explain`-, `create-index`- und `aggregate`-Schemas enthalten und stark von Faltung profitieren.

### 4. Wie verhindere ich, dass `find` und `aggregate` mein Kontextfenster sprengen?
Geben Sie in Abfragen stets `projection` (oder `$project`), `limit` und `responseBytesLimit` an, lassen Sie die `16KB`-Kappung (`16.384 B`) von `hardfence mcp-diet` aktiv und schalten Sie `Terse` darunter, falls Ihr Workflow verlustfreie Kompression über große homogene Dokument-Arrays erfordert.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL-MCP-Token-Benchmark](./postgresql.md)
- [Redis-MCP-Token-Benchmark](./redis.md)
- [Supabase-MCP-Token-Benchmark](./supabase.md)
