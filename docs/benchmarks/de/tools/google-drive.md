# Google Drive MCP Token-Benchmark: 42.764 Tokens, 131-Tool-Bündelung & doppelte Alias-Schemas

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [简体中文](../../zh-CN/tools/google-drive.md) | [Deutscher Benchmark-Index](../index.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Werte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Wer `piotr-agier/google-drive-mcp` (`@piotr-agier/google-drive-mcp@2.14.1`) in der Erwartung installiert, einen schlanken Dateibrowser zu erhalten, erlebt sofort eine Überraschung: Der Server registriert **131 Tools** und verbraucht **42.764 Tokens pro Runde** bereits in Runde 1. Die Extraktion und Analyse seines vollständigen `createMcpServer()`-Schemas legt **drei sich verstärkende Anti-Pattern** offen – ein als Drive getarntes 5-Produkt-Google-Workspace-Paket, wortwörtlich duplizierte Alias-Schemas sowie eine Tool-Anzahl, die sowohl Cursors 40-Tool-Obergrenze als auch OpenAIs hartes 128-Funktionslimit stillschweigend sprengt.

---

## Datenquelle & Basismetriken

| Metrik | Extrahierter Wert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | `piotr-agier/google-drive-mcp` (Commit `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`, npm `@piotr-agier/google-drive-mcp@2.14.1`, `createMcpServer()` via `InMemoryTransport`) |
| **Exponierte Tools** | **131** | Überschreitet Cursors 40-Tool-Grenze (3,3×) und OpenAIs 128-Funktionslimit |
| **Roher Schema-Umfang (Layer 1)** | **42.764 Tokens pro Runde** | Durchschnittlich **326 Tokens pro Tool** (`34.754` in `inputSchema`, `5.597` in `description`; `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) |
| **Minimierter Schema-Umfang** | **29.624 Tokens pro Runde** | Minimierung spart `-30,7 %`, belässt aber ~30k Tokens Vorablast |
| **Gefalteter Umfang (`mcp-diet`)** | **387 Tokens pro Runde** | **99,1 %** Layer-1-Reduktion (spart `42.377` Tokens pro Runde) |
| **Primäre Bloat-Tags** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Maximale Verschachtelungstiefe `9`; `75` Enums (`294` Enum-Werte) |

---

## Layer-1-Schema-Diagnose: 3 sich verstärkende Anti-Pattern

Die Auswertung aller 131 extrahierten Tool-Definitionen in `piotr-agier/google-drive-mcp` erklärt, warum `google-drive` zu den schwersten Einzelservern der gesamten Office-/SaaS-Kategorie zählt:

1. **Fünf Workspace-Produkte in einem Server gebündelt (131 Tools):** Unter dem Namen `google-drive` registriert das Paket **Google Drive (30 Tools)**, **Google Docs (36 Tools)**, **Google Sheets (34 Tools)**, **Google Slides (25 Tools)** und **Google Calendar (6 Tools)**. Bittet man einen Agenten lediglich darum, ein PDF in Drive zu suchen, landen gleichzeitig 34 Tabellenformatierungs-Schemas und 25 Folien-Layout-Schemas im Turn-1-Präfix.
2. **Buchstäblich doppelte Alias-Schemas (~3.656 Tokens für eine einzige Operation):** Mehrere Komfort-Aliase registrieren exakt dasselbe gigantische Schema erneut, statt veraltete Namen zu verbergen oder Referenzen zu teilen:
   - `formatGoogleDocParagraph` (**1.793** Tokens) ist explizit als Alias für `applyParagraphStyle` (**1.863** Tokens) dokumentiert – beide duplizieren identisch das 28-Property-, 8-Enum- (`34` Werte) `inputSchema` für Absatzformatierung!
   - `formatGoogleDocText` (**648** Tokens) spiegelt entsprechend `applyTextStyle`, und `addSheet` (**160** Tokens) verweist explizit als Alias auf `addSpreadsheetSheet`.
3. **Stiller Überlauf von Client-Grenzen (40-Tool- & 128-Funktionslimit):** Mit **131 Tools** durchbricht `piotr-agier/google-drive-mcp` bereits allein das harte 128-Funktionen-Limit der OpenAI-API, noch bevor ein zweiter Server hinzukommt, und überschreitet Cursors Empfehlung von 40 Tools um mehr als das Dreifache.

### Die 5 schwersten Tools in `piotr-agier/google-drive-mcp`

| Tool-Name | Rohe Tokens | Minimierte Tokens | Primärer Schema-Treiber |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1.863** | 1.412 | 28-Property-Docs-Absatzausrichtung, Rahmen, Schattierung und 8 Enums (34 Werte) |
| `formatGoogleDocParagraph` | **1.793** | 1.412 | Exaktes Duplikat-Alias von `applyParagraphStyle` mit identischem `inputSchema` |
| `styleDocTable` | **1.433** | 1.061 | Verschachtelte Docs-Zellabstände, RGB-Rahmenfarben und Tabellenbereichs-Structs |
| `updateGoogleSheetIfUnchanged` | **1.083** | 414 | Bedingte Bereichsprüfungs-Hinweise plus A1-Zellraster-Aktualisierungsmatrizen |
| `getGoogleSheetCells` | **756** | 407 | Mehrbereichs-A1-Notation, Wert-Render-Modi und Raster-Metadaten-Schalter |

---

## Layer-2-Risiken: Antwort-Bloat zur Laufzeit (`tools/call`)

Sobald ein Agent Workspace-Dokumente oder Tabellen einliest, eskalieren die Layer-2-Nutzlasten rapide:

- **Zellweise Tabellen-Explosionen (`getGoogleSheetCells`):** Das Abrufen formatierter Zellraster liefert A1-Koordinaten, Formeln, `formattedValue` sowie Zellstil-Structs für jede einzelne Zelle über breite Bereiche hinweg – auf produktiven Sheets überschreitet das leicht `20KB–80KB`.
- **Vollständige Dokument- und Präsentations-JSON-Bäume (`getGoogleDocContent`, `getGoogleSlidesContent`):** Unpaginierte Docs- oder Slides-Abfragen schreiben komplette Strukturelement-Bäume, Inline-Style-Runs und Sprechernotizen in das Sitzungstranskript.
- **Unbegrenzte Drive-Durchläufe (`listFolder`, `search`):** Breite Abfragen ohne enge `pageSize`-/`query`-Filter geben Hunderte Datei-Metadatensätze samt Eigentümer- und Berechtigungs-Arrays zurück.

**Praktische Layer-2-Gegenmaßnahmen:**
- Nutzen Sie paginierte Dokument-Reader (`readGoogleDocPaginated` / `getGoogleDocContentPaginated`) und enge A1-Bereiche (`Sheet1!A1:F50`) bei Sheets.
- Übergeben Sie schmale `q`-Filter und kleine `pageSize`-Grenzen bei `listFolder` und `search`.
- Lassen Sie die `>16KB`-Kürzungsschranke (`16.384` Bytes) von `mcp-diet` aktiv (oder schalten Sie **Terse** für wiederkehrende Sheets-Zeilen-Arrays davor).

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / dokumentierte Ersparnis | Laufzeit & Einrichtung | Herausragende Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Anthropic API & Claude Code | ~85 % geringerer Vorab-Schema-Bedarf | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Natives Anthropic-Lazy-Loading über riesige Kataloge |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70–97 % weniger Vorab-Schemas | Rust-Kern; Python- / TS- / Rust-Pakete + CLI | Client-übergreifende Kompression + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion via BM25 | Kompilierter Go-Proxy-Daemon + Web UI | Umgeht 40/128-Tool-Limits + TPA-Quarantäne |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Einzel-Tool-Toggles | Docker- / Node.js-Gateway + Datenbank + Web GUI | Einzel-Tool-Schalter deaktivieren ungenutzte Docs/Slides manuell |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40–80 %+ bei redundanten JSON-Ausgaben | Transparenter Python-`terse-mcp`-`stdio`-Proxy | Verlustfreie `__terse_table__`-Kompression für `getGoogleSheetCells` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **99,1 %** bei Google Drive (`42.764 → 387` Tokens pro Runde) | Reines Python 3.11+ Stdlib, 0 externe Abhängigkeiten | Faltet 131 Tools auf 2 Meta-Tools (`387` Tokens) + `16KB`-Limit + Audit |

### Abwägung beim Einsatz mit Google Drive MCP

- **Anthropic Tool Search (`defer_loading`):** Reduziert die Vorab-Last innerhalb von Claude Code, lässt jedoch Cursor und OpenAI-kompatible 128-Tool-Clients ungeschützt.
- **Atlassian `mcp-compressor`:** Hervorragender Client-übergreifender Drop-in-Proxy; faltet die 131-Tool-Fläche hinter `get_tool_schema` + `invoke_tool` und ergänzt `--shrinkfit` (>20k Zeichen) für große Sheets-Abrufe.
- **`mcpproxy-go`:** Löst explizit sowohl Cursors 40-Tool- als auch OpenAIs 128-Funktionslimit über BM25-Abruf und stellt nicht vertrauenswürdige Tool-Beschreibungen unter Quarantäne.
- **MetaMCP:** Die Pro-Tool-Schalter in der Web GUI sind besonders praktisch, wenn Sie alle 25 Slides- und 6 Calendar-Tools dauerhaft am Gateway abschalten möchten – für die verbleibenden 100 Drive-/Docs-/Sheets-Tools benötigen Sie jedoch weiterhin verzögerte BM25-Faltung.
- **Terse:** Wertvoll nachgelagert, wenn `getGoogleSheetCells` oder `listFolder` gleichförmige tabellarische JSON-Arrays liefert, allein jedoch wirkungslos gegen die `42.764`-Token-Überschreitung in Runde 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet alle 131 Tools in `mcp_discover` + `mcp_invoke` (**387 Tokens pro Runde, -99,1 %**) und behebt damit Token-Bloat sowie das 40/128-Tool-Clientlimit in einem abhängigkeitsfreien `stdio`-Wrapper. **Ehrliche Kompromisse:** derzeit nur `stdio` (keine Web UI, kein entfernter Streamable-HTTP- oder OAuth-Proxy), setzt **Python 3.11+** voraus und erzwingt eine harte `>16KB`-Antwortgrenze mit Paginierungshinweisen statt verlustfreier Kodierung wie Terse.

---

## 60-Sekunden-CLI-Selbst-Audit & Playbook

Messen Sie offline, ob Ihr Google-Drive-Server bereits über 40k Tokens belegt oder Client-Tool-Limits sprengt:

```bash
uvx hardfence mcp-audit
```

Prüfen Sie historische Sitzungen, um Turn-1-Cache-Misses von `42.764` Tokens gegen übergroße `getGoogleSheetCells`- / `getGoogleDocContent`-Nutzlasten abzugrenzen:

```bash
uvx hardfence autopsy --days 7
```

1. **Verpflichtende Layer-1-Korrektur:** Falten Sie `piotr-agier/google-drive-mcp` hinter `mcp-diet` (`387` Tokens pro Runde), `mcp-compressor`, `mcpproxy-go` oder Claude `defer_loading`.
2. **Layer-2-Hygiene:** Paginieren Sie Docs-Abrufe konsequent und engen Sie Sheets-A1-Bereiche ein; kombinieren Sie **Terse**, wenn Sie breite Tabellenraster verlustfrei abrufen.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum registriert Google Drive MCP ganze 131 Tools und 42.764 Tokens?
`piotr-agier/google-drive-mcp` ist faktisch eine 5-Produkt-Workspace-Suite: Es bündelt Drive (30), Docs (36), Sheets (34), Slides (25) und Calendar (6) in einem einzigen Server und dupliziert sogar riesige Schemas unter Aliasnamen wie `formatGoogleDocParagraph` (`1.793` Tokens) vs. `applyParagraphStyle` (`1.863` Tokens).

### 2. Warum scheitert `piotr-agier/google-drive-mcp` bei OpenAI und Cursor oder verliert Tools?
Mit **131 Tools** überschreitet es stillschweigend OpenAIs hartes 128-Funktionen-API-Limit und überfordert Cursors 40-Tool-Grenze. Das Falten hinter einen 2-Tool-Proxy wie `hardfence mcp-diet` (`387` Tokens pro Runde) oder `mcpproxy-go` macht alle 131 Fähigkeiten über BM25 auffindbar, während dem Modell nur 2–5 Tools präsentiert werden.

### 3. Löst Schema-Minimierung das Problem bei Google Drive MCP?
Minimierung kürzt **-30,7 %** (`42.764 → 29.624` Tokens), aber **alle 131 Tools bleiben registriert** – es bleiben ~30k Tokens Vorablast und das 128-Funktionslimit wird weiterhin gebrochen. Verzögerte Layer-1-Faltung (**-99,1 %** auf `387` Tokens) ist erforderlich.

### 4. Wie schneidet Google Drive MCP im Vergleich zu Gmail MCP ab?
Auffällig ist der Kontrast: `piotr-agier/google-drive-mcp` explodiert durch 131-Tool-Produktbündelung (`42.764` Tokens, im Schnitt `326` pro Tool), während [Gmail MCP](../tools/gmail.md) (`14` Tools = `14.167` Tokens, im Schnitt `1.012` pro Tool) durch 7.500-Zeichen-Docstrings und Pydantic-`anyOf`-Unions aufquillt. Beide erreichen >97 %–99 % Ersparnis hinter `mcp-diet`.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Gesamttabelle:** [50 MCP-Tools im Real-World-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Übersicht:** [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Verwandte Workspace- & Docs-Benchmarks:** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **Verzeichnis:** [Benchmark-Index](../index.md)
