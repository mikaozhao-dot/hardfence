# Benchmark du coût en tokens et guide d'optimisation de Redis MCP (`redis/mcp-redis`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [简体中文](../../zh-CN/tools/redis.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

Redis paraît trompeusement simple jusqu'à ce que vous connectiez un agent au serveur officiel [`redis/mcp-redis`](https://github.com/redis/mcp-redis). Plutôt que d'exposer un passe-plat générique `redis_command`, `redis/mcp-redis` enregistre **54 outils distincts de structures de données et de recherche vectorielle** — consommant **`8 328` tokens bruts au tour 1** avant même qu'une seule clé ne soit inspectée.

L'extraction des définitions exactes depuis `src/tools/*.py` révèle une **signature classique de gonflement par docstrings** : **`57,2 %` de l'ensemble du serveur (`4 767` tokens sur `8 328`) est de la prose anglaise verbeuse dans les blocs `description`**, contre seulement `2 566` tokens dans `inputSchema`. Replier `redis/mcp-redis` derrière `hardfence mcp-diet` réduit le surcoût de schéma du tour 1 de **`8 328 → 387` tokens/tour (`95,4 %` de réduction)** tout en ajoutant un garde-fou `>16KB` contre les vidages incontrôlés de `hgetall`, `scan_all_keys` et des vecteurs d'embeddings.

---

## Source des données et aperçu du benchmark

| Indicateur | Valeur | Notes |
| :--- | :--- | :--- |
| **Serveur cible** | `Redis MCP (redis/mcp-redis)` | MCP Python officiel de Redis couvrant 8 familles de données/recherche (`src/tools/*.py`) |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait de [`redis/mcp-redis`](https://github.com/redis/mcp-redis) (`commit 31b33bf82fef14bdd7121c08f75832d0b8d003d6`) |
| **Outils exposés** | **54** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Vector & Hybrid Search, Server Info |
| **Empreinte brute `tools/list`** | **8 328 tok/tour** | `4 767` tok description (`57,2 %`) + `2 566` tok `inputSchema` (`154` en moyenne par outil) |
| **Empreinte de schéma minifié** | **4 262 tok/tour** | `-48,8 %` via `minify_tool_schema()` (forte chute en retirant la prose Python `Args:` / `Returns:`) |
| **Replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 95,4 %** (micronoyau fixe `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Dépasse aussi le plafond de 40 outils de Cursor (`54 > 40`) en montage direct |

---

## Analyse Couche 1 : 54 outils par structure et 57,2 % de prose dans les docstrings

Parce que `redis/mcp-redis` associe chaque primitive Redis à son propre outil FastMCP typé — Hashes (`hset`, `hget`, `hdel`, `hgetall`, `hexists`), JSON (`json_set`, `json_get`, `json_del`), Lists (`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`), Sets (`sadd`, `srem`, `smembers`), Sorted Sets (`zadd`, `zrange`, `zrem`), Streams (`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`), Pub/Sub (`publish`, `subscribe`, `psubscribe`) et recherche vectorielle/hybride Redis 8 — le nombre d'outils (`54`) et la verbosité des docstrings Python s'additionnent rapidement :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Répartition description / schéma | Facteur structurel |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | `440` desc / `62` `inputSchema` | Docstring d'avertissement de 440 tokens (`Args:`, `Returns:`, exemples de pagination) pour 3 simples paramètres (`pattern`, `count`, `cursor`) |
| `hybrid_search` | **518** | 173 | `360` desc / `132` `inputSchema` | Guide en prose de 360 tokens + 6 paramètres (`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |
| `create_vector_index_hash` | **351** | 130 | `236` desc / `91` `inputSchema` | Docstring de 236 tokens + 5 paramètres de configuration d'index (`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`) |
| `search_redis_documents` | **341** | 73 | `288` desc / `28` `inputSchema` | Prose de 288 tokens expliquant la syntaxe RediSearch autour d'une seule propriété chaîne `question` |
| `vector_search_hash` | **288** | 165 | `152` desc / `115` `inputSchema` | Requête vectorielle KNN (`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |

Trois enseignements techniques ressortent :
1. **Dépassement du plafond de 40 outils de Cursor** : Avec `54` outils, monter `redis/mcp-redis` brut franchit déjà la limite de 40 outils de Cursor avant même d'ajouter PostgreSQL, GitHub ou des outils navigateur.
2. **La minification coupe près de la moitié (`8 328 → 4 262`), le repliement coupe 95,4 % (`8 328 → 387`)** : Comme `scan_keys` consacre `440` tokens à la prose pour un schéma de `62` tokens (`530 → 103` minifié), élaguer les docstrings aide nettement — mais `4 262` tokens répartis sur `54` outils polluent encore l'attention et dépassent les plafonds d'outils sans repliement par découverte paresseuse.
3. **Chevauchement vectoriel en haute dimension** : Des outils comme `hybrid_search` et `vector_search_hash` partagent des grappes de paramètres quasi identiques, générant une compétition d'attention inutile lorsque les `54` outils siègent simultanément dans le préfixe système.

---

## Analyse Couche 2 : balayages de clés, `hgetall` et vidages de vecteurs flottants

Même après compression de la Couche 1, la **Couche 2 (réponses `tools/call`)** dans Redis peut saturer une fenêtre de contexte en un seul mauvais appel :

1. **`scan_all_keys` et `scan_keys` sans borne** : Appeler `scan_all_keys` avec un motif large (`*`) ou sans préfixe étroit sur un cache contenant 50 000 clés de session inonde la transcription de milliers de noms de clés.
2. **`hgetall`, `lrange`, `xrange` et `json_get`** : Lire un Stream Redis chaud (`xrange`), un Hash complet (`hgetall`) ou un document RedisJSON imbriqué (`json_get`) sans filtrage de champs renvoie des mégaoctets de blobs de session ou de charges d'événements.
3. **Tableaux bruts d'embeddings flottants en recherche vectorielle** : Appeler `vector_search_hash` ou `hybrid_search` sans restreindre explicitement `return_fields` renvoie souvent le champ `vector_field` stocké lui-même — déversant des tableaux à 1 536 dimensions en virgule flottante (`[0.012483, -0.049120, ...]`) par document trouvé directement dans le contexte du LLM !

### Liste de contrôle pratique pour Redis
- **Passez toujours `return_fields` sur `vector_search_hash` / `hybrid_search`** : Excluez explicitement la colonne vectorielle et ne demandez que les ID et de courtes métadonnées textuelles.
- **Préférez `scan_keys` par curseur à `scan_all_keys`** : Utilisez des préfixes `pattern` étroits (par ex. `session:user:*`) et de petites valeurs de `count` (`20–50`).
- **Utilisez `hget` / des fenêtres bornées `lrange` / `xrange`** : Évitez `hgetall` sur de larges tables de caractéristiques ; bornez `lrange` (`start=0, stop=20`) et les compteurs `xrange`.
- **Gardez un disjoncteur Couche 2 actif** : Le rail de troncature `>16KB` de `hardfence mcp-diet` empêche les vidages accidentels d'espace de clés ou d'embeddings de ruiner une session ; pour de grands tableaux répétitifs de hashes/streams sous 50KB, empilez `Terse` pour une déduplication sans perte.

---

## Comparaison de 6 solutions de réduction des tokens MCP pour les piles Redis

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude & Claude Code uniquement | ~85 % de réduction de schéma initiale | Intégré (`defer_loading: true`), 0 processus extra | Zéro proxy local dans les piles exclusivement Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % initialement (`--shrinkfit` >20k chars) | Cœur Rust ; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Élimine proprement les docstrings Python verbeuses de `redis/mcp-redis` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Recherche BM25 sur 54 outils + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Node.js + Docker Compose + BDD + Web GUI | Sépare le débogage Redis/cache des espaces de code |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 59,1 % sur JSON GitHub ; 40 %–80 %+ sur listes structurées | Proxy `stdio` transparent Python (`terse-mcp`) | Compresse les larges JSON `xrange` / `json_get` / `client_list` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **95,4 %** sur `mcp-redis` (`8 328 → 387`) ; **99,6 %** sur pile 5 serveurs 193 outils (`99 331 → 387`) | Stdlib Python 3.11+ pur, 0 dép. externe, 0 appel réseau | Repliement BM25 `<0.2ms` + plafond `16KB` + `token-autopsy` |

### Compromis architecturaux honnêtes
- **Anthropic `defer_loading` / Tool Search** retire ~85 % du catalogue Redis de `8 328` tokens dans Claude Code / API Messages sans processus local, mais reste lié à Anthropic et ne protège pas contre `scan_all_keys` ni les vidages de vecteurs d'embeddings.
- **Atlassian `mcp-compressor`** brille sur les serveurs riches en docstrings comme `redis/mcp-redis` (transformant `4 767` tokens de prose Python en façades compactes sur `stdio` ou Streamable HTTP/OAuth distant), mais exige des paquets compilés Rust/PyO3/napi-rs et ne fournit aucune autopsie hors ligne de facturation.
- **`mcpproxy-go`** supprime la limite de 40 outils de Cursor sur les 54 outils de Redis tout en ajoutant la quarantaine Tool Poisoning Attack (TPA), au prix de la gestion d'un démon Go en arrière-plan et d'une Web UI.
- **MetaMCP** permet aux équipes d'isoler Redis dans un espace Docker/Node.js dédié `"Infra-Debug"`, bien qu'à l'intérieur de cet espace les `54` outils se chargent toujours intégralement sans repliement par tour.
- **Terse** (`terse-mcp`) vise la Couche 2 (charges JSON `xrange`, `hgetall`, `client_list`), laissant intacts les `8 328` tokens de schéma Couche 1 sauf s'il est empilé derrière un réducteur Couche 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** replie les `54` outils Redis (aux côtés de tout MCP BDD/dev co-monté) à `387` tokens/tour (`95,4 %` de réduction) sans dépendance externe et avec zéro appel réseau vérifié par AST. **Compromis honnêtes** : `hardfence` est `stdio` uniquement aujourd'hui (pas de Web UI, pas de proxy Streamable HTTP/OAuth distant), requiert Python `3.11+` et impose un rail strict de troncature `>16KB` plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit en 60 secondes et guide de configuration

```bash
# 1. Vérifier hors ligne le poids exact en tokens Couche 1 de votre Redis + MCP compagnons
uvx hardfence mcp-audit

# 2. Analyser les 7 derniers jours pour défauts de cache ou gros vidages Redis en Couche 2
uvx hardfence autopsy --days 7
```

- **Repliez toujours `redis/mcp-redis` en Couche 1** : Ramener `54` outils (`8 328` tok) à `387` tok (`95,4 %`) vous maintient sous le plafond de 40 outils de Cursor et élimine la taxe de `4 767` tokens de docstrings.
- **Imposez `return_fields` et les limites de curseur en Couche 2** : Combinez le rail `16KB` de `mcp-diet` avec des motifs `scan_keys` étroits et un `return_fields` explicite dans les recherches vectorielles.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `redis/mcp-redis` utilise-t-il 8 328 tokens alors que les commandes Redis sont courtes ?
Parce que `redis/mcp-redis` crée **54 outils distincts** pour Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub et Vector Search, et intègre **`4 767` tokens (57,2 %) de docstrings verbeuses** (`scan_keys` à lui seul porte une description de 440 tokens autour d'un schéma de 62 tokens).

### 2. `redis/mcp-redis` atteint-il la limite de 40 outils de Cursor ?
Oui. Avec `54` outils, `redis/mcp-redis` dépasse à lui seul le plafond de 40 outils de Cursor. L'encapsuler derrière `hardfence mcp-diet` (ou `mcp-compressor` / `mcpproxy-go`) ramène le nombre d'outils visibles par le client à `2` méta-outils (`387` tokens/tour).

### 3. Pourquoi `vector_search_hash` et `hybrid_search` font-ils exploser le contexte de Couche 2 si vite ?
Si vous omettez `return_fields`, Redis renvoie le champ brut `vector_field` stocké — des centaines ou milliers de nombres flottants par document trouvé — en plus des champs texte. Passez toujours `return_fields` en excluant les tableaux vectoriels.

### 4. La minification de schéma suffit-elle pour Redis MCP, ou le repliement reste-t-il nécessaire ?
La minification coupe `redis/mcp-redis` près de la moitié (`8 328 → 4 262` tokens, `-48,8 %`) en retirant les docstrings, ce qui aide — mais laisse encore les `54` outils actifs. Le repliement (`8 328 → 387`, `95,4 %`) économise encore `3 875` tokens/tour tout en maintenant votre client sous les plafonds d'outils.

---

## Benchmarks associés
- [Benchmark maître des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Bases de données, Connaissances & Bureautique](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark des tokens PostgreSQL MCP](../tools/postgresql.md)
- [Benchmark des tokens MongoDB MCP](../tools/mongodb.md)
- [Benchmark des tokens Supabase MCP](../tools/supabase.md)
