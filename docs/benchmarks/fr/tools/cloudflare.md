[English](../../en/tools/cloudflare.md) | [简体中文](../../zh-CN/tools/cloudflare.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark du coût en tokens de Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) : 172 outils, gonflement piloté par le schéma et évolution vers Code Mode

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation** : Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licence open-source MIT ; PyPI `hardfence v1.1.3` ; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub. `hardfence` est strictement `stdio` uniquement aujourd'hui (pas de Web GUI, ni de Streamable HTTP distant ni de proxy OAuth), requiert Python `>=3.11` et applique un plafond strict de troncature des réponses à `16KB` (`16 384 B`) plutôt qu'une sérialisation JSON sans perte. Toutes les empreintes de schémas peuvent être auditées hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Extraction de schéma de dépôt public (`public_repo_extracted`)** : Comme les workers Cloudflare MCP en production exigent des jetons de compte et des sessions OAuth distantes, toutes les métriques de ce benchmark ont été extraites directement du dépôt amont [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) au commit `a21972e219289337731a066befb5c66886b9ce7b` (`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`) et calculées avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Synthèse exécutive et aperçu du benchmark

Agrégée sur l'ensemble des workers de domaine de [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare), la suite Cloudflare complète expose **172 outils** couvrant Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL et URL Scanner.

Ce **catalogue de 172 outils consomme `55 112` tokens bruts par tour** (une moyenne de **`320` tokens par outil**) — dépassant à la fois le **plafond de 40 outils de Cursor (4,3×)** et la **limite de 128 outils d'OpenAI/VS Code (1,34×)**. Point crucial : le gonflement de Cloudflare n'est **pas** principalement causé par des docstrings bavardes : `get_http_data` n'a qu'une description de **29 chars** et consomme pourtant **`1 496` tokens bruts** en raison de schémas de tableaux profondément imbriqués, de **584 éléments d'énumération** dans le catalogue (jusqu'à `47` entrées dans un seul enum) et de métadonnées de schéma générées par Zod en double.

| Indicateur | Valeur | Notes |
|---|---:|---|
| **Niveau de mesure** | `Extraction de schéma de dépôt public` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **Outils exposés (`tools/list`)** | `172` | Agrégés sur toutes les apps worker de domaine + outils partagés |
| **Taxe brute de schéma initiale** | `55 112` tok/tour | Dépasse les plafonds de 40 outils (Cursor) et 128 outils (OpenAI / VS Code) |
| **Moyenne de tokens / outil** | `320` tok | Tirée par les tableaux imbriqués, 584 éléments d'enum et descriptions racine dupliquées |
| **Tokens de schéma minifié** | `30 560` tok | `-44,5 %`, mais laisse encore 172 outils et >30k tok/tour |
| **Tokens repliés (`hardfence mcp-diet`)** | `387` tok/tour | Micronoyau fixe `mcp_discover` + `mcp_invoke` (**`-99,3 %`**) |
| **Étiquettes de gonflement détectées** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Même des descriptions de 29 chars atteignent ~1 500 tokens |

À titre de mise en perspective sur poste de travail, notre banc de référence à 5 serveurs (`davinci-resolve` `37`/`39 780`, `libtv` `70`/`38 413`, `chrome-devtools` `33`/`9 165`, `editroom` `44`/`8 502`, `gbrain` `9`/`3 471`) totalisait **`193` outils = `99 331` tokens/tour** avant repliement à **`387` tokens/tour (`-99,6 %`)**. La suite `cloudflare/mcp-server-cloudflare` complète coûte à elle seule plus de la moitié de cette pile à 5 serveurs — et fait notable, Cloudflare a lui-même reconnu ce mur de passage à l'échelle en introduisant un nouveau serveur [`cloudflare/mcp`](https://github.com/cloudflare/mcp) qui réduit l'accès API à une **façade Code Mode à 2 outils**.

---

## Architecture, contexte Code Mode et détail `top_heavy_tools`

Les cinq outils les plus lourds de `cloudflare/mcp-server-cloudflare` montrent pourquoi des descriptions courtes ne garantissent plus des schémas légers :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Écart de minification | Longueur de description | Mécanisme principal de gonflement |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1 997` | `745` | `-62,7 %` | `1 597` chars | Exemples de requêtes JSON style ClickHouse + schéma `query` profond |
| `get_bots_data` | `1 506` | `694` | `-53,9 %` | `148` chars | 13 tableaux de filtres imbriqués (`bot*`, `asn`, `dimension`) + grands enums |
| `get_http_data` | `1 496` | `558` | `-62,7 %` | **`29` chars** | Arbre profond de paramètres tableaux/objets + listes d'enums sur 9 propriétés |
| `get_netflows_data` | `1 477` | `503` | `-65,9 %` | `151` chars | 11 paramètres Radar imbriqués (`product`, `normalization`, `dimension`, etc.) |
| `observability_keys` | `1 385` | `486` | `-64,9 %` | `344` chars | Objet `keysQuery` imbriqué + définitions d'enums filtres/jeux de clés |

L'inspection des schémas TypeScript/Zod extraits révèle quatre facteurs concrets de gonflement :

1. **Gonflement structurel de schéma sans prose verbeuse** : `get_http_data` prouve que des résumés concis n'économisent pas de tokens lorsque les arbres de paramètres sont profonds. Avec seulement `29` chars de description, ses 9 propriétés à tableaux et enums (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`) portent la définition à `1 496` tokens bruts (`558` minifiés). Sur tout le catalogue, les énumérations apportent **`584` éléments d'enum** (avec une longueur maximale de **`47`** pour un seul enum), et les points de terminaison Radar copient de façon répétée des descriptions de paramètres positionnels identiques sur 17–34 outils.
2. **46 chaînes `inputSchema.description` racine dupliquées** : Dans **46 outils sur 172** (tels que `auditlogs_by_account_id`, `search` et `ai_search`), la racine `inputSchema.description` duplique mot pour mot la description de la dernière propriété (par exemple `"Pagination cursor for fetching the next set of results."` ou `"Query to search for. Can be a URL, a title, or a snippet."`), payant deux fois le même texte dans le même objet JSON.
3. **Plafonds stricts du nombre d'outils et limites de la minification** : Exécuter `minify_tool_schema()` réduit `55 112 → 30 560` tokens (`-44,5 %`), mais laisse tout de même **172 outils** dans `tools/list` et **>30 500 tokens/tour** à chaque tour 1. Ni Cursor (`40` outils) ni OpenAI/VS Code (`128` outils) ne peuvent enregistrer la suite complète non découpée sans proxy de découverte, séparation par worker ou le nouveau serveur Code Mode à 2 outils de Cloudflare.
4. **Pourquoi `cloudflare/mcp` est passé au Code Mode à 2 outils** : La nouvelle architecture `cloudflare/mcp` de Cloudflare converge exactement vers la même idée que le repliement par proxy Couche 1 : exposer une surface fixe minuscule (`search` + `execute` en Code Mode, analogue à `mcp_discover` + `mcp_invoke` à `387` tokens/tour) au lieu de déverser 172 schémas de endpoints dans chaque préfixe de prompt.

---

## Mécanique des coûts en deux couches : enums Radar vs charges HAR et HTML

### Couche 1 : étalement multi-workers et multiplicateurs de défauts de cache
Les équipes associent généralement les workers Cloudflare à [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md) ou [Docker MCP](../tools/docker.md). Même en ne montant qu'un sous-ensemble des applications `cloudflare/mcp-server-cloudflare` (Workers + Browser Rendering + Radar + Audit Logs), vous franchissez rapidement 40+ outils et 15k–30k tokens. Toute pause de 5 minutes en attendant un build Workers, une propagation DNS ou un crawl Browser Rendering fait expirer le cache de prompt — refacturant l'intégralité du bloc de schémas initial au tour suivant.

### Couche 2 : effet boule de neige `tools/call` (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
Dès qu'un agent appelle les outils d'observabilité ou de navigateur de Cloudflare, la Couche 2 fait exploser le contexte bien plus vite que la Couche 1 :
- **Browser Rendering et URL Scanner** : `get_url_html_content`, `get_url_markdown`, `get_url_snapshot` et `get_url_scan_har` peuvent déverser des arbres DOM entiers, des ressources base64 ou des traces HTTP Archive (HAR) complètes — dépassant aisément des dizaines ou centaines de kilo-octets en un seul appel.
- **Journaux d'audit et journaux Worker** : `auditlogs_by_account_id` accepte un `limit` allant jusqu'à **`1000`** enregistrements par appel, tandis que `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs` et `get_post` renvoient de grands tableaux de journaux JSON, des scripts worker regroupés ou des charges HTML complètes rejouées à chaque tour jusqu'à la compaction.

---

## Matrice comparative des 6 solutions pour les flux Cloudflare MCP

| Solution | Cible principale | Licence / Runtime | Protocoles | Mécanisme et interface | Économies vérifiées | Compromis honnêtes pour les équipes Cloudflare |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Propriétaire ; API Anthropic / Claude Code (`0` processus proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à l'API Claude / Claude Code ; ne résout pas les limites Cursor 40 ou OpenAI 128 ; pas de compression Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; compression réglable + option `--shrinkfit` (>20k chars) | **70 %–97 %** de réduction initiale | Exige un binaire natif Rust/PyO3/napi-rs ; pas d'autopsie hors ligne de facturation de session ni d'effondrement du cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | MIT ; binaire Go compilé + Web UI intégrée | `stdio`, `streamable-http`, `sse` | BM25 par démon (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Forte réduction BM25 (contourne proprement les plafonds 40/128) | Le démon + processus de quarantaine ajoutent du poids opérationnel ; pas de compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | MIT ; Node.js + Docker Compose + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés + bascules par outil et surcharges de métadonnées | Dépend du découpage manuel des workers | Nécessite Docker/BDD ; **pas de repliement BM25 par tour** dans un espace Cloudflare ; le dépôt amont signale des délais de maintenance |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur API GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de réduction Couche 1 (les 172 outils et 55 112 tok restent en frontal) ; doit s'empiler derrière un réducteur Couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit | MIT ; stdlib Python pur `>=3.11` (`0` dép. externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/tour), BM25 `<0.2ms`, `minify_tool_schema()`, troncature `16KB` + `token-autopsy` | **`99,3 %`** sur Cloudflare (`55 112 → 387`) ; **`99,6 %`** sur la référence 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (ne peut pas encapsuler directement les points d'accès distants OAuth/Streamable HTTP de Cloudflare) ; Python `>=3.11` ; troncature stricte `16KB` |

### Note cruciale sur le transport : OAuth Cloudflare distant vs `stdio` local
De nombreuses applications Cloudflare MCP s'exécutent comme **workers distants Streamable HTTP / SSE avec OAuth** (`mcp-remote` ou URL distantes directes). Cette distinction dicte directement quel optimiseur fonctionne :
- **Avertissement `hardfence` (`stdio` uniquement)** : Comme `hardfence` ne prend en charge que les serveurs `stdio` locaux (entrées `"command"` dans `.mcp.json`), il fonctionne proprement si vous lancez des serveurs `stdio` locaux ou passez par des sous-processus pont `mcp-remote`, **mais il ne peut pas terminer nativement Streamable HTTP distant ni gérer les flux OAuth**.
- **Où `mcp-compressor` et `mcpproxy-go` l'emportent** : Tous deux prennent nativement en charge **`streamable-http` et `sse`** (`mcp-compressor` gère aussi OAuth directement), ce qui en fait le bon choix pour les points de terminaison Cloudflare MCP hébergés — tandis que `--shrinkfit` (>20k chars) de `mcp-compressor` ou `Terse` aide à dompter les sorties HAR/journaux surdimensionnées.

---

## Auto-audit CLI en 60 secondes et matrice de décision

Vérifiez votre `.mcp.json` local ou configuration Cursor/Claude hors ligne en 60 secondes :

```bash
# 1. Mesurer les tokens de schéma au tour 1 sur chaque serveur MCP stdio configuré
uvx hardfence mcp-audit

# 2. Vérifier dans les sessions passées les effondrements du cache de prompt vs les réponses géantes
uvx hardfence autopsy --days 7

# 3. Replier les catalogues stdio locaux derrière un micronoyau fixe à 387 tokens (réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matrice de décision pour les équipes Cloudflare
1. **Connexion directe au nouveau serveur Code Mode `cloudflare/mcp`** : Vous bénéficiez déjà d'une façade à 2 outils ; concentrez-vous sur le ciblage des requêtes et le bornage des sorties Couche 2.
2. **Connexion à des workers Cloudflare distants Streamable HTTP / OAuth (`cloudflare/mcp-server-cloudflare`)** : Utilisez **Atlassian `mcp-compressor`** (HTTP + OAuth + `--shrinkfit`) ou **`mcpproxy-go`** (HTTP/SSE + quarantaine TPA + contournement des plafonds 40/128).
3. **Exécution de piles locales `stdio` Cloudflare + Docker + AWS sous Cursor / Claude / Codex** : Utilisez **`hardfence mcp-diet`** (`55 112 → 387` tok/tour, `-99,3 %`) plus `token-autopsy` pour détecter les effondrements de cache et les charges `get_url_*` / `auditlogs` surdimensionnées.
4. **Extraction de grands JSON tabulaires d'observabilité/audit (`query_worker_observability`, `auditlogs_by_account_id`)** : Empilez **Terse** sous votre réducteur Couche 1 pour une compression de réponse sans perte de 40 %–80 %+.
5. **Utilisation exclusive de Claude Code** : Activez **Anthropic Tool Search (`defer_loading: true`)** sans processus supplémentaire.

---

## Foire aux questions (FAQ)

### 1. Comment `get_http_data` peut-il coûter 1 496 tokens alors que sa description ne fait que 29 chars ?
Parce que le coût en tokens dans `cloudflare/mcp-server-cloudflare` vient de la **structure du schéma, pas de la prose**. `get_http_data` définit 9 paramètres de tableaux/enums profondément imbriqués (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`), contribuant aux `584` éléments d'enum du catalogue (jusqu'à `47` valeurs par enum) et coûtant `1 496` tokens bruts (`558` minifiés).

### 2. Pourquoi `minify_tool_schema()` n'a-t-il réduit Cloudflare que de 44,5 % (`55 112 → 30 560`) ?
La minification supprime les descriptions verbeuses (comme le guide de `1 597` chars de `query_worker_observability`) et nettoie les `46` champs `inputSchema.description` dupliqués à la racine, mais elle préserve les structures de paramètres imbriquées, les valeurs d'enum et la totalité des **172 entrées d'outils** — laissant >30k tokens/tour et dépassant toujours les plafonds de `40` outils de Cursor et `128` fonctions d'OpenAI.

### 3. `hardfence` peut-il proxifier les workers MCP distants avec OAuth de Cloudflare ?
Pas directement sur HTTP/OAuth — `hardfence mcp-diet` est strictement **`stdio` uniquement** aujourd'hui. Si vous vous connectez aux workers hébergés de Cloudflare via Streamable HTTP/SSE avec OAuth (sans les encapsuler dans un pont `stdio` local comme `mcp-remote`), choisissez **`mcp-compressor`** ou **`mcpproxy-go`**.

### 4. Quels outils Cloudflare MCP font exploser le contexte de Couche 2 le plus rapidement ?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id` (jusqu'à `limit: 1000`), `query_worker_observability`, `workers_get_worker_code` et `workers_builds_get_build_logs`. Gardez `limit` serré, privilégiez le Markdown au HTML/HAR brut dès que possible, et appliquez `--shrinkfit`, `Terse` ou le plafond de réponse `16KB` de `mcp-diet`.

---

## Benchmarks associés
- [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse des MCP Navigateur, Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark des tokens AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Benchmark des tokens Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Benchmark des tokens Docker MCP (`ckreiling/mcp-server-docker`)](../tools/docker.md)
