# Benchmark Token de Salesforce MCP (`@tsmztech/mcp-server-salesforce`) : Audit à 7 351 tokens/tour et risques des charges utiles SObject d'entreprise

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [简体中文](../../zh-CN/tools/salesforce.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Connecter un agent d'IA à Salesforce via `@tsmztech/mcp-server-salesforce` permet aux ingénieurs RevOps et aux développeurs Apex d'inspecter les objets personnalisés, d'exécuter des requêtes SOQL/SOSL, de gérer les champs et permissions, de déployer des déclencheurs Apex et de consulter les journaux de débogage directement depuis Claude Code, Cursor, Codex CLI ou Antigravity.

Avec **15 outils et 7 351 tokens bruts par tour** (soit **490 tokens/outil** en moyenne), Salesforce MCP se situe dans la tranche intermédiaire du poids de schéma en couche 1. Toutefois, son schéma mêle tutoriels JSON/SOQL intégrés et énumérations DDL d'administration denses, et dans de véritables environnements Salesforce d'entreprise, ses charges utiles de **couche 2 (`tools/call`)** — notamment les descriptions de 300 à 800+ champs, les recherches SOSL sans limite et les journaux de débogage Apex bruts — peuvent saturer une fenêtre de contexte presque instantanément.

---

## Source des données et métriques clés

| Indicateur | Valeur | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | Sonde `tools/list` locale en direct via `stdio` (`mcp_probe.probe_server`) |
| **Cible en amont** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **Outils exposés** | **15** | Métadonnées SObject, SOQL/SOSL, DML, classes/déclencheurs Apex, journaux de débogage |
| **Coût brut du schéma (Tour 1)** | **7 351 tok/tour** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Moyenne par outil** | **490 tok/outil** | Répartition quasi égale entre descriptions supérieures (`48,9 %`) et `inputSchema` |
| **Schéma minifié (`minify_tool_schema()`)** | **3 685 tok/tour** | `-49,9 %` après suppression des exemples JSON intégrés et des docstrings |
| **Coût replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 94,7 %** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Descriptions supérieures = `3 593` tok ; `15` énumérations (`72` valeurs) ; profondeur max `7` |

---

## Anatomie couche 1 : manuels SOQL/SOSL intégrés et énumérations DDL de champs à 17 valeurs

Le sondage de `@tsmztech/mcp-server-salesforce` révèle une double taxe en couche 1 sur ses 15 outils (91 propriétés au total, `annotations` présent sur 7 outils sur 15) :

1. **Exemples JSON intégrés et tutoriels SOQL/SOSL (`3 593` tok = 48,9 % du total) :** Cinq outils intègrent des manuels d'utilisation de plusieurs paragraphes et des exemples de charges utiles JSON directement dans leur `description` de premier niveau : `salesforce_aggregate_query` (1 989 chars), `salesforce_manage_debug_logs` (1 471 chars avec exemples JSON), `salesforce_execute_anonymous` (1 263 chars), `salesforce_query_records` (1 121 chars) et `salesforce_search_all` (1 076 chars avec exemples JSON SOSL).
2. **Énumérations DDL d'administration et arborescences SOSL de profondeur 7 (`3 199` tok dans `inputSchema`) :** `salesforce_manage_field` (**799 tokens bruts / 673 minifiés**) regroupe 20 propriétés incluant une **énumération `type` de champ Salesforce à 17 valeurs** (`Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail`, etc.) ainsi qu'une énumération `deleteConstraint` — si bien que la minification ne le réduit que de `-15,8 %`. Parallèlement, `salesforce_search_all` atteint une **profondeur JSON de 7** (`objects.items.properties.fields.items.type`) avec une énumération `withClauses.type` à 7 valeurs.

### Top 5 des outils les plus lourds dans `@tsmztech/mcp-server-salesforce`

| Rang | Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | Tutoriel SOQL `GROUP BY` / agrégats de 1 989 chars & exemples en ligne |
| 2 | `salesforce_search_all` | **836** | 406 | Exemple JSON SOSL de 1 076 chars + schéma `objects`/`withClauses` de profondeur 7 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 propriétés + énumération DDL de champ à **17 valeurs** + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | Description de 1 471 chars avec exemples JSON de gestion des journaux |
| 5 | `salesforce_query_records` | **536** | 214 | Guide de requête SOQL de 1 121 chars et règles `fields`/`whereClause`/`orderBy` |

La minification de schéma (`minify_tool_schema()`) ramène `7 351 → 3 685` tokens (`-49,9 %`) en retirant les tutoriels en ligne, tandis que le repliement paresseux via `hardfence mcp-diet` abaisse l'ensemble du catalogue de 15 outils à **387 tokens/tour (`-94,7 %`)**.

---

## Risques de couche 2 : explosions de SObjects à 800 champs, SOSL sans limite et journaux Apex de plusieurs mégaoctets

Dans les organisations CRM en production, les sorties de **couche 2 (`tools/call`)** de Salesforce MCP éclipsent aisément les 7 351 tokens du schéma :

1. **Explosions `describe` en entreprise (`salesforce_describe_object`, `salesforce_search_objects`) :** Les objets Salesforce matures `Account`, `Opportunity` ou `Contact` accumulent couramment **300 à 800+ champs personnalisés**. Appeler `salesforce_describe_object` déverse tout le dictionnaire de métadonnées des champs — incluant chaque tableau de valeurs de liste de sélection, indicateur de formule et nom de relation — dans une seule réponse JSON de plusieurs dizaines de kilo-octets.
2. **Absence de `limit` sur `salesforce_search_all` et journaux Apex géants (`salesforce_manage_debug_logs`) :** L'inspection du schéma sondé confirme que **`salesforce_search_all` ne dispose d'aucun paramètre `limit` au premier niveau**, et appeler `salesforce_manage_debug_logs` avec `includeBody=true` renvoie directement des traces d'exécution Apex brutes de plusieurs mégaoctets dans le contexte du modèle.
3. **Tableaux d'enregistrements SOQL non projetés (`salesforce_query_records`) :** Interroger de larges tableaux `fields` sur des centaines d'enregistrements CRM injecte des attributs JSON imbriqués répétitifs qui sont rejoués à chaque tour suivant.

### Règles pratiques d'hygiène pour Salesforce

- **Agréger avant de lister :** Exécutez d'abord `salesforce_aggregate_query` (`COUNT()`, `SUM()`, résumés groupés), puis appelez `salesforce_query_records` avec une projection `fields` stricte et un petit `limit`.
- **Garder `includeBody=false` au départ :** Listez les identifiants de journaux de débogage avec `salesforce_manage_debug_logs` en passant `includeBody=false`, puis ne récupérez que le `logId` ciblé derrière un garde-fou de troncature `16KB`.
- **Protéger `salesforce_describe_object` :** Anticipez des sorties massives sur `Account`/`Opportunity` et appuyez-vous sur le plafond de réponse `16KB` (ou la sérialisation structurelle **Terse** pour les listes répétitives d'enregistrements SOQL).

---

## Comparatif de 6 solutions de réduction de tokens MCP

Sur une pile d'ingénierie multi-serveurs (où 5 serveurs résidents totalisant **193 outils = 99 331 tok/tour** se replient à **387 tok/tour**, soit **-99,6 %**) ou sur une pile dédiée CRM + développement, six outils réels proposent des compromis distincts :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 proxy supplémentaire | Chargement paresseux natif sans proxy dans Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + plafond optionnel | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % de réduction initiale des schémas | Cœur Rust + CLI Python / TS / Rust | Supporte `stdio`, Streamable HTTP, OAuth et `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Découverte BM25 + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace de travail | Node.js + Docker + BDD + Web GUI | Séparation visuelle entre Admin CRM et espaces de code |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ (59,1 % sur JSON API GitHub) | Proxy transparent Python `terse-mcp` | Déduplication sans perte `__terse_table__` sur tableaux SOQL & listes de champs |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Couche 1 + Plafond `16KB` + Audit | Tout client MCP `stdio` | **94,7 %** sur Salesforce (7 351 → **387** tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms`, plafond `16KB` logs Apex/describe, autopsie hors ligne |

### Analyse détaillée et compromis honnêtes

1. **Anthropic Tool Search (`defer_loading`) :** Diffère les outils DDL/Apex lourds (`salesforce_manage_field`, `salesforce_write_apex`) jusqu'à la demande dans Claude Code (~85 % d'économie initiale). *Compromis :* Limité strictement à Claude/Anthropic API et laisse les extractions `describe` de 800 champs non compressées.
2. **Atlassian Labs `mcp-compressor` :** Supprime proprement les tutoriels SOQL/SOSL de Salesforce et offre la réduction récupérable `--shrinkfit` (>20 000 chars) lorsque `salesforce_describe_object` déborde. *Compromis :* Repose sur des binaires natifs compilés et ne propose pas d'autopsie hors ligne de la facturation.
3. **`mcpproxy-go` :** Option solide pour les équipes RevOps d'entreprise mélangeant Salesforce et des MCP communautaires grâce à la **quarantaine TPA** et aux contrôles SARIF. *Compromis :* Surcharge de gestion d'un démon et pas de compression JSON sans perte sur les lignes de requêtes SOQL en couche 2.
4. **MetaMCP :** Sépare `"Salesforce Ops"` de `"Frontend/Backend Dev"` via des espaces de noms Web GUI afin de ne jamais porter 7 351 tokens CRM en écrivant du code sans rapport. *Compromis :* Nécessite Docker/Node.js + base de données et ne replie **pas** les schémas à l'intérieur d'un espace actif.
5. **Terse :** S'attaque directement à la répétition en **couche 2** de Salesforce — compressant des centaines d'objets de champs identiques dans `salesforce_describe_object` ou d'enregistrements dans `salesforce_query_records` via `__terse_table__` sans perdre un seul nom de champ. *Compromis :* Ne réduit pas à lui seul la taxe de 7 351 tokens du schéma au Tour 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`) :** Replie les 15 outils Salesforce de **7 351 → 387 tokens/tour (-94,7 %)**, stoppe à `16KB` (`16 384` octets) les journaux de débogage Apex `includeBody=true` de plusieurs mégaoctets ou les descriptions `describe` de 800 champs, et détecte les effondrements de cache historiques via `token-autopsy`. *Compromis honnêtes :* `stdio` uniquement aujourd'hui (sans Web UI ni proxy Streamable HTTP ou OAuth distant), requiert **Python 3.11+**, et impose une troncature stricte `>16KB` plutôt qu'un encodage sans perte à la Terse.

---

## Auto-audit en 60 secondes et plan d'atténuation Salesforce

```bash
# 1. Mesurer hors ligne le coût du schéma Salesforce + MCP co-montés (0 appel réseau)
uvx hardfence mcp-audit

# 2. Vérifier sur les 7 derniers jours les boules de neige describe SObject / logs Apex
uvx hardfence autopsy --days 7
```

- **Écarter les schémas DDL admin du Tour 1 :** Enveloppez `@tsmztech/mcp-server-salesforce` derrière **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`defer_loading`**) pour que `salesforce_manage_field` (`799` tok) et `salesforce_aggregate_query` (`899` tok) ne chargent qu'au besoin.
- **Maîtriser les orgs d'entreprise :** Associez toujours le plafond `16KB` de `mcp-diet` à `salesforce_aggregate_query` en premier, `includeBody=false` sur les journaux de débogage, et **Terse** si vous exécutez de lourds exports SOQL multi-lignes.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `@tsmztech/mcp-server-salesforce` atteint-il en moyenne 490 tokens/outil avec seulement 15 outils ?
Près de la moitié (`3 593` des `7 351` tokens = `48,9 %`) provient de tutoriels SOQL/SOSL et d'exemples d'utilisation JSON intégrés dans les descriptions d'outils (`salesforce_aggregate_query` totalise 1 989 chars à lui seul), tandis qu'`inputSchema` (`3 199` tok) transporte des arborescences de recherche de profondeur 7 et une énumération `type` de champ Salesforce à 17 valeurs dans `salesforce_manage_field`.

### 2. Pourquoi `salesforce_describe_object` est-il si risqué dans de vraies orgs Salesforce ?
Les objets `Account`, `Opportunity` et `Contact` en production accumulent souvent 300 à 800+ champs personnalisés et de longues listes de sélection. Un seul appel non encadré à `salesforce_describe_object` renvoie des dizaines de kilo-octets de métadonnées JSON rejouées à chaque tour suivant.

### 3. `salesforce_search_all` prend-il en charge la pagination ou `limit` ?
Non — le sondage de son `inputSchema` montre que `salesforce_search_all` ne comporte aucun paramètre `limit` au premier niveau. Utilisez `salesforce_query_records` (qui supporte `limit` et une projection `fields` explicite) dès que vous avez besoin de résultats bornés, et gardez actif un garde-fou de troncature `16KB`.

### 4. Faut-il empiler `Terse` avec `hardfence mcp-diet` pour Salesforce ?
Oui, si votre flux inspecte régulièrement de grands tableaux de requêtes SOQL (`salesforce_query_records`) ou des métadonnées de champs personnalisés entre `16KB` et `50KB`. `mcp-diet` réduit les schémas au Tour 1 de `94,7 %` (`7 351 → 387` tok), tandis que `Terse` déduplique sans perte les clés CRM répétées en couche 2.

---

## Benchmarks associés

- [Accueil des benchmarks](../index.md)
- [Tableau comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pairs CRM et Exploitation : [HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
