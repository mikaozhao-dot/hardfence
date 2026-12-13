[English](../../en/tools/libtv.md) | [简体中文](../../zh-CN/tools/libtv.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons LibTV MCP : 70 outils canevas, 38 413 jetons par tour et pourquoi les schémas `$defs`/`oneOf` résistent à la minification statique

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Connecter un agent IA à LibTV transforme la production vidéo multi-plans — écriture de scénario, synthèse vocale, câblage de nœuds de storyboard, génération vidéo et export de timeline — en un canevas programmatique unifié. Sur un vrai poste créatif, toutefois, **`libtv` expose 70 outils distincts totalisant 38 413 jetons d'entrée à chaque tour 1** (`549` jetons par outil en moyenne).

Ce qui distingue architecturalement `libtv` de `davinci-resolve` (`39 780` jetons bruts), c'est **à quel point la minification statique de schémas échoue dessus**. Alors que `davinci-resolve` (`39 780` jetons bruts) recule de `91,4 %` lorsqu'on retire les docstrings, **`libtv` (`38 413` jetons bruts) reste obstinément lourd à 23 787 jetons minifiés via `minify_tool_schema()` — soit seulement `-38,1 %` de réduction, et encore `61×` plus volumineux que le micronoyau replié à `387` jetons de `hardfence`**. Son gonflement est structurel : blocs `$defs` générés par Pydantic, discriminateurs d'opérations `oneOf`, regex de révision `sha256` et contrats de formulaires multi-options intégrés directement dans le JSON Schema.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Provenance des mesures et métriques principales

- **Source des données :** **Mesure locale sur poste** (`local_measured`)
- **Référence de preuve :** Cache MCP du poste de travail Antigravity (`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`, 70 définitions d'outils en cache), évalué de manière déterministe avec l'estimateur de jetons de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Étiquettes de diagnostic :** `Verbose prose`, `Deep schemas`, `Redundant enums`

| Métrique | Valeur mesurée | Notes |
| :--- | :---: | :--- |
| **Outils exposés (`tool_count`)** | **70** | Surface complète : storyboard, graphe nodal, voix, agent et export |
| **Jetons initiaux bruts (`raw_tokens`)** | **38 413 jetons par tour** | 2e serveur le plus lourd de la pile quotidienne à 5 serveurs sur poste |
| **Moyenne de jetons par outil (`avg_tokens_per_tool`)** | **549 jetons par outil** | Tirée par les `$defs` imbriqués et contrats de mutation de graphe |
| **Schéma minifié statiquement (`minified_tokens` sur `38 413` bruts)** | **23 787 jetons par tour** | Seulement **`-38,1 %`** économisés via `minify_tool_schema()` — le JSON Schema structurel résiste |
| **Replié via `hardfence mcp-diet` (`folded_tokens`)** | **387 jetons par tour** | Micronoyau fixe `mcp_discover` + `mcp_invoke` (**`-99,0 %`** depuis `38 413`) |

Sur la référence résidente à 5 serveurs sur poste mesurée hors ligne (`193` outils au total = **`99 331` jetons par tour** → **`387` jetons par tour**, `-99,6 %` repliés), `libtv` (`70` / `38 413`) et `davinci-resolve` (`37` / `39 780`) représentent près des quatre cinquièmes du budget à froid aux côtés de `chrome-devtools` (`33` / `9 165`), `editroom` (`44` / `8 502`) et `gbrain` (`9` / `3 471`). Ajouter `comfy-mcp` local (`39` outils ≈ `19 341` jetons par tour) fait passer la pile à 6 serveurs au-delà de `118 000` jetons par tour (`232` outils).

---

## Analyse d'architecture approfondie : graphe du canevas, `$defs` et orchestration asynchrone durable

À la différence des serveurs multiplexeurs d'actions qui cachent la logique dans la prose, `libtv` expose **70 outils JSON Schema fortement typés de style Pydantic** répartis en cinq couches fonctionnelles :

1. **Projet, script et continuité (`create_project`, `create_script_v2`, `write_screenplay`, `check_continuity`, `read_project_context`)**
2. **Graphe nodal du canevas et câblage des arêtes (`create_node`, `update_node`, `delete_node`, `read_node`, `manage_group`, `apply_asset_to_canvas`)**
3. **Découverte de modèles, voix et génération (`search_models`, `get_model`, `generate_video`, `generation_submit`, `design_voice`, `synthesize_speech`)**
4. **Supervision d'agent headless et cartes interactives (`run_agent`, `get_agent_status`, `steer_agent_run`, `ask_followup_questions`, `answer_agent_questions`)**
5. **Assemblage de timeline et livraison durable (`apply_timeline_edit`, `export_readiness`, `export_video`, `prepare_project_delivery`)**

Parce que `libtv` valide strictement les mutations de graphe et tâches média dans le schéma — via `$defs`, variantes `oneOf`, bornes `minLength`/`maxLength` et regex comme `sha256-[a-f0-9]{64}` pour `expectedRevision` et `idempotencyKey` — supprimer les descriptions touche à peine à son poids central.

### Top 5 des outils les plus lourds dans `libtv`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Rôle et facteurs structurels de gonflement |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2 049** | **1 466** | Affiche des cartes de formulaires interactives structurées (jusqu'à 3 questions, aperçus visuels, extraits vocaux, actions secondaires ignorer/rafraîchir, `skill_template_selection` avec 12 candidats). Définit **6 `$defs` imbriqués** (`FollowupAction`, `FollowupContext`, `FollowupFieldInput`, `FollowupOption`, `SecondaryAction`, `SkillTemplateIdentity`) avec bornes de longueur strictes, restant à `1 466` jetons après `minify_tool_schema()`. |
| 2 | `export_video` | **1 994** | **1 306** | Soumet des tâches idempotentes durables de composition/export (`clips`, `audio_tracks`, `subtitles`, `reuse_clip_node_key`, `resume_task_id`) utilisant **5 `$defs` imbriqués** (`ExportAudioTrack`, `ExportClip`, `ExportTransition`, `SubtitleCue`, `SubtitleTrack`), normalisation milliseconde, transitions minimum `>=0.2s` et contrôles ASS `0.01s`. |
| 3 | `update_node` | **1 740** | **693** | Modifie atomiquement paramètres, nom affiché, contenu et **arêtes directionnelles du graphe canevas** (`leftAdd`, `leftEnsure`, `leftRemove`, `rightAdd`, `rightEnsure`, `rightRemove`) protégés par `expectedRevision`, `idempotencyKey` et exécution durable `run=true`. |
| 4 | `create_node` | **1 609** | **618** | Crée un nœud de canevas, arêtes de référence directionnelles `left`/`right` et coordonnées de groupe parent (`x`/`y`, `nodeType`, `model`, `params`, `idempotencyKey`, `run`), exigeant des appels préalables à `search_models` + `get_model` pour satisfaire `inputContract`. |
| 5 | `generate_video` | **1 385** | **689** | Valide (`run=false`) ou lance (`run=true`) la génération vidéo durable avec `startFrameNode`, `endFrameNode`, `referenceAudioNodes`, `referenceImageNodes`, `referenceVideoNodes` et interpolation de prompt `{{Node <nodeId>}}`. |

*(Juste derrière le Top 5 sur les `38 413` jetons bruts de `libtv`, `prepare_project_delivery` atteint `1 343` bruts / `950` minifiés via `minify_tool_schema()` ; `run_agent` `1 318` / `881` ; `export_readiness` `1 187` / `866` ; et `apply_timeline_edit` `1 166` / `1 046` — embarquant 10 schémas `oneOf` distincts d'édition de plans si bien que la minification ne gagne que 120 jetons !)*

---

## Décomposition des coûts sur deux couches : pourquoi `libtv` consomme avant et pendant la génération

### Couche 1 : Pourquoi les `$defs` structurels exigent le repli, et non la minification

Même après exécution de `minify_tool_schema()` sur ses `38 413` jetons bruts, les `70` outils de `libtv` occupent encore **23 787 jetons par tour** (`~12 %` d'une fenêtre de contexte de 200k) à chaque tour. Cela s'explique par le fait que `ask_followup_questions` (`1 466` minifiés), `export_video` (`1 306` minifiés), `apply_timeline_edit` (`1 046` minifiés) et `prepare_project_delivery` (`950` minifiés) conservent leurs arbres profonds de validation `$defs` et `oneOf`. Seul le repli paresseux BM25 (`hardfence mcp-diet`, top-k=4 schémas par intention) réduit le tour 1 de `38 413` à **`387` jetons par tour (`-99,0 %`)** tout en renvoyant à la demande la structure `$defs` complète via `mcp_discover` afin que la validation de `expectedRevision` et `ExportClip` ne casse jamais.

Et tout comme les NLE bureautiques, **les TTL de 5 minutes du Prompt Caching s'effondrent pendant les attentes AIGC** : attendre 5 à 8 minutes un lot multi-plans `generate_video` ou l'exécution de `run_agent` fait expirer le cache de préfixe, forçant la vérification de statut suivante à réécrire `38 413` jetons de schémas (ou `99 331` jetons sur la pile à 5 serveurs).

### Couche 2 : Interrogation du verrou à écriture unique et boule de neige des projections de graphe

L'architecture d'exécution de `libtv` amplifie la croissance de l'historique Couche 2 `tools/call` sur trois boucles :

1. **Verrou à écriture unique et polling de tâches durables :** `run_agent` s'exécute en mode headless et détient un verrou à écriture unique sur le canevas, obligeant les appelants à interroger `get_agent_status`, `task_status` ou `get_web_operation_status` (en réconciliant les reçus d'écriture `cop_` avec les ID de tâches durables). Chaque charge de polling s'ajoute à l'historique.
2. **Dumps complets de projection du canevas :** Appeler `read_project` ou `get_project_snapshot` renvoie les graphes de nœuds, listes d'arêtes directionnelles, agencements de groupes, hachages de révision et URL de médias persistés. Relire les snapshots après modification du graphe rejoue des kilo-octets de JSON répétitif sur tous les tours restants.
3. **Recherches de contrats et paquets de livraison :** Les appels obligatoires `search_models` + `get_model` (découverte d'`inputContract`) avant `create_node`, `ask_followup_questions` (jusqu'à 12 modèles candidats) et `prepare_project_delivery` (jusqu'à 100 éléments et un budget texte UTF-8 de `1 MiB`) accumulent de volumineuses réponses structurées en milieu de session.

---

## Comparaison de 6 solutions de réduction des jetons MCP

| Solution | Cible principale | Transports et exécution | Impact mesuré / rapporté | Atouts principaux | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`tools/list`) | API gérée / `mcp_toolset` (0 proxy local) | **~85 %** de réduction initiale ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zéro proxy local ; préserve les frontières de cache côté serveur | Verrouillé sur l'API Anthropic et Claude Code (non supporté dans Cursor, Codex CLI, Antigravity) ; ne réduit pas les dumps de canevas/polling Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Couche 1 + Couche 2 optionnelle (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** de réduction initiale ; `--shrinkfit` plafonne `>20 000` chars | Idéal si votre point d'accès MCP distant utilise Streamable HTTP/SSE + OAuth ; `--shrinkfit` récupérable | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation ni d'effondrement de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité | `stdio`, `streamable-http`, `sse` (démon Go + Web UI) | Forte réduction initiale via BM25 ; contourne plafonds 40 Cursor et 128 OpenAI | Contourne la limite de 40 outils de Cursor (`libtv` a **70** outils à lui seul !) ; quarantaine TPA + scans SARIF | Démon + Web UI + approbation de quarantaine alourdissent les créateurs solo ; aucune compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 (Isolation par espace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BDD) | Dépend de la granularité de découpage manuel | Web GUI propre séparant les espaces Storyboard/AIGC des espaces Codage | Pile lourde Docker/Node.js + BDD ; dans un espace actif, les **70** outils `libtv` (`38 413` jetons) chargent toujours en entier ; délais de maintenance signalés |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Couche 2** (`tools/call`) | `stdio` uniquement (Python `terse-mcp`) | **59,1 %** sur charges GitHub API ; **40 %–80 %+** JSON verbeux ; **22,6 %** coût résultats MCP | Sérialisation sans perte `__terse_dict__` + `__terse_table__` réduisant les tableaux répétitifs `get_project_snapshot` / `search_models` | Ne replie **pas** les schémas `tools/list` initiaux (`38 413` jetons par tour restent intacts sans réducteur Couche 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(auteur)* | Couche 1 + plafond `16KB` + Audit | `stdio` uniquement (Python `>=3.11` stdlib pure, 0 dépendance) | **99,0 %** sur LibTV (`70` outils, `38 413 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | 0 dépendance externe et 0 import réseau vérifié AST ; repli BM25 `<0.2ms` + forensique cache `token-autopsy` | **Uniquement `stdio`** (pour relier LibTV via HTTP/SSE distant sans pont `stdio`, utilisez `mcp-compressor` ou `mcpproxy-go`) ; Python `>=3.11` ; troncature stricte `16KB` plutôt que Terse |

*Note sur le plafond de 40 outils de Cursor :* Parce que `libtv` expose **70 outils** à lui seul, le monter directement avec un autre serveur dépasse aisément les limites côté client (comme le seuil de 40 outils de Cursor). Envelopper `libtv` derrière un proxy de repli (`mcp-diet`, `mcp-compressor` ou `mcpproxy-go`) ramène les outils exposés à 2–5 méta-outils.

---

## Auto-audit en 60 secondes et guide de décision par scénario

### Mesurer votre empreinte LibTV et multi-serveurs hors ligne

```bash
# 1. Inspecter le surcoût tools/list par serveur et les schémas les plus lourds
uvx hardfence mcp-audit

# 2. Vérifier si les expirations de cache de 5 min pendant la génération vidéo ou les dumps pèsent le plus
uvx hardfence autopsy --days 7

# 3. Replier les serveurs stdio locaux dans .mcp.json à 387 jetons par tour
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guide de décision

- **LibTV connecté via Streamable HTTP / SSE / OAuth distant :** Choisissez **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`** (`hardfence` ne relaie aujourd'hui que les transports `stdio`).
- **Workflow pur Claude Code / Anthropic API :** Activez `defer_loading: true` sur `libtv` pour éviter les processus proxy locaux.
- **Tableaux JSON `get_project_snapshot` / `search_models` fréquents sur de longues sessions storyboard :** Empilez **`Terse`** sous votre proxy de repli Couche 1 afin que les listes du graphe nodal soient compressées sans perte.
- **Pile créative `stdio` locale (LibTV + DaVinci Resolve + EditRoom) sur Cursor / Claude Code / Codex :** Utilisez **`hardfence`** pour replier les 193 outils résidents de `99 331` à `387` jetons par tour (`-99,6 %`) sans aucune dépendance externe.

---

## Foire aux questions (FAQ)

### 1. Pourquoi la minification statique ne réduit-elle `libtv` que de 38 413 à 23 787 jetons (-38,1 %) ?
Parce que `libtv` encode ses règles métier structurellement dans des `$defs` JSON Schema (`FollowupFieldInput`, `ExportClip`, `SubtitleCue`), des discriminateurs `oneOf` (`apply_timeline_edit`), des listes d'énumérations et des regex de révision `sha256` plutôt qu'en prose seule. La minification (`minify_tool_schema()`) préserve les champs structurels, réduisant `38 413` jetons bruts à `23 787` jetons minifiés — nécessitant le repli paresseux BM25 (`387` jetons par tour) pour atteindre `-99,0 %`.

### 2. Replier `libtv` dans `mcp_discover` + `mcp_invoke` casse-t-il la validation `$defs` comme `expectedRevision` ou `ExportClip` ?
Non. Lorsque l'agent interroge `mcp_discover` pour « export video » ou « update canvas node », `mcp-diet` renvoie le schéma complet (y compris les `$defs` imbriqués et les regex `idempotencyKey`) uniquement pour les outils correspondants les mieux classés au lieu de précharger les 70 outils à chaque tour.

### 3. Pourquoi les sessions LibTV multi-plans consomment-elles des jetons même quand le modèle n'appelle que `get_agent_status` ?
Deux mécanismes se cumulent : chaque attente de rendu `run_agent` ou `generate_video` dépassant 5 minutes fait expirer le Prompt Cache amont, refacturant `38 413` jetons de schémas (ou `99 331` dans une pile de 5 serveurs) ; pendant ce temps, les charges JSON répétées de `read_project` / `get_project_snapshot` et des sondes de statut sont rejouées à chaque tour suivant.

### 4. Que se passe-t-il si `read_project` ou `prepare_project_delivery` dépasse la limite `16KB` de `hardfence` ?
`hardfence mcp-diet` tronque la sortie d'outil de façon déterministe à `16KB` (`16 384 B`) avec des conseils de pagination et de ciblage (par exemple inspecter un seul nœud via `read_node` au lieu de vider tout le canevas). Si vous avez explicitement besoin d'une compression JSON sans perte de tout le canevas au-delà de `16KB`, combinez un réducteur Couche 1 avec **Terse** ou Atlassian `mcp-compressor --shrinkfit`.

---

## Benchmarks associés et navigation

- **Tableau maître phare :** [Benchmark de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks créatifs et AIGC pairs :** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Index de la langue :** [Index des benchmarks](../index.md)
