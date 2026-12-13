[English](../../en/tools/premiere-pro.md) | [简体中文](../../zh-CN/tools/premiere-pro.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Adobe Premiere Pro MCP : 283 outils, 38 042 jetons et le piège du mode recherche

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Connecter un agent IA à **Adobe Premiere Pro** via le Model Context Protocol (MCP) transforme l'assemblage de timeline, le rognage de plans, le ducking audio et les habillages texte `.mogrt` en appels d'outils déterministes. Pourtant, basculer `hetpatel-11/Adobe_Premiere_Pro_MCP` en mode complet dans une véritable pile de post-production consomme les budgets de contexte du tour 1 presque instantanément.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Métriques principales et contexte du poste de travail

- **Source des données :** **Mesure locale sur poste** (`local_measured`) — capturée via sonde `stdio` locale en direct (`mcp_probe.probe_server` exécutant `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`) avec l'estimateur déterministe de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

| Métrique | Valeur | Notes |
| :--- | :---: | :--- |
| **Source des données** | **Mesure locale sur poste** | Capture `tools/list` locale `stdio` en direct |
| **Référence de preuve** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP` (mode `full`) |
| **Outils exposés (mode `full`)** | **283** | Le mode recherche par défaut expose **5** méta-outils (**839** jetons bruts) |
| **Jetons de schéma bruts par tour** | **38 042 jetons par tour** | Injectés dans le contexte système à chaque tour en mode `full` |
| **Moyenne de jetons par outil** | **134 jetons par outil** | Tirée vers le bas par 168 ébauches d'opérations minimales |
| **Jetons du schéma minifié** | **29 280** (−23,0 %) | Les tableaux structurels et énumérations survivent au retrait de la prose |
| **Jetons repliés (`hardfence mcp-diet`)** | **387 jetons par tour** | Micronoyau fixe à 2 outils (`mcp_discover` + `mcp_invoke`) |
| **Réduction initiale des schémas** | **99,0 %** | `38 042 → 387` jetons par tour |
| **Étiquettes de diagnostic** | `Deep schemas`, `Redundant enums`, `Metadata noise` | Constructeurs de spots composites + options transition/MOGRT |

Premiere Pro tourne rarement isolément. Sur notre poste de production de référence à 5 serveurs — `davinci-resolve` (`37` outils / `39 780` jetons par tour), `libtv` (`70` outils / `38 413` jetons par tour), `chrome-devtools` (`33` outils / `9 165` jetons par tour), `editroom` (`44` outils / `8 502` jetons par tour) et `gbrain` (`9` outils / `3 471` jetons par tour) — ces **193 outils consomment 99 331 jetons par tour**, repliés par `hardfence mcp-diet` à **387 jetons par tour (-99,6 %)**. L'ajout de `comfy-mcp` (**39 outils ≈ 19 341 jetons par tour**, ou `17 510` sur une sonde locale `v0.10.0`) et de Premiere Pro en mode `full` (`+38 042` jetons par tour) propulse le surcoût initial au-delà de **156 000 jetons**.

---

## Audit d'architecture et de schémas : 283 outils, 168 ébauches et IPC CEP

À `134` jetons par outil, `adobe-premiere-pro-mcp` paraît sobre face à `davinci-resolve` (`37` outils, `39 780` jetons, `1 075` en moyenne) ou `after-effects` (`390` en moyenne).
L'instantané `tools/list` de 5 924 lignes montre pourquoi cette moyenne est trompeuse :

1. **Signal de vie du panneau CEP + IPC ExtendScript par fichiers :** `verify_premiere_connection` lance ou détecte Premiere Pro et attend le battement du pont MCP du **panneau CEP**. Les mutations individuelles passent par un aller-retour IPC sur fichiers vers ExtendScript — c'est pourquoi `add_to_timeline_batch` (`578` bruts / `232` minifiés) précise explicitement qu'il est *~50x plus rapide car il boucle dans une seule passe ExtendScript au lieu d'un aller-retour fichier par plan*, et pourquoi `apply_audio_effect_to_all_clips` applique un effet audio à tous les plans de la séquence active en un seul appel ExtendScript.
2. **Façade de recherche intégrée contre dépassement du mode `full` :** Même en `PREMIERE_MCP_TOOLSET=full` (`283` outils, `38 042` jetons), les outils #1–#3 constituent une couche intégrée de découverte paresseuse : `search_tools` (BM25 + regex insensible à la casse sur le nom, la description, la catégorie et les noms d'arguments), `get_tool_schema` et `invoke_tool`. Le mode recherche par défaut expose **5 méta-outils (`839` jetons bruts)** pour rester sous le plafond de 40 outils de Cursor et la limite de 128 fonctions d'OpenAI. Activer le mode `full` expose **283 outils**, dépassant la limite de Cursor de **>7×** et celle d'OpenAI de **>2,2×**.
3. **168 ébauches minimales masquant de lourds constructeurs de spots :** Exactement **168 des 283 outils** sont des ébauches minimales préfixées par `"Premiere Pro expanded operation: ..."` avec `"additionalProperties": {}` (ex. `set_uniform_scale`, `freeze_frame`, `nest_clips`, `consolidate_and_transfer`), abaissant la moyenne alors que les constructeurs composites enflent.
4. **Contournements ExtendScript inscrits dans le schéma :**
   - **Contournement `ffmpeg` pour `detect_silence` :** L'API ExtendScript de Premiere ne dispose d'aucune lecture de niveau audio ou RMS (les outils audio ne font qu'écrire le gain, sans jamais lire les vumètres). Ainsi `detect_silence` appelle localement `ffmpeg` via `child_process` (`silencedetect`), puis découpe avec `split_clip`, `ripple_delete` ou `razor_timeline_at_time`.
   - **Habillages `.mogrt` obligatoires :** `add_text_overlay` (`601` bruts / `422` minifiés) note que Premiere ne peut pas créer de titres à partir de texte brut seul — un `.mogrt` (`mogrtPath`) est obligatoire, pilotant les emplacements `AE.ADBE Text` (`text`–`text4`).

### Top 5 des outils les plus lourds (`PREMIERE_MCP_TOOLSET=full`)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Pourquoi il est lourd |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1 272** | **873** | Tableaux `clipPlan` imbriqués, emplacements MOGRT, énumérations de transitions, `applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1 140** | **732** | Plan de timeline multi-ressources, rythme, configuration audio et titres |
| 3 | `add_text_overlay` | **601** | **422** | `mogrtPath` obligatoire, 4 emplacements texte, paramètres de placement et de minutage |
| 4 | `add_to_timeline_batch` | **578** | **232** | Tableau de plans en lot pour exécution ExtendScript en une seule passe |
| 5 | `setup_ducking` | **500** | **334** | Encapsule `add_audio_keyframes` avec 4 images clés par entrée `duckingWindows` |

---

## Analyse des coûts Couche 1 (`tools/list`) contre Couche 2 (`tools/call`)

- **Couche 1 (`38 042` bruts / `29 280` minifiés) :** La minification de la prose ne retire que **−23,0 %**. Bien que le mode recherche par défaut à 5 outils réduise Premiere seul à `839` jetons, les postes multi-serveurs exécutant Resolve (`39 780`), After Effects (`22 250`) ou LibTV (`38 413`) empilent des façades de découverte séparées s'ils ne sont pas unifiés. `hardfence mcp-diet` replie **tous** les serveurs `stdio` locaux configurés dans un unique micronoyau à **387 jetons par tour** (`mcp_discover` + `mcp_invoke`), supprimant les pénalités de cache manqué de `100k+` jetons lorsque les rendus Media Encoder dépassent le TTL de 5 minutes ou qu'un panneau CEP redémarre.
- **Couche 2 (`tools/call`) :** `list_project_items` (`includeBins: true, includeMetadata: true`), `list_sequence_tracks` (chaque GUID de plan et propriété d'effet) et les tableaux de retour par plan de `apply_audio_effect_to_all_clips` sont rejoués à chaque tour suivant dans l'historique.

---

## Comparaison de 6 solutions de réduction des jetons MCP

| Solution | Couche principale | Transports / Clients | Mécanisme et économies | Atouts | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 | API Claude et Claude Code uniquement | Regex/BM25 côté serveur ; **~85 %** d'économies initiales | Zéro middleware local ; préserve le cache Claude | Verrouillé sur Anthropic ; indisponible sur Cursor/Codex/Antigravity ; aucune compression Couche 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Couche 1 | Tout MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Noyau Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit` ; **70 %–97 %** d'économies | Gère HTTP/SSE/OAuth distants + `stdio` ; compression réglable | Binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation de session |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité | Tout MCP (`stdio`, HTTP, SSE) | Démon Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Quarantaine TPA et scans SARIF ; contourne les plafonds 40/128 | Cycle de vie démon/Web UI lourd pour monteurs solo ; aucune compression JSON sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolation Couche 1 | Tout MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BDD + découpage namespace/workspace Web GUI | Séparation GUI propre entre profils « Vidéo » et « Codage » | Pas de repli automatique par tour dans un espace actif ; délais de maintenance amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Couche 2** | Tout client `stdio` | JSON structurel sans perte (`__terse_dict__` + `__terse_table__`) ; **59,1 %** GitHub / **40 %–80 %+** JSON verbeux | Réduit sans perte `list_project_items` et tableaux de pistes ; s'empile proprement | **0 %** de réduction de schémas Couche 1 ; ajoute un amorçage ; nécessite un réducteur Couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *auteur*) | Couche 1 + Plafond `16KB` + Audit | Tout client `stdio` | Python >=3.11 stdlib pure BM25 `<0.2ms` (`387` jetons par tour) + garde-fou `16KB` (`16 384 B`) + `token-autopsy` ; **99,0 %** sur PR (**99,6 %** 5 serveurs) | Zéro dépendance externe ; 0 appel réseau vérifié AST ; associe repli et forensique cache | **Uniquement `stdio`** (pas de Web UI, HTTP ni OAuth) ; exige **Python >=3.11** ; troncature stricte `16KB` plutôt que compression JSON sans perte |

---

## Auto-audit en 60 secondes et matrice de décision

```bash
# 1. Mesurer les schémas à froid hors ligne (laissez Premiere Pro + le panneau CEP ouverts)
uvx hardfence mcp-audit

# 2. Inspecter 7 jours de journaux d'agent pour les effondrements de cache et réponses géantes
uvx hardfence autopsy --days 7
```

| Workflow Premiere Pro | Configuration recommandée | Pourquoi |
| :--- | :--- | :--- |
| **Claude Code uniquement, serveur Premiere solo** | Mode recherche Premiere (`839` jetons) ou Anthropic `defer_loading` | Zéro proxy supplémentaire ; bien en dessous des limites d'outils |
| **Pile NLE multi-serveurs (`PR` + `AE` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` jetons par tour) ou `mcp-compressor` | Replie tous les serveurs `stdio` locaux en un seul micronoyau |
| **Gros dumps JSON de chutiers et pistes sur de longs montages** | Réducteur Couche 1 + **Terse** empilé | Coupe les schémas du tour 1 et compresse sans perte les tableaux de plans/pistes |
| **MCP HTTP/OAuth distants ou plugins non fiables** | `mcp-compressor` ou `mcpproxy-go` | Transport HTTP/OAuth natif ou quarantaine TPA |

---

## Foire aux questions (FAQ)

### 1. Pourquoi Premiere Pro MCP affiche-t-il une moyenne de 134 jetons par outil tout en coûtant 38 042 jetons ?
Parce que **168 des 283 outils** en mode `full` sont des ébauches minimales `"Premiere Pro expanded operation: ..."` dotées de schémas vides `additionalProperties: {}`. Elles tirent la moyenne vers le bas tandis que les constructeurs composites (`build_brand_spot_from_mogrt_and_assets` à `1 272` jetons, `assemble_product_spot` à `1 140` jetons) poussent le catalogue à `38 042` jetons et dépassent les limites de Cursor (40) et d'OpenAI (128).

### 2. Pourquoi utiliser `mcp-diet` (387 jetons) si Premiere Pro dispose déjà d'un mode recherche à 5 outils (839 jetons) ?
Le mode recherche intégré aide lorsque Premiere fonctionne seul. Sur des postes multi-serveurs exécutant `davinci-resolve` (`39 780`), `after-effects` (`22 250`) et `libtv` (`38 413`), les façades de recherche séparées par serveur multiplient les méta-outils. `mcp-diet` unifie tous les serveurs `stdio` locaux derrière une interface partagée unique à `387` jetons.

### 3. Pourquoi `detect_silence` appelle-t-il `ffmpeg` au lieu de lire les vumètres audio de Premiere ?
L'API ExtendScript de Premiere Pro écrit uniquement les niveaux audio (`adjust_audio_levels`, `setup_ducking`) et n'expose aucune API de lecture RMS/niveau. `detect_silence` exécute donc `ffmpeg` localement (`silencedetect`) puis découpe via les commandes de timeline ExtendScript.

### 4. `mcp-audit` peut-il mesurer Premiere Pro MCP sans téléverser de données de projet ?
Oui. Laissez Premiere Pro et son panneau CEP ouverts afin que le serveur `stdio` local expose son catalogue complet, puis exécutez `uvx hardfence mcp-audit` — stdlib Python pure, zéro dépendance externe, zéro appel réseau.

---

## Benchmarks associés et navigation

- **Benchmark phare :** [Benchmark général de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- **Outils de post-production pairs :** [Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **Répertoire complet :** [Index des benchmarks](../index.md)
