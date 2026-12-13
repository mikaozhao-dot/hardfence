# BigQuery MCP (`googleapis/mcp-toolbox`) Token-Verbrauch-Benchmark & Optimierungsleitfaden

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [简体中文](../../zh-CN/tools/bigquery.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Google Clouds [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`bigquery.yaml`-Vorkonfiguration) verfolgt beim Layer-1-Schema-Design einen sehr disziplinierten Ansatz. Über **`9` Analyse- und Katalog-Tools** liegt der rohe `tools/list`-Footprint bei lediglich **`1.964` Tokens pro Runde** – wobei alle `description`-Blöcke zusammen nur **`144` Tokens über den gesamten Server** belegen. Das Falten von BigQuery hinter `hardfence mcp-diet` senkt den Runde-1-Overhead um **`80,3 %`** (`1.964 → 387` Tokens/Runde).

Doch jeder, der einen KI-Agenten auf ein produktives Google-BigQuery-Data-Warehouse losgelassen hat, weiß, dass die `1.964` Layer-1-Tokens selten der eigentliche Kostenschock sind. **Layer 2 (`tools/call`-Antworten) dominiert den Token-Verbrauch bei BigQuery MCP:** Ein einziger `get_table_info`-Aufruf auf einer breiten Event-Tabelle mit verschachtelten `RECORD`/`STRUCT`-Feldern oder ein unbegrenzter `list_table_ids`-/`execute_sql`-Dump injiziert routinemäßig **10×–50×** mehr Tokens als der gesamte Layer-1-Katalog.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `BigQuery MCP (googleapis/mcp-toolbox)` | Vorgefertigtes BigQuery-Toolset (`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`) |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Extrahiert aus [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`commit a06773c5df4df550eec0bc52e43f3d336a70c5b5`) |
| **Bereitgestellte Tools** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **Roh-`tools/list`-Footprint** | **1.964 Tok/Runde** | `144` Beschreibungs-Tokens + `1.660` `inputSchema`-Tokens (`218` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **1.529 Tok/Runde** | `-22,1 %` via `minify_tool_schema()` (Beschreibungen sind bereits minimal) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **80,3 % Reduktion** (`mcp_discover` + `mcp_invoke` fester Mikrokernel) |
| **Bloat-Klassifikation** | `Kompakt` | Schlanke Layer-1-Schemas; **Layer 2 (`RECORD`/`STRUCT`-Metadaten & SQL-Zeilen) dominiert** |

---

## Layer-1-Analyse: Kompakte BI- & ML-Schemas (`1.964` Tokens)

Anders als [Redis MCP](./redis.md) (`57,2 %` Prosa) oder [MongoDB MCP](./mongodb.md) (`34.827` Tokens an ASTs) hält `googleapis/mcp-toolbox` die Beschreibungen knapp (`144` Tokens über 9 Tools) und legt `84,5 %` (`1.660` Tokens) in typisierte analytische `inputSchema`-Parameter:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | `27` Beschr. / `498` `inputSchema` | 6 mehrdimensionale BigQuery-ML-Contribution-Analysis-Properties (`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | `20` Beschr. / `267` `inputSchema` | 8 Dataplex-/Katalog-Filter-Props (`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize` usw.) |
| `ask_data_insights` | **217** | 151 | `36` Beschr. / `163` `inputSchema` | Konversationeller Analyse-Prompt + `table_references`-Array |
| `forecast` | **202** | 202 | `12` Beschr. / `174` `inputSchema` | BigQuery-ML-Zeitreihenprognose-Props (`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | `8` Beschr. / `158` `inputSchema` | Filter `project`, `dataset`, `limit` und `prefix` |

Die verbleibenden vier Tools – `list_dataset_ids` (`155` Tokens), `get_table_info` (`127` Tokens), `execute_sql` (`118` Tokens) und `get_dataset_info` (`112` Tokens) – sind bemerkenswert leicht. Ein wichtiger Praxis-Hinweis: **Das Falten von `bigquery` per `hardfence mcp-diet` spart `80,3 %` (`1.964 → 387` Tokens/Runde)** und lohnt sich sofort, sobald BigQuery die `.mcp.json` mit Cloud-, Browser- oder anderen Datenbank-Servern teilt (zum Vergleich: der 5-Server-Workstation-Stack sinkt bei `193` Tools von `99.331 → 387` Tokens/Runde, `-99,6 %`).

---

## Layer-2-Analyse: Warum BigQuery-MCP-Verbrauch zur Laufzeit explodiert

In BigQuery-Warehouses ist **Layer 2 (`tools/call`-Antworten)** der eigentliche Budgetkiller:

1. **Verschachtelte `RECORD`-/`STRUCT`-Tabellenschemas (`get_table_info`):** Enterprise-BigQuery-Tabellen (GA4-Event-Exporte, Billing-Exporte, Telemetrie-Logs) definieren oft **100–400+ Spalten mit verschachtelten `RECORD`-(`REPEATED`/`STRUCT`-)Unterfeldern**. Ein Aufruf von `get_table_info` liefert den kompletten JSON-Schemabaum – Spaltennamen, Unterfelder, Beschreibungen, Modi und Partitionierungsmetadaten – und verschlingt leicht `15KB–80KB` pro Tabelle!
2. **Datasets mit Tausenden Tabellen (`list_table_ids` / `search_catalog`):** Der Aufruf von `list_table_ids` ohne strenges `limit` und `prefix` (insbesondere bei geshardeten `events_YYYYMMDD`-Tabellen!) oder `search_catalog` ohne kleines `pageSize` flutet den Kontext mit Tausenden Tabellennamen.
3. **Breite analytische Ergebnismengen (`execute_sql`):** Wer `execute_sql` ohne vorheriges `dry_run: true` ausführt – oder breite Aggregationen ohne `LIMIT` abruft –, riskiert sowohl Token-Bloat als auch BigQuery-Bytes-Scanned-Kosten.

### Praktische BigQuery-Checkliste gegen Token-Bloat
- **Zuerst `execute_sql(..., dry_run=true)` ausführen:** BigQuery MCP bietet auf `execute_sql` explizit einen `dry_run`-Boolean! Prüfen Sie SQL-Syntax und geschätzte gescannte Bytes vor der Ausführung.
- **`INFORMATION_SCHEMA.COLUMNS` mit `SELECT column_name, data_type` statt blindem `get_table_info` auf Mega-Tabellen abfragen:** Filtern Sie nach Präfix oder Top-Level-Spaltennamen, wenn Sie nur wenige Unterfelder brauchen.
- **Bei `list_table_ids` immer `prefix` + `limit` und bei `search_catalog` `pageSize` setzen:** Verhindern Sie, dass datumsgeshardete `events_2026*`-Tabellen Runde 2 überfluten.
- **Layer-2-Payloads absichern:** Nutzen Sie die `>16KB`-Kappung (`16.384 B`) von `hardfence mcp-diet` als Schutzschalter und kombinieren Sie `Terse` (`__terse_table__`), wenn Ihr Workflow analytische Tabellen unter 50KB mit verlustfreier Schlüsseldeduplizierung verarbeitet.

---

## 6 MCP-Lösungen zur Token-Reduktion für BigQuery-Stacks im Vergleich

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % vorab bei großen Katalogen | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Kein Zusatzprozess in reinen Claude-Analyse-Workflows |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % vorab (`--shrinkfit` >20k Zeichen) | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Stark beim Betrieb von `mcp-toolbox` über Streamable HTTP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | Unterstützt Remote HTTP/SSE + TPA-Quarantäne |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Trennt `"BI / Warehouse"`-Tools in einen eigenen Workspace |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; **40 %–80 %+ auf Tabellenzeilen** | Python (`terse-mcp`) transparenter `stdio`-Proxy | **Höchster Layer-2-ROI auf `execute_sql` & `get_table_info`-JSON** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **80,3 %** auf BigQuery (`1.964 → 387`); **99,6 %** auf 5-Server-Stack (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | Abhängigkeitsfreie BM25-Faltung + `16KB`-Dump-Cap + `token-autopsy` |

### Ehrliche architektonische Kompromisse
- **Anthropic `defer_loading` / Tool Search** lädt BigQuerys ML-/BI-Tools in Claude Code ohne Proxy nach, ist jedoch auf Anthropic beschränkt und komprimiert keine breiten `execute_sql`- oder `get_table_info`-Antworten.
- **Atlassian `mcp-compressor`** ist besonders attraktiv, wenn Sie `googleapis/mcp-toolbox` als entfernten Streamable-HTTP-/OAuth-Dienst bereitstellen (`--shrinkfit` kürzt zudem Antworten >20.000 Zeichen), bringt jedoch kompilierte Rust-/PyO3-Abhängigkeiten mit und hat keine Offline-Sitzungs-Kostenforensik.
- **`mcpproxy-go`** funktioniert sowohl mit `stdio` als auch mit Remote-HTTP-/SSE-Deployments von `mcp-toolbox` inklusive BM25-Discovery und TPA-Quarantäne, erfordert aber einen dauerhaft laufenden Go-Daemon.
- **MetaMCP** trennt BigQuery via Docker + Web GUI sauber von Software-Engineering-Workspaces, faltet innerhalb des aktiven Workspace jedoch keine Schemas und komprimiert keine Layer-2-SQL-Ausgaben.
- **Terse** (`terse-mcp`) greift das eigentliche BigQuery-Problem (**Layer 2**) an – es dedupliziert repetitive `execute_sql`-Analysezeilen und verschachtelte `get_table_info`-Schema-Arrays verlustfrei in `__terse_table__`, lässt Layer 1 aber unangetastet, solange kein Layer-1-Proxy vorgeschaltet ist.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** faltet `bigquery` zusammen mit lokalen `stdio`-Servern auf `387` Tokens/Runde (`80,3 %` Reduktion) und erzwingt eine harte `>16KB`-Kappung (`16.384 B`). **Ehrliche Kompromisse:** `hardfence` unterstützt heute nur `stdio` (keine Web UI, kein Remote-Streamable-HTTP-/OAuth-Proxy für gehostete `mcp-toolbox`-Instanzen), benötigt Python `>=3.11` und kappt Ausgaben `>16KB` mit Paginierungshinweisen statt verlustfreier struktureller Serialisierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

```bash
# 1. Layer-1-Footprint von BigQuery + Begleit-MCPs offline messen (0 Netzwerkpakete)
uvx hardfence mcp-audit

# 2. Prüfen, ob Layer-2-execute_sql- / get_table_info-Dumps Ihre Sitzungskosten treiben
uvx hardfence autopsy --days 7
```

- **Wenn `mcp-toolbox` lokal über `stdio` läuft:** Bündeln Sie BigQuery in `hardfence mcp-diet` (`1.964 → 387` Tokens/Runde, `80,3 %` Reduktion) für Layer-1-Faltung + `>16KB`-Schutzgrenze und schalten Sie für verlustfreie Tabellenkompression bei `execute_sql` optional **Terse** dazu.
- **Wenn Sie sich mit einem Remote-Streamable-HTTP-Endpunkt von `mcp-toolbox` verbinden:** Nutzen Sie **Atlassian `mcp-compressor`** oder **`mcpproxy-go`**, da `hardfence` aktuell ausschließlich `stdio` unterstützt.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum wird BigQuery MCP bei 1.964 Tokens als `Kompakt` eingestuft, obwohl Data-Warehouse-Rechnungen berüchtigt hoch sind?
Weil `bigquery.yaml` von `googleapis/mcp-toolbox` alle `description`-Strings über `9` Tools auf nur `144` Tokens begrenzt (`1.964` Roh-Tokens gesamt). Der massive Token-Verbrauch in BigQuery entsteht auf **Layer 2 (`tools/call`)**, wenn `get_table_info` verschachtelte `RECORD`/`STRUCT`-Spalten dumpt oder `execute_sql` breite Analysetabellen liefert.

### 2. Was ist die wirksamste SQL-Praxis, um bei BigQuery MCP Tokens zu sparen?
Setzen Sie `dry_run: true` bei `execute_sql` vor explorativen Abfragen, vermeiden Sie `SELECT *` auf breiten `RECORD`-Tabellen und fragen Sie `INFORMATION_SCHEMA.COLUMNS` mit engem `WHERE table_name = ...`-Filter ab, statt unnötig 400-Spalten-`get_table_info`-Bäume zu laden.

### 3. Funktioniert `mcp-diet`, wenn `googleapis/mcp-toolbox` über Remote Streamable HTTP läuft?
Nein – `hardfence mcp-diet` unterstützt aktuell ausschließlich `stdio`-Transport. Läuft Ihre `mcp-toolbox`-Instanz entfernt über Streamable HTTP oder OAuth, setzen Sie **Atlassian `mcp-compressor`** oder **`mcpproxy-go`** ein – oder starten Sie `mcp-toolbox --stdio` lokal hinter `mcp-diet`.

### 4. Sollte ich für BigQuery-Analysen einen Layer-1-Proxy mit `Terse` kombinieren?
Ja, wenn `execute_sql` häufig 20–100+ gleichförmige Ergebniszeilen liefert. Die Kombination von `Terse` (`__terse_table__`) auf Layer 2 mit einem Layer-1-Proxy (`mcp-diet` / `mcp-compressor`) adressiert sowohl das `1.964`-Token-Schema als auch repetitive analytische Zeilenschlüssel.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL-MCP-Token-Benchmark](./postgresql.md)
- [MySQL-MCP-Token-Benchmark](./mysql.md)
- [MongoDB-MCP-Token-Benchmark](./mongodb.md)
