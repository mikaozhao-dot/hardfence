[English](../../en/roundups/50-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [Deutscher Benchmark-Index](../index.md)

# Benchmark zum Token-Verbrauch von 50 MCP-Servern: 2.453 Tools, 1.070.315 Roh-Tokens/Runde und 6 Optimierungsarchitekturen im Vergleich

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Die Anbindung von Model-Context-Protocol-(MCP-)Servern an Claude Code, Cursor, Codex CLI oder Antigravity macht aus einem LLM einen Operator über Videoschnitt-Timelines, Cloud-Control-Planes, Observability-Dashboards, Datenbanken und Enterprise-SaaS-APIs. Gleichzeitig injiziert sie in jede einzelne Konversationsrunde eine leise, wiederkehrende Input-Token-Steuer. Jeder MCP-Client fragt beim Start `tools/list` ab und legt das vollständige JSON-Schema-Array in das System-Präfix des Modells – lange bevor ein Prompt geschrieben oder eine Datei geöffnet wird.

Um diese Steuer empirisch statt anekdotisch zu quantifizieren, haben wir **50 reale MCP-Server** aus vier Betriebsbereichen geprüft: **Video & Kreativ-Tools (12)**, **Browser, Entwicklung & Cloud-Infrastruktur (15)**, **Datenbanken & Data Warehouse (7)** sowie **Office, Wissen, SaaS & Automatisierung (16)**. Zusammen stellen diese 50 Server **2.453 Upstream-Tools** bereit, die **1.070.315 Roh-Schema-Tokens pro Runde** verbrauchen (**522.162 Tokens** selbst nach struktureller JSON-Bereinigung mit `minify_tool_schema()`). Hinter einem deterministischen Zwei-Tool-Mikrokernel für bedarfsorientiertes Nachladen (`hardfence mcp-diet`) sinkt der anfängliche Overhead pro Server auf feste **387 Tokens/Runde**.

> **Offenlegung:** Ich bin der Autor von [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Open-Source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten – Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse – wird fair mit ihren verifizierten Stärken, ehrlichen Kompromissen und primären Repository- bzw. Dokumentationslinks bewertet. Die eigenen Grenzen von `hardfence` – reiner `stdio`-Transport, keine Web UI und kein Remote-HTTP-/OAuth-Proxy, Anforderung von Python `>=3.11` sowie harte `16KB`-Antwortkappung (`16.384 B`) – werden ebenso transparent dokumentiert, und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Methodik & Datenquelle (Provenance-Grenze)

Jede Kennzahl in diesem Benchmark wurde deterministisch aus erfassten `tools/list`-JSON-Definitionen mit dem abhängigkeitsfreien Schätzer von `hardfence` (`schema_minifier.py`, `estimate_tokens()`) berechnet:

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

Dabei bezeichnet `utf8_bytes` die serialisierte UTF-8-Byte-Länge von Tool-Name, Beschreibung und JSON-Schema-Parametern, während `punct_count` die strukturellen JSON-Interpunktionszeichen (`{}[]:,"`) zählt. Die strukturelle Bereinigung wird mit `minify_tool_schema()` gemessen, das ausführliche Prosa-Beschreibungen, Metadaten-Schlüssel und redundante Wrapper-Hinweise entfernt, jedoch erforderliche Feldnamen, Typen und flache Parameterstrukturen erhält.

Für eine strikte empirische Rückverfolgbarkeit ist die **Datenquelle** aller 50 Einträge in zwei klar gekennzeichnete Nachweisstufen unterteilt:

1. **Lokale Workstation-Messung (`local_measured` — 30 Server):** Direkt über Live-`stdio`-Prozesse von MCP-Servern auf einer macOS-Produktions-Workstation (`mcp_probe.probe_server`) oder aus persistierten Antigravity-MCP-Schema-Caches erfasst. Lokale Home-Verzeichnispräfixe wurden aus Gründen der Workstation-Hygiene entfernt und durch generische Probe- oder Cache-Kennungen ersetzt.
2. **Öffentliche Repository-Schema-Extraktion (`public_repo_extracted` — 20 Server):** Direkt aus festgeschriebenen Upstream-GitHub-Commits, offiziellen Tool-Snapshot-Dateien oder veröffentlichten npm-Paket-Builds extrahiert, wenn kein lokaler Daemon, keine Cloud-SaaS-Zugangsdaten oder keine Desktop-Laufzeitumgebung vorlagen. Exakte Commit-SHAs und Quelldateipfade sind in jeder einzelnen Tool-Analyse dokumentiert.

### Kategorie-Überblick & bereichsübergreifende Verteilung

| Kategorie-Übersicht | Server (`Lokal` / `Repo`) | Upstream-Tools | Roh-Tokens / Runde | Bereinigt (`minify_tool_schema()`) | Gefalteter Proxy (`mcp-diet`) | Schwerster Server in Kategorie |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [Video & Kreativ-Tools](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233.353 | 123.668 | 387 / Proxy | [`davinci-resolve`](../tools/davinci-resolve.md) (37 Tools, 39.780) |
| [Browser, Entwicklung & Cloud-Infrastruktur](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1.064 | 507.596 | 228.875 | 387 / Proxy | [`sentry`](../tools/sentry.md) (90.743) |
| [Datenbanken & Data Warehouse](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57.944 | 28.957 | 387 / Proxy | [`mongodb`](../tools/mongodb.md) (34.827) |
| [Office, Wissen, SaaS & Automatisierung](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271.422 | 140.662 | 387 / Proxy | [`home-assistant`](../tools/home-assistant.md) (88.301) |
| **Alle 50 getesteten Server** | **50 (30 / 20)** | **2.453** | **1.070.315** | **522.162** | **387 / Stack** | **`sentry` (90.743)** |

Aus den Gesamtzahlen stechen drei strukturelle Erkenntnisse hervor:

- **Entwicklung, Cloud & SaaS dominieren das Schema-Volumen:** Kategorie 2 (`507.596` Tokens, `47,4 %` des Gesamtwerts) und Kategorie 4 (`271.422` Tokens, `25,4 %`) erzeugen zusammen mit Kategorie 1 (`233.353` Tokens, `21,8 %`) ganze **94,6 %** des gesamten anfänglichen Schema-Gewichts.
- **Bereinigung allein bringt nur rund 51 %:** Das Entfernen von Prosa und Metadaten mit `minify_tool_schema()` senkt den 50-Server-Katalog von `1.070.315` auf `522.162` Tokens (`-51,2 %`). Damit verbleiben weiterhin über eine halbe Million Tokens an statischem JSON Schema – mehr als das 2,5-Fache eines 200k-Kontextfensters.
- **Harte Client-Limits greifen lange vor Kontextgrenzen:** Fünf Server in dieser Untersuchung überschreiten allein das **40-Tool-Limit von Cursor** deutlich ([`premiere-pro`](../tools/premiere-pro.md) mit 283, [`linear`](../tools/linear.md) mit 198, [`cloudflare`](../tools/cloudflare.md) mit 172, [`github`](../tools/github.md) mit 158 und [`azure`](../tools/azure.md) mit 133), und dieselben fünf Server sprengen jeweils im Alleingang auch das **128-Funktionen-Limit von OpenAI**.

---

## Reale Workstation-Basis: 5 residente Server (99.331 → 387 Tokens/Runde)

Bevor alle 50 Server einzeln betrachtet werden, zeigt ein Blick auf eine reale Kreativ- und Entwicklungs-Workstation, was beim gleichzeitigen Betrieb von fünf dauerhaft aktiven MCP-Servern passiert:

| MCP-Server | Datenquelle | Rolle in der Pipeline | Tools | Roh-Tokens / Runde | Ø pro Tool | Minimiert | Gefaltet (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Lokale Messung | NLE-Timeline, Color-Page, Media Pool, Deliver | 37 | 39.780 | 1.075 | 3.411 | 387 (-99,0 %) |
| [`libtv`](../tools/libtv.md) | Lokale Messung | Generativer Video-/Bild-Canvas & Storyboards | 70 | 38.413 | 549 | 23.787 | 387 (-99,0 %) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Lokale Messung | Live-Browser-Inspektion & Publishing-Prüfung | 33 | 9.165 | 278 | 6.073 | 387 (-95,8 %) |
| [`editroom`](../tools/editroom.md) | Lokale Messung | Schnittmontage, Untertitel & Audio-Helfer | 44 | 8.502 | 193 | 6.792 | 387 (-95,4 %) |
| [`gbrain`](../tools/gbrain.md) | Lokale Messung | Projektwissensbasis & persistenter Speicher | 9 | 3.471 | 386 | 3.095 | 387 (-88,9 %) |
| **5-Server-Basis-Zwischensumme** | **Lokale Messung** | **Dauerhaft aktiver Workstation-Stack** | **193** | **99.331** | **515** | **43.158** | **387 (-99,6 %)** |
| *(Optional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Lokale Messung | Lokale ComfyUI-Node-Workflow-Brücke | +39 | ≈ +19.341 | 496 | +3.909 | In 387 enthalten |
| **6-Server-Gesamtstack** | **Lokale Messung** | **Volle NLE- + ComfyUI-Node-Workstation** | **232** | **118.672 (>118k)** | **512** | **47.067** | **387 (-99,7 %)** |

*(Telemetrie-Hinweis zu [`comfy-mcp`](../tools/comfy-mcp.md): Der festgeschriebene kanonische Basiswert beträgt `39` Tools ≈ `19.341` Tokens/Runde; eine Live-`stdio`-Messung gegen lokales `comfy_mcp` v0.10.0 liefert `39` Tools = `17.510` Roh-Tokens, was leichte Upstream-Kürzungen der Docstrings bei unveränderter 39-Tool-Oberfläche widerspiegelt.)*

Ohne verzögertes Nachladen verbraucht das Einbinden dieser fünf residenten Server bereits in **Runde 1 volle 99.331 Input-Tokens** – fast die Hälfte eines 200k-Kontextfensters – bevor das Modell auch nur eine einzige Zeile Benutzercode oder Projektdaten liest. Gebündelt über `hardfence mcp-diet` sitzen alle 193 Upstream-Tools hinter zwei kompakten Mikrokernel-Tools (`mcp_discover` + `mcp_invoke`), wodurch der anfängliche Schema-Overhead von **99.331 → 387 Tokens/Runde (-99,6 %)** sinkt.

---

## Vollständige Benchmark-Tabelle der 50 MCP-Server

Die folgende Gesamttabelle ordnet alle **50 getesteten MCP-Server** absteigend nach ihren anfänglichen Roh-Tokens pro Runde (`raw_tokens`). Jede Zeile verlinkt auf die zugehörige Einzelanalyse und dokumentiert den gefalteten Wert (`387`), die Reduktionsrate bei Einzelfaltung, Bloat-Diagnose-Tags, die schwersten Tool-Definitionen sowie wichtige Modus-Hinweise.

| Rang | Server (`slug`) | Kategorie | Datenquelle | Tools | Roh-Tokens | Ø / Tool | Minimiert | Gefaltet | Reduktion | Bloat-Tags | Schwerste Tools (Roh-Tokens) & Modus-Hinweise |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | Dev & Cloud | Lokale Messung | 79 | 90.743 | 1.149 | 29.804 | 387 | 99,6 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `get_issue_details` (5.295); `get_alert_rule` (2.966); `get_issue_activity` (2.304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | Office & SaaS | Öffentliche Repo-Schema-Extraktion | 87 | 88.301 | 1.015 | 30.336 | 387 | 99,6 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `ha_manage_backup` (4.208); `ha_manage_app` (3.585); `ha_get_logs` (3.146). *Standardmäßig `ENABLE_TOOL_SEARCH=false`; der integrierte `=true`-Modus entschärft dies.* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | Dev & Cloud | Lokale Messung | 198 | 77.477 | 391 | 29.473 | 387 | 99,5 % | Tiefe Schemas, Redundante Enums, Tool-Wildwuchs | `linear_searchIssues` (2.098); `linear_updateDocument` (1.134); `linear_createManagedOAuthApplication` (1.016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` hat 5 Tools.* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | Dev & Cloud | Lokale Messung | 63 | 63.122 | 1.002 | 19.211 | 387 | 99,4 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `get_window_state` (3.995); `start_session` (2.428); `drag` (2.263). *Live-Messung `63.122` Tokens gegenüber Antigravity-Cache-Snapshot `41.836` Tokens.* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | Dev & Cloud | Öffentliche Repo-Schema-Extraktion | 172 | 55.112 | 320 | 30.560 | 387 | 99,3 % | Tiefe Schemas, Redundante Enums, Tool-Wildwuchs | `query_worker_observability` (1.997); `get_bots_data` (1.506); `get_http_data` (1.496). *Aggregierte Domain-Worker; das neuere `cloudflare/mcp` nutzt eine 2-Tool-Code-Mode-Fassade.* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | Dev & Cloud | Lokale Messung | 39 | 52.954 | 1.358 | 16.174 | 387 | 99,3 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `jobs_search` (3.562); `firecrawl_search` (3.114); `firecrawl_research_lookup_protein` (2.987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | Dev & Cloud | Öffentliche Repo-Schema-Extraktion | 133 | 48.933 | 368 | 26.976 | 387 | 99,2 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `azmcp_cloudarchitect_design` (1.397); `azmcp_deploy_architecture_diagram_generate` (1.188). *Extrahiert im Modus `--mode all` (133 Befehle); der Standardmodus `namespace` nutzt ~32 Router.* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | Dev & Cloud | Öffentliche Repo-Schema-Extraktion | 158 | 48.589 | 308 | 35.342 | 387 | 99,2 % | Tiefe Schemas, Redundante Enums, Metadaten-Rauschen | `projects_write` (2.125); `custom_properties_write` (1.176); `issue_write` (1.138). *158 eindeutige Tools aus 159 Snapshots (ohne 7 `*_output.snap`-Dateien).* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | Office & SaaS | Öffentliche Repo-Schema-Extraktion | 131 | 42.764 | 326 | 29.624 | 387 | 99,1 % | Tiefe Schemas, Redundante Enums, Tool-Wildwuchs | `applyParagraphStyle` (1.863); `formatGoogleDocParagraph` (1.793); `styleDocTable` (1.433). *Bündelt Drive, Docs, Sheets, Slides, Calendar & Admin.* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | Video & Kreativ | Lokale Messung | 37 | 39.780 | 1.075 | 3.411 | 387 | 99,0 % | Ausführliche Prosa, Metadaten-Rauschen, Tool-Wildwuchs | `timeline` (6.142); `resolve_control` (3.342); `media_analysis` (3.036). *Teil der 5-Server-Workstation-Basis.* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | Video & Kreativ | Lokale Messung | 70 | 38.413 | 549 | 23.787 | 387 | 99,0 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `ask_followup_questions` (2.049); `export_video` (1.994); `update_node` (1.740). *Teil der 5-Server-Workstation-Basis.* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | Video & Kreativ | Lokale Messung | 283 | 38.042 | 134 | 29.280 | 387 | 99,0 % | Tiefe Schemas, Redundante Enums, Metadaten-Rauschen | `build_brand_spot_from_mogrt_and_assets` (1.272); `assemble_product_spot` (1.140). *`PREMIERE_MCP_TOOLSET=full` (283) gegenüber Standard-Suchmodus mit 5 Tools (839 Tokens).* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | Datenbank | Öffentliche Repo-Schema-Extraktion | 49 | 34.827 | 711 | 16.233 | 387 | 98,9 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `atlas-streams-build` (5.495); `export` (3.590); `explain` (3.578). *Voller 49-Tool-Katalog gegenüber 27 Kern-Tools ohne Atlas-Zugangsdaten.* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | Video & Kreativ | Öffentliche Repo-Schema-Extraktion | 50 | 32.856 | 657 | 22.309 | 387 | 98,8 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `manage_physics` (2.332); `manage_ui` (2.081); `manage_graphics` (1.928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | Office & SaaS | Lokale Messung | 24 | 23.921 | 997 | 22.030 | 387 | 98,4 % | Tiefe Schemas | `API-update-page-markdown` (1.794); `API-post-search` (1.459); `API-patch-page` (1.215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | Dev & Cloud | Lokale Messung | 63 | 22.490 | 357 | 11.249 | 387 | 98,3 % | Ausführliche Prosa, Tool-Wildwuchs | `jira_update_issue` (1.210); `jira_get_issue` (1.030); `jira_update_proforma_form_answers` (829). *`mcp-atlassian` nur mit Jira-Zugangsdaten.* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | Video & Kreativ | Lokale Messung | 57 | 22.250 | 390 | 16.355 | 387 | 98,3 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `animate-to-audio` (1.634); `animate-from-data` (1.592); `populate-template` (1.355). *`a-y-ibrahim/after-effects-mcp@1.13.0`; der Fork `Dakkshin` bietet 13 Tools.* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | Video & Kreativ | Lokale Messung | 39 | 19.341 | 496 | 3.909 | 387 | 98,0 % | Ausführliche Prosa, Tiefe Schemas, Metadaten-Rauschen | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Kanonischer Basiswert 19.341 Tokens; lokale v0.10.0-Messung 17.510 Tokens.* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | Dev & Cloud | Lokale Messung | 40 | 14.601 | 365 | 11.068 | 387 | 97,3 % | Tiefe Schemas, Redundante Enums, Tool-Wildwuchs | `create_merge_request_thread` (1.713); `list_issues` (903); `list_merge_requests` (844). *Standardmäßig 40 Kern-Tools; optionale Toolsets erweitern auf 288.* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | Office & SaaS | Öffentliche Repo-Schema-Extraktion | 14 | 14.167 | 1.012 | 3.890 | 387 | 97,3 % | Ausführliche Prosa, Tiefe Schemas | `draft_gmail_message` (3.899); `send_gmail_message` (3.601); `get_gmail_message_content` (1.395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | Office & SaaS | Lokale Messung | 19 | 14.153 | 745 | 6.190 | 387 | 97,3 % | Tiefe Schemas, Redundante Enums, Metadaten-Rauschen | `im_v1_chat_create` (2.299); `bitable_v1_appTable_create` (2.142); `im_v1_message_create` (1.262). *Standard-Preset 19; `-t preset.all` erweitert auf 100+ Tools.* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | Office & SaaS | Lokale Messung | 35 | 13.784 | 394 | 6.345 | 387 | 97,2 % | Ausführliche Prosa, Tool-Wildwuchs | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`mcp-atlassian` nur mit Confluence-Zugangsdaten.* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | Office & SaaS | Öffentliche Repo-Schema-Extraktion | 29 | 13.530 | 467 | 8.989 | 387 | 97,1 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | Office & SaaS | Lokale Messung | 21 | 11.753 | 560 | 5.037 | 387 | 96,7 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `hubspot-search-objects` (1.252); `hubspot-create-property` (1.180); `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | Video & Kreativ | Öffentliche Repo-Schema-Extraktion | 43 | 11.588 | 269 | 6.193 | 387 | 96,7 % | Ausführliche Prosa, Tool-Wildwuchs | `set_blueprint_variable_properties` (1.888); `add_node` (1.277); `set_node_property` (1.209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | Datenbank | Lokale Messung | 37 | 10.500 | 284 | 5.215 | 387 | 96,3 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `create_notebook` (1.414); `query_logs` (808); `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | Office & SaaS | Öffentliche Repo-Schema-Extraktion | 73 | 10.384 | 142 | 8.623 | 387 | 96,3 % | Redundante Enums, Tool-Wildwuchs | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` gegenüber offiziellem `WordPress/mcp-adapter` mit 3 Meta-Tools.* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | Video & Kreativ | Lokale Messung | 15 | 9.171 | 611 | 6.762 | 387 | 95,8 % | Ausführliche Prosa, Redundante Enums | `edit` (4.798); `inspect` (587); `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | Dev & Cloud | Lokale Messung | 33 | 9.165 | 278 | 6.073 | 387 | 95,8 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587). *Teil der 5-Server-Workstation-Basis.* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | Video & Kreativ | Lokale Messung | 44 | 8.502 | 193 | 6.792 | 387 | 95,4 % | Ausführliche Prosa, Tiefe Schemas, Tool-Wildwuchs | `set_transform` (1.109); `set_effects` (727); `export` (520). *Teil der 5-Server-Workstation-Basis.* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | Datenbank | Öffentliche Repo-Schema-Extraktion | 54 | 8.328 | 154 | 4.262 | 387 | 95,4 % | Ausführliche Prosa, Tiefe Schemas, Tool-Wildwuchs | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | Office & SaaS | Lokale Messung | 5 | 7.459 | 1.492 | 1.764 | 387 | 94,8 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `learn_shopify_api` (4.209); `validate` (1.167); `feedback` (1.006). *Höchster Durchschnitt pro Tool (1.492 Tokens) unter allen 50 Servern.* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | Office & SaaS | Lokale Messung | 15 | 7.351 | 490 | 3.685 | 387 | 94,7 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | Dev & Cloud | Öffentliche Repo-Schema-Extraktion | 23 | 7.094 | 308 | 3.818 | 387 | 94,5 % | Ausführliche Prosa | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Standardmäßig `core`+`config` (23); optionale Toolsets ergänzen 43+ Tools.* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | Video & Kreativ | Öffentliche Repo-Schema-Extraktion | 20 | 6.718 | 336 | 2.347 | 387 | 94,2 % | Ausführliche Prosa, Tiefe Schemas | `add_text_segment` (1.434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | Office & SaaS | Lokale Messung | 22 | 6.357 | 289 | 3.031 | 387 | 93,9 % | Ausführliche Prosa, Tiefe Schemas, Redundante Enums | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` wechselte auf Hosted-Endpunkt.* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | Dev & Cloud | Lokale Messung | 25 | 6.049 | 242 | 3.782 | 387 | 93,6 % | Tiefe Schemas, Metadaten-Rauschen, Tool-Wildwuchs | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | Dev & Cloud | Lokale Messung | 16 | 5.769 | 361 | 1.863 | 387 | 93,3 % | Ausführliche Prosa, Tiefe Schemas, Metadaten-Rauschen | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | Office & SaaS | Öffentliche Repo-Schema-Extraktion | 22 | 5.744 | 261 | 3.693 | 387 | 93,3 % | Ausführliche Prosa | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | Office & SaaS | Lokale Messung | 16 | 5.569 | 348 | 2.541 | 387 | 93,1 % | Tiefe Schemas, Metadaten-Rauschen | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | Video & Kreativ | Lokale Messung | 26 | 5.551 | 214 | 1.982 | 387 | 93,0 % | Ausführliche Prosa, Redundante Enums, Metadaten-Rauschen | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | Office & SaaS | Lokale Messung | 9 | 3.471 | 386 | 3.095 | 387 | 88,9 % | Tiefe Schemas | `remember` (736); `context_pack` (632); `recall` (613). *Teil der 5-Server-Workstation-Basis.* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | Dev & Cloud | Öffentliche Repo-Schema-Extraktion | 19 | 3.232 | 170 | 3.151 | 387 | 88,0 % | Tiefe Schemas | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | Office & SaaS | Lokale Messung | 15 | 2.714 | 181 | 1.789 | 387 | 85,7 % | Ausführliche Prosa | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | Dev & Cloud | Öffentliche Repo-Schema-Extraktion | 3 | 2.266 | 755 | 331 | 387 | 82,9 % | Ausführliche Prosa, Tiefe Schemas | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server`; `aws-iac` ergänzt 8 Tools (4.770 Tokens) und `ccapi` weitere 14.* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | Datenbank | Öffentliche Repo-Schema-Extraktion | 9 | 1.964 | 218 | 1.529 | 387 | 80,3 % | Kompakt | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | Datenbank | Öffentliche Repo-Schema-Extraktion | 8 | 1.286 | 161 | 899 | 387 | 69,9 % | Kompakt | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp` gegenüber archiviertem 1-Tool-Server von Anthropic (42 Tokens).* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | Video & Kreativ | Lokale Messung | 2 | 1.141 | 570 | 541 | 387 | 66,1 % | Tiefe Schemas | `download_figma_images` (803); `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | Datenbank | Lokale Messung | 8 | 962 | 120 | 742 | 387 | 59,8 % | Metadaten-Rauschen | `update_records` (179); `read_records` (152); `delete_records` (135). *Gemessen an `jparkerweb/mcp-sqlite`; offizielles Python-Paket scheitert unter Python 3.14 / `mcp` 2.x.* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | Datenbank | Öffentliche Repo-Schema-Extraktion | 1 | 77 | 77 | 77 | 387 | **-402,6 %** | Kompakt | `mysql_query` (77). *Einzelfaltung erzeugt Mehraufwand (77 < 387); nur im Verbund mit anderen Servern falten. Kontrast: `googleapis/mcp-toolbox` MySQL (11 Tools).* |

---

## Warum Token-Rechnungen explodieren: Layer 1 (`tools/list`) vs. Layer 2 (`tools/call`)

Ein genauer Blick auf die Verteilung über 50 Server offenbart eine zentrale technische Unterscheidung: **Die Lösung der anfänglichen Schemas löst nicht automatisch die Laufzeit-Nutzlasten** – und umgekehrt.

### Layer 1: Anfängliche Schema-Steuer & warum Prompt Caching Sie nicht rettet

Jeder MCP-Client registriert `tools/list`-Definitionen im unveränderlichen System-Präfix. Zwei Extrembeispiele zeigen, wie rasant diese Steuer wächst:

- **[`sentry`](../tools/sentry.md) (79 Tools, 90.743 Tokens):** Eine einzige Tool-Definition (`get_issue_details`) verbraucht allein **5.295 Tokens**, weil sie erschöpfende Markdown-Anweisungen, verschachtelte Filter-Enums und Regeln zur Organisations-/Projektauflösung einbettet.
- **[`home-assistant`](../tools/home-assistant.md) (87 Tools, 88.301 Tokens):** Bei der Standardeinstellung `ENABLE_TOOL_SEARCH=false` verbrennen allein fünf Admin-Tools (`ha_manage_backup`, `ha_manage_app`, `ha_get_logs`, `ha_get_integration`, `ha_set_integration`) **16.699 Tokens**, noch bevor ein einziger Smart-Home-Befehl läuft.

Viele Teams gehen davon aus, dass **Prompt Caching** bei Anthropic oder OpenAI diesen Posten auf Rundungsrauschen reduziert. Im produktiven Alltag bricht Prompt Caching jedoch an vier typischen Stellen:

1. **5-Minuten-TTL-Ablauf:** Ein kurzes Code-Review, das Warten auf ein DaVinci-ProRes-Rendering oder ein Blick auf einen CI-Build lässt den Cache ablaufen – und macht den nächsten Einzeiler-Prompt zum voll berechneten Cache-Write über 50k–100k Schema-Tokens.
2. **Subagenten- und Parallel-Worker-Fan-out:** Jeder gestartete Subagent oder Headless-`cli`-Lauf zahlt die Kaltstart-Präfixkosten erneut unabhängig.
3. **Server-Neustarts und Tool-Neusortierung:** Das erneute Verbinden eines abgestürzten MCP-Servers oder das Umschalten eines Umgebungsparameters verändert den Präfix-Hash und erzwingt einen vollständigen Cache-Neuaufbau.
4. **Aufmerksamkeitsverdünnung und harte Limits:** Selbst bei einem Cache-Treffer verschlechtern 150–280 Schemas im aktiven Fenster die Tool-Auswahlgenauigkeit und sprengen die Grenzen von Cursor (40 Tools) oder OpenAI (128 Funktionen).

Am entgegengesetzten Ende des Spektrums liegt **[`mysql`](../tools/mysql.md)** (`benborla/mcp-server-mysql`): ein einziges `mysql_query`-Tool mit gerade einmal **77 Tokens**. Einen 77-Token-Server in einen isolierten `387`-Token-Proxy zu packen, ergibt **-402,6 % negative Ersparnis** – eine wichtige Gewinnschwelle. Isoliertes Lazy-Folding lohnt sich erst ab etwa `400+` Schema-Tokens (oder wenn mehrere kleine Server hinter einem gemeinsamen `387`-Token-Proxy gebündelt werden).

### Layer 2: Antwort-Schneeball zur Laufzeit (`tools/call`)

Sobald ein Tool ausgeführt wird, beginnt **Layer 2**. Ein `github`-Aufruf zur Auflistung von Pull Requests, ein `sentry`-Dump eines Fehlerereignisses, das Auslesen von Tabellenbereichen über `google-drive` oder das Abrufen von Timeline-Clips aus `davinci-resolve` injiziert Kilobytes repetitiver JSON-Arrays in den Gesprächsverlauf. Anders als Shell-Logs, die aus einem Terminalfenster herausscrollen, verbleibt jede `tools/call`-Ausgabe in der Nachrichten-Historie und wird **in jeder folgenden Runde erneut übermittelt**, bis Context Compaction eingreift.

---

## 6 MCP-Lösungen zur Token-Reduktion im fairen Vergleich

Keine einzelne Architektur erfüllt alle Anforderungen über Transporte, Clients, Sicherheit und Layer-2-Nutzlastreduktion hinweg. Nachfolgend der verifizierte technische Vergleich aller sechs führenden Ansätze.

| Lösung | Primärziel | Transport & Clients | Mechanismus & Schnittstelle | Verifizierte Einsparung | Laufzeit & Lizenz | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Managed API & Claude Code | Markiert Tools/`mcp_toolset` mit `defer_loading: true`; Regex (`tool_search_tool_regex_20251119`) oder BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** anfängliche Reduktion ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Integrierte serverseitige API (Proprietär) | Herstellerbindung an Claude API & Claude Code; nicht nutzbar in Cursor/Codex/Antigravity; keine Layer-2-Antwortkompression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + opt-in Layer-2-Cap | `stdio`, `streamable-http`, `sse`, OAuth; jeder MCP-Client | `get_tool_schema`- + `invoke_tool`-Fassade mit Kompressionsstufen `low`/`medium`/`high`/`max` + `--shrinkfit` (>20.000 Zeichen) | **70 %–97 %** weniger Vorab-Schemas | Kompilierter Rust-Kern + Python (`mcp-compressor==0.40.3`) / TS-Bindings (Apache-2.0) | Benötigt kompilierte native Binaries; keine Offline-Auswertung von Sitzungs-Abrechnungen oder Prompt-Cache-Kollaps-Forensik. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | `stdio`, `streamable-http`, `sse`; jeder MCP-Client | Lokaler Go-Daemon mit BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`/`write`/`destructive`) + TPA-Quarantäne & SARIF-Scan | Hohe Vorab-Reduktion per BM25; umgeht 40/128-Limits | Kompilierte Go-Binary + Web UI / macOS-Tray (MIT) | Daemon-Lebenszyklus + Quarantäne-Freigaben bringen Zusatzaufwand für lokale Einzelplatz-Setups; keine verlustfreie Layer-2-JSON-Kompression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** ([Doku](https://docs.metamcp.com)) | Layer 1: Server-Isolation | `stdio`, `streamable-http`, `sse`; jeder MCP-Client | Web-GUI-Gateway zur Gruppierung von Servern in Namespaces & Workspaces (`ServerName__toolName`) + Tool-Toggles & Overrides | Abhängig von der Workspace-Aufteilung | Docker Compose + Node.js + Datenbank (MIT) | Keine automatische BM25-Faltung pro Runde innerhalb eines aktiven Workspace; hoher Infrastruktur-Footprint; Upstream-README verweist auf Wartungsverzögerungen. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Antworten | Transparenter `stdio`-Proxy; jeder `stdio`-Client | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`), Cross-Call-Deltas & Roundtrip-Prüfung (`terse-mcp==0.52.2`) | **59,1 %** bei GitHub-API-Payloads; **40 %–80 %+** bei verbosem JSON; **22,6 %** bei MCP-Resultaten (0,71 % Gesamtrechnung) | Python-Paket `terse-mcp` (MIT) | Faltet keine `tools/list`-Schemas (Layer 1 bleibt zu 100 % bestehen); fügt einmaligen Format-Primer hinzu; muss unter einem Layer-1-Proxy kombiniert werden. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Cap + Forensik | Nur `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` Tok/Runde, `<0.2ms` Okapi BM25 `k1=1.5, b=0.75`, tiefengestaffelter Schema-Minifier `minify_tool_schema()`, `16KB`-Kappung) + Offline-`token-autopsy` + `3 hooks` | **99,6 %** auf 5-Server-Stack (`99.331 → 387`); **98,62 %** auf 93-Tool-Demo (`28.050 → 387`) | Reine Python-`>=3.11`-Stdlib, 0 externe Abh., AST-geprüft 0 Netzwerkpakete (MIT; PyPI `hardfence v1.1.3`) | Heute nur `stdio` (keine Web UI, kein Remote-HTTP-/OAuth-Proxy); benötigt Python `>=3.11`; harte `16KB`-Kappung (`16.384 B`) statt verlustfreier JSON-Neucodierung. |

### Architektonische Abwägungen im Detail

- **Wenn Sie unter Claude keinerlei lokale Middleware möchten:** Anthropics `defer_loading` ist die sauberste First-Party-Option und bewahrt Prompt-Cache-Grenzen nativ – allerdings liegen die **~85 %** Reduktion hinter der **99 %+**-Faltung von `mcp-diet` auf großen Multi-Server-Stacks, und beim Wechsel zu Cursor oder Codex entfällt der Effekt.
- **Wenn Sie Remote Streamable HTTP oder OAuth benötigen:** Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) (inklusive `--shrinkfit`) und [`mcpproxy-go`](https://docs.mcpproxy.app/) decken entfernte Transporte ab, die `hardfence` und `Terse` auf ihrer reinen `stdio`-Oberfläche bewusst ausschließen.
- **Wenn Sie Sicherheits-Quarantäne für ungeprüfte Community-Server wollen:** [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) kombiniert BM25-Discovery mit Tool-Poisoning-Attack-(TPA-)Quarantäne sowie optionalen Snyk-/Semgrep-/Trivy-SARIF-Scans, während `hardfence` lokal auf `egress-shield`, `atomic-edit-guard` und `slop-gate`-Hooks setzt.
- **Wenn Layer-2-Nutzlasten Ihre Rechnung dominieren:** Schalten Sie [`Terse`](https://github.com/inth3shadows/terse) unter einen Layer-1-Proxy (`mcp-diet`, `mcp-compressor` oder `defer_loading`). Wie die eigene Telemetrie von Terse belegt, sinken MCP-Ergebnis-Tokens um `22,6 %` (`59,1 %` auf GitHub-Listen), was bei stark gecachten Sitzungen nur `0,71 %` der gesamten Claude-Code-Rechnung ausmacht – ein Beleg dafür, dass Sie vor jeder Optimierung zuerst messen sollten, *wo* Ihre Sitzungen tatsächlich Tokens verbrennen.

---

## 60-Sekunden-CLI-Audit & Entscheidungsmatrix

Messen Sie Ihre exakte lokale Konfiguration vor der Installation eines Proxys offline und ohne jeden Netzwerkaufruf:

```bash
# 1. Aktives MCP-Schema-Gewicht pro Server & pro Tool messen (schreibgeschützt, offline)
uvx hardfence mcp-audit

# 2. Sitzungsverbrauch der letzten 7 Tage aufschlüsseln (Schema-Replay vs. Cache-Kollaps vs. Tool-Antworten)
uvx hardfence autopsy --days 7
```

Nutzen Sie zwei konkrete empirische Schwellenwerte für die Ausgabe von `mcp-audit`:
- **Einzelserver-Schwelle (`>5.000 Tokens/Runde`):** Jeder Server von Rang `#1` ([`sentry`](../tools/sentry.md), 90.743) bis `#41` ([`blender`](../tools/blender.md), 5.551) überschreitet bereits in Runde 1 die Marke von `5.000` Tokens und profitiert sofort von verzögertem Nachladen.
- **Stack-Schwelle (`>15.000 Tokens/Runde` oder `>40 Tools`):** Selbst kompakte Server wie [`postgresql`](../tools/postgresql.md) (`1.286`), [`sqlite`](../tools/sqlite.md) (`962`) und [`mysql`](../tools/mysql.md) (`77`) gehören hinter einen gemeinsamen `387`-Token-Multiplex-Proxy, sobald sie neben größeren SaaS- oder Cloud-Brücken laufen – während eine Einzelfaltung von [`mysql`](../tools/mysql.md) *allein* Tokens verliert (`-402,6 %`).

### Szenario-Entscheidungsmatrix

| Ihre betriebliche Anforderung | Empfohlene Architektur | Begründung |
| :--- | :--- | :--- |
| Ausschließlicher Claude-Code- / Anthropic-Messages-API-Stack | **Anthropic Tool Search (`defer_loading: true`)** | Native ~85 % Reduktion ohne zusätzliche Proxy-Prozesse |
| Remote-Streamable-HTTP- / SSE- / OAuth-Server über mehrere IDEs | **Atlassian Labs `mcp-compressor`** | Rust-Kern, `stdio` + HTTP + OAuth + `--shrinkfit` |
| Ungeprüfte Drittanbieter-MCPs mit Bedarf an TPA-Quarantäne & SARIF | **`mcpproxy-go`** | Go-Daemon + BM25 + Tool-Poisoning-Attack-Quarantäne |
| Teamübergreifende Workspace-Trennung mit Browser-Dashboard | **MetaMCP** | Visuelle Web GUI für isolierte Namespaces & Workspaces |
| Große repetitive JSON-Arrays (`github`, `sentry`, Timelines) bei gefaltetem Layer 1 | **Terse** (gestapelt unter einem Layer-1-Proxy) | Verlustfreie `__terse_dict__`/`__terse_table__`-Serialisierung (59,1 % auf GitHub) |
| Air-gapped / abhängigkeitsfreier lokaler `stdio`-Stack + Forensik | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 externe Abh., `387` Tok/Runde Deckel, `16KB`-Schutzgrenze, `autopsy` |

---

## Häufig gestellte Fragen (FAQ)

### 1. Wie viele Tokens verbrauchen 50 gängige MCP-Server, wenn sie gemeinsam eingebunden sind?
Über alle 50 in diesem Datensatz geprüften MCP-Server (`30` lokale Workstation-Messungen und `20` festgeschriebene Extraktionen aus öffentlichen Repositories) exponiert der Gesamtkatalog **2.453 Upstream-Tools** mit insgesamt **1.070.315 Roh-Schema-Tokens pro Runde** (**522.162 Tokens** selbst nach struktureller Bereinigung durch `minify_tool_schema()`). Hinter einem BM25-Lazy-Proxy (`hardfence mcp-diet`) schrumpft die anfängliche Tool-Oberfläche auf **387 Tokens/Runde**.

### 2. Warum zeigt `mysql` bei Einzelfaltung `-402,6 %` Reduktion?
Weil `benborla/mcp-server-mysql` ein einziges `mysql_query`-Tool mit nur **77 Tokens** bereitstellt. Jeder Zwei-Tool-Discovery-Proxy (`mcp_discover` + `mcp_invoke`) bringt einen festen Mikrokernel-Grundbedarf mit (`387` Tokens bei `hardfence mcp-diet`). Das isolierte Einwickeln eines 77-Token-Servers fügt `310` Tokens Zusatzaufwand hinzu (`-402,6 %`). Lazy-Proxys erzeugen erst dann Netto-Einsparungen, wenn die summierten Upstream-Schemas `387` Tokens übersteigen – idealerweise ab `>1.000–5.000+` Tokens oder in Multi-Server-Stacks.

### 3. Löst JSON-Minifizierung den MCP-Schema-Bloat ohne verzögertes Nachladen?
Nein. Über alle 50 Server hinweg reduziert selbst eine aggressive strukturelle Bereinigung (`minify_tool_schema()`) die Roh-Schemas nur von `1.070.315` auf `522.162` Tokens (`-51,2 %`), und bei dichten APIs wie [`notion`](../tools/notion.md) (`23.921 → 22.030`) oder [`docker`](../tools/docker.md) (`3.232 → 3.151`) lassen die Parameterstrukturen kaum Prosa zum Kürzen übrig. Sie stoßen dennoch an Cursors 40-Tool-Limit und OpenAIs 128-Funktionen-Grenze, solange Schemas nicht bei Bedarf nachgeladen werden.

### 4. Welche MCP-Kategorie verbrennt die meisten Tokens pro Runde?
**Browser, Entwicklung & Cloud-Infrastruktur** ist in unserer 50-Server-Prüfung die mit Abstand größte Kategorie und summiert sich über 15 Server (`1.064` Tools) auf **507.596 Roh-Tokens/Runde** – fast die Hälfte (`47,4 %`) des gesamten Datensatzes, angeführt von [`sentry`](../tools/sentry.md) (`90.743`), [`linear`](../tools/linear.md) (`77.477`) und [`cua-driver`](../tools/cua-driver.md) (`63.122`). Die vollständige Aufschlüsselung finden Sie im [Browser-, Dev- & Cloud-MCP-Benchmark](./dev-cloud-mcp-token-benchmark.md).

### 5. Wie kann ich diese Zahlen sicher in meiner eigenen `.mcp.json` reproduzieren?
Führen Sie `uvx hardfence mcp-audit` in Ihrem Terminal aus. Der Befehl prüft konfigurierte lokale `stdio`-Server rein lesend mithilfe von Python-`>=3.11`-Standardbibliotheken ohne ausgehende Netzwerkpakete (`arena/verify_all.py` erzwingt null Netzwerkimporte per AST-Prüfung). Anschließend zeigt `uvx hardfence autopsy --days 7`, ob Schema-Wiederholungen, Cache-Kollapse oder `tools/call`-Antworten Ihre tatsächlichen Kosten treiben.

---

## Navigation & Kategorie-Analysen

- **Kategorie-Übersichten:** [Video- & Kreativ-MCP-Benchmark (12 Tools)](./video-mcp-token-benchmark.md) · [Browser-, Dev- & Cloud-MCP-Benchmark (15 Tools)](./dev-cloud-mcp-token-benchmark.md) · [Datenbank- & Office/SaaS-MCP-Benchmark (23 Tools)](./data-office-mcp-token-benchmark.md)
- **Benchmark-Index:** [Deutscher Benchmark-Index](../index.md) · [English](../../en/roundups/50-mcp-token-benchmark.md) · [简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md)
