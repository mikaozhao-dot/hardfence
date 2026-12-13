# Benchmark du coût en tokens et guide d'optimisation de SQLite MCP (`jparkerweb/mcp-sqlite`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [简体中文](../../zh-CN/tools/sqlite.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

SQLite est la couche de persistance locale par défaut pour les prototypes, outils CLI, applications de bureau et jeux de tests — ce qui fait d'un serveur SQLite MCP l'un des premiers ponts de base de données montés dans Claude Code, Cursor, Codex CLI ou Antigravity. Lors du sondage de serveurs `stdio` locaux pour notre benchmark, nous avons également mis au jour un détail important de l'écosystème : l'ancien paquet Python d'Anthropic (`mcp-server-sqlite==2025.4.25`) plante sur les environnements modernes Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`), faisant de l'implémentation active Node/TypeScript [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite) (`npx -y mcp-sqlite :memory:`) la référence locale `stdio` fonctionnelle.

Mesuré directement par sonde `stdio` en direct, `jparkerweb/mcp-sqlite` expose **`8` outils** totalisant **`962` tokens bruts/tour**. Tandis que `hardfence mcp-diet` replie ces `8` outils à `387` tokens/tour (`59,8 %` de réduction), le schéma présente un artefact subtil du protocole MCP 2025 (`execution: {"taskSupport": "forbidden"}`) et une conception séparant CRUD et SQL dont les véritables risques de coûts apparaissent en **Couche 2 (`tools/call`) lors des lectures de tables non bornées**.

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `SQLite MCP (mcp-sqlite)` | Serveur stdio actif JS/TS `jparkerweb/mcp-sqlite` |
| **Source des données** | **Mesure locale sur poste** | Sonde stdio en direct : `npx -y mcp-sqlite :memory:` (`mcp_probe.probe_server`) |
| **Outils exposés** | **8** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **Empreinte brute `tools/list`** | **962 tok/tour** | `150` tok description + `577` tok `inputSchema` + `72` tok métadonnées `execution` (`120` en moyenne par outil) |
| **Empreinte de schéma minifié** | **742 tok/tour** | `-22,9 %` via `minify_tool_schema()` (supprime les métadonnées `execution` et élague les descriptions) |
| **Replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 59,8 %** (micronoyau fixe `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Metadata noise` | `7,5 %` (`72` tok) consacrés aux blocs de métadonnées `execution` MCP 2025 sur les 8 outils |

---

## Analyse Couche 1 : découpage CRUD et bruit de métadonnées `execution` MCP 2025

Contrairement aux enveloppes SQL à outil unique comme [MySQL MCP](../tools/mysql.md) (`77` tok, `mysql_query` uniquement), `jparkerweb/mcp-sqlite` sépare le CRUD structuré par table (`create_record`, `read_records`, `update_records`, `delete_records`) du SQL brut (`query`) et de l'inspection du catalogue (`db_info`, `list_tables`, `get_table_schema`) :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | `15` desc / `133` `inputSchema` | `table`, objet `data` et objet filtre `conditions` (`depth 5`, `3` props) |
| `read_records` | **152** | 124 | `19` desc / `103` `inputSchema` | `table`, `conditions`, `limit` et `offset` (`depth 5`, `4` props) |
| `delete_records` | **135** | 108 | `16` desc / `89` `inputSchema` | `table` et objet `conditions` (`depth 5`, `2` props) |
| `create_record` | **130** | 103 | `15` desc / `86` `inputSchema` | `table` et objet `data` (`depth 5`, `2` props) |
| `query` | **116** | 89 | `21` desc / `68` `inputSchema` | Chaîne `sql` paramétrée et tableau `values` (`depth 5`, `2` props) |
| `get_table_schema` | **95** | 67 | `20` desc / `44` `inputSchema` | Paramètre unique `tableName` |
| `db_info` | **80** | 53 | `25` desc / `27` `inputSchema` | Sonde sans argument du chemin/taille/nombre de tables |
| `list_tables` | **75** | 47 | `19` desc / `27` `inputSchema` | Énumérateur sans argument des tables utilisateur |

Principaux enseignements de l'inspection du JSON brut `tools/list` :
1. **`execution: {"taskSupport": "forbidden"}` ajoute `72` tokens (`7,5 %`) de pur bruit de métadonnées.** Chacun des `8` outils émet un objet `execution` identique (~9 tokens par outil). Bien que `72` tokens paraisse modeste isolément, cela explique pourquoi la minification fait immédiatement chuter `962 → 742` tokens (`-220` tokens sur `execution` + formulations verbeuses) sans modifier un seul nom de paramètre.
2. **ROI autonome modéré vs ROI élevé en bundle.** Replier `sqlite` seul (`962 → 387`, économisant `575` tok/tour) procure `59,8 %` de réduction — utile sur de longues sessions de 30 tours, quoique bien moindre que le repliement de [MongoDB MCP](../tools/mongodb.md) (`34 827` tok) ou [Redis MCP](../tools/redis.md) (`8 328` tok). Lorsque `sqlite` siège dans une pile multi-serveurs (comme la référence à 5 serveurs de `193` outils = `99 331` → `387` tok/tour, réduction de `99,6 %`), le repliement retire les `962` tokens à coût marginal nul de micronoyau.

---

## Analyse Couche 2 : `read_records` non borné et gonflement d'état SQLite local

Lors du débogage quotidien par agent, les pics de tokens SQLite viennent de la **Couche 2 (`tools/call`)** plutôt que de `tools/list` :

1. **`read_records` sans `limit` / `offset`** : Bien que `read_records` expose les propriétés optionnelles `limit` et `offset`, aucune n'est requise dans `inputSchema`. Un agent inspectant un `cache.db`, `analytics.sqlite` ou jeu de données extrait local sans `limit` rapatrie des milliers de lignes dans une seule charge JSON.
2. **Colonnes `TEXT` larges à BLOB/JSON via `query`** : Les bases SQLite locales stockent fréquemment des charges JSON sérialisées, captures HTML ou blobs base64 dans des colonnes `TEXT`. Un seul `SELECT * FROM events LIMIT 25` peut injecter `30KB–100KB` de chaînes JSON échappées dans l'historique de conversation.
3. **Découvertes répétées de schéma (`get_table_schema`)** : Sur des bases d'applications locales multi-tables (20–40 tables), les agents appellent souvent `list_tables` suivi d'appels séquentiels à `get_table_schema`, accumulant des tours redondants de métadonnées de colonnes.

### Liste de contrôle pratique pour SQLite
- **Fournissez toujours `limit` et `offset` sur `read_records`** (par ex. `limit: 20`), ou utilisez `query` avec une projection explicite des colonnes (`SELECT id, status, created_at` au lieu de `SELECT *`).
- **Évitez de vider les blobs `TEXT`** : Inspectez d'abord les longueurs via `SELECT id, length(payload) FROM events LIMIT 10` avant de lire les colonnes brutes.
- **Plafonnez automatiquement les réponses surdimensionnées** : Gardez actif le rail de troncature `>16KB` de `hardfence mcp-diet` (avec indices de pagination) ou placez `Terse` devant lorsque vous parcourez de larges tableaux de lignes homogènes.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les piles SQLite

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % initialement sur grands catalogues | Intégré (`defer_loading: true`), 0 processus extra | Zéro middleware pour les flux exclusivement Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % initialement (`--shrinkfit` >20k chars) | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Compression multi-clients + support HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Quarantaine TPA + analyse de sécurité SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Isole les outils BDD locaux des espaces SaaS/vidéo lourds |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; 40 %–80 %+ sur tableaux de lignes | Proxy `stdio` transparent Python (`terse-mcp`) | Déduplication sans perte `__terse_table__` sur `read_records` / `query` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **59,8 %** sur `mcp-sqlite` (`962 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Repliement BM25 zéro dép. + rail `16KB` + `token-autopsy` |

### Compromis architecturaux honnêtes
- **Anthropic `defer_loading` / Tool Search** évite tout processus wrapper local dans Claude Code et l'API Anthropic, mais ne se réutilise pas dans Cursor, Codex CLI ou Antigravity et laisse les vidages SQLite de Couche 2 non compressés.
- **Atlassian `mcp-compressor`** supprime le bruit de schéma et propose l'option `--shrinkfit` (>20k chars) sur `stdio` et Streamable HTTP/OAuth, au prix de dépendances compilées Rust/PyO3/napi-rs et sans autopsie de facturation de session.
- **`mcpproxy-go`** ajoute une quarantaine Tool Poisoning Attack (TPA) et une Web UI intégrée, utile pour exécuter des serveurs communautaires tiers mais plus lourd que nécessaire si `mcp-sqlite` est votre principal serveur local.
- **MetaMCP** isole les serveurs BDD locaux dans des espaces de travail Web GUI dédiés, bien que Docker + Node.js + une base de données dédiée soient disproportionnés pour un léger fichier SQLite local à moins d'utiliser déjà MetaMCP de manière centralisée.
- **Terse** (`terse-mcp`) cible exclusivement la Couche 2 — idéal quand `read_records` ou `query` renvoie de grands tableaux d'objets uniformes, mais ne réduit jamais à lui seul le schéma Couche 1 de `962` tokens.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** replie `mcp-sqlite` aux côtés de vos autres outils `stdio` à `387` tokens/tour sans dépendances ni appels réseau. **Compromis honnêtes** : `hardfence` ne gère que `stdio` aujourd'hui (pas de Web UI, pas de proxy Streamable HTTP ou OAuth distant), requiert Python `3.11+` et impose un plafond strict de troncature `>16KB` avec indices de pagination plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

```bash
# 1. Mesurer vos schémas SQLite locaux + MCP compagnons hors ligne (0 appel réseau)
uvx hardfence mcp-audit

# 2. Identifier si les charges query/read_records ou les préfixes de schéma dominent vos factures
uvx hardfence autopsy --days 7
```

- **SQLite autonome (`962` tok)** : Le repliement économise `575` tokens/tour (`59,8 %`) ; veillez tout autant à passer `limit` + `offset` à `read_records` et à exclure les colonnes blob `TEXT` de `SELECT *`.
- **Espace de travail multi-serveurs** : Regroupez `mcp-sqlite` dans `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) afin que les `8` outils SQLite se replient dans le micronoyau partagé à `387` tokens et héritent du rail de troncature `>16KB`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi avoir sondé `jparkerweb/mcp-sqlite` plutôt que le paquet officiel Python `mcp-server-sqlite` ?
Lors de notre sonde `stdio` locale, le paquet PyPI `mcp-server-sqlite==2025.4.25` a immédiatement planté sous Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`). L'implémentation JS/TS active `jparkerweb/mcp-sqlite` (`npx -y mcp-sqlite :memory:`) s'initialise proprement sur `stdio` et reflète l'usage réel actuel.

### 2. Que signifie l'étiquette `Metadata noise` dans le benchmark de SQLite MCP ?
Les `8` outils de `jparkerweb/mcp-sqlite` incluent un bloc MCP 2025 `execution: {"taskSupport": "forbidden"}` qui consomme `72` tokens (`7,5 %` de tout le serveur à `962` tokens) sans apporter aucune information de schéma utile au modèle pour appeler SQLite.

### 3. `mcp-diet` économise-t-il suffisamment sur `mcp-sqlite` pour valoir le coup ?
Sur `mcp-sqlite` seul (`962 → 387` tokens, réduction de `59,8 %`), il économise `575` tokens/tour tout en ajoutant le rail de sécurité `>16KB` contre les appels `read_records` non bornés. Son ROI grimpe fortement dès que `sqlite` partage le micronoyau de `387` tokens avec des serveurs BDD, navigateur ou SaaS plus lourds.

### 4. Vaut-il mieux utiliser `read_records` ou `query` pour minimiser les tokens en Couche 2 ?
Utilisez `read_records` avec `limit` et `offset` explicites pour des recherches filtrées simples, et basculez vers `query` dès que vous avez besoin d'une projection de colonnes (pour exclure de larges colonnes `TEXT` ou JSON) ou de pré-contrôles `COUNT(*)` / `length()`.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens PostgreSQL MCP](../tools/postgresql.md)
- [Benchmark des tokens MySQL MCP](../tools/mysql.md)
- [Benchmark des tokens MongoDB MCP](../tools/mongodb.md)
