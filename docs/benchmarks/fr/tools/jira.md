[English](../../en/tools/jira.md) | [简体中文](../../zh-CN/tools/jira.md) | [Index des benchmarks](../index.md)

# Benchmark de coût en jetons Jira MCP : 63 outils, 22 490 jetons par tour et surcharge de métadonnées FastMCP

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses atouts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont documentées avec la même transparence.

Jira se trouve au cœur de la planification de sprint en entreprise, du suivi d'incidents et de la conformité des livraisons — faisant de `sooperset/mcp-atlassian` l'un des serveurs MCP les plus installés dans les workflows d'ingénierie. Pourtant, sonder `mcp-atlassian` avec des identifiants Jira uniquement révèle une taxe silencieuse au tour 1 : **63 outils consommant 22 490 jetons d'entrée à chaque tour** avant même d'exécuter une requête JQL. Cela dépasse immédiatement le plafond de `40` outils de Cursor, et si vous fournissez également des identifiants Confluence au même serveur, il monte `35` outils `confluence_*` supplémentaires (`13 784` jetons de plus, poussant le binaire au-delà de `36 200` jetons par tour).

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Mesure locale sur poste`** (`local_measured`)
- **Référence de preuve (`evidence_ref`) :** Sonde stdio locale (`mcp_probe.probe_server`) : `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Note sur les variantes du serveur :** mesure réalisée sur `sooperset/mcp-atlassian` avec identifiants **Jira uniquement** (`63` outils `jira_*`). Activer les identifiants Confluence sur le même processus `mcp-atlassian` ajoute `35` outils `confluence_*` (`13 784` jetons bruts). Parallèlement, le serveur Rovo MCP distant officiel d'Atlassian fonctionne via Streamable HTTP distant avec OAuth plutôt qu'en `stdio` local.

| Métrique | Valeur | Notes |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **63** | Dépasse le plafond de 40 outils de Cursor (`1,58x`), bien qu'en dessous du plafond 128 d'OpenAI/VS Code |
| **Poids brut du schéma (`raw_tokens`)** | **22 490** jetons par tour | `112 762` B de JSON UTF-8 brut au tour 1 |
| **Poids moyen (`avg_tokens_per_tool`)** | **357** jetons par outil | Gonflé par les métadonnées enveloppantes FastMCP et des docstrings multi-paragraphes |
| **Poids minifié (`minified_tokens`)** | **11 249** jetons par tour | `-50,0 %` via `minify_tool_schema()`, laissant encore 63 outils exposés |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-98,3 %** | `22 490 → 387` jetons par tour |
| **Étiquettes de surcharge (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | `>4 500` jetons de métadonnées FastMCP + `3 004` jetons de descriptions |

Par rapport à notre poste de travail de référence à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 outils, 99 331 jetons par tour → 387 repliés, -99,6 %**), `mcp-atlassian` en mode Jira seul dépasse un serveur `comfy-mcp` local complet (`39` outils ≈ `19 341` jetons par tour) avant même l'activation des outils Confluence.

---

## Pourquoi Jira MCP consomme 22 490 jetons par tour : décomposition des coûts à deux couches

### Couche 1 : code standard FastMCP, docstrings RST et 16 groupes de toolsets

Contrairement à `linear` — dont le gonflement provient massivement d'`outputSchema` — `sooperset/mcp-atlassian` répartit ses `22 490` jetons de poids de schéma sur trois mécanismes distincts :

1. **Métadonnées du framework FastMCP (`>4 500` jetons sur 63 outils) :** comme `mcp-atlassian` repose sur FastMCP, presque chaque outil embarque des blocs répétitifs du framework :
   - `outputSchema` avec `x-fastmcp-wrap-result: true` sur **`61/63` outils (`2 196` jetons)**
   - `_meta.fastmcp.tags` sur **`63/63` outils (`1 295` jetons)**
   - `annotations` (`readOnlyHint`, `destructiveHint`, etc.) sur **`63/63` outils (`1 006` jetons)**
   - Chaînes `title` sur **`63/63` outils**
2. **Docstrings verbeuses et manuels de syntaxe en ligne (`3 004` jetons de description) :** les docstrings jouent le rôle de mini-guides utilisateur Jira. `jira_update_proforma_form_answers` intègre une docstring reStructuredText/Markdown de `1 854` chars contenant un exemple Python et un bloc `⚠️ KNOWN LIMITATION - DATETIME fields` — coûtant `829` jetons bruts (`167` minifiés, soit une chute de `80 %` rien qu'en coupant la prose). `jira_update_issue` (`4 286` B) inclut des exemples de syntaxe wiki (`{expand:Title}...{expand}`), `customfield_10014` et des instructions `attachments_base64` sur 12 paramètres.
3. **16 surfaces administratives `toolset:jira_*` :** le catalogue couvre `jira_issues` (`10` outils), `jira_projects` (`10`), `jira_agile` (`8`), `jira_service_desk` (`6`), `jira_links` (`5`), `jira_forms` (`3`), `jira_watchers` (`3`), `jira_versions`, `jira_changelogs` et `jira_dev_info`. Même si un agent ne fait que lire et faire transiter des tickets de sprint, chaque tour charge les éditeurs de formulaires ProForma et les schémas de files Jira Service Desk.

#### Top 5 des outils les plus lourds dans `sooperset/mcp-atlassian` (Jira seul)

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Facteur principal de coût |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1 210** | **497** | Schéma de `4 286` B avec 12 paramètres (`fields`, `additional_fields`, `attachments`, prose wiki `{expand}`) + enveloppe FastMCP |
| 2 | `jira_get_issue` | **1 030** | **482** | Docstring de `501` chars + 10 paramètres (`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | Docstring RST/Markdown de `1 854` chars avec extrait Python en ligne et avertissement sur les dates (`-79,9 %` minifié) |
| 4 | `jira_search` | **674** | **354** | Exemples de syntaxe JQL, options `fields`/`expand`/`projects_filter`, et `outputSchema`/`_meta` FastMCP |
| 5 | `jira_create_issue` | **646** | **312** | Schéma de création d'issue multi-champs, conseils sur les champs personnalisés et métadonnées FastMCP |

Les workflows avec temps d'attente (lancer un build, vérifier le statut CI ou attendre une revue de PR plus de 5 minutes) font expirer les TTL du cache de prompt Anthropic/OpenAI, transformant `22 490` jetons en écritures de cache répétées — tandis que les utilisateurs Cursor heurtent immédiatement le mur des `40` outils.

### Couche 2 : gonflement des charges utiles JQL, ADF et `*all` dans `tools/call`

La couche 2 frappe dès que l'agent appelle `jira_search` ou `jira_get_issue`. Passer `fields="*all"` (ou omettre le filtre `fields`) renvoie de vastes documents JSON Jira bourrés d'arbres Atlassian Document Format (ADF), de HTML rendu, d'objets complets d'avatar/fuseau horaire, de tableaux de transitions de workflow, de compteurs SLA et de dizaines de clés `customfield_*`. Appeler `jira_batch_get_changelogs` ou extraire des pages JQL non filtrées injecte `10 000–50 000+` jetons de JSON répétitif rejoués à chaque tour suivant.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP

Notez ici une ironie notable de l'écosystème : **Atlassian Labs** a lui-même conçu `mcp-compressor` précisément pour résoudre le cas de vastes jeux d'outils Atlassian comme Jira et Confluence. Voici comment les six outils réels se comparent :

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API / Claude Code côté serveur (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à Anthropic API & Claude Code (pas de Cursor, Codex CLI, Antigravity) ; aucune compression de réponse en couche 2 |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` ; compression réglable + `--shrinkfit` optionnel (>20 000 chars) | **70 %–97 %** de réduction initiale | Dépendances natives Rust/PyO3/napi-rs ; pas d'autopsie hors ligne ni d'analyse de chute de cache |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine Tool Poisoning Attack (TPA) et SARIF | Forte réduction BM25 (contourne le plafond 40 de Cursor) | Démon + approbations de quarantaine alourdissent la configuration ; pas de compression JSON couche 2 sans perte |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Isole les serveurs en Namespaces/Workspaces avec interrupteurs par outil et surcharges de métadonnées | Dépend du découpage/bascules manuels | Exige Docker/Node.js + BDD ; pas de repliement BM25 par tour dans un espace actif ; retards de maintenance signalés |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`, vérifiée aller-retour) + deltas inter-appels | **59,1 %** sur charges API GitHub ; **40 %–80 %+** sur JSON verbeux | **Ne replie pas les schémas de couche 1** (les 63 outils Jira / `22 490` jetons restent initiaux sans proxy couche 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour) via Okapi BM25 `<0.2ms` + `minify_tool_schema()` + plafond `16KB` + `token-autopsy` | **98,3 %** sur Jira (`22 490 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (ne peut pas relayer le point d'accès Rovo HTTP/OAuth distant d'Atlassian) ; exige **Python >=3.11** ; **troncature dure `16KB`** plutôt qu'une sérialisation sans perte à la Terse |

### Note honnête sur le transport : `mcp-atlassian` local vs Rovo MCP distant d'Atlassian

- Si vous exécutez **`sooperset/mcp-atlassian` localement via `stdio`** (`uvx mcp-atlassian`), **`hardfence mcp-diet`** replie les 63 outils (ou 98 outils avec Confluence activé) à `387` jetons par tour (`-98,3 %` sur Jira seul) sans dépendance externe, et plafonne les vidages JQL démesurés à `16KB`.
- Si votre organisation standardise sur le **MCP Rovo distant officiel d'Atlassian (`Streamable HTTP` + `OAuth`)**, **`hardfence` ne peut pas se placer devant aujourd'hui** car `mcp-diet` est strictement `stdio` uniquement. Dans ce cas, **Atlassian Labs `mcp-compressor`** (HTTP/OAuth natif + `--shrinkfit`) ou **`mcpproxy-go`** est le bon outil.

---

## Auto-audit CLI en 60 secondes et guide de décision

Exécutez un audit local hors ligne pour mesurer votre empreinte exacte `mcp-atlassian` (en particulier si les identifiants Confluence ou Bitbucket sont aussi chargés) :

```bash
# 1. Mesurer hors ligne les schémas MCP stdio locaux actifs
uvx hardfence mcp-audit

# 2. Inspecter 7 jours de journaux pour distinguer défauts de cache schéma et réponses JQL géantes
uvx hardfence autopsy --days 7
```

**Liste d'actions concrètes pour Jira :**
1. **Limiter la couche 1 :** configurez `--enabled-tools` / `ENABLED_TOOLS` sur `mcp-atlassian` si vous ne touchez jamais à Service Desk ou aux formulaires ProForma, ou encapsulez tout le serveur dans **`hardfence mcp-diet`**, **`mcp-compressor`** ou **`mcpproxy-go`** afin que Cursor voie `2–5` outils au lieu de `63`.
2. **Limiter la couche 2 dans les prompts et appels d'outils :** demandez à l'agent de passer explicitement `fields` (ex. `summary,status,assignee,priority`) au lieu de `*all` sur `jira_search` et `jira_get_issue`, et empilez **Terse** si vous extrayez de grands tableaux de sprint sans troncature.
3. **Rovo distant HTTP/OAuth :** utilisez **`Atlassian Labs mcp-compressor`** (avec `--shrinkfit` activé) ou **`defer_loading: true`** (Claude uniquement).

---

## Foire aux questions (FAQ)

### 1. Pourquoi `sooperset/mcp-atlassian` consomme-t-il 22 490 jetons alors que Jira n'a besoin que de quelques opérations sur les issues ?
Notre sonde locale a mesuré `63` outils `jira_*` répartis sur 16 groupes `toolset:jira_*` (sprints Agile, files Service Desk, formulaires ProForma, observateurs, versions et journaux de modifications). Plus de `4 500` jetons proviennent purement des métadonnées enveloppantes FastMCP (`outputSchema` avec `x-fastmcp-wrap-result`, `_meta.fastmcp.tags`, `annotations` et `title` sur presque chaque outil), en plus de `3 004` jetons de docstrings multi-paragraphes comme le guide RST de `1 854` chars de `jira_update_proforma_form_answers`.

### 2. De combien `mcp-atlassian` grossit-il si Confluence est également activé ?
Le chiffre de `22 490` jetons (`63` outils) correspond aux identifiants Jira seuls. Ajouter les identifiants Confluence au même processus `mcp-atlassian` expose `35` outils `confluence_*` supplémentaires (`13 784` jetons bruts), portant le serveur combiné au-delà de `98` outils et `36 200+` jetons par tour avant repliement.

### 3. `hardfence` fonctionne-t-il avec le serveur Rovo MCP distant officiel d'Atlassian ?
Non. Le proxy `mcp-diet` de `hardfence` est `stdio` uniquement et requiert Python `>=3.11` ; il fonctionne donc avec `uvx mcp-atlassian` local (`stdio`), pas avec les points d'accès distants Streamable HTTP + OAuth. Pour Rovo MCP distant, utilisez Atlassian Labs `mcp-compressor` ou `mcpproxy-go`, qui supportent tous deux nativement Streamable HTTP et OAuth.

### 4. Pourquoi `jira_update_issue` coûte-t-il à lui seul 1 210 jetons ?
`jira_update_issue` (`4 286` B bruts) combine 12 paramètres (`issue_key`, `fields`, `additional_fields`, `attachments`, etc.), des instructions de balisage Jira et de syntaxe JSON intégrées (`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`) et les métadonnées FastMCP `outputSchema`/`_meta`/`annotations`. La minification le réduit de `58,9 %` (`1 210 → 497`), tandis que le repliement par proxy paresseux le retire entièrement du contexte du tour 1 jusqu'à ce qu'une mise à jour soit réellement nécessaire.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [Linear MCP (`77 477` jetons)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
