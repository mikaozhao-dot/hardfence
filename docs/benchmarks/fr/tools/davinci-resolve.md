[English](../../en/tools/davinci-resolve.md) | [简体中文](../../zh-CN/tools/davinci-resolve.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons DaVinci Resolve MCP : 37 multiplexeurs, 39 780 jetons par tour et pourquoi la minification statique le casse

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Connecter un agent IA directement à DaVinci Resolve de Blackmagic Design transforme l'automatisation en post-production : vous pouvez interroger les propriétés de plans sur 32 pistes, vérifier des imports FCPXML, copier des étalonnages de la page Color ou inspecter le routage audio Fairlight sans écrire de scripts jetables `DaVinciResolveScript`. Puis vous consultez votre compteur de jetons. Sur un vrai poste de montage macOS, **`davinci-resolve` consomme à lui seul 39 780 jetons d'entrée dès le tour 1 sur seulement 37 outils** — soit une moyenne de **1 075 jetons par outil**, l'une des densités par outil les plus élevées de tout le benchmark sur 50 outils MCP.

Plus important encore, `davinci-resolve` révèle un piège qui met en échec les conseils naïfs d'économie de jetons : **son gonflement de schémas vit dans d'immenses catalogues d'actions en prose anglaise injectés dans les descriptions**, et non dans des `$defs` JSON Schema ou une imbrication structurelle. Tronquer aveuglément ces descriptions supprime les noms d'actions et règles de paramètres dont le modèle a besoin pour piloter Resolve sans erreur.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Provenance des mesures et métriques principales

- **Source des données :** **Mesure locale sur poste** (`local_measured`)
- **Référence de preuve :** Cache MCP du poste de travail Antigravity (`~/.gemini/antigravity/mcp/davinci-resolve/*.json`, 37 définitions d'outils en cache), évalué de manière déterministe avec l'estimateur de jetons de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).
- **Étiquettes de diagnostic :** `Verbose prose`, `Metadata noise`, `Tool sprawl`

| Métrique | Valeur mesurée | Notes |
| :--- | :---: | :--- |
| **Outils exposés (`tool_count`)** | **37** | 37 points d'accès multiplexeurs d'actions par domaine |
| **Jetons initiaux bruts (`raw_tokens`)** | **39 780 jetons par tour** | Injectés dans le contexte système à chaque tour non mis en cache ou à froid |
| **Moyenne de jetons par outil (`avg_tokens_per_tool`)** | **1 075 jetons par outil** | Moyenne par outil la plus élevée de la pile quotidienne à 5 serveurs |
| **Schéma minifié statiquement (`minified_tokens` sur `39 780` bruts)** | **3 411 jetons par tour** | `-91,4 %` du volume brut via `minify_tool_schema()`, *mais supprime la documentation des actions en ligne* (voir ci-dessous) |
| **Replié via `hardfence mcp-diet` (`folded_tokens`)** | **387 jetons par tour** | Micronoyau fixe `mcp_discover` + `mcp_invoke` (`-99,0 %` depuis `39 780`) |

En pratique, Resolve tourne rarement seul sur un poste de post-production. Sur la référence résidente à 5 serveurs sur poste mesurée hors ligne (`193` outils au total = **`99 331` jetons par tour** → **`387` jetons par tour**, `-99,6 %` une fois repliés), `davinci-resolve` (`37` / `39 780`) et `libtv` (`70` / `38 413`) génèrent ensemble près de 79 % du surcoût de démarrage à froid aux côtés de `chrome-devtools` (`33` / `9 165`), `editroom` (`44` / `8 502`) et `gbrain` (`9` / `3 471`). Ajouter `comfy-mcp` local (`39` outils ≈ `19 341` jetons par tour) propulse le tour 1 au-delà de `118 000` jetons avant même l'inspection d'un seul plan.

---

## Analyse d'architecture approfondie : le multiplexeur d'actions gorgé de prose

Contrairement aux serveurs CRUD granulaires qui enregistrent un point d'accès par opération, `davinci-resolve` consolide des centaines d'appels à la Resolve Scripting API en **37 multiplexeurs de domaine** (`timeline`, `resolve_control`, `media_analysis`, `media_pool`, `timeline_item_color`, `fusion_comp`, `render`, `gallery_stills` et 29 autres). Presque chaque outil partage la même signature à deux champs :

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

Parce que `params` est une enveloppe non typée `object | null`, les propriétés JSON Schema ne transportent quasiment aucun détail structurel. À la place, l'auteur du serveur intègre l'intégralité du catalogue `action`, les formes d'objets de retour, les avertissements de comportement Resolve 19.x contre 21.x et les garde-fous directement dans la chaîne `description` de chaque outil.

### Top 5 des outils les plus lourds dans `davinci-resolve`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Rôle et cause racine du gonflement |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6 142** | **96** | **Docstring de 21 677 chars** couvrant ~55+ actions de timeline : ajout/suppression/verrouillage de pistes, `clip_where`, `create_variant_from_ranges` / `ripple_insert` non destructifs, montage par transcription (`get_transcript`, `propose_cuts`, `apply_cuts`), import XML/AAF/FCPXML/DRP (`import_timeline_checked`), sondes audio Fairlight (`safe_set_audio_properties`) et avertissements de fréquence d'images SMPTE. |
| 2 | `resolve_control` | **3 342** | **88** | Cycle de vie applicatif (`launch(headless?)`, `runtime_mode`, `get_version`), interrogation `job_status` en arrière-plan, vérifications de comportement `api_truth` selon la version et bascule entre pages UI. |
| 3 | `media_analysis` | **3 036** | **94** | Analyse média portée au projet, plafonds vision/transcription (`get_caps`, `set_caps_preset`, `get_ai_governance`), tâches par tranches persistantes (`start_batch_job`, `run_batch_job_slice`), `commit_vision`, strates de perception (`strata_run`, `take_diff`, `cut_candidates`) et rythmes narratifs (`plan_story_beats`). |
| 4 | `media_pool` | **2 605** | **94** | Hiérarchie des dossiers Media Pool, création multicam native Resolve 21.1 (`create_multicam_clip`), `create_timeline_from_clips` (jusqu'à 32 pistes), suppression de dossiers et wrappers protégés `safe_*` / `*_checked`. |
| 5 | `timeline_item_color` | **2 242** | **98** | Étalonnage page Color (`grade_evidence_base`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`), Magic Mask v2 HITL (`create_magic_mask`), groupes de couleur et avertissements d'indexation `NodeIndex` base 1 / `item_index` base 0. |

*(Le second palier reste lourd : l'outil le plus lourd suivant `fusion_comp` atteint `1 899` jetons bruts / `88` minifiés via `minify_tool_schema()`, `render` `1 838` / `93`, `timeline_frame` `1 649` / `99`, `timeline_item` `1 623` / `98` et `media_pool_item` `1 510` / `86` sur `39 780` jetons bruts totaux.)*

### Le paradoxe de la minification : pourquoi passer de `39 780` à `3 411` brise l'utilisabilité

Sur `davinci-resolve`, la minification statique via `minify_tool_schema()` réduit les schémas de `39 780` à `3 411` jetons par tour (`-91,4 %`, faisant passer `timeline` de `6 142` à `96` jetons). **Ne vous fiez pas aveuglément à ce chiffre.** Lorsqu'un minificateur statique tronque les chaînes `description` à ~120 chars, `timeline` devient `{action: string, params: object}` sans aucune liste de noms `action` valides ! L'agent est contraint de deviner les chaînes d'action ou de brûler des tours supplémentaires en sondant les erreurs.

À l'inverse, le repli paresseux BM25 (`hardfence mcp-diet`) garde les 37 outils derrière un micronoyau à deux outils de **387 jetons par tour** (`mcp_discover` + `mcp_invoke`). Lorsque l'agent doit réellement monter une timeline, `mcp_discover` récupère à la demande le schéma **non tronqué** de `timeline` — et le serveur lui-même expose `timeline(action="action_help", params={"name": "<action>"})` pour obtenir l'aide détaillée des paramètres et des exemples concrets — offrant un coût initial quasi nul sans aveugler le modèle.

---

## Décomposition des coûts sur deux couches et modes de défaillance réels sous Resolve

### Couche 1 : Gonflement initial des schémas et effondrements du Prompt Cache à 5 minutes

Même avec le Prompt Caching d'Anthropic ou d'OpenAI activé, les sessions interactives sous DaVinci Resolve brisent régulièrement la localité du cache :

1. **Expiration du TTL pendant les rendus Deliver et tâches IA :** Les caches de préfixe standard expirent après **5 minutes** d'inactivité. Surveiller un export ProRes Deliver, exécuter `transcribe_audio` ou laisser `detect_scene_cuts` se terminer dépasse couramment 5 minutes — invalidant le préfixe en cache de `39 780` jetons (ou `99 331` jetons sur la pile à 5 serveurs) et déclenchant une facturation complète d'écriture en cache à la requête suivante.
2. **Redémarrages hôtes et bascules de mode headless :** Relancer Resolve après un gel ou changer de mode via `resolve_control` réinitialise le pont ; la moindre variation d'enregistrement des outils casse le hachage de préfixe.
3. **Lancement de sous-agents :** Démarrer un sous-agent pour inspecter des transcriptions ou des préréglages de rendu répète le démarrage à froid de `39 780` jetons pour chaque sous-agent.

### Couche 2 : Boule de neige des réponses `tools/call` et particularités de l'API

Dès que l'agent appelle des outils, les dumps d'état de Resolve et les limites de son API alourdissent l'historique de conversation :

- **Inclusion en ligne Base64 et DRX :** `gallery_stills.grab_and_export` documente directement dans son schéma que les données de fichiers peuvent être intégrées dans la réponse (`DRX` en texte et images en `base64`) et refuse l'exécution avec `PLAYBACK_ACTIVE` si la tête de lecture tourne.
- **Tableaux volumineux de timeline et transcription :** `timeline.get_items`, `timeline.probe_timeline_structure`, `timeline.get_transcript` et `folder.get_clips` renvoient de grands tableaux de bornes de plans, métadonnées de marqueurs et transcriptions mot à mot qui sont rejoués à chaque tour suivant.
- **Comportements silencieux de l'API Resolve générant des boucles de reprise :** `timeline.safe_set_audio_properties` avertit que l'API de script de Resolve ignore silencieusement les écritures de Volume, Pan et EQ (renvoyant `known_limitation`), tandis que `timeline.probe_timeline_structure` prévient que l'import audio WAV peut figer la fréquence d'images d'import du projet indépendamment du fps de la timeline, et que `timeline_item_color.create_magic_mask` renvoie `needs_hitl` exigeant des clics manuels dans l'interface. Chaque subtilité mal comprise déclenche des boucles de débogage sur plusieurs tours avec un lourd historique.

---

## Comparaison de 6 solutions de réduction des jetons MCP

Aucun outil unique ne résout toutes les contraintes entre ponts NLE locaux et workflows SaaS distants. Voici comment se comparent les six approches réelles activement documentées :

| Solution | Cible principale | Transports et exécution | Impact mesuré / rapporté | Atouts principaux | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`tools/list`) | API gérée / `mcp_toolset` (0 proxy local) | **~85 %** de réduction initiale ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | Zéro processus proxy local ; préserve les frontières de cache côté serveur | Verrouillé sur l'API Anthropic et Claude Code (indisponible dans Cursor, Codex CLI, Antigravity) ; aucune compression Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Couche 1 + Couche 2 optionnelle (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | **70 %–97 %** de réduction initiale ; `--shrinkfit` plafonne `>20 000` chars | Support HTTP/SSE/OAuth distant ; compression réglable `low`/`medium`/`high`/`max` + `--shrinkfit` récupérable | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation ni d'effondrement de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité | `stdio`, `streamable-http`, `sse` (démon Go + Web UI) | Forte réduction initiale via BM25 ; contourne les plafonds 40/128 outils | Quarantaine TPA + scans SARIF Snyk/Semgrep/Trivy ; agrège `stdio` + HTTP/SSE | Cycle de vie du démon, Web UI et approbations alourdissent les monteurs solo ; aucune compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 (Isolation par espace) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + BDD) | Dépend de la granularité de découpage manuel | Web GUI propre avec espaces isolés compatibles RBAC (ex. Vidéo Resolve vs Code) et bascules par outil | Pile lourde Docker/Node.js + BDD ; pas de repli BM25 automatique par tour dans un espace actif ; délais de maintenance signalés |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Couche 2** (`tools/call`) | `stdio` uniquement (Python `terse-mcp`) | **59,1 %** sur charges GitHub API ; **40 %–80 %+** JSON verbeux ; **22,6 %** coût résultats MCP | Sérialisation sans perte `__terse_dict__` + `__terse_table__` préservant 100 % des champs de plans/marqueurs | Ne replie **pas** les schémas `tools/list` initiaux (`39 780` jetons par tour restent intacts sans réducteur Couche 1) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(auteur)* | Couche 1 + plafond `16KB` + Audit | `stdio` uniquement (Python `>=3.11` stdlib pure, 0 dépendance) | **99,0 %** sur Resolve (`39 780 → 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 → 387`) | 0 dépendance externe et 0 import réseau vérifié AST ; repli BM25 `<0.2ms` + forensique cache `token-autopsy` | **Uniquement `stdio`** (pas de Web GUI, Streamable HTTP ni OAuth) ; exige Python `>=3.11` ; troncature stricte `16KB` plutôt que sérialisation sans perte façon Terse |

*Conseil d'ingénierie :* Comme `timeline.get_items` et `media_analysis` de `davinci-resolve` renvoient des tableaux denses et répétitifs, empiler **`Terse` sous un réducteur Couche 1** (`mcp-diet` ou `mcp-compressor`) permet de ne payer que `387` jetons au départ tout en gardant les longues réponses JSON de timeline compactes et sans perte.

---

## Auto-audit en 60 secondes et guide de décision par scénario

### Mesurer votre configuration Resolve hors ligne en 60 secondes

Avec DaVinci Resolve ouvert localement (afin que le pont MCP réponde à `tools/list`), exécutez ces commandes en lecture seule (`0` appel réseau sortant) :

```bash
# 1. Mesurer le surcoût à froid des schémas tools/list par serveur et par outil
uvx hardfence mcp-audit

# 2. Attribuer les 7 derniers jours de consommation (effondrements du cache vs dumps Couche 2)
uvx hardfence autopsy --days 7

# 3. Optionnel : replier les serveurs stdio locaux dans .mcp.json à 387 jetons par tour
uvx hardfence mcp-diet enable --config .mcp.json
```

### Guide de décision

- **Claude Code / Anthropic API uniquement, zéro middleware :** Activez `defer_loading: true` sur `davinci-resolve` et vos serveurs créatifs secondaires.
- **Resolve local + serveurs d'équipe HTTP/OAuth distants :** Utilisez **Atlassian Labs `mcp-compressor`** (`--shrinkfit` activé pour les grandes requêtes de timeline).
- **Mélange de Resolve et de plugins MCP communautaires non vérifiés :** Utilisez **`mcpproxy-go`** pour le repli BM25 et la quarantaine TPA.
- **Boucles intensives sur `timeline.get_items` / transcriptions sur 30+ tours :** Associez un réducteur Couche 1 à **`Terse`**, ou demandez des plages filtrées via `clip_where` au lieu de vider toute la timeline.
- **Poste local multi-clients (Cursor + Claude Code + Codex) nécessitant un repli `stdio` sans dépendance et le diagnostic de cache :** Utilisez **`hardfence` (`mcp-diet` + `token-autopsy`)**.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `davinci-resolve` consomme-t-il 39 780 jetons (1 075 en moyenne) sur seulement 37 outils ?
Parce que les 37 outils sont des multiplexeurs d'actions (`{action, params}`) qui regroupent ~55+ sous-commandes, contrats de paramètres, notes de version et garde-fous de sécurité dans de longues chaînes `description` en prose. L'outil le plus lourd `timeline` s'étend à lui seul sur `21 677` chars (`6 142` jetons), et le Top 5 représente `17 367` des `39 780` jetons bruts du serveur.

### 2. Si la minification statique réduit `davinci-resolve` de 39 780 à 3 411 jetons (-91,4 %), pourquoi ne pas simplement minifier ?
Parce que la minification statique (`minify_tool_schema()`) supprime les blocs de prose `description` où `davinci-resolve` documente les noms d'`action` valides et les clés `params`. La découverte paresseuse BM25 (`mcp_discover` ou `get_tool_schema`) maintient le coût initial à `387` jetons tout en chargeant la docstring complète non tronquée de `timeline` ou `timeline_item_color` uniquement lorsque vous montez ou étalonnez.

### 3. Pourquoi les sessions DaVinci Resolve dépassent-elles encore les limites de jetons avec le Prompt Caching activé ?
Les longs rendus Deliver, lots `transcribe_audio` ou séances manuelles sur la page Color dépassent couramment le TTL de 5 minutes du Prompt Cache. Une fois le cache expiré — ou si Resolve redémarre et modifie l'état des outils — votre requête suivante repaie le tarif d'écriture cache sur `39 780` jetons (ou `99 331` jetons sur la pile de 5 serveurs sur poste).

### 4. `hardfence mcp-diet` empêche-t-il les exports d'images fixes base64 ou les gros dumps `get_transcript` de saturer le contexte ?
Oui, via un plafond strict : `mcp-diet` impose un garde-fou déterministe de troncature à `16KB` (`16 384 B`) avec indications de pagination sur les résultats `tools/call` surdimensionnés. Toutefois, si vous avez besoin d'une conservation JSON complète à 100 % sans perte pour des tableaux de timeline intermédiaires (`16KB–50KB`), empilez **Terse** ou passez des exports fichiers via `folder_path` au lieu d'images fixes base64 en ligne.

---

## Benchmarks associés et navigation

- **Tableau maître phare :** [Benchmark de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- **Benchmarks NLE et création pairs :** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **Index de la langue :** [Index des benchmarks](../index.md)
