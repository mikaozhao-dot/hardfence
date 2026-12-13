[English](../../en/tools/linear.md) | [简体中文](../../zh-CN/tools/linear.md) | [Index des benchmarks](../index.md)

# Benchmark de coût en jetons Linear MCP : pourquoi 198 outils consomment 77 477 jetons par tour et comment réduire de 99,5 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses atouts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont documentées avec la même transparence.

Connecter un agent de codage IA directement à Linear transforme le tri de sprint, la décomposition d'issues, le suivi des livraisons et les mises à jour de documentation en un workflow en boucle fermée. Pourtant, lorsque les équipes branchent le populaire serveur `@tacticlaunch/mcp-linear` à Claude Code, Cursor, Codex CLI ou Antigravity, elles subissent aussitôt deux mauvaises surprises : **chaque tour de conversation démarre avec 77 477 jetons de surcharge statique `tools/list`**, et les clients dotés de plafonds stricts — tels que la limite de 40 outils de Cursor et la limite de 128 fonctions d'OpenAI/VS Code — rejettent ou tronquent silencieusement le catalogue avant même qu'une seule issue soit interrogée.

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Mesure locale sur poste`** (`local_measured`)
- **Référence de preuve (`evidence_ref`) :** Sonde stdio locale (`mcp_probe.probe_server`) : `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (identique sur chaque benchmark de cette matrice)
- **Note sur les variantes du serveur :** les mesures ci-dessous portent sur `@tacticlaunch/mcp-linear` (`198` outils). Les alternatives plus légères ou hébergées ont des empreintes très différentes : [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) n'expose que `5` outils principaux d'issues, tandis que le MCP hébergé officiel de Linear fonctionne via HTTP distant sur `https://mcp.linear.app/mcp`.

| Métrique | Valeur | Notes |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **198** | Dépasse le plafond de 40 outils de Cursor (`4,95x`) et de 128 outils d'OpenAI/VS Code (`1,55x`) |
| **Poids brut du schéma (`raw_tokens`)** | **77 477** jetons par tour | `583 744` B de JSON UTF-8 brut envoyés au tour 1 avant l'entrée utilisateur |
| **Poids moyen (`avg_tokens_per_tool`)** | **391** jetons par outil | Tiré par les schémas de réponse plutôt que par la prose |
| **Poids minifié (`minified_tokens`)** | **29 473** jetons par tour | `-62,0 %` via `minify_tool_schema()`, mais toujours 198 outils dans `tools/list` |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-99,5 %** | `77 477 → 387` jetons par tour |
| **Étiquettes de surcharge (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `outputSchema` représente à lui seul `50,3 %` du poids brut |

Pour situer `77 477` jetons par tour : sur notre poste de travail de référence à 5 serveurs (`davinci-resolve` `37` outils / `39 780` jetons, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471`), cinq serveurs complets totalisent **193 outils = 99 331 jetons par tour** (`387` jetons par tour repliés, `-99,6 %`). Monter `@tacticlaunch/mcp-linear` seul consomme **78 % de ce budget entier à cinq serveurs** — et dépasse un serveur `comfy-mcp` autonome (`39` outils ≈ `19 341` jetons par tour) d'un facteur `4x`.

---

## Pourquoi Linear consomme 77 477 jetons par tour : décomposition des coûts à deux couches

### Couche 1 : gonflement du schéma `tools/list` et duplication des métadonnées

L'inspection de la charge brute `tools/list` de `@tacticlaunch/mcp-linear` révèle un coupable inhabituel. La plupart des serveurs MCP gonflés souffrent de docstrings multi-paragraphes ; dans `@tacticlaunch/mcp-linear`, les descriptions ne totalisent que **2 749 jetons** sur les 198 outils (~14 jetons par outil). La véritable explosion à `77 477` jetons provient de trois sources structurelles :

1. **`outputSchema` sur 198/198 outils (`38 938` jetons — `50,3 %` du poids brut) :** chaque outil déclare un `outputSchema` JSON verbeux décrivant objets de retour imbriqués, champs de statut et horodatages, alors que les boucles d'appel LLM inspectent principalement `inputSchema` pour remplir les arguments.
2. **`annotations` sur 198/198 outils (`5 435` jetons — `7,0 %` du poids brut) :** chaque outil répète les blocs `readOnlyHint`, `destructiveHint`, `idempotentHint` et `openWorldHint`. Ensemble, `outputSchema` + `annotations` consomment **44 373 jetons (`57,3 %`)** avant même la définition du moindre paramètre d'entrée.
3. **Dispersion sur 19+ domaines et arbres de filtres profonds (`24+` surfaces d'administration) :** le catalogue couvre `Issue` (`33` outils), `Project` (`18`), `Customer` (`14`), `Document` (`13`), `Initiative` (`13`), `Team` (`12`), `OAuth` (`10`, dont `linear_createManagedOAuthApplication` et la rotation de secrets), `Cycle` (`7`), `Webhook` (`6`), `Roadmap` (`5`), `Release` / `ReleasePipeline` et `AuditEvents`. La plupart des sessions de codage n'utilisent que 4 à 6 outils d'issues/commentaires, mais chaque tour paie pour l'administration OAuth et le CRUD client.

#### Top 5 des outils les plus lourds dans `@tacticlaunch/mcp-linear`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Facteur structurel principal |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2 098** | **731** | Schéma de `7 305` B embarquant un objet `dates` à 7 branches (`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`), chacune répétant les sous-schémas `{after, before, on}` |
| 2 | `linear_updateDocument` | **1 134** | **455** | Miroir `outputSchema` complet + métadonnées de document multi-champs et paramètres de corps Markdown |
| 3 | `linear_createManagedOAuthApplication` | **1 016** | **556** | Tableaux de portées OAuth administratives, validation d'URI de rappel et contrat de sortie verbeux |
| 4 | `linear_createDocument` | **971** | **380** | Champs imbriqués de liaison projet/initiative/équipe plus `outputSchema` complet de document |
| 5 | `linear_getDocuments` | **920** | **301** | Pagination, prédicats de filtrage et `outputSchema` imbriqué de liste de documents |

Pourquoi le **Prompt Caching** du fournisseur n'efface-t-il pas ce coût ? Bien qu'il réduise les tours consécutifs rapides, les workflows d'ingénierie brisent sans cesse le TTL de 5 minutes : changer de branche, attendre un pipeline CI ou une suite de tests, lancer des sous-agents (chacun chargeant à froid le préfixe de `77 477` jetons) ou déclencher une compaction de contexte provoque des lectures non cachées ou des écritures de cache complètes. Pire, `198` schémas actifs restent dans la fenêtre d'attention du modèle, diluant la précision des paramètres et brisant les plafonds clients (`40` dans Cursor, `128` dans OpenAI/VS Code).

### Couche 2 : boule de neige des réponses `tools/call`

Dès qu'un agent interroge des issues ou des documents, la **couche 2** prend le relais. Des appels non bornés à `linear_searchIssues`, `linear_getIssues`, `linear_getProjectIssues` ou `linear_getDocuments` renvoient de riches tableaux JSON issus de GraphQL — avec descriptions Markdown complètes, objets assignés/créateurs imbriqués, métadonnées d'état, étiquettes et historiques de commentaires. Chaque charge ajoutée à la transcription est **rejouée à chaque tour suivant** jusqu'à compaction. Même une modeste séquence de tri en trois appels (`searchIssues` → `getIssueById` → `getComments`) peut ajouter `15 000–40 000` jetons d'historique persistant.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP

Le choix de la bonne atténuation dépend de votre mix de clients MCP, du transport (`stdio` vs HTTP hébergé) et du poste dominant de votre facture (schémas de couche 1 ou charges JSON de couche 2) :

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API / Claude Code côté serveur (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à Anthropic API & Claude Code (pas de Cursor, Codex CLI, Antigravity) ; aucune compression de réponse en couche 2 |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` optionnel (>20 000 chars) | **70 %–97 %** de réduction initiale | Dépendances binaires natives Rust/PyO3/napi-rs ; pas d'autopsie hors ligne ni d'analyse de chute de cache |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine Tool Poisoning Attack (TPA) et SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Démon persistant + validation de quarantaine ajoutent du poids opérationnel ; pas de compression JSON couche 2 sans perte |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Isole les serveurs en Namespaces/Workspaces avec interrupteurs par outil et points d'accès unifiés | Dépend du découpage/bascules manuels | Exige Docker/Node.js + BDD ; pas de repliement BM25 automatique par tour dans un espace ; retards de maintenance signalés |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`, vérifiée aller-retour) + deltas inter-appels | **59,1 %** sur charges API GitHub ; **40 %–80 %+** sur JSON verbeux | **Ne replie pas les schémas de couche 1** (les 198 outils Linear et `77 477` jetons restent initiaux sans proxy couche 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour) via Okapi BM25 `<0.2ms` + `minify_tool_schema()` + plafond `16KB` + `token-autopsy` | **99,5 %** sur Linear (`77 477 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (pas de Web GUI, Streamable HTTP ni proxy OAuth pour `mcp.linear.app/mcp`) ; exige **Python >=3.11** ; **troncature dure `16KB` (`16 384 B`)** plutôt qu'une sérialisation sans perte à la Terse |

### Cas où les alternatives surpassent `hardfence` sur Linear

Soyons pragmatiques sur les limites de transport et de fonctionnalités :
- Si votre équipe se connecte au **MCP HTTP hébergé officiel de Linear (`https://mcp.linear.app/mcp`)** avec OAuth plutôt qu'en `stdio` local (`npx @tacticlaunch/mcp-linear`), `hardfence` ne peut pas le relayer aujourd'hui car `mcp-diet` est strictement `stdio` uniquement. Utilisez **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`** (si Claude uniquement).
- Si vous gardez `@tacticlaunch/mcp-linear` sur `stdio` et exécutez de lourdes requêtes `linear_searchIssues` où tronquer à `16KB` supprimerait des issues en fin de liste, **empilez Terse sous un proxy de couche 1** (`mcp-diet` ou `mcp-compressor`) pour compresser sans perte les clés JSON répétitives de `40 %–80 %+`.

---

## Auto-audit CLI en 60 secondes et guide de décision

Mesurez hors ligne votre configuration MCP active avant de tout modifier :

```bash
# 1. Audit en lecture seule des serveurs MCP stdio locaux configurés (0 appel réseau)
uvx hardfence mcp-audit

# 2. Attribuer les 7 derniers jours de consommation (schéma vs charges d'outils vs chutes de cache)
uvx hardfence autopsy --days 7
```

**Guide de décision pratique pour Linear :**
1. **Besoin uniquement de lecture/création/commentaire d'issues ?** Envisagez de passer du serveur `@tacticlaunch/mcp-linear` à 198 outils vers `jerhadf/linear-mcp-server` à 5 outils, ou de désactiver les domaines administratifs inutilisés (OAuth/Customers/Initiatives) via les interrupteurs **MetaMCP**.
2. **Besoin de toute la surface de 198 outils dans Cursor ou OpenAI/VS Code (plafonds `40` / `128`) ?** Encapsulez `@tacticlaunch/mcp-linear` derrière **`hardfence mcp-diet`**, **`mcpproxy-go`** ou **`mcp-compressor`** pour condenser `198` outils (`77 477` jetons) en `2` outils de découverte/invocation (`387` jetons par tour sous `mcp-diet`, `-99,5 %`).
3. **Utilisation du point d'accès HTTP/OAuth hébergé de Linear (`mcp.linear.app/mcp`) ?** Choisissez **`mcp-compressor`** ou **`mcpproxy-go`** (ou **`defer_loading: true`** sous Claude Code).

---

## Foire aux questions (FAQ)

### 1. Pourquoi Linear MCP dépasse-t-il la limite de 40 outils de Cursor et celle de 128 fonctions d'OpenAI ?
`@tacticlaunch/mcp-linear` enregistre `198` outils distincts sur `19+` domaines produit (des issues et cycles aux applications OAuth gérées et besoins clients). Cela dépasse de près de `5x` le plafond de `40` outils de Cursor et de `70` outils la limite de `128` fonctions d'OpenAI/VS Code. Encapsuler le serveur dans un proxy paresseux BM25 (`hardfence mcp-diet`, `mcpproxy-go` ou `mcp-compressor`) ne présente que `2–5` méta-outils au client, contournant proprement ces plafonds stricts.

### 2. Pourquoi `outputSchema` est-il responsable de plus de la moitié du poids en jetons de Linear MCP ?
Dans notre mesure locale de `@tacticlaunch/mcp-linear`, tous les `198/198` outils incluent des définitions JSON `outputSchema` complètes totalisant `38 938` jetons (`50,3 %` des `77 477` jetons), plus `5 435` jetons d'`annotations` (`7,0 %`). Comme l'invocation d'outil MCP standard ne valide les arguments que sur `inputSchema`, supprimer `outputSchema` et `annotations` via `minify_tool_schema()` enlève 62 % (`77 477 → 29 473`) — même si le repliement des `198` outils derrière `mcp_discover` + `mcp_invoke` (`387` jetons par tour) reste nécessaire pour éliminer la taxe restante de `29k` par tour.

### 3. `jerhadf/linear-mcp-server` ou `https://mcp.linear.app/mcp` coûtent-ils aussi 77 477 jetons ?
Non. Le chiffre de `77 477` jetons s'applique spécifiquement à `@tacticlaunch/mcp-linear` (`198` outils) sondé localement. `jerhadf/linear-mcp-server` n'expose que `5` outils de base, et le serveur officiel de Linear à `https://mcp.linear.app/mcp` utilise Streamable HTTP distant avec une surface officielle plus restreinte. Exécutez toujours `uvx hardfence mcp-audit` sur votre propre configuration pour vérifier votre variante exacte.

### 4. Puis-je utiliser `hardfence` avec le serveur MCP HTTP hébergé officiel de Linear ?
Pas directement aujourd'hui. Le proxy `mcp-diet` de `hardfence` est `stdio` uniquement et exige Python `>=3.11` avec lancement de commande locale (`npx -y @tacticlaunch/mcp-linear`). Pour les points d'accès HTTP/OAuth distants comme `https://mcp.linear.app/mcp`, utilisez Atlassian Labs `mcp-compressor`, `mcpproxy-go` ou Anthropic `defer_loading` natif.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [Jira MCP (`22 490` jetons)](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
