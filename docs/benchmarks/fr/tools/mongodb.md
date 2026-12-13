# Benchmark du coût en tokens et guide d'optimisation de MongoDB MCP (`mongodb-js/mongodb-mcp-server`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [简体中文](../../zh-CN/tools/mongodb.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

Parmi les 7 serveurs MCP de bases de données évalués dans la catégorie 3, le serveur officiel [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`mongodb-mcp-server@3.5.0`) joue dans une catégorie à part. Son catalogue complet enregistre **49 outils** consommant **`34 827` tokens bruts par tour** — soit une moyenne de **`711` tokens par outil**, plus de **4×** l'empreinte par outil de [PostgreSQL MCP](../tools/postgresql.md) (`161` tok/outil) ou de [Redis MCP](../tools/redis.md) (`154` tok/outil), et près de **20×** tout le serveur [BigQuery MCP](../tools/bigquery.md) (`1 964` tok).

L'inspection du JSON Schema brut sérialisé par `@modelcontextprotocol/server` explique pourquoi un simple élagage des docstrings n'entame guère le problème : **`91,0 %` de tout le serveur (`31 700` tokens sur `34 827`) réside dans `inputSchema`**, et non dans `description`. Même après exécution de `minify_tool_schema()`, MongoDB pèse encore **`16 233` tokens/tour** — plus lourd que la plupart des piles multi-serveurs complètes. Seule une découverte paresseuse complète en Couche 1 via `hardfence mcp-diet` réduit le catalogue à **`387` tokens/tour (`98,9 %` de réduction)**.

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | Catalogue complet `AllTools` de `npm mongodb-mcp-server@3.5.0` via `McpServer.listTools()` |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait de [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`commit e4e0374936e6a3f087a88993513828a758cb71f4`) |
| **Outils exposés** | **49** *(27 de base sans identifiants Atlas)* | MongoDB complet + Atlas + Atlas Local + Assistant (`49` > plafond de `40` outils de Cursor) |
| **Empreinte brute `tools/list`** | **34 827 tok/tour** | `2 228` tok description + **`31 700` tok `inputSchema` (91,0 %)** (`711` en moyenne par outil) |
| **Empreinte de schéma minifié** | **16 233 tok/tour** | `-53,4 %` via `minify_tool_schema()`, mais reste `>16k` tokens à cause des AST `oneOf`/`anyOf` |
| **Replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 98,9 %** (micronoyau fixe `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Le seul outil `atlas-streams-build` pèse déjà `5 495` tokens |

Note sur la configuration d'exécution : sans identifiants API Atlas, `mongodb-mcp-server` enregistre `27` outils MongoDB de base par défaut ; activer tous les toolsets Atlas + Atlas Local + Assistant porte le catalogue à `49` outils (`34 827` tokens) et franchit le plafond de 40 outils de Cursor.

---

## Analyse Couche 1 : méga-outils Streams à 89 propriétés et AST de requêtes profonds

Dans `mongodb-mcp-server`, six outils suffisent à représenter plus de **64 % (`22 313` tokens sur `34 827`)** de tout le catalogue :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5 495** | 2 180 | `197` desc / `5 279` `inputSchema` | **89 propriétés imbriquées**, **15 enums (62 valeurs)**, 5 schémas de connexion multi-cloud `anyOf` (Kafka, Cluster, S3, Https, AWSKinesisDataStreams, Databricks OAuth) |
| `export` | **3 590** | 954 | `19` desc / `3 556` `inputSchema` | `exportTarget` en `oneOf` embarque l'AST complet `find` + pipeline `aggregate` + `$vectorSearch` (profondeur JSON `21`, logique `11`) |
| `explain` | **3 578** | 1 017 | `56` desc / `3 507` `inputSchema` | `method` en `oneOf` embarque tout l'AST `find` + `aggregate` + `count` + `$vectorSearch` (`35` props, profondeur JSON `21`) |
| `atlas-streams-manage` | **3 440** | 1 820 | `107` desc / `3 314` `inputSchema` | **79 propriétés**, **11 enums (45 valeurs)**, 5 blocs `anyOf` pour cycle de vie, autoscaling, points de reprise et DLQ |
| `create-index` | **3 311** | 941 | `9` desc / `3 285` `inputSchema` | **27 propriétés**, `4` enums (`11` valeurs), branches `oneOf` pour index classiques vs Atlas Search / Vector Search (`depth 14`) |
| `aggregate` | **2 899** | 595 | `13` desc / `2 869` `inputSchema` | `22` propriétés, unions complètes des étapes `$vectorSearch` + `$search` (`depth 14`) |

Ces chiffres mettent en lumière trois réalités critiques pour la production :
1. **Le cache de prompt devient fragile à `34 827` tokens** : Si vous montez MongoDB aux côtés d'une pile dev même modeste (par exemple [PostgreSQL MCP](../tools/postgresql.md), [Redis MCP](../tools/redis.md) et GitHub), toute expiration TTL de 5 minutes, lancement de sous-agent ou reconnexion MCP déclenche un défaut de cache massif — et sur un catalogue de `49` outils, la dilution d'attention favorise fortement les hallucinations de paramètres dans `aggregate` et `create-index`.
2. **La minification seule ne peut pas sauver MongoDB** : Même en supprimant toute description redondante (`16 233` tokens minifiés), les unions Zod-vers-JSON-Schema `oneOf`/`anyOf` de MongoDB restent presque aussi lourdes que la moitié de toute la référence vidéo à 5 serveurs (`193` outils = `99 331` → `387` tok/tour, réduction de `99,6 %`). Le repliement paresseux par tour est indispensable.
3. **Élaguer les outils aide même avant le repliement** : Si vous n'utilisez jamais Atlas Streams ni le provisionnement de clusters Atlas, désactiver ces toolsets ramène la surface de `49` à `27` outils de base avant de replier les AST `find`/`aggregate`/`explain` restants à `387` tokens.

---

## Analyse Couche 2 : documents BSON sans projection et arbres `explain`

La flexibilité sans schéma de MongoDB crée des pièges dangereux en **Couche 2 (`tools/call`)** même lorsque `responseBytesLimit` existe dans plusieurs schémas :

1. **Documents `find` et `aggregate` sans projection** : Les documents MongoDB de production transportent souvent des tableaux imbriqués, journaux d'audit, webhooks Stripe ou vecteurs d'embeddings. Appeler `find` sans `projection` explicite ni `limit` serré renvoie des documents EJSON de plusieurs kilo-octets pour chaque enregistrement trouvé.
2. **Échantillonnage polymorphe `collection-schema`** : Exécuter `collection-schema` avec un grand `sampleSize` sur des collections hétérogènes produit de vastes arbres de types imbriqués couvrant des dizaines de sous-champs optionnels.
3. **`explain` avec statistiques d'exécution verbeuses** : Demander le mode `allPlansExecution` à `explain` renvoie l'arbre du plan gagnant plus tous les plans candidats rejetés, bornes d'index et statistiques d'étapes d'exécution.
4. **Charges `export` accidentelles** : Diffuser de grands exports de requêtes dans le contexte du modèle au lieu de fichiers bornés ou de plafonds `responseBytesLimit` dépasse rapidement `16KB–50KB`.

### Liste de contrôle pratique pour MongoDB
- **Passez toujours `projection`, `limit` et `responseBytesLimit`** : Limitez `find` et `aggregate` (`$project`, `$limit`) aux seuls champs nécessaires.
- **Gardez `sampleSize` petit sur `collection-schema`** : Échantillonnez d'abord `10–25` documents avant d'inspecter des cas particuliers.
- **Laissez `explain` sur `queryPlanner` ou `executionStats` par défaut** : Réservez `allPlansExecution` aux régressions actives de sélection d'index.
- **Activez les garde-fous de Couche 2** : Gardez le rail de troncature `>16KB` de `hardfence mcp-diet` actif comme plafond strict, ou empilez `Terse` lors d'itérations sur des tableaux répétitifs de documents BSON.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les piles MongoDB

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % de réduction de schéma initiale | Intégré (`defer_loading: true`), 0 processus extra | Zéro proxy local dans les environnements uniquement Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % initialement (`--shrinkfit` >20k chars) | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Gère le masquage d'`inputSchema` Zod profonds + HTTP/OAuth distant |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Contourne les plafonds 40/128 + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Maintient les 34k tok de MongoDB hors des espaces non-BDD |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; 40 %–80 %+ sur tableaux JSON | Proxy `stdio` transparent Python (`terse-mcp`) | Déduplique sans perte les tableaux BSON/EJSON répétitifs |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **98,9 %** sur MongoDB (`34 827 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Repliement BM25 `<0.2ms` + troncature `16KB` + `token-autopsy` |

### Compromis architecturaux honnêtes
- **Anthropic `defer_loading` / Tool Search** diffère proprement les `49` schémas de MongoDB dans Claude Code et l'API Anthropic sans processus local supplémentaire, mais ne se transfère pas à Cursor, Codex CLI ou Antigravity et laisse les sorties `find`/`aggregate` sans projection non compressées.
- **Atlassian `mcp-compressor`** replie le mur de `31 700` tokens d'`inputSchema` de `mongodb-mcp-server` derrière `get_tool_schema` + `invoke_tool` sur `stdio` et Streamable HTTP/OAuth, mais apporte des dépendances compilées Rust/PyO3/napi-rs et ne fournit pas d'autopsie hors ligne de facturation.
- **`mcpproxy-go`** indexe les `49` outils via BM25 tout en contournant le plafond de 40 outils de Cursor et en appliquant la quarantaine TPA, au prix de la gestion d'un démon Go persistant et d'une Web UI.
- **MetaMCP** permet d'isoler MongoDB dans un espace Docker/Node.js dédié `"NoSQL-Ops"` afin que les sessions de code quotidiennes paient `0` token MongoDB — mais dans cet espace `"NoSQL-Ops"`, les `34 827` tokens se chargent toujours d'emblée sans repliement par tour.
- **Terse** (`terse-mcp`) brille en Couche 2 lorsque `find` ou `aggregate` renvoie des tableaux homogènes de documents MongoDB (`__terse_table__`), mais ne peut pas réduire seul la taxe de schéma de `34 827` tokens au tour 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** réduit `mongodb-mcp-server` de `34 827` à `387` tokens/tour (`98,9 %` de réduction) sans dépendance externe et avec zéro appel réseau vérifié par AST. **Compromis honnêtes** : `hardfence` est `stdio` uniquement aujourd'hui (pas de Web UI, pas de proxy Streamable HTTP ou OAuth distant), requiert Python `3.11+` et impose un plafond strict de troncature `>16KB` plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

```bash
# 1. Vérifier si MongoDB tourne en mode base à 27 outils ou Atlas complet à 49 outils
uvx hardfence mcp-audit

# 2. Analyser les 7 derniers jours pour défauts de cache et pics de charges BSON Couche 2
uvx hardfence autopsy --days 7
```

- **Repliement obligatoire en Couche 1** : Ne laissez jamais `34 827` tokens (`49` outils) bruts dans `.mcp.json` ; repliez via `hardfence mcp-diet` (`387` tok/tour), `mcp-compressor`, `mcpproxy-go` ou `defer_loading` de Claude.
- **Désactivez les toolsets Atlas inutilisés + imposez les projections** : Retirez Atlas Streams s'il n'est pas utilisé, et imposez `projection` + `limit` + `responseBytesLimit` sur chaque appel `find`/`aggregate`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `mongodb-mcp-server` pèse-t-il 34 827 tokens — bien plus que PostgreSQL ou Redis ?
Contrairement à [PostgreSQL MCP](../tools/postgresql.md) (`1 286` tok) ou [Redis MCP](../tools/redis.md) (`8 328` tok, surtout des docstrings), `mongodb-mcp-server` concentre **`31 700` tokens (91,0 %) dans des AST `inputSchema` profondément imbriqués** : `atlas-streams-build` utilise à lui seul `5 495` tokens sur `89` propriétés et `15` enums, tandis qu'`export` (`3 590` tok) et `explain` (`3 578` tok) intègrent des unions complètes `find`/`aggregate`/`$vectorSearch` dans des branches `oneOf`.

### 2. La minification de schéma suffit-elle à résoudre le gonflement de MongoDB MCP ?
Non. Même après que `minify_tool_schema()` retire espaces et descriptions, MongoDB consomme encore **`16 233` tokens/tour** (`49` outils) — dépassant toujours le plafond de 40 outils de Cursor et consommant ~42× plus de tokens que le micronoyau replié à `387` tokens de `hardfence mcp-diet`.

### 3. `mongodb-mcp-server` expose-t-il toujours 49 outils ?
`49` outils (`34 827` tokens) correspond au catalogue complet `AllTools` incluant Atlas, Atlas Local et Assistant. Si vous omettez les identifiants API Atlas, `27` outils MongoDB de base s'enregistrent par défaut — lesquels incluent toujours les lourds schémas `export`, `explain`, `create-index` et `aggregate` qui gagnent fortement à être repliés.

### 4. Comment empêcher `find` et `aggregate` de déborder de ma fenêtre de contexte ?
Spécifiez toujours `projection` (ou `$project`), `limit` et `responseBytesLimit` dans les requêtes, gardez actif le rail de troncature `16KB` de `hardfence mcp-diet`, et empilez `Terse` si votre flux nécessite une compression sans perte sur de grands tableaux homogènes de documents.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens PostgreSQL MCP](../tools/postgresql.md)
- [Benchmark des tokens Redis MCP](../tools/redis.md)
- [Benchmark des tokens Supabase MCP](../tools/supabase.md)
