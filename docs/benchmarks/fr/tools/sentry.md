[English](../../en/tools/sentry.md) | [简体中文](../../zh-CN/tools/sentry.md) | [Index des benchmarks](../index.md)

# Benchmark de coût en jetons Sentry MCP : pourquoi 79 outils consomment 90 743 jetons par tour (51,1 % provient d'`outputSchema`)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses atouts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont documentées avec la même transparence.

Connecter Sentry à Claude Code, Cursor, Codex CLI ou Antigravity permet à un agent de récupérer directement traces de pile de production, spans de trace, règles d'alerte et analyses Seer AI aux côtés de votre dépôt. Pourtant, une sonde `stdio` locale en direct sur [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) révèle l'un des chocs de jetons les plus brutaux de tout le benchmark de 50 outils : **`79` outils consomment `90 743` jetons à chaque tour (`1 149` jetons par outil en moyenne)**.

Cela signifie qu'**un seul serveur Sentry MCP consomme presque autant de jetons qu'un poste de travail complet à cinq serveurs** (`193` outils = `99 331` jetons par tour sur `davinci-resolve`, `libtv`, `chrome-devtools`, `editroom` et `gbrain`), et dépasse `comfy-mcp` (`39` outils ≈ `19 341` jetons par tour) d'un facteur **`4,69x`**. Plus saisissant encore : **plus de la moitié des `90 743` jetons de Sentry (`46 344` jetons, soit `51,1 %`) provient des définitions de type de retour `outputSchema`** attachées à 72 de ses 79 outils — dont un seul outil, `get_issue_details`, dont l'`outputSchema` pèse à lui seul **`4 837` jetons**.

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Mesure locale sur poste`** (`local_measured`)
- **Référence de preuve (`evidence_ref`) :** `Sonde stdio locale (mcp_probe.probe_server) : npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sur JSON UTF-8 compact (identique sur les 50 outils de cette matrice)
- **Note sur les limites clients :** avec `79` outils, `@sentry/mcp-server` dépasse immédiatement le **plafond de `40` outils de Cursor (`1,98x`)** avant même d'ajouter le moindre serveur Git, navigateur ou système de fichiers.

| Métrique | Valeur | Impact d'ingénierie |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **79** | Près de `2x` le plafond de `40` outils de Cursor à lui seul |
| **Poids brut du schéma (`raw_tokens`)** | **90 743** jetons par tour | `292 632` B de JSON compact (`~45 %` d'une fenêtre de 200k) au tour 1 |
| **Poids moyen (`avg_tokens_per_tool`)** | **1 149** jetons par outil | Plus dense par outil que `davinci-resolve` (`1 075` jetons par outil) |
| **Poids minifié (`minified_tokens`)** | **29 804** jetons par tour | **-67,2 %** via `minify_tool_schema()` supprimant `outputSchema` et métadonnées — mais `29,8k` reste trop lourd |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-99,6 %** | `90 743 → 387` jetons par tour |
| **Étiquettes de surcharge (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `46 344` jetons (`51,1 %`) sont des `outputSchema` sur 72/79 outils |

Placé à côté de notre poste de référence à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 outils, 99 331 jetons par tour → 387 repliés, `-99,6 %`**), Sentry (`90 743` jetons) atteint **91,4 % de toute cette base à cinq serveurs** en un seul serveur.

---

## Pourquoi Sentry MCP consomme 90 743 jetons par tour : explosion `outputSchema` et vidages couche 2

### Couche 1 : `outputSchema` (`51,1 %`) + entrées de règles et moniteurs de profondeur 6

La décomposition des `90 743` jetons bruts de `@sentry/mcp-server` par clé JSON de premier niveau révèle la cause exacte :

- **`outputSchema` : `46 344` jetons (`51,1 %`)** sur **72 des 79 outils** — miroirs JSON Schema exhaustifs des objets de réponse de l'API Sentry (`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests`, etc.).
- **`inputSchema` : `34 148` jetons (`37,6 %`)** sur `79` outils — tirés par les schémas de règles d'alerte, moniteurs de métriques et recherche de traces de profondeur 5/6.
- **`description` : `5 648` jetons (`6,2 %`)** (`~71` jetons par outil).
- **`annotations` : `1 710` jetons (`1,9 %`)**, **`title` : `422` jetons**, **`name` : `408` jetons** et **`_meta` : `62` jetons** (sur 2 outils).

Comme `minify_tool_schema()` supprime `outputSchema`, `annotations`, `title`, `_meta` et `$schema` tout en préservant `100 %` des contrats `inputSchema`, la minification réduit Sentry de **-67,2 %** (`90 743 → 29 804` jetons). Pourtant, **`29 804` jetons sur `79` outils consomment encore ~15 % d'une fenêtre de 200k à chaque tour** et violent toujours le plafond de 40 outils de Cursor. Seul le repliement paresseux BM25 (`hardfence mcp-diet` → `387` jetons par tour, `-99,6 %`) supprime simultanément le poids d'`outputSchema` et le catalogue `inputSchema` de `29,8k`.

#### Top 5+ des outils les plus lourds dans `@sentry/mcp-server`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Facteur structurel de surcharge |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5 295** | **308** | **`outputSchema` pèse à lui seul `4 837` jetons (`91,3 %`, `16 322` chars)** couvrant 11 objets imbriqués (`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`), alors que `inputSchema` ne fait que `321` jetons |
| 2 | `get_alert_rule` | **2 966** | **279** | `outputSchema` = `2 513` jetons contre `inputSchema` = `333` jetons |
| 3 | `get_issue_activity` | **2 304** | **257** | `outputSchema` = `1 957` jetons contre `inputSchema` = `258` jetons |
| 4 | `get_agent_conversation_details` | **2 209** | **332** | `outputSchema` = `1 705` jetons contre `inputSchema` = `345` jetons |
| 5 | `update_alert_rule` | **2 207** | **1 033** | **Double surcharge** : `inputSchema` de profondeur 6 (`1 241` jetons : `triggers`, `actionFilters`, `addProjectSlugs`, etc.) **plus** `outputSchema` (`786` jetons) |

Juste derrière le top 5 suivent cinq autres outils à `~2 000` jetons : `get_replay_details` (`2 084` bruts / `451` minifiés), `search_traces` (`2 058` / `694`, profondeur 5), `create_alert_rule` (`2 003` / `809`, profondeur 6), `update_metric_monitor` (`1 977` / `954`, profondeur 6) et `create_metric_monitor` (`1 956` / `923`, profondeur 6). Dans une boucle classique de correction de bug, attendre 6 minutes pour reproduire une erreur localement ou relancer les tests fait expirer le TTL de 5 minutes du Prompt Cache — refacturant `90 743` jetons au prompt suivant si la couche 1 n'est pas repliée.

### Couche 2 : vidages JSON de stacktraces, breadcrumbs, traces et replays

Sentry est tout aussi redoutable en **couche 2 (réponses `tools/call`)**. Inspecter une vraie erreur de production via `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details` ou `get_profile_details` renvoie des trames de pile profondément imbriquées, des lignes de contexte source, des en-têtes de requête, des fils d'Ariane et des arbres Seer/span. Une fois ajoutés à la transcription, ces vidages JSON de plusieurs kilooctets sont rejoués à chaque tour d'édition de code jusqu'à la compaction.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP sur Sentry MCP

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à Anthropic API & Claude Code (n'aide ni le plafond 40 de Cursor ni Codex CLI) ; pas de compression de stacktraces en couche 2 |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` (>20 000 chars) | **70 %–97 %** de réduction initiale | Dépendances natives Rust/PyO3/napi-rs ; pas d'autopsie hors ligne ni d'analyse de chute de cache |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine TPA et SARIF | Forte réduction BM25 (contourne le plafond 40 outils) | Démon persistant + validation de quarantaine ajoutent du poids ; pas de compression JSON couche 2 sans perte |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces avec interrupteurs par outil (ex. masquer les CRUD d'alertes/moniteurs) | Dépend des bascules/découpages manuels | Exige Docker/Node.js + BDD ; pas de repliement BM25 automatique par tour dans un espace actif ; maintenance ralentie |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`, vérifiée aller-retour) + deltas | **59,1 %** sur API GitHub ; **40 %–80 %+** sur JSON verbeux | **Ne replie pas les schémas de couche 1** — les `90 743` jetons de Sentry (`46 344` en `outputSchema`) chargent toujours d'emblée sans proxy couche 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour) via BM25 `<0.2ms` + `minify_tool_schema()` + plafond `16KB` + `token-autopsy` | **99,6 %** sur Sentry (`90 743 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (ne peut pas relayer le point d'accès HTTP/OAuth distant `mcp.sentry.dev/mcp` de Sentry) ; exige **Python >=3.11** ; **troncature dure `16KB` (`16 384 B`)** au lieu d'un encodage JSON sans perte |

### Sentry HTTP/OAuth distant (`mcp.sentry.dev`) vs `stdio` local (`@sentry/mcp-server`)

Sentry propose à la fois un serveur `stdio` local (`npx -y @sentry/mcp-server --access-token=...`) et un serveur MCP hébergé distant HTTP/OAuth (`https://mcp.sentry.dev/mcp`). Comme `hardfence mcp-diet` est **`stdio` uniquement aujourd'hui** et ne gère ni Streamable HTTP ni les flux OAuth, les équipes utilisant le point d'accès hébergé distant doivent choisir **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`** (si Claude uniquement). Les équipes exécutant `@sentry/mcp-server` en `stdio` local bénéficient avec `hardfence mcp-diet` d'une compression de couche 1 de `-99,6 %` (`90 743 → 387` jetons par tour) et d'une troncature automatique à `16KB` des vidages massifs de stacktraces/breadcrumbs sans aucune dépendance externe — et peuvent empiler **Terse** en dessous pour une compression sans perte des tableaux JSON de traces/événements sous `16KB`–`50KB`.

---

## Auto-audit CLI en 60 secondes et matrice de décision

Vérifiez si l'inflation d'`outputSchema` de Sentry ou les vidages de stacktraces en couche 2 expliquent vos dépenses :

```bash
# 1. Mesurer hors ligne les schémas MCP stdio actifs (0 appel réseau)
uvx hardfence mcp-audit

# 2. Attribuer les 7 derniers jours de consommation (préfixe schéma vs rejeu traces/stacktraces)
uvx hardfence autopsy --days 7
```

**Guide de décision pratique pour Sentry :**
1. **Vous utilisez `stdio` local (`npx -y @sentry/mcp-server`) sur Cursor / Claude Code / Codex / Antigravity ?** Encapsulez-le avec **`hardfence mcp-diet`** (`90 743 → 387` jetons par tour, `-99,6 %`) pour éliminer les `46 344` jetons d'`outputSchema`, contourner le plafond de `40` outils de Cursor et plafonner les vidages de traces à `16KB`.
2. **Vous utilisez le MCP HTTP/OAuth hébergé distant de Sentry (`mcp.sentry.dev`) ?** Déployez **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`** (ou Anthropic `defer_loading: true` sous Claude Code).
3. **Vous analysez de longues traces multi-spans ou listes d'événements où la troncature `16KB` couperait des trames utiles ?** Empilez **`Terse`** derrière votre proxy couche 1, ou utilisez `mcp-compressor --shrinkfit` pour des réponses récupérables >20 000 chars.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `@sentry/mcp-server` consomme-t-il 90 743 jetons sur seulement 79 outils (`1 149` jetons par outil — presque autant qu'un poste complet à 5 serveurs) ?
Dans notre sonde `stdio` en direct, **`46 344` jetons (`51,1 %`) de l'empreinte de `90 743` jetons de Sentry proviennent des définitions `outputSchema`** présentes sur `72` des `79` outils. Par exemple, `get_issue_details` pèse à lui seul **`5 295` jetons bruts**, dont **`4 837` jetons (`91,3 %`) pour son `outputSchema`** couvrant 11 objets de retour imbriqués (`issue`, `event`, `seer`, `replays`, `suspectCommit`, etc.), contre seulement `321` jetons pour `inputSchema`.

### 2. Pourquoi `minify_tool_schema()` réduit-il Sentry de `90 743` à `29 804` jetons (`-67,2 %`), et pourquoi `29 804` reste-t-il trop élevé ?
`minify_tool_schema()` supprime `outputSchema`, `annotations` (`1 710` jetons), `title` (`422` jetons), `_meta` et les métadonnées redondantes tout en conservant `100 %` d'`inputSchema`. Cela retire immédiatement `60 939` jetons — mais `29 804` jetons de paramètres `inputSchema` de profondeur 5/6 sur `79` outils (`update_alert_rule` `1 033` jetons minifiés, `update_metric_monitor` `954` jetons minifiés) consomment encore ~15 % d'une fenêtre de 200k par tour et dépassent le plafond de 40 outils de Cursor. Le repliement en `mcp_discover` + `mcp_invoke` (`387` jetons par tour, `-99,6 %`) élimine les deux couches du gonflement au tour 1.

### 3. Comment empêcher les stacktraces, breadcrumbs, traces et replays Sentry de saturer le contexte de couche 2 ?
Premièrement, évitez les appels non bornés à `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details` et `get_replay_details` sans filtres ni limites strictes. Deuxièmement, encapsulez Sentry `stdio` derrière **`hardfence mcp-diet`** (plafond dur `16KB` / `16 384 B` avec indices de pagination), **`mcp-compressor --shrinkfit`** (troncature récupérable >20k chars), ou empilez **`Terse`** pour compresser sans perte les tableaux JSON répétitifs de spans/trames de `40 %–80 %+`.

### 4. Quand une équipe doit-elle choisir `mcp-compressor` / `mcpproxy-go` plutôt que `hardfence mcp-diet` pour Sentry MCP ?
Choisissez **`hardfence mcp-diet`** pour exécuter `@sentry/mcp-server` localement via `stdio` avec Python `>=3.11` lorsque vous souhaitez zéro dépendance externe, un repliement fixe à `387` jetons par tour (`-99,6 %`) et des diagnostics hors ligne `token-autopsy`. Choisissez **`mcp-compressor`** ou **`mcpproxy-go`** pour vous connecter au point d'accès HTTP/OAuth hébergé distant de Sentry (`mcp.sentry.dev`), car `hardfence` est `stdio` uniquement aujourd'hui.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [GitHub MCP (`48 589` jetons)](../tools/github.md) · [Cloudflare MCP (`55 112` jetons)](../tools/cloudflare.md) · [Linear MCP (`77 477` jetons)](../tools/linear.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
