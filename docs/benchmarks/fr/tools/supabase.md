# Benchmark du coût en tokens et guide d'optimisation de Supabase MCP (`@supabase/mcp-server-supabase`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [简体中文](../../zh-CN/tools/supabase.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

Le serveur MCP officiel de Supabase (`@supabase/mcp-server-supabase@latest`) est bien plus qu'un simple wrapper SQL Postgres. Le sondage du serveur local `stdio` en direct révèle **`37` outils répartis sur 7 domaines opérationnels distincts** — Organisations/Projets/Coûts, Postgres SQL/Migrations, `query_logs` ClickHouse, `search_docs` GraphQL, Edge Functions, Branching de base de données façon Git et Notebooks analytiques — consommant **`10 500` tokens bruts au tour 1**.

L'inspection du JSON `tools/list` sondé met au jour **trois sources cumulatives de gonflement de schéma en Couche 1** : un constructeur massif de notebooks multi-cellules `oneOf` (`create_notebook` à `1 414` tokens), d'énormes docstrings pédagogiques intégrées (`3 397` tokens au total, menées par le tutoriel GraphQL de `562` tokens dans `search_docs`), et **`1 319` tokens (`12,6 %`) de métadonnées MCP `annotations`** disséminées sur les `37` outils. Replier `@supabase/mcp-server-supabase` avec `hardfence mcp-diet` réduit le surcoût du tour 1 de **`10 500 → 387` tokens/tour (`96,3 %` de réduction)**, tandis que les options CLI `--features` et `--read-only` permettent d'élaguer des domaines entiers inutilisés à la source.

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `Supabase MCP (@supabase/mcp-server-supabase)` | Serveur MCP officiel complet Supabase à 7 domaines |
| **Source des données** | **Mesure locale sur poste** | Sonde stdio en direct : `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **Outils exposés** | **37** | Orgs/Projets/Coûts, Postgres SQL/Migrations, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **Empreinte brute `tools/list`** | **10 500 tok/tour** | `3 397` tok description + `4 967` tok `inputSchema` + **`1 319` tok `annotations` (12,6 %)** (`284` en moyenne par outil) |
| **Empreinte de schéma minifié** | **5 215 tok/tour** | `-50,3 %` via `minify_tool_schema()` (retire `annotations` + tutoriels GraphQL/notebook) |
| **Replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 96,3 %** (micronoyau fixe `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Combine des AST notebook `oneOf` à 1 414 tok, des tutoriels intégrés à 562 tok et 12,6 % d'`annotations` |

---

## Analyse Couche 1 : 3 facteurs cumulatifs sur 7 domaines opérationnels

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1 414** | 1 156 | `200` desc / `1 156` `inputSchema` | **40 propriétés**, **7 enums (18 valeurs)**, blocs multi-cellules `oneOf` SQL / Markdown / Chart (`depth 8` logique / `15` JSON brut) |
| `query_logs` | **808** | 410 | `203` desc / `549` `inputSchema` | Documentation du schéma unifié de tables de journaux ClickHouse + paramètres horodatage/SQL |
| `run_notebook` | **712** | 185 | `479` desc / `176` `inputSchema` | Docstring d'instructions de **479 tokens** régissant les règles d'exécution multi-cellules |
| `search_docs` | **685** | 81 | `562` desc / `66` `inputSchema` | Tutoriel de schéma GraphQL de **562 tokens** autour d'une seule propriété chaîne `graphql_query` (`-88,2 %` après minification !) |
| `deploy_edge_function` | **560** | 269 | `141` desc / `353` `inputSchema` | Schéma d'upload multi-fichiers `files[]`, `entrypoint_path`, `import_map_path` et `verify_jwt` (`depth 6`) |

Trois constats techniques se dégagent de la mesure locale :
1. **`search_docs` et `run_notebook` sont un gonflement pur de prose (`1 041` tokens rien que dans deux descriptions).** `search_docs` passe de `685 → 81` tokens à la minification car `562` tokens constituent un tutoriel GraphQL intégré.
2. **`create_notebook` est de la pure densité de schéma (`1 414 → 1 156` tokens).** Même après minification, son tableau de cellules `oneOf` à 40 propriétés résiste à l'élagage — tout comme les AST `oneOf` de [MongoDB MCP](../tools/mongodb.md).
3. **Les `annotations` seules coûtent `1 319` tokens à chaque tour (`12,6 %`).** Sur `37` outils, les blocs `readOnlyHint`, `destructiveHint`, `idempotentHint` et `openWorldHint` consomment plus de tokens que tout le serveur [PostgreSQL MCP](../tools/postgresql.md) (`1 286` tok) ! Co-monter Supabase avec la référence à 5 serveurs (`193` outils = `99 331` → `387` tok/tour, réduction de `99,6 %`) rend le repliement en Couche 1 indispensable.

---

## Analyse Couche 2 : journaux ClickHouse, génération `.d.ts` TypeScript et blobs Notebook

Même après avoir replié le catalogue de `37` outils à `387` tokens, la **Couche 2 (réponses `tools/call`)** dans Supabase peut rapidement saturer le contexte :

1. **`query_logs` (journaux unifiés ClickHouse Edge / Auth / Postgres)** : Exécuter `query_logs` sans bornes serrées `iso_timestamp_start` / `iso_timestamp_end` ni petit `LIMIT` SQL déverse d'immenses tableaux JSON d'en-têtes HTTP, user-agents et métadonnées JWT Auth.
2. **`generate_typescript_types`** : Renvoyer le fichier complet de types `.d.ts` sur un projet Supabase de production à 60 tables injecte des dizaines de kilo-octets d'interfaces TypeScript générées directement dans la transcription — et les rejoue à chaque tour suivant.
3. **`list_tables` (`verbose` + `schemas` larges) et `run_notebook`** : Un `list_tables` non filtré vide les définitions complètes de colonnes/contraintes sur `public`, `auth` et `storage`, tandis que `run_notebook` peut renvoyer jusqu'à 50 sorties de cellules dans un seul blob JSON.

### Liste de contrôle pratique pour Supabase
- **Ciblez les domaines nativement avec `--features` et `--read-only`** : Si vous interrogez seulement Postgres et consultez la documentation, passez `--features database,docs --read-only` afin que Branching, Edge Functions et Notebooks ne s'enregistrent jamais.
- **Bornez toujours `query_logs`** : Passez des fenêtres étroites `iso_timestamp_start` / `iso_timestamp_end` et `LIMIT 20` dans le SQL ClickHouse.
- **Filtrez `list_tables` par `schemas: ["public"]`** : Évitez de vider les schémas internes `auth` et `storage` sauf lors du débogage de déclencheurs RLS/auth.
- **Protégez la Couche 2 avec la troncature `16KB` ou `Terse`** : `hardfence mcp-diet` tronque les sorties `>16KB` avec indices de pagination (sauvant les sessions des déluges `.d.ts` ou ClickHouse), tandis que `Terse` compresse sans perte les tableaux répétitifs de lignes `query_logs` / `execute_sql`.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les piles Supabase

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % de réduction de schéma initiale | Intégré (`defer_loading: true`), 0 processus extra | Zéro processus extra pour les flux Supabase sous Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % initialement (`--shrinkfit` >20k chars) | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Fonctionne pour le `stdio` local et le MCP HTTP distant de Supabase |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Recherche BM25 sur 37 outils + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Isole `"Supabase Ops"` des espaces frontend/design |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; 40 %–80 %+ sur JSON tabulaire | Proxy `stdio` transparent Python (`terse-mcp`) | Compression `__terse_table__` sans perte sur `query_logs` & lignes SQL |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **96,3 %** sur Supabase (`10 500 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Repliement BM25 `<0.2ms` + plafond `16KB` + `token-autopsy` |

### Compromis architecturaux honnêtes
- **Anthropic `defer_loading` / Tool Search** diffère les outils Supabase non essentiels dans Claude Code / API Messages sans middleware local, mais ne peut être partagé avec Cursor, Codex CLI ou Antigravity et ne borne pas les charges Couche 2 de `query_logs` / `generate_typescript_types`.
- **Atlassian `mcp-compressor`** compresse proprement la prose de `search_docs` et `run_notebook` et prend en charge Streamable HTTP/OAuth distant (pratique si vous vous connectez au MCP HTTP hébergé de Supabase plutôt qu'au `stdio` local), au prix de dépendances compilées Rust/PyO3 et sans autopsie hors ligne de facturation.
- **`mcpproxy-go`** combine découverte paresseuse BM25 et quarantaine TPA sur les serveurs locaux et HTTP, bien que gérer un démon Go persistant soit plus lourd pour un développeur full-stack solo.
- **MetaMCP** isole proprement Supabase dans un espace Docker/Node.js `"Backend-DB"` afin que les tâches UI/rédaction paient `0` token Supabase, mais les `37` outils se chargent d'emblée dans cet espace sans repliement par tour.
- **Terse** (`terse-mcp`) cible la Couche 2 (tableaux de lignes `query_logs` et `execute_sql`) via l'encodage sans perte `__terse_table__`, laissant intacts les `10 500` tokens du schéma `tools/list` sauf s'il est empilé derrière un réducteur Couche 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** replie les `37` outils Supabase à `387` tokens/tour (`96,3 %` de réduction) sans dépendance externe et avec zéro appel réseau vérifié par AST. **Compromis honnêtes** : `hardfence` est `stdio` uniquement aujourd'hui (pas de Web UI, pas de proxy Streamable HTTP ou OAuth distant pour les points d'accès Supabase hébergés), requiert Python `3.11+` et impose un rail strict de troncature `>16KB` plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

```bash
# 1. Mesurer vos schémas Supabase actifs + MCP compagnons hors ligne (0 appel réseau)
uvx hardfence mcp-audit

# 2. Vérifier si les query_logs ClickHouse ou les préfixes de schéma dominent vos factures
uvx hardfence autopsy --days 7
```

- **Élaguer + replier ensemble** : Passez `--features database,docs` (ou votre sous-ensemble requis) à `@supabase/mcp-server-supabase`, et repliez via `hardfence mcp-diet` (`387` tok/tour) ou `mcp-compressor` afin de réduire les schémas restants + `annotations` jusqu'à `96,3 %`.
- **Encadrez `query_logs` et `generate_typescript_types`** : Imposez toujours `iso_timestamp_start`/`end` + `LIMIT` dans les journaux, et appuyez-vous sur le plafond `16KB` de `mcp-diet` (ou `Terse`) pour les larges jeux de résultats.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `@supabase/mcp-server-supabase` consomme-t-il 10 500 tokens — 8× plus que `postgres-mcp` ?
Alors que [PostgreSQL MCP](../tools/postgresql.md) (`1 286` tok) expose `8` outils DBA ciblés, Supabase expose **`37` outils sur 7 domaines opérationnels**, incluant un AST `create_notebook` à `1 414` tokens, `3 397` tokens de docstrings pédagogiques (comme le tutoriel GraphQL de `562` tokens de `search_docs`) et `1 319` tokens (`12,6 %`) d'`annotations` MCP.

### 2. Puis-je réduire les tokens de Supabase MCP sans installer de proxy ?
Partiellement. Passer l'option native `--features` de Supabase (par ex. `--features database,docs`) et `--read-only` supprime les domaines inutilisés tels que Notebooks, Branching et Edge Functions. Même dans ce cas, associer les outils restants à `hardfence mcp-diet` (`387` tok/tour) ou `defer_loading` élimine complètement le surcoût des `annotations` et de `search_docs`.

### 3. `mcp-diet` fonctionne-t-il avec le point de terminaison MCP distant hébergé de Supabase ?
`hardfence mcp-diet` ne supporte actuellement que le transport `stdio` (par ex. `npx -y @supabase/mcp-server-supabase`). Si vous vous connectez à un point d'accès distant Streamable HTTP/OAuth au lieu du `stdio` local, utilisez **Atlassian `mcp-compressor`** ou **`mcpproxy-go`**.

### 4. Quel est le plus gros piège de tokens en Couche 2 dans Supabase MCP ?
Les requêtes ClickHouse `query_logs` non bornées sans `iso_timestamp_start`/`end` ni `LIMIT`, ainsi que `generate_typescript_types` déversant des fichiers `.d.ts` complets multi-tables directement dans l'historique de conversation.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens PostgreSQL MCP](../tools/postgresql.md)
- [Benchmark des tokens Redis MCP](../tools/redis.md)
- [Benchmark des tokens MongoDB MCP](../tools/mongodb.md)
