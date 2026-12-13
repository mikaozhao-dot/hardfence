[English](../../en/tools/unity.md) | [简体中文](../../zh-CN/tools/unity.md) | [Index des benchmarks](../index.md)

# Benchmark de jetons Unity MCP (`CoplayDev/unity-mcp`) : 50 méga-outils, 446 enveloppes `anyOf` et pièges de couche 2

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution présentée ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures peuvent être auditées hors ligne via `uvx hardfence mcp-audit`.

Connecter un agent de codage IA à l'éditeur Unity via MCP permet à Claude Code, Cursor, Codex CLI ou Antigravity d'inspecter des scènes, d'ajuster des volumes URP/HDRP, de configurer la physique, d'assembler des interfaces UI Toolkit et de relier des ressources Blender. Pourtant, les équipes intégrant [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) découvrent vite que son schéma résiste à l'élagage naïf : **50 méga-outils à répartition par action** consomment **32 856 jetons bruts par tour** (**657 jetons par outil** en moyenne), et une minification préservant le contrat laisse encore **22 309 jetons (`67,9 %`)**. Comprendre pourquoi exige d'examiner comment Pydantic/FastMCP sérialise les paramètres nullables — et comment `batch_execute`, les URI `mcpforunity://` et les captures à l'exécution pèsent sur la consommation d'une session.

---

## Périmètre de mesure et source des données

| Champ | Valeur vérifiée |
| :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** (`public_repo_extracted`) |
| **Référence de preuve (`evidence_ref`)** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) (branche `beta`, commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`, `Server/src/services/tools/*.py`) |
| **Nombre d'outils exposés (`tool_count`)** | **50 outils** |
| **Jetons de schéma bruts (`raw_tokens`)** | **32 856 jetons par tour** (**657 jetons par outil** en moyenne) |
| **Schéma minifié (`minified_tokens`)** | **22 309 jetons** (`67,9 %` du brut ; `-32,1 %`) |
| **Replié (`hardfence mcp-diet`)** | **387 jetons par tour** (**`-98,8 %`** par rapport au brut) |
| **Étiquettes de diagnostic (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` |
| **Formule d'estimation de jetons** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Frontière de provenance** : Contrairement aux sondages effectués sur des applications de bureau installées sur poste, les métriques de `unity` ci-dessus relèvent d'une **Extraction de schéma de dépôt public** calculée directement à partir du commit figé de la branche `beta` de `CoplayDev/unity-mcp` (`Server/src/services/tools/*.py`) via l'estimateur déterministe de `hardfence`.

Sur un poste de travail créatif multi-serveurs, Unity tourne rarement seul. Sur notre base de référence à 5 serveurs (`davinci-resolve` : 37 / `39 780` ; `libtv` : 70 / `38 413` ; `chrome-devtools` : 33 / `9 165` ; `editroom` : 44 / `8 502` ; `gbrain` : 9 / `3 471`), **193 outils résidents consomment 99 331 jetons par tour** avant même d'ajouter `comfy-mcp` (`39` outils ≈ `19 341` jetons par tour ; `17 510` en télémétrie v0.10.0) ou les `32 856` jetons d'Unity. Le repliement derrière BM25 à la demande réduit le `tools/list` initial à **387 jetons par tour** (`-99,6 %` sur la pile à 5 serveurs ; `-98,8 %` pour Unity).

---

## Anatomie de couche 1 : pourquoi les méga-outils consomment encore 32 856 jetons (et résistent à la minification)

À première vue, `CoplayDev/unity-mcp` évite l'éparpillement de plus de 200 outils en regroupant les opérations derrière un enum `action` au sein de 50 méga-outils spécialisés (`manage_physics`, `manage_ui`, `manage_graphics`, `manage_camera`, `manage_gameobject`, `manage_prefabs`, `manage_probuilder`, `manage_sprite`, `blender_bridge`). L'inspection des schémas extraits montre toutefois que ce regroupement déplace simplement le gonflement du **nombre d'outils** vers la **densité d'unions de paramètres** :

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Taux conservé | Facteur structurel de surcharge |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2 332** | **2 162** | `92,7 %` | 53 propriétés, **52 enveloppes `anyOf[..., null]`**, enum `action` à 21 valeurs, description courte de 501 chars |
| 2 | `manage_ui` | **2 081** | **1 246** | `59,9 %` | 30 propriétés, **29 enveloppes `anyOf`**, 14 valeurs d'enum `action`, docstring UI Toolkit de 1 469 chars |
| 3 | `manage_graphics` | **1 928** | **1 549** | `80,3 %` | 42 propriétés, **41 enveloppes `anyOf`** couvrant volumes URP/HDRP, skybox, baking et statistiques |
| 4 | `manage_camera` | **1 721** | **903** | `52,5 %` | 19 propriétés, **18 enveloppes `anyOf`**, guide Cinemachine et captures multi-vues de 2 200 chars |
| 5 | `blender_bridge` | **1 592** | **880** | `55,3 %` | 20 propriétés, **19 enveloppes `anyOf`**, 10 valeurs d'enum `action`, workflow socket Blender de 2 145 chars |

Observez `manage_physics` : la minification de la prose ne le fait passer que de `2 332` à `2 162` jetons — à peine **7,3 %** de gain. Sur l'ensemble des 50 outils, `unity.json` contient **446 enveloppes `anyOf`** (`52` dans `manage_physics`, `41` dans `manage_graphics`, `29` dans `manage_ui`, `28` dans `manage_gameobject`, `19` dans `blender_bridge`, `18` dans `manage_camera`). Comme FastMCP/Pydantic sérialise `Optional[T]` sous la forme `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}`, tout minificateur respectant le contrat conserve les noms de propriétés, les unions, les enums et les indices de profondeur 2, laissant **22 309 jetons (`67,9 %`)** figés à chaque tour. Seul le **repliement à la demande (`387` jetons par tour, `-98,8 %`)** maintient les méga-outils inutilisés hors du tour 1. Par ailleurs, `blender_bridge` (`1 592` jetons bruts) se connecte via socket (`127.0.0.1:9876`) à BlenderMCP pour l'export GLB/FBX et les captures comparatives — un duo documenté dans notre [benchmark Blender MCP](../tools/blender.md).

---

## Mécanique de coût en couche 2 : atténuations intégrées et pièges persistants

`CoplayDev/unity-mcp` intègre trois bonnes mesures d'atténuation en couche 2 :
1. **`batch_execute` (`324` jetons bruts)** : regroupe un tableau `commands[]` (`parallel`, `fail_fast`, `max_parallelism`) en un seul appel MCP, réduisant d'un facteur 10 à 100 les allers-retours et la ré-injection d'historique.
2. **`find_gameobjects` (`353` jetons bruts)** : renvoie des identifiants paginés (`page_size` 50, `cursor`) au lieu d'arborescences complètes de composants.
3. **URI `mcpforunity://` et bornes de profondeur** : délègue l'inspection vers `mcpforunity://editor/state`, `mcpforunity://path/Assets/...`, `mcpforunity://scene/gameobject/{id}`, `.../components` et `.../component/{name}`, tandis que `manage_scene` expose `max_nodes`, `max_depth`, `max_children_per_node` et `page_size`.

Quatre **pièges de réponse en couche 2** font néanmoins exploser la consommation de session : les captures multi-vues de `manage_camera` (`include_image=true`, `batch='surround'` à 6 angles ou grilles `'orbit'`), `manage_ui` (`render_ui` en PNG base64 / `get_visual_tree`), `manage_scene(action='get_hierarchy')` sans borne stricte et les instantanés mémoire/compteurs de `manage_profiler`.

---

## Comparaison équitable : 6 solutions de réduction de jetons MCP pour Unity

Aucune solution unique n'élimine à la fois le poids du schéma au tour 1 et l'inflation des réponses de couche 2 sur tous les clients. Voici la comparaison objective de six solutions réelles et vérifiables :

| Solution | Couche principale | Clients et transports supportés | Gains / mécanisme | Compromis honnêtes et prérequis |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`tools/list`) | Claude API et Claude Code uniquement | **~85 %** de réduction initiale via regex/BM25 côté serveur (`defer_loading: true`) | Enfermé dans l'écosystème Anthropic ; non portable vers Cursor/Codex/Antigravity ; aucune compression en couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Couche 1 + plafond optionnel | Tout client MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** à l'initialisation via `get_tool_schema` + `invoke_tool` ; `--shrinkfit` (>20k chars) | Repose sur des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de chute de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Couche 1 + sécurité | Tout client MCP (`stdio`, `streamable-http`, `sse`) | Découverte paresseuse BM25 + quarantaine Tool Poisoning Attack (TPA) et analyse SARIF | Démon Go + Web UI embarquée + validation de quarantaine lourds pour un dev Unity solo ; pas de compression JSON sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Couche 1 (isolation d'espace) | Tout client MCP (`stdio`, `streamable-http`, `sse`) | Isole les outils Unity dans un Workspace dédié via une interface Web | Exige Docker/Node.js + base de données ; pas de repliement par tour *à l'intérieur* d'un espace actif ; maintenance ralentie en amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Couche 2 (`tools/call`)** | Tout client MCP `stdio` (empilable) | **40 %–80 %+** de compression JSON sans perte (`__terse_dict__` / `__terse_table__` ; 59,1 % sur l'API GitHub) | **Ne replie pas les schémas de couche 1** — les 32 856 jetons initiaux d'Unity restent intacts sans outil de couche 1 au-dessus |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(auteur)* | Couche 1 + plafond `16KB` + audit | Tout client MCP `stdio` | **`32 856 → 387` jetons par tour (`-98,8 %`)** via BM25 `<0.2ms` + plafond `16KB` + autopsie hors ligne | **`stdio` uniquement** (sans Web UI, ni HTTP/OAuth distant) ; exige **Python >=3.11** ; troncature dure à `16KB` plutôt qu'une sérialisation sans perte à la Terse |

### Enseignements d'architecture pour les équipes Unity

- **`stdio` local sur Cursor, Claude Code, Codex CLI ou Antigravity** : `mcp-compressor` et `hardfence` (`mcp-diet`) condensent tous deux les `32 856` jetons d'Unity dans un micro-noyau de découverte/invocation (`387` jetons par tour dans `hardfence`, zéro dépendance externe sur Python `>=3.11`).
- **HTTP/SSE distant, OAuth ou quarantaine de sécurité TPA** : choisissez **Atlassian `mcp-compressor`** (Streamable HTTP + OAuth) ou **`mcpproxy-go`** (démon Go + quarantaine TPA).
- **Hiérarchies de scènes profondes ou JSON de profiler** : empilez **Terse** sous votre proxy de couche 1 pour obtenir `40 %–80 %+` de compression sans perte, alors que `hardfence` applique un plafond de troncature de `16KB` (`16 384 B`) avec indications de pagination.

---

## Auto-audit en 60 secondes et matrice de décision

```bash
# 1. Mesurer la taxe de schéma au tour 1 sur Unity et tous les serveurs stdio connectés
uvx hardfence mcp-audit

# 2. Vérifier si les sessions passées ont brûlé du budget sur des ruptures de cache ou des sorties massives
uvx hardfence autopsy --days 7
```

| Scénario de workflow Unity | Configuration recommandée |
| :--- | :--- |
| Développeur solo Unity + Blender sur Claude Code uniquement | **Anthropic `defer_loading: true`** (zéro proxy) ou **`hardfence mcp-diet`** si vous alternez avec Cursor/Codex |
| Studio multi-clients (`Cursor` + `Claude Code` + `Antigravity`) en `stdio` local | **`hardfence`** (`387` jetons par tour + rail `16KB` + `token-autopsy`) ou **`mcp-compressor`** |
| Mix Unity local + serveurs d'équipe HTTP/OAuth distants | **`Atlassian mcp-compressor`** ou **`mcpproxy-go`** (si vous montez des MCP communautaires non audités) |
| Sessions lourdes d'inspection JSON `manage_scene` / `manage_profiler` | **Proxy couche 1 + `Terse`** (compression couche 2 sans perte) + `batch_execute` + URI `mcpforunity://` |

---

## Foire aux questions (FAQ)

### 1. Pourquoi le regroupement en 50 outils de `CoplayDev/unity-mcp` n'a-t-il pas éliminé le gonflement en couche 1 ?
Le regroupement des actions dans 50 méga-outils a gardé un nombre d'outils modéré, mais a concentré 19 à 53 arguments optionnels par outil sous **446 unions `anyOf[..., null]`**. La minification conserve **22 309 jetons (`67,9 %`)**, rendant le repliement paresseux BM25 (`387` jetons par tour, `-98,8 %`) bien plus efficace que l'élagage de prose.

### 2. Replier Unity MCP casse-t-il `batch_execute` ou les URI `mcpforunity://` ?
Non. Une fois que `mcp_discover` récupère `batch_execute` ou `find_gameobjects`, `mcp_invoke` transmet des paramètres JSON strictement identiques, et les ressources `mcpforunity://scene/gameobject/{id}` restent accessibles sans charger les 50 schémas au démarrage.

### 3. Quand choisir `Terse` plutôt que `hardfence` sur Unity MCP ?
Utilisez `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) pour réduire **32 856 jetons de couche 1** à **387 jetons par tour**. Empilez **Terse** lorsque vous extrayez de vastes arborescences JSON `manage_profiler` ou `manage_scene` où la compression sans perte surpasse la troncature stricte à `16KB` de `hardfence`.

### 4. Comment Unity MCP se compare-t-il à Unreal Engine MCP en poids de jetons ?
`CoplayDev/unity-mcp` est près de **2,8 fois plus lourd** au démarrage que `flopperam/unreal-engine-mcp` (**32 856** jetons / 50 outils contre **11 588** jetons / 43 outils) en raison de la densité d'unions `anyOf` d'Unity. Consultez notre [benchmark Unreal Engine MCP](../tools/unreal-engine.md).

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et Création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de jetons Unreal Engine MCP](../tools/unreal-engine.md)
- [Benchmark de jetons Blender MCP](../tools/blender.md)
- [Benchmark de jetons Figma MCP](../tools/figma.md)
- [Index des benchmarks en français](../index.md)
