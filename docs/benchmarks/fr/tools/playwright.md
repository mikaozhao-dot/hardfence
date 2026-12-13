[English](../../en/tools/playwright.md) | [简体中文](../../zh-CN/tools/playwright.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Playwright MCP (`@playwright/mcp`) : prose sobre, résistance `anyOf` et surcharge d'arbre d'accessibilité

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec son architecture réelle, ses points forts et ses compromis, parallèlement aux propres limites de `hardfence` (`stdio` uniquement aujourd'hui, Python `>=3.11` requis, pas de Web UI ni de proxy HTTP/OAuth, et troncature stricte des réponses à `16KB` / `16 384 B`). Tous les chiffres de schéma peuvent être reproduits hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Mesure locale sur poste (`local_measured`)** : Toutes les métriques ci-dessous proviennent d'une **Mesure locale sur poste** via `stdio` en exécutant `npx -y @playwright/mcp --headless --isolated` (25 outils en direct capturés via `tools/list`) et évaluées avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Résumé exécutif et instantané du benchmark

Le serveur officiel `@playwright/mcp` de Microsoft possède l'un des schémas d'automatisation navigateur les plus sobres de l'écosystème MCP. Sur **25 outils exposés**, son empreinte brute `tools/list` atteint **`6 049` jetons par tour** (une moyenne de **`242` jetons par outil**), ce qui le rend `34,0 %` plus léger que [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils = `9 165` jetons), `90,4 %` plus léger que [CUA Driver MCP](../tools/cua-driver.md) pour interface graphique macOS native (`63` outils = `63 122` jetons) et `88,6 %` plus léger que [Firecrawl MCP](../tools/firecrawl.md) (`39` outils = `52 954` jetons).

Pourtant, `@playwright/mcp` révèle une bizarrerie d'optimisation contre-intuitive : **la minification naïve du schéma le réduit à peine.** L'exécution de `minify_tool_schema()` fait passer Playwright de `6 049` à `3 782` jetons — soit une réduction de seulement **`37,5 %`**, contre `-69,6 %` sur `cua-driver` ou `-69,5 %` sur `firecrawl`. Comme les descriptions des outils Playwright sont déjà ultra-concises (`499` jetons au total sur 25 outils), l'essentiel du poids réside dans le JSON Schema structurel (enums nullables `anyOf`, paramètres uniformes `element` + `target`) et les `annotations` MCP (`716` jetons). Le repliement de `@playwright/mcp` derrière `hardfence mcp-diet` réduit l'ensemble des 25 outils à **`387` jetons par tour (`-93,6 %`)**.

| Métrique | Valeur mesurée | Contexte technique |
|---|---:|---|
| **Source des données** | `Mesure locale sur poste` | `npx -y @playwright/mcp --headless --isolated` (`stdio` en direct `tools/list`) |
| **Outils exposés (`tools/list`)** | `25` | Navigation, instantané ARIA, interaction élément, émulation média, réseau/console, onglets |
| **Coût brut du schéma initial** | `6 049` jetons par tour | Descriptions sobres (`499` jetons) contrebalancées par `716` jetons d'`annotations` et unions `anyOf` |
| **Moyenne par outil** | `242` jetons par outil | Plus petite empreinte initiale parmi les outils navigateur/web de catégorie 2A |
| **Schéma minifié** | `3 782` jetons | Seulement **`-37,5 %`** de baisse car les structures `anyOf` ne peuvent être supprimées sans risque |
| **Proxy replié (`hardfence mcp-diet`)** | `387` jetons par tour | **`-93,6 %`** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Étiquettes de surcharge (`bloat_tags`)** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations`, redondance `$schema` + `element`/`target`, unions `anyOf` |

---

## Anatomie du schéma et répartition des `top_heavy_tools`

L'audit en direct de `@playwright/mcp` met en lumière un contraste net avec les serveurs verbeux :

1. **Descriptions ultra-sobres vs métadonnées `annotations` uniformes :** le texte `description` cumulé des `25` outils ne pèse que **`499` jetons** (~20 jetons par outil). À l'inverse, les `annotations` MCP (`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`) figurent sur **`25/25` outils** et consomment **`716` jetons (`11,8 %` de tout le schéma brut)** — les métadonnées dépassant ainsi les descriptions elles-mêmes.
2. **Répétition JSON Schema 2020-12 et ossature des paramètres d'interaction :** les `25` outils embarquent tous `"$schema": "https://json-schema.org/draft/2020-12/schema"` et `"additionalProperties": false`, tandis que `7` outils interactifs dupliquent les mêmes blocs `"element"` (libellé lisible de permission) et `"target"` (référence exacte d'instantané ou sélecteur).
3. **Les unions nullables `anyOf` résistent à la minification structurelle :** examinez les 5 outils les plus lourds de `@playwright/mcp` :

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Réduction | Facteur principal du poids du schéma |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47,5 %` | 6 propriétés (`element`, `target`, enum `type` `["png","jpeg","webp"]`, `filename`, `fullPage`, enum `scale` `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18,7 %`** | 5 propriétés (`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`), chacune utilisant `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` |
| 3 | `browser_fill_form` | `350` | `171` | `-51,1 %` | Tableau imbriqué `fields` d'objets (`element`, `target`, `name`, enum `type` `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55,9 %` | `text`, `regex`, `filename` ; explicitement documenté comme « plus économique que la capture de l'instantané complet » (`"cheaper than capturing the whole snapshot"`) |
| 5 | `browser_drop` | `325` | `223` | `-31,4 %` | `element`, `target`, tableau `paths` et objet `data` avec contraintes `propertyNames` + `additionalProperties` |

Le catalogue complet de 25 outils couvre `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs` et `browser_wait_for`. Notez que `browser_emulate_media` ne perd que `18,7 %` à la minification (`369 → 300`) car ses unions `anyOf` nullables se situent à faible profondeur et doivent rester intactes pour la validité de type. Sur le plan sécurité, `browser_run_code_unsafe` mentionne explicitement une sémantique d'exécution `"RCE-equivalent"` dans son schéma : les équipes doivent donc le restreindre dans les environnements partagés.

---

## Mécanique de coût à deux couches : pourquoi un serveur à 6 049 jetons fait encore déborder la session

### Couche 1 : tolérance en solo vs plafonds en pile multi-serveurs
Si `@playwright/mcp` est l'unique serveur MCP relié à un agent QA dédié, `6 049` jetons par tour (ou `3 782` minifiés) reste gérable — même si le repliement derrière `hardfence mcp-diet` (`387` jetons par tour) récupère encore `5 662` jetons par tour (`-93,6 %`).

Là où `6 049` jetons et **25 outils** deviennent immédiatement problématiques, c'est dans les **piles développeur mixtes** :
- **Plafond strict de 40 outils de Cursor :** monter `@playwright/mcp` (`25` outils) aux côtés de `GitHub MCP` (`158` outils), ou même de `filesystem` (`16` outils) + `docker` (`19` outils), pulvérise la limite de 40 outils de Cursor (`60` outils au total, ou `41` rien qu'avec `playwright` + `filesystem`).
- **Rayon d'explosion du cache de prompt sur poste :** sur notre base à 5 serveurs (`davinci-resolve` 37/39 780 + `libtv` 70/38 413 + `chrome-devtools` 33/9 165 + `editroom` 44/8 502 + `gbrain` 9/3 471 = **`193` outils / `99 331` jetons par tour**), ajouter Playwright non replié propulse le tour 1 au-delà de `105k` jetons. Tout replier derrière `mcp-diet` fige le catalogue combiné à `387` jetons par tour (`-99,6 %` sur la base à 5 serveurs).

### Couche 2 : inflation de l'arbre d'accessibilité et des captures dans `tools/call`
Le véritable multiplicateur de coût de Playwright opère en **couche 2 (`tools/call`)** durant les exécutions E2E multi-étapes :

- **Vidages d'arbre `browser_snapshot` :** Playwright remplace le scraping CSS fragile par des instantanés d'accessibilité ARIA structurés. Sur des tableaux de bord modernes, des flux ou des sites e-commerce, un seul appel `browser_snapshot` non borné — surtout avec `boxes: true` (boîtes englobantes) — injecte **10 000 à 35 000+ jetons** de nœuds d'accessibilité YAML/markdown dans l'historique, rejoués à chaque tour suivant.
- **Captures en ligne et cascades réseau :** appeler `browser_take_screenshot` sans `filename` renvoie les images directement en contexte ; appeler `browser_network_requests` avec `static: true` ou `browser_console_messages` avec `all: true` déverse du bruit sur chaque ressource statique.

**Portes de secours natives couche 2 de Playwright :** `@playwright/mcp` offre aux agents trois défenses natives solides s'il est bien configuré :
1. **`browser_find` au lieu de `browser_snapshot` :** interroge l'arbre d'accessibilité par `text` ou `regex` pour vérifier des assertions sans vider tout l'arbre (`"cheaper than capturing the whole snapshot"`).
2. **Ciblage `depth` et `target` sur `browser_snapshot` :** limite l'instantané à un conteneur `target` précis et une profondeur `depth` bornée plutôt que tout le `document`.
3. **Déchargement disque `filename` sur 8 outils :** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot` et `browser_snapshot` acceptent tous un paramètre `filename` pour enregistrer les sorties sur disque au lieu de les rejouer dans la conversation.

---

## Matrice de comparaison à 6 solutions pour les workflows Playwright

| Solution | Cible principale | Licence / moteur | Transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes sur `@playwright/mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : schémas | Propriétaire ; Anthropic API / Claude Code (`0` processus proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 côté serveur (`tool_search_tool_bm25_20251119`) | **~85 %** de réduction initiale | Réservé à Claude (non portable vers Cursor, Codex CLI ou Antigravity) ; 0 compression d'instantanés en couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` optionnel (>20k chars) | **70 %–97 %** de réduction initiale | Binaires natifs compilés ; pas d'autopsie hors ligne pour le rejeu d'instantanés en couche 2 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : schémas + sécurité | MIT ; binaire Go compilé + Web UI embarquée | `stdio`, `streamable-http`, `sse` | Démon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Utile pour mettre en quarantaine `browser_run_code_unsafe` via approbation, mais lourd pour des scripts E2E solo ; pas de compression couche 2 sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : isolation | MIT ; Node.js + Docker + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés avec interrupteurs par outil et surcharges de métadonnées | Dépend du découpage des espaces | Pratique pour désactiver `browser_run_code_unsafe` par espace, mais exige Docker/BDD et ne replie pas les outils actifs par tour ; maintenance ralentie |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : réponses | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur charges GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de repliement couche 1 ; excelle sur le JSON structuré (ex. `browser_network_requests`), moindre impact sur le YAML ARIA brut |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ; pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour), BM25 `<0.2ms`, `minify_tool_schema()`, plafond `16KB` + `token-autopsy` | **`93,6 %`** sur Playwright (`6 049 → 387`) ; **`99,6 %`** sur 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (sans Web GUI, HTTP ni OAuth) ; exige Python `>=3.11` ; la troncature dure `16KB` coupe proprement les grands `browser_snapshot` au lieu de les compresser sans perte |

---

## Auto-audit CLI en 60 secondes et guide de décision par scénario

Vérifiez si vos sessions Playwright paient des taxes multi-serveurs de couche 1 ou une inflation de rejeu d'instantanés en couche 2 :

```bash
# 1. Auditer le coût de schéma au tour 1 sur vos serveurs MCP stdio configurés (0 appel réseau)
uvx hardfence mcp-audit

# 2. Inspecter 7 jours de transcriptions passées pour repérer l'effet boule de neige des instantanés
uvx hardfence autopsy --days 7

# 3. Replier Playwright + serveurs compagnons à 387 jetons par tour (réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guide de décision
1. **Sessions E2E Playwright autonomes avec `<30` outils au total :** conservez `@playwright/mcp` en direct pour éviter un appel de découverte supplémentaire, mais demandez à votre agent de privilégier `browser_find`, de borner `browser_snapshot` via `depth`/`target` et de passer `filename` sur captures et traces.
2. **Playwright monté avec `chrome-devtools`, `cua-driver`, `github` ou `firecrawl` :** repliez toute la pile `stdio` derrière **`hardfence mcp-diet`** (`387` jetons par tour, `-93,6 %` sur Playwright seul et `-99,6 %` sur la base à 5 serveurs) ou **`mcp-compressor`**.
3. **Équipes d'entreprise devant désactiver ou contrôler `browser_run_code_unsafe` :** utilisez les interrupteurs par outil de **MetaMCP** ou les approbations d'exécution de **`mcpproxy-go`**.
4. **Pipelines exclusivement Claude Code :** activez **Anthropic Tool Search (`defer_loading: true`)** sans dépendance externe.

---

## Foire aux questions (FAQ)

### 1. `@playwright/mcp` (`6 049` jetons / 25 outils) est-il assez léger pour se passer du repliement de schéma ?
Si Playwright est votre **seul** serveur MCP dans une session courte, `6 049` jetons par tour reste abordable et éviter `mcp_discover` garde la latence minimale. Dès que Playwright accompagne d'autres outils dev — par exemple `github` (`158` outils / `48 589` jetons) ou `firecrawl` (`39` outils / `52 954` jetons) — ou approche le plafond de 40 outils de Cursor, le repliement via `mcp-diet` (`387` jetons par tour, `-93,6 %`) supprime à la fois le plafond d'outils et la surcharge du tour 1.

### 2. Pourquoi `minify_tool_schema` ne réduit-il Playwright MCP que de `37,5 %` (`6 049 → 3 782`) alors que `mcp-diet` coupe `93,6 %` (`→ 387`) ?
Les champs `description` de Playwright ne totalisent que `499` jetons sur l'ensemble des 25 outils : élaguer la prose rapporte donc peu. Le reste du poids réside dans les contrats structurels — `25/25` `annotations` (`716` jetons), tableaux imbriqués `fields` (`browser_fill_form`) et enums nullables `anyOf` (`browser_emulate_media` ne diminue que de `18,7 %`, de `369` à `300`). Seule la découverte paresseuse (`mcp_discover` + `mcp_invoke`) découple le contexte du tour 1 des 25 schémas complets, descendant à `387` jetons par tour.

### 3. `browser_find`, `browser_snapshot` ou `browser_take_screenshot` : lequel consomme le moins de jetons en couche 2 ?
`browser_find` consomme le moins car il interroge l'arbre ARIA en direct par `text` ou `regex` sans sérialiser tout l'arbre DOM/accessibilité. `browser_snapshot` vient ensuite lorsqu'il est borné avec `target` et `depth` (et `boxes: false`), tandis qu'un `browser_snapshot` sans borne ou un `browser_take_screenshot` en ligne (sans déchargement disque `filename`) consomme 10 à 50 fois plus de jetons au fil des tours.

### 4. Dois-je combiner `hardfence mcp-diet` avec `Terse` ou le déchargement `filename` pour les sessions E2E Playwright ?
Utiliser le paramètre natif `filename` de `@playwright/mcp` sur `browser_snapshot`, `browser_take_screenshot`, `browser_network_requests` et `browser_console_messages` constitue la première ligne de défense la plus propre car les fichiers sur disque ne consomment aucun jeton de conversation. Combiner `mcp-diet` (qui plafonne les réponses débordantes à `16KB`) avec le déchargement `filename` couvre la couche 1 et la couche 2 ; ajouter `Terse` aide surtout lors de l'inspection en ligne de grandes listes JSON réseau.

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de jetons Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` outils = `9 165` jetons par tour)
- [Benchmark de jetons CUA Driver MCP](../tools/cua-driver.md) (`63` outils = `63 122` jetons par tour)
- [Benchmark de jetons Firecrawl MCP](../tools/firecrawl.md) (`39` outils = `52 954` jetons par tour)
- [Index des benchmarks en français](../index.md)
