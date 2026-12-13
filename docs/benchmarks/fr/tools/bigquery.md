# Benchmark du coût en tokens et guide d'optimisation de BigQuery MCP (`googleapis/mcp-toolbox`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [简体中文](../../zh-CN/tools/bigquery.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

La boîte à outils officielle de Google Cloud [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (configuration préconstruite `bigquery.yaml`) adopte une approche disciplinée de la conception de schémas en Couche 1. Sur **`9` outils d'analyse et de catalogue**, son empreinte brute `tools/list` n'est que de **`1 964` tokens par tour** — avec des blocs `description` totalisant seulement **`144` tokens sur l'ensemble du serveur**. Replier BigQuery derrière `hardfence mcp-diet` abaisse le surcoût du tour 1 de **`80,3 %`** (`1 964 → 387` tokens/tour).

Pourtant, quiconque a déjà pointé un agent IA vers un entrepôt Google BigQuery de production sait que `1 964` tokens en Couche 1 sont rarement la vraie mauvaise surprise sur la facture. **La Couche 2 (réponses `tools/call`) domine la consommation de tokens de BigQuery MCP** : un seul appel `get_table_info` sur une table d'événements large dotée de champs imbriqués `RECORD`/`STRUCT`, ou un vidage `list_table_ids` / `execute_sql` non borné, injecte couramment **10×–50×** plus de tokens que tout le catalogue de Couche 1.

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `BigQuery MCP (googleapis/mcp-toolbox)` | Jeu d'outils BigQuery préconstruit (`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`) |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait de [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`commit a06773c5df4df550eec0bc52e43f3d336a70c5b5`) |
| **Outils exposés** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **Empreinte brute `tools/list`** | **1 964 tok/tour** | `144` tok de description + `1 660` tok d'`inputSchema` (`218` en moyenne par outil) |
| **Empreinte de schéma minifié** | **1 529 tok/tour** | `-22,1 %` via `minify_tool_schema()` (les descriptions sont déjà minimales) |
| **Replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 80,3 %** (micronoyau fixe `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Compact` | Schémas Couche 1 sobres ; **la Couche 2 (métadonnées `RECORD`/`STRUCT` et lignes SQL) domine** |

---

## Analyse Couche 1 : schémas BI et ML compacts (`1 964` tokens)

À la différence de [Redis MCP](../tools/redis.md) (`57,2 %` de prose) ou de [MongoDB MCP](../tools/mongodb.md) (AST de `34 827` tok), `googleapis/mcp-toolbox` garde ses descriptions concises (`144` tok au total sur 9 outils) et concentre `84,5 %` (`1 660` tok) dans des paramètres analytiques typés `inputSchema` :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | `27` desc / `498` `inputSchema` | 6 propriétés d'analyse de contribution BigQuery ML multidimensionnelle (`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | `20` desc / `267` `inputSchema` | 8 propriétés de ciblage Dataplex/catalogue (`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize`, etc.) |
| `ask_data_insights` | **217** | 151 | `36` desc / `163` `inputSchema` | Prompt d'analyse conversationnelle + tableau `table_references` |
| `forecast` | **202** | 202 | `12` desc / `174` `inputSchema` | Propriétés de prévision temporelle BigQuery ML (`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | `8` desc / `158` `inputSchema` | Filtres `project`, `dataset`, `limit` et `prefix` |

Les quatre autres outils — `list_dataset_ids` (`155` tok), `get_table_info` (`127` tok), `execute_sql` (`118` tok) et `get_dataset_info` (`112` tok) — sont remarquablement légers. Notez un point subtil : **replier `bigquery` via `hardfence mcp-diet` réduit de `80,3 %` (`1 964 → 387` tokens/tour)**, ce qui devient immédiatement rentable dès que BigQuery partage `.mcp.json` avec des serveurs cloud, navigateur ou de bases de données (à titre de comparaison, la pile de référence à 5 serveurs passe `193` outils de `99 331 → 387` tok/tour, `-99,6 %`).

---

## Analyse Couche 2 : pourquoi la dépense de tokens BigQuery MCP explose à l'exécution

Dans les entrepôts BigQuery, la **Couche 2 (réponses `tools/call`)** est le véritable gouffre budgétaire :

1. **Schémas de tables imbriqués `RECORD` / `STRUCT` (`get_table_info`)** : Les tables BigQuery d'entreprise (exports d'événements GA4, exports de facturation, journaux de télémétrie) définissent souvent **100–400+ colonnes avec sous-champs imbriqués `RECORD` (`REPEATED` / `STRUCT`)**. Appeler `get_table_info` renvoie tout l'arbre de schéma JSON — noms de colonnes, champs imbriqués, descriptions, modes et métadonnées de partitionnement — consommant facilement `15KB–80KB` par table !
2. **Jeux de données à plusieurs milliers de tables (`list_table_ids` / `search_catalog`)** : Appeler `list_table_ids` sans `limit` ni `prefix` stricts (surtout sur des tables partitionnées par date `events_YYYYMMDD` !) ou `search_catalog` sans petit `pageSize` inonde le contexte de milliers d'identifiants de tables.
3. **Jeux de résultats analytiques larges (`execute_sql`)** : Lancer `execute_sql` sans exécuter d'abord `dry_run: true` — ou renvoyer de larges agrégations analytiques sans `LIMIT` — introduit à la fois un gonflement de tokens et un risque de facturation BigQuery au volume scanné.

### Liste de contrôle pratique pour BigQuery
- **Utilisez d'abord `execute_sql(..., dry_run=true)`** : BigQuery MCP expose explicitement un booléen `dry_run` sur `execute_sql` ! Validez la syntaxe SQL et les octets estimés traités avant l'exécution réelle.
- **Interrogez `INFORMATION_SCHEMA.COLUMNS` avec `SELECT column_name, data_type` au lieu d'un `get_table_info` aveugle sur les méga-tables** : Filtrez par préfixe ou noms de colonnes de premier niveau lorsque vous n'avez besoin que de quelques champs imbriqués.
- **Passez toujours `prefix` + `limit` sur `list_table_ids` et `pageSize` sur `search_catalog`** : Empêchez les tables partitionnées `events_2026*` d'inonder le tour 2.
- **Protégez les charges Couche 2** : Appuyez-vous sur le rail de troncature `>16KB` de `hardfence mcp-diet` comme disjoncteur de sécurité, et empilez `Terse` (`__terse_table__`) si votre flux extrait des tables analytiques multi-lignes sous 50KB qui profitent d'une déduplication sans perte des clés.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les piles BigQuery

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % initialement sur grands catalogues | Intégré (`defer_loading: true`), 0 processus extra | Zéro processus supplémentaire pour l'analytique purement Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % initialement (`--shrinkfit` >20k chars) | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Très adapté si `mcp-toolbox` tourne sur Streamable HTTP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Prend en charge HTTP/SSE distant + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Isole les outils `"BI / Warehouse"` dans un espace dédié |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; **40 %–80 %+ sur lignes tabulaires** | Proxy `stdio` transparent Python (`terse-mcp`) | **Meilleur ROI Couche 2 sur les JSON `execute_sql` et `get_table_info`** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **80,3 %** sur BigQuery (`1 964 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Repliement BM25 zéro dép. + plafond `16KB` + `token-autopsy` |

### Compromis architecturaux honnêtes
- **Anthropic `defer_loading` / Tool Search** diffère les outils ML/BI de BigQuery dans Claude Code sans proxy, mais reste réservé à Anthropic et ne peut pas compresser les réponses larges d'`execute_sql` ou `get_table_info`.
- **Atlassian `mcp-compressor`** est particulièrement attractif si vous déployez `googleapis/mcp-toolbox` comme service distant Streamable HTTP / OAuth (`--shrinkfit` élague aussi les réponses >20 000 chars), bien qu'il ajoute des dépendances compilées Rust/PyO3 et manque d'autopsie hors ligne de facturation.
- **`mcpproxy-go`** fonctionne aussi bien sur des déploiements `stdio` que HTTP/SSE distants de `mcp-toolbox` avec découverte BM25 et quarantaine TPA, au prix d'un démon Go persistant.
- **MetaMCP** isole proprement BigQuery des espaces d'ingénierie logicielle via Docker + Web GUI, mais dans l'espace actif il ne replie pas les schémas et ne compresse pas les sorties SQL de Couche 2.
- **Terse** (`terse-mcp`) s'attaque au vrai point sensible de BigQuery (**Couche 2**) — dédupliquant sans perte les lignes analytiques répétitives d'`execute_sql` et les tableaux de schémas imbriqués de `get_table_info` via `__terse_table__` — tout en laissant la Couche 1 intacte s'il n'est pas empilé sous un réducteur Couche 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** replie `bigquery` avec les serveurs `stdio` locaux à `387` tokens/tour (`80,3 %` de réduction) et impose un plafond strict de troncature `>16KB`. **Compromis honnêtes** : `hardfence` est `stdio` uniquement aujourd'hui (pas de Web UI, pas de proxy Streamable HTTP/OAuth distant pour les instances `mcp-toolbox` hébergées), requiert Python `3.11+` et tronque les sorties `>16KB` avec indices de pagination plutôt que par sérialisation structurelle sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

```bash
# 1. Mesurer hors ligne l'empreinte Couche 1 de BigQuery + MCP compagnons (0 appel réseau)
uvx hardfence mcp-audit

# 2. Vérifier si les vidages execute_sql / get_table_info Couche 2 dominent vos coûts
uvx hardfence autopsy --days 7
```

- **Si vous exécutez `mcp-toolbox` via `stdio` local** : Regroupez BigQuery dans `hardfence mcp-diet` (`1 964 → 387` tok/tour, `80,3 %` de réduction) pour obtenir le repliement Couche 1 + le rail de sécurité `>16KB`, et ajoutez éventuellement **Terse** pour une compression tabulaire sans perte d'`execute_sql`.
- **Si vous vous connectez à un point d'accès `mcp-toolbox` distant Streamable HTTP** : Envisagez **Atlassian `mcp-compressor`** ou **`mcpproxy-go`** puisque `hardfence` ne supporte actuellement que le transport `stdio`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi BigQuery MCP est-il étiqueté `Compact` à 1 964 tokens alors que les factures d'entrepôts sont réputées élevées ?
Parce que `bigquery.yaml` dans `googleapis/mcp-toolbox` maintient les chaînes `description` à seulement `144` tokens sur `9` outils (`1 964` tokens bruts au total). La consommation massive de tokens dans BigQuery survient en **Couche 2 (`tools/call`)** lorsque `get_table_info` vide des colonnes `RECORD`/`STRUCT` imbriquées ou qu'`execute_sql` renvoie de larges tables analytiques.

### 2. Quelle est la meilleure pratique SQL pour économiser des tokens sur BigQuery MCP ?
Passez `dry_run: true` sur `execute_sql` avant toute requête exploratoire, évitez `SELECT *` sur les larges tables `RECORD`, et interrogez `INFORMATION_SCHEMA.COLUMNS` avec des filtres `WHERE table_name = ...` étroits au lieu d'extraire inutilement des arbres `get_table_info` à 400 colonnes.

### 3. `mcp-diet` fonctionne-t-il si j'exécute `googleapis/mcp-toolbox` en Streamable HTTP distant ?
Non — `hardfence mcp-diet` ne prend actuellement en charge que le transport `stdio`. Si votre instance `mcp-toolbox` tourne à distance sur Streamable HTTP ou OAuth, utilisez **Atlassian `mcp-compressor`** ou **`mcpproxy-go`**, ou lancez `mcp-toolbox --stdio` localement derrière `mcp-diet`.

### 4. Dois-je associer un réducteur Couche 1 à `Terse` pour l'analytique BigQuery ?
Oui, si vous renvoyez fréquemment 20–100+ lignes de résultats uniformes depuis `execute_sql`. Empiler `Terse` (`__terse_table__`) en Couche 2 avec un réducteur Couche 1 (`mcp-diet` / `mcp-compressor`) traite à la fois le schéma de `1 964` tokens et les clés répétitives des lignes analytiques.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens PostgreSQL MCP](../tools/postgresql.md)
- [Benchmark des tokens MySQL MCP](../tools/mysql.md)
- [Benchmark des tokens MongoDB MCP](../tools/mongodb.md)
