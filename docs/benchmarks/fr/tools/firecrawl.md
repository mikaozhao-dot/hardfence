[English](../../en/tools/firecrawl.md) | [简体中文](../../zh-CN/tools/firecrawl.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Firecrawl MCP (`firecrawl-mcp`) : 39 outils, 52 954 jetons par tour et pourquoi `outputSchema` absorbe 43,2 % du tour 1

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec son architecture réelle, ses points forts et ses compromis, parallèlement aux propres contraintes de `hardfence` (`stdio` uniquement aujourd'hui, Python `>=3.11` requis, pas de Web UI ni de proxy HTTP/OAuth, et troncature stricte des réponses à `16KB` / `16 384 B`). Tous les chiffres de schéma peuvent être reproduits hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Mesure locale sur poste (`local_measured`)** : Toutes les métriques ci-dessous proviennent d'une **Mesure locale sur poste** via `stdio` exécutant `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`39` outils authentifiés capturés via `tools/list` ; notez que les sessions non authentifiées exposent un sous-ensemble `web` plus restreint) et mesurées avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Résumé exécutif et instantané du benchmark

Si vous montez `firecrawl-mcp` en vous attendant à quelques primitives de scraping web, sa facture au tour 1 crée un choc. Sur **39 outils exposés**, la charge utile `tools/list` `stdio` en direct de Firecrawl consomme **`52 954` jetons bruts par tour** — soit une moyenne de **`1 358` jetons par outil**, lui donnant la **plus forte densité de jetons par outil** de tous les serveurs navigateur et d'extraction web de notre benchmark, devant `CUA Driver MCP` (`1 002` jetons par outil), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils = `9 165` jetons, `278` jetons par outil), [Playwright MCP](../tools/playwright.md) (`25` outils = `6 049` jetons, `242` jetons par outil) et même [GitHub MCP](../tools/github.md) (`158` outils = `48 589` jetons, `308` jetons par outil).

Le principal coupable n'est pas la complexité des entrées, mais **`outputSchema`**. Chacun des `39/39` outils de Firecrawl embarque un JSON Schema `outputSchema` exhaustif totalisant **`22 865` jetons (`43,2 %` de tout le serveur)**, plus `8 569` jetons de prose `description`. Même si Firecrawl marque quatre outils principaux avec `_meta: {"anthropic/alwaysLoad": true}` en prévision d'un chargement différé géré par Anthropic, les clients MCP `stdio` standards (Cursor, Codex CLI, Antigravity) ignorent cet indice et injectent les `52 954` jetons dès le tour 1. Le repliement de `firecrawl-mcp` derrière `hardfence mcp-diet` abaisse tout le catalogue de 39 outils à **`387` jetons par tour (`-99,3 %`)**.

| Métrique | Valeur mesurée | Contexte technique |
|---|---:|---|
| **Source des données** | `Mesure locale sur poste` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`stdio`, 39 outils authentifiés) |
| **Outils exposés (`tools/list`)** | `39` | 5 groupes intégrés : scrape/crawl, Alexandria, moniteurs/jobs, recherche biomédicale, verticales |
| **Coût brut du schéma initial** | `52 954` jetons par tour | `22 865` jetons `outputSchema` (`43,2 %`) + `8 569` descriptions + `1 300` `annotations` |
| **Moyenne par outil** | `1 358` jetons par outil | Plus forte moyenne par outil de la catégorie 2A navigateur/web |
| **Schéma minifié (`minify_tool_schema()`)** | `16 174` jetons | **`-69,5 %`** via `minify_tool_schema()` (supprime `outputSchema`, `annotations`, `_meta` et prose) |
| **Proxy replié (`hardfence mcp-diet`)** | `387` jetons par tour | **`-99,3 %`** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Étiquettes de surcharge (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Blocs `outputSchema` sur 39/39 outils + 5 suites produit regroupées dans un seul serveur |

---

## Anatomie du schéma, dispersion en 5 groupes et répartition `top_heavy_tools`

Le sondage de `firecrawl-mcp` avec une clé API explique pourquoi un « scraper web » a enflé jusqu'à `52 954` jetons : le paquet regroupe **cinq verticales produit distinctes** dans un seul catalogue `stdio` :

1. **Scrape, Crawl, Agent & Interact principaux (`11` outils) :** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Bibliothèque sémantique Alexandria et retours (`5` outils) :** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **Moniteurs et tâches planifiées (`12` outils) :** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **Recherche biomédicale et académique (`5` outils) :** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **Recherche sectorielle et enrichissement (`6` outils) :** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

Comme `39/39` outils attachent à la fois `annotations` (`1 300` jetons) et d'énormes définitions `outputSchema` (`22 865` jetons), des outils aux entrées minuscules dominent le top 5 des définitions les plus lourdes :

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Réduction | Facteur principal du poids du schéma |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3 562` | `535` | `-85,0 %` | `14` propriétés d'entrée ; **`outputSchema` = `2 525` jetons (`70,9 %` de l'outil !)** |
| 2 | `firecrawl_search` | `3 114` | `1 367` | `-56,1 %` | `15` propriétés d'entrée dont `scrapeOptions`, `jsonOptions`, `screenshotOptions`, union `sources`, enum `categories` ; `description` = `545` jetons ; `outputSchema` = `420` jetons |
| 3 | `firecrawl_research_lookup_protein` | `2 987` | `164` | **`-94,5 %`** | Ne prend que **2** arguments d'entrée (`protein`, `organism`) ! **`outputSchema` = `2 246` jetons** + `description` = `450` jetons |
| 4 | `shopping_search` | `2 918` | `513` | `-82,4 %` | `13` propriétés d'entrée ; **`outputSchema` = `1 980` jetons (`67,9 %` de l'outil !)** |
| 5 | `firecrawl_scrape` | `2 701` | `843` | `-68,8 %` | `23` propriétés d'entrée (`formats` 11 valeurs, `actions[]` 9 types, `screenshotOptions`, `pdfOptions`, `location`, `profile`, `proxy`) ; `outputSchema` = `1 350` jetons |

Observez attentivement `firecrawl_research_lookup_protein` : un agent qui souhaite seulement extraire une page de documentation paie tout de même **`2 987` jetons au tour 1** pour transporter un contrat de réponse protéomique (`2 246` jetons d'`outputSchema`) qui s'effondre de `94,5 %` à `164` jetons dès que `minify_tool_schema()` supprime `outputSchema` et la prose superflue.

---

## Mécanique de coût à deux couches : pourquoi `anthropic/alwaysLoad` ne sauve pas les clients `stdio`

### Couche 1 : angle mort `_meta["anthropic/alwaysLoad"]` et cumul multi-serveurs
Dans `firecrawl-mcp`, exactement quatre outils (`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`) définissent `_meta: {"anthropic/alwaysLoad": true}` — indiquant à la couche de recherche d'outils gérée d'Anthropic de différer les 35 autres outils verticaux/moniteurs/biomédicaux.

Cependant, **les clients `stdio` standards ignorent `_meta["anthropic/alwaysLoad"]`.** Dans Cursor, Codex CLI, Antigravity ou les hôtes SDK MCP génériques, tous les `39` outils (`52 954` jetons) chargent d'office au tour 1 — poussant Cursor à la limite de son plafond de 40 outils avant même d'ajouter un autre serveur. Combinez `firecrawl` (`52 954` jetons) avec [GitHub MCP](../tools/github.md) (`158` outils / `48 589` jetons) ou notre base de référence à 5 serveurs (`davinci-resolve` `37`/`39 780` + `libtv` `70`/`38 413` + `chrome-devtools` `33`/`9 165` + `editroom` `44`/`8 502` + `gbrain` `9`/`3 471` = **`193` outils = `99 331` jetons par tour → `387` jetons par tour repliés, `-99,6 %`**), et le contexte initial non replié dépasse aussitôt `100k–150k` jetons.

### Couche 2 : multiplication Markdown du crawl et `scrapeOptions` dans `tools/call`
L'explosion de coût **couche 2 (`tools/call`)** de Firecrawl survient dès que le périmètre d'extraction n'est pas verrouillé :
- **Gonflement `formats` dans `firecrawl_scrape` :** demander `rawHtml` ou `html` en plus de `markdown` et `links` multiplie la taille de réponse par `3x–10x` avec barres de navigation, SVG en ligne et balises `<script>` — le tout rejoué à chaque tour suivant.
- **`scrapeOptions` dans `firecrawl_search` :** le propre schéma de Firecrawl avertit qu'activer `scrapeOptions` lors d'une recherche récupère et facture le corps complet de **chaque** résultat SERP, transformant une simple requête en 5 à 10 pages web complètes injectées dans l'historique.
- **`firecrawl_crawl` sans borne :** explorer une arborescence documentaire sans `limit` ni `maxDiscoveryDepth` stricts entraîne des dizaines de pages Markdown dans la fenêtre de contexte.

**Rétention serveur intégrée vs garde-fous clients :** l'`outputSchema` de `firecrawl_scrape` documente une gestion côté serveur `inlineTokenBudget` (`delivery: "retained"` avec un `workspaceId` quand la charge dépasse les budgets en ligne). Malgré tout, des réponses en ligne de `10KB–50KB` passent couramment et s'accumulent au fil des tours. Imposez `onlyMainContent: true`, `formats: ["markdown"]`, omettez `scrapeOptions` lors du tri initial `firecrawl_search`, et associez le rail `16KB` de `hardfence` ou `Terse` pour les verticales de recherche structurées.

---

## Matrice de comparaison à 6 solutions pour les piles d'extraction web et de recherche

| Solution | Cible principale | Licence / moteur | Transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes sur `firecrawl-mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : schémas | Propriétaire ; Anthropic API / Claude Code (`0` processus proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 côté serveur (`tool_search_tool_bm25_20251119`) | **~85 %** de réduction initiale | Respecte `anthropic/alwaysLoad` dans l'écosystème Claude, mais n'offre aucune protection dans Cursor/Codex CLI/Antigravity et 0 compression de crawl en couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` optionnel (>20k chars) | **70 %–97 %** de réduction initiale | Exige des extensions natives compilées ; `--shrinkfit` plafonne les pages >20k chars, mais manque d'autopsie hors ligne `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : schémas + sécurité | MIT ; binaire Go compilé + Web UI embarquée | `stdio`, `streamable-http`, `sse` | Démon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Bonne protection TPA en mêlant scrapers et MCP non fiables, mais installation démon plus lourde ; pas de compression JSON couche 2 sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : isolation | MIT ; Node.js + Docker + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés avec interrupteurs par outil et surcharges de métadonnées | Dépend du découpage des espaces | Permet de désactiver manuellement les 5 outils biomédicaux/emploi/moniteurs via GUI, mais exige Docker/BDD et ne replie pas les schémas actifs par tour ; maintenance ralentie |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : réponses | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur charges GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de réduction couche 1 (laisse la taxe de `52 954` jetons intacte) ; excelle sur les listes JSON (`jobs_search`, `people_company_search`), gain faible sur le Markdown |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ; pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour), BM25 `<0.2ms`, `minify_tool_schema()`, plafond `16KB` + `token-autopsy` | **`99,3 %`** sur Firecrawl (`52 954 → 387`) ; **`99,6 %`** sur 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (sans Web GUI, HTTP ni OAuth) ; exige Python `>=3.11` ; la troncature dure `16KB` coupe les longues pages extraites sauf pagination/relance |

---

## Auto-audit CLI en 60 secondes et guide de décision par scénario

Vérifiez si votre dépense API provient du schéma de `52 954` jetons de `firecrawl-mcp` ou des sorties massives de `firecrawl_scrape` / `firecrawl_search` :

```bash
# 1. Mesurer hors ligne la taxe de schéma au tour 1 de Firecrawl (0 appel réseau par hardfence)
uvx hardfence mcp-audit

# 2. Attribuer 7 jours de dépenses de session (taxe schéma vs rejeu de pages crawlées)
uvx hardfence autopsy --days 7

# 3. Replier les 39 outils Firecrawl derrière le micro-noyau à 387 jetons par tour (réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guide de décision
1. **Utilisation de Firecrawl sous Cursor, Codex CLI, Antigravity ou piles multi-serveurs :** encapsulez `firecrawl-mcp` avec **`hardfence mcp-diet`** (`52 954 → 387` jetons par tour, **`-99,3 %`**) ou **`mcp-compressor`**. Cela retire immédiatement les `22 865` jetons d'`outputSchema` du tour 1 et permet de garder `firecrawl` aux côtés de `playwright` (`25` outils, `6 049` jetons), `chrome-devtools` (`33` outils, `9 165` jetons) ou `github` (`158` outils, `48 589` jetons) sans heurter les plafonds d'outils.
2. **Requêtes verticales JSON lourdes (`jobs_search`, `shopping_search`, `people_company_search`) :** empilez **Terse** sous votre proxy couche 1 afin de compresser les enregistrements JSON répétitifs de `40 %–80 %+` sans perte liée à la troncature à `16KB`.
3. **SPA interactives riches en JS exigeant clics DOM, état authentifié ou débogage en direct :** utilisez [Playwright MCP](../tools/playwright.md) (`25` outils / `6 049` jetons) ou [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils / `9 165` jetons) plutôt que le scraping cloud de Firecrawl.
4. **Équipes exclusivement sous Claude Code :** activez **Anthropic Tool Search (`defer_loading: true`)**, qui s'associe nativement aux annotations `anthropic/alwaysLoad` de Firecrawl.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `firecrawl-mcp` atteint-il une moyenne de 1 358 jetons par outil (`52 954` au total sur 39 outils), soit plus encore que `cua-driver` ?
Firecrawl regroupe cinq verticales distinctes (scraping/crawl de base, bibliothèque Alexandria, moniteurs/tâches, recherche biomédicale/académique et recherche personnes/emplois/achats) et attache des définitions `outputSchema` verbeuses à **tous les 39/39 outils** (`22 865` jetons = `43,2 %` du poids total) en plus de `8 569` jetons de prose `description`. En comparaison, `CUA Driver MCP` ne porte `outputSchema` que sur `34/63` outils (`1 002` jetons par outil en moyenne), et [GitHub MCP](../tools/github.md) n'affiche qu'une moyenne de `308` jetons par outil sur `158` outils.

### 2. Pourquoi `firecrawl_research_lookup_protein` coûte-t-il 2 987 jetons alors qu'il ne prend que deux arguments (`protein` et `organism`) ?
Son schéma d'entrée est minuscule, mais son seul `outputSchema` consomme **`2 246` jetons** et sa `description` en prend **`450`**. Comme `minify_tool_schema()` supprime `outputSchema` et raccourcit les docstrings, cet outil unique chute de **`94,5 %`** (`2 987 → 164` jetons) — et le repliement derrière `mcp-diet` l'élimine complètement du tour 1 (`387` jetons par tour pour les 39 outils).

### 3. Les métadonnées `anthropic/alwaysLoad` de Firecrawl protègent-elles les utilisateurs Cursor, Codex CLI ou Antigravity de la taxe de 52 954 jetons au tour 1 ?
Non. `_meta: {"anthropic/alwaysLoad": true}` (présent sur `firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search` et `alexandria_library_read`) est un indice spécifique au client Anthropic. Les clients MCP `stdio` standards hors du moteur natif Tool Search d'Anthropic ignorent `_meta` et injectent les `39` outils (`52 954` jetons) au tour 1.

### 4. Comment `onlyMainContent`, l'évitement de `scrapeOptions` dans `firecrawl_search` et le rail `16KB` de `hardfence mcp-diet` contrôlent-ils l'inflation de couche 2 ?
Définir `onlyMainContent: true` avec `formats: ["markdown"]` élimine l'habillage HTML, les barres de navigation et les scripts avant leur entrée dans l'historique ; omettre `scrapeOptions` lors des appels initiaux `firecrawl_search` évite de récupérer 5 à 10 pages web entières par requête ; et le rail déterministe `16KB` de `hardfence mcp-diet` intercepte les `firecrawl_crawl` incontrôlés ou vidages de page avant qu'ils ne grossissent en boule de neige.

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de jetons Playwright MCP](../tools/playwright.md) (`25` outils = `6 049` jetons par tour)
- [Benchmark de jetons Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils = `9 165` jetons par tour)
- [Benchmark de jetons GitHub MCP](../tools/github.md) (`158` outils = `48 589` jetons par tour)
- [Index des benchmarks en français](../index.md)
