**Sprachen:** [English](../../en/tools/jira.md) | [简体中文](../../zh-CN/tools/jira.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Jira MCP Token-Verbrauchs-Benchmark: 63 Tools, 22.490 Tokens pro Runde und FastMCP-Metadaten-Bloat

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Jira steht im Zentrum von Enterprise-Sprint-Planung, Incident-Tracking und Release-Compliance — was `sooperset/mcp-atlassian` zu einem der meistinstallierten MCP-Server in Entwicklungsworkflows macht. Eine Messung von `mcp-atlassian` mit reinen Jira-Zugangsdaten legt jedoch eine stille Turn-1-Steuer offen: **63 Tools verbrauchen in jeder Runde 22.490 Eingabe-Tokens**, noch bevor eine einzige JQL-Abfrage läuft. Das bricht sofort Cursors `40`-Tool-Limit, und wenn Sie demselben Server zusätzlich Confluence-Zugangsdaten geben, bindet er `35` weitere `confluence_*`-Tools ein (`13.784` zusätzliche Tokens, was die einzelne Binary über `36.200` Tokens pro Runde drückt).

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Lokale Workstation-Messung`** (`local_measured`)
- **Evidenz-Referenz:** Lokale `stdio`-Messung (`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Hinweis zu Server-Varianten:** Gemessen wurde `sooperset/mcp-atlassian` mit **reinen Jira**-Zugangsdaten (`63` `jira_*`-Tools). Das Aktivieren von Confluence-Zugangsdaten im selben `mcp-atlassian`-Prozess fügt `35` `confluence_*`-Tools (`13.784` Roh-Tokens) hinzu. Atlassians offizieller Remote-Rovo-MCP-Server läuft hingegen über Remote-Streamable-HTTP mit OAuth statt lokalem `stdio`.

| Kennzahl | Messwert | Anmerkungen |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **63** | Überschreitet Cursors 40-Tool-Limit (`1,58x`), bleibt aber unter OpenAI/VS Codes 128-Limit |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **22.490** Tokens/Runde | `112.762` rohe UTF-8-JSON-Bytes in Runde 1 |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **357** Tokens/Tool | Aufgebläht durch FastMCP-Wrapper-Metadaten und mehrseitige Docstrings |
| **Minimiertes Gewicht (`minified_tokens`)** | **11.249** Tokens/Runde | `-50,0 %` via `minify_tool_schema()`, belässt aber weiterhin `63` Tools exponiert |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-98,3 %** | `22.490 -> 387` Tokens pro Runde |
| **Diagnose-Tags (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | `>4.500` Tokens FastMCP-Metadaten + `3.004` Tokens Beschreibungen |

Im Vergleich zu unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 Tools, 99.331 Tokens pro Runde -> 387 gefaltet, -99,6 %**) übertrifft Jira-only `mcp-atlassian` bereits einen kompletten lokalen `comfy-mcp`-Node-Server (`39` Tools ≈ `19.341` Tokens pro Runde), noch bevor Confluence-Tools zugeschaltet sind.

---

## Warum Jira MCP 22.490 Tokens/Runde verbrennt: Zweischicht-Kostenaufschlüsselung

### Schicht 1: FastMCP-Boilerplate, RST-Docstrings & 16 Toolset-Gruppen

Anders als `linear` — dessen Bloat überwiegend aus `outputSchema` stammt — verteilt `sooperset/mcp-atlassian` sein `22.490`-Token-Schema-Gewicht auf drei verschiedene Mechanismen:

1. **FastMCP-Framework-Metadaten (`>4.500` Tokens über `63` Tools):** Da `mcp-atlassian` auf FastMCP basiert, liefert fast jedes Tool wiederkehrende Framework-Blöcke mit:
   - `outputSchema` mit `x-fastmcp-wrap-result: true` bei **`61/63` Tools (`2.196` Tokens)**
   - `_meta.fastmcp.tags` bei **`63/63` Tools (`1.295` Tokens)**
   - `annotations` (`readOnlyHint`, `destructiveHint` usw.) bei **`63/63` Tools (`1.006` Tokens)**
   - `title`-Strings bei **`63/63` Tools**
2. **Ausführliche Docstrings & Inline-Syntax-Handbücher (`3.004` Beschreibungstokens):** Tool-Docstrings fungieren als Miniatur-Jira-Benutzerhandbücher. `jira_update_proforma_form_answers` bettet einen `1.854` chars langen reStructuredText/Markdown-Docstring samt Python-Beispiel-Payload und einem `⚠️ KNOWN LIMITATION - DATETIME fields`-Block ein — Kostenpunkt `829` Roh-Tokens (`167` minimiert, ein Rückgang um `80 %` allein durch Textkürzung). `jira_update_issue` (`4.286` Bytes) packt Inline-Wiki-Markup-Beispiele (`{expand:Title}...{expand}`), `customfield_10014` und `attachments_base64`-Anweisungen über `12` Parameter hinweg hinein.
3. **16 administrative `toolset:jira_*`-Oberflächen:** Der Katalog spannt sich über `jira_issues` (`10` Tools), `jira_projects` (`10`), `jira_agile` (`8`), `jira_service_desk` (`6`), `jira_links` (`5`), `jira_forms` (`3`), `jira_watchers` (`3`), `jira_versions`, `jira_changelogs` und `jira_dev_info`. Selbst wenn ein Agent nur Sprint-Tickets liest und verschiebt, lädt jede Runde ProForma-Formular-Schreiber und Jira-Service-Desk-Queue-Schemas.

#### Die 5 schwersten Tools in `sooperset/mcp-atlassian` (nur Jira)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Kostentreiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1.210** | **497** | `4.286`-Byte-Schema mit `12` Parametern (`fields`, `additional_fields`, `attachments`, Wiki-`{expand}`-Prosa) + FastMCP-Wrapper |
| 2 | `jira_get_issue` | **1.030** | **482** | `501`-chars-Docstring + `10` Parameter (`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | `1.854`-chars-RST/Markdown-Docstring mit Inline-Python-Snippet und Datetime-Hinweis (`-79,9 %` minimiert) |
| 4 | `jira_search` | **674** | **354** | JQL-Syntaxbeispiele, `fields`/`expand`/`projects_filter`-Optionen und FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | Multi-Feld-Schema zur Ticket-Erstellung, Hinweise zu Custom Fields und FastMCP-Metadaten |

Wartelastige Workflows (Build ausführen, CI-Status prüfen oder >5 Minuten auf ein PR-Review warten) lassen Anthropic-/OpenAI-Prompt-Cache-TTLs ablaufen und verwandeln `22.490` Tokens in wiederholte Cache-Write-Gebühren — während Cursor-Nutzer sofort gegen die `40`-Tool-Wand laufen.

### Schicht 2: `tools/call`-JQL-, ADF- & `*all`-Payload-Bloat

Schicht 2 schlägt zu, sobald der Agent `jira_search` oder `jira_get_issue` aufruft. Die Übergabe von `fields="*all"` (oder das Weglassen von `fields`-Filtern) liefert ausufernde Jira-JSON-Dokumente voller Atlassian-Document-Format-(ADF-)Bäume, gerendertem HTML, kompletter Benutzer-Avatar-/Zeitzonen-Objekte, Workflow-Transitions-Arrays, SLA-Timer und Dutzender `customfield_*`-Schlüssel. Der Aufruf von `jira_batch_get_changelogs` oder ungefilterter JQL-Suchseiten injiziert `10.000–50.000+` Tokens an sich wiederholendem JSON, die in jeder Folgerunde erneut abgespielt werden.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion

Bemerkenswert ist hier eine gewisse Ökosystem-Ironie: **Atlassian Labs** selbst hat `mcp-compressor` eigens gebaut, um gewaltige Atlassian-Toolsets wie Jira und Confluence zu bändigen. So schneiden alle sechs realen Lösungen im Vergleich ab:

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Serverseitig Anthropic API / Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Anbietergebunden an Anthropic API & Claude Code (kein Cursor, Codex CLI, Antigravity); keine Schicht-2-Antwortkompression |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade; abstimmbare Kompression + optional `--shrinkfit` (>20.000 chars) | **70 %–97 %** Vorab-Reduktion | Native Rust/PyO3/napi-rs-Abhängigkeiten; keine Offline-Nicht-MCP-Sitzungskosten-Autopsie oder Prompt-Cache-Kollaps-Forensik |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + Tool Poisoning Attack (TPA)-Quarantäne & SARIF | Hohe Vorab-BM25-Reduktion (umgeht Cursors 40-Tool-Limit) | Daemon-Lifecycle + Quarantäne-Freigaben erhöhen Einrichtungsgewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isoliert Server in Namespaces/Workspaces mit Pro-Tool-Schaltern & Metadaten-Overrides | Abhängig von manueller Aufteilung/Schaltern | Erfordert Docker/Node.js + DB; keine BM25-Faltung pro Runde im aktiven Workspace; Upstream-README nennt Wartungsverzögerungen |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`, Round-Trip-verifiziert) + Cross-Call-Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **Faltet Schicht-1-Schemas nicht** (alle `63` Jira-Tools / `22.490` Tokens bleiben vorab geladen, sofern kein Schicht-1-Falter davor sitzt) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) per `<0,2ms` Okapi BM25 + `minify_tool_schema()` + `16KB`-Limit + `token-autopsy` | **98,3 %** auf Jira (`22.490 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (kann Atlassians Remote-Rovo-HTTP/OAuth-Endpunkt nicht proxien); erfordert **Python >=3.11**; harte **`16KB`-Kürzung** statt verlustfreier Terse-Serialisierung |

### Ehrlicher Transport-Hinweis: Lokales `mcp-atlassian` vs. Remote Atlassian Rovo MCP

- Wenn Sie **`sooperset/mcp-atlassian` lokal über `stdio`** (`uvx mcp-atlassian`) betreiben, faltet **`hardfence mcp-diet`** alle `63` Tools (oder `98` Tools mit aktiviertem Confluence) ohne externe Abhängigkeiten auf `387` Tokens/Runde (`-98,3 %` bei Jira-only) und kappt ausufernde JQL-Dumps bei `16KB`.
- Wenn Ihre Organisation auf **Atlassians offizielles Remote-Rovo-MCP (`Streamable HTTP` + `OAuth`)** setzt, **kann `hardfence` heute nicht davor sitzen**, da `mcp-diet` strikt `stdio`-only ist. In diesem Setup ist **Atlassian Labs `mcp-compressor`** (natives HTTP/OAuth + `--shrinkfit`) oder **`mcpproxy-go`** das richtige Werkzeug.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsleitfaden

Führen Sie ein lokales Audit ohne Netzwerkaufrufe aus, um Ihren exakten `mcp-atlassian`-Fußabdruck zu messen (insbesondere wenn auch Confluence- oder Bitbucket-Zugangsdaten geladen sind):

```bash
# 1. Aktive lokale stdio-MCP-Schemas offline messen
uvx hardfence mcp-audit

# 2. 7-Tage-Sitzungslogs auf Schema-Cache-Misses vs. riesige JQL-Antworten prüfen
uvx hardfence autopsy --days 7
```

**Praktische Jira-Abhilfecheckliste:**
1. **Schicht 1 eingrenzen:** Setzen Sie `--enabled-tools` / `ENABLED_TOOLS` bei `mcp-atlassian`, falls Sie Service Desk oder ProForma-Formulare nie nutzen, oder wickeln Sie den gesamten Server in **`hardfence mcp-diet`**, **`mcp-compressor`** oder **`mcpproxy-go`** ein, sodass Cursor `2–5` Tools statt `63` sieht.
2. **Schicht 2 in Prompts und Tool-Aufrufen eingrenzen:** Weisen Sie den Agenten an, explizite `fields` (z. B. `summary,status,assignee,priority`) statt `*all` bei `jira_search` und `jira_get_issue` zu übergeben, und stapeln Sie **Terse**, wenn Sie große Sprint-Boards verlustfrei ziehen.
3. **Remote-Rovo-HTTP/OAuth:** Nutzen Sie **`Atlassian Labs mcp-compressor`** (`--shrinkfit` aktiviert) oder **`defer_loading: true`** (nur Claude).

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `sooperset/mcp-atlassian` 22.490 Tokens, wenn Jira doch nur wenige Issue-Operationen benötigt?
Unsere lokale Messung erfasste `63` `jira_*`-Tools über `16` `toolset:jira_*`-Gruppen hinweg (Agile-Sprints, Service-Desk-Queues, ProForma-Formulare, Watcher, Versionen und Changelogs). Über `4.500` Tokens stammen allein aus FastMCP-Wrapper-Metadaten (`outputSchema` mit `x-fastmcp-wrap-result`, `_meta.fastmcp.tags`, `annotations` und `title` bei fast jedem Tool), neben `3.004` Tokens mehrseitiger Docstrings wie dem `1.854` chars langen RST-Leitfaden von `jira_update_proforma_form_answers`.

### 2. Wie viel größer wird `mcp-atlassian`, wenn zusätzlich Confluence aktiviert ist?
Die Zahl von `22.490` Tokens (`63` Tools) spiegelt reine Jira-Zugangsdaten wider. Das Hinzufügen von Confluence-Zugangsdaten zum selben `mcp-atlassian`-Prozess exponiert `35` zusätzliche `confluence_*`-Tools (`13.784` Roh-Tokens) und treibt den kombinierten Server vor der Faltung über `98` Tools und `36.200+` Tokens pro Runde.

### 3. Funktioniert `hardfence` mit Atlassians offiziellem Remote-Rovo-MCP-Server?
Nein. Der `mcp-diet`-Proxy von `hardfence` ist `stdio`-only und erfordert Python `>=3.11`, funktioniert also mit lokalem `uvx mcp-atlassian` (`stdio`), nicht aber mit Remote-Streamable-HTTP-+OAuth-Endpunkten. Für Remote-Rovo-MCP verwenden Sie Atlassian Labs `mcp-compressor` oder `mcpproxy-go`, die beide nativ Streamable HTTP und OAuth unterstützen.

### 4. Warum kostet allein `jira_update_issue` 1.210 Tokens?
`jira_update_issue` (`4.286` Bytes roh) kombiniert `12` Parameter (`issue_key`, `fields`, `additional_fields`, `attachments` usw.), eingebettete Jira-Markup- und JSON-String-Syntaxanweisungen (`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`) sowie FastMCP-`outputSchema`/`_meta`/`annotations`-Metadaten. Minimierung kürzt es um `58,9 %` (`1.210 -> 497`), während Lazy-Proxy-Faltung es vollständig aus dem Turn-1-Kontext entfernt, bis tatsächlich ein Update benötigt wird.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [Linear MCP (`77.477` Tokens)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
