[English](../../en/tools/editroom.md) | [简体中文](../../zh-CN/tools/editroom.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons EditRoom MCP : 44 outils, prolifération de paramètres plats et repli à 95,4 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


À première vue, **EditRoom MCP** paraît trompeusement léger par rapport aux ponts de post-production monolithiques comme DaVinci Resolve MCP. Ses descriptions ne mesurent en moyenne que 167 chars et ses définitions locales ne portent aucun bruit de métadonnées `$schema`, `title`, `outputSchema` ou `annotations`. Pourtant, une sonde locale sur EditRoom montre que ses **44 outils consomment 8 502 jetons par tour** — et la minification statique de schéma via `minify_tool_schema()` n'en retire que **20,1 %** (`6 792` jetons sur `8 502` bruts).

Pourquoi un serveur NLE aussi concis résiste-t-il à la minification statique ? EditRoom répartit sa surface d'édition sur 44 points d'accès dédiés dotés de larges listes de paramètres plats (`set_transform` regroupe à lui seul 24 propriétés) et fonctionne aux côtés de serveurs créatifs plus lourds en production quotidienne. Comprendre cette empreinte — ainsi que les dumps Couche 2 de timeline et de grilles d'images — explique pourquoi le repli paresseux BM25 surpasse la suppression de prose sur les schémas NLE plats.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Provenance des mesures et métriques principales

| Métrique | Valeur | Notes |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** (`local_measured`) | Mesuré directement depuis les définitions MCP locales du poste |
| **Référence de preuve** | `Cache MCP du poste Antigravity (~/.gemini/antigravity/mcp/editroom/*.json, 44 définitions en cache)` | Formule : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Outils exposés** | **44** | Médiathèque, timeline, transformation/effets/couleur/sous-titres, export |
| **Coût brut du schéma (Couche 1)** | **8 502 jetons par tour** | Injecté dans le préfixe système à chaque tour |
| **Moyenne de jetons par outil** | **193 jetons par outil** | Moyenne modérée multipliée par la prolifération sur 44 outils |
| **Coût du schéma minifié (sur `8 502` bruts)** | **6 792 jetons par tour** (`-20,1 %`) | `minify_tool_schema()` n'économise que 1 710 jetons |
| **Coût replié (`hardfence mcp-diet`)** | **387 jetons par tour** (`-95,4 %`) | Micronoyau fixe `mcp_discover` + `mcp_invoke` |
| **Étiquettes de diagnostic** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | Tirées par les larges surfaces de paramètres et les 44 outils |

### Contexte multi-serveurs sur poste (la référence résidente à 5 serveurs)

EditRoom fonctionne rarement isolément. Sur notre poste de production vidéo macOS quotidien, il s'inscrit dans une pile résidente de 5 serveurs :

| Serveur MCP | Rôle dans la pile | Outils | Jetons bruts par tour | Moy. par outil |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Timeline DaVinci Resolve, Color, Media Pool, Deliver | 37 | 39 780 | 1 075 |
| `libtv` | Storyboard génératif, canevas nodal, vidéo/image asynchrone | 70 | 38 413 | 549 |
| `chrome-devtools` | Inspection navigateur, débogage DOM/CSS, publication | 33 | 9 165 | 278 |
| **`editroom`** | **Assemblage NLE rapide, sous-titres, audio, export** | **44** | **8 502** | **193** |
| `gbrain` | Base de connaissances projet persistante et mémoire de scripts | 9 | 3 471 | 386 |
| **Total résident 5 serveurs** | **Référence quotidienne standard du poste** | **193** | **99 331** | **515** |
| **Replié (`hardfence mcp-diet`)** | **Micronoyau à 2 outils pour les 5 serveurs** | **2** | **387** | **-99,6 %** |

L'ajout de `comfy-mcp` local (**39 outils ≈ 19 341 jetons par tour** en référence verrouillée ; la sonde directe `comfy_mcp` v0.10.0 mesure `17 510` jetons bruts) porte la pile créative à 6 serveurs à **232 outils** et **118 672 jetons par tour (>118 000)** avant le début du tour 1.

---

## Décomposition d'architecture : 44 outils et pourquoi la minification ne gagne que 20,1 %

EditRoom répartit ses 44 outils en quatre groupes fonctionnels :

1. **Médiathèque, recherche et inspection IA (8) :** `import_media`, `download_media`, `list_media`, `analyze_media`, `look_at_media`, `note_media`, `search_media`, `get_transcript`.
2. **Opérations sur timeline et plans (13) :** `add_clip`, `add_solid`, `add_title`, `add_track`, `delete_clips`, `detach_audio`, `duplicate_clip`, `freeze_frame`, `move_clip`, `reverse_clip`, `split_clip`, `trim_clip`, `auto_edit`.
3. **Transformation, effets, couleur, audio et sous-titres (12) :** `list_looks`, `set_audio`, `set_captions`, `set_effects`, `set_grade`, `set_solid_color`, `set_speed`, `set_speed_ramp`, `set_title_style`, `set_transform`, `set_transition`, `set_track`.
4. **Projet, séquence, marqueurs, lecture et export (11) :** `get_project`, `save_project`, `history`, `set_sequence`, `set_in_out`, `set_marker`, `delete_markers`, `playback`, `get_frame`, `export`, `export_status`.

Contrairement à [`davinci-resolve`](../tools/davinci-resolve.md) — qui canalise 55+ actions via des multiplexeurs `{action, params}` et intègre des manuels de 21 000 chars dans les descriptions — EditRoom attribue à chaque action un point d'accès dédié avec des arguments plats. Cela crée un **plancher dur de minification statique** : il n'y a aucune métadonnée Pydantic (`title`, `outputSchema`, `annotations`) à supprimer, et les larges listes de paramètres (`set_transform` 24 props, `set_title_style` 16 props, `export` 12 props, `set_grade` 12 props) ne peuvent être raccourcies sans casser le schéma.

### Top 5 des outils les plus lourds dans EditRoom MCP

| Rang | Nom de l'outil | Bruts | Minifiés | Baisse | Structure du schéma et des paramètres |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1 109** | **862** | -22,3 % | **24 propriétés plates** (`clip_id`, `focus_x/y`, `from_focus_x/y`, `reset`, `scale`, `x/x_from/x_move/x_seconds/x_smooth/x_start`, `y/y_from/y_move/y_seconds/y_smooth/y_start`, `zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`) + 3 énumérations (`["in","in_out","out","off"]`) |
| 2 | `set_effects` | **727** | **251** | -65,5 % | **6 propriétés** (`clip_id` + 5 blocs `object` non typés : `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`) ; les sous-clés et plages vivent en prose (`desc_len=931`) |
| 3 | `export` | **520** | **408** | -21,5 % | **12 propriétés** (`codec`, `format`, `height`, `include_audio`, `loudness`, `name`, `quality`, `range_only`, `reframe_x/y`, `shape`, `wait`) + 4 énumérations + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38,0 % | **7 propriétés** (`clip_ids`, `edit`, `hidden`, `highlight`, `position`, `remove`, `size`) ; `edit` est un tableau d'objets `{at, text}` (profondeur de schéma `3`) |
| 5 | `set_title_style` | **488** | **465** | -4,7 % | **16 propriétés** (`bold`, `clip_id`, `color`, `font`, `outline*`, `shadow*`, `size`, `text`, `x`, `y`), `desc_len=58` — pur squelette de paramètres |

Remarquez le piège dans `set_effects` : la minification coupe `727 → 251` jetons *uniquement* en supprimant la prose qui définit les clés imbriquées (`green_screen.threshold`, `levels.midtones`, `mask.corners`, `voice_isolation.amount`), ne laissant que des ébauches `object` non typées. La découverte paresseuse (`mcp_discover`) garde les 44 outils repliés à **387 jetons (-95,4 %)** et renvoie le schéma complet non tronqué de `set_effects` ou `set_transform` uniquement en cas de besoin.

---

## Analyse des coûts sur deux couches : falaises de cache en Couche 1 contre charges média en Couche 2

### Couche 1 : Taxe initiale `tools/list` et dynamique d'effondrement du cache
Seul, le coût d'EditRoom de `8 502` jetons par tour est modéré, mais dans la pile à 5 serveurs il contribue à fixer un plancher de `99 331` jetons au tour 1. Parallèlement, `export(wait=true)` peut bloquer jusqu'à ~4 minutes tandis que `analyze_media`, `get_transcript` et `voice_isolation` s'exécutent en arrière-plan sur Mac. Toute pause de révision dépassant **5 minutes** fait expirer les préfixes du Prompt Caching — transformant l'ajustement suivant d'une ligne en facturation complète non mise en cache ou d'écriture en cache.

### Couche 2 : Boule de neige `tools/call` dans EditRoom
Une fois le montage lancé, cinq outils d'EditRoom gonflent l'historique de conversation :
- **`get_project` :** Déverse toute la spécification de séquence, toutes les pistes et **chaque plan** (`id`, `track`, `times`, `source`, `grade`, `sound`, `transition`). Des vérifications répétées lors de montages multipistes rejouent des milliers de jetons JSON à chaque tour.
- **`get_transcript(words=true)` :** Émet **chaque mot prononcé avec horodatages début/fin** pour tout le fichier. Gardez `words=false` (niveau phrase/pause) ou filtrez d'abord avec `search_media`.
- **`list_media` :** Renvoie chaque ressource de la bibliothèque (`id`, `name`, `kind`, `folder`, `length`, `size`, `fps`, description visuelle, présence de voix, `notes` enregistrées).
- **`look_at_media` et `get_frame` :** `look_at_media` renvoie jusqu'à **12 images** en grille ; `get_frame` renvoie une image de 640px à la tête de lecture, alourdissant l'historique multimodal.
- **`set_captions` et `analyze_media` :** Renvoient des tableaux complets de sous-titres ou des listes de moments scorés et de battements musicaux.

---

## Comparaison équitable : 6 solutions de réduction des jetons MCP

| Solution | Couche et transport | Économies vérifiées / rapportées | Atouts | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`managed-api`, `mcp_toolset`) | **~85 %** initiaux (Anthropic Engineering) | Zéro proxy local ; préserve les frontières de cache ; améliore la précision | Verrouillé sur l'API Anthropic et Claude Code (pas Cursor/Codex/Antigravity) ; transmet toute la charge pour indexation ; pas de plafond Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Couche 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70 %–97 %** initiaux ; `--shrinkfit` optionnel (>20k chars) | Noyau Rust (`Apache-2.0`) + bindings Python/TS ; supporte HTTP/SSE/OAuth ; `--shrinkfit` récupérable | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; aucune autopsie hors ligne ni analyse d'effondrement de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 + Sécurité (`stdio`, `streamable-http`, `sse`) | Forte réduction BM25 top-K (contourne plafonds 40/128) | Binaire Go + Web UI ; quarantaine TPA et scans SARIF | Cycle de vie du démon et approbations alourdissent le montage solo ; aucune compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolation Couche 1 (`stdio`, `streamable-http`, `sse`) | Dépend de la granularité du découpage | Web GUI Docker/Node.js avec Workspaces isolés et bascules par outil | Exige Docker + BDD ; aucun repli BM25 automatique par tour dans un espace actif ; délais de maintenance amont |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Couche 2 (`stdio`, Python) | **59,1 %** GitHub ; **40 %–80 %+** JSON ; **22,6 %** coût résultats MCP | Sérialisation sans perte (`__terse_dict__`, `__terse_table__`) ; s'empile sous les réducteurs Couche 1 | **Aucun repli `tools/list` Couche 1** ; amorçage unique ; exige un réducteur Couche 1 pour économiser au tour 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit (`stdio`, Python `>=3.11`) | **95,4 %** EditRoom (`44` outils, `8 502 → 387`) ; **99,6 %** pile 5 serveurs (`99 331 → 387`) | Python stdlib pure (0 dépendance, 0 réseau AST) ; repli BM25 `<0.2ms` ; `mcp-audit` et `token-autopsy` hors ligne | **Uniquement `stdio`** (pas de Web GUI, HTTP ni OAuth) ; Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`) plutôt que compaction Terse sans perte |

---

## Matrice de décision par scénario et audit CLI en 60 secondes

| Scénario | Meilleur choix | Justification |
| :--- | :--- | :--- |
| **Claude Code / Anthropic API uniquement** | **Anthropic Tool Search (`defer_loading`)** | Économies initiales natives ~85 % avec zéro proxy |
| **Multi-clients (Cursor + Claude + Codex), zéro dépendance** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Réduit EditRoom (`44` outils, `8 502 → 387`, `-95,4 %`) et la pile 5 serveurs `99 331 → 387` (`-99,6 %`) hors ligne |
| **Mélange d'EditRoom local et de MCP HTTP/OAuth distants** | **Atlassian Labs `mcp-compressor`** | Supporte Streamable HTTP, SSE, OAuth et `--shrinkfit` |
| **Plugins créatifs tiers non fiables** | **`mcpproxy-go`** | Chargement paresseux BM25 plus quarantaine TPA et contrôles SARIF |
| **Rejeu JSON lourd sur `get_project` / `get_transcript`** | **Réducteur Couche 1 + `Terse`** | Replie les schémas à ~387 jetons tout en compressant le JSON Couche 2 de 40–80 %+ |

Exécutez ces trois commandes hors ligne (zéro appel réseau) pour mesurer votre pile locale et activer le repli :

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Foire aux questions (FAQ)

### 1. Pourquoi la minification statique ne réduit-elle EditRoom MCP que de 20,1 % ?
EditRoom omet déjà le bruit de métadonnées (`$schema`, `title`, `outputSchema`, `annotations`) et utilise des descriptions concises (`avg_desc=167.1` chars). L'essentiel de ses `8 502` jetons réside dans de larges surfaces de propriétés plates (`set_transform` 24 props / `862` minifiés via `minify_tool_schema()` ; `set_title_style` 16 props / `465` minifiés). Seul le repli paresseux BM25 (`8 502 → 387`, `-95,4 %`) élimine les schémas inutilisés dès le tour 1.

### 2. `hardfence mcp-diet` supprime-t-il les sous-paramètres de `set_effects` lors du repli ?
Non. La minification statique réduit `set_effects` (`727 → 251`) en supprimant la prose qui documente les clés imbriquées dans `green_screen`, `hue_saturation`, `levels`, `mask` et `voice_isolation`. `mcp_discover` de `mcp-diet` renvoie le schéma complet à la demande lors de l'édition d'effets.

### 3. Quels appels EditRoom provoquent les plus forts pics de jetons en Couche 2 ?
`get_project` (tableau complet des plans et pistes), `get_transcript(words=true)` (chaque horodatage de mot), `list_media` (toutes les ressources et notes), `look_at_media` (jusqu'à 12 images) et `get_frame` (PNG 640px). Garder `words=false` par défaut et utiliser `search_media` maintient des sessions légères.

### 4. Quelle part représente EditRoom sur un poste vidéo multi-serveurs ?
Seul, il coûte `8 502` jetons (`44` outils, `193` en moyenne). Dans la référence sur poste à 5 serveurs aux côtés de `davinci-resolve` (`39 780`), `libtv` (`38 413`), `chrome-devtools` (`9 165`) et `gbrain` (`3 471`), la charge initiale totale atteint **193 outils = 99 331 jetons par tour**, repliée à **387 jetons par tour (-99,6 %)**.

### 5. Puis-je empiler `Terse` avec `hardfence mcp-diet` sur EditRoom ?
Oui. `mcp-diet` replie la Couche 1 (`tools/list`), tandis que `Terse` compacte sans perte les tableaux JSON de Couche 2 (`tools/call`) entre `16KB` et `50KB`, réduisant à la fois la taxe initiale de schémas et le gonflement par rejeu en milieu de session.

---

## Benchmarks associés
- [Benchmark général de 50 serveurs MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark DaVinci Resolve MCP](../tools/davinci-resolve.md)
- [Benchmark Jianying / CapCut MCP](../tools/jianying-capcut.md)
- [Benchmark Final Cut Pro MCP](../tools/final-cut-pro.md)
- [Index de tous les benchmarks](../index.md)
