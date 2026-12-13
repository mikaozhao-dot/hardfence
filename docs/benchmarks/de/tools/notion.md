# Notion MCP Token-Benchmark: 23.921 Tokens, OpenAPI-`inputSchema`-Dichte & Grenzen der Minimierung

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [简体中文](../../zh-CN/tools/notion.md) | [Deutscher Benchmark-Index](../index.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Werte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Die Einbindung von `@notionhq/notion-mcp-server` in Claude Code, Cursor, Codex CLI oder Antigravity wirkt auf den ersten Blick trügerisch schlank – der Server registriert lediglich **24 Tools**. Eine lokale `stdio`-Messung zeigt jedoch **23.921 Tokens pro Runde** in Runde 1, was durchschnittlich **997 Tokens pro Tool** entspricht. Noch wichtiger: Weil **93,8 %** dieses Gewichts in OpenAPI-generierten `inputSchema`-Strukturen statt in langen Beschreibungen stecken, kratzt eine reine Schema-Minimierung kaum an der Oberfläche (**-7,9 %**), sodass erst verzögerte Tool-Faltung (**-98,4 %**) echte Abhilfe schafft.

---

## Datenquelle & Basismetriken

| Metrik | Gemessener Wert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | `mcp_probe.probe_server`: `NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **Exponierte Tools** | **24** | Aus OpenAPI abgeleitete `API-*`-Endpunkte (`API-post-search`, `API-patch-page`, `API-query-data-source` usw.) |
| **Roher Schema-Umfang (Layer 1)** | **23.921 Tokens pro Runde** | Durchschnittlich **997 Tokens pro Tool** (höchste Pro-Tool-Dichte unter den lokalen Wissensdatenbank-Messungen) |
| **Minimierter Schema-Umfang** | **22.030 Tokens pro Runde** | Minimierung spart nur **-7,9 %** (`1.891` Tokens) |
| **Gefalteter Umfang (`mcp-diet`)** | **387 Tokens pro Runde** | **98,4 %** Layer-1-Reduktion (spart `23.534` Tokens pro Runde) |
| **Primäres Bloat-Tag** | `Deep schemas` | `22.445` der `23.921` Tokens liegen im `inputSchema` |

---

## Layer-1-Schema-Diagnose: Warum OpenAPI-Generierung die Minimierung aushebelt

Im Gegensatz zu textlastigen MCP-Servern wie [Obsidian MCP](../tools/obsidian.md) (bei denen 30,7 % der Tokens aus Anweisungstexten bestehen) weist `@notionhq/notion-mcp-server` **winzige oberste `description`-Felder (`521` Tokens über alle 24 Tools)** und moderate `annotations` (`375` Tokens) auf. Stattdessen sind **22.445 Tokens (93,8 %)** in tief verschachtelten `inputSchema`-Graphen eingeschlossen, die direkt aus Notions REST-OpenAPI-Spezifikation erzeugt werden:

- **Tiefe Union- und Eigenschaftsbäume:** Schemas erreichen **Verschachtelungstiefe 10** und enthalten **100 Enum-Definitionen (129 Werte)** für Notion-Blocktypen, Rich-Text-Formatierungen, Farbpaletten, verschachtelte Datenbankfilter (`and`/`or`) sowie Markdown-Patch-Unions.
- **Minimierung stößt an eine harte Grenze:** Das Entfernen von Docstrings und Leerzeichen senkt den Katalog lediglich von `23.921` auf **`22.030` Tokens (-7,9 %)**. Selbst minimiert belegen Notions 24 Tools in jeder neuen Runde oder Subagent-Instanz über 11 % eines 200k-Kontextfensters – während das Falten hinter `mcp_discover` + `mcp_invoke` den Turn-1-Overhead auf **387 Tokens pro Runde (-98,4 %)** drückt.

### Die 5 schwersten Tools in `@notionhq/notion-mcp-server`

| Tool-Name | Rohe Tokens | Minimierte Tokens | Warum es auch nach Minimierung schwer bleibt |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1.794** | 1.330 | Union-Schema mit Tiefe 5 und 20 Feldern für Markdown-Suchen/-Ersetzen & Seiten-Updates |
| `API-post-search` | **1.459** | 1.047 | Workspace-Suchfilter, Sortierobjekt-Unions und Paginierungs-Cursor |
| `API-patch-page` | **1.215** | 1.075 | Verschachtelte Seiteneigenschaften, Icon-/Cover-Unions und Archivierungs-Flags |
| `API-post-page` | **1.114** | 994 | Elternobjekt-Unions (`page_id` / `database_id` / `data_source_id`), Properties und Kindblock-Arrays |
| `API-query-data-source` | **1.051** | 1.029 | Zusammengesetzter Datenbank-Filter-AST (`and`/`or`/Typ-Prädikate) und Mehrspalten-Sortierung |

Besonders auffällig ist `API-query-data-source`: Minimierung entfernt lediglich **22 Tokens** (`1.051 → 1.029`), weil fast jedes Byte aus strukturellem JSON-Schema besteht.

---

## Layer-2-Risiken: Antwort-Bloat zur Laufzeit (`tools/call`)

Notions REST-Antworten sind in mehrstufigen Sitzungen bekanntermaßen extrem geschwätzig und verschärfen die Layer-1-Kosten zusätzlich:

1. **Block-Baum-JSON-Aufblähung (`API-get-block-children`, `API-retrieve-a-block`):** Jeder einzelne Absatz, jede Überschrift, jeder Listenpunkt und jedes Callout liefert verschachtelte `rich_text[]`-Arrays, `annotations`-Objekte, `parent`-Zeiger sowie `created_by`-/`last_edited_by`-UUIDs. Eine mittelgroße Spezifikationsseite mit 1.500 Wörtern wächst schnell auf `20KB–45KB` rohes Notion-Block-JSON an.
2. **Breite Datenbank-Zeilenabzüge (`API-query-data-source`):** Der Abruf von 100 Datenbankzeilen ohne Eigenschaftsfilter gibt für jede einzelne Zeile vollständige Mehrspalten-Property-Dictionaries (Select-Optionen, Relations-ID-Arrays, Datumsobjekte und Benutzerobjekte) aus.

**Praktische Layer-2-Gegenmaßnahmen:**
- Bevorzugen Sie `API-retrieve-page-markdown` gegenüber `API-get-block-children`, sobald Sie lediglich lesbaren Seitentext und keine Block-UUIDs benötigen.
- Übergeben Sie bei `API-query-data-source` / `API-retrieve-a-page` stets enge `page_size`-Grenzen und `filter_properties`.
- Lassen Sie das `>16KB`-Kürzungslimit von `mcp-diet` aktiviert (oder schalten Sie **Terse** davor, wenn Sie wiederholt strukturierte Datenbankabfragen verlustfrei benötigen).

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / dokumentierte Ersparnis | Laufzeit & Einrichtung | Herausragende Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Anthropic API & Claude Code | ~85 % geringerer Vorab-Schema-Bedarf | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Kein lokaler Proxy; native Prompt-Cache-Integration |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70–97 % weniger Vorab-Schemas | Rust-Kern; Python- / TS- / Rust-Pakete + CLI | Konfigurierbare Kompression + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion via BM25 | Kompilierter Go-Proxy-Daemon + Web UI | Tool-Poisoning-Quarantäne (TPA) & Freigabe-Gates |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Zuschnitt | Docker- / Node.js-Gateway + Datenbank + Web GUI | Visuelle Workspace-Trennung über Projekte hinweg |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40–80 %+ bei redundanten JSON-Ausgaben | Transparenter Python-`terse-mcp`-`stdio`-Proxy | Verlustfreie `__terse_table__`-Kompression für Notion-Zeilen/Blöcke |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **98,4 %** bei Notion (`23.921 → 387` Tokens pro Runde) | Reines Python 3.11+ Stdlib, 0 externe Abhängigkeiten | Abhängigkeitsfreie `<0.2ms` BM25-Faltung + `token-autopsy`-Forensik |

### Abwägung beim Einsatz mit Notion MCP

- **Anthropic Tool Search (`defer_loading`):** Hervorragend für reine Claude-Pipelines; es beseitigt den Großteil der `23.921`-Token-Kaltstartsteuer ohne lokale Wrapper – hilft jedoch nicht in Cursor oder Codex CLI und verkleinert keine `API-get-block-children`-Nutzlasten.
- **Atlassian `mcp-compressor`:** Solider Client-übergreifender Proxy; wählen Sie maximale Faltung statt reiner Beschreibungsminimierung, da Notions Beschreibungen ohnehin nur `521` Tokens umfassen. Praktisch, wenn zusätzlich entfernte HTTP-/OAuth-Server angebunden werden.
- **`mcpproxy-go`:** Starke Wahl, wenn Notion neben Community-MCPs läuft und Sie BM25-Lazy-Loading plus TPA-Sicherheitsquarantäne in einem einzigen Go-Daemon wünschen.
- **MetaMCP:** Ermöglicht das Auslagern von Notion in einen Workspace „Docs & PM“, sodass Coding-Sitzungen schlank bleiben; innerhalb dieses Workspace werden ohne zusätzliche Faltung jedoch weiterhin alle `23.921` Tokens geladen.
- **Terse:** Da Notion-Block- und Datenbankantworten identische Schlüssel (`rich_text`, `annotations`, `plain_text`, `type`) dutzendfach pro Aufruf wiederholen, glänzt **Terse** als Layer-2-Partner – nutzen Sie es jedoch niemals allein, da alle `23.921` Layer-1-Schema-Tokens unangetastet bleiben.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet alle 24 `API-*`-Tools ohne externe Abhängigkeiten auf **387 Tokens pro Runde (-98,4 %)**. **Ehrliche Kompromisse:** derzeit nur `stdio` (keine Web UI, kein entfernter HTTP-/OAuth-Proxy), erfordert **Python 3.11+** und setzt auf eine harte `>16KB`-Antwortgrenze (`16.384` Bytes) mit Paginierungshinweisen statt auf verlustfreie Strukturserialisierung wie Terse.

---

## 60-Sekunden-CLI-Selbst-Audit & Playbook

Überprüfen Sie die realen Notion-Token-Kosten direkt in Ihrer lokalen Konfiguration (nur lesend, null Netzwerkaufrufe):

```bash
uvx hardfence mcp-audit
```

Analysieren Sie historische Sitzungsprotokolle, um zu erkennen, ob Turn-1-Schema-Schreibvorgänge oder Antworten von `API-get-block-children` bzw. `API-query-data-source` Ihre Rechnung dominieren:

```bash
uvx hardfence autopsy --days 7
```

1. **Sofortige Layer-1-Korrektur:** Kapseln Sie `@notionhq/notion-mcp-server` hinter `mcp-diet` (`387` Tokens pro Runde), `mcp-compressor`, `mcpproxy-go` oder Claude `defer_loading`.
2. **Layer-2-Hygiene:** Nutzen Sie standardmäßig `API-retrieve-page-markdown` zum Lesen, übergeben Sie `page_size` + `filter_properties` bei Datenbankabfragen und kombinieren Sie **Terse**, wenn Sie große Zeilensätze verlustfrei abrufen.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kostet Notion MCP bei nur 24 Tools ganze 23.921 Tokens?
`@notionhq/notion-mcp-server` generiert `API-*`-Schemas direkt aus Notions OpenAPI-Spezifikation und bettet 10-fach verschachtelte Eigenschaftsfilter, Rich-Text-Objekte sowie **100 Enum-Blöcke** in `inputSchema` ein – dadurch steigt das Durchschnittsgewicht auf **997 Tokens pro Tool**.

### 2. Warum hat Schema-Komprimierung/Minimierung Notion MCP kaum reduziert?
Weil **93,8 % (`22.445` Tokens)** des Notion-Fußabdrucks strukturelle `inputSchema`-Felder und verschachtelte Unions sind, nicht lange Prosatexte (`521` Tokens gesamt). Das Minimieren von Leerzeichen und Beschreibungen kürzt lediglich **-7,9 %** (`23.921 → 22.030`), während verzögerte Tool-Faltung **98,4 %** einspart und auf **387 Tokens pro Runde** reduziert.

### 3. Sollte ich `API-retrieve-page-markdown` statt `API-get-block-children` verwenden?
Ja, sobald es um das Lesen von Seiteninhalten geht. `API-get-block-children` liefert für jeden Block ausführliches JSON (UUIDs, `rich_text[]`, `annotations`, Benutzerreferenzen), das die Layer-2-Konversation aufbläht, während Markdown-Abrufe kompakt bleiben, sofern Sie nicht gezielt Block-IDs zum Bearbeiten einzelner Blöcke brauchen.

### 4. Kann ich `hardfence mcp-diet` mit `Terse` für Notion MCP kombinieren?
Ja. Die Layer-1-Faltung (`mcp-diet` / `mcp-compressor` / `defer_loading`) entfernt die Vorab-Schema-Steuer von `23.921` Tokens, während `Terse` repetitive Layer-2-Nutzlasten von `API-query-data-source` und Blocklisten verdichtet, bevor das `16KB`-Limit greift.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Gesamttabelle:** [50 MCP-Tools im Real-World-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Übersicht:** [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Verwandte Wissens- & SaaS-Benchmarks:** [Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **Verzeichnis:** [Benchmark-Index](../index.md)
