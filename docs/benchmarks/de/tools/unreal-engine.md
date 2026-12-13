[English](../../en/tools/unreal-engine.md) | [简体中文](../../zh-CN/tools/unreal-engine.md) | [Deutscher Benchmark-Index](../index.md)

# Unreal Engine MCP (`flopperam/unreal-engine-mcp`) Token-Benchmark: Blueprint-QA-Prosa, prozeduraler Wildwuchs & Graph-Dump-Fallen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`; Official MCP Registry: `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle sechs unten genannten Token-Reduktionslösungen werden fair mit ihren Stärken und realen Einschränkungen bewertet, und sämtliche Messwerte lassen sich lokal über `uvx hardfence mcp-audit` prüfen.

Mit **11.588 Roh-Tokens** über **43 Tools** (**269 Tokens pro Tool**) wirkt [`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) im Vergleich zu 30k–40k-Token-Video-/NLE-Bridges auf den ersten Blick bescheiden. Doch die Analyse des extrahierten Schemas enthüllt zwei lehrreiche MCP-Anti-Patterns in einem einzigen Server: **interne QA-Prüflisten eingebettet in Blueprint-Docstrings** sowie **12+ prozedurale Einzelzweck-Weltenbau-Tools**, verschärft durch **ungefilterte Blueprint-Graph-Dumps** zur Laufzeit.

Entfernt Minimierung die ausufernde Prosa, sinkt Unreals Vorab-Schema auf **6.193 Tokens (`53,4 %` erhalten)** – besser als Unitys `67,9 %`, aber immer noch über sechstausend Tokens in jeder Runde 1, sofern nicht hinter Lazy Discovery gefaltet (**387 Tokens pro Runde**, **`-96,7 %`**).

---

## Datenquelle & Messumfang

| Feld | Verifizierter Wert |
| :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** (`public_repo_extracted`) |
| **Evidenzreferenz** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) (Commit `b1b495b7c396002108ecf5fed7853e5799be834c`, `Python/unreal_mcp_server_advanced.py`) |
| **Bereitgestellte Tool-Anzahl** | **43 Tools** |
| **Roh-Schema-Tokens / Runde** | **11.588 Tokens** (**269 Tokens pro Tool**) |
| **Minimierte Schema-Tokens** | **6.193 Tokens** (`53,4 %` vom Rohwert; `-46,6 %`) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tokens pro Runde** (**`-96,7 %`** ggü. Rohwert) |
| **Bloat-Diagnose-Tags** | `Verbose prose`, `Tool sprawl` |
| **Token-Schätzformel** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Abgrenzung der Datenquelle:** Die Kennzahlen für `unreal-engine` sind eine **Öffentliche Repository-Schema-Extraktion**, deterministisch berechnet aus `Python/unreal_mcp_server_advanced.py` am oben fixierten Commit statt über eine Live-`stdio`-Messung gegen einen laufenden Unreal Editor.

Auf einer Multi-Tool-Workstation – auf der unsere **5-Server-Basis** (`davinci-resolve`: 37 / `39.780`, `libtv`: 70 / `38.413`, `chrome-devtools`: 33 / `9.165`, `editroom`: 44 / `8.502`, `gbrain`: 9 / `3.471`) bereits **99.331 Tokens pro Runde über 193 Tools** verbraucht (`387` gefaltet, `-99,6 %`) und `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde; `17.510` in der `v0.10.0`-Live-Probe) die 118k-Marke überschreitet – verschärfen Unreals `11.588` Tokens ein ohnehin volles Präfix.

---

## Ebene-1-Anatomie: Zwei unterschiedliche Schema-Smells in einem 43-Tool-Server

Die Untersuchung aller 43 Tools in `unreal-engine.json` zeigt eine stark schiefe Verteilung, bei der **nur drei Blueprint-Graph-Tools `4.374` der `11.588` Roh-Tokens erzeugen (`37,7 %` des gesamten Servers)**:

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Behalten % | Struktureller Bloat-Treiber |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1.888** | **522** | `27,6 %` | `4.823 chars` langer Docstring mit Inline-QA-Status (`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`) + 23 Props (`20 anyOf`) |
| 2 | `add_node` | **1.277** | **201** | `15,7 %` | `3.771 chars` langer Docstring mit 23 `K2Node`-Typen inline über 6 Kategorien |
| 3 | `set_node_property` | **1.209** | **304** | `25,1 %` | `3.157 chars` langer Docstring über Phase-1–3-Aktionen + 4 Code-Beispiele + 14 Props (`10 anyOf`) |
| 4 | `create_suspension_bridge` | **548** | **296** | `54,0 %` | `960 chars` Docstring + 13 Strukturparameter (`span_length`, `cable_sag_ratio`, `dry_run` usw.) |
| 5 | `create_aqueduct` | **529** | **277** | `52,4 %` | `963 chars` Docstring + 13 Strukturparameter (`arches`, `tiers`, `pier_width`, `dry_run` usw.) |

### Smell 1: QA-Prüflisten & `K2Node`-Handbücher in Docstrings
Anders als Unitys `manage_physics` sind Unreals drei schwerste Blueprint-Tools durch Prosa aufgebläht. `set_blueprint_variable_properties` bettet **4.823 chars** an QA-Statusprotokollen (`✅ PASS`, `⚠️ NOT returned by get_variable_details()`, `❌ UNRESOLVED`, `/Script/...`-Enums) in jede Runde ein, während `add_node` und `set_node_property` Inline-`K2Node`-Kataloge und Beispiele mitführen. Minimierung senkt diese drei Tools von **4.374 auf 1.027 Tokens (`-76,5 %`)**, aber die übrigen 40 Tools halten weiterhin **6.193 Tokens (`53,4 %`)** im Kontext fest.

### Smell 2: Prozeduraler Weltenbau-Wildwuchs & Altlasten
Über ein Dutzend Tools sind Einzelzweck-Geometriebauer (`create_pyramid`, `create_wall`, `create_tower`, `create_staircase`, `construct_house`, `construct_mansion`, `create_arch`, `create_maze`, `create_town`, `create_castle_fortress`, `create_suspension_bridge` `548`, `create_aqueduct` `529` – teils sogar mit Demo-Sprüchen wie ``"perfect for dramatic TikTok reveals"``), ergänzt um Altlasten wie `random_string` bei `get_actors_in_level`. Bedarfsbasiertes BM25-Folding reduziert alle 43 Tools auf **387 Tokens pro Runde (`-96,7 %`)**, bis gezielt danach gesucht wird.

---

## Ebene-2-Kostenmechanik: Blueprint-Graph-Dump-Fallen

Zur Laufzeit überholt der **Ebene-2-Antwort-Bloat (`tools/call`)** Ebene 1:
- **`read_blueprint_content` (`322` roh):** Alle fünf booleschen Flags (`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`) stehen standardmäßig auf **`true`** und dumpen den gesamten Blueprint, sofern sie nicht explizit deaktiviert werden.
- **`analyze_blueprint_graph` (`287` roh):** Setzt `include_node_details`, `include_pin_connections` und `trace_execution_flow` auf **`default: true`** und flutet den Kontext mit `K2Node`- und Pin-Verdrahtungs-Arrays.
- **`get_blueprint_function_details` (`include_graph: true` als Standard) & unpaginiertes `get_actors_in_level`:** Geben schweres, repetitives JSON aus, das sich in jeder Runde wiederholt.

Kombinieren Sie striktes Flag-Scoping (`include_event_graph=false`) mit verlustfreier **Terse**-Komprimierung (`40 %–80 %+` auf repetitiven Arrays) oder der **`16KB`-Kappung (`16.384 B`) von `hardfence`**.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduzierung für Unreal Engine

| Lösung | Primäre Ebene | Client- & Transport-Support | Einsparung / Mechanismus | Ehrliche Einschränkungen & Anforderungen |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`tools/list`) | Nur Claude API & Claude Code | **~85 %** Vorab-Reduktion über `defer_loading: true` | Gebunden an das Claude-Ökosystem; nicht auf Cursor/Codex/Antigravity übertragbar; keinerlei Ebene-2-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Ebene 1 + optional Limit | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** vorab über `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Setzt auf kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungsabrechnung oder Cache-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Ebene 1 + Sicherheit | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`) | BM25-Lazy-Discovery + Tool-Poisoning-Attack-(TPA-)Quarantäne & SARIF | Go-Daemon + Web UI + Quarantäne-Freigaben bringen Betriebsaufwand; keine verlustfreie Ebene-2-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Ebene 1 (Workspace-Isolation) | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`) | Isoliert UE5-MCP über Web GUI in einem eigenen Workspace | Erfordert Docker/Node.js + DB; kein Folding pro Runde innerhalb eines aktiven Workspace; Wartung verlangsamt |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Ebene 2 (`tools/call`)** | Jeder `stdio`-MCP-Client (stapelbar) | **40 %–80 %+** verlustfreie JSON-Komprimierung (`__terse_dict__` / `__terse_table__`; 59,1 % bei GitHub API) | **Faltet keine Ebene-1-Schemas**; UE5s `11.588`-Token-Vorabfläche bleibt ohne Ebene-1-Folder bestehen |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **`11.588 → 387` Tokens pro Runde (`-96,7 %`)** per `<0,2 ms` BM25 + `16KB`-Rail + Offline-Autopsy | **Nur `stdio`** (keine Web UI, kein Remote-HTTP/OAuth); erfordert **Python `>=3.11`**; harte `16KB`-Kürzung statt verlustfreier Terse-Serialisierung |

### Wann welche Lösung bei UE5 passt

- **Blueprint-lastige Debugging-Sitzungen:** Da `read_blueprint_content` und `analyze_blueprint_graph` repetitive Knoten- und Pin-Arrays liefern, erhalten Sie durch das **Stapeln von `Terse` unter einem Ebene-1-Folder (`hardfence mcp-diet` oder `mcp-compressor`)** sowohl `387`-Token-Vorab-Folding als auch `40 %–80 %+` verlustfreie Blueprint-Graph-Komprimierung.
- **Eigenständiges, abhängigkeitsfreies `stdio`-Setup über Cursor + Claude Code:** **`hardfence`** eliminiert `96,7 %` von Unreals Ebene-1-Bloat über reine Python `>=3.11`-Stdlib (`0` externe Abhängigkeiten) und kappt ausufernde Actor-/Graph-Dumps bei `16KB`.

---

## 60-Sekunden-Selbsttest & Entscheidungsmatrix

```bash
# 1. Unreal-Engine- + Multi-Server-Ebene-1-Kaltstart-Footprint offline prüfen
uvx hardfence mcp-audit

# 2. 7-Tage-Transkripte prüfen, um Cache-Ausfälle von Blueprint-Dump-Bloat zu trennen
uvx hardfence autopsy --days 7
```

| Unreal-Engine-MCP-Szenario | Empfohlenes Setup |
| :--- | :--- |
| Nur-Claude-Code-UE5-Workflow ohne lokalen Proxy | **Anthropic `defer_loading: true`** (`read_blueprint_content`-Flags manuell einschränken) |
| Multi-Client-lokales-`stdio` (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` Tokens pro Runde + `16KB`-Cap + `token-autopsy`) oder **`mcp-compressor`** |
| Große UE5-Blueprint-Graph- & Actor-Listen-Inspektionen ohne Kürzung | **Ebene-1-Folder (`mcp-diet` / `mcp-compressor`) + `Terse`** |
| Gemeinsames Team-Gateway mit Remote-HTTP/SSE oder nicht vertrauenswürdigen MCPs | **`Atlassian mcp-compressor`** (HTTP/OAuth) oder **`mcpproxy-go`** (TPA-Quarantäne) |

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum machen nur drei Blueprint-Tools 37,7 % der Roh-Tokens von `unreal-engine-mcp` aus?
`set_blueprint_variable_properties` (`1.888` roh), `add_node` (`1.277` roh) und `set_node_property` (`1.209` roh) betten mehrtausendstellige QA-Prüflisten (`✅ PASS`, `⚠️ NOT returned`), `K2Node`-Kataloge und Inline-Code-Beispiele direkt in ihre Tool-Beschreibungen ein – zusammen `4.374` von `11.588` Roh-Tokens.

### 2. Warum überläuft `read_blueprint_content` mitten in der Sitzung den Kontext, selbst wenn Ebene 1 gefaltet ist?
Weil `include_event_graph`, `include_functions`, `include_variables`, `include_components` und `include_interfaces` alle auf `true` stehen (und `analyze_blueprint_graph` alle Trace-Flags auf `true` setzt). Schalten Sie ungenutzte Flags ab oder kombinieren Sie mit **Terse** / dem `16KB`-Kappungsschutz von `hardfence`.

### 3. Ist Unreal Engine MCP leichter als Unity MCP und Blender MCP?
Bei den rohen Ebene-1-Schema-Tokens liegt `unreal-engine` (**11.588** Tokens, 43 Tools) zwischen [`blender`](../tools/blender.md) (**5.551** Tokens, 26 Tools) und [`unity`](../tools/unity.md) (**32.856** Tokens, 50 Tools). Nach Folding mit `hardfence mcp-diet` schrumpfen alle drei auf einheitliche **387 Tokens pro Runde**.

### 4. Benötigt `hardfence` während `uvx hardfence mcp-audit` einen laufenden Unreal Editor?
Wenn Ihr konfigurierter MCP-Server ein eigenständiges Python-Skript (`unreal_mcp_server_advanced.py`) startet, das Tools vor der Verbindung zum Unreal-C++-Plugin-Socket registriert, liest `mcp-audit` `tools/list` sofort aus. Verzögert Ihr Server die Registrierung bis zur Editor-Socket-Antwort, lassen Sie den Unreal Editor während des Audits geöffnet.

---

## Verwandte Benchmarks
- [50 MCP-Tools im Token-Benchmark (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token-Benchmark](../tools/unity.md)
- [Blender MCP Token-Benchmark](../tools/blender.md)
- [After Effects MCP Token-Benchmark](../tools/after-effects.md)
- [Deutscher Benchmark-Index](../index.md)
