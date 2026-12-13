# Salesforce MCP (`@tsmztech/mcp-server-salesforce`) Token-Benchmark: 7.351 Tokens pro Runde & Enterprise-SObject-Risiken

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [简体中文](../../zh-CN/tools/salesforce.md) | [Deutscher Benchmark-Index](../index.md) | [50-Tool-Gesamttabelle](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Werte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Die Anbindung eines KI-Agenten an Salesforce über `@tsmztech/mcp-server-salesforce` ermöglicht es RevOps-Teams und Apex-Entwicklern, benutzerdefinierte Objekte zu prüfen, SOQL-/SOSL-Abfragen auszuführen, Felder und Berechtigungen zu verwalten, Apex-Trigger bereitzustellen und Debug-Logs direkt aus Claude Code, Cursor, Codex CLI oder Antigravity zu verfolgen.

Mit **15 Tools und 7.351 rohen Tokens pro Runde** (durchschnittlich **490 Tokens pro Tool**) liegt Salesforce MCP beim Layer-1-Schema-Gewicht im Mittelfeld. Allerdings kombiniert sein Schema Inline-JSON-/SOQL-Tutorials mit dichten Admin-DDL-Enums – und in produktiven Enterprise-Salesforce-Orgs können die **Layer-2-Nutzlasten (`tools/call`)** aus `describe`-Dumps mit 300–800+ Feldern, unbegrenzten SOSL-Suchen und rohen Apex-Debug-Logs ein Kontextfenster fast augenblicklich erschöpfen.

---

## Datenquelle & Basismetriken

| Metrik | Wert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-`tools/list`-Messung (`mcp_probe.probe_server`) |
| **Upstream-Ziel** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **Exponierte Tools** | **15** | SObject-Metadaten, SOQL/SOSL, DML, Apex-Klassen/-Trigger, Debug-Logs |
| **Rohe Schema-Kosten (Runde 1)** | **7.351 Tokens pro Runde** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Durchschnitt Tokens pro Tool** | **490 Tokens pro Tool** | Nahezu gleichmäßig auf Top-Beschreibungen (`48,9 %`) und `inputSchema` verteilt |
| **Minimierte Schema-Kosten** | **3.685 Tokens pro Runde** | `-49,9 %` nach Kürzen von Inline-JSON-Beispielen und Docstrings |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens pro Runde** | **94,7 % Reduktion** (`mcp_discover` + `mcp_invoke`-Mikrokernel) |
| **Bloat-Klassifikation** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Top-Beschreibungen = `3.593` Tokens; `15` Enums (`72` Werte); max. Tiefe `7` |

---

## Layer-1-Anatomie: Inline-SOQL-/SOSL-Handbücher & 17-Werte-DDL-Feld-Enums

Die Messung von `@tsmztech/mcp-server-salesforce` legt eine zweigeteilte Layer-1-Steuer über die 15 Tools hinweg offen (insgesamt 91 Properties, `annotations` bei 7 von 15 Tools):

1. **Inline-JSON-Beispiele & SOQL-/SOSL-Tutorials (`3.593` Tokens = 48,9 % des Gesamtwerts):** Fünf Tools betten mehrabsätzige Nutzungshandbücher und JSON-Nutzlastbeispiele direkt in ihre Top-Level-`description` ein: `salesforce_aggregate_query` (1.989 Zeichen), `salesforce_manage_debug_logs` (1.471 Zeichen samt JSON-Beispielen), `salesforce_execute_anonymous` (1.263 Zeichen), `salesforce_query_records` (1.121 Zeichen) und `salesforce_search_all` (1.076 Zeichen mit SOSL-JSON-Beispielen).
2. **Admin-DDL-Enums & Tiefe-7-SOSL-Bäume (`3.199` Tokens in `inputSchema`):** `salesforce_manage_field` (**799 rohe / 673 minimierte Tokens**) bündelt 20 Properties inklusive eines **17-Werte-Salesforce-Feld-`type`-Enums** (`Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail` usw.) sowie eines `deleteConstraint`-Enums – weshalb Minimierung es kaum schrumpft (`-15,8 %`). Gleichzeitig erreicht `salesforce_search_all` **JSON-Tiefe 7** (`objects.items.properties.fields.items.type`) mit einem 7-Werte-Enum `withClauses.type`.

### Die 5 schwersten Tools in `@tsmztech/mcp-server-salesforce`

| Rang | Tool-Name | Rohe Tokens | Minimierte Tokens | Primärer Schema-Treiber |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | 1.989-Zeichen-SOQL-`GROUP BY`-/Aggregat-Tutorial & Inline-Beispiele |
| 2 | `salesforce_search_all` | **836** | 406 | 1.076-Zeichen-SOSL-JSON-Beispiel + Tiefe-7-Schema `objects`/`withClauses` |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 Properties + **17-Werte**-Salesforce-DDL-Feld-`type`-Enum + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | 1.471-Zeichen-Beschreibung mit JSON-Beispielen für User-/Level-/Log-Abruf |
| 5 | `salesforce_query_records` | **536** | 214 | 1.121-Zeichen-SOQL-Abfrageleitfaden und `fields`-/`whereClause`-/`orderBy`-Regeln |

Schema-Minimierung kürzt `7.351 → 3.685` Tokens (`-49,9 %`) durch Entfernen der Inline-Tutorials, während verzögerte Faltung via `hardfence mcp-diet` den gesamten 15-Tool-Katalog auf **387 Tokens pro Runde (`-94,7 %`)** senkt.

---

## Layer-2-Risiken: 800-Feld-SObjects, unbegrenztes SOSL & Megabyte-Apex-Logs

In produktiven CRM-Orgs übertrifft die **Layer-2-Ausgabe (`tools/call`)** von Salesforce MCP die 7.351 Schema-Tokens mühelos:

1. **Enterprise-`describe`-Explosionen (`salesforce_describe_object`, `salesforce_search_objects`):** Gewachsene `Account`-, `Opportunity`- oder `Contact`-SObjects besitzen im Alltag **300–800+ benutzerdefinierte Felder**. Ein Aufruf von `salesforce_describe_object` liefert das komplette Feld-Metadaten-Wörterbuch – inklusive aller Picklist-Werte-Arrays, Formel-Flags und Beziehungsnamen – in einer einzigen dutzende Kilobyte großen JSON-Antwort.
2. **Fehlendes `limit` bei `salesforce_search_all` & riesige Apex-Debug-Logs (`salesforce_manage_debug_logs`):** Die Prüfung des gemessenen Schemas bestätigt, dass **`salesforce_search_all` keinen Top-Level-Parameter `limit` besitzt**, und ein Aufruf von `salesforce_manage_debug_logs` mit `includeBody=true` lädt mehr-megabyte-große rohe Apex-Ausführungstraces direkt in den Modellkontext.
3. **Unprojizierte SOQL-Datensatz-Arrays (`salesforce_query_records`):** Das Abfragen breiter `fields`-Arrays über Hunderte CRM-Datensätze fügt repetitive verschachtelte JSON-Attribute hinzu, die in jeder Folgerunde erneut mitgesendet werden.

### Praxisregeln für saubere Salesforce-Nutzung

- **Aggregieren vor dem Auflisten:** Führen Sie zuerst `salesforce_aggregate_query` (`COUNT()`, `SUM()`, gruppierte Summen) aus und nutzen Sie danach `salesforce_query_records` mit strikter `fields`-Projektion und kleinem `limit`.
- **`includeBody=false` zu Beginn beibehalten:** Listen Sie Debug-Log-IDs zunächst über `salesforce_manage_debug_logs` mit `includeBody=false` auf und laden Sie danach nur die exakt benötigte `logId` hinter einer `16KB`-Kürzungsschranke.
- **`salesforce_describe_object` absichern:** Rechnen Sie bei `Account`/`Opportunity` mit gigantischen Ausgaben und setzen Sie auf eine `16KB`-Antwortbegrenzung (oder **Terse** für wiederkehrende SOQL-Datensatzlisten).

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

Auf einem Multi-Server-Engineering-Stack (in dem 5 residente Server mit insgesamt **193 Tools = 99.331 Tokens pro Runde** auf **387 Tokens pro Runde**, **-99,6 %**, gefaltet werden) oder einem dedizierten CRM- + Dev-Stack bieten sechs reale Lösungen klare Abwägungen:

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / dokumentierte Ersparnis | Laufzeit & Einrichtung | Herausragende Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Nur Anthropic API & Claude Code | ~85 % geringerer Vorab-Schema-Bedarf | Integriert (`defer_loading: true`), 0 Zusatzproxys | Natives Lazy Loading ohne Proxy in Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + optionales Limit | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % weniger Vorab-Schemas | Rust-Kern + Python- / TS- / Rust-CLI | Unterstützt `stdio`, Streamable HTTP, OAuth und `--shrinkfit` (>20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion via BM25 | Kompilierter Go-Daemon + Web UI | BM25-Suche + Tool-Poisoning-Quarantäne (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Zuschnitt | Node.js + Docker + DB + Web GUI | Visuelle Trennung zwischen CRM-Admin- und Coding-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ (59,1 % auf GitHub-API-JSON) | Transparenter Python-`terse-mcp`-Proxy | Verlustfreie `__terse_table__`-Deduplizierung für SOQL-Arrays & Feldlisten |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **94,7 %** bei Salesforce (`7.351 → 387` Tokens pro Runde) | Reines Python 3.11+ Stdlib, 0 externe Abhängigkeiten | `<0.2ms` BM25-Faltung, `16KB`-Apex-Log-/Describe-Limit, Offline-Forensik |

### Lösungsanalyse & ehrliche Kompromisse

1. **Anthropic Tool Search (`defer_loading`):** Lädt schwere DDL-/Apex-Tools (`salesforce_manage_field`, `salesforce_write_apex`) in Claude Code erst bei Bedarf (~85 % Vorab-Ersparnis). *Kompromiss:* Strikt an Claude / Anthropic API gebunden und belässt 800-Feld-`describe`-Dumps unkomprimiert.
2. **Atlassian Labs `mcp-compressor`:** Entfernt Salesforces Inline-SOQL-/SOSL-Tutorials sauber und bietet `--shrinkfit` (>20.000 Zeichen) als wiederherstellbare Kürzung, sobald `salesforce_describe_object` überläuft. *Kompromiss:* Basiert auf kompilierten nativen Binaries und besitzt keine Offline-Sitzungskosten-Forensik.
3. **`mcpproxy-go`:** Starke Wahl für Enterprise-RevOps-Teams, die Salesforce mit Community-MCPs mischen, dank **TPA-Quarantäne** und SARIF-Sicherheitsprüfungen. *Kompromiss:* Daemon-Verwaltungsaufwand und keine verlustfreie Layer-2-JSON-Kompression für SOQL-Abfragezeilen.
4. **MetaMCP:** Trennt „Salesforce Ops“ von „Frontend/Backend Dev“ über Web-GUI-Namespaces, sodass bei fremden Code-Aufgaben keine 7.351 CRM-Tokens mitgeschleppt werden. *Kompromiss:* Erfordert Docker/Node.js + Datenbank und faltet Schemas innerhalb eines aktiven Workspace **nicht**.
5. **Terse:** Greift Salesforces **Layer-2**-Wiederholungen direkt an – es komprimiert Hunderte identische Feldobjekte in `salesforce_describe_object` oder Datensatzobjekte in `salesforce_query_records` via `__terse_table__`, ohne ein einziges Feld zu verlieren. *Kompromiss:* Senkt die 7.351-Token-Turn-1-Schema-Steuer allein nicht.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet Salesforces 15 Tools von **7.351 → 387 Tokens pro Runde (-94,7 %)**, stoppt mehr-megabyte-große `includeBody=true`-Apex-Debug-Logs oder 800-Feld-`describe`-Dumps bei `16KB` (`16.384` Bytes) und identifiziert historische Cache-Zusammenbrüche über `token-autopsy`. *Ehrliche Kompromisse:* Derzeit nur `stdio` (keine Web UI und kein entfernter Streamable-HTTP- oder OAuth-Proxy), erfordert **Python 3.11+** und erzwingt eine harte `>16KB`-Kürzungsobergrenze statt verlustfreier Kodierung wie Terse.

---

## 60-Sekunden-Selbst-Audit & Salesforce-Playbook

```bash
# 1. Salesforce + parallel montierte MCP-Schema-Kosten offline messen (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Letzte 7 Tage auf SObject-describe- oder Apex-Debug-Log-Antwortlawinen prüfen
uvx hardfence autopsy --days 7
```

- **Admin-DDL-Schemas aus Runde 1 fernhalten:** Kapseln Sie `@tsmztech/mcp-server-salesforce` hinter **`hardfence mcp-diet`** (oder **`mcp-compressor`** / **`defer_loading`**), sodass `salesforce_manage_field` (`799` Tokens) und `salesforce_aggregate_query` (`899` Tokens) nur bei echtem Bedarf geladen werden.
- **Enterprise-Orgs bändigen:** Kombinieren Sie die `16KB`-Grenze von `mcp-diet` stets mit `salesforce_aggregate_query` vorab, `includeBody=false` bei Debug-Logs sowie **Terse**, falls Sie umfangreiche mehrzeilige SOQL-Exporte fahren.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum erreicht `@tsmztech/mcp-server-salesforce` bei nur 15 Tools im Schnitt 490 Tokens pro Tool?
Fast die Hälfte (`3.593` von `7.351` Tokens = `48,9 %`) besteht aus Inline-SOQL-/SOSL-Tutorials und JSON-Nutzungsbeispielen innerhalb der Tool-Beschreibungen (allein `salesforce_aggregate_query` umfasst 1.989 Zeichen), während `inputSchema` (`3.199` Tokens) Tiefe-7-Suchbäume und ein 17-Werte-Salesforce-Feld-`type`-Enum in `salesforce_manage_field` mitführt.

### 2. Warum ist `salesforce_describe_object` in echten Salesforce-Orgs so riskant?
Produktive `Account`-, `Opportunity`- und `Contact`-Objekte sammeln oft 300–800+ benutzerdefinierte Felder und lange Picklist-Arrays an. Ein einziger unbegrenzter Aufruf von `salesforce_describe_object` gibt dutzende Kilobyte JSON-Metadaten zurück, die in jeder Folgerunde erneut übertragen werden.

### 3. Unterstützt `salesforce_search_all` Paginierung oder `limit`?
Nein – die Prüfung des `inputSchema` zeigt, dass `salesforce_search_all` keinen Top-Level-Parameter `limit` besitzt. Nutzen Sie `salesforce_query_records` (das `limit` und explizite `fields`-Projektion unterstützt), wann immer Sie begrenzte Ergebnisse brauchen, und lassen Sie eine `16KB`-Kürzungsschranke aktiv.

### 4. Sollte ich `Terse` mit `hardfence mcp-diet` für Salesforce kombinieren?
Ja, sofern Ihr Workflow wiederholt große SOQL-Abfrage-Arrays (`salesforce_query_records`) oder benutzerdefinierte Feldmetadaten im Bereich `16KB`–`50KB` prüft. `mcp-diet` senkt Turn-1-Schemas um `94,7 %` (`7.351 → 387` Tokens), während `Terse` wiederkehrende CRM-Schlüssel in Layer-2-Ausgaben verlustfrei dedupliziert.

---

## Verwandte Benchmarks

- [Benchmark-Startseite](../index.md)
- [50 MCP-Tools Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Übersicht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte CRM- & Ops-Benchmarks: [HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
