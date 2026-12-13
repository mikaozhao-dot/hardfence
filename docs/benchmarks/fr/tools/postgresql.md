# Benchmark du coût en tokens et guide d'optimisation de PostgreSQL MCP (`crystaldba/postgres-mcp`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [简体中文](../../zh-CN/tools/postgresql.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

Connecter Claude Code, Cursor, Codex CLI ou Antigravity à PostgreSQL via [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) transforme un assistant de code IA en véritable partenaire de diagnostic de base de données plutôt qu'en générateur de SQL aveugle. Au lieu de deviner si une migration provoquera un balayage séquentiel, l'agent peut inspecter les définitions de schémas, évaluer la couverture d'index avec les index hypothétiques HypoPG, extraire les points chauds `pg_stat_statements` et exécuter `EXPLAIN (ANALYZE, BUFFERS)` directement dans l'IDE.

Contrairement aux serveurs MCP SaaS ou cloud surchargés, `crystaldba/postgres-mcp` maintient une surface de schéma initiale étonnamment disciplinée (`1 286` tokens bruts sur `8` outils). Le véritable piège dans les flux PostgreSQL réside dans **l'endroit** où la facture de tokens atterrit réellement : replier `1 286` tokens à `387` tokens/tour via `hardfence mcp-diet` économise `69,9 %` sur la Couche 1 lorsqu'il est monté dans une pile multi-serveurs, mais **les plans de requête de Couche 2 (`tools/call`), les textes SQL `pg_stat_statements` et les vidages de catalogues larges** peuvent éclipser silencieusement tout le coût de schéma de Couche 1 en deux tours.

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | MCP de diagnostic et d'optimisation d'index (`src/postgres_mcp/server.py`) |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait de [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`) |
| **Outils exposés** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **Empreinte brute `tools/list`** | **1 286 tok/tour** | `311` tok de description + `825` tok d'`inputSchema` (`161` en moyenne par outil) |
| **Empreinte de schéma minifié** | **899 tok/tour** | `-30,1 %` via `minify_tool_schema()` (élague surtout la prose d'`analyze_db_health` et `explain_query`) |
| **Replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 69,9 %** (micronoyau fixe `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Compact` | Catalogue Couche 1 sobre ; le risque principal est le gonflement JSON de diagnostic en Couche 2 |

À titre de comparaison, l'ancien serveur archivé à un outil d'Anthropic `@modelcontextprotocol/server-postgres` (`query` uniquement) ne pèse que `42` tokens bruts — un surcoût initial minimal, mais dépourvu d'analyse d'index, de simulations HypoPG ou d'inspection `pg_stat_statements`.

---

## Analyse Couche 1 : pourquoi `postgres-mcp` est compact mais non négligeable

Avec `1 286` tokens sur `8` outils (`161` tokens/outil), `crystaldba/postgres-mcp` évite l'étalement d'outils et les explosions OpenAPI à plusieurs centaines de propriétés observées dans [MongoDB MCP](../tools/mongodb.md) (`34 827` tokens) ou [Supabase MCP](../tools/supabase.md) (`10 500` tokens). Néanmoins, le poids de son schéma reste fortement concentré dans deux outils DBA :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | `34` desc / `300` `inputSchema` | `sql`, booléen `analyze` et tableau imbriqué `hypothetical_indexes` (table/colonnes/using) pour HypoPG |
| `analyze_db_health` | **238** | 60 | `177` desc / `40` `inputSchema` | Docstring de 177 tokens énumérant les contrôles de santé (`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`) |
| `get_top_queries` | **159** | 133 | `29` desc / `112` `inputSchema` | Paramètres `sort_by` et `limit` ciblant `pg_stat_statements` |
| `analyze_query_indexes` | **152** | 152 | `19` desc / `113` `inputSchema` | Tableau `queries` (profondeur 4), `max_index_size_mb` et enum `method` à 2 valeurs (`dta`, `llm`) |
| `get_object_details` | **132** | 132 | `14` desc / `99` `inputSchema` | `schema_name`, `object_name` et `object_type` |
| `analyze_workload_indexes` | **116** | 116 | `22` desc / `74` `inputSchema` | Conseiller d'index sur la charge globale (`max_index_size_mb`, enum `method` à 2 valeurs) |
| `list_objects` | **100** | 100 | `7` desc / `76` `inputSchema` | Filtre `schema_name` et `object_type` |
| `list_schemas` | **38** | 38 | `9` desc / `11` `inputSchema` | Énumérateur de schémas sans argument |

Deux constats d'ingénierie se dégagent nettement :
1. **`explain_query` + `analyze_db_health` représentent 45,8 % du serveur (`589` tokens sur `1 286`).** `analyze_db_health` se compresse facilement (`238 → 60` tokens) car `74 %` de son poids est une longue docstring plutôt qu'un JSON Schema structurel. Inversement, `explain_query` porte `300` tokens de schéma imbriqué `hypothetical_indexes` (`depth 4`) afin que le modèle puisse tester des index B-tree/GIN candidats via HypoPG sans exécuter `CREATE INDEX`.
2. **Économie isolée vs multi-serveurs.** Exécuter `crystaldba/postgres-mcp` totalement seul à `1 286` tokens est assez peu coûteux pour qu'un repliement isolé n'économise que `899` tokens/tour (`1 286 → 387`). En revanche, les flux de bases de données réels montent rarement Postgres seul : associez `postgres-mcp` à [Redis MCP](../tools/redis.md) (`8 328` tokens), [Supabase MCP](../tools/supabase.md) (`10 500` tokens) ou à la pile de référence à 5 serveurs (`193` outils = `99 331` → `387` tok/tour, réduction de `99,6 %`), et replier l'ensemble supprime `1 286` tokens supplémentaires à chaque démarrage à froid et défaut de cache.

---

## Analyse Couche 2 : où les sessions PostgreSQL MCP consomment réellement des tokens

Une fois que l'agent commence à déboguer une requête lente, la **Couche 2 (réponses `tools/call`)** devient le principal poste de coût :

1. **Arbres d'exécution imbriqués `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`** : Appeler `explain_query` avec `analyze: true` sur du SQL analytique à jointures multiples renvoie des nœuds de plan JSON profondément imbriqués (`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, chaînes `Filter`). Un plan à 15 nœuds produit couramment `6KB–25KB` de JSON rejoués à chaque tour suivant.
2. **Charges `pg_stat_statements` non tronquées (`get_top_queries`)** : Les ORM de production (Prisma, Drizzle, SQLAlchemy, Hibernate) génèrent des instructions `SELECT` de plusieurs kilo-octets avec 80+ colonnes projetées et d'immenses clauses `IN ($1, $2, ...)`. Renvoyer les 10–20 premières requêtes via `get_top_queries` sans resserrer `limit` inonde la transcription de chaînes SQL brutes et de compteurs d'E/S.
3. **Catalogues d'entreprise larges (`list_objects` / `get_object_details`)** : Exécuter `list_objects` sur un schéma `public` historique contenant 300+ tables/vues, ou inspecter une table d'événements dénormalisée de 90 colonnes avec 18 index partiels et contraintes de clés étrangères via `get_object_details`, injecte de denses dictionnaires JSON répétitifs dans le contexte.

### Liste de contrôle pratique pour PostgreSQL
- **Plafonnez `get_top_queries`** : Maintenez `limit` entre `3` et `5` plutôt que `20+`, et triez volontairement par `total_time` ou `mean_time`.
- **Testez les index HypoPG avant d'activer `analyze: true`** : Exécutez d'abord `explain_query` avec `analyze: false` sur les requêtes coûteuses afin d'inspecter les estimations du planificateur sans payer le temps d'exécution ni la télémétrie verbeuse `Buffers`.
- **Ciblez `list_objects` par `schema_name` et `object_type`** : Ne videz jamais `public` sans filtre lorsque vous débuggez une seule partition ou vue matérialisée.
- **Protégez les sorties volumineuses au niveau transport** : Appuyez-vous sur le rail de troncature `>16KB` de `hardfence mcp-diet` (avec indices de pagination) ou empilez `Terse` lors d'itérations sur des arbres d'exécution JSON répétés.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les piles PostgreSQL

Lorsque PostgreSQL tourne aux côtés de serveurs MCP dev, cloud ou SaaS plus lourds, six solutions réelles traitent les coûts de Couche 1 et Couche 2 avec des compromis distincts :

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % de réduction de schéma initiale | Intégré (`defer_loading: true`), 0 processus extra | Zéro configuration de proxy local dans Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % de réduction initiale | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Compression réglable + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Quarantaine Tool Poisoning Attack (TPA) & SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Isole les espaces BDD des outils sans rapport |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; 40 %–80 %+ sur listes tabulaires | Proxy `stdio` transparent Python (`terse-mcp`) | Compression `__terse_table__` sans perte sur lignes SQL/catalogue |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **69,9 %** sur `postgres-mcp` (`1 286 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Repliement BM25 `<0.2ms` + analyse de cache `token-autopsy` |

### Compromis architecturaux honnêtes
- **Anthropic `defer_loading` / Tool Search** préserve nativement les frontières du cache de prompt dans Claude Code et l'API Messages sans sous-processus, ce qui le rend sans friction pour les équipes exclusivement Claude. Il ne se transfère pas vers Cursor, Codex CLI ou Antigravity et ne compresse pas les charges Couche 2 `EXPLAIN` ou `pg_stat_statements`.
- **Atlassian `mcp-compressor`** gère à la fois `stdio` et les passerelles distantes Streamable HTTP/OAuth (`crates/mcp-compressor-core`), plus l'option `--shrinkfit` au-delà de 20 000 chars. Il repose sur des liaisons natives compilées Rust/PyO3/napi-rs et n'inclut aucune autopsie hors ligne des journaux de facturation.
- **`mcpproxy-go`** combine la découverte d'outils BM25 avec la quarantaine Tool Poisoning Attack (TPA) et l'analyse SARIF optionnelle — précieux si vous mélangez `postgres-mcp` avec des MCP communautaires non vérifiés, bien qu'exécuter un démon Go ajoute du poids pour un poste PostgreSQL mono-utilisateur.
- **MetaMCP** excelle dans l'isolation visuelle par Workspace (par ex. séparer les serveurs BDD de production des outils frontend via une Web GUI), mais exige Docker + Node.js + une base de données dédiée et ne replie pas automatiquement les schémas à chaque tour dans un espace actif.
- **Terse** (`terse-mcp`) agit strictement sur la Couche 2 via la sérialisation sans perte `__terse_dict__` / `__terse_table__` — très efficace lorsque `get_top_queries` ou `list_objects` renvoie des objets de lignes répétitifs, tout en laissant intacts les schémas `tools/list` de Couche 1 s'il n'est pas empilé sous un réducteur Couche 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** replie `postgres-mcp` et tout serveur `stdio` co-monté vers un micronoyau fixe de `387` tokens (`mcp_discover` + `mcp_invoke`) sans dépendance externe et avec zéro appel réseau vérifié par AST. **Compromis honnêtes** : `hardfence` est `stdio` uniquement aujourd'hui (pas de Web UI et pas de proxy Streamable HTTP ou OAuth distant), requiert Python `3.11+` et impose un rail strict de troncature `>16KB` avec indices de pagination plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

Avant d'ajuster des proxies, vérifiez quelle part du coût de votre session PostgreSQL provient des schémas initiaux `tools/list` versus des plans de requête `tools/call` :

```bash
# 1. Mesurer les schémas MCP stdio actifs hors ligne (0 appel réseau)
uvx hardfence mcp-audit

# 2. Attribuer les dépenses des 7 derniers jours (préfixe de schéma vs charges Couche 2)
uvx hardfence autopsy --days 7
```

- **Si `postgres-mcp` est votre seul serveur monté** (`1 286` tokens) : le repliement autonome économise `899` tokens/tour — optionnel sauf si vous lancez des centaines de sous-agents courts. Concentrez-vous plutôt sur `limit` dans `get_top_queries` et les protections `>16KB` / Terse en Couche 2.
- **Si `postgres-mcp` est monté avec des serveurs lourds** (tels que [MongoDB MCP](../tools/mongodb.md), [Redis MCP](../tools/redis.md), [Supabase MCP](../tools/supabase.md) ou des piles navigateur/dev) : encapsulez l'ensemble de votre pile `.mcp.json` avec `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) afin que les `8` outils de diagnostic PostgreSQL s'amortissent dans le micronoyau de `387` tokens.

---

## Foire aux questions (FAQ)

### 1. Vaut-il la peine de replier `crystaldba/postgres-mcp` avec `mcp-diet` s'il ne coûte que 1 286 tokens ?
Isolé, replier `1 286 → 387` tokens économise `69,9 %` (`899` tokens/tour), ce qui reste modeste face aux serveurs à plusieurs dizaines de milliers de tokens. En pratique, les ingénieurs exécutent rarement PostgreSQL seul — intégrer `postgres-mcp` dans un `.mcp.json` multi-serveurs via `hardfence mcp-diet` lui permet de partager le même micronoyau de `387` tokens avec Redis, MongoDB, Supabase ou les outils de dev à coût marginal nul en Couche 1.

### 2. Pourquoi `explain_query` (351 tokens) est-il plus lourd que les autres outils PostgreSQL ?
`explain_query` consacre `300` de ses `351` tokens à `inputSchema`, définissant spécifiquement le tableau `hypothetical_indexes` (`table`, `columns`, type d'index `using`) requis par l'extension HypoPG de PostgreSQL pour simuler l'impact d'un index avant sa création réelle.

### 3. Comment `crystaldba/postgres-mcp` se compare-t-il à l'ancien `@modelcontextprotocol/server-postgres` d'Anthropic ?
L'ancien `@modelcontextprotocol/server-postgres` archivé n'exposait qu'un seul outil `query` (`42` tokens bruts), obligeant le modèle à rédiger manuellement des requêtes `pg_catalog` et `EXPLAIN`. `crystaldba/postgres-mcp` échange `1 286` tokens contre `8` outils DBA structurés (`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`), améliorant la fiabilité diagnostique tout en restant assez compact pour être replié proprement.

### 4. Qu'est-ce qui provoque réellement les explosions de tokens dans les sessions PostgreSQL MCP ?
Les résultats `tools/call` de Couche 2 : des arbres d'exécution `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` non tronqués, de longues chaînes SQL d'ORM issues de `pg_stat_statements` via `get_top_queries`, et des vidages `list_objects` / `get_object_details` sur des schémas comportant des centaines de tables ou de colonnes.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens MySQL MCP](../tools/mysql.md)
- [Benchmark des tokens SQLite MCP](../tools/sqlite.md)
- [Benchmark des tokens Supabase MCP](../tools/supabase.md)
