# Benchmark Token de Google Drive MCP : 42 764 tokens, prolifération d'un bundle de 131 outils et schémas d'alias dupliqués

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [简体中文](../../zh-CN/tools/google-drive.md) | [Index des benchmarks](../index.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Installer `piotr-agier/google-drive-mcp` (`@piotr-agier/google-drive-mcp@2.14.1`) en s'attendant à un simple explorateur de fichiers réserve une surprise immédiate : il enregistre **131 outils** consommant **42 764 tokens/tour** dès le Tour 1. L'extraction et l'analyse de son schéma complet `createMcpServer()` révèlent **trois anti-modèles cumulatifs** — une suite Google Workspace à 5 surfaces déguisée en Drive, des schémas d'alias littéralement dupliqués et un nombre d'outils qui dépasse silencieusement le plafond de 40 outils de Cursor comme la limite de 128 fonctions d'OpenAI.

---

## Source des données et métriques de référence

| Indicateur | Valeur extraite | Notes |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** | `piotr-agier/google-drive-mcp` (commit `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`, npm `@piotr-agier/google-drive-mcp@2.14.1`, `createMcpServer()` via `InMemoryTransport`) |
| **Outils exposés** | **131** | Dépasse le plafond de 40 outils de Cursor (3,3×) et la limite stricte de 128 fonctions d'OpenAI |
| **Empreinte brute du schéma (Couche 1)** | **42 764 tokens / tour** | Moyenne de **326 tokens / outil** (`34 754` dans `inputSchema`, `5 597` dans `description`) |
| **Schéma minifié (`minify_tool_schema()`)** | **29 624 tokens / tour** | La minification économise `-30,7 %` mais laisse encore ~30k tokens dès le départ |
| **Empreinte repliée (`mcp-diet`)** | **387 tokens / tour** | **Réduction de 99,1 %** en couche 1 (économise `42 377` tokens/tour) |
| **Étiquettes principales de gonflement** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Profondeur d'imbrication max `9` ; `75` énumérations (`294` valeurs) |

---

## Diagnostic de schéma couche 1 : 3 anti-modèles cumulatifs

L'inspection des 131 définitions d'outils extraites de `piotr-agier/google-drive-mcp` explique pourquoi `google-drive` figure parmi les serveurs unitaires les plus lourds de toute la catégorie Bureautique/SaaS :

1. **Cinq produits Workspace regroupés dans un seul serveur (131 outils) :** Sous le nom de serveur `google-drive`, le paquet monte **Google Drive (30 outils)**, **Google Docs (36 outils)**, **Google Sheets (34 outils)**, **Google Slides (25 outils)** et **Google Calendar (6 outils)**. Demander à un agent de trouver un PDF dans Drive injecte simultanément 34 schémas de mise en forme de tableur et 25 schémas de mise en page de diapositives au Tour 1.
2. **Schémas d'alias littéralement dupliqués (`~3 656` tokens pour une seule opération) :** Plusieurs alias de commodité réenregistrent exactement le même schéma géant au lieu de partager ou de masquer les noms obsolètes :
   - `formatGoogleDocParagraph` (**1 793** tokens) est explicitement documenté comme `"Alias for applyParagraphStyle"` (**1 863** tokens) — les deux dupliquent exactement le même `inputSchema` de mise en forme de paragraphe à 28 propriétés et 8 énumérations (`34` valeurs) !
   - `formatGoogleDocText` (**648** tokens) duplique `applyTextStyle`, et `addSheet` (**160** tokens) sert explicitement d'alias à `addSpreadsheetSheet`.
3. **Dépassement silencieux des plafonds clients (limites à 40 outils et 128 fonctions) :** Avec **131 outils**, connecter nativement `piotr-agier/google-drive-mcp` franchit la limite API de 128 fonctions d'OpenAI avant même d'ajouter un second serveur, et dépasse de plus de trois fois la recommandation de 40 outils de Cursor.

### Top 5 des outils les plus lourds dans `piotr-agier/google-drive-mcp`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1 863** | 1 412 | 28 propriétés Docs d'alignement, bordures, trame et 8 énumérations (34 valeurs) |
| `formatGoogleDocParagraph` | **1 793** | 1 412 | Alias dupliqué exact d'`applyParagraphStyle` portant un `inputSchema` identique |
| `styleDocTable` | **1 433** | 1 061 | Structures imbriquées de marge de cellule, couleur RVB et plages de tableau Docs |
| `updateGoogleSheetIfUnchanged` | **1 083** | 414 | Consignes de vérification conditionnelle + matrices de mise à jour A1 |
| `getGoogleSheetCells` | **756** | 407 | Spécifications multi-plages A1, modes de rendu et options de métadonnées de grille |

---

## Risques de gonflement des réponses en couche 2 (`tools/call`)

Dès qu'un agent commence à lire des documents ou des feuilles de calcul Workspace, les charges utiles de couche 2 enflent rapidement :

- **Explosions cellule par cellule dans les tableurs (`getGoogleSheetCells`) :** Renvoyer des grilles formatées inclut les coordonnées A1, formules, `formattedValue` et structures de style pour chaque cellule sur de larges plages — franchissant rapidement `20KB–80KB` sur des feuilles opérationnelles.
- **Arborescences JSON complètes de documents et présentations (`getGoogleDocContent`, `getGoogleSlidesContent`) :** Extraire des charges Docs ou Slides non paginées déverse des arbres structurels, des styles en ligne et des notes du présentateur dans la transcription.
- **Parcours Drive sans borne (`listFolder`, `search`) :** Des requêtes larges sans filtres `pageSize` / `query` serrés renvoient des centaines d'enregistrements de métadonnées avec tableaux de propriétaires et permissions.

**Mesures pratiques d'atténuation en couche 2 :**
- Utilisez des lecteurs de documents paginés (`readGoogleDocPaginated` / `getGoogleDocContentPaginated`) et des plages A1 étroites (`Sheet1!A1:F50`) sur Sheets.
- Passez des requêtes `q` précises et de faibles bornes `pageSize` sur `listFolder` et `search`.
- Maintenez actif le garde-fou de troncature `>16KB` de `mcp-diet` (ou empilez **Terse** lors du traitement de tableaux répétitifs de lignes Sheets).

---

## Comparatif de 6 solutions de réduction de tokens MCP

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 processus en plus | Chargement paresseux natif Anthropic sur de vastes catalogues |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70–97 % de réduction initiale des schémas | Cœur Rust ; paquets Python / TS / Rust + CLI | Compression multi-clients + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Proxy démon Go local compilé + Web UI | Contourne les plafonds de 40/128 outils + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend des bascules/découpages d'outils | Passerelle Docker / Node.js + BDD + Web GUI | Bascules par outil pour désactiver manuellement Docs/Slides inutilisés |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40–80 %+ sur sorties JSON verbeuses | Proxy `stdio` transparent Python `terse-mcp` | Compression sans perte `__terse_table__` sur `getGoogleSheetCells` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **99,1 %** sur Google Drive (`42 764 → 387` tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Réduit 131 outils à 2 méta-outils (`387` tok) + plafond `16KB` + audit |

### Compromis de déploiement avec Google Drive MCP

- **Anthropic Tool Search (`defer_loading`) :** Réduit l'encombrement initial dans Claude Code, mais laisse sans protection Cursor et les clients compatibles OpenAI limités à 128 outils.
- **Atlassian `mcp-compressor` :** Excellent proxy multi-clients prêt à l'emploi ; replie la surface de 131 outils derrière `get_tool_schema` + `invoke_tool` et ajoute `--shrinkfit` (>20k chars) pour les grosses lectures Sheets.
- **`mcpproxy-go` :** Résout explicitement les limites strictes de 40 outils (Cursor) et 128 fonctions (OpenAI) via la recherche BM25 tout en mettant en quarantaine les descriptions tierces non fiables.
- **MetaMCP :** Son interface Web de bascule par outil est pratique si vous voulez désactiver définitivement les 25 outils Slides et les 6 outils Calendar à la passerelle — mais pour les 100 outils Drive/Docs/Sheets restants, un repliement paresseux BM25 reste préférable.
- **Terse :** Précieux en aval lorsque `getGoogleSheetCells` ou `listFolder` renvoie des tableaux JSON tabulaires répétitifs, mais impuissant seul face au dépassement des `42 764` tokens au Tour 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`) :** Compresse les 131 outils en `mcp_discover` + `mcp_invoke` (**387 tokens/tour, -99,1 %**), réglant à la fois le gonflement en tokens et les plafonds à 40/128 outils dans une seule enveloppe `stdio` sans dépendance. **Compromis honnêtes :** `stdio` uniquement aujourd'hui (pas de Web UI, ni de proxy Streamable HTTP ou OAuth distant), nécessite **Python 3.11+**, et applique un plafond strict `>16KB` avec indications de pagination plutôt qu'un encodage sans perte à la Terse.

---

## Auto-audit CLI en 60 secondes et plan d'action

Vérifiez si votre serveur Google Drive dépasse déjà les 40k tokens ou enfreint les limites d'outils du client :

```bash
uvx hardfence mcp-audit
```

Inspectez les sessions passées pour distinguer les défauts de cache à `42 764` tokens au Tour 1 des charges utiles géantes `getGoogleSheetCells` / `getGoogleDocContent` :

```bash
uvx hardfence autopsy --days 7
```

1. **Correctif obligatoire en couche 1 :** Repliez `piotr-agier/google-drive-mcp` derrière `mcp-diet` (`387` tok/tour), `mcp-compressor`, `mcpproxy-go` ou `defer_loading` de Claude.
2. **Hygiène en couche 2 :** Paginez toujours les lectures Docs et contraignez les plages A1 dans Sheets ; empilez **Terse** lors de l'extraction de larges grilles de tableur sans perte.

---

## Foire aux questions (FAQ)

### 1. Pourquoi Google Drive MCP enregistre-t-il 131 outils et 42 764 tokens ?
`piotr-agier/google-drive-mcp` est en réalité une suite Workspace à 5 produits : il regroupe Drive (30), Docs (36), Sheets (34), Slides (25) et Calendar (6) dans un unique serveur, et duplique même des schémas géants sous des noms d'alias comme `formatGoogleDocParagraph` (`1 793` tok) face à `applyParagraphStyle` (`1 863` tok).

### 2. Pourquoi `piotr-agier/google-drive-mcp` échoue-t-il ou ignore-t-il des outils dans OpenAI et Cursor ?
Avec **131 outils**, il dépasse silencieusement la limite stricte de 128 fonctions de l'API OpenAI et sature le plafond de 40 outils de Cursor. Le replier derrière un proxy à 2 outils comme `hardfence mcp-diet` (`387` tok/tour) ou `mcpproxy-go` rend les 131 capacités découvrables via BM25 tout en n'exposant que 2 à 5 outils au modèle.

### 3. La minification de schéma suffit-elle à corriger Google Drive MCP ?
La minification réduit de **-30,7 %** (`42 764 → 29 624` tokens), mais **les 131 outils restent tous enregistrés**, laissant ~30k tokens initiaux et continuant d'enfreindre le plafond de 128 fonctions. Un repliement paresseux en couche 1 (**-99,1 %** vers `387` tokens) est indispensable.

### 4. Comment Google Drive MCP se compare-t-il à Gmail MCP ?
On remarque que `piotr-agier/google-drive-mcp` explose par prolifération multi-surfaces de 131 outils (`42 764` tokens, moy. `326`/outil), alors que [Gmail MCP](../tools/gmail.md) (`14` outils = `14 167` tokens, moy. `1 012`/outil) explose via des docstrings de 7 500 chars et des unions Pydantic `anyOf`. Tous deux dépassent 97 % à 99 % d'économie une fois repliés derrière `mcp-diet`.

---

## Benchmarks associés et navigation

- **Tableau maître phare :** [Benchmark réel de 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark Token MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pairs Bureautique et Docs :** [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md) · [Gmail MCP](../tools/gmail.md)
- **Répertoire :** [Index des benchmarks](../index.md)
