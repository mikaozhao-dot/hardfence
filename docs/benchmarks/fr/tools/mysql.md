# Benchmark du coût en tokens de MySQL MCP (`benborla/mcp-server-mysql`) et analyse honnête du surcoût négatif

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [简体中文](../../zh-CN/tools/mysql.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

La plupart des benchmarks de tokens MCP se focalisent sur des catalogues d'entreprise obèses de 50 ou 100 outils. [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) démontre exactement la leçon d'ingénierie inverse : **lorsqu'un serveur MCP amont est déjà ultra-minimal, l'encapsuler seul derrière un proxy de repliement de schéma augmente en fait votre facture de tokens.**

Mesuré directement à partir de sa définition source (`index.ts` lignes 51–180), `benborla/mcp-server-mysql` expose **1 outil** (`mysql_query`) consommant seulement **`77` tokens bruts** par tour. Parce que `hardfence mcp-diet` expose un micronoyau fixe de `387` tokens (`mcp_discover` + `mcp_invoke`), replier `mysql` isolément ajoute **`+310` tokens par tour (réduction de `-402,6 %`)**. Une ingénierie honnête exige de signaler explicitement les configurations à retour négatif — et de réserver le repliement de schéma aux bundles multi-serveurs ou aux catalogues typés plus riches comme `googleapis/mcp-toolbox` (`mysql.yaml`, 11 outils).

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `MySQL MCP (benborla/mcp-server-mysql)` | Exécution SQL en lecture seule à outil unique (`index.ts:51-180`) |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait de [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) (`commit b9c714e182422b9f18437242b80cf003adf1c7ea`) |
| **Outils exposés** | **1** | `mysql_query` (paramètre chaîne `sql`) |
| **Empreinte brute `tools/list`** | **77 tok/tour** | `22` tok de description + `38` tok d'`inputSchema` (`77` en moyenne par outil) |
| **Empreinte de schéma minifié** | **77 tok/tour** | Variation `0 %` (déjà minimal) |
| **Replié seul (`hardfence mcp-diet`)** | **387 tok/tour** | **-402,6 % (`+310` tok de surcoût si encapsulé seul !)** |
| **Classification du gonflement** | `Compact` | Cas limite à surcoût négatif en repliement isolé ; surveillez les résultats SQL de Couche 2 |

---

## Analyse Couche 1 : pourquoi le repliement isolé coûte plus cher que l'exposition brute

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | `22` desc / `38` `inputSchema` | Une seule propriété requise chaîne `sql` (`depth 3`, `1` prop, `0` enum) |

Tout proxy de repliement de schéma porte un coût de micronoyau non nul (`387` tokens pour `mcp-diet`, et des schémas enveloppes comparables pour `mcp-compressor` ou `mcpproxy-go`). Cela crée un seuil mathématique d'équilibre très net :
- **Exécuter `benborla/mcp-server-mysql` seul** : `mysql_query` brut coûte `77` tokens/tour ; l'encapsuler seul dans `mcp-diet` coûte `387` tokens/tour — **une perte nette de `310` tokens (`-402,6 %`)**, plus un aller-retour `mcp_discover` supplémentaire avant même que l'agent n'exécute sa première requête. **Ne repliez jamais un serveur à 1 outil de `77` tokens tout seul.**
- **Regrouper `mysql` dans une pile `.mcp.json` multi-serveurs** : Dès que vous montez `mysql` aux côtés de serveurs plus lourds — tels que [MongoDB MCP](../tools/mongodb.md) (`34 827` tok), [Supabase MCP](../tools/supabase.md) (`10 500` tok), [Redis MCP](../tools/redis.md) (`8 328` tok), ou une station de travail multi-outils à 5 serveurs (`193` outils = `99 331` → `387` tok/tour, réduction de `99,6 %`) — le micronoyau de `387` tokens est déjà amorti par les voisins lourds. Ajouter `mysql_query` à cet index BM25 partagé ajoute alors **`0` token marginal en Couche 1**, tout en économisant les `77` tokens sur les tours qui ne touchent jamais à MySQL.
- **Serveur alternatif typé MySQL à 11 outils** : À l'opposé, `googleapis/mcp-toolbox` propose `mysql.yaml` avec `11` outils typés (`execute_sql`, `list_tables`, etc.), où le coût de schéma de Couche 1 passe dans les milliers de tokens et où le repliement dans une pile GCP/BDD mixte génère des économies positives.

---

## Analyse Couche 2 : où les serveurs MySQL MCP minimaux consomment encore le contexte

Parce que `benborla/mcp-server-mysql` fait transiter *chaque* inspection de métadonnées et *chaque* lecture de données par un unique outil générique `mysql_query` (sans paramètre dédié `list_tables`, `describe_table` ou `limit` dans le schéma), **100 % du gaspillage réel de tokens survient en Couche 2 (`tools/call`)** :

1. **Requêtes `SELECT *` sans borne** : Sans champ `limit` obligatoire dans `inputSchema`, les agents lancent couramment `SELECT * FROM orders` ou `SELECT * FROM users` en phase exploratoire, déversant des centaines de larges objets JSON de lignes dans la transcription de conversation.
2. **Vidages verbeux d'`INFORMATION_SCHEMA.COLUMNS`** : Faute d'outil `describe_table` compact (contrairement à `get_object_details` de [PostgreSQL MCP](../tools/postgresql.md) ou `get_table_schema` de [SQLite MCP](../tools/sqlite.md)), les modèles exécutent fréquemment `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...`, renvoyant des dizaines de colonnes de métadonnées (`PRIVILEGES`, `CHARACTER_SET_NAME`, `COLLATION_NAME`, `EXTRA`, `GENERATION_EXPRESSION`) pour chaque colonne de la base.
3. **Clés JSON répétitives par ligne** : Renvoyer 50 lignes MySQL sous forme de tableau JSON d'objets répète chaque nom de colonne 50 fois en texte brut à chaque tour ultérieur.

### Liste de contrôle pratique pour MySQL
- **Projetez `INFORMATION_SCHEMA` explicitement** : Demandez aux agents (via `CLAUDE.md` / règles projet) de ne sélectionner que `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY` au lieu de `SELECT *` sur `INFORMATION_SCHEMA.COLUMNS`.
- **Imposez `LIMIT` + projection de colonnes** : Exigez des listes explicites de colonnes et `LIMIT 20` (ou `COUNT(*)` d'abord) lors des appels exploratoires à `mysql_query`.
- **Gardez les garde-fous de Couche 2 actifs même sans repliement Couche 1** : Si `mysql` se trouve dans un bundle `mcp-diet` multi-serveurs, le rail de troncature `>16KB` de `hardfence` empêche les débordements `SELECT *` incontrôlés d'empoisonner la session ; si vous traitez couramment de larges sorties MySQL multi-lignes sous 50KB sans troncature, empilez `Terse` (`__terse_table__`) pour dédupliquer sans perte les noms de colonnes répétés.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les flux MySQL

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % sur grands catalogues (inutile seul pour 77 tok) | Intégré (`defer_loading: true`), 0 processus extra | Garder `mysql_query` chargé par défaut ; différer les serveurs voisins lourds |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % sur grands catalogues (`--shrinkfit` >20k chars) | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Adapté aux bundles multi-serveurs ou HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale en piles multi-serveurs | Démon Go compilé + Web UI | Quarantaine TPA lorsqu'on mélange MySQL avec des MCP communautaires |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Isole les profils MySQL des outils lourds sans rapport |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; 40 %–80 %+ sur tableaux de lignes | Proxy `stdio` transparent Python (`terse-mcp`) | **Meilleur ROI autonome pour `mysql_query`**, compressant les larges tableaux de lignes |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **-402,6 % seul** (`77 → 387`) ; **99,6 %** en bundle 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Audit honnête (`mcp-audit`) signalant les micro-serveurs + plafond `16KB` |

### Compromis architecturaux honnêtes
- **Pourquoi `Terse` gagne ici en usage autonome** : Comme `benborla/mcp-server-mysql` n'a pratiquement aucun gonflement en Couche 1 (`77` tokens), **Terse** (`terse-mcp`) est le seul outil de la matrice à offrir des économies positives sur une session MySQL pure — dédupliquant les clés de colonnes répétées dans les tableaux de lignes de `mysql_query` via `__terse_table__` sans ajouter de façade Couche 1 de 387 tokens.
- **Anthropic `defer_loading` / Tool Search** fonctionne au mieux en laissant `mysql_query` *non différé* tout en différant les serveurs compagnons plus lourds, bien qu'il reste lié à Claude Code et à l'API Anthropic.
- **Atlassian `mcp-compressor` et `mcpproxy-go`** partagent la même physique de seuil d'équilibre que `mcp-diet` : ne placez `mysql` derrière eux que lorsque d'autres serveurs `stdio` ou HTTP/OAuth distants lourds sont actifs.
- **MetaMCP** permet de bâtir un espace minimal `"SQL-Only"` sous Docker/Node.js afin que les agents de code ne portent pas de serveurs sans rapport, au prix d'une infrastructure Docker/BDD supplémentaire.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** fournit le contrôle hors ligne `mcp-audit` qui vous avertit immédiatement lorsqu'un serveur pèse moins de `387` tokens. **Compromis honnêtes** : `mcp-diet` est `stdio` uniquement aujourd'hui (pas de Web UI ni de proxy HTTP/OAuth distant), requiert Python `3.11+`, ajoute `+310` tokens s'il encapsule `mysql` seul, et applique un plafond strict de troncature `>16KB` plutôt qu'un encodage tabulaire sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

Vérifiez si votre serveur MySQL est isolé ou caché au sein d'un goulot multi-serveurs :

```bash
# 1. Inspecter chaque serveur MCP de votre configuration hors ligne (0 appel réseau)
uvx hardfence mcp-audit

# 2. Vérifier si les réponses SELECT * en Couche 2 gonflent vos sessions MySQL
uvx hardfence autopsy --days 7
```

- **Si `benborla/mcp-server-mysql` est votre seul MCP (`77` tokens)** : Laissez-le sans enveloppe en Couche 1, et placez éventuellement **Terse** (`terse-mcp`) devant si vous extrayez de grands tableaux de lignes répétitifs.
- **Si `mysql` est co-monté avec des serveurs lourds** (par ex. [Redis MCP](../tools/redis.md), [MongoDB MCP](../tools/mongodb.md) ou [BigQuery MCP](../tools/bigquery.md)) : incluez-le dans un seul bundle `hardfence mcp-diet` afin de payer `387` tokens au total au lieu de `Σ(tous les serveurs) + 77`, tout en bénéficiant du garde-fou de troncature à `16KB` contre les débordements accidentels `SELECT *`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `hardfence mcp-diet` signale-t-il `-402,6 %` de réduction sur `benborla/mcp-server-mysql` ?
Parce que `benborla/mcp-server-mysql` expose un unique outil `mysql_query` ne coûtant que `77` tokens bruts, alors que le micronoyau `mcp_discover` + `mcp_invoke` de `mcp-diet` a une empreinte fixe de `387` tokens. Encapsuler un serveur de `77` tokens seul ajoute donc `310` tokens (`-402,6 %`). Vous ne réalisez un gain net que lorsque `mysql` partage ce micronoyau de `387` tokens avec des serveurs MCP plus lourds.

### 2. Tous les serveurs MySQL MCP ne pèsent-ils qu'environ 77 tokens ?
Non. `benborla/mcp-server-mysql` est volontairement un wrapper minimal à outil unique. D'autres implémentations — telles que `mysql.yaml` de `googleapis/mcp-toolbox` — définissent `11` outils typés (`execute_sql`, `list_tables`, etc.), qui se rapprochent bien davantage de [PostgreSQL MCP](../tools/postgresql.md) (`1 286` tok) ou [BigQuery MCP](../tools/bigquery.md) (`1 964` tok).

### 3. Quel outil de réduction de tokens aide réellement une configuration `benborla/mcp-server-mysql` autonome ?
**Terse** (`inth3shadows/terse`), car `100 %` du gonflement d'un serveur SQL à 1 outil survient en Couche 2 (tableaux de lignes `tools/call` et sorties `INFORMATION_SCHEMA`), et non en Couche 1 (`tools/list`).

### 4. Comment empêcher un agent de vider toute une table MySQL via `mysql_query` ?
Imposez `LIMIT` et une projection explicite des colonnes dans les instructions de votre agent, évitez `SELECT *` sur `INFORMATION_SCHEMA.COLUMNS`, et utilisez un rail de troncature `>16KB` (`hardfence mcp-diet` dans un bundle multi-serveurs) ou `mcp-compressor --shrinkfit` comme disjoncteur strict.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens PostgreSQL MCP](../tools/postgresql.md)
- [Benchmark des tokens SQLite MCP](../tools/sqlite.md)
- [Benchmark des tokens BigQuery MCP](../tools/bigquery.md)
