**Sprachen:** [English](../../en/tools/gitlab.md) | [简体中文](../../zh-CN/tools/gitlab.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# GitLab MCP Token-Verbrauchs-Benchmark: 14.601 Tokens über 40 Kern-Tools (und warum dynamische Toolsets auf 288 anwachsen)

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` erforderlich, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

GitLab-Workflows umfassen Merge-Request-Code-Reviews, Inline-Diff-Threads, CI/CD-Pipeline-Debugging, Issue-Triage, Releases und interne Wikis. Oberflächlich betrachtet wirkt der beliebte MCP-Server [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) deutlich disziplinierter als ausufernde 150-Tool-Integrationen: In seiner Standardkonfiguration exponiert er **`40` Kern-Tools mit insgesamt `14.601` Tokens pro Runde** — knapp unter Cursors 40-Tool-Obergrenze.

Eine lokale Live-Messung von `@zereight/mcp-gitlab` legt jedoch zwei entscheidende Feinheiten hinter dieser Basislinie offen. Erstens sind **`14.601` Tokens/Runde (`365` Tokens/Tool)** immer noch schwergewichtig — zu `78,6 %` getrieben durch tiefe `inputSchema`-Objekte wie `create_merge_request_thread` (`1.713` Tokens) — sodass eine Schema-Minimierung nur `24,2 %` (`11.068` Tokens) einspart. Zweitens wird `@zereight/mcp-gitlab` über Umgebungs-Flags (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`) gesteuert, die seine Oberfläche **von `40` Tools bis auf `288` Tools** aufblähen und den Turn-1-Kontext vervielfachen, sofern man ihn nicht hinter einem Discovery-Proxy faltet.

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Lokale Workstation-Messung`** (`local_measured`)
- **Evidenz-Referenz:** Lokale `stdio`-Messung (`mcp_probe.probe_server`): `GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` auf kompaktem UTF-8-JSON (identisch für alle 50 Tools in dieser Matrix)
- **Hinweis zur Toolset-Expansion:** Die Messung von `40` Tools / `14.601` Tokens bildet das Standard-Kernprofil von `@zereight/mcp-gitlab` ab. Das Aktivieren optionaler Toolsets (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all` usw.) erweitert den Katalog **auf bis zu `288` Tools** über 23 Kategorien hinweg. Bemerkenswerterweise warnt die servereigene `discover_tools`-Beschreibung ausdrücklich davor, `GITLAB_TOOLSETS=all` zu setzen (`"(loads ~all schemas)"`).

| Kennzahl | Messwert | Technische Auswirkung |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **40** (Standard) | Sitzt exakt auf Cursors `40`-Tool-Grenze; wächst mit allen Toolsets auf bis zu **288** |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **14.601** Tokens/Runde | `48.794` Bytes kompaktes JSON werden vorab in Runde 1 gesendet |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **365** Tokens/Tool | Höhere Dichte pro Tool als `github` (`308` Tokens/Tool) |
| **Minimiertes Gewicht (`minified_tokens`)** | **11.068** Tokens/Runde | Nur **-24,2 %** via `minify_tool_schema()`, da `78,6 %` auf `inputSchema` entfallen |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-97,3 %** | `14.601 -> 387` Tokens/Runde (und noch höhere Einsparung bei aktivierten optionalen Toolsets) |
| **Diagnose-Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Tiefe-6-Diff-Positionierungsobjekte + Expansionspotenzial auf 288 Tools |

Verglichen mit unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 Tools, 99.331 Tokens pro Runde → 387 gefaltet, `-99,6 %`**) liegt das Standard-40-Tool-Profil von GitLab (`14.601` Tokens) unter `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde) und bei rund `30 %` von `github` (`158` Tools = `48.589` Tokens pro Runde) — solange keine CI/CD-Pipelines, Wikis oder Releases zugeschaltet werden.

---

## Warum GitLab MCP 14.601+ Tokens/Runde verbrennt: Architektur & Zweischicht-Kosten

### Schicht 1: `inputSchema`-Tiefe (`78,6 %`) & Grenzen des eingebauten `discover_tools`

Die Auswertung des gemessenen `tools/list`-Snapshots von `@zereight/mcp-gitlab` zeigt eine klare Verteilung über die `40` Standard-Tools:

- **`inputSchema`: `11.480` Tokens (`78,6 %`)** — tief verschachtelte Diff-Positionierungs- und Multi-Filter-Abfrageobjekte.
- **`description`: `1.731` Tokens (`11,9 %`)** — knappe Anleitung pro Tool (`~43` Tokens/Tool).
- **`annotations`: `472` Tokens (`3,2 %`)** und **`name`: `209` Tokens (`1,4 %`)**, bei null `outputSchema`.

Interessanterweise liefert `@zereight/mcp-gitlab` zwei eingebaute Meta-Tools mit — `discover_tools` und `help` — die **23 interne Kategorien** abdecken (`core`, `merge_requests`, `issues`, `repositories`, `branches`, `projects`, `labels`, `ci`, `groups`, `pipelines`, `milestones`, `wiki`, `releases`, `tags`, `snippets`, `users`, `workitems`, `webhooks`, `search`, `variables`, `dependency_proxy`, `vulnerabilities`, `orbit`). Zudem betten **alle `40/40` Tools einen `jmespath`-Parameter** ein, mit dem das Modell eine serverseitige JSON-Projektion auf Antworten anfordern kann.

Warum kostet der Server ab Werk trotzdem `14.601` Tokens pro Runde? Weil die `40` Kern-Tools weiterhin direkt in `tools/list` registriert sind und `discover_tools` ein Laufzeit-Helfer auf Session-Ebene ist — kein Proxy, der die 40 Kerndefinitionen auf einen 387-Token-Mikrokernel zusammenfaltet. Sobald Sie `USE_PIPELINE` oder `GITLAB_TOOLSETS=all` (`288` Tools) einschalten, schießen Token-Verbrauch sowie Cursor-/OpenAI-Tool-Limit-Fehler steil nach oben — und in Cursor sprengt selbst ein einzelner weiterer Server neben GitLabs `40` Standard-Tools (etwa `filesystem` mit `16` Tools = `5.769` Tokens oder `chrome-devtools` mit `33` Tools = `9.165` Tokens) sofort das `40`-Tool-Limit.

#### Die 5 schwersten Tools in `@zereight/mcp-gitlab` (Standardprofil mit 40 Tools)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Struktureller Bloat-Treiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1.713** | **803** | Tiefe-6-verschachteltes `position`-Struct (`base_sha`, `start_sha`, `head_sha`, `position_type`, `new_path`, `old_path`, `new_line`, `old_line` sowie mehrzeilige `line_range`-Start/End-Koordinaten) |
| 2 | `list_issues` | **903** | **743** | 10-Werte-`order_by`-Enum, `issue_type` (`issue`, `incident`, `test_case`, `task`), `scope`, `state`, `sort`, plus 15+ Filterparameter und `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | Ausführliche MR-Abfragefilter (`reviewer_id`, `approved_by_usernames`, `my_reaction_emoji`, `wip` usw.) und `jmespath` |
| 4 | `list_projects` | **518** | **472** | Sichtbarkeits-, Mitgliedschafts-, Statistik- und Suchprädikat-Optionen |
| 5 | `update_issue` | **499** | **412** | Multi-Feld-Payload zur Issue-Änderung (`state_event`, `labels`, `assignee_ids`, `milestone_id`, `due_date`) |

Wie bei anderen Dev-Loop-Servern hilft 5-Minuten-Prompt-Caching zwar bei schnellen Hin-und-her-Edits, bricht aber immer dann weg, wenn ein Entwickler auf eine GitLab-CI-Pipeline wartet, Branches wechselt, parallele Review-Subagenten startet oder eine Kompaktierung auslöst — was jedes Mal volle `14.601`-Token- (oder `288`-Tool-)Präfix-Writes erzwingt.

### Schicht 2: `tools/call`-Payload-Bloat, `jmespath`, `16KB`-Leitplanken & `Terse`

In **Schicht 2** können GitLabs Endpunkte `list_merge_requests`, `get_merge_request_diffs`, `list_issues` und Pipeline-Job-Traces riesige JSON-Arrays voller Autoren-Metadaten, Benutzer-Avatare, Diff-Hunks und CI-Logs zurückliefern. `@zereight/mcp-gitlab` integriert `jmespath` in `40/40` Tools genau zu diesem Zweck — vorausgesetzt, das Modell denkt daran, einen knappen JMESPath-Ausdruck zu übergeben (z. B. `[].{iid:iid,title:title,state:state}`). Lässt das Modell `jmespath` weg, blähen ungefilterte Payloads den Gesprächsverlauf in jeder weiteren Runde auf.

Hier greifen **Schicht-2-Werkzeuge unterschiedlich**:
- **`hardfence mcp-diet`** setzt bei jedem `mcp_invoke`-Ergebnis eine harte **`16KB` (`16.384 B`) Kürzungsgrenze** mit Paginierungs- und Filterhinweisen und verhindert so, dass ein ungefilterter `get_merge_request_diffs`-Aufruf `150KB` in den Kontext kippt.
- **`Terse`** komprimiert strukturierte JSON-Arrays (`list_issues`, `list_merge_requests`) verlustfrei um `40 %–80 %+`, ohne Endeinträge abzuschneiden — ideal, falls das Modell `jmespath` auslässt und vollständige Issue-Listen benötigt werden.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion für GitLab MCP

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Gebunden an Anthropic API & Claude Code (kein Cursor, Codex CLI oder Antigravity); keine Schicht-2-Payload-Kompression |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade; mehrstufige Kompression + `--shrinkfit` (>20.000 chars) | **70 %–97 %** Vorab-Reduktion | Native Rust/PyO3/napi-rs-Abhängigkeiten; keine Offline-Sitzungskosten-Autopsie oder Nicht-MCP-Lese-Forensik |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA-Quarantäne & SARIF | Hohe BM25-Reduktion (umgeht 40/128-Limits) | Permanenter Daemon + Quarantäne-Freigabe erzeugen Betriebsaufwand; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces mit Pro-Tool-Schaltern & einheitlichen HTTP/SSE-Endpunkten | Abhängig von manueller Workspace-Aufteilung | Erfordert Docker/Node.js + DB; keine automatische BM25-Faltung pro Runde im aktiven Workspace; Wartungsverzögerungen vermerkt |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`, Round-Trip-verifiziert) + Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **Faltet Schicht-1-Schemas nicht** (`14.601` Kern-Tokens — bzw. 288 Tools — bleiben vorab geladen, sofern nicht mit Schicht-1-Falter gestapelt) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) per `<0,2ms` BM25 + `minify_tool_schema()` + `16KB`-Limit + `token-autopsy` | **97,3 %** auf GitLab-Standard (`14.601 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (kann keine Remote-/Self-Hosted-HTTP/OAuth-GitLab-MCP-Server proxien); erfordert **Python >=3.11**; harte **`16KB`-Kürzung** statt verlustfreier JSON-Kodierung |

### Realitätscheck zu Transport & Deployment (`stdio` vs. Remote-Self-Hosted-GitLab-MCP)

Viele Enterprise-GitLab-Instanzen laufen in privaten VPCs hinter Remote-Streamable-HTTP- oder OAuth-geschützten MCP-Endpunkten statt als lokale `npx -y @zereight/mcp-gitlab`-Subprozesse. Da `hardfence mcp-diet` **heute nur `stdio` unterstützt**, kann es kein Remote-HTTP/OAuth-GitLab-MCP-Gateway direkt einwickeln — in dieser Architektur sollten Sie **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** oder **Anthropic `defer_loading`** (falls nur Claude genutzt wird) einsetzen. Für lokale `stdio`-Setups von `@zereight/mcp-gitlab`, bei denen Pipeline-, Wiki- und Schwachstellen-Tools erreichbar bleiben sollen, ohne `14.601+` Tokens pro Runde zu zahlen, faltet `mcp-diet` selbst erweiterte Toolsets ohne externe Abhängigkeiten auf `387` Tokens pro Runde herunter.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsmatrix

Prüfen Sie vor einem Umbau Ihrer Konfigurationen das reale lokale Gewicht Ihres GitLab-MCP — insbesondere, wenn Sie `USE_PIPELINE` oder `USE_GITLAB_WIKI` aktiviert haben:

```bash
# 1. Live-tools/list-Gewicht über Ihre konfigurierten stdio-MCPs messen (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. 7 Tage historischen Sitzungsverbrauch prüfen (Schema-Steuer vs. MR-Diff-/Log-Replay)
uvx hardfence autopsy --days 7
```

**Praktische GitLab-Entscheidungsmatrix:**
1. **Standard-40-Tool-Profil + nur Claude Code:** Aktivieren Sie Anthropics **`defer_loading: true`** oder lassen Sie `@zereight/mcp-gitlab`s eingebautes `discover_tools` aktiv, während Sie den Agenten anweisen, bei `list_issues` und `list_merge_requests` `jmespath`-Filter zu übergeben.
2. **Multi-Client-`stdio` lokal (Cursor `40`-Limit + weitere MCP-Server, oder Modus `USE_PIPELINE` / `288` Tools):** Wickeln Sie `@zereight/mcp-gitlab` mit **`hardfence mcp-diet`** (`14.601 -> 387` Tokens/Runde, `-97,3 %`) oder **`mcpproxy-go`** ein.
3. **Self-Hosted Remote-HTTP-/-OAuth-GitLab-MCP:** Verwenden Sie **Atlassian Labs `mcp-compressor`** oder **`mcpproxy-go`**.
4. **Große ungefilterte MR-/Issue-Listen, bei denen Kürzung stört:** Stapeln Sie **`Terse`** zusammen mit `jmespath`-Projektionen unter Ihren Schicht-1-Falter.

---

## Häufig gestellte Fragen (FAQ)

### 1. Wie viele Tokens kostet `@zereight/mcp-gitlab` im Standard (`40` Tools = `14.601` Tokens) gegenüber aktiviertem `USE_PIPELINE`, `USE_GITLAB_WIKI` oder `GITLAB_TOOLSETS=all` (`288` Tools)?
In unserer lokalen `stdio`-Messung exponiert das Standard-Kernprofil **`40` Tools = `14.601` Roh-Tokens pro Runde** (`365` Tokens/Tool; `11.068` minimiert). Allerdings nutzt `@zereight/mcp-gitlab` Umgebungs-Flags (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all` usw.) über 23 Kategorien hinweg, die den Katalog **auf bis zu `288` Tools** ausweiten. Sogar die servereigene Beschreibung von `discover_tools` warnt vor `GITLAB_TOOLSETS=all`, weil dadurch nahezu alle Schemas vorab geladen werden und der Turn-1-Overhead weit über die Client-Tool-Limits hinausschießt.

### 2. `@zereight/mcp-gitlab` bringt bereits `discover_tools` und `jmespath` mit — warum sollte man dennoch `mcp-diet` (`387` Tokens), `mcp-compressor` oder `defer_loading` davorschalten?
Weil das eingebaute `discover_tools` von `@zereight/mcp-gitlab` ein dynamischer Aktivator auf Session-Ebene ist und kein `tools/list`-Mikrokernel: Alle `40` Standard-Kern-Tools — einschließlich `create_merge_request_thread` (`1.713` Roh-Tokens) und `list_issues` (`903` Roh-Tokens) — verbrauchen ab Werk weiterhin **`14.601` Tokens in jeder einzelnen Runde** und lassen unter Cursors `40`-Tool-Limit keinerlei Spielraum für einen zweiten MCP-Server. Das Einwickeln in `mcp-diet` faltet den `tools/list`-Fußabdruck auf `387` Tokens pro Runde (`-97,3 %`), während `jmespath` innerhalb von `mcp_invoke` voll verfügbar bleibt.

### 3. Wie beeinflusst ein `stdio`- gegenüber einem Remote/OAuth-GitLab-MCP-Deployment die Tool-Wahl (`hardfence` vs. `mcp-compressor` / `mcpproxy-go`)?
`hardfence` (`mcp-diet`) unterstützt ausschließlich `stdio` und benötigt Python `>=3.11` — ideal für lokale `npx -y @zereight/mcp-gitlab`-Pipelines, bei denen null externe Abhängigkeiten und Offline-`token-autopsy`-Audits zählen. Wenn Ihre Organisation sich über Remote-Streamable-HTTP, SSE oder OAuth mit einem gehosteten GitLab-MCP-Gateway verbindet, kann `hardfence` dieses nicht proxien — wählen Sie stattdessen **Atlassian Labs `mcp-compressor`** oder **`mcpproxy-go`**.

### 4. Wie greifen `jmespath`-Projektion, `Terse` und die `16KB`-Kürzungsgrenze von `hardfence` bei `list_merge_requests` und `get_merge_request_diffs` ineinander?
`jmespath` (eingebettet in allen `40/40` GitLab-Tools) lässt das Modell GitLab MCP anweisen, vor der Serialisierung nur ausgewählte Felder zurückzugeben. Wenn das Modell `jmespath` weglässt oder einen riesigen Diff anfordert, greift **`hardfence mcp-diet`** mit einer harten **`16KB` (`16.384 B`) Kürzungsgrenze** plus Paginierungs-/Filterhinweisen, sodass ein massiver MR-Diff nicht das Transkript sprengt. Wer vollständige Multi-Record-JSON-Arrays ohne Kürzung kompakt halten möchte, komprimiert mit **`Terse`** wiederholte JSON-Schlüssel verlustfrei um `40 %–80 %+` sauber unterhalb eines Schicht-1-Falters.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [GitHub MCP (`48.589` Tokens)](../tools/github.md) · [Jira MCP (`22.490` Tokens)](../tools/jira.md) · [Kubernetes MCP (`7.094` Tokens)](../tools/kubernetes.md)
