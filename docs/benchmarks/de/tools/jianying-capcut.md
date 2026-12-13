[English](../../en/tools/jianying-capcut.md) | [简体中文](../../zh-CN/tools/jianying-capcut.md) | [Deutscher Benchmark-Index](../index.md)

# Jianying / CapCut MCP (`jianying-mcp`) Token-Verbrauchs-Benchmark: 20 Tools, Docstring-Dict-Fallen & 94,2 % Folding

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


In der chinesischen Kurzvideo-Automatisierung schlägt **Jianying / CapCut MCP** ([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)) die Brücke zwischen natürlichsprachlichem Scripting und der lokalen Erzeugung von Jianying-Entwurfs-JSONs. Eine deterministische Python-AST-Extraktion aus dem öffentlichen Repository bestätigt **20 registrierte Tools mit einem Verbrauch von 6.718 Roh-Tokens pro Runde** (durchschnittlich **336 Tokens pro Tool**).

Hinter dieser Zahl von `6.718` Tokens verbirgt sich ein klassisches FastMCP-Anti-Pattern: Allein `add_text_segment` verbraucht **1.434 Tokens** (`21,3 %` des gesamten Servers), weil sein chinesischer Docstring 30 verschachtelte Dictionary-Schlüssel im Fließtext einbettet, während die JSON-Schema-Parameter bloß untypisierte `object`-Blöcke bleiben. Ein aggressives Kürzen der Docstrings auf `2.347` Tokens (`-65,1 %`) zerstört die Parameterkorrektheit, während ein bedarfsbasierter Schema-Abruf (`mcp_discover`) die Vorablast auf **387 Tokens pro Runde (-94,2 %)** drückt und bei Bedarf dennoch die vollständige Spezifikation zurückgibt.

> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`, Official MCP Registry: [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle unten aufgeführten Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet. Die eigenen Grenzen von `hardfence` (ausschließlich `stdio`-Transport, Anforderung `Python >=3.11`, harte `16KB`-Kürzung statt verlustfreier JSON-Neukodierung) sind ausdrücklich benannt, und alle lokalen Benchmark-Werte lassen sich offline über `uvx hardfence mcp-audit` nachvollziehen.

---

## Datenquelle & Kernergebnisse

| Kennzahl | Wert | Erläuterung |
| :--- | :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** (`public_repo_extracted`) | Deterministische AST-Extraktion der FastMCP-`@mcp.tool()`-Definitionen |
| **Evidenzreferenz** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (Commit `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | Formel: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Bereitgestellte Tools** | **20** | Verteilt auf 6 Module (`draft`, `track`, `video`, `text`, `audio`, `utility`) |
| **Roh-Schema-Kosten (Ebene 1)** | **6.718 Tokens pro Runde** | Mehrbyte-UTF-8-Zeichen chinesischer Docstrings erhöhen bytegewichtete Tokens |
| **Durchschnitt pro Tool** | **336 Tokens pro Tool** | Nach oben verzerrt durch `add_text_segment` (1.434) und `add_video_segment` (937) |
| **Minimierte Schema-Kosten** | **2.347** (von `6.718`, `-65,1 %`) | **Alleine unsicher**: entfernt im Text eingebettete Dict-Verträge |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens pro Runde** (`-94,2 %`) | `mcp_discover` + `mcp_invoke` liefert vollständiges Schema bei Bedarf |
| **Diagnose-Tags** | `Verbose prose`, `Deep schemas` | `avg_desc=518.3` chars (18/20 mehrteilig); maximale Schema-Tiefe `4` |

> **Faktische Umfangsprüfung:** Eine direkte Inspektion von `jianyingdraft/server.py` und `jianyingdraft/tool/*.py` bei Commit `f312beac6091c9580e85edb4094878916b7b983d` bestätigt **20 implementierte Tools** und **null Sticker-Tools**. Obwohl die Upstream-`README.md` `add_text_bubble` und `add_text_effect` nennt, existiert keine der beiden Funktionen in `jianyingdraft/tool/text_tool.py` oder in der Server-Registrierung.

---

## Architektur-Analyse: 20 verifizierte Tools & die Minimierungs-Falle

Über `jianyingdraft/tool/*.py` hinweg implementiert der Server eine sequenzielle Entwurfs-API:

- **`draft_tool.py` (3):** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1):** `create_track`
- **`video_tool.py` (8):** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2):** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4):** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2):** `find_effects_by_type`, `parse_media_info`

### Top 5 der token-schwersten Tools in `jianying-mcp`

| Rang | Tool-Name | Roh | Minimiert | Reduktion | Schema- & Docstring-Bloat-Mechanismus |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1.434** | **182** | -87,3 % | `2.984 chars` langer chinesischer Docstring mit 4 Python-Dict-Defaults (`style` 12 Schlüssel, `clip_settings` 7 Schlüssel, `border`/`stroke_style` 3 Schlüssel, `background` 8 Schlüssel = **30 verschachtelte Schlüssel**) + 4 `Examples:`; das Schema typisiert alle 4 Dicts nur als `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79,3 % | `1.815 chars` langer Docstring zu `target_start_end`- vs. `source_start_end`-Überlappungsregeln, `clip_settings`-Dict, `ToolResponse`-Struktur und 4 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80,5 % | `975 chars` langer Docstring mit 11 `property_name`-Optionen (`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`) + Ausschlussregeln, während `property_name` im Schema nur `string` ist |
| 4 | `add_audio_segment` | **463** | **174** | -62,4 % | `599 chars` langer Docstring für `target_start_end`, `source_start_end`, `speed`, `volume` und `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55,1 % | `469 chars` langer Docstring + 10 Parameter (`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### Warum statische Minimierung `jianying-mcp` unbrauchbar macht
1. **Die `Dict[str, Any]`-Docstring-Falle (`add_text_segment`: `1.434 → 182`):** Da `font`, `style`, `clip_settings`, `border` und `background` `Optional[Dict[str, Any]]` verwenden, erzeugt FastMCP `{"anyOf": [{"type": "object"}, {"type": "null"}]}` ohne **jegliche verschachtelte Property-Schemas**. Alle 30 Schlüssel (`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, RGB `[0,1]` vs. `#RRGGBB`) existieren *ausschließlich* im 2.984-Zeichen-Docstring. Das Abschneiden der Beschreibungen spart `-87,3 %` Tokens um den Preis fehlerhafter Styling-Aufrufe.
2. **Tiefe-4-`anyOf`-Verschachtelung:** `add_audio_effect` (`334 → 126`) und `add_video_effect` (`208 → 111`) nutzen `Optional[List[Optional[float]]]`, was zu 4-stufigen JSON-Schemas (`anyOf → array → items → anyOf[number, null]`) expandiert.

Bedarfsbasiertes BM25-Folding löst beides sauber: `hardfence mcp-diet` hält alle 20 Tools bei **387 Tokens pro Runde (-94,2 %)**, und `mcp_discover("text segment")` liefert den **vollständigen, ungekürzten `add_text_segment`-Docstring** genau dann, wenn Text gesetzt wird.

---

## Zwei-Ebenen-Kostenanalyse: ID-Verkettung & unbegrenzte Kataloge

### Ebene 1: Multi-Server-Stacking & UTF-8-Dichte
Allein beansprucht `jianying-mcp` `6.718` Roh-Tokens (`336` pro Tool durch ~3-Byte-UTF-8-Zeichen chinesischer Prosa). Innerhalb eines Multi-Server-Kreativ-Stacks – etwa neben unserer 5-Server-Workstation-Basis (**193 Tools = 99.331 → 387 Tokens pro Runde, `-99,6 %`**: `davinci-resolve` 37/39.780; `libtv` 70/38.413; `chrome-devtools` 33/9.165; `editroom` 44/8.502; `gbrain` 9/3.471) oder `comfy-mcp` (**39 Tools ≈ 19.341 Tokens pro Runde**) – lösen ungefaltete Schemas schnell Runde-1-Aufblähung und 5-Minuten-Prompt-Cache-TTL-Ausfälle aus.

### Ebene 2: `tools/call`-Payload-Schneeball & `limit=None`-Fallen
Die Entwurfserstellung verkettet sich sequenziell über mehrere Runden:
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
Jeder Schritt hängt ein `ToolResponse`-JSON (`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`) an den Verlauf. Schlimmer noch: **`find_effects_by_type(limit=None)`** (`381 → 117`) deckt 15 Kategorien (`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type` usw.) ab und nutzt standardmäßig `limit=None` (*„None bedeutet Rückgabe aller Einträge“*), was riesige Katalog-Dumps riskiert, während `add_text_animation` bei Nichtübereinstimmung `suggestions: all_suggestions` zurückgibt.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduzierung

| Lösung | Ebene & Transport | Belegte / berichtete Einsparung | Stärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`managed-api`, `mcp_toolset`) | **~85 %** Vorab-Reduktion (Anthropic Engineering) | Keine lokalen Proxies; schützt Prompt-Cache-Grenzen; entfaltet volle Dict-Prosa bei Bedarf | Gebunden an Anthropic API & Claude Code (nicht Cursor/Codex/Antigravity); überträgt volles Payload zur Indexierung; kein Ebene-2-Limit |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Ebene 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** vorab; optional `--shrinkfit` (>20k chars) | Rust-Kern (`Apache-2.0`) + Python/TS-Bindings; unterstützt HTTP/SSE/OAuth; wiederherstellbares `--shrinkfit` | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit (`stdio`, `streamable-http`, `sse`) | Hohe BM25-Top-K-Reduktion (umgeht 40/128-Limits) | Go-Binary + Web UI; TPA-Quarantäne gegen Tool Poisoning & SARIF-Scans | Daemon-Lebenszyklus und Quarantäne-Freigaben bringen Zusatzaufwand für Solo-Draft-Scripting; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 Isolation (`stdio`, `streamable-http`, `sse`) | Abhängig von Workspace-Aufteilung | Docker/Node.js-Web GUI mit isolierten Workspaces und Tool-Schaltern | Erfordert Docker + DB; kein automatisches BM25-Folding pro Runde im aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Ebene 2 (`stdio`, Python) | **59,1 %** GitHub-Payloads; **40 %–80 %+** JSON; **22,6 %** MCP-Ergebniskosten | Verlustfreie strukturelle Serialisierung (`__terse_dict__`, `__terse_table__`); unter Ebene-1-Foldern stapelbar | **Kein Ebene-1-`tools/list`-Folding**; einmaliger Format-Primer-Overhead; erfordert Ebene-1-Folder für Runde-1-Ersparnis |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit (`stdio`, Python `>=3.11`) | **94,2 %** Jianying (`6.718 → 387`); **99,6 %** 5-Server (`99.331 → 387`) | Reine Python-Stdlib (0 Abhängigkeiten, AST-geprüft 0 Netzwerk); `<0,2 ms` BM25-Folding; `16KB`-Cap bremst `limit=None`-Dumps; Offline-Forensik | **Nur `stdio`** (keine Web GUI, kein HTTP oder OAuth); Python `>=3.11`; harte `16KB`-Kürzung (`16.384 B`) statt verlustfreier Terse-Kompaktierung |

---

## Szenario-Entscheidungsmatrix & 60-Sekunden-CLI-Audit

| Szenario | Beste Wahl | Begründung |
| :--- | :--- | :--- |
| **Nur Claude Code**, ohne Middleware | **Anthropic Tool Search (`defer_loading`)** | Native ~85 % Vorab-Einsparung mit voller Dict-Entfaltung |
| **Lokales Jianying-Drafting in Cursor / Codex / Claude Code** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduziert `6.718 → 387` (`-94,2 %`), erhält volle `style`-Dict-Doku bei `mcp_discover`, kappt `limit=None`-Dumps bei `16KB` |
| **Kombination von `jianying-mcp` mit Remote-HTTP-/OAuth-MCPs** | **Atlassian Labs `mcp-compressor`** | Unterstützt Streamable HTTP, SSE, OAuth und `--shrinkfit` |
| **Nicht vertrauenswürdige Kreativ-MCPs Dritter** | **`mcpproxy-go`** | BM25-Lazy-Loading plus TPA-Quarantäne & SARIF-Prüfungen |
| **Durchsuchen kompletter `find_effects_by_type`-Listen ohne Kürzung** | **Ebene-1-Folder + `Terse`** | Faltet Schemas und komprimiert Effekt-JSON-Arrays verlustfrei |

Führen Sie diese drei Offline-Befehle (null Netzwerkaufrufe) aus und übergeben Sie bei `find_effects_by_type` explizite `keyword`- + `limit`-Argumente:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Häufig gestellte Fragen (FAQ)

### 1. Enthält `hey-jian-wei/jianying-mcp` Sticker-Tools oder `add_text_bubble` / `add_text_effect`?
Nein. Eine Prüfung von `jianyingdraft/server.py` und `jianyingdraft/tool/*.py` bei Commit `f312beac6091c9580e85edb4094878916b7b983d` bestätigt **20 implementierte Tools** und **null Sticker-Tools**. Obwohl die `README.md` `add_text_bubble` und `add_text_effect` erwähnt, existiert keines von beiden in `text_tool.py`.

### 2. Warum sollte man bei `jianying-mcp` nicht allein auf aggressive statische Docstring-Minimierung setzen?
`add_text_segment` (`1.434` Roh-Tokens) typisiert `style`, `clip_settings`, `border` und `background` als untypisiertes `Optional[Dict[str, Any]]` und dokumentiert alle 30 verschachtelten Schlüssel ausschließlich in Prosa. Statische Kürzung (`→ 182`) löscht diese Verträge; `mcp_discover` spart vorab **94,2 %** (`6.718 → 387`) und liefert die vollständige Dict-Dokumentation erst bei Bedarf nach.

### 3. Was verursacht Ebene-2-Antwortbloat in `jianying-mcp`?
Sequenzielle ID-Verkettung über `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` wiederholt `ToolResponse`-JSONs über alle Runden, während `find_effects_by_type` standardmäßig `limit=None` (*„None bedeutet Rückgabe aller Einträge“*) setzt und riesige Katalog-Dumps riskiert.

### 4. Warum löst `jianying-mcp` bereits mit nur 20 Tools das Tag `Deep schemas` aus?
FastMCP wandelt `Optional[List[Optional[float]]]` (`add_video_effect.params`, `add_audio_effect.params`) in 4 Ebenen tiefe JSON-Schemas (`anyOf → array → items → anyOf[number, null]`) um.

### 5. Wurde `jianying-mcp` lokal gemessen oder aus dem öffentlichen Repository extrahiert?
Es ist ausdrücklich als **Öffentliche Repository-Schema-Extraktion** (`public_repo_extracted`) gekennzeichnet und deterministisch aus `hey-jian-wei/jianying-mcp` Commit `f312beac6091c9580e85edb4094878916b7b983d` nach derselben `schema_minifier.py`-Formel wie bei unseren lokalen Einzelmessungen (`193` Tools = `99.331 → 387` Tokens pro Runde) berechnet.

---

## Verwandte Benchmarks
- [50 MCP-Tools im Token-Benchmark (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [EditRoom MCP Token-Benchmark](../tools/editroom.md)
- [Adobe Premiere Pro MCP Token-Benchmark](../tools/premiere-pro.md)
- [DaVinci Resolve MCP Token-Benchmark](../tools/davinci-resolve.md)
- [Deutscher Benchmark-Index](../index.md)
