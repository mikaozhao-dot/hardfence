[English](../../en/tools/libtv.md) | [简体中文](../../zh-CN/tools/libtv.md) | [Deutscher Benchmark-Index](../index.md)

# LibTV MCP Token-Benchmark: 70 Canvas-Tools, 38.413 Tokens pro Runde – und warum `$defs`/`oneOf`-Schemas statischer Minimierung widerstehen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Die Anbindung eines KI-Agenten an LibTV verwandelt mehrteilige Videoproduktion – Drehbuch, Sprachsynthese, Storyboard-Knotenverdrahtung, Videogenerierung und Timeline-Export – in eine einzige programmatische Leinwand. Auf einer realen Kreativ-Workstation **stellt `libtv` jedoch 70 einzelne Tools bereit, die in jeder Runde 1 insgesamt 38.413 Eingabe-Tokens beanspruchen** (`549` Tokens pro Tool im Schnitt).

Was `libtv` architektonisch von `davinci-resolve` (`39.780` Roh-Tokens) unterscheidet, ist **wie drastisch statische Schema-Minimierung hier versagt**. Während `davinci-resolve` beim Kürzen der Docstrings um `91,4 %` schrumpft, **verharrt `libtv` hartnäckig bei `23.787` minimierten Tokens – lediglich `-38,1 %` Einsparung und noch immer `61×` größer als der `387`-Token-Mikrokernel von `hardfence`**. Sein Bloat ist struktureller Natur: strikte, von Pydantic erzeugte `$defs`-Blöcke, `oneOf`-Operationsdiskriminatoren, `sha256`-Revisions-Regexes und komplexe Formularverträge direkt im JSON Schema.

> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`). Alle unten aufgeführten Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet. Die eigenen Grenzen von `hardfence` (ausschließlich `stdio`-Transport, Anforderung `Python >=3.11`, harte `16KB`-Antwortkürzung statt verlustfreier JSON-Neukodierung) sind ausdrücklich benannt, und sämtliche lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Datenquelle & Kernergebnisse

- **Datenquelle:** **Lokale Workstation-Messung** (`local_measured`)
- **Evidenzreferenz:** Antigravity-Workstation-MCP-Cache (`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`, 70 zwischengespeicherte Tool-Definitionen), deterministisch berechnet mit dem Token-Schätzer von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Bloat-Diagnose-Tags:** `Verbose prose` (ausufernde Prosa), `Deep schemas` (tiefe Schemas), `Redundant enums` (redundante Enums)

| Kennzahl | Gemessener Wert | Erläuterung |
| :--- | :---: | :--- |
| **Bereitgestellte Tools (`tool_count`)** | **70** | Vollständige Oberfläche für Storyboard, Node-Graph, Stimme, Agent & Export |
| **Unkomprimierte Vorab-Tokens (`raw_tokens`)** | **38.413 Tokens pro Runde** | Zweitschwerster Server im täglichen 5-Server-Workstation-Stack |
| **Durchschnitt pro Tool (`avg_tokens_per_tool`)** | **549 Tokens pro Tool** | Getrieben durch verschachtelte `$defs` und Graph-Mutationsverträge |
| **Statisch minimiertes Schema (`minified_tokens`)** | **23.787** (von `38.413`, **`-38,1 %`**) | Strukturelles JSON Schema widersteht der Minimierung |
| **Gefaltet über `hardfence mcp-diet` (`folded_tokens`)** | **387 Tokens pro Runde** | Fester `mcp_discover` + `mcp_invoke`-Mikrokernel (**`-99,0 %`**) |

Auf der offline gemessenen **5-Server-Basis** der Workstation (**193 Tools = 99.331 Tokens pro Runde** → **387 Tokens pro Runde**, **`-99,6 %`** gefaltet) entfallen auf `libtv` (`70` / `38.413`) und `davinci-resolve` (`37` / `39.780`) fast vier Fünftel des Kaltstart-Budgets neben `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) und `gbrain` (`9` / `3.471`). Kommt lokal noch `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde) hinzu, steigt der 6-Server-Stack mit `232` Tools auf über `118.000` (`118.672`) Tokens pro Runde.

---

## Architektur-Analyse: Canvas-Graph, `$defs` & langlebige asynchrone Orchestrierung

Anders als Action-Multiplexer, die ihre Logik in Fließtext verstecken, stellt `libtv` **70 stark typisierte JSON-Schema-Tools im Pydantic-Stil** über fünf funktionale Schichten bereit:

1. **Projekt, Drehbuch & Kontinuität (`create_project`, `create_script_v2`, `write_screenplay`, `check_continuity`, `read_project_context`)**
2. **Canvas-Knotengraph & Kantenverdrahtung (`create_node`, `update_node`, `delete_node`, `read_node`, `manage_group`, `apply_asset_to_canvas`)**
3. **Modellerkennung, Stimme & Generierung (`search_models`, `get_model`, `generate_video`, `generation_submit`, `design_voice`, `synthesize_speech`)**
4. **Headless-Agentensteuerung & interaktive Karten (`run_agent`, `get_agent_status`, `steer_agent_run`, `ask_followup_questions`, `answer_agent_questions`)**
5. **Timeline-Montage & langlebige Auslieferung (`apply_timeline_edit`, `export_readiness`, `export_video`, `prepare_project_delivery`)**

Da `libtv` Graph-Mutationen und Medienjobs strikt innerhalb des Schemas validiert – mit `$defs`, `oneOf`-Varianten, `minLength`/`maxLength`-Grenzen und Regex-Mustern wie `sha256-[a-f0-9]{64}` für `expectedRevision` und `idempotencyKey` –, verringert das bloße Kürzen von Beschreibungen das Grundgewicht kaum.

### Top 5 der schwersten Tools in `libtv`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Rolle & strukturelle Bloat-Treiber |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2.049** | **1.466** | Rendert interaktive, strukturierte Formularkarten (bis zu 3 Fragen, visuelle Vorschauen, Stimmproben, Sekundäraktionen zum Überspringen/Aktualisieren, `skill_template_selection` mit 12 Kandidaten). Definiert **6 verschachtelte `$defs`** (`FollowupAction`, `FollowupContext`, `FollowupFieldInput`, `FollowupOption`, `SecondaryAction`, `SkillTemplateIdentity`) mit strikten Längenbegrenzungen und bleibt nach Minimierung bei `1.466` Tokens. |
| 2 | `export_video` | **1.994** | **1.306** | Sendet idempotente, langlebige Kompositions-/Export-Jobs (`clips`, `audio_tracks`, `subtitles`, `reuse_clip_node_key`, `resume_task_id`) mit **5 verschachtelten `$defs`** (`ExportAudioTrack`, `ExportClip`, `ExportTransition`, `SubtitleCue`, `SubtitleTrack`), Millisekunden-Normalisierung, `>=0.2s` Mindestübergängen und `0.01s`-ASS-Untertitelprüfungen. |
| 3 | `update_node` | **1.740** | **693** | Ändert atomar Knotenparameter, Anzeigename, Inhalt sowie **gerichtete Canvas-Graph-Kanten** (`leftAdd`, `leftEnsure`, `leftRemove`, `rightAdd`, `rightEnsure`, `rightRemove`), abgesichert durch `expectedRevision`, `idempotencyKey` und `run=true`. |
| 4 | `create_node` | **1.609** | **618** | Erzeugt einen Canvas-Knoten, gerichtete `left`/`right`-Referenzkanten und Gruppenkoordinaten (`x`/`y`, `nodeType`, `model`, `params`, `idempotencyKey`, `run`); erfordert vorab `search_models` + `get_model` für den `inputContract`. |
| 5 | `generate_video` | **1.385** | **689** | Validiert (`run=false`) oder startet (`run=true`) langlebige Videogenerierung mit `startFrameNode`, `endFrameNode`, `referenceAudioNodes`, `referenceImageNodes`, `referenceVideoNodes` und `{{Node <nodeId>}}`-Prompt-Interpolation. |

*(Direkt dahinter folgen weitere Schwergewichte: `prepare_project_delivery` mit `1.343` roh / `950` minimiert, `run_agent` mit `1.318` / `881`, `export_readiness` mit `1.187` / `866` und `apply_timeline_edit` mit `1.166` / `1.046`, das 10 separate `oneOf`-Clip-Edit-Schemas bündelt und durch Minimierung nur 120 Tokens verliert.)*

---

## Zwei-Ebenen-Kostenanalyse: Warum `libtv` vor und während der Generierung Budget verbrennt

### Ebene 1: Warum strukturelle `$defs` Folding statt Minimierung brauchen

Selbst nach Ausführung von `minify_tool_schema()` belegen die 70 Tools von `libtv` weiterhin **23.787 minimierte Tokens** (`~12 %` eines 200k-Kontextfensters) in jeder einzelnen Sitzungsrunde. Der Grund liegt darin, dass `ask_followup_questions` (`1.466` minimiert), `export_video` (`1.306` minimiert), `apply_timeline_edit` (`1.046` minimiert) und `prepare_project_delivery` (`950` minimiert) ihre tiefen `$defs`- und `oneOf`-Validierungsbäume unverändert behalten. Erst bedarfsbasiertes BM25-Folding (`hardfence mcp-diet`, Top-K=4 Schemas pro Suchanfrage) drückt Runde 1 von `38.413` auf **`387` Tokens pro Runde (`-99,0 %`)** und liefert bei Bedarf über `mcp_discover` dennoch die komplette `$defs`-Struktur, sodass `expectedRevision` und `ExportClip` niemals scheitern.

Wie bei Desktop-NLEs verfallen zudem **5-Minuten-Prompt-Cache-TTLs während AIGC-Wartezeiten**: Wer 5–8 Minuten auf einen Multi-Shot-Batch von `generate_video` oder einen `run_agent`-Lauf wartet, verliert den Präfix-Cache und muss bei der nächsten Statusabfrage erneut `38.413` (oder `99.331` auf der 5-Server-Basis) Schema-Tokens als Cache Write bezahlen.

### Ebene 2: Single-Writer-Lock-Polling & Graph-Snapshot-Schneeball

Die Laufzeitarchitektur von `libtv` verstärkt das Wachstum des Ebene-2-Verlaufs (`tools/call`) über drei Schleifen:

1. **Single-Writer-Sperre & Task-Polling:** `run_agent` läuft headless und hält ein Single-Writer-Lock auf dem Canvas, wodurch Clients wiederholt `get_agent_status`, `task_status` oder `get_web_operation_status` pollen müssen (inklusive Abgleich von `cop_`-Schreibquittungen mit Task-IDs). Jede Polling-Antwort wächst in den Verlauf hinein.
2. **Vollständige Canvas-Projektions-Dumps:** Aufrufe von `read_project` oder `get_project_snapshot` liefern gesamte Knotengraphen, gerichtete Kantenlisten, Gruppenlayouts, Revisions-Hashes und Medien-URLs zurück. Erneutes Einlesen nach Bearbeitungen wiederholt Kilobytes an Knoten-JSON über alle verbleibenden Runden.
3. **Vertragsabfragen & Auslieferungspakete:** Pflichtaufrufe von `search_models` + `get_model` (`inputContract`-Ermittlung) vor `create_node`, `ask_followup_questions` (bis zu 12 Vorlagenkandidaten) sowie `prepare_project_delivery` (bis zu 100 Elemente und ein `1 MiB` UTF-8-Textbudget) vergrößern den Kontext im Sitzungsverlauf rapide.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäres Ziel | Transporte & Laufzeit | Gemessener / belegter Effekt | Kernstärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`tools/list`) | Managed API / `mcp_toolset` (0 lokaler Proxy) | **~85 %** Vorab-Reduktion ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Kein lokaler Proxy nötig; schützt serverseitige Prompt-Cache-Grenzen | Gebunden an Anthropic API & Claude Code (nicht in Cursor, Codex CLI, Antigravity); verkleinert keine Ebene-2-Canvas-/Polling-Dumps |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Ebene 1 + optional Ebene 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** Schema-Reduktion; `--shrinkfit` kappt `>20.000` chars | Ideal, wenn der entfernte MCP-Endpunkt über Streamable HTTP/SSE + OAuth läuft; wiederherstellbares `--shrinkfit` | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit | `stdio`, `streamable-http`, `sse` (Go-Daemon + Web UI) | Hohe Vorab-Reduktion per BM25; umgeht Cursor-40-Tool- & OpenAI-128-Tool-Limits | Umgeht Cursors 40-Tool-Obergrenze (`libtv` hat allein **70** Tools); TPA-Quarantäne + SARIF-Scans | Daemon + Web UI + Quarantäne-Freigabe erzeugen Betriebsaufwand für Einzelanwender; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 (Workspace-Isolation) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | Abhängig von manueller Workspace-Aufteilung | Klare Web GUI zur Trennung von Storyboard-/AIGC-Workspaces und Coding-Workspaces | Schwerer Docker/Node.js- + DB-Stack; innerhalb eines aktiven Workspace laden alle **70** `libtv`-Tools (`38.413` Tokens) weiter vollständig; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Ebene 2** (`tools/call`) | Nur `stdio` (Python `terse-mcp`) | **59,1 %** bei GitHub-API-Payloads; **40 %–80 %+** bei ausführlichem JSON; **22,6 %** bei MCP-Ergebniskosten | Verlustfreie Serialisierung via `__terse_dict__` + `__terse_table__` schrumpft repetitive `get_project_snapshot`- / `search_models`-Knotenarrays | Faltet **keine** Vorab-`tools/list`-Schemas (`38.413` Tokens pro Runde bleiben ohne Ebene-1-Folder bestehen) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | Nur `stdio` (reine Python `>=3.11`-Stdlib, 0 Abhängigkeiten) | **99,0 %** bei LibTV (`70` Tools, `38.413 → 387`); **99,6 %** auf 5-Server-Basis (`99.331 → 387`) | 0 externe Abhängigkeiten & AST-geprüft 0 Netzwerk-Imports; `<0,2 ms` BM25-Folding + `token-autopsy`-Cache-Forensik | **Nur `stdio`** (für entferntes HTTP/SSE ohne `stdio`-Bridge lieber `mcp-compressor` oder `mcpproxy-go` nutzen); erfordert Python `>=3.11`; harte `16KB`-Kürzung statt verlustfreier Terse-Neukodierung |

*Hinweis zur 40-Tool-Grenze von Cursor:* Da `libtv` bereits allein **70 Tools** exponiert, sprengt das gleichzeitige Einhängen weiterer Server sofort clientseitige Tool-Limits (wie Cursors 40-Tool-Schwelle). Ein vorgeschalteter Folding-Proxy (`mcp-diet`, `mcp-compressor` oder `mcpproxy-go`) reduziert die sichtbare Oberfläche auf 2–5 Meta-Tools.

---

## 60-Sekunden-Selbsttest & Entscheidungshilfe

### LibTV- & Multi-Server-Footprint offline messen

```bash
# 1. tools/list-Overhead pro Server und die schwersten Schemas prüfen
uvx hardfence mcp-audit

# 2. Prüfen, ob 5-Minuten-Cache-Ausfälle bei Renderings oder Snapshot-Dumps stärker ins Gewicht fallen
uvx hardfence autopsy --days 7

# 3. Lokale stdio-Server in .mcp.json auf 387 Tokens/Runde falten
uvx hardfence mcp-diet enable --config .mcp.json
```

### Entscheidungshilfe

- **LibTV angebunden über entferntes Streamable HTTP / SSE / OAuth:** Wählen Sie **Atlassian Labs `mcp-compressor`** oder **`mcpproxy-go`** (`hardfence` proxied derzeit ausschließlich `stdio`-Transporte).
- **Reiner Claude-Code- / Anthropic-API-Workflow:** Aktivieren Sie `defer_loading: true` für `libtv`, um lokale Proxy-Prozesse zu vermeiden.
- **Häufige `get_project_snapshot`- / `search_models`-JSON-Arrays in langen Storyboard-Sitzungen:** Schalten Sie **`Terse`** unter Ihren Ebene-1-Folding-Proxy, um Knotengraph-Listen verlustfrei zu komprimieren.
- **Lokaler `stdio`-Kreativ-Stack (LibTV + DaVinci Resolve + EditRoom) über Cursor / Claude Code / Codex:** Nutzen Sie **`hardfence`**, um alle 193 Basis-Tools ohne externe Abhängigkeiten von `99.331` auf `387` Tokens pro Runde (`-99,6 %`) zu falten.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kürzt statische Schema-Minimierung `libtv` nur von 38.413 auf 23.787 Tokens (-38,1 %)?
Weil `libtv` seine Domänenregeln strukturell in JSON-Schema-`$defs` (`FollowupFieldInput`, `ExportClip`, `SubtitleCue`), `oneOf`-Diskriminatoren (`apply_timeline_edit`), Enum-Listen und `sha256`-Revisions-Regexes codiert statt nur in Fließtext. Minimierung belässt diese Strukturfelder im Schema (`38.413` → `23.787` minimierte Tokens); erst bedarfsbasiertes BM25-Folding (`387` Tokens pro Runde) erzielt `-99,0 %` Einsparung.

### 2. Verliert das Folding von `libtv` in `mcp_discover` + `mcp_invoke` `$defs`-Prüfungen wie `expectedRevision` oder `ExportClip`?
Nein. Sobald der Agent per `mcp_discover` nach Videoexport oder Knoten-Updates sucht, liefert `mcp-diet` ausschließlich für die passenden Top-Tools das vollständige Schema inklusive aller verschachtelten `$defs` und `idempotencyKey`-Regexes, anstatt in jeder Runde alle 70 Tools vorzuladen.

### 3. Warum verbrauchen mehrteilige LibTV-Sitzungen so viele Tokens, selbst wenn das Modell nur `get_agent_status` pollt?
Zwei Effekte verstärken sich: Jede Wartezeit über 5 Minuten auf `run_agent` oder `generate_video` lässt den vorgelagerten Prompt Cache ablaufen und berechnet erneut `38.413` Schema-Tokens (bzw. `99.331` im 5-Server-Stack); gleichzeitig werden frühere `read_project`-/`get_project_snapshot`- und Status-Polling-JSONs in jeder Folgerunde mitgeschleppt.

### 4. Was passiert, wenn `read_project` oder `prepare_project_delivery` das `16KB`-Limit von `hardfence` überschreitet?
`hardfence mcp-diet` schneidet Ausgaben deterministisch bei `16KB` (`16.384 B`) ab und gibt Paginierungs- bzw. Eingrenzungshinweise zurück (etwa einzelne Knoten per `read_node` statt des gesamten Canvas abzurufen). Falls Sie zwingend verlustfreie Komplett-JSONs oberhalb von `16KB` benötigen, kombinieren Sie einen Ebene-1-Folder mit **Terse** oder Atlassian `mcp-compressor --shrinkfit`.

---

## Verwandte Benchmarks & Navigation

- **Gesamttabelle (Flaggschiff):** [50 MCP-Tools im Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Überblick:** [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Verwandte Kreativ- & AIGC-Benchmarks:** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Sprachindex:** [Deutscher Benchmark-Index](../index.md)
