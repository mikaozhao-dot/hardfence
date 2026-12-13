[Haupt-Hub](../../index.md) | [llms.txt](./llms.txt) | [Gesamtkatalog (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# hardfence 50+4 MCP-Token-Benchmark-Matrix — Deutscher Index

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 50 MCP-Server (2.453 Upstream-Tools; 1.070.315 Roh-Tokens/Runde; 522.162 minimierte Tokens/Runde; 30 lokale Workstation-Messungen / 20 öffentliche Repository-Schema-Extraktionen). 5-Server-Workstation-Basis: 193 Tools = 99.331 -> 387 Tokens/Runde (-99,6%) über `hardfence mcp-diet`; `comfy-mcp`: 39 Tools ≈ 19.341 Tokens/Runde (Live-Probe v0.10.0: 17.510 Tokens).
>
> **Offenlegung:** Verfasst vom Autor von `hardfence` (MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Fairer Vergleich mit Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP und Terse. Offene Grenzen von `hardfence`: nur `stdio`-Transport, Python `>=3.11`, harte `16KB`-Antwortbegrenzung, keine Web-UI oder Remote-HTTP/OAuth-Proxy. Offline reproduzierbar via `uvx hardfence mcp-audit`.

## 4 Übersichts-Benchmarks

| Slug | Titel des Übersichtsartikels | Umfang |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [Benchmark zum Token-Verbrauch von 50 MCP-Servern: 2.453 Tools, 1.070.315 Roh-Tokens/Runde und 6 Optimierungsarchitekturen im Vergleich](./roundups/50-mcp-token-benchmark.md) | Gesamtübersicht: 50 Server, 193-Tool-Basis & 6 Architekturen im Vergleich |
| `video-mcp-token-benchmark` | [Video- & Kreativ-MCP-Token-Benchmark (12 Server): 686 Tools, 233.353 Tokens/Runde und 6 Optimierungstools im Vergleich](./roundups/video-mcp-token-benchmark.md) | Video & Kreativ-Tools: 12 Server (686 Tools, 233.353 Tokens/Runde) |
| `dev-cloud-mcp-token-benchmark` | [Browser-, Entwicklungs- & Cloud-Infra-MCP-Token-Benchmark (15 Server): 1.064 Tools, 507.596 Tokens/Runde und 6 Optimierungstools im Vergleich](./roundups/dev-cloud-mcp-token-benchmark.md) | Browser, Dev & Cloud: 15 Server (1.064 Tools, 507.596 Tokens/Runde) |
| `data-office-mcp-token-benchmark` | [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark (23 Server): 703 Tools, 329.366 Tokens/Runde und 6 Optimierungstools im Vergleich](./roundups/data-office-mcp-token-benchmark.md) | Datenbanken & Office/SaaS: 23 Server (703 Tools, 329.366 Tokens/Runde) |

## 50 Einzeltool-Detailanalysen

### 1. Video & Kreativ-Tools (12 Server)

| MCP-Server | Detailbericht | Datenquelle | Tools | Roh-Tok/Runde | Minimiert | Gefaltet | Reduktion |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [DaVinci Resolve MCP Token-Benchmark: 37 Multiplexer, 39.780 Tokens pro Runde – und warum statische Minimierung ihn unbrauchbar macht](./tools/davinci-resolve.md) | Lokale Workstation-Messung | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [LibTV MCP Token-Benchmark: 70 Canvas-Tools, 38.413 Tokens pro Runde – und warum `$defs`/`oneOf`-Schemas statischer Minimierung widerstehen](./tools/libtv.md) | Lokale Workstation-Messung | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [ComfyUI MCP (`comfy-mcp`) Token-Benchmark: 39 Tools, ≈ 19.341 Tokens pro Runde und der 109-KB-Ausgabe-Absturz im Upstream](./tools/comfy-mcp.md) | Lokale Workstation-Messung | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [EditRoom MCP Token-Verbrauchs-Benchmark: 44 Tools, flacher Parameter-Wildwuchs & 95,4 % Folding](./tools/editroom.md) | Lokale Workstation-Messung | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [Jianying / CapCut MCP (`jianying-mcp`) Token-Verbrauchs-Benchmark: 20 Tools, Docstring-Dict-Fallen & 94,2 % Folding](./tools/jianying-capcut.md) | Öffentliche Repository-Schema-Extraktion | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Blender MCP (`blender-mcp`) Token-Verbrauchs-Benchmark: 26 offizielle Tools, RST-Doku-Bloat & 93,0 % Folding](./tools/blender.md) | Lokale Workstation-Messung | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Adobe Premiere Pro MCP Token-Benchmark: 283 Tools, 38.042 Tokens und die Suchmodus-Falle](./tools/premiere-pro.md) | Lokale Workstation-Messung | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Adobe After Effects MCP Token-Benchmark: 57 Tools, 22.250 Tokens – und warum Keyframe-Schemas statischer Minimierung widerstehen](./tools/after-effects.md) | Lokale Workstation-Messung | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Final Cut Pro MCP (`fcp-mcp-server`) Token-Benchmark: Warum 15 Multiplex-Tools 9.171 Tokens verbrauchen](./tools/final-cut-pro.md) | Lokale Workstation-Messung | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Unity MCP (`CoplayDev/unity-mcp`) Token-Benchmark: 50 Mega-Tools, 446 `anyOf`-Wrapper & Ebene-2-Szenenfallen](./tools/unity.md) | Öffentliche Repository-Schema-Extraktion | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Unreal Engine MCP (`flopperam/unreal-engine-mcp`) Token-Benchmark: Blueprint-QA-Prosa, prozeduraler Wildwuchs & Graph-Dump-Fallen](./tools/unreal-engine.md) | Öffentliche Repository-Schema-Extraktion | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Figma MCP (`GLips/Figma-Context-MCP`) Token-Benchmark: Warum ein 1.141-Token-Schema auf Ebene 2 dennoch den Kontext sprengt](./tools/figma.md) | Lokale Workstation-Messung | 2 | 1,141 | 541 | 387 | 66.1% |

### 2. Browser, Entwicklung & Cloud-Infrastruktur (15 Server)

| MCP-Server | Detailbericht | Datenquelle | Tools | Roh-Tok/Runde | Minimiert | Gefaltet | Reduktion |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Chrome DevTools MCP Token-Verbrauchs-Benchmark: 33 Tools, 9.165 Tokens pro Runde & die Wirkung im Multi-Server-Stack](./tools/chrome-devtools.md) | Lokale Workstation-Messung | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Playwright MCP (`@playwright/mcp`) Token-Verbrauchs-Benchmark: Knappe Prosa, `anyOf`-Resistenz & Accessibility-Tree-Bloat](./tools/playwright.md) | Lokale Workstation-Messung | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [CUA Driver MCP (`cua-driver`) Token-Verbrauchs-Benchmark: 63 Tools, 63.122 Tokens pro Runde und warum Client-Caches 33,7 % des Schemas verbergen](./tools/cua-driver.md) | Lokale Workstation-Messung | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Firecrawl MCP (`firecrawl-mcp`) Token-Verbrauchs-Benchmark: 39 Tools, 52.954 Tokens pro Runde und warum `outputSchema` 43,2 % von Runde 1 frisst](./tools/firecrawl.md) | Lokale Workstation-Messung | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [GitHub MCP Token-Verbrauchs-Benchmark: Warum 158 Tools 48.589 Tokens pro Runde verbrennen und Schema-Minimierung nur 27,3 % spart](./tools/github.md) | Öffentliche Repository-Schema-Extraktion | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [GitLab MCP Token-Verbrauchs-Benchmark: 14.601 Tokens über 40 Kern-Tools (und warum dynamische Toolsets auf 288 anwachsen)](./tools/gitlab.md) | Lokale Workstation-Messung | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Filesystem MCP Token-Verbrauchs-Benchmark: 5.769 Schema-Tokens (und warum Schicht-2-Datei-Replay Sessions trotzdem sprengt)](./tools/filesystem.md) | Lokale Workstation-Messung | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Sentry MCP Token-Verbrauchs-Benchmark: Warum 79 Tools 90.743 Tokens pro Runde verbrennen (51,1 % sind `outputSchema`)](./tools/sentry.md) | Lokale Workstation-Messung | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Linear MCP Token-Verbrauchs-Benchmark: Warum 198 Tools 77.477 Tokens pro Runde verbrennen & wie man es um 99,5 % senkt](./tools/linear.md) | Lokale Workstation-Messung | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Jira MCP Token-Verbrauchs-Benchmark: 63 Tools, 22.490 Tokens pro Runde und FastMCP-Metadaten-Bloat](./tools/jira.md) | Lokale Workstation-Messung | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Docker MCP Token-Verbrauchs-Benchmark: 19 Tools, 3.232 Tokens pro Runde und warum Schicht-2-Log-Dumps stärker ins Gewicht fallen](./tools/docker.md) | Öffentliche Repository-Schema-Extraktion | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Kubernetes MCP Token-Verbrauchs-Benchmark: 23 Standard-Tools (7.094 Tokens/Runde), optionale Toolsets und API-Objekt-Bloat](./tools/kubernetes.md) | Öffentliche Repository-Schema-Extraktion | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) Token-Verbrauchs-Benchmark: Prompt-Handbuch-Bloat, Monorepo-Wildwuchs & Batch-CLI-Payloads](./tools/aws.md) | Öffentliche Repository-Schema-Extraktion | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Azure MCP (`Azure/azure-mcp`) Token-Verbrauchs-Benchmark: 133 Tools, 40,1 % Boilerplate-Wiederholung & Tool-Limit-Brüche](./tools/azure.md) | Öffentliche Repository-Schema-Extraktion | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token-Verbrauchs-Benchmark: 172 Tools, Schema-getriebener Bloat & Code-Mode-Evolution](./tools/cloudflare.md) | Öffentliche Repository-Schema-Extraktion | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 3. Datenbanken & Data Warehouse (7 Server)

| MCP-Server | Detailbericht | Datenquelle | Tools | Roh-Tok/Runde | Minimiert | Gefaltet | Reduktion |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [PostgreSQL MCP (`crystaldba/postgres-mcp`) Token-Verbrauch-Benchmark & Optimierungsleitfaden](./tools/postgresql.md) | Öffentliche Repository-Schema-Extraktion | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [MySQL MCP (`benborla/mcp-server-mysql`) Token-Verbrauch-Benchmark & ehrliche Negative-Overhead-Analyse](./tools/mysql.md) | Öffentliche Repository-Schema-Extraktion | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [SQLite MCP (`jparkerweb/mcp-sqlite`) Token-Verbrauch-Benchmark & Optimierungsleitfaden](./tools/sqlite.md) | Lokale Workstation-Messung | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Redis MCP (`redis/mcp-redis`) Token-Verbrauch-Benchmark & Optimierungsleitfaden](./tools/redis.md) | Öffentliche Repository-Schema-Extraktion | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [MongoDB MCP (`mongodb-js/mongodb-mcp-server`) Token-Verbrauch-Benchmark & Optimierungsleitfaden](./tools/mongodb.md) | Öffentliche Repository-Schema-Extraktion | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [BigQuery MCP (`googleapis/mcp-toolbox`) Token-Verbrauch-Benchmark & Optimierungsleitfaden](./tools/bigquery.md) | Öffentliche Repository-Schema-Extraktion | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Supabase MCP (`@supabase/mcp-server-supabase`) Token-Verbrauch-Benchmark & Optimierungsleitfaden](./tools/supabase.md) | Lokale Workstation-Messung | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 4. Office, Wissen, SaaS & Automatisierung (16 Server)

| MCP-Server | Detailbericht | Datenquelle | Tools | Roh-Tok/Runde | Minimiert | Gefaltet | Reduktion |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [GBrain MCP Token-Benchmark: 3.471 Raw-Tokens, `parameters`-Schema-Mechanik & die 5-Server-Basis](./tools/gbrain.md) | Lokale Workstation-Messung | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Notion MCP Token-Benchmark: 23.921 Tokens, OpenAPI-`inputSchema`-Dichte & Grenzen der Minimierung](./tools/notion.md) | Lokale Workstation-Messung | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Slack MCP (`korotovsky/slack-mcp-server`) Token-Benchmark: 5.744 Tokens pro Runde & 6 Optimierungstools im Vergleich](./tools/slack.md) | Öffentliche Repository-Schema-Extraktion | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) Token-Benchmark: 14.153 Tokens pro Runde & 18-stufige OpenAPI-Schema-Analyse](./tools/feishu-lark.md) | Lokale Workstation-Messung | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Google Drive MCP Token-Benchmark: 42.764 Tokens, 131-Tool-Bündelung & doppelte Alias-Schemas](./tools/google-drive.md) | Öffentliche Repository-Schema-Extraktion | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Gmail MCP (`taylorwilsdon/google_workspace_mcp`) Token-Benchmark: 14.167 Tokens pro Runde & Pydantic-`anyOf`-Analyse](./tools/gmail.md) | Öffentliche Repository-Schema-Extraktion | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Airtable MCP Token-Benchmark: 5.569 Tokens, 36,2 % `outputSchema`-Metadaten-Overhead & Datensatz-Projektion](./tools/airtable.md) | Lokale Workstation-Messung | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Salesforce MCP (`@tsmztech/mcp-server-salesforce`) Token-Benchmark: 7.351 Tokens pro Runde & Enterprise-SObject-Risiken](./tools/salesforce.md) | Lokale Workstation-Messung | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [HubSpot MCP (`@hubspot/mcp-server`) Token-Benchmark: 11.753 Tokens/Runde im Audit & Risiko unpaginierter Lese-Tools](./tools/hubspot.md) | Lokale Workstation-Messung | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Stripe MCP Token-Benchmark (`@stripe/mcp@0.2.5`): Warum 22 Zahlungs-Tools 6.357 Tokens/Runde kosten & wie man sie um 93,9 % senkt](./tools/stripe.md) | Lokale Workstation-Messung | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Shopify Dev MCP Token-Benchmark (`@shopify/dev-mcp@1.19.6`): Wie 5 Tools 7.459 Tokens/Runde kosten & `learn_shopify_api` 56,4 % ausmacht](./tools/shopify.md) | Lokale Workstation-Messung | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [WordPress MCP Token-Benchmark (`docdyhr/mcp-wordpress`): 73 flache REST-Tools vs. 3-Meta-Tool-Adapter & 96,3 % weniger aus 10.384 Tokens](./tools/wordpress.md) | Öffentliche Repository-Schema-Extraktion | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Home Assistant MCP Token-Benchmark (`homeassistant-ai/ha-mcp`): 87 Tools, 88.301 Tokens/Runde & 403 `anyOf`-Nullable-Blöcke](./tools/home-assistant.md) | Öffentliche Repository-Schema-Extraktion | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Obsidian MCP Token-Benchmark: 2.714 Roh-Tokens, JsonLogic-Prosa-Bloat & Vault-Leitplanken](./tools/obsidian.md) | Lokale Workstation-Messung | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Confluence MCP Token-Benchmark: 13.784 Tokens, FastMCP-Metadatenrauschen & `mcp-compressor` vs. `mcp-diet`](./tools/confluence.md) | Lokale Workstation-Messung | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [n8n MCP Token-Benchmark (`czlonkowski/n8n-mcp`): Workflow-Graph-Schemas, 46 Enums & 97,1 % Reduktion aus 13.530 Tokens](./tools/n8n.md) | Öffentliche Repository-Schema-Extraktion | 29 | 13,530 | 8,989 | 387 | 97.1% |
