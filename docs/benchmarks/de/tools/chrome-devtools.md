[English](../../en/tools/chrome-devtools.md) | [简体中文](../../zh-CN/tools/chrome-devtools.md) | [Deutscher Benchmark-Index](../index.md)

# Chrome DevTools MCP Token-Verbrauchs-Benchmark: 33 Tools, 9.165 Tokens pro Runde & die Wirkung im Multi-Server-Stack

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`, GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle Alternativen unten – Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse – werden fair mit ihrer realen Architektur, ihren Stärken und Einschränkungen bewertet, ebenso wie die eigenen Grenzen von `hardfence` (derzeit nur `stdio`, `Python >=3.11` erforderlich, keine Web UI/HTTP/OAuth und harte `16KB`-/`16.384`-Byte-Antwortkürzung). Alle Schema-Zahlen sind offline über `uvx hardfence mcp-audit` reproduzierbar.

> **Datenquelle – Lokale Workstation-Messung (`local_measured`):** Alle Kennzahlen in diesem Benchmark stammen aus einer **Lokalen Workstation-Messung** gegen den Antigravity-Workstation-MCP-Cache (33 normalisierte Tool-Schemas vom aktiven Chrome-DevTools-MCP-Server) und wurden deterministisch mit dem Token-Schätzer von `hardfence` berechnet: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Kernergebnisse & Benchmark-Überblick

Isoliert betrachtet wirkt Chrome DevTools MCP trügerisch moderat: **33 Tools** verbrauchen **`9.165` Roh-Tokens pro Runde** (im Schnitt **`278` Tokens pro Tool**) und liegen damit deutlich unter Schwergewichten wie [CUA Driver MCP](../tools/cua-driver.md) (`63` Tools = `63.122` Tokens) oder [Sentry MCP](../tools/sentry.md) (`79` Tools = `90.743` Tokens), allerdings rund `51,5 %` über [Playwright MCP](../tools/playwright.md) (`25` Tools = `6.049` Tokens).

In realen Engineering- und Creator-Workflows läuft Chrome DevTools MCP jedoch selten allein. Auf unserer **5-Server-Basis** der Workstation bleibt `chrome-devtools` dauerhaft neben vier Kreativ- und Wissens-Servern eingebunden (`davinci-resolve`: `37` Tools / `39.780` Tokens; `libtv`: `70` Tools / `38.413` Tokens; `chrome-devtools`: `33` Tools / `9.165` Tokens; `editroom`: `44` Tools / `8.502` Tokens; `gbrain`: `9` Tools / `3.471` Tokens) und summiert sich auf **`193` Tools = `99.331` Roh-Tokens pro Runde**. Das Folding des Katalogs mit `hardfence mcp-diet` drückt den gesamten 5-Server-Stack – ebenso wie `chrome-devtools` allein – auf **`387` Tokens pro Runde** (`-99,6 %` auf der 5-Server-Basis; **`-95,8 %`** bei `chrome-devtools` im Einzelbetrieb).

| Kennzahl | Gemessener Wert | Technischer Kontext |
|---|---:|---|
| **Datenquelle** | `Lokale Workstation-Messung` | Antigravity-Workstation-MCP-Cache (`33` normalisierte Tool-Schemas) |
| **Bereitgestellte Tools (`tools/list`)** | `33` | Interaktion, DOM/CSS, Konsole, Netzwerk, Lighthouse, Heap & Trace |
| **Rohe Vorab-Schema-Steuer** | `9.165` Tokens pro Runde | `parameters` normalisiert zu `inputSchema`; bei jedem Kaltstart injiziert |
| **Durchschnitt Tokens / Tool** | `278` Tokens pro Tool | Höher als `playwright` (`242` pro Tool) wegen CSS-/Emulations-/Logpoint-Schemas |
| **Minimierte Schema-Tokens** | `6.073` (von `9.165`) | **`-33,7 %`** via `minify_tool_schema()` (Kürzung von Prosa & `$schema`) |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens pro Runde | **`-95,8 %`** (`mcp_discover` + `mcp_invoke`-Mikrokernel) |
| **Erkannte Bloat-Tags** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1.555` Beschreibungs-Tokens (von `9.165`) + wiederholter `$schema`- & `pageId`-Boilerplate |

---

## Schema-Anatomie & `top_heavy_tools`-Aufschlüsselung

Die Prüfung aller 33 Tool-Definitionen im erfassten Chrome-DevTools-MCP-Schema zeigt drei strukturelle Merkmale:

1. **Normalisierte `parameters` mit null `outputSchema`- oder `annotations`-Overhead:** Anders als `Firecrawl MCP` (`22.865` Tokens in `outputSchema`) oder [Playwright MCP](../tools/playwright.md) (`716` Tokens in MCP-`annotations`) trägt `chrome-devtools` `0` `outputSchema`-Blöcke und `0` `annotations`-Blöcke. Alle `9.165` Tokens stecken in Tool-Namen, `1.555` Tokens an `description`-Prosa sowie JSON-Schema-Parameterdefinitionen.
2. **Wiederholter JSON-Schema-2020-12- und `pageId`-Boilerplate:** Jedes der `33` Tools wiederholt `"$schema": "https://json-schema.org/draft/2020-12/schema"` und `"additionalProperties": false`, während `31` von `33` Tools exakt dasselbe `pageId`-Objekt wiederholen (`"type": "number"`, Beschreibung ``"Targets a specific page by ID."``).
3. **Dichte Multi-Enum-Matrizen und Handbücher in Debugging-Tools:** Allein fünf Tools machen **`2.905` der `9.165` Roh-Tokens (`31,7 %` des gesamten Servers)** aus:

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Reduktion | Haupttreiber des Schema-Gewichts |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39,0 %` | 11 Properties (`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders` usw.) + 5 Enum-Sets |
| 2 | `get_css_styles` | `602` | `266` | `-55,8 %` | `307`-Token-`description` zu Kaskadenreihenfolge, `[overloaded]`, `var()`-Auflösung & Paginierung |
| 3 | `set_logpoints` | `587` | `147` | `-75,0 %` | `248`-Token-`description` + Inline-Logpoint-Syntaxbeispiele für `logpoints` und `pageId` |
| 4 | `evaluate_script` | `581` | `316` | `-45,6 %` | 8 Properties (`function`, `args`, `format`-Enum `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16,1 %` | 6 Properties inkl. 20-Elemente-`types`-Enum (`"log"`, `"debug"`, `"info"`, ..., `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` |

Über die gesamte 33-Tool-Oberfläche (`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`) reduziert deterministische Minimierung (`minify_tool_schema()`) `9.165 → 6.073` minimierte Tokens (`-33,7 %`), vor allem durch Kürzung der Prosa in `get_css_styles` und `set_logpoints`, während erforderliche Enums (`emulate`, `list_console_messages`) weiterhin >6k Tokens offen lassen.

---

## Zwei-Ebenen-Kostenmechanik: Schema-Steuer vs. Laufzeit-Schneeball

### Ebene 1: Dauerhafte Einbindung & Cache-TTL-Anfälligkeit
Mit `9.165` Tokens löst `chrome-devtools` im Einzelbetrieb selten Panik aus. Das Problem ist die **dauerhafte Einbindung**. Browser-Inspektion bleibt häufig global in MCP-Konfigurationen aktiv, während Teams an Backend-Code, DevOps oder – wie in unserem [Video-MCP-Benchmark](../roundups/video-mcp-token-benchmark.md) dokumentiert – Postproduktions-Pipelines arbeiten (`193` Tools = `99.331` Tokens pro Runde; `232` Tools `> 118.000`, sobald `comfy-mcp` mit `39` Tools ≈ `19.341` Tokens pro Runde geladen wird).

Jede 5-minütige Pause beim Warten auf einen Build, ein Lighthouse-Audit oder ein lokales Rendering lässt Provider-Prompt-Caches ablaufen und macht diesen `9.165`-Token-Block (samt aller parallel geladenen Server) zu einem neuen uncached Prefix-Write. Noch gravierender: Das gleichzeitige Laden von `chrome-devtools` (`33` Tools) und einem einzigen großen Server wie `github` (`158` Tools) sprengt sofort Cursors 40-Tool-Deckel, sofern nicht hinter einem Discovery-Proxy gefaltet wird.

### Ebene 2: `tools/call`-Payload-Schneeball (Snapshots, Traces & Konsolen-Dumps)
Selbst nach dem Falten von Ebene 1 auf `387` Tokens kann Chrome DevTools MCP mitten in der Sitzung über **Ebene-2-Antworten (`tools/call`)** den Kontext sprengen – da diese in jeder Folgerunde erneut mitgesendet werden:

- **Vollständige Accessibility-Tree-Aufblähung:** Ein `take_snapshot`-Aufruf auf einer komplexen SPA (insbesondere mit `verbose: true`) liefert Tausende UID-getaggte Accessibility-Knoten. Schlimmer noch: **7 Interaktions-Tools** (`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`) bieten ein boolesches Flag `includeSnapshot`; bei `includeSnapshot: true` wird nach jedem einzelnen Klick oder Tastendruck erneut ein ganzer Accessibility-Snapshot in den Chat-Verlauf injiziert.
- **Unpaginierte Netzwerk- & Konsolen-Fluten:** `list_console_messages` mit `includeStackTraces: true` oder `list_network_requests` ohne `pageIdx`/`pageSize`-Paginierung kann Megabytes an Tracker-Requests und minifizierten Stackframes dumpen.
- **Schwere Diagnostik & Medien:** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start` und `take_heapsnapshot` erzeugen massive Payloads, wenn sie nicht auf die Festplatte umgeleitet werden.

**Eingebaute Schema-Mitigationen, die Sie erzwingen sollten:** Chrome DevTools MCP stellt bereits die nötigen Schalter bereit, um Ebene 2 im Zaum zu halten – belassen Sie `includeSnapshot: false` (Standard), außer eine UI-Aktion ändert tatsächlich den Navigationszustand; übergeben Sie bei `get_css_styles`, `list_console_messages` und `list_network_requests` stets `pageIdx` und `pageSize`; und nutzen Sie `filePath` oder `outputDirPath` (unterstützt von **9 Tools**: `evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`), damit große Artefakte auf der Festplatte bleiben statt im LLM-Transkript.

---

## 6-Lösungen-Vergleichsmatrix für Browser- & Dev-MCP-Stacks

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Belegte Einsparung | Ehrliche Einschränkungen bei `chrome-devtools` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` Proxy-Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + serverseitiger Regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** Vorab-Reduktion | Gebunden an Claude API / Claude Code; nicht nutzbar in Cursor, Codex CLI oder Antigravity; 0 Ebene-2-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; justierbare Komprimierung + optionales `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Erfordert kompilierte native Bindings; keine Offline-Sitzungsabrechnung oder Cache-Ausfall-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | MIT; Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe Vorab-BM25-Ersparnis (umgeht 40/128-Limits) | Daemon-Lebenszyklus + Web UI bedeuten Zusatzaufwand beim lokalen Browser-Debugging; keine verlustfreie Ebene-2-JSON-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces mit Tool-Schaltern & Metadaten-Overrides | Abhängig von Workspace-Aufteilung | Schwerer Docker-/DB-Stack; kein automatisches BM25-Folding pro Runde im aktiven Workspace; Wartung verlangsamt |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** bei GitHub-Payloads; **40 %–80 %+** bei ausführlichem JSON | **0 %** Ebene-1-Schema-Reduktion (`9.165` Tokens pro Runde bleiben intakt); einmaliger Primer-Overhead; am besten unter Ebene-1-Folder |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | MIT; reine Python `>=3.11`-Stdlib (`0` externe Deps, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens pro Runde), `<0,2 ms` BM25, `minify_tool_schema()`, `16KB`-Cap + `token-autopsy` | **`95,8 %`** einzeln (`9.165 → 387`); **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`) | **Nur `stdio`** (keine Web UI, kein HTTP oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung verwirft überschüssige DOM-/Netzwerk-Zeilen statt verlustfreier Serialisierung |

### Praxisvergleich bei Browser-Workloads
- **Wo `hardfence` gewinnt:** Steckt `chrome-devtools` (`33` Tools, `9.165` Tokens) in einer 5-Server-Workstation-Basis (`193` Tools = `99.331` Tokens), senkt `mcp-diet` die gesamte Runde-1-Oberfläche ohne externe Abhängigkeiten auf `387` Tokens (`-99,6 %`), während seine `16KB`-Kappung verhindert, dass ein unpaginiertes `take_snapshot` oder `list_network_requests` die Sitzung sprengt.
- **Wo `Terse` oder `filePath` gegenüber `hardfence` gewinnen:** Die harte `16KB`-Kürzung schneidet überschüssige Netzwerkeinträge oder CSS-Regeln mit Paginierungshinweisen ab, wohingegen `Terse` 100 % strukturierter JSON-Arrays (etwa Metadaten aus `list_network_requests`) bei `40 %–80 %+` Komprimierung bewahrt und der native `filePath`-Parameter von Chrome DevTools komplette Traces/Snapshots für gezieltes `grep` auf der Festplatte ablegt.
- **Wo `mcp-compressor` / `mcpproxy-go` gewinnen:** Läuft Chrome DevTools MCP über entferntes Streamable HTTP in einem CI-Container oder neben ungeprüften Community-MCPs mit Bedarf an TPA-Quarantäne, decken `mcp-compressor` oder `mcpproxy-go` Transporte und Sicherheits-Gates ab, die das reine `stdio`-Modell von `hardfence` nicht unterstützt.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungshilfe

Führen Sie in unter 60 Sekunden ein Offline-Audit ohne Netzwerkaufrufe gegen Ihre aktive MCP-Konfiguration aus:

```bash
# 1. Runde-1-Schema-Gewicht über alle konfigurierten stdio-MCP-Server messen
uvx hardfence mcp-audit

# 2. 7-Tage-Sitzungslogs auf Cache-Ausfälle vs. Ebene-2-Snapshot-/Netzwerk-Schneeball prüfen
uvx hardfence autopsy --days 7

# 3. Schwere Multi-Server-Stacks auf 387 Tokens/Runde falten (vollständig reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungshilfe
1. **Ausschließlich Claude Code:** Aktivieren Sie **Anthropic Tool Search (`defer_loading: true`)** für ~85 % Vorab-Einsparung ohne Proxy-Setup und übergeben Sie `filePath` bei Traces und Screenshots.
2. **Einbindung von `chrome-devtools` in eine gemischte `stdio`-Workstation (Claude Code, Cursor, Codex CLI, Antigravity):** Wickeln Sie `.mcp.json` mit **`hardfence mcp-diet`** (`99.331 → 387` Tokens pro Runde auf der 5-Server-Basis) oder **`mcp-compressor`** (`70 %–97 %`) ein.
3. **Nur Headless-UI-Prüfungen und Formulare ohne CSS-Kaskade, Logpoints oder Heap-Snapshots:** Ein Wechsel zu [Playwright MCP](../tools/playwright.md) (`25` Tools = `6.049` Tokens) spart `3.116` Roh-Tokens gegenüber `9.165` Tokens vorab, oder nutzen Sie MetaMCP-Workspaces, um DevTools in reinen Backend-Sitzungen abgekoppelt zu halten.
4. **Wiederholte Analyse großer JSON-Netzwerklogs:** Stapeln Sie **Terse** unter Ihren Ebene-1-Folding-Proxy und erzwingen Sie `pageIdx`/`pageSize`-Paginierung.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kostet Chrome DevTools MCP 9.165 Tokens bei nur 33 Tools – und warum fällt das im 5-Server-Stack so stark ins Gewicht?
Auch ohne `outputSchema` oder `annotations` bettet Chrome DevTools MCP `1.555` Tokens an ausführlichen Anleitungen (`get_css_styles` allein benötigt `307` Prosa-Tokens, `set_logpoints` `248`), dichte Multi-Enum-Matrizen (`emulate` mit `712` Tokens, das 20-Elemente-`types`-Enum in `list_console_messages`) sowie 31–33 Wiederholungen von `$schema` und `pageId` ein. In einer realen 5-Server-Workstation (`davinci-resolve` 37/39.780 + `libtv` 70/38.413 + `chrome-devtools` 33/9.165 + `editroom` 44/8.502 + `gbrain` 9/3.471 = `193` Tools / `99.331` Tokens) verhindert der Dauerbetrieb eine Cache-Konsolidierung und schiebt Cursor näher an sein 40-Tool-Limit.

### 2. Chrome DevTools MCP (`9.165` Tokens) vs. Playwright MCP (`6.049` Tokens): Was verbraucht weniger?
Bei den Ebene-1-Vorab-Schemas ist [Playwright MCP](../tools/playwright.md) **34,0 % leichter** (`6.049` vs. `9.165` Tokens, bei `25` vs. `33` Tools). Allerdings fehlen Playwright CDP-Funktionen wie `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot` und `lighthouse_audit`. Nutzen Sie Playwright für schlanke E2E-Flows und Chrome DevTools für Live-CDP-Inspektion – oder falten Sie beide hinter `mcp-diet` (`387` Tokens pro Runde).

### 3. Wie stoppen `includeSnapshot: false`, `pageSize`/`pageIdx` und `filePath` den Ebene-2-Kontext-Schneeball?
`includeSnapshot: false` verhindert, dass `click`, `fill`, `drag` und `hover` bei jeder Interaktion erneut den gesamten Accessibility-Baum dumpen. `pageIdx` und `pageSize` begrenzen `get_css_styles`, `list_console_messages` und `list_network_requests`. `filePath` oder `outputDirPath` schreibt bei 9 unterstützten Tools Screenshots, Heap-Snapshots, Lighthouse-Berichte und Performance-Traces direkt auf die Festplatte, sodass sie niemals im LLM-Verlauf wiederholt werden.

### 4. Können `defer_loading`, `mcp-compressor` oder `hardfence mcp-diet` `chrome-devtools` falten, ohne `pageId` oder `uid` zu stören?
Ja. Schema-Folding-Proxies fassen Tool-Definitionen lediglich beim Discovery-Schritt (`mcp_discover` / `get_tool_schema`) zusammen oder rufen sie bedarfsweise ab; sobald der Agent `select_page`, `take_snapshot` oder `click` über `mcp_invoke` ausführt, gehen exakt dieselben JSON-Argumente (`pageId`, `uid`) unverändert an den zuständigen Chrome-DevTools-MCP-Prozess.

---

## Verwandte Benchmarks
- [50-Tool-Master-MCP-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser-, Dev- & Cloud-Infra-MCP-Token-Überblick](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Playwright MCP Token-Benchmark](../tools/playwright.md) (`25` Tools = `6.049` Tokens pro Runde)
- [CUA Driver MCP Token-Benchmark](../tools/cua-driver.md) (`63` Tools = `63.122` Tokens pro Runde)
- [Sentry MCP Token-Benchmark](../tools/sentry.md) (`79` Tools = `90.743` Tokens pro Runde)
- [Deutscher Benchmark-Index](../index.md)
