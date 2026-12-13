# Benchmark Token de WordPress MCP (`docdyhr/mcp-wordpress`) : 73 outils REST plats contre adaptateurs à 3 méta-outils et comment réduire 10 384 tokens de 96,3 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [简体中文](../../zh-CN/tools/wordpress.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens de dépôt ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Les passerelles WordPress illustrent mieux que presque tout autre écosystème CMS un choix architectural fondamental en MCP. Lors d'une **Extraction de schéma de dépôt public** sur `docdyhr/mcp-wordpress` (`mcp-wordpress@4.2.20`), exposer chaque point de terminaison REST WordPress comme un outil plat distinct crée **73 outils** totalisant **10 384 tokens par tour** — alors même que chaque outil reste relativement léger en moyenne (`142` tokens/outil).

Point essentiel : comme ces `73` outils ne comportent pas de docstrings démesurées de plusieurs paragraphes, une simple minification de schéma déplace à peine l'aiguille (`10 384` → `8 623` tokens, **-17,0 %**). Réduire la facture au Tour 1 exige un repliement structurel : soit basculer vers une architecture comme l'officiel GPL-2.0 `WordPress/mcp-adapter` (qui n'expose que **3 méta-outils**), soit envelopper `docdyhr/mcp-wordpress` derrière `hardfence mcp-diet` pour ramener la charge du Tour 1 à **387 tokens/tour** (**-96,3 %**).

---

## Source des données et synthèse quantitative

| Indicateur | Valeur extraite | Preuves et notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** | Extraction statique depuis le dépôt publié et les artefacts npm |
| **Dépôt cible** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress` (`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`, `mcp-wordpress@4.2.20` `dist/tools/index.js`) |
| **Outils exposés** | `73` | Catalogue plat d'un outil par endpoint REST (dépasse le plafond de 40 outils de Cursor) |
| **Tokens bruts du schéma initial** | `10 384` tok/tour | `2 584` `description` de premier niveau + `6 405` `inputSchema` + `9` champs `title` |
| **Moyenne par outil** | `142` tok | Faible taille unitaire, forte **dispersion d'outils** cumulée sur 73 points de terminaison |
| **Schéma minifié (`minify_tool_schema()`)** | `8 623` tok/tour | Seulement `-17,0 %` via `minify_tool_schema()` — preuve que la minification ne résout pas la dispersion |
| **Tokens repliés (`mcp-diet`)** | **`387`** tok/tour | **Réduction de 96,3 %** via le micro-noyau `mcp_discover` + `mcp_invoke` |
| **Facteurs principaux de gonflement** | `Redundant enums`, `Tool sprawl` | 73 points d'API REST plats + énumérations de statut répétées (articles/pages/commentaires) |

---

## Pourquoi 73 outils WordPress plats résistent à la minification (Analyse couche 1)

Contrairement aux serveurs chargés de documentation comme [Shopify Dev MCP](./shopify.md) (où la minification élimine `76,4 %` du gonflement narratif), `docdyhr/mcp-wordpress` souffre d'une **dispersion horizontale d'outils** :

1. **Fragmentation d'un outil par point de terminaison REST (`73` outils) :** Le catalogue `dist/tools/index.js` découpe l'administration WordPress en `11` outils `wp_seo_*`, `6` outils `wp_performance_*`, `7` outils `wp_list_*`, `6` outils d'articles, `7` outils de commentaires, `6` outils de pages, `6` outils d'utilisateurs, `5` outils médias, `5` outils de catégories, `5` outils d'étiquettes, `4` outils de cache, `3` outils d'authentification et `3` outils de mots de passe d'application. Sur `178` propriétés (`profondeur max 5`), `inputSchema` représente `6 405` tokens (`61,7 %`), alors que les descriptions ne pèsent que `2 584` tokens (`24,9 %`).
2. **Énumérations répétées de statuts et de rôles (`15` énumérations, `70` valeurs) :** `wp_create_post`, `wp_update_post`, `wp_list_posts` ainsi que les endpoints parallèles de pages et commentaires redéclarent sans cesse les mêmes énumérations de statut WordPress (`publish`, `draft`, `pending`, `private`, `future`).
3. **Pourquoi la minification échoue (`-17,0 %` seulement) et pourquoi 73 outils cassent les plafonds IDE :** Supprimer la prose de 73 outils déjà concis laisse `8 623` tokens structurels — toujours trop lourd, et **dépassant toujours le plafond strict de 40 outils de Cursor** (`73 > 40`). Seul le repliement par méta-outils (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) corrige simultanément le poids en tokens et les limites de nombre d'outils.
4. **Contraste architectural avec `WordPress/mcp-adapter` :** Fait notable, l'officiel `WordPress/mcp-adapter` (GPL-2.0) évite totalement cette dispersion REST plate en n'exposant que **3 méta-outils de découverte et d'exécution** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) — reproduisant exactement le schéma de méta-outils que `mcp-diet` fournit de l'extérieur pour tout serveur MCP `stdio`.

### Top 5 des outils les plus lourds dans `docdyhr/mcp-wordpress`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal de gonflement du schéma |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | Champs d'article + énumérations répétées `status`/`comment_status`/`ping_status` |
| `wp_update_post` | `581` | `367` | Miroir du schéma `wp_create_post` + ciblage `id` & tableaux de taxonomies |
| `wp_list_posts` | `456` | `282` | Pagination, plage de dates, filtres auteur/catégorie/tag & énumérations de tri |
| `wp_list_users` | `271` | `120` | Filtrage rôle/contexte sans champs de pagination `per_page`/`page` |
| `wp_switch_auth_method` | `265` | `229` | Schéma de bascule multi-authentification (`app-password`, `jwt`, `cookie`, etc.) |

---

## Risque de coût en couche 2 : absence de pagination et extractions HTML Gutenberg rendues

Même après avoir replié le schéma de `10 384` tokens à `387` tokens, le **gonflement des charges utiles en couche 2 (`tools/call`)** peut rapidement saturer une session d'édition WordPress :

- **19 outils de lecture/liste dépourvus de limites `per_page`/`page` dans le schéma :** En particulier, des outils tels que `wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_get_page_revisions` et `wp_seo_site_audit` n'exposent aucun plafond `per_page` ni `page` dans `inputSchema`. Sur des sites matures comptant des dizaines d'extensions, des centaines de comptes utilisateurs ou de longs historiques de révisions, un seul appel déverse un tableau JSON non borné.
- **HTML rendu + blocs Gutenberg (`wp_list_posts`, `wp_get_post`, `wp_get_post_revisions`) :** Les objets REST WordPress renvoient à la fois les champs bruts et rendus HTML (`content.rendered`, `excerpt.rendered`), de verbeux commentaires de blocs Gutenberg `<!-- wp:paragraph -->`, des blocs méta Yoast/SEO et des tableaux hypermédias HAL `_links` sur chaque enregistrement d'article.
- **Invalidation du cache de prompt pendant les prévisualisations de publication :** Basculer entre vérifications d'administration WordPress, retouches CSS ou débogage d'extensions dépasse régulièrement la fenêtre TTL de 5 minutes du cache de prompt, refacturant en plein chaque charge utile REST non élaguée de l'historique.

### Mesures pratiques d'atténuation en couche 2 pour WordPress MCP

1. **Toujours borner `per_page` (ex. `5`–`10`) et filtrer par `status` :** Sur `wp_list_posts` et les autres endpoints paginés, gardez un `per_page` faible au lieu de tirer des lots par défaut de 10 à 100 articles.
2. **Éviter les audits complets de site et les extractions de révisions en cours d'édition :** Traitez `wp_get_post_revisions`, `wp_search_site` et `wp_seo_site_audit` comme des diagnostics ciblés plutôt que comme des vérifications systématiques.
3. **Évaluer `WordPress/mcp-adapter` vs `mcp-diet` + `Terse` :** Si votre infrastructure supporte l'API Abilities de WordPress 6.8+ via `WordPress/mcp-adapter` (GPL-2.0), vous obtenez nativement la découverte en 3 méta-outils ; si vous utilisez `docdyhr/mcp-wordpress` via `stdio`, enveloppez-le avec `hardfence mcp-diet` (`10 384 → 387` tok + garde-fou de troncature `>16KB`) et empilez éventuellement **Terse** lors de lectures groupées de tableaux structurés d'articles.

---

## Comparatif de 6 outils de réduction de tokens MCP pour les flux WordPress

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Claude API & Claude Code uniquement | ~85 % de réduction initiale | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local pour des flux WordPress sous Claude uniquement |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % de réduction initiale | Cœur Rust ; CLI Python / TS / Rust | Solide pour relier outils locaux et endpoints HTTP/OAuth distants |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon local Go compilé + Web UI | Contourne proprement le plafond de 40 outils de Cursor + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace | Node.js + Docker Compose + Web GUI | Isole les serveurs `"WordPress CMS"` des outils de code via des espaces Web GUI |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ sur JSON verbeux (59,1 % API GitHub) | Proxy transparent Python `terse-mcp` | Déduplique les clés JSON REST WordPress répétitives ; ne réduit PAS le compte de 73 outils |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **96,3 %** sur WordPress (`10 384 → 387`) ; **99,6 %** sur base 5 serveurs (`193` outils, `99 331 → 387`) | Python 3.11+ stdlib pur, 0 dépendance externe | Ramène 73 outils sous le plafond de 40 outils de Cursor (`387` tok) + garde-fou `>16KB` |

### Compromis architecturaux honnêtes pour `hardfence` avec WordPress

- **Exige le transport `stdio` et Python `3.11+` :** `hardfence mcp-diet` enveloppe proprement les serveurs `stdio` locaux comme `npx -y mcp-wordpress`, mais n'offre ni Web UI ni proxy Streamable HTTP / OAuth distant si vous hébergez WordPress MCP à distance pour une équipe. Utilisez **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **MetaMCP** pour les endpoints HTTP distants.
- **Troncature stricte `>16KB` vs sérialisation sans perte :** Lorsque `wp_list_posts` ou `wp_get_post_revisions` renvoie `>16KB` de HTML Gutenberg, `hardfence` tronque avec des indications de pagination au lieu d'effectuer un repliement sans perte des clés JSON à la **Terse**.

---

## Auto-audit en 60 secondes et plan de configuration

```bash
# 1. Vérifier hors ligne si les 73 outils de WordPress cassent votre budget Tour 1 ou le plafond de 40 outils
uvx hardfence mcp-audit

# 2. Contrôler les transcriptions sur 7 jours (défauts de cache ou extractions wp_list_* non paginées)
uvx hardfence autopsy --days 7
```

- **Pile publication et e-commerce :** Envelopper `docdyhr/mcp-wordpress` (`10 384` tok) aux côtés de [Shopify Dev MCP](./shopify.md) (`7 459` tok) et [Stripe MCP](./stripe.md) (`6 357` tok) dans `mcp-diet` réduit `100` outils en amont (`24 200` tokens) à **2 méta-outils de micro-noyau (`387` tokens/tour)**.

---

## Foire aux questions (FAQ)

### 1. Pourquoi la minification de schéma ne réduit-elle `docdyhr/mcp-wordpress` que de 17,0 % ?
Parce que chacun de ses `73` outils REST ne pèse déjà en moyenne que `142` tokens (`2 584` tokens de descriptions au total sur 73 outils). Retirer la prose laisse `8 623` tokens de paramètres REST structurels — le **repliement d'outils** (`10 384 → 387`, **-96,3 %**) ou une conception serveur à 3 méta-outils (`WordPress/mcp-adapter`) est donc indispensable.

### 2. `docdyhr/mcp-wordpress` atteint-il la limite des 40 outils de Cursor ?
Oui. Exposer `73` outils actifs dépasse le plafond de 40 outils de Cursor à moins de désactiver manuellement des groupes d'outils ou d'envelopper le serveur derrière un proxy de repliement BM25 (`hardfence mcp-diet`, `mcpproxy-go` ou Atlassian `mcp-compressor`), qui n'expose que 2 à 5 méta-outils au client.

### 3. Comment `docdyhr/mcp-wordpress` se compare-t-il à l'officiel `WordPress/mcp-adapter` ?
`docdyhr/mcp-wordpress` mappe directement les points d'API REST WordPress vers `73` outils plats (`10 384` tokens), ce qui est simple à configurer via npm (`mcp-wordpress@4.2.20`) mais lourd en contexte de couche 1. L'officiel `WordPress/mcp-adapter` (GPL-2.0) utilise **3 méta-outils** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) pour réaliser la découverte progressive nativement dans WordPress.

### 4. Quels outils WordPress MCP provoquent les pires explosions de contexte en couche 2 ?
Surveillez les `19` outils de lecture dépourvus de limites `per_page`/`page` (`wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_seo_site_audit`) ainsi que les appels `wp_list_posts` non paginés renvoyant le HTML rendu et les commentaires de blocs Gutenberg.

---

## Benchmarks associés et navigation

- [Index des benchmarks (Français)](../index.md)
- [Tableau maître comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Outils pairs : [Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
