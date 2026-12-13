[English](../../en/tools/docker.md) | [简体中文](../../zh-CN/tools/docker.md) | [Index des benchmarks](../index.md)

# Benchmark de coût en jetons Docker MCP : 19 outils, 3 232 jetons par tour et pourquoi les vidages de journaux en couche 2 comptent davantage

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses atouts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont exposées avec la même transparence.

Face à des catalogues SaaS tentaculaires comme Linear (`77 477` jetons) ou Jira (`22 490` jetons), `ckreiling/mcp-server-docker` paraît trompeusement léger au premier regard : **19 outils totalisant 3 232 jetons d'entrée bruts par tour**. Alors pourquoi Docker fait-il encore exploser la fenêtre de contexte des agents de codage dans les vraies sessions DevOps ?

L'extraction du schéma raconte une histoire nette en deux volets. D'abord, **48,0 % du poids initial du schéma Docker MCP provient de trois schémas Pydantic de conteneurs copiés-collés**, et la minification de prose ne coupe presque rien (`-2,5 %`). Ensuite, si replier Docker *seul* économise un modeste `2 845` jetons par tour (`-88,0 %`), les **vidages d'exécution de couche 2** (`fetch_container_logs` avec `tail="all"` et `list_containers(all=True)`) injectent couramment des dizaines ou centaines de kilooctets de journaux et de JSON de conteneurs arrêtés en un seul appel.

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Extraction de schéma de dépôt public`** (`public_repo_extracted`)
- **Référence de preuve (`evidence_ref`) :** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| Métrique | Valeur | Notes |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **19** | Bien en dessous des plafonds de 40 outils de Cursor et 128 fonctions d'OpenAI/VS Code |
| **Poids brut du schéma (`raw_tokens`)** | **3 232** jetons par tour | `23 868` B de JSON UTF-8 brut extrait des modèles Pydantic |
| **Poids moyen (`avg_tokens_per_tool`)** | **170** jetons par outil | Tiré vers le haut par 3 outils lourds de cycle de vie conteneur (`495–544` jetons chacun) |
| **Poids minifié (`minified_tokens`)** | **3 151** jetons par tour | Seulement **`-2,5 %`** (`-81` jetons) via `minify_tool_schema()` — aucune prose ni métadonnée superflue à couper |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-88,0 %** | `3 232 → 387` jetons par tour (`2 845` jetons économisés en autonome) |
| **Étiquettes de surcharge (`bloat_tags`)** | `Deep schemas` | Blocs Pydantic `anyOf[..., null]` imbriqués dans les outils de création de conteneur |

### Évaluation franche : autonome vs pile multi-serveurs

Il faut rester totalement honnête sur l'échelle : si `mcp-server-docker` est le **seul** serveur MCP que vous exécutez, `3 232` jetons par tour ne ruineront pas une fenêtre de contexte de 200k au tour 1 — le replier économise `2 845` jetons par tour (`-88,0 %`). Son coût de couche 1 devient significatif lorsque Docker siège dans une vraie pile d'ingénierie aux côtés de `kubernetes` (`7 094`), `github`, `linear` (`77 477`) ou `azure` (`48 933`) — à l'image de notre poste de travail de référence à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 outils, 99 331 jetons par tour → 387 repliés, -99,6 %**, avec `comfy-mcp` optionnel à `39` outils ≈ `19 341` jetons par tour). Pour Docker en particulier, la **sécurité de sortie en couche 2** compte tout autant que le repliement en couche 1.

---

## Pourquoi Docker MCP se comporte ainsi : décomposition des coûts à deux couches

### Couche 1 : 48,0 % du poids du schéma dans 3 outils conteneurs Pydantic copiés-collés

L'inspection des 19 schémas extraits de `src/mcp_server_docker/server.py` explique pourquoi `minify_tool_schema()` n'atteint que `-2,5 %` (`3 232 → 3 151` jetons) :

1. **Zéro bruit de métadonnées de framework :** contrairement aux serveurs FastMCP ou TypeScript SDK qui émettent `outputSchema`, `annotations` et `_meta`, `ckreiling/mcp-server-docker` n'émet **`0/19` `outputSchema`**, **`0/19` `annotations`** et **`0/19` `_meta`**. La prose totale de description sur les 19 outils n'est que de **`170` jetons**.
2. **Trois schémas conteneurs Pydantic `anyOf` dupliqués (`1 550 / 3 232 = 48,0 %`) :** près de la moitié de l'empreinte du serveur provient de `recreate_container` (`544`), `run_container` (`511`) et `create_container` (`495`). Chaque outil duplique exactement les mêmes enveloppes d'union optionnelles générées par Pydantic (`anyOf: [{type: ...}, {type: "null"}]`) pour `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes` et `labels`. Le seul paramètre `ports` s'étend sur un **schéma imbriqué à 4 niveaux** (`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`).
3. **Pourquoi la minification échoue ici :** comme il n'y a ni docstrings gonflées ni blocs `outputSchema` à retirer, seul le **repliement paresseux d'outils** (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) peut faire passer ces `3 232` jetons sous `400`.

#### Top 5 des outils les plus lourds dans `ckreiling/mcp-server-docker`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Cause structurelle |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | Configuration conteneur Pydantic dupliquée (`ports` `anyOf` à 4 niveaux, `environment`, `volumes`, `labels`) + `container_id` optionnel |
| 2 | `run_container` | **511** | **511** | Schéma de paramètres `anyOf[..., null]` profondément imbriqué identique ; `0` jeton réductible par minification |
| 3 | `create_container` | **495** | **495** | Arbre de paramètres conteneur identique sans démarrage automatique ; `0` jeton réductible par minification |
| 4 | `list_images` | **208** | **177** | Objet `anyOf` `filters` (`dangling`, `label`, `reference`) + options `all`/`name` |
| 5 | `create_network` | **162** | **162** | Champs Pydantic nullables `driver`, `internal`, `labels`, `options` |

### Couche 2 : bombes de contexte `fetch_container_logs(tail="all")` et `list_containers(all=True)`

Dans les boucles de débogage Docker, la **couche 2 (sortie `tools/call`)** est le tueur principal du budget :
- **`fetch_container_logs` :** les valeurs par défaut ou appels passant `tail="all"` (ou `tail=5000`) sur un microservice qui plante déversent des traces de pile massives, des lignes de healthcheck répétées et des séquences couleur ANSI directement dans la transcription.
- **`list_containers(all=True)` / `list_images(all=True)` :** sur un poste actif ou un runner CI comptant des dizaines de conteneurs arrêtés et couches de build orphelines, renvoyer des objets complets non paginés injecte des clés JSON répétitives rejouées à chaque tour de débogage suivant.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API / Claude Code côté serveur (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à Anthropic API & Claude Code ; **ne plafonne ni ne compresse les explosions couche 2 de `fetch_container_logs`** |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` + `--shrinkfit` optionnel (>20 000 chars) | **70 %–97 %** initial ; `--shrinkfit` gère les sorties >20k | Dépendances natives Rust/PyO3/napi-rs ; pas d'autopsie hors ligne ni d'analyse de chute de cache |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine TPA et SARIF | Forte réduction BM25 en piles multi-serveurs | Démon persistant + approbations de quarantaine lourds pour un serveur Docker local à 19 outils ; pas de compression JSON couche 2 sans perte |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Isole les serveurs en Namespaces/Workspaces avec interrupteurs par outil | Dépend du découpage des espaces | **Dépendance ironique :** MetaMCP exige lui-même Docker + BDD ; pas de repliement BM25 par tour dans un espace ; retards de maintenance signalés |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur API GitHub ; **40 %–80 %+** sur tableaux JSON répétitifs | Idéal pour les tableaux JSON `list_containers` / `list_images`, **moins efficace sur le texte brut non structuré de `fetch_container_logs`**, et laisse la couche 1 intacte |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour), BM25 `<0.2ms` + rail de troncature `16KB` (`16 384 B`) + `token-autopsy` | **88,0 %** sur Docker (`3 232 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (sans Web UI, HTTP ni OAuth) ; exige **Python >=3.11** ; **troncature dure `16KB`** coupant les lignes de queue sur journaux/listes géants au lieu d'un encodage sans perte à la Terse |

### Choisir la bonne protection pour Docker

- Si votre douleur principale vient du **texte non borné de `fetch_container_logs`**, le plafond `16KB` (`16 384` B) de `hardfence mcp-diet` ou `mcp-compressor --shrinkfit` (>20k chars) empêche un seul conteneur en crash de déverser 150k jetons en contexte — alors que `defer_loading` et `MetaMCP` n'offrent aucune protection de sortie en couche 2.
- Si vous inspectez souvent de **grands tableaux structurés `list_containers` ou `list_images`** sans troncature, empilez **Terse** sous `mcp-diet` ou `mcp-compressor`.

---

## Auto-audit CLI en 60 secondes et guide de décision

Auditez votre pile MCP Docker + DevOps localement en moins d'une minute :

```bash
# 1. Mesurer hors ligne tous les schémas MCP stdio locaux (Docker + K8s + GitHub + etc.)
uvx hardfence mcp-audit

# 2. Vérifier si les journaux de conteneurs ou les défauts de cache schéma ont causé votre dépense des 7 derniers jours
uvx hardfence autopsy --days 7
```

**Recommandations pratiques pour Docker :**
1. **Docker monté seul ?** Ne sur-ingéniez pas la couche 1 — imposez simplement `tail=100` (jamais `"all"`) sur `fetch_container_logs` et `all=False` sur `list_containers`, ou lancez `hardfence mcp-diet` spécifiquement pour son rail de sortie `16KB`.
2. **Docker empilé avec `kubernetes`, `aws`, `linear` ou `github` ?** Repliez toute la pile `stdio` locale derrière **`hardfence mcp-diet`** (`387` jetons par tour au total sur tous les serveurs) ou **`mcp-compressor`**.
3. **Besoin de tableaux JSON conteneurs/images sans perte ?** Empilez **Terse** sous votre proxy de couche 1.

---

## Foire aux questions (FAQ)

### 1. Replier Docker MCP seul pour `3 232` jetons par tour vaut-il la peine ?
En autonome, replier `ckreiling/mcp-server-docker` économise `2 845` jetons par tour (`3 232 → 387`, `-88,0 %`), ce qui reste modeste comparé à `linear` (`77 477`) ou `azure` (`48 933`). Le repliement de Docker prend toute sa valeur dans deux cas : lorsque Docker est monté avec d'autres MCP DevOps lourds (`kubernetes`, `aws`, `github`), et lorsque vous voulez le rail de troncature `16KB` de `mcp-diet` protégeant `fetch_container_logs`.

### 2. Pourquoi `minify_tool_schema()` n'a-t-il réduit Docker MCP que de 2,5 % (`3 232 → 3 151`) ?
Parce que `ckreiling/mcp-server-docker` a déjà des descriptions minimales (`170` jetons au total sur 19 outils) et zéro bloc `outputSchema`/`annotations`/`_meta`. Près de la moitié de ses jetons (`1 550 / 3 232 = 48,0 %`) résident dans les définitions structurelles Pydantic `anyOf[..., null]` répétées sur `recreate_container`, `run_container` et `create_container`, que la minification ne peut pas supprimer sans casser la validation.

### 3. Quel est le plus gros piège de jetons en couche 2 dans Docker MCP ?
`fetch_container_logs` avec `tail="all"` (ou un grand nombre de lignes) et `list_containers(all=True)` sur des hôtes ayant de nombreux conteneurs arrêtés. Un seul vidage de trace bruyant est rejoué à chaque tour suivant jusqu'à compaction du contexte.

### 4. Ces chiffres Docker ont-ils été mesurés sur un démon Docker actif ou extraits du code source ?
Ce sont des métriques d'**Extraction de schéma de dépôt public (`public_repo_extracted`)** dérivées directement de `ckreiling/mcp-server-docker` (`src/mcp_server_docker/server.py`, commit `57a7df208fdc2362505835f670e53c66f3717c48`) via la formule déterministe `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [Kubernetes MCP (`7 094` jetons)](../tools/kubernetes.md) · [AWS MCP (`2 266` jetons)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
