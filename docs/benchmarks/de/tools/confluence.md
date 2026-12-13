# Confluence MCP Token-Benchmark: 13.784 Tokens, FastMCP-Metadatenrauschen & `mcp-compressor` vs. `mcp-diet`

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [简体中文](../../zh-CN/tools/confluence.md) | [Deutscher Benchmark-Index](../index.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier Kompression.

Wird `sooperset/mcp-atlassian` mit Confluence-Zugangsdaten gestartet, registriert der Server **35 `confluence_*`-Tools**, die in Runde 1 **13.784 Tokens pro Runde** belegen – und schaltet man im selben Server zusätzlich Jira frei, springt die Gesamtlast auf **98 Tools (36.274 Tokens pro Runde)**. Die Zerlegung der Live-Ausgabe von `tools/list` deckt einen markanten FastMCP-Kostentreiber auf: Beinahe **20 % (`2.737` Tokens)** der gesamten Confluence-Nutzlast bestehen aus reinem Wrapper- und Protokoll-Overhead (`outputSchema`, `_meta`, `annotations`, `title`), noch bevor ein einziger Parameter beginnt.

---

## Datenquelle & Basis-Messwerte

| Kennzahl | Messwert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | `mcp_probe.probe_server`: `CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **Bereitgestellte Tools** | **35** | Confluence-only-Modus (`confluence_*`); kombiniertes Jira + Confluence erreicht 98 Tools (`36.274` Tokens) |
| **Roh-Schema-Umfang (Ebene 1)** | **13.784 Tokens / Runde** | Im Durchschnitt **394 Tokens / Tool** |
| **Minimierter Schema-Umfang** | **6.345 Tokens / Runde** | **-54,0 %** Reduktion durch Entfernen von Metadatenrauschen & Prosa (`minify_tool_schema()`) |
| **Gefalteter Umfang (`mcp-diet`)** | **387 Tokens / Runde** | **97,2 %** Ebene-1-Reduktion (spart `13.397` Tokens/Runde) |
| **Primäre Bloat-Tags** | `Verbose prose`, `Tool sprawl` | Plus `2.737` Tokens (**19,9 %**) in FastMCP-`outputSchema`/`_meta`/`annotations`/`title` |

---

## Ebene-1-Schema-Diagnose: 19,9 % FastMCP-Metadaten-Overhead + 35-Tool-Wildwuchs

Anders als OpenAPI-gebundenes [Notion MCP](../tools/notion.md) (`93,8 %` im `inputSchema`) verliert der Confluence-Server `sooperset/mcp-atlassian` allein durch `minify_tool_schema()` ganze **54,0 % seines Gewichts (`13.784 → 6.345` Tokens)** – denn fast die Hälfte seiner Startlast besteht aus nicht-strukturellen Metadaten und mehrabsätzigen Docstrings:

1. **`2.737` Tokens (19,9 %) FastMCP-Wrapper-Rauschen:** Über alle 35 Tools hinweg fügt FastMCP vier Nicht-Eingabefelder in jede Tool-Definition ein:
   - `outputSchema` (`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`): **`1.152` Tokens** nur für die Aussage, dass jedes Tool einen umhüllten String zurückgibt.
   - `_meta.fastmcp.tags`: **`855` Tokens** für interne Tag-Arrays.
   - `annotations`: **`556` Tokens** für Hinweis-Booleans.
   - `title`: **`174` Tokens** für doppelte Anzeigetitel.
2. **`2.109` Tokens Prosa + 35-Tool-Wildwuchs:** Top-Level-Beschreibungen belegen `2.109` Tokens, während `inputSchema` `7.679` Tokens einnimmt (max. Tiefe 4, 1 Enum / 5 Werte). Tools für Anhänge, Seitenberechtigungen, Kommentare, Inline-Kommentare, Vorlagen, Historie und Labels werden allesamt vorab geladen, selbst wenn Sie nur ein einzelnes Design-Dokument lesen möchten.
3. **Der Jira- + Confluence-Multiplikator:** Der gleichzeitige Betrieb von `mcp-atlassian` mit Jira und Confluence lädt `63 + 35 = 98` Tools (`36.274` Tokens/Runde) – fast das 2,5-Fache von Cursors 40-Tool-Obergrenze.

### Die 5 schwersten Tools in `sooperset/mcp-atlassian` (Confluence-Modus)

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Treiber |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | Hinweise zum Inhaltsformat, Eltern-/Space-Regeln sowie FastMCP-`outputSchema`/`_meta`-Wrapper |
| `confluence_update_page` | **818** | 474 | Warnungen zum Versionsinkrement, Minor-Edit-Flags & Storage-Format-Hinweise |
| `confluence_upload_attachment` | **785** | 277 | Multipart-/Dateipfad-Anweisungen & Metadaten-Overhead (`-64,7 %` wenn minimiert) |
| `confluence_get_attachments` | **699** | 244 | Paginierungs-/Filterbeschreibungen plus `outputSchema`- & `_meta`-Wrapper-Bloat |
| `confluence_search` | **644** | 165 | CQL-Syntaxbeispiele in Prosa (`-74,4 %`, sobald Docstrings & Metadaten entfernt werden) |

---

## Ebene-2-Risiken durch aufgeblähte Antworten (`tools/call`)

Confluence-Unternehmenswikis bergen erhebliche Ebene-2-Risiken, sobald Tools tatsächlich aufgerufen werden:

1. **XHTML-Storage-Format & Makro-Aufblähung (`confluence_get_page`):** Confluence-Seiten speichern komplexe Layouts, Jira-Issue-Listen-Makros, Status-Badges, breite HTML-Tabellen und Inline-Kommentarmarker im ausführlichen XHTML Storage Format. Eine einzige Architektur-RFC-Seite überschreitet regelmäßig `25KB–60KB`.
2. **Rekursive Baum- & Diff-Dumps (`confluence_get_space_page_tree`, `confluence_get_page_history`, `confluence_get_page_diff`):** Das Abrufen eines kompletten Space-Seitenbaums oder eines Multi-Revisions-Diffs flutet die Konversationshistorie mit Hunderten Seiten-IDs, Vorfahrenketten und rohen HTML-Diff-Blöcken.

**Praktische Ebene-2-Schutzmaßnahmen:**
- Übergeben Sie `include_content=false` bei Baum- oder Suchaufrufen, solange Sie noch Ziel-Seiten-IDs ermitteln.
- Paginieren Sie `confluence_get_attachments` und `confluence_get_comments` strikt und prüfen Sie `confluence_get_page_children` schrittweise statt ganzer Space-Bäume.
- Erzwingen Sie die `>16KB`-Kürzungsleitplanke von `mcp-diet` (oder Atlassian `mcp-compressor --shrinkfit` ab >20k Zeichen), damit makro-lastige XHTML-Seiten den Kontextverlauf nicht unbemerkt sprengen.

---

## 6 Lösungen zur MCP-Token-Reduktion im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Anthropic API & Claude Code | ~85 % weniger Start-Schemas | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware; erhält Claude-Prompt-Cache |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70–97 % weniger Start-Schemas | Rust-Kern; Python-/TS-/Rust-Pakete + CLI | Native Unterstützung für Streamable HTTP/OAuth + `--shrinkfit` (>20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | Tool-Poisoning-Attack-(TPA)-Quarantäne & SARIF-Scanning |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Docker-/Node.js-Gateway + DB + Web GUI | Trennt Atlassian-Wiki-Server von Coding-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40–80 %+ bei ausführlichen JSON-Ausgaben | Python `terse-mcp` als transparenter `stdio`-Proxy | Verlustfreie strukturelle Kompression für Such-/Anhang-JSON-Listen |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **97,2 %** bei Confluence (`13.784 → 387` Tokens/Runde) | Reine Python-3.11+-Stdlib, 0 externe Deps | Abhängigkeitsfreie `<0,2 ms` BM25-Faltung + `16KB`-Deckel + `token-autopsy` |

### `mcp-compressor` vs. `hardfence mcp-diet` für Confluence

Atlassian Labs hat `mcp-compressor` gezielt für ausufernde Enterprise-Kataloge wie Confluence und Jira entwickelt – entsprechend klar fällt die Abgrenzung aus:

- **Wählen Sie Atlassian `mcp-compressor`**, wenn Sie sich mit **Atlassian Cloud / Rovo über Remote Streamable HTTP, SSE oder OAuth** verbinden oder eine Rust-gestützte mehrstufige Beschreibungskompression samt wiederherstellbarer `--shrinkfit`-Kürzung (>20.000 Zeichen) über lokale wie entfernte Endpunkte wünschen.
- **Wählen Sie `hardfence` (`mcp-diet` + `token-autopsy`)**, wenn Sie `sooperset/mcp-atlassian` lokal über `stdio` betreiben, null externe Binärdateien oder Abhängigkeiten wünschen (reine Python-3.11+-Stdlib), **97,2 %** Faltung (`13.784 → 387` Tokens/Runde) neben Ihren übrigen lokalen MCPs benötigen und Offline-Forensik per `token-autopsy` zur Diagnose von Prompt-Cache-Abbrüchen wollen. **Ehrliche Kompromisse:** `mcp-diet` läuft derzeit ausschließlich über `stdio` (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy), setzt **Python 3.11+** voraus und erzwingt eine harte `>16KB`-Kürzungsleitplanke statt verlustfreier Kodierung à la Terse.
- **Die übrigen 4 Optionen:** **Anthropic Tool Search (`defer_loading`)** eignet sich für reine Claude-Nutzer; **`mcpproxy-go`** ergänzt TPA-Quarantäne bei gemischten Drittanbieter-Katalogen; **MetaMCP** hält Confluence per Web-GUI-Workspaces aus reinen Coding-Profilen heraus; **Terse** lässt sich nachgeschaltet einsetzen, wenn Sie große strukturierte CQL-Trefferarrays abfragen (wobei es JSON-Strukturen deutlich effektiver komprimiert als rohe XHTML-Textblöcke und alle `13.784` Ebene-1-Tokens für sich genommen unverändert lässt).

---

## 60-Sekunden-CLI-Selbst-Audit & Playbook

Messen Sie das Schema-Gewicht Ihrer lokalen `mcp-atlassian`-Konfiguration (Confluence allein oder kombiniert Jira + Confluence) offline:

```bash
uvx hardfence mcp-audit
```

Prüfen Sie historische Sitzungstranskripte auf Schema-Bloat in Runde 1 gegenüber `confluence_get_page`-XHTML-Replay-Spitzen:

```bash
uvx hardfence autopsy --days 7
```

1. **Ebene-1-Maßnahme:** Falten Sie `mcp-atlassian` über `mcp-diet` (`387` Tokens/Runde), `mcp-compressor` (für Streamable HTTP/OAuth) oder Claude `defer_loading`.
2. **Ebene-2-Maßnahme:** Setzen Sie bei Suchen und Seitenbäumen `include_content=false` und lassen Sie Antwortlimits (`16KB` oder `--shrinkfit`) beim Öffnen makro-reicher Seiten aktiv.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum spart `minify_tool_schema()` bei Confluence MCP 54,0 % (13.784 → 6.345), noch bevor Faltung greift?
`sooperset/mcp-atlassian` basiert auf FastMCP, das an alle 35 Tools `outputSchema` (`1.152` Tokens), `_meta.fastmcp.tags` (`855` Tokens), `annotations` (`556` Tokens) und `title` (`174` Tokens) anhängt – insgesamt **2.737 Tokens (19,9 %)** reines Wrapper-Rauschen – zuzüglich `2.109` Tokens instruktionaler Prosa. Das Falten über `mcp-diet` geht noch weiter und spart **97,2 %** bis hinunter auf **387 Tokens pro Runde**.

### 2. Was passiert, wenn ich in `mcp-atlassian` sowohl Confluence als auch Jira aktiviere?
Die Tool-Anzahl springt von 35 (`13.784` Tokens) auf **98 Tools (`36.274` Tokens/Runde)** und überschreitet damit Cursors 40-Tool-Obergrenze, sofern kein BM25-Faltungs-Proxy wie `mcp-diet`, `mcp-compressor` oder `mcpproxy-go` vorgeschaltet ist.

### 3. Sollte ich für Confluence Atlassian `mcp-compressor` oder `hardfence mcp-diet` einsetzen?
Nutzen Sie **`mcp-compressor`**, wenn Sie entfernte Atlassian-Streamable-HTTP-/OAuth-Server anbinden oder wiederherstellbares `--shrinkfit` (>20k Zeichen) benötigen. Greifen Sie zu **`hardfence mcp-diet`**, wenn Sie `uvx mcp-atlassian` lokal über `stdio` betreiben, unter Python 3.11+ ohne externe Abhängigkeiten arbeiten und einheitliche `token-autopsy`-Sitzungsdiagnosen wünschen.

### 4. Warum verbrauchen einzelne `confluence_get_page`-Aufrufe selbst nach Schema-Faltung so viele Tokens?
Confluence liefert rohes XHTML Storage Format inklusive Layout-Tags, eingebetteten Jira-/Status-Makros und großen HTML-Tabellen. Grenzen Sie CQL-Suchen immer zuerst ein (`include_content=false`) und behalten Sie die `16KB`-Kürzung aktiv, um übergroße Makro-Dumps zu blockieren.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Gesamttabelle:** [50 MCP-Tools im realen Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Sammelbericht:** [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Verwandte Wissens- & Workspace-Benchmarks:** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **Verzeichnis:** [Deutscher Benchmark-Index](../index.md)
