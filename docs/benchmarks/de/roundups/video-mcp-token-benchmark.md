[English](../../en/roundups/video-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [Deutscher Benchmark-Index](../index.md)

# Video- & Kreativ-MCP-Token-Benchmark (12 Server): 686 Tools, 233.353 Tokens/Runde und 6 Optimierungstools im Vergleich

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Wer einen KI-Coding-Agenten über das Model Context Protocol (MCP) direkt an einen nichtlinearen Videoeditor (NLE), einen Motion-Graphics-Compositor, einen 3D-Szenengraphen oder einen Node-basierten KI-Generator anbindet, verändert den gesamten kreativen Automatisierungs-Workflow. Statt ExtendScript-Schnipsel oder Python-Konsolenbefehle manuell zu kopieren, kann ein Agent in Claude Code, Cursor, Codex CLI oder Antigravity innerhalb einer einzigen Schleife Timelines inspizieren, Clips angleichen, DaVinci-Resolve-Color-Nodes anpassen, ComfyUI-Workflows anstoßen, Blender-/Unity-/Unreal-Szenen steuern und fertige Renderings exportieren.

Dann fällt der Blick auf das API-Nutzungsdashboard. Auf einer realen macOS-Videoproduktions-Workstation mit fünf residenten MCP-Servern verbraucht jede neue Sitzung bereits in **Runde 1 volle 99.331 Input-Tokens** – noch bevor Sie auch nur `"hi"` eintippen. Kommt eine lokale ComfyUI-Brücke hinzu (`comfy-mcp`, `39` Tools ≈ `19.341` Tokens/Runde), steigt die Kaltstart-Basis auf **118.672 Tokens (>118.000 Tokens/Runde)**. Betrachtet man alle **12 Video- & Kreativ-MCP-Server** aus unserem [50-Server-Gesamtbenchmark](./50-mcp-token-benchmark.md), umfasst der kombinierte Katalog **686 Upstream-Tools** und **233.353 Roh-Schema-Tokens pro Runde** (**123.668 Tokens** selbst nach struktureller Bereinigung mit `minify_tool_schema()`).

> **Offenlegung:** Ich bin der Autor von [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Open-Source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten – Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse – wird fair mit ihren verifizierten Stärken, ehrlichen Kompromissen und primären Repository- bzw. Dokumentationslinks bewertet. Die eigenen Grenzen von `hardfence` – reiner `stdio`-Transport, keine Web UI und kein Remote-HTTP-/OAuth-Proxy, Anforderung von Python `>=3.11` sowie harte `16KB`-Antwortkappung (`16.384 B`) – werden ebenso transparent dokumentiert, und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Methodik & Datenquelle

Alle Token-Werte in dieser Übersicht werden deterministisch mit `estimate_tokens()` von `hardfence` berechnet (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Unter den 12 geprüften Video- & Kreativ-MCP-Servern verteilen sich die **Datenquellen** wie folgt:

- **9 Server (Lokale Workstation-Messung / `local_measured`)** wurden direkt über lokale Live-`stdio`-Messungen (`mcp_probe.probe_server`) oder persistierte Antigravity-MCP-Schema-Caches erfasst (lokale Dateisystempfade wurden aus Hygienegründen entfernt).
- **3 Server (Öffentliche Repository-Schema-Extraktion / `public_repo_extracted`)** – [`unity`](../tools/unity.md), [`unreal-engine`](../tools/unreal-engine.md) und [`jianying-capcut`](../tools/jianying-capcut.md) – wurden direkt aus festgeschriebenen Upstream-GitHub-Commits extrahiert.

---

## Die reale Workstation-Basis: 5 residente Server (99.331 → 387 Tokens/Runde)

Im produktiven Alltag läuft auf einer Kreativ-Workstation selten eine NLE-Brücke allein. Typischerweise arbeitet sie parallel zu einem generativen Storyboard-Canvas, einem Timeline-Helfer, Browser-Inspektion für Publishing-Checks und einer persistenten Projektwissensbasis:

| MCP-Server | Datenquelle | Rolle in der Kreativ-Pipeline | Tools | Roh-Tokens / Runde | Ø pro Tool | Minimiert | Gefaltet (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Lokale Messung | NLE-Timeline, Color-Page, Media Pool, Deliver | 37 | 39.780 | 1.075 | 3.411 | 387 (-99,0 %) |
| [`libtv`](../tools/libtv.md) | Lokale Messung | Generativer Video-/Bild-Canvas & Storyboards | 70 | 38.413 | 549 | 23.787 | 387 (-99,0 %) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Lokale Messung | Browser-Inspektion & Publishing-Verifizierung | 33 | 9.165 | 278 | 6.073 | 387 (-95,8 %) |
| [`editroom`](../tools/editroom.md) | Lokale Messung | Schnittmontage, Untertitel & Audio-Helfer | 44 | 8.502 | 193 | 6.792 | 387 (-95,4 %) |
| [`gbrain`](../tools/gbrain.md) | Lokale Messung | Projektwissensbasis & Skript-Gedächtnis | 9 | 3.471 | 386 | 3.095 | 387 (-88,9 %) |
| **5-Server-Basis-Zwischensumme** | **Lokale Messung** | **Standard-Produktionsstack** | **193** | **99.331** | **515** | **43.158** | **387 (-99,6 %)** |
| *(Optional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Lokale Messung | Lokale ComfyUI-Node-Workflow-Ausführung | +39 | ≈ +19.341 | 496 | +3.909 | In 387 enthalten |
| **6-Server-Gesamtstack** | **Lokale Messung** | **Voller lokaler NLE- + Node-Generierungs-Stack** | **232** | **118.672 (>118k)** | **512** | **47.067** | **387 (-99,7 %)** |

*(Telemetrie-Hinweis zu [`comfy-mcp`](../tools/comfy-mcp.md): Der kanonische Basiswert beträgt `39` Tools ≈ `19.341` Tokens/Runde; eine Live-`stdio`-Messung gegen lokales `comfy_mcp` v0.10.0 liefert `39` Tools = `17.510` Roh-Tokens.)*

---

## Vollständiger 12-Server-Benchmark für Video & Kreativ-Tools

Erweitert man diese 5-Server-Workstation auf alle **12 Video-, NLE-, 3D-, Game-Engine- & Design-MCP-Server**, ergibt sich ein Umfang von **686 Tools** und **233.353 Roh-Tokens/Runde**:

| Rang | Server (`slug`) | Datenquelle | Tools | Roh-Tokens | Ø / Tool | Minimiert | Gefaltet | Reduktion | Schwerste Tools (Roh-Tokens) & Modus-Hinweise |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | Lokale Messung | 37 | 39.780 | 1.075 | 3.411 | 387 | 99,0 % | `timeline` (6.142); `resolve_control` (3.342); `media_analysis` (3.036) |
| 2 | [`libtv`](../tools/libtv.md) | Lokale Messung | 70 | 38.413 | 549 | 23.787 | 387 | 99,0 % | `ask_followup_questions` (2.049); `export_video` (1.994); `update_node` (1.740) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | Lokale Messung | 283 | 38.042 | 134 | 29.280 | 387 | 99,0 % | `build_brand_spot_from_mogrt_and_assets` (1.272); `assemble_product_spot` (1.140). *`PREMIERE_MCP_TOOLSET=full` (283) gegenüber Standard-Suchmodus mit 5 Tools (839 Roh-Tokens).* |
| 4 | [`unity`](../tools/unity.md) | Öffentliche Repo-Schema-Extraktion | 50 | 32.856 | 657 | 22.309 | 387 | 98,8 % | `manage_physics` (2.332); `manage_ui` (2.081); `manage_graphics` (1.928) |
| 5 | [`after-effects`](../tools/after-effects.md) | Lokale Messung | 57 | 22.250 | 390 | 16.355 | 387 | 98,3 % | `animate-to-audio` (1.634); `animate-from-data` (1.592); `populate-template` (1.355). *Gemessen an `a-y-ibrahim/after-effects-mcp@1.13.0` (57 Tools); `Dakkshin/after-effects-mcp` registriert 13 Tools.* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | Lokale Messung | 39 | 19.341 | 496 | 3.909 | 387 | 98,0 % | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Kanonisch 19.341 Tokens; lokale v0.10.0-Live-Messung 17.510 Tokens.* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | Öffentliche Repo-Schema-Extraktion | 43 | 11.588 | 269 | 6.193 | 387 | 96,7 % | `set_blueprint_variable_properties` (1.888); `add_node` (1.277); `set_node_property` (1.209) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | Lokale Messung | 15 | 9.171 | 611 | 6.762 | 387 | 95,8 % | `edit` (4.798); `inspect` (587); `gen` (386) |
| 9 | [`editroom`](../tools/editroom.md) | Lokale Messung | 44 | 8.502 | 193 | 6.792 | 387 | 95,4 % | `set_transform` (1.109); `set_effects` (727); `export` (520) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | Öffentliche Repo-Schema-Extraktion | 20 | 6.718 | 336 | 2.347 | 387 | 94,2 % | `add_text_segment` (1.434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 11 | [`blender`](../tools/blender.md) | Lokale Messung | 26 | 5.551 | 214 | 1.982 | 387 | 93,0 % | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 12 | [`figma`](../tools/figma.md) | Lokale Messung | 2 | 1.141 | 570 | 541 | 387 | 66,1 % | `download_figma_images` (803); `get_figma_data` (338) |
| **—** | **Gesamt (12 Server)** | **9 Lokal / 3 Repo** | **686** | **233.353** | **340** | **123.668** | **387 / Proxy** | **—** | **Allein die Top 3 (`davinci-resolve`, `libtv`, `premiere-pro`) = 116.235 Tokens (49,8 %)** |

### Vier Architektur-Muster aus den Kreativ-Daten

1. **Monolithische Mega-Tools verbergen sich hinter kleinen Server-Zahlen:** [`final-cut-pro`](../tools/final-cut-pro.md) stellt nur 15 Tools bereit, doch allein das `edit`-Tool verschlingt **4.798 Tokens** (`52,3 %` des gesamten Server-Budgets). Ähnlich wiegt bei [`davinci-resolve`](../tools/davinci-resolve.md) (`37` Tools, `39.780` Tokens/Runde) das schwerste Tool `timeline` volle **6.142 Tokens** – die schwerste einzelne Tool-Definition unter allen 50 getesteten Servern, getrieben von ausführlichen SMPTE-Sicherheitshinweisen und verschachtelter Subcommand-Dokumentation (die nach `minify_tool_schema()` auf `96` Tokens schrumpft).
2. **Vollständiges Toolset vs. Suchfassade:** [`premiere-pro`](../tools/premiere-pro.md) (`hetpatel-11/Adobe_Premiere_Pro_MCP`) wächst im Modus `PREMIERE_MCP_TOOLSET=full` auf **283 Tools (`38.042` Tokens)** – das 7-Fache von Cursors 40-Tool-Limit –, während die Standard-Suchfassade lediglich 5 Meta-Tools (`839` Tokens) exponiert. [`after-effects`](../tools/after-effects.md) zeigt eine parallele Spaltung zwischen dem funktionsreichen npm-Paket `after-effects-mcp@1.13.0` (`57` Tools, `22.250` Tokens) und dem schlankeren 13-Tool-Server `Dakkshin/after-effects-mcp`.
3. **Engine-Brücken bilden Editor-Inspektoren in JSON nach:** [`unity`](../tools/unity.md) (`32.856` Tokens) und [`unreal-engine`](../tools/unreal-engine.md) (`11.588` Tokens) legen Physik-, UI-, Grafik-, Kamera- und Blueprint-Eigenschaftsschemas offen, die sich reiner Bereinigung widersetzen (`unity` behält selbst nach dem Entfernen von Prosa noch `22.309` Tokens).
4. **Selbst leichte Brücken gehören in einen Multiplex-Stack:** [`figma`](../tools/figma.md) (`2` Tools, `1.141` Tokens) und [`blender`](../tools/blender.md) (`26` Tools, `5.551` Tokens) wirken isoliert betrachtet bescheiden. Sobald Sie jedoch Resolve + LibTV + EditRoom + Blender + Figma gemeinsam aktivieren, übersteigt der anfängliche Roh-Overhead `93.000+` Tokens – außer Sie falten alle Brücken hinter einen einzigen Discovery-Mikrokernel.

---

## Warum Video- & Kreativ-MCP-Rechnungen explodieren: Layer 1 vs. Layer 2

### Layer 1: Anfängliche Schema-Steuer & Cache-Miss-Klippen

Standard-MCP-Clients injizieren das gesamte `tools/list`-Array in das System-Präfix. Teams nehmen oft an, **Prompt Caching** neutralisiere diese Steuer – in Video- und 3D-Pipelines verfällt der Prompt-Cache jedoch laufend:

- **5-Minuten-TTL-Abläufe während Renderings und RAM-Vorschauen:** Schon 6 Minuten Warten auf einen DaVinci-Resolve-ProRes-Export, die Prüfung von Color-Scopes, einen ComfyUI-Sampler oder ein Blender-Cycles-Rendering lassen den Prompt-Cache ablaufen – und verwandeln den nächsten Einzeiler-Prompt erneut in einen vollständigen **99.331-Token-Cache-Write**.
- **Parallele Subagenten und Host-Neustarts:** Jeder gestartete Review-Subagent und jeder Neustart einer NLE-Brücke zahlt die Kaltstart-Eingabekosten für jedes Upstream-Tool-Schema aufs Neue.
- **Aufmerksamkeitsverdünnung und Client-Limits:** Das direkte Laden von `premiere-pro` (`283` Tools) oder `libtv` (`70` Tools) sprengt Cursors 40-Tool-Grenze und verwässert die Tool-Auswahl über Dutzende ungenutzter Animations- oder Physik-Parameter.

### Layer 2: Antwort-Schneeball zur Laufzeit (`tools/call`)

Sobald die Bearbeitung beginnt, treibt **Layer 2** die Rechnung in die Höhe. Video-Timelines und 3D-Szenengraphen bestehen aus tief verschachtelten Objekt-Arrays:
- Aufrufe zur Timeline-Inspektion liefern Hunderte von Clip-Strukturen samt Quelldateipfaden, Frame-Offsets, Spur-Indizes und Übergangsmetadaten zurück.
- Das Auslesen einer After-Effects-Komposition gibt Ebenen-Bäume, Transformationsmatrizen, Expressions und Keyframe-Arrays aus.
- Das Auflisten von Unity-/Unreal-Szenenhierarchien oder ComfyUI-Node-Graphen hängt Dutzende Kilobyte repetitiver JSON-Schlüssel an den Verlauf, die **in jeder folgenden Runde erneut mitgesendet werden**, bis Context Compaction greift.

---

## 6 MCP-Tools zur Token-Reduktion im Vergleich

| Lösung | Primärziel | Client-Unterstützung | Verifizierte Einsparung | Laufzeit & Einrichtung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | **~85 %** vorab ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Integriert (`defer_loading: true`), 0 Zusatzprozesse (Proprietär) | Gebunden an Claude API & Claude Code; nicht übertragbar auf Cursor, Codex CLI oder Antigravity; keine Layer-2-Antwortkompression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in `--shrinkfit` | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** weniger Vorab-Schemas | Kompilierter Rust-Kern + Python (`mcp-compressor==0.40.3`) / TS-Bindings (Apache-2.0) | Basiert auf nativen Rust-/PyO3-/napi-rs-Binaries; keine Offline-Auswertung von Nicht-MCP-Sitzungskosten oder Cache-Kollaps-Forensik. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client (`stdio`, HTTP/SSE) | Hohe Vorab-Reduktion per BM25; umgeht 40/128-Limits | Kompilierter Go-Daemon + Web UI + macOS-Tray (MIT) | Daemon + TPA-Quarantäne-Freigabe erzeugen Betriebsaufwand auf Kreativ-Einzelplatz-Workstations; keine verlustfreie Layer-2-JSON-Kompression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Workspace-Isolation | Jeder MCP-Client (`stdio`, HTTP/SSE) | Abhängig von manueller Workspace-Trennung | Docker Compose + Node.js + DB + Web GUI (MIT) | Tools in einem aktiven `"Video Production"`-Workspace laden weiterhin voll, sofern keine Lazy-Suche ergänzt wird; Upstream-README meldet Wartungsverzögerungen. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | **59,1 %** bei GitHub-Payloads; **40 %–80 %+** bei verbosem JSON; **22,6 %** bei MCP-Resultaten (0,71 % Gesamtrechnung) | Python `terse-mcp==0.52.2` transparenter Proxy per verlustfreiem `__terse_dict__` + `__terse_table__` (MIT) | Faltet keine `tools/list`-Schemas (die 99.331-Token-Basis bleibt allein bestehen); fügt einmaligen Format-Primer hinzu; erfordert Kombination mit einem Layer-1-Proxy. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **99,6 %** auf 5-Server-Stack (`99.331 → 387`); **98,62 %** auf 93-Tool-Demo | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` Tok/Runde) + `token-autopsy`; reine Python-`>=3.11`-Stdlib, 0 Abh., AST null Netzwerk (MIT; PyPI `hardfence v1.1.3`) | Heute nur `stdio` (keine Web UI, kein Remote-HTTP-/OAuth-Proxy); Python `>=3.11` erforderlich; harte `16KB`-Kappung (`16.384 B`) statt verlustfreier JSON-Neucodierung. |

Dokumentationsreferenzen: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-Sekunden-CLI-Audit & Entscheidungsmatrix

Messen Sie Ihre Kreativ-Workstation vor Konfigurationsänderungen offline und ohne jeden Netzwerkaufruf:

```bash
# Live-Runde-1-Schema-Overhead pro NLE-/3D-/AIGC-Server prüfen
uvx hardfence mcp-audit

# Sitzungsverbrauch der letzten 7 Tage aufschlüsseln (Cache-Kollapse vs. Layer-2-Timeline-Dumps)
uvx hardfence autopsy --days 7
```

- **Wählen Sie Anthropic Tool Search (`defer_loading: true`)**, wenn Sie zu 100 % in Claude Code / der Anthropic Messages API bleiben und keine lokalen Prozesse möchten.
- **Wählen Sie Atlassian Labs `mcp-compressor`**, wenn Sie sowohl lokale `stdio`-NLE-Tools als auch entfernte Streamable-HTTP-/OAuth-Kreativ-Gateways über mehrere IDEs hinweg verbinden.
- **Wählen Sie `mcpproxy-go`**, wenn Sie ungeprüfte Community-Kreativ-MCPs einsetzen und BM25-Discovery samt Tool-Poisoning-Attack-(TPA-)Quarantäne benötigen.
- **Wählen Sie MetaMCP**, wenn Sie eine visuelle Web UI wünschen, um `"Video Editing"` sauber von `"Backend Coding"`-Workspaces zu trennen.
- **Ergänzen Sie Terse** unterhalb eines Layer-1-Proxys, sobald lange Schnitte kilobytegroße JSON-Arrays aus Clips, Keyframes oder Szenenobjekten zwischen `16KB–50KB` zurückliefern, die Sie nicht kappen dürfen.
- **Wählen Sie `hardfence` (`mcp-diet` + `token-autopsy`)**, wenn Sie einen lokalen `stdio`-Kreativ-Stack (`davinci-resolve`, `libtv`, `comfy-mcp`, `editroom`, `premiere-pro`, `blender`) betreiben und einen abhängigkeitsfreien Python-Stdlib-Proxy suchen, der `99.331 → 387` Tokens/Runde faltet und Offline-Cache-Kollaps-Diagnose liefert.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbrauchen MCP-Server für DaVinci Resolve, Premiere Pro und After Effects so viele Tokens?
Video- und 3D-Server bieten große API-Oberflächen (`37–283` Tools) mit tief verschachtelten JSON Schemas für SMPTE-Timecodes, Spur-Indizes, LUT-/CDL-Farbparameter, Keyframes und Render-Codecs. Einzelne monolithische Tools wie bei [`davinci-resolve`](../tools/davinci-resolve.md) (`37` Tools, `39.780` Tokens/Runde; schwerste Tool `timeline` `6.142` Tokens) und `edit` bei [`final-cut-pro`](../tools/final-cut-pro.md) (`4.798` Tokens) laden bereits in Runde 1 Tausende Tokens an Sicherheitsregeln und Enum-Werten.

### 2. Warum erreicht `premiere-pro` 283 Tools, obwohl im README von 5 Tools die Rede ist?
`hetpatel-11/Adobe_Premiere_Pro_MCP` liefert zwei Modi: eine Standard-Suchfassade mit `5` Meta-Tools (`839` Roh-Tokens) sowie `PREMIERE_MCP_TOOLSET=full` mit allen **283 konkreten Tools (`38.042` Tokens)**. Prüfen Sie immer, welchen Modus Ihre `.mcp.json` übergibt, bevor Sie einen niedrigen Schema-Overhead annehmen.

### 3. Beseitigt Prompt Caching die 99.331-Token-Workstation-Kosten?
Nein. Bereits 6 Minuten Warten auf einen Resolve-Export, einen ComfyUI-Sampler oder ein Cycles-Rendering überschreiten das übliche 5-Minuten-Cache-TTL und erzwingen beim nächsten Prompt wieder einen vollen uncached Cache-Write. Parallele Subagenten und Host-Neustarts lösen dieselbe Kaltstart-Strafe aus.

### 4. Lässt sich `hardfence mcp-diet` bei Video-MCPs mit `Terse` kombinieren?
Ja, sofern auf Layer 2 Bedarf besteht. `mcp-diet` beseitigt den Layer-1-Schema-Bloat (`99.331 → 387` Tokens/Runde) und kappt ausufernde Antworten bei `16KB` (`16.384 B`) samt Paginierungshinweisen, während `Terse` repetitive JSON-Objekt-Arrays (`40 %–80 %+`) innerhalb von `tools/call`-Nutzlasten verlustfrei komprimiert.

### 5. Wo finde ich die Einzelanalysen und alle 50 Server-Daten?
Folgen Sie den einzelnen Links in der Tabelle oben – etwa zu [`davinci-resolve`](../tools/davinci-resolve.md), [`libtv`](../tools/libtv.md), [`premiere-pro`](../tools/premiere-pro.md), [`unity`](../tools/unity.md) und [`comfy-mcp`](../tools/comfy-mcp.md) – oder kehren Sie zum [50-Server-Gesamtbenchmark](./50-mcp-token-benchmark.md) und zum [Deutschen Benchmark-Index](../index.md) zurück.
