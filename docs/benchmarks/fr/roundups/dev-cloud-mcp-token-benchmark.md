[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons MCP Navigateur, Dev et Cloud (15 serveurs) : 1 064 outils, 507 596 jetons par tour et comparatif de 6 outils d'optimisation

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Les serveurs MCP dédiés au navigateur, à l'outillage développeur et à l'infrastructure cloud représentent la plus grande part du gonflement initial du contexte dans tout l'écosystème Model Context Protocol. Sur les **50 serveurs MCP** audités dans notre [Benchmark général de 50 serveurs MCP](./50-mcp-token-benchmark.md), les **15 serveurs de la Catégorie 2** enregistrent à eux seuls **1 064 outils amont** et consomment **507 596 jetons de schéma bruts par tour** (**228 875 jetons** même après minification structurelle JSON) — soit **47,4 %** de tout le poids initial de schémas sur les quatre domaines réunis.

Plus critique encore pour les workflows d'ingénierie quotidiens, c'est dans la Catégorie 2 que les plafonds stricts des clients cèdent en premier. Quatre serveurs dev et cloud ([`linear`](../tools/linear.md) à 198 outils, [`cloudflare`](../tools/cloudflare.md) à 172, [`github`](../tools/github.md) à 158, [`azure`](../tools/azure.md) à 133) dépassent à eux seuls le **plafond de 40 outils de Cursor** et la **limite de 128 fonctions d'OpenAI**, tandis que [`gitlab`](../tools/gitlab.md) peut passer de 40 outils de base à 288 lorsque ses groupes optionnels sont activés.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Méthodologie et provenance des données

Tous les poids en jetons ont été mesurés de manière déterministe via la formule `estimate_tokens()` de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`), en comptant les octets UTF-8 et la ponctuation structurelle JSON (`{}[]:,"`). Au sein de la Catégorie 2 :

- **9 serveurs (Mesure locale sur poste / `local_measured`)** ont été mesurés directement sur un poste d'ingénierie macOS via des sondes `stdio` en direct (`mcp_probe.probe_server`) ou des caches MCP sur poste Antigravity (chemins locaux bruts caviardés par hygiène).
- **6 serveurs (Extraction de schéma de dépôt public / `public_repo_extracted`)** — [`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md) et [`aws`](../tools/aws.md) — ont été extraits directement depuis des commits GitHub amont figés et des snapshots officiels.

Pour situer ces chiffres par rapport à un poste quotidien réel, [`chrome-devtools`](../tools/chrome-devtools.md) (`33` outils = `9 165` jetons par tour) fait partie intégrante de la **référence résidente verrouillée à 5 serveurs** (`davinci-resolve` 37/39 780, `libtv` 70/38 413, `chrome-devtools` 33/9 165, `editroom` 44/8 502, `gbrain` 9/3 471 → **`193` outils = `99 331` jetons par tour → `387` jetons par tour `-99,6 %`** ; plus `comfy-mcp` `39` outils ≈ `19 341` jetons par tour, avec télémétrie v0.10.0 en direct à `17 510` jetons, portant le total à `232` outils / `118 672` jetons par tour).

---

## Benchmark complet des 15 serveurs MCP Navigateur, Dev et Cloud

| Rang | Serveur (`slug`) | Source des données | Outils | Jetons bruts | Moy. par outil | Minifié | Replié | Réduction | Outils les plus lourds (jetons bruts) et notes de mode |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | Mesure locale sur poste | 79 | 90 743 | 1 149 | 29 804 | 387 | 99,6 % | `get_issue_details` (5 295) ; `get_alert_rule` (2 966) ; `get_issue_activity` (2 304) |
| 2 | [`linear`](../tools/linear.md) | Mesure locale sur poste | 198 | 77 477 | 391 | 29 473 | 387 | 99,5 % | `linear_searchIssues` (2 098) ; `linear_updateDocument` (1 134) ; `linear_createManagedOAuthApplication` (1 016). *`@tacticlaunch/mcp-linear` ; `jerhadf/linear-mcp-server` expose 5 outils.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | Mesure locale sur poste | 63 | 63 122 | 1 002 | 19 211 | 387 | 99,4 % | `get_window_state` (3 995) ; `start_session` (2 428) ; `drag` (2 263). *Binaire en direct `cua-driver mcp` 63 122 jetons contre snapshot cache Antigravity 41 836 jetons.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | Extraction de schéma de dépôt public | 172 | 55 112 | 320 | 30 560 | 387 | 99,3 % | `query_worker_observability` (1 997) ; `get_bots_data` (1 506) ; `get_http_data` (1 496). *Workers de domaine agrégés ; le récent `cloudflare/mcp` utilise une façade Code Mode à 2 outils.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | Mesure locale sur poste | 39 | 52 954 | 1 358 | 16 174 | 387 | 99,3 % | `jobs_search` (3 562) ; `firecrawl_search` (3 114) ; `firecrawl_research_lookup_protein` (2 987) |
| 6 | [`azure`](../tools/azure.md) | Extraction de schéma de dépôt public | 133 | 48 933 | 368 | 26 976 | 387 | 99,2 % | `azmcp_cloudarchitect_design` (1 397) ; `azmcp_deploy_architecture_diagram_generate` (1 188). *Extrait `--mode all` (133 cmds) ; le mode `namespace` par défaut utilise ~32 routeurs pour rester sous le plafond de 128 outils de VS Code.* |
| 7 | [`github`](../tools/github.md) | Extraction de schéma de dépôt public | 158 | 48 589 | 308 | 35 342 | 387 | 99,2 % | `projects_write` (2 125) ; `custom_properties_write` (1 176) ; `issue_write` (1 138). *158 outils uniques issus de 159 snapshots (hors 7 `*_output.snap` ; `get_job_logs` a 2 variantes mutuellement exclusives).* |
| 8 | [`jira`](../tools/jira.md) | Mesure locale sur poste | 63 | 22 490 | 357 | 11 249 | 387 | 98,3 % | `jira_update_issue` (1 210) ; `jira_get_issue` (1 030) ; `jira_update_proforma_form_answers` (829). *`sooperset/mcp-atlassian` avec identifiants Jira seuls.* |
| 9 | [`gitlab`](../tools/gitlab.md) | Mesure locale sur poste | 40 | 14 601 | 365 | 11 068 | 387 | 97,3 % | `create_merge_request_thread` (1 713) ; `list_issues` (903) ; `list_merge_requests` (844). *40 outils de base par défaut ; les groupes optionnels (`USE_PIPELINE`, `USE_GITLAB_WIKI`, etc.) montent à 288.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | Mesure locale sur poste | 33 | 9 165 | 278 | 6 073 | 387 | 95,8 % | `emulate` (712) ; `get_css_styles` (602) ; `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | Extraction de schéma de dépôt public | 23 | 7 094 | 308 | 3 818 | 387 | 94,5 % | `resources_list` (704) ; `pods_top` (545) ; `pods_list_in_namespace` (521). *`core`+`config` par défaut (23) ; les groupes optionnels (`helm`, `metrics`, `logs`, etc.) ajoutent 43+ outils.* |
| 12 | [`playwright`](../tools/playwright.md) | Mesure locale sur poste | 25 | 6 049 | 242 | 3 782 | 387 | 93,6 % | `browser_take_screenshot` (476) ; `browser_emulate_media` (369) ; `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | Mesure locale sur poste | 16 | 5 769 | 361 | 1 863 | 387 | 93,3 % | `edit_file` (611) ; `directory_tree` (517) ; `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | Extraction de schéma de dépôt public | 19 | 3 232 | 170 | 3 151 | 387 | 88,0 % | `recreate_container` (544) ; `run_container` (511) ; `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | Extraction de schéma de dépôt public | 3 | 2 266 | 755 | 331 | 387 | 82,9 % | `suggest_aws_commands` (935) ; `call_aws` (907) ; `get_execution_plan` (424). *Serveur phare `aws-api-mcp-server` (3) ; `aws-iac-mcp-server` ajoute 8 outils (4 770 jetons) et `ccapi-mcp-server` en ajoute 14.* |
| **—** | **Total (15 serveurs)** | **9 locaux / 6 dépôts** | **1 064** | **507 596** | **477** | **228 875** | **387 / proxy** | **—** | **47,4 % de l'empreinte totale en jetons bruts sur 50 serveurs** |

---

## Analyse d'ingénierie approfondie : quatre mécanismes de gonflement dans les MCP Dev et Cloud

### 1. Collisions avec les plafonds d'outils des clients (murs des `40` et `128` outils)
Si vous montez [`linear`](../tools/linear.md) (`198`), [`cloudflare`](../tools/cloudflare.md) (`172`), [`github`](../tools/github.md) (`158`), [`azure`](../tools/azure.md) (`133`) ou [`gitlab`](../tools/gitlab.md) (`40` de base, jusqu'à `288` complet), vous percutez immédiatement les limites strictes des IDE et des modèles. Les auteurs amont ont déjà commencé à concevoir des contournements dans leurs propres serveurs : le mode `namespace` par défaut d'Azure (~32 outils routeurs contre 133 avec `--mode all`) évite précisément le plafond de 128 outils de VS Code, et le récent `cloudflare/mcp` consolide `172` outils de workers de domaine derrière une façade Code Mode à 2 outils. Un proxy BM25 de Couche 1 applique exactement ce modèle de façon universelle à *chaque* serveur amont sans attendre que chaque fournisseur réécrive ses schémas.

### 2. Contraste d'automatisation navigateur et GUI (`63 122` contre `9 165` contre `6 049`)
Comparez les trois ponts d'automatisation de la Catégorie 2 :
- **[`playwright`](../tools/playwright.md)** (`25` outils, `6 049` jetons bruts, `242` moy. par outil) garde des paramètres serrés autour des actions DOM (`browser_take_screenshot`, `browser_fill_form`).
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33` outils, `9 165` jetons bruts, `278` moy. par outil) ajoute le réseau, le CSS, les logpoints et les énumérations d'émulation d'appareils.
- **[`cua-driver`](../tools/cua-driver.md)** (`63` outils, `63 122` jetons bruts, `1 002` moy. par outil en sonde `stdio` directe contre `41 836` dans le cache poste) opère sur des arbres d'accessibilité natifs macOS/Windows/Linux arbitraires, la géométrie des fenêtres et les actions par coordonnées — exigeant des énumérations riches (`get_window_state` pèse à lui seul `3 995` jetons).

### 3. Extrêmes de prose sur outil unique (`sentry` et `firecrawl`)
[`sentry`](../tools/sentry.md) (`79` outils, `90 743` jetons) est le serveur le plus lourd n°1 de tout le benchmark sur 50 outils, tiré par `get_issue_details` (`5 295` jetons bruts → `308` minifiés). [`firecrawl`](../tools/firecrawl.md) (`39` outils, `52 954` jetons) enregistre la moyenne par outil la plus élevée de la Catégorie 2 (`1 358` jetons par outil), où cinq points d'accès de recherche/extraction (`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`) se situent chacun autour de `2 700–3 560` jetons.

### 4. Gonflement des réponses Couche 2 et exposition sécuritaire
Les serveurs dev et cloud génèrent d'énormes charges utiles **Couche 2 (`tools/call`)** : listes de PR/issues GitHub, traces d'appels Sentry, listes de pods/événements Kubernetes et extractions Markdown Firecrawl font rapidement gonfler les transcriptions à des dizaines de milliers de jetons par appel. Parallèlement, monter des MCP dev tiers élargit votre surface d'injection de prompt et de fuite d'identifiants — rendant la **quarantaine contre les attaques par empoisonnement d'outils (TPA)** (`mcpproxy-go`) ou des hooks locaux comme `egress-shield` et `slop-gate` (`hardfence`) précieux en complément de la réduction de jetons.

---

## Comparaison équitable de 6 solutions de réduction des jetons MCP

| Solution | Cible principale | Transports et clients | Économies vérifiées | Exécution / Licence | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API gérée et Claude Code uniquement | **~85 %** initiaux ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Regex/BM25 côté serveur (`defer_loading: true`) (Propriétaire) | Verrouillé sur l'API Claude et Claude Code ; ne protège pas Cursor/Codex/Antigravity des plafonds 40/128 ; aucune compression Couche 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth ; tout client MCP | **70 %–97 %** de réduction initiale des schémas | Noyau Rust compilé + bindings Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Dépendances binaires natives Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation de session non-MCP ni d'effondrement de cache. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | `stdio`, `streamable-http`, `sse` ; tout client MCP | Forte réduction initiale BM25 ; contourne limites 40 Cursor et 128 OpenAI | Démon Go compilé + Web UI + quarantaine SARIF/TPA (MIT) | Démon + approbation de quarantaine ajoutent du poids pour les workflows solo ; aucune compression JSON sans perte Couche 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation par Namespace | `stdio`, `streamable-http`, `sse` ; tout client MCP | Dépend de la granularité du découpage | Docker Compose + Node.js + BDD + Web GUI (MIT) | Les outils dans un espace actif « Backend » ou « Cloud Ops » chargent toujours en entier ; pile lourde ; le README signale des délais de maintenance. |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Proxy transparent `stdio` | **59,1 %** sur charges GitHub API ; **40 %–80 %+** JSON verbeux ; **22,6 %** coût résultats MCP (0,71 % facture session) | Python `terse-mcp==0.52.2` via `__terse_dict__` + `__terse_table__` sans perte (MIT) | Laisse les schémas `tools/list` de Couche 1 (ex. `github` `48 589` jetons) intacts à 100 % ; exige un empilement sous un réducteur Couche 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `16KB` + Forensique | `stdio` uniquement ; Claude Code, Cursor, Codex CLI, Antigravity | **99,6 %** sur pile 5 serveurs (`99 331 → 387`) ; **98,62 %** sur démo 93 outils (`28 050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` jetons par tour) + `token-autopsy` ; Python `>=3.11` stdlib pure, 0 dépendance, 0 réseau AST (MIT ; PyPI `hardfence v1.1.3`) | Uniquement `stdio` aujourd'hui (pas de Web UI, ni proxy HTTP/OAuth distant) ; Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`) au lieu de la sérialisation structurelle sans perte. |

Documentations de référence : [Documentation Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Documentation Atlassian `mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) · [Documentation `mcpproxy-go`](https://docs.mcpproxy.app/) · [Documentation MetaMCP](https://docs.metamcp.com) · [Dépôt Terse](https://github.com/inth3shadows/terse) · [Dépôt `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Audit CLI en 60 secondes et matrice de décision d'ingénierie

```bash
# Auditer en lecture seule chaque serveur stdio Dev/Cloud local (zéro appel réseau)
uvx hardfence mcp-audit

# Inspecter 7 jours de journaux de session pour repérer rejeu de schémas et effondrements du cache
uvx hardfence autopsy --days 7
```

| Contrainte de pile Dev/Cloud | Meilleur choix | Justification |
| :--- | :--- | :--- |
| Claude Code / Anthropic API uniquement | **Anthropic Tool Search (`defer_loading: true`)** | Économies initiales natives ~85 % sans configuration de proxy |
| MCP SaaS distants Streamable HTTP / OAuth (GitHub/Linear/Jira hébergés) | **Atlassian Labs `mcp-compressor`** | Prend en charge `streamable-http` + OAuth + `--shrinkfit` |
| Équipes sensibles à la sécurité utilisant des MCP DevOps communautaires | **`mcpproxy-go`** | BM25 contourne les plafonds 40/128 + quarantaine TPA et SARIF |
| Isolation multi-équipes d'environnements (`Prod` vs `Staging`) | **MetaMCP** | Namespaces en Web GUI + gouvernance par bascule par outil |
| Listes JSON volumineuses GitHub/Sentry/Kubernetes après repli Couche 1 | **Terse** (empilé sous un réducteur Couche 1) | Réduction vérifiée de **59,1 %** sur les charges GitHub API |
| Pile locale `stdio` Dev/Cloud + garde-fous sécurité/édition sans dépendance | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Proxy à `387` jetons par tour + plafond `16KB` + `autopsy` hors ligne |

---

## Foire aux questions (FAQ)

### 1. Pourquoi les serveurs MCP Dev et Cloud déclenchent-ils si facilement la limite de 40 outils de Cursor ?
Les plateformes SaaS et cloud d'entreprise exposent des dizaines de points d'accès par type de ressource : [`linear`](../tools/linear.md) enregistre `198` outils, [`cloudflare`](../tools/cloudflare.md) `172`, [`github`](../tools/github.md) `158` et [`azure`](../tools/azure.md) `133` avec `--mode all`. Même un seul serveur dépasse le plafond de 40 outils de Cursor s'il n'est pas replié derrière un proxy BM25 (`mcp-diet`, `mcpproxy-go`, `mcp-compressor`) ou un mode namespace fournisseur.

### 2. Pourquoi `cua-driver` est-il listé à 63 122 jetons alors que des snapshots en cache indiquent 41 836 ?
Les deux mesures reflètent authentiquement des versions différentes : sonder le binaire local actif `cua-driver mcp` renvoie `63` outils totalisant `63 122` jetons bruts, alors qu'un snapshot antérieur du cache MCP sur poste Antigravity contenait `41 836` jetons. Relancez toujours `uvx hardfence mcp-audit` après une mise à jour de binaires locaux.

### 3. AWS MCP (`aws-api-mcp-server`) ne consomme-t-il vraiment que 2 266 jetons ?
Oui — parce que le serveur phare [`aws-api-mcp-server`](../tools/aws.md) d'`awslabs/mcp` utilise un modèle de routeur de commandes à 3 outils (`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2 266` jetons bruts, `331` minifiés). Cependant, ajouter des serveurs frères du même monorepo (`aws-iac-mcp-server` `8` outils / `4 770` jetons, `ccapi-mcp-server` `14` outils) accroît rapidement le poids des schémas.

### 4. Dois-je utiliser Terse sur `github` ou `sentry` sans proxy de Couche 1 ?
Non. Terse compresse les réponses de **Couche 2 (`tools/call`)** (offrant **59,1 %** d'économie sur les charges GitHub API), mais laisse le schéma `tools/list` de `github` (`48 589` jetons) ou de `sentry` (`90 743` jetons) intact à 100 %. Associez Terse sous un réducteur de Couche 1 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`).

### 5. Où consulter les benchmarks individuels des 15 serveurs de la Catégorie 2 ?
Cliquez sur n'importe quel serveur dans le tableau ci-dessus — comme [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md) ou [`kubernetes`](../tools/kubernetes.md) — ou consultez le [Benchmark général de 50 serveurs MCP](./50-mcp-token-benchmark.md), le [Benchmark MCP Vidéo et création](./video-mcp-token-benchmark.md), le [Benchmark MCP Bases de données et Bureautique/SaaS](./data-office-mcp-token-benchmark.md) et l'[Index des benchmarks](../index.md).
