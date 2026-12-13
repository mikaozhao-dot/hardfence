[English](../../en/tools/davinci-resolve.md) | [简体中文](../../zh-CN/tools/davinci-resolve.md) | [Deutscher Benchmark-Index](../index.md)

# DaVinci Resolve MCP Token-Benchmark: 37 Multiplexer, 39.780 Tokens pro Runde – und warum statische Minimierung ihn unbrauchbar macht

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Die direkte Anbindung eines KI-Agenten an Blackmagic Designs DaVinci Resolve verändert die Postproduktions-Automatisierung grundlegend: Ein Agent kann Clip-Eigenschaften über 32 Spuren hinweg abfragen, FCPXML-Importe prüfen, Color-Page-Grades kopieren oder Fairlight-Audio-Mappings inspizieren, ohne Wegwerf-Skripte für `DaVinciResolveScript` schreiben zu müssen. Doch ein Blick auf den Token-Zähler holt jeden sofort auf den Boden der Tatsachen zurück. Auf einer realen macOS-Schnitt-Workstation **verbraucht allein `davinci-resolve` in Runde 1 über nur 37 Tools hinweg 39.780 Eingabe-Tokens** – durchschnittlich **1.075 Tokens pro Tool**, was eine der höchsten Schema-Dichten pro Tool im gesamten 50-Tool-MCP-Benchmark darstellt.

Noch wichtiger ist eine Falle, die bei `davinci-resolve` gängige Tipps zur Token-Einsparung aushebelt: **Der Schema-Bloat steckt in riesigen englischen Aktionskatalogen innerhalb von Fließtext-Beschreibungen (`description`)**, nicht in JSON-Schema-`$defs` oder tiefer Verschachtelung. Wer Beschreibungen blind abschneidet, entfernt genau jene Aktionsnamen und Parameterregeln, die das Modell für eine sichere Bedienung von Resolve benötigt.

> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`). Alle unten aufgeführten Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet. Die eigenen Grenzen von `hardfence` (ausschließlich `stdio`-Transport, Anforderung `Python >=3.11`, harte `16KB`-Antwortkürzung statt verlustfreier JSON-Neukodierung) sind ausdrücklich benannt, und sämtliche lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Datenquelle & Kernergebnisse

- **Datenquelle:** **Lokale Workstation-Messung** (`local_measured`)
- **Evidenzreferenz:** Antigravity-Workstation-MCP-Cache (`~/.gemini/antigravity/mcp/davinci-resolve/*.json`, 37 zwischengespeicherte Tool-Definitionen), deterministisch berechnet mit dem Token-Schätzer von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Bloat-Diagnose-Tags:** `Verbose prose` (ausufernde Prosa), `Metadata noise` (Metadaten-Rauschen), `Tool sprawl` (Tool-Wildwuchs)

| Kennzahl | Gemessener Wert | Erläuterung |
| :--- | :---: | :--- |
| **Bereitgestellte Tools (`tool_count`)** | **37** | 37 domänenbasierte Action-Multiplexer-Endpunkte |
| **Unkomprimierte Vorab-Tokens (`raw_tokens`)** | **39.780 Tokens pro Runde** | Werden bei jeder uncached oder kalten Runde in den Systemkontext injiziert |
| **Durchschnitt pro Tool (`avg_tokens_per_tool`)** | **1.075 Tokens pro Tool** | Höchster Durchschnitt pro Tool im täglichen 5-Server-Stack |
| **Statisch minimiertes Schema (`minified_tokens`)** | **3.411** (von `39.780`, `-91,4 %`) | Hohe Ersparnis auf dem Papier, *entfernt aber eingebettete Aktionsdoku* |
| **Gefaltet über `hardfence mcp-diet` (`folded_tokens`)** | **387 Tokens pro Runde** | Fester `mcp_discover` + `mcp_invoke`-Mikrokernel (`-99,0 %`) |

In der Praxis läuft Resolve auf einer Postproduktions-Workstation selten allein. Auf der offline gemessenen **5-Server-Basis** des täglichen Arbeitsplatzes (**193 Tools = 99.331 Tokens pro Runde** → **387 Tokens pro Runde**, **`-99,6 %`** gefaltet) erzeugen `davinci-resolve` (`37` / `39.780`) und `libtv` (`70` / `38.413`) gemeinsam fast 79 % des Kaltstart-Overheads neben `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) und `gbrain` (`9` / `3.471`). Schaltet man lokal `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde) hinzu, überschreitet der 6-Server-Stack mit `232` Tools die Marke von `118.000` (`118.672`) Tokens pro Runde, noch bevor ein einziger Clip geprüft wurde.

---

## Architektur-Analyse: Der mit Beschreibungstext überladene Action-Multiplexer

Anders als feingranulare CRUD-MCP-Server, die für jede Operation einen eigenen Endpunkt registrieren, bündelt `davinci-resolve` Hunderte Aufrufe der Resolve Scripting API in **37 domänenbezogenen Multiplexern** (`timeline`, `resolve_control`, `media_analysis`, `media_pool`, `timeline_item_color`, `fusion_comp`, `render`, `gallery_stills` und 29 weitere). Nahezu jedes Tool teilt dieselbe zweifeldrige Parametersignatur:

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

Da `params` lediglich ein untypisierter `object | null`-Wrapper ist, tragen die JSON-Schema-Properties fast keine strukturellen Details. Stattdessen bettet der Server-Autor den kompletten Aktionskatalog, Rückgabeobjekt-Formate, Verhaltenswarnungen zwischen Resolve 19.x und 21.x sowie Sicherheitsleitplanken direkt in den `description`-String jedes Tools ein.

### Top 5 der schwersten Tools in `davinci-resolve`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Rolle & Hauptursache des Bloats |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6.142** | **96** | **`21.677 chars` langer Docstring** über rund 55+ Timeline-Aktionen: Spuren hinzufügen/löschen/sperren, `clip_where`, nicht-destruktive Varianten (`create_variant_from_ranges` / `ripple_insert`), Transkript-Schnitt (`get_transcript`, `propose_cuts`, `apply_cuts`), XML/AAF/FCPXML/DRP-Import (`import_timeline_checked`), Fairlight-Audio-Probes (`safe_set_audio_properties`) sowie SMPTE-Framerate-Warnungen. |
| 2 | `resolve_control` | **3.342** | **88** | App-Lebenszyklus (`launch(headless?)`, `runtime_mode`, `get_version`), Hintergrund-Polling via `job_status`, `api_truth`-Versionsabfragen und UI-Seitenwechsel. |
| 3 | `media_analysis` | **3.036** | **94** | Projektweite Medienanalyse, Vision-/Transkript-Limits (`get_caps`, `set_caps_preset`, `get_ai_governance`), langlebige Batch-Slice-Jobs (`start_batch_job`, `run_batch_job_slice`), `commit_vision`, Wahrnehmungsschichten (`strata_run`, `take_diff`, `cut_candidates`) und Story-Beats (`plan_story_beats`). |
| 4 | `media_pool` | **2.605** | **94** | Ordnerhierarchie im Media Pool, native Multicam-Erstellung ab Resolve 21.1 (`create_multicam_clip`), `create_timeline_from_clips` (bis zu 32 Spuren), Ordnerlöschung sowie abgesicherte `safe_*`- / `*_checked`-Wrapper. |
| 5 | `timeline_item_color` | **2.242** | **98** | Color-Page-Grading (`grade_evidence_base`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`), Magic Mask v2 HITL (`create_magic_mask`), Farbgruppen und Index-Warnungen (1-basiert `NodeIndex` vs. 0-basiert `item_index`). |

*(Auch die zweite Reihe bleibt massiv: `fusion_comp` liegt bei `1.899` roh / `88` minimiert, `render` bei `1.838` / `93`, `timeline_frame` bei `1.649` / `99`, `timeline_item` bei `1.623` / `98` und `media_pool_item` bei `1.510` / `86`.)*

### Das Minimierungs-Paradoxon: Warum `39.780 → 3.411` die Nutzbarkeit bricht

Statische Schema-Minifier drücken `davinci-resolve` scheinbar um **91,4 %** (`39.780 → 3.411` Tokens; `timeline` schrumpft von `6.142` auf `96` minimierte Tokens). **Vertrauen Sie dieser Zahl nicht blind.** Sobald ein statischer Minifier `description`-Felder auf ~120 Zeichen kürzt, wird `timeline` zu `{action: string, params: object}` – ohne jede Liste gültiger `action`-Namen. Der Agent muss Aktionsnamen erraten oder zusätzliche Runden mit Fehlerabfragen verbrennen.

Im Gegensatz dazu hält ein bedarfsbasiertes BM25-Folding (`hardfence mcp-diet`) alle 37 Tools hinter einem **387-Token**-Mikrokernel (`mcp_discover` + `mcp_invoke`). Erst wenn der Agent tatsächlich eine Timeline schneiden muss, ruft `mcp_discover` das **ungekürzte** `timeline`-Schema bei Bedarf ab – und der Server selbst stellt zusätzlich `timeline(action="action_help", params={"name": "<action>"})` für ausführliche Parameterhilfe und Beispiele bereit. So sparen Sie Vorabkosten, ohne das Modell blind zu machen.

---

## Zwei-Ebenen-Kostenanalyse & reale Resolve-Fehlerbilder

### Ebene 1: Vorab-Schema-Steuer & 5-Minuten-Prompt-Cache-Ausfälle

Selbst bei aktiviertem Anthropic- oder OpenAI-Prompt-Caching bricht die Cache-Lokalität in interaktiven DaVinci-Resolve-Sitzungen regelmäßig zusammen:

1. **TTL-Ablauf bei Deliver-Renderings & KI-Jobs:** Standard-Prompt-Caches verfallen nach **5 Minuten** Inaktivität. Ein ProRes-Export auf der Deliver-Seite, ein `transcribe_audio`-Lauf oder `detect_scene_cuts` dauert routinemäßig länger als 5 Minuten – der zwischengespeicherte `39.780`-Token-Präfix (oder die `99.331` Tokens der 5-Server-Basis) verfällt und löst beim nächsten Einzeiler eine erneute volle Cache-Write-Abrechnung aus.
2. **Host-Neustarts & Headless-Umschaltungen:** Ein Resolve-Neustart nach einem Hänger oder ein Moduswechsel über `resolve_control` initialisiert die Bridge neu; jede minimale Verschiebung der Tool-Registrierung invalidiert den Präfix-Hash.
3. **Subagenten-Spawns:** Jeder gestartete Worker-Subagent zur Prüfung von Transkripten oder Render-Presets wiederholt den `39.780`-Token-Kaltstart pro Subagent.

### Ebene 2: Laufzeit-Payloads (`tools/call`) & API-Eigenheiten

Sobald der Agent Tools aufruft, vervielfachen Zustands-Dumps und Resolve-Eigenheiten den Gesprächsverlauf:

- **Inline-Base64- & DRX-Antworten:** `gallery_stills.grab_and_export` weist direkt im Schema darauf hin, dass Dateidaten in die Antwort eingebettet werden können (`DRX` als Text und Standbilder als `base64`), und verweigert bei laufender Wiedergabe die Ausführung mit `PLAYBACK_ACTIVE`.
- **Schwere Timeline- & Transkript-Arrays:** `timeline.get_items`, `timeline.probe_timeline_structure`, `timeline.get_transcript` und `folder.get_clips` liefern umfangreiche Arrays mit Clip-Grenzen, Marker-Metadaten und wortgenauen Transkripten, die in jeder Folgerunde erneut mitgesendet werden.
- **Stille Resolve-API-Eigenheiten erzeugen Retry-Schleifen:** `timeline.safe_set_audio_properties` warnt davor, dass die Scripting API Schreibvorgänge auf Volume, Pan und EQ stillschweigend ignoriert (`known_limitation`). `timeline.probe_timeline_structure` weist darauf hin, dass ein vorheriger WAV-Audio-Import die Projekt-Import-Framerate von der Timeline-fps entkoppeln kann, und `timeline_item_color.create_magic_mask` liefert `needs_hitl` für manuelle UI-Klicks zurück. Jede übersehene Eigenheit führt zu mehrstufigen Fehlerschleifen mit schwerem Kontextballast.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

Keine einzelne Lösung deckt jede Anforderung zwischen lokalen NLE-Bridges und entfernten SaaS-Workflows ab. So schneiden die sechs realen, dokumentierten Ansätze im Vergleich ab:

| Lösung | Primäres Ziel | Transporte & Laufzeit | Gemessener / belegter Effekt | Kernstärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`tools/list`) | Managed API / `mcp_toolset` (0 lokaler Proxy) | **~85 %** Vorab-Reduktion ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Keine lokalen Proxy-Prozesse; schützt serverseitige Prompt-Cache-Grenzen | Gebunden an Anthropic API & Claude Code (nicht verfügbar in Cursor, Codex CLI, Antigravity); keine Ebene-2-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Ebene 1 + optional Ebene 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** Schema-Reduktion; `--shrinkfit` kappt `>20.000` chars | Remote HTTP/SSE/OAuth-Unterstützung; feinjustierbare Komprimierung (`low`/`medium`/`high`/`max`) + wiederherstellbares `--shrinkfit` | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit | `stdio`, `streamable-http`, `sse` (Go-Daemon + Web UI) | Hohe Vorab-Reduktion per BM25; umgeht 40/128-Tool-Limits | Quarantäne gegen Tool-Poisoning-Angriffe (TPA) + Snyk/Semgrep/Trivy-SARIF-Scans; bündelt `stdio` + HTTP/SSE | Daemon-Lebenszyklus, Web UI und Quarantäne-Freigaben bringen Betriebsaufwand für Einzelcutter; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 (Workspace-Isolation) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | Abhängig von manueller Workspace-Aufteilung | Saubere Web GUI mit RBAC-tauglichen isolierten Workspaces (z. B. Resolve-Video vs. Coding) & Tool-Schaltern | Schwerer Docker/Node.js- + DB-Stack; kein automatisches BM25-Folding pro Runde innerhalb eines aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Ebene 2** (`tools/call`) | Nur `stdio` (Python `terse-mcp`) | **59,1 %** bei GitHub-API-Payloads; **40 %–80 %+** bei ausführlichem JSON; **22,6 %** bei MCP-Ergebniskosten | Verlustfreie Round-Trip-Serialisierung via `__terse_dict__` + `__terse_table__` mit Erhalt aller Clip-/Marker-Felder | Faltet **keine** Vorab-`tools/list`-Schemas (`39.780` Tokens pro Runde bleiben ohne Ebene-1-Folder bestehen) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | Nur `stdio` (reine Python `>=3.11`-Stdlib, 0 Abhängigkeiten) | **99,0 %** bei Resolve (`39.780 → 387`); **99,6 %** auf 5-Server-Basis (`99.331 → 387`) | 0 externe Abhängigkeiten & AST-geprüft 0 Netzwerk-Imports; `<0,2 ms` BM25-Folding + `token-autopsy`-Cache-Forensik | **Nur `stdio`** (keine Web GUI, kein Streamable HTTP oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung statt verlustfreier Terse-Serialisierung |

*Praxis-Tipp:* Da `timeline.get_items` und `media_analysis` dichte, sich wiederholende Arrays ausgeben, senkt die Kombination aus **`Terse` unterhalb eines Ebene-1-Folders** (`mcp-diet` oder `mcp-compressor`) die Vorabkosten auf `387` Tokens und hält umfangreiche Timeline-JSON-Antworten verlustfrei kompakt.

---

## 60-Sekunden-Selbsttest & Entscheidungshilfe

### Resolve-Setup in 60 Sekunden offline messen

Während DaVinci Resolve lokal läuft (damit die MCP-Bridge auf `tools/list` antwortet), führen Sie diese rein lesenden Befehle ohne ausgehende Netzwerkverbindungen aus:

```bash
# 1. Kaltstart-Schema-Overhead pro Server und pro Tool messen
uvx hardfence mcp-audit

# 2. Sitzungskosten der letzten 7 Tage aufschlüsseln (Cache-Ausfälle vs. Ebene-2-Dumps)
uvx hardfence autopsy --days 7

# 3. Optional: Lokale stdio-Server in .mcp.json auf 387 Tokens/Runde falten
uvx hardfence mcp-diet enable --config .mcp.json
```

### Entscheidungshilfe

- **Ausschließlich Claude Code / Anthropic API ohne zusätzliche Middleware:** Aktivieren Sie `defer_loading: true` für `davinci-resolve` und sekundäre Kreativ-Server.
- **Gemischte lokale Resolve- und entfernte HTTP-/OAuth-Team-Server:** Setzen Sie **Atlassian Labs `mcp-compressor`** (mit `--shrinkfit` für große Timeline-Abfragen) ein.
- **Kombination von Resolve mit nicht vertrauenswürdigen Community-MCP-Plugins:** Nutzen Sie **`mcpproxy-go`** für BM25-Folding samt TPA-Quarantäne.
- **Schwere `timeline.get_items`- / Transkript-Schleifen über 30+ Runden:** Kombinieren Sie einen Ebene-1-Folder mit **`Terse`**, oder fragen Sie gezielt Ausschnitte über `clip_where` statt kompletter Timelines ab.
- **Lokale Multi-Client-Workstation (Cursor + Claude Code + Codex) mit Bedarf an abhängigkeitsfreiem `stdio`-Folding + Cache-Diagnose:** Verwenden Sie **`hardfence` (`mcp-diet` + `token-autopsy`)**.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `davinci-resolve` 39.780 Tokens (1.075 Tokens pro Tool) bei nur 37 Tools?
Alle 37 Tools sind Action-Multiplexer (`{action, params}`), die über 55 Sub-Kommandos, Parameterverträge, Versionshinweise und Sicherheitsregeln in lange `description`-Texte packen. Allein `timeline` umfasst `21.677 chars` (`6.142` Tokens), und die Top-5-Tools summieren sich auf `17.367` der `39.780` Roh-Tokens des Servers.

### 2. Wenn statische Minimierung `davinci-resolve` von 39.780 auf 3.411 Tokens (-91,4 %) reduziert, warum nicht einfach minimieren?
Weil statische Minimierung genau jene Prosa-`description`-Blöcke abschneidet, in denen `davinci-resolve` gültige `action`-Namen und `params`-Schlüssel dokumentiert. Bedarfsbasierte BM25-Suche (`mcp_discover` oder `get_tool_schema`) hält den Vorabpreis bei `387` Tokens und lädt den vollständigen, ungekürzten Docstring von `timeline` oder `timeline_item_color` erst dann nach, wenn tatsächlich geschnitten oder gegradet wird.

### 3. Warum sprengen DaVinci-Resolve-Sitzungen trotz aktiviertem Prompt Caching weiterhin das Token-Budget?
Lange Deliver-Exporte, `transcribe_audio`-Batches oder manuelles Grading auf der Color-Seite überschreiten regelmäßig die 5-Minuten-TTL des Prompt Cache. Sobald der Cache abläuft – oder Resolve neu startet und den Tool-Zustand verschiebt –, zahlt die nächste Eingabe erneut volle Cache-Write-Gebühren auf `39.780` Tokens (oder `99.331` Tokens auf der 5-Server-Workstation).

### 4. Kann `hardfence mcp-diet` verhindern, dass Base64-Standbilder oder riesige `get_transcript`-Dumps den Kontext fluten?
Ja, über eine harte Obergrenze: `mcp-diet` erzwingt eine deterministische `16KB`-Kürzung (`16.384 B`) mit Paginierungshinweisen bei übergroßen `tools/call`-Antworten. Wer mittelgroße Timeline-Arrays (`16KB–50KB`) jedoch zu 100 % verlustfrei behalten möchte, sollte **Terse** nachschalten oder bei Standbildern Datei-Exporte per `folder_path` statt Inline-Base64 nutzen.

---

## Verwandte Benchmarks & Navigation

- **Gesamttabelle (Flaggschiff):** [50 MCP-Tools im Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Überblick:** [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Verwandte NLE- & Kreativ-Benchmarks:** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **Sprachindex:** [Deutscher Benchmark-Index](../index.md)
