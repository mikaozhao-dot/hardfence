[English](../../en/tools/playwright.md) | [简体中文](../../zh-CN/tools/playwright.md) | [Deutscher Benchmark-Index](../index.md)

# Playwright MCP (`@playwright/mcp`) Token-Verbrauchs-Benchmark: Knappe Prosa, `anyOf`-Resistenz & Accessibility-Tree-Bloat

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`, GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Alle Alternativen unten – Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse – werden fair mit ihrer realen Architektur, ihren Stärken und Einschränkungen bewertet, ebenso wie die eigenen Grenzen von `hardfence` (derzeit nur `stdio`, `Python >=3.11` erforderlich, keine Web UI/HTTP/OAuth und harte `16KB`-/`16.384`-Byte-Antwortkürzung). Alle Schema-Zahlen lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

> **Datenquelle – Lokale Workstation-Messung (`local_measured`):** Alle Kennzahlen unten stammen aus einer **Lokalen Workstation-Messung** über `stdio` mit `npx -y @playwright/mcp --headless --isolated` (`25` Live-Tools erfasst per `tools/list`) und wurden mit dem deterministischen Token-Schätzer von `hardfence` berechnet: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Kernergebnisse & Benchmark-Überblick

Microsofts `@playwright/mcp` gehört zu den saubersten Browser-Automatisierungs-Schemas im gesamten MCP-Ökosystem. Über **25 bereitgestellte Tools** beträgt sein roher `tools/list`-Footprint **`6.049` Tokens pro Runde** (durchschnittlich **`242` Tokens pro Tool**) – damit `34,0 %` kleiner als [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` Tools = `9.165` Tokens), `90,4 %` kleiner als das native macOS-GUI-Tool [CUA Driver MCP](../tools/cua-driver.md) (`63` Tools = `63.122` Tokens) und `88,6 %` kleiner als [Firecrawl MCP](../tools/firecrawl.md) (`39` Tools = `52.954` Tokens).

Dennoch zeigt `@playwright/mcp` eine kontraintuitive Optimierungs-Eigenheit: **Naive Schema-Minimierung schrumpft es kaum.** Das Ausführen von `minify_tool_schema()` senkt Playwright von `6.049` auf `3.782` Tokens – lediglich **`37,5 %` Reduktion**, verglichen mit `-69,6 %` bei `cua-driver` oder `-69,5 %` bei `firecrawl`. Da Playwrights Tool-Beschreibungen bereits extrem knapp sind (`499` Tokens über alle 25 Tools), steckt der Großteil des Gewichts in strukturellem JSON Schema (`anyOf`-nullable Enums, einheitliche `element`- + `target`-Parameter) und MCP-`annotations` (`716` Tokens). Durch Folding hinter `hardfence mcp-diet` schrumpft die gesamte 25-Tool-Oberfläche auf **`387` Tokens pro Runde (`-93,6 %`)**.

| Kennzahl | Gemessener Wert | Technischer Kontext |
|---|---:|---|
| **Datenquelle** | `Lokale Workstation-Messung` | `npx -y @playwright/mcp --headless --isolated` (`stdio` Live-`tools/list`) |
| **Bereitgestellte Tools (`tools/list`)** | `25` | Navigation, ARIA-Snapshot, Elementinteraktion, Medienemulation, Netzwerk/Konsole, Tabs |
| **Rohe Vorab-Schema-Steuer** | `6.049` Tokens pro Runde | Knappe `499`-Token-Beschreibungen + `716`-Token-`annotations` & `anyOf`-Unions |
| **Durchschnitt Tokens / Tool** | `242` Tokens pro Tool | Kleinster Vorab-Footprint unter den Browser-/Web-Tools der Kategorie 2A |
| **Minimierte Schema-Tokens** | `3.782` Tokens | Nur **`-37,5 %`** Rückgang, da `anyOf`-Strukturen nicht sicher entfernt werden können |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens pro Runde | **`-93,6 %`** (`mcp_discover` + `mcp_invoke`-Mikrokernel) |
| **Erkannte Bloat-Tags** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations`, wiederholtes `$schema` + `element`/`target`, `anyOf`-Unions |

---

## Schema-Anatomie & `top_heavy_tools`-Aufschlüsselung

Die Live-Inspektion von `@playwright/mcp` offenbart einen deutlichen Kontrast zu Prosa-lastigen Servern:

1. **Extrem schlanke Beschreibungen vs. durchgängige `annotations`-Metadaten:** Der gesamte `description`-Text über alle `25` Tools beträgt nur **`499` Tokens** (~20 Tokens pro Tool). Dagegen erscheinen MCP-`annotations` (`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`) auf **`25/25` Tools** und beanspruchen **`716` Tokens (`11,8 %` des gesamten Roh-Schemas)** – Metadaten wiegen hier schwerer als die eigentlichen Tool-Beschreibungen.
2. **Wiederholtes JSON-Schema-2020-12- und Interaktions-Gerüst:** Alle `25` Tools tragen `"$schema": "https://json-schema.org/draft/2020-12/schema"` und `"additionalProperties": false`, während `7` interaktive Tools exakt dieselben Parameterblöcke für `"element"` (menschenlesbares Berechtigungslabel) und `"target"` (Snapshot-Referenz oder Selektor) wiederholen.
3. **Nullable `anyOf`-Unions trotzen struktureller Minimierung:** Die Top 5 der schwersten Tools in `@playwright/mcp`:

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Reduktion | Haupttreiber des Schema-Gewichts |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47,5 %` | 6 Properties (`element`, `target`, `type`-Enum `["png","jpeg","webp"]`, `filename`, `fullPage`, `scale`-Enum `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18,7 %`** | 5 Properties (`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`), jeweils mit verschachteltem `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` |
| 3 | `browser_fill_form` | `350` | `171` | `-51,1 %` | Verschachteltes `fields`-Objektarray (`element`, `target`, `name`, `type`-Enum `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55,9 %` | `text`, `regex`, `filename`; im Schema explizit dokumentiert als ``"cheaper than capturing the whole snapshot"`` |
| 5 | `browser_drop` | `325` | `223` | `-31,4 %` | `element`, `target`, `paths`-Array und `data`-Objekt mit `propertyNames`- + `additionalProperties`-Constraints |

Der vollständige 25-Tool-Katalog umfasst `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs` und `browser_wait_for`. Bemerkenswert: `browser_emulate_media` schrumpft bei Minimierung nur um `18,7 %` (`369 → 300`), da seine nullable `anyOf`-Unions auf geringer Schema-Tiefe liegen und für Typvalidität erhalten bleiben müssen. Sicherheitsrelevant ist zudem `browser_run_code_unsafe`, dessen Schema ausdrücklich auf ``"RCE-equivalent"``-Ausführungssemantik hinweist und daher in geteilten Umgebungen gesperrt oder abgesichert werden sollte.

---

## Zwei-Ebenen-Kostenmechanik: Warum ein 6.049-Token-Server trotzdem eskaliert

### Ebene 1: Einzelverträglichkeit vs. Multi-Server-Obergrenzen
Ist `@playwright/mcp` der einzige MCP-Server eines dedizierten QA-Agenten, sind `6.049` Tokens pro Runde (oder `3.782` minimiert) gut beherrschbar – wenngleich das Falten hinter `hardfence mcp-diet` (`387` Tokens pro Runde) immer noch `5.662` Tokens pro Runde (`-93,6 %`) einspart.

Unmittelbar schmerzhaft werden `6.049` Tokens und **25 Tools** jedoch in **gemischten Entwickler-Stacks**:
- **Cursors harte 40-Tool-Grenze:** Wird `@playwright/mcp` (`25` Tools) neben `GitHub MCP` (`158` Tools) oder auch nur neben `filesystem` (`16` Tools) + `docker` (`19` Tools) geladen, sprengt das sofort Cursors 40-Tool-Limit (`60` Tools gesamt bzw. `41` bereits mit `playwright` + `filesystem`).
- **Workstation-Prompt-Cache-Sprengradius:** Auf unserer **5-Server-Basis** (`davinci-resolve` 37/39.780 + `libtv` 70/38.413 + `chrome-devtools` 33/9.165 + `editroom` 44/8.502 + `gbrain` 9/3.471 = **`193` Tools / `99.331` Tokens pro Runde**) drückt ungefaltetes Playwright Runde 1 über `105k` Tokens. Das Folding hinter `mcp-diet` fixiert den gesamten Katalog auf `387` Tokens pro Runde (`-99,6 %` auf der 5-Server-Basis).

### Ebene 2: `tools/call`-Accessibility-Tree- & Screenshot-Bloat
Playwrights eigentlicher Kostenmultiplikator liegt auf **Ebene 2 (`tools/call`)** während mehrstufiger E2E-Läufe:

- **`browser_snapshot`-Baum-Dumps:** Playwright ersetzt fragile CSS-Selektoren durch strukturierte ARIA-Accessibility-Snapshots. Auf modernen Dashboards, Feeds oder E-Commerce-Seiten injiziert ein einziger unbegrenzter `browser_snapshot`-Aufruf – vor allem mit `boxes: true` (Bounding Boxes) – **10.000–35.000+ Tokens** an YAML-/Markdown-Knoten ins Transkript, die in jeder Folgerunde erneut gesendet werden.
- **Inline-Screenshots & Netzwerk-Wasserfälle:** Ein `browser_take_screenshot` ohne `filename` liefert Bild-Payloads direkt in den Kontext; `browser_network_requests` mit `static: true` oder `browser_console_messages` mit `all: true` flutet den Verlauf mit Rauschen statischer Assets.

**Playwrights eingebaute Ebene-2-Notausgänge:** `@playwright/mcp` bietet drei wirksame native Schutzmechanismen:
1. **`browser_find` statt `browser_snapshot`:** Sucht per `text` oder `regex` im Accessibility-Baum, ohne den gesamten Baum zu serialisieren (``"cheaper than capturing the whole snapshot"``).
2. **`depth`- und `target`-Scoping bei `browser_snapshot`:** Begrenzt Snapshots auf einen Zielcontainer `target` und eine begrenzte Tiefe `depth` statt des kompletten `document`.
3. **`filename`-Auslagerung auf die Festplatte bei 8 Tools:** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot` und `browser_snapshot` akzeptieren sämtlich `filename`, um Ausgaben lokal abzulegen statt sie im Chat-Verlauf zu wiederholen.

---

## 6-Lösungen-Vergleichsmatrix für Playwright-Workflows

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Belegte Einsparung | Ehrliche Einschränkungen bei `@playwright/mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` Proxy-Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + serverseitiger Regex / BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** Vorab-Reduktion | Nur Claude (nicht auf Cursor, Codex CLI oder Antigravity übertragbar); 0 Ebene-2-Snapshot-Komprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; justierbare Komprimierung + optionales `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Nativ kompilierte Binaries; keine Offline-Sitzungs-Autopsy für Ebene-2-Snapshot-Wiederholungen |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | MIT; Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe Vorab-BM25-Ersparnis (umgeht 40/128-Limits) | Nützlich zur Absicherung von `browser_run_code_unsafe` per Freigabe-Gate, für Solo-E2E-Skripte jedoch schwergewichtig; keine verlustfreie Ebene-2-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Isolation | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces mit Tool-Schaltern & Metadaten-Overrides | Abhängig von Workspace-Aufteilung | Ideal zum Abschalten von `browser_run_code_unsafe` pro Workspace, erfordert jedoch Docker/DB und faltet aktive Tools nicht pro Runde; Wartung verlangsamt |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** bei GitHub-Payloads; **40 %–80 %+** bei ausführlichem JSON | **0 %** Ebene-1-Schema-Folding; stark bei strukturiertem JSON (z. B. `browser_network_requests`), geringerer Effekt auf rohen ARIA-YAML-Text |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | MIT; reine Python `>=3.11`-Stdlib (`0` externe Deps, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens pro Runde), `<0,2 ms` BM25, `minify_tool_schema()`, `16KB`-Cap + `token-autopsy` | **`93,6 %`** bei Playwright (`6.049 → 387`); **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`) | **Nur `stdio`** (keine Web UI, kein HTTP oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung kappt große `browser_snapshot`-Ausgaben statt sie verlustfrei zu komprimieren |

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungshilfe

Prüfen Sie in 60 Sekunden, ob Ihre Playwright-Sitzungen Multi-Server-Ebene-1-Steuern oder Ebene-2-Snapshot-Wiederholungs-Bloat zahlen:

```bash
# 1. Runde-1-Schema-Kosten über konfigurierte stdio-MCP-Server prüfen (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. 7 Tage historischer Sitzungs-Transkripte auf Snapshot-Schneeball untersuchen
uvx hardfence autopsy --days 7

# 3. Playwright + Begleitserver auf 387 Tokens/Runde falten (reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungshilfe
1. **Eigenständige Playwright-E2E-Sitzungen mit `<30` Tools über alle Server:** Belassen Sie `@playwright/mcp` direkt, um einen zusätzlichen Discovery-Aufruf zu vermeiden, aber weisen Sie Ihren Agenten an, `browser_find` zu bevorzugen, `browser_snapshot` mit `depth`/`target` zu begrenzen und bei Screenshots sowie Traces `filename` zu übergeben.
2. **Playwright neben `chrome-devtools`, `cua-driver`, `github` oder `firecrawl`:** Falten Sie den gesamten `stdio`-Stack hinter **`hardfence mcp-diet`** (`387` Tokens pro Runde, `-93,6 %` bei Playwright allein und `-99,6 %` auf der 5-Server-Basis) oder **`mcp-compressor`**.
3. **Enterprise-Teams, die `browser_run_code_unsafe` sperren oder freigeben müssen:** Nutzen Sie **MetaMCP**-Tool-Schalter oder **`mcpproxy-go`**-Ausführungsfreigaben.
4. **Reine Claude-Code-Pipelines:** Aktivieren Sie **Anthropic Tool Search (`defer_loading: true`)** ohne externe Abhängigkeiten.

---

## Häufig gestellte Fragen (FAQ)

### 1. Ist `@playwright/mcp` (`6.049` Tokens / 25 Tools) klein genug, um auf Schema-Folding zu verzichten?
Wenn Playwright Ihr **einziger** MCP-Server in einer kurzen Sitzung ist, sind `6.049` Tokens pro Runde relativ moderat und der Verzicht auf `mcp_discover` hält die Latenz minimal. Sobald Playwright neben anderen Dev-Tools – etwa `github` (`158` Tools / `48.589` Tokens) oder `firecrawl` (`39` Tools / `52.954` Tokens) – läuft oder Cursors 40-Tool-Deckel trifft, beseitigt Folding hinter `mcp-diet` (`387` Tokens pro Runde, `-93,6 %`) sowohl das Tool-Limit als auch den Runde-1-Präfix-Bloat.

### 2. Warum verkleinert `minify_tool_schema` Playwright MCP nur um `37,5 %` (`6.049 → 3.782`), während `mcp-diet` `93,6 %` (`→ 387`) einspart?
Playwrights `description`-Felder summieren sich über alle 25 Tools auf nur `499` Tokens, sodass Prosa-Kürzung wenig bringt. Das restliche Gewicht steckt in strukturellen Verträgen – `25/25` `annotations` (`716` Tokens), verschachtelten `fields`-Arrays (`browser_fill_form`) und `anyOf`-nullable Enums (`browser_emulate_media` schrumpft nur um `18,7 %` von `369` auf `300`). Erst Lazy Discovery (`mcp_discover` + `mcp_invoke`) entkoppelt Runde 1 von der gesamten 25-Tool-Oberfläche und senkt sie auf `387` Tokens.

### 3. `browser_find` vs. `browser_snapshot` vs. `browser_take_screenshot`: Was verbraucht auf Ebene 2 am wenigsten Tokens?
`browser_find` verbraucht am wenigsten, da es den Live-ARIA-Baum per `text` oder `regex` abfragt, ohne den gesamten DOM-/a11y-Baum zu serialisieren. Danach folgt `browser_snapshot` mit `target`- und `depth`-Begrenzung (und `boxes: false`), während ein unbegrenzter `browser_snapshot` oder ein Inline-`browser_take_screenshot` (ohne `filename`-Auslagerung auf die Festplatte) über nachfolgende Runden 10×–50× mehr Tokens verbraucht.

### 4. Sollte ich `hardfence mcp-diet` mit `Terse` oder `filename`-Offloading für Playwright-E2E-Sitzungen kombinieren?
Die Nutzung von `@playwright/mcp`s eingebautem `filename`-Parameter bei `browser_snapshot`, `browser_take_screenshot`, `browser_network_requests` und `browser_console_messages` ist die sauberste erste Schutzlinie, da Dateien auf der Festplatte null Konversations-Tokens verbrauchen. Die Kombination aus `mcp-diet` (das Ausreißer-Antworten bei `16KB` kappt) und `filename`-Offloading deckt Ebene 1 und Ebene 2 ab; `Terse` hilft zusätzlich speziell bei der Inspektion großer Inline-JSON-Netzwerk-Payloads.

---

## Verwandte Benchmarks
- [50-Tool-Master-MCP-Token-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Browser-, Dev- & Cloud-Infra-MCP-Token-Überblick](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Chrome DevTools MCP Token-Benchmark](../tools/chrome-devtools.md) (`33` Tools = `9.165` Tokens pro Runde)
- [CUA Driver MCP Token-Benchmark](../tools/cua-driver.md) (`63` Tools = `63.122` Tokens pro Runde)
- [Firecrawl MCP Token-Benchmark](../tools/firecrawl.md) (`39` Tools = `52.954` Tokens pro Runde)
- [Deutscher Benchmark-Index](../index.md)
