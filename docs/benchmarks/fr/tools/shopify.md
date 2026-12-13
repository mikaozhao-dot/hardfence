# Benchmark Token de Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`) : Comment 5 outils brûlent 7 459 tokens/tour et pourquoi `learn_shopify_api` représente 56,4 % de la facture

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [简体中文](../../zh-CN/tools/shopify.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens de dépôt ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

La plupart des développeurs pensent que le gonflement en tokens ne touche que les serveurs MCP d'entreprise de 50 à 150 outils. `@shopify/dev-mcp@1.19.6` démontre le contraire avec **seulement 5 outils** : lors d'une **Mesure locale sur poste** directe, ces 5 outils injectent **7 459 tokens par tour** (soit `1 492` tokens par outil en moyenne — la **plus forte densité par outil de toute la catégorie 4**).

Replier le serveur derrière `hardfence mcp-diet` réduit la charge de schéma du Tour 1 de `7 459` à **387 tokens/tour** (**-94,8 %**), tandis que la seule minification de schéma (`minify_tool_schema()`) la réduit déjà de **76,4 %** (`1 764` tokens), car près des deux tiers de toute la charge utile consistent en prose d'ingénierie de prompt glissée dans les descriptions d'outils.

---

## Source des données et synthèse quantitative

| Indicateur | Valeur mesurée | Preuves et notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | Capture `tools/list` en direct via `stdio` avec `mcp_probe.probe_server` |
| **Cible sondée** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js` (`@shopify/dev-mcp@1.19.6`) | Formule déterministe de tokens : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Outils exposés** | `5` | `learn_shopify_api`, `validate`, `feedback`, `validate_theme`, `search_docs_chunks` |
| **Tokens bruts du schéma initial** | `7 459` tok/tour | `4 808` `description` de premier niveau (64,5 %) + `2 475` `inputSchema` + clé `execution` |
| **Moyenne par outil** | `1 492` tok | Moyenne par outil la plus élevée des 16 serveurs Bureautique/SaaS de catégorie 4 |
| **Schéma minifié (`minify_tool_schema()`)** | `1 764` tok/tour | `-76,4 %` en retirant la prose verbeuse (`learn_shopify_api` : `4 209 → 326`) |
| **Tokens repliés (`mcp-diet`)** | **`387`** tok/tour | **Réduction de 94,8 %** via le micro-noyau `mcp_discover` + `mcp_invoke` |
| **Facteurs principaux de gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Manuel d'accueil de `13 488` chars + énumérations `api` dupliquées à `22`/`23` valeurs |

---

## Pourquoi 5 outils Shopify consomment 7 459 tokens d'entrée (Analyse couche 1)

`@shopify/dev-mcp@1.19.6` illustre un anti-modèle classique de **"manuel de prompt dans le schéma"**. Au lieu de contrats d'outils concis, il traite la charge utile `tools/list` comme un prompt système chargé en permanence :

1. **Un manuel d'intégration monolithique (`learn_shopify_api` = `4 209` tokens = 56,4 % du serveur) :** Plus de la moitié de l'empreinte totale de `@shopify/dev-mcp` vit dans un unique outil. `learn_shopify_api` intègre une **`description` de premier niveau de 13 488 chars (`3 694` tokens)** remplie de règles urgentes (`🚨 MANDATORY FIRST STEP`), de listes de contrôle de sélection d'API et d'une **énumération `api` à 22 valeurs** (`flow`, `use-shopify-cli`, `ucp`, `admin`, `shopifyql`, `storefront-graphql`, `partner`, `customer`, etc.). Comme le schéma de paramètres réel est relativement compact, `minify_tool_schema()` réduit `learn_shopify_api` de `4 209` à **`326` tokens (-92,3 %)** !
2. **Énumérations multi-API dupliquées sur les outils de validation (`validate` & `feedback`) :** `validate` (`1 167` tokens, profondeur d'imbrication `7`) répète une **énumération `api` à 23 valeurs** avec une énumération `fileType` à 8 valeurs ; `feedback` (`1 006` tokens) ajoute une consigne de grille d'évaluation de `1 866` chars plus 5 énumérations totalisant 19 valeurs.
3. **Domination de la prose de premier niveau (`64,5 %`) + métadonnées `execution` :** Sur les 5 outils, les chaînes `description` de premier niveau consomment `4 808` des `7 459` tokens (`64,5 %`), associées à `10` énumérations (`77` valeurs d'énumération au total) et aux clés MCP `execution`.

### Les 5 outils de `@shopify/dev-mcp@1.19.6` classés par poids en tokens

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal de gonflement du schéma |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4 209` | `326` | Manuel obligatoire de `13 488` chars (`3 694` tok) + énumération `api` à 22 valeurs |
| `validate` | `1 167` | `555` | Profondeur `7` + énumération `api` dupliquée (23 val.) + `fileType` (8 val.) |
| `feedback` | `1 006` | `417` | Consignes de grille d'évaluation de `1 866` chars + 5 énumérations (19 valeurs) |
| `validate_theme` | `624` | `241` | Consignes de validation Liquid/JSON de thème + schéma de validation imbriqué |
| `search_docs_chunks` | `453` | `225` | Aide à la recherche par blocs + paramètres `conversationId` / `max_num_results` |

Même si `7 459` tokens semblent supportables sur une requête isolée au Tour 1, gardez à l'esprit que `@shopify/dev-mcp` est rarement monté seul : les espaces d'ingénierie e-commerce associent couramment [Stripe MCP](./stripe.md) (`6 357` tok), [WordPress MCP](./wordpress.md) (`10 384` tok) ou [n8n MCP](./n8n.md) (`13 530` tok) en même temps, et toute expiration du TTL de 5 minutes du cache de prompt pendant un build local Shopify CLI déclenche une refacturation intégrale du préfixe non mis en cache.

---

## Risque de coût en couche 2 : blocs de documentation et diagnostics de validation

Une fois que l'agent commence à appeler les outils Shopify Dev, la **croissance des charges utiles en couche 2 (`tools/call`)** provient de deux scénarios :

- **Réponses `learn_shopify_api` et `search_docs_chunks` non cadrées :** Appeler `learn_shopify_api` renvoie de vastes spécifications GraphQL Admin/Storefront, des références Liquid et des extraits d'accueil. Appeler `search_docs_chunks` avec un `max_num_results` élevé injecte plusieurs longs fragments de documentation Markdown dans l'historique — des fragments qui restent en contexte et sont rejoués à chaque tour d'édition de code suivant.
- **Extractions de diagnostics `validate` et `validate_theme` multi-fichiers :** Passer de grands répertoires de thèmes ou des documents GraphQL à opérations multiples génère des tableaux verbeux d'avertissements par fichier et de traces d'écarts de schéma.

### Mesures pratiques d'atténuation en couche 2 pour Shopify Dev MCP

1. **Conserver `conversationId` entre les appels :** Appelez `learn_shopify_api` une seule fois par `api` cible (`admin`, `storefront-graphql`, `shopifyql`, etc.) et transmettez le `conversationId` retourné au lieu de recharger sans cesse les guides complets d'API.
2. **Plafonner `search_docs_chunks` avec `max_num_results: 3`–`5` :** Évitez les requêtes multi-sujets trop larges qui tirent plus de 10 blocs d'un coup dans le contexte.
3. **Valider des sous-ensembles de fichiers ciblés :** Ne transmettez que les fichiers `.liquid` / `.graphql` modifiés à `validate_theme` et `validate`, et appuyez-vous sur le garde-fou de troncature `>16KB` de `hardfence` (ou sur **Terse** si vous traitez de grands rapports JSON structurés de validation) pour éviter que des diagnostics surdimensionnés ne saturent la fenêtre de contexte.

---

## Comparatif de 6 outils de réduction de tokens MCP pour les flux Shopify Dev

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Claude API & Claude Code uniquement | ~85 % de réduction initiale | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local pour du travail thème/app Shopify sous Claude Code seul |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % de réduction initiale | Cœur Rust ; CLI Python / TS / Rust | Niveaux de compression réglables + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon local Go compilé + Web UI | Découverte BM25 + quarantaine TPA lors du couplage Shopify et MCP communautaires |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace | Node.js + Docker Compose + Web GUI | Isole les projets `"Shopify Storefront"` des catalogues backend/ops sans rapport |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ sur JSON verbeux (59,1 % API GitHub) | Proxy transparent Python `terse-mcp` | Compresse les gros JSON de validation répétitifs ; ne réduit PAS seul les `7 459` tokens de couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **94,8 %** sur Shopify (`7 459 → 387`) ; **99,6 %** sur base 5 serveurs (`193` outils, `99 331 → 387`) | Python 3.11+ stdlib pur, 0 dépendance externe | Proxy BM25 hors ligne sans dépendance (`mcp-diet`) + `token-autopsy` & plafond `>16KB` |

### Compromis architecturaux honnêtes pour `hardfence` avec Shopify

- **Nécessite `mcp_discover` avant d'appeler `learn_shopify_api` :** Comme `@shopify/dev-mcp` s'appuie fortement sur son manuel de `13 488` chars dans `learn_shopify_api`, le repliement via `mcp-diet` masque ces instructions jusqu'à ce que l'agent appelle `mcp_discover`. Cela économise **94,8 %** (`7 459 → 387` tokens/tour) à chaque tour hors Shopify et au démarrage à froid, au prix d'un léger tour de découverte lorsque les consultations d'API Shopify débutent réellement.
- **Pas de Web UI, de proxy HTTP ni de sérialiseur JSON sans perte :** `hardfence mcp-diet` fonctionne uniquement en `stdio`, nécessite Python `3.11+`, ne dispose ni de Web UI ni de transport HTTP distant, et tronque les réponses d'outils `>16KB` au lieu d'appliquer une sérialisation JSON sans perte à la **Terse**.

---

## Auto-audit en 60 secondes et plan de configuration

```bash
# 1. Confirmer hors ligne le poids exact de Shopify au Tour 1 aux côtés de vos autres MCP montés
uvx hardfence mcp-audit

# 2. Vérifier sur 7 jours si les schémas couche 1 ou les blocs de docs dominent les dépenses
uvx hardfence autopsy --days 7
```

- **Co-montage Shopify + Stripe + outils CMS :** Enveloppez `@shopify/dev-mcp` (`7 459` tok), [Stripe MCP](./stripe.md) (`6 357` tok) et [WordPress MCP](./wordpress.md) (`10 384` tok) derrière `hardfence mcp-diet` (ou **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) afin de réduire la pile e-commerce combinée de `24 200` tokens à **387 tokens/tour**.

---

## Foire aux questions (FAQ)

### 1. Comment un serveur MCP de 5 outils comme `@shopify/dev-mcp` peut-il consommer 7 459 tokens ?
Parce que `64,5 %` (`4 808` tokens) de la charge `tools/list` du serveur est constituée de prose d'instruction — menée par `learn_shopify_api` (`4 209` tokens), qui intègre un manuel d'accueil de `13 488` chars et une énumération `api` à 22 valeurs directement dans sa définition d'outil.

### 2. Pourquoi la minification réduit-elle `@shopify/dev-mcp` de 76,4 % alors qu'elle entame à peine des serveurs OpenAPI ?
`minify_tool_schema()` supprime les tutoriels narratifs verbeux et les descriptions redondantes tout en conservant les types et noms structurels des paramètres. Puisque `learn_shopify_api` passe de `4 209` à `326` tokens (-92,3 %) une fois la prose retirée, `@shopify/dev-mcp` se compresse fortement — et le repliement derrière `mcp-diet` pousse le coût initial total jusqu'à `387` tokens/tour (**-94,8 %**).

### 3. Masquer les instructions de `learn_shopify_api` derrière `mcp-diet` casse-t-il la génération de code Shopify ?
Non — dès que l'agent exécute `mcp_discover` pour les API Shopify, il récupère proprement le schéma minifié à la demande. Pendant ce temps, chaque sous-agent, tour de discussion ou session de codage qui n'interroge *pas* activement les API Shopify évite de payer la taxe initiale de `7 459` tokens.

### 4. Dois-je choisir `hardfence` ou `Terse` pour Shopify Dev MCP ?
Commencez par le repliement en couche 1 (`hardfence mcp-diet`, `mcp-compressor` ou `defer_loading` d'Anthropic), car **7 459 tokens initiaux sur 5 outils** relèvent avant tout d'un problème de prose dans le schéma en couche 1. N'ajoutez **Terse** que si vos appels `validate` de couche 2 renvoient de façon répétée d'énormes tableaux JSON structurés de diagnostics.

---

## Benchmarks associés et navigation

- [Index des benchmarks (Français)](../index.md)
- [Tableau maître comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Outils pairs : [Stripe MCP](./stripe.md) | [WordPress MCP](./wordpress.md) | [n8n MCP](./n8n.md) | [Notion MCP](./notion.md)
