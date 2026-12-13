# HubSpot MCP (`@hubspot/mcp-server`) Token-Benchmark: 11.753 Tokens/Runde im Audit & Risiko unpaginierter Lese-Tools

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [简体中文](../../zh-CN/tools/hubspot.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtvergleich](../roundups/50-mcp-token-benchmark.md) | [Daten- & Office-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und GitHub-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wesentlichen Grenzen von `hardfence` vorab: aktuell nur über `stdio` nutzbar (ohne Web UI und ohne Remote-HTTP-/OAuth-Proxy), setzt Python `>=3.11` voraus und kürzt Antworten über `16KB` hart mit Paginierungshinweisen.

Mit dem offiziellen `@hubspot/mcp-server` von HubSpot können KI-Agenten in Claude Code, Cursor, Codex CLI oder Antigravity CRM-Objekte abfragen, Datensätze und Verknüpfungen im Batch anlegen, benutzerdefinierte CRM-Eigenschaften bearbeiten, Aktivitäten protokollieren und Workflows direkt über lokales `stdio` prüfen.

Eine direkte Messung am laufenden Server zeigt **21 Tools mit einem Verbrauch von 11.753 Roh-Tokens pro Runde** (im Durchschnitt **560 Tokens pro Tool**). Dieser Umfang entsteht durch eine Mischung aus Emoji-strukturiertem Prompt-Engineering in den Tool-Beschreibungen, Batch-Assoziations-Schemas mit **Verschachtelungstiefe 13**, duplizierten Eigenschaftstyp-Enums sowie – auf Ebene 2 besonders kritisch – **8 von 12 Lese-Tools, die ohne `limit`- oder `page`-Paginierungsparameter ausgeliefert werden**.

---

## Datenquelle & zentrale Messwerte

| Kennzahl | Wert | Methodische Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-Messung von `tools/list` (`mcp_probe.probe_server`) |
| **Untersuchtes Ziel** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **Bereitgestellte Tools** | **21** | Objekte, Suche, Batch-Operationen, Assoziationen, Eigenschaften, Aktivitäten, Workflows |
| **Roh-Schema-Kosten (Runde 1)** | **11.753 Tokens/Runde** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Durchschnitt pro Tool** | **560 Tokens/Tool** | Getrieben durch `inputSchema` (`58,0 %`) + strukturierte Beschreibungsblöcke |
| **Minimierte Schema-Kosten** | **5.037 Tokens/Runde** | `-57,1 %`, nachdem `minify_tool_schema()` Prompt-Blöcke und `annotations` entfernt |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens/Runde** | **96,7 % Reduktion** (`mcp_discover` + `mcp_invoke` Mikro-Kernel) |
| **Bloat-Klassifikation** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `inputSchema` = `6.816` Tokens; max. Tiefe `13`; `144` Felder; `10` Enums (`57` Werte) |

---

## Ebene-1-Analyse: Strukturierte Emoji-Leitplanken & CRM-Bäume der Tiefe 13

Die Auswertung der Live-Antwort von `tools/list` in `@hubspot/mcp-server` zeigt über alle 21 Tools hinweg drei konkrete Bloat-Muster auf Ebene 1 (zudem tragen alle 21 Tools MCP-`annotations` sowie 18 `default`-Werte):

1. **Emoji-Prompt-Engineering-Blöcke in Beschreibungen (`3.576` Tokens):** Fast jedes Tool bettet mehrteilige Abschnitte wie `🎯 Purpose`, `📋 Prerequisites` und `🛡️ Guardrails` (`Data Modification Warning...`) direkt in seine oberste `description` ein – mit **1.439 Zeichen** bei `hubspot-search-objects`, **1.073 Zeichen** bei `hubspot-create-property` und **1.043 Zeichen** bei `hubspot-create-engagement`.
2. **Batch-Bäume der Tiefe 13 & Such-ASTs der Tiefe 10 (`6.816` Tokens = 58,0 % im `inputSchema`):** `hubspot-batch-create-objects` erreicht **JSON-Tiefe 13** entlang des Pfads `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`. Gleichzeitig erreicht `hubspot-search-objects` (**1.252 Roh-Tokens**) **Tiefe 10** für seinen `filterGroups -> filters -> operator`-AST (inklusive eines **13-wertigen Operator-Enums**: `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN` usw.).
3. **Duplizierte Eigenschafts-Schema-Enums:** `hubspot-create-property` (**1.180 Roh-Tokens**) und `hubspot-update-property` (**918 Roh-Tokens**) duplizieren in beiden Tool-Definitionen identische 6-wertige `type`- und 10-wertige `fieldType`-Enums.

### Die 5 schwersten Tools in `@hubspot/mcp-server`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Haupttreiber im Schema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1.252** | 503 | 1.439-Zeichen-Prosa (`Purpose`/`Guardrails`) + Tiefe-10-`filterGroups` (13-Operator-Enum) |
| 2 | `hubspot-create-property` | **1.180** | 624 | 1.073-Zeichen-Beschreibung + 6-wertiges `type`- & 10-wertiges `fieldType`-Enum |
| 3 | `hubspot-update-property` | **918** | 544 | Dupliziert dieselben `type`- & `fieldType`-DDL-Enums |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | Verschachteltes Batch-Assoziations-Schema + Leitplanken-Prosa |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | **Tiefe-13**-Baum `inputs -> associations -> types -> associationCategory` |

Selbst nachdem die Schemas auf **5.037** Tokens (`-57,1 %` gegenüber `11.753` Roh-Tokens) minimiert wurden, bleibt die Last neben Entwickler- und Workspace-Servern hoch. Das Falten über `hardfence mcp-diet` drückt alle 21 Tools auf **387 Tokens pro Runde (-96,7 %)**.

---

## Ebene-2-Risiken: 8 von 12 Lese-Tools ohne Paginierung (`>50KB` Eigenschafts-Dumps)

Auf **Ebene 2 (`tools/call`)** birgt der HubSpot-MCP-Server ein gravierendes strukturelles Risiko, da **8 seiner 12 Lese-Tools keinerlei `limit`- oder `page`-Parameter** in ihrem `inputSchema` vorsehen:

1. **Unbegrenzte Schema- und Eigenschafts-Dumps (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`):** In einem gewachsenen HubSpot-Portal mit Hunderten benutzerdefinierter Kontakt-, Deal- und Unternehmens-Eigenschaften liefert `hubspot-list-properties` sämtliche Eigenschaftsdefinitionen samt Dropdown-Optionsarrays in einem einzigen Aufruf (**leicht über 50KB**), während `hubspot-get-workflow` vollständige mehrstufige Workflow-Aktionsbäume ausgibt.
2. **Unprojizierte CRM-Objektarrays (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`):** Objekt-Abfragen ohne eine explizite, schmale `properties`-Liste liefern aufgeblähte CRM-Datensätze voller Zeitstempel, `archived`-Flags und verschachtelter `associations`, die in jeder folgenden Gesprächsrunde erneut im Kontext mitgesendet werden.

### Praxisregeln für saubere HubSpot-Sitzungen

- **Einzelabfrage bevorzugen:** Nutzen Sie `hubspot-get-property`, wenn Sie ein bestimmtes Feld prüfen wollen, statt mit `hubspot-list-properties` den gesamten Portal-Katalog abzurufen.
- **Immer `properties` + `limit` + `after` setzen:** Übergeben Sie bei `hubspot-search-objects` und `hubspot-list-objects` nur die 3–5 benötigten Feldnamen, ein kleines `limit` (z. B. `10`–`25`) und blättern Sie über `after`.
- **`16KB`-Antwortobergrenze erzwingen:** Schützen Sie Sitzungen vor versehentlichen Explosionen durch `hubspot-list-properties` oder `hubspot-get-workflow` über die `16KB`-Kürzungsleitplanke von `mcp-diet`.

---

## 6 Lösungen zur MCP-Token-Reduktion im Vergleich

Auf stark ausgelasteten Workstations (bei denen unsere 5-Server-Basis aus **193 Tools = 99.331 Tokens/Runde** auf **387 Tokens/Runde** gefaltet wird, **`-99,6 %`**) oder in CRM- und Marketing-Ops-Stacks setzen sechs reale Werkzeuge an komplementären Stellen an:

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1: Schemas | Nur Anthropic API & Claude Code | ~85 % weniger Start-Tokens | Integriert (`defer_loading: true`), 0 lokale Proxys | Kein lokaler Proxy-Overhead innerhalb von Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas + opt. Limit | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % weniger Start-Schemas | Rust-Kern + Python-/TS-/Rust-CLI | Unterstützt `stdio`, Streamable HTTP, OAuth & `--shrinkfit` (>20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | BM25-Lazy-Retrieval + Quarantäne gegen Tool-Poisoning-Angriffe (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Node.js + Docker + DB + Web GUI | Visuelle Workspace-Trennung (z. B. Growth/CRM vs. Engineering) |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ (59,1 % auf GitHub-API-JSON) | Python `terse-mcp` als transparenter Proxy | Verlustfreie `__terse_table__`-Kompression für CRM-Datensatz- & Eigenschaftsarrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **96,7 %** auf HubSpot (`11.753` → **387** Tokens/Runde) | Reine Python-3.11+-Stdlib, 0 externe Deps | `<0,2 ms` BM25-Faltung, `16KB`-Schutz gegen `>50KB`-Dumps, Offline-Forensik |

### Lösungsdetails & ehrliche Kompromisse

1. **Anthropic Tool Search (`defer_loading`):** Lädt Eigenschafts-DDL- und Workflow-Tools in Claude Code erst bei Bedarf (~85 % Reduktion zum Start). *Kompromiss:* An die Anthropic API bzw. Claude Code gebunden; gilt nicht für Cursor oder Codex CLI und deckelt keine 50KB-Antworten von `hubspot-list-properties`.
2. **Atlassian Labs `mcp-compressor`:** Entfernt HubSpots Emoji-Leitplanken und Enums hinter `get_tool_schema` + `invoke_tool`, und das optionale `--shrinkfit` (>20.000 Zeichen) fängt ausufernde `hubspot-list-properties`-Dumps ab. *Kompromiss:* Benötigt native kompilierte Pakete und bietet keine Offline-Abrechnungsforensik für ganze Sitzungen.
3. **`mcpproxy-go`:** Stark für Teams, die HubSpot zusammen mit Community-MCPs betreiben und **TPA-Quarantäne** sowie einen lokalen Go-Daemon wünschen. *Kompromiss:* Zusätzlicher Daemon-Betrieb für Einzelnutzer und keine verlustfreie Ebene-2-JSON-Kompression.
4. **MetaMCP:** Trennt `"HubSpot RevOps"` über Web-GUI-Namespaces sauber von `"Code"`. *Kompromiss:* Benötigt Docker/Node.js samt Datenbank und lädt im aktiven CRM-Workspace weiterhin alle `11.753` HubSpot-Tokens zu Beginn vollständig.
5. **Terse:** Komprimiert HubSpots wiederkehrende Eigenschaftsarrays und `hubspot-search-objects`-Trefferlisten verlustfrei per `__terse_table__`. *Kompromiss:* Reduziert die `11.753` Schema-Tokens in Runde 1 nicht, sofern es nicht hinter einem Ebene-1-Falter geschaltet wird.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet alle 21 HubSpot-Tools von **11.753 → 387 Tokens pro Runde (-96,7 %)**, fängt unpaginierte `>50KB`-Ausgaben von `hubspot-list-properties` oder `hubspot-get-workflow` bei `16KB` (`16.384` B) ab und deckt historischen Replay-Bloat über `token-autopsy` auf. *Ehrliche Grenzen:* Derzeit nur über `stdio` nutzbar (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy), setzt **Python 3.11+** voraus und kürzt Antworten über `16KB` hart statt verlustfreier Kodierung à la Terse.

---

## 60-Sekunden-Selbst-Audit & HubSpot-Playbook

```bash
# 1. Schema-Kosten von HubSpot + parallel geladenen MCPs offline messen
uvx hardfence mcp-audit

# 2. Letzte 7 Tage auf Property-List-Dumps oder Prompt-Cache-Abbrüche prüfen
uvx hardfence autopsy --days 7
```

- **Die 11.753-Token-Steuer in Runde 1 beseitigen:** Schalten Sie `@hubspot/mcp-server` hinter **`hardfence mcp-diet`** (oder **`mcp-compressor`** / **`defer_loading`**), damit Eigenschafts-DDL und Batch-Assoziations-Schemas nur bei Bedarf geladen werden.
- **Unpaginierte Ebene-2-Explosionen stoppen:** Bevorzugen Sie `hubspot-get-property` statt `hubspot-list-properties`, erzwingen Sie bei Such- und Listenaufrufen eine `properties`-Projektion plus `limit` und stapeln Sie **Terse** unter `mcp-diet`, wenn Sie große CRM-Exporte auswerten.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `@hubspot/mcp-server` bei nur 21 Tools ganze 11.753 Tokens?
Zwei Faktoren verstärken sich gegenseitig: Strukturiertes Emoji-Prompt-Engineering (`🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`) erzeugt `3.576` Tokens Fließtext, während `inputSchema` (`6.816` Tokens = 58,0 %) Batch-Assoziationsobjekte der Tiefe 13, Such-`filterGroups` der Tiefe 10 sowie duplizierte `type`/`fieldType`-Enums zwischen `hubspot-create-property` und `hubspot-update-property` einbettet.

### 2. Warum neigen die Lese-Tools von HubSpot auf Ebene 2 so stark zum Überlaufen?
Weil **8 von 12 Lese-Tools** (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow` usw.) keinen `limit`- oder `page`-Parameter in ihrem Schema bereitstellen. In gewachsenen Portalen gibt ein einziger Aufruf von `hubspot-list-properties` über 50KB benutzerdefiniertes JSON in einer Runde aus.

### 3. Unterstützt `hubspot-search-objects` Filterung und Paginierung?
Ja – `hubspot-search-objects` unterstützt `filterGroups`, `properties`, `limit` und `after`. Übergeben Sie stets ein schlankes `properties`-Array und ein kleines `limit`, damit die zurückgegebenen CRM-Objekte kompakt bleiben.

### 4. Sollte ich für HubSpot eher `Terse` oder `hardfence mcp-diet` einsetzen?
Beginnen Sie mit `hardfence mcp-diet` (oder `mcp-compressor` / `defer_loading`), um die Schemas in Runde 1 um **96,7 %** (`11.753 → 387` Tokens) zu senken und ausufernde unpaginierte Lesezugriffe bei `16KB` abzuriegeln. Ergänzen Sie `Terse` darunter, falls Ihr Workflow regelmäßig mehrteilige CRM-Suchlisten zwischen `16KB` und `50KB` mit hoher Schlüsselwiederholung abruft.

---

## Verwandte Benchmarks

- [Benchmark-Startseite](../index.md)
- [50-MCP-Tools-Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte CRM- & Ops-Benchmarks: [Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
