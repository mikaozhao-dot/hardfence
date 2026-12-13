[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [Deutscher Benchmark-Index](../index.md)

# Browser-, Entwicklungs- & Cloud-Infra-MCP-Token-Benchmark (15 Server): 1.064 Tools, 507.596 Tokens/Runde und 6 Optimierungstools im Vergleich

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


MCP-Server für Browser-Automatisierung, Entwickler-Tooling und Cloud-Infrastruktur verursachen den größten Anteil am anfänglichen Kontext-Bloat im gesamten Model-Context-Protocol-Ökosystem. Über alle **50 getesteten MCP-Server** in unserem [50-Server-Gesamtbenchmark](./50-mcp-token-benchmark.md) registrieren allein die **15 Server der Kategorie 2** insgesamt **1.064 Upstream-Tools** und verbrauchen **507.596 Roh-Schema-Tokens pro Runde** (**228.875 Tokens** selbst nach struktureller JSON-Bereinigung mit `minify_tool_schema()`) – das entspricht **47,4 %** des gesamten anfänglichen Schema-Gewichts über alle vier Domänen hinweg.

Noch entscheidender für den Entwicklungsalltag ist, dass in Kategorie 2 zuerst harte Client-Limits brechen. Vier Dev- und Cloud-Server ([`linear`](../tools/linear.md) mit 198 Tools, [`cloudflare`](../tools/cloudflare.md) mit 172, [`github`](../tools/github.md) mit 158 und [`azure`](../tools/azure.md) mit 133) sprengen bereits im Alleingang **Cursors 40-Tool-Grenze** und **OpenAIs 128-Funktionen-Limit**, während [`gitlab`](../tools/gitlab.md) bei aktivierten optionalen Toolsets von 40 Kern-Tools auf bis zu 288 anwächst.

> **Offenlegung:** Ich bin der Autor von [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Open-Source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten – Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse – wird fair mit ihren verifizierten Stärken, ehrlichen Kompromissen und primären Repository- bzw. Dokumentationslinks bewertet. Die eigenen Grenzen von `hardfence` – reiner `stdio`-Transport, keine Web UI und kein Remote-HTTP-/OAuth-Proxy, Anforderung von Python `>=3.11` sowie harte `16KB`-Antwortkappung (`16.384 B`) – werden ebenso transparent dokumentiert, und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Methodik & Datenquelle

Alle Token-Gewichte wurden deterministisch mit der Formel `estimate_tokens()` von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) ermittelt, die UTF-8-Bytes und strukturelle JSON-Interpunktion (`{}[]:,"`) zählt. Innerhalb der Kategorie 2 gilt für die **Datenquelle**:

- **9 Server (Lokale Workstation-Messung / `local_measured`)** wurden direkt auf einer macOS-Entwicklungs-Workstation über Live-`stdio`-Probes (`mcp_probe.probe_server`) oder Antigravity-Workstation-MCP-Caches gemessen (rohe lokale Pfade wurden aus Hygienegründen entfernt).
- **6 Server (Öffentliche Repository-Schema-Extraktion / `public_repo_extracted`)** – [`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md) und [`aws`](../tools/aws.md) – wurden direkt aus festgeschriebenen Upstream-GitHub-Commits und offiziellen Snapshot-Artefakten extrahiert.

Zum Vergleich mit einer produktiven Alltags-Workstation sitzt [`chrome-devtools`](../tools/chrome-devtools.md) (`33` Tools = `9.165` Tokens/Runde) in der festgeschriebenen **5-Server-Basis** (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502, `gbrain` 9/3.471 → **`193` Tools = `99.331` Tokens/Runde → `387` Tokens/Runde `-99,6 %`**; zuzüglich `comfy-mcp` `39` Tools ≈ `19.341` Tokens/Runde, bei v0.10.0-Live-Telemetrie `17.510` Tokens, insgesamt `232` Tools / `118.672` Tokens/Runde).

---

## Vollständiger 15-Server-Benchmark für Browser, Entwicklung & Cloud

| Rang | Server (`slug`) | Datenquelle | Tools | Roh-Tokens | Ø / Tool | Minimiert | Gefaltet | Reduktion | Schwerste Tools (Roh-Tokens) & Modus-Hinweise |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | Lokale Messung | 79 | 90.743 | 1.149 | 29.804 | 387 | 99,6 % | `get_issue_details` (5.295); `get_alert_rule` (2.966); `get_issue_activity` (2.304) |
| 2 | [`linear`](../tools/linear.md) | Lokale Messung | 198 | 77.477 | 391 | 29.473 | 387 | 99,5 % | `linear_searchIssues` (2.098); `linear_updateDocument` (1.134); `linear_createManagedOAuthApplication` (1.016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` stellt 5 Tools bereit.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | Lokale Messung | 63 | 63.122 | 1.002 | 19.211 | 387 | 99,4 % | `get_window_state` (3.995); `start_session` (2.428); `drag` (2.263). *Live-Binary `cua-driver mcp` 63.122 Tokens gegenüber Antigravity-Cache-Snapshot 41.836 Tokens.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | Öffentliche Repo-Schema-Extraktion | 172 | 55.112 | 320 | 30.560 | 387 | 99,3 % | `query_worker_observability` (1.997); `get_bots_data` (1.506); `get_http_data` (1.496). *Aggregierte Domain-Worker; das neuere `cloudflare/mcp` nutzt eine 2-Tool-Code-Mode-Fassade.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | Lokale Messung | 39 | 52.954 | 1.358 | 16.174 | 387 | 99,3 % | `jobs_search` (3.562); `firecrawl_search` (3.114); `firecrawl_research_lookup_protein` (2.987) |
| 6 | [`azure`](../tools/azure.md) | Öffentliche Repo-Schema-Extraktion | 133 | 48.933 | 368 | 26.976 | 387 | 99,2 % | `azmcp_cloudarchitect_design` (1.397); `azmcp_deploy_architecture_diagram_generate` (1.188). *Extrahiert mit `--mode all` (133 Befehle); der Standardmodus `namespace` nutzt ~32 Router unterhalb von VS Codes 128-Tool-Limit.* |
| 7 | [`github`](../tools/github.md) | Öffentliche Repo-Schema-Extraktion | 158 | 48.589 | 308 | 35.342 | 387 | 99,2 % | `projects_write` (2.125); `custom_properties_write` (1.176); `issue_write` (1.138). *158 eindeutige Tools aus 159 Snapshots (ohne 7 `*_output.snap`-Dateien; `get_job_logs` besitzt 2 sich ausschließende Varianten).* |
| 8 | [`jira`](../tools/jira.md) | Lokale Messung | 63 | 22.490 | 357 | 11.249 | 387 | 98,3 % | `jira_update_issue` (1.210); `jira_get_issue` (1.030); `jira_update_proforma_form_answers` (829). *`sooperset/mcp-atlassian` nur mit Jira-Zugangsdaten.* |
| 9 | [`gitlab`](../tools/gitlab.md) | Lokale Messung | 40 | 14.601 | 365 | 11.068 | 387 | 97,3 % | `create_merge_request_thread` (1.713); `list_issues` (903); `list_merge_requests` (844). *Standardmäßig 40 Kern-Tools; optionale Toolsets (`USE_PIPELINE`, `USE_GITLAB_WIKI` usw.) erweitern auf 288.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | Lokale Messung | 33 | 9.165 | 278 | 6.073 | 387 | 95,8 % | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | Öffentliche Repo-Schema-Extraktion | 23 | 7.094 | 308 | 3.818 | 387 | 94,5 % | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Standardmäßig `core`+`config` (23); optionale Toolsets (`helm`, `metrics`, `logs` usw.) ergänzen 43+ Tools.* |
| 12 | [`playwright`](../tools/playwright.md) | Lokale Messung | 25 | 6.049 | 242 | 3.782 | 387 | 93,6 % | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | Lokale Messung | 16 | 5.769 | 361 | 1.863 | 387 | 93,3 % | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | Öffentliche Repo-Schema-Extraktion | 19 | 3.232 | 170 | 3.151 | 387 | 88,0 % | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | Öffentliche Repo-Schema-Extraktion | 3 | 2.266 | 755 | 331 | 387 | 82,9 % | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *Flaggschiff `aws-api-mcp-server` (3); `aws-iac-mcp-server` ergänzt 8 Tools (4.770 Tokens) und `ccapi-mcp-server` weitere 14.* |
| **—** | **Gesamt (15 Server)** | **9 Lokal / 6 Repo** | **1.064** | **507.596** | **477** | **228.875** | **387 / Proxy** | **—** | **47,4 % des gesamten Roh-Token-Aufkommens aller 50 Server** |

---

## Technische Tiefenanalyse: Vier Bloat-Mechanismen in Dev- & Cloud-MCPs

### 1. Kollisionen mit Client-Tool-Limits (`40`- und `128`-Tool-Grenzen)
Wer [`linear`](../tools/linear.md) (`198`), [`cloudflare`](../tools/cloudflare.md) (`172`), [`github`](../tools/github.md) (`158`), [`azure`](../tools/azure.md) (`133`) oder [`gitlab`](../tools/gitlab.md) (`40` Kern-Tools, bis zu `288` voll ausgebaut) direkt einbindet, stößt sofort an harte IDE- und Modellgrenzen. Upstream-Autoren bauen bereits erste Workarounds direkt in ihre Server ein – Azures Standardmodus `namespace` (~32 Router-Tools gegenüber 133 bei `--mode all`) umschifft gezielt VS Codes 128-Tool-Deckel, und Cloudflares neueres `cloudflare/mcp` konsolidiert `172` Domain-Worker-Tools hinter einer 2-Tool-Code-Mode-Fassade. Ein Layer-1-BM25-Proxy überträgt genau dieses Prinzip universell auf *jeden* Upstream-Server, ohne darauf warten zu müssen, dass jeder Anbieter sein Schema umschreibt.

### 2. Kontrast bei Browser- & GUI-Automatisierung (`63.122` vs. `9.165` vs. `6.049`)
Der Vergleich der drei Automatisierungs-Brücken in Kategorie 2 zeigt deutliche Abstufungen:
- **[`playwright`](../tools/playwright.md)** (`25` Tools, `6.049` Roh-Tokens, `242` pro Tool) hält Parameter eng an DOM-Aktionen (`browser_take_screenshot`, `browser_fill_form`).
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33` Tools, `9.165` Roh-Tokens, `278` pro Tool) ergänzt Enums für Netzwerk, CSS, Logpoints und Geräte-Emulation.
- **[`cua-driver`](../tools/cua-driver.md)** (`63` Tools, `63.122` Roh-Tokens, `1.002` pro Tool in der Live-`stdio`-Messung gegenüber `41.836` im Workstation-Cache) arbeitet über beliebige native macOS-/Windows-/Linux-Accessibility-Trees, Fenstergeometrie und Koordinaten-Aktionen – und benötigt entsprechend umfangreiche Schema-Enums (`get_window_state` belegt allein `3.995` Tokens).

### 3. Prosa-Extreme bei Einzeltools (`sentry` und `firecrawl`)
[`sentry`](../tools/sentry.md) (`79` Tools, `90.743` Tokens) ist der schwerste Server des gesamten 50-Tool-Benchmarks, getrieben vom schwersten Tool `get_issue_details` (`5.295` Roh-Tokens → `308` nach `minify_tool_schema()`). [`firecrawl`](../tools/firecrawl.md) (`39` Tools, `52.954` Tokens) erreicht den höchsten Durchschnitt pro Tool in Kategorie 2 (`1.358` Tokens pro Tool), wobei fünf Search-/Scrape-Endpunkte (`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`) jeweils nahe `2.700–3.560` Tokens liegen.

### 4. Layer-2-Antwort-Bloat & Sicherheitsangriffsfläche
Dev- und Cloud-Server erzeugen massive **Layer-2-Nutzlasten (`tools/call`)**: GitHub-PR-/Issue-Listen, Sentry-Stacktraces, Kubernetes-Pod-/Event-Listen und Firecrawl-Markdown-Scrapes blähen Konversationsverläufe binnen eines einzigen Aufrufs um Zehntausende Tokens auf. Gleichzeitig vergrößern Dev-MCPs von Drittanbietern die Angriffsfläche für Prompt-Injection und Credential-Leaks – weshalb **Tool-Poisoning-Attack-(TPA-)Quarantäne** (`mcpproxy-go`) oder lokale Hooks wie `egress-shield` und `slop-gate` (`hardfence`) neben der Token-Reduktion handfesten betrieblichen Nutzen stiften.

---

## 6 MCP-Lösungen zur Token-Reduktion im fairen Vergleich

| Lösung | Primärziel | Transport & Clients | Verifizierte Einsparung | Laufzeit & Lizenz | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Managed API & Claude Code | **~85 %** vorab ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Serverseitiges Regex/BM25 (`defer_loading: true`) (Proprietär) | Gebunden an Claude API & Claude Code; schützt Cursor/Codex/Antigravity nicht vor 40/128-Tool-Limits; keine Layer-2-Kompression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; jeder MCP-Client | **70 %–97 %** weniger Vorab-Schemas | Kompilierter Rust-Kern + Python (`mcp-compressor==0.40.3`) / TS-Bindings (Apache-2.0) | Abhängig von nativen Rust-/PyO3-/napi-rs-Binaries; keine Offline-Abrechnungs-Autopsie für Nicht-MCP-Sitzungen und keine Cache-Kollaps-Diagnose. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | `stdio`, `streamable-http`, `sse`; jeder MCP-Client | Hohe BM25-Vorab-Reduktion; umgeht Cursor-40- & OpenAI-128-Limits | Kompilierter Go-Daemon + Web UI + SARIF/TPA-Quarantäne (MIT) | Daemon + Quarantäne-Freigabe erhöhen den Einrichtungsaufwand für Solo-Workflows; keine verlustfreie Layer-2-JSON-Antwortkompression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Namespace-Isolation | `stdio`, `streamable-http`, `sse`; jeder MCP-Client | Abhängig von der Workspace-Aufteilung | Docker Compose + Node.js + DB + Web GUI (MIT) | Tools in einem aktiven `"Backend"`- oder `"Cloud Ops"`-Workspace werden weiter vollständig geladen; schwerer Stack; Upstream-README nennt Wartungsverzögerungen. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Transparenter `stdio`-Proxy | **59,1 %** weniger Tokens bei GitHub-API-Payloads; **40 %–80 %+** bei verbosem JSON; **22,6 %** bei MCP-Resultaten (0,71 % Gesamtrechnung) | Python `terse-mcp==0.52.2` über verlustfreies `__terse_dict__` + `__terse_table__` (MIT) | Lässt Layer-1-`tools/list`-Schemas (z. B. `github` mit `48.589` Tokens) zu 100 % unangetastet; erfordert Kombination mit einem Layer-1-Proxy. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Cap + Forensik | Nur `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6 %** auf 5-Server-Basis (`99.331 → 387`); **98,62 %** auf 93-Tool-Demo (`28.050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` Tok/Runde) + `token-autopsy`; reine Python-`>=3.11`-Stdlib, 0 Abh., AST null Netzwerk (MIT; PyPI `hardfence v1.1.3`) | Heute nur `stdio` (keine Web UI, kein Remote-HTTP-/OAuth-Proxy); Python `>=3.11`; harte `16KB`-Kappung (`16.384 B`) statt verlustfreier struktureller Serialisierung. |

Primärdokumentation: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-Sekunden-CLI-Audit & technische Entscheidungsmatrix

```bash
# Jeden lokalen stdio-Dev-/Cloud-Server schreibgeschützt offline prüfen (0 Netzwerkpakete)
uvx hardfence mcp-audit

# Sitzungslogs der letzten 7 Tage auf Schema-Replay & Cache-Kollaps-Verluste untersuchen
uvx hardfence autopsy --days 7
```

| Anforderung im Dev-/Cloud-Stack | Beste Wahl | Begründung |
| :--- | :--- | :--- |
| Nur Claude Code / Anthropic API | **Anthropic Tool Search (`defer_loading: true`)** | Native ~85 % Vorab-Ersparnis ohne Proxy-Einrichtung |
| Remote-Streamable-HTTP- / OAuth-SaaS-MCPs (Hosted GitHub/Linear/Jira) | **Atlassian Labs `mcp-compressor`** | Unterstützt `streamable-http` + OAuth + `--shrinkfit` |
| Sicherheitskritische Teams mit Community-DevOps-MCPs | **`mcpproxy-go`** | BM25 umgeht 40/128-Limits + TPA-Quarantäne & SARIF |
| Teamübergreifende Umgebungstrennung (`Prod`- vs. `Staging`-Workspaces) | **MetaMCP** | Web-GUI-Namespaces + Governance mit Tool-Toggles |
| Große GitHub-/Sentry-/Kubernetes-JSON-Listen nach gefaltetem Layer 1 | **Terse** (gestapelt unter einem Layer-1-Proxy) | Verifizierte **59,1 %** Reduktion auf GitHub-API-Payloads |
| Lokaler `stdio`-Dev-/Cloud-Stack + abhängigkeitsfreie Schutz-Hooks | **`hardfence` (`mcp-diet` + `token-autopsy`)** | `387` Tok/Runde Proxy + `16KB`-Schutzgrenze + Offline-`autopsy` |

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum sprengen Dev- & Cloud-MCP-Server Cursors 40-Tool-Limit so leicht?
Enterprise-SaaS- und Cloud-Plattformen bieten Dutzende Endpunkte pro Ressourcentyp: [`linear`](../tools/linear.md) registriert `198` Tools, [`cloudflare`](../tools/cloudflare.md) `172`, [`github`](../tools/github.md) `158` und [`azure`](../tools/azure.md) `133` unter `--mode all`. Schon ein einziger Server bricht Cursors 40-Tool-Grenze, sofern er nicht hinter einem BM25-Proxy (`mcp-diet`, `mcpproxy-go`, `mcp-compressor`) oder einem herstellerspezifischen Namespace-Modus läuft.

### 2. Warum wird `cua-driver` mit 63.122 Tokens gelistet, während Cache-Snapshots 41.836 zeigen?
Beide Messungen spiegeln reale Stände unterschiedlicher Versionen wider: Das direkte Abfragen des lokalen `cua-driver mcp`-Binary liefert `63` Tools mit insgesamt `63.122` Roh-Tokens, während ein früherer Antigravity-Workstation-Cache-Snapshot `41.836` Tokens enthielt. Führen Sie nach Updates lokaler Binaries stets erneut `uvx hardfence mcp-audit` aus.

### 3. Benötigt AWS MCP (`aws-api-mcp-server`) wirklich nur 2.266 Tokens?
Ja – denn `awslabs/mcp` nutzt beim Flaggschiff [`aws-api-mcp-server`](../tools/aws.md) ein 3-Tool-Command-Router-Muster (`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2.266` Roh-Tokens, `331` nach `minify_tool_schema()`). Sobald Sie jedoch Schwesterserver aus demselben Monorepo ergänzen (`aws-iac-mcp-server` `8` Tools / `4.770` Tokens, `ccapi-mcp-server` `14` Tools), wächst das Schema-Gewicht schnell an.

### 4. Sollte ich Terse bei `github` oder `sentry` ohne Layer-1-Proxy einsetzen?
Nein. Terse komprimiert **Layer-2-Antworten (`tools/call`)** (mit **59,1 %** Ersparnis auf GitHub-API-Payloads), lässt aber die `48.589` Tokens von `github` oder die `90.743` Tokens von `sentry` in `tools/list` zu 100 % unverändert. Kombinieren Sie Terse unterhalb eines Layer-1-Proxys (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` oder `defer_loading`).

### 5. Wo finde ich die Einzelbenchmarks für alle 15 Server der Kategorie 2?
Klicken Sie auf einen beliebigen Server in der Tabelle oben – etwa [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md) oder [`kubernetes`](../tools/kubernetes.md) – oder wechseln Sie zum [50-Server-Gesamtbenchmark](./50-mcp-token-benchmark.md) und zum [Deutschen Benchmark-Index](../index.md).
