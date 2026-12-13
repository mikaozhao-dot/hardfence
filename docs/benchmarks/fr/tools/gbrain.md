# Benchmark des tokens de GBrain MCP : 3 471 tokens bruts, mécanique du schéma `parameters` et référence à 5 serveurs

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [简体中文](../../zh-CN/tools/gbrain.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

GBrain MCP joue le rôle de couche persistante de connaissances projet et de mémoire épisodique dans une station de travail IA multi-serveurs. Face aux adaptateurs OpenAPI SaaS géants, sa surface paraît modeste sur le papier : seulement **9 outils** totalisant **3 471 tokens/tour**. Pourtant, dans les piles de production réelles, GBrain tourne rarement seul — il siège aux côtés d'éditeurs vidéo, d'inspecteurs de navigateur et d'assistants de timeline, participant à une référence résidente de poste de travail de **193 outils, 99 331 tokens/tour** que `hardfence mcp-diet` replie à **387 tokens/tour (-99,6 %)**.

---

## Source des données et métriques de référence

| Indicateur | Valeur mesurée | Notes |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | Cache MCP local de station Antigravity (9 définitions JSON d'outils en cache) |
| **Outils exposés** | **9** | `context_pack`, `correct`, `delta`, `entity`, `forget`, `recall`, `remember`, `request_tools`, `synthesize` |
| **Empreinte brute du schéma (Couche 1)** | **3 471 tokens / tour** | Moyenne de **386 tokens / outil** |
| **Empreinte de schéma minifié** | **3 095 tokens / tour** | Seulement **-10,8 %** de réduction via `minify_tool_schema()` seul |
| **Empreinte repliée (`mcp-diet`)** | **387 tokens / tour** | **88,9 %** de réduction en Couche 1 (`3 471 → 387`, et **-99,6 %** sur la pile 5 serveurs) |
| **Étiquette principale de gonflement** | `Deep schemas` | 85,4 % (`2 963` tok) résident dans les schémas structurés `parameters` |

### Position dans la référence immuable à 5 serveurs

Parce que les serveurs de base de connaissances restent montés dans chaque session de code, d'écriture et de montage, le schéma de GBrain demeure en permanence dans le préfixe du tour 1 aux côtés de ponts beaucoup plus lourds :

| Serveur MCP | Rôle dans la pile du poste | Outils | Tokens bruts de schéma / tour | Moyenne de tokens par outil |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | Timeline NLE, Couleur, Media Pool, Deliver | 37 | 39 780 | 1 075 |
| `libtv` | Canevas vidéo/image génératif et storyboards | 70 | 38 413 | 549 |
| `chrome-devtools` | Inspection navigateur et vérification de publication | 33 | 9 165 | 278 |
| `editroom` | Assemblage de timeline et aides audio/sous-titres | 44 | 8 502 | 193 |
| `gbrain` | Base de connaissances projet et mémoire de script | 9 | 3 471 | 386 |
| **Sous-total (5 serveurs actifs)** | **Référence immuable à 5 serveurs** | **193** | **99 331** | **515** |

Replier ces cinq serveurs derrière `hardfence mcp-diet` fait passer le catalogue combiné de 193 outils de **99 331** à **387 tokens/tour (-99,6 %)**.

---

## Diagnostic de schéma Couche 1 : pourquoi la minification entame à peine GBrain

L'inspection des définitions JSON brutes des 9 outils GBrain révèle deux particularités structurelles qui distinguent GBrain des serveurs à prose verbeuse comme [Obsidian MCP](../tools/obsidian.md) :

1. **Prose ultra-concise, clé `parameters` dense (85,4 % de la charge de schéma)** : Contrairement aux serveurs MCP standards qui placent les schémas de paramètres sous `inputSchema`, le cache de poste de GBrain utilise la clé `parameters` (`2 963` tokens sur `3 471`, soit **85,4 %**), tandis que les chaînes `description` de premier niveau ne consomment que **369 tokens** sur l'ensemble des 9 outils (~41 tokens par outil). Dans le catalogue, les schémas atteignent une **profondeur d'imbrication de 7** avec **12 blocs enum (45 valeurs)**. Comme il n'y a presque aucune prose superflue à retirer, normaliser et minifier via `minify_tool_schema()` ne réduit que de **-10,8 %** (`3 471 → 3 095` tokens) — faisant du repliement paresseux par proxy (`3 471 → 387`, **88,9 %**) le seul levier significatif en Couche 1.
2. **Divulgation progressive intégrée `request_tools`** : GBrain expose lui-même un outil dédié `request_tools` (`142` tokens) acceptant `{tools: [...]}` ou `{surface}` pour s'étendre à la demande au-delà de ses 9 verbes mémoire centraux. Même un moteur de connaissances à 9 outils reconnaît qu'exposer d'emblée chaque surface spécialisée nuit à l'efficacité contextuelle et à la précision de sélection.

### Top 5 des outils les plus lourds dans GBrain MCP

| Nom de l'outil | Tokens bruts | Tokens minifiés (normalisés) | Facteur principal du schéma |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | Paramètres d'écriture entité/assertion imbriqués et enums type/portée |
| `context_pack` | **632** | 576 | Contrôles de récupération multi-emplacements (budget d'entités, fils ouverts, faits chauds) |
| `recall` | **613** | 587 | Mode de requête, filtres temporels/entités et sélecteurs d'enums structurés |
| `correct` | **474** | 435 | Références de cible de révision, assertions de remplacement et champs de confiance |
| `delta` | **337** | 310 | Bornes de diff curseur/horodatage et paramètres de type de changement |

*(Les quatre outils restants — `entity` à `258`, `forget` à `155`, `request_tools` à `142` et `synthesize` à `124` — composent le reste de l'empreinte de `3 471` tokens.)*

---

## Risques de gonflement des réponses Couche 2 (`tools/call`)

Pour un serveur mémoire à 9 outils, les réponses d'exécution Couche 2 dépassent rapidement le schéma de `3 471` tokens lors des sessions multi-tours de recherche ou d'édition :

- **Explosions d'entités `context_pack`** : Appeler `context_pack` tôt dans une session peut regrouper de multiples fiches d'entités, fils ouverts et faits chauds dans une seule charge JSON/Markdown dense rejouée à chaque tour ultérieur.
- **Balayages `recall` sans portée** : Des requêtes `recall` larges sans ID d'entité ni filtres thématiques serrés renvoient des extraits historiques redondants issus de dizaines de sessions passées.
- **Sorties multi-pages `synthesize`** : `synthesize` agrège des synthèses de connaissances citées entre pages qui dépassent facilement `8KB–20KB` lors de l'extraction de longs historiques projet.

**Mesures pratiques en Couche 2** : Interrogez `entity` ou `delta` borné par curseur avant de déclencher de larges balayages `context_pack` ou `synthesize`, gardez actif le rail déterministe de troncature `>16KB` de `mcp-diet` comme plafond de sécurité, et évitez de répéter les appels `recall` lorsque les fiches d'entités précédentes sont déjà épinglées dans la transcription active.

---

## Comparaison de 6 solutions de réduction des tokens MCP

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Anthropic & Claude Code uniquement | ~85 % de réduction de schéma initiale | Intégré (`defer_loading: true`), 0 processus extra | Zéro middleware ; alignement natif sur le cache de prompt |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70–97 % de réduction initiale | Cœur Rust ; paquets Python / TS / Rust + CLI | Modes de compression matures + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon proxy local Go compilé + Web UI | Quarantaine Tool Poisoning Attack (TPA) & analyse SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Passerelle Docker / Node.js + BDD + Web GUI | Frontières visuelles d'espaces de travail (ex. Vidéo vs Code) |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40–80 %+ sur sorties JSON verbeuses | Proxy `stdio` transparent Python `terse-mcp` | Sérialisation sans perte `__terse_dict__` / `__terse_table__` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **88,9 %** sur GBrain (`3 471 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe | Repliement BM25 `<0.2ms` zéro dép. + diagnostic `token-autopsy` |

### Évaluation des compromis pour GBrain et les piles multi-serveurs

- **Anthropic Tool Search (`defer_loading`)** : Idéal si vous utilisez GBrain uniquement dans Claude Code ou l'API Messages d'Anthropic et souhaitez zéro processus local. Toutefois, `defer_loading` ne s'exporte pas vers Cursor, Codex CLI ou Antigravity et n'offre aucun garde-fou sur les réponses Couche 2.
- **Atlassian Labs `mcp-compressor`** : Solide option multi-clients lorsque vous mélangez des serveurs `stdio` locaux comme GBrain avec des passerelles distantes Streamable HTTP/OAuth (telles que [Confluence MCP](../tools/confluence.md)). Son drapeau optionnel `--shrinkfit` tronque aussi les réponses dépassant 20 000 chars, mais il ne propose pas d'autopsie hors ligne de facturation.
- **`mcpproxy-go`** : Justifie le cycle de vie d'un démon Go si votre pile GBrain cohabite avec des serveurs MCP communautaires non vérifiés où la quarantaine TPA et les portes d'approbation d'exécution comptent.
- **MetaMCP** : Utile pour séparer l'espace de connaissances de GBrain des serveurs lourds de code ou d'infrastructure via une Web GUI, bien qu'à l'intérieur d'un espace actif il n'effectue pas de repliement BM25 automatique par tour.
- **Terse** : Complémentaire plutôt que correctif autonome pour GBrain — Terse laisse intacts les `3 471` tokens (ou `99 331` à l'échelle de la pile 5 serveurs) de schémas Couche 1, donc empilez-le derrière un réducteur Couche 1 uniquement si `recall` ou `context_pack` produit de grands tableaux JSON répétitifs.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** : Réduit GBrain (`9` outils, `3 471` tokens) et ses serveurs de station co-montés (`193` outils, `99 331` tokens) à **387 tokens/tour (-99,6 %)** sans aucune dépendance externe. **Compromis honnêtes** : `mcp-diet` est `stdio` uniquement aujourd'hui (pas de Web UI, pas de proxy Streamable HTTP ou OAuth), requiert **Python 3.11+**, et impose un rail strict de troncature `>16KB` plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit CLI en 60 secondes et guide de décision

Mesurez la part exacte du budget au tour 1 réellement consommée par GBrain et ses serveurs voisins dans votre environnement (lecture seule, zéro appel réseau) :

```bash
uvx hardfence mcp-audit
```

Inspectez ensuite les sessions passées pour vérifier si les préfixes de schéma au tour 1 ou les réponses multi-pages `synthesize` / `context_pack` tirent vos dépenses :

```bash
uvx hardfence autopsy --days 7
```

- **Si GBrain tourne seul (`9` outils, `3 471` tok/tour)** : Le repliement seul économise **88,9 %** (`3 084` tokens/tour), rentable sur les pipelines à nombreux tours ou sous-agents, quoique secondaire par rapport à la maîtrise des charges `synthesize`.
- **Si la pile complète à 5 serveurs tourne ensemble (`193` outils = `99 331` tok/tour)** : Repliez immédiatement toute la pile `.mcp.json` avec `mcp-diet` (`387` tok/tour, **-99,6 %**), `mcp-compressor` ou `defer_loading` — en éliminant près de 100k tokens de démarrage à froid par tour.

---

## Foire aux questions (FAQ)

### 1. Vaut-il la peine de replier GBrain MCP quand il n'a que 9 outils (3 471 tokens) ?
Totalement isolé, `3 471` tokens est modéré — mais sur ses 9 outils, la moyenne est de **386 tokens par outil**, soit plus du double d'[Obsidian MCP](../tools/obsidian.md) (`181` tok/outil). Parce qu'il est conçu comme compagnon mémoire permanent aux côtés de serveurs plus lourds (la référence à 5 serveurs totalise **193 outils = 99 331 tokens/tour**), l'intégrer au micronoyau partagé de **387 tokens** de `mcp-diet` (**-99,6 %** sur la pile) supprime 100 % de son coût marginal au tour 1 sans aucun surcoût.

### 2. Pourquoi la minification de schéma ne réduit-elle GBrain que de 10,8 % (`3 471 → 3 095`) ?
Sur ses 9 outils (`3 471` tokens au total), les descriptions sont déjà très concises (`369` tokens au total), tandis que **85,4 % (`2 963` tokens sur `3 471`)** résident dans les arbres structurés `parameters` et 12 définitions d'enums dans `remember`, `context_pack` et `recall`. Retirer commentaires et espaces via `minify_tool_schema()` ne supprime pas la structure de paramètres requise — seule la découverte paresseuse (`mcp-diet`, `mcp-compressor` ou `defer_loading`) fait chuter le coût de schéma inactif à `387` tokens/tour.

### 3. Le `request_tools` intégré de GBrain remplace-t-il un proxy de repliement ?
`request_tools` résout la divulgation progressive *à l'intérieur* de GBrain lorsqu'il s'étend au-delà de ses 9 outils principaux, mais les 9 schémas de base (`3 471` tokens) se chargent toujours au tour 1, et `request_tools` ne peut pas replier des serveurs co-montés comme [Notion MCP](../tools/notion.md) (`23 921` tok) ou DaVinci Resolve (`39 780` tok). Un proxy externe gère le repliement inter-serveurs de manière uniforme.

### 4. Comment éviter que `context_pack` et `synthesize` ne saturent le contexte en milieu de session ?
Ciblez les requêtes avec `delta` ou des lectures `entity` unitaires avant de demander des bundles `context_pack` complets, et gardez le plafond de réponse de `16KB` de `hardfence mcp-diet` activé afin que les sorties multi-pages `synthesize` surdimensionnées tronquent proprement au lieu d'empoisonner les tours suivants.

---

## Benchmarks associés et navigation

- **Table maîtresse phare** : [Benchmark réel des tokens de 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie** : [Benchmark MCP Bases de données, Connaissances & Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pairs** : [Obsidian MCP](../tools/obsidian.md) · [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md)
- **Répertoire** : [Index des benchmarks](../index.md)
