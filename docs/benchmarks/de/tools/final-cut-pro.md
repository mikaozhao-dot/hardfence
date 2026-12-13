[English](../../en/tools/final-cut-pro.md) | [简体中文](../../zh-CN/tools/final-cut-pro.md) | [Deutscher Benchmark-Index](../index.md)

# Final Cut Pro MCP (`fcp-mcp-server`) Token-Benchmark: Warum 15 Multiplex-Tools 9.171 Tokens verbrauchen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Alle unten stehenden Zahlen stammen aus reproduzierbaren lokalen `tools/list`-Messungen. `hardfence` hat reale Einschränkungen (nur `stdio`, Python `>=3.11` erforderlich, keine Web UI und kein HTTP-/OAuth-Proxy sowie harte `16KB`-Antwortkürzung statt verlustfreier JSON-Serialisierung), und alle sechs Alternativen werden fair bewertet.

Unter macOS umgeht **Final Cut Pro MCP (`fcp-mcp-server`)** fragile CEP-Panel-Bridges, indem FCPXML- und `.fcpxmld`-Bundles direkt auf der Festplatte bearbeitet werden, und bündelt Dutzende Operationen in **15 aktionsgesteuerte Tools**. Trotz dieser kompakten Oberfläche misst eine lokale Live-Probe **9.171 Roh-Tokens pro Runde** (**611 Tokens pro Tool**) – über die Hälfte davon innerhalb eines einzigen Tools.

**Datenquelle:** **Lokale Workstation-Messung** – erfasst per Live-`stdio`-Probe (`mcp_probe.probe_server` mit `uvx fcp-mcp-server`) unter Verwendung des deterministischen Token-Schätzers von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Kernergebnisse & Workstation-Kontext

| Kennzahl | Wert | Erläuterung |
| :--- | :---: | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-`tools/list`-Erfassung vor Ort |
| **Evidenzreferenz** | `uvx fcp-mcp-server` | `fcp-mcp-server` PyPI-`stdio`-Server |
| **Bereitgestellte Tools** | **15** | Grobgranularer aktionsgesteuerter Multiplexer |
| **Roh-Schema-Tokens / Runde** | **9.171** | Überwiegend getrieben durch `edit` (`4.798` Tokens) |
| **Durchschnitt Tokens / Tool** | **611 Tokens pro Tool** | Höherer Schnitt pro Tool als `libtv` (`549`) oder `after-effects` (`390`) |
| **Minimierte Schema-Tokens** | **6.762** (−26,3 %) | `edit` schrumpft nur von `4.798 → 4.596` (−4,2 %) |
| **Gefaltete Tokens (`hardfence mcp-diet`)** | **387** | Idle-Schema in Runde 1 gefaltet auf `mcp_discover` + `mcp_invoke` |
| **Vorab-Schema-Reduktion** | **95,8 %** | `9.171 → 387` Tokens pro Runde |
| **Bloat-Diagnose-Tags** | `Verbose prose`, `Redundant enums` | Bedingte `allOf`- / `if-then`-Schema-Duplizierung in `edit` |

Für sich genommen wirkt `9.171` neben [Premiere Pro MCP](../tools/premiere-pro.md) (`38.042`) oder [DaVinci Resolve MCP](../tools/davinci-resolve.md) (`39.780`) moderat. Auf unserer **5-Server-Produktions-Workstation** – `davinci-resolve` (`37` / `39.780`), `libtv` (`70` / `38.413`), `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) und `gbrain` (`9` / `3.471`) – verbrauchen **193 Tools 99.331 Tokens pro Runde**, gefaltet durch `hardfence mcp-diet` auf **387 Tokens pro Runde (-99,6 %)**. Kommen `comfy-mcp` (**39 Tools ≈ 19.341 Tokens pro Runde**, bzw. `17.510` bei einer lokalen `v0.10.0`-Probe) und `fcp-mcp-server` (`+9.171` Tokens pro Runde) hinzu, steigt der Overhead in Runde 1 auf über **127.800 Tokens**.

---

## Architektur: FCPXML-File-First-Sicherheit & warum Multiplexing bei `edit` scheitert

Die Analyse des `1.609 Zeilen` langen Schema-Snapshots von `fcp-mcp-server` liefert zwei zentrale Erkenntnisse:

1. **FCPXML- / `.fcpxmld`-File-First-Engine + `expected_sha256`-Sperre:** Anders als [Premiere Pro MCP](../tools/premiere-pro.md) und [After Effects MCP](../tools/after-effects.md) injiziert `fcp-mcp-server` kein ExtendScript in eine laufende Desktop-UI. Jeder Schreibvorgang erzeugt eine **neue nummerierte Geschwisterdatei** (niemals In-Place-Überschreiben), abgesichert durch `organize.undo` (`undone/`-Journal) und einen lokalen SQLite-Analyse-Cache (`index.db`, abschaltbar über `FCP_MCP_INDEX=off`). Nahezu jede `filepath`-Operation akzeptiert **`expected_sha256`** und vergleicht den Hash gegen Schreibvorgänge und `inspect.analyze_timeline`, um Verarbeitungen veralteter Dateien abzulehnen. Die Rückführung erfolgt über `deliver.push_to_fcp` (erfordert Vorschau-Prüfung, außer `confirm_unreviewed=true`) und `watch` (`watch_start`/`watch_pull` für `Cmd-E`-XML-Exporte).
2. **Warum 15 Router-Tools dennoch `9.171` Tokens verbrauchen (`edit` = 52,3 %):** `fcp-mcp-server` gruppiert alles in 15 Router (`inspect`, `diagnose`, `edit`, `mark`, `generate`, `transcript`, `deliver`, `preview`, `watch`, `index`, `scenes`, `organize`, `find`, `view`, `gen`), doch **`edit` allein verbraucht `4.798` Roh-Tokens (`4.596` minimiert) – 52,3 % des Servers** – und verliert bei Minimierung nur **4,2 %**. `edit` multiplext **27 Aktionen** in `action.enum` und bettet einen Draft-07/2020-12-**`allOf`- / `if-then`-Baum** für 6 Keyframe-/Speed-Aktionen (`set_animation_curve`, `set_keyframes`, `delete_keyframes`, `batch_keyframes`, `set_speed_curve`, `reset_speed`) ein. Schlimmer noch: Sowohl in `set_keyframes` als auch in `batch_keyframes` wiederholt ein verschachteltes `allOf` jeweils 5 separate `if property == "position" | "scale" | "rotation" | "opacity" | "volume"`-Zweige mit identischen `interp`/`curve`- (`["linear"]`) und `not`-Regeln samt Bezier-`control_in`/`control_out`, Rational-Time-Regexes (`^\d+(?:/[1-9]\d*)?s$`) und `tolerance`. Beschreibungs-Minifier können strukturelle `allOf`/`if`/`then`/`not`-Schlüsselwörter nicht entfernen.
3. **Multimodale Ansichten, Transkription & Generative Fill:** `view` stellt MCP-Apps-UI `_meta.ui.resourceUri: "ui://fcp/timeline"` bereit; `preview` rendert 720p-`burn_in`-Proxies, `phone`-Kontaktbögen und `look`-Schnittbilder; `transcript` führt lokale Spracherkennung für textbasierten Schnitt aus; `scenes` nutzt `PySceneDetect` oder `ffmpeg`; und `gen` realisiert Quote-then-Confirm-Generative-Fill (`fal`: `kling-2.5`/`wan-2.5`; `gemini`: `veo-3.1`) abgesichert über `quote_id + confirm=true`, `FCP_MCP_GEN_MAX_USD` (`$5` Standard) und `ffprobe`.

### Top 5 der schwersten Tools (`fcp-mcp-server`)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Anteil | Primärer Schema-Treiber |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4.798** | **4.596** | **52,3 %** | 27-Aktionen-Enum + verschachtelte `allOf`/`if-then`-Keyframe- & Speed-Curve-Bäume |
| 2 | `inspect` | **587** | **442** | 6,4 % | 15 Leseaktionen + `allOf`-Zweige bei `list_keyframes` & `list_speed_points` |
| 3 | `gen` | **386** | **114** | 4,2 % | Quote-then-Confirm-Optionen & `fal`/`gemini`-Modellbeschreibungen |
| 4 | `organize` | **363** | **124** | 4,0 % | Bundle-Verwaltung, `undo` und Beschreibungen zur Geschwisterbereinigung |
| 5 | `find` | **331** | **113** | 3,6 % | Clip- und Transkript-übergreifende Suchparameter |

---

## Layer-1- (`tools/list`) vs. Layer-2-Kostenanalyse (`tools/call`)

- **Ebene 1 (`9.171 → 387` gefaltet, −95,8 %):** `fcp-mcp-server` beweist, dass weniger Tools allein keinen Schutz vor Ebene-1-Bloat bieten, wenn ein Multiplexer bedingte `allOf`/`if-then`-Bäume einbettet. `hardfence mcp-diet` senkt die Idle-Kosten in Runde 1 von `9.171 → 387` Tokens. **Ehrlicher Laufzeithinweis:** Sobald ein Agent `mcp_discover("edit")` aufruft, erhält diese Runde bei Bedarf das **`4.596`-Token-Schema** von `edit`, da sich seine bedingten Schemas nicht weiter komprimieren lassen.
- **Ebene 2 (`tools/call`):** `view.view_timeline` (Spuren, Marker, gecachte Wörter, Filmstreifen), `inspect` (`list_clips`, `list_keyframes`), Inline-Bilder aus `preview` und `transcript`-Arrays lassen die Gesprächshistorie schnell anwachsen. Nachgeschaltetes **Terse** komprimiert repetitive `list_clips`-JSONs verlustfrei und ergänzt die `16KB`-Sicherheitsgrenze von `hardfence`.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäre Ebene | Transporte / Clients | Mechanismus & Einsparung | Stärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 | Nur Claude API & Claude Code | Serverseitiger Regex/BM25; **~85 %** Vorab-Ersparnis | Kein lokaler Proxy; schützt Claude-Cache-Präfix | Gebunden an Anthropic; nicht in Cursor/Codex/Antigravity verfügbar; keine Ebene-2-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Ebene 1 | Jedes MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust-Kern (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** Ersparnis | Remote-HTTP/SSE/OAuth + `stdio`; justierbare Komprimierung | Kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit | Jedes MCP (`stdio`, HTTP, SSE) | Go-Daemon + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | TPA-Quarantäne & SARIF-Scans; umgeht 40/128-Tool-Limits | Schweres Daemon-/Web-UI-Setup für Solo-macOS-FCP-Cutter; keine verlustfreie JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 Isolation | Jedes MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI Namespace-/Workspace-Aufteilung | Visuelle Trennung von FCP-Editing- und Coding-Stacks | Kein automatisches Folding pro Runde innerhalb eines aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Ebene 2** | Jeder `stdio`-Client | Verlustfreies strukturelles JSON (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON | Komprimiert `inspect.list_clips`- & `transcript`-Arrays verlustfrei | **0 %** Ebene-1-Reduktion (verkleinert `edit` mit `4.798` nicht); benötigt einen Ebene-1-Folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *Autor*) | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-Client | Reine Python `>=3.11`-Stdlib `<0,2 ms` BM25 (`387` Tokens pro Runde) + `16KB` (`16.384 B`) + `token-autopsy`; **95,8 %** bei FCP (**99,6 %** 5-Server) | 0 externe Abhängigkeiten; AST-geprüft 0 Netzwerk-Imports; verbindet Folding mit Cache-Forensik | **Nur `stdio`** (keine Web UI, kein HTTP oder OAuth); erfordert **Python `>=3.11`**; harte `16KB`-Kürzung statt verlustfreier JSON-Serialisierung |

---

## 60-Sekunden-Selbsttest & Entscheidungsmatrix

```bash
# 1. Aktives MCP-Schema-Gewicht offline messen (null Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. 7 Tage Agenten-Logs auf Cache-Ausfälle und riesige Timeline-Dumps prüfen
uvx hardfence autopsy --days 7
```

| Final-Cut-Pro-Workflow | Empfohlenes Setup | Begründung |
| :--- | :--- | :--- |
| **Nur Claude Code + FCP solo** | Anthropic `defer_loading: true` | Lädt `edit` erst bei Schnitt-Runden ohne lokalen Proxy |
| **Multi-Server-macOS-Workstation (`FCP` + `Resolve` + `AE` + `ComfyUI`)** | `hardfence mcp-diet` (`387` Tokens pro Runde) | Beseitigt `100k+`-Basis in Runde 1 über alle lokalen `stdio`-Server |
| **Lange Dokumentarfilm-Timelines (`list_clips` + `transcript`)** | Ebene-1-Folder + **Terse** gestapelt | Senkt Runde-1-Schemas und schrumpft repetitive Clip-JSONs verlustfrei |
| **Teams mit Remote-HTTP-/OAuth-MCPs oder TPA-Sicherheitsregeln** | `mcp-compressor` oder `mcpproxy-go` | Natives Streamable HTTP/OAuth oder TPA-Quarantäne |

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `fcp-mcp-server` 9.171 Tokens bei nur 15 Tools?
Weil allein **`edit` 4.798 Roh-Tokens (52,3 % des Servers) verschlingt**, indem es 27 Aktionen unter verschachtelten Draft-07/2020-12-`allOf`- / `if-then`-Validierungsblöcken bündelt.

### 2. Warum schrumpfte `edit` bei Schema-Minimierung nur um 4,2 % (4.798 → 4.596)?
Minifier entfernen `description`-Prosa, während der Großteil von `edit` aus strukturellen `allOf`/`if`/`then`/`not`-Schlüsselwörtern, Rational-Time-Regexes und 5 duplizierten Property-Zweigen in `set_keyframes` sowie `batch_keyframes` besteht.

### 3. Muss Final Cut Pro für `uvx hardfence mcp-audit` geöffnet sein?
Nein. `fcp-mcp-server` ist ein FCPXML-/`.fcpxmld`-File-First-Server und antwortet sofort auf `tools/list`-Probes, selbst wenn die FCP-GUI geschlossen ist.

### 4. Was passiert, wenn `mcp-diet` während einer Schnitt-Runde `edit` entdeckt?
Nicht-Schnitt-Runden bleiben insgesamt bei `387` Tokens. Sobald ein Agent `mcp_discover("edit")` aufruft, liefert `mcp-diet` bei Bedarf das `4.596`-Token-Schema von `edit` für diese Runde.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Benchmark:** [50 MCP-Tools im Real-World-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Überblick:** [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Verwandte Postproduktions-Tools:** [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Vollständiges Verzeichnis:** [Deutscher Benchmark-Index](../index.md)
