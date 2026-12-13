**Sprachen:** [English](../../en/tools/sentry.md) | [简体中文](../../zh-CN/tools/sentry.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Sentry MCP Token-Verbrauchs-Benchmark: Warum 79 Tools 90.743 Tokens pro Runde verbrennen (51,1 % sind `outputSchema`)

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Die Anbindung von Sentry an Claude Code, Cursor, Codex CLI oder Antigravity ermöglicht es einem Agenten, Produktions-Stacktraces, Trace-Spans, Alert-Regeln und Seer-AI-Analysen direkt neben dem Repository abzurufen. Doch eine lokale Live-`stdio`-Messung von [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) offenbart einen der heftigsten Token-Schocks im gesamten 50-Tool-Benchmark: **`79` Tools verbrennen in jeder einzelnen Runde `90.743` Tokens (`1.149` Tokens pro Tool im Durchschnitt)**.

Das bedeutet: **Ein einziger Sentry-MCP-Server verbraucht nahezu so viele Tokens wie eine komplette Fünf-Server-Produktions-Workstation** (`193` Tools = `99.331` Tokens pro Runde über `davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502`, `gbrain` `9`/`3.471` → `387` gefaltet, `-99,6 %`) und übertrifft `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde) um das **`4,69-Fache`**. Noch verblüffender: **Mehr als die Hälfte von Sentrys `90.743` Tokens (`46.344` Tokens bzw. `51,1 %`) stammt aus `outputSchema`-Rückgabetyp-Definitionen**, die an `72` der `79` Tools hängen — einschließlich eines einzigen Tools, `get_issue_details`, dessen `outputSchema` allein **`4.837` Tokens** wiegt.

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Lokale Workstation-Messung`** (`local_measured`)
- **Evidenz-Referenz:** Lokale `stdio`-Messung (`mcp_probe.probe_server`): `npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` auf kompaktem UTF-8-JSON (identisch für alle 50 Tools in dieser Matrix)
- **Hinweis zum Client-Limit:** Mit `79` Tools überschreitet `@sentry/mcp-server` sofort **Cursors `40`-Tool-Limit (`1,98x`)**, noch bevor irgendein Git-, Filesystem- oder Browser-Server hinzukommt.

| Kennzahl | Messwert | Technische Auswirkung |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **79** | Allein fast das `2-Fache` von Cursors `40`-Tool-Obergrenze |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **90.743** Tokens/Runde | `292.632` Bytes kompaktes JSON (`~45 %` eines 200k-Kontextfensters) in Runde 1 |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **1.149** Tokens pro Tool | Höhere Dichte pro Tool als `davinci-resolve` (`1.075` Tokens pro Tool) |
| **Minimiertes Gewicht (`minified_tokens`)** | **29.804** Tokens/Runde | **-67,2 %** durch `minify_tool_schema()` beim Entfernen von `outputSchema` & Metadaten — dennoch bleiben `29,8k` sehr schwer |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-99,6 %** | `90.743 -> 387` Tokens pro Runde |
| **Diagnose-Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `46.344` Tokens (`51,1 %`) sind `outputSchema` bei `72/79` Tools |

Neben unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 Tools, 99.331 Tokens pro Runde → 387 gefaltet, `-99,6 %`**) erreicht Sentry (`90.743` Tokens) **91,4 % dieser gesamten Fünf-Server-Basislinie** in einem einzigen Server.

---

## Warum Sentry MCP 90.743 Tokens/Runde verbrennt: `outputSchema`-Explosion & Schicht-2-Dumps

### Schicht 1: `outputSchema` (`51,1 %`) + Tiefe-6-Regel- & Monitor-Eingaben

Die Zerlegung der `90.743` Roh-Tokens von `@sentry/mcp-server` nach Top-Level-JSON-Schlüsseln legt die genaue Ursache offen:

- **`outputSchema`: `46.344` Tokens (`51,1 %`)** über **`72` von `79` Tools** — erschöpfende JSON-Schema-Spiegel von Sentry-API-Antwortobjekten (`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests` usw.).
- **`inputSchema`: `34.148` Tokens (`37,6 %`)** über `79` Tools — stark getrieben durch Tiefe-5-/Tiefe-6-Schemata für Alert-Regeln, Metrik-Monitore und Trace-Suchen.
- **`description`: `5.648` Tokens (`6,2 %`)** (`~71` Tokens/Tool).
- **`annotations`: `1.710` Tokens (`1,9 %`)**, **`title`: `422` Tokens**, **`name`: `408` Tokens** und **`_meta`: `62` Tokens** (bei `2` Tools).

Da `minify_tool_schema()` `outputSchema`, `annotations`, `title`, `_meta` und `$schema`-Metadaten entfernt und `100 %` der `inputSchema`-Verträge intakt hält, reduziert Minimierung Sentry um **-67,2 % (`90.743 -> 29.804` Tokens)**. Dennoch verbrennen **`29.804` Tokens über `79` Tools in jeder Runde ~15 % eines 200k-Fensters** und sprengen weiterhin Cursors 40-Tool-Limit. Erst BM25-Lazy-Folding (`hardfence mcp-diet` → `387` Tokens/Runde, `-99,6 %`) eliminiert sowohl das `outputSchema`-Gewicht als auch den `29,8k`-`inputSchema`-Katalog gleichzeitig.

#### Die 5+ schwersten Tools in `@sentry/mcp-server`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Struktureller Bloat-Treiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5.295** | **308** | **Allein `outputSchema` umfasst `4.837` Tokens (`91,3 %`, `16.322` chars)** über `11` verschachtelte Rückgabeobjekte (`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`), während `inputSchema` nur `321` Tokens misst |
| 2 | `get_alert_rule` | **2.966** | **279** | `outputSchema` = `2.513` Tokens vs. `inputSchema` = `333` Tokens |
| 3 | `get_issue_activity` | **2.304** | **257** | `outputSchema` = `1.957` Tokens vs. `inputSchema` = `258` Tokens |
| 4 | `get_agent_conversation_details` | **2.209** | **332** | `outputSchema` = `1.705` Tokens vs. `inputSchema` = `345` Tokens |
| 5 | `update_alert_rule` | **2.207** | **1.033** | **Doppelter Bloat**: Tiefe-6-`inputSchema` (`1.241` Tokens: `triggers`, `actionFilters`, `addProjectSlugs` usw.) **plus** `outputSchema` (`786` Tokens) |

Direkt hinter den Top fünf folgen fünf weitere `~2.000`-Token-Tools: `get_replay_details` (`2.084` roh / `451` min), `search_traces` (`2.058` / `694`, Tiefe 5), `create_alert_rule` (`2.003` / `809`, Tiefe 6), `update_metric_monitor` (`1.977` / `954`, Tiefe 6) und `create_metric_monitor` (`1.956` / `923`, Tiefe 6). In einer normalen Bugfix-Schleife lässt bereits 6-minütiges Warten auf lokale Reproduktion oder Testläufe die 5-Minuten-Prompt-Cache-TTL ablaufen — und berechnet beim nächsten Prompt erneut `90.743` Tokens, sofern Schicht 1 nicht gefaltet ist.

### Schicht 2: Stacktrace-, Breadcrumb-, Trace- & Replay-JSON-Dumps

Auf **Schicht 2 (`tools/call`-Antworten)** ist Sentry genauso kostspielig. Die Analyse eines echten Produktionsfehlers über `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details` oder `get_profile_details` liefert tief verschachtelte Stack-Frames, Quellcode-Kontextzeilen, Request-Header, Breadcrumbs und Seer-/Span-Bäume. Einmal im Gesprächsverlauf gelandet, werden diese mehrkilobyte-großen JSON-Dumps in jeder Code-Edit-Runde bis zur Kompaktierung wiederholt.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion für Sentry MCP

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Gebunden an Anthropic API & Claude Code (hilft nicht bei Cursor-40-Limit oder Codex CLI); keine Schicht-2-Stacktrace-Kompression |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade; abstimmbare Kompression + `--shrinkfit` (>20.000 chars) | **70 %–97 %** Vorab-Reduktion | Native Rust/PyO3/napi-rs-Abhängigkeiten; keine Offline-Session-Replay-Autopsie oder Cache-Kollaps-Forensik |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA-Quarantäne & SARIF | Hohe BM25-Reduktion (umgeht 40-Tool-Limit) | Permanenter Daemon + Quarantäne-Workflow erhöhen Betriebsgewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces mit Pro-Tool-Schaltern (z. B. Ausblenden von Alert-/Metrik-Monitor-CRUD) | Abhängig von manuellen Schaltern/Aufteilungen | Erfordert Docker/Node.js + DB; keine automatische BM25-Faltung pro Runde im aktiven Workspace; Wartungsverzögerungen vermerkt |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`, Round-Trip-verifiziert) + Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **Faltet Schicht-1-Schemas nicht** — Sentrys `90.743` Tokens (`46.344` in `outputSchema`) laden weiterhin vorab, sofern kein Schicht-1-Falter davor sitzt |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) per `<0,2ms` BM25 + `minify_tool_schema()` + `16KB`-Limit + `token-autopsy` | **99,6 %** auf Sentry (`90.743 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (kann Sentrys Remote-HTTP/OAuth-Endpunkt `mcp.sentry.dev/mcp` nicht proxien); erfordert **Python >=3.11**; harte **`16KB` (`16.384 B`) Kürzung** statt verlustfreier JSON-Kodierung |

### Remote-Sentry HTTP/OAuth (`mcp.sentry.dev`) vs. lokales `stdio` (`@sentry/mcp-server`)

Sentry bietet sowohl einen lokalen `stdio`-Server (`npx -y @sentry/mcp-server --access-token=...`) als auch einen gehosteten Remote-HTTP/OAuth-MCP-Server (`https://mcp.sentry.dev/mcp`) an. Da `hardfence mcp-diet` **heute nur `stdio` unterstützt** und keine Streamable-HTTP- oder OAuth-Flows verarbeitet, sollten Teams mit dem gehosteten Remote-Sentry-Endpunkt **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** oder **Anthropic `defer_loading`** (falls nur Claude genutzt wird) wählen. Teams auf lokalem `stdio`-`@sentry/mcp-server` erhalten mit `hardfence mcp-diet` ohne externe Abhängigkeiten `-99,6 %` Schicht-1-Reduktion (`90.743 -> 387` Tokens/Runde) und automatische `16KB`-Kürzung riesiger Stacktrace-/Breadcrumb-Dumps — und können bei Bedarf **Terse** darunter stapeln, um sich wiederholende Trace-/Event-JSON-Arrays unter `16KB–50KB` verlustfrei zu komprimieren.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsmatrix

Prüfen Sie, ob Sentrys `outputSchema`-Bloat oder Schicht-2-Stacktrace-Dumps Ihre Token-Kosten treiben:

```bash
# 1. Aktive stdio-MCP-Schemas offline messen (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Sitzungsverbrauch der letzten 7 Tage zuordnen (Schema-Präfix vs. Trace-/Stacktrace-Replay)
uvx hardfence autopsy --days 7
```

**Praktischer Sentry-Entscheidungsleitfaden:**
1. **Einsatz von lokalem `stdio` (`npx -y @sentry/mcp-server`) über Cursor / Claude Code / Codex / Antigravity:** Wickeln Sie es in **`hardfence mcp-diet`** (`90.743 -> 387` Tokens/Runde, `-99,6 %`), um alle `46.344` `outputSchema`-Tokens zu entfernen, Cursors `40`-Tool-Limit zu umgehen und ausufernde Trace-Dumps bei `16KB` zu deckeln.
2. **Nutzung von Sentrys gehostetem Remote-HTTP/OAuth-MCP (`mcp.sentry.dev`):** Setzen Sie **Atlassian Labs `mcp-compressor`** oder **`mcpproxy-go`** (bzw. Anthropic `defer_loading: true` in Claude Code) ein.
3. **Analyse langer Multi-Span-Traces oder Event-Listen, bei denen `16KB`-Kürzung wichtige Frames abschneidet:** Stapeln Sie **`Terse`** hinter Ihrem Schicht-1-Proxy oder nutzen Sie `mcp-compressor --shrinkfit` für wiederherstellbare Antworten >20.000 chars.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `@sentry/mcp-server` 90.743 Tokens über nur 79 Tools (`1.149` pro Tool im Schnitt — fast so viel wie eine ganze 5-Server-Workstation)?
In unserer Live-`stdio`-Messung stammen **`46.344` Tokens (`51,1 %`) von Sentrys `90.743`-Token-Fußabdruck aus `outputSchema`-Definitionen**, die bei `72` von `79` Tools vorhanden sind. Beispielsweise wiegt allein `get_issue_details` **`5.295` Roh-Tokens**, wovon **`4.837` Tokens (`91,3 %`) auf sein `outputSchema`** über `11` verschachtelte Rückgabeobjekte (`issue`, `event`, `seer`, `replays`, `suspectCommit` usw.) entfallen, verglichen mit nur `321` Tokens für `inputSchema`.

### 2. Warum senkt `minify_tool_schema()` Sentry von `90.743` auf `29.804` Tokens (`-67,2 %`), und warum sind `29.804` immer noch zu hoch?
`minify_tool_schema()` entfernt `outputSchema`, `annotations` (`1.710` Tokens), `title` (`422` Tokens), `_meta` und redundante Metadaten bei `100 %` Erhalt von `inputSchema`. Das streicht sofort `60.939` Tokens — doch `29.804` Tokens an Tiefe-5-/Tiefe-6-`inputSchema`-Parametern über `79` Tools (`update_alert_rule` `1.033` min Tokens, `update_metric_monitor` `954` min Tokens) belegen weiterhin ~15 % eines 200k-Fensters pro Runde und sprengen Cursors 40-Tool-Obergrenze. Erst das Falten in `mcp_discover` + `mcp_invoke` (`387` Tokens, `-99,6 %`) beseitigt beide Schichten des Turn-1-Bloats.

### 3. Wie stoppt man Stacktraces, Breadcrumbs, Traces und Replays von Sentry vor einem Aufblähen des Schicht-2-Kontexts?
Erstens sollten ungefilterte Aufrufe von `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details` und `get_replay_details` ohne enge Filter oder Limits vermieden werden. Zweitens wickeln Sie `stdio`-Sentry hinter **`hardfence mcp-diet`** (harte `16KB` / `16.384 B` Obergrenze mit Paginierungshinweisen) oder **`mcp-compressor --shrinkfit`** (wiederherstellbare Kürzung >20k chars) ein oder stapeln **`Terse`**, um sich wiederholende JSON-Span-/Frame-Arrays verlustfrei um `40 %–80 %+` zu komprimieren.

### 4. Wann sollte ein Team `mcp-compressor` / `mcpproxy-go` gegenüber `hardfence mcp-diet` für Sentry MCP wählen?
Wählen Sie **`hardfence mcp-diet`**, wenn Sie `@sentry/mcp-server` lokal über `stdio` mit Python `>=3.11` betreiben und null externe Abhängigkeiten, fixe `387`-Token-Faltung (`-99,6 %`) sowie Offline-`token-autopsy`-Abrechnungsdiagnostik wünschen. Wählen Sie **`mcp-compressor`** oder **`mcpproxy-go`**, wenn Sie sich mit Sentrys gehostetem Remote-HTTP/OAuth-MCP-Endpunkt (`mcp.sentry.dev`) verbinden, da `hardfence` heute nur `stdio` unterstützt.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [GitHub MCP (`48.589` Tokens)](../tools/github.md) · [Cloudflare MCP (`55.112` Tokens)](../tools/cloudflare.md) · [Linear MCP (`77.477` Tokens)](../tools/linear.md)
