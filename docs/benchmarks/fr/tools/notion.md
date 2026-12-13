# Benchmark des tokens de Notion MCP : 23 921 tokens, densité OpenAPI `inputSchema` et limites de la minification

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [简体中文](../../zh-CN/tools/notion.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données & Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation** : Je suis l'auteur de `hardfence` (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub, et tous les chiffres locaux du benchmark peuvent être reproduits hors ligne via la CLI (`uvx hardfence mcp-audit`).

Brancher `@notionhq/notion-mcp-server` sur Claude Code, Cursor, Codex CLI ou Antigravity paraît trompeusement simple — il n'enregistre que **24 outils**. Pourtant, une sonde `stdio` en direct révèle **23 921 tokens/tour** au tour 1, soit une moyenne de **997 tokens par outil**. Plus important encore, comme **93,8 %** de ce poids se trouve dans des charges `inputSchema` générées par OpenAPI plutôt que dans des descriptions verbeuses, la minification naïve de schéma l'entame à peine (**-7,9 %**), rendant le repliement par découverte paresseuse (**-98,4 %**) indispensable.

---

## Source des données et métriques de référence

| Indicateur | Valeur mesurée | Notes |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | `mcp_probe.probe_server` : `NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **Outils exposés** | **24** | Points d'accès `API-*` dérivés d'OpenAPI (`API-post-search`, `API-patch-page`, `API-query-data-source`, etc.) |
| **Empreinte brute du schéma (Couche 1)** | **23 921 tokens / tour** | Moyenne de **997 tokens / outil** (plus forte densité par outil parmi les bases de connaissances locales) |
| **Empreinte de schéma minifié** | **22 030 tokens / tour** | La minification (`minify_tool_schema()`) n'économise que **-7,9 %** (`1 891` tokens) |
| **Empreinte repliée (`mcp-diet`)** | **387 tokens / tour** | **98,4 %** de réduction en Couche 1 (économise `23 534` tokens/tour) |
| **Étiquette principale de gonflement** | `Deep schemas` | `22 445` tokens sur `23 921` résident dans `inputSchema` |

---

## Diagnostic de schéma Couche 1 : pourquoi la génération OpenAPI met la minification en échec

Contrairement aux serveurs MCP riches en prose comme [Obsidian MCP](../tools/obsidian.md) (où 30,7 % des tokens sont des instructions), `@notionhq/notion-mcp-server` possède de **minuscules descriptions de premier niveau (`521` tokens au total sur les 24 outils)** et des `annotations` modestes (`375` tokens). À la place, **22 445 tokens (93,8 %)** sont enfermés dans des graphes `inputSchema` profondément imbriqués générés directement à partir de la spécification REST OpenAPI de Notion :

- **Arbres profonds d'unions et de propriétés** : Les schémas atteignent une **profondeur d'imbrication de 10** et regroupent **100 définitions d'enums (129 valeurs)** couvrant les types de blocs Notion, les indicateurs de style de texte enrichi, les palettes de couleurs, les opérateurs composés de filtre (`and`/`or`) et les unions de correctifs markdown.
- **La minification frappe un mur** : Supprimer docstrings et espaces ne fait passer le catalogue que de `23 921` à **`22 030` tokens (-7,9 %)**. Même minifiés, les 24 outils de Notion occupent encore plus de 11 % d'une fenêtre de contexte de 200k à chaque nouveau tour ou lancement de sous-agent — alors que le repliement derrière `mcp_discover` + `mcp_invoke` fait chuter le surcoût du tour 1 à **387 tokens/tour (-98,4 %)**.

### Top 5 des outils les plus lourds dans `@notionhq/notion-mcp-server`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Pourquoi il reste lourd après minification |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1 794** | 1 330 | Schéma union de profondeur 5 avec 20 propriétés pour recherche/remplacement markdown et mises à jour |
| `API-post-search` | **1 459** | 1 047 | Filtres de recherche d'espace, unions d'objets de tri et curseurs de pagination |
| `API-patch-page` | **1 215** | 1 075 | Cartes imbriquées de propriétés de page, unions icône/couverture et indicateurs d'archivage |
| `API-post-page` | **1 114** | 994 | Unions d'objet parent (`page_id` / `database_id` / `data_source_id`), propriétés et tableaux de blocs enfants |
| `API-query-data-source` | **1 051** | 1 029 | AST composé de filtres de base (`and`/`or`/prédicats de type) et tris multi-clés |

Observez `API-query-data-source` : la minification ne retire que **22 tokens** (`1 051 → 1 029`) parce que presque chaque octet est du JSON Schema structurel.

---

## Risques de gonflement des réponses Couche 2 (`tools/call`)

Les réponses REST de Notion sont notoirement verbeuses dans les sessions multi-tours, amplifiant les coûts de Couche 1 :

1. **Inflation JSON d'arbres de blocs (`API-get-block-children`, `API-retrieve-a-block`)** : Chaque paragraphe, titre, puce ou encadré renvoie des tableaux `rich_text[]` imbriqués, des objets `annotations`, des pointeurs `parent` et des blocs UUID `created_by` / `last_edited_by`. Une page de spécification moyenne de 1 500 mots s'étend facilement en `20KB–45KB` de JSON de blocs Notion brut.
2. **Vidages larges de lignes de base de données (`API-query-data-source`)** : Renvoyer 100 lignes de base sans filtrage de propriétés déverse des dictionnaires complets multi-colonnes (options de sélection, tableaux d'ID de relation, objets de date et objets utilisateur) pour chaque ligne.

**Mesures pratiques en Couche 2 :**
- Privilégiez `API-retrieve-page-markdown` à `API-get-block-children` dès que vous n'avez besoin que du texte lisible de la page plutôt que des UUID de blocs.
- Passez toujours un `page_size` serré et `filter_properties` sur `API-query-data-source` / `API-retrieve-a-page`.
- Gardez le rail de troncature `>16KB` de `mcp-diet` actif (ou empilez **Terse** en amont si vous exécutez des requêtes structurées répétées qui doivent rester sans perte).

---

## Comparaison de 6 solutions de réduction des tokens MCP

| Outil | Cible principale | Support client | Économies mesurées / rapportées | Runtime et installation | Point fort marquant |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API Anthropic & Claude Code uniquement | ~85 % de réduction de schéma initiale | Intégré (`defer_loading: true`), 0 processus extra | Zéro proxy local ; intégration native au cache de prompt |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70–97 % de réduction initiale | Cœur Rust ; paquets Python / TS / Rust + CLI | Compression configurable + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon proxy local Go compilé + Web UI | Quarantaine Tool Poisoning Attack (TPA) & portes d'approbation |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | Tout client MCP | Dépend du découpage par espace de travail | Passerelle Docker / Node.js + BDD + Web GUI | Frontières visuelles d'espaces entre projets |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40–80 %+ sur sorties JSON verbeuses | Proxy `stdio` transparent Python `terse-mcp` | Compression sans perte `__terse_table__` sur tableaux de lignes/blocs Notion |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + Plafond `>16KB` + Audit | Tout client MCP `stdio` | **98,4 %** sur Notion (`23 921 → 387` tok/tour) | Stdlib Python 3.11+ pur, 0 dép. externe | Repliement BM25 `<0.2ms` zéro dép. + diagnostic `token-autopsy` |

### Compromis lors du déploiement avec Notion MCP

- **Anthropic Tool Search (`defer_loading`)** : Excellent pour les pipelines uniquement Claude, éliminant l'essentiel de la taxe de démarrage à froid de `23 921` tokens de Notion sans wrapper local — mais il n'aidera ni dans Cursor ni dans Codex CLI et ne réduira pas les charges `API-get-block-children`.
- **Atlassian `mcp-compressor`** : Solide proxy multi-clients ; utilisez le repliement maximal plutôt que la minification des seules descriptions puisque celles de Notion ne font déjà que `521` tokens. Utile si vous connectez aussi des serveurs HTTP/OAuth distants.
- **`mcpproxy-go`** : Choix solide si Notion tourne aux côtés de MCP communautaires et que vous souhaitez un chargement paresseux BM25 plus une quarantaine de sécurité TPA dans un seul démon Go.
- **MetaMCP** : Permet d'isoler Notion dans un espace `"Docs & PM"` afin que les sessions de code restent légères, mais dans cet espace les `23 921` tokens se chargent toujours sans découverte paresseuse.
- **Terse** : Comme les réponses de blocs et bases Notion répètent des clés identiques (`rich_text`, `annotations`, `plain_text`, `type`) des dizaines de fois par appel, **Terse** brille comme compagnon Couche 2 — mais ne vous y fiez jamais seul car il laisse intacts les `23 921` tokens de schéma Couche 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** : Replie les 24 outils `API-*` à **387 tokens/tour (-98,4 %)** sans aucune dépendance externe. **Compromis honnêtes** : `stdio` uniquement aujourd'hui (pas de Web UI, pas de proxy distant HTTP/OAuth), requiert **Python 3.11+**, et impose un plafond strict de réponse `>16KB` avec indices de pagination plutôt qu'une sérialisation structurelle sans perte à la Terse.

---

## Auto-audit CLI en 60 secondes et plan d'action

Vérifiez le coût réel en tokens de Notion dans votre propre configuration client (lecture seule, zéro appel réseau) :

```bash
uvx hardfence mcp-audit
```

Consultez l'historique des sessions pour voir si les écritures de schémas au tour 1 ou les réponses `API-get-block-children` / `API-query-data-source` dominent votre facture :

```bash
uvx hardfence autopsy --days 7
```

1. **Correctif immédiat Couche 1** : Encapsulez `@notionhq/notion-mcp-server` avec `mcp-diet` (`387` tok/tour), `mcp-compressor`, `mcpproxy-go` ou `defer_loading` de Claude.
2. **Hygiène Couche 2** : Utilisez `API-retrieve-page-markdown` par défaut pour les lectures, passez `page_size` + `filter_properties` sur les requêtes de base de données, et empilez **Terse** si vous extrayez de grands jeux de lignes sans perte.

---

## Foire aux questions (FAQ)

### 1. Pourquoi Notion MCP coûte-t-il 23 921 tokens pour seulement 24 outils ?
`@notionhq/notion-mcp-server` génère automatiquement les schémas `API-*` directement depuis la spécification OpenAPI de Notion, intégrant des filtres de propriétés imbriqués sur 10 niveaux, des objets de texte enrichi et **100 blocs enum** dans `inputSchema` — poussant le poids moyen à **997 tokens/outil**.

### 2. Pourquoi la compression/minification de schéma n'a-t-elle guère réduit Notion MCP ?
Parce que **93,8 % (`22 445` tokens)** de l'empreinte de Notion provient de champs structurels `inputSchema` et d'unions imbriquées plutôt que de longues docstrings (`521` tokens au total). Minifier les espaces et descriptions via `minify_tool_schema()` ne retire que **-7,9 %** (`23 921 → 22 030`), alors que le repliement paresseux réduit de **98,4 %** jusqu'à **387 tokens/tour**.

### 3. Dois-je utiliser `API-retrieve-page-markdown` au lieu d'`API-get-block-children` ?
Oui, pour lire le contenu d'une page. `API-get-block-children` renvoie du JSON verbeux par bloc (UUID, `rich_text[]`, `annotations`, références utilisateur) qui gonfle le rejeu de conversation en Couche 2, tandis que la récupération Markdown reste compacte à moins d'avoir besoin des ID de blocs pour éditer des blocs précis.

### 4. Puis-je combiner `hardfence mcp-diet` et `Terse` sur Notion MCP ?
Oui. Le repliement Couche 1 (`mcp-diet` / `mcp-compressor` / `defer_loading`) supprime la taxe de schéma initiale de `23 921` tokens, tandis que `Terse` compresse les charges JSON répétitives `API-query-data-source` et les listes de blocs en Couche 2 avant d'atteindre le plafond de troncature `16KB`.

---

## Benchmarks associés et navigation

- **Table maîtresse phare** : [Benchmark réel des tokens de 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie** : [Benchmark MCP Bases de données, Connaissances & Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pairs** : [Confluence MCP](../tools/confluence.md) · [Airtable MCP](../tools/airtable.md) · [Obsidian MCP](../tools/obsidian.md)
- **Répertoire** : [Index des benchmarks](../index.md)
