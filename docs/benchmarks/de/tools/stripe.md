# Stripe MCP Token-Benchmark (`@stripe/mcp@0.2.5`): Warum 22 Zahlungs-Tools 6.357 Tokens/Runde kosten & wie man sie um 93,9 % senkt

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [简体中文](../../zh-CN/tools/stripe.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtvergleich](../roundups/50-mcp-token-benchmark.md) | [Daten- & Office-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier Kompression.

Die direkte Anbindung eines KI-Programmier- oder Billing-Ops-Agenten an Stripe über das Model Context Protocol (MCP) macht Kundenabfragen, Rechnungsprüfungen, Abo-Änderungen und Streitfallbearbeitung sofort nutzbar – bis man das Prompt-Gewicht der ersten Runde prüft. In einer direkten **Lokalen Workstation-Messung** von `@stripe/mcp@0.2.5 --tools=all` injiziert der Server **6.357 Tokens pro Runde** über **22 Tools** hinweg (im Schnitt **289** Tokens pro Tool), noch bevor ein einziger Nutzerprompt gesendet wurde. Hinter `hardfence mcp-diet` gefaltet sinkt diese Grundlast auf **387 Tokens pro Runde** (**-93,9 %**).

Entscheidend ist außerdem: `@stripe/mcp@0.2.5` bildet das **letzte lokale `stdio`-Release** der `@stripe/mcp`-Reihe. Ab `@stripe/mcp@0.3.x` verlagerte Stripe die Tool-Definitionen serverseitig auf seinen gehosteten Remote-Endpunkt (`https://mcp.stripe.com`), was sowohl die Transportwahl als auch die kompatiblen Optimierungs-Proxys verändert.

---

## Datenquelle & quantitative Zusammenfassung

| Kennzahl | Messwert | Beleg & Methodische Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-Erfassung von `tools/list` über `mcp_probe.probe_server` |
| **Messbefehl** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | Deterministische Formel: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Bereitgestellte Tools** | `22` | Vollständiger `--tools=all`-Katalog im letzten lokalen `stdio`-Build (`0.2.5`) |
| **Roh-Schema-Tokens am Start** | `6.357` Tokens/Runde | `1.796` Top-Level-`description` + `2.970` `inputSchema` + `1.591` `annotations`/`execution` |
| **Durchschnitt pro Tool** | `289` Tokens | Höher als bei schlanken APIs wegen doppelter Argument-Prosa & Metadaten |
| **Minimierte Schema-Tokens** | `3.031` Tokens/Runde | `-52,3 %` allein durch Entfernen von Prosa/Metadaten (`minify_tool_schema()`) |
| **Gefaltete Tokens (`mcp-diet`)** | **`387`** Tokens/Runde | **93,9 % Reduktion** über den `mcp_discover` + `mcp_invoke` Mikro-Kernel |
| **Primäre Bloat-Treiber** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Doppelte Argument-Docstrings + durchgängige `annotations`- & `execution`-Blöcke |

---

## Warum Stripe MCP 6.357 Tokens vorab verbraucht (Ebene-1-Analyse)

Anders als generierte OpenAPI-REST-Wrapper mit über 100 Endpunkten registriert `@stripe/mcp@0.2.5` nur `22` kuratierte Billing- und Dokumentations-Tools. Dennoch erreicht das Roh-Schema `6.357` Tokens (`289` Tokens pro Tool), ausgelöst durch drei konkrete Ebene-1-Mechanismen:

1. **Argumentweise Docstring-Duplizierung (`1.796` Tokens in der obersten `description`):** Die TypeScript-Tool-Definitionen von Stripe listen Parameter manuell als Aufzählung in der Top-Level-`description` auf (etwa `It takes several arguments:` gefolgt von `- name (str): ...`) und wiederholen exakt dieselben Erklärungen in `inputSchema.properties[*].description`. Bei `create_coupon` belegt der obere Beschreibungstext `665` Zeichen neben `643` Zeichen an Eigenschaftsbeschreibungen; `update_subscription` bettet allein oben `885` Zeichen ein.
2. **Metadaten-Overhead außerhalb von `description` und `inputSchema` (`1.591` Tokens = 25,0 %):** Jedes einzelne der `22` Tools trägt sowohl MCP-`annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) als auch einen `execution`-Block. Zusammen fügen diese beiden Nicht-Parameter-Schlüssel `1.591` Tokens hinzu – ein volles Viertel der gesamten Startlast des Servers.
3. **Verschachtelte Abo-Schemas & Status-Enums (`Deep schemas`, `Redundant enums`):** `update_subscription` erreicht JSON-Verschachtelungstiefe `6` (`items.items.properties.id.type`) und enthält ein 4-wertiges `proration_behavior`-Enum; `list_subscriptions` bettet ein 8-wertiges `status`-Enum ein; `search_stripe_documentation` liefert ein 8-wertiges Kategorie-Enum mit.

### Die 5 schwersten Tools in `@stripe/mcp@0.2.5`

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Bloat-Treiber |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | Doppelte Argument-Prosa (`665` + `643` Zeichen) + Rabatt-/Währungsvalidierung |
| `update_subscription` | `599` | `239` | `885`-Zeichen-Docstring + Tiefe-6-`items`-Array + `proration_behavior`-Enum |
| `update_dispute` | `570` | `268` | `683`-Zeichen-Docstring + Beweisparameter-Definitionen + `annotations` |
| `list_subscriptions` | `366` | `201` | 8-wertiges Abo-`status`-Enum + `customer`/`price`-Filterbeschreibungen |
| `list_disputes` | `323` | `159` | Paginierungs-Cursor/Limit-Prosa + `charge`/`payment_intent`-Filtermetadaten |

Da `2.970` Tokens im `inputSchema` liegen, während `3.387` Tokens auf duplizierte Docstrings und `annotations`/`execution`-Metadaten entfallen, halbiert `hardfence` mittels `minify_tool_schema()` die Last von `@stripe/mcp` um **52,3 %** (`6.357` → `3.031` Tokens), noch bevor Lazy Discovery greift. Die Faltung hinter `mcp-diet` drückt den dauerhaften Grundbedarf in Runde 1 auf **387 Tokens pro Runde** (**-93,9 %**) und hält diese feste `387`-Token-Obergrenze selbst dann stabil, wenn parallel schwere CRM- oder Automations-Server wie [HubSpot MCP](./hubspot.md) oder [n8n MCP](./n8n.md) eingebunden sind.

---

## Ebene-2-Kostenrisiko: Stripe-Objektschneeball in `tools/call`

Obwohl `6.357` Tokens auf Ebene 1 im Vergleich zu monolithischen Servern wie [Home Assistant MCP](./home-assistant.md) (`88.301` Tokens) moderat wirken, treibt **Ebene 2 (`tools/call`-Antwortgröße)** Billing-Sitzungen rasch in die Höhe:

- **Tief verschachtelte Stripe-JSON-Objekte (`list_invoices`, `list_payment_intents`, `list_subscriptions`, `list_customers`, `list_disputes`):** Die API-Nutzlasten von Stripe sind bekanntlich breit und tief verschachtelt. Jedes Rechnungsobjekt enthält `lines.data[]`, `payment_settings`, `automatic_tax`, `status_transitions`, `customer_address` und `metadata`. Schon `limit: 10` bei `list_invoices` oder `list_payment_intents` liefert regelmäßig **16KB–40KB+** repetitives JSON, das anschließend in jeder weiteren Runde im Gesprächsverlauf wiederholt wird.
- **Unbegrenzte Dokumentationssuche (`search_stripe_documentation`):** Das Dokumentations-Suchtool bietet **keinen `limit`-Parameter** in seinem `inputSchema` – breite Anfragen (wie `"Stripe webhook signature verification"` oder `"Subscription proration"`) schleusen somit mehrere mehrere Kilobyte große Doku-Abschnitte direkt in das Nachrichtenprotokoll ein.
- **Abgelaufene Prompt-Cache-TTLs:** Beim Debugging von Abrechnungen oder Webhooks pausieren Entwickler häufig länger als 5 Minuten, um Logs im Stripe Dashboard zu prüfen oder Payloads lokal zu testen. Dadurch läuft der Provider-Prompt-Cache ab, sodass das gesamte `tools/list`-Präfix samt wiederholtem `tools/call`-JSON erneut zum vollen Preis berechnet wird.

### Praktische Ebene-2-Schutzmaßnahmen für Stripe MCP

1. **`limit` eng setzen und IDs vorfiltern:** Übergeben Sie bei `list_invoices`, `list_payment_intents` und `list_subscriptions` konsequent `limit: 5` bis `limit: 10` und grenzen Sie vorab per `customer`, `payment_intent` oder `status` ein.
2. **Doku-Abfragen präzisieren:** Formulieren Sie `question` in `search_stripe_documentation` eng und gezielt für ein einzelnes API-Objekt oder einen konkreten Fehlercode.
3. **Große Billing-Listen deckeln oder strukturell komprimieren:** Kombinieren Sie Ebene-1-Faltung mit der deterministischen `>16KB`-Kürzungsleitplanke von `hardfence` (um versehentliche 50-Rechnungen-Dumps abzufangen) oder schalten Sie **Terse** darunter, wenn tabellarische Stripe-Listen mit jedem Einzelposten verlustfrei erhalten bleiben müssen.
4. **Transportunterschied v0.2.5 vs. v0.3.x beachten:** Wenn Sie `@stripe/mcp@0.2.5 --tools=all` (oder `--tools=invoices.read,customers.read`) über lokales `stdio` pinnen, funktioniert jeder `stdio`-Proxy (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, `Terse`) direkt. Beim Wechsel auf Stripes gehostetes `https://mcp.stripe.com` (`@stripe/mcp@0.3.x`+) benötigen Sie hingegen einen HTTP-/OAuth-fähigen Proxy (`mcp-compressor`, `mcpproxy-go`, `MetaMCP`) oder Anthropics natives `defer_loading`.

---

## 6 MCP-Token-Reduktionstools für Stripe-Workflows im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Claude API & Claude Code | ~85 % Reduktion am Start | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware; harmoniert in Claude direkt mit `https://mcp.stripe.com` |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70 %–97 % Reduktion am Start | Rust-Kern; Python-/TS-/Rust-CLI + OAuth/HTTP | Verbindet sowohl `@stripe/mcp@0.2.5` (`stdio`) als auch gehostetes `https://mcp.stripe.com` (`HTTP` + OAuth) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | Tool-Poisoning-Attack-(TPA)-Quarantäne & SARIF-Prüfungen bei Mix aus Payment- und Dritt-MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Node.js + Docker Compose + Web GUI | Isoliert `"Billing Ops"`-Workspaces ohne JSON-Editieren von täglichen Coding-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ bei ausführlichem JSON (59,1 % GitHub-API) | Python `terse-mcp` als transparenter Proxy | Verlustfreie `__terse_table__`- / `__terse_dict__`-Deduplizierung bei tiefen `list_invoices`-Arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **93,9 %** bei Stripe (`6.357 → 387`); **99,6 %** bei 5-Server-Basis (`193` Tools, `99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Deps | Abhängigkeitsfreier Offline-BM25-Proxy (`mcp-diet`) + `token-autopsy`-Forensik & `>16KB`-Deckel |

### Ehrliche architektonische Kompromisse von `hardfence` bei Stripe

- **Nur lokales `stdio` (`@stripe/mcp@0.2.5` oder lokale `stdio`-Bridges):** `hardfence mcp-diet` bietet keine Web UI und keinen Remote-Streamable-HTTP-/OAuth-Proxy für Stripes gehostetes `https://mcp.stripe.com` (`0.3.x`). Wenn Ihr Team Remote-OAuth über Streamable HTTP benötigt, greifen Sie stattdessen zu **Atlassian `mcp-compressor`**, **`mcpproxy-go`** oder **Anthropic `defer_loading`**.
- **Python `3.11+`-Laufzeit & harte `16KB`-Kürzung:** Setzt lokal Python `3.11+` voraus und erzwingt ein hartes `>16KB`-Antwortlimit mit Paginierungshinweisen statt verlustfreier struktureller JSON-Kodierung wie **Terse**. Für Workflows, die mehrseitige `list_invoices`-Arrays komplett ziehen müssen, stapeln Sie **Terse** darunter oder begrenzen Sie `limit`.

---

## 60-Sekunden-Selbst-Audit & Konfigurations-Playbook

Prüfen Sie vor der Wahl einer Middleware, ob Stripes `6.357`-Token-Schema oder aufgeblähte Ebene-2-Rechnungspayloads Ihre Sitzungskosten treiben:

```bash
# 1. Exaktes Schema-Gewicht der ersten Runde über die lokale MCP-Konfiguration messen (offline, 0 Netzwerkanfragen)
uvx hardfence mcp-audit

# 2. Letzte 7 Sitzungstage auf Prompt-Cache-Abbrüche & große Tool-Antworten untersuchen
uvx hardfence autopsy --days 7
```

- **Wenn Stripe eigenständig in `@stripe/mcp@0.2.5` läuft:** Ein Wechsel von `--tools=all` (`22` Tools, `6.357` Tokens) auf rein lesende Scopes oder die Faltung über `mcp-diet` reduziert den Overhead in Runde 1 auf **387 Tokens**.
- **Wenn Stripe gemeinsam mit Commerce- und CRM-Servern läuft:** Bündeln Sie `@stripe/mcp@0.2.5`, [Shopify Dev MCP](./shopify.md) (`7.459` Tokens) und [HubSpot MCP](./hubspot.md) (`11.753` Tokens) hinter einem einzigen `mcp-diet`-Wrapper, sodass der gesamte Pool aus `25.569` Schema-Tokens auf **387 Tokens pro Runde** zusammenschrumpft.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `@stripe/mcp@0.2.5` bei nur 22 Tools ganze 6.357 Tokens?
Zwei vermeidbare Muster blähen die `tools/list`-Antwort auf: Jedes Tool wiederholt seine Parameterdokumentation sowohl in der obersten `description` als auch innerhalb von `inputSchema.properties[*].description` (`1.796` + `2.970` Tokens), und alle `22` Tools hängen zusätzlich `annotations`- plus `execution`-Blöcke an (`1.591` Tokens reiner Metadaten-Overhead).

### 2. Was hat sich zwischen `@stripe/mcp@0.2.5` und `@stripe/mcp@0.3.x` geändert?
`@stripe/mcp@0.2.5` ist das letzte lokale `stdio`-Build mit eingebetteten Tool-Schemas (`22` Tools unter `--tools=all`). In `@stripe/mcp@0.3.x` hat Stripe die Tool-Definitionen serverseitig auf den gehosteten Remote-Endpunkt `https://mcp.stripe.com` verlagert. Rein lokale `stdio`-Proxys wie `hardfence mcp-diet` gelten daher für gepinnte `@stripe/mcp@0.2.5`-Setups, während für Remote-OAuth-Verbindungen Atlassian `mcp-compressor`, `mcpproxy-go` oder Anthropic `defer_loading` passen.

### 3. Spart das Falten von `@stripe/mcp` hinter `mcp-diet` Geld, wenn ich nur Stripe nutze?
Ja – bei `@stripe/mcp@0.2.5 --tools=all` sinkt der Schema-Overhead in Runde 1 von `6.357` auf `387` Tokens (**-93,9 %**). Noch deutlicher wächst die Ersparnis, sobald Stripe sich ein `.mcp.json`-Profil mit Servern wie [Shopify Dev MCP](./shopify.md) oder [WordPress MCP](./wordpress.md) teilt, da sich der `387`-Token-Mikro-Kernel über alle eingebundenen Server amortisiert.

### 4. Warum treiben `list_invoices` und `list_payment_intents` den Kontext trotz Schema-Faltung noch in die Höhe?
Weil Ebene-1-Faltung nur die vorab geladenen `tools/list`-Schemas entfernt. Ein einziger Aufruf von `list_invoices` mit 10–20 vollständigen Stripe-Rechnungsobjekten speist tief verschachteltes `lines.data`-, `tax`- und `payment_method_details`-JSON in die Konversationshistorie ein, das ab diesem Zeitpunkt in jeder weiteren Runde mitbezahlt wird. Setzen Sie `limit: 5`, filtern Sie nach `customer` und kombinieren Sie den Aufruf mit der `16KB`-Kürzungsleitplanke von `hardfence` oder mit der verlustfreien Kompression von **Terse**.

---

## Verwandte Benchmarks & Navigation

- [Deutscher Benchmark-Index](../index.md)
- [50-MCP-Tools-Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Tools: [Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
