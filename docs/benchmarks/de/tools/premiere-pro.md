[English](../../en/tools/premiere-pro.md) | [简体中文](../../zh-CN/tools/premiere-pro.md) | [Video- & Kreativ-Überblick](../roundups/video-mcp-token-benchmark.md) | [50-MCP-Benchmark](../roundups/50-mcp-token-benchmark.md) | [Deutscher Benchmark-Index](../index.md)

# Adobe Premiere Pro MCP Token-Benchmark: 283 Tools, 38.042 Tokens und die Suchmodus-Falle

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Alle Zahlen unten stammen aus reproduzierbaren lokalen `tools/list`-Messungen. `hardfence` hat reale Einschränkungen (nur `stdio`, Python `>=3.11` erforderlich, keine Web UI und kein HTTP-/OAuth-Proxy sowie harte `16KB`-Antwortkürzung statt verlustfreier JSON-Komprimierung), und jede Alternative wird fair anhand belegter technischer Fakten bewertet.

Die Anbindung eines KI-Agenten an **Adobe Premiere Pro** über das Model Context Protocol (MCP) verwandelt Timeline-Montage, Clip-Trimming, Audio-Ducking und `.mogrt`-Text-Overlays in deterministische Tool-Aufrufe. Doch das Umschalten von `hetpatel-11/Adobe_Premiere_Pro_MCP` in den vollständigen Toolset-Modus innerhalb eines realen Postproduktions-Stacks zehrt das Kontextbudget von Runde 1 nahezu augenblicklich auf.

**Datenquelle:** **Lokale Workstation-Messung** – erfasst per Live-`stdio`-Probe (`mcp_probe.probe_server` mit `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`) unter Verwendung des deterministischen Token-Schätzers von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Kernergebnisse & Workstation-Kontext

| Kennzahl | Wert | Erläuterung |
| :--- | :---: | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-`tools/list`-Erfassung vor Ort |
| **Evidenzreferenz** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP` (`full`-Modus) |
| **Bereitgestellte Tools (`full`-Modus)** | **283** | Standard-Suchmodus exponiert **5** Meta-Tools (**839** Roh-Tokens) |
| **Roh-Schema-Tokens / Runde** | **38.042** | Werden im `full`-Modus jede Runde in den Systemkontext injiziert |
| **Durchschnitt Tokens / Tool** | **134 Tokens pro Tool** | Heruntergezogen durch 168 minimale Operations-Stubs |
| **Minimierte Schema-Tokens** | **29.280** (−23,0 %) | Strukturelle Arrays und Enums überstehen Prosa-Kürzung |
| **Gefaltete Tokens (`hardfence mcp-diet`)** | **387** | Fester 2-Tool-Mikrokernel (`mcp_discover` + `mcp_invoke`) |
| **Vorab-Schema-Reduktion** | **99,0 %** | `38.042 → 387` Tokens pro Runde |
| **Bloat-Diagnose-Tags** | `Deep schemas`, `Redundant enums`, `Metadata noise` | Zusammengesetzte Ad-Builder + Übergangs-/MOGRT-Optionen |

Premiere Pro läuft selten isoliert. Auf unserer Referenz-Workstation mit **5-Server-Basis** – `davinci-resolve` (`37` Tools / `39.780` Tokens pro Runde), `libtv` (`70` Tools / `38.413` Tokens pro Runde), `chrome-devtools` (`33` Tools / `9.165` Tokens pro Runde), `editroom` (`44` Tools / `8.502` Tokens pro Runde) und `gbrain` (`9` Tools / `3.471` Tokens pro Runde) – verbrauchen diese **193 Tools 99.331 Tokens pro Runde**, die `hardfence mcp-diet` auf **387 Tokens pro Runde (-99,6 %)** faltet. Kommen lokal `comfy-mcp` (**39 Tools ≈ 19.341 Tokens pro Runde**, bzw. `17.510` in einer lokalen `v0.10.0`-Probe) und Premiere Pro im `full`-Modus (`+38.042` Tokens pro Runde) hinzu, überschreitet der Kaltstart-Overhead in Runde 1 **156.000 Tokens**.

---

## Architektur- & Schema-Audit: 283 Tools, 168 Stubs & CEP-IPC

Mit `134` Tokens pro Tool wirkt `adobe-premiere-pro-mcp` neben `davinci-resolve` (`37` Tools, `39.780` Tokens, `1.075` Tokens pro Tool) oder `after-effects` (`390` pro Tool) scheinbar schlank. Der `5.924 Zeilen` lange `tools/list`-Schema-Snapshot zeigt, warum dieser Durchschnitt täuscht:

1. **CEP-Panel-Heartbeat + dateibasierte ExtendScript-IPC:** `verify_premiere_connection` startet oder erkennt Premiere Pro und wartet auf den Heartbeat der **CEP-Panel**-MCP-Bridge. Einzelne Mutationen laufen über einen dateibasierten IPC-Round-Trip in ExtendScript – weshalb `add_to_timeline_batch` (`578` roh / `232` minimiert) explizit anmerkt, dass es *rund 50x schneller arbeitet, weil es innerhalb eines ExtendScript-Durchlaufs statt eines Datei-Round-Trips pro Clip schleift*, und `apply_audio_effect_to_all_clips` einen Audioeffekt in einem einzigen ExtendScript-Aufruf auf alle Sequenz-Clips anwendet.
2. **Eingebaute Such-Fassade vs. Limit-Überschreitung im `full`-Modus:** Selbst in `PREMIERE_MCP_TOOLSET=full` (`283` Tools, `38.042` Tokens) bilden die Tools #1–#3 eine eigene Lazy-Discovery-Schicht: `search_tools` (BM25 + case-insensitiver Regex über Tool-Name, Beschreibung, Kategorie und Argumentnamen), `get_tool_schema` und `invoke_tool`. Der Standard-Suchmodus exponiert **5 Meta-Tools (`839` Roh-Tokens)**, um unter Cursors 40-Tool-Deckel und OpenAIs 128-Funktionslimit zu bleiben. Im `full`-Modus sprengen **283 Tools** Cursors Limit um **>7×** und OpenAIs Limit um **>2,2×**.
3. **168 Minimal-Stubs verdecken schwere Spot-Builder:** Genau **168 der 283 Tools** sind minimale Stubs mit Präfix ``"Premiere Pro expanded operation: ..."`` und `"additionalProperties": {}` (z. B. `set_uniform_scale`, `freeze_frame`, `nest_clips`, `consolidate_and_transfer`), die den Mittelwert drücken, während Composite-Builder stark anschwellen.
4. **ExtendScript-Workarounds im Schema:**
   - **`detect_silence`-`ffmpeg`-Workaround:** Premieres ExtendScript-API besitzt keine Funktion zum Auslesen von Audiopegeln oder RMS-Werten (Audiotools schreiben nur Gain, lesen aber keine Pegel). Daher ruft `detect_silence` lokal per `child_process` `ffmpeg` (`silencedetect`) auf und schneidet anschließend über `split_clip`, `ripple_delete` oder `razor_timeline_at_time`.
   - **Pflicht zu `.mogrt`-Overlays:** `add_text_overlay` (`601` roh / `422` minimiert) weist darauf hin, dass Premiere keine Titel aus reinem Text erzeugen kann – eine `.mogrt`-Datei (`mogrtPath`) ist zwingend, um `AE.ADBE Text`-Slots (`text`–`text4`) anzusteuern.

### Top 5 der schwersten Tools (`PREMIERE_MCP_TOOLSET=full`)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Ursache für das hohe Gewicht |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1.272** | **873** | Verschachtelte `clipPlan`-Arrays, MOGRT-Slots, Übergangs-Enums, `applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1.140** | **732** | Multi-Asset-Timeline-Plan, Pacing, Audio- & Titelkonfiguration |
| 3 | `add_text_overlay` | **601** | **422** | Verpflichtender `mogrtPath`, 4 Text-Slots, Positionierungs- & Timing-Parameter |
| 4 | `add_to_timeline_batch` | **578** | **232** | Batch-Clip-Array für einen ExtendScript-Durchlauf |
| 5 | `setup_ducking` | **500** | **334** | Kapselt `add_audio_keyframes` mit 4 Keyframes pro `duckingWindows`-Eintrag |

---

## Ebene-1- (`tools/list`) vs. Ebene-2-Kostenanalyse (`tools/call`)

### Ebene 1: Warum übergreifendes Folding trotz 5-Tool-Suchmodus entscheidend bleibt
Im `full`-Modus spart bloße Prosa-Minimierung (`38.042 → 29.280`, nur **−23,0 %**) kaum Strukturvolumen. Allein betrieben drückt Premieres Standard-Suchmodus mit 5 Tools die Last auf `839` Tokens; doch sobald eine Workstation gleichzeitig `davinci-resolve` (`39.780`), `after-effects` (`22.250`) oder `libtv` (`38.413`) einbindet, stapeln sich getrennte Such-Fassaden der einzelnen Server. `hardfence mcp-diet` konsolidiert **alle** konfigurierten lokalen `stdio`-Server in einen einzigen **387-Token**-Mikrokernel (`mcp_discover` + `mcp_invoke`) und verhindert `100k+`-Token-Cache-Miss-Strafen, wenn Media-Encoder-Exporte die 5-Minuten-Prompt-Cache-TTL überschreiten oder ein CEP-Panel neu startet.

### Ebene 2: Laufzeit-Payloads (`tools/call`)
Im laufenden Schnitt wiederholen `list_project_items` (`includeBins: true, includeMetadata: true`), `list_sequence_tracks` (jede Clip-GUID und Effekteigenschaft) sowie Pro-Clip-Rückgabe-Arrays von `apply_audio_effect_to_all_clips` in jeder Folgerunde umfangreiche Daten im Transkript.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäre Ebene | Transporte / Clients | Mechanismus & Einsparung | Stärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 | Nur Claude API & Claude Code | Serverseitiger Regex/BM25; **~85 %** Vorab-Ersparnis | Keine lokale Middleware; schützt Claude-Prompt-Cache | An Anthropic gebunden; kein Support für Cursor/Codex/Antigravity; keine Ebene-2-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Ebene 1 | Jedes MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust-Kern (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** Ersparnis | Unterstützt Remote-HTTP/SSE/OAuth + `stdio`; justierbare Komprimierung | Kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit | Jedes MCP (`stdio`, HTTP, SSE) | Go-Daemon + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | TPA-Quarantäne & SARIF-Scans; umgeht 40/128-Tool-Limits | Schwergewichtiger Daemon-/Web-UI-Betrieb für Einzelcutter; keine verlustfreie JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 Isolation | Jedes MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI Namespace-/Workspace-Trennung | Saubere GUI-Trennung zwischen Video- und Coding-Profilen | Kein automatisches Folding pro Runde innerhalb eines aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Ebene 2** | Jeder `stdio`-Client | Verlustfreies strukturelles JSON (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON | Komprimiert `list_project_items` & Spur-Arrays verlustfrei; sauber stapelbar | **0 %** Ebene-1-Schema-Reduktion; Primer-Overhead; benötigt einen Ebene-1-Folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *Autor*) | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-Client | Reine Python `>=3.11`-Stdlib `<0,2 ms` BM25 (`387` Tokens pro Runde) + `16KB` (`16.384 B`) + `token-autopsy`; **99,0 %** bei PR (**99,6 %** 5-Server) | 0 externe Abhängigkeiten; AST-geprüft 0 Netzwerkaufrufe; verbindet Folding mit Cache-Forensik | **Nur `stdio`** (keine Web UI, kein HTTP oder OAuth); erfordert **Python `>=3.11`**; harte `16KB`-Kürzung statt verlustfreier JSON-Komprimierung |

---

## 60-Sekunden-Selbsttest & Entscheidungsmatrix

```bash
# 1. Kaltstart-Schemas offline messen (Premiere Pro + CEP-Panel geöffnet lassen)
uvx hardfence mcp-audit

# 2. 7 Tage Agenten-Logs auf Cache-Zusammenbrüche und riesige Tool-Antworten prüfen
uvx hardfence autopsy --days 7
```

### Szenario-Entscheidungsmatrix

| Premiere-Pro-Workflow | Empfohlenes Setup | Begründung |
| :--- | :--- | :--- |
| **Nur Claude Code, einzelner Premiere-Server** | Premiere-Suchmodus (`839` Tokens) oder Anthropic `defer_loading` | Keine Zusatz-Proxies; deutlich unter Tool-Limits |
| **Multi-Server-NLE-Stack (`PR` + `AE` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` Tokens pro Runde) oder `mcp-compressor` | Faltet alle lokalen `stdio`-Server in einen Mikrokernel |
| **Schwere Bin- & Spur-JSON-Dumps in langen Schnitten** | Ebene-1-Folder + **Terse** gestapelt | Senkt Runde-1-Schemas und schrumpft Clip-/Spur-Arrays verlustfrei |
| **Remote-HTTP-/OAuth-MCPs oder nicht vertrauenswürdige Plugins** | `mcp-compressor` oder `mcpproxy-go` | Nativer HTTP-/OAuth-Transport oder TPA-Quarantäne |

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum liegt Premiere Pro MCP im Schnitt bei 134 Tokens pro Tool und kostet dennoch 38.042 Tokens?
Weil **168 der 283 Tools** im `full`-Modus minimale Stubs vom Typ ``"Premiere Pro expanded operation: ..."`` mit leerem `additionalProperties: {}`-Schema sind. Sie senken den Mittelwert, während Composite-Builder (`build_brand_spot_from_mogrt_and_assets` mit `1.272` Tokens, `assemble_product_spot` mit `1.140` Tokens) den Gesamtkatalog auf `38.042` Tokens treiben und die Limits von Cursor (40) sowie OpenAI (128) sprengen.

### 2. Warum `mcp-diet` (387 Tokens) nutzen, wenn Premiere Pro bereits einen 5-Tool-Suchmodus (839 Tokens) hat?
Der eingebaute Suchmodus hilft, wenn Premiere allein läuft. Auf Multi-Server-Workstations mit `davinci-resolve` (`39.780`), `after-effects` (`22.250`) und `libtv` (`38.413`) multiplizieren getrennte Such-Fassaden pro Server jedoch die Meta-Tools. `mcp-diet` vereint alle lokalen `stdio`-Server hinter einer gemeinsamen `387`-Token-Schnittstelle.

### 3. Warum ruft `detect_silence` `ffmpeg` auf, statt Premiere-Audiopegel direkt auszulesen?
Premiere Pros ExtendScript-API schreibt lediglich Audiopegel (`adjust_audio_levels`, `setup_ducking`) und stellt keine RMS- oder Pegel-Lese-API bereit. Deshalb startet `detect_silence` lokal `ffmpeg` (`silencedetect`) und schneidet anschließend über ExtendScript-Timeline-Befehle.

### 4. Kann `mcp-audit` Premiere Pro MCP messen, ohne Projektdaten hochzuladen?
Ja. Lassen Sie Premiere Pro samt CEP-Panel geöffnet, sodass der lokale `stdio`-Server seinen Katalog exponiert, und starten Sie `uvx hardfence mcp-audit` – reine Python-Stdlib, null externe Abhängigkeiten, null Netzwerkaufrufe.

---

## Verwandte Benchmarks & Navigation

- **Flaggschiff-Benchmark:** [50 MCP-Tools im Real-World-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Überblick:** [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Verwandte Postproduktions-Tools:** [Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Vollständiges Verzeichnis:** [Deutscher Benchmark-Index](../index.md)
