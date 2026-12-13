[English](../../en/roundups/50-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons sur 50 serveurs MCP : 2 453 outils, 1 070 315 jetons bruts par tour et comparatif de 6 architectures d'optimisation

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Connecter des serveurs Model Context Protocol (MCP) à Claude Code, Cursor, Codex CLI ou Antigravity transforme un LLM en opérateur capable de piloter des timelines vidéo, des plans de contrôle cloud, des tableaux de bord d'observabilité, des bases de données et des API SaaS d'entreprise. Cela injecte également une taxe silencieuse et récurrente de jetons d'entrée à chaque tour de conversation. Chaque client MCP interroge `tools/list` au démarrage et place l'intégralité du tableau de schémas JSON dans le préfixe système du modèle — bien avant que l'utilisateur ne rédige une requête ou n'ouvre un fichier.

Pour quantifier cette taxe de manière empirique plutôt que de s'en remettre à des estimations approximatives, nous avons audité **50 serveurs MCP réels** répartis sur quatre domaines opérationnels : **Vidéo et création (12)**, **Navigateur, développement et infrastructure cloud (15)**, **Bases de données et entrepôts de données (7)** et **Bureautique, base de connaissances, SaaS et automatisation (16)**. Ensemble, ces 50 serveurs exposent **2 453 outils amont** consommant **1 070 315 jetons de schéma bruts par tour** (**522 162 jetons** même après minification structurelle JSON). Lorsqu'ils sont routés derrière un micronoyau déterministe de découverte paresseuse à deux outils (`hardfence mcp-diet`), le surcoût initial par serveur tombe à un plafond fixe de **387 jetons par tour**.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Méthodologie et frontière de provenance des données

Chaque chiffre de ce benchmark a été calculé de façon déterministe à partir des définitions JSON `tools/list` capturées, au moyen de l'estimateur sans dépendance de `hardfence` (`schema_minifier.py`, `estimate_tokens()`) :

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

Ici, `utf8_bytes` correspond à la longueur en octets UTF-8 sérialisée du nom, de la description et des paramètres JSON Schema de l'outil, et `punct_count` compte les caractères de ponctuation structurels JSON (`{}[]:,"`). La minification structurelle est mesurée via `minify_tool_schema()`, qui supprime les descriptions en prose verbeuses, les clés de métadonnées et les indications d'enveloppe redondantes tout en préservant les noms de champs requis, les types et les formes de paramètres superficielles.

Pour maintenir une provenance empirique stricte, les 50 entrées sont réparties en deux niveaux de preuve clairement étiquetés :

1. **Mesure locale sur poste (`local_measured` — 30 serveurs) :** Capturée directement depuis des processus serveur MCP `stdio` actifs sur un poste de production macOS (`mcp_probe.probe_server`) ou depuis des caches de schémas MCP persistés sur poste Antigravity. Les préfixes de répertoires personnels locaux sont omis par hygiène et remplacés par des identifiants génériques de sonde ou de cache.
2. **Extraction de schéma de dépôt public (`public_repo_extracted` — 20 serveurs) :** Extraite directement depuis des commits GitHub amont figés, des fichiers officiels de snapshots d'outils ou des paquets npm publiés lorsqu'un démon local, un identifiant SaaS cloud ou un environnement bureautique n'était pas disponible. Les SHA de commit exacts et les chemins de fichiers sources sont documentés dans chaque fiche d'outil individuelle.

### Vue d'ensemble par catégorie et répartition transversale

| Synthèse par catégorie | Serveurs (`Mesure locale` / `Dépôt`) | Outils amont | Jetons bruts par tour | Jetons minifiés | Proxy replié (`mcp-diet`) | Serveur le plus lourd de la catégorie |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [Vidéo et création](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233 353 | 123 668 | 387 / proxy | [`davinci-resolve`](../tools/davinci-resolve.md) (37 outils, 39 780) |
| [Navigateur, développement et cloud](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1 064 | 507 596 | 228 875 | 387 / proxy | [`sentry`](../tools/sentry.md) (90 743) |
| [Bases de données et entrepôts de données](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57 944 | 28 957 | 387 / proxy | [`mongodb`](../tools/mongodb.md) (34 827) |
| [Bureautique, connaissances, SaaS et automatisation](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271 422 | 140 662 | 387 / proxy | [`home-assistant`](../tools/home-assistant.md) (88 301) |
| **Total des 50 serveurs évalués** | **50 (30 / 20)** | **2 453** | **1 070 315** | **522 162** | **387 / pile** | **`sentry` (90 743)** |

Trois constats structurels ressortent immédiatement des chiffres agrégés :

- **Le développement/cloud et le SaaS dominent le volume de schémas :** La catégorie 2 (`507 596` jetons, `47,4 %` du total) et la catégorie 4 (`271 422` jetons, `25,4 %`) s'additionnent à la catégorie 1 (`233 353` jetons, `21,8 %`) pour générer **94,6 %** de tout le poids initial des schémas.
- **La minification seule n'économise qu'environ 51 % :** Supprimer la prose et les métadonnées réduit le catalogue de 50 serveurs de `1 070 315` à `522 162` jetons (`-51,2 %`). Cela laisse encore plus d'un demi-million de jetons de schémas JSON statiques — soit plus de 2,5× une fenêtre de contexte de 200k.
- **Les plafonds stricts des clients déclenchent bien avant les limites de contexte :** Cinq serveurs de cette étude dépassent à eux seuls le **plafond de 40 outils de Cursor** dans de larges proportions ([`premiere-pro`](../tools/premiere-pro.md) à 283, [`linear`](../tools/linear.md) à 198, [`cloudflare`](../tools/cloudflare.md) à 172, [`github`](../tools/github.md) à 158, [`azure`](../tools/azure.md) à 133), et ces mêmes 5 serveurs franchissent aussi la **limite de 128 fonctions d'OpenAI** individuellement.

---

## Référence réelle sur poste de travail : 5 serveurs résidents (99 331 → 387 jetons par tour)

Avant d'examiner les 50 serveurs individuellement, observons ce qui se produit sur un poste réel de création et d'ingénierie exécutant simultanément 5 serveurs MCP toujours actifs :

| Serveur MCP | Source des données | Rôle dans le pipeline | Outils | Jetons bruts par tour | Moy. par outil | Jetons minifiés | Replié (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Mesure locale sur poste | Timeline NLE, page Color, Media Pool, Deliver | 37 | 39 780 | 1 075 | 3 411 | 387 (-99,0 %) |
| [`libtv`](../tools/libtv.md) | Mesure locale sur poste | Canevas vidéo/image génératif et storyboards | 70 | 38 413 | 549 | 23 787 | 387 (-99,0 %) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Mesure locale sur poste | Inspection navigateur et contrôles de publication | 33 | 9 165 | 278 | 6 073 | 387 (-95,8 %) |
| [`editroom`](../tools/editroom.md) | Mesure locale sur poste | Assemblage de coupes, sous-titres et helpers audio | 44 | 8 502 | 193 | 6 792 | 387 (-95,4 %) |
| [`gbrain`](../tools/gbrain.md) | Mesure locale sur poste | Base de connaissances projet et mémoire persistante | 9 | 3 471 | 386 | 3 095 | 387 (-88,9 %) |
| **Sous-total 5 serveurs résidents** | **Mesure locale sur poste** | **Pile de poste toujours active** | **193** | **99 331** | **515** | **43 158** | **387 (-99,6 %)** |
| *(Optionnel)* [`comfy-mcp`](../tools/comfy-mcp.md) | Mesure locale sur poste | Pont local de workflows nodaux ComfyUI | +39 | ≈ +19 341 | 496 | +3 909 | Inclus dans 387 |
| **Pile étendue à 6 serveurs** | **Mesure locale sur poste** | **Poste complet NLE + génération nodale ComfyUI** | **232** | **118 672 (>118k)** | **512** | **47 067** | **387 (-99,7 %)** |

*(Note télémétrique sur [`comfy-mcp`](../tools/comfy-mcp.md) : la référence canonique verrouillée est de `39` outils ≈ `19 341` jetons par tour ; une sonde `stdio` en direct sur `comfy_mcp` v0.10.0 local mesure `39` outils = `17 510` jetons bruts, reflétant de légers ajustements de docstrings en amont tout en conservant la même surface de 39 outils.)*

Sans repli paresseux, le montage de ces 5 serveurs résidents consomme **99 331 jetons d'entrée dès le tour 1** — près de la moitié d'une fenêtre de contexte de 200k jetons — avant même que le modèle ne lise une seule ligne de code utilisateur ou de données projet. Multiplexés via `hardfence mcp-diet`, les 193 outils amont se rangent derrière deux outils micronoyau compacts (`mcp_discover` + `mcp_invoke`), faisant chuter le surcoût initial de schémas de **99 331 → 387 jetons par tour (-99,6 %)**.

---

## Tableau complet du benchmark sur 50 serveurs MCP

Le tableau maître ci-dessous classe les **50 serveurs MCP évalués** du plus élevé au plus faible volume initial de `raw_tokens` par tour. Chaque ligne pointe vers son analyse détaillée dédiée et documente la valeur exacte repliée (`387`), le pourcentage de réduction (comparaison en repli sur serveur unique), les étiquettes de diagnostic de gonflement, les définitions d'outils les plus lourdes et les réserves de configuration critiques.

| Rang | Serveur (`slug`) | Catégorie | Source des données | Outils | Jetons bruts | Moy. par outil | Minifié | Replié | Réduction | Étiquettes de gonflement | Outils les plus lourds (jetons bruts) et notes de mode |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | Dev et Cloud | Mesure locale sur poste | 79 | 90 743 | 1 149 | 29 804 | 387 | 99,6 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `get_issue_details` (5 295) ; `get_alert_rule` (2 966) ; `get_issue_activity` (2 304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | Bureautique et SaaS | Extraction de schéma de dépôt public | 87 | 88 301 | 1 015 | 30 336 | 387 | 99,6 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `ha_manage_backup` (4 208) ; `ha_manage_app` (3 585) ; `ha_get_logs` (3 146). *Par défaut `ENABLE_TOOL_SEARCH=false` ; le mode intégré `=true` atténue ce volume.* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | Dev et Cloud | Mesure locale sur poste | 198 | 77 477 | 391 | 29 473 | 387 | 99,5 % | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `linear_searchIssues` (2 098) ; `linear_updateDocument` (1 134) ; `linear_createManagedOAuthApplication` (1 016). *`@tacticlaunch/mcp-linear` ; `jerhadf/linear-mcp-server` expose 5 outils.* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | Dev et Cloud | Mesure locale sur poste | 63 | 63 122 | 1 002 | 19 211 | 387 | 99,4 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `get_window_state` (3 995) ; `start_session` (2 428) ; `drag` (2 263). *Sonde binaire `63 122` contre snapshot cache Antigravity `41 836`.* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | Dev et Cloud | Extraction de schéma de dépôt public | 172 | 55 112 | 320 | 30 560 | 387 | 99,3 % | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `query_worker_observability` (1 997) ; `get_bots_data` (1 506) ; `get_http_data` (1 496). *Agrégation des workers de domaine ; le récent `cloudflare/mcp` utilise une façade Code Mode à 2 outils.* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | Dev et Cloud | Mesure locale sur poste | 39 | 52 954 | 1 358 | 16 174 | 387 | 99,3 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `jobs_search` (3 562) ; `firecrawl_search` (3 114) ; `firecrawl_research_lookup_protein` (2 987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | Dev et Cloud | Extraction de schéma de dépôt public | 133 | 48 933 | 368 | 26 976 | 387 | 99,2 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `azmcp_cloudarchitect_design` (1 397) ; `azmcp_deploy_architecture_diagram_generate` (1 188). *Extrait avec `--mode all` (133 cmds) ; le mode `namespace` par défaut expose ~32 routeurs.* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | Dev et Cloud | Extraction de schéma de dépôt public | 158 | 48 589 | 308 | 35 342 | 387 | 99,2 % | `Deep schemas`, `Redundant enums`, `Metadata noise` | `projects_write` (2 125) ; `custom_properties_write` (1 176) ; `issue_write` (1 138). *158 outils uniques issus de 159 snapshots (hors 7 `*_output.snap`).* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | Bureautique et SaaS | Extraction de schéma de dépôt public | 131 | 42 764 | 326 | 29 624 | 387 | 99,1 % | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `applyParagraphStyle` (1 863) ; `formatGoogleDocParagraph` (1 793) ; `styleDocTable` (1 433). *Regroupe Drive, Docs, Sheets, Slides, Calendar et admin.* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | Vidéo et création | Mesure locale sur poste | 37 | 39 780 | 1 075 | 3 411 | 387 | 99,0 % | `Verbose prose`, `Metadata noise`, `Tool sprawl` | `timeline` (6 142) ; `resolve_control` (3 342) ; `media_analysis` (3 036). *Référence résidente à 5 serveurs.* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | Vidéo et création | Mesure locale sur poste | 70 | 38 413 | 549 | 23 787 | 387 | 99,0 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `ask_followup_questions` (2 049) ; `export_video` (1 994) ; `update_node` (1 740). *Référence résidente à 5 serveurs.* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | Vidéo et création | Mesure locale sur poste | 283 | 38 042 | 134 | 29 280 | 387 | 99,0 % | `Deep schemas`, `Redundant enums`, `Metadata noise` | `build_brand_spot_from_mogrt_and_assets` (1 272) ; `assemble_product_spot` (1 140). *`PREMIERE_MCP_TOOLSET=full` (283) contre mode recherche par défaut à 5 outils (839 jetons).* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | Base de données | Extraction de schéma de dépôt public | 49 | 34 827 | 711 | 16 233 | 387 | 98,9 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `atlas-streams-build` (5 495) ; `export` (3 590) ; `explain` (3 578). *Catalogue complet de 49 outils contre 27 outils de base sans identifiants Atlas.* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | Vidéo et création | Extraction de schéma de dépôt public | 50 | 32 856 | 657 | 22 309 | 387 | 98,8 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `manage_physics` (2 332) ; `manage_ui` (2 081) ; `manage_graphics` (1 928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | Bureautique et SaaS | Mesure locale sur poste | 24 | 23 921 | 997 | 22 030 | 387 | 98,4 % | `Deep schemas` | `API-update-page-markdown` (1 794) ; `API-post-search` (1 459) ; `API-patch-page` (1 215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | Dev et Cloud | Mesure locale sur poste | 63 | 22 490 | 357 | 11 249 | 387 | 98,3 % | `Verbose prose`, `Tool sprawl` | `jira_update_issue` (1 210) ; `jira_get_issue` (1 030) ; `jira_update_proforma_form_answers` (829). *`mcp-atlassian` avec identifiants Jira seuls.* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | Vidéo et création | Mesure locale sur poste | 57 | 22 250 | 390 | 16 355 | 387 | 98,3 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `animate-to-audio` (1 634) ; `animate-from-data` (1 592) ; `populate-template` (1 355). *`a-y-ibrahim/after-effects-mcp@1.13.0` ; le fork `Dakkshin` expose 13 outils.* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | Vidéo et création | Mesure locale sur poste | 39 | 19 341 | 496 | 3 909 | 387 | 98,0 % | `Verbose prose`, `Deep schemas`, `Metadata noise` | `search_templates` (867) ; `nodes` (770) ; `set_workflow_slot` (719). *Référence canonique 19 341 jetons ; sonde v0.10.0 locale 17 510 jetons.* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | Dev et Cloud | Mesure locale sur poste | 40 | 14 601 | 365 | 11 068 | 387 | 97,3 % | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `create_merge_request_thread` (1 713) ; `list_issues` (903) ; `list_merge_requests` (844). *40 outils de base par défaut ; les groupes optionnels montent à 288.* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | Bureautique et SaaS | Extraction de schéma de dépôt public | 14 | 14 167 | 1 012 | 3 890 | 387 | 97,3 % | `Verbose prose`, `Deep schemas` | `draft_gmail_message` (3 899) ; `send_gmail_message` (3 601) ; `get_gmail_message_content` (1 395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | Bureautique et SaaS | Mesure locale sur poste | 19 | 14 153 | 745 | 6 190 | 387 | 97,3 % | `Deep schemas`, `Redundant enums`, `Metadata noise` | `im_v1_chat_create` (2 299) ; `bitable_v1_appTable_create` (2 142) ; `im_v1_message_create` (1 262). *Préréglage par défaut 19 ; `-t preset.all` étend à 100+ outils.* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | Bureautique et SaaS | Mesure locale sur poste | 35 | 13 784 | 394 | 6 345 | 387 | 97,2 % | `Verbose prose`, `Tool sprawl` | `confluence_create_page` (844) ; `confluence_update_page` (818) ; `confluence_upload_attachment` (785). *`mcp-atlassian` avec identifiants Confluence seuls.* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | Bureautique et SaaS | Extraction de schéma de dépôt public | 29 | 13 530 | 467 | 8 989 | 387 | 97,1 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `n8n_test_workflow` (995) ; `n8n_manage_datatable` (987) ; `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | Bureautique et SaaS | Mesure locale sur poste | 21 | 11 753 | 560 | 5 037 | 387 | 96,7 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `hubspot-search-objects` (1 252) ; `hubspot-create-property` (1 180) ; `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | Vidéo et création | Extraction de schéma de dépôt public | 43 | 11 588 | 269 | 6 193 | 387 | 96,7 % | `Verbose prose`, `Tool sprawl` | `set_blueprint_variable_properties` (1 888) ; `add_node` (1 277) ; `set_node_property` (1 209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | Base de données | Mesure locale sur poste | 37 | 10 500 | 284 | 5 215 | 387 | 96,3 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `create_notebook` (1 414) ; `query_logs` (808) ; `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | Bureautique et SaaS | Extraction de schéma de dépôt public | 73 | 10 384 | 142 | 8 623 | 387 | 96,3 % | `Redundant enums`, `Tool sprawl` | `wp_create_post` (592) ; `wp_update_post` (581) ; `wp_list_posts` (456). *`docdyhr/mcp-wordpress` contre l'officiel `WordPress/mcp-adapter` à 3 méta-outils.* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | Vidéo et création | Mesure locale sur poste | 15 | 9 171 | 611 | 6 762 | 387 | 95,8 % | `Verbose prose`, `Redundant enums` | `edit` (4 798) ; `inspect` (587) ; `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | Dev et Cloud | Mesure locale sur poste | 33 | 9 165 | 278 | 6 073 | 387 | 95,8 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `emulate` (712) ; `get_css_styles` (602) ; `set_logpoints` (587). *Référence résidente à 5 serveurs.* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | Vidéo et création | Mesure locale sur poste | 44 | 8 502 | 193 | 6 792 | 387 | 95,4 % | `Verbose prose`, `Deep schemas`, `Tool sprawl` | `set_transform` (1 109) ; `set_effects` (727) ; `export` (520). *Référence résidente à 5 serveurs.* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | Base de données | Extraction de schéma de dépôt public | 54 | 8 328 | 154 | 4 262 | 387 | 95,4 % | `Verbose prose`, `Deep schemas`, `Tool sprawl` | `scan_keys` (530) ; `hybrid_search` (518) ; `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | Bureautique et SaaS | Mesure locale sur poste | 5 | 7 459 | 1 492 | 1 764 | 387 | 94,8 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `learn_shopify_api` (4 209) ; `validate` (1 167) ; `feedback` (1 006). *Moyenne par outil la plus élevée (1 492 jetons) des 50 serveurs.* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | Bureautique et SaaS | Mesure locale sur poste | 15 | 7 351 | 490 | 3 685 | 387 | 94,7 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `salesforce_aggregate_query` (899) ; `salesforce_search_all` (836) ; `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | Dev et Cloud | Extraction de schéma de dépôt public | 23 | 7 094 | 308 | 3 818 | 387 | 94,5 % | `Verbose prose` | `resources_list` (704) ; `pods_top` (545) ; `pods_list_in_namespace` (521). *`core`+`config` par défaut (23) ; les groupes optionnels ajoutent 43+ outils.* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | Vidéo et création | Extraction de schéma de dépôt public | 20 | 6 718 | 336 | 2 347 | 387 | 94,2 % | `Verbose prose`, `Deep schemas` | `add_text_segment` (1 434) ; `add_video_segment` (937) ; `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | Bureautique et SaaS | Mesure locale sur poste | 22 | 6 357 | 289 | 3 031 | 387 | 93,9 % | `Verbose prose`, `Deep schemas`, `Redundant enums` | `create_coupon` (602) ; `update_subscription` (599) ; `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all` ; la version `0.3.x` passe en point d'accès hébergé.* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | Dev et Cloud | Mesure locale sur poste | 25 | 6 049 | 242 | 3 782 | 387 | 93,6 % | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `browser_take_screenshot` (476) ; `browser_emulate_media` (369) ; `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | Dev et Cloud | Mesure locale sur poste | 16 | 5 769 | 361 | 1 863 | 387 | 93,3 % | `Verbose prose`, `Deep schemas`, `Metadata noise` | `edit_file` (611) ; `directory_tree` (517) ; `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | Bureautique et SaaS | Extraction de schéma de dépôt public | 22 | 5 744 | 261 | 3 693 | 387 | 93,3 % | `Verbose prose` | `conversations_search_messages` (821) ; `conversations_unreads` (414) ; `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | Bureautique et SaaS | Mesure locale sur poste | 16 | 5 569 | 348 | 2 541 | 387 | 93,1 % | `Deep schemas`, `Metadata noise` | `list_records` (528) ; `describe_table` (471) ; `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | Vidéo et création | Mesure locale sur poste | 26 | 5 551 | 214 | 1 982 | 387 | 93,0 % | `Verbose prose`, `Redundant enums`, `Metadata noise` | `get_python_api_docs` (806) ; `search_manual_docs` (481) ; `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | Bureautique et SaaS | Mesure locale sur poste | 9 | 3 471 | 386 | 3 095 | 387 | 88,9 % | `Deep schemas` | `remember` (736) ; `context_pack` (632) ; `recall` (613). *Référence résidente à 5 serveurs.* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | Dev et Cloud | Extraction de schéma de dépôt public | 19 | 3 232 | 170 | 3 151 | 387 | 88,0 % | `Deep schemas` | `recreate_container` (544) ; `run_container` (511) ; `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | Bureautique et SaaS | Mesure locale sur poste | 15 | 2 714 | 181 | 1 789 | 387 | 85,7 % | `Verbose prose` | `obsidian_complex_search` (575) ; `obsidian_patch_content` (352) ; `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | Dev et Cloud | Extraction de schéma de dépôt public | 3 | 2 266 | 755 | 331 | 387 | 82,9 % | `Verbose prose`, `Deep schemas` | `suggest_aws_commands` (935) ; `call_aws` (907) ; `get_execution_plan` (424). *`aws-api-mcp-server` ; `aws-iac` ajoute 8 outils (4 770 jetons) et `ccapi` en ajoute 14.* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | Base de données | Extraction de schéma de dépôt public | 9 | 1 964 | 218 | 1 529 | 387 | 80,3 % | `Compact` | `analyze_contribution` (544) ; `search_catalog` (305) ; `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | Base de données | Extraction de schéma de dépôt public | 8 | 1 286 | 161 | 899 | 387 | 69,9 % | `Compact` | `explain_query` (351) ; `analyze_db_health` (238) ; `get_top_queries` (159). *`crystaldba/postgres-mcp` contre le serveur archivé Anthropic à 1 outil (42 jetons).* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | Vidéo et création | Mesure locale sur poste | 2 | 1 141 | 570 | 541 | 387 | 66,1 % | `Deep schemas` | `download_figma_images` (803) ; `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | Base de données | Mesure locale sur poste | 8 | 962 | 120 | 742 | 387 | 59,8 % | `Metadata noise` | `update_records` (179) ; `read_records` (152) ; `delete_records` (135). *Mesuré sur `jparkerweb/mcp-sqlite` ; le paquet Python officiel échoue sous Python 3.14 / `mcp` 2.x.* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | Base de données | Extraction de schéma de dépôt public | 1 | 77 | 77 | 77 | 387 | **-402,6 %** | `Compact` | `mysql_query` (77). *Le repli autonome ajoute du surcoût (77 < 387) ; à n'activer que dans une pile multi-serveurs. Contraste avec `googleapis/mcp-toolbox` MySQL (11 outils).* |

---

## Pourquoi les factures de jetons explosent : Couche 1 (`tools/list`) contre Couche 2 (`tools/call`)

Un examen attentif de la distribution sur 50 serveurs met en lumière une distinction d'ingénierie essentielle : **résoudre les schémas initiaux ne règle pas automatiquement la taille des réponses à l'exécution**, et inversement.

### Couche 1 : Taxe initiale de schémas et pourquoi le Prompt Caching ne vous sauve pas

Chaque client MCP enregistre les définitions `tools/list` dans le préfixe système immuable. Deux cas extrêmes illustrent la vitesse à laquelle cette taxe s'accumule :

- **[`sentry`](../tools/sentry.md) (79 outils, 90 743 jetons) :** Une seule définition d'outil (`get_issue_details`) consomme **5 295 jetons** à elle seule car elle embarque des instructions Markdown exhaustives, des énumérations de filtres imbriquées et des règles de résolution d'organisation et de projet.
- **[`home-assistant`](../tools/home-assistant.md) (87 outils, 88 301 jetons) :** Avec `ENABLE_TOOL_SEARCH=false` (valeur par défaut), cinq outils d'administration à eux seuls (`ha_manage_backup`, `ha_manage_app`, `ha_get_logs`, `ha_get_integration`, `ha_set_integration`) brûlent **16 699 jetons** avant même l'exécution d'une commande domotique.

Beaucoup d'équipes supposent que le **Prompt Caching** d'Anthropic ou d'OpenAI ramène ce coût à une erreur d'arrondi. En conditions réelles, le cache de préfixe cède le long de quatre failles récurrentes :

1. **Expirations TTL de 5 minutes :** Relire une revue de code, attendre un rendu ProRes sous DaVinci ou s'éloigner pour inspecter un build CI fait expirer le cache, transformant le prompt suivant d'une seule ligne en écriture complète non mise en cache sur 50k à 100k jetons de schémas.
2. **Déploiement de sous-agents et exécutions parallèles :** Chaque sous-agent lancé ou exécution `cli` headless paie indépendamment les coûts de préfixe à froid.
3. **Redémarrages de serveurs et réordonnancement d'outils :** Reconnecter un serveur MCP planté ou basculer une variable d'environnement modifie le hachage du préfixe système et force une reconstruction complète du cache.
4. **Dilution d'attention et limites strictes :** Même en cas de succès de cache, 150 à 280 schémas dans la fenêtre active dégradent la précision de sélection des outils et franchissent les murs des 40 outils de Cursor ou des 128 fonctions d'OpenAI.

À l'opposé du spectre se trouve **[`mysql`](../tools/mysql.md)** (`benborla/mcp-server-mysql`) : un unique outil `mysql_query` ne pesant que **77 jetons**. Envelopper un serveur de 77 jetons dans un proxy autonome de `387` jetons produit une **économie négative de -402,6 %** — une frontière de rentabilité importante. Le repli paresseux autonome n'est rentable que lorsqu'un serveur dépasse ~`400+` jetons de schémas (ou lorsque plusieurs petits serveurs sont agrégés derrière un même proxy partagé à `387` jetons).

### Couche 2 : Effet boule de neige des réponses à l'exécution (`tools/call`)

Dès qu'un outil s'exécute, la **Couche 2** commence. Appeler `github` pour lister des pull requests, `sentry` pour vider un événement d'erreur, `google-drive` pour lire des cellules de feuille de calcul ou `davinci-resolve` pour lister les plans d'une timeline injecte des dizaines de KB de tableaux JSON répétitifs dans la transcription de la conversation. Contrairement aux journaux shell qui défilent hors d'un terminal, chaque sortie `tools/call` reste dans l'historique des messages et est **rejouée à chaque tour suivant** jusqu'à la compaction du contexte.

---

## Comparaison équitable de 6 solutions de réduction des jetons MCP

Aucune architecture unique ne résout toutes les contraintes entre transports, clients, sécurité et compression de charge utile de Couche 2. Voici une comparaison d'ingénierie vérifiée des six approches principales.

| Solution | Cible principale | Transports et clients | Mécanisme et interface | Économies vérifiées | Exécution / Licence | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API gérée et Claude Code uniquement | Marque les outils/`mcp_toolset` avec `defer_loading: true` ; regex (`tool_search_tool_regex_20251119`) ou BM25 (`tool_search_tool_bm25_20251119`) | **~85 %** de réduction initiale ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | API serveur intégrée (Propriétaire) | Verrouillé sur l'API Claude et Claude Code ; ne se transfère pas vers Cursor/Codex/Antigravity ; aucune compression des réponses de Couche 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + plafond Couche 2 optionnel | `stdio`, `streamable-http`, `sse`, OAuth ; tout client MCP | Façade `get_tool_schema` + `invoke_tool` avec compression `low`/`medium`/`high`/`max` + `--shrinkfit` (>20k chars) | **70 %–97 %** de réduction initiale des schémas | Noyau Rust compilé + bindings Python (`mcp-compressor==0.40.3`)/TS (Apache-2.0) | Repose sur des binaires natifs compilés ; aucune autopsie hors ligne de facturation de session non-MCP ni d'effondrement du cache. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | `stdio`, `streamable-http`, `sse` ; tout client MCP | Démon Go local avec BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`/`write`/`destructive`) + quarantaine TPA et SARIF | Forte réduction initiale via BM25 ; contourne les plafonds 40/128 | Binaire Go compilé + Web UI / app barre macOS (MIT) | Le cycle de vie du démon et le flux d'approbation alourdissent les configurations mono-utilisateur ; aucune compression JSON sans perte de Couche 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | `stdio`, `streamable-http`, `sse` ; tout client MCP | Passerelle Web GUI regroupant les serveurs en Namespaces et Workspaces (`ServerName__toolName`) + bascules par outil | Dépend de la granularité de découpage manuel | Docker Compose + Node.js + base de données (MIT) | Aucun repli BM25 automatique par tour à l'intérieur d'un espace actif ; empreinte d'infrastructure lourde ; le README amont signale des délais de maintenance. |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses | Proxy transparent `stdio` ; tout client `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels (`terse-mcp==0.52.2`) | **59,1 %** sur charges GitHub API ; **40 %–80 %+** JSON verbeux ; **22,6 %** coût résultats MCP (0,71 % facture session) | Paquet Python `terse-mcp` (MIT) | Ne replie pas les schémas `tools/list` (la Couche 1 reste intacte à 100 %) ; ajoute un amorçage initial de format ; doit s'empiler sous un réducteur Couche 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `16KB` + Forensique | `stdio` uniquement ; Claude Code, Cursor, Codex CLI, Antigravity | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` jetons par tour, Okapi BM25 `<0.2ms` `k1=1.5, b=0.75`, minificateur par profondeur, plafond `16KB`) + `token-autopsy` + 3 hooks | **99,6 %** sur pile 5 serveurs (`99 331 → 387`) ; **98,62 %** sur démo 93 outils (`28 050 → 387`) | Python `>=3.11` stdlib pure, 0 dépendance, 0 réseau vérifié AST (MIT ; PyPI `hardfence v1.1.3`) | Uniquement `stdio` aujourd'hui (pas de Web UI, ni proxy HTTP/OAuth distant) ; exige Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`) plutôt qu'un ré-encodage JSON sans perte. |

### Compromis d'architecture à souligner

- **Si vous voulez zéro middleware local sur Claude :** `defer_loading` d'Anthropic est l'option native la plus propre et préserve nativement les frontières du cache de préfixe — bien que sa réduction d'environ **85 %** reste inférieure au repli à **99 %+** de `mcp-diet` sur de grandes piles multi-serveurs et cesse de fonctionner dès que vous passez à Cursor ou Codex.
- **Si vous avez besoin de Streamable HTTP distant ou d'OAuth :** Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) (`--shrinkfit` inclus) et [`mcpproxy-go`](https://docs.mcpproxy.app/) couvrent les transports distants que `hardfence` et `terse` excluent volontairement de leur surface purement `stdio`.
- **Si vous souhaitez une quarantaine de sécurité pour des serveurs communautaires non fiables :** [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) associe la découverte BM25 à la quarantaine contre les attaques par empoisonnement d'outils (TPA) et aux scans SARIF Snyk/Semgrep/Trivy, là où `hardfence` se concentre sur les hooks locaux `egress-shield`, `atomic-edit-guard` et `slop-gate`.
- **Si les réponses de Couche 2 dominent vos factures :** Empilez [`terse`](https://github.com/inth3shadows/terse) sous un réducteur de Couche 1 (`mcp-diet`, `mcp-compressor` ou `defer_loading`). Comme l'indique la propre télémétrie de Terse, la compression Couche 2 réduit les jetons de résultats MCP de `22,6 %` (`59,1 %` sur les listes GitHub), tout en représentant `0,71 %` de la facture totale d'une session Claude Code lorsque les tours mis en cache dominent déjà — preuve qu'il faut auditer *où* la session consomme réellement avant d'optimiser à l'aveugle.

---

## Manuel d'audit CLI en 60 secondes et matrice de décision

Avant d'installer le moindre proxy, mesurez votre configuration locale exacte hors ligne sans aucun appel réseau :

```bash
# 1. Mesurer le poids actif des schémas MCP par serveur et par outil (lecture seule, hors ligne)
uvx hardfence mcp-audit

# 2. Attribuer 7 jours d'historique de consommation de session (rejeu schémas vs effondrement du cache vs réponses outils)
uvx hardfence autopsy --days 7
```

Utilisez deux seuils empiriques concrets lors de la lecture de `mcp-audit` :
- **Seuil par serveur (`>5 000` jetons par tour) :** Chaque serveur classé de `#1` ([`sentry`](../tools/sentry.md), 90 743) à `#41` ([`blender`](../tools/blender.md), 5 551) dépasse `5 000` jetons dès le tour 1 et profite immédiatement du repli paresseux.
- **Seuil par pile (`>15 000` jetons par tour ou `>40` outils) :** Même des serveurs compacts comme [`postgresql`](../tools/postgresql.md) (`1 286`), [`sqlite`](../tools/sqlite.md) (`962`) et [`mysql`](../tools/mysql.md) (`77`) ont leur place derrière un proxy multiplexé partagé à `387` jetons dès qu'ils côtoient des ponts SaaS ou cloud plus lourds — tandis que replier [`mysql`](../tools/mysql.md) *seul* fait perdre des jetons (`-402,6 %`).

### Matrice de décision par scénario

| Votre contrainte opérationnelle | Architecture recommandée | Pourquoi elle convient |
| :--- | :--- | :--- |
| Pile exclusive Claude Code / Anthropic Messages API | **Anthropic Tool Search (`defer_loading: true`)** | Réduction native ~85 % avec zéro processus proxy |
| Serveurs distants Streamable HTTP / SSE / OAuth sur plusieurs IDE | **Atlassian Labs `mcp-compressor`** | Noyau Rust, `stdio` + HTTP + OAuth + `--shrinkfit` |
| MCP tiers non vérifiés exigeant quarantaine TPA et SARIF | **`mcpproxy-go`** | Démon Go + BM25 + quarantaine contre empoisonnement d'outils |
| Bascule d'espaces multi-équipes avec tableau de bord web | **MetaMCP** | Web GUI visuelle pour Namespaces et Workspaces isolés |
| Grands tableaux JSON répétitifs (`github`, `sentry`, timelines) une fois la Couche 1 repliée | **Terse** (empilé sous un réducteur Couche 1) | `__terse_dict__`/`__terse_table__` sans perte (59,1 % sur GitHub) |
| Pile `stdio` locale isolée sans dépendance + forensique de session | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 dépendance externe, plafond `387` jetons par tour, garde-fou `16KB`, `autopsy` |

---

## Foire aux questions (FAQ)

### 1. Combien de jetons consomment 50 serveurs MCP populaires s'ils sont montés ensemble ?
Sur l'ensemble des 50 serveurs MCP audités dans ce jeu de données (`30` sondes locales sur poste et `20` extractions depuis des dépôts publics figés), le catalogue combiné expose **2 453 outils amont** totalisant **1 070 315 jetons de schéma bruts par tour** (**522 162 jetons** même après minification structurelle JSON). Les replier derrière un proxy BM25 paresseux (`hardfence mcp-diet`) réduit la surface d'outils initiale à **387 jetons par tour**.

### 2. Pourquoi `mysql` affiche-t-il une réduction de `-402,6 %` lorsqu'il est replié isolément ?
Parce que `benborla/mcp-server-mysql` n'expose qu'un seul outil `mysql_query` pesant seulement **77 jetons**. Tout proxy de découverte à deux outils (`mcp_discover` + `mcp_invoke`) porte une empreinte micronoyau fixe (`387` jetons dans `hardfence mcp-diet`). Replier un serveur de `77` jetons isolément ajoute `310` jetons de surcoût (`-402,6 %`). Les proxies paresseux ne génèrent un gain net que lorsque la somme des schémas amont dépasse `387` jetons — idéalement `>1 000–5 000+` jetons ou sur des piles multi-serveurs.

### 3. La minification JSON résout-elle le gonflement des schémas MCP sans découverte paresseuse ?
Non. Sur les 50 serveurs, la minification structurelle agressive (`minify_tool_schema()`) réduit les schémas bruts de `1 070 315` à `522 162` jetons (`-51,2 %`), et sur des API denses comme [`notion`](../tools/notion.md) (`23 921 → 22 030`) ou [`docker`](../tools/docker.md) (`3 232 → 3 151`), les structures de paramètres laissent peu de prose à supprimer. Vous butez toujours sur la limite de 40 outils de Cursor et de 128 fonctions d'OpenAI sans récupération paresseuse à la demande.

### 4. Quelle catégorie MCP consomme le plus de jetons par tour ?
**Navigateur, développement et infrastructure cloud** constitue la plus grande catégorie de notre audit sur 50 serveurs, totalisant **507 596 jetons bruts par tour** sur 15 serveurs (`1 064` outils) — près de la moitié (`47,4 %`) de tout le jeu de données, menée par [`sentry`](../tools/sentry.md) (`90 743`), [`linear`](../tools/linear.md) (`77 477`) et [`cua-driver`](../tools/cua-driver.md) (`63 122`). Consultez l'analyse complète dans le [Benchmark MCP Navigateur, Dev et Cloud](./dev-cloud-mcp-token-benchmark.md).

### 5. Comment reproduire ces chiffres en toute sécurité sur mon propre `.mcp.json` ?
Exécutez `uvx hardfence mcp-audit` dans votre terminal. Il inspecte les serveurs `stdio` locaux configurés en lecture seule à l'aide des modules standard de Python `>=3.11`, sans aucun appel réseau sortant (`arena/verify_all.py` impose zéro import réseau par vérification AST), puis lancez `uvx hardfence autopsy --days 7` pour voir si le rejeu de schémas, les effondrements de cache ou les réponses `tools/call` dominent vos dépenses réelles.

---

## Navigation et analyses détaillées par catégorie

- **Synthèses par catégorie :** [Benchmark MCP Vidéo et création (12 outils)](./video-mcp-token-benchmark.md) · [Benchmark MCP Navigateur, Dev et Cloud (15 outils)](./dev-cloud-mcp-token-benchmark.md) · [Benchmark MCP Bases de données et Bureautique/SaaS (23 outils)](./data-office-mcp-token-benchmark.md)
- **Index et versions :** [Index des benchmarks](../index.md) · [Version anglaise](../../en/roundups/50-mcp-token-benchmark.md) · [Version chinoise simplifiée](../../zh-CN/roundups/50-mcp-token-benchmark.md)
