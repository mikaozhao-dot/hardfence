[English](../../en/tools/after-effects.md) | [简体中文](../../zh-CN/tools/after-effects.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Adobe After Effects MCP : 57 outils, 22 250 jetons et pourquoi les schémas d'images clés résistent à la minification

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Automatiser **Adobe After Effects** via le Model Context Protocol (MCP) permet à un agent IA de créer des compositions, lier des modèles pilotés par données, sculpter des courbes d'accélération de Bézier et lancer des rendus `aerender` sans interface. Pourtant, After Effects expose l'un des schémas structurels les plus denses de l'outillage créatif : sur 57 outils, `after-effects-mcp@1.13.0` consomme **22 250 jetons par tour** — et retirer la prose le réduit à peine.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Métriques principales et contexte du poste de travail

- **Source des données :** **Mesure locale sur poste** (`local_measured`) — capturée via sonde `stdio` locale en direct (`mcp_probe.probe_server` exécutant `npx -y after-effects-mcp@1.13.0`) avec l'estimateur déterministe de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

| Métrique | Valeur | Notes |
| :--- | :---: | :--- |
| **Source des données** | **Mesure locale sur poste** | Capture `tools/list` locale `stdio` en direct |
| **Référence de preuve** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) |
| **Outils exposés** | **57** | À comparer à `Dakkshin/after-effects-mcp` (1 003★) : 13 définitions `server.tool()` dans `src/index.ts` |
| **Jetons de schéma bruts par tour** | **22 250 jetons par tour** | Dépasse le plafond de 40 outils de Cursor |
| **Moyenne de jetons par outil** | **390 jetons par outil** | Tirée par les schémas de Bézier, d'audio et de modèles |
| **Jetons du schéma minifié** | **16 355** (−26,5 %) | Les schémas `keyframeOptions` résistent à la suppression des descriptions |
| **Jetons repliés (`hardfence mcp-diet`)** | **387 jetons par tour** | Consolidés en `mcp_discover` + `mcp_invoke` |
| **Réduction initiale des schémas** | **98,3 %** | `22 250 → 387` jetons par tour |
| **Étiquettes de diagnostic** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Unions `keyframeOptions` répliquées et spécifications de liaison de modèles |

Sur notre poste de production de référence à 5 serveurs — `davinci-resolve` (`37` outils / `39 780` jetons par tour), `libtv` (`70` outils / `38 413` jetons par tour), `chrome-devtools` (`33` outils / `9 165` jetons par tour), `editroom` (`44` outils / `8 502` jetons par tour) et `gbrain` (`9` outils / `3 471` jetons par tour) — ces **193 outils consomment 99 331 jetons par tour**, repliés par `hardfence mcp-diet` à **387 jetons par tour (-99,6 %)**. L'ajout de `comfy-mcp` (**39 outils ≈ 19 341 jetons par tour**, ou `17 510` sur une sonde locale `v0.10.0`) et d'`after-effects` (`+22 250` jetons par tour) fait dépasser **140 000 jetons** au tour 1.

---

## Architecture et pourquoi `22 250 → 16 355` heurte un mur de minification

L'inspection de l'instantané de schéma de 3 024 lignes de `after-effects-mcp@1.13.0` révèle son architecture IPC et pourquoi la minification de prose cale :

1. **Panneau CEP Bridge + dossier de pont partagé + file `aerender` :** `check-bridge` vérifie le panneau AE MCP Bridge et un *dossier de pont partagé* pour l'IPC ExtendScript basé sur fichiers. `execute-script` exécute du code ExtendScript arbitraire (`app`, `app.project`) dans `app.beginUndoGroup`, tandis que `run-script` et `get-results` assurent l'inspection en lecture seule. Pour le rendu, `start-render` bloque l'interface d'After Effects, alors que `render-aerender` enregistre le `.aep` (`saveFirst: true`) et lance un worker `aerender` sans interface suivi par PID via `render-status`.
2. **Pourquoi `keyframeOptions` résiste à la minification (−26,5 % au total, <15 % sur les outils d'images clés) :** `set-effect-property` (`1 303 → 1 115`, **−14,4 %**) et `set-effect-keyframe` (`1 261 → 1 074`, **−14,8 %**) embarquent des schémas **`keyframeOptions`** de Bézier temporels et spatiaux imbriqués : `easyEase`, `easyEaseInfluence` (`0.1–100`), `interpolationIn`/`interpolationOut` (`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier` et les unions **`anyOf`** `easeIn`/`easeOut` (objet unique `{speed, influence}` ou tableau par dimension `[{speed, influence}]`). Les mots-clés structurels JSON Schema et bornes numériques ne peuvent pas être retirés par les minificateurs de descriptions. `animate-to-audio` (`1 634` / `1 108`) et `animate-from-data` (`1 592` / `1 114`) répliquent `keyframeOptions` avec des options de normalisation (`outputMin`, `outputMax`, `curve`, `smoothingWindow`, `peakDecaySeconds`). Comme [Premiere Pro MCP](../tools/premiere-pro.md), `analyze-audio-waveform` et `animate-to-audio` lisent le WAV nativement et appellent `ffmpeg` (`AE_FFMPEG_PATH`) pour les pistes MP3/M4A/AAC ou vidéo.
3. **Liaison de données sur 500 lignes et divergence des paquets :** `populate-template` (`1 355` / `582`) lie jusqu'à `500` `rows` à travers des précompositions imbriquées via des tableaux `path` récursifs et partage la détection automatique arabe/RTL (`direction: auto|rtl|ltr`) avec `create-text-layer` et `localize-comp` (`819` bruts). Notez la scission d'écosystème : `Dakkshin/after-effects-mcp` (1 003★ sur GitHub) définit **13** entrées `server.tool()` dans `src/index.ts`, alors que le paquet npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) expose **57** outils.

### Top 5 des outils les plus lourds (`after-effects-mcp@1.13.0`)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Baisse | Facteur structurel |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1 634** | **1 108** | −32,2 % | Paramètres bandes/lissage audio + `keyframeOptions` répliqué |
| 2 | `animate-from-data` | **1 592** | **1 114** | −30,0 % | Normalisation de tableaux de données + union `anyOf` `keyframeOptions` |
| 3 | `populate-template` | **1 355** | **582** | −57,0 % | Liaisons `path` de précomp récursives, lots de 500 lignes, options RTL |
| 4 | `set-effect-property` | **1 303** | **1 115** | **−14,4 %** | Arbre `keyframeOptions` de Bézier temporel et spatial |
| 5 | `set-effect-keyframe` | **1 261** | **1 074** | **−14,8 %** | Même `keyframeOptions` + spécifications `matchName` d'effets |

---

## Analyse des coûts Couche 1 (`tools/list`) contre Couche 2 (`tools/call`)

- **Couche 1 (`22 250 → 16 355` minifiés) :** Comme la minification bute sur un plancher de `16 355` jetons, seule la découverte paresseuse élimine le gaspillage au tour 1. `hardfence mcp-diet` replie les 57 outils en **`387` jetons par tour (−98,3 %)**, ne chargeant `set-effect-property` (`1 115` minifiés) que lorsque `mcp_discover` le demande — évitant des pénalités d'écriture cache de `22 250` jetons (ou `100k+`) dès que les prévisualisations RAM ou rendus `aerender` dépassent les 5 minutes de TTL du cache.
- **Couche 2 (`tools/call`) :** AE subit un double gonflement à l'exécution : de vastes JSON DOM/effets (`list-available-effects` par défaut à `maxResults: 5000`, plafond `20000` ; `list-project-items` jusqu'à `2000` ; `list-layer-effects` `maxDepth: 8` ; `inspect-layer` jusqu'à `500` images clés par propriété) ainsi que des injections d'images multimodales (`see-frame` jusqu'à `4096px`, `contact-sheet` jusqu'à `64` images, cartes de différence `match-reference`).

---

## Comparaison de 6 solutions de réduction des jetons MCP

| Solution | Couche principale | Transports / Clients | Mécanisme et économies | Atouts | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 | API Claude et Claude Code uniquement | Regex/BM25 côté serveur ; **~85 %** d'économies initiales | Zéro proxy local ; préserve le préfixe cache Claude | Verrouillé sur Anthropic ; indisponible dans Cursor/Codex/Antigravity ; aucune compression Couche 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Couche 1 | Tout MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Noyau Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit` ; **70 %–97 %** d'économies | HTTP/SSE/OAuth distants + `stdio` ; compression réglable | Binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité | Tout MCP (`stdio`, HTTP, SSE) | Démon Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Quarantaine TPA et scans SARIF ; passe les limites 40/128 | Démon/Web UI lourd pour motion designers solo ; aucune compression JSON sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolation Couche 1 | Tout MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BDD + découpage namespace/workspace Web GUI | Séparation visuelle des piles « Motion » vs « Dev » | Aucun repli automatique par tour dans un espace actif ; délais de maintenance amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Couche 2** | Tout client `stdio` | JSON structurel sans perte (`__terse_dict__` + `__terse_table__`) ; **59,1 %** GitHub / **40 %–80 %+** JSON verbeux | Réduit sans perte les tableaux JSON `list-available-effects` et `inspect-comp` | **0 %** de réduction Couche 1 ; ajoute un petit amorçage ; exige un réducteur Couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *auteur*) | Couche 1 + Plafond `16KB` + Audit | Tout client `stdio` | Python >=3.11 stdlib pure BM25 `<0.2ms` (`387` jetons par tour) + garde-fou `16KB` (`16 384 B`) + `token-autopsy` ; **98,3 %** sur AE (**99,6 %** 5 serveurs) | Zéro dépendance externe ; 0 import réseau vérifié AST ; associe repli et forensique cache | **Uniquement `stdio`** (pas de Web UI, HTTP ni OAuth) ; exige **Python >=3.11** ; troncature stricte `16KB` plutôt que sérialisation sans perte |

---

## Auto-audit en 60 secondes et matrice de décision

```bash
# 1. Auditer les schémas stdio en direct hors ligne (laissez After Effects + le panneau Bridge ouverts)
uvx hardfence mcp-audit

# 2. Inspecter 7 jours de journaux d'agent pour les effondrements de cache et réponses surdimensionnées
uvx hardfence autopsy --days 7
```

| Workflow After Effects | Configuration recommandée | Pourquoi |
| :--- | :--- | :--- |
| **Claude Code uniquement + serveur léger `Dakkshin` à 13 outils** | Anthropic `defer_loading: true` | Aucun middleware local nécessaire |
| **Poste motion multi-clients (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` jetons par tour) | Repli `stdio` sans dépendance sur tous les serveurs créatifs + plafond `16KB` |
| **Inspection JSON intensive `populate-template` / `inspect-comp`** | Réducteur Couche 1 + **Terse** empilé | Coupe la taxe `keyframeOptions` du tour 1 et compresse les tableaux JSON sans perte |
| **HTTP/OAuth distant ou plugins communautaires non fiables** | `mcp-compressor` ou `mcpproxy-go` | Transport d'authentification distant ou quarantaine TPA |

---

## Foire aux questions (FAQ)

### 1. Pourquoi la minification ne réduit-elle `after-effects-mcp@1.13.0` que de 26,5 % (22 250 → 16 355) ?
Des outils comme `set-effect-property` (`1 303 → 1 115`, −14,4 %) et `set-effect-keyframe` (`1 261 → 1 074`, −14,8 %) portent des schémas JSON structurels denses `keyframeOptions` (unions `anyOf` scalaire contre tableau, tangentes spatiales, bornes numériques) que les minificateurs de prose ne peuvent retirer.

### 2. Pourquoi certains benchmarks citent-ils 13 outils pour After Effects MCP au lieu de 57 ?
`Dakkshin/after-effects-mcp` (1 003★ sur GitHub) définit **13** entrées `server.tool()` dans `src/index.ts`, tandis que le paquet npm publié `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) sondé ici expose **57** outils (`22 250` jetons bruts).

### 3. La troncature `16KB` de `hardfence` casse-t-elle `list-available-effects` ?
Les sorties dépassant `16 384` octets sont tronquées proprement avec des indications de pagination afin qu'un appel imprudent `maxResults: 5000` ne fasse pas exploser le contexte. Gardez `maxResults` modéré (`50`–`100`) ou empilez **Terse** pour un JSON compact sans perte.

### 4. Les agents doivent-ils appeler `start-render` ou `render-aerender` ?
Préférez `render-aerender` : il lance un processus `aerender` sans interface en arrière-plan sur le `.aep` enregistré et permet à `render-status` de suivre la progression sans bloquer l'interface d'After Effects ni le panneau CEP Bridge.

---

## Benchmarks associés et navigation

- **Benchmark phare :** [Benchmark général de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- **Outils de post-production pairs :** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **Répertoire complet :** [Index des benchmarks](../index.md)
