[English](../../en/tools/final-cut-pro.md) | [简体中文](../../zh-CN/tools/final-cut-pro.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Final Cut Pro MCP (`fcp-mcp-server`) : pourquoi 15 outils multiplexés consomment 9 171 jetons

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Sur macOS, **Final Cut Pro MCP (`fcp-mcp-server`)** évite les ponts fragiles par panneau CEP en éditant directement les paquets FCPXML et `.fcpxmld` sur disque, et consolide des dizaines d'opérations dans **15 outils routés par action**. Malgré cette surface compacte, une sonde locale en direct mesure **9 171 jetons bruts par tour** (**611 jetons par outil**) — dont plus de la moitié dans un seul outil.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Métriques principales et contexte du poste de travail

- **Source des données :** **Mesure locale sur poste** (`local_measured`) — capturée via sonde `stdio` locale en direct (`mcp_probe.probe_server` exécutant `uvx fcp-mcp-server`) avec l'estimateur déterministe de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

| Métrique | Valeur | Notes |
| :--- | :---: | :--- |
| **Source des données** | **Mesure locale sur poste** | Capture `tools/list` locale `stdio` en direct |
| **Référence de preuve** | `uvx fcp-mcp-server` | Serveur `stdio` PyPI `fcp-mcp-server` |
| **Outils exposés** | **15** | Multiplexeur à routage d'actions à gros grain |
| **Jetons de schéma bruts par tour** | **9 171 jetons par tour** | Tirés massivement par `edit` (`4 798` jetons) |
| **Moyenne de jetons par outil** | **611 jetons par outil** | Moyenne par outil supérieure à `libtv` (`549`) ou `after-effects` (`390`) |
| **Jetons du schéma minifié** | **6 762** (−26,3 %) | `edit` ne baisse que de `4 798 → 4 596` (−4,2 %) |
| **Jetons repliés (`hardfence mcp-diet`)** | **387 jetons par tour** | Schéma au repos du tour 1 replié dans `mcp_discover` + `mcp_invoke` |
| **Réduction initiale des schémas** | **95,8 %** | `9 171 → 387` jetons par tour |
| **Étiquettes de diagnostic** | `Verbose prose`, `Redundant enums` | Duplication conditionnelle de schémas `allOf` / `if-then` dans `edit` |

Seul, `9 171` jetons paraît modeste à côté de [Premiere Pro MCP](../tools/premiere-pro.md) (`38 042`) ou de [DaVinci Resolve MCP](../tools/davinci-resolve.md) (`39 780`). Sur notre poste de production à 5 serveurs — `davinci-resolve` (`37` / `39 780`), `libtv` (`70` / `38 413`), `chrome-devtools` (`33` / `9 165`), `editroom` (`44` / `8 502`) et `gbrain` (`9` / `3 471`) — **193 outils consomment 99 331 jetons par tour**, repliés par `hardfence mcp-diet` à **387 jetons par tour (-99,6 %)**. L'ajout de `comfy-mcp` (**39 outils ≈ 19 341 jetons par tour**, ou `17 510` sur une sonde locale `v0.10.0`) et de `fcp-mcp-server` (`+9 171` jetons par tour) fait dépasser **127 800 jetons** au tour 1.

---

## Architecture : sécurité orientée fichiers FCPXML et pourquoi le multiplexage échoue sur `edit`

L'examen de l'instantané de schéma de 1 609 lignes de `fcp-mcp-server` met en lumière deux enseignements architecturaux majeurs :

1. **Moteur orienté fichiers FCPXML / `.fcpxmld` + verrouillage `expected_sha256` :** Contrairement à [Premiere Pro MCP](../tools/premiere-pro.md) et [After Effects MCP](../tools/after-effects.md), `fcp-mcp-server` n'injecte pas d'ExtendScript dans une interface active. Chaque écriture produit un **nouveau fichier frère numéroté** (sans jamais modifier sur place), appuyé par `organize.undo` (journal `undone/`) et un cache d'analyse SQLite local (`index.db`, désactivable via `FCP_MCP_INDEX=off`). Presque toute opération `filepath` accepte **`expected_sha256`**, comparant le hachage renvoyé par les écritures et `inspect.analyze_timeline` pour rejeter les modifications sur fichier obsolète. La livraison aller-retour passe par `deliver.push_to_fcp` (exigeant une revue d'aperçu sauf `confirm_unreviewed=true`) et `watch` (`watch_start`/`watch_pull` pour les dépôts XML `Cmd-E`).
2. **Pourquoi 15 outils routeurs consomment encore `9 171` jetons (`edit` = 52,3 %) :** `fcp-mcp-server` regroupe tout en 15 routeurs (`inspect`, `diagnose`, `edit`, `mark`, `generate`, `transcript`, `deliver`, `preview`, `watch`, `index`, `scenes`, `organize`, `find`, `view`, `gen`), mais **`edit` consomme à lui seul `4 798` jetons bruts (`4 596` minifiés) — 52,3 % du serveur**, ne diminuant que de **4,2 %** après minification. `edit` multiplexe **27 actions** dans `action.enum` et embarque un arbre **`allOf` / `if-then`** Draft-07/2020-12 pour 6 actions d'images clés/vitesse (`set_animation_curve`, `set_keyframes`, `delete_keyframes`, `batch_keyframes`, `set_speed_curve`, `reset_speed`). Pire, dans `set_keyframes` comme dans `batch_keyframes`, un `allOf` imbriqué répète 5 branches distinctes `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` avec des règles `interp`/`curve` (`["linear"]`) et `not` identiques, aux côtés de `control_in`/`control_out` de Bézier, de regex de temps rationnel (`^\d+(?:/[1-9]\d*)?s$`) et de `tolerance`. Les minificateurs de descriptions ne peuvent retirer les mots-clés structurels `allOf`/`if`/`then`/`not`.
3. **Vues multimodales, transcription et remplissage génératif :** `view` expose l'UI MCP Apps `_meta.ui.resourceUri: "ui://fcp/timeline"` ; `preview` génère des proxies `burn_in` 720p, des planches contact `phone` et des images de coupe `look` ; `transcript` exécute une transcription locale pour le montage par texte ; `scenes` utilise `PySceneDetect` ou `ffmpeg` ; et `gen` implémente une génération sur devis puis confirmation (`fal`: `kling-2.5`/`wan-2.5` ; `gemini`: `veo-3.1`) encadrée par `quote_id + confirm=true`, `FCP_MCP_GEN_MAX_USD` (`$5` par défaut) et `ffprobe`.

### Top 5 des outils les plus lourds (`fcp-mcp-server`)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Part | Facteur principal du schéma |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4 798** | **4 596** | **52,3 %** | Énumération de 27 actions + arbres conditionnels imbriqués `allOf`/`if-then` d'images clés et courbes de vitesse |
| 2 | `inspect` | **587** | **442** | 6,4 % | 15 actions de lecture + branches `allOf` sur `list_keyframes` et `list_speed_points` |
| 3 | `gen` | **386** | **114** | 4,2 % | Options devis-puis-confirmation et descriptions des modèles `fal`/`gemini` |
| 4 | `organize` | **363** | **124** | 4,0 % | Gestion des paquets, `undo` et descriptions de nettoyage des copies numérotées |
| 5 | `find` | **331** | **113** | 3,6 % | Paramètres de recherche transversale sur plans et transcriptions |

---

## Analyse des coûts Couche 1 (`tools/list`) contre Couche 2 (`tools/call`)

- **Couche 1 (`9 171 → 387` replié, −95,8 %) :** `fcp-mcp-server` démontre que réduire le nombre d'outils ne suffit pas à éviter le gonflement en Couche 1 lorsqu'un multiplexeur embarque des arbres conditionnels `allOf`/`if-then`. `hardfence mcp-diet` abaisse le coût au repos du tour 1 de `9 171 → 387` jetons. **Mise en garde honnête à l'exécution :** dès qu'un agent appelle `mcp_discover("edit")`, ce tour reçoit à la demande le **schéma minifié de `4 596` jetons** de `edit`, car son schéma conditionnel ne peut être compressé davantage.
- **Couche 2 (`tools/call`) :** `view.view_timeline` (pistes, marqueurs, mots en cache, pellicules), `inspect` (`list_clips`, `list_keyframes`), les images en ligne de `preview` et les tableaux de `transcript` font rapidement enfler l'historique. Empiler **Terse** compresse sans perte les JSON répétitifs de `list_clips`, complétant le garde-fou de troncature `16KB` de `hardfence`.

---

## Comparaison de 6 solutions de réduction des jetons MCP

| Solution | Couche principale | Transports / Clients | Mécanisme et économies | Atouts | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 | API Claude et Claude Code uniquement | Regex/BM25 côté serveur ; **~85 %** d'économies initiales | Zéro proxy local ; préserve le préfixe cache Claude | Verrouillé sur Anthropic ; indisponible sur Cursor/Codex/Antigravity ; aucune compression Couche 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Couche 1 | Tout MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Noyau Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit` ; **70 %–97 %** d'économies | HTTP/SSE/OAuth distants + `stdio` ; compression réglable | Binaires compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité | Tout MCP (`stdio`, HTTP, SSE) | Démon Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Quarantaine TPA et scans SARIF ; passe les limites 40/128 | Démon/Web UI lourd pour monteurs FCP solo sur macOS ; aucune compression JSON sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolation Couche 1 | Tout MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BDD + découpage namespace/workspace Web GUI | Séparation visuelle des piles « Montage FCP » vs « Codage » | Aucun repli automatique par tour dans un espace actif ; délais de maintenance amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Couche 2** | Tout client `stdio` | JSON structurel sans perte (`__terse_dict__` + `__terse_table__`) ; **59,1 %** GitHub / **40 %–80 %+** JSON verbeux | Réduit sans perte les tableaux `inspect.list_clips` et `transcript` | **0 %** de réduction Couche 1 (ne réduit pas les `4 798` jetons de `edit`) ; exige un réducteur Couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *auteur*) | Couche 1 + Plafond `16KB` + Audit | Tout client `stdio` | Python >=3.11 stdlib pure BM25 `<0.2ms` (`387` jetons par tour) + garde-fou `16KB` (`16 384 B`) + `token-autopsy` ; **95,8 %** sur FCP (**99,6 %** 5 serveurs) | Zéro dépendance externe ; 0 import réseau vérifié AST ; associe repli et forensique cache | **Uniquement `stdio`** (pas de Web UI, HTTP ni OAuth) ; exige **Python >=3.11** ; troncature stricte `16KB` plutôt que sérialisation sans perte |

---

## Auto-audit en 60 secondes et matrice de décision

```bash
# 1. Mesurer le poids actif des schémas MCP hors ligne (zéro appel réseau)
uvx hardfence mcp-audit

# 2. Inspecter 7 jours de journaux d'agent pour les effondrements de cache et gros dumps timeline
uvx hardfence autopsy --days 7
```

| Workflow Final Cut Pro | Configuration recommandée | Pourquoi |
| :--- | :--- | :--- |
| **Claude Code uniquement + FCP solo** | Anthropic `defer_loading: true` | Diffère `edit` jusqu'aux tours de montage sans aucun proxy local |
| **Poste macOS multi-serveurs (`FCP` + `Resolve` + `AE` + `ComfyUI`)** | `hardfence mcp-diet` (`387` jetons par tour) | Supprime la référence à `100k+` du tour 1 sur tous les serveurs `stdio` locaux |
| **Longues timelines documentaires (`list_clips` + `transcript`)** | Réducteur Couche 1 + **Terse** empilé | Coupe les schémas du tour 1 et compresse sans perte le JSON répétitif de plans |
| **Équipes combinant MCP HTTP/OAuth distants ou règles TPA** | `mcp-compressor` ou `mcpproxy-go` | Streamable HTTP/OAuth natif ou quarantaine TPA |

---

## Foire aux questions (FAQ)

### 1. Pourquoi `fcp-mcp-server` consomme-t-il 9 171 jetons avec seulement 15 outils ?
Parce que **`edit` consomme à lui seul 4 798 jetons bruts (52,3 % du serveur)**, en multiplexant 27 actions sous des blocs de validation imbriqués Draft-07/2020-12 `allOf` / `if-then`.

### 2. Pourquoi la minification de schéma n'a-t-elle réduit `edit` que de 4,2 % (4 798 → 4 596) ?
Les minificateurs retirent la prose `description`, alors que la masse de `edit` vient des mots-clés structurels `allOf`/`if`/`then`/`not`, des regex de temps rationnel et de 5 branches de propriétés dupliquées dans `set_keyframes` comme dans `batch_keyframes`.

### 3. Final Cut Pro doit-il être ouvert pour `uvx hardfence mcp-audit` ?
Non. `fcp-mcp-server` est un serveur orienté fichiers FCPXML / `.fcpxmld`, il répond donc immédiatement aux sondes `tools/list` même lorsque l'interface graphique de FCP est fermée.

### 4. Que se passe-t-il lorsque `mcp-diet` découvre `edit` pendant un tour de montage ?
Les tours hors montage restent à `387` jetons au total. Lorsqu'un agent appelle `mcp_discover("edit")`, `mcp-diet` sert à la demande le schéma minifié de `4 596` jetons de `edit` pour ce tour.

---

## Benchmarks associés et navigation

- **Benchmark phare :** [Benchmark général de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- **Outils de post-production pairs :** [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Répertoire complet :** [Index des benchmarks](../index.md)
