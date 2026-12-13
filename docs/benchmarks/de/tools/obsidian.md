# Obsidian MCP Token-Benchmark: 2.714 Roh-Tokens, JsonLogic-Prosa-Bloat & Vault-Leitplanken

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [简体中文](../../zh-CN/tools/obsidian.md) | [Deutscher Benchmark-Index](../index.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier Kompression.

`mcp-obsidian` ist der schlankeste spezialisierte Wissensdatenbank-Server in diesem Benchmark: **15 Tools** mit zusammen **2.714 Tokens pro Runde**, was im Schnitt nur **181 Tokens pro Tool** entspricht. Dennoch offenbart die Detailanalyse ein klassisches MCP-Anti-Pattern – fast **ein Drittel (30,7 %)** des Schemas besteht aus erklärender Prosa, darunter ein einzelner JsonLogic- + `glob`-Tutorial-Docstring, der `obsidian_complex_search` auf **575 Tokens** aufbläht, bevor er minimiert auf **73** schrumpft. Gleichzeitig stellen Vault-weite Datei-Dumps auf Ebene 2 ein weitaus größeres Risiko dar als das Schema der ersten Runde selbst.

---

## Datenquelle & Basis-Messwerte

| Kennzahl | Messwert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | `mcp_probe.probe_server`: `OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **Bereitgestellte Tools** | **15** | Vollständiges `obsidian_*`-Toolset der Local REST API |
| **Roh-Schema-Umfang (Ebene 1)** | **2.714 Tokens / Runde** | Im Durchschnitt **181 Tokens / Tool** (schlankster getesteter KB-Server) |
| **Minimierter Schema-Umfang** | **1.789 Tokens / Runde** | **-34,1 %** Reduktion vor allem durch Entfernen langer Docstrings (`minify_tool_schema()`) |
| **Gefalteter Umfang (`mcp-diet`)** | **387 Tokens / Runde** | **85,7 %** Ebene-1-Reduktion (spart `2.327` Tokens/Runde) |
| **Primäres Bloat-Tag** | `Verbose prose` | `832` von `2.714` Tokens (**30,7 %**) stecken in `description`-Texten |

---

## Ebene-1-Schema-Diagnose: Warum `obsidian_complex_search` minimiert um 87,3 % fällt

Der Vergleich zwischen `mcp-obsidian` und OpenAPI-lastigen Adaptern wie [Notion MCP](../tools/notion.md) (`23.921` Tokens, 93,8 % im `inputSchema`) zeigt, wie stark sich Schema-Bloat zwischen Wissens-Servern unterscheidet:

- **Prosa dominiert die schwersten Tools:** Über alle 15 Tools hinweg belegt `inputSchema` `1.552` Tokens (max. Tiefe 4, lediglich 5 Enum-Blöcke / 18 Werte) ganz ohne `outputSchema`- oder `_meta`-Wrapper-Rauschen. Stattdessen liegen `832` Tokens (**30,7 %**) in `description`-Strings.
- **Der Ausreißer `obsidian_complex_search`:** `obsidian_complex_search` beansprucht allein **575 Roh-Tokens** (21,2 % des gesamten Servers), weil seine Beschreibung ein ~301 Tokens langes Handbuch für JsonLogic-`var`/`glob`-Operatoren samt Beispielen einbettet. Sobald `minify_tool_schema()` von `hardfence` unnötige Prosa entfernt, stürzt `obsidian_complex_search` von **575 → 73 Tokens (-87,3 %)**.

### Die 5 schwersten Tools in `mcp-obsidian`

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Treiber |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | Lange JsonLogic- + `glob`-Syntaxanleitung in `description` |
| `obsidian_patch_content` | **352** | 228 | Enums für Überschrift/Block/Frontmatter-Ziele und Einfüge-Flags |
| `obsidian_search_by_tag` | **215** | 111 | Erklärung der Tag-Suchsyntax plus optionale Limit-/Formathinweise |
| `obsidian_put_content` | **200** | 118 | Überschreibungssemantik und Pfadnormalisierung im Docstring |
| `obsidian_get_periodic_note` | **184** | 147 | Perioden-Enum (`daily`, `weekly`, `monthly`, `quarterly`, `yearly`) & Metadaten-Schalter |

*(Kompakte Lese-Tools wie `obsidian_list_files_in_vault` mit `59` Tokens und `obsidian_get_file_contents` mit `89` Tokens bleiben klein und sauber.)*

---

## Ebene-2-Risiken durch aufgeblähte Antworten (`tools/call`)

Für Obsidian-Nutzer sind **Laufzeitantworten auf Ebene 2 der eigentliche Kontextkiller** – oft um Größenordnungen schwerer als das `2.714`-Token-Schema der ersten Runde:

1. **Unbegrenzte Vault-Listen (`obsidian_list_files_in_vault`):** Persönliche oder Team-Vaults umfassen schnell **2.000–10.000+ Markdown-Notizen**, Excalidraw-Canvases und Anhänge. Ein Aufruf von `obsidian_list_files_in_vault` kippt das gesamte Dateipfad-Array in Runde 2 in die Konversationshistorie und wiederholt es in jeder folgenden Runde.
2. **Mehrfach-Notiz-Verkettung (`obsidian_batch_get_file_contents`):** Das gebündelte Abrufen von 10–20 Notizen hängt vollständige Markdown-Texte samt YAML-Frontmatter, eingebetteten Base64-/Wikilink-Blöcken und Dataview-Tabellen zu einer einzigen `30KB–100KB+`-Nutzlast zusammen.

**Praktische Ebene-2-Schutzmaßnahmen:**
- Nutzen Sie `obsidian_list_files_in_dir` mit einem konkreten Ordner (`dirpath`) statt `obsidian_list_files_in_vault`.
- Prüfen Sie `obsidian_get_frontmatter` oder `obsidian_simple_search`-Snippets, *bevor* Sie `obsidian_batch_get_file_contents` aufrufen.
- Verlassen Sie sich auf die deterministische **`>16KB`-Kürzungsleitplanke von `mcp-diet`**, damit eine versehentliche Gesamtliste des Vaults niemals Ihr Sitzungs-Kontextfenster sprengt.

---

## 6 Lösungen zur MCP-Token-Reduktion im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Anthropic API & Claude Code | ~85 % weniger Start-Schemas | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware innerhalb des Claude-Ökosystems |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70–97 % weniger Start-Schemas | Rust-Kern; Python-/TS-/Rust-Pakete + CLI | Mehrstufige Kompression + `--shrinkfit` (>20k Zeichen) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | Tool-Poisoning-Attack-(TPA)-Quarantäne & SARIF-Prüfungen |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Docker-/Node.js-Gateway + DB + Web GUI | Trennt PKM-/Schreib-Server visuell von Coding-Stacks |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40–80 %+ bei ausführlichen JSON-Ausgaben | Python `terse-mcp` als transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung für JSON-/Sucharrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **85,7 %** bei Obsidian (`2.714 → 387` Tokens/Runde) | Reine Python-3.11+-Stdlib, 0 externe Deps | Abhängigkeitsfreie `<0,2 ms` BM25-Faltung + `16KB`-Vault-Leitplanke + `token-autopsy` |

### Kompromisse beim Einsatz mit `mcp-obsidian`

- **Anthropic Tool Search (`defer_loading`):** Funktioniert nahtlos, solange Sie Ihren Vault ausschließlich in Claude Code nutzen; allerdings fehlt die Portabilität zu Cursor oder Codex CLI ebenso wie ein `16KB`-Schutz gegen riesige Vault-Listen.
- **Atlassian `mcp-compressor`:** Starke plattformübergreifende Wahl, deren `--shrinkfit`-Flag Notiz-Dumps über 20.000 Zeichen gut abfängt (insbesondere wenn Sie zusätzlich Remote-HTTP-Server anbinden).
- **`mcpproxy-go`:** Sinnvoll, wenn `mcp-obsidian` Teil eines großen, gemischten `.mcp.json`-Katalogs ist und Sie TPA-Quarantäne wünschen; für einen rein lokalen Vault-Workflow kann ein Go-Daemon jedoch schwergewichtig wirken.
- **MetaMCP:** Saubere Methode, einen Workspace `"Obsidian Writing"` beim Programmieren abzuschalten – innerhalb dieses aktiven Workspaces bleiben jedoch alle `2.714` Tokens ohne Lazy Discovery geladen.
- **Terse:** Begrenzter Effekt auf rohen Markdown-Notiztext (`obsidian_get_file_contents`), deutlich stärker auf strukturierten `obsidian_simple_search`- / `obsidian_list_files_in_vault`-JSON-Arrays; lässt alle `2.714` Ebene-1-Schema-Tokens unangetastet, sofern nicht hinter einem Ebene-1-Falter geschaltet.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet `mcp-obsidian` (`2.714 → 387`, **85,7 %**) neben schwereren Servern in den gemeinsamen Mikro-Kernel und verhindert übermäßige Vault-Listen über die `>16KB`-Kürzungsleitplanke. **Ehrliche Kompromisse:** derzeit ausschließlich `stdio` (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), setzt **Python 3.11+** voraus und kürzt Antworten über `16KB` hart mit Paginierungshinweisen statt verlustfreier Kodierung à la Terse.

---

## 60-Sekunden-CLI-Selbst-Audit & Playbook

Messen Sie das tatsächliche Start-Schema-Gewicht von Obsidian plus parallel geladenen Servern offline:

```bash
uvx hardfence mcp-audit
```

Prüfen Sie, ob vergangene Sitzungen mehr Tokens durch vorab geladene Schemas oder durch Wiederholungen von `obsidian_batch_get_file_contents` verbrannt haben:

```bash
uvx hardfence autopsy --days 7
```

- **`mcp-obsidian` allein im Einsatz?** `2.714` Tokens sind vergleichsweise leicht; legen Sie den Schwerpunkt auf Ebene-2-Disziplin (`dirpath`-Eingrenzung, `obsidian_get_frontmatter`-Vorschauen und `>16KB`-Limits).
- **Parallel zu Coding-, Browser- oder NLE-Servern aktiv?** Falten Sie den gesamten `.mcp.json`-Stack mit `mcp-diet` (`387` Tokens/Runde) oder `defer_loading`, sodass inaktive Obsidian-Tools null zusätzliche Tokens in Runde 1 kosten.

---

## Häufig gestellte Fragen (FAQ)

### 1. Lohnt sich das Falten von `mcp-obsidian` bei nur 2.714 Tokens überhaupt?
Völlig isoliert betrachtet sind `2.714` Tokens im Vergleich zu [Notion MCP](../tools/notion.md) (`23.921` Tokens) oder [Google Drive MCP](../tools/google-drive.md) (`42.764` Tokens) gut handhabbar. Die meisten PKM-Nutzer halten Obsidian jedoch parallel zu Coding-, Browser- und Memory-Servern aktiv – das Einbinden in einen gemeinsamen **387-Token**-`mcp-diet`-Proxy eliminiert 100 % der marginalen Turn-1-Kosten und ergänzt eine wichtige `16KB`-Schranke gegen riesige Vault-Listen.

### 2. Warum schrumpft `obsidian_complex_search` beim Minimieren von 575 auf 73 Tokens?
Fast sein gesamter Umfang stammt aus einer ~301 Tokens langen Prosa-Erklärung für JsonLogic- und `glob`-Operatoren in `description`. Sobald `hardfence` ausführliche Beispiele und `description` kürzt, bleibt nur die kompakte 73-Token-Struktursignatur übrig.

### 3. Welches Obsidian-MCP-Tool verursacht die schlimmsten Kontextspitzen mitten in einer Sitzung?
`obsidian_list_files_in_vault` bei großen Vaults (Tausende Pfade) sowie `obsidian_batch_get_file_contents`, wenn Dutzende vollständige Markdown-Notizen auf einmal geladen werden. Schränken Sie Abfragen stets auf Unterordner (`obsidian_list_files_in_dir`) ein und prüfen Sie zuerst das Frontmatter.

### 4. Wie schneidet `mcp-obsidian` bei der Token-Effizienz im Vergleich zu `gbrain` ab?
`mcp-obsidian` benötigt in Runde 1 insgesamt `2.714` Tokens über `15` Tools. Im direkten Vergleich liegt [GBrain MCP](../tools/gbrain.md) bei `3.471` Tokens über `9` Tools – vor allem weil Obsidian einfache Markdown-Pfade und Texte übergibt, statt tief verschachtelter `parameters`-Bäume für Entitäten und Aussagen (`85,4 %` des Volumens von GBrain).

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Gesamttabelle:** [50 MCP-Tools im realen Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Sammelbericht:** [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Verwandte Wissens-Benchmarks:** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **Verzeichnis:** [Deutscher Benchmark-Index](../index.md)
