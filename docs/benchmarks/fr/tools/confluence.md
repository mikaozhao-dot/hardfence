# Benchmark Token de Confluence MCP : 13 784 tokens, bruit de métadonnées FastMCP et `mcp-compressor` vs `mcp-diet`

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [简体中文](../../zh-CN/tools/confluence.md) | [Index des benchmarks](../index.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Monter `sooperset/mcp-atlassian` avec des identifiants Confluence enregistre **35 outils `confluence_*`** qui consomment **13 784 tokens/tour** au Tour 1 — et si vous activez Jira aux côtés de Confluence sur le même serveur, l'empreinte combinée bondit à **98 outils (36 274 tokens/tour)**. L'analyse de la sortie `tools/list` en direct révèle un coupable FastMCP frappant : près de **20 % (`2 737` tokens)** de toute la charge utile Confluence sont de pures métadonnées d'enveloppe et de protocole (`outputSchema`, `_meta`, `annotations`, `title`) avant même le début des paramètres.

---

## Source des données et métriques de référence

| Indicateur | Valeur mesurée | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | `mcp_probe.probe_server` : `CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **Outils exposés** | **35** | Mode identifiants Confluence uniquement (`confluence_*`) ; Jira + Confluence combinés atteignent 98 outils (`36 274` tok) |
| **Empreinte brute du schéma (Couche 1)** | **13 784 tokens / tour** | Moyenne de **394 tokens / outil** |
| **Schéma minifié (`minify_tool_schema()`)** | **6 345 tokens / tour** | Réduction de **-54,0 %** en supprimant le bruit de métadonnées et la prose verbeuse |
| **Empreinte repliée (`mcp-diet`)** | **387 tokens / tour** | **Réduction de 97,2 %** en couche 1 (économise `13 397` tokens/tour) |
| **Étiquettes principales de gonflement** | `Verbose prose`, `Tool sprawl` | Plus `2 737` tokens (**19,9 %**) dans `outputSchema`/`_meta`/`annotations`/`title` FastMCP |

---

## Diagnostic de schéma couche 1 : 19,9 % de surcharge de métadonnées FastMCP + dispersion sur 35 outils

À la différence de [Notion MCP](../tools/notion.md) lié à OpenAPI (`93,8 %` dans `inputSchema`), le serveur Confluence `sooperset/mcp-atlassian` perd **54,0 % de son volume (`13 784 → 6 345` tokens)** dès la seule minification de schéma (`minify_tool_schema()`), parce que près de la moitié de son poids au Tour 1 provient de métadonnées non structurelles et de docstrings de plusieurs paragraphes :

1. **`2 737` tokens (19,9 %) de bruit d'enveloppe FastMCP :** Sur l'ensemble des 35 outils, FastMCP injecte quatre champs hors entrées dans chaque définition :
   - `outputSchema` (`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`) : **`1 152` tokens** simplement pour indiquer que chaque outil renvoie une chaîne enveloppée !
   - `_meta.fastmcp.tags` : **`855` tokens** de tableaux d'étiquettes internes.
   - `annotations` : **`556` tokens** de booléens d'indication.
   - `title` : **`174` tokens** de titres d'affichage dupliqués.
2. **`2 109` tokens de prose + dispersion sur 35 outils :** Les descriptions de premier niveau consomment `2 109` tokens tandis qu'`inputSchema` occupe `7 679` tokens (profondeur max 4, 1 énumération / 5 valeurs). Les outils de pièces jointes, restrictions de page, commentaires, commentaires en ligne, modèles, historique et libellés chargent tous d'emblée même si vous voulez seulement lire un unique document de conception.
3. **Le multiplicateur Jira + Confluence :** Exécuter `mcp-atlassian` avec Jira et Confluence activés monte `63 + 35 = 98` outils (`36 274` tokens/tour) — dépassant de près de 2,5× le plafond de 40 outils de Cursor.

### Top 5 des outils les plus lourds dans `sooperset/mcp-atlassian` (mode Confluence)

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | Consignes de format de contenu, règles parent/espace + enveloppe FastMCP `outputSchema`/`_meta` |
| `confluence_update_page` | **818** | 474 | Avertissements d'incrément de version, options d'édition mineure et notes de format de stockage |
| `confluence_upload_attachment` | **785** | 277 | Consignes multipart/chemin de fichier et surcharge de métadonnées (`-64,7 %` à la minification) |
| `confluence_get_attachments` | **699** | 244 | Descriptions pagination/filtrage + gonflement `outputSchema` et `_meta` |
| `confluence_search` | **644** | 165 | Exemples de syntaxe CQL en prose (`-74,4 %` sans docstrings ni métadonnées) |

---

## Risques de gonflement des réponses en couche 2 (`tools/call`)

Les wikis d'entreprise Confluence présentent de sérieux risques de couche 2 une fois les outils invoqués :

1. **Format de stockage XHTML et inflation des macros (`confluence_get_page`) :** Les pages Confluence stockent des mises en page riches, des macros de listes de tickets Jira, des pastilles de statut, de larges tableaux HTML et des marqueurs de commentaires en ligne dans un format de stockage XHTML verbeux. Une seule page RFC d'architecture dépasse couramment `25KB–60KB`.
2. **Extractions récursives d'arborescences et de diffs (`confluence_get_space_page_tree`, `confluence_get_page_history`, `confluence_get_page_diff`) :** Récupérer tout l'arbre de pages d'un espace ou un diff multi-révisions inonde l'historique avec des centaines d'identifiants de pages, de chaînes d'ancêtres et de blocs bruts de diff HTML.

**Mesures pratiques d'atténuation en couche 2 :**
- Passez `include_content=false` lors des appels d'arborescence ou de recherche pendant l'identification des identifiants de pages cibles.
- Paginez strictement `confluence_get_attachments` et `confluence_get_comments`, et inspectez `confluence_get_page_children` de façon incrémentale plutôt que de déverser des arborescences d'espace entières.
- Imposez le garde-fou de troncature `>16KB` de `mcp-diet` (ou `--shrinkfit` d'Atlassian `mcp-compressor` à >20k chars) afin que les pages XHTML chargées de macros ne fassent pas exploser silencieusement l'historique de contexte.

---

## Comparatif de 6 solutions de réduction de tokens MCP

Sur une pile de station de travail complète (où 5 serveurs totalisant **193 outils = 99 331 tok/tour** se replient à **387 tok/tour**, soit **-99,6 %**), six outils réels répondent à des usages distincts :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local ; préserve le cache de prompt Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70–97 % de réduction initiale des schémas | Cœur Rust ; paquets Python / TS / Rust + CLI | Support natif Streamable HTTP/OAuth + `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon proxy Go local compilé + Web UI | Quarantaine TPA & analyse SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace de travail | Passerelle Docker / Node.js + BDD + Web GUI | Isole les serveurs wiki Atlassian des espaces de travail de code |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40–80 %+ sur sorties JSON verbeuses | Proxy `stdio` transparent Python `terse-mcp` | Compression structurelle sans perte sur listes JSON de recherche/pièces jointes |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **97,2 %** sur Confluence (`13 784 → 387` tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms` sans dép. + plafond `16KB` + `token-autopsy` |

### `mcp-compressor` vs `hardfence mcp-diet` pour Confluence

Atlassian Labs a précisément conçu `mcp-compressor` pour des catalogues d'entreprise étendus comme Confluence et Jira — ce qui rend la comparaison particulièrement nette :

- **Choisissez Atlassian `mcp-compressor`** si vous vous connectez à **Atlassian Cloud / Rovo via Streamable HTTP, SSE ou OAuth distants**, ou si vous souhaitez une compression de descriptions multi-niveaux en Rust accompagnée de la troncature récupérable `--shrinkfit` (>20 000 chars) sur endpoints locaux et distants.
- **Choisissez `hardfence` (`mcp-diet` + `token-autopsy`)** si vous exécutez `sooperset/mcp-atlassian` localement via `stdio`, souhaitez zéro binaire/dépendance externe (Python 3.11+ stdlib pur), avez besoin d'un repliement à **97,2 %** (`13 784 → 387` tok/tour) aux côtés de vos autres MCP locaux et voulez une autopsie hors ligne `token-autopsy` pour repérer les effondrements de cache de prompt. **Compromis honnêtes :** `mcp-diet` fonctionne uniquement en `stdio` aujourd'hui (pas de Web UI, ni de proxy Streamable HTTP ou OAuth distant), requiert **Python 3.11+**, et impose une troncature stricte `>16KB` plutôt qu'un encodage sans perte à la Terse.
- **Les 4 autres options :** **Anthropic Tool Search (`defer_loading`)** convient aux utilisateurs exclusifs de Claude ; **`mcpproxy-go`** ajoute une quarantaine TPA pour les catalogues tiers mixtes ; **MetaMCP** tient Confluence hors des profils de code purs via des espaces de travail Web GUI ; **Terse** s'associe en aval si vous interrogez de grands tableaux structurés de résultats CQL (notez qu'il réduit plus efficacement les structures JSON que les blocs bruts de corps XHTML, et laisse intacts les `13 784` tokens de couche 1 par lui-même).

---

## Auto-audit CLI en 60 secondes et plan d'action

Mesurez hors ligne le poids local du schéma `mcp-atlassian` (Confluence seul ou Jira + Confluence combinés) :

```bash
uvx hardfence mcp-audit
```

Vérifiez dans vos transcriptions passées la part du gonflement de schéma au Tour 1 par rapport aux pics de relecture XHTML de `confluence_get_page` :

```bash
uvx hardfence autopsy --days 7
```

1. **Action couche 1 :** Repliez `mcp-atlassian` via `mcp-diet` (`387` tok/tour), `mcp-compressor` (pour Streamable HTTP/OAuth) ou `defer_loading` de Claude.
2. **Action couche 2 :** Utilisez `include_content=false` sur les recherches/arborescences et maintenez actifs les plafonds de réponse (`16KB` ou `--shrinkfit`) lors de l'ouverture de pages riches en macros.

---

## Foire aux questions (FAQ)

### 1. Pourquoi la minification de Confluence MCP réduit-elle déjà de 54,0 % (`13 784 → 6 345`) avant même le repliement ?
`sooperset/mcp-atlassian` repose sur FastMCP, qui attache `outputSchema` (`1 152` tokens), `_meta.fastmcp.tags` (`855` tokens), `annotations` (`556` tokens) et `title` (`174` tokens) à chacun des 35 outils — soit **2 737 tokens (19,9 %)** de pur bruit d'enveloppe — plus `2 109` tokens de prose d'instruction. Le repliement via `mcp-diet` pousse encore plus loin, réduisant de **97,2 %** jusqu'à **387 tokens/tour**.

### 2. Que se passe-t-il si j'active à la fois Confluence et Jira dans `mcp-atlassian` ?
Le nombre d'outils passe de 35 (`13 784` tokens) à **98 outils (`36 274` tokens/tour)**, franchissant le plafond de 40 outils de Cursor à moins d'être routé via un proxy de repliement BM25 comme `mcp-diet`, `mcp-compressor` ou `mcpproxy-go`.

### 3. Dois-je choisir Atlassian `mcp-compressor` ou `hardfence mcp-diet` pour Confluence ?
Utilisez **`mcp-compressor`** si vous vous connectez à des serveurs distants Atlassian Streamable HTTP/OAuth ou avez besoin de `--shrinkfit` récupérable (>20k chars). Utilisez **`hardfence mcp-diet`** si vous exécutez `uvx mcp-atlassian` localement en `stdio`, préférez zéro dépendance externe sur Python 3.11+ et voulez les diagnostics de session unifiés de `token-autopsy`.

### 4. Pourquoi des appels uniques à `confluence_get_page` consomment-ils autant de tokens même après repliement des schémas ?
Confluence renvoie un format de stockage XHTML brut contenant des balises de mise en page, des macros Jira/statut intégrées et de vastes tableaux HTML. Affinez toujours d'abord les recherches CQL (`include_content=false`) et gardez la troncature `16KB` activée pour bloquer les extractions géantes de macros.

---

## Benchmarks associés et navigation

- **Tableau maître phare :** [Benchmark réel de 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark Token MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pairs Connaissances et Espace de travail :** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **Répertoire :** [Index des benchmarks](../index.md)
