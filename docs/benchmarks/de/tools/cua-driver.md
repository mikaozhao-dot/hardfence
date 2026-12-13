**Sprachen:** [English](../../en/tools/cua-driver.md) | [简体中文](../../zh-CN/tools/cua-driver.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# CUA Driver MCP (`cua-driver`) Token-Verbrauchs-Benchmark: 63 Tools, 63.122 Tokens pro Runde und warum Client-Caches 33,7 % des Schemas verbergen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Jede nachfolgend genannte Alternative — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse — wird fair anhand ihrer realen Architektur, Stärken und Kompromisse bewertet, ebenso wie die eigenen Grenzen von `hardfence` (aktuell nur `stdio`, `Python >=3.11` erforderlich, keine `Web UI`/kein `HTTP`/OAuth und harte Antwortkürzung bei `16KB` / `16.384` Bytes statt verlustfreier JSON-Kompression). Alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

> **Datenquelle — Lokale Workstation-Messung (`local_measured`):** Alle nachfolgenden Kennzahlen stammen aus einer **Lokalen Workstation-Messung**, bei der `cua-driver mcp` direkt über `stdio` abgefragt wurde (`63` Live-Tools = `63.122` Roh-Tokens; transparent abgeglichen mit dem normalisierten Antigravity-Workstation-Cache-Snapshot = `41.836` Tokens) und mit der deterministischen Token-Formel von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) berechnet wurde.

---

## Zusammenfassung & Benchmark-Snapshot

`cua-driver` ist ein nativer Desktop-Computer-Use-Automatisierungsserver, der **63 Tools** für macOS-Accessibility-Bäume, Pixel-Koordinaten-Eingaben, Fenster- und App-Lebenszyklen, virtuelle Bildschirme (`agent_display`), Cursor-Badges, Trajektorien-Aufzeichnung sowie eine eingebettete Browser-Brücke bereitstellt. Diese Funktionsbreite verursacht einen enormen Schicht-1-Preis: Eine Live-`stdio`-Messung von `cua-driver mcp` liefert in Runde 1 **`63.122` Roh-Schema-Tokens pro Runde** (durchschnittlich **`1.002` Tokens pro Tool**) — mehr als `Firecrawl MCP` (`52.954` Tokens), und fast dreimal so viel wie [Playwright MCP](../tools/playwright.md) (`25` Tools = `6.049` Tokens), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` Tools = `9.165` Tokens) und [Filesystem MCP](../tools/filesystem.md) (`16` Tools = `5.769` Tokens) zusammen.

Allein ein einziges Tool in `cua-driver` — `get_window_state` mit **`3.995` Tokens** — kostet in Runde 1 mehr als alle `9` Tools von `gbrain` (`3.471` Tokens) in unserer 5-Server-Workstation-Referenz (`davinci-resolve`: `37`/`39.780`, `libtv`: `70`/`38.413`, `chrome-devtools`: `33`/`9.165`, `editroom`: `44`/`8.502`, `gbrain`: `9`/`3.471` — **`193` Tools = `99.331` Tokens pro Runde → gefaltet `387` Tokens pro Runde, `-99,6 %`**). Da `cua-driver` jedoch **über 55 %** seines Schemas in `outputSchema`, ausführliche Docstrings und benutzerdefinierte Metadaten packt, reduziert das Falten über `hardfence mcp-diet` den gesamten Katalog mit `63` Tools auf **`387` Tokens pro Runde (`-99,4 %`)**.

| Kennzahl | Messwert | Technischer Kontext |
|---|---:|---|
| **Datenquelle** | `Lokale Workstation-Messung` | Live-`stdio`-Messung von `cua-driver mcp` (`63` Tools) |
| **Exponierte Tools (`tools/list`)** | `63` | Native OS-Apps/Fenster, GUI-Eingabe, Zwischenablage, Cursor, eingebetteter Browser, Aufnahme, Makros |
| **Rohe Schema-Steuer vorab (Live-`stdio`)** | `63.122` Tokens/Runde | Vollständige Protokoll-Nutzlast inkl. `outputSchema`, `annotations`, `risk` & `capabilities` |
| **Normalisierter Antigravity-Cache-Snapshot** | `41.836` Tokens/Runde | Client entfernt `outputSchema`, `annotations`, `risk` und `capabilities` (`-33,7 %`) |
| **Durchschnittliche Tokens / Tool** | `1.002` Tokens | Nach `firecrawl` (`1.358`) und `sentry` (`1.149`) die höchste Dichte in Kategorie 2 |
| **Minimierte Schema-Tokens** | `19.211` Tokens | **`-69,6 %`** durch `minify_tool_schema()` (entfernt Prosa sowie Output-/Metadatenblöcke) |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens/Runde | **`-99,4 %`** (`mcp_discover` + `mcp_invoke` Mikrokernel) |
| **Erkannte Bloat-Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16.089` Tokens `outputSchema` + `15.323` Tokens `description`-Prosa |

---

## Live-Probe vs. Client-Cache-Delta & `top_heavy_tools`-Aufschlüsselung

### Warum Live-`cua-driver mcp` (`63.122`) vom Antigravity-Cache (`41.836`) abweicht

Der Abgleich zwischen der Live-`tools/list`-Antwort von `cua-driver mcp` und dem Antigravity-Workstation-MCP-Cache klärt eine Diskrepanz auf, die Entwickler bei Schätzungen anhand clientseitiger Cache-Dateien häufig übersehen:

- **Live-`stdio` `tools/list` (`63.122` Tokens):** Überträgt über alle `63` Tools hinweg die vollständigen MCP-Spezifikationsfelder:
  - **`outputSchema` (`34/63` Tools):** `16.089` Tokens (`25,5 %` des gesamten Schemas)
  - **`description`-Prosa (`63/63` Tools):** `15.323` Tokens (`24,3 %`)
  - **`annotations` (`63/63` Tools):** `1.728` Tokens (`2,7 %`)
  - **`risk` (`63/63` Tools):** `1.629` Tokens (`2,6 %`)
  - **`capabilities`-Metadaten (`63/63` Tools):** `817` Tokens (`1,3 %`)
  - **`deprecated`-Flags (`3/63` Tools) + JSON-Schlüssel-Framing & `inputSchema`→`parameters`-Normalisierung:** `142` Tokens (`0,2 %`) + `881` Tokens (`1,4 %`, also `1.023` Tokens kombiniert außerhalb der vier Haupt-Metadatenblöcke)
- **Normalisierter Antigravity-Cache (`41.836` Tokens):** Die Prüfung aller `63` zwischengespeicherten Tool-JSONs (wie `get_window_state.json`) bestätigt, dass Antigravity Definitionen auf `['name', 'description', 'parameters']` normalisiert und `outputSchema`, `annotations`, `risk`, `capabilities` sowie `deprecated` vor dem Speichern bzw. Weiterleiten entfernt (`16.089 + 1.728 + 1.629 + 817 + 142 + 881 = 21.286` entfernte Tokens, exakt passend zu `63.122 - 41.836 = 21.286`). Clients, die rohe `tools/list`-Payloads durchreichen — oder eigene API-Harnesses — zahlen die vollen **`63.122` Tokens**, während selbst Antigravity pro Kaltstart vor jeglicher Faltung noch **`41.836` Tokens** absorbiert.

### Die 5 schwersten Tools (`top_heavy_tools`)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Reduktion | Primärer Schema-Gewichtstreiber |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3.995` | `685` | `-82,9 %` | `20` Eingabe-Properties (`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements` usw.); `description` = `996` Tokens; `outputSchema` = `1.120` Tokens |
| 2 | `start_session` | `2.428` | `809` | `-66,7 %` | `5` Eingabe-Properties (`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`); ausführliche Prosa + `outputSchema` = `593` Tokens |
| 3 | `drag` | `2.263` | `761` | `-66,4 %` | `17` Eingabe-Properties (`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`); `description` = `542` Tokens; `outputSchema` = `606` Tokens |
| 4 | `click` | `2.218` | `704` | `-68,3 %` | `18` Eingabe-Properties (`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`); `description` = `451` Tokens; `outputSchema` = `606` Tokens |
| 5 | `hotkey` | `2.179` | `579` | `-73,4 %` | `12` Eingabe-Properties; `description` = `656` Tokens; `outputSchema` = `606` Tokens |

Selbst Tools außerhalb der Top 5 enthalten mehrseitige Handbücher: `start_recording` bettet `1.175` Beschreibungstokens ein und `run_steps` `1.145` Beschreibungstokens zur Erklärung von Makro-DSL-Syntax, Koordinatenskalierung und Fallback-Heuristiken. Über alle `63` Tools hinweg (`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, `5` `agent_cursor`-Tools, `11` `browser_*`-Brücken-Tools sowie Aufnahme-/Replay- und Session-/Makro-Helfer) senkt `minify_tool_schema()` allein den Umfang von `63.122 → 19.211` Tokens (`-69,6 %`) — lässt aber immer noch knapp `20.000` Tokens offen, sofern nicht auf `387` Tokens pro Runde (`-99,4 %`) gefaltet wird.

---

## Zweischicht-Kostenmechanik: 63k Turn-1-Steuer vs. Accessibility- & Screenshot-Schneeball

### Schicht 1: Sprengung des 40-Tool-Limits & Multi-Server-Kollaps
Mit `63` Tools und `63.122` Tokens (`41.836` selbst nach Antigravity-Cache-Bereinigung) durchbricht `cua-driver` das 40-Tool-Limit von Cursor **ganz allein** und belegt in Runde 1 fast ein Drittel eines 200k-Kontextfensters. Wird es zusammen mit Code- oder Kreativ-Tools eingebunden — etwa [Filesystem MCP](../tools/filesystem.md) (`16` Tools / `5.769` Tokens) oder unserer 5-Server-Workstation-Referenz (`193` Tools = `99.331` Tokens pro Runde) — löst jede 5-minütige GUI-Beobachtungspause oder jeder gestartete Subagent einen massiven Cache-Write aus.

### Schicht 2: `tools/call`-Accessibility-Baum & Base64-Screenshot-Schneeball
In der GUI-Automatisierung wiederholt sich **Schicht 2 (`tools/call`)** in jeder einzelnen Aktions-Prüf-Schleife:
- **Ungefilterte Baum-Dumps:** Der Aufruf von `get_window_state` mit `full_output: true` (bis zu `2.000` UI-Knoten) oder `tree_format: "both"` (gibt sowohl Markdown als auch strukturierte JSON-Elemente aus) kann pro Schritt zehntausende Tokens zurückliefern. Ebenso kippen `list_windows` oder `get_desktop_state` über Dutzende Hintergrund-Apps hinweg irrelevante Fenster-Metadaten in den Kontext.
- **Inline-Base64-Screenshots:** Wird `include_screenshot: true` ohne `screenshot_out_file` übergeben, landen mehrkilobyte-große Base64-PNG-Nutzlasten direkt im Nachrichtenverlauf und werden bei jeder weiteren Runde erneut als Vision-Tokens abgerechnet.

**Die eingebauten Schicht-2-Schutzmechanismen von `cua-driver` (und warum sie zählen):** Glücklicherweise haben die Entwickler von `cua-driver` starke Standardwerte zur Token-Hygiene direkt in `get_window_state` eingebaut:
- Standardmäßig aktiv sind **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25` und **`include_screenshot: false`**.
- Unterstützt **`since: "latest"`** (oder `<snapshot_id>`) für inkrementelle UI-Diffs, statt nach jedem Klick den gesamten Fensterbaum neu zu lesen.
- Unterstützt **`query`**-Teilstringfilterung zur gezielten Isolation einzelner Schaltflächen, Eingabefelder oder Menüs.
- Unterstützt **`screenshot_out_file`** plus `max_dimension` / `max_image_dimension`, sodass Verifikationsbilder auf die Festplatte geschrieben werden, statt Base64-Bytes in den Chat-Verlauf zu stopfen.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion in der Desktop-GUI-Automatisierung

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse bei `cua-driver` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Schicht 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` Proxy-Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + serverseitige Regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** Vorab-Reduktion | Nur für Claude (hilft weder Codex CLI noch Cursor oder Antigravity-Desktop-Agenten); `0` Schicht-2-Diff- oder Kürzungskontrolle |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Schicht 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; abstimmbare Kompression + optional `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Native Binärdateien nötig; `--shrinkfit` fängt AX-Bäume >20k chars ab, bietet aber keine Offline-`token-autopsy`-Cache-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Schicht 1: Schemas + Sicherheit | MIT; kompiliertes Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe Vorab-BM25-Einsparung (umgeht 40/128-Limits) | Nützlich zum Absichern destruktiver GUI-Aktionen (`kill_app`, `run_script`), aber Daemon erhöht Einrichtungsaufwand; keine verlustfreie Schicht-2-Kompression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Schicht 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces mit Pro-Tool-Schaltern & Metadaten-Overrides | Abhängig von Workspace-Aufteilung | Isoliert `cua-driver` aus Coding-Workspaces heraus, doch im GUI-Workspace laden weiterhin alle `63` Tools voll; benötigt Docker/DB; Upstream nennt Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** | Schicht 2: Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-Payloads; **40 %–80 %+** auf ausführlichem JSON | **0 %** Schicht-1-Reduktion (belässt die `63.122`-Token-Steuer in Runde 1); ideal unter einem Schicht-1-Falter bei JSON-AX-Elementarrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT; reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde), `<0,2ms` BM25, `minify_tool_schema()`, `16KB`-Limit + `token-autopsy` | **`99,4 %`** auf `cua-driver` (`63.122 → 387`); **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`) | **Nur `stdio`** (keine Web UI, kein `HTTP` oder OAuth); erfordert Python `>=3.11`; hartes `16KB`-Limit kürzt riesige AX-Dumps, sofern nicht `since: "latest"` / `query` genutzt wird |

---

## 60-Sekunden-CLI-Selbsttest & Szenario-Entscheidungsleitfaden

Prüfen Sie offline, ob Ihre Workstation für `cua-driver` `63.122` oder `41.836` Tokens bezahlt, und spüren Sie Schicht-2-Baum-Dump-Lecks auf:

```bash
# 1. Live-stdio-Schema-Gewicht messen (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Sitzungskosten der letzten 7 Tage aufschlüsseln (Turn-1-Schemas vs. AX-Baum-Replay)
uvx hardfence autopsy --days 7

# 3. Alle 63 cua-driver-Tools auf 387 Tokens/Runde falten (reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungsleitfaden
1. **Reine Browser-Aufgabe (kein nativer macOS Finder, DaVinci oder Systemdialoge):** Bevorzugen Sie [Playwright MCP](../tools/playwright.md) (`25` Tools / `6.049` Tokens) oder [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` Tools / `9.165` Tokens), statt die `63`-Tool-OS-Oberfläche von `cua-driver` zu laden.
2. **Native GUI-Automatisierung über Cursor, Codex CLI, Antigravity oder Claude Code:** Wickeln Sie `cua-driver mcp` konsequent in **`hardfence mcp-diet`** (`63.122 → 387` Tokens/Runde, **`-99,4 %`**) oder **`mcp-compressor`** ein und erzwingen Sie `since: "latest"`, `query`, `tree_format: "markdown"` sowie `screenshot_out_file`.
3. **Ausschließlich Claude Code:** Nutzen Sie **Anthropic Tool Search (`defer_loading: true`)** ohne zusätzliche lokale Middleware.
4. **Geteilte Hosts mit hohen Sicherheitsanforderungen für `kill_app` / `run_script`:** Setzen Sie **`mcpproxy-go`** (`call_tool_destructive`-Freigaben) oder **MetaMCP** mit Pro-Tool-Schaltern ein.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum meldet `cua-driver mcp` im `stdio` `tools/list` 63.122 Roh-Tokens, während der Antigravity-Cache-Snapshot 41.836 Tokens zeigt?
Live-`cua-driver mcp` sendet vollständige MCP-Metadaten über `63` Tools hinweg, darunter `16.089` Tokens `outputSchema` (bei `34/63` Tools), `1.728` Tokens `annotations`, `1.629` Tokens `risk`-Objekte, `817` Tokens `capabilities`, `142` Tokens `deprecated` (`3/63` Tools) und `881` Tokens aus JSON-Schlüssel-Framing sowie `inputSchema`→`parameters`-Normalisierung (`1.023` Tokens kombiniert außerhalb der vier Hauptblöcke; `21.286` Tokens insgesamt). Antigravity entfernt diese Nicht-Kernfelder bei der Cache-Normalisierung (`name`, `description`, `parameters`) und senkt die gespeicherte Kopie auf `41.836` Tokens — während `stdio`-Clients, die den rohen Server-Katalog weiterreichen, alle `63.122` Tokens bezahlen.

### 2. Warum kostet allein `get_window_state` 3.995 Tokens — und wie viel spart `hardfence mcp-diet` bei `cua-driver`?
`get_window_state` bündelt `20` Eingabeparameter (`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements` usw.), `996` Tokens erklärender `description`-Prosa und `1.120` Tokens `outputSchema` — damit ist ein einzelnes Tool schwerer als alle `9` Tools von `gbrain` (`3.471` Tokens) zusammen. Das Falten von `cua-driver` hinter `hardfence mcp-diet` ersetzt alle `63` Tools durch den `387`-Token-Mikrokernel aus `mcp_discover` + `mcp_invoke` (**`-99,4 %`**).

### 3. Wie verhindern `since: "latest"`, `query` und `screenshot_out_file` eine Schicht-2-Kontextexplosion bei nativer GUI-Automatisierung?
Die Übergabe von `since: "latest"` liefert nur die seit dem vorherigen `get_window_state`-Snapshot geänderten UI-Elemente zurück, statt in jeder Runde über 250 Knoten neu zu senden; `query` filtert den Baum vor der Serialisierung per Teilstring; und `screenshot_out_file` (zusammen mit `include_screenshot: false`, wenn keine visuelle Prüfung nötig ist) verhindert, dass Base64-Bildtokens in den Gesprächsverlauf injiziert werden.

### 4. Wann sollte ein Agent `playwright` (`6.049` Tokens) oder `chrome-devtools` (`9.165` Tokens) statt `cua-driver` (`63.122` Tokens) verwenden?
Nutzen Sie [Playwright MCP](../tools/playwright.md) für deterministische Headless-Webtests und Formular-Automatisierung sowie [Chrome DevTools MCP](../tools/chrome-devtools.md) für Live-Browser-DOM/CSS/Console/Network-Inspektion — sie benötigen `85 %–90 %` weniger Vorab-Tokens und liefern verlässliche DOM-Selektoren ohne OS-Fensterfokus. Reservieren Sie `cua-driver` für native macOS-Desktop-Apps, System-Dateiauswahldialoge oder hybride GUI-Workflows, die reine Browser-APIs nicht erreichen können.

---

## Verwandte Benchmarks
- [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP Token-Benchmark](../tools/playwright.md) (`25` Tools = `6.049` Tokens/Runde)
- [Chrome DevTools MCP Token-Benchmark](../tools/chrome-devtools.md) (`33` Tools = `9.165` Tokens/Runde)
- [Filesystem MCP Token-Benchmark](../tools/filesystem.md) (`16` Tools = `5.769` Tokens/Runde)
