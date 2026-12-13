[English](../../en/tools/blender.md) | [简体中文](../../zh-CN/tools/blender.md) | [Deutscher Benchmark-Index](../index.md)

# Blender MCP (`blender-mcp`) Token-Verbrauchs-Benchmark: 26 offizielle Tools, RST-Doku-Bloat & 93,0 % Folding

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Wenn Kreativ-Ingenieure „Blender MCP“ hören, denken viele zunächst an Marketplace-Plugins von Drittanbietern für Polyhaven-Texturen oder Sketchfab-Modelle. Die Prüfung der **offiziellen `blender-mcp`-Erweiterung von Blender Lab** (`ant.dir.gh.blender.blender-mcp`) zeigt jedoch eine völlig andere, ingenieurorientierte **26-Tool-Architektur**, die **5.551 Roh-Tokens pro Runde** verbraucht (**214 Tokens pro Tool**).

Überraschenderweise ist Blenders größter Vorab-Token-Fresser gar nicht 3D-Geometrie: **31,8 % (`1.767` Tokens)** stammen aus nur **drei gebündelten RST-Dokumentations-Tools** (`get_python_api_docs`, `search_manual_docs`, `search_api_docs`), verstärkt durch Pydantic-Metadaten-Rauschen (`title`/`outputSchema`/`annotations`) und doppelte Tool-Paare für interaktiven Betrieb vs. CLI. Durch Folding dieser 26 Tools über `hardfence mcp-diet` sinkt die Last in Runde 1 auf **387 Tokens pro Runde (-93,0 %)**.

> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`, Official MCP Registry: [`io.github.mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence), GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle unten aufgeführten Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet. Die eigenen Grenzen von `hardfence` (ausschließlich `stdio`-Transport, Anforderung `Python >=3.11`, harte `16KB`-Kürzung statt verlustfreier JSON-Neukodierung) sind ausdrücklich benannt, und alle lokalen Benchmark-Werte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Datenquelle & Kernergebnisse

| Kennzahl | Wert | Erläuterung |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** (`local_measured`) | Live-`stdio`-`tools/list`-Messung via `mcp_probe.probe_server` |
| **Evidenzreferenz** | Claude-Desktop-Erweiterung `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), Ext `v1.0.1` / Pkg `v1.0.0`, `GPL-3.0-or-later`) | Formel: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Bereitgestellte Tools** | **26** | Interaktives + `--background`-CLI-`bpy`, RST-Doku, `.blend`-Diagnose, Szene/Viewport |
| **Roh-Schema-Kosten (Ebene 1)** | **5.551 Tokens pro Runde** | Allein `1.767` Tokens (`31,8 %`) aus 3 RST-Doku-Tools |
| **Durchschnitt pro Tool** | **214 Tokens pro Tool** | Nach oben verzerrt durch `get_python_api_docs` (806) und FastMCP-Metadaten |
| **Minimierte Schema-Kosten** | **1.982** (von `5.551`, `-64,3 %`) | Entfernt `title`, `outputSchema`, `annotations` und lange RST-Prosa |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens pro Runde** (`-93,0 %`) | Fester `mcp_discover` + `mcp_invoke`-Mikrokernel |
| **Diagnose-Tags** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `56` `title`-Felder; `24/26` `outputSchema`; `26/26` `annotations`; 22-Elemente-Enum `area_ui_type` |

> **Hinweis zum Ökosystem-Umfang:** Dieser Benchmark misst das **offizielle `blender-mcp` von Blender Lab** (`https://projects.blender.org/lab/blender_mcp`), dessen 26 verifizierte Tools **null** Polyhaven-, Sketchfab-, Hyper3D-Rodin- oder Hunyuan3D-Integrationen enthalten. Der separate Community-Fork `ahujasid/blender-mcp` stellt Marketplace-Asset-Tools auf einer anderen Schema-Oberfläche bereit und wird nicht mit dieser offiziellen 26-Tool-Messung vermischt.

---

## Architektur-Analyse: 26 Tools, duale CLI-Paare & Metadaten-Bloat

Blender Labs `blender-mcp` gliedert 26 Tools in sechs Gruppen:

1. **Python-Ausführung (2):** `execute_blender_code` (live im interaktiven Blender-Addon `bpy` mit `result`-Dict) und `execute_blender_code_for_cli` (`blender --background <blend_file>`).
2. **Gebündelte RST-Dokumentation (3):** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Blend-Datei-Diagnose – Interaktiv + `*_for_cli` Dual-Paare (10):** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 `*_for_cli`-Spiegelungen.
4. **Szenengraph-Inspektion (2):** `get_objects_summary`, `get_object_detail_summary`.
5. **Viewport-Screenshots, Layout & Renderings (5):** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **Workspace-Navigation (4):** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### Top 5 der token-schwersten Tools in Blender Lab `blender-mcp`

| Rang | Tool-Name | Roh | Minimiert | Reduktion | Ursache des Bloats |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90,1 % | `2.459 chars` langer Docstring für `*`- / `X.*`-Suche und 6 Antwort-`kind`-Varianten (`exact` mit 32-KB-Kappung, `namespace`, `definition`, `partial`, `suggestions`, `missing`) + `outputSchema` & `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76,5 % | `1.065 chars` langer Docstring zu Whitespace-Tokenisierung, Stoppwort-Filterung, `context` und `index`-Erweiterung über gebündelte Handbuch-RSTs + `outputSchema` & `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76,3 % | `1.074 chars` langer Docstring analog zu `search_manual_docs` über gebündelte Python-API-RSTs + `outputSchema` & `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33,9 % | **22-teiliges `area_ui_type`-Enum** (`VIEW_3D` bis `PREFERENCES`) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71,0 % | `345 chars` langer Docstring für `bpy`, `result`-Dict und Hintergrund-Ablehnung + `outputSchema` + `annotations` (`destructiveHint: true`) |

Zusammen erklären drei strukturelle Treiber den Rückgang von `5.551 → 1.982` (`-64,3 %`) bei Minimierung: RST-Suchanleitungen (`1.767` Tokens = `31,8 %`), FastMCP-Metadaten (`56` `title`-Schlüssel, `24/26` `outputSchema`, `26/26` `annotations`) sowie sechs interaktive/`*_for_cli`-Dual-Paare.

---

## Zwei-Ebenen-Kostenanalyse: Multi-Server-Stacking & Ebene-2-Szenen-/Bild-Dumps

### Ebene 1: Multi-Server-Kontextdruck & Render-Cache-Abbrüche
Bereits die Kombination aus Blender (`5.551`) und [`comfy-mcp`](../tools/comfy-mcp.md) (`39` Tools ≈ `19.341` Tokens pro Runde festgeschriebene Basis; `17.510` in der `comfy_mcp` v0.10.0-Live-Probe) überschreitet `24.800` Tokens pro Runde; zusammen mit unserer **5-Server-Workstation-Basis** (**193 Tools = 99.331 → 387 Tokens pro Runde, `-99,6 %`**: `davinci-resolve` 37/39.780; `libtv` 70/38.413; `chrome-devtools` 33/9.165; `editroom` 44/8.502; `gbrain` 9/3.471) übersteigen die Vorab-Schemas `104.000` Tokens. Cycles-/EEVEE-Viewport-Renderings (`render_viewport_to_path`) und Hintergrund-`.blend`-Läufe überschreiten regelmäßig die **5-Minuten-Prompt-Cache-TTL** und lösen volle Cache-Write-Neuladungen aus.

### Ebene 2: `tools/call`-Payload-Schneeball in `blender-mcp`
- **`get_objects_summary` & `get_object_detail_summary`:** Große Szenen dumpen komplette Collection-Bäume, Transformationen, Modifikatoren, Constraints und Material-/Datenblock-Referenzen.
- **`get_screenshot_of_area_as_image` & `get_screenshot_of_window_as_image`:** Beide nutzen standardmäßig `size_limit_in_bytes=0` und injizieren komplette Base64-PNG-Payloads in den Verlauf. Nutzen Sie zwischen Lookdev-Iterationen lieber `render_thumbnail_to_path` oder `get_screenshot_of_window_as_json`.
- **`get_python_api_docs` & `search_*_docs`:** Liefern bis zu **32 KB** RST-Text + `examples` (`{path, content}`) oder `max_results=20`, erweitert über `index`.
- **`execute_blender_code`:** Unbegrenzte `result`-Dicts aus `bpy`-Abfragen wiederholen sich in jeder Folgerunde.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduzierung

| Lösung | Ebene & Transport | Belegte / berichtete Einsparung | Stärken | Ehrliche Einschränkungen |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`managed-api`, `mcp_toolset`) | **~85 %** Vorab-Reduktion (Anthropic Engineering) | Keine lokalen Proxies; schützt Prompt-Cache-Grenzen; verbessert Auswahlgenauigkeit | Gebunden an Anthropic API & Claude Code (nicht Cursor/Codex/Antigravity); überträgt volles Payload zur Indexierung; kein Ebene-2-Limit |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Ebene 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** vorab; optional `--shrinkfit` (>20k chars) | Rust-Kern (`Apache-2.0`) + Python/TS-Bindings; unterstützt HTTP/SSE/OAuth; wiederherstellbares `--shrinkfit` | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1 + Sicherheit (`stdio`, `streamable-http`, `sse`) | Hohe BM25-Top-K-Reduktion (umgeht 40/128-Limits) | Go-Binary + Web UI; TPA-Quarantäne gegen Tool Poisoning & SARIF-Scans | Daemon-Lebenszyklus und Quarantäne-Freigaben bringen Zusatzaufwand für Solo-Blender-Scripting; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1 Isolation (`stdio`, `streamable-http`, `sse`) | Abhängig von Workspace-Aufteilung | Docker/Node.js-Web GUI mit isolierten Workspaces und Tool-Schaltern | Erfordert Docker + DB; kein automatisches BM25-Folding pro Runde im aktiven Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Ebene 2 (`stdio`, Python) | **59,1 %** GitHub-Payloads; **40 %–80 %+** JSON; **22,6 %** MCP-Ergebniskosten | Verlustfreie strukturelle Serialisierung (`__terse_dict__`, `__terse_table__`); unter Ebene-1-Foldern stapelbar | **Kein Ebene-1-`tools/list`-Folding**; einmaliger Format-Primer-Overhead; erfordert Ebene-1-Folder für Runde-1-Ersparnis |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit (`stdio`, Python `>=3.11`) | **93,0 %** Blender (`5.551 → 387`); **99,6 %** 5-Server (`99.331 → 387`) | Reine Python-Stdlib (0 Abhängigkeiten, AST-geprüft 0 Netzwerk); `<0,2 ms` BM25-Folding; `16KB`-Cap bremst 32-KB-RST-/Szenen-Dumps; Offline-Forensik | **Nur `stdio`** (keine Web GUI, kein HTTP oder OAuth); Python `>=3.11`; harte `16KB`-Kürzung (`16.384 B`) statt verlustfreier Terse-Kompaktierung |

---

## Szenario-Entscheidungsmatrix & 60-Sekunden-CLI-Audit

| Szenario | Beste Wahl | Begründung |
| :--- | :--- | :--- |
| **Nur Claude Desktop / Claude Code** | **Anthropic Tool Search (`defer_loading`)** | Native ~85 % Vorab-Einsparung ohne lokale Proxies |
| **Multi-Client 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduziert `blender-mcp` `5.551 → 387` (`-93,0 %`), harmoniert mit `comfy-mcp` (`39` Tools, `19.341 → 387`), kappt riesige RST-/Szenen-Dumps bei `16KB` |
| **Hybrider Blender + entfernte HTTP-/OAuth-APIs** | **Atlassian Labs `mcp-compressor`** | Unterstützt Streamable HTTP, SSE, OAuth und `--shrinkfit` |
| **Nicht vertrauenswürdige Community-3D-/Engine-MCPs** | **`mcpproxy-go`** | BM25-Lazy-Loading plus TPA-Quarantäne & SARIF-Prüfungen |
| **Verlustfreie Prüfung großer `get_objects_summary`-JSONs** | **Ebene-1-Folder + `Terse`** | Faltet Schemas und komprimiert Collection-/Objekt-JSON um 40–80 %+ |

Führen Sie diese drei Offline-Befehle (null Netzwerkaufrufe) aus, um Ihren Blender-Stack zu prüfen und Folding zu aktivieren:

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum misst dieser Benchmark keine Polyhaven-, Sketchfab- oder Hyper3D-Rodin-Tools in Blender MCP?
Weil die lokal gemessene offizielle **Blender Lab `blender-mcp`**-Erweiterung (`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`) **26 Tools** für `bpy`-Ausführung, gebündelte RST-Doku, `.blend`-Diagnose, Szenenzusammenfassungen, Screenshots/Renderings und Workspace-Sprünge bereitstellt – mit **null** Marketplace-Tools. Jene Integrationen gehören zum separaten Community-Fork `ahujasid/blender-mcp`.

### 2. Warum verbrauchen drei Dokumentations-Tools 31,8 % der Vorab-Tokens von Blender MCP?
`get_python_api_docs` (`806`), `search_manual_docs` (`481`) und `search_api_docs` (`480`) betten Suchsyntax-Anleitungen, Stoppwort-Listen und sechsfache Antwort-Schemas (`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) zusammen mit `outputSchema` und `annotations` direkt in die Docstrings ein (`1.767 / 5.551 = 31,8 %`).

### 3. Warum besitzt `blender-mcp` `*_for_cli`-Duplikate für sechs Tools?
Interaktive Tools (`execute_blender_code` und fünf `get_blendfile_summary_*`-Tools) sprechen ein laufendes Blender-Addon an, während `*_for_cli`-Spiegelungen `blend_file` entgegennehmen und `blender --background` ausführen. Diese Duplizierung hebt den Katalog auf 26 Tools und wiederholt Pydantic-Metadaten in jedem Paar.

### 4. Welche Blender-MCP-Aufrufe verursachen den größten Ebene-2-Laufzeit-Bloat?
`get_objects_summary` (Collection-Baum), `get_object_detail_summary` (Modifikatoren/Constraints/Materialien), `get_python_api_docs` (bis zu `32 KB` RST + Beispiele), `search_*_docs` (`max_results=20`, `index`-Erweiterung) sowie `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` mit `size_limit_in_bytes=0`.

### 5. Kann `hardfence mcp-diet` das 22-Elemente-Enum `area_ui_type` von Blender bewahren?
Ja. Im Ruhezustand faltet `mcp-diet` alle 26 Tools von `5.551` auf `387` Tokens pro Runde (`-93,0 %`). Eine Abfrage von `mcp_discover("screenshot area")` liefert `get_screenshot_of_area_as_image` samt aller 22 `area_ui_type`-Enum-Werte (`VIEW_3D` bis `PREFERENCES`) bei Bedarf zurück.

---

## Verwandte Benchmarks
- [50 MCP-Tools im Token-Benchmark (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [ComfyUI MCP (`comfy-mcp`) Token-Benchmark](../tools/comfy-mcp.md)
- [Unity MCP Token-Benchmark](../tools/unity.md)
- [Unreal Engine MCP Token-Benchmark](../tools/unreal-engine.md)
- [Deutscher Benchmark-Index](../index.md)
