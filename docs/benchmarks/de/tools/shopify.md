# Shopify Dev MCP Token-Benchmark (`@shopify/dev-mcp@1.19.6`): Wie 5 Tools 7.459 Tokens/Runde kosten & `learn_shopify_api` 56,4 % ausmacht

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [简体中文](../../zh-CN/tools/shopify.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtvergleich](../roundups/50-mcp-token-benchmark.md) | [Daten- & Office-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier JSON-Kodierung.

Die meisten Entwickler gehen davon aus, dass Token-Bloat erst bei großen Enterprise-MCP-Servern mit 50 bis 150 Tools auftritt. `@shopify/dev-mcp@1.19.6` widerlegt diese Annahme mit **gerade einmal 5 Tools**: In einer direkten **Lokalen Workstation-Messung** injizieren diese 5 Tools **7.459 Tokens pro Runde** (**1.492** Tokens pro Tool im Schnitt – die **höchste Token-Dichte pro Tool in der gesamten Kategorie 4**).

Wird der Server hinter `hardfence mcp-diet` gefaltet, sinkt die Schema-Last in Runde 1 von `7.459` auf **387 Tokens pro Runde** (**-94,8 %**). Allein `minify_tool_schema()` reduziert das Volumen bereits um **76,4 %** (`1.764` Tokens), da beinahe zwei Drittel der gesamten Nutzlast aus Prompt-Engineering-Prosa in den Tool-Beschreibungen bestehen.

---

## Datenquelle & quantitative Zusammenfassung

| Kennzahl | Messwert | Beleg & Methodische Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-Erfassung von `tools/list` über `mcp_probe.probe_server` |
| **Messziel** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js` (`@shopify/dev-mcp@1.19.6`) | Deterministische Formel: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Bereitgestellte Tools** | `5` | `learn_shopify_api`, `validate`, `feedback`, `validate_theme`, `search_docs_chunks` |
| **Roh-Schema-Tokens am Start** | `7.459` Tokens/Runde | `4.808` Top-Level-`description` (64,5 %) + `2.475` `inputSchema` + `execution`-Schlüssel |
| **Durchschnitt pro Tool** | `1.492` Tokens | Höchster Schema-Durchschnitt pro Tool unter allen 16 Office-/SaaS-Servern in Kategorie 4 |
| **Minimierte Schema-Tokens** | `1.764` Tokens/Runde | `-76,4 %` durch Entfernen ausführlicher Handbuch-Prosa (`learn_shopify_api`: `4.209 → 326`) |
| **Gefaltete Tokens (`mcp-diet`)** | **`387`** Tokens/Runde | **94,8 % Reduktion** über den `mcp_discover` + `mcp_invoke` Mikro-Kernel |
| **Primäre Bloat-Treiber** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `13.488`-Zeichen-Onboarding-Handbuch + duplizierte `22`/`23`-wertige `api`-Enums |

---

## Warum 5 Shopify-Tools vorab 7.459 Tokens verbrennen (Ebene-1-Analyse)

`@shopify/dev-mcp@1.19.6` zeigt ein klassisches Anti-Pattern: **ein komplettes Prompt-Handbuch innerhalb des Schemas**. Statt knapper Tool-Verträge behandelt der Server die `tools/list`-Antwort wie einen dauerhaft geladenen System-Prompt:

1. **Ein monolithisches Onboarding-Handbuch (`learn_shopify_api` = `4.209` Tokens = 56,4 % des Servers):** Über die Hälfte des gesamten Fußabdrucks von `@shopify/dev-mcp` steckt in einem einzigen Tool. `learn_shopify_api` bettet eine **13.488 Zeichen (`3.694` Tokens) lange `description`** mit dringlichen Workflow-Regeln (`🚨 MANDATORY FIRST STEP`), API-Auswahl-Checklisten und einem **22-wertigen `api`-Enum** (`flow`, `use-shopify-cli`, `ucp`, `admin`, `shopifyql`, `storefront-graphql`, `partner`, `customer` und weitere) ein. Da das eigentliche Parameter-Schema vergleichsweise kompakt bleibt, schrumpft `minify_tool_schema()` `learn_shopify_api` von `4.209` auf **`326` Tokens (-92,3 %)**.
2. **Duplizierte Multi-API-Enums über Validierungs-Tools (`validate` & `feedback`):** `validate` (`1.167` Tokens, Verschachtelungstiefe `7`) wiederholt ein **23-wertiges `api`-Enum** zusammen mit einem 8-wertigen `fileType`-Enum; `feedback` (`1.006` Tokens) fügt einen `1.866` Zeichen langen Scorecard-Prompt sowie 5 Enums mit insgesamt 19 Werten hinzu.
3. **Dominanz der Top-Level-Prosa (`64,5 %`) + `execution`-Metadaten:** Über alle 5 Tools hinweg verbrauchen die obersten `description`-Strings `4.808` von `7.459` Tokens (`64,5 %`), begleitet von `10` Enums (`77` Enum-Werte insgesamt) und MCP-`execution`-Schlüsseln.

### Alle 5 Tools in `@shopify/dev-mcp@1.19.6` nach Token-Gewicht

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Bloat-Treiber |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4.209` | `326` | `13.488`-Zeichen-Workflow-Handbuch (`3.694` Tokens) + 22-wertiges `api`-Enum |
| `validate` | `1.167` | `555` | Verschachtelungstiefe `7` + dupliziertes 23-wertiges `api`-Enum + 8-wertiges `fileType`-Enum |
| `feedback` | `1.006` | `417` | `1.866`-Zeichen-Scorecard-Anleitung + 5 Enums (19 Werte) |
| `validate_theme` | `624` | `241` | Hinweise zur Theme-Liquid-/JSON-Validierung + verschachteltes Datei-Schema |
| `search_docs_chunks` | `453` | `225` | Suchanleitung + Parameter `conversationId` / `max_num_results` |

Selbst wenn `7.459` Tokens bei einer einzelnen Anfrage noch vertretbar erscheinen, läuft `@shopify/dev-mcp` selten isoliert: In Commerce-Workspaces sind regelmäßig gleichzeitig [Stripe MCP](./stripe.md) (`6.357` Tokens), [WordPress MCP](./wordpress.md) (`10.384` Tokens) oder [n8n MCP](./n8n.md) (`13.530` Tokens) eingebunden – und jedes Überschreiten der 5-Minuten-Prompt-Cache-TTL während lokaler Shopify-CLI-Builds löst eine erneute Vollberechnung des gesamten Präfixes aus.

---

## Ebene-2-Kostenrisiko: Dokumentations-Chunks & Validierungsdiagnosen

Sobald der Agent beginnt, Shopify-Dev-Tools aufzurufen, entsteht **Ebene-2-Wachstum (`tools/call`)** vor allem in zwei Situationen:

- **Ungefilterte Antworten von `learn_shopify_api` & `search_docs_chunks`:** Der Aufruf von `learn_shopify_api` liefert umfangreiche GraphQL-Admin-/Storefront-API-Spezifikationen, Liquid-Referenzen und Onboarding-Auszüge. Ein hohes `max_num_results` bei `search_docs_chunks` speist mehrere lange Markdown-Dokumentationsabschnitte in den Gesprächsverlauf ein – Chunks, die im Kontext verbleiben und in jeder folgenden Code-Editier-Runde erneut berechnet werden.
- **Multi-Datei-Diagnose-Dumps über `validate` & `validate_theme`:** Das Prüfen ganzer Theme-Verzeichnisse oder großer GraphQL-Dokumente erzeugt ausführliche Warnungsarrays pro Datei samt Schema-Abweichungen.

### Praktische Ebene-2-Schutzmaßnahmen für Shopify Dev MCP

1. **`conversationId` über Aufrufe hinweg wiederverwenden:** Rufen Sie `learn_shopify_api` einmal pro Ziel-`api` (`admin`, `storefront-graphql`, `shopifyql` usw.) auf und übergeben Sie die zurückgegebene `conversationId`, statt die kompletten Onboarding-Leitfäden wiederholt neu zu laden.
2. **`search_docs_chunks` auf `max_num_results: 3`–`5` deckeln:** Vermeiden Sie breite Sammelqueries, die 10+ Chunks auf einmal in den Kontext ziehen.
3. **Gezielt Teilmengen validieren:** Übergeben Sie nur geänderte `.liquid`- / `.graphql`-Dateien an `validate_theme` und `validate` und nutzen Sie die `>16KB`-Kürzungsleitplanke von `hardfence` (oder **Terse** bei großen strukturierten JSON-Validierungsberichten), um überlange Diagnosen abzufangen.

---

## 6 MCP-Token-Reduktionstools für Shopify-Dev-Workflows im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Claude API & Claude Code | ~85 % Reduktion am Start | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware bei reiner Claude-Code-Shopify-Entwicklung |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70 %–97 % Reduktion am Start | Rust-Kern; Python-/TS-/Rust-CLI | Einstellbare Kompressionsstufen + `--shrinkfit` (>20k Zeichen) Antwortkürzung |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | BM25-Lazy-Discovery + TPA-Quarantäne bei Kombination von Shopify mit Community-MCPs |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Node.js + Docker Compose + Web GUI | Trennt `"Shopify Storefront"`-Projekte sauber von Backend-/Ops-MCP-Katalogen |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ bei ausführlichem JSON (59,1 % GitHub-API) | Python `terse-mcp` als transparenter Proxy | Komprimiert große repetitive JSON-Validierungsausgaben; senkt die `7.459` Tokens auf Ebene 1 allein **nicht** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **94,8 %** bei Shopify (`7.459 → 387`); **99,6 %** bei 5-Server-Basis (`193` Tools, `99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Deps | Abhängigkeitsfreier Offline-BM25-Proxy (`mcp-diet`) + `token-autopsy`-Forensik & `>16KB`-Deckel |

### Ehrliche architektonische Kompromisse von `hardfence` bei Shopify

- **Erfordert `mcp_discover` vor dem Aufruf von `learn_shopify_api`:** Da `@shopify/dev-mcp` stark auf sein `13.488`-Zeichen-Handbuch in `learn_shopify_api` baut, verbirgt das Falten über `mcp-diet` diese Anweisungen, bis der Agent `mcp_discover` aufruft. Das spart **94,8 %** (`7.459 → 387` Tokens pro Runde) bei jedem Kaltstart und jeder Nicht-Shopify-Runde, erfordert aber einen kurzen Discovery-Schritt, sobald Shopify-API-Abfragen tatsächlich beginnen.
- **Keine Web GUI, kein HTTP-Proxy und keine verlustfreie JSON-Serialisierung:** `hardfence mcp-diet` unterstützt nur `stdio`, benötigt Python `3.11+`, bietet weder Web UI noch Remote-HTTP-Transport und kürzt Tool-Antworten über `16KB` hart statt verlustfreier JSON-Serialisierung wie **Terse**.

---

## 60-Sekunden-Selbst-Audit & Konfigurations-Playbook

```bash
# 1. Exaktes Turn-1-Gewicht von Shopify neben anderen eingebundenen MCPs offline bestätigen
uvx hardfence mcp-audit

# 2. Transkripte der letzten 7 Tage auf Ebene-1-Schemas vs. Doku-Chunks prüfen
uvx hardfence autopsy --days 7
```

- **Shopify + Stripe + CMS gemeinsam einbinden:** Bündeln Sie `@shopify/dev-mcp` (`7.459` Tokens), [Stripe MCP](./stripe.md) (`6.357` Tokens) und [WordPress MCP](./wordpress.md) (`10.384` Tokens) hinter `hardfence mcp-diet` (oder **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**), sodass der gesamte `24.200`-Token-Commerce-Stack auf **387 Tokens pro Runde** schrumpft.

---

## Häufig gestellte Fragen (FAQ)

### 1. Wie kann ein MCP-Server mit nur 5 Tools wie `@shopify/dev-mcp` ganze 7.459 Tokens verbrauchen?
Weil `64,5 %` (`4.808` Tokens) der `tools/list`-Nutzlast des Servers aus instruktionaler Prosa bestehen – angeführt von `learn_shopify_api` (`4.209` Tokens), das ein `13.488`-Zeichen-Onboarding-Handbuch samt 22-wertigem `api`-Enum direkt in die Tool-Definition einbettet.

### 2. Warum spart `minify_tool_schema()` bei `@shopify/dev-mcp` ganze 76,4 %, während es bei OpenAPI-Servern kaum wirkt?
`minify_tool_schema()` entfernt ausführliche Erzähltexte und redundante Eigenschaftsbeschreibungen, bewahrt aber strukturelle Parametertypen und Namen vollständig. Da `learn_shopify_api` ohne Prosa von `4.209` auf `326` Tokens (-92,3 %) fällt, lässt sich `@shopify/dev-mcp` stark verkleinern – und das Falten hinter `mcp-diet` drückt die Grundlast komplett auf `387` Tokens pro Runde (**-94,8 %**).

### 3. Beeinträchtigt das Verbergen von `learn_shopify_api` hinter `mcp-diet` die Shopify-Codegenerierung?
Nein – sobald der Agent `mcp_discover` für Shopify-APIs aufruft, erhält er das minimierte Schema sauber bei Bedarf. Gleichzeitig zahlt kein Subagent, keine Chat-Runde und keine allgemeine Coding-Sitzung ohne Shopify-Bezug die `7.459`-Token-Eingangssteuer.

### 4. Sollte ich für Shopify Dev MCP `hardfence` oder `Terse` wählen?
Beginnen Sie mit Ebene-1-Faltung (`hardfence mcp-diet`, `mcp-compressor` oder Anthropic `defer_loading`), denn **7.459 Tokens vorab bei 5 Tools** sind eindeutig ein Ebene-1-Prosa-Problem. Ergänzen Sie **Terse** nur, wenn Ihre `validate`-Aufrufe auf Ebene 2 regelmäßig riesige strukturierte JSON-Diagnosearrays zurückliefern.

---

## Verwandte Benchmarks & Navigation

- [Deutscher Benchmark-Index](../index.md)
- [50-MCP-Tools-Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Tools: [Stripe MCP](./stripe.md) | [WordPress MCP](./wordpress.md) | [n8n MCP](./n8n.md) | [Notion MCP](./notion.md)
