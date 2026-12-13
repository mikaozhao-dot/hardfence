**Sprachen:** [English](../../en/tools/github.md) | [简体中文](../../zh-CN/tools/github.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# GitHub MCP-Benchmark: geschätzte Tool-Schema-Größe, Optimierung und überprüfbare Quellen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

GitHub ist in der Regel der allererste Model-Context-Protocol-(MCP-)Server, den ein Entwicklungsteam in Claude Code, Cursor, Codex CLI oder Antigravity einbindet. Einem Coding-Agenten direkten Zugriff auf Pull Requests, Code-Reviews, Actions-Workflow-Logs, Issues, Repository-Rulesets und Dependabot-Warnungen zu geben, verwandelt ständiges Fensterwechseln in eine einzige konversationelle Schleife.

Die offiziellen GitHub-MCP-Snapshots enthalten 158 eindeutige Tools. Der kompakte tools/list-Katalog umfasst geschätzt 48.589 Schema-Tokens, nach Minimierung 35.342 (27,3 % weniger). Rund 80,2 % entfallen auf inputSchema. Dies sind keine gemessenen Kosten pro Runde. [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Öffentliche Repository-Schema-Extraktion`** (`public_repo_extracted`)
- **Evidenz-Referenz:** `https://github.com/github/github-mcp-server` (Commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, ohne 7 `*_output.snap`)
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` auf kompaktem UTF-8-JSON (identisch für alle 50 Tools in dieser Matrix)
- **Snapshot- & Flag-Hinweis:** Die `158` eindeutigen Tools wurden aus `159` Tool-Snapshot-Dateien in `pkg/github/__toolsnaps__/*.snap` extrahiert (ohne 7 `*_output.snap`-Output-Schema-Testsnapshots). Ein Tool, `get_job_logs`, besitzt zwei sich gegenseitig ausschließende Feature-Flag-Varianten (`get_job_logs.snap` vs. `get_job_logs_actions.snap`). Die tatsächliche Tool-Anzahl zur Laufzeit variiert, wenn Server über `--toolsets` eingeschränkt werden.

| Kennzahl | Messwert | Technische Auswirkung |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **158** | Überschreitet das `40`-Tool-Limit von Cursor (`3,95x`) und das `128`-Funktionslimit von OpenAI/VS Code (`1,23x`) |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **48.589** Tokens/Runde | `162.821` Bytes kompaktes JSON werden in Runde 1 in den Systemkontext injiziert |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **308** Tokens/Tool | Moderater Durchschnitt pro Tool, verdeckt durch enorme Katalogbreite |
| **Minimiertes Gewicht (`minified_tokens`)** | **35.342** Tokens/Runde | Nur **-27,3 %** durch `minify_tool_schema()`; `inputSchema` bleibt massiv |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-99,2 %** | `48.589 -> 387` Tokens pro Runde |
| **Diagnose-Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80,2 %` (`38.972` Tokens) liegen in `inputSchema`-Parametern |

Im Workstation-Kontext summiert sich unsere 5-Server-Referenz (`davinci-resolve` `37` Tools / `39.780` Tokens, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471`) auf **193 Tools = 99.331 Tokens pro Runde** (`387` Tokens pro Runde gefaltet, `-99,6 %`). GitHub MCP allein verbraucht fast die Hälfte (`48,9 %`) dieses gesamten Fünf-Server-Budgets — und das `2,5-Fache` eines eigenständigen `comfy-mcp`-Servers (`39` Tools ≈ `19.341` Tokens pro Runde).

---

## Warum GitHub MCP 48.589 Tokens/Runde verbrennt: Anatomie & Zweischicht-Kosten

### Schicht 1: `tools/list`-Parameterdichte (`80,2 %` `inputSchema`) & Client-Limits

Anders als `sentry` (wo `outputSchema` 51,1 % der Nutzlast ausmacht) oder `filesystem` (wo Prosabeschreibungen und Metadaten dominieren) trägt `github/github-mcp-server` in seinen Tool-Snapshots **null `outputSchema`-Tokens und null `annotations`-Tokens**. Eine Aufschlüsselung der `48.589` Roh-Tokens nach Top-Level-JSON-Schlüsseln zeigt, warum reines Schema-Stripping hier zu kurz greift:

- **`inputSchema`: `38.972` Tokens (`80,2 %`)** über `158` Tools — tief verschachtelte Filter, polymorphe `method`-Dispatcher und erschöpfende GitHub-REST/GraphQL-Enums.
- **`description`: `6.542` Tokens (`13,5 %`)** — prägnante Kurzzusammenfassungen (`~41` Tokens pro Tool im Schnitt).
- **`name`: `951` Tokens (`2,0 %`)** — die übrigen `2.124` Tokens stammen aus strukturellem JSON-Wrapper-Overhead über 158 Einträge.

Weil `80,2 %` der Bytes in `inputSchema`-Eigenschaftsbäumen stecken, senkt das Entfernen von Beschreibungen und Metadaten `48.589` Tokens lediglich auf `35.342` (`-27,3 %`). Damit bleiben weiterhin **158 Tools** und **über 35.000 Tokens** pro Runde aktiv — was sofort **Cursors 40-Tool-Obergrenze** sowie **OpenAIs / VS Codes 128-Funktionslimit** bricht und Clients zwingt, den Server abzulehnen oder Tools am Ende des Katalogs stillschweigend abzuschneiden.

Der Katalog deckt mindestens ein Dutzend Funktionsbereiche ab: GitHub Actions (`actions_*`, `get_job_logs`), Issues, Sub-Issues & Issue-Artefakte/-Abhängigkeiten, Pull Requests & Review-Threads, Projects v2, Repository-Rulesets, Custom Properties, Code-/Secret-/Dependabot-Security-Scanning & Global Advisories, Copilot-Zuweisung/-Review (`assign_copilot_to_issue`, `request_copilot_review`), Automations, Discussions, Gists und Notifications. Dennoch ruft eine typische Coding-Session nur 4–6 PR-, Issue- oder Actions-Tools auf.

#### Die 5+1 schwersten Tools in `github/github-mcp-server`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Struktureller Bloat-Treiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2.125** | **1.259** | `inputSchema` der Tiefe 4 mit polymorphem `method`-Enum aus 10 Werten (`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter` und `field_name` |
| 2 | `custom_properties_write` | **1.176** | **524** | Tiefe-6-verschachteltes `properties`-Schema über `enterprise`, `level`, `org`, `owner`, `properties` und `repo` |
| 3 | `issue_write` | **1.138** | **627** | Tiefe-3-Schema für `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method` und `milestone` |
| 4 | `repository_ruleset_read` | **1.005** | **626** | Multi-Scope-Lookup-Schema (`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | Tiefe-3-Regel-Governance-Schema (`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(bemerkenswert)* | `actions_list` | **782** | **593** | Bettet ein **32-Werte-`event`-Enum** in `workflow_runs_filter` (`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch` usw.) plus ein 4-Werte-`method`-Enum ein |

Prompt Caching beseitigt diese Schicht-1-Steuer nicht. In realen Entwicklungs-Sessions lösen das Wechseln von Git-Branches, Wartezeiten über 5 Minuten auf eine CI-Pipeline oder Testsuite (Ablauf der 5-Minuten-Cache-TTL), das Starten paralleler Subagenten (jeder zahlt einen frischen `48.589`-Token-Präfix-Load) oder Kontext-Kompaktierung wiederholt volle uncached Reads oder Cache-Write-Zuschläge aus — während alle 158 Definitionen kontinuierlich Aufmerksamkeit bei der Tool-Auswahl verwässern.

### Schicht 2: `tools/call`-Antwort-Schneeball bei GitHub-Payloads

Sobald der Agent ein Tool aufruft, verstärkt **Schicht 2 (Antwort-Bloat)** den Verbrauch. Der Aufruf von `pull_request_read` auf einem Multi-Datei-PR-Diff, Abfragen mit `list_issues` oder `search_code` ohne enge Paginierung oder das Ziehen roher CI-Fehler über `get_job_logs` injiziert Dutzende Kilobyte an sich wiederholendem GitHub-REST/GraphQL-JSON (`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`) in das Transkript. Jede darauffolgende Runde wiederholt diese Nutzlast bis zur Kompaktierung. Bemerkenswerterweise hat **Terse** GitHub-API-JSON-Payloads unabhängig getestet und eine **`59,1 %` Token-Reduktion** rein durch Deduplizierung wiederholter Objektschlüssel und Strukturen gemessen — ein Beleg dafür, wie viel strukturelles Rauschen in GitHub-API-Antworten steckt.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion für GitHub MCP

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Anbietergebunden an Anthropic API & Claude Code (hilft nicht bei Cursor-40-Limit oder Codex CLI); keine Schicht-2-Payload-Kompression |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade; mehrstufige Kompression + `--shrinkfit` (>20.000 chars) | **70 %–97 %** Vorab-Reduktion | Erfordert kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-Sitzungskosten-Autopsie oder Nicht-MCP-Lese-Forensik |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA-Quarantäne & SARIF | Hohe BM25-Reduktion (umgeht 40/128-Limits) | Permanenter Daemon + Quarantäne-Freigabe erhöhen Einrichtungsaufwand; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces mit Pro-Tool-Schaltern & einheitlichen Endpunkten | Abhängig von manueller Aufteilung | Erfordert Docker/Node.js + DB; keine automatische BM25-Faltung pro Runde im aktiven Workspace; Wartungsverzögerungen vermerkt |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`, Round-Trip-verifiziert) + Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **Faltet Schicht-1-Schemas nicht** — alle `158` Tools (`48.589` Tokens) laden vorab voll, sofern kein Schicht-1-Falter davor sitzt |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) per `<0,2ms` BM25 + `minify_tool_schema()` + `16KB`-Limit + `token-autopsy` | **99,2 %** auf GitHub (`48.589 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (kann keine Remote-HTTP/OAuth-Endpunkte von GitHub Copilot MCP proxien); erfordert **Python >=3.11**; harte **`16KB` (`16.384 B`) Kürzung** statt verlustfreier Terse-Kodierung |

### Upstream-`--toolsets` vs. Falt-Proxy vs. Stapeln von `Terse`

`github/github-mcp-server` unterstützt ein `--toolsets`-CLI-Flag (z. B. `--toolsets repos,issues,pull_requests`), das ungenutzte Domänen wie `projects`, `custom_properties` oder `security_advisories` beim Start abschneidet. Das hilft bei statischen Workflows — doch selbst ein 3-Toolset-Ausschnitt belässt oft 45–60 Tools im Katalog (sprengt also immer noch Cursors 40-Tool-Limit) und behält schwere Schemas wie `issue_write` (`1.138` Tokens) im Kontext.

Für lokale `stdio`-Setups (`docker run -i ghcr.io/github/github-mcp-server` oder Binary `github-mcp-server stdio`) faltet **`hardfence mcp-diet`** alle `158` Tools auf `387` Tokens pro Runde (`-99,2 %`) und setzt ein `16KB`-Limit gegen ausufernde `get_job_logs`-Dumps. Wenn Sie zusätzlich große Multi-Item-JSON-Listen über `list_issues` oder `pull_request_read` im Bereich `16KB–50KB` abrufen, bei denen das Abschneiden von Endeinträgen schmerzt, **stapeln Sie Terse unter `mcp-diet` (oder `mcp-compressor`)**, um sowohl die `-99,2 %` Schicht-1-Faltung als auch die `59,1 %` Schicht-2-Kompression von Terse auf GitHub-API-Payloads mitzunehmen. Verbinden Sie sich hingegen mit dem **Remote-HTTP/OAuth-MCP-Endpunkt von GitHub** statt lokalem `stdio`, greifen Sie zu **Atlassian Labs `mcp-compressor`** oder **`mcpproxy-go`**, da `hardfence` aktuell keinen HTTP/OAuth-Transport unterstützt.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsmatrix

Messen Sie Ihren aktiven GitHub-MCP-Fußabdruck offline, bevor Sie Konfigurationen umbauen:

```bash
# 1. Nur-lesender Audit konfigurierter lokaler stdio-MCP-Server (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Sitzungsverbrauch der letzten 7 Tage aufschlüsseln (Schicht-1-Schemas vs. Schicht-2-Payloads vs. Cache-Abbrüche)
uvx hardfence autopsy --days 7
```

**Entscheidungsleitfaden für GitHub MCP:**
1. **Nur Claude Code / Anthropic API:** Aktivieren Sie `defer_loading: true` für ~85 % Schicht-1-Entlastung ohne lokale Middleware und grenzen Sie `--toolsets` ein, falls Sie Projects oder Rulesets nie anfassen.
2. **Cursor (`40`-Limit) oder OpenAI/VS Code (`128`-Limit) über lokales `stdio`:** Wickeln Sie `github-mcp-server` in **`hardfence mcp-diet`** (`387` Tokens/Runde, null externe Abhängigkeiten), **`mcpproxy-go`** (wenn zusätzlich TPA-Quarantäne über Drittanbieter-Server gewünscht ist) oder **`mcp-compressor`**.
3. **Remote-HTTP-/OAuth-GitHub-MCP-Endpunkt:** Wählen Sie **`mcp-compressor`** oder **`mcpproxy-go`** (`hardfence` unterstützt nur `stdio`).
4. **Intensive PR-Review- & Issue-Triage-Schleifen:** Stapeln Sie **`Terse`** hinter Ihrem Schicht-1-Proxy, um sich wiederholendes GitHub-REST/GraphQL-Antwort-JSON ohne Kürzung um `59,1 %` zu verkleinern.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `github/github-mcp-server` 48.589 Tokens über 158 Tools hinweg, und warum spart Schema-Minimierung (`35.342` Tokens) nur 27,3 %?
Weil `80,2 %` (`38.972` Tokens) der Schema-Nutzlast von GitHub MCP in `inputSchema`-Parametern stecken statt in Prosabeschreibungen (`13,5 %`) oder `outputSchema` (`0` Tokens). Tools wie `projects_write` (`2.125` roh / `1.259` minimiert), `custom_properties_write` (`1.176` / `524`, Tiefe 6) und `actions_list` (mit einem 32-Werte-`event`-Enum) behalten den Großteil ihres Byte-Gewichts auch nach dem Entfernen von Leerzeichen und Docstrings. Erst das Falten der `tools/list`-Oberfläche über BM25-Lazy-Loading (`mcp-diet` → `387` Tokens, `-99,2 %`) oder `defer_loading` eliminiert die verbleibenden `35.342` Tokens.

### 2. Können `--toolsets`-Flags GitHub MCP auch ohne Proxy schrumpfen, und wann ist `mcp-diet` oder `mcp-compressor` dennoch nötig?
Ja — die Übergabe von `--toolsets repos,issues,pull_requests` entfernt ungenutzte Bereiche wie GitHub Projects v2, Rulesets und Dependabot. Dennoch exponiert `--toolsets` weiterhin Dutzende Schemas vorab in jeder Runde, sprengt in Kombination mit 2–3 anderen MCP-Servern häufig Cursors `40`-Tool-Limit und erzwingt manuelle Konfigurationsänderungen, sobald Sie kurzfristig Actions-Logs oder Security Advisories benötigen. Ein BM25-Proxy (`mcp-diet`, `mcp-compressor` oder `mcpproxy-go`) hält alle `158` Tools bei Bedarf durchsuchbar und belässt die Turn-1-Kosten konstant niedrig.

### 3. Wie ergänzen sich `hardfence` (`387` Tokens, `stdio`-only) und `Terse` (`59,1 %` Reduktion auf GitHub-API-Payloads)?
Beide greifen an orthogonalen Schichten an. `hardfence mcp-diet` faltet den `48.589`-Token-`tools/list`-Schema-Header auf `387` Tokens pro Runde (`-99,2 %`) und erzwingt eine `16KB`-Sicherheitsgrenze (`16.384 B`) auf riesige Dumps wie `get_job_logs`. `Terse` arbeitet auf `tools/call`-Antworten ohne Schema-Faltung und dedupliziert wiederholte GitHub-JSON-Schlüssel (`user`, `labels`, `html_url`) verlustfrei um `59,1 %` bei GitHub-API-Payloads. Die Kombination senkt sowohl die Vorab-Schema-Steuer als auch das Transkriptwachstum während der Sitzung.

### 4. Warum brechen 158 GitHub-Tools Cursors 40-Tool- und OpenAIs 128-Funktionslimit, und welche Proxys lösen das?
Clients erzwingen harte Obergrenzen für die Anzahl der pro Inferenz-Request gesendeten Tool-Deklarationen (`40` in Cursor, `128` in OpenAI/VS Code). Allein das Laden von `github/github-mcp-server` (`158` Tools) reißt beide Grenzen sofort. Proxys, die den Upstream-Katalog durch 2–5 Discovery-/Invoke-Meta-Tools ersetzen — darunter `hardfence mcp-diet` (`mcp_discover` + `mcp_invoke`), Atlassian Labs `mcp-compressor` (`get_tool_schema` + `invoke_tool`) und `mcpproxy-go` (`retrieve_tools`, `describe_tool`, `call_tool_*`) — halten die Client-Tool-Anzahl einstellig und bewahren vollen Zugriff auf alle `158` GitHub-Operationen.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [GitLab MCP (`14.601` Tokens)](../tools/gitlab.md) · [Sentry MCP (`90.743` Tokens)](../tools/sentry.md) · [Linear MCP (`77.477` Tokens)](../tools/linear.md)
