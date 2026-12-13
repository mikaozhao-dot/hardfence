[English](../../en/tools/figma.md) | [简体中文](../../zh-CN/tools/figma.md) | [Index des benchmarks](../index.md)

# Benchmark de jetons Figma MCP (`GLips/Figma-Context-MCP`) : pourquoi un schéma de 1 141 jetons sature tout de même le contexte en couche 2

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses compromis réels, y compris les cas où `hardfence` seul offre un faible retour sur investissement ; toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` (`stdio` uniquement, aucune Web UI ni proxy HTTP/OAuth distant, Python `>=3.11` requis, troncature à `16KB` / `16 384 B`) sont exposées avec la même transparence.

Si l'on ne regarde que le poids du schéma au tour 1, [`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP) (`figma-developer-mcp`) ressemble au serveur MCP créatif le plus sobre de tout notre benchmark de 50 outils. Sondé en direct via `stdio` local, il n'expose que **2 outils** totalisant **1 141 jetons bruts par tour** (**570 jetons par outil** en moyenne).

Cela mène directement à une conclusion d'ingénierie honnête : **si vous exécutez Figma MCP seul, le repliement de schéma de couche 1 offre un retour sur investissement modeste** — réduire `1 141 → 387` jetons n'économise que **754 jetons par tour (`-66,1 %`)**, ce qui compense à peine un aller-retour `mcp_discover` supplémentaire. Le véritable tueur de contexte de Figma se situe presque entièrement en **couche 2 (`tools/call`)** : des traversées d'arbres de nœuds `get_figma_data` sans borne et des chaînes de surcharge d'instances qui inondent les sessions de codage avec des dizaines de milliers de jetons d'arborescences JSON répétitives.

---

## Périmètre de mesure et source des données

| Champ | Valeur vérifiée |
| :--- | :--- |
| **Source des données** | **Mesure locale sur poste** (`local_measured`) |
| **Référence de preuve (`evidence_ref`)** | Sonde stdio locale (`mcp_probe.probe_server`) : `npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **Nombre d'outils exposés (`tool_count`)** | **2 outils** |
| **Jetons de schéma bruts (`raw_tokens`)** | **1 141 jetons par tour** (**570 jetons par outil** en moyenne) |
| **Schéma minifié (`minified_tokens`)** | **541 jetons** (`47,4 %` du brut ; `-52,6 %`) |
| **Replié (`hardfence mcp-diet`)** | **387 jetons par tour** (**`-66,1 %`** par rapport au brut) |
| **Étiquettes de diagnostic (`bloat_tags`)** | `Deep schemas` |
| **Formule d'estimation de jetons** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Frontière de provenance** : Les métriques `figma` ci-dessus correspondent à une **Mesure locale sur poste** capturée directement depuis la réponse JSON-RPC `tools/list` en direct de `figma-developer-mcp` sous macOS.

---

## Décomposition de couche 1 : sobriété en solo vs économie d'une pile multi-serveurs

Voici la décomposition complète des 2 outils extraits de la capture `figma.json` :

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Taux conservé | Structure du schéma et notes |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45,5 %` | Objet `nodes[]` imbriqué à 8 propriétés (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, matrice 2D `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), expressions régulières, `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52,1 %` | Seulement 3 paramètres (`fileKey`, `nodeId`, `depth`) ; surface de couche 1 minuscule, rayon d'explosion énorme en couche 2 |

### Quand le repliement de couche 1 est rentable — ou non — pour Figma
- **Session Figma autonome :** Replier `1 141` jetons à `387` ne retire que **754 jetons par tour**. Sur un serveur à 2 outils, ajouter une indirection `mcp_discover` pour économiser 754 jetons vaut rarement un aller-retour supplémentaire, sauf sous un budget de contexte local extrêmement serré.
- **Pile de poste de travail multi-serveurs :** Figma fonctionne rarement seul lors de l'ingénierie UI ou des passages design-vers-moteur. Sur notre base de référence à 5 serveurs (`davinci-resolve` : 37 / `39 780`, `libtv` : 70 / `38 413`, `chrome-devtools` : 33 / `9 165`, `editroom` : 44 / `8 502`, `gbrain` : 9 / `3 471`), **193 outils consomment 99 331 jetons par tour** avant d'ajouter `comfy-mcp` (`39` outils ≈ `19 341` jetons par tour ; `17 510` en télémétrie v0.10.0) ou [`unity`](../tools/unity.md) (`32 856` jetons). Au sein d'un proxy `mcp-diet` multi-serveurs, l'ajout de Figma entraîne **0 jeton marginal de couche 1**, car tous les serveurs amont partagent le même micro-noyau à **387 jetons par tour** (`-99,6 %` sur la base à 5 serveurs).

---

## Anatomie de couche 2 : le véritable tueur de contexte dans `get_figma_data`

Même si `get_figma_data` ne coûte que **338 jetons bruts** à déclarer, son schéma renferme deux choix de conception qui provoquent régulièrement des **explosions de contexte en couche 2 (`tools/call`)** dans les workflows frontend, Unity UI Toolkit et After Effects :

1. **`depth` décourage explicitement son propre usage dans le prompt :**
   Dans `figma.json`, `get_figma_data.inputSchema.properties.depth.description` indique textuellement :
   > `"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."`
   Comme le schéma demande au modèle d'IA de *ne pas* passer `depth` sauf consigne contraire, appeler `get_figma_data` sur une page Figma multi-écrans ou un système de composants dense déclenche une **traversée récursive sans borne de l'arborescence**.
2. **Chaînes profondes de surcharge d'instances (`nodeId`) :**
   `nodeId` accepte des identifiants standards (`1234:5678`) ainsi que des chemins de surcharge délimités par des points-virgules (`I5666:180910;1:10515;1:10336`). Les maquettes complexes chargées d'instances imbriquées, de règles Auto Layout, de remplissages, contours, styles typographiques et géométries vectorielles renvoient des arbres JSON massifs en une seule réponse `tools/call` — et chaque tour CSS, React ou Unity UXML suivant rejoue l'intégralité de cette charge utile dans l'historique.

### Atténuation en trois étapes pour les workflows Figma design-to-code
1. **Passer un `nodeId` d'URL précis + un `depth` faible :** évitez d'appeler `get_figma_data` avec uniquement `fileKey`. Extrayez `node-id=...` de l'URL, démarrez à `depth: 2` et récupérez les cadres feuilles individuellement.
2. **Compresser sans perte les arbres de nœuds avec `Terse` :** comme le JSON Figma répète les clés (`id`, `name`, `type`, `layout`, `fills`, `strokes`, `style`, `children`), **Terse** (`__terse_dict__` / `__terse_table__`) réduit les charges utiles de **40 %–80 %+** sans perdre de couleurs hexadécimales ni d'espacements.
3. **Utiliser le plafond `16KB` (`16 384 B`) de `hardfence` comme disjoncteur :** il empêche les vidages de page entière d'empoisonner une fenêtre de 200k, avec le compromis honnête que les nœuds de queue tronqués nécessitent des appels `nodeId` ciblés plutôt qu'une rétention sans perte.

---

## Comparaison équitable : 6 solutions de réduction de jetons MCP pour Figma

| Solution | Couche principale | Clients et transports supportés | Pertinence pour Figma MCP | Compromis honnêtes et prérequis |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`tools/list`) | Claude API et Claude Code uniquement | Utile seulement dans les grands catalogues Claude multi-serveurs ; **n'arrête pas les vidages couche 2 de `get_figma_data`** | Réservé à Anthropic ; zéro compression des réponses de couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Couche 1 + plafond optionnel | Tout client MCP (`stdio`, `streamable-http`, `sse`, OAuth) | Repliement couche 1 multi-serveurs (`70 %–97 %`) + **option `--shrinkfit`** (plafond récupérable >20k chars) | Dépend de binaires compilés Rust/PyO3/napi-rs ; pas d'autopsie hors ligne `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Couche 1 + sécurité | Tout client MCP (`stdio`, `streamable-http`, `sse`) | Agrégation BM25 + quarantaine de sécurité TPA pour piles design/dev multi-serveurs | Démon Go + Web UI lourds pour un utilisateur Figma solo ; pas de compression couche 2 sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Couche 1 (isolation d'espace) | Tout client MCP (`stdio`, `streamable-http`, `sse`) | Isole Figma hors des espaces backend ; **ne réduit pas le JSON de `get_figma_data`** | Exige Docker/Node.js + BDD ; pas de repliement par tour ni de compression couche 2 ; maintenance amont ralentie |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Couche 2 (`tools/call`)** | Tout client MCP `stdio` (empilable) | **Meilleur ROI autonome pour Figma** : compression sans perte de **40 %–80 %+** sur les arbres JSON `get_figma_data` | Ne replie pas les schémas de couche 1 (impact mineur pour Figma seul à 1 141 jetons, majeur en multi-serveurs sans empilement) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(auteur)* | Couche 1 + plafond `16KB` + audit | Tout client MCP `stdio` | Taxe marginale `0` en pile multi-serveurs (`387` jetons par tour, `-66,1 %` seul) + **disjoncteur `16KB`** + autopsie de session | **`stdio` uniquement** (sans Web UI/HTTP/OAuth) ; exige **Python >=3.11** ; la troncature dure `16KB` coupe les nœuds de queue contrairement à la compression sans perte de Terse |

---

## Auto-audit en 60 secondes et matrice de décision

```bash
# 1. Vérifier si Figma pèse peu en couche 1 dans une pile MCP plus large
uvx hardfence mcp-audit

# 2. Contrôler si les réponses couche 2 de get_figma_data dictent votre facture
uvx hardfence autopsy --days 7
```

| Votre workflow Figma MCP | Outillage recommandé |
| :--- | :--- |
| **Figma MCP seul** (`1 141` jetons) convertissant des maquettes multi-couches en code UI | **Terse** (compression couche 2 sans perte) + ciblage strict `nodeId` / `depth` |
| **Figma + pile lourde design/code** (`Chrome DevTools`, `Playwright`, `Unity`, `GitHub`) | **Proxy couche 1 (`hardfence mcp-diet` / `mcp-compressor`) + `Terse`** empilés |
| **Garde-fou `stdio` hors ligne sans dépendance** contre les vidages complets accidentels | **`hardfence`** (plafond `16KB` + analyse `token-autopsy`, pur Python `>=3.11`) |
| **Passerelle design HTTP/SSE distante** nécessitant une troncature récupérable | **`Atlassian mcp-compressor --shrinkfit`** |

---

## Foire aux questions (FAQ)

### 1. Dois-je encapsuler `figma-developer-mcp` dans `hardfence mcp-diet` si Figma est mon seul serveur MCP ?
Généralement non pour les seules économies de couche 1. Replier `1 141 → 387` n'économise que `754` jetons par tour tout en ajoutant un appel `mcp_discover` au premier usage. Encapsulez Figma dans `mcp-diet` principalement lorsqu'il cohabite avec des serveurs lourds (comme `unity` `32 856` ou `chrome-devtools` `9 165`) ou lorsque vous voulez le plafond strict de `16KB`.

### 2. Pourquoi `download_figma_images` (`803` jetons) pèse-t-il plus du double de `get_figma_data` (`338` jetons) en couche 1 ?
`download_figma_images` déclare un schéma de tableau imbriqué `nodes[]` contenant 8 propriétés (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, matrice 2D `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), des règles regex et des métadonnées `$schema` — alors que `get_figma_data` n'a besoin que de `fileKey`, `nodeId` et `depth`.

### 3. Pourquoi `get_figma_data` sature-t-il toujours ma fenêtre de contexte si son schéma ne fait que 338 jetons ?
Parce que son schéma avertit le modèle de ne *pas utiliser `depth` sauf demande explicite* ; les agents récupèrent donc souvent des cadres entiers ou des chaînes de surcharge profondes (`I5666:180910;1:10515;1:10336`) sans borne, injectant d'immenses arbres JSON dans l'historique `tools/call` rejoué à chaque tour de codage.

### 4. Faut-il utiliser `Terse` ou `hardfence` pour les réponses Figma de couche 2 ?
Si vous devez conserver **chaque nœud enfant imbriqué sans perte** dans une grande arborescence de composants, **Terse** est le meilleur choix en couche 2 (`40 %–80 %+` de compression structurelle sans perte). Si vous voulez un **plafond de sécurité absolu de `16KB` (`16 384 B`)** plus le suivi hors ligne `token-autopsy` sur une pile `stdio` multi-serveurs, utilisez **`hardfence`** (ou empilez les deux).

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et Création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de jetons Unity MCP](../tools/unity.md)
- [Benchmark de jetons After Effects MCP](../tools/after-effects.md)
- [Benchmark de jetons Blender MCP](../tools/blender.md)
- [Index des benchmarks en français](../index.md)
