[Accueil racine](../../index.md) | [llms.txt](./llms.txt) | [Catalogue complet (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# Matrice de benchmarks de jetons MCP hardfence 50+4 — Index français

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 50 serveurs MCP (2 453 outils en amont ; 1 070 315 jetons bruts par tour ; 522 162 jetons minifiés ; 30 mesures locales sur poste / 20 extractions de schémas de dépôts publics). Base de 5 serveurs résidents : 193 outils = 99 331 -> 387 jetons/tour (-99,6 %) via `hardfence mcp-diet` ; `comfy-mcp` : 39 outils ≈ 19 341 jetons/tour (sonde locale v0.10.0 : 17 510 jetons).
>
> **Divulgation :** Rédigé par l'auteur de `hardfence` (licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Comparatif équitable incluant Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse. Limites documentées de `hardfence` : transport `stdio` uniquement, Python `>=3.11`, troncature stricte à `16KB`, pas d'interface Web ni de proxy HTTP/OAuth distant. Reproductible hors ligne via `uvx hardfence mcp-audit`.

## 4 synthèses comparatives

| Slug | Titre de la synthèse | Périmètre |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [Benchmark de consommation de jetons sur 50 serveurs MCP : 2 453 outils, 1 070 315 jetons bruts par tour et comparatif de 6 architectures d'optimisation](./roundups/50-mcp-token-benchmark.md) | Synthèse principale : 50 serveurs, base de 193 outils et 6 architectures |
| `video-mcp-token-benchmark` | [Benchmark de consommation de jetons MCP Vidéo et création (12 serveurs) : 686 outils, 233 353 jetons par tour et comparatif de 6 outils d'optimisation](./roundups/video-mcp-token-benchmark.md) | Vidéo et création : 12 serveurs (686 outils, 233 353 jetons/tour) |
| `dev-cloud-mcp-token-benchmark` | [Benchmark de consommation de jetons MCP Navigateur, Dev et Cloud (15 serveurs) : 1 064 outils, 507 596 jetons par tour et comparatif de 6 outils d'optimisation](./roundups/dev-cloud-mcp-token-benchmark.md) | Navigateur, Dev et Cloud : 15 serveurs (1 064 outils, 507 596 jetons/tour) |
| `data-office-mcp-token-benchmark` | [Benchmark de consommation de jetons MCP Bases de données, connaissances et Bureautique/SaaS (23 serveurs) : 703 outils, 329 366 jetons par tour et comparatif de 6 outils d'optimisation](./roundups/data-office-mcp-token-benchmark.md) | Bases de données et Bureautique/SaaS : 23 serveurs (703 outils, 329 366 jetons/tour) |

## 50 analyses détaillées par outil

### 1. Vidéo et création (12 serveurs)

| Serveur MCP | Article détaillé | Provenance | Outils | Jetons bruts/tour | Minifiés | Repliés | Réduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [Benchmark de consommation de jetons DaVinci Resolve MCP : 37 multiplexeurs, 39 780 jetons par tour et pourquoi la minification statique le casse](./tools/davinci-resolve.md) | Mesure locale sur poste | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [Benchmark de consommation de jetons LibTV MCP : 70 outils canevas, 38 413 jetons par tour et pourquoi les schémas `$defs`/`oneOf` résistent à la minification statique](./tools/libtv.md) | Mesure locale sur poste | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [Benchmark de consommation de jetons ComfyUI MCP (`comfy-mcp`) : 39 outils, ≈ 19 341 jetons par tour et le plantage amont à 109 KB](./tools/comfy-mcp.md) | Mesure locale sur poste | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [Benchmark de consommation de jetons EditRoom MCP : 44 outils, prolifération de paramètres plats et repli à 95,4 %](./tools/editroom.md) | Mesure locale sur poste | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [Benchmark de consommation de jetons Jianying / CapCut MCP (`jianying-mcp`) : 20 outils, pièges de dictionnaires en docstring et repli à 94,2 %](./tools/jianying-capcut.md) | Extraction de schéma de dépôt public | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Benchmark de consommation de jetons Blender MCP (`blender-mcp`) : 26 outils officiels, gonflement des docs RST et repli à 93,0 %](./tools/blender.md) | Mesure locale sur poste | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Benchmark de consommation de jetons Adobe Premiere Pro MCP : 283 outils, 38 042 jetons et le piège du mode recherche](./tools/premiere-pro.md) | Mesure locale sur poste | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Benchmark de consommation de jetons Adobe After Effects MCP : 57 outils, 22 250 jetons et pourquoi les schémas d'images clés résistent à la minification](./tools/after-effects.md) | Mesure locale sur poste | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Benchmark de consommation de jetons Final Cut Pro MCP (`fcp-mcp-server`) : pourquoi 15 outils multiplexés consomment 9 171 jetons](./tools/final-cut-pro.md) | Mesure locale sur poste | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Benchmark de jetons Unity MCP (`CoplayDev/unity-mcp`) : 50 méga-outils, 446 enveloppes `anyOf` et pièges de couche 2](./tools/unity.md) | Extraction de schéma de dépôt public | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Benchmark de jetons Unreal Engine MCP (`flopperam/unreal-engine-mcp`) : prose QA Blueprint, prolifération procédurale et pièges de vidage de graphe](./tools/unreal-engine.md) | Extraction de schéma de dépôt public | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Benchmark de jetons Figma MCP (`GLips/Figma-Context-MCP`) : pourquoi un schéma de 1 141 jetons sature tout de même le contexte en couche 2](./tools/figma.md) | Mesure locale sur poste | 2 | 1,141 | 541 | 387 | 66.1% |

### 2. Navigateur, développement et cloud (15 serveurs)

| Serveur MCP | Article détaillé | Provenance | Outils | Jetons bruts/tour | Minifiés | Repliés | Réduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Benchmark de consommation de jetons Chrome DevTools MCP : 33 outils, 9 165 jetons par tour et effet cumulatif en pile multi-serveurs](./tools/chrome-devtools.md) | Mesure locale sur poste | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Benchmark de consommation de jetons Playwright MCP (`@playwright/mcp`) : prose sobre, résistance `anyOf` et surcharge d'arbre d'accessibilité](./tools/playwright.md) | Mesure locale sur poste | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [Benchmark de consommation de jetons CUA Driver MCP (`cua-driver`) : 63 outils, 63 122 jetons par tour et pourquoi les caches clients masquent 33,7 % du schéma](./tools/cua-driver.md) | Mesure locale sur poste | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Benchmark de consommation de jetons Firecrawl MCP (`firecrawl-mcp`) : 39 outils, 52 954 jetons par tour et pourquoi `outputSchema` absorbe 43,2 % du tour 1](./tools/firecrawl.md) | Mesure locale sur poste | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [Benchmark de coût en jetons GitHub MCP : pourquoi 158 outils consomment 48 589 jetons par tour et pourquoi la minification de schéma ne réduit que de 27,3 %](./tools/github.md) | Extraction de schéma de dépôt public | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [Benchmark de coût en jetons GitLab MCP : 14 601 jetons sur 40 outils de base (et pourquoi les jeux d'outils dynamiques s'étendent à 288)](./tools/gitlab.md) | Mesure locale sur poste | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Benchmark de coût en jetons Filesystem MCP : 5 769 jetons de schéma (et pourquoi le rejeu de fichiers en couche 2 fait encore exploser les sessions)](./tools/filesystem.md) | Mesure locale sur poste | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Benchmark de coût en jetons Sentry MCP : pourquoi 79 outils consomment 90 743 jetons par tour (51,1 % provient d'`outputSchema`)](./tools/sentry.md) | Mesure locale sur poste | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Benchmark de coût en jetons Linear MCP : pourquoi 198 outils consomment 77 477 jetons par tour et comment réduire de 99,5 %](./tools/linear.md) | Mesure locale sur poste | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Benchmark de coût en jetons Jira MCP : 63 outils, 22 490 jetons par tour et surcharge de métadonnées FastMCP](./tools/jira.md) | Mesure locale sur poste | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Benchmark de coût en jetons Docker MCP : 19 outils, 3 232 jetons par tour et pourquoi les vidages de journaux en couche 2 comptent davantage](./tools/docker.md) | Extraction de schéma de dépôt public | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Benchmark du coût en tokens de Kubernetes MCP (`containers/kubernetes-mcp-server`) : 23 outils par défaut (7 094 tok/tour), toolsets optionnels et gonflement des objets API](./tools/kubernetes.md) | Extraction de schéma de dépôt public | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [Benchmark du coût en tokens d'AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) : inflation de manuels dans les prompts, étalement du monorepo et charges CLI par lots](./tools/aws.md) | Extraction de schéma de dépôt public | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Benchmark du coût en tokens d'Azure MCP (`Azure/azure-mcp`) : 133 outils, 40,1 % de texte standard répété et dépassement des plafonds clients](./tools/azure.md) | Extraction de schéma de dépôt public | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Benchmark du coût en tokens de Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) : 172 outils, gonflement piloté par le schéma et évolution vers Code Mode](./tools/cloudflare.md) | Extraction de schéma de dépôt public | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 3. Bases de données et entrepôts (7 serveurs)

| Serveur MCP | Article détaillé | Provenance | Outils | Jetons bruts/tour | Minifiés | Repliés | Réduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [Benchmark du coût en tokens et guide d'optimisation de PostgreSQL MCP (`crystaldba/postgres-mcp`)](./tools/postgresql.md) | Extraction de schéma de dépôt public | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [Benchmark du coût en tokens de MySQL MCP (`benborla/mcp-server-mysql`) et analyse honnête du surcoût négatif](./tools/mysql.md) | Extraction de schéma de dépôt public | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [Benchmark du coût en tokens et guide d'optimisation de SQLite MCP (`jparkerweb/mcp-sqlite`)](./tools/sqlite.md) | Mesure locale sur poste | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Benchmark du coût en tokens et guide d'optimisation de Redis MCP (`redis/mcp-redis`)](./tools/redis.md) | Extraction de schéma de dépôt public | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [Benchmark du coût en tokens et guide d'optimisation de MongoDB MCP (`mongodb-js/mongodb-mcp-server`)](./tools/mongodb.md) | Extraction de schéma de dépôt public | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [Benchmark du coût en tokens et guide d'optimisation de BigQuery MCP (`googleapis/mcp-toolbox`)](./tools/bigquery.md) | Extraction de schéma de dépôt public | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Benchmark du coût en tokens et guide d'optimisation de Supabase MCP (`@supabase/mcp-server-supabase`)](./tools/supabase.md) | Mesure locale sur poste | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 4. Bureautique, connaissances, SaaS et automatisation (16 serveurs)

| Serveur MCP | Article détaillé | Provenance | Outils | Jetons bruts/tour | Minifiés | Repliés | Réduction |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [Benchmark des tokens de GBrain MCP : 3 471 tokens bruts, mécanique du schéma `parameters` et référence à 5 serveurs](./tools/gbrain.md) | Mesure locale sur poste | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Benchmark des tokens de Notion MCP : 23 921 tokens, densité OpenAPI `inputSchema` et limites de la minification](./tools/notion.md) | Mesure locale sur poste | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Benchmark Token de Slack MCP (`korotovsky/slack-mcp-server`) : Audit de schéma à 5 744 tokens/tour et comparatif de 6 outils d'optimisation](./tools/slack.md) | Extraction de schéma de dépôt public | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [Benchmark Token de Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) : Audit du préréglage à 14 153 tokens/tour et analyse OpenAPI de profondeur 18](./tools/feishu-lark.md) | Mesure locale sur poste | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Benchmark Token de Google Drive MCP : 42 764 tokens, prolifération d'un bundle de 131 outils et schémas d'alias dupliqués](./tools/google-drive.md) | Extraction de schéma de dépôt public | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Benchmark Token de Gmail MCP (`taylorwilsdon/google_workspace_mcp`) : Audit à 14 167 tokens/tour et analyse Pydantic `anyOf`](./tools/gmail.md) | Extraction de schéma de dépôt public | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Benchmark Token d'Airtable MCP : 5 569 tokens, 36,2 % de surcharge de métadonnées `outputSchema` et projection d'enregistrements](./tools/airtable.md) | Mesure locale sur poste | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Benchmark Token de Salesforce MCP (`@tsmztech/mcp-server-salesforce`) : Audit à 7 351 tokens/tour et risques des charges utiles SObject d'entreprise](./tools/salesforce.md) | Mesure locale sur poste | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [Benchmark Token de HubSpot MCP (`@hubspot/mcp-server`) : Audit à 11 753 tokens/tour et risque des lectures sans pagination](./tools/hubspot.md) | Mesure locale sur poste | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Benchmark Token de Stripe MCP (`@stripe/mcp@0.2.5`) : Pourquoi 22 outils de paiement coûtent 6 357 tokens/tour et comment les réduire de 93,9 %](./tools/stripe.md) | Mesure locale sur poste | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Benchmark Token de Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`) : Comment 5 outils brûlent 7 459 tokens/tour et pourquoi `learn_shopify_api` représente 56,4 % de la facture](./tools/shopify.md) | Mesure locale sur poste | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [Benchmark Token de WordPress MCP (`docdyhr/mcp-wordpress`) : 73 outils REST plats contre adaptateurs à 3 méta-outils et comment réduire 10 384 tokens de 96,3 %](./tools/wordpress.md) | Extraction de schéma de dépôt public | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Benchmark Token de Home Assistant MCP (`homeassistant-ai/ha-mcp`) : 87 outils, 88 301 tokens/tour et 403 blocs nullables `anyOf`](./tools/home-assistant.md) | Extraction de schéma de dépôt public | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Benchmark Token d'Obsidian MCP : 2 714 tokens bruts, gonflement en prose JsonLogic et garde-fous de coffre](./tools/obsidian.md) | Mesure locale sur poste | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Benchmark Token de Confluence MCP : 13 784 tokens, bruit de métadonnées FastMCP et `mcp-compressor` vs `mcp-diet`](./tools/confluence.md) | Mesure locale sur poste | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [Benchmark Token de n8n MCP (`czlonkowski/n8n-mcp`) : Schémas de graphes de workflows, 46 énumérations et réduction de 13 530 tokens de 97,1 %](./tools/n8n.md) | Extraction de schéma de dépôt public | 29 | 13,530 | 8,989 | 387 | 97.1% |
