[English](../../en/roundups/video-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons MCP Vidéo et création (12 serveurs) : 686 outils, 233 353 jetons par tour et comparatif de 6 outils d'optimisation

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Connecter un agent de codage IA directement à un logiciel de montage non linéaire (NLE), un compositeur d'animation graphique, un graphe de scène 3D ou un générateur IA nodal via le Model Context Protocol (MCP) transforme les pipelines d'automatisation créative. Au lieu de copier-coller à la main des extraits ExtendScript ou des commandes de console Python, un agent dans Claude Code, Cursor, Codex CLI ou Antigravity peut inspecter des timelines, conformer des plans, ajuster des nœuds d'étalonnage DaVinci Resolve, déclencher des workflows ComfyUI, manipuler des scènes Blender/Unity/Unreal et exporter les livrables dans une seule boucle.

Puis vous consultez votre tableau de bord de consommation API. Sur un vrai poste de production vidéo macOS exécutant 5 serveurs MCP résidents, chaque nouvelle session consomme **99 331 jetons d'entrée dès le tour 1** — avant même que vous ne tapiez « bonjour ». Ajoutez un pont ComfyUI local (`comfy-mcp`, `39` outils ≈ `19 341` jetons par tour), et la ligne de base à froid grimpe à **118 672 jetons (>118 000 jetons par tour)**. En élargissant à l'ensemble des **12 serveurs MCP Vidéo et création** audités dans notre [Benchmark général de 50 serveurs MCP](./50-mcp-token-benchmark.md), le catalogue combiné couvre **686 outils amont** et **233 353 jetons de schéma bruts par tour** (**123 668 jetons** même après minification JSON).

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Méthodologie et provenance des données

Toutes les métriques de jetons de cette synthèse sont calculées de manière déterministe avec `estimate_tokens()` de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Sur les 12 serveurs MCP Vidéo et création audités ici :

- **9 serveurs (Mesure locale sur poste / `local_measured`)** ont été capturés directement via des sondes `stdio` locales en direct (`mcp_probe.probe_server`) ou des caches de schémas MCP sur poste Antigravity (préfixes de chemins locaux caviardés).
- **3 serveurs (Extraction de schéma de dépôt public / `public_repo_extracted`)** — [`unity`](../tools/unity.md), [`unreal-engine`](../tools/unreal-engine.md) et [`jianying-capcut`](../tools/jianying-capcut.md) — ont été extraits directement depuis des commits GitHub amont figés.

---

## La référence réelle sur poste : 5 serveurs résidents (99 331 → 387 jetons par tour)

En production réelle, un poste créatif monte rarement un seul pont NLE. Il fonctionne de concert avec un canevas de storyboard génératif, un assistant de timeline, une inspection navigateur pour les vérifications de publication et une base de connaissances projet persistante :

| Serveur MCP | Source des données | Rôle dans le pipeline créatif | Outils | Jetons bruts par tour | Moy. par outil | Minifié | Replié (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Mesure locale sur poste | Timeline NLE, page Color, Media Pool, Deliver | 37 | 39 780 | 1 075 | 3 411 | 387 (-99,0 %) |
| [`libtv`](../tools/libtv.md) | Mesure locale sur poste | Canevas vidéo/image génératif et storyboards | 70 | 38 413 | 549 | 23 787 | 387 (-99,0 %) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Mesure locale sur poste | Inspection navigateur et vérification de publication | 33 | 9 165 | 278 | 6 073 | 387 (-95,8 %) |
| [`editroom`](../tools/editroom.md) | Mesure locale sur poste | Assemblage de timeline, sous-titres et helpers audio | 44 | 8 502 | 193 | 6 792 | 387 (-95,4 %) |
| [`gbrain`](../tools/gbrain.md) | Mesure locale sur poste | Base de connaissances projet et mémoire de script | 9 | 3 471 | 386 | 3 095 | 387 (-88,9 %) |
| **Sous-total 5 serveurs résidents** | **Mesure locale sur poste** | **Pile de production standard** | **193** | **99 331** | **515** | **43 158** | **387 (-99,6 %)** |
| *(Optionnel)* [`comfy-mcp`](../tools/comfy-mcp.md) | Mesure locale sur poste | Exécution locale de workflows nodaux ComfyUI | +39 | ≈ +19 341 | 496 | +3 909 | Inclus dans 387 |
| **Total étendu à 6 serveurs** | **Mesure locale sur poste** | **Pile complète NLE local + génération nodale** | **232** | **118 672 (>118k)** | **512** | **47 067** | **387 (-99,7 %)** |

*(Note télémétrique sur [`comfy-mcp`](../tools/comfy-mcp.md) : la référence canonique est de `39` outils ≈ `19 341` jetons par tour ; une sonde `stdio` en direct sur `comfy_mcp` v0.10.0 local donne `39` outils = `17 510` jetons bruts.)*

---

## Benchmark complet des 12 serveurs MCP Vidéo et création

L'extension de ce poste à 5 serveurs à l'ensemble des **12 serveurs MCP Vidéo, NLE, 3D, moteur de jeu et design** totalise **686 outils** et **233 353 jetons bruts par tour** :

| Rang | Serveur (`slug`) | Source des données | Outils | Jetons bruts | Moy. par outil | Minifié | Replié | Réduction | Outils les plus lourds (jetons bruts) et notes de mode |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | Mesure locale sur poste | 37 | 39 780 | 1 075 | 3 411 | 387 | 99,0 % | `timeline` (6 142) ; `resolve_control` (3 342) ; `media_analysis` (3 036) |
| 2 | [`libtv`](../tools/libtv.md) | Mesure locale sur poste | 70 | 38 413 | 549 | 23 787 | 387 | 99,0 % | `ask_followup_questions` (2 049) ; `export_video` (1 994) ; `update_node` (1 740) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | Mesure locale sur poste | 283 | 38 042 | 134 | 29 280 | 387 | 99,0 % | `build_brand_spot_from_mogrt_and_assets` (1 272) ; `assemble_product_spot` (1 140). *`PREMIERE_MCP_TOOLSET=full` (283) vs mode recherche par défaut à 5 outils (839 jetons bruts).* |
| 4 | [`unity`](../tools/unity.md) | Extraction de schéma de dépôt public | 50 | 32 856 | 657 | 22 309 | 387 | 98,8 % | `manage_physics` (2 332) ; `manage_ui` (2 081) ; `manage_graphics` (1 928) |
| 5 | [`after-effects`](../tools/after-effects.md) | Mesure locale sur poste | 57 | 22 250 | 390 | 16 355 | 387 | 98,3 % | `animate-to-audio` (1 634) ; `animate-from-data` (1 592) ; `populate-template` (1 355). *Mesuré `a-y-ibrahim/after-effects-mcp@1.13.0` (57 outils) ; `Dakkshin/after-effects-mcp` enregistre 13 outils.* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | Mesure locale sur poste | 39 | 19 341 | 496 | 3 909 | 387 | 98,0 % | `search_templates` (867) ; `nodes` (770) ; `set_workflow_slot` (719). *Canonique 19 341 jetons ; sonde v0.10.0 locale 17 510 jetons.* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | Extraction de schéma de dépôt public | 43 | 11 588 | 269 | 6 193 | 387 | 96,7 % | `set_blueprint_variable_properties` (1 888) ; `add_node` (1 277) ; `set_node_property` (1 209) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | Mesure locale sur poste | 15 | 9 171 | 611 | 6 762 | 387 | 95,8 % | `edit` (4 798) ; `inspect` (587) ; `gen` (386) |
| 9 | [`editroom`](../tools/editroom.md) | Mesure locale sur poste | 44 | 8 502 | 193 | 6 792 | 387 | 95,4 % | `set_transform` (1 109) ; `set_effects` (727) ; `export` (520) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | Extraction de schéma de dépôt public | 20 | 6 718 | 336 | 2 347 | 387 | 94,2 % | `add_text_segment` (1 434) ; `add_video_segment` (937) ; `add_video_keyframe` (522) |
| 11 | [`blender`](../tools/blender.md) | Mesure locale sur poste | 26 | 5 551 | 214 | 1 982 | 387 | 93,0 % | `get_python_api_docs` (806) ; `search_manual_docs` (481) ; `search_api_docs` (480) |
| 12 | [`figma`](../tools/figma.md) | Mesure locale sur poste | 2 | 1 141 | 570 | 541 | 387 | 66,1 % | `download_figma_images` (803) ; `get_figma_data` (338) |
| **—** | **Total (12 serveurs)** | **9 locaux / 3 dépôts** | **686** | **233 353** | **340** | **123 668** | **387 / proxy** | **—** | **Le Top 3 seul (`davinci-resolve`, `libtv`, `premiere-pro`) = 116 235 jetons (49,8 %)** |

### Quatre schémas d'architecture révélés par les données créatives

1. **Des méga-outils monolithiques se cachent derrière un faible nombre d'outils :** [`final-cut-pro`](../tools/final-cut-pro.md) n'expose que 15 outils, mais son unique outil `edit` engloutit **4 798 jetons** (`52,3 %` de tout le budget du serveur). De même, l'outil `timeline` de [`davinci-resolve`](../tools/davinci-resolve.md) (`37` outils, `39 780` jetons par tour) pèse **6 142 jetons** — la définition d'outil la plus lourde des 50 serveurs audités — à cause d'avertissements de sécurité SMPTE verbeux et de documentation de sous-commandes imbriquées (qui retombe à `96` jetons après `minify_tool_schema()`).
2. **Divergence entre mode complet et façade de recherche :** [`premiere-pro`](../tools/premiere-pro.md) (`hetpatel-11/Adobe_Premiere_Pro_MCP`) explose à **283 outils (`38 042` jetons)** en mode `PREMIERE_MCP_TOOLSET=full` — 7× la limite de 40 outils de Cursor — tandis que sa façade de recherche par défaut expose 5 méta-outils (`839` jetons). [`after-effects`](../tools/after-effects.md) présente une scission parallèle entre le paquet npm complet `after-effects-mcp@1.13.0` (`57` outils, `22 250` jetons) et le serveur plus sobre `Dakkshin/after-effects-mcp` à 13 outils.
3. **Les ponts de moteurs répliquent les inspecteurs d'éditeur en JSON :** [`unity`](../tools/unity.md) (`32 856` jetons) et [`unreal-engine`](../tools/unreal-engine.md) (`11 588` jetons) exposent des schémas de physique, d'interface utilisateur, de rendu graphique, de caméra et de propriétés Blueprint qui résistent à la minification (`unity` conserve `22 309` jetons même après suppression de la prose).
4. **Même les ponts légers doivent intégrer une pile multiplexée :** [`figma`](../tools/figma.md) (`2` outils, `1 141` jetons) et [`blender`](../tools/blender.md) (`26` outils, `5 551` jetons) paraissent modestes isolément, mais dès que vous connectez Resolve + LibTV + EditRoom + Blender + Figma ensemble, le surcoût brut au tour 1 dépasse `93 000+` jetons s'il n'est pas replié derrière un micronoyau de découverte unique.

---

## Pourquoi les factures MCP Vidéo et création explosent : Couche 1 contre Couche 2

### Couche 1 : Taxe initiale de schémas et falaises d'expiration du cache

Les clients MCP standard injectent l'intégralité du tableau `tools/list` dans le préfixe système. Les équipes supposent souvent que le **Prompt Caching** neutralise cette taxe, mais les pipelines vidéo et 3D invalident continuellement les caches de préfixe :

- **Expirations TTL de 5 minutes pendant les rendus et prévisualisations RAM :** Patienter 6 minutes pour observer un export ProRes DaVinci Resolve, inspecter des oscilloscopes couleur ou attendre un échantillonneur ComfyUI ou un rendu Blender Cycles fait expirer le cache de préfixe — transformant la requête suivante d'une ligne en une nouvelle écriture de cache complète de **99 331 jetons**.
- **Sous-agents parallèles et redémarrages hôtes :** Lancer un sous-agent de revue ou redémarrer un pont NLE fait repayer le tarif d'entrée à froid sur chaque schéma d'outil amont.
- **Dilution d'attention et plafonds clients :** Monter `premiere-pro` (`283` outils) ou `libtv` (`70` outils) franchit le plafond de 40 outils de Cursor et dilue la sélection d'outils parmi des dizaines de paramètres d'animation ou de physique inutilisés.

### Couche 2 : Boule de neige des réponses à l'exécution (`tools/call`)

Une fois le montage lancé, la **Couche 2** amplifie la facture. Les timelines vidéo et graphes de scènes 3D sont des tableaux d'objets profondément imbriqués :
- Appeler les outils d'inspection de timeline renvoie des centaines de structures de plans avec chemins de fichiers sources, décalages d'images, indices de pistes et métadonnées de transitions.
- Inspecter une composition After Effects déverse des arborescences de calques, matrices de transformation, expressions et tableaux d'images clés.
- Lister des hiérarchies de scènes Unity/Unreal ou des graphes de nœuds ComfyUI ajoute des dizaines de kilo-octets de clés JSON répétitives qui sont **rejouées à chaque tour suivant** jusqu'à la compaction.

---

## Comparatif de 6 outils de réduction de jetons MCP

| Solution | Cible principale | Support client | Économies vérifiées | Exécution et configuration | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Claude et Claude Code uniquement | **~85 %** initiaux ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Intégré (`defer_loading: true`), 0 processus supplémentaire (Propriétaire) | Verrouillé sur l'API Claude et Claude Code ; ne se transfère pas vers Cursor, Codex CLI ou Antigravity ; aucune compression de réponses Couche 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + `--shrinkfit` optionnel | Tout client MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** de réduction initiale des schémas | Noyau Rust compilé + bindings Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Dépend de binaires natifs Rust/PyO3/napi-rs ; aucune autopsie hors ligne de facturation de session non-MCP ni d'effondrement de cache. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP (`stdio`, HTTP/SSE) | Forte réduction initiale via BM25 ; contourne plafonds 40/128 | Démon Go compilé + Web UI + app barre macOS (MIT) | Démon + approbation de quarantaine alourdissent les postes de création mono-utilisateur ; aucune compression JSON sans perte Couche 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation par espace | Tout client MCP (`stdio`, HTTP/SSE) | Dépend du découpage manuel en Workspaces | Docker Compose + Node.js + BDD + Web GUI (MIT) | Les outils à l'intérieur d'un espace actif « Production vidéo » chargent toujours en entier sans recherche paresseuse ; le README signale des délais de maintenance. |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | **59,1 %** sur charges GitHub ; **40 %–80 %+** JSON verbeux ; **22,6 %** coût résultats MCP (0,71 % facture session) | Proxy transparent Python `terse-mcp==0.52.2` via `__terse_dict__` + `__terse_table__` sans perte (MIT) | Ne replie pas les schémas `tools/list` (la référence de 99 331 jetons reste intacte seule) ; ajoute un amorçage initial ; nécessite un empilement sous un réducteur Couche 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `16KB` + Audit | Tout client MCP `stdio` | **99,6 %** sur pile 5 serveurs (`99 331 → 387`) ; **98,62 %** sur démo 93 outils | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` jetons par tour) + `token-autopsy` ; Python `>=3.11` stdlib pure, 0 dépendance, 0 réseau AST (MIT ; PyPI `hardfence v1.1.3`) | Uniquement `stdio` aujourd'hui (pas de Web UI, ni proxy HTTP/OAuth distant) ; exige Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`) plutôt qu'un ré-encodage JSON sans perte. |

Références documentaires : [Documentation Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Documentation Atlassian `mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) · [Documentation `mcpproxy-go`](https://docs.mcpproxy.app/) · [Documentation MetaMCP](https://docs.metamcp.com) · [Dépôt Terse](https://github.com/inth3shadows/terse) · [Dépôt `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Audit CLI en 60 secondes et matrice de décision

Mesurez votre poste créatif hors ligne sans aucun appel réseau avant de modifier vos configurations :

```bash
# Inspecter le surcoût réel des schémas au tour 1 par serveur NLE/3D/AIGC
uvx hardfence mcp-audit

# Attribuer 7 jours de consommation historique de session (effondrements de cache vs dumps timeline Couche 2)
uvx hardfence autopsy --days 7
```

- **Utilisez Anthropic Tool Search (`defer_loading: true`)** si vous restez à 100 % dans Claude Code / Anthropic Messages API et souhaitez zéro processus local.
- **Utilisez Atlassian Labs `mcp-compressor`** si vous reliez des outils NLE `stdio` locaux et des passerelles créatives distantes Streamable HTTP / OAuth sur plusieurs IDE.
- **Utilisez `mcpproxy-go`** si vous installez des MCP créatifs communautaires non vérifiés et souhaitez une découverte BM25 accompagnée d'une quarantaine TPA.
- **Utilisez MetaMCP** si vous voulez une Web UI visuelle pour séparer les espaces « Montage vidéo » des espaces « Développement backend ».
- **Ajoutez Terse** sous un réducteur Couche 1 lorsque de longs montages renvoient des tableaux JSON de plusieurs kilo-octets (plans, images clés ou objets de scène entre `16KB` et `50KB`) que vous ne pouvez pas tronquer.
- **Utilisez `hardfence` (`mcp-diet` + `token-autopsy`)** si vous exploitez une pile créative `stdio` locale (`davinci-resolve`, `libtv`, `comfy-mcp`, `editroom`, `premiere-pro`, `blender`) et voulez un proxy stdlib Python sans dépendance réduisant `99 331 → 387` jetons par tour avec diagnostic hors ligne des effondrements de cache.

---

## Foire aux questions (FAQ)

### 1. Pourquoi les serveurs MCP DaVinci Resolve, Premiere Pro et After Effects consomment-ils autant de jetons ?
Les serveurs vidéo et 3D exposent de larges surfaces d'API (`37–283` outils) dotées de schémas JSON profondément imbriqués pour les timecodes SMPTE, indices de pistes, paramètres couleur LUT/CDL, images clés et codecs de rendu. Des outils monolithiques uniques comme `timeline` dans [`davinci-resolve`](../tools/davinci-resolve.md) (`37` outils, `39 780` jetons par tour ; `timeline` `6 142` jetons) et `edit` dans [`final-cut-pro`](../tools/final-cut-pro.md) (`4 798` jetons) transportent des milliers de jetons de consignes de sécurité et d'énumérations dès le tour 1.

### 2. Pourquoi `premiere-pro` atteint-il 283 outils alors que son README mentionne 5 outils ?
`hetpatel-11/Adobe_Premiere_Pro_MCP` propose deux modes : une façade de recherche par défaut exposant `5` méta-outils (`839` jetons bruts), et `PREMIERE_MCP_TOOLSET=full` exposant l'ensemble des **283 outils concrets (`38 042` jetons)**. Vérifiez toujours quel mode passe votre `.mcp.json` avant de supposer un faible surcoût de schéma.

### 3. Le Prompt Caching élimine-t-il le coût de 99 331 jetons du poste de travail ?
Non. Attendre 6 minutes pour un export Resolve, un échantillonneur ComfyUI ou un rendu Cycles dépasse le TTL standard de 5 minutes du cache, imposant une nouvelle écriture complète non mise en cache à la requête suivante. Les sous-agents parallèles et redémarrages hôtes déclenchent la même pénalité à froid.

### 4. Puis-je combiner `hardfence mcp-diet` avec `Terse` sur des MCP vidéo ?
Oui, lorsque la Couche 2 l'exige. `mcp-diet` élimine le gonflement des schémas de Couche 1 (`99 331 → 387` jetons par tour) et plafonne les réponses incontrôlées à `16KB` (`16 384 B`) avec des indications de pagination, tandis que `Terse` compresse sans perte les tableaux d'objets JSON répétitifs (`40 %–80 %+`) dans les charges `tools/call`.

### 5. Où consulter les analyses détaillées outil par outil et l'ensemble des données sur 50 serveurs ?
Suivez les liens individuels dans le tableau ci-dessus — comme [`davinci-resolve`](../tools/davinci-resolve.md), [`libtv`](../tools/libtv.md), [`premiere-pro`](../tools/premiere-pro.md), [`unity`](../tools/unity.md) et [`comfy-mcp`](../tools/comfy-mcp.md) — ou revenez au [Benchmark général de 50 serveurs MCP](./50-mcp-token-benchmark.md), au [Benchmark MCP Navigateur, Dev et Cloud](./dev-cloud-mcp-token-benchmark.md), au [Benchmark MCP Bases de données et Bureautique/SaaS](./data-office-mcp-token-benchmark.md) et à l'[Index des benchmarks](../index.md).
