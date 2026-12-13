# MySQL MCP (`benborla/mcp-server-mysql`) Token-Verbrauch-Benchmark & ehrliche Negative-Overhead-Analyse

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [简体中文](../../zh-CN/tools/mysql.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Die meisten MCP-Token-Benchmarks konzentrieren sich auf aufgeblähte Enterprise-Kataloge mit 50 oder 100 Tools. [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) belegt genau die gegenteilige technische Lektion: **Wenn ein Upstream-MCP-Server bereits extrem minimal ist, erhöht das isolierte Verpacken hinter einem Schema-Faltungs-Proxy Ihre Token-Rechnung.**

Direkt aus der Quelldefinition (`index.ts` Zeilen 51–180) gemessen, stellt `benborla/mcp-server-mysql` genau **1 Tool** (`mysql_query`) bereit, das lediglich **`77` Roh-Tokens** pro Runde verbraucht. Da `hardfence mcp-diet` einen festen Mikrokernel von `387` Tokens (`mcp_discover` + `mcp_invoke`) bereitstellt, fügt eine isolierte Faltung von `mysql` **`+310` Tokens pro Runde hinzu (`-402,6 %` Reduktion)**. Ehrliches Engineering bedeutet, solche negativen Rendite-Fälle klar beim Namen zu nennen – und Schema-Faltung für Multi-Server-Bundles oder umfangreichere typisierte Kataloge wie `googleapis/mcp-toolbox` (`mysql.yaml`, 11 Tools) zu reservieren.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `MySQL MCP (benborla/mcp-server-mysql)` | Nur-Lese-SQL-Ausführung mit einem Tool (`index.ts:51-180`) |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Extrahiert aus [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) (`commit b9c714e182422b9f18437242b80cf003adf1c7ea`) |
| **Bereitgestellte Tools** | **1** | `mysql_query` (`sql`-String-Parameter) |
| **Roh-`tools/list`-Footprint** | **77 Tok/Runde** | `22` Beschreibungs-Tokens + `38` `inputSchema`-Tokens (`77` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **77 Tok/Runde** | `0 %` Änderung (bereits minimal) |
| **Isoliert gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **-402,6 % (`+310` Tokens Mehraufwand bei Einzelfaltung!)** |
| **Bloat-Klassifikation** | `Kompakt` | Grenzfall mit negativem Overhead bei Einzelfaltung; Layer-2-SQL-Ergebnisse beachten |

---

## Layer-1-Analyse: Warum Einzelfaltung teurer ist als direkte Exposition

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | `22` Beschr. / `38` `inputSchema` | Einzelne erforderliche `sql`-String-Eigenschaft (Tiefe `3`, `1` Property, `0` Enums) |

Jeder Schema-Faltungs-Proxy trägt feste Mikrokernel-Kosten (`387` Tokens bei `mcp-diet`, vergleichbare Wrapper-Schemas bei `mcp-compressor` oder `mcpproxy-go`). Daraus ergibt sich eine harte mathematische Gewinnschwelle:
- **Alleinbetrieb von `benborla/mcp-server-mysql`:** Rohes `mysql_query` kostet `77` Tokens/Runde; die isolierte Verpackung in `mcp-diet` kostet `387` Tokens/Runde – **ein Nettoverlust von `310` Tokens (`-402,6 %`)**, zuzüglich eines extra `mcp_discover`-Roundtrips vor der ersten Abfrage. **Falten Sie einen 1-Tool-Server mit `77` Tokens niemals allein.**
- **Bündelung von `mysql` in einem Multi-Server-`.mcp.json`-Stack:** Sobald `mysql` neben schwereren Servern läuft – etwa [MongoDB MCP](./mongodb.md) (`34.827` Tokens), [Supabase MCP](./supabase.md) (`10.500` Tokens), [Redis MCP](./redis.md) (`8.328` Tokens) oder einem 5-Server-Workstation-Stack (`193` Tools = `99.331` → `387` Tokens/Runde, `99,6 %` Reduktion) –, ist der `387`-Token-Mikrokernel bereits durch die größeren Nachbarn bezahlt. Das Aufnehmen von `mysql_query` in diesen gemeinsamen BM25-Index kostet dann **`0` marginale Layer-1-Tokens** und spart alle `77` Tokens in Runden ohne MySQL-Bezug.
- **Alternativer typisierter 11-Tool-MySQL-Server:** Demgegenüber liefert `googleapis/mcp-toolbox` mit `mysql.yaml` ganze `11` typisierte Tools (`execute_sql`, `list_tables` usw.), bei denen die Layer-1-Schema-Kosten in den vierstelligen Bereich steigen und eine Faltung im gemischten GCP-/Datenbank-Stack netto spart.

---

## Layer-2-Analyse: Wo auch minimale MySQL-MCP-Server Kontext verbrennen

Weil `benborla/mcp-server-mysql` *jede* Metadaten-Prüfung und Datenabfrage durch ein einziges generisches `mysql_query`-Tool schleust (ohne dedizierte Schema-Parameter für `list_tables`, `describe_table` oder `limit`), entstehen **100 % der realen Token-Verschwendung auf Layer 2 (`tools/call`)**:

1. **Unbegrenzte `SELECT *`-Abfragen:** Ohne Pflichtfeld `limit` im `inputSchema` führen Agenten bei der explorativen Fehlersuche regelmäßig `SELECT * FROM orders` oder `SELECT * FROM users` aus und dumpen Hunderte breiter JSON-Zeilenobjekte in den Verlauf.
2. **Rauschintensive `INFORMATION_SCHEMA.COLUMNS`-Dumps:** Mangels eines kompakten `describe_table`-Tools (wie `get_object_details` in [PostgreSQL MCP](./postgresql.md) oder `get_table_schema` in [SQLite MCP](./sqlite.md)) fragen Modelle oft `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...` ab und erhalten Dutzende Metadatenspalten (`PRIVILEGES`, `CHARACTER_SET_NAME`, `COLLATION_NAME`, `EXTRA`, `GENERATION_EXPRESSION`) für jede Spalte der Datenbank.
3. **Repetitive JSON-Zeilenschlüssel:** 50 MySQL-Zeilen als JSON-Array von Objekten wiederholen jeden Spaltennamen 50-mal im Klartext über jede Folgerunde hinweg.

### Praktische MySQL-Checkliste gegen Token-Bloat
- **`INFORMATION_SCHEMA` explizit projizieren:** Weisen Sie Agenten (über `CLAUDE.md` / Projektregeln) an, bei `INFORMATION_SCHEMA.COLUMNS` nur `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY` statt `SELECT *` abzurufen.
- **`LIMIT` + Spaltenprojektion erzwingen:** Verlangen Sie explizite Spaltenlisten und `LIMIT 20` (oder vorab `COUNT(*)`) bei explorativen `mysql_query`-Aufrufen.
- **Layer-2-Leitplanken auch ohne Layer-1-Faltung aktiv halten:** Läuft `mysql` innerhalb eines Multi-Server-`mcp-diet`-Bundles, verhindert die `>16KB`-Kappung (`16.384 B`) von `hardfence`, dass versehentliche `SELECT *`-Fluten die Sitzung sprengen; bei regelmäßig großen Multi-Zeilen-Antworten unter 50KB ohne Kappung schalten Sie `Terse` (`__terse_table__`) für verlustfreie Spaltendeduplizierung vor.

---

## 6 MCP-Lösungen zur Token-Reduktion für MySQL-Workflows im Vergleich

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % bei großen Katalogen (allein bei 77 Tok nicht nötig) | Integriert (`defer_loading: true`), 0 Zusatzprozesse | `mysql_query` direkt geladen lassen; schwerere Begleitserver verzögern |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % bei großen Katalogen (`--shrinkfit` >20k Zeichen) | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Stark für Multi-Server- oder HTTP-/OAuth-Bundles |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion in Multi-Server-Stacks | Kompilierter Go-Daemon + Web UI | TPA-Quarantäne beim Mischen von MySQL mit Community-MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Isoliert MySQL-Profile von großen fremden Toolsets |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; 40 %–80 %+ auf Zeilen-Arrays | Python (`terse-mcp`) transparenter `stdio`-Proxy | **Höchster Einzel-ROI für `mysql_query`**, komprimiert breite Zeilen-Arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **-402,6 % isoliert** (`77 → 387`); **99,6 %** im 5-Server-Bundle (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | Ehrliches Audit (`mcp-audit`) warnt vor Mikro-Servern + `16KB`-Dump-Cap |

### Ehrliche architektonische Kompromisse
- **Warum `Terse` hier im Einzelbetrieb gewinnt:** Da `benborla/mcp-server-mysql` praktisch keinen Layer-1-Bloat besitzt (`77` Tokens), liefert **Terse** (`terse-mcp`) als einziges Tool der Matrix positive Einsparungen in einer reinen MySQL-Sitzung – indem es wiederholte Spaltenschlüssel über `mysql_query`-Zeilenarrays in `__terse_table__` dedupliziert, ohne eine 387-Token-Layer-1-Fassade vorzuschalten.
- **Anthropic `defer_loading` / Tool Search** funktioniert am besten, wenn `mysql_query` *sofort geladen* bleibt und nur schwerere Nachbarserver verzögert werden, bleibt aber an Claude Code und Anthropics API gebunden.
- **Atlassian `mcp-compressor` & `mcpproxy-go`** unterliegen derselben Ein-Server-Gewinnschwelle wie `mcp-diet`: Bündeln Sie `mysql` nur dann dahinter, wenn weitere große `stdio`- oder Remote-HTTP-/OAuth-Server aktiv sind.
- **MetaMCP** erlaubt einen minimalen `"SQL-Only"`-Workspace in Docker/Node.js, sodass Coding-Agenten keine fremden Server mitschleppen, erzeugt dafür jedoch Docker-/Datenbank-Infrastrukturaufwand.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** liefert mit dem Offline-Check `mcp-audit` die direkte Warnung, sobald ein Server kleiner als `387` Tokens ist. **Ehrliche Kompromisse:** `mcp-diet` unterstützt heute nur `stdio` (keine Web UI und kein Remote-HTTP-/OAuth-Proxy), benötigt Python `>=3.11`, fügt `+310` Tokens hinzu, falls `mysql` isoliert gefaltet wird, und kappt `>16KB`-Ausgaben hart (`16.384 B`) statt verlustfreier Tabellencodierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

Prüfen Sie offline, ob Ihr MySQL-Server allein läuft oder Teil eines Multi-Server-Engpasses ist:

```bash
# 1. Jeden MCP-Server in Ihrer Konfiguration offline prüfen (0 Netzwerkpakete)
uvx hardfence mcp-audit

# 2. Prüfen, ob SELECT *-Layer-2-Antworten Ihre MySQL-Sitzungen aufblähen
uvx hardfence autopsy --days 7
```

- **Wenn `benborla/mcp-server-mysql` Ihr einziger MCP ist (`77` Tokens):** Lassen Sie ihn auf Layer 1 ungefaltet und schalten Sie bei großen repetitiven Zeilen-Arrays optional **Terse** (`terse-mcp`) davor.
- **Wenn `mysql` neben schweren Servern läuft** (z. B. [Redis MCP](./redis.md), [MongoDB MCP](./mongodb.md) oder [BigQuery MCP](./bigquery.md)): Nehmen Sie ihn in ein gemeinsames `hardfence mcp-diet`-Bundle auf, sodass Sie insgesamt `387` Tokens statt `Σ(alle Server) + 77` zahlen und gleichzeitig die `16KB`-Kappung gegen versehentliche `SELECT *`-Fluten erhalten.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum meldet `hardfence mcp-diet` bei `benborla/mcp-server-mysql` `-402,6 %` Token-Reduktion?
Weil `benborla/mcp-server-mysql` genau ein `mysql_query`-Tool mit nur `77` Roh-Tokens exponiert, während der `mcp_discover` + `mcp_invoke`-Mikrokernel von `mcp-diet` fest `387` Tokens belegt. Eine isolierte Faltung eines `77`-Token-Servers addiert daher `310` Tokens (`-402,6 %`). Netto-Einsparungen entstehen erst, wenn sich `mysql` diesen `387`-Token-Mikrokernel mit größeren MCP-Servern teilt.

### 2. Sind alle MySQL-MCP-Server nur rund 77 Tokens groß?
Nein. `benborla/mcp-server-mysql` ist bewusst als minimaler Ein-Tool-Wrapper gebaut. Andere Implementierungen – wie `mysql.yaml` in `googleapis/mcp-toolbox` – definieren `11` typisierte Tools (`execute_sql`, `list_tables` usw.), die eher [PostgreSQL MCP](./postgresql.md) (`1.286` Tokens) oder [BigQuery MCP](./bigquery.md) (`1.964` Tokens) ähneln.

### 3. Welches Tool zur Token-Reduktion hilft bei einem isolierten `benborla/mcp-server-mysql`-Setup tatsächlich?
**Terse** (`inth3shadows/terse`), weil `100 %` des Bloats bei einem 1-Tool-SQL-Server auf Layer 2 (`tools/call`-Zeilenarrays und `INFORMATION_SCHEMA`-Ausgaben) entsteht und nicht auf Layer 1 (`tools/list`).

### 4. Wie verhindere ich, dass ein Agent über `mysql_query` eine ganze MySQL-Tabelle dumpt?
Erzwingen Sie `LIMIT` und explizite Spaltenprojektion in Ihren Agenten-Instruktionen, vermeiden Sie `SELECT *` auf `INFORMATION_SCHEMA.COLUMNS` und nutzen Sie eine `>16KB`-Kappung (`hardfence mcp-diet` in einem Multi-Server-Bundle) oder `mcp-compressor --shrinkfit` als harten Schutzschalter.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL-MCP-Token-Benchmark](./postgresql.md)
- [SQLite-MCP-Token-Benchmark](./sqlite.md)
- [BigQuery-MCP-Token-Benchmark](./bigquery.md)
