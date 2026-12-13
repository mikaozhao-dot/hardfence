[English](../../en/tools/after-effects.md) | [简体中文](../../zh-CN/tools/after-effects.md) | [Deutscher Benchmark-Index](../index.md)

# Adobe After Effects MCP Token-Benchmark: 57 Tools, 22.250 Tokens – und warum Keyframe-Schemas statischer Minimierung widerstehen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Alle unten stehenden Zahlen stammen aus reproduzierbaren lokalen `tools/list`-Messungen. `hardfence` hat reale Einschränkungen (nur `stdio`, Python `>=3.11` erforderlich, keine Web UI und kein HTTP-/OAuth-Proxy sowie harte `16KB`-Ausgabekürzung statt verlustfreier JSON-Serialisierung), und alle sechs Alternativen werden fair bewertet.

Die Automatisierung von **Adobe After Effects** über das Model Context Protocol (MCP) lässt KI-Agenten Kompositionen aufbauen, datengetriebene Vorlagen verknüpfen, Bezier-Easing-Kurven formen und Headless-`aerender`-Jobs starten. Dennoch exponiert After Effects eines der dichtesten strukturellen Schemas unter den Kreativ-Tools: Über 57 Tools hinweg verbraucht `after-effects-mcp@1.13.0` **22.250 Tokens pro Runde** – und das Streichen von Prosa schrumpft diesen Wert kaum.

**Datenquelle:** **Lokale Workstation-Messung** – erfasst per Live-`stdio`-Probe (`mcp_probe.probe_server` mit `npx -y after-effects-mcp@1.13.0`) unter Verwendung des deterministischen Token-Schätzers von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Kernergebnisse & Workstation-Kontext

| Kennzahl | Wert | Erläuterung |
| :--- | :---: | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-`tools/list`-Erfassung vor Ort |
| **Evidenzreferenz** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) |
| **Bereitgestellte Tools** | **57** | Vgl. `Dakkshin/after-effects-mcp` (`1.003★`): 13 `server.tool()`-Defs in `src/index.ts` |
| **Roh-Schema-Tokens / Runde** | **22.250** | Überschreitet Cursors 40-Tool-Obergrenze |
| **Durchschnitt Tokens / Tool** | **390 Tokens pro Tool** | Getrieben durch Bezier-Easing-, Audio- und Template-Schemas |
| **Minimierte Schema-Tokens** | **16.355** (−26,5 %) | `keyframeOptions`-Schemas widerstehen Beschreibungs-Kürzung |
| **Gefaltete Tokens (`hardfence mcp-diet`)** | **387** | Zusammengefasst in `mcp_discover` + `mcp_invoke` |
| **Vorab-Schema-Reduktion** | **98,3 %** | `22.250 → 387` Tokens pro Runde |
| **Bloat-Diagnose-Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Replizierte `keyframeOptions`-Unions & Template-Binding-Specs |

Auf unserer Referenz-Workstation mit **5-Server-Basis** – `davinci-resolve` (`37` Tools / `39.780` Tokens pro Runde), `libtv` (`70` Tools / `38.413` Tokens pro Runde), `chrome-devtools` (`33` Tools / `9.165` Tokens pro Runde), `editroom` (`44` Tools / `8.502` Tokens pro Runde) und `gbrain` (`9` Tools / `3.471` Tokens pro Runde) – verbrauchen diese **193 Tools 99.331 Tokens pro Runde**, gefaltet durch `hardfence mcp-diet` auf **387 Tokens pro Runde (-99,6 %)**. Schaltet man zusätzlich `comfy-mcp` (**39 Tools ≈ 19.341 Tokens pro Runde**, bzw. `17.510` in einer lokalen `v0.10.0`-Probe) und `after-effects` (`+22.250` Tokens pro Runde) hinzu, überschreitet der Kaltstart-Overhead in Runde 1 **140.000 Tokens**.

---

## Architektur & warum `22.250 → 16.355` auf eine Minimierungsgrenze stößt

Die Inspektion des `3.024 Zeilen` langen Schema-Snapshots von `after-effects-mcp@1.13.0` zeigt sowohl die IPC-Architektur als auch, weshalb Prosa-Minimierung ins Stocken gerät:

1. **CEP-Bridge-Panel + Shared Bridge Folder + `aerender`-Warteschlange:** `check-bridge` überprüft das AE-MCP-Bridge-CEP-Panel und einen gemeinsamen Bridge-Ordner für dateibasierte ExtendScript-IPC. `execute-script` kapselt beliebiges ExtendScript (`app`, `app.project`) in `app.beginUndoGroup`, während `run-script` und `get-results` rein lesende Abfragen übernehmen. Für das Rendering blockiert `start-render` die After-Effects-Oberfläche, während `render-aerender` die `.aep`-Datei speichert (`saveFirst: true`) und einen Headless-`aerender`-Worker startet, der per PID über `render-status` verfolgt wird.
2. **Warum `keyframeOptions` der Minimierung widersteht (−26,5 % gesamt, <15 % bei Keyframe-Tools):** `set-effect-property` (`1.303 → 1.115`, **−14,4 %**) und `set-effect-keyframe` (`1.261 → 1.074`, **−14,8 %**) betten verschachtelte zeitliche und räumliche Bezier-**`keyframeOptions`**-Schemas ein: `easyEase`, `easyEaseInfluence` (`0.1–100`), `interpolationIn`/`interpolationOut` (`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier` sowie `easeIn`/`easeOut`-**`anyOf`**-Unions (einzelnes `{speed, influence}`-Objekt oder pro-Dimension-Array `[{speed, influence}]`). Strukturelle JSON-Schema-Schlüsselwörter und Zahlengrenzen lassen sich durch Beschreibungskürzung nicht entfernen. `animate-to-audio` (`1.634` / `1.108`) und `animate-from-data` (`1.592` / `1.114`) replizieren `keyframeOptions` zusätzlich zu Normalisierungsfeldern (`outputMin`, `outputMax`, `curve`, `smoothingWindow`, `peakDecaySeconds`). Wie [Premiere Pro MCP](../tools/premiere-pro.md) lesen `analyze-audio-waveform` und `animate-to-audio` WAV nativ und rufen für MP3/M4A/AAC oder Videospuren `ffmpeg` (`AE_FFMPEG_PATH`) auf.
3. **500-Zeilen-Datenbindung & Paket-Unterschiede:** `populate-template` (`1.355` / `582`) bindet bis zu `500` `rows` über rekursive `path`-Arrays an verschachtelte Precompositions und teilt die automatische Arabisch-/RTL-Erkennung (`direction: auto|rtl|ltr`) mit `create-text-layer` und `localize-comp` (`819` roh). Beachten Sie die Ökosystem-Aufspaltung: `Dakkshin/after-effects-mcp` (1.003★ auf GitHub) definiert **13** `server.tool()`-Einträge in `src/index.ts`, während npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) **57** Tools exponiert.

### Top 5 der schwersten Tools (`after-effects-mcp@1.13.0`)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Reduktion | Struktureller Treiber |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1.634** | **1.108** | −32,2 % | Audioband-/Glättungsparameter + replizierte `keyframeOptions` |
| 2 | `animate-from-data` | **1.592** | **1.114** | −30,0 % | Datenarray-Normalisierung + `keyframeOptions`-`anyOf`-Union |
| 3 | `populate-template` | **1.355** | **582** | −57,0 % | Rekursive Precomp-`path`-Bindings, 500-Zeilen-Batch, RTL-Optionen |
| 4 | `set-effect-property` | **1.303** | **1.115** | **−14,4 %** | Zeitlicher & räumlicher Bezier-`keyframeOptions`-Baum |
| 5 | `set-effect-keyframe` | **1.261** | **1.074** | **−14,8 %** | Identische `keyframeOptions` + Effekt-`matchName`-Spezifikation |

---

## Layer-1- (`tools/list`) vs. Layer-2-Kostenanalyse (`tools/call`)

- **Ebene 1 (`22.250 → 16.355` minimiert):** Da Minimierung an einer Untergrenze von `16.355` Tokens scheitert, beseitigt nur Lazy Discovery die Verschwendung in Runde 1. `hardfence mcp-diet` faltet alle 57 Tools in **`387` Tokens pro Runde (−98,3 %)** und lädt `set-effect-property` (`1.115` minimiert) erst dann, wenn `mcp_discover` es anfordert – und verhindert so `22.250`-Token- (oder `100k+`-)Cache-Write-Strafen, sobald RAM-Vorschauen oder `aerender`-Läufe die 5-Minuten-Prompt-Cache-TTL überschreiten.
- **Ebene 2 (`tools/call`):** AE leidet unter doppeltem Laufzeit-Bloat: riesige DOM-/Effekt-JSONs (`list-available-effects` mit Standard `maxResults: 5000`, Obergrenze `20000`; `list-project-items` bis `2000`; `list-layer-effects` mit `maxDepth: 8`; `inspect-layer` bis `500` Keyframes/Property) plus multimodale Bildinjektionen (`see-frame` bis `4096px`, `contact-sheet` bis `64` Frames, `match-reference`-Differenzbilder).

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäre Ebene | Transporte / Clients | Mechanismus & Einsparung | Stärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 | Nur Claude API & Claude Code | Serverseitiger Regex/BM25; **~85 %** Vorab-Ersparnis | Kein lokaler Proxy; schützt Claude-Cache-Präfix | Gebunden an Anthropic; nicht in Cursor/Codex/Antigravity verfügbar; keine Ebene-2-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Ebene 1 | Jedes MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust-Kern (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** Ersparnis | Remote-HTTP/SSE/OAuth + `stdio`; einstellbare Komprimierung | Kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit | Jedes MCP (`stdio`, HTTP, SSE) | Go-Daemon + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | TPA-Quarantäne & SARIF-Scans; überwindet 40/128-Limits | Schwereres Daemon-/Web-UI-Setup für Solo-Motion-Designer; keine verlustfreie JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 Isolation | Jedes MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI Namespace-/Workspace-Aufteilung | Visuelle Trennung von Motion- und Dev-Stacks | Kein automatisches Folding pro Runde innerhalb eines aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Ebene 2** | Jeder `stdio`-Client | Verlustfreies strukturelles JSON (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON | Komprimiert `list-available-effects`- & `inspect-comp`-JSON-Arrays verlustfrei | **0 %** Ebene-1-Schema-Reduktion; kleiner Format-Primer; benötigt Ebene-1-Folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *Autor*) | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-Client | Reine Python `>=3.11`-Stdlib `<0,2 ms` BM25 (`387` Tokens pro Runde) + `16KB` (`16.384 B`) + `token-autopsy`; **98,3 %** bei AE (**99,6 %** 5-Server) | 0 externe Abhängigkeiten; AST-geprüft 0 Netzwerk-Imports; verbindet Folding mit Cache-Forensik | **Nur `stdio`** (keine Web UI, kein HTTP oder OAuth); erfordert **Python `>=3.11`**; harte `16KB`-Kürzung statt verlustfreier JSON-Serialisierung |

---

## 60-Sekunden-Selbsttest & Entscheidungsmatrix

```bash
# 1. Live-stdio-Schemas offline prüfen (After Effects + Bridge-Panel geöffnet lassen)
uvx hardfence mcp-audit

# 2. 7 Tage Agenten-Logs auf Cache-Ausfälle und übergroße Tool-Antworten untersuchen
uvx hardfence autopsy --days 7
```

| After-Effects-Workflow | Empfohlenes Setup | Begründung |
| :--- | :--- | :--- |
| **Nur Claude Code + leichtes `Dakkshin`-13-Tool-Setup** | Anthropic `defer_loading: true` | Keine lokale Middleware nötig |
| **Multi-Client-Motion-Workstation (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` Tokens pro Runde) | Abhängigkeitsfreies `stdio`-Folding über alle Kreativ-Server + `16KB`-Limit |
| **Schwere `populate-template`- / `inspect-comp`-JSON-Inspektion** | Ebene-1-Folder + **Terse** gestapelt | Eliminiert Runde-1-`keyframeOptions`-Steuer und schrumpft JSON-Arrays verlustfrei |
| **Remote-HTTP/OAuth oder nicht vertrauenswürdige Plugins** | `mcp-compressor` oder `mcpproxy-go` | Remote-Auth-Transport oder TPA-Quarantäne |

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kürzt Minimierung `after-effects-mcp@1.13.0` nur um 26,5 % (22.250 → 16.355)?
Tools wie `set-effect-property` (`1.303 → 1.115`, −14,4 %) und `set-effect-keyframe` (`1.261 → 1.074`, −14,8 %) tragen dichte strukturelle `keyframeOptions`-JSON-Schemas (`anyOf`-Skalar vs. Array-Easing, räumliche Tangenten, Zahlengrenzen), die Prosa-Minifier nicht entfernen können.

### 2. Warum nennen manche Benchmarks 13 Tools für After Effects MCP statt 57?
`Dakkshin/after-effects-mcp` (1.003★ auf GitHub) definiert **13** `server.tool()`-Einträge in `src/index.ts`, während das hier gemessene npm-Paket `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) **57** Tools (`22.250` Roh-Tokens) exponiert.

### 3. Bricht die `16KB`-Kürzung von `hardfence` die Liste `list-available-effects`?
Ausgaben über `16.384 B` werden sauber mit Paginierungshinweisen gekürzt, damit ein ungeschützter `maxResults: 5000`-Aufruf den Kontext nicht sprengt. Halten Sie `maxResults` konservativ (`50`–`100`) oder schalten Sie **Terse** für verlustfreies kompaktes JSON hinzu.

### 4. Sollten Agenten `start-render` oder `render-aerender` aufrufen?
Bevorzugen Sie `render-aerender`: Es startet einen Headless-`aerender`-Prozess im Hintergrund für die gespeicherte `.aep`-Datei und lässt `render-status` den Fortschritt pollen, ohne die After-Effects-UI oder das CEP-Bridge-Panel zu blockieren.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Benchmark:** [50 MCP-Tools im Real-World-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Überblick:** [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Verwandte Postproduktions-Tools:** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Vollständiges Verzeichnis:** [Deutscher Benchmark-Index](../index.md)
