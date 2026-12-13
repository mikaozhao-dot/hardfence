# GBrain MCP Token-Benchmark: 3.471 Raw-Tokens, `parameters`-Schema-Mechanik & die 5-Server-Basis

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [简体中文](../../zh-CN/tools/gbrain.md) | [Deutscher Benchmark-Index](../index.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Werte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

GBrain MCP dient in einer Multi-Server-KI-Workstation als persistente Schicht für Projektwissen und episodisches Gedächtnis. Im Vergleich zu riesigen SaaS-OpenAPI-Adaptern wirkt die Oberfläche auf dem Papier bescheiden: lediglich **9 Tools** mit insgesamt **3.471 Tokens pro Runde**. In produktiven Umgebungen läuft GBrain jedoch selten allein – es wird dauerhaft parallel zu Video-Editoren, Browser-Inspektoren und Timeline-Helfern betrieben und bildet einen Teil einer **193-Tool-Workstation-Basis mit 99.331 Tokens pro Runde**, die `hardfence mcp-diet` auf **387 Tokens pro Runde (-99,6 %)** reduziert.

---

## Datenquelle & Basismetriken

| Metrik | Gemessener Wert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Antigravity-Workstation-MCP-Cache (9 zwischengespeicherte JSON-Tool-Definitionen) |
| **Exponierte Tools** | **9** | `context_pack`, `correct`, `delta`, `entity`, `forget`, `recall`, `remember`, `request_tools`, `synthesize` |
| **Roher Schema-Umfang (Layer 1)** | **3.471 Tokens pro Runde** | Durchschnittlich **386 Tokens pro Tool** (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) |
| **Minimierter Schema-Umfang** | **3.095 Tokens pro Runde** | Nur **-10,8 %** Reduktion (3.471 → 3.095) durch reine Schema-Minimierung |
| **Gefalteter Umfang (`mcp-diet`)** | **387 Tokens pro Runde** | **88,9 %** Layer-1-Reduktion (und **-99,6 %** über den gesamten 5-Server-Stack) |
| **Primäres Bloat-Tag** | `Deep schemas` | 85,4 % (`2.963` von `3.471` Tokens) liegen in strukturierten `parameters`-Schemas |

### Position in der unveränderlichen 5-Server-Workstation-Basis

Da Wissensdatenbank-Server während jeder Programmier-, Schreib- und Schnitt-Session aktiv bleiben, liegt das GBrain-Schema dauerhaft im Turn-1-Präfix neben deutlich schwereren Workstation-Brücken:

| MCP-Server | Rolle im Workstation-Stack | Tools | Rohe Schema-Tokens pro Runde | Durchschnitt pro Tool |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | NLE-Timeline, Color, Media Pool, Deliver | 37 | 39.780 | 1.075 |
| `libtv` | Generativer Video-/Bild-Canvas & Storyboards | 70 | 38.413 | 549 |
| `chrome-devtools` | Browser-Inspektion & Veröffentlichungsprüfung | 33 | 9.165 | 278 |
| `editroom` | Timeline-Schnittmontage & Audio-/Untertitel-Helfer | 44 | 8.502 | 193 |
| `gbrain` | Projektwissensdatenbank & Skriptgedächtnis | 9 | 3.471 | 386 |
| **Zwischensumme (5 aktive Server)** | **Unveränderliche residente Workstation-Basis** | **193** | **99.331** | **515** |

Werden alle fünf Server hinter `hardfence mcp-diet` gefaltet, schrumpft der kombinierte Katalog aus 193 Tools von **99.331** auf **387 Tokens pro Runde (-99,6 %)**.

---

## Layer-1-Schema-Diagnose: Warum Minimierung GBrain kaum verkleinert

Die Prüfung der rohen JSON-Definitionen aller 9 GBrain-Tools legt zwei strukturelle Besonderheiten offen, die GBrain deutlich von textlastigen Servern wie [Obsidian MCP](../tools/obsidian.md) unterscheiden:

1. **Extrem knappe Beschreibungstexte, dichtes `parameters`-Feld (85,4 % Schema-Anteil):** Während Standard-MCP-Server Parameter-Schemas unter `inputSchema` ablegen, nutzt der Workstation-Cache von GBrain den Schlüssel `parameters` (`2.963` von `3.471` Tokens bzw. **85,4 %**), während die obersten `description`-Felder über alle 9 Tools hinweg nur **369 Tokens** belegen (~41 Tokens pro Tool). Die Schemas erreichen eine **Verschachtelungstiefe von 7** mit **12 Enum-Blöcken (45 Enum-Werten)**. Da kaum Prosatexte zum Kürzen vorhanden sind, werden die Schemas durch Normalisieren und `minify_tool_schema()` nur um **-10,8 %** (`3.471 → 3.095` Tokens) minimiert – erst die verzögerte Proxy-Faltung (`3.471 → 387`, **88,9 %**) liefert eine spürbare Entlastung in Layer 1.
2. **Eingebaute schrittweise Freigabe über `request_tools`:** GBrain stellt selbst ein dediziertes Tool `request_tools` (`142` Tokens) bereit, das `{tools: [...]}` oder `{surface}` akzeptiert, um bei Bedarf über die 9 Kern-Speicherverben hinaus zu expandieren. Selbst eine Wissensmaschine mit nur 9 Tools erkennt damit an, dass das sofortige Laden aller Spezialflächen die Kontexteffizienz und Tool-Auswahlpräzision verschlechtert.

### Die 5 schwersten Tools in GBrain MCP

| Tool-Name | Rohe Tokens | Minimierte Tokens (normalisiert) | Primärer Schema-Treiber |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | Verschachtelte Entity-/Claim-Schreibparameter sowie Typ- und Scope-Enums |
| `context_pack` | **632** | 576 | Multi-Slot-Abrufsteuerung (Entity-Budget, offene Stränge, Hot Facts) |
| `recall` | **613** | 587 | Abfragemodus, Zeit-/Entity-Filter und strukturierte Enum-Selektoren |
| `correct` | **474** | 435 | Revisionsziel-Referenzen, ersetzende Behauptungen und Konfidenzfelder |
| `delta` | **337** | 310 | Cursor-/Zeitstempel-Diff-Grenzen und Änderungstyp-Parameter |

*(Die übrigen vier Tools – `entity` mit `258`, `forget` mit `155`, `request_tools` mit `142` und `synthesize` mit `124` – machen den Rest der `3.471` Tokens aus.)*

---

## Layer-2-Risiken: Antwort-Bloat zur Laufzeit (`tools/call`)

Bei einem 9-Tool-Gedächtnisserver übersteigen die Layer-2-Laufzeitantworten während mehrerer Runden Recherche oder Redaktion rasch die `3.471` Schema-Tokens:

- **Entity-Explosionen bei `context_pack`:** Ein früher Aufruf von `context_pack` in einer Sitzung kann mehrere Entity-Karten, offene Stränge und Hot Facts in einer einzigen dichten JSON-/Markdown-Nutzlast bündeln, die danach in jeder Folgerunde erneut mitgesendet wird.
- **Ungefilterte `recall`-Abfragen:** Breite `recall`-Suchen ohne präzise Entity-IDs oder Themenfilter liefern redundante historische Ausschnitte aus Dutzenden früherer Sitzungen zurück.
- **Mehrseitige `synthesize`-Ausgaben:** `synthesize` aggregiert zitierte, seitenübergreifende Wissenszusammenfassungen, die bei langen Projekthistorien leicht `8KB–20KB` überschreiten.

**Praktische Layer-2-Gegenmaßnahmen:** Fragen Sie gezielt `entity` oder cursor-begrenztes `delta` ab, bevor Sie breite `context_pack`- oder `synthesize`-Läufe auslösen, lassen Sie die deterministische Obergrenze von `16KB` (`16.384` Bytes) in `mcp-diet` als Sicherheitsnetz aktiv und vermeiden Sie wiederholte `recall`-Aufrufe, wenn frühere Entity-Karten bereits im aktiven Verlauf fixiert sind.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / dokumentierte Ersparnis | Laufzeit & Einrichtung | Herausragende Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Anthropic API & Claude Code | ~85 % geringerer Vorab-Schema-Bedarf | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine Middleware; native Prompt-Cache-Ausrichtung |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70–97 % weniger Vorab-Schemas | Rust-Kern; Python- / TS- / Rust-Pakete + CLI | Ausgereifte Kompressionsstufen + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion via BM25 | Kompilierter Go-Proxy-Daemon + Web UI | Tool-Poisoning-Quarantäne (TPA) & SARIF-Scanning |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Zuschnitt | Docker- / Node.js-Gateway + Datenbank + Web GUI | Visuelle Workspace-Grenzen (z. B. Video vs. Coding) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40–80 %+ bei redundanten JSON-Ausgaben | Transparenter Python-`terse-mcp`-`stdio`-Proxy | Verlustfreie `__terse_dict__`- / `__terse_table__`-Serialisierung |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **88,9 %** bei GBrain (`3.471 → 387`); **99,6 %** beim 5-Server-Stack | Reines Python 3.11+ Stdlib, 0 externe Abhängigkeiten | Abhängigkeitsfreie `<0.2ms` BM25-Faltung + `token-autopsy`-Forensik |

### Abwägung der Kompromisse für GBrain & Multi-Server-Stacks

- **Anthropic Tool Search (`defer_loading`):** Ideal, wenn Sie GBrain ausschließlich in Claude Code oder der Anthropic Messages API betreiben und keine lokalen Prozesse möchten. Allerdings lässt sich `defer_loading` nicht auf Cursor, Codex CLI oder Antigravity übertragen und bietet keinen Layer-2-Antwortschutz.
- **Atlassian Labs `mcp-compressor`:** Starke Client-übergreifende Option, wenn Sie lokale `stdio`-Server wie GBrain mit entfernten Streamable-HTTP-/OAuth-Gateways (etwa [Confluence MCP](../tools/confluence.md)) kombinieren. Das optionale Flag `--shrinkfit` kürzt zudem Antworten über `20.000 Zeichen`, bringt aber keine Offline-Sitzungsforensik mit.
- **`mcpproxy-go`:** Lohnt den Betrieb des Go-Daemons, wenn Ihr GBrain-Stack neben nicht vertrauenswürdigen Community-MCP-Servern läuft, bei denen TPA-Quarantäne und Freigabe-Gates entscheidend sind.
- **MetaMCP:** Nützlich, um den Wissens-Workspace von GBrain über eine Web GUI von schweren Entwicklungs- oder Infrastruktur-Servern zu trennen; innerhalb eines aktiven Workspace führt es jedoch keine automatische BM25-Faltung pro Runde durch.
- **Terse:** Eher eine Ergänzung als eine eigenständige Lösung für GBrain – Terse belässt alle `3.471` Schema-Tokens in Layer 1 (bzw. `99.331` über den 5-Server-Stack) vollständig intakt. Schalten Sie es nur dann hinter einen Layer-1-Falter, wenn `recall` oder `context_pack` große, gleichförmige JSON-Arrays erzeugt.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet GBrain (`3.471` Tokens) und parallel montierte Workstation-Server ohne externe Abhängigkeiten auf **387 Tokens pro Runde (-99,6 %)** herunter. **Ehrliche Kompromisse:** `mcp-diet` unterstützt derzeit ausschließlich `stdio` (keine Web UI, kein Streamable HTTP oder OAuth-Proxy), setzt **Python 3.11+** voraus und greift bei Antworten über `16KB` (`16.384` Bytes) zu harter Kürzung mit Paginierungshinweisen statt zu verlustfreier Serialisierung wie Terse.

---

## 60-Sekunden-CLI-Selbst-Audit & Entscheidungsleitfaden

Messen Sie offline und ohne Netzwerkaufrufe, wie viel Turn-1-Budget GBrain und benachbarte Server in Ihrer realen Umgebung belegen:

```bash
uvx hardfence mcp-audit
```

Prüfen Sie anschließend historische Sitzungen, um festzustellen, ob Turn-1-Schema-Präfixe oder mehrseitige `synthesize`- bzw. `context_pack`-Antworten Ihre Kosten treiben:

```bash
uvx hardfence autopsy --days 7
```

- **Wenn GBrain isoliert läuft (`9` Tools, `3.471` Tokens pro Runde):** Allein das Falten spart `3.084` Tokens pro Runde (**88,9 %**), was sich bei vielen Runden oder Subagent-Pipelines deutlich lohnt, auch wenn das Begrenzen von `synthesize`-Nutzlasten oft den noch größeren Hebel bietet.
- **Wenn der vollständige 5-Server-Stack gemeinsam läuft (`193` Tools = `99.331` Tokens pro Runde):** Falten Sie den gesamten `.mcp.json`-Stack sofort mit `mcp-diet` (`387` Tokens pro Runde, **-99,6 %**), `mcp-compressor` oder `defer_loading` – das eliminiert fast 100.000 Kaltstart-Tokens in jeder Runde.

---

## Häufig gestellte Fragen (FAQ)

### 1. Lohnt es sich, GBrain MCP zu falten, wenn es nur 9 Tools (3.471 Tokens) besitzt?
Völlig isoliert betrachtet sind 3.471 Tokens moderat – dennoch liegt der Durchschnitt über die 9 Tools hinweg bei **386 Tokens pro Tool**, mehr als doppelt so hoch wie bei [Obsidian MCP](../tools/obsidian.md) (181 Tokens pro Tool). Da GBrain als ständig aktiver Gedächtnisbegleiter neben größeren Servern konzipiert ist (die 5-Server-Workstation-Basis summiert sich auf **193 Tools = 99.331 Tokens pro Runde**), eliminiert die Integration in den gemeinsamen **387-Token-Mikrokernel** von `mcp-diet` (**-99,6 %** über den Stack) 100 % der marginalen Turn-1-Kosten ohne Zusatzaufwand.

### 2. Warum verringert Schema-Minimierung GBrain nur um 10,8 % (3.471 → 3.095)?
Über alle 9 Tools (`3.471` Tokens insgesamt) sind die Beschreibungen bereits extrem knapp (`369` Tokens gesamt), während **85,4 % (`2.963` von `3.471` Tokens)** in strukturierten `parameters`-Bäumen und 12 Enum-Definitionen von `remember`, `context_pack` und `recall` stecken. Das Entfernen von Kommentaren und Leerzeichen löscht keine Pflichtstrukturen – erst verzögerte Entdeckung (`mcp-diet`, `mcp-compressor` oder `defer_loading`) minimiert die ungenutzte Schema-Last effektiv auf `387` Tokens pro Runde (von `3.471` bzw. `3.095` Tokens).

### 3. Ersetzt GBrains eingebautes `request_tools` einen Faltungs-Proxy?
`request_tools` löst schrittweise Offenlegung *innerhalb* von GBrain bei der Erweiterung über die 9 Kern-Tools hinaus, doch alle 9 Kern-Schemas (`3.471` Tokens) werden trotzdem in Runde 1 geladen, und `request_tools` kann keine parallel laufenden Server wie [Notion MCP](../tools/notion.md) (`23.921` Tokens) oder DaVinci Resolve (`39.780` Tokens) falten. Ein externer Proxy übernimmt diese serverübergreifende Faltung einheitlich.

### 4. Wie verhindere ich, dass `context_pack` und `synthesize` mitten in der Sitzung den Kontext sprengen?
Begrenzen Sie Abfragen mit `delta` oder gezielten `entity`-Suchen, bevor Sie vollständige `context_pack`-Pakete anfordern, und lassen Sie die `16KB`-Antwortbegrenzung von `hardfence mcp-diet` aktiviert, sodass übergroße mehrseitige `synthesize`-Ausgaben sauber gekürzt werden, statt Folgerunden zu vergiften.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Gesamttabelle:** [50 MCP-Tools im Real-World-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Übersicht:** [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- **Verwandte Wissens-Benchmarks:** [Obsidian MCP](../tools/obsidian.md) · [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md)
- **Verzeichnis:** [Benchmark-Index](../index.md)
