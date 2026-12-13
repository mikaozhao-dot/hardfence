# Benchmark Token de n8n MCP (`czlonkowski/n8n-mcp`) : Schémas de graphes de workflows, 46 énumérations et réduction de 13 530 tokens de 97,1 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [简体中文](../../zh-CN/tools/n8n.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens de dépôt ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Automatiser la création de workflows, la découverte de nœuds, la recherche de modèles et le débogage d'exécutions via `czlonkowski/n8n-mcp` transforme un assistant de code IA en un orchestrateur n8n efficace — mais modéliser des graphes orientés de nœuds dans JSON Schema s'accompagne d'une lourde taxe structurelle. Lors d'une **Extraction de schéma de dépôt public** de `n8n-mcp@2.106.0`, **29 outils** consomment **13 530 tokens par tour** (`467` tokens par outil en moyenne) avant même qu'un seul workflow ne soit inspecté.

Parce que **75,2 %** (`10 179` tokens) de ce schéma réside dans des arborescences `inputSchema` imbriquées et `46` énumérations plutôt que dans de la prose superflue, la minification de schéma seule (`minify_tool_schema()`) ne réduit la facture que de **33,6 %** (`13 530` → `8 989` tokens). Replier `czlonkowski/n8n-mcp` derrière `hardfence mcp-diet` compresse l'empreinte permanente au Tour 1 à **387 tokens/tour** (**-97,1 %**).

---

## Source des données et synthèse quantitative

| Indicateur | Valeur extraite | Preuves et notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** | Extraction statique depuis le dépôt publié et les artefacts npm |
| **Dépôt cible** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp` (`commit 12fa823e7c5053fb3d739394ac2cb81400688846`, `n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`) |
| **Outils exposés** | `29` | Découverte du catalogue de nœuds, recherche de modèles, tables de données et gestion de workflows |
| **Tokens bruts du schéma initial** | `13 530` tok/tour | `2 800` `description` de premier niveau + `10 179` `inputSchema` (75,2 %) sur `236` propriétés |
| **Moyenne par outil** | `467` tok | Tirée par les AST de graphes de workflows et `46` énumérations (`213` valeurs au total) |
| **Schéma minifié (`minify_tool_schema()`)** | `8 989` tok/tour | Seulement `-33,6 %` via `minify_tool_schema()` car les énumérations et graphes structurels dominent |
| **Tokens repliés (`mcp-diet`)** | **`387`** tok/tour | **Réduction de 97,1 %** via le micro-noyau `mcp_discover` + `mcp_invoke` |
| **Facteurs principaux de gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Schémas `nodes[]`/`connections{}` de profondeur 7 + énumération datatable à 13 actions |

---

## Pourquoi `czlonkowski/n8n-mcp` consomme 13 530 tokens d'entrée (Analyse couche 1)

L'inspection de `dist/mcp/tools.js` et `tools-n8n-manager.js` montre pourquoi les schémas d'automatisation n8n résistent à un simple raccourcissement textuel :

1. **Schémas de graphes de workflows et de tables de données (`Deep schemas`, `10 179` tokens dans `inputSchema`) :**
   - `n8n_create_workflow` (`845` tokens bruts / `646` minifiés) atteint la **profondeur JSON `7`** avec **33 propriétés** définissant `nodes[]`, `connections{}` et les énumérations `settings` d'exécution de workflow.
   - `n8n_manage_datatable` (`987` tokens bruts / `708` minifiés) atteint aussi la **profondeur `7`**, embarquant `21` propriétés, des énumérations de colonnes typées et une **énumération `action` à 13 actions** (`createTable`, `listTables`, `getTable`, `updateTable`, `deleteTable`, `getRows`, `insertRows`, `updateRows`, `upsertRows`, `deleteRows`, etc.).
   - `n8n_test_workflow` (`995` tokens bruts / `561` minifiés) ajoute `16` propriétés et `4` énumérations (`14` valeurs) pour les simulations de déclencheurs webhook, chat et formulaire.
2. **46 énumérations totalisant 213 valeurs (`Redundant enums`) :** Même les outils de recherche en lecture seule sont chargés en énumérations — `search_templates` (`792` tokens) intègre `4` énumérations totalisant **27 valeurs** (`searchMode`, `fields`, `task`, `complexity`), tandis que `n8n_workflow_versions` (`846` tokens) embarque une description à 6 modes de `981` chars (`list`, `get`, `rollback`, `delete`, `prune`, `diff`).
3. **Pourquoi la minification plafonne à -33,6 % :** Supprimer les descriptions narratives réduit de `13 530 → 8 989` tokens, laissant près de `9 000` tokens de structure de graphe et de listes d'énumérations incompressibles. Seul le repliement paresseux (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) fait passer la surcharge du Tour 1 sous les `400` tokens.

### Top 5 des outils les plus lourds dans `czlonkowski/n8n-mcp`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal de gonflement du schéma |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` propriétés + `4` énumérations déclencheur/mode (`14` valeurs) |
| `n8n_manage_datatable` | `987` | `708` | Profondeur `7`, `21` propriétés, **énumération à 13 actions** + colonnes typées |
| `n8n_workflow_versions` | `846` | `452` | Description de `981` chars à 6 modes (`list`/`get`/`rollback`/`delete`/`prune`/`diff`) |
| `n8n_create_workflow` | `845` | `646` | Graphe de workflow profondeur `7` (`nodes[]`, `connections{}`, énumérations `settings` sur `33` props) |
| `search_templates` | `792` | `592` | `4` énumérations totalisant `27` valeurs (`searchMode`, `fields`, `task`, `complexity`) |

---

## Risque de coût en couche 2 : extractions de graphes de nœuds de 20–80KB et traces d'exécution

Pour les agents n8n, les **charges utiles de réponse en couche 2 (`tools/call`)** constituent souvent un multiplicateur de tokens encore plus important que la couche 1 :

- **Graphes complets de workflows et modèles sans filtre (`n8n_get_workflow`, `get_template`) :** Ni `n8n_get_workflow` ni `get_template` ne fournit de paramètres de projection `limit` ou `fields` dans son schéma. Récupérer un seul workflow de production à 30 nœuds ou un modèle communautaire renvoie **tout le graphe JSON des nœuds** — les `parameters` de chaque nœud, références d'identifiants, notes adhésives Markdown, coordonnées du canevas et `typeVersions` — générant couramment **20KB–80KB de JSON** en un seul appel, ensuite rejoués à chaque tour d'édition suivant.
- **Charges utiles non bornées d'exécutions et de métadonnées de nœuds (`n8n_executions`, `get_node`, `n8n_manage_datatable`) :** Appeler `n8n_executions` sans plafond strict d'éléments peut renvoyer le JSON complet d'entrée/sortie par nœud des exécutions en échec ; `get_node` déverse de vastes catalogues de propriétés sauf si `detail` et `maxPropertyResults` sont contraints ; `n8n_manage_datatable(action="getRows")` peut extraire de grands tableaux de lignes.

### Mesures pratiques d'atténuation en couche 2 pour n8n MCP

1. **Privilégier les mises à jour différentielles incrémentales (`n8n_update_partial_workflow`) :** Lisez un workflow avec parcimonie et appliquez des opérations de correctif ciblées avec `n8n_update_partial_workflow` plutôt que de récupérer et réécrire sans cesse des graphes JSON entiers.
2. **Imposer des limites strictes sur les diagnostics et tables :** Passez `limit`, `itemsLimit` et `errorItemsLimit` sur `n8n_executions` ; restreignez `detail` et `maxPropertyResults` sur `get_node` ; passez des `fields` étroits + `limit` sur `search_templates` ; et utilisez `returnType="id"` ou `"count"` avec `limit`/`cursor` sur `n8n_manage_datatable`.
3. **Protéger les transcriptions avec la troncature `16KB` ou **Terse** :** Envelopper `czlonkowski/n8n-mcp` derrière `hardfence mcp-diet` abaisse le Tour 1 à `387` tokens (`-97,1 %`) et déclenche une troncature de sécurité déterministe `>16KB` si une extraction `n8n_get_workflow` inattendue arrive ; si vous inspectez fréquemment des tables de données multi-lignes ou tableaux d'exécutions intacts, empilez **Terse** pour une compression structurelle sans perte.

---

## Comparatif de 6 outils de réduction de tokens MCP pour les flux n8n

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Claude API & Claude Code uniquement | ~85 % de réduction initiale | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local pour construire des workflows sous Claude Code seul |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % de réduction initiale | Cœur Rust ; CLI Python / TS / Rust + HTTP | Solide option pour se connecter à des endpoints n8n MCP HTTP distants (`--shrinkfit` >20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon local Go compilé + Web UI | Découverte paresseuse BM25 + quarantaine TPA lors du couplage n8n et MCP communautaires |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace | Node.js + Docker Compose + Web GUI | Isole `"Automation Ops"` des espaces de code via GUI (toujours `13,5k` dans l'espace actif) |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ sur JSON verbeux (59,1 % API GitHub) | Proxy transparent Python `terse-mcp` | Déduplique sans perte les tableaux JSON répétitifs de `n8n_executions` & `n8n_manage_datatable` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **97,1 %** sur n8n (`13 530 → 387`) ; **99,6 %** sur base 5 serveurs (`193` outils, `99 331 → 387`) | Python 3.11+ stdlib pur, 0 dépendance externe | Réduit `13 530` tok (`29` outils) à `387` tok + plafond `>16KB` & autopsie `token-autopsy` hors ligne |

### Compromis architecturaux honnêtes pour `hardfence` avec n8n

- **`stdio` local uniquement (pas de Web UI ni de proxy HTTP distant) :** `hardfence mcp-diet` nécessite Python `3.11+` et cible les serveurs `stdio` locaux (`npx -y n8n-mcp`) ; si votre serveur n8n MCP tourne à distance derrière une authentification Streamable HTTP / SSE, utilisez **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **MetaMCP**.
- **La troncature `>16KB` peut couper de grands JSON de workflows :** Si votre flux exige légitimement un graphe de nœuds `n8n_get_workflow` de 40KB en contexte, le garde-fou strict de troncature `16KB` de `hardfence` le coupera avec une indication — dans ce scénario, combinez un outil de repliement couche 1 avec **Terse** ou récupérez des sous-workflows ciblés / `n8n_update_partial_workflow`.

---

## Auto-audit en 60 secondes et plan de configuration

```bash
# 1. Mesurer hors ligne n8n-mcp aux côtés de vos serveurs CRM, CMS et bases de données
uvx hardfence mcp-audit

# 2. Contrôler les 7 derniers jours pour repérer les relectures de graphes n8n_get_workflow de 20-80KB
uvx hardfence autopsy --days 7
```

- **Pile d'automatisation inter-systèmes :** Monter `czlonkowski/n8n-mcp` (`13 530` tok) avec [Home Assistant MCP](./home-assistant.md) (`88 301` tok), [HubSpot MCP](./hubspot.md) (`11 753` tok) et [Stripe MCP](./stripe.md) (`6 357` tok) totalise **`119 941` tokens bruts** sur `159` outils — envelopper toute la pile derrière `mcp-diet` ramène les schémas du Tour 1 à **387 tokens/tour**.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `czlonkowski/n8n-mcp` consomme-t-il 13 530 tokens pour seulement 29 outils ?
Parce que **75,2 %** (`10 179` tokens) réside dans des graphes de workflows/tables de données `inputSchema` profondément imbriqués (`nodes[]`, `connections{}` jusqu'à la profondeur `7`) et **`46` énumérations totalisant `213` valeurs** réparties sur des outils comme `n8n_test_workflow`, `n8n_manage_datatable` et `n8n_create_workflow`.

### 2. Pourquoi la suppression des descriptions d'outils ne résout-elle pas le coût de schéma de `n8n-mcp` ?
Même après retrait de la prose narrative, `minify_tool_schema()` laisse encore **`8 989` tokens** (-33,6 %) de schémas de graphes JSON structurels et de listes d'énumérations. Replier derrière `mcp-diet` (`387` tokens, **-97,1 %**) retire complètement ces schémas inutilisés du Tour 1.

### 3. Pourquoi `n8n_get_workflow` provoque-t-il des pics massifs de tokens en cours de session ?
`n8n_get_workflow` et `get_template` n'ont aucun paramètre `fields` ni `limit` dans leurs schémas — extraire un workflow multi-branches déverse tout le graphe JSON de nœuds de `20KB–80KB` dans le contexte, qui est ensuite renvoyé à chaque tour suivant. Privilégiez `n8n_update_partial_workflow` pour les modifications.

### 4. Quelle combinaison d'outils fonctionne le mieux si j'édite de grands workflows n8n et inspecte les journaux d'exécution ?
Repliez la couche 1 avec `hardfence mcp-diet`, **Atlassian `mcp-compressor`** ou `defer_loading` d'Anthropic pour supprimer la taxe de démarrage à froid de `13 530` tokens, et passez des bornes strictes `limit` / `itemsLimit` / `detail` (ou superposez **Terse**) lors de l'interrogation des exécutions ou tables de données.

---

## Benchmarks associés et navigation

- [Index des benchmarks (Français)](../index.md)
- [Tableau maître comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Outils pairs : [Home Assistant MCP](./home-assistant.md) | [HubSpot MCP](./hubspot.md) | [Stripe MCP](./stripe.md) | [Shopify Dev MCP](./shopify.md)
