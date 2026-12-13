[English](../../en/tools/github.md) | [简体中文](../../zh-CN/tools/github.md) | [Index des benchmarks](../index.md)

# Benchmark MCP GitHub : taille estimée des schémas, optimisation et sources vérifiables

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses points forts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont documentées en toute transparence.

GitHub est généralement le tout premier serveur Model Context Protocol (MCP) qu'une équipe d'ingénierie connecte à Claude Code, Cursor, Codex CLI ou Antigravity. Donner à un agent de codage un accès direct aux pull requests, revues de code, journaux Actions, issues, règles de dépôt et alertes Dependabot transforme les changements de fenêtre en une seule boucle conversationnelle.

Les snapshots officiels GitHub MCP contiennent 158 outils distincts. Le catalogue tools/list est estimé à 48 589 jetons de schéma, puis 35 342 après minification (27,3 % de réduction). Environ 80,2 % proviennent de inputSchema. Ce ne sont pas des coûts mesurés par tour. [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Extraction de schéma de dépôt public`** (`public_repo_extracted`)
- **Référence de preuve (`evidence_ref`) :** `https://github.com/github/github-mcp-server` (commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, hors 7 `*_output.snap`)
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sur JSON UTF-8 compact (identique sur les 50 outils de cette matrice)
- **Avertissement sur les instantanés et options :** les `158` outils uniques ont été extraits de `159` fichiers instantanés dans `pkg/github/__toolsnaps__/*.snap` (hors 7 instantanés de test de schéma de sortie `*_output.snap`). Un outil, `get_job_logs`, propose deux variantes mutuellement exclusives selon le drapeau de fonctionnalité (`get_job_logs.snap` vs `get_job_logs_actions.snap`). Le nombre d'outils à l'exécution varie si vous restreignez le serveur via `--toolsets`.

| Métrique | Valeur | Impact d'ingénierie |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **158** | Dépasse la limite de `40` outils de Cursor (`3,95x`) et le plafond de `128` fonctions OpenAI/VS Code (`1,23x`) |
| **Poids brut du schéma (`raw_tokens`)** | **48 589** jetons par tour | `162 821` B de JSON compact injectés dans le contexte système du tour 1 |
| **Poids moyen (`avg_tokens_per_tool`)** | **308** jetons par outil | Moyenne modérée par outil masquée par l'étendue extrême du catalogue |
| **Poids minifié (`minified_tokens`)** | **35 342** jetons par tour | Seulement **-27,3 %** via `minify_tool_schema()` ; `inputSchema` reste massif |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-99,2 %** | `48 589 → 387` jetons par tour |
| **Étiquettes de surcharge (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80,2 %` (`38 972` jetons) résident dans les paramètres `inputSchema` |

À titre de comparaison sur poste de travail, notre base de référence à 5 serveurs (`davinci-resolve` `37` outils / `39 780` jetons, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471`) totalise **193 outils = 99 331 jetons par tour** (`387` jetons par tour repliés, `-99,6 %`). GitHub MCP consomme à lui seul près de la moitié (`48,9 %`) de tout ce budget à cinq serveurs — et `2,5x` l'empreinte d'un serveur `comfy-mcp` autonome (`39` outils ≈ `19 341` jetons par tour).

---

## Pourquoi GitHub MCP consomme 48 589 jetons par tour : anatomie et coût à deux couches

### Couche 1 : densité des paramètres `tools/list` (`80,2 %` `inputSchema`) et plafonds clients

Contrairement à `sentry` (où `outputSchema` génère 51,1 % de la charge utile) ou `filesystem` (où les descriptions en prose et métadonnées dominent), `github/github-mcp-server` contient **zéro jeton `outputSchema` et zéro jeton `annotations`** dans ses instantanés d'outils. La ventilation de ses `48 589` jetons bruts par clé JSON de premier niveau montre pourquoi l'élagage de schéma reste peu efficace ici :

- **`inputSchema` : `38 972` jetons (`80,2 %`)** sur `158` outils — filtres profondément imbriqués, répartiteurs polymorphes `method` et enums exhaustifs de l'API REST/GraphQL GitHub.
- **`description` : `6 542` jetons (`13,5 %`)** — résumés concis par outil (`~41` jetons par outil en moyenne).
- **`name` : `951` jetons (`2,0 %`)** — les `2 124` jetons restants proviennent de l'enveloppe JSON structurelle sur 158 entrées.

Comme 80,2 % des octets résident dans les arbres de propriétés `inputSchema`, la minification des descriptions et métadonnées ne réduit `48 589` jetons qu'à `35 342` (`-27,3 %`). Cela laisse encore **158 outils** et **35k+ jetons** à chaque tour — brisant immédiatement le **plafond de 40 outils de Cursor** et la **limite de 128 fonctions d'OpenAI / VS Code**, et forçant les clients soit à rejeter le serveur, soit à ignorer silencieusement les outils en fin de catalogue.

Le catalogue couvre au moins une douzaine de domaines fonctionnels : GitHub Actions (`actions_*`, `get_job_logs`), Issues, Sub-issues et artefacts/dépendances, Pull Requests et fils de revue, Projects v2, Repository Rulesets, Custom Properties, analyse de sécurité Code/Secret/Dependabot et avis globaux, assignation/revue Copilot (`assign_copilot_to_issue`, `request_copilot_review`), Automations, Discussions, Gists et Notifications. Pourtant, une session de codage typique n'invoque que 4 à 6 outils de PR, d'issue ou d'Actions.

#### Top 5+1 des outils les plus lourds dans `github/github-mcp-server`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Facteur structurel de surcharge |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2 125** | **1 259** | `inputSchema` de profondeur 4 avec enum polymorphe `method` à 10 valeurs (`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter` et `field_name` |
| 2 | `custom_properties_write` | **1 176** | **524** | Schéma `properties` imbriqué sur 6 niveaux couvrant `enterprise`, `level`, `org`, `owner`, `properties` et `repo` |
| 3 | `issue_write` | **1 138** | **627** | Schéma de profondeur 3 multiplexant `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method` et `milestone` |
| 4 | `repository_ruleset_read` | **1 005** | **626** | Schéma de recherche multi-portée (`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | Schéma de gouvernance des règles de profondeur 3 (`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(notable)* | `actions_list` | **782** | **593** | Embarque un **enum `event` à 32 valeurs** dans `workflow_runs_filter` (`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch`, etc.) plus un enum `method` à 4 valeurs |

La mise en cache des prompts n'élimine pas cette taxe de couche 1. Dans les sessions réelles, changer de branche git, attendre plus de 5 minutes un pipeline CI ou une suite de tests (expirant le TTL standard de 5 minutes du cache), lancer des sous-agents parallèles (chacun payant un nouveau chargement de préfixe de `48 589` jetons) ou déclencher une compaction de contexte provoque à répétition des lectures non mises en cache ou des surcoûts d'écriture de cache — tandis que les 158 définitions continuent de diluer l'attention lors du choix d'outil.

### Couche 2 : boule de neige des réponses `tools/call` sur les charges utiles GitHub

Une fois qu'un outil est appelé, la **couche 2 (gonflement des réponses)** amplifie la dépense. Appeler `pull_request_read` sur un diff de PR multi-fichiers, interroger `list_issues` ou `search_code` sans pagination stricte, ou récupérer des journaux CI bruts via `get_job_logs` injecte des dizaines de kilooctets de JSON REST/GraphQL GitHub répétitif (`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`) dans la transcription. Chaque tour suivant rejoue cette charge jusqu'à la compaction. Fait notable : **Terse** a benchmarké de manière indépendante des charges JSON de l'API GitHub et mesuré une **réduction de `59,1 %` des jetons** uniquement par déduplication des clés et structures répétées — prouvant l'ampleur du bruit structurel dans les réponses de l'API GitHub.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP sur GitHub MCP

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à Anthropic API & Claude Code (n'aide ni le plafond 40 de Cursor ni Codex CLI) ; aucune compression de charge en couche 2 |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` ; compression multi-niveaux + `--shrinkfit` (>20 000 chars) | **70 %–97 %** de réduction initiale | Exige des binaires natifs compilés Rust/PyO3/napi-rs ; pas d'autopsie hors ligne ni d'analyse des lectures non-MCP |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine TPA et SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Démon persistant + validation de quarantaine ajoutent du poids ; pas de compression JSON couche 2 sans perte |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces avec interrupteurs par outil et points d'accès unifiés | Dépend du découpage manuel | Exige Docker/Node.js + BDD ; pas de repliement BM25 automatique par tour dans un espace actif ; retards de maintenance signalés |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`, vérifiée aller-retour) + deltas | **59,1 %** sur charges API GitHub ; **40 %–80 %+** sur JSON verbeux | **Ne replie pas les schémas de couche 1** — les 158 outils (`48 589` jetons) chargent encore d'emblée sauf empilement sous un proxy couche 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour) via BM25 `<0.2ms` + `minify_tool_schema()` + plafond `16KB` + `token-autopsy` | **99,2 %** sur GitHub (`48 589 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (ne peut pas servir de proxy aux points d'accès HTTP/OAuth GitHub Copilot distants) ; exige **Python >=3.11** ; **troncature dure `16KB` (`16 384 B`)** plutôt qu'un encodage sans perte à la Terse |

### `--toolsets` amont vs proxy de repliement vs empilement avec `Terse`

`github/github-mcp-server` propose un drapeau CLI `--toolsets` (ex. `--toolsets repos,issues,pull_requests`) qui retire au démarrage les domaines inutilisés comme `projects`, `custom_properties` ou `security_advisories`. C'est utile si votre workflow est statique — mais même une tranche de 3 toolsets laisse souvent 45 à 60 outils exposés (dépassant toujours le plafond de 40 outils de Cursor) et conserve des schémas lourds comme `issue_write` (`1 138` jetons).

Pour les configurations `stdio` locales (`docker run -i ghcr.io/github/github-mcp-server` ou binaire `github-mcp-server stdio`), encapsuler le serveur dans **`hardfence mcp-diet`** condense les 158 outils à `387` jetons par tour (`-99,2 %`) et applique un plafond `16KB` sur les vidages `get_job_logs` démesurés. Si vous extrayez aussi de grandes listes JSON multi-éléments via `list_issues` ou `pull_request_read` entre `16KB` et `50KB` où tronquer la queue pénalise, **empilez Terse sous `mcp-diet` (ou `mcp-compressor`)** pour cumuler le repliement de `-99,2 %` en couche 1 et la compression de `59,1 %` de Terse sur les charges API GitHub. À l'inverse, si vous vous connectez au **point d'accès MCP HTTP/OAuth distant** de GitHub plutôt qu'en `stdio` local, utilisez **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`**, car `hardfence` ne supporte pas aujourd'hui le transport HTTP/OAuth.

---

## Auto-audit CLI en 60 secondes et matrice de décision

Mesurez hors ligne votre empreinte GitHub MCP active avant de réécrire vos configurations :

```bash
# 1. Audit en lecture seule des serveurs MCP stdio locaux configurés (0 appel réseau)
uvx hardfence mcp-audit

# 2. Attribuer les 7 derniers jours de consommation (schémas couche 1 vs charges couche 2 vs chutes de cache)
uvx hardfence autopsy --days 7
```

**Guide de décision pour GitHub MCP :**
1. **Claude Code / Anthropic API uniquement :** activez `defer_loading: true` pour un allègement de ~85 % en couche 1 sans middleware, et gardez `--toolsets` ciblé si vous ne touchez jamais à Projects ou Rulesets.
2. **Cursor (plafond `40` outils) ou OpenAI/VS Code (plafond `128` outils) en `stdio` local :** encapsulez `github-mcp-server` avec **`hardfence mcp-diet`** (`387` jetons par tour, zéro dépendance externe), **`mcpproxy-go`** (si vous voulez aussi la quarantaine TPA sur des serveurs tiers) ou **`mcp-compressor`**.
3. **Point d'accès MCP GitHub HTTP / OAuth distant :** choisissez **`mcp-compressor`** ou **`mcpproxy-go`** (`hardfence` étant limité à `stdio`).
4. **Boucles intensives de revue de PR et tri d'issues :** empilez **`Terse`** derrière votre proxy de couche 1 pour réduire de `59,1 %` le JSON répétitif de l'API REST/GraphQL GitHub sans troncature.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `github/github-mcp-server` consomme-t-il 48 589 jetons sur 158 outils, et pourquoi la minification de schéma (`35 342` jetons) ne coupe-t-elle que 27,3 % ?
Parce que `80,2 %` (`38 972` jetons) de la charge utile de schéma de GitHub MCP se trouve dans les paramètres `inputSchema` plutôt que dans les descriptions textuelles (`13,5 %`) ou `outputSchema` (`0` jeton). Des outils comme `projects_write` (`2 125` bruts / `1 259` minifiés), `custom_properties_write` (`1 176` / `524`, profondeur 6) et `actions_list` (avec un enum `event` à 32 valeurs) conservent l'essentiel de leur poids en octets même après suppression des espaces et docstrings. Le repliement de la surface `tools/list` via chargement paresseux BM25 (`mcp-diet` → `387` jetons, `-99,2 %`) ou `defer_loading` est indispensable pour éliminer les `35 342` jetons restants.

### 2. L'option `--toolsets` peut-elle réduire GitHub MCP sans proxy, et quand `mcp-diet` ou `mcp-compressor` restent-ils nécessaires ?
Oui — passer `--toolsets repos,issues,pull_requests` supprime des domaines inutilisés comme GitHub Projects v2, Rulesets et Dependabot. Toutefois, `--toolsets` expose encore des dizaines de schémas d'emblée à chaque tour, dépasse fréquemment la limite de `40` outils de Cursor dès qu'on ajoute 2 ou 3 autres serveurs MCP, et impose de modifier la configuration manuellement dès qu'un besoin ponctuel d'Actions ou de Security advisories survient. Un proxy BM25 (`mcp-diet`, `mcp-compressor` ou `mcpproxy-go`) garde les `158` outils consultables à la demande tout en maintenant le coût du tour 1 plat.

### 3. Comment `hardfence` (`387` jetons, `stdio` uniquement) et `Terse` (`59,1 %` de réduction sur les charges API GitHub) se complètent-ils ?
Ils ciblent des couches orthogonales. `hardfence mcp-diet` réduit l'en-tête de schéma `tools/list` de `48 589` jetons à `387` jetons par tour (`-99,2 %`) et applique un rail de troncature sécuritaire de `16KB` (`16 384 B`) sur les vidages géants comme `get_job_logs`. `Terse` opère sur les réponses `tools/call` sans replier les schémas, dédupliquant sans perte les clés JSON GitHub répétées (`user`, `labels`, `html_url`) de `59,1 %` sur les charges API GitHub. Les empiler coupe à la fois la taxe initiale et la croissance de l'historique en session.

### 4. Pourquoi 158 outils GitHub brisent-ils les plafonds de 40 outils de Cursor et 128 fonctions d'OpenAI, et quels proxies résolvent ce blocage ?
Les clients imposent des plafonds stricts au nombre de déclarations d'outils envoyées par requête d'inférence (`40` dans Cursor, `128` dans OpenAI/VS Code). Charger `github/github-mcp-server` seul (`158` outils) dépasse aussitôt les deux limites. Les proxies qui remplacent le catalogue amont par 2 à 5 méta-outils de découverte/invocation — dont `hardfence mcp-diet` (`mcp_discover` + `mcp_invoke`), Atlassian Labs `mcp-compressor` (`get_tool_schema` + `invoke_tool`) et `mcpproxy-go` (`retrieve_tools`, `describe_tool`, `call_tool_*`) — maintiennent le compteur d'outils client sous la dizaine tout en préservant l'accès aux `158` opérations GitHub.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [GitLab MCP (`14 601` jetons)](../tools/gitlab.md) · [Sentry MCP (`90 743` jetons)](../tools/sentry.md) · [Linear MCP (`77 477` jetons)](../tools/linear.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
