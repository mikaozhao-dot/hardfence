**Sprachen:** [English](../../en/tools/firecrawl.md) | [简体中文](../../zh-CN/tools/firecrawl.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Firecrawl MCP (`firecrawl-mcp`) Token-Verbrauchs-Benchmark: 39 Tools, 52.954 Tokens pro Runde und warum `outputSchema` 43,2 % von Runde 1 frisst

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Jede nachfolgend genannte Alternative — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse — wird fair anhand ihrer realen Architektur, Stärken und Kompromisse bewertet, ebenso wie die eigenen Grenzen von `hardfence` (aktuell nur `stdio`, `Python >=3.11` erforderlich, keine `Web UI`/kein `HTTP`/OAuth und harte Antwortkürzung bei `16KB` / `16.384` Bytes statt verlustfreier JSON-Kompression). Alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

> **Datenquelle — Lokale Workstation-Messung (`local_measured`):** Alle nachfolgenden Kennzahlen stammen aus einer **Lokalen Workstation-Messung** über `stdio` mit dem Befehl `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`39` authentifizierte Live-Tools über `tools/list` erfasst; Sitzungen ohne API-Schlüssel exponieren lediglich eine kleinere `web`-Teilmenge) und wurden mit der deterministischen Token-Formel von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) gemessen.

---

## Zusammenfassung & Benchmark-Snapshot

Wer `firecrawl-mcp` in der Erwartung einbindet, ein paar schlanke Web-Scraping-Primitive zu laden, erlebt bei der Turn-1-Rechnung eine Überraschung. Über **39 exponierte Tools** hinweg verschlingt die Live-`stdio`-`tools/list`-Nutzlast von Firecrawl **`52.954` Roh-Tokens pro Runde** — im Schnitt **`1.358` Tokens pro Tool**. Damit weist Firecrawl die **höchste Token-Dichte pro Tool** aller Browser- und Web-Extraktions-Server in unserem Benchmark auf, noch vor `CUA Driver MCP` (`1.002` Tokens pro Tool), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`278` Tokens pro Tool), [Playwright MCP](../tools/playwright.md) (`242` Tokens pro Tool) und sogar vor [GitHub MCP](../tools/github.md) (`158` Tools = `48.589` Tokens, `308` Tokens pro Tool).

Der größte Kostentreiber ist dabei nicht die Komplexität der Eingaben, sondern **`outputSchema`**. Jedes einzelne der `39/39` Tools von Firecrawl trägt ein erschöpfendes JSON-Schema-`outputSchema` mit insgesamt **`22.865` Tokens (`43,2 %` des gesamten Servers)** sowie `8.569` Tokens instruktiver `description`-Prosa. Obwohl Firecrawl vier Kern-Tools mit `_meta: {"anthropic/alwaysLoad": true}` markiert und damit auf Anthropics verzögertes Laden abzielt, ignorieren Standard-`stdio`-MCP-Clients (Cursor, Codex CLI, Antigravity) diesen Hinweis und injizieren in Runde 1 alle `52.954` Tokens. Das Falten von `firecrawl-mcp` hinter `hardfence mcp-diet` senkt den gesamten `39`-Tool-Katalog auf **`387` Tokens pro Runde (`-99,3 %`)**.

| Kennzahl | Messwert | Technischer Kontext |
|---|---:|---|
| **Datenquelle** | `Lokale Workstation-Messung` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`stdio`, `39` authentifizierte Tools) |
| **Exponierte Tools (`tools/list`)** | `39` | 5 gebündelte Cluster: Scrape/Crawl, Alexandria, Monitors/Jobs, biomedizinische Forschung, Vertikalen |
| **Rohe Schema-Steuer vorab** | `52.954` Tokens/Runde | `22.865` Tokens `outputSchema` (`43,2 %`) + `8.569` Tokens Beschreibungen + `1.300` Tokens `annotations` |
| **Durchschnittliche Tokens / Tool** | `1.358` Tokens | Höchster Durchschnitt pro Tool unter den Browser-/Web-Tools in Kategorie 2A |
| **Minimierte Schema-Tokens** | `16.174` Tokens | **`-69,5 %`** via `minify_tool_schema()` (entfernt `outputSchema`, `annotations`, `_meta` & Prosa) |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens/Runde | **`-99,3 %`** (`mcp_discover` + `mcp_invoke` Mikrokernel) |
| **Erkannte Bloat-Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `39/39` `outputSchema`-Blöcke + `5` Produkt-Suites in einem einzigen Server |

---

## Schema-Anatomie, 5-Cluster-Wildwuchs & `top_heavy_tools`-Aufschlüsselung

Eine Live-Abfrage von `firecrawl-mcp` mit API-Schlüssel zeigt, warum ein „Web-Scraper“ auf `52.954` Tokens angewachsen ist: Das Paket bündelt **fünf eigenständige Produktvertikalen** in einem einzigen `stdio`-Katalog:

1. **Core Scrape, Crawl, Agent & Interact (`11` Tools):** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Alexandria Semantische Tool-Bibliothek & Feedback (`5` Tools):** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **Monitors & geplante Jobs (`12` Tools):** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **Biomedizinische & akademische Recherche (`5` Tools):** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **Domain-Suche & Enrichment-Vertikalen (`6` Tools):** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

Da `39/39` Tools sowohl `annotations` (`1.300` Tokens) als auch gewaltige `outputSchema`-Definitionen (`22.865` Tokens) mitführen, dominieren Tools mit winzigen Eingabeparametern die Top 5 der schwersten Definitionen:

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Reduktion | Primärer Schema-Gewichtstreiber |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3.562` | `535` | `-85,0 %` | `14` Eingabe-Properties; **`outputSchema` = `2.525` Tokens (`70,9 %` des Tools!)** |
| 2 | `firecrawl_search` | `3.114` | `1.367` | `-56,1 %` | `15` Eingabe-Properties inkl. verschachteltem `scrapeOptions`, `jsonOptions`, `screenshotOptions`, `sources`-Union, `categories`-Enum; `description` = `545` Tokens; `outputSchema` = `420` Tokens |
| 3 | `firecrawl_research_lookup_protein` | `2.987` | `164` | **`-94,5 %`** | Nimmt nur **2** Eingabeargumente (`protein`, `organism`)! **`outputSchema` = `2.246` Tokens** + `description` = `450` Tokens |
| 4 | `shopping_search` | `2.918` | `513` | `-82,4 %` | `13` Eingabe-Properties; **`outputSchema` = `1.980` Tokens (`67,9 %` des Tools!)** |
| 5 | `firecrawl_scrape` | `2.701` | `843` | `-68,8 %` | `23` Eingabe-Properties (`formats` 11-Werte-Enum, `actions[]` 9-Typen-Enum, `screenshotOptions`, `pdfOptions`, `location`, `profile`, `proxy`-Enum); `outputSchema` = `1.350` Tokens |

Schauen Sie sich `firecrawl_research_lookup_protein` genau an: Ein Agent, der lediglich eine Dokumentationsseite scrapen möchte, zahlt in Runde 1 **`2.987` Tokens** allein für einen Protein-Lookup-Antwortvertrag (`2.246` Tokens `outputSchema`), der um `94,5 %` auf `164` Tokens schrumpft, sobald `minify_tool_schema()` `outputSchema` und zusätzliche Prosa entfernt.

---

## Zweischicht-Kostenmechanik: Warum `anthropic/alwaysLoad` `stdio`-Clients nicht rettet

### Schicht 1: `_meta["anthropic/alwaysLoad"]`-Blinder Fleck & Multi-Server-Zinseszins
In `firecrawl-mcp` setzen genau vier Tools (`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`) `_meta: {"anthropic/alwaysLoad": true}`, um Anthropics verwalteter Tool-Search-Schicht zu signalisieren, die übrigen 35 Vertikal-, Monitor- und Biomedizin-Tools verzögert zu laden.

Allerdings **ignorieren Standard-`stdio`-Clients `_meta["anthropic/alwaysLoad"]`**. In Cursor, Codex CLI, Antigravity oder generischen MCP-SDK-Hosts laden alle `39` Tools (`52.954` Tokens) sofort in Runde 1 und drücken Cursor damit noch vor dem ersten weiteren Server direkt an sein 40-Tool-Limit. Kombiniert man `firecrawl` (`52.954` Tokens) mit [GitHub MCP](../tools/github.md) (`158` Tools / `48.589` Tokens) oder unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37`/`39.780` + `libtv` `70`/`38.413` + `chrome-devtools` `33`/`9.165` + `editroom` `44`/`8.502` + `gbrain` `9`/`3.471` = **`193` Tools = `99.331` Tokens pro Runde → gefaltet `387` Tokens pro Runde, `-99,6 %`**), übersteigt der ungefaltete Turn-1-Kontext sofort `100k–150k` Tokens.

### Schicht 2: `tools/call`-Crawl-Markdown & `scrapeOptions`-Vervielfachung
Firecrawls **Schicht-2-Kostenexplosion (`tools/call`)** schlägt immer dann zu, wenn der Extraktionsumfang nicht begrenzt wird:
- **`formats`-Aufblähung in `firecrawl_scrape`:** Das Anfordern von `rawHtml` oder `html` zusätzlich zu `markdown` und `links` vervielfacht die Antwortgröße um den Faktor `3x–10x` durch Navigationsleisten, Inline-SVGs und `<script>`-Tags — und all das wird in jeder nachfolgenden Runde erneut abgespielt.
- **`scrapeOptions` innerhalb von `firecrawl_search`:** Firecrawls eigenes Schema warnt davor, dass das Aktivieren von `scrapeOptions` bei einer Suche vollständige Seiteninhalte für **jeden** SERP-Treffer abruft und abrechnet — wodurch eine einzige Suchanfrage 5–10 komplette Webseiten in den Chatverlauf stopft.
- **Unbegrenztes `firecrawl_crawl`:** Das Crawlen eines Dokumentationsbaums ohne enge Werte für `limit` und `maxDiscoveryDepth` zieht Dutzende Markdown-Seiten ins Kontextfenster.

**Serverseitige Retention vs. Client-Leitplanken:** Das `outputSchema` von `firecrawl_scrape` dokumentiert eine serverseitige `inlineTokenBudget`-Steuerung (`delivery: "retained"` mit einer `workspaceId`, wenn Payloads das Inline-Budget überschreiten). Dennoch passieren regelmäßig Inline-Antworten von `10KB–50KB` und schaukeln sich über mehrere Runden hoch. Erzwingen Sie `onlyMainContent: true`, `formats: ["markdown"]`, lassen Sie `scrapeOptions` bei der ersten `firecrawl_search`-Triage weg und kombinieren Sie dies mit der `16KB`-Leitplanke von `hardfence` oder mit `Terse` bei strukturierten Suchvertikalen.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion für Web-Extraktion & Recherche

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse bei `firecrawl-mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Schicht 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` Proxy-Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + serverseitige Regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** Vorab-Reduktion | Berücksichtigt `anthropic/alwaysLoad` in Claude-Ökosystemen, bietet aber null Schutz in Cursor/Codex CLI/Antigravity und `0` Schicht-2-Crawl-Kompression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Schicht 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; abstimmbare Kompression + optional `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Erfordert kompilierte native Bindings; `--shrinkfit` deckelt Seiten >20k chars, liefert aber keine Offline-`token-autopsy`-Abrechnungsforensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Schicht 1: Schemas + Sicherheit | MIT; kompiliertes Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe Vorab-BM25-Einsparung (umgeht 40/128-Limits) | Guter TPA-Schutz beim Mischen von Web-Scrapern mit nicht vertrauenswürdigen MCPs, aber Daemon-Setup ist schwergewichtiger; keine verlustfreie Schicht-2-JSON-Kompression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Schicht 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces mit Pro-Tool-Schaltern & Metadaten-Overrides | Abhängig von Workspace-Aufteilung | Ermöglicht manuelles Abschalten der 5 Biomedizin-/Job-/Monitor-Cluster per GUI, benötigt aber Docker/DB und faltet aktive Schemas nicht pro Runde; Upstream nennt Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** | Schicht 2: Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-Payloads; **40 %–80 %+** auf ausführlichem JSON | **0 %** Schicht-1-Reduktion (belässt die `52.954`-Token-Steuer in Runde 1); stark bei JSON-Suchlisten (`jobs_search`, `people_company_search`), geringer Gewinn bei Fließtext-Markdown |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT; reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde), `<0,2ms` BM25, `minify_tool_schema()`, `16KB`-Limit + `token-autopsy` | **`99,3 %`** auf Firecrawl (`52.954 → 387`); **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`) | **Nur `stdio`** (keine Web UI, kein `HTTP` oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung kappt lange gescrapte Seiten ohne Paginierung/Retry |

---

## 60-Sekunden-CLI-Selbsttest & Szenario-Entscheidungsleitfaden

Prüfen Sie offline, ob das `52.954`-Token-Schema von `firecrawl-mcp` oder große `firecrawl_scrape`- / `firecrawl_search`-Antworten Ihre API-Kosten treiben:

```bash
# 1. Turn-1-Schema-Steuer von Firecrawl offline messen (0 Netzwerkaufrufe durch hardfence)
uvx hardfence mcp-audit

# 2. 7 Tage historischer Sitzungskosten zuordnen (Schema-Steuer vs. Crawl-Payload-Replay)
uvx hardfence autopsy --days 7

# 3. Alle 39 Firecrawl-Tools hinter dem 387-Token-Mikrokernel falten (reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungsleitfaden
1. **Einsatz von Firecrawl in Cursor, Codex CLI, Antigravity oder Multi-Server-Stacks:** Wickeln Sie `firecrawl-mcp` in **`hardfence mcp-diet`** (`52.954 → 387` Tokens/Runde, **`-99,3 %`**) oder **`mcp-compressor`** ein. Das entfernt sofort die `22.865` Tokens an `outputSchema` aus Runde 1 und hält `firecrawl` neben `playwright` (`25` Tools, `6.049` Tokens), `chrome-devtools` (`33` Tools, `9.165` Tokens) oder `github` (`158` Tools, `48.589` Tokens) verfügbar, ohne Tool-Limits zu reißen.
2. **Intensive JSON-Vertikalabfragen (`jobs_search`, `shopping_search`, `people_company_search`):** Stapeln Sie **Terse** unter Ihrem Schicht-1-Falter, damit sich wiederholende JSON-Ergebnisdatensätze um `40 %–80 %+` schrumpfen, ohne Felder durch die `16KB`-Kürzung zu verlieren.
3. **Interaktive JS-lastige SPAs mit DOM-Klicks, Auth-Status oder Live-Debugging:** Nutzen Sie [Playwright MCP](../tools/playwright.md) (`25` Tools / `6.049` Tokens) oder [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` Tools / `9.165` Tokens) statt der Cloud-Scraping-Tools von Firecrawl.
4. **Reine Claude-Code-Teams:** Aktivieren Sie **Anthropic Tool Search (`defer_loading: true`)**, das nativ mit den `anthropic/alwaysLoad`-Annotationen von Firecrawl zusammenspielt.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kommt `firecrawl-mcp` auf durchschnittlich 1.358 Tokens pro Tool (`52.954` gesamt über 39 Tools) — sogar mehr als `cua-driver`?
Firecrawl bündelt fünf separate Produktvertikalen (Core Scraping/Crawling, Alexandria-Bibliothek, Monitors/Jobs, biomedizinische/akademische Recherche sowie Personen-/Job-/Shopping-Suche) und hängt ausführliche `outputSchema`-Definitionen an **alle `39/39` Tools** (`22.865` Tokens = `43,2 %` des Gesamtgewichts), ergänzt durch `8.569` Tokens `description`-Prosa. Zum Vergleich: `CUA Driver MCP` trägt `outputSchema` nur auf `34/63` Tools (`1.002` Tokens im Schnitt), und [GitHub MCP](../tools/github.md) liegt bei lediglich `308` Tokens pro Tool über `158` Tools hinweg.

### 2. Warum kostet `firecrawl_research_lookup_protein` 2.987 Tokens, obwohl es nur zwei Argumente (`protein` und `organism`) entgegennimmt?
Sein Eingabeschema ist winzig, doch allein sein `outputSchema` verschlingt **`2.246` Tokens** und seine `description` weitere **`450` Tokens**. Da `minify_tool_schema()` `outputSchema` entfernt und Docstrings kürzt, schrumpft dieses einzelne Tool um **`94,5 %`** (`2.987 → 164` Tokens) — und das Falten hinter `mcp-diet` entfernt es komplett aus Runde 1 (`387` Tokens pro Runde für alle `39` Tools).

### 3. Schützt die `anthropic/alwaysLoad`-Metadaten-Markierung von Firecrawl Nutzer von Cursor, Codex CLI oder Antigravity vor der 52.954-Token-Steuer in Runde 1?
Nein. `_meta: {"anthropic/alwaysLoad": true}` (gesetzt bei `firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search` und `alexandria_library_read`) ist ein Anthropic-spezifischer Client-Hinweis. Standard-`stdio`-MCP-Clients außerhalb der nativen Tool-Search-Laufzeit von Anthropic ignorieren `_meta` und injizieren alle `39` Tools (`52.954` Tokens) in Runde 1.

### 4. Wie dämmen `onlyMainContent`, der Verzicht auf `scrapeOptions` in `firecrawl_search` und die `16KB`-Leitplanke von `hardfence mcp-diet` den Schicht-2-Web-Crawl-Bloat ein?
Das Setzen von `onlyMainContent: true` mit `formats: ["markdown"]` entfernt HTML-Chrome, Navigationsleisten und Skripte, bevor sie in den Gesprächsverlauf gelangen; das Weglassen von `scrapeOptions` bei initialen `firecrawl_search`-Aufrufen verhindert das Nachladen von 5–10 vollständigen Webseiten pro Suchanfrage; und die deterministische `16KB`-Antwort-Leitplanke von `hardfence mcp-diet` fängt ausufernde `firecrawl_crawl`- oder ungefilterte Seiten-Dumps ab, bevor sie über Folgerunden hinweg eskalieren.

---

## Verwandte Benchmarks
- [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token-Benchmark](../tools/playwright.md) (`25` Tools = `6.049` Tokens/Runde)
- [Chrome DevTools MCP Token-Benchmark](../tools/chrome-devtools.md) (`33` Tools = `9.165` Tokens/Runde)
- [GitHub MCP Token-Benchmark](../tools/github.md) (`158` Tools = `48.589` Tokens/Runde)
