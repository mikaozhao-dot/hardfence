[English](../../en/tools/comfy-mcp.md) | [简体中文](../../zh-CN/tools/comfy-mcp.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons ComfyUI MCP (`comfy-mcp`) : 39 outils, ≈ 19 341 jetons par tour et le plantage amont à 109 KB

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Encapsuler `comfy-cli` derrière un serveur MCP transforme les pipelines nodaux ComfyUI en une usine d'images et de vidéos pilotable par agent : recherche de modèles, inspection du câblage de nœuds `object_info`, modification de slots de workflow, validation de graphes et suivi de tâches `prompt_id` depuis Claude Code ou Cursor. Pourtant, activer **`comfy-mcp` ajoute 39 outils ≈ 19 341 jetons d'entrée par tour** (`496` jetons par outil en moyenne) par-dessus votre pile MCP existante.

Lorsque `comfy-mcp` est monté aux côtés de la référence sur poste de travail à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **`193` outils / `99 331` jetons par tour**), la pile à 6 serveurs atteint **`232` outils et franchit `118 000` jetons (`118 672` jetons par tour)** avant même que l'agent ne génère une seule image. Plus révélateur encore, le propre schéma de `comfy-mcp` reconnaît pourquoi les plafonds de Couche 2 comptent : son outil `discover` faisait auparavant planter les clients parce que sa valeur par défaut renvoyait `~63 KB` (`~109 KB` formatés), dépassant d'un coup `MAX_MCP_OUTPUT_TOKENS`.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Provenance des mesures et note de double télémétrie

- **Source des données :** **Mesure locale sur poste** (`local_measured`)
- **Référence de preuve :** Sonde `stdio` locale (`mcp_probe.probe_server`) via `comfy_mcp.server:main` (`comfy_mcp` v0.10.0), évaluée de manière déterministe avec l'estimateur de jetons de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Étiquettes de diagnostic :** `Verbose prose`, `Deep schemas`, `Metadata noise`

| Métrique | Valeur mesurée | Notes |
| :--- | :---: | :--- |
| **Outils exposés (`tool_count`)** | **39** | Encapsule les modèles `comfy-cli`, `object_info`, slots de workflow, tâches et sorties |
| **Jetons initiaux (référence verrouillée du benchmark)** | **≈ 19 341 jetons par tour** | Référence R2 sur poste de travail (`496` jetons par outil en moyenne ; porte la pile 6 serveurs à `>118 000`) |
| **Schéma minifié statiquement (`minified_tokens` sur `19 341` / `17 510`)** | **3 909 jetons par tour** | Issu du snapshot en direct `comfy_mcp` v0.10.0 (`-77,7 %` contre `17 510` bruts en direct, via `minify_tool_schema()`) |
| **Replié via `hardfence mcp-diet` (`folded_tokens`)** | **387 jetons par tour** | Micronoyau fixe `mcp_discover` + `mcp_invoke` (**`-98,0 %`** par rapport à `19 341`) |

*Note méthodologique et de télémétrie :* Dans la suite de référence verrouillée sur poste de travail, `comfy-mcp` représente **`39` outils ≈ `19 341` jetons par tour** (`496` en moyenne, `-98,0 %` une fois replié à `387`, portant la pile de 5 serveurs à `99 331` jetons à `118 672` / `>118 000` jetons par tour). Une nouvelle sonde `stdio` du wheel `comfy_mcp` v0.10.0 installé localement donne **`17 510` jetons bruts (`3 909` jetons minifiés)** sur ces exactement `39` mêmes outils — et les cinq comptages `top_heavy_tools` ci-dessous proviennent directement de ce snapshot de schéma v0.10.0 en direct.

---

## Analyse d'architecture approfondie : encapsulation de `comfy-cli`, galeries de modèles et surcharges de slots

`comfy-mcp` expose 39 outils encapsulant `comfy-cli` pour la découverte de workflows (`search_templates`, `get_template`, `fetch_template`, `discover`), l'inspection de nœuds en direct (`nodes`, `node_dependencies`, `workflow_deps`), la paramétrisation JSON frontend (`list_workflow_slots`, `set_workflow_slot`, `vary_workflow`, `validate_workflow`), l'exécution et le cycle de vie (`run_workflow`, `run_template`, `job`, `free_memory`, `get_logs`) et la gestion d'actifs/modèles (`search_models`, `download_model`, `fetch_outputs`).

Contrairement à `libtv` (dont le gonflement provient surtout des `$defs` structurels), `comfy-mcp` alourdit la Couche 1 via des docstrings détaillées `Args:` / `Gotchas:` / `Freshness:` associées à des paramètres de requête multimodes et à deux formats de surcharge (`"ADDR=VALUE"` en chaîne contre des objets structurés `$defs`).

### Top 5 des outils les plus lourds dans `comfy-mcp` (sonde directe `comfy_mcp` v0.10.0)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Rôle et facteurs de gonflement du schéma |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | **Docstring de 2 401 chars** encapsulant `comfy templates ls` (~558 entrées de galerie) avec recherche en deux passes phrase/tous-mots, filtrage `exclude_api` (séparant les modèles cloud payants tagués `API` des modèles locaux gratuits) et avertissements de fraîcheur de cache à 24 heures. |
| 2 | `nodes` | **770** | **259** | Inspecteur multimodal du catalogue `object_info` (`search`, `get`, `list`, `upstream`, `downstream`, `path`, `types`, `categories`) avec **13 paramètres** (`action`, `query`, `name`, `produces`, `accepts`, `category`, `pack`, `label`, `limit`, `from_type`, `to_type`, `max_depth`, `max_paths`). |
| 3 | `set_workflow_slot` | **719** | **213** | Paramètre les slots de workflow au format frontend (`comfy workflow set-slot`) en prenant en charge les chaînes `"ADDR=VALUE"` (qui exécutent une coercition `json.loads`) ou des objets structurés **`$defs/SlotOverride`** (`address`, `value`) pour préserver des chaînes littérales comme `"true"` ou `"123"`. |
| 4 | `vary_workflow` | **719** | **237** | Combine les listes de valeurs de slots sur un workflow frontend (`comfy workflow vary`) pour générer des JSON de variantes en lot via **`$defs/SlotVariants`** (`address`, `values`) ou `"ADDR=[...]"`. |
| 5 | `run_workflow` | **694** | **112** | **Docstring de 2 013 chars** encapsulant `comfy run --workflow` : gère l'attente synchrone `wait` contre le polling asynchrone par `prompt_id` (`job`), un délai maximal client de `110s`, les validations de dépense `confirm_spend` et le diagnostic OOM via `get_logs`. |

---

## Décomposition des coûts sur deux couches et modes de défaillance réels sous ComfyUI

### Couche 1 : Taxe initiale des docstrings et expiration du cache lors des rendus lourds

À **≈ `19 341` jetons par tour** (`17 510` en sonde directe v0.10.0), `comfy-mcp` consomme près de 10 % d'une fenêtre de contexte de 200k avant même la sélection d'un workflow. Pire encore, `run_workflow` mentionne explicitement un plafond d'attente de `110s` et un suivi asynchrone via `job` pour les rendus Wan/Flux/diffusion vidéo qui dépassent couramment **5 minutes**. Lorsqu'une génération ComfyUI dure 6 à 10 minutes ou provoque un OOM VRAM nécessitant `restart_comfyui` + `free_memory`, le Prompt Cache amont de 5 minutes expire — obligeant votre tour suivant `job(action="status")` ou `get_logs` à repayer le tarif plein d'écriture en cache sur `19 341` jetons (ou `>118 000` jetons dans la pile créative à 6 serveurs).

### Couche 2 : Preuve amont explicite de la catastrophe de dépassement de sortie

`comfy-mcp` fournit l'une des preuves documentées les plus nettes de tout l'écosystème MCP de l'importance des plafonds de sortie en Couche 2. La docstring de son outil `discover` (`comfy_mcp` v0.10.0) indique explicitement :

> *« Auparavant, le comportement par défaut renvoyait les 35 corps de schémas — ~63 KB depuis le CLI et ~109 KB après mise en forme indentée, ce qui dépassait un plafond standard et rendait l'outil inutilisable avec ses propres réglages par défaut. Mesuré sur `comfy-cli 1.15.0`. »*

Comme les clients MCP appliquent `MAX_MCP_OUTPUT_TOKENS` (généralement `25 000` jetons) en tronquant au milieu du JSON, les réponses surdimensionnées arrivent cassées. Trois autres dangers de Couche 2 frappent quotidiennement les sessions ComfyUI :

1. **Dumps non paginés de catalogues et graphes de nœuds :** Appeler `search_templates` sur ~558 entrées de galerie ou `nodes(action="list")` sur un poste rempli de packs de nœuds personnalisés (`object_info`) inonde l'historique avec des kilo-octets de définitions de nœuds.
2. **Aperçus d'images base64 en ligne :** Appeler `fetch_outputs(inline_images=True)` injecte directement des images encodées en base64 (bornées uniquement par `_INLINE_IMAGE_MAX_BYTES`) dans l'historique au lieu d'utiliser `url_only=True` ou des chemins disque via `out_dir`.
3. **Angles morts de validation provoquant des boucles de reprise :** `validate_workflow` avertit explicitement de quatre angles morts : `(1)` entrées obligatoires manquantes non signalées, `(2)` sous-entrées `COMFY_DYNAMICCOMBO_V3`, `(3)` anciens JSON exportés depuis l'UI validés sans vérification de nœuds (`valid: true` sauf si vous surveillez les alertes `non_node_key`), et `(4)` aucune estimation d'allocation VRAM/OOM. De plus, la syntaxe abrégée `"6.text=true"` de `set_workflow_slot` convertit silencieusement les chaînes via `json.loads` sauf si `$defs/SlotOverride` est utilisé — déclenchant des reprises répétées avec des workflows JSON massifs.

`hardfence mcp-diet` replie les 39 outils de `19 341` jetons par tour à **`387` jetons par tour (`-98,0 %`)**, charge les schémas `set_workflow_slot` ou `validate_workflow` intacts uniquement à la demande (préservant ainsi les avertissements `Gotchas:`, contrairement à une troncature statique aveugle !), et impose un garde-fou déterministe à `16KB` (`16 384 B`) avec conseils de pagination si une requête non paginée tente de vider `object_info`.

---

## Comparaison de 6 solutions de réduction des jetons MCP

| Solution | Cible principale | Transports et exécution | Impact mesuré / rapporté | Atouts principaux | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`tools/list`) | API gérée / `mcp_toolset` (0 proxy local) | **~85 %** de réduction initiale ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zéro proxy local ; préserve les frontières de cache côté serveur | Verrouillé sur l'API Anthropic et Claude Code (non supporté dans Cursor, Codex CLI, Antigravity) ; aucune troncature/compression Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Couche 1 + Couche 2 optionnelle (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** de réduction initiale ; `--shrinkfit` plafonne `>20 000` chars | Supporte HTTP/SSE/OAuth distants (utile pour les pods GPU ComfyUI distants) ; `--shrinkfit` récupérable | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation ni d'effondrement de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité | `stdio`, `streamable-http`, `sse` (démon Go + Web UI) | Forte réduction initiale via BM25 ; contourne le plafond 40 outils de Cursor | Quarantaine TPA et scans SARIF (utile si la doc de nœuds tiers injecte des prompts) | Démon + Web UI + approbation de quarantaine alourdissent un poste solo ; aucune compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 (Isolation par espace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BDD) | Dépend de la granularité de découpage manuel | Web GUI propre séparant les espaces AIGC/ComfyUI des espaces Codage | Pile lourde Docker/Node.js + BDD ; ne replie pas les 39 outils dans un espace ComfyUI actif ; délais de maintenance signalés |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Couche 2** (`tools/call`) | `stdio` uniquement (Python `terse-mcp`) | **59,1 %** sur charges GitHub API ; **40 %–80 %+** JSON verbeux ; **22,6 %** coût résultats MCP | Sérialisation sans perte `__terse_dict__` + `__terse_table__` réduisant les tableaux répétitifs `search_templates` / `nodes` | Ne replie **pas** les schémas `tools/list` initiaux (`19 341` jetons par tour restent intacts sans réducteur Couche 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(auteur)* | Couche 1 + plafond `16KB` + Audit | `stdio` uniquement (Python `>=3.11` stdlib pure, 0 dépendance) | **98,0 %** sur `comfy-mcp` (`39` outils, `19 341 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | 0 dépendance externe et 0 import réseau vérifié AST ; repli BM25 `<0.2ms` + plafond `16KB` + `token-autopsy` | **Uniquement `stdio`** (pas de Web GUI, Streamable HTTP ni OAuth) ; exige Python `>=3.11` ; troncature stricte `16KB` plutôt que Terse sans perte |

---

## Auto-audit en 60 secondes et guide de décision par scénario

### Mesurer votre empreinte ComfyUI MCP hors ligne

```bash
# 1. Mesurer le surcoût à froid tools/list sur comfy-mcp et tous les serveurs locaux
uvx hardfence mcp-audit

# 2. Vérifier dans l'historique si les expirations de cache 5 min pendant les rendus ou les dumps JSON dominent
uvx hardfence autopsy --days 7

# 3. Replier les serveurs MCP stdio locaux dans .mcp.json à 387 jetons par tour
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guide de décision

- **ComfyUI exécuté sur un GPU cloud distant via Streamable HTTP / SSE / OAuth :** Utilisez **Atlassian Labs `mcp-compressor`** (`--shrinkfit` activé) ou **`mcpproxy-go`**.
- **Workflow pur Claude Code / Anthropic API :** Activez `defer_loading: true` sur `comfy-mcp`.
- **Navigation JSON intensive sur `nodes` / `search_templates` sans perte de champs :** Empilez **`Terse`** sous un proxy de repli Couche 1, et passez toujours `url_only=True` ou `out_dir` à `fetch_outputs` au lieu d'`inline_images=True`.
- **Poste de travail local (`comfy-mcp` + DaVinci Resolve + LibTV) sur Cursor / Claude Code / Codex :** Utilisez **`hardfence` (`mcp-diet` + `token-autopsy`)** pour fixer l'ensemble de la pile multi-serveurs à `387` jetons par tour.

---

## Foire aux questions (FAQ)

### 1. Pourquoi les benchmarks affichent-ils `comfy-mcp` à 39 outils ≈ 19 341 jetons par tour alors qu'une sonde v0.10.0 mesure 17 510 jetons ?
Le chiffre de `19 341` jetons par tour est la référence verrouillée R2 du benchmark sur poste (`496` en moyenne, `-98,0 %` une fois replié à `387`, portant la pile de 6 serveurs au-delà de `118 000` jetons par tour). Sonder directement le wheel local `comfy_mcp` v0.10.0 donne `17 510` jetons bruts (`3 909` minifiés via `minify_tool_schema()`) sur ces mêmes `39` outils en raison de légères mises à jour de schémas et docstrings entre versions.

### 2. Pourquoi ne pas appliquer une simple minification statique aveugle sur `comfy-mcp` ?
Des outils comme `validate_workflow` (docstring de `1 259` chars) et `set_workflow_slot` documentent des cas limites critiques en prose — tels que les 4 angles morts de validation, le timeout d'exécution de `110s` et la coercition chaîne-vers-booléen via `json.loads` sans `$defs/SlotOverride`. `mcp-diet` maintient les jetons initiaux à `387` tout en livrant la prose `Gotchas:` complète uniquement lorsque l'agent découvre ces outils.

### 3. Pourquoi l'outil `discover` de `comfy-mcp` a-t-il lui-même dépassé les plafonds de sortie par le passé ?
Comme documenté dans `comfy_mcp` v0.10.0, renvoyer par défaut les 35 corps de schémas CLI produisait `~63 KB` bruts (`~109 KB` formatés), dépassant les limites clients comme `MAX_MCP_OUTPUT_TOKENS` (`25 000`) et provoquant une troncature au milieu du JSON. Le garde-fou `16KB` de `hardfence` protège contre des dumps non paginés similaires dans `nodes` ou `search_templates`.

### 4. Comment réduire encore davantage la consommation lors des boucles `run_workflow` + `fetch_outputs` ?
Passez toujours `exclude_api=True` lors de la recherche de modèles locaux gratuits, utilisez des objets `$defs/SlotOverride` plutôt que des affectations par chaîne brute, appelez `fetch_outputs` avec `out_dir` ou `url_only=True` (en évitant le gonflement base64 d'`inline_images=True`), et repliez les schémas initiaux de `19 341` à `387` jetons afin que les rendus de diffusion dépassant 5 minutes ne déclenchent jamais de pénalité de cache manqué.

---

## Benchmarks associés et navigation

- **Tableau maître phare :** [Benchmark de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks AIGC et 3D pairs :** [LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Index de la langue :** [Index des benchmarks](../index.md)
