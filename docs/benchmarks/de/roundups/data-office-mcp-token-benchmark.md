[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [Deutscher Benchmark-Index](../index.md)

# Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark (23 Server): 703 Tools, 329.366 Tokens/Runde und 6 Optimierungstools im Vergleich

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Datenbank-Konnektoren und Office-/SaaS-Integrationen bilden das ruhige Rückgrat von Enterprise-KI-Agenten – und zeigen zugleich die größte **Token-Dichte-Spanne** im gesamten Model-Context-Protocol-Ökosystem. Über alle **23 Server der Kategorien 3 und 4** aus unserem [50-Server-Gesamtbenchmark](./50-mcp-token-benchmark.md) erreicht der gesamte Fußabdruck **703 Upstream-Tools** und **329.366 Roh-Schema-Tokens pro Runde** (**169.619 Tokens** nach Bereinigung mit `minify_tool_schema()`):

- **Kategorie 3 — Datenbanken & Data Warehouse (7 Server):** **166 Tools**, **57.944 Roh-Tokens/Runde** (**28.957** minimiert), von einem 1-Tool-Wrapper mit `77` Tokens bei [`mysql`](../tools/mysql.md) bis hin zu [`mongodb`](../tools/mongodb.md) mit `34.827` Tokens.
- **Kategorie 4 — Office, Wissen, SaaS & Automatisierung (16 Server):** **537 Tools**, **271.422 Roh-Tokens/Runde** (**140.662** minimiert), von [`obsidian`](../tools/obsidian.md) (`2.714` Tokens) und [`gbrain`](../tools/gbrain.md) (`9` Tools, `3.471` Tokens) bis zu [`home-assistant`](../tools/home-assistant.md) (`88.301` Tokens) und [`google-drive`](../tools/google-drive.md) (`42.764` Tokens).

Diese extreme Spreizung – mehr als **1.146×** zwischen dem leichtesten (`77` Tokens) und dem schwersten (`88.301` Tokens) Server in dieser Übersicht – zeigt, warum pauschale Faustregeln scheitern und warum exaktes Messen vor dem Proxy-Einsatz negative Rendite verhindert.

> **Offenlegung:** Ich bin der Autor von [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Open-Source; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten – Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse – wird fair mit ihren verifizierten Stärken, ehrlichen Kompromissen und primären Repository- bzw. Dokumentationslinks bewertet. Die eigenen Grenzen von `hardfence` – reiner `stdio`-Transport, keine Web UI und kein Remote-HTTP-/OAuth-Proxy, Anforderung von Python `>=3.11` sowie harte `16KB`-Antwortkappung (`16.384 B`) – werden ebenso transparent dokumentiert, und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

---

## Methodik & Datenquelle

Alle Werte werden deterministisch mit `estimate_tokens()` von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) berechnet. Über die **Datenquelle** dieser 23 Server hinweg gilt:
- **12 Server (Lokale Workstation-Messung / `local_measured`)** wurden direkt auf einer macOS-Workstation über Live-`stdio`-Probes (`mcp_probe.probe_server`) oder Antigravity-Workstation-MCP-Schema-Caches gemessen (`2` Datenbank-Server + `10` Office-/SaaS-Server; lokale Home-Verzeichnispfade wurden entfernt).
- **11 Server (Öffentliche Repository-Schema-Extraktion / `public_repo_extracted`)** wurden direkt aus festgeschriebenen GitHub-Repositories oder veröffentlichten npm-Paket-Builds extrahiert (`5` Datenbank-Server + `6` Office-/SaaS-Server).

Beachten Sie, dass [`gbrain`](../tools/gbrain.md) (`9` Tools = `3.471` Tokens/Runde) zudem Teil der festgeschriebenen **5-Server-Workstation-Basis** ist (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502, `gbrain` 9/3.471 → **`193` Tools = `99.331` Tokens/Runde → `387` Tokens/Runde `-99,6 %`**; zuzüglich `comfy-mcp` `39` Tools ≈ `19.341` Tokens/Runde, bei v0.10.0-Live-Telemetrie `17.510` Tokens, insgesamt `232` Tools / `118.672` Tokens/Runde).

---

## Kategorie 3: Datenbank- & Data-Warehouse-MCP-Benchmark (7 Server)

| Rang | Server (`slug`) | Datenquelle | Tools | Roh-Tokens | Ø / Tool | Minimiert | Gefaltet | Reduktion | Schwerste Tools (Roh-Tokens) & Modus-Hinweise |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | Öffentliche Repo-Schema-Extraktion | 49 | 34.827 | 711 | 16.233 | 387 | 98,9 % | `atlas-streams-build` (5.495); `export` (3.590); `explain` (3.578). *Voller 49-Tool-Katalog; ohne Atlas-API-Zugangsdaten registrieren 27 Kern-Tools.* |
| 2 | [`supabase`](../tools/supabase.md) | Lokale Messung | 37 | 10.500 | 284 | 5.215 | 387 | 96,3 % | `create_notebook` (1.414); `query_logs` (808); `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | Öffentliche Repo-Schema-Extraktion | 54 | 8.328 | 154 | 4.262 | 387 | 95,4 % | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | Öffentliche Repo-Schema-Extraktion | 9 | 1.964 | 218 | 1.529 | 387 | 80,3 % | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | Öffentliche Repo-Schema-Extraktion | 8 | 1.286 | 161 | 899 | 387 | 69,9 % | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`; der archivierte 1-Tool-Server `@modelcontextprotocol/server-postgres` misst 42 Tokens.* |
| 6 | [`sqlite`](../tools/sqlite.md) | Lokale Messung | 8 | 962 | 120 | 742 | 387 | 59,8 % | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite`; das offizielle Python-Paket `mcp-server-sqlite==2025.4.25` scheitert unter Python 3.14 / `mcp` 2.x.* |
| 7 | [`mysql`](../tools/mysql.md) | Öffentliche Repo-Schema-Extraktion | 1 | 77 | 77 | 77 | 387 | **-402,6 %** | `mysql_query` (77). *Siehe Gewinnschwellen-Hinweis unten.* |
| **—** | **Kat. 3 Zwischensumme** | **2 Lokal / 5 Repo** | **166** | **57.944** | **349** | **28.957** | **387 / Proxy** | **—** | **`mongodb` allein = 60,1 % aller Datenbank-Schema-Tokens** |

### Ehrliche Gewinnschwellen-Analyse: Warum `mysql` bei Einzelfaltung `-402,6 %` zeigt

Betrachten Sie Zeile `#7` ([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`): Der Server stellt ein einziges `mysql_query`-Tool mit lediglich **77 Roh-Tokens** bereit. Jeder Lazy-Discovery-Proxy bringt einen festen Mikrokernel-Grundbedarf mit (`387` Tokens für `mcp_discover` + `mcp_invoke` bei `hardfence mcp-diet`). Einen 77-Token-Server hinter einem dedizierten 387-Token-Proxy zu verpacken, erhöht den anfänglichen Overhead um **+310 Tokens (`-402,6 %`)**.

Daraus folgen zwei praktische Regeln:
1. **Ein-Tool-SQL-Server niemals isoliert falten.** Lassen Sie `benborla/mcp-server-mysql` (`77` Tokens) oder Anthropics archivierten 1-Tool-Postgres-Server (`42` Tokens) ungefaltet, wenn er allein läuft – oder bündeln Sie ihn in einem **Multi-Server-Multiplex-Stack**, in dem sich der `387`-Token-Proxy bereits über schwerere Nachbarn amortisiert.
2. **Auf Multi-Tool-SQL-Pakete achten:** Im Gegensatz dazu definiert `mysql.yaml` aus `googleapis/mcp-toolbox` **11 typisierte MySQL-Tools** (`execute_sql`, `list_tables` usw.), und voll ausgestattete Datenbank-Plattformen wie [`mongodb`](../tools/mongodb.md) (`34.827` Tokens) oder [`supabase`](../tools/supabase.md) (`10.500` Tokens) überschreiten die Proxy-Gewinnschwelle um das `27×–90×`-Fache.

---

## Kategorie 4: Office-, Wissens-, SaaS- & Automatisierungs-MCP-Benchmark (16 Server)

| Rang | Server (`slug`) | Datenquelle | Tools | Roh-Tokens | Ø / Tool | Minimiert | Gefaltet | Reduktion | Schwerste Tools (Roh-Tokens) & Modus-Hinweise |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | Öffentliche Repo-Schema-Extraktion | 87 | 88.301 | 1.015 | 30.336 | 387 | 99,6 % | `ha_manage_backup` (4.208); `ha_manage_app` (3.585); `ha_get_logs` (3.146). *Standard `ENABLE_TOOL_SEARCH=false`; `=true` aktiviert integriertes `/catalog/search`.* |
| 2 | [`google-drive`](../tools/google-drive.md) | Öffentliche Repo-Schema-Extraktion | 131 | 42.764 | 326 | 29.624 | 387 | 99,1 % | `applyParagraphStyle` (1.863); `formatGoogleDocParagraph` (1.793); `styleDocTable` (1.433). *Bündelt Drive, Docs, Sheets, Slides, Calendar & Admin-Tools.* |
| 3 | [`notion`](../tools/notion.md) | Lokale Messung | 24 | 23.921 | 997 | 22.030 | 387 | 98,4 % | `API-update-page-markdown` (1.794); `API-post-search` (1.459); `API-patch-page` (1.215) |
| 4 | [`gmail`](../tools/gmail.md) | Öffentliche Repo-Schema-Extraktion | 14 | 14.167 | 1.012 | 3.890 | 387 | 97,3 % | `draft_gmail_message` (3.899); `send_gmail_message` (3.601); `get_gmail_message_content` (1.395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | Lokale Messung | 19 | 14.153 | 745 | 6.190 | 387 | 97,3 % | `im_v1_chat_create` (2.299); `bitable_v1_appTable_create` (2.142); `im_v1_message_create` (1.262). *Standard-Preset 19; `-t preset.all` exponiert 100+ Tools.* |
| 6 | [`confluence`](../tools/confluence.md) | Lokale Messung | 35 | 13.784 | 394 | 6.345 | 387 | 97,2 % | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`sooperset/mcp-atlassian` nur für Confluence.* |
| 7 | [`n8n`](../tools/n8n.md) | Öffentliche Repo-Schema-Extraktion | 29 | 13.530 | 467 | 8.989 | 387 | 97,1 % | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | Lokale Messung | 21 | 11.753 | 560 | 5.037 | 387 | 96,7 % | `hubspot-search-objects` (1.252); `hubspot-create-property` (1.180); `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | Öffentliche Repo-Schema-Extraktion | 73 | 10.384 | 142 | 8.623 | 387 | 96,3 % | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73) gegenüber offiziellem `WordPress/mcp-adapter` (3 Meta-Tools).* |
| 10 | [`shopify`](../tools/shopify.md) | Lokale Messung | 5 | 7.459 | 1.492 | 1.764 | 387 | 94,8 % | `learn_shopify_api` (4.209); `validate` (1.167); `feedback` (1.006). *Höchster Durchschnitt pro Tool (1.492 Tokens) unter allen 50 Servern.* |
| 11 | [`salesforce`](../tools/salesforce.md) | Lokale Messung | 15 | 7.351 | 490 | 3.685 | 387 | 94,7 % | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | Lokale Messung | 22 | 6.357 | 289 | 3.031 | 387 | 93,9 % | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` wechselte zu gehostetem `mcp.stripe.com`.* |
| 13 | [`slack`](../tools/slack.md) | Öffentliche Repo-Schema-Extraktion | 22 | 5.744 | 261 | 3.693 | 387 | 93,3 % | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | Lokale Messung | 16 | 5.569 | 348 | 2.541 | 387 | 93,1 % | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | Lokale Messung | 9 | 3.471 | 386 | 3.095 | 387 | 88,9 % | `remember` (736); `context_pack` (632); `recall` (613). *Teil der 5-Server-Workstation-Basis.* |
| 16 | [`obsidian`](../tools/obsidian.md) | Lokale Messung | 15 | 2.714 | 181 | 1.789 | 387 | 85,7 % | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| **—** | **Kat. 4 Zwischensumme** | **10 Lokal / 6 Repo** | **537** | **271.422** | **505** | **140.662** | **387 / Proxy** | **—** | **Kombiniert Kat. 3+4 = 23 Server, 703 Tools, 329.366 Roh-Tokens (169.619 minimiert)** |

### Zentrale Muster über Daten- & Office-MCPs hinweg

1. **Wenige Tools ≠ kleine Token-Rechnung:** [`shopify`](../tools/shopify.md) (`@shopify/dev-mcp`) registriert nur **5 Tools**, verbrennt aber **7.459 Tokens (`1.492` Tokens pro Tool)** – angeführt von `learn_shopify_api` (`4.209` Tokens), dem höchsten Durchschnitt pro Tool über alle 50 Server. [`gmail`](../tools/gmail.md) (`14` Tools, `14.167` Tokens) kommt auf `1.012` Tokens pro Tool, weil `draft_gmail_message` (`3.899`) und `send_gmail_message` (`3.601`) umfangreiche HTML-/MIME-Leitfäden einbetten.
2. **Suite-Bündler vs. fokussierte Einzel-App-Server:** [`google-drive`](../tools/google-drive.md) (`piotr-agier/google-drive-mcp`) packt Drive, Docs, Sheets, Slides, Calendar und Multi-Account-Admin in **131 Tools (`42.764` Tokens)** und überschreitet damit sowohl Cursors 40-Tool- als auch OpenAIs 128-Funktionen-Limit. Gleichzeitig steht [`wordpress`](../tools/wordpress.md) (`docdyhr/mcp-wordpress`, `73` Tools, `10.384` Tokens) im starken Kontrast zum offiziellen `WordPress/mcp-adapter`, der Vorab-Bloat über 3 Discovery-Meta-Tools vermeidet.
3. **Layer-2-Risiko (`tools/call`) ist bei SaaS & Datenbanken extrem:** Das Abfragen einer ungefilterten MongoDB-Collection, das Dumpen eines 500-Zeilen-Bereichs aus Airtable/Google Sheets oder das Lesen langer Gmail-/Slack-/Confluence-Threads injiziert gewaltige JSON- oder HTML-Nutzlasten in den Verlauf – die in jeder Folgerunde wiederholt werden.

---

## 6 MCP-Lösungen zur Token-Reduktion im fairen Vergleich

| Lösung | Primärziel | Transport & Clients | Verifizierte Einsparung | Laufzeit & Lizenz | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Managed API & Claude Code | **~85 %** vorab ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Serverseitiges Regex/BM25 (`defer_loading: true`) (Proprietär) | Herstellerbindung an Claude API & Claude Code; nicht übertragbar auf Cursor/Codex/Antigravity; keine Layer-2-Antwortkompression. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; jeder MCP-Client | **70 %–97 %** weniger Vorab-Schemas | Kompilierter Rust-Kern + Python (`mcp-compressor==0.40.3`) / TS-Bindings (Apache-2.0) | Kompilierte native Binary-Abhängigkeiten; unverzichtbar bei gehosteten OAuth-SaaS-Servern (`mcp.stripe.com`, Confluence Cloud), aber ohne Offline-Sitzungs-`autopsy`. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | `stdio`, `streamable-http`, `sse`; jeder MCP-Client | Hohe BM25-Vorab-Reduktion; umgeht 40/128-Limits | Kompilierter Go-Daemon + Web UI + TPA-Quarantäne (MIT) | Daemon + Quarantäne-Freigaben bringen Zusatzgewicht für einfache lokale DB-/Notiz-Setups; keine verlustfreie Layer-2-JSON-Kompression. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Workspace-Isolation | `stdio`, `streamable-http`, `sse`; jeder MCP-Client | Abhängig von manueller Workspace-Trennung | Docker Compose + Node.js + DB + Web GUI (MIT) | Tools innerhalb eines aktiven `"Data & CRM"`-Workspace laden weiter voll; Docker-/DB-Footprint; Upstream-README meldet Wartungsverzögerungen. |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Transparenter `stdio`-Proxy | **59,1 %** bei GitHub-Payloads; **40 %–80 %+** bei verbosem JSON; **22,6 %** bei MCP-Resultaten (0,71 % Gesamtrechnung) | Python `terse-mcp==0.52.2` per verlustfreiem `__terse_dict__` + `__terse_table__` (MIT) | Faltet keine anfänglichen `tools/list`-Schemas (`home-assistant` `88.301` oder `google-drive` `42.764` bleiben allein unangetastet); fügt Format-Primer hinzu; erfordert Layer-1-Proxy darüber. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `16KB`-Cap + Audit | Nur `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6 %** auf 5-Server-Stack (`99.331 → 387`); **98,62 %** auf 93-Tool-Demo (`28.050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` Tok/Runde) + `token-autopsy`; reine Python-`>=3.11`-Stdlib, 0 Abh., AST null Netzwerk (MIT; PyPI `hardfence v1.1.3`) | Heute nur `stdio` (keine Web UI, kein Remote-HTTP-/OAuth-Proxy – kann gehostetes `mcp.stripe.com` nicht direkt proxien); Python `>=3.11`; harte `16KB`-Kappung (`16.384 B`) statt verlustfreier JSON-Neucodierung. |

Dokumentationslinks: [Anthropic Tool Search Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` Docs](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` Docs](https://docs.mcpproxy.app/) · [MetaMCP Docs](https://docs.metamcp.com) · [Terse Repo](https://github.com/inth3shadows/terse) · [`hardfence` Repo](https://github.com/mikaozhao-dot/hardfence).

---

## 60-Sekunden-CLI-Audit & Entscheidungsmatrix

```bash
# 1. Aktiven Schema-Footprint von DB/Office/SaaS offline messen
uvx hardfence mcp-audit

# 2. Prüfen, ob Schema-Replay oder riesige DB-/SaaS-Abfragen Ihre 7-Tage-Rechnung treiben
uvx hardfence autopsy --days 7
```

- **Einzelfaltung bei `<400`-Token-Ein-Tool-Servern überspringen:** Dazu zählen [`mysql`](../tools/mysql.md) (`77` Tokens) oder 1-Tool-Postgres (`42` Tokens); falten Sie diese erst im Verbund eines Multi-Server-Stacks.
- **Wählen Sie Atlassian Labs `mcp-compressor`**, wenn Ihr Office-/SaaS-Stack auf Remote-**Streamable-HTTP-/OAuth**-Endpunkte setzt (etwa Hosted Stripe `0.3.x` oder Atlassian Cloud).
- **Wählen Sie `mcpproxy-go`**, wenn Sie lokale Datenbanken + Drittanbieter-SaaS-Server samt TPA-Quarantäne und SARIF-Prüfungen aggregieren.
- **Wählen Sie MetaMCP**, wenn Teams eine GUI-gestützte Workspace-Trennung (`Finance & CRM` vs. `Read-Only Analytics`) mit Tool-Toggles benötigen.
- **Stapeln Sie Terse unterhalb eines Layer-1-Proxys**, wenn SQL-/MongoDB-/Airtable-/Sheets-Abfragen große repetitive Zeilen-Arrays zurückliefern, die verlustfrei komprimiert (`40 %–80 %+`) statt bei `16KB` gekappt werden sollen.
- **Wählen Sie `hardfence` (`mcp-diet` + `token-autopsy`)** für lokale `stdio`-Stacks (`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`), die abhängigkeitsfreie `387`-Token-Faltung, einen `16KB`-Schutzschalter gegen ausufernde Abfragen und Offline-Kostenforensik brauchen.

---

## Häufig gestellte Fragen (FAQ)

### 1. Wann spart ein Datenbank-MCP-Server hinter einem Faltungs-Proxy tatsächlich Tokens?
Nur dann, wenn sein Roh-Schema-Volumen die Mikrokernel-Kosten des Proxys übersteigt (`387` Tokens bei `hardfence mcp-diet`) oder wenn er sich einen Proxy mit weiteren Servern teilt. [`mongodb`](../tools/mongodb.md) (`34.827 → 387`, `-98,9 %`), [`supabase`](../tools/supabase.md) (`10.500 → 387`, `-96,3 %`) und [`redis`](../tools/redis.md) (`8.328 → 387`, `-95,4 %`) sparen selbst isoliert massiv; [`mysql`](../tools/mysql.md) (`77` Tokens) verliert bei Einzelfaltung Tokens (`-402,6 %`).

### 2. Wie lassen sich `home-assistant` (`88.301` Tokens) oder `feishu-lark` (`14.153` → `100+` Tools) ohne Proxy reduzieren?
Beide Server bieten integrierte Flags: `ha-mcp` unterstützt `ENABLE_TOOL_SEARCH=true` (`/catalog/search`), um nicht alle `87` Schemas vorab zu laden, während `@larksuiteoapi/lark-mcp` standardmäßig auf ein `19`-Tool-Preset beschränkt bleibt, sofern Sie nicht `-t preset.all` übergeben. Bei mehreren parallelen Servern empfiehlt sich dennoch ein gemeinsamer Layer-1-Proxy mit `387`-Token-Oberfläche.

### 3. Warum behält `notion` selbst nach struktureller Bereinigung 22.030 Tokens?
[`notion`](../tools/notion.md) (`@notionhq/notion-mcp-server`, `24` Tools, `23.921` Roh-Tokens) bezieht den Großteil seines Gewichts aus tief verschachtelten Block-, Property- und Rich-Text-JSON-Schema-Bäumen (`API-update-page-markdown` `1.794` roh / `1.330` nach `minify_tool_schema()`), nicht aus langer Prosa – weshalb verzögertes Nachladen für echte Einsparungen zwingend ist.

### 4. Was hat sich bei `@stripe/mcp` und `mcp-server-sqlite` in der Kompatibilität geändert?
`@stripe/mcp@0.2.5 --tools=all` ist das letzte lokale `stdio`-Release (`22` Tools, `6.357` Tokens); `@stripe/mcp@0.3.x` verlagerte die Definitionen auf gehostetes `https://mcp.stripe.com` (was HTTP-/OAuth-Unterstützung wie bei `mcp-compressor` oder `mcpproxy-go` voraussetzt). Bei SQLite läuft `jparkerweb/mcp-sqlite` (`8` Tools, `962` Tokens) sauber, während das ältere offizielle Python-Paket `mcp-server-sqlite==2025.4.25` unter Python 3.14 / `mcp` 2.x abstürzt.

### 5. Wo finde ich die Einzelbenchmarks für alle 23 Server der Kategorien 3 und 4?
Klicken Sie auf einen beliebigen Slug-Link in den Datenbank- oder Office-/SaaS-Tabellen oben – etwa [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md) oder [`gbrain`](../tools/gbrain.md) – oder kehren Sie zum [50-Server-Gesamtbenchmark](./50-mcp-token-benchmark.md) und zum [Deutschen Benchmark-Index](../index.md) zurück.
