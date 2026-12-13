[English](../../en/tools/jianying-capcut.md) | [简体中文](../../zh-CN/tools/jianying-capcut.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Jianying / CapCut MCP (`jianying-mcp`) : 20 outils, pièges de dictionnaires en docstring et repli à 94,2 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Dans l'automatisation de la vidéo courte en chinois, **Jianying / CapCut MCP** ([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp)) relie les instructions en langage naturel et la génération locale de brouillons JSON Jianying. Une extraction déterministe par AST Python depuis le dépôt public confirme **20 outils enregistrés consommant 6 718 jetons bruts par tour** (soit une moyenne de **336 jetons par outil**).

Ce total de `6 718` jetons dissimule un anti-modèle FastMCP classique : `add_text_segment` consomme à lui seul **1 434 jetons** (`21,3 %` du serveur) parce que sa docstring chinoise intègre 30 clés de dictionnaires imbriquées dans la prose tout en laissant ses paramètres JSON Schema en blocs `object` non typés. Minifier agressivement les docstrings à `2 347` jetons (`-65,1 %`) casse l'exactitude des paramètres, sauf si vous utilisez le rappel de schémas à la demande (`mcp_discover`), qui ramène la charge initiale à **387 jetons par tour (-94,2 %)** tout en renvoyant les spécifications complètes au besoin.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Provenance des mesures et métriques principales

| Métrique | Valeur | Notes |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** (`public_repo_extracted`) | Extraction AST déterministe des définitions FastMCP `@mcp.tool()` |
| **Référence de preuve** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (commit `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | Formule : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Outils exposés** | **20** | Répartis sur 6 modules (`draft`, `track`, `video`, `text`, `audio`, `utility`) |
| **Coût brut du schéma (Couche 1)** | **6 718 jetons par tour** | Les docstrings chinoises UTF-8 multi-octets élèvent le compte pondéré par octets |
| **Moyenne de jetons par outil** | **336 jetons par outil** | Tirée vers le haut par `add_text_segment` (1 434) et `add_video_segment` (937) |
| **Coût du schéma minifié** | **2 347 jetons par tour** (`-65,1 %`) | **Risqué seul** : supprime les contrats de dictionnaires imbriqués en prose |
| **Coût replié (`hardfence mcp-diet`)** | **387 jetons par tour** (`-94,2 %`) | `mcp_discover` + `mcp_invoke` renvoie le schéma complet à la demande |
| **Étiquettes de diagnostic** | `Verbose prose`, `Deep schemas` | `avg_desc=518.3` chars (18/20 multi-paragraphes) ; profondeur max du schéma `4` |

> **Vérification factuelle du périmètre :** L'inspection directe de `jianyingdraft/server.py` et `jianyingdraft/tool/*.py` au commit `f312beac6091c9580e85edb4094878916b7b983d` confirme **20 outils implémentés** et **zéro outil d'autocollants (stickers)**. Bien que le `README.md` amont mentionne `add_text_bubble` et `add_text_effect`, aucune de ces fonctions n'existe dans `jianyingdraft/tool/text_tool.py` ni n'est enregistrée par le serveur.

---

## Décomposition d'architecture : 20 outils vérifiés et le piège de la minification

À travers `jianyingdraft/tool/*.py`, le serveur implémente une API séquentielle d'assemblage de brouillons :

- **`draft_tool.py` (3) :** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1) :** `create_track`
- **`video_tool.py` (8) :** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2) :** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4) :** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2) :** `find_effects_by_type`, `parse_media_info`

### Top 5 des outils les plus lourds dans `jianying-mcp`

| Rang | Nom de l'outil | Bruts | Minifiés | Baisse | Mécanisme de gonflement du schéma et de la docstring |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1 434** | **182** | -87,3 % | Docstring chinoise de `2 984` chars intégrant 4 dictionnaires Python par défaut (`style` 12 clés, `clip_settings` 7 clés, `border`/`stroke_style` 3 clés, `background` 8 clés = **30 clés imbriquées**) + 4 `Examples:` ; le schéma type ces 4 dicts uniquement en `anyOf[object, null]` |
| 2 | `add_video_segment` | **937** | **194** | -79,3 % | Docstring de `1 815` chars documentant les règles de chevauchement `target_start_end` contre `source_start_end`, le dict `clip_settings`, la forme `ToolResponse` et 4 `Examples:` |
| 3 | `add_video_keyframe` | **522** | **102** | -80,5 % | Docstring de `975` chars listant 11 options `property_name` (`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`) + règles d'exclusion mutuelle alors que `property_name` est un simple `string` |
| 4 | `add_audio_segment` | **463** | **174** | -62,4 % | Docstring de `599` chars couvrant `target_start_end`, `source_start_end`, `speed`, `volume` et `change_pitch` |
| 5 | `add_video_mask` | **439** | **197** | -55,1 % | Docstring de `469` chars + 10 paramètres (`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### Pourquoi la minification statique casse `jianying-mcp`
1. **Le piège docstring `Dict[str, Any]` (`add_text_segment` : `1 434 → 182`) :** Comme `font`, `style`, `clip_settings`, `border` et `background` utilisent `Optional[Dict[str, Any]]`, FastMCP émet `{"anyOf": [{"type": "object"}, {"type": "null"}]}` sans **aucun schéma de propriété imbriqué**. Les 30 clés (`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, RGB `[0,1]` vs `#RRGGBB`) n'existent *que* dans la docstring de 2 984 chars. Tronquer les descriptions supprime `-87,3 %` des jetons au prix d'appels de style cassés.
2. **Imbrication `anyOf` de profondeur 4 :** `add_audio_effect` (`334 → 126`) et `add_video_effect` (`208 → 111`) utilisent `Optional[List[Optional[float]]]`, se déployant en schémas JSON de profondeur 4 (`anyOf → array → items → anyOf[number, null]`).

Le repli paresseux BM25 résout les deux proprement : `hardfence mcp-diet` maintient les 20 outils à **387 jetons par tour (-94,2 %)**, et `mcp_discover("text segment")` renvoie la **docstring complète non tronquée de `add_text_segment`** uniquement lors de l'ajout de texte.

---

## Analyse des coûts sur deux couches : chaînage d'ID et catalogues non bornés

### Couche 1 : Empilement multi-serveurs et densité UTF-8
Seul, `jianying-mcp` consomme `6 718` jetons bruts (`336` en moyenne par outil en raison de la prose chinoise UTF-8 à ~3 B). Au sein d'une pile créative multi-serveurs — par exemple aux côtés de la référence sur poste de travail à 5 serveurs (**193 outils = 99 331 → 387 jetons par tour, `-99,6 %`** : `davinci-resolve` 37/39 780 ; `libtv` 70/38 413 ; `chrome-devtools` 33/9 165 ; `editroom` 44/8 502 ; `gbrain` 9/3 471) ou de `comfy-mcp` (**39 outils ≈ 19 341 jetons par tour**) — des schémas non repliés déclenchent rapidement un gonflement au tour 1 et des expirations du TTL de 5 minutes du Prompt Cache.

### Couche 2 : Boule de neige `tools/call` et pièges `limit=None`
L'assemblage de brouillons s'enchaîne séquentiellement sur plusieurs tours :
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
Chaque étape ajoute un JSON `ToolResponse` (`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`) à l'historique. Pire encore, **`find_effects_by_type(limit=None)`** (`381 → 117`) couvre 15 catégories (`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type`, etc.) et prend par défaut `limit=None` (*« None signifie renvoyer tout le catalogue »*), risquant des dumps massifs de catalogues, tandis que `add_text_animation` renvoie `suggestions: all_suggestions` en cas d'erreur de correspondance.

---

## Comparaison équitable : 6 solutions de réduction des jetons MCP

| Solution | Couche et transport | Économies vérifiées / rapportées | Atouts | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`managed-api`, `mcp_toolset`) | **~85 %** initiaux (Anthropic Engineering) | Zéro proxy local ; préserve les frontières de cache ; déploie toute la prose dict à la demande | Verrouillé sur l'API Anthropic et Claude Code (pas Cursor/Codex/Antigravity) ; transmet toute la charge pour indexation ; pas de plafond Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Couche 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** initiaux ; `--shrinkfit` optionnel (>20k chars) | Noyau Rust (`Apache-2.0`) + bindings Python/TS ; supporte HTTP/SSE/OAuth ; `--shrinkfit` récupérable | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne ni analyse d'effondrement de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité (`stdio`, `streamable-http`, `sse`) | Forte réduction BM25 top-K (contourne plafonds 40/128) | Binaire Go + Web UI ; quarantaine TPA et scans SARIF | Cycle de vie du démon et approbations alourdissent le scriptage de brouillons solo ; aucune compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolation Couche 1 (`stdio`, `streamable-http`, `sse`) | Dépend de la granularité du découpage | Web GUI Docker/Node.js avec Workspaces isolés et bascules par outil | Exige Docker + BDD ; aucun repli BM25 automatique par tour dans un espace actif ; délais de maintenance amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Couche 2 (`stdio`, Python) | **59,1 %** GitHub ; **40 %–80 %+** JSON ; **22,6 %** coût résultats MCP | Sérialisation sans perte (`__terse_dict__`, `__terse_table__`) ; s'empile sous les réducteurs Couche 1 | **Aucun repli `tools/list` Couche 1** ; amorçage unique ; exige un réducteur Couche 1 pour économiser au tour 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit (`stdio`, Python `>=3.11`) | **94,2 %** Jianying (`6 718 → 387`) ; **99,6 %** 5 serveurs (`99 331 → 387`) | Python stdlib pure (0 dépendance, 0 réseau AST) ; repli BM25 `<0.2ms` ; plafond `16KB` protégeant des dumps `limit=None` ; forensique | **Uniquement `stdio`** (pas de Web GUI, HTTP ni OAuth) ; Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`) plutôt que compaction Terse sans perte |

---

## Matrice de décision par scénario et audit CLI en 60 secondes

| Scénario | Meilleur choix | Justification |
| :--- | :--- | :--- |
| **Claude Code uniquement**, zéro middleware | **Anthropic Tool Search (`defer_loading`)** | Économies initiales natives ~85 % avec déploiement complet des dicts |
| **Création locale de brouillons Jianying dans Cursor / Codex / Claude Code** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Réduit `6 718 → 387` (`-94,2 %`), préserve la doc complète du dict `style` sur `mcp_discover`, plafonne `limit=None` à `16KB` |
| **Mélange de `jianying-mcp` avec des MCP HTTP/OAuth distants** | **Atlassian Labs `mcp-compressor`** | Supporte Streamable HTTP, SSE, OAuth et `--shrinkfit` |
| **MCP créatifs tiers non fiables** | **`mcpproxy-go`** | Chargement paresseux BM25 plus quarantaine TPA et contrôles SARIF |
| **Navigation complète dans `find_effects_by_type` sans troncature** | **Réducteur Couche 1 + `Terse`** | Replie les schémas tout en compressant sans perte les tableaux d'effets JSON |

Exécutez ces trois commandes hors ligne (zéro appel réseau) et passez explicitement `keyword` + `limit` à `find_effects_by_type` :

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Foire aux questions (FAQ)

### 1. `hey-jian-wei/jianying-mcp` inclut-il des outils de stickers ou `add_text_bubble` / `add_text_effect` ?
Non. L'audit de `jianyingdraft/server.py` et `jianyingdraft/tool/*.py` au commit `f312beac6091c9580e85edb4094878916b7b983d` confirme **20 outils implémentés** et **zéro outil d'autocollants**. Bien que `README.md` mentionne `add_text_bubble` et `add_text_effect`, aucun n'existe dans `text_tool.py`.

### 2. Pourquoi ne faut-il pas utiliser seule la minification statique agressive des docstrings sur `jianying-mcp` ?
`add_text_segment` (`1 434` jetons bruts) type `style`, `clip_settings`, `border` et `background` en `Optional[Dict[str, Any]]` non typé, documentant les 30 clés imbriquées exclusivement dans la prose. La troncature statique (`→ 182`) supprime ces contrats ; `mcp_discover` économise **94,2 %** (`6 718 → 387`) dès le départ tout en renvoyant la documentation complète des dictionnaires à la demande.

### 3. Qu'est-ce qui provoque le gonflement des réponses Couche 2 dans `jianying-mcp` ?
Le chaînage séquentiel d'ID à travers `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft` rejoue le JSON `ToolResponse` d'un tour à l'autre, tandis que `find_effects_by_type` prend par défaut `limit=None` (*« None signifie renvoyer tout le catalogue »*), risquant d'énormes dumps de catalogues.

### 4. Pourquoi `jianying-mcp` déclenche-t-il `Deep schemas` avec seulement 20 outils ?
FastMCP transforme `Optional[List[Optional[float]]]` (`add_video_effect.params`, `add_audio_effect.params`) en schémas JSON de profondeur 4 (`anyOf → array → items → anyOf[number, null]`).

### 5. `jianying-mcp` provient-il d'une mesure sur poste ou d'un dépôt public ?
Il est explicitement étiqueté **Extraction de schéma de dépôt public** (`public_repo_extracted`), extrait de manière déterministe depuis `hey-jian-wei/jianying-mcp` commit `f312beac6091c9580e85edb4094878916b7b983d` à l'aide de la même formule `schema_minifier.py` que nos autres audits (`193` outils = `99 331 → 387` jetons par tour sur la pile résidente de 5 serveurs).

---

## Benchmarks associés
- [Benchmark général de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark EditRoom MCP](../tools/editroom.md)
- [Benchmark Adobe Premiere Pro MCP](../tools/premiere-pro.md)
- [Benchmark DaVinci Resolve MCP](../tools/davinci-resolve.md)
- [Index de tous les benchmarks](../index.md)
