# n8n MCP Token-Benchmark (`czlonkowski/n8n-mcp`): Workflow-Graph-Schemas, 46 Enums & 97,1 % Reduktion aus 13.530 Tokens

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [简体中文](../../zh-CN/tools/n8n.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtvergleich](../roundups/50-mcp-token-benchmark.md) | [Daten- & Office-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier Kompression.

Die Automatisierung von Workflow-Erstellung, Node-Erkennung, Vorlagensuche und Ausführungs-Debugging über `czlonkowski/n8n-mcp` macht einen KI-Programmierassistenten zu einem leistungsfähigen n8n-Orchestrator – doch das Modellieren gerichteter Node-Graphen in JSON Schema verursacht eine hohe strukturelle Steuer. In einer **Öffentlichen Repository-Schema-Extraktion** von `n8n-mcp@2.106.0` verbrauchen **29 Tools** insgesamt **13.530 Tokens pro Runde** (im Schnitt **467** Tokens pro Tool), noch bevor ein einziger Workflow inspiziert wird.

Da **75,2 %** (`10.179` Tokens) dieses Schemas in verschachtelten `inputSchema`-Bäumen und `46` Enums statt in verzichtbarer Prosa liegen, senkt `minify_tool_schema()` allein die Rechnung nur um **33,6 %** (`13.530` → `8.989` Tokens). Das Falten von `czlonkowski/n8n-mcp` hinter `hardfence mcp-diet` drückt die Grundlast in Runde 1 hingegen auf **387 Tokens pro Runde** (**-97,1 %**).

---

## Datenquelle & quantitative Zusammenfassung

| Kennzahl | Extrahierter Wert | Beleg & Methodische Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Statische Extraktion aus veröffentlichtem Repository & npm-Build-Artefakten |
| **Ziel-Repository** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp` (`commit 12fa823e7c5053fb3d739394ac2cb81400688846`, `n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`) |
| **Bereitgestellte Tools** | `29` | Kombinierte Tools für Node-Katalog, Vorlagensuche, Datatables & Workflow-Management |
| **Roh-Schema-Tokens am Start** | `13.530` Tokens/Runde | `2.800` Top-Level-`description` + `10.179` `inputSchema` (75,2 %) über `236` Felder |
| **Durchschnitt pro Tool** | `467` Tokens | Getrieben durch Workflow-Graph-ASTs und `46` Enums (`213` Enum-Werte gesamt) |
| **Minimierte Schema-Tokens** | `8.989` Tokens/Runde | Nur `-33,6 %` über `minify_tool_schema()`, da strukturelle Enums & Graphen dominieren |
| **Gefaltete Tokens (`mcp-diet`)** | **`387`** Tokens/Runde | **97,1 % Reduktion** über den `mcp_discover` + `mcp_invoke` Mikro-Kernel |
| **Primäre Bloat-Treiber** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Tiefe-7-`nodes[]`/`connections{}`-Schemas + 13-Aktionen-Datatable-Enum |

---

## Warum `czlonkowski/n8n-mcp` vorab 13.530 Tokens verbraucht (Ebene-1-Analyse)

Ein Blick in `dist/mcp/tools.js` und `tools-n8n-manager.js` zeigt, weshalb n8n-Automations-Schemas gegen bloßes Textkürzen resistent sind:

1. **Workflow-Graph- & Datatable-Schemas (`Deep schemas`, `10.179` `inputSchema`-Tokens):**
   - `n8n_create_workflow` (`845` roh / `646` minimiert) erreicht **JSON-Tiefe `7`** mit **33 Feldern**, die `nodes[]`, `connections{}` und `settings`-Enums für die Workflow-Ausführung abbilden.
   - `n8n_manage_datatable` (`987` roh / `708` minimiert) erreicht ebenfalls **Tiefe `7`** und bündelt `21` Felder, typisierte Spalten-Enums sowie ein **13-wertiges `action`-Enum** (`createTable`, `listTables`, `getTable`, `updateTable`, `deleteTable`, `getRows`, `insertRows`, `updateRows`, `upsertRows`, `deleteRows` u. v. m.).
   - `n8n_test_workflow` (`995` roh / `561` minimiert) ergänzt `16` Felder und `4` Enums (`14` Werte) zur Simulation von Webhook-, Chat- und Formular-Triggern.
2. **46 Enums mit insgesamt 213 Enum-Werten (`Redundant enums`):** Selbst reine Such-Tools tragen viele Enums – `search_templates` (`792` Tokens) bettet `4` Enums mit insgesamt **27 Werten** ein (`searchMode`, `fields`, `task`, `complexity`), während `n8n_workflow_versions` (`846` Tokens) eine `981` Zeichen lange 6-Modus-Beschreibung mitführt (`list`, `get`, `rollback`, `delete`, `prune`, `diff`).
3. **Warum bloßes Textkürzen bei -33,6 % stehen bleibt:** Das Entfernen narrativer Beschreibungen senkt `13.530 → 8.989` Tokens und lässt fast `9.000` Tokens an unvermeidbarer Graph-Struktur und Enum-Listen zurück. Erst Lazy Folding (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` oder `defer_loading`) drückt den Overhead in Runde 1 unter `400` Tokens.

### Die 5 schwersten Tools in `czlonkowski/n8n-mcp`

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Bloat-Treiber |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` Felder + `4` Trigger-/Modus-Enums (`14` Werte) |
| `n8n_manage_datatable` | `987` | `708` | Tiefe `7`, `21` Felder, **13-Aktionen-Enum** + typisierte Spaltendefinitionen |
| `n8n_workflow_versions` | `846` | `452` | `981`-Zeichen-Beschreibung für 6 Modi (`list`/`get`/`rollback`/`delete`/`prune`/`diff`) |
| `n8n_create_workflow` | `845` | `646` | Tiefe-`7`-Workflow-Graph (`nodes[]`, `connections{}`, `settings`-Enums über `33` Felder) |
| `search_templates` | `792` | `592` | `4` Enums mit insgesamt `27` Werten (`searchMode`, `fields`, `task`, `complexity`) |

---

## Ebene-2-Kostenrisiko: 20–80KB-Node-Graph-Dumps & Ausführungsprotokolle

Für n8n-Agenten ist **Ebene 2 (`tools/call`-Antwortvolumen)** häufig ein noch stärkerer Token-Multiplikator als Ebene 1:

- **Ungefilterte vollständige Workflow- & Template-Graphen (`n8n_get_workflow`, `get_template`):** Weder `n8n_get_workflow` noch `get_template` bieten `limit`- oder `fields`-Projektionsparameter in ihrem Schema. Das Abrufen eines einzigen 30-Node-Produktionsworkflows oder Community-Templates liefert den **gesamten Node-JSON-Graph** zurück – alle Node-`parameters`, Credential-Referenzen, Sticky-Note-Markdown, Canvas-Koordinaten und `typeVersions` – und erzeugt damit routinemäßig **20KB–80KB JSON** in einem einzigen Aufruf, die anschließend in jeder weiteren Bearbeitungsrunde mitbezahlt werden.
- **Unbegrenzte Ausführungs- & Node-Metadaten-Payloads (`n8n_executions`, `get_node`, `n8n_manage_datatable`):** Ein Aufruf von `n8n_executions` ohne strenge Item-Limits kann vollständiges Ein-/Ausgabe-JSON pro Node aus fehlgeschlagenen Läufen zurückliefern; `get_node` gibt riesige Eigenschaftskataloge aus, sofern `detail` und `maxPropertyResults` nicht begrenzt werden; `n8n_manage_datatable(action="getRows")` kann große Datatable-Zeilenarrays ausgeben.

### Praktische Ebene-2-Schutzmaßnahmen für n8n MCP

1. **Inkrementelle Diff-Updates bevorzugen (`n8n_update_partial_workflow`):** Lesen Sie Workflows sparsam und wenden Sie gezielte Patch-Operationen über `n8n_update_partial_workflow` an, statt komplette Workflow-JSON-Graphen wiederholt abzurufen und neu zu schreiben.
2. **Strenge Limits für Diagnosen & Tabellen setzen:** Übergeben Sie `limit`, `itemsLimit` und `errorItemsLimit` bei `n8n_executions`; beschränken Sie `detail` und `maxPropertyResults` bei `get_node`; nutzen Sie enge `fields` + `limit` bei `search_templates`; und verwenden Sie `returnType="id"` oder `"count"` samt `limit`/`cursor` bei `n8n_manage_datatable`.
3. **Transkripte per `16KB`-Kürzung oder **Terse** schützen:** Das Vorschalten von `hardfence mcp-diet` vor `czlonkowski/n8n-mcp` senkt Runde 1 auf `387` Tokens (`-97,1 %`) und aktiviert eine deterministische `>16KB`-Sicherheitskürzung bei unerwarteten `n8n_get_workflow`-Dumps; wenn Sie regelmäßig mehrzeilige Datatables oder Ausführungsarrays komplett prüfen müssen, schalten Sie **Terse** für verlustfreie strukturelle Kompression darunter.

---

## 6 MCP-Token-Reduktionstools für n8n-Workflows im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Claude API & Claude Code | ~85 % Reduktion am Start | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware beim reinen Claude-Code-Workflow-Bau |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70 %–97 % Reduktion am Start | Rust-Kern; Python-/TS-/Rust-CLI + HTTP | Stark bei Anbindung an entfernte HTTP-n8n-MCP-Endpunkte (`--shrinkfit` >20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | BM25-Lazy-Discovery + TPA-Quarantäne bei Kombination von n8n mit Community-MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Node.js + Docker Compose + Web GUI | Isoliert `"Automation Ops"` per GUI von Coding-Workspaces (im Workspace bleiben `13.530` Tokens geladen) |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ bei ausführlichem JSON (59,1 % GitHub-API) | Python `terse-mcp` als transparenter Proxy | Dedupliziert repetitive `n8n_executions`- & `n8n_manage_datatable`-JSON-Arrays verlustfrei |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **97,1 %** bei n8n (`13.530 → 387`); **99,6 %** bei 5-Server-Basis (`193` Tools, `99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Deps | Faltet `13.530` Tokens (`29` Tools) auf `387` Tokens + `>16KB`-Deckel & Offline-`token-autopsy` |

### Ehrliche architektonische Kompromisse von `hardfence` bei n8n

- **Nur lokales `stdio` (keine Web GUI und kein Remote-HTTP-Proxy):** `hardfence mcp-diet` setzt Python `3.11+` voraus und richtet sich an lokale `stdio`-Server (`npx -y n8n-mcp`); läuft Ihr n8n-MCP-Server entfernt hinter Streamable-HTTP-/SSE-Authentifizierung, greifen Sie zu **Atlassian `mcp-compressor`**, **`mcpproxy-go`** oder **MetaMCP**.
- **`>16KB`-Kürzung kann große Workflow-JSONs abschneiden:** Benötigt Ihr Workflow tatsächlich einen 40KB-`n8n_get_workflow`-Node-Graph komplett im Kontext, greift die harte `16KB`-Leitplanke von `hardfence` mit einem Kürzungshinweis – kombinieren Sie in diesem Fall einen Ebene-1-Falter mit **Terse** oder rufen Sie gezielte Sub-Workflows bzw. `n8n_update_partial_workflow` auf.

---

## 60-Sekunden-Selbst-Audit & Konfigurations-Playbook

```bash
# 1. n8n-mcp neben Ihren CRM-, CMS- und Datenbank-Servern offline vermessen
uvx hardfence mcp-audit

# 2. 7-Tage-Transkripte auf 20-80KB-Replays von n8n_get_workflow prüfen
uvx hardfence autopsy --days 7
```

- **Systemübergreifender Automations-Stack:** Das gemeinsame Einbinden von `czlonkowski/n8n-mcp` (`13.530` Tokens) mit [Home Assistant MCP](./home-assistant.md) (`88.301` Tokens), [HubSpot MCP](./hubspot.md) (`11.753` Tokens) und [Stripe MCP](./stripe.md) (`6.357` Tokens) summiert sich auf **`119.941` Roh-Tokens** über `159` Tools – hinter `mcp-diet` gefaltet sinken die Schemas in Runde 1 auf **387 Tokens pro Runde**.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `czlonkowski/n8n-mcp` bei nur 29 Tools ganze 13.530 Tokens?
Weil **75,2 %** (`10.179` Tokens) in tief verschachtelten `inputSchema`-Workflow-/Datatable-Graphen (`nodes[]`, `connections{}` bis Tiefe `7`) und **`46` Enums mit insgesamt `213` Werten** über Tools wie `n8n_test_workflow`, `n8n_manage_datatable` und `n8n_create_workflow` stecken.

### 2. Warum löst das Entfernen von Tool-Beschreibungen die Schema-Kosten von `n8n-mcp` nicht?
Selbst nach dem Entfernen narrativer Prosa lässt `minify_tool_schema()` immer noch **`8.989` Tokens** (-33,6 %) an strukturellen JSON-Graph-Schemas und Enum-Listen zurück. Erst das Falten hinter `mcp-diet` (`387` Tokens, **-97,1 %**) entfernt diese ungenutzten Schemas vollständig aus Runde 1.

### 3. Warum verursacht `n8n_get_workflow` mitten in der Sitzung riesige Token-Spitzen?
`n8n_get_workflow` und `get_template` besitzen in ihren Schemas keine `fields`- oder `limit`-Parameter – das Laden eines verzweigten Workflows kippt den gesamten `20KB–80KB`-Node-Graph als JSON in den Kontext, der ab da in jeder weiteren Runde erneut gesendet wird. Bevorzugen Sie `n8n_update_partial_workflow` für Änderungen.

### 4. Welche Tool-Kombination eignet sich am besten für große n8n-Workflows und Ausführungslogs?
Falten Sie Ebene 1 mit `hardfence mcp-diet`, **Atlassian `mcp-compressor`** oder Anthropic `defer_loading`, um die `13.530`-Token-Kaltstartsteuer zu beseitigen, und setzen Sie beim Abfragen von Ausführungs-Runs oder Datatables strikte `limit`-/`itemsLimit`-/`detail`-Grenzen (oder schalten Sie **Terse** darunter).

---

## Verwandte Benchmarks & Navigation

- **Deutscher Benchmark-Index:** [Deutscher Benchmark-Index](../index.md)
- **Gesamttabelle:** [50-MCP-Tools-Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- **Sammelbericht:** [Datenbank-, Wissens- & Office/SaaS-MCP-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Tools: [Home Assistant MCP](./home-assistant.md) | [HubSpot MCP](./hubspot.md) | [Stripe MCP](./stripe.md) | [Shopify Dev MCP](./shopify.md)
