[English](../../en/tools/chrome-devtools.md) | [简体中文](../../zh-CN/tools/chrome-devtools.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons Chrome DevTools MCP : 33 outils, 9 165 jetons par tour et effet cumulatif en pile multi-serveurs

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec son architecture réelle, ses points forts et ses compromis, parallèlement aux propres contraintes de `hardfence` (`stdio` uniquement aujourd'hui, Python `>=3.11` requis, pas de Web UI ni de proxy HTTP/OAuth, et troncature stricte des réponses à `16KB` / `16 384 B`). Tous les chiffres de schéma peuvent être reproduits hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Mesure locale sur poste (`local_measured`)** : Toutes les métriques de ce benchmark proviennent d'une **Mesure locale sur poste** sur le cache MCP du poste de travail Antigravity (33 schémas d'outils normalisés capturés depuis le serveur Chrome DevTools MCP actif) et mesurés avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Résumé exécutif et instantané du benchmark

Pris isolément, Chrome DevTools MCP paraît trompeusement modéré : **33 outils** consomment **`9 165` jetons bruts par tour** (une moyenne de **`278` jetons par outil**), le plaçant bien en dessous de poids lourds comme [CUA Driver MCP](../tools/cua-driver.md) (`63` outils = `63 122` jetons) ou [Sentry MCP](../tools/sentry.md) (`79` outils = `90 743` jetons), bien qu'il soit environ `51,5 %` plus lourd que [Playwright MCP](../tools/playwright.md) (`25` outils = `6 049` jetons).

Dans les workflows réels d'ingénierie et de création, toutefois, Chrome DevTools MCP fonctionne rarement seul. Sur notre base de référence à 5 serveurs résidents, `chrome-devtools` reste monté en permanence aux côtés de quatre serveurs créatifs et de connaissance (`davinci-resolve` : `37` outils / `39 780` jetons ; `libtv` : `70` outils / `38 413` jetons ; `chrome-devtools` : `33` outils / `9 165` jetons ; `editroom` : `44` outils / `8 502` jetons ; `gbrain` : `9` outils / `3 471` jetons), totalisant **`193` outils = `99 331` jetons par tour**. Le repliement du catalogue avec `hardfence mcp-diet` réduit l'ensemble de la pile à 5 serveurs — ainsi que `chrome-devtools` seul — à **`387` jetons par tour** (`-99,6 %` sur la base à 5 serveurs ; **`-95,8 %`** pour `chrome-devtools` seul).

| Métrique | Valeur mesurée | Contexte technique |
|---|---:|---|
| **Source des données** | `Mesure locale sur poste` | Cache MCP du poste de travail Antigravity (`33` schémas d'outils normalisés) |
| **Outils exposés (`tools/list`)** | `33` | Outils d'interaction, DOM/CSS, console, réseau, Lighthouse, heap et traces |
| **Coût brut du schéma initial** | `9 165` jetons par tour | `parameters` normalisés en `inputSchema` ; injectés à chaque démarrage à froid |
| **Moyenne par outil** | `278` jetons par outil | Plus élevé que `playwright` (`242` jetons par outil) à cause des schémas CSS/émulation/logpoint |
| **Schéma minifié (`minify_tool_schema()`)** | `6 073` jetons | **`-33,7 %`** sur `9 165` jetons bruts via `minify_tool_schema()` (suppression prose et `$schema`) |
| **Proxy replié (`hardfence mcp-diet`)** | `387` jetons par tour | **`-95,8 %`** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Étiquettes de surcharge (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1 555` jetons de description + redondance `$schema` et `pageId` |

---

## Anatomie du schéma et répartition des `top_heavy_tools`

L'inspection des 33 définitions d'outils du schéma Chrome DevTools MCP révèle trois caractéristiques structurelles :

1. **Parcours `parameters` normalisés sans surcharge `outputSchema` ni `annotations` :** Contrairement à `Firecrawl MCP` (`22 865` jetons de `outputSchema`) ou [Playwright MCP](../tools/playwright.md) (`716` jetons d'`annotations` MCP), `chrome-devtools` comporte `0` bloc `outputSchema` et `0` bloc `annotations`. L'ensemble des `9 165` jetons réside dans les noms d'outils, `1 555` jetons de prose `description` et les définitions de paramètres JSON Schema.
2. **Modèle répétitif JSON Schema 2020-12 et `pageId` :** Chacun des `33` outils répète `"$schema": "https://json-schema.org/draft/2020-12/schema"` et `"additionalProperties": false`, tandis que `31` des `33` outils répètent exactement l'objet de propriété `"pageId": {"description": "Targets a specific page by ID.", "type": "number"}`.
3. **Matrices multi-enums denses et manuels opérationnels sur les outils de débogage :** Cinq outils seulement représentent **`2 905` jetons bruts (`31,7 %` de tout le serveur)** :

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Réduction | Facteur principal du poids du schéma |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39,0 %` | 11 propriétés (`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders`, etc.) + 5 jeux d'enums |
| 2 | `get_css_styles` | `602` | `266` | `-55,8 %` | `description` de `307` jetons expliquant l'ordre de cascade, `[overloaded]`, résolution `var()` et pagination |
| 3 | `set_logpoints` | `587` | `147` | `-75,0 %` | `description` de `248` jetons + exemples de syntaxe logpoint en ligne sur `logpoints` et `pageId` |
| 4 | `evaluate_script` | `581` | `316` | `-45,6 %` | 8 propriétés (`function`, `args`, enum `format` `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16,1 %` | 6 propriétés dont un enum `types` à 20 valeurs (`"log"`, `"debug"`, `"info"`, …, `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` |

Sur toute la surface de 33 outils (`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`), la minification déterministe (`minify_tool_schema()`) réduit `9 165 → 6 073` jetons (`-33,7 %`), principalement en élaguant la prose de `get_css_styles` et `set_logpoints` tout en conservant les enums obligatoires (`emulate`, `list_console_messages`) qui laissent plus de 6 000 jetons exposés.

---

## Mécanique de coût à deux couches : taxe de schéma vs boule de neige à l'exécution

### Couche 1 : résidence permanente et vulnérabilité au TTL du cache
À `9 165` jetons, `chrome-devtools` déclenche rarement l'alerte lorsqu'il est testé seul. Le problème est sa **résidence permanente**. L'inspection navigateur reste couramment activée dans les configurations MCP globales pendant que les ingénieurs travaillent sur du code backend, du DevOps ou — comme documenté dans notre [benchmark MCP Vidéo](../roundups/video-mcp-token-benchmark.md) — des pipelines de post-production (`193` outils = `99 331` jetons par tour sur les 5 serveurs ; `232` outils > `118 000` lorsque les `39` outils ≈ `19 341` jetons par tour de `comfy-mcp`, mesurés à `17 510` en live v0.10.0, sont montés).

Chaque pause de 5 minutes en attendant un build, un audit Lighthouse ou un rendu local fait expirer le cache de prompt du fournisseur, transformant ce bloc de `9 165` jetons (plus tous les serveurs co-montés) en une nouvelle écriture de préfixe non mise en cache. Pire encore, monter `chrome-devtools` (`33` outils) avec un seul grand serveur comme `github` (`158` outils) dépasse immédiatement le plafond de 40 outils de Cursor sans proxy de découverte.

### Couche 2 : effet boule de neige des charges utiles `tools/call` (instantanés, traces et journaux console)
Même après repliement de la couche 1 à `387` jetons, Chrome DevTools MCP peut faire exploser le contexte en milieu de session via les réponses **couche 2 (`tools/call`)** — qui sont rejouées à chaque tour suivant dans l'historique :

- **Inflation complète de l'arbre d'accessibilité :** appeler `take_snapshot` sur une SPA complexe (surtout avec `verbose: true`) renvoie des milliers de nœuds d'accessibilité dotés d'UID. Pire encore, **7 outils d'action** (`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`) exposent un booléen `includeSnapshot` ; le passer à `true` réinjecte tout un instantané d'accessibilité dans l'historique après chaque clic ou frappe.
- **Déluges réseau et console non paginés :** appeler `list_console_messages` avec `includeStackTraces: true` ou `list_network_requests` sans pagination `pageIdx` / `pageSize` peut déverser des mégaoctets de requêtes de traceurs tiers et de piles d'appels minifiées.
- **Diagnostics et médias lourds :** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start` et `take_heapsnapshot` génèrent des charges utiles massives s'ils ne sont pas écrits sur disque.

**Atténuations intégrées au schéma à imposer :** Chrome DevTools MCP expose déjà les leviers nécessaires pour contenir la couche 2 — gardez `includeSnapshot: false` (sa valeur par défaut) sauf si une mutation UI modifie réellement la navigation, passez toujours `pageIdx` et `pageSize` sur `get_css_styles`, `list_console_messages` et `list_network_requests`, et fournissez `filePath` ou `outputDirPath` (supporté sur **9 outils** : `evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`) afin que les artefacts lourds restent sur disque hors de la transcription LLM.

---

## Matrice de comparaison à 6 solutions pour les piles MCP navigateur et dev

| Solution | Cible principale | Licence / moteur | Transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes sur `chrome-devtools` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : schémas | Propriétaire ; Anthropic API / Claude Code (`0` processus proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 côté serveur (`tool_search_tool_bm25_20251119`) | **~85 %** de réduction initiale | Lié à Claude API / Claude Code ; non portable vers Cursor, Codex CLI ou Antigravity ; 0 compression couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` optionnel (>20k chars) | **70 %–97 %** de réduction initiale | Exige des extensions natives compilées ; pas d'autopsie hors ligne ni d'analyse de chute de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : schémas + sécurité | MIT ; binaire Go compilé + Web UI embarquée | `stdio`, `streamable-http`, `sse` | Démon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Démon + Web UI ajoutent du poids opérationnel pour le débogage local ; pas de compression JSON couche 2 sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : isolation | MIT ; Node.js + Docker + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés avec interrupteurs par outil et surcharges de métadonnées | Dépend du découpage des espaces | Pile Docker/BDD lourde ; pas de repliement BM25 par tour dans un espace actif ; maintenance amont ralentie |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : réponses | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur charges GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de réduction couche 1 (`9 165` jetons par tour restent intacts) ; surcoût d'amorçage unique ; idéal sous un proxy couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ; pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour), BM25 `<0.2ms`, `minify_tool_schema()`, plafond `16KB` + `token-autopsy` | **`95,8 %`** seul (`9 165 → 387`) ; **`99,6 %`** sur 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (sans Web GUI, HTTP ni OAuth) ; exige Python `>=3.11` ; troncature dure `16KB` supprimant les lignes DOM/réseau excédentaires au lieu d'une sérialisation sans perte |

### Comparaison pratique sur les charges navigateur
- **Là où `hardfence` gagne :** si `chrome-devtools` (`33` outils, `9 165` jetons) réside dans une pile de 5 serveurs sur poste (`193` outils = `99 331` jetons), `mcp-diet` réduit toute la surface du tour 1 à `387` jetons par tour (`-99,6 %`) sans dépendance externe, tandis que son rail de troncature `16KB` empêche un `take_snapshot` ou `list_network_requests` non paginé d'exploser la session.
- **Là où `Terse` ou `filePath` l'emporte sur `hardfence` :** la troncature dure `16KB` coupe proprement les entrées réseau ou règles CSS en queue avec des indications de pagination, alors que `Terse` préserve 100 % des tableaux JSON structurés (comme les métadonnées `list_network_requests`) avec `40 %–80 %+` de compression, et le paramètre natif `filePath` de Chrome DevTools conserve traces et instantanés complets sur disque pour un `grep` sélectif.
- **Là où `mcp-compressor` / `mcpproxy-go` l'emportent :** si votre Chrome DevTools MCP tourne sur HTTP Streamable distant dans un conteneur CI ou avec des MCP communautaires non audités exigeant une quarantaine TPA, `mcp-compressor` ou `mcpproxy-go` gèrent des transports et contrôles absents de `hardfence` (limité à `stdio`).

---

## Auto-audit CLI en 60 secondes et guide de décision par scénario

Exécutez un audit local hors ligne sur votre configuration MCP active en moins de 60 secondes :

```bash
# 1. Mesurer le poids du schéma au tour 1 sur tous les serveurs MCP stdio configurés
uvx hardfence mcp-audit

# 2. Analyser 7 jours de journaux pour distinguer chutes de cache et inflation couche 2
uvx hardfence autopsy --days 7

# 3. Replier les piles multi-serveurs lourdes à 387 jetons par tour (entièrement réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guide de décision
1. **Utilisation exclusive de Claude Code :** activez **Anthropic Tool Search (`defer_loading: true`)** pour ~85 % de réduction initiale sans proxy, et passez `filePath` sur les traces et captures.
2. **Montage de `chrome-devtools` dans une station `stdio` mixte (Claude Code, Cursor, Codex CLI, Antigravity) :** encapsulez votre `.mcp.json` avec **`hardfence mcp-diet`** (`99 331 → 387` jetons par tour sur la base à 5 serveurs) ou **`mcp-compressor`** (`70 %–97 %`).
3. **Uniquement des assertions UI headless et saisies de formulaires (sans cascade CSS, logpoints ni heap snapshots) :** envisagez de passer à [Playwright MCP](../tools/playwright.md) (`25` outils = `6 049` jetons) pour économiser `3 116` jetons bruts d'emblée, ou utilisez les espaces MetaMCP pour détacher DevTools durant les sessions purement backend.
4. **Analyse répétée de gros journaux réseau JSON :** empilez **Terse** sous votre proxy de repliement couche 1 et imposez la pagination `pageIdx`/`pageSize`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi Chrome DevTools MCP coûte-t-il 9 165 jetons pour seulement 33 outils — et pourquoi est-ce critique sur une pile de 5 serveurs ?
Même sans `outputSchema` ni `annotations`, Chrome DevTools MCP embarque `1 555` jetons d'instructions verbeuses (`get_css_styles` utilise à lui seul `307` jetons de prose ; `set_logpoints` `248`), des matrices multi-enums denses (`emulate` à `712` jetons, enum `types` à 20 entrées de `list_console_messages`) et 31–33 répétitions de `$schema` et `pageId`. Dans une pile réelle de 5 serveurs (`davinci-resolve` 37/39 780 + `libtv` 70/38 413 + `chrome-devtools` 33/9 165 + `editroom` 44/8 502 + `gbrain` 9/3 471 = `193` outils / `99 331` jetons), le laisser actif en permanence empêche la consolidation du cache et rapproche Cursor de sa limite de 40 outils.

### 2. Chrome DevTools MCP (`9 165` jetons) vs Playwright MCP (`6 049` jetons) : lequel consomme le moins de jetons ?
Sur les schémas initiaux de couche 1, [Playwright MCP](../tools/playwright.md) est **34,0 % plus léger** (`6 049` contre `9 165` jetons, avec `25` outils contre `33`). Cependant, Playwright ne propose pas `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot` ni `lighthouse_audit` au niveau CDP. Choisissez Playwright pour des tests E2E sobres et Chrome DevTools lorsque l'inspection CDP en direct est nécessaire — ou repliez les deux derrière `mcp-diet` (`387` jetons par tour).

### 3. Comment `includeSnapshot: false`, `pageSize`/`pageIdx` et `filePath` stoppent-ils l'effet boule de neige de couche 2 ?
Conserver `includeSnapshot: false` empêche `click`, `fill`, `drag` et `hover` de réinjecter l'arbre d'accessibilité complet après chaque interaction. Renseigner `pageIdx` et `pageSize` borne les tranches renvoyées par `get_css_styles`, `list_console_messages` et `list_network_requests`. Passer `filePath` ou `outputDirPath` sur les 9 outils compatibles écrit captures, heap snapshots, rapports Lighthouse et traces directement sur disque afin qu'ils ne rejouent jamais dans les tours LLM suivants.

### 4. `defer_loading`, `mcp-compressor` ou `hardfence mcp-diet` peuvent-ils replier `chrome-devtools` sans casser le suivi de `pageId` ou `uid` ?
Oui. Les proxies de repliement ne résument ou ne récupèrent à la demande les définitions d'outils qu'au moment de la découverte (`mcp_discover` / `get_tool_schema`) ; dès que l'agent appelle `select_page`, `take_snapshot` ou `click` via `mcp_invoke`, les arguments JSON exacts (`pageId`, `uid`) et la session Chromium avec état traversent sans altération vers le processus Chrome DevTools MCP sous-jacent.

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et Création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de jetons Playwright MCP](../tools/playwright.md) (`25` outils = `6 049` jetons par tour)
- [Benchmark de jetons CUA Driver MCP](../tools/cua-driver.md) (`63` outils = `63 122` jetons par tour)
- [Benchmark de jetons Sentry MCP](../tools/sentry.md) (`79` outils = `90 743` jetons par tour)
- [Index des benchmarks en français](../index.md)
