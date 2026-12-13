[English](../../en/tools/unity.md) | [简体中文](../../zh-CN/tools/unity.md) | [Deutscher Benchmark-Index](../index.md)

# Unity MCP (`CoplayDev/unity-mcp`) Token-Benchmark: 50 Mega-Tools, 446 `anyOf`-Wrapper & Ebene-2-Szenenfallen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`; Official MCP Registry: `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle sechs unten genannten Token-Reduktionslösungen werden fair mit ihren realen Einschränkungen bewertet, und jede Kennzahl lässt sich offline über `uvx hardfence mcp-audit` prüfen.

Die Anbindung eines KI-Coding-Agenten an den Unity Editor über MCP erlaubt es Claude Code, Cursor, Codex CLI oder Antigravity, Szenen zu inspizieren, URP-/HDRP-Volumes abzustimmen, Physik zu verdrahten, UI-Toolkit-Layouts aufzubauen und Blender-Assets zu verknüpfen. Doch Teams, die [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) integrieren, merken rasch, dass sein Schema naiver Kürzung widersteht: **50 aktionsgesteuerte Mega-Tools** verbrauchen **32.856 Roh-Tokens pro Runde** (**657 Tokens pro Tool**), und eine vertragserhaltende Minimierung hinterlässt weiterhin **22.309 Tokens (`67,9 %`)**. Zu verstehen warum, erfordert einen Blick darauf, wie Pydantic/FastMCP optionale Parameter serialisiert – und wie `batch_execute`, `mcpforunity://`-URIs sowie Laufzeit-Captures den Sitzungsverbrauch beeinflussen.

---

## Datenquelle & Messumfang

| Feld | Verifizierter Wert |
| :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** (`public_repo_extracted`) |
| **Evidenzreferenz** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) (Branch `beta`, Commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`, `Server/src/services/tools/*.py`) |
| **Bereitgestellte Tool-Anzahl** | **50 Tools** |
| **Roh-Schema-Tokens / Runde** | **32.856 Tokens** (**657 Tokens pro Tool**) |
| **Minimierte Schema-Tokens** | **22.309 Tokens** (`67,9 %` vom Rohwert; `-32,1 %`) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tokens pro Runde** (**`-98,8 %`** ggü. Rohwert) |
| **Bloat-Diagnose-Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` |
| **Token-Schätzformel** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Abgrenzung der Datenquelle:** Im Gegensatz zu lokalen Einzelmessungen an installierten Desktop-Apps handelt es sich bei den obigen `unity`-Werten um eine **Öffentliche Repository-Schema-Extraktion**, deterministisch berechnet direkt aus dem festgeschriebenen `CoplayDev/unity-mcp`-`beta`-Commit (`Server/src/services/tools/*.py`) mit dem Token-Schätzer von `hardfence`.

Auf Multi-Server-Kreativ-Workstations läuft Unity selten allein. Auf unserer **5-Server-Basis** (`davinci-resolve`: 37 / `39.780`; `libtv`: 70 / `38.413`; `chrome-devtools`: 33 / `9.165`; `editroom`: 44 / `8.502`; `gbrain`: 9 / `3.471`) verbrauchen **193 Basis-Tools bereits 99.331 Tokens pro Runde**, noch bevor `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde; `17.510` in der `v0.10.0`-Live-Probe) oder Unitys `32.856` Tokens hinzukommen. Durch Folding hinter bedarfsbasiertes BM25 sinkt das Vorab-`tools/list` auf **387 Tokens pro Runde** (`-99,6 %` beim 5-Server-Stack; `-98,8 %` bei Unity).

---

## Ebene-1-Anatomie: Warum Mega-Tools weiterhin 32.856 Tokens verbrauchen (und Minimierung trotzen)

Auf den ersten Blick vermeidet `CoplayDev/unity-mcp` den Tool-Anzahl-Wildwuchs von Servern mit 200+ Tools, indem Operationen hinter einem `action`-Enum in 50 domänenspezifischen Mega-Tools gebündelt werden (`manage_physics`, `manage_ui`, `manage_graphics`, `manage_camera`, `manage_gameobject`, `manage_prefabs`, `manage_probuilder`, `manage_sprite`, `blender_bridge`). Die Analyse der extrahierten Schemas zeigt jedoch, dass diese Konsolidierung den Bloat lediglich von der **Tool-Anzahl** in die **Parameter-Union-Dichte** verschiebt:

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Behalten % | Struktureller Bloat-Treiber |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2.332** | **2.162** | `92,7 %` | 53 Properties, **52 `anyOf[..., null]`**-Wrapper, 21-teiliges `action`-Enum, kompakte 501-Zeichen-Top-Beschreibung |
| 2 | `manage_ui` | **2.081** | **1.246** | `59,9 %` | 30 Properties, **29 `anyOf`**-Wrapper, 14 `action`-Enums, `1.469 chars` UI-Toolkit-Docstring |
| 3 | `manage_graphics` | **1.928** | **1.549** | `80,3 %` | 42 Properties, **41 `anyOf`**-Wrapper für URP/HDRP-Volume, Skybox, Baking und Stats |
| 4 | `manage_camera` | **1.721** | **903** | `52,5 %` | 19 Properties, **18 `anyOf`**-Wrapper, `2.200 chars` Cinemachine- + Multiview-Screenshot-Anleitung |
| 5 | `blender_bridge` | **1.592** | **880** | `55,3 %` | 20 Properties, **19 `anyOf`**-Wrapper, 10 `action`-Enums, `2.145 chars` Blender-Socket-Workflow |

Beachten Sie `manage_physics`: Durch Minimierung der Prosa sinkt es von `2.332` auf `2.162` Tokens – kaum **7,3 %**. Über alle 50 Tools hinweg enthält `unity.json` **446 `anyOf`-Wrapper** (`52` in `manage_physics`, `41` in `manage_graphics`, `29` in `manage_ui`, `28` in `manage_gameobject`, `19` in `blender_bridge`, `18` in `manage_camera`). Da FastMCP/Pydantic `Optional[T]` als `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}` serialisiert, behalten vertragserhaltende Minifier Property-Schlüssel, Unions, Enums und Tiefe-2-Hinweise bei, sodass **22.309 Tokens (`67,9 %`)** pro Runde festgenagelt bleiben. Nur **bedarfsbasiertes Folding (`387` Tokens, `-98,8 %`)** hält ungenutzte Mega-Tools aus Runde 1 fern. Unterdessen verbindet sich `blender_bridge` (`1.592` roh) per Socket (`127.0.0.1:9876`) für GLB-/FBX-Exporte und Vergleichs-Screenshots mit BlenderMCP – eng abgestimmt mit unserem [Blender-MCP-Benchmark](../tools/blender.md).

---

## Ebene-2-Kostenmechanik: Eingebaute Entlastungen vs. verbleibende Fallen

`CoplayDev/unity-mcp` enthält drei kluge Ebene-2-Entlastungen:
1. **`batch_execute` (`324` Roh-Tokens):** Bündelt `commands[]` (`parallel`, `fail_fast`, `max_parallelism`) in einen einzigen MCP-Aufruf und senkt Round-Trip- sowie Verlaufs-Wiederholungskosten um das 10- bis 100-Fache.
2. **`find_gameobjects` (`353` Roh-Tokens):** Gibt paginierte IDs (`page_size` 50, `cursor`) statt vollständiger Komponentenbäume zurück.
3. **`mcpforunity://`-URIs & Tiefengrenzen:** Lagert Inspektionen auf `mcpforunity://editor/state`, `mcpforunity://path/Assets/...`, `mcpforunity://scene/gameobject/{id}`, `.../components` und `.../component/{name}` aus, während `manage_scene` `max_nodes`, `max_depth`, `max_children_per_node` und `page_size` bereitstellt.

Vier **Ebene-2-Antwortfallen** treiben den Sitzungsverbrauch dennoch in die Höhe: `manage_camera`-Multiview-Screenshots (`include_image=true`, `batch='surround'` 6-Winkel- oder `'orbit'`-Raster), `manage_ui` (`render_ui`-Base64-PNGs / `get_visual_tree`), unbegrenztes `manage_scene(action='get_hierarchy')` sowie `manage_profiler`-Speicher-/Zähler-Snapshots.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduzierung für Unity-Workflows

Keine einzelne Lösung eliminiert zugleich das Runde-1-Schema-Gewicht und den Ebene-2-Payload-Bloat über jeden Client hinweg. So schneiden sechs reale, überprüfbare Ansätze im Vergleich ab:

| Lösung | Primäre Ebene | Client- & Transport-Support | Einsparung / Mechanismus | Ehrliche Einschränkungen & Anforderungen |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`tools/list`) | Nur Claude API & Claude Code | **~85 %** Vorab-Reduktion über serverseitiges Regex/BM25 `defer_loading: true` | Gebunden an Anthropic; nicht portierbar auf Cursor/Codex/Antigravity; keine Ebene-2-Antwortkomprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Ebene 1 + optional Limit | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** vorab über `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Setzt auf kompilierte Rust/PyO3/napi-rs-Bindings; keine Offline-Autopsy von Cache-Ausfällen |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Ebene 1 + Sicherheit | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`) | BM25-Lazy-Discovery + Tool-Poisoning-Attack-(TPA-)Quarantäne & SARIF | Go-Daemon + eingebettete Web UI + Quarantäne-Freigabe erhöhen Betriebsaufwand für Solo-Unity-Devs; keine verlustfreie Ebene-2-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Ebene 1 (Workspace-Isolation) | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`) | Isoliert Unity-Tools per Web GUI in einem eigenen Workspace | Erfordert Docker/Node.js + DB; kein Folding pro Runde *innerhalb* eines aktiven Unity-Workspace; Upstream meldet Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Ebene 2 (`tools/call`)** | Jeder `stdio`-MCP-Client (stapelbar) | **40 %–80 %+** verlustfreie JSON-Komprimierung (`__terse_dict__` / `__terse_table__`; 59,1 % bei GitHub API) | **Faltet keine Ebene-1-Schemas** – Unitys 32.856 Vorab-Tokens bleiben ohne Ebene-1-Folder unangetastet |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **`32.856 → 387` Tokens pro Runde (`-98,8 %`)** per `<0,2 ms` BM25 + `16KB`-Limit + Offline-Autopsy | **Nur `stdio`** (keine Web UI, kein Remote-Streamable-HTTP/OAuth); erfordert **Python `>=3.11`**; harte `16KB`-Kürzung statt verlustfreier Terse-Serialisierung |

### Architektonische Erkenntnisse für Unity-Teams

- **Lokales `stdio` über Cursor, Claude Code, Codex CLI oder Antigravity:** Sowohl `mcp-compressor` als auch `hardfence` (`mcp-diet`) falten Unitys `32.856` Tokens in einen kompakten Discovery-/Invoke-Mikrokernel (`387` Tokens pro Runde bei `hardfence`, 0 externe Abhängigkeiten unter Python `>=3.11`).
- **Remote-HTTP/SSE, OAuth oder TPA-Sicherheitsquarantäne:** Wählen Sie **Atlassian `mcp-compressor`** (Streamable HTTP + OAuth) oder **`mcpproxy-go`** (Go-Daemon + TPA-Quarantäne).
- **Tiefe Szenenhierarchien oder Profiler-JSON:** Stapeln Sie **Terse** unter Ihren Ebene-1-Folder für `40 %–80 %+` verlustfreie Komprimierung, während `hardfence` eine `16KB`-Kappung (`16.384 B`) mit Paginierungshinweisen durchsetzt.

---

## 60-Sekunden-Selbsttest & Entscheidungsmatrix

```bash
# 1. Runde-1-Schema-Steuer über Unity und alle verbundenen stdio-Server messen
uvx hardfence mcp-audit

# 2. Prüfen, ob frühere Sitzungen Budget durch Cache-Ausfälle oder übergroße Ausgaben verbrannten
uvx hardfence autopsy --days 7
```

| Ihr Unity-Workflow-Szenario | Empfohlenes Setup |
| :--- | :--- |
| Solo-Unity- + Blender-Entwicklung nur in Claude Code | **Anthropic `defer_loading: true`** (ohne Proxy) oder **`hardfence mcp-diet`** bei gemischter Cursor/Codex-Nutzung |
| Multi-Client-Studio (`Cursor` + `Claude Code` + `Antigravity`) über lokales `stdio` | **`hardfence`** (`387` Tokens pro Runde + `16KB`-Rail + `token-autopsy`) oder **`mcp-compressor`** |
| Gemischtes lokales Unity + Remote-HTTP-/OAuth-Team-Server | **`Atlassian mcp-compressor`** oder **`mcpproxy-go`** (bei nicht vertrauenswürdigen Community-MCPs) |
| Schwere `manage_scene`- / `manage_profiler`-JSON-Inspektionssitzungen | **Ebene-1-Folder + `Terse`** (verlustfreie Ebene-2-Komprimierung) + `batch_execute` + `mcpforunity://`-URIs |

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum hat die Konsolidierung auf 50 Tools bei `CoplayDev/unity-mcp` den Ebene-1-Bloat nicht beseitigt?
Die Bündelung von Aktionen in 50 Mega-Tools hielt zwar die Tool-Anzahl niedrig, packte aber 19–53 optionale Argumente pro Tool unter **446 `anyOf[..., null]`**-Unions. Minimierung behält **22.309 Tokens (`67,9 %`)** bei, weshalb bedarfsbasiertes BM25-Folding (`387` Tokens, `-98,8 %`) weit wirksamer ist als Prosa-Kürzung.

### 2. Zerstört das Folding von Unity MCP `batch_execute` oder `mcpforunity://`-URIs?
Nein. Sobald `mcp_discover` `batch_execute` oder `find_gameobjects` abruft, leitet `mcp_invoke` identische JSON-Parameter weiter, und `mcpforunity://scene/gameobject/{id}`-Ressourcen bleiben zugänglich, ohne alle 50 Schemas vorab zu laden.

### 3. Wann sollte ich `Terse` vs. `hardfence` bei Unity MCP verwenden?
Nutzen Sie `hardfence mcp-diet` (oder `mcp-compressor` / `defer_loading`), um **32.856 Ebene-1-Tokens** auf **387 Tokens pro Runde** zu senken. Stapeln Sie **Terse** hinzu, wenn Sie große `manage_profiler`- oder `manage_scene`-JSON-Bäume abrufen, bei denen verlustfreie Komprimierung die `16KB`-Kappung von `hardfence` übertrifft.

### 4. Wie schneidet Unity MCP beim Token-Gewicht im Vergleich zu Unreal Engine MCP ab?
`CoplayDev/unity-mcp` ist vorab fast **3× schwerer** als `flopperam/unreal-engine-mcp` (**32.856** Tokens / 50 Tools vs. **11.588** Tokens / 43 Tools), bedingt durch Unitys dichte `anyOf`-Unions. Siehe unseren [Unreal Engine MCP-Benchmark](../tools/unreal-engine.md).

---

## Verwandte Benchmarks
- [50 MCP-Tools im Token-Benchmark (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Unreal Engine MCP Token-Benchmark](../tools/unreal-engine.md)
- [Blender MCP Token-Benchmark](../tools/blender.md)
- [Figma MCP Token-Benchmark](../tools/figma.md)
- [Deutscher Benchmark-Index](../index.md)
