# Benchmark Token de HubSpot MCP (`@hubspot/mcp-server`) : Audit à 11 753 tokens/tour et risque des lectures sans pagination

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [简体中文](../../zh-CN/tools/hubspot.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Le serveur officiel `@hubspot/mcp-server` de HubSpot permet aux agents IA dans Claude Code, Cursor, Codex CLI ou Antigravity d'interroger les objets CRM, de créer des enregistrements et associations par lots, de modifier des propriétés CRM personnalisées, d'enregistrer des engagements et d'inspecter des workflows directement via `stdio` local.

Le sondage du serveur actif révèle **21 outils consommant 11 753 tokens bruts par tour** (soit **560 tokens/outil** en moyenne). Cette empreinte provient d'un mélange distinctif d'ingénierie de prompt structurée par emojis dans les descriptions d'outils, de schémas d'associations par lots de **profondeur 13**, d'énumérations de types de propriétés dupliquées et — point le plus critique en couche 2 — de **8 outils de lecture sur 12 livrés sans aucun paramètre de pagination `limit` ou `page`**.

---

## Source des données et métriques clés

| Indicateur | Valeur | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | Sonde `tools/list` locale en direct via `stdio` (`mcp_probe.probe_server`) |
| **Cible en amont** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **Outils exposés** | **21** | Objets, recherche, opérations par lots, associations, propriétés, engagements, workflows |
| **Coût brut du schéma (Tour 1)** | **11 753 tok/tour** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Moyenne par outil** | **560 tok/outil** | Tirée par `inputSchema` (`58,0 %`) + blocs de description structurés |
| **Schéma minifié (`minify_tool_schema()`)** | **5 037 tok/tour** | `-57,1 %` après réduction des blocs de prompt structurés et des `annotations` |
| **Coût replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 96,7 %** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `inputSchema` = `6 816` tok ; profondeur max `13` ; `144` props ; `10` énumérations (`57` valeurs) |

---

## Anatomie couche 1 : garde-fous structurés avec emojis et arborescences CRM de profondeur 13

L'inspection de la réponse `tools/list` en direct de `@hubspot/mcp-server` met en évidence trois motifs concrets de gonflement en couche 1 sur ses 21 outils (les 21 outils attachent également des `annotations` MCP, accompagnées de 18 valeurs `default`) :

1. **Blocs d'ingénierie de prompt avec emojis dans les descriptions (`3 576` tok) :** Presque chaque outil intègre des consignes multi-sections `🎯 Purpose`, `📋 Prerequisites` et `🛡️ Guardrails` (`Data Modification Warning...`) dans sa `description` de premier niveau — atteignant **1 439 chars** sur `hubspot-search-objects`, **1 073 chars** sur `hubspot-create-property` et **1 043 chars** sur `hubspot-create-engagement`.
2. **Arborescences par lots de profondeur 13 et AST de recherche de profondeur 10 (`6 816` tok = 58,0 % dans `inputSchema`) :** `hubspot-batch-create-objects` atteint la **profondeur JSON 13** le long de `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`. En parallèle, `hubspot-search-objects` (**1 252 tokens bruts**) atteint la **profondeur 10** pour son AST `filterGroups -> filters -> operator` (portant une **énumération d'opérateurs à 13 valeurs** : `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN`, etc.).
3. **Énumérations de schémas de propriétés dupliquées :** `hubspot-create-property` (**1 180 tokens bruts**) et `hubspot-update-property` (**918 tokens bruts**) dupliquent exactement les mêmes énumérations `type` à 6 valeurs et `fieldType` à 10 valeurs entre les deux définitions d'outils.

### Top 5 des outils les plus lourds dans `@hubspot/mcp-server`

| Rang | Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1 252** | 503 | Prose Purpose/Guardrails de 1 439 chars + `filterGroups` profondeur 10 (13 opérateurs) |
| 2 | `hubspot-create-property` | **1 180** | 624 | Description de 1 073 chars + énumérations `type` (6 val.) & `fieldType` (10 val.) |
| 3 | `hubspot-update-property` | **918** | 544 | Duplique les énumérations DDL de propriété `type` & `fieldType` |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | Schéma d'association par lots imbriqué + prose de garde-fou |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | Arborescence de **profondeur 13** `inputs -> associations -> types -> associationCategory` |

Même après que la minification (`minify_tool_schema()`) réduit l'empreinte de `11 753 → 5 037` tokens (`-57,1 %`), 5 037 tokens demeurent lourds aux côtés de serveurs de développement et bureautique. Le repliement via `hardfence mcp-diet` compresse les 21 outils à **387 tokens/tour (-96,7 %)**.

---

## Risques de couche 2 : 8 outils de lecture sur 12 dépourvus de pagination (extractions de propriétés `>50KB`)

Le risque en **couche 2 (`tools/call`)** de HubSpot MCP est structurellement sévère parce que **8 de ses 12 outils de lecture n'exposent aucun paramètre `limit` ou `page`** dans leur `inputSchema` :

1. **Extractions non bornées de schémas et de propriétés (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`) :** Sur tout portail HubSpot mature doté de centaines de propriétés personnalisées Contact/Deal/Company, `hubspot-list-properties` renvoie d'un seul coup toutes les définitions de propriétés et tableaux d'options déroulantes du portail (**dépassant aisément 50KB**), tandis que `hubspot-get-workflow` extrait des arbres complets d'actions multi-branches.
2. **Tableaux d'objets CRM non projetés (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`) :** Appeler des requêtes d'objets sans liste `properties` minimale explicite renvoie des objets CRM volumineux remplis d'horodatages, d'indicateurs `archived` et d'associations imbriquées rejoués à chaque tour suivant.

### Règles pratiques d'hygiène pour HubSpot

- **Privilégier la consultation unitaire de propriété :** Appelez `hubspot-get-property` pour inspecter un champ spécifique plutôt que d'extraire tout le catalogue du portail via `hubspot-list-properties`.
- **Toujours projeter `properties` + `limit` + `after` :** Sur `hubspot-search-objects` et `hubspot-list-objects`, ne passez que les 3 à 5 noms de propriétés nécessaires, un petit `limit` (ex. `10`–`25`), et paginez via `after`.
- **Imposer un plafond de réponse à `16KB` :** Protégez les sessions contre les explosions accidentelles de `hubspot-list-properties` ou `hubspot-get-workflow` grâce au garde-fou de troncature `16KB` de `mcp-diet`.

---

## Comparatif de 6 solutions de réduction de tokens MCP

Sur des stations de travail lourdes (où une base à 5 serveurs de **193 outils = 99 331 tok/tour** se replie à **387 tok/tour**, soit **-99,6 %**) ou sur des piles CRM + marketing ops, six solutions réelles traitent le gonflement d'HubSpot sous des angles complémentaires :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 proxy supplémentaire | Zéro surcharge de proxy local dans Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + plafond optionnel | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % de réduction initiale des schémas | Cœur Rust + CLI Python / TS / Rust | Supporte `stdio`, Streamable HTTP, OAuth et `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Recherche paresseuse BM25 + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace de travail | Node.js + Docker + BDD + Web GUI | Isolation visuelle d'espaces (ex. Growth/CRM vs Ingénierie) |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ (59,1 % sur JSON API GitHub) | Proxy transparent Python `terse-mcp` | Compression sans perte `__terse_table__` pour tableaux CRM et de propriétés |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Couche 1 + Plafond `16KB` + Audit | Tout client MCP `stdio` | **96,7 %** sur HubSpot (11 753 → **387** tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms`, plafond `16KB` contre extractions `>50KB`, autopsie hors ligne |

### Analyse détaillée et compromis honnêtes

1. **Anthropic Tool Search (`defer_loading`) :** Diffère les outils DDL de propriétés et de workflows dans Claude Code (~85 % de réduction initiale). *Compromis :* Limité à l'API Anthropic / Claude Code ; ne couvre ni Cursor ni Codex CLI et ne plafonne pas les réponses `hubspot-list-properties` de 50KB.
2. **Atlassian Labs `mcp-compressor` :** Supprime les garde-fous emoji et énumérations d'HubSpot derrière `get_tool_schema` + `invoke_tool`, tandis que `--shrinkfit` (>20 000 chars) rattrape les extractions `hubspot-list-properties` excessives. *Compromis :* Nécessite des paquets natifs compilés et ne fournit pas d'autopsie hors ligne de la facturation.
3. **`mcpproxy-go` :** Excellent choix pour les équipes utilisant HubSpot aux côtés de MCP communautaires qui souhaitent une **quarantaine TPA** et un démon Go local. *Compromis :* Gestion supplémentaire d'un démon pour un développeur solo et absence de compaction JSON sans perte en couche 2.
4. **MetaMCP :** Sépare `"HubSpot RevOps"` de `"Code"` via des espaces de noms Web GUI. *Compromis :* Exige Docker/Node.js + base de données et charge toujours les 11 753 tokens HubSpot dès l'ouverture de l'espace CRM actif.
5. **Terse :** Compresse sans perte les tableaux répétitifs de propriétés CRM et les jeux de résultats `hubspot-search-objects` via `__terse_table__`. *Compromis :* Ne réduit pas la taxe de 11 753 tokens du schéma au Tour 1 sauf s'il est empilé sous un outil de repliement de couche 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`) :** Replie les 21 outils HubSpot de **11 753 → 387 tokens/tour (-96,7 %)**, intercepte à `16KB` (`16 384` octets) les extractions non paginées `>50KB` de `hubspot-list-properties` ou `hubspot-get-workflow`, et suit le gonflement historique par relecture via `token-autopsy`. *Compromis honnêtes :* `stdio` uniquement aujourd'hui (pas de Web UI ni de proxy Streamable HTTP ou OAuth distant), nécessite **Python 3.11+**, et réalise une troncature stricte `>16KB` au lieu d'un encodage sans perte à la Terse.

---

## Auto-audit en 60 secondes et plan d'atténuation HubSpot

```bash
# 1. Mesurer hors ligne le coût du schéma HubSpot + MCP co-montés
uvx hardfence mcp-audit

# 2. Vérifier sur 7 jours les extractions de listes de propriétés ou effondrements de cache
uvx hardfence autopsy --days 7
```

- **Éliminer la taxe de 11 753 tokens au Tour 1 :** Enveloppez `@hubspot/mcp-server` derrière **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`defer_loading`**) pour que les schémas DDL de propriétés et d'associations par lots ne chargent qu'en cas de besoin.
- **Stopper les explosions de couche 2 sans pagination :** Préférez `hubspot-get-property` à `hubspot-list-properties`, imposez la projection `properties` + `limit` sur les recherches/listes, et empilez **Terse** sous `mcp-diet` si vous traitez de gros exports CRM.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `@hubspot/mcp-server` atteint-il 11 753 tokens pour seulement 21 outils ?
Deux facteurs cumulatifs : l'ingénierie de prompt structurée avec emojis (`🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`) ajoute `3 576` tokens de prose, tandis qu'`inputSchema` (`6 816` tok = 58,0 %) intègre des objets d'associations par lots de profondeur 13, des `filterGroups` de recherche de profondeur 10 et des énumérations `type`/`fieldType` dupliquées entre `hubspot-create-property` et `hubspot-update-property`.

### 2. Pourquoi les outils de lecture d'HubSpot provoquent-ils des explosions de contexte en couche 2 ?
Parce que **8 outils de lecture sur 12** (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`, etc.) n'exposent aucun paramètre `limit` ou `page` dans leur schéma. Sur des portails matures, appeler `hubspot-list-properties` déverse plus de 50KB de JSON de propriétés personnalisées en un seul tour.

### 3. `hubspot-search-objects` prend-il en charge le filtrage et la pagination ?
Oui — `hubspot-search-objects` accepte `filterGroups`, `properties`, `limit` et `after`. Passez toujours un tableau `properties` étroit et un petit `limit` afin que les objets CRM renvoyés restent compacts.

### 4. Faut-il utiliser `Terse` ou `hardfence mcp-diet` pour HubSpot ?
Commencez par `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) pour réduire les schémas au Tour 1 de **96,7 %** (`11 753 → 387` tok) et plafonner les lectures non paginées incontrôlées à `16KB`. Ajoutez `Terse` en dessous si votre flux extrait régulièrement des listes de recherche CRM multi-enregistrements entre `16KB` et `50KB` avec une forte répétition de clés.

---

## Benchmarks associés

- [Accueil des benchmarks](../index.md)
- [Tableau comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pairs CRM et Exploitation : [Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
