# EditRoom MCP Token-Verbrauchs-Benchmark: 44 Tools, flacher Parameter-Wildwuchs & 95,4 % Folding

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/editroom.md) | [简体中文](../../zh-CN/tools/editroom.md) | [Deutscher Benchmark-Index](../index.md)

> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`, Official MCP Registry: [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle unten aufgeführten Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet. Die eigenen Grenzen von `hardfence` (ausschließlich `stdio`-Transport, Anforderung `Python >=3.11`, harte `16KB`-Kürzung statt verlustfreier JSON-Neukodierung) sind ausdrücklich benannt, und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Auf den ersten Blick wirkt **EditRoom MCP** im Vergleich zu monolithischen Postproduktions-Bridges wie DaVinci Resolve MCP trügerisch leichtgewichtig. Seine Beschreibungen sind im Schnitt nur 167 Zeichen lang, und seine Workstation-Definitionen enthalten keinerlei `$schema`-, `title`-, `outputSchema`- oder `annotations`-Metadaten-Rauschen. Dennoch zeigt die lokale Messung, dass seine **44 Tools 8.502 Tokens pro Runde verbrauchen** – und eine statische Schema-Minimierung spart nur **20,1 %** (`6.792` minimierte Tokens bei `8.502` Roh-Tokens).

Warum widersteht ein knapp formulierter NLE-Server der statischen Minimierung? EditRoom verteilt seine Schnittfunktionen auf 44 dedizierte Endpunkte mit breiten, flachen Parameterlisten (allein `set_transform` umfasst 24 Properties) und läuft im Produktionsalltag neben deutlich schwereren Kreativ-Servern. Wer diese Struktur – sowie Ebene-2-Timeline- und Frame-Grid-Dumps – versteht, erkennt sofort, warum bedarfsbasiertes BM25-Folding das reine Kürzen von Fließtext bei flachen NLE-Schemas übertrifft.

---

## Datenquelle & Kernergebnisse

| Kennzahl | Wert | Erläuterung |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** (`local_measured`) | Direkt aus lokalen Workstation-MCP-Definitionen gemessen |
| **Evidenzreferenz** | `Antigravity workstation MCP cache (~/.gemini/antigravity/mcp/editroom/*.json, 44 cached tool definitions)` | Formel: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Bereitgestellte Tools** | **44** | Mediathek, Timeline, Transform/Effekte/Farbe/Untertitel, Export |
| **Roh-Schema-Kosten (Ebene 1)** | **8.502 Tokens pro Runde** | Werden in jeder Runde in den Systempräfix injiziert |
| **Durchschnitt pro Tool** | **193 Tokens pro Tool** | Moderater Einzelwert, vervielfacht durch 44-Tool-Wildwuchs |
| **Minimierte Schema-Kosten** | **6.792** (von `8.502`, `-20,1 %`) | Statische Minimierung spart nur 1.710 Tokens |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens pro Runde** (`-95,4 %`) | Fester `mcp_discover` + `mcp_invoke`-Mikrokernel |
| **Diagnose-Tags** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Getrieben durch breite Parameterflächen und 44-Tool-Wildwuchs |

### Multi-Server-Workstation-Kontext (die 5-Server-Basis)

EditRoom läuft selten isoliert. Auf unserer täglichen macOS-Video-Workstation sitzt es in einem 5-Server-Basis-Stack:

| MCP-Server | Rolle im Stack | Tools | Roh-Tokens pro Runde | Schnitt pro Tool |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | DaVinci Resolve Timeline, Color, Media Pool, Deliver | 37 | 39.780 | 1.075 |
| `libtv` | Generatives Storyboard, Node-Canvas, asynchrones Video/Bild | 70 | 38.413 | 549 |
| `chrome-devtools` | Browser-Inspektion, DOM/CSS-Debugging, Publishing | 33 | 9.165 | 278 |
| **`editroom`** | **Schnelle NLE-Montage, Untertitel, Audio, Export** | **44** | **8.502** | **193** |
| `gbrain` | Persistente Projektwissensbasis & Skriptgedächtnis | 9 | 3.471 | 386 |
| **5-Server-Basis gesamt** | **Standard-Workstation-Basis im Alltag** | **193** | **99.331** | **515** |
| **Gefaltet (`hardfence mcp-diet`)** | **2-Tool-Mikrokernel über alle 5 Server** | **2** | **387** | **-99,6 %** |

Schaltet man lokal `comfy-mcp` (**39 Tools ≈ 19.341 Tokens pro Runde** festgeschriebene Basis; lokale `comfy_mcp` v0.10.0-Live-Probe liefert `17.510` Roh-Tokens) hinzu, wächst der 6-Server-Kreativ-Stack auf **232 Tools** und **118.672 Tokens pro Runde (>118.000)**, noch bevor Runde 1 beginnt.

---

## Architektur-Analyse: 44 Tools & warum Minimierung nur 20,1 % einspart

EditRoom gliedert seine 44 Tools in vier Funktionsgruppen:

1. **Mediathek, Suche & KI-Inspektion (8):** `import_media`, `download_media`, `list_media`, `analyze_media`, `look_at_media`, `note_media`, `search_media`, `get_transcript`.
2. **Timeline- & Clip-Operationen (13):** `add_clip`, `add_solid`, `add_title`, `add_track`, `delete_clips`, `detach_audio`, `duplicate_clip`, `freeze_frame`, `move_clip`, `reverse_clip`, `split_clip`, `trim_clip`, `auto_edit`.
3. **Transformation, Effekte, Farbe, Audio & Untertitel (12):** `list_looks`, `set_audio`, `set_captions`, `set_effects`, `set_grade`, `set_solid_color`, `set_speed`, `set_speed_ramp`, `set_title_style`, `set_transform`, `set_transition`, `set_track`.
4. **Projekt, Sequenz, Marker, Wiedergabe & Export (11):** `get_project`, `save_project`, `history`, `set_sequence`, `set_in_out`, `set_marker`, `delete_markers`, `playback`, `get_frame`, `export`, `export_status`.

Anders als [`davinci-resolve`](../tools/davinci-resolve.md) – das über 55 Aktionen durch `{action, params}`-Multiplexer schleust und 21.000-Zeichen-Handbücher in Beschreibungen packt – vergibt EditRoom für jede Aktion einen eigenen Endpunkt mit flachen Argumenten. Dadurch entsteht eine harte **Untergrenze für statische Minimierung**: Es gibt keine Pydantic-Metadaten (`title`, `outputSchema`, `annotations`) zum Streichen, und breite Parameterlisten (`set_transform` 24 Felder, `set_title_style` 16 Felder, `export` 12 Felder, `set_grade` 12 Felder) lassen sich ohne Schema-Bruch nicht kürzen.

### Top 5 der token-schwersten Tools in EditRoom MCP

| Rang | Tool-Name | Roh | Minimiert | Reduktion | Schema- & Parameterstruktur |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1.109** | **862** | -22,3 % | **24 flache Properties** (`clip_id`, `focus_x/y`, `from_focus_x/y`, `reset`, `scale`, `x/x_from/x_move/x_seconds/x_smooth/x_start`, `y/y_from/y_move/y_seconds/y_smooth/y_start`, `zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`) + 3 Enums (`["in","in_out","out","off"]`) |
| 2 | `set_effects` | **727** | **251** | -65,5 % | **6 Properties** (`clip_id` + 5 untypisierte `object`-Blöcke: `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`); Sub-Schlüssel & Wertebereiche stehen in Prosa (`desc_len=931`) |
| 3 | `export` | **520** | **408** | -21,5 % | **12 Properties** (`codec`, `format`, `height`, `include_audio`, `loudness`, `name`, `quality`, `range_only`, `reframe_x/y`, `shape`, `wait`) + 4 Enums + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38,0 % | **7 Properties** (`clip_ids`, `edit`, `hidden`, `highlight`, `position`, `remove`, `size`); `edit` ist ein Array aus `{at, text}`-Objekten (Schema-Tiefe `3`) |
| 5 | `set_title_style` | **488** | **465** | -4,7 % | **16 Properties** (`bold`, `clip_id`, `color`, `font`, `outline*`, `shadow*`, `size`, `text`, `x`, `y`), `desc_len=58` – reines Parameter-Skelett |

Beachten Sie die Falle bei `set_effects`: Minimierung kürzt `727 → 251` Tokens *nur*, indem sie jene Prosa entfernt, die verschachtelte Schlüssel definiert (`green_screen.threshold`, `levels.midtones`, `mask.corners`, `voice_isolation.amount`), sodass untypisierte `object`-Stubs übrig bleiben. Bedarfsbasierte Suche (`mcp_discover`) faltet alle 44 Tools auf **387 Tokens pro Runde (`-95,4 %`)** und liefert das ungekürzte `set_effects`- oder `set_transform`-Schema erst dann zurück, wenn tatsächlich Effekte bearbeitet werden.

---

## Zwei-Ebenen-Kostenanalyse: Ebene-1-Cache-Abbrüche vs. Ebene-2-Medien-Payloads

### Ebene 1: Vorab-`tools/list`-Steuer & Cache-Zusammenbrüche
Für sich genommen sind EditRooms `8.502` Tokens pro Runde moderat, doch im 5-Server-Stack verankern sie ein `99.331`-Token-Fundament in Runde 1. Zugleich kann `export(wait=true)` bis zu ~4 Minuten blockieren, während `analyze_media`, `get_transcript` und `voice_isolation` auf dem Mac im Hintergrund rechnen. Jede Sichtungspause von mehr als **5 Minuten** lässt Prompt-Cache-Präfixe ablaufen – und verwandelt den nächsten einzeiligen Trim-Befehl in eine volle Cache-Write-Abrechnung.

### Ebene 2: `tools/call`-Payload-Schneeball in EditRoom
Sobald der Schnitt beginnt, blähen fünf EditRoom-Tools den Gesprächsverlauf auf:
- **`get_project`:** Gibt die gesamte Sequenzspezifikation, alle Spuren und **jeden Clip** (`id`, `track`, `times`, `source`, `grade`, `sound`, `transition`) aus. Wiederholte Prüfungen bei mehrspurigen Schnitten spielen in jeder Runde Tausende JSON-Tokens erneut ab.
- **`get_transcript(words=true)`:** Sendet **jedes gesprochene Wort mit Start-/End-Zeitstempel** für die gesamte Datei. Behalten Sie `words=false` (Satz-/Pausenebene) bei oder filtern Sie vorab mit `search_media`.
- **`list_media`:** Liefert jedes Asset der Mediathek (`id`, `name`, `kind`, `folder`, `length`, `size`, `fps`, `what it shows`, `whether people talk`, gespeicherte `notes`).
- **`look_at_media` & `get_frame`:** `look_at_media` liefert bis zu **12 Frames** in einem Raster; `get_frame` gibt ein 640px-Bild am Abspielkopf zurück und vergrößert den multimodalen Verlauf.
- **`set_captions` & `analyze_media`:** Liefern komplette Untertitel-Arrays oder bewertete Moment- und Musik-Beat/Takt-Arrays.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduzierung

| Lösung | Ebene & Transport | Belegte / berichtete Einsparung | Stärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`managed-api`, `mcp_toolset`) | **~85 %** Vorab-Reduktion (Anthropic Engineering) | Keine lokalen Proxies; schützt Prompt-Cache-Grenzen; erhöht Treffsicherheit | Gebunden an Anthropic API & Claude Code (nicht Cursor/Codex/Antigravity); überträgt volles Payload zur Indexierung; kein Ebene-2-Limit |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Ebene 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** vorab; optional `--shrinkfit` (>20k chars) | Rust-Kern (`Apache-2.0`) + Python/TS-Bindings; unterstützt HTTP/SSE/OAuth; wiederherstellbares `--shrinkfit` | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit (`stdio`, `streamable-http`, `sse`) | Hohe BM25-Top-K-Reduktion (umgeht 40/128-Limits) | Go-Binary + Web UI; TPA-Quarantäne gegen Tool Poisoning & SARIF-Scans | Daemon-Lebenszyklus und Quarantäne-Freigaben bringen Aufwand für Einzelcutter; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 Isolation (`stdio`, `streamable-http`, `sse`) | Abhängig von Workspace-Aufteilung | Docker/Node.js-Web GUI mit isolierten Workspaces und Tool-Schaltern | Erfordert Docker + DB; kein automatisches BM25-Folding pro Runde im aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Ebene 2 (`stdio`, Python) | **59,1 %** GitHub-Payloads; **40 %–80 %+** JSON; **22,6 %** MCP-Ergebniskosten | Verlustfreie strukturelle Serialisierung (`__terse_dict__`, `__terse_table__`); unter Ebene-1-Foldern stapelbar | **Kein Ebene-1-`tools/list`-Folding**; einmaliger Format-Primer-Overhead; erfordert Ebene-1-Folder für Runde-1-Ersparnis |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit (`stdio`, Python `>=3.11`) | **95,4 %** EditRoom (`44` Tools, `8.502 → 387`); **99,6 %** 5-Server (`99.331 → 387`) | Reine Python-Stdlib (0 Abhängigkeiten, AST-geprüft 0 Netzwerk); `<0,2 ms` BM25-Folding; offline `mcp-audit` & `token-autopsy` | **Nur `stdio`** (keine Web GUI, kein HTTP oder OAuth); Python `>=3.11`; harte `16KB`-Kürzung (`16.384 B`) statt verlustfreier Terse-Kompaktierung |

---

## Szenario-Entscheidungsmatrix & 60-Sekunden-CLI-Audit

| Szenario | Beste Wahl | Begründung |
| :--- | :--- | :--- |
| **Nur Claude Code / Anthropic API** | **Anthropic Tool Search (`defer_loading`)** | Native ~85 % Vorab-Einsparung ohne Proxy-Prozess |
| **Multi-Client (Cursor + Claude + Codex), 0 Abhängigkeiten** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduziert EditRoom (`44` Tools, `8.502 → 387`, `-95,4 %`) und 5-Server-Stack `99.331 → 387` (`-99,6 %`) offline |
| **Kombination aus lokalem EditRoom & Remote-HTTP-/OAuth-MCPs** | **Atlassian Labs `mcp-compressor`** | Unterstützt Streamable HTTP, SSE, OAuth und `--shrinkfit` |
| **Nicht vertrauenswürdige Kreativ-Plugins Dritter** | **`mcpproxy-go`** | BM25-Lazy-Loading plus TPA-Quarantäne & SARIF-Prüfungen |
| **Schwere `get_project`- / `get_transcript`-JSON-Wiederholungen** | **Ebene-1-Folder + `Terse`** | Faltet Schemas auf ~387 Tokens und komprimiert Ebene-2-JSON um 40–80 %+ |

Führen Sie diese drei Offline-Befehle (null Netzwerkaufrufe) aus, um Ihren lokalen Stack zu vermessen und Folding zu aktivieren:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kürzt statische Minimierung EditRoom MCP nur um 20,1 %?
EditRoom verzichtet bereits auf Metadaten-Rauschen (`$schema`, `title`, `outputSchema`, `annotations`) und nutzt knappe Beschreibungen (`avg_desc=167.1` chars). Der Großteil seiner `8.502` Tokens steckt in breiten, flachen Parameterflächen (`set_transform` 24 Properties / `862` minimiert; `set_title_style` 16 Properties / `465` minimiert). Erst bedarfsbasiertes BM25-Folding (`8.502 → 387`, `-95,4 %`) entfernt ungenutzte Schemas aus Runde 1.

### 2. Verliert `hardfence mcp-diet` beim Folding die Sub-Parameter von `set_effects`?
Nein. Statische Minimierung kürzt `set_effects` (`727 → 251`), indem sie genau die Prosa löscht, welche die verschachtelten Schlüssel in `green_screen`, `hue_saturation`, `levels`, `mask` und `voice_isolation` erklärt. `mcp_discover` von `mcp-diet` gibt das vollständige Schema bei Bedarf beim Bearbeiten von Effekten zurück.

### 3. Welche EditRoom-Aufrufe verursachen die größten Ebene-2-Token-Spitzen?
`get_project` (vollständiges Clip-/Spuren-Array), `get_transcript(words=true)` (jeder Wort-Zeitstempel), `list_media` (alle Assets und Notizen), `look_at_media` (bis zu 12 Frames) und `get_frame` (640px-PNG). Mit `words=false` und gezieltem `search_media` bleiben Sitzungen schlank.

### 4. Wie viel fügt EditRoom einer Multi-Server-Video-Workstation hinzu?
Allein verbraucht es `8.502` Tokens (`44` Tools, `193` Tokens pro Tool). In der 5-Server-Workstation-Basis zusammen mit `davinci-resolve` (`39.780`), `libtv` (`38.413`), `chrome-devtools` (`9.165`) und `gbrain` (`3.471`) erreicht die Vorablast **193 Tools = 99.331 Tokens pro Runde**, gefaltet auf **387 Tokens pro Runde (-99,6 %)**.

### 5. Kann ich `Terse` mit `hardfence mcp-diet` auf EditRoom stapeln?
Ja. `mcp-diet` faltet Ebene 1 (`tools/list`), während `Terse` Ebene-2-JSON-Arrays (`tools/call`) zwischen 16KB und 50KB verlustfrei verdichtet – und so sowohl Vorab-Schema-Steuer als auch Verlaufs-Bloat reduziert.

---

## Verwandte Benchmarks
- [50 MCP-Tools im Token-Benchmark (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [DaVinci Resolve MCP Token-Benchmark](../tools/davinci-resolve.md)
- [Jianying / CapCut MCP Token-Benchmark](../tools/jianying-capcut.md)
- [Final Cut Pro MCP Token-Benchmark](../tools/final-cut-pro.md)
- [Deutscher Benchmark-Index](../index.md)
