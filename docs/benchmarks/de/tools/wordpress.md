# WordPress MCP Token-Benchmark (`docdyhr/mcp-wordpress`): 73 flache REST-Tools vs. 3-Meta-Tool-Adapter & 96,3 % weniger aus 10.384 Tokens

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [简体中文](../../zh-CN/tools/wordpress.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtvergleich](../roundups/50-mcp-token-benchmark.md) | [Daten- & Office-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier Kompression.

Kaum ein anderes CMS-Ökosystem verdeutlicht die grundlegende Architektur-Weggabelung von MCP-Servern so klar wie WordPress. In einer **Öffentlichen Repository-Schema-Extraktion** von `docdyhr/mcp-wordpress` (`mcp-wordpress@4.2.20`) entstehen durch das Bereitstellen jedes WordPress-REST-Endpunkts als eigenes flaches Tool **73 Tools** mit zusammen **10.384 Tokens pro Runde** – obwohl das einzelne Tool mit durchschnittlich `142` Tokens pro Tool vergleichsweise schlank ausfällt.

Da diese `73` Tools keine ausufernden mehrseitigen Docstrings mitführen, bewirkt einfaches Schema-Verkleinern per `minify_tool_schema()` kaum etwas (`10.384` → `8.623` Tokens, **-17,0 %**). Um die Rechnung in Runde 1 wirklich zu senken, ist strukturelles Falten nötig: entweder der Wechsel auf eine Architektur wie WordPress' offiziellen GPL-2.0-Adapter `WordPress/mcp-adapter` (mit nur **3 Meta-Tools**) oder das Vorschalten von `hardfence mcp-diet` vor `docdyhr/mcp-wordpress`, was die Startlast auf **387 Tokens pro Runde** drückt (**-96,3 %**).

---

## Datenquelle & quantitative Zusammenfassung

| Kennzahl | Extrahierter Wert | Beleg & Methodische Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Statische Extraktion aus veröffentlichtem Repository & npm-Build-Artefakten |
| **Ziel-Repository** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress` (`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`, `mcp-wordpress@4.2.20` `dist/tools/index.js`) |
| **Bereitgestellte Tools** | `73` | Flacher REST-Endpunkt-pro-Tool-Katalog (überschreitet Cursors 40-Tool-Obergrenze) |
| **Roh-Schema-Tokens am Start** | `10.384` Tokens/Runde | `2.584` Top-Level-`description` + `6.405` `inputSchema` + `9` `title`-Metadatenfelder |
| **Durchschnitt pro Tool** | `142` Tokens | Niedrige Einzelgröße, hoher kumulativer **Tool-Wildwuchs** über 73 Endpunkte |
| **Minimierte Schema-Tokens** | `8.623` Tokens/Runde | Nur `-17,0 %` über `minify_tool_schema()` – belegt, dass Kürzen allein Wildwuchs nicht löst |
| **Gefaltete Tokens (`mcp-diet`)** | **`387`** Tokens/Runde | **96,3 % Reduktion** über den `mcp_discover` + `mcp_invoke` Mikro-Kernel |
| **Primäre Bloat-Treiber** | `Redundant enums`, `Tool sprawl` | 73 flache REST-Endpunkte + wiederholte Beitrags-/Seiten-/Kommentarstatus-Enums |

---

## Warum 73 flache WordPress-Tools der Textkürzung widerstehen (Ebene-1-Analyse)

Anders als dokumentationslastige Server wie [Shopify Dev MCP](./shopify.md) (bei dem `minify_tool_schema()` `76,4 %` Prosa-Bloat entfernt) leidet `docdyhr/mcp-wordpress` unter **horizontalem Tool-Wildwuchs**:

1. **Fragmentierung in einen Tool-Eintrag pro REST-Endpunkt (`73` Tools):** Der Katalog in `dist/tools/index.js` teilt die WordPress-Administration in `11` `wp_seo_*`-Tools, `6` `wp_performance_*`-Tools, `7` `wp_list_*`-Tools, `6` Beitrags-Tools, `7` Kommentar-Tools, `6` Seiten-Tools, `6` Benutzer-Tools, `5` Medien-Tools, `5` Kategorie-Tools, `5` Schlagwort-Tools, `4` Cache-Tools, `3` Auth-Tools und `3` Application-Password-Tools. Über `178` Eigenschaften (`max depth 5`) entfallen `6.405` Tokens (`61,7 %`) auf `inputSchema`, während Beschreibungen nur `2.584` Tokens (`24,9 %`) belegen.
2. **Wiederholte Status- & Rollen-Enums (`15` Enums, `70` Werte):** `wp_create_post`, `wp_update_post`, `wp_list_posts` und parallele Seiten-/Kommentar-Endpunkte deklarieren immer wieder dieselben WordPress-Status-Enums (`publish`, `draft`, `pending`, `private`, `future`).
3. **Warum bloßes Textkürzen scheitert (nur `-17,0 %`) und 73 Tools IDE-Limits sprengen:** Das Entfernen von Fließtext aus 73 ohnehin knappen Tools lässt `8.623` strukturelle Tokens zurück – immer noch zu groß und weiterhin **über Cursors hartem 40-Tool-Limit** (`73 > 40`). Erst Meta-Tool-Faltung (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` oder `defer_loading`) löst Token-Last und Tool-Anzahl-Begrenzung gleichzeitig.
4. **Architekturkontrast zu `WordPress/mcp-adapter`:** Der offizielle `WordPress/mcp-adapter` (GPL-2.0) vermeidet flachen REST-Wildwuchs konsequent, indem er lediglich **3 Discovery-/Ausführungs-Meta-Tools** bereitstellt (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) – genau jenes Meta-Tool-Muster, das `mcp-diet` extern für jeden `stdio`-MCP-Server nachrüstet.

### Die 5 schwersten Tools in `docdyhr/mcp-wordpress`

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Bloat-Treiber |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | Beitragsfelder + wiederholte `status`/`comment_status`/`ping_status`-Enums |
| `wp_update_post` | `581` | `367` | Spiegelt `wp_create_post`-Schema + Beitrags-`id`-Adressierung & Taxonomie-Arrays |
| `wp_list_posts` | `456` | `282` | Paginierung, Datumsbereich, Autor-/Kategorie-/Tag-Filter & Sortier-Enums |
| `wp_list_users` | `271` | `120` | Rollen-/Kontextfilter ohne `per_page`/`page`-Paginierungsfelder |
| `wp_switch_auth_method` | `265` | `229` | Multi-Auth-Umschaltschema (`app-password`, `jwt`, `cookie` usw.) |

---

## Ebene-2-Kostenrisiko: Fehlende Paginierung & gerendertes Gutenberg-HTML

Selbst nachdem das `10.384`-Token-Schema auf `387` Tokens gefaltet wurde, kann **Ebene 2 (`tools/call`-Antwortvolumen)** eine WordPress-Redaktionssitzung schnell überfluten:

- **19 Lese-/Listen-Tools ohne `per_page`/`page`-Paginierung im Schema:** Insbesondere Tools wie `wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_get_page_revisions` und `wp_seo_site_audit` besitzen keinerlei `per_page`- oder `page`-Begrenzung in ihrem `inputSchema`. Auf gewachsenen Websites mit Dutzenden Plugins, Hunderten Nutzerkonten oder tiefen Revisionshistorien liefert ein einzelner Aufruf ein unbegrenztes JSON-Array.
- **Gerendertes HTML + Gutenberg-Blöcke (`wp_list_posts`, `wp_get_post`, `wp_get_post_revisions`):** WordPress-REST-Objekte geben sowohl rohe als auch gerenderte HTML-Felder (`content.rendered`, `excerpt.rendered`), ausführliche `<!-- wp:paragraph -->`-Gutenberg-Blockkommentare, Yoast-/SEO-Metablocks und `_links`-HAL-Hypermedia-Arrays bei jedem Beitrag zurück.
- **Prompt-Cache-Verfall bei Veröffentlichungsvorschauen:** Der Wechsel zwischen WordPress-Admin-Prüfungen, CSS-Anpassungen oder Plugin-Debugging überschreitet regelmäßig die 5-Minuten-Prompt-Cache-TTL, sodass jede ungekürzte REST-Antwort im Gesprächsverlauf erneut voll abgerechnet wird.

### Praktische Ebene-2-Schutzmaßnahmen für WordPress MCP

1. **`per_page` stets eng begrenzen (z. B. `5`–`10`) und nach `status` filtern:** Halten Sie `per_page` bei `wp_list_posts` und anderen paginierten Endpunkten klein, statt Standardpakete von 10–100 Beiträgen zu ziehen.
2. **Vollständige Site-Audits und Revisions-Dumps mitten in der Bearbeitung vermeiden:** Nutzen Sie `wp_get_post_revisions`, `wp_search_site` und `wp_seo_site_audit` nur als gezielte Diagnose und nicht als Routine-Vorprüfung.
3. **`WordPress/mcp-adapter` vs. `mcp-diet` + `Terse` abwägen:** Unterstützt Ihr Stack die Abilities API von WordPress 6.8+ über `WordPress/mcp-adapter` (GPL-2.0), erhalten Sie 3-Meta-Tool-Discovery nativ; nutzen Sie `docdyhr/mcp-wordpress` über `stdio`, schalten Sie `hardfence mcp-diet` vor (`10.384 → 387` Tokens + `>16KB`-Kürzungsleitplanke) und ergänzen Sie optional **Terse** beim Massenlesen strukturierter Beitragsarrays.

---

## 6 MCP-Token-Reduktionstools für WordPress-Workflows im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Claude API & Claude Code | ~85 % Reduktion am Start | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware bei reinen Claude-WordPress-Redaktionsabläufen |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70 %–97 % Reduktion am Start | Rust-Kern; Python-/TS-/Rust-CLI | Stark beim Brückenbau zwischen lokalen Tools und Remote-HTTP-/OAuth-Endpunkten |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | Umgeht Cursors 40-Tool-Grenze sauber + TPA-Sicherheitsquarantäne |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Node.js + Docker Compose + Web GUI | Trennt `"WordPress CMS"`-Server über GUI-Workspaces von Coding-Tools |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ bei ausführlichem JSON (59,1 % GitHub-API) | Python `terse-mcp` als transparenter Proxy | Dedupliziert repetitive WordPress-REST-JSON-Schlüssel; senkt die 73-Tool-Anzahl **nicht** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **96,3 %** bei WordPress (`10.384 → 387`); **99,6 %** bei 5-Server-Basis (`193` Tools, `99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Deps | Faltet 73 Tools unter Cursors 40-Tool-Grenze (`387` Tokens) + `>16KB`-Kürzungsschutz |

### Ehrliche architektonische Kompromisse von `hardfence` bei WordPress

- **Setzt `stdio`-Transport und Python `3.11+` voraus:** `hardfence mcp-diet` umschließt lokale `stdio`-Server wie `npx -y mcp-wordpress` reibungslos, bietet aber weder eine Web UI noch einen Remote-Streamable-HTTP-/OAuth-Proxy für teamweit gehostetes WordPress MCP. Nutzen Sie für Remote-HTTP-Endpunkte **Atlassian `mcp-compressor`**, **`mcpproxy-go`** oder **MetaMCP**.
- **Harte `>16KB`-Kürzung statt verlustfreier Serialisierung:** Wenn `wp_list_posts` oder `wp_get_post_revisions` mehr als `16KB` Gutenberg-HTML zurückliefert, kürzt `hardfence` mit Paginierungshinweisen, statt JSON-Schlüssel verlustfrei wie **Terse** zu falten.

---

## 60-Sekunden-Selbst-Audit & Konfigurations-Playbook

```bash
# 1. Prüfen, ob die 73 WordPress-Tools Ihr Turn-1-Budget oder das 40-Tool-Limit sprengen
uvx hardfence mcp-audit

# 2. 7-Tage-Transkripte auf Cache-Abbrüche oder unpaginierte wp_list_*-Dumps prüfen
uvx hardfence autopsy --days 7
```

- **Publishing- & E-Commerce-Stack:** Das gemeinsame Einbinden von `docdyhr/mcp-wordpress` (`10.384` Tokens) mit [Shopify Dev MCP](./shopify.md) (`7.459` Tokens) und [Stripe MCP](./stripe.md) (`6.357` Tokens) innerhalb von `mcp-diet` schrumpft `100` Upstream-Tools (`24.200` Tokens) auf **2 Mikro-Kernel-Tools (`387` Tokens pro Runde)**.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum spart reine Schema-Textkürzung bei `docdyhr/mcp-wordpress` nur 17,0 %?
Weil jedes seiner `73` REST-Tools im Schnitt ohnehin nur `142` Tokens belegt (`2.584` Beschreibungs-Tokens über alle 73 Tools hinweg). Selbst ohne Fließtext verbleiben `8.623` Tokens an strukturellen REST-Parametern – daher ist **Tool-Faltung** (`10.384 → 387`, **-96,3 %**) oder ein 3-Meta-Tool-Serverdesign (`WordPress/mcp-adapter`) unverzichtbar.

### 2. Überschreitet `docdyhr/mcp-wordpress` das 40-Tool-Limit von Cursor?
Ja. Das direkte Bereitstellen von `73` aktiven Tools sprengt Cursors 40-Tool-Obergrenze, sofern Sie Tool-Gruppen nicht manuell deaktivieren oder den Server hinter einen BM25-Faltungs-Proxy (`hardfence mcp-diet`, `mcpproxy-go` oder Atlassian `mcp-compressor`) legen, der dem Client lediglich 2–5 Meta-Tools präsentiert.

### 3. Wie schlägt sich `docdyhr/mcp-wordpress` im Vergleich zum offiziellen `WordPress/mcp-adapter`?
`docdyhr/mcp-wordpress` bildet WordPress-REST-Endpunkte direkt auf `73` flache Tools (`10.384` Tokens) ab, was per npm (`mcp-wordpress@4.2.20`) schnell eingerichtet ist, aber die Ebene 1 stark belastet. Der offizielle `WordPress/mcp-adapter` (GPL-2.0) setzt auf **3 Meta-Tools** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) und ermöglicht damit progressive Discovery direkt in WordPress.

### 4. Welche WordPress-MCP-Tools lösen die schlimmsten Ebene-2-Kontextexplosionen aus?
Achten Sie besonders auf die `19` Lese-Tools ohne `per_page`/`page`-Limits (`wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_seo_site_audit`) sowie auf unpaginierte `wp_list_posts`-Abfragen mit gerendertem HTML und Gutenberg-Blockkommentaren.

---

## Verwandte Benchmarks & Navigation

- [Deutscher Benchmark-Index](../index.md)
- [50-MCP-Tools-Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Tools: [Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
