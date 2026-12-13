[English](../../en/tools/cua-driver.md) | [简体中文](../../zh-CN/tools/cua-driver.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons CUA Driver MCP (`cua-driver`) : 63 outils, 63 122 jetons par tour et pourquoi les caches clients masquent 33,7 % du schéma

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec son architecture réelle, ses points forts et ses compromis, parallèlement aux propres limites de `hardfence` (`stdio` uniquement aujourd'hui, Python `>=3.11` requis, pas de Web UI ni de proxy HTTP/OAuth, et troncature stricte des réponses à `16KB` / `16 384 B`). Tous les chiffres de schéma peuvent être reproduits hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Mesure locale sur poste (`local_measured`)** : Toutes les métriques ci-dessous proviennent d'une **Mesure locale sur poste** exécutant `cua-driver mcp` directement via `stdio` (`63` outils en direct = `63 122` jetons bruts ; comparés en toute transparence à la capture de cache normalisée du poste Antigravity = `41 836` jetons) et mesurées avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Résumé exécutif et instantané du benchmark

`cua-driver` est un serveur natif d'automatisation de bureau (Computer Use) exposant **63 outils** pour les arbres d'accessibilité macOS, les entrées par coordonnées pixel, le cycle de vie des fenêtres/applications, l'affichage virtuel (`agent_display`), les badges de curseur, l'enregistrement de trajectoires et un pont navigateur intégré. Cette richesse a un coût de couche 1 hors norme : une sonde `stdio` en direct sur `cua-driver mcp` émet **`63 122` jetons de schéma bruts au tour 1** (une moyenne de **`1 002` jetons par outil**) — dépassant `Firecrawl MCP` (`52 954` jetons), [Playwright MCP](../tools/playwright.md) (`6 049` jetons), [Chrome DevTools MCP](../tools/chrome-devtools.md) (`9 165` jetons) et [Filesystem MCP](../tools/filesystem.md) (`16` outils = `5 769` jetons) réunis.

Un seul outil de `cua-driver` — `get_window_state` à **`3 995` jetons** — coûte plus cher au tour 1 que les 9 outils réunis de `gbrain` (`3 471` jetons) dans notre base de référence à 5 serveurs (`davinci-resolve` : `37`/`39 780` ; `libtv` : `70`/`38 413` ; `chrome-devtools` : `33`/`9 165` ; `editroom` : `44`/`8 502` ; `gbrain` : `9`/`3 471` — **`193` outils = `99 331` jetons par tour → `387` jetons par tour repliés, `-99,6 %`**). Heureusement, comme `cua-driver` place **plus de 55 %** de son schéma dans `outputSchema`, les docstrings opérationnelles et les métadonnées personnalisées, son repliement derrière `hardfence mcp-diet` ramène les `63 122` jetons à **`387` jetons par tour (`-99,4 %`)**.

| Métrique | Valeur mesurée | Contexte technique |
|---|---:|---|
| **Source des données** | `Mesure locale sur poste` | Sonde `stdio` en direct `cua-driver mcp` (`63` outils) |
| **Outils exposés (`tools/list`)** | `63` | Apps/fenêtres OS natives, entrées GUI, presse-papiers, curseur, navigateur intégré, enregistrement, macros |
| **Coût brut du schéma (`stdio` en direct)** | `63 122` jetons par tour | Charge filaire complète incluant `outputSchema`, `annotations`, `risk` et `capabilities` |
| **Capture de cache normalisée Antigravity** | `41 836` jetons par tour | Le client supprime `outputSchema`, `annotations`, `risk` et `capabilities` (`-33,7 %`) |
| **Moyenne par outil** | `1 002` jetons par outil | Troisième rang en catégorie 2 derrière `firecrawl` (`1 358`) et `sentry` (`1 149`) |
| **Schéma minifié (`minify_tool_schema()`)** | `19 211` jetons | **`-69,6 %`** grâce à `minify_tool_schema()` supprimant prose et blocs de sortie/métadonnées |
| **Proxy replié (`hardfence mcp-diet`)** | `387` jetons par tour | **`-99,4 %`** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Étiquettes de surcharge (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16 089` jetons d'`outputSchema` + `15 323` jetons de prose `description` |

---

## Sonde en direct vs écart de cache client et répartition `top_heavy_tools`

### Pourquoi `cua-driver mcp` en direct (`63 122`) diffère du cache Antigravity (`41 836`)
L'audit simultané de la réponse `tools/list` en direct de `cua-driver mcp` et du cache MCP du poste Antigravity explique un écart souvent ignoré lors de l'estimation à partir des seuls fichiers clients :

- **`tools/list` `stdio` en direct (`63 122` jetons) :** émet l'intégralité des champs de spécification MCP sur `63` outils :
  - **`outputSchema` (`34/63` outils) :** `16 089` jetons (`25,5 %` du schéma total)
  - **Prose `description` (`63/63` outils) :** `15 323` jetons (`24,3 %`)
  - **`annotations` (`63/63` outils) :** `1 728` jetons (`2,7 %`)
  - **`risk` (`63/63` outils) :** `1 629` jetons (`2,6 %`)
  - **Métadonnées `capabilities` (`63/63` outils) :** `817` jetons (`1,3 %`)
  - **Indicateurs `deprecated` (`3/63` outils) + cadrage JSON et normalisation `inputSchema`→`parameters` :** `142` jetons (`0,2 %`) + `881` jetons (`1,4 %`, soit `1 023` jetons combinés hors des quatre blocs principaux)
- **Cache normalisé Antigravity (`41 836` jetons) :** l'inspection des `63` JSON d'outils en cache (comme `get_window_state.json`) confirme qu'Antigravity normalise les définitions vers `['name', 'description', 'parameters']`, en retirant `outputSchema`, `annotations`, `risk`, `capabilities` et `deprecated` avant stockage/transmission (`16 089 + 1 728 + 1 629 + 817 + 142 + 881 = 21 286` jetons supprimés, exactement `63 122 - 41 836 = 21 286`). Les clients qui transmettent `tools/list` brut — ou les harnais API personnalisés — absorbent les **`63 122` jetons** complets, tandis qu'Antigravity absorbe tout de même **`41 836` jetons** à chaque démarrage à froid avant repliement.

### Top 5 des outils les plus lourds (`top_heavy_tools`)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Réduction | Facteur principal du poids du schéma |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3 995` | `685` | `-82,9 %` | `20` propriétés d'entrée (`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.) ; `description` = `996` jetons ; `outputSchema` = `1 120` jetons |
| 2 | `start_session` | `2 428` | `809` | `-66,7 %` | `5` propriétés d'entrée (`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`) ; prose verbeuse + `outputSchema` = `593` jetons |
| 3 | `drag` | `2 263` | `761` | `-66,4 %` | `17` propriétés d'entrée (`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`) ; `description` = `542` jetons ; `outputSchema` = `606` jetons |
| 4 | `click` | `2 218` | `704` | `-68,3 %` | `18` propriétés d'entrée (`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`) ; `description` = `451` jetons ; `outputSchema` = `606` jetons |
| 5 | `hotkey` | `2 179` | `579` | `-73,4 %` | `12` propriétés d'entrée ; `description` = `656` jetons ; `outputSchema` = `606` jetons |

Même les outils hors du top 5 embarquent des manuels multi-paragraphes : `start_recording` intègre `1 175` jetons de description et `run_steps` intègre `1 145` jetons détaillant la syntaxe DSL de macros, la mise à l'échelle des coordonnées et les heuristiques de repli. Sur les 63 outils (`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, 5 outils `agent_cursor`, 11 outils pont `browser_*`, enregistrement/rejeu et assistants session/macro), `minify_tool_schema()` seul abaisse `63 122 → 19 211` jetons (`-69,6 %`) — laissant encore près de `20k` jetons exposés sans repliement à `387` jetons par tour (`-99,4 %`).

---

## Mécanique de coût à deux couches : taxe de 63k au tour 1 vs boule de neige accessibilité + captures

### Couche 1 : dépassement du plafond de 40 outils et effondrement multi-serveurs
Avec `63` outils et `63 122` jetons (`41 836` même après élagage du cache Antigravity), `cua-driver` dépasse le plafond de 40 outils de Cursor **à lui seul** et consomme près d'un tiers d'une fenêtre de 200k au tour 1. Monté aux côtés d'outils de code ou de création — tels que [Filesystem MCP](../tools/filesystem.md) (`16` outils / `5 769` jetons) ou la base de référence à 5 serveurs (`193` outils = `99 331` jetons par tour) — chaque pause d'observation GUI de 5 minutes ou création de sous-agent déclenche une écriture de cache massive.

### Couche 2 : boule de neige d'arbre d'accessibilité et captures Base64 dans `tools/call`
En automatisation GUI, la **couche 2 (`tools/call`)** se répète à chaque boucle action-vérification :
- **Vidages d'arbres non filtrés :** appeler `get_window_state` avec `full_output: true` (jusqu'à `2 000` nœuds UI) ou `tree_format: "both"` (émettant à la fois le markdown et les éléments JSON structurés) peut renvoyer des dizaines de milliers de jetons par étape. De même, `list_windows` ou `get_desktop_state` sur des dizaines d'applications en arrière-plan déverse des fenêtres superflues.
- **Captures base64 en ligne :** passer `include_screenshot: true` sans `screenshot_out_file` injecte des PNG base64 de plusieurs kilooctets directement dans le tableau de messages, multipliant la facturation de jetons vision à chaque tour suivant.

**Contrôles couche 2 intégrés à `cua-driver` (et leur importance) :** heureusement, les ingénieurs de `cua-driver` ont intégré d'excellents paramètres par défaut dans `get_window_state` :
- Par défaut sur **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25` et **`include_screenshot: false`**.
- Supporte **`since: "latest"`** (ou `<snapshot_id>`) pour des différentiels UI incrémentaux plutôt que de relire tout l'arbre après chaque clic.
- Supporte le filtrage par sous-chaîne **`query`** pour isoler des boutons, champs ou menus précis.
- Supporte **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` afin d'écrire les images de vérification sur disque sans encombrer la transcription.

---

## Matrice de comparaison à 6 solutions pour l'automatisation GUI bureau

| Solution | Cible principale | Licence / moteur | Transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes sur `cua-driver` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : schémas | Propriétaire ; Anthropic API / Claude Code (`0` processus proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 côté serveur (`tool_search_tool_bm25_20251119`) | **~85 %** de réduction initiale | Réservé à Claude (inutile pour les agents bureau Codex CLI, Cursor ou Antigravity) ; 0 contrôle de diff/troncature couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` optionnel (>20k chars) | **70 %–97 %** de réduction initiale | Binaires natifs requis ; `--shrinkfit` aide sur les arbres AX >20k chars, mais sans autopsie hors ligne `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : schémas + sécurité | MIT ; binaire Go compilé + Web UI embarquée | `stdio`, `streamable-http`, `sse` | Démon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Utile pour filtrer les actions destructives (`kill_app`, `run_script`), mais le démon alourdit l'installation ; pas de compression couche 2 sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : isolation | MIT ; Node.js + Docker + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés avec interrupteurs par outil et surcharges de métadonnées | Dépend du découpage des espaces | Isole `cua-driver` hors des espaces de code, mais dans un espace GUI les 63 outils chargent en entier ; exige Docker/BDD ; maintenance ralentie |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : réponses | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur charges GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de réduction couche 1 (laisse la taxe de `63 122` jetons intacte) ; à empiler sous un proxy couche 1 pour les tableaux JSON d'éléments AX |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ; pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour), BM25 `<0.2ms`, `minify_tool_schema()`, plafond `16KB` + `token-autopsy` | **`99,4 %`** sur `cua-driver` (`63 122 → 387`) ; **`99,6 %`** sur 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (sans Web GUI, HTTP ni OAuth) ; exige Python `>=3.11` ; le plafond dur `16KB` tronque les vidages AX géants sauf usage de `since: "latest"` / `query` |

---

## Auto-audit CLI en 60 secondes et guide de décision par scénario

Vérifiez si votre poste paie `63 122` ou `41 836` jetons sur `cua-driver` et détectez les fuites de vidage d'arbre en couche 2 hors ligne :

```bash
# 1. Mesurer le poids du schéma stdio en direct (0 appel réseau)
uvx hardfence mcp-audit

# 2. Attribuer 7 jours de coûts de session (schémas tour 1 vs rejeu d'arbre AX)
uvx hardfence autopsy --days 7

# 3. Replier les 63 outils de cua-driver à 387 jetons par tour (réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guide de décision
1. **Tâche uniquement navigateur (sans Finder macOS natif, DaVinci ni boîtes de dialogue système) :** privilégiez [Playwright MCP](../tools/playwright.md) (`25` outils / `6 049` jetons) ou [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils / `9 165` jetons) au lieu de charger la surface OS de `63` outils de `cua-driver`.
2. **Automatisation GUI native sous Cursor, Codex CLI, Antigravity ou Claude Code :** encapsulez toujours `cua-driver mcp` avec **`hardfence mcp-diet`** (`63 122 → 387` jetons par tour, **`-99,4 %`**) ou **`mcp-compressor`**, et imposez `since: "latest"`, `query`, `tree_format: "markdown"` et `screenshot_out_file`.
3. **Claude Code uniquement :** utilisez **Anthropic Tool Search (`defer_loading: true`)** sans middleware supplémentaire.
4. **Hôtes partagés à haute sécurité exigeant approbation sur `kill_app` / `run_script` :** utilisez **`mcpproxy-go`** (portes `call_tool_destructive`) ou les interrupteurs par outil de **MetaMCP**.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `cua-driver mcp` affiche-t-il 63 122 jetons bruts dans `stdio` `tools/list` alors que la capture cache d'Antigravity indique 41 836 jetons ?
En direct, `cua-driver mcp` émet les métadonnées MCP complètes sur `63` outils, dont `16 089` jetons d'`outputSchema` (sur `34/63` outils), `1 728` jetons d'`annotations`, `1 629` jetons d'objets `risk`, `817` jetons de `capabilities`, `142` jetons de `deprecated` (`3/63` outils) et `881` jetons de cadrage JSON et normalisation `inputSchema`→`parameters` (`1 023` jetons combinés hors des quatre blocs principaux ; `21 286` jetons au total). Antigravity supprime ces champs étendus lors de la normalisation de son cache (`name`, `description`, `parameters`), réduisant la copie en cache à `41 836` jetons — tandis que les clients `stdio` transmettant le catalogue brut paient tous les `63 122` jetons.

### 2. Pourquoi `get_window_state` pèse-t-il à lui seul 3 995 jetons — et combien `hardfence mcp-diet` économise-t-il sur `cua-driver` ?
`get_window_state` regroupe `20` paramètres d'entrée (`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.), `996` jetons de prose `description` et `1 120` jetons d'`outputSchema` — rendant un seul outil plus lourd que les `9` outils de `gbrain` (`3 471` jetons). Le repliement de `cua-driver` derrière `hardfence mcp-diet` remplace les 63 outils par le micro-noyau `mcp_discover` + `mcp_invoke` de `387` jetons par tour (**`-99,4 %`**).

### 3. Comment `since: "latest"`, `query` et `screenshot_out_file` empêchent-ils l'explosion du contexte en couche 2 lors de l'automatisation GUI native ?
Passer `since: "latest"` renvoie uniquement les éléments UI modifiés depuis l'instantané `get_window_state` précédent au lieu de réexpédier 250+ nœuds à chaque tour ; `query` filtre l'arbre par sous-chaîne avant sérialisation ; et `screenshot_out_file` (avec `include_screenshot: false` lorsque l'inspection visuelle est superflue) évite d'injecter des jetons d'image base64 dans la transcription.

### 4. Quand un agent doit-il utiliser `playwright` (`6 049` jetons) ou `chrome-devtools` (`9 165` jetons) au lieu de `cua-driver` (`63 122` jetons) ?
Utilisez [Playwright MCP](../tools/playwright.md) pour les tests web headless déterministes et l'automatisation de formulaires, et [Chrome DevTools MCP](../tools/chrome-devtools.md) pour l'inspection DOM/CSS/console/réseau en direct — ils exigent 85 % à 90 % de jetons initiaux en moins et offrent des sélecteurs DOM fiables sans focus de fenêtre OS. Réservez `cua-driver` aux applications de bureau macOS natives, aux sélecteurs de fichiers système ou aux workflows GUI hybrides hors de portée des API navigateur.

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de jetons Playwright MCP](../tools/playwright.md) (`25` outils = `6 049` jetons par tour)
- [Benchmark de jetons Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils = `9 165` jetons par tour)
- [Benchmark de jetons Filesystem MCP](../tools/filesystem.md) (`16` outils = `5 769` jetons par tour)
- [Index des benchmarks en français](../index.md)
