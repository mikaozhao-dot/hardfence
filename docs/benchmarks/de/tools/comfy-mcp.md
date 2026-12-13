[English](../../en/tools/comfy-mcp.md) | [简体中文](../../zh-CN/tools/comfy-mcp.md) | [Deutscher Benchmark-Index](../index.md)

# ComfyUI MCP (`comfy-mcp`) Token-Benchmark: 39 Tools, ≈ 19.341 Tokens pro Runde und der 109-KB-Ausgabe-Absturz im Upstream

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Wer `comfy-cli` hinter einem MCP-Server kapselt, macht ComfyUI-Node-Pipelines zu einer agentengesteuerten Bild- und Videofabrik: Vorlagen durchsuchen, `object_info`-Knotenverdrahtungen prüfen, Workflow-Slots anpassen, Graphen validieren und `prompt_id`-Jobs aus Claude Code oder Cursor heraus pollen. Doch das Aktivieren von **`comfy-mcp` fügt 39 Tools ≈ 19.341 Eingabe-Tokens pro Runde hinzu** (durchschnittlich `496` Tokens pro Tool) – zusätzlich zum bestehenden MCP-Stack.

Wird `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde; `17.510` in der `comfy_mcp` v0.10.0-Live-Probe) neben der **5-Server-Basis** der Workstation (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **`193` Tools / `99.331` Tokens pro Runde**, gefaltet `387` Tokens pro Runde bei `-99,6 %`) eingehängt, erreicht der 6-Server-Stack **`232` Tools und überschreitet `118.000` Tokens (`118.672` Tokens pro Runde)**, noch bevor der Agent ein einziges Bild generiert hat. Noch aufschlussreicher ist ein Eingeständnis im eigenen Schema von `comfy-mcp`, warum Ebene-2-Limits unverzichtbar sind: Sein `discover`-Tool brachte früher Clients zum Absturz, weil der Standardwert `~63 KB` (`~109 KB` formatiert) zurückgab und `MAX_MCP_OUTPUT_TOKENS` sprengte.

> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`). Alle unten aufgeführten Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet. Die eigenen Grenzen von `hardfence` (ausschließlich `stdio`-Transport, Anforderung `Python >=3.11`, harte `16KB`-Antwortkürzung statt verlustfreier JSON-Neukodierung) sind ausdrücklich benannt, und sämtliche lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Datenquelle & Doppel-Telemetrie-Hinweis

- **Datenquelle:** **Lokale Workstation-Messung** (`local_measured`)
- **Evidenzreferenz:** Lokale `stdio`-Probe (`mcp_probe.probe_server`) über `comfy_mcp.server:main` (`comfy_mcp` v0.10.0), deterministisch berechnet mit dem Token-Schätzer von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Bloat-Diagnose-Tags:** `Verbose prose` (ausufernde Prosa), `Deep schemas` (tiefe Schemas), `Metadata noise` (Metadaten-Rauschen)

| Kennzahl | Gemessener Wert | Erläuterung |
| :--- | :---: | :--- |
| **Bereitgestellte Tools (`tool_count`)** | **39** | Kapselt `comfy-cli`-Vorlagen, `object_info`, Workflow-Slots, Jobs & Ausgaben |
| **Vorab-Tokens (festgeschriebene Benchmark-Basis)** | **≈ 19.341 Tokens pro Runde** | R2-Workstation-Basis (`496` Tokens pro Tool; hebt 6-Server-Stack auf >`118.000`) |
| **Statisch minimiertes Schema (`minified_tokens`)** | **3.909** (von `19.341` / live `17.510`) | Aus dem Live-Snapshot von `comfy_mcp` v0.10.0 (`-77,7 %` ggü. Live-Rohwert `17.510`) |
| **Gefaltet über `hardfence mcp-diet` (`folded_tokens`)** | **387 Tokens pro Runde** | Fester `mcp_discover` + `mcp_invoke`-Mikrokernel (**`-98,0 %`** ggü. `19.341`) |

*Hinweis zu Telemetrie & Methodik:* In der festgeschriebenen Workstation-Benchmark-Suite steht `comfy-mcp` für **`39` Tools ≈ `19.341` Tokens pro Runde** (`496` im Schnitt, `-98,0 %` gefaltet auf `387`, wodurch die 5-Server-Basis von `99.331` auf `118.672` / `>118.000` Tokens pro Runde wächst). Eine erneute Live-Probe des lokal installierten `comfy_mcp`-v0.10.0-Pakets ergibt **`17.510` Roh-Tokens (`3.909` minimierte Tokens)** über exakt dieselben `39` Tools – und alle fünf `top_heavy_tools`-Einzelwerte unten stammen direkt aus diesem v0.10.0-Live-Snapshot.

---

## Architektur-Analyse: `comfy-cli`-Wrapper, Vorlagengalerien & Slot-Overrides

`comfy-mcp` stellt 39 Tools rund um `comfy-cli` bereit: Workflow-Suche (`search_templates`, `get_template`, `fetch_template`, `discover`), Live-Node-Inspektion (`nodes`, `node_dependencies`, `workflow_deps`), Parametrisierung von Frontend-JSONs (`list_workflow_slots`, `set_workflow_slot`, `vary_workflow`, `validate_workflow`), Ausführung & Lebenszyklus (`run_workflow`, `run_template`, `job`, `free_memory`, `get_logs`) sowie Asset- und Modellverwaltung (`search_models`, `download_model`, `fetch_outputs`).

Anders als `libtv` (dessen Bloat vor allem in strukturellen `$defs` liegt) bläht `comfy-mcp` Ebene 1 durch ausführliche `Args:`- / `Gotchas:`- / `Freshness:`-Docstrings in Kombination mit mehrstufigen Abfrageparametern und doppelten Override-Schemas (`"ADDR=VALUE"`-Strings vs. strukturierte `$defs`-Objekte) auf.

### Top 5 der schwersten Tools in `comfy-mcp` (`comfy_mcp` v0.10.0 Live-Probe)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Rolle & Bloat-Treiber |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **`2.401 chars` langer Docstring** rund um `comfy templates ls` (~558 Galerie-Einträge) mit zweistufigem Phrasen-/Vollwort-Matching, `exclude_api`-Filterung (trennt bezahlte `API`-Cloud-Vorlagen von kostenlosen lokalen) und 24-Stunden-Cache-Warnungen. |
| 2 | `nodes` | **770** | **259** | Multi-Mode-`object_info`-Kataloginspektor (`search`, `get`, `list`, `upstream`, `downstream`, `path`, `types`, `categories`) mit **13 Parametern** (`action`, `query`, `name`, `produces`, `accepts`, `category`, `pack`, `label`, `limit`, `from_type`, `to_type`, `max_depth`, `max_paths`). |
| 3 | `set_workflow_slot` | **719** | **213** | Parametrisiert Frontend-Workflow-Slots (`comfy workflow set-slot`) über `"ADDR=VALUE"`-Strings (mit `json.loads`-Typkonvertierung) oder strukturierte **`$defs/SlotOverride`**-Objekte (`address`, `value`), um Literale wie `"true"` oder `"123"` als Strings zu bewahren. |
| 4 | `vary_workflow` | **719** | **237** | Kombiniert Slot-Wertelisten über einen Frontend-Workflow (`comfy workflow vary`) für Batch-Varianten-JSONs mittels **`$defs/SlotVariants`** (`address`, `values`) oder `"ADDR=[...]"`. |
| 5 | `run_workflow` | **694** | **112** | **`2.013 chars` langer Docstring** für `comfy run --workflow`: steuert synchrones `wait` vs. asynchrones `prompt_id`-Polling (`job`), ein `110s`-Client-Timeout, `confirm_spend`-Guthabenprüfung und OOM-Debugging per `get_logs`. |

---

## Zwei-Ebenen-Kostenanalyse & reale ComfyUI-Fehlerbilder

### Ebene 1: Vorab-Docstring-Steuer & Cache-Ablauf bei langen Renderings

Mit **≈ `19.341` Tokens pro Runde** (`17.510` in der v0.10.0-Live-Probe) frisst `comfy-mcp` fast 10 % eines 200k-Kontextfensters, noch bevor ein Workflow gewählt ist. Schlimmer noch: `run_workflow` verweist ausdrücklich auf eine `110s`-Wartegrenze und asynchrones `job`-Polling für Wan-, Flux- oder Video-Diffusions-Renderings, die regelmäßig **5 Minuten** überschreiten. Läuft eine ComfyUI-Generierung 6–10 Minuten oder löst ein VRAM-OOM mit `restart_comfyui` + `free_memory` aus, verfällt der 5-Minuten-Prompt-Cache – der nächste `job(action="status")`- oder `get_logs`-Aufruf zahlt dann erneut volle Cache-Write-Gebühren auf `19.341` Tokens (oder über `118.000` Tokens im 6-Server-Kreativstack).

### Ebene 2: Belegte Upstream-Evidenz für den 109-KB-Ausgabe-Absturz

`comfy-mcp` liefert einen der klarsten dokumentierten Belege im gesamten MCP-Ökosystem dafür, warum Ebene-2-Ausgabelimits nötig sind. Der `discover`-Docstring (`comfy_mcp` v0.10.0) hält wörtlich fest:

> *„Standardmäßig wurden früher alle 35 Schema-Bodies zurückgegeben – rund 63 KB von der CLI und ~109 KB im formatierten Zustand, was ein Standard-Limit überschritt und das Tool mit seinen Standardwerten unaufrufbar machte. Gemessen unter comfy-cli 1.15.0.“*

Da MCP-Clients `MAX_MCP_OUTPUT_TOKENS` (typischerweise `25.000` Tokens) per Hartkürzung mitten im JSON durchsetzen, treffen übergroße Antworten kaputt ein. Drei weitere Ebene-2-Risiken treten in ComfyUI-Sitzungen täglich auf:

1. **Unpaginierte Katalog- & Node-Graph-Dumps:** Ein `search_templates`-Aufruf über ~558 Galerie-Einträge oder `nodes(action="list")` auf einer Workstation voller Custom-Node-Packs (`object_info`) flutet den Gesprächsverlauf mit Kilobytes an Node-Definitionen.
2. **Inline-Base64-Bildvorschauen:** `fetch_outputs(inline_images=True)` legt Base64-kodierte Bilddaten (nur durch `_INLINE_IMAGE_MAX_BYTES` begrenzt) direkt in die Konversationshistorie statt `url_only=True` oder Dateipfade über `out_dir` zu verwenden.
3. **Validierungs-Blindflecken erzeugen Retry-Schleifen:** `validate_workflow` nennt vier blinde Flecken: `(1)` fehlende Pflicht-Inputs, `(2)` `COMFY_DYNAMICCOMBO_V3`-Sub-Inputs, `(3)` veraltete UI-Export-JSONs, die ohne Knotenprüfung `valid: true` liefern (sofern man `non_node_key`-Warnungen übersieht), und `(4)` fehlende VRAM-/OOM-Schätzung. Zudem wandelt `"6.text=true"` in `set_workflow_slot` Strings per `json.loads` still in Booleans um, sofern nicht `$defs/SlotOverride` genutzt wird – ein Garant für mehrstufige Fehlerschleifen.

`hardfence mcp-diet` faltet alle 39 Tools von `19.341` auf **`387` Tokens pro Runde (`-98,0 %`)**, lädt die vollständigen Schemas von `set_workflow_slot` oder `validate_workflow` erst bei Bedarf (sodass `Gotchas:`-Hinweise im Gegensatz zu blinder statischer Kürzung erhalten bleiben) und erzwingt bei `16KB` (`16.384 B`) eine deterministische Kürzung mit Paginierungshinweisen.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

| Lösung | Primäres Ziel | Transporte & Laufzeit | Gemessener / belegter Effekt | Kernstärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`tools/list`) | Managed API / `mcp_toolset` (0 lokaler Proxy) | **~85 %** Vorab-Reduktion ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Keine lokalen Proxy-Prozesse; schützt serverseitige Prompt-Cache-Grenzen | Gebunden an Anthropic API & Claude Code (nicht in Cursor, Codex CLI, Antigravity); keine Ebene-2-Antwortkürzung/-komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Ebene 1 + optional Ebene 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** Schema-Reduktion; `--shrinkfit` kappt `>20.000` chars | Unterstützt Remote-HTTP/SSE/OAuth (praktisch für entfernte Cloud-GPU-ComfyUI-Instanzen); wiederherstellbares `--shrinkfit` | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit | `stdio`, `streamable-http`, `sse` (Go-Daemon + Web UI) | Hohe Vorab-Reduktion per BM25; umgeht Cursors 40-Tool-Grenze | TPA-Quarantäne & SARIF-Scans (hilfreich bei Prompt-Injection-Risiken in Custom-Node-Dokus Dritter) | Daemon + Web UI + Quarantäne-Freigabe bringen Zusatzaufwand für Einzelplatz-Workstations; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 (Workspace-Isolation) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | Abhängig von manueller Workspace-Aufteilung | Klare Web GUI zur Trennung von AIGC-/ComfyUI-Workspaces und Coding-Workspaces | Schwerer Docker/Node.js- + DB-Stack; faltet die 39 Tools innerhalb eines aktiven ComfyUI-Workspace nicht; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Ebene 2** (`tools/call`) | Nur `stdio` (Python `terse-mcp`) | **59,1 %** bei GitHub-API-Payloads; **40 %–80 %+** bei ausführlichem JSON; **22,6 %** bei MCP-Ergebniskosten | Verlustfreie Serialisierung via `__terse_dict__` + `__terse_table__` komprimiert repetitive `search_templates`- / `nodes`-JSON-Arrays | Faltet **keine** Vorab-`tools/list`-Schemas (`19.341` Tokens pro Runde bleiben ohne Ebene-1-Folder erhalten) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | Nur `stdio` (reine Python `>=3.11`-Stdlib, 0 Abhängigkeiten) | **98,0 %** bei `comfy-mcp` (`39` Tools, `19.341 → 387`); **99,6 %** auf 5-Server-Basis (`99.331 → 387`) | 0 externe Abhängigkeiten & AST-geprüft 0 Netzwerk-Imports; `<0,2 ms` BM25-Folding + `16KB`-Schutzgrenze + `token-autopsy` | **Nur `stdio`** (keine Web GUI, kein Streamable HTTP oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung statt verlustfreier Terse-Neukodierung |

---

## 60-Sekunden-Selbsttest & Entscheidungshilfe

### ComfyUI-MCP-Footprint offline messen

```bash
# 1. Kaltstart-tools/list-Overhead über comfy-mcp und alle lokalen Server messen
uvx hardfence mcp-audit

# 2. Historische Sitzungen auf 5-Minuten-Cache-Ausfälle bei Renderings vs. Ebene-2-JSON-Dumps prüfen
uvx hardfence autopsy --days 7

# 3. Lokale stdio-MCP-Server in .mcp.json auf 387 Tokens/Runde falten
uvx hardfence mcp-diet enable --config .mcp.json
```

### Entscheidungshilfe

- **ComfyUI auf einer entfernten Cloud-GPU über Streamable HTTP / SSE / OAuth:** Nutzen Sie **Atlassian Labs `mcp-compressor`** (mit `--shrinkfit`) oder **`mcpproxy-go`**.
- **Reiner Claude-Code- / Anthropic-API-Workflow:** Aktivieren Sie `defer_loading: true` für `comfy-mcp`.
- **Intensives Durchsuchen von `nodes` / `search_templates` ohne Feldverlust:** Stapeln Sie **`Terse`** unter einen Ebene-1-Folding-Proxy und übergeben Sie bei `fetch_outputs` stets `url_only=True` oder `out_dir` statt `inline_images=True`.
- **Lokale Workstation (`comfy-mcp` + DaVinci Resolve + LibTV) über Cursor / Claude Code / Codex:** Nutzen Sie **`hardfence` (`mcp-diet` + `token-autopsy`)**, um den gesamten Multi-Server-Stack auf `387` Tokens pro Runde zu fixieren.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum nennen Benchmarks für `comfy-mcp` 39 Tools ≈ 19.341 Tokens pro Runde, während eine aktuelle v0.10.0-Probe 17.510 Tokens misst?
Der Wert `19.341` Tokens pro Runde ist die festgeschriebene R2-Workstation-Benchmark-Basis (`496` im Schnitt, `-98,0 %` gefaltet auf `387`, was den 6-Server-Stack über `118.000` Tokens pro Runde hebt). Eine direkte Re-Probe des lokalen `comfy_mcp`-v0.10.0-Pakets liefert aufgrund kleinerer Docstring-Anpassungen zwischen Releases `17.510` Roh-Tokens (`3.909` minimierte Tokens) über dieselben `39` Tools.

### 2. Warum sollte man bei `comfy-mcp` keine blinde statische Minimierung einsetzen?
Tools wie `validate_workflow` (`1.259 chars` Docstring) und `set_workflow_slot` dokumentieren entscheidende Grenzfälle im Fließtext – etwa die 4 Validierungs-Blindflecken, das `110s`-Ausführungs-Timeout und die `json.loads`-Typkonvertierung von Strings zu Booleans ohne `$defs/SlotOverride`. `mcp-diet` hält den Vorabpreis bei `387` Tokens, liefert die komplette `Gotchas:`-Dokumentation aber exakt bei Bedarf nach.

### 3. Warum lief das eigene `discover`-Tool von `comfy-mcp` früher in Ausgabe-Limits?
Wie in `comfy_mcp` v0.10.0 dokumentiert, erzeugte die standardmäßige Rückgabe aller 35 CLI-Schema-Bodies `~63 KB` roh (`~109 KB` formatiert), was Client-Limits wie `MAX_MCP_OUTPUT_TOKENS` (`25.000`) überstieg und zu Abbrüchen mitten im JSON führte. Die `16KB`-Leitplanke von `hardfence` schützt vor vergleichbaren unpaginierten Dumps in `nodes` oder `search_templates`.

### 4. Wie lässt sich der Token-Verbrauch in `run_workflow` + `fetch_outputs`-Schleifen weiter senken?
Setzen Sie bei der Suche nach kostenlosen lokalen Vorlagen stets `exclude_api=True`, verwenden Sie `$defs/SlotOverride`-Objekte statt roher String-Zuweisungen, rufen Sie `fetch_outputs` mit `out_dir` oder `url_only=True` auf (ohne `inline_images=True`-Base64-Ballast) und falten Sie Vorab-Schemas auf `387` Tokens, damit >5-minütige Diffusions-Renderings keinen `19.341+`-Token-Cache-Miss auslösen.

---

## Verwandte Benchmarks & Navigation

- **Gesamttabelle (Flaggschiff):** [50 MCP-Tools im Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Überblick:** [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- **Verwandte AIGC- & 3D-Benchmarks:** [LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Sprachindex:** [Deutscher Benchmark-Index](../index.md)
