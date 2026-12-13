[English](../../en/tools/blender.md) | [简体中文](../../zh-CN/tools/blender.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Blender MCP (`blender-mcp`) : 26 outils officiels, gonflement des docs RST et repli à 93,0 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Lorsque les ingénieurs créatifs entendent « Blender MCP », beaucoup pensent aux plugins communautaires tiers pour les textures Polyhaven ou les modèles Sketchfab. L'exploration de **l'extension officielle `blender-mcp` de Blender Lab** (`ant.dir.gh.blender.blender-mcp`) révèle une architecture d'ingénierie totalement différente à **26 outils** consommant **5 551 jetons bruts par tour** (**214 jetons par outil**).

De façon surprenante, le plus gros poste de consommation initial de Blender ne vient pas du tout des paramètres de géométrie 3D : **31,8 % (`1 767` jetons)** proviennent uniquement de **trois outils embarqués de documentation RST** (`get_python_api_docs`, `search_manual_docs`, `search_api_docs`), aggravés par le bruit de métadonnées Pydantic `title`/`outputSchema`/`annotations` et les paires d'outils interactif contre CLI. Replier ces 26 outils via `hardfence mcp-diet` réduit la charge du tour 1 à **387 jetons par tour (-93,0 %)**.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Provenance des mesures et métriques principales

| Métrique | Valeur | Notes |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** (`local_measured`) | Sonde `stdio` `tools/list` en direct via `mcp_probe.probe_server` |
| **Référence de preuve** | Extension Claude Desktop `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), ext `v1.0.1` / pkg `v1.0.0`, `GPL-3.0-or-later`) | Formule : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Outils exposés** | **26** | `bpy` interactif + CLI `--background`, docs RST, diagnostics `.blend`, scène/viewport |
| **Coût brut du schéma (Couche 1)** | **5 551 jetons par tour** | `1 767` jetons (`31,8 %`) issus des 3 seuls outils de documentation RST |
| **Moyenne de jetons par outil** | **214 jetons par outil** | Tirée vers le haut par `get_python_api_docs` (806) et les métadonnées FastMCP |
| **Coût du schéma minifié** | **1 982 jetons par tour** (`-64,3 %`) | Supprime `title`, `outputSchema`, `annotations` et la longue prose RST |
| **Coût replié (`hardfence mcp-diet`)** | **387 jetons par tour** (`-93,0 %`) | Micronoyau fixe `mcp_discover` + `mcp_invoke` |
| **Étiquettes de diagnostic** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `56` champs `title` ; `24/26` `outputSchema` ; `26/26` `annotations` ; énumération `area_ui_type` à 22 entrées |

> **Note sur le périmètre de l'écosystème :** Ce benchmark mesure l'extension officielle **Blender Lab `blender-mcp`** (`https://projects.blender.org/lab/blender_mcp`), dont les 26 outils vérifiés ne contiennent **aucune** intégration Polyhaven, Sketchfab, Hyper3D Rodin ou Hunyuan3D. Le fork communautaire distinct `ahujasid/blender-mcp` expose des outils de places de marché d'actifs sur une autre surface de schémas et n'est pas confondu avec cette mesure officielle à 26 outils.

---

## Décomposition d'architecture : 26 outils, paires CLI doubles et gonflement des métadonnées

`blender-mcp` de Blender Lab organise 26 outils en six groupes :

1. **Exécution Python (2) :** `execute_blender_code` (module Blender interactif `bpy` avec dictionnaire `result`) et `execute_blender_code_for_cli` (`blender --background <blend_file>`).
2. **Docs RST embarquées (3) :** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Diagnostics de fichiers `.blend` — Paires doubles interactif + `*_for_cli` (10) :** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 miroirs `*_for_cli`.
4. **Inspection du graphe de scène (2) :** `get_objects_summary`, `get_object_detail_summary`.
5. **Captures de viewport, mise en page et rendus (5) :** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **Navigation dans l'espace de travail (4) :** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### Top 5 des outils les plus lourds dans Blender Lab `blender-mcp`

| Rang | Nom de l'outil | Bruts | Minifiés | Baisse | Pourquoi il gonfle |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90,1 % | Docstring de `2 459` chars couvrant la découverte `*` / `X.*` et 6 variantes de réponse `kind` (`exact` plafond 32 KB, `namespace`, `definition`, `partial`, `suggestions`, `missing`) + `outputSchema` et `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76,5 % | Docstring de `1 065` chars couvrant la tokenisation par espaces, l'élimination des mots vides, `context` et l'élargissement `index` sur les RST du manuel + `outputSchema` et `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76,3 % | Docstring de `1 074` chars reproduisant `search_manual_docs` sur les RST de l'API Python + `outputSchema` et `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33,9 % | **Énumération `area_ui_type` à 22 entrées** (`VIEW_3D` jusqu'à `PREFERENCES`) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71,0 % | Docstring de `345` chars pour `bpy`, dictionnaire `result` et refus en arrière-plan + `outputSchema` + `annotations` (`destructiveHint: true`) |

Ensemble, trois facteurs structurels expliquent la baisse de minification `5 551 → 1 982` (`-64,3 %`) : les guides de recherche RST (`1 767` jetons = `31,8 %`), les métadonnées FastMCP (`56` clés `title`, `24/26` `outputSchema`, `26/26` `annotations`) et six paires doubles interactif/`*_for_cli`.

---

## Analyse des coûts sur deux couches : empilement multi-serveurs et dumps de scène/images en Couche 2

### Couche 1 : Pression contextuelle multi-serveurs et effondrements du cache de rendu
Associer Blender (`5 551`) avec [`comfy-mcp`](../tools/comfy-mcp.md) (`39` outils ≈ `19 341` jetons par tour en référence verrouillée ; `17 510` en sonde v0.10.0) dépasse déjà `24 800` jetons par tour ; aux côtés de notre référence sur poste à 5 serveurs (**193 outils = 99 331 → 387 jetons par tour, `-99,6 %`** : `davinci-resolve` 37/39 780 ; `libtv` 70/38 413 ; `chrome-devtools` 33/9 165 ; `editroom` 44/8 502 ; `gbrain` 9/3 471), les schémas initiaux dépassent `104 000` jetons. Les rendus viewport Cycles/EEVEE (`render_viewport_to_path`) et exécutions `.blend` en arrière-plan dépassent couramment le **TTL de 5 minutes du Prompt Cache**, déclenchant des rechargements complets en écriture cache.

### Couche 2 : Boule de neige `tools/call` dans `blender-mcp`
- **`get_objects_summary` et `get_object_detail_summary` :** Les grandes scènes déversent des arborescences complètes de collections, transformations, modificateurs, contraintes et références matériaux/blocs de données.
- **`get_screenshot_of_area_as_image` et `get_screenshot_of_window_as_image` :** Les deux ont par défaut `size_limit_in_bytes=0`, injectant des charges PNG base64 complètes dans l'historique. Préférez `render_thumbnail_to_path` ou `get_screenshot_of_window_as_json` entre les itérations de lookdev.
- **`get_python_api_docs` et `search_*_docs` :** Renvoient jusqu'à **32 KB** de texte RST + `examples` (`{path, content}`), ou `max_results=20` élargi via `index`.
- **`execute_blender_code` :** Des dictionnaires `result` non bornés issus de requêtes `bpy` sont rejoués à chaque tour suivant.

---

## Comparaison équitable : 6 solutions de réduction des jetons MCP

| Solution | Couche et transport | Économies vérifiées / rapportées | Atouts | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`managed-api`, `mcp_toolset`) | **~85 %** initiaux (Anthropic Engineering) | Zéro proxy local ; préserve les frontières de cache ; améliore la précision | Verrouillé sur l'API Anthropic et Claude Code (pas Cursor/Codex/Antigravity) ; transmet toute la charge pour indexation ; pas de plafond Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Couche 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** initiaux ; `--shrinkfit` optionnel (>20k chars) | Noyau Rust (`Apache-2.0`) + bindings Python/TS ; supporte HTTP/SSE/OAuth ; `--shrinkfit` récupérable | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne ni analyse d'effondrement de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité (`stdio`, `streamable-http`, `sse`) | Forte réduction BM25 top-K (contourne plafonds 40/128) | Binaire Go + Web UI ; quarantaine TPA et scans SARIF | Cycle de vie du démon et approbations alourdissent le scriptage Blender solo ; aucune compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolation Couche 1 (`stdio`, `streamable-http`, `sse`) | Dépend de la granularité du découpage | Web GUI Docker/Node.js avec Workspaces isolés et bascules par outil | Exige Docker + BDD ; aucun repli BM25 automatique par tour dans un espace actif ; délais de maintenance amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Couche 2 (`stdio`, Python) | **59,1 %** GitHub ; **40 %–80 %+** JSON ; **22,6 %** coût résultats MCP | Sérialisation sans perte (`__terse_dict__`, `__terse_table__`) ; s'empile sous les réducteurs Couche 1 | **Aucun repli `tools/list` Couche 1** ; amorçage unique ; exige un réducteur Couche 1 pour économiser au tour 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit (`stdio`, Python `>=3.11`) | **93,0 %** Blender (`5 551 → 387`) ; **99,6 %** 5 serveurs (`99 331 → 387`) | Python stdlib pure (0 dépendance, 0 réseau AST) ; repli BM25 `<0.2ms` ; plafond `16KB` protégeant des dumps RST/scène de 32 KB ; forensique | **Uniquement `stdio`** (pas de Web GUI, HTTP ni OAuth) ; Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`) plutôt que compaction Terse sans perte |

---

## Matrice de décision par scénario et audit CLI en 60 secondes

| Scénario | Meilleur choix | Justification |
| :--- | :--- | :--- |
| **Claude Desktop / Claude Code uniquement** | **Anthropic Tool Search (`defer_loading`)** | Économies initiales natives ~85 % avec zéro proxy local |
| **Multi-clients 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Réduit `blender-mcp` `5 551 → 387` (`-93,0 %`), s'associe à `comfy-mcp` (`39` outils, `19 341 → 387`), plafonne les dumps RST/scène à `16KB` |
| **Blender hybride + API HTTP/OAuth distantes** | **Atlassian Labs `mcp-compressor`** | Supporte Streamable HTTP, SSE, OAuth et `--shrinkfit` |
| **MCP communautaires 3D/moteurs non fiables** | **`mcpproxy-go`** | Chargement paresseux BM25 plus quarantaine TPA et contrôles SARIF |
| **Inspection sans perte de gros JSON `get_objects_summary`** | **Réducteur Couche 1 + `Terse`** | Replie les schémas tout en compressant le JSON collections/objets de 40–80 %+ |

Exécutez ces trois commandes hors ligne (zéro appel réseau) pour auditer votre pile Blender et activer le repli :

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Foire aux questions (FAQ)

### 1. Pourquoi ce benchmark n'a-t-il pas mesuré les outils Polyhaven, Sketchfab ou Hyper3D Rodin dans Blender MCP ?
Parce que l'extension officielle mesurée localement **Blender Lab `blender-mcp`** (`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`) expose **26 outils** pour l'exécution `bpy`, les docs RST embarquées, les diagnostics `.blend`, les résumés de scène, les captures/rendus et les sauts d'espaces — avec **zéro** outil de place de marché. Ces intégrations appartiennent au fork communautaire distinct `ahujasid/blender-mcp`.

### 2. Pourquoi trois outils de documentation consomment-ils 31,8 % des jetons initiaux de Blender MCP ?
`get_python_api_docs` (`806`), `search_manual_docs` (`481`) et `search_api_docs` (`480`) intègrent des guides de syntaxe de recherche, listes de mots vides et schémas de réponse à six états (`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) dans les docstrings aux côtés d'`outputSchema` et d'`annotations` (`1 767 / 5 551 = 31,8 %`).

### 3. Pourquoi `blender-mcp` possède-t-il des doublons `*_for_cli` pour six outils ?
Les outils interactifs (`execute_blender_code` et cinq outils `get_blendfile_summary_*`) dialoguent avec un addon Blender actif, tandis que les miroirs `*_for_cli` prennent `blend_file` et lancent `blender --background`. Les dupliquer porte le catalogue à 26 outils et répète les métadonnées Pydantic sur chaque paire.

### 4. Quels appels Blender MCP causent le plus gros gonflement de jetons Couche 2 à l'exécution ?
`get_objects_summary` (arborescence de collections), `get_object_detail_summary` (modificateurs/contraintes/matériaux), `get_python_api_docs` (jusqu'à `32 KB` de RST + exemples), `search_*_docs` (`max_results=20`, élargissement `index`), et `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` avec `size_limit_in_bytes=0`.

### 5. `hardfence mcp-diet` peut-il préserver l'énumération `area_ui_type` à 22 entrées de Blender ?
Oui. Au repos, `mcp-diet` replie les 26 outils de `5 551` à `387` jetons par tour (`-93,0 %`). Interroger `mcp_discover("screenshot area")` renvoie à la demande `get_screenshot_of_area_as_image` avec les 22 valeurs de l'énumération `area_ui_type` (`VIEW_3D` jusqu'à `PREFERENCES`).

---

## Benchmarks associés
- [Benchmark général de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md)
- [Benchmark Unity MCP](../tools/unity.md)
- [Benchmark Unreal Engine MCP](../tools/unreal-engine.md)
- [Index de tous les benchmarks](../index.md)
