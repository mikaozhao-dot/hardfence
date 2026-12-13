# Benchmark Token de Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) : Audit du préréglage à 14 153 tokens/tour et analyse OpenAPI de profondeur 18

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [简体中文](../../zh-CN/tools/feishu-lark.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Le serveur officiel `@larksuiteoapi/lark-mcp` de ByteDance connecte directement les agents de développement et d'exploitation aux discussions de groupe Feishu / Lark, à Bitable (tableurs multidimensionnels), à Docs, aux nœuds Wiki, aux contacts et aux permissions Drive. C'est un pilier des flux d'ingénierie et d'opérations bilingues dans Claude Code, Cursor, Codex CLI et Antigravity.

Comme `@larksuiteoapi/lark-mcp` est livré avec un **préréglage par défaut de 19 outils**, les équipes supposent souvent que son coût en contexte est léger. Le sondage du serveur actif en `stdio` local raconte tout autre chose : même le **préréglage réduit de 19 outils** consomme **14 153 tokens par tour** (soit une moyenne de **745 tokens/outil**), en raison d'arborescences `inputSchema` dérivées d'OpenAPI atteignant une **profondeur de 18**. L'activation du catalogue complet `-t preset.all` dépasse **100+ outils** et environ 75 000 tokens par tour.

---

## Source des données et métriques clés

| Indicateur | Valeur | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | Sonde `tools/list` locale en direct via `stdio` (`mcp_probe.probe_server`) |
| **Cible en amont** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **Outils exposés** | **19** *(préréglage par défaut)* | S'étend à **100+ outils** avec `-t preset.all` / indicateurs OpenAPI personnalisés |
| **Coût brut du schéma (Tour 1)** | **14 153 tok/tour** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Moyenne par outil** | **745 tok/outil** | Densité de schéma la plus élevée parmi les serveurs de messagerie de ce lot |
| **Schéma minifié (`minify_tool_schema()`)** | **6 190 tok/tour** | `-56,3 %` après réduction hiérarchique des descriptions et métadonnées |
| **Coût replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 97,3 %** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema` seul = `12 830` tokens (**90,7 %** du total) |

---

## Anatomie couche 1 : arborescences OpenAPI de profondeur 18 et matrices d'énumérations

L'inspection du schéma capturé sur les 19 outils explique pourquoi `@larksuiteoapi/lark-mcp` atteint 745 tokens par outil en moyenne alors que les champs `description` de premier niveau ne totalisent que **701 tokens** :

1. **Domination extrême d'`inputSchema` (`12 830` tokens sur `14 153` = 90,7 %) :** Presque chaque point de terminaison reflète l'enveloppe imbriquée `path` + `params` + `data` de l'OpenAPI Feishu. Sur 19 outils, `inputSchema` embarque **209 propriétés**, **31 énumérations (135 valeurs d'énumération)** et une clé supplémentaire `execution` (`Metadata noise`).
2. **Imbrication JSON de profondeur 18 (`bitable_v1_appTable_create`) :** Atteignant **2 142 tokens bruts**, `bitable_v1_appTable_create` imbrique 43 propriétés et 4 152 chars de descriptions de schéma jusqu'à la profondeur 18 (`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`).
3. **Explosion d'énumérations et de matrices de permissions :** `im_v1_chat_create` (**2 299 tokens bruts**) concentre 30 propriétés, 9 énumérations (19 valeurs) et 5 630 chars de documentation de schéma ; `drive_v1_permissionMember_create` (**1 055 tokens**) encode 5 énumérations totalisant 30 valeurs (`8` variantes `member_type`, `7` variantes `type` et des énumérations de rôles).
4. **Le piège `-t preset.all` :** Alors que le préréglage de 19 outils coûte 14 153 tokens/tour, activer `-t preset.all` expose plus de 100 points de terminaison OpenAPI, franchissant le plafond de 40 outils de Cursor et dépassant ~75k+ tokens par tour.

### Top 5 des outils les plus lourds dans `@larksuiteoapi/lark-mcp` (préréglage 19 outils)

| Rang | Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2 299** | 853 | 30 propriétés, 9 énumérations (19 valeurs), 5 630 chars de docs imbriquées |
| 2 | `bitable_v1_appTable_create` | **2 142** | 782 | Arborescence Bitable de **profondeur 18** (43 propriétés, 4 152 chars de desc.) |
| 3 | `im_v1_message_create` | **1 262** | 271 | Longues consignes de messagerie/cartes dans `inputSchema` |
| 4 | `bitable_v1_appTableRecord_search` | **1 087** | 561 | AST de filtrage de **profondeur 11** avec énumération à 12 opérateurs et tri |
| 5 | `drive_v1_permissionMember_create` | **1 055** | 494 | 5 énumérations de permissions/membres (30 valeurs au total) |

Même après qu'une minification agressive (`minify_tool_schema()`) réduit l'empreinte de `14 153 → 6 190` tokens (`-56,3 %`), l'AST OpenAPI résiduel consomme encore plus de 6 000 tokens par tour. Le repliement derrière `hardfence mcp-diet` ramène aussi bien le préréglage de 19 outils que les configurations `-t preset.all` à 100+ outils à **387 tokens/tour (-97,3 %)**.

---

## Risques de couche 2 : pagination imbriquée et extractions Bitable de 500 lignes

`@larksuiteoapi/lark-mcp` introduit également des pièges subtils en **couche 2 (`tools/call`)** :

1. **Paramètres de pagination enfouis (`params.page_size` vs `limit` au premier niveau) :** Aucun des 10 outils de lecture/liste n'expose de champs `limit` ou `page` au premier niveau. La pagination se cache dans `params` ou `data` (`page_size`, `page_token`), et `bitable_v1_appTableRecord_search` autorise jusqu'à **500 lignes par requête**. L'appeler sans `page_size` restreint ni projection `field_names` renvoie d'énormes tableaux JSON d'objets texte riche, personne et pièce jointe.
2. **Extractions complètes de documents et d'historiques de discussion :** `docx_v1_document_rawContent` renvoie en une seule charge utile le texte brut complet d'un document Feishu, tandis que `im_v1_message_list` peut retourner de denses charges de cartes et de fils multi-utilisateurs rejouées à chaque tour suivant.

### Règles pratiques d'hygiène pour Feishu / Lark

- **Cibler strictement les projections Bitable :** Spécifiez toujours `params.page_size` (par exemple `20`–`50`) et `data.field_names` dans `bitable_v1_appTableRecord_search`, ainsi que des conditions `filter` étroites.
- **Paginer les messages et recherches Wiki :** Passez explicitement `page_size` et des fenêtres `start_time`/`end_time` à `im_v1_message_list` plutôt que de balayer des historiques de groupe entiers.
- **Plafonner les lectures brutes de documents :** Protégez `docx_v1_document_rawContent` avec un garde-fou de troncature à `16KB` afin que des spécifications de plusieurs milliers de mots n'inondent pas le contexte actif.

---

## Comparatif de 6 solutions de réduction de tokens MCP

Sur des stations de travail lourdes (où une pile de 5 serveurs totalisant **193 outils = 99 331 tok/tour** se replie à **387 tok/tour**, soit **-99,6 %**) comme sur des configurations bilingues Lark/Feishu, six solutions réelles traitent différemment la couche 1 et la couche 2 :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 proxy supplémentaire | Zéro configuration de proxy local dans Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + plafond optionnel | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % de réduction initiale des schémas | Cœur Rust + CLI Python / TS / Rust | Supporte `stdio`, Streamable HTTP, OAuth et `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Contourne les limites de 40/128 outils avec quarantaine TPA & contrôles SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace de travail | Node.js + Docker + BDD + Web GUI | Séparation visuelle claire entre Ops Lark et espaces de code |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ (59,1 % sur JSON API GitHub) | Proxy transparent Python `terse-mcp` | Sérialisation sans perte `__terse_table__` pour les JSON Bitable de 500 lignes |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Couche 1 + Plafond `16KB` + Audit | Tout client MCP `stdio` | **97,3 %** sur préréglage Lark (14 153 → **387** tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms` sur 19 ou 100+ outils OpenAPI + garde-fou `16KB` |

### Analyse détaillée et compromis honnêtes

1. **Anthropic Tool Search (`defer_loading`) :** Permet à Claude Code de différer les schémas `bitable_*` et `drive_*` jusqu'au besoin, économisant ~85 % au départ. *Compromis :* Limité à Claude/Anthropic API ; ne fonctionne ni dans Cursor ni dans Codex CLI, et laisse les réponses `docx_v1_document_rawContent` non compressées.
2. **Atlassian Labs `mcp-compressor` :** Excellent choix si vous exposez `@larksuiteoapi/lark-mcp` via Streamable HTTP ou si vous avez besoin de la récupération `--shrinkfit` (>20 000 chars) pour de grosses requêtes Bitable. *Compromis :* Repose sur des binaires natifs compilés et ne propose pas d'autopsie hors ligne de la facturation.
3. **`mcpproxy-go` :** Indispensable si vous souhaitez un démon Go centralisé avec **quarantaine TPA** et recherche BM25 sur 100+ points de terminaison `-t preset.all`. *Compromis :* La gestion du démon et les approbations de quarantaine alourdissent l'usage individuel, et il ne déduplique pas les clés JSON Bitable en couche 2.
4. **MetaMCP :** Sépare `"Feishu Ops"` de `"Backend Dev"` via des espaces de noms Web GUI. *Compromis :* Nécessite Docker/Node.js + base de données de support, et n'effectue **pas** de repliement BM25 par tour à l'intérieur d'un espace de travail actif (les 14 153 tokens du préréglage chargent toujours ensemble).
5. **Terse :** Compagnon idéal en **couche 2** lorsque `bitable_v1_appTableRecord_search` ou `im_v1_message_list` renvoie des tableaux répétitifs d'objets JSON — compressant clés et structures sans perte via `__terse_table__`. *Compromis :* Laisse intacts les 14 153 tokens de couche 1 sauf s'il est couplé à un outil de repliement.
6. **`hardfence` (`mcp-diet` + `token-autopsy`) :** Replie `@larksuiteoapi/lark-mcp` de **14 153 → 387 tokens/tour (-97,3 %)** — et conserve exactement le même plafond de **387 tokens** même si vous activez `-t preset.all` (100+ outils) — tout en appliquant un garde-fou de réponse `16KB` (`16 384` B) et des diagnostics hors ligne `token-autopsy`. *Compromis honnêtes :* `stdio` uniquement aujourd'hui (sans Web UI ni proxy Streamable HTTP ou OAuth distant), requiert **Python 3.11+**, et tronque les réponses `>16KB` avec des indications de pagination au lieu d'un encodage sans perte à la Terse.

---

## Auto-audit en 60 secondes et plan d'action Feishu / Lark

Auditez votre configuration locale hors ligne avant de modifier vos préréglages :

```bash
# 1. Mesurer le poids réel des schémas au Tour 1 entre lark-mcp et les serveurs associés
uvx hardfence mcp-audit

# 2. Imputer les dépenses des 7 derniers jours (défauts de cache vs extractions Bitable/Docs)
uvx hardfence autopsy --days 7
```

- **Si vous voulez toute la puissance de `-t preset.all` (100+ outils) sans dépasser la limite de 40 outils de Cursor ni brûler ~75k+ tok/tour :** Enveloppez `@larksuiteoapi/lark-mcp` derrière **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`mcpproxy-go`**) afin que seuls **387 tokens** restent résidents.
- **Si vous interrogez régulièrement de grandes tables Bitable :** Empilez **Terse** sous `mcp-diet`, et passez explicitement `params.page_size` + `data.field_names`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi le préréglage de 19 outils Feishu / Lark coûte-t-il encore 14 153 tokens par tour ?
Parce que 90,7 % (`12 830` tokens) résident dans les arborescences `inputSchema` générées par OpenAPI — incluant des constructeurs de champs Bitable imbriqués à profondeur 18 (`bitable_v1_appTable_create` à `2 142` tok), 31 énumérations (135 valeurs) et `im_v1_chat_create` (`2 299` tok). Même la minification laisse `6 190` tokens derrière elle, rendant le repliement paresseux nettement plus efficace.

### 2. Que se passe-t-il si j'active `-t preset.all` sur `@larksuiteoapi/lark-mcp` ?
Activer `-t preset.all` expose plus de 100 points de terminaison OpenAPI Feishu, dépassant la limite de 40 outils de Cursor et environ 75 000+ tokens par tour, à moins de le placer derrière un proxy de repliement BM25 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) ou `defer_loading` d'Anthropic.

### 3. Pourquoi aucun filtre `limit` de premier niveau n'apparaît-il sur les outils de lecture Feishu ?
Dans `@larksuiteoapi/lark-mcp`, les paramètres de pagination (`page_size`, `page_token`) sont imbriqués à l'intérieur des objets `params` ou `data` plutôt qu'en arguments de premier niveau. Les agents qui manquent cette pagination imbriquée peuvent extraire accidentellement jusqu'à 500 enregistrements Bitable en un seul appel `bitable_v1_appTableRecord_search`.

### 4. Comment `hardfence` gère-t-il les extractions `docx_v1_document_rawContent` ?
`hardfence mcp-diet` applique un plafond déterministe de troncature des réponses à `16KB` (`16 384` octets) accompagné d'indications de pagination, empêchant les extractions de documents ou de discussions de plusieurs mégaoctets de gonfler durablement les tours suivants.

---

## Benchmarks associés

- [Accueil des benchmarks](../index.md)
- [Tableau comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pairs Communication et Espace de travail : [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
