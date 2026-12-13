[English](../../en/tools/gitlab.md) | [简体中文](../../zh-CN/tools/gitlab.md) | [Index des benchmarks](../index.md)

# Benchmark de coût en jetons GitLab MCP : 14 601 jetons sur 40 outils de base (et pourquoi les jeux d'outils dynamiques s'étendent à 288)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses atouts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont documentées avec la même transparence.

Les workflows GitLab couvrent les revues de code de merge requests, les fils de diff en ligne, le débogage de pipelines CI/CD, le tri d'issues, les livraisons et les wikis internes. En apparence, le populaire serveur MCP [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) semble bien plus discipliné que les intégrations tentaculaires à 150 outils : dans sa configuration par défaut, il expose **`40` outils de base totalisant `14 601` jetons par tour** — juste sous le plafond de 40 outils de Cursor.

Pourtant, une mesure locale en direct de `@zereight/mcp-gitlab` révèle deux subtilités critiques cachées derrière cette base. Premièrement, **`14 601` jetons par tour (`365` jetons par outil)** reste lourd — tiré à `78,6 %` par des objets `inputSchema` profonds comme `create_merge_request_thread` (`1 713` jetons) — de sorte que la minification de schéma ne retranche que `24,2 %` (`11 068` jetons). Deuxièmement, `@zereight/mcp-gitlab` est piloté par des variables d'environnement (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`) qui étendent sa surface **de `40` outils jusqu'à `288` outils**, multipliant le gonflement du contexte au tour 1 sans repliement derrière un proxy de découverte.

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Mesure locale sur poste`** (`local_measured`)
- **Référence de preuve (`evidence_ref`) :** `Sonde stdio locale (mcp_probe.probe_server) : GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sur JSON UTF-8 compact (identique sur les 50 outils de cette matrice)
- **Avertissement sur l'extension dynamique des toolsets :** la mesure à `40` outils / `14 601` jetons reflète le profil central par défaut de `@zereight/mcp-gitlab`. Activer les jeux d'outils optionnels (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) étend le catalogue **jusqu'à `288` outils** sur 23 catégories. Fait notable, la propre description de `discover_tools` du serveur met explicitement en garde contre `GITLAB_TOOLSETS=all` (`"(loads ~all schemas)"`).

| Métrique | Valeur | Impact d'ingénierie |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **40** (par défaut) | Juste au plafond de `40` outils de Cursor ; grimpe jusqu'à **288** avec tous les toolsets activés |
| **Poids brut du schéma (`raw_tokens`)** | **14 601** jetons par tour | `48 794` B de JSON compact envoyés d'emblée au tour 1 |
| **Poids moyen (`avg_tokens_per_tool`)** | **365** jetons par outil | Densité par outil supérieure à `github` (`308` jetons par outil) |
| **Poids minifié (`minified_tokens`)** | **11 068** jetons par tour | Seulement **-24,2 %** via `minify_tool_schema()` car `78,6 %` proviennent d'`inputSchema` |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-97,3 %** | `14 601 → 387` jetons par tour (et économies encore plus fortes avec les toolsets optionnels) |
| **Étiquettes de surcharge (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Objets de positionnement diff de profondeur 6 + potentiel d'extension à 288 outils |

Comparé à notre poste de travail de référence à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 outils, 99 331 jetons par tour → 387 repliés, `-99,6 %`**), le profil par défaut à 40 outils de GitLab (`14 601` jetons) est inférieur à `comfy-mcp` (`39` outils ≈ `19 341` jetons par tour) et représente environ `30 %` de `github` (`158` outils = `48 589` jetons par tour) — jusqu'à ce que pipelines CI/CD, wikis ou livraisons soient activés.

---

## Pourquoi GitLab MCP consomme 14 601+ jetons par tour : architecture et coût à deux couches

### Couche 1 : profondeur `inputSchema` (`78,6 %`) et limites du `discover_tools` intégré

L'inspection de la capture `tools/list` sondée sur `@zereight/mcp-gitlab` montre une répartition nette sur ses 40 outils par défaut :

- **`inputSchema` : `11 480` jetons (`78,6 %`)** — positionnement de diff profondément imbriqué et objets de requête multi-filtres.
- **`description` : `1 731` jetons (`11,9 %`)** — guidage concis par outil (`~43` jetons par outil).
- **`annotations` : `472` jetons (`3,2 %`)** et **`name` : `209` jetons (`1,4 %`)**, avec zéro `outputSchema`.

Fait intéressant, `@zereight/mcp-gitlab` embarque deux méta-outils intégrés — `discover_tools` et `help` — couvrant **23 catégories internes** (`core`, `merge_requests`, `issues`, `repositories`, `branches`, `projects`, `labels`, `ci`, `groups`, `pipelines`, `milestones`, `wiki`, `releases`, `tags`, `snippets`, `users`, `workitems`, `webhooks`, `search`, `variables`, `dependency_proxy`, `vulnerabilities`, `orbit`). De plus, **40/40 outils intègrent un paramètre `jmespath`** permettant au modèle de demander une projection JSON côté serveur sur les réponses.

Pourquoi coûte-t-il tout de même `14 601` jetons par tour d'origine ? Parce que les 40 outils de base restent enregistrés d'office dans `tools/list`, et `discover_tools` est un assistant d'exécution en session plutôt qu'un proxy repliant ces 40 définitions dans un micro-noyau de `387` jetons. Dès que vous activez `USE_PIPELINE` ou `GITLAB_TOOLSETS=all` (`288` outils), la consommation de jetons et les échecs de plafond Cursor/OpenAI explosent — et l'ajout d'un seul serveur frère aux `40` outils par défaut de GitLab pousse déjà Cursor au-delà de sa limite de 40 outils.

#### Top 5 des outils les plus lourds dans `@zereight/mcp-gitlab` (profil par défaut à 40 outils)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Facteur structurel de surcharge |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1 713** | **803** | Structure `position` imbriquée sur 6 niveaux (`base_sha`, `start_sha`, `head_sha`, `position_type`, `new_path`, `old_path`, `new_line`, `old_line`, et coordonnées multi-lignes `line_range` début/fin) |
| 2 | `list_issues` | **903** | **743** | Enum `order_by` à 10 valeurs, `issue_type` (`issue`, `incident`, `test_case`, `task`), `scope`, `state`, `sort`, plus 15+ filtres et `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | Filtres exhaustifs de MR (`reviewer_id`, `approved_by_usernames`, `my_reaction_emoji`, `wip`, etc.) et `jmespath` |
| 4 | `list_projects` | **518** | **472** | Options de visibilité, appartenance, statistiques et prédicats de recherche |
| 5 | `update_issue` | **499** | **412** | Charge utile de mutation d'issue multi-champs (`state_event`, `labels`, `assignee_ids`, `milestone_id`, `due_date`) |

Comme sur d'autres serveurs de développement, le cache de prompt de 5 minutes aide lors d'allers-retours rapides, mais casse dès qu'un développeur attend un pipeline GitLab CI, change de branche, lance des sous-agents de revue parallèles ou déclenche une compaction — forçant de nouvelles écritures de préfixe à `14 601` jetons (ou `288` outils).

### Couche 2 : inflation des réponses `tools/call`, `jmespath`, rails `16KB` et `Terse`

En **couche 2**, les points d'accès `list_merge_requests`, `get_merge_request_diffs`, `list_issues` et les traces de jobs de pipeline de GitLab peuvent renvoyer d'immenses tableaux JSON remplis de métadonnées d'auteur, d'avatars, de fragments de diff et de journaux CI. `@zereight/mcp-gitlab` inclut `jmespath` sur 40/40 outils précisément pour atténuer cela — si le modèle pense à fournir une expression JMESPath concise (ex. `[].{iid:iid,title:title,state:state}`). Lorsque le modèle omet `jmespath`, les charges non filtrées gonflent l'historique à chaque tour suivant.

Ici, les **outils de couche 2 interagissent distinctement** :
- **`hardfence mcp-diet`** place un **plafond strict de troncature de `16KB` (`16 384 B`)** sur chaque résultat `mcp_invoke` avec indications de pagination/filtrage, empêchant un `get_merge_request_diffs` non filtré de déverser 150KB dans le contexte.
- **`Terse`** compresse sans perte les tableaux JSON structurés (`list_issues`, `list_merge_requests`) de `40 %–80 %+` sans perdre les enregistrements de fin — ce qui le rend très utile si le modèle omet `jmespath` et que vous avez besoin de listes complètes sans troncature.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP sur GitLab MCP

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à Anthropic API & Claude Code (pas de Cursor, Codex CLI ni Antigravity) ; aucune compression de charge couche 2 |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` ; compression multi-niveaux + `--shrinkfit` (>20 000 chars) | **70 %–97 %** de réduction initiale | Dépendances natives Rust/PyO3/napi-rs ; pas d'autopsie hors ligne ni d'analyse des lectures non-MCP |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine TPA et SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Démon persistant + validation de quarantaine ajoutent du poids ; pas de compression JSON couche 2 sans perte |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces avec interrupteurs par outil et points d'accès HTTP/SSE unifiés | Dépend du découpage manuel | Exige Docker/Node.js + BDD ; pas de repliement BM25 automatique par tour dans un espace actif ; maintenance ralentie |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`, vérifiée aller-retour) + deltas | **59,1 %** sur charges API GitHub ; **40 %–80 %+** sur JSON verbeux | **Ne replie pas les schémas de couche 1** (`14 601` jetons de base — ou 288 outils — restent chargés d'emblée sans proxy couche 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour) via BM25 `<0.2ms` + `minify_tool_schema()` + plafond `16KB` + `token-autopsy` | **97,3 %** sur GitLab défaut (`14 601 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (ne peut pas relayer les serveurs GitLab MCP HTTP/OAuth distants ou auto-hébergés) ; exige **Python >=3.11** ; **troncature dure `16KB`** plutôt qu'un encodage JSON sans perte |

### Réalité de transport et déploiement (`stdio` vs GitLab MCP distant auto-hébergé)

De nombreuses instances GitLab d'entreprise tournent derrière des VPC privés avec des points d'accès MCP Streamable HTTP distants ou protégés par OAuth plutôt qu'en sous-processus local `npx -y @zereight/mcp-gitlab`. Comme `hardfence mcp-diet` est **`stdio` uniquement aujourd'hui**, il ne peut pas encapsuler directement une passerelle GitLab MCP HTTP/OAuth distante — dans cette architecture, déployez **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`** (si Claude uniquement). À l'inverse, pour les installations `stdio` locales de `@zereight/mcp-gitlab` où vous voulez accéder aux outils pipeline, wiki et vulnérabilités sans payer `14 601+` jetons par tour, `mcp-diet` replie même les toolsets étendus à `387` jetons par tour sans aucune dépendance externe.

---

## Auto-audit CLI en 60 secondes et matrice de décision

Vérifiez le poids réel de votre GitLab MCP local — surtout si vous avez activé `USE_PIPELINE` ou `USE_GITLAB_WIKI` — avant de modifier vos proxies :

```bash
# 1. Mesurer en direct le poids tools/list de vos MCP stdio configurés (0 appel réseau)
uvx hardfence mcp-audit

# 2. Auditer 7 jours de consommation historique (taxe schéma vs rejeu de diffs MR / logs)
uvx hardfence autopsy --days 7
```

**Matrice de décision pratique pour GitLab :**
1. **Profil 40 outils par défaut + Claude Code uniquement :** activez Anthropic **`defer_loading: true`** ou conservez `discover_tools` activé tout en demandant à l'agent de passer des filtres `jmespath` sur `list_issues` et `list_merge_requests`.
2. **`stdio` local multi-clients (`Cursor` plafond `40` + autres serveurs MCP, ou mode `USE_PIPELINE` / `288` outils) :** encapsulez `@zereight/mcp-gitlab` avec **`hardfence mcp-diet`** (`14 601 → 387` jetons par tour, `-97,3 %`) ou **`mcpproxy-go`**.
3. **GitLab MCP auto-hébergé HTTP / OAuth distant :** utilisez **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`**.
4. **Vidages lourds de listes MR/issues non filtrées où la troncature gêne :** empilez **`Terse`** sous votre proxy couche 1 en parallèle des projections `jmespath`.

---

## Foire aux questions (FAQ)

### 1. Combien de jetons `@zereight/mcp-gitlab` coûte-t-il par défaut (`40` outils = `14 601` jetons) par rapport au mode `USE_PIPELINE`, `USE_GITLAB_WIKI` ou `GITLAB_TOOLSETS=all` (`288` outils) ?
Dans notre mesure locale `stdio`, le profil central par défaut expose **`40` outils = `14 601` jetons bruts par tour** (`365` jetons par outil ; `11 068` minifiés). Cependant, `@zereight/mcp-gitlab` utilise des variables d'environnement (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) sur 23 catégories qui étendent le catalogue **jusqu'à `288` outils**. La propre description de `discover_tools` déconseille d'activer `GITLAB_TOOLSETS=all` car cela charge presque tous les schémas d'emblée, multipliant la taxe du tour 1 bien au-delà des plafonds d'outils clients.

### 2. `@zereight/mcp-gitlab` inclut déjà `discover_tools` et `jmespath` — pourquoi placer encore `mcp-diet` (`387` jetons), `mcp-compressor` ou `defer_loading` devant lui ?
Parce que le `discover_tools` intégré à `@zereight/mcp-gitlab` est un activateur dynamique au niveau de la session, pas un micro-noyau `tools/list` : les `40` outils centraux par défaut — dont `create_merge_request_thread` (`1 713` jetons bruts) et `list_issues` (`903` jetons bruts) — consomment encore **`14 601` jetons à chaque tour** d'origine, ne laissant aucune marge sous la limite de `40` outils de Cursor si vous montez un second serveur MCP. L'encapsuler dans `mcp-diet` réduit l'empreinte initiale `tools/list` à `387` jetons par tour (`-97,3 %`), et `jmespath` reste utilisable via `mcp_invoke`.

### 3. Comment le déploiement `stdio` vs GitLab MCP distant/OAuth affecte-t-il le choix d'outil (`hardfence` vs `mcp-compressor` / `mcpproxy-go`) ?
`hardfence` (`mcp-diet`) est `stdio` uniquement et requiert Python `>=3.11`, ce qui le rend idéal pour les pipelines locaux `npx -y @zereight/mcp-gitlab` où l'absence de dépendances externes et l'audit hors ligne `token-autopsy` comptent. Si votre organisation se connecte en Streamable HTTP, SSE ou OAuth distant à une passerelle GitLab MCP hébergée, `hardfence` ne peut pas la relayer — choisissez plutôt **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`**.

### 4. Comment la projection `jmespath` interagit-elle avec `Terse` et le rail de troncature `16KB` de `hardfence` sur `list_merge_requests` et `get_merge_request_diffs` ?
`jmespath` (intégré à 40/40 outils GitLab) permet au modèle de ne demander que certains champs avant sérialisation. Lorsque le modèle omet `jmespath` ou réclame un grand diff, **`hardfence mcp-diet`** impose un **plafond strict de troncature de `16KB` (`16 384 B`)** avec indications de pagination/filtrage pour qu'un diff MR massif ne fasse pas exploser la transcription. Si vous préférez conserver des tableaux JSON multi-enregistrements complets sans troncature, **`Terse`** compresse sans perte les clés JSON répétitives de `40 %–80 %+` et s'empile proprement sous un proxy couche 1.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [GitHub MCP (`48 589` jetons)](../tools/github.md) · [Jira MCP (`22 490` jetons)](../tools/jira.md) · [Kubernetes MCP (`7 094` jetons)](../tools/kubernetes.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
