[English](../../en/tools/filesystem.md) | [简体中文](../../zh-CN/tools/filesystem.md) | [Index des benchmarks](../index.md)

# Benchmark de coût en jetons Filesystem MCP : 5 769 jetons de schéma (et pourquoi le rejeu de fichiers en couche 2 fait encore exploser les sessions)

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses atouts réels, ses compromis et ses liens vers les dépôts, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont exposées avec la même transparence.

À première vue, le serveur de référence officiel [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) ressemble au modèle même de la sobriété MCP. Lors d'une sonde `stdio` en direct, ses **`16` outils consomment `5 769` jetons par tour (`361` jetons par outil)** — bien loin derrière `sentry` (`90 743` jetons) ou `github` (`48 589` jetons).

Pourtant, `@modelcontextprotocol/server-filesystem` met en évidence **deux leçons critiques** qui prennent les équipes d'ingénierie IA au dépourvu. Premièrement, en **couche 1 (`tools/list`)**, plus de la moitié de ces `5 769` jetons ne sont même pas des paramètres d'entrée : les blocs de prose `description` (`1 503` jetons), `outputSchema` (`1 024` jetons), `annotations` (`437` jetons) et `title` (`71` jetons) dépassent `inputSchema` (`2 259` jetons), permettant à la minification déterministe (`minify_tool_schema()`) de trancher **-67,7 %** jusqu'à `1 863` jetons — et à `hardfence mcp-diet` de replier les 16 outils à **`387` jetons par tour (`-93,3 %`)**. Deuxièmement, `filesystem` est l'exemple type du serveur **« couche 1 modérée, couche 2 explosive »** : un seul appel imprudent à `read_text_file`, `read_media_file` ou `directory_tree` non borné peut injecter des dizaines de kilooctets à plusieurs mégaoctets de charge persistante rejouée à chaque tour suivant.

---

## Source des données et synthèse du benchmark

- **Source des données :** **`Mesure locale sur poste`** (`local_measured`)
- **Référence de preuve (`evidence_ref`) :** `Sonde stdio locale (mcp_probe.probe_server) : npx -y @modelcontextprotocol/server-filesystem /tmp`
- **Formule déterministe de jetons :** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sur JSON UTF-8 compact (identique sur les 50 outils de cette matrice)
- **Note sur un artefact du catalogue :** bien que `@modelcontextprotocol/server-filesystem` n'enregistre que `16` outils, il conserve encore un doublon déprécié : `read_file` (`302` bruts / `150` minifiés) porte la description `"Read the complete contents of a file as text. DEPRECATED: Use read_text_file instead."` aux côtés de `read_text_file` (`401` bruts / `157` minifiés).

| Métrique | Valeur | Impact d'ingénierie |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **16** | Tient aisément sous les plafonds de Cursor (`40`) et OpenAI (`128`) seul |
| **Poids brut du schéma (`raw_tokens`)** | **5 769** jetons par tour | `19 634` B de JSON compact envoyés au tour 1 avant l'ouverture de tout fichier |
| **Poids moyen (`avg_tokens_per_tool`)** | **361** jetons par outil | Moyenne par outil supérieure à `github` (`308`) à cause de la prose et d'`outputSchema` |
| **Poids minifié (`minified_tokens`)** | **1 863** jetons par tour | **-67,7 %** via `minify_tool_schema()` — l'une des plus fortes baisses de minification du benchmark |
| **Poids proxy replié (`folded_tokens`)** | **387** jetons par tour | Micro-noyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-93,3 %** | `5 769 → 387` jetons par tour |
| **Étiquettes de surcharge (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | Les métadonnées hors entrée (`3 035` jetons) dépassent `inputSchema` (`2 259` jetons) |

Face à notre base de référence à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 outils, 99 331 jetons par tour → 387 repliés, `-99,6 %`**), `filesystem` ne représente que `5,8 %` de cette empreinte au tour 1 (et moins d'un tiers des `39` outils ≈ `19 341` jetons par tour de `comfy-mcp`). Toutefois, lorsqu'il accompagne de lourds serveurs de code comme `github` ou `sentry`, supprimer les `5 769` jetons de `filesystem` reste utile — et sa protection de couche 2 compte bien davantage.

---

## Pourquoi Filesystem MCP épuise les sessions : poids des métadonnées vs boule de neige couche 2

### Couche 1 : pourquoi la minification de schéma tranche `-67,7 %` (`5 769 → 1 863` jetons)

L'examen de la charge utile brute `tools/list` de `@modelcontextprotocol/server-filesystem` explique pourquoi sa moyenne de `361` jetons par outil est trompeusement élevée :

- **`inputSchema` : `2 259` jetons (`39,2 %`)** sur `16` outils — contrats d'arguments compacts (`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description` : `1 503` jetons (`26,1 %`)** — instructions comportementales multi-phrases et avis de dépréciation (`~94` jetons par outil).
- **`outputSchema` : `1 024` jetons (`17,8 %`)** — contrats de retour structurés qui gonflent des outils comme `read_media_file` sans aider au remplissage des paramètres.
- **`annotations` : `437` jetons (`7,6 %`)** + **`title` : `71` jetons (`1,2 %`)** + **`name` : `68` jetons (`1,2 %`)**.

Ensemble, **`description` + `outputSchema` + `annotations` + `title` totalisent `3 035` jetons (`52,6 %`)** — plus que toute la surface `inputSchema` (`2 259` jetons). C'est pourquoi `minify_tool_schema()` obtient une **réduction de -67,7 %** (`5 769 → 1 863` jetons) avant même le repliement BM25, et `mcp-diet` réduit de `-93,3 %` jusqu'à `387` jetons par tour.

#### Top 5 des outils les plus lourds dans `@modelcontextprotocol/server-filesystem`

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Facteur structurel de surcharge |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | Schéma de profondeur 3 (`path`, tableau `edits` de `{oldText, newText}`, `dryRun`) enveloppé de longues consignes comportementales + `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | Schéma de profondeur 2 (`path`, `excludePatterns`, `depth`) + contrat de sortie JSON verbeux |
| 3 | `search_files` | **499** | **170** | Paramètres glob de profondeur 2 (`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | `outputSchema` consomme à lui seul **`229` jetons (>51 %)** contre seulement `88` jetons d'`inputSchema` ; renvoie des blocs image/audio base64 |
| 5 | `read_text_file` | **401** | **157** | Arguments `path`, `head` et `tail` accompagnés d'`outputSchema` et d'instructions en prose (coexiste avec `read_file` déprécié à `302` / `150`) |

### Couche 2 : la boule de neige de rejeu de contexte (`read_text_file`, `directory_tree`, `read_media_file`)

Sur `@modelcontextprotocol/server-filesystem`, la **couche 2 (réponses `tools/call`) est le tueur principal du budget et de la fenêtre de contexte** :

1. **Lectures de fichiers sans borne (`read_text_file`, `read_file`, `read_multiple_files`) :** appeler `read_text_file` sans `head`/`tail` sur un `package-lock.json`, une sourcemap `.map`, un `.min.js` groupé ou un module généré de 4 000 lignes déverse des dizaines de milliers de jetons dans l'historique.
2. **Blobs média Base64 (`read_media_file`) :** lire une image ou un fichier audio renvoie des blocs binaires encodés en base64 directement dans la sortie MCP.
3. **Arborescences non filtrées (`directory_tree`, `search_files`) :** omettre `excludePatterns` (comme `node_modules`, `.git`, `dist`) ou `depth` sur un monorepo inonde le contexte de milliers de nœuds JSON.

Contrairement à un terminal, chaque sortie `tools/call` reste dans l'historique de session et est **rejouée à chaque tour suivant** — amplifiant la facture totale d'entrée (rejeu en boule de neige) et précipitant la compaction ou l'effondrement du Prompt Cache.

C'est là que **la défense en deux volets de `hardfence` + `Terse`** s'articulent proprement :
- **`mcp-diet` (rail de réponse `16KB`) :** chaque réponse d'outil MCP retournée via `mcp_invoke` est plafonnée à **`16KB` (`16 384 B`)**, émettant automatiquement des métadonnées de troncature et des indices de pagination/découpage (`limit`, `page`, `cursor`, `offset` / `head` & `tail` / `depth`).
- **`token-autopsy` (`autopsy --days 7`, `--fix`, et Read-Guard `32KB`) :** audite les journaux passés de Claude Code / Cursor / Codex pour repérer les fichiers à effet boule de neige (`lockfile`, `sourcemap`, `minified`, `large_file`), corrige `.claudeignore`/`.cursorignore` (`--fix`) et embarque un hook PreToolUse déterministe `read_guard_hook` (seuil `32KB` / `32 768 B` renvoyant des squelettes de symboles AST de `<500` jetons jusqu'à `1 650` chars) pour les outils natifs de lecture du client (`read`, `read_file`, `view_file`, `fileread`, `cat`). Notez la frontière exacte : les lectures natives client et `read_file` passent par le hook AST Read-Guard à `32KB`, tandis que les appels MCP via `mcp__filesystem__read_text_file` ou `mcp_invoke` reposent sur le plafond `16KB` de `mcp-diet` et le découpage explicite `head`/`tail`/`depth`.
- **`Terse` :** compresse sans perte les sorties JSON structurées sous le plafond — telles que les tableaux `directory_tree` ou `list_directory_with_sizes` — de `40 %–80 %+`, bien qu'il ne puisse pas réduire les fichiers texte/code bruts ni les blobs base64.

---

## Comparaison équitable : 6 outils de réduction de jetons MCP sur Filesystem MCP

| Solution | Cible principale | Licence et référence | Moteur et transports | Mécanisme et interface | Gains vérifiés | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Anthropic/Claude Code uniquement ; **n'agit en rien sur les lectures massives de fichiers/arbres en couche 2** |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / Rust CLI ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` ; compression multi-niveaux + `--shrinkfit` (>20 000 chars) | **70 %–97 %** de réduction initiale | Binaires natifs compilés ; n'inclut aucune autopsie hors ligne de rejeu ni correction de `.claudeignore` |
| **`mcpproxy-go`** | Couche 1 : schémas + sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go unique compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine TPA et SARIF | Forte réduction BM25 (contourne les plafonds 40/128) | Le démon persistant est lourd si `filesystem` (`5 769` jetons) est votre serveur principal ; pas de compression JSON couche 2 |
| **MetaMCP** | Couche 1 : isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces avec interrupteurs par outil (ex. désactiver `read_file` déprécié ou `read_media_file`) | Dépend des bascules/découpages manuels | Exige Docker/Node.js + BDD ; pas de repliement BM25 par tour ni de troncature des lectures de couche 2 |
| **Terse** | Couche 2 : réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`, vérifiée aller-retour) + deltas | **59,1 %** sur API GitHub ; **40 %–80 %+** sur JSON verbeux | Aide le JSON structuré (`directory_tree` / `list_directory_with_sizes`), **pas** les fichiers texte bruts, le base64 ni les schémas de couche 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + plafond `16KB` + audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Pur Python `>=3.11` stdlib (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` jetons par tour) + plafond `16KB` + `token-autopsy` + Read-Guard `32KB` et correcteur `.claudeignore` | **93,3 %** sur Filesystem (`5 769 → 387`) ; **99,6 %** sur poste 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (sans Web UI ni HTTP/OAuth) ; exige **Python >=3.11** ; la **troncature dure `16KB` (`16 384 B`)** coupe la queue sans pagination `head`/`tail` |

### Quand replier `filesystem` seul est excessif vs essentiel

Soyons francs : si `@modelcontextprotocol/server-filesystem` (`16` outils, `5 769` jetons) est le **seul** serveur MCP de votre client — et que votre client est Claude Code ou Cursor qui dispose déjà d'outils de fichiers intégrés — replier `5 769` jetons en `387` économise `5 382` jetons par tour (`-93,3 %`) au prix d'un aller-retour `mcp_discover`. Dans ce cas mono-serveur, `token-autopsy` (`autopsy --days 7` + `.claudeignore` + Read-Guard `32KB`) et les plafonds `--shrinkfit` / `16KB` rapportent bien plus que le repliement de couche 1 seul. Dès que `filesystem` cohabite avec des serveurs lourds (`github`, `sentry`, `docker`, `linear`), l'intégrer à `mcp-diet` élimine d'un coup ses `5 769` jetons de schéma et les lectures démesurées de couche 2.

---

## Auto-audit CLI en 60 secondes et matrice de décision

Avant de modifier vos configurations, vérifiez si votre consommation provient des schémas `tools/list` ou du rejeu de fichiers en couche 2 :

```bash
# 1. Mesurer les schémas MCP stdio actifs (0 appel réseau)
uvx hardfence mcp-audit

# 2. Scanner les 7 derniers jours de journaux pour repérer lockfile/sourcemap/gros fichiers
uvx hardfence autopsy --days 7
```

**Guide de décision pratique pour Filesystem :**
1. **Vous utilisez Claude Code ou Cursor avec leurs outils Read/Edit natifs ?** Vérifiez si vous avez réellement besoin de monter `@modelcontextprotocol/server-filesystem` ; le cas échéant, lancez `uvx hardfence autopsy --days 7` pour repérer les lectures de `lockfile`/`sourcemap`/`large_file` et corriger `.claudeignore`/`.cursorignore`.
2. **Vous exécutez `filesystem` dans une pile `stdio` multi-serveurs (`github` + `sentry` + `filesystem`) ?** Repliez tous les serveurs `stdio` sous **`hardfence mcp-diet`** (`387` jetons par tour au total, rail de sécurité `16KB`).
3. **Vous extrayez de grands JSON `directory_tree` ou `list_directory_with_sizes` de monorepo sans troncature ?** Combinez **`Terse`** (compression JSON sans perte) avec `depth` et `excludePatterns` explicites, ou utilisez **`mcp-compressor --shrinkfit`** pour des sorties récupérables >20k chars.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `@modelcontextprotocol/server-filesystem` ne pèse-t-il que 5 769 jetons sur 16 outils (`387` repliés, `-93,3 %`) tout en restant un gros consommateur de jetons ?
Parce que son coût principal réside en **couche 2 (boule de neige des réponses `tools/call`)** plutôt qu'en couche 1 (`tools/list`). Un seul appel non borné `read_text_file` sur un lockfile ou un bundle généré, un `read_media_file` renvoyant des blobs base64 ou un `directory_tree` récursif sans `excludePatterns` injecte des dizaines de Ko à plusieurs Mo dans l'historique, rejoués à chaque tour suivant.

### 2. Pourquoi la minification de schéma réduit-elle `filesystem` à elle seule de `-67,7 %` (`5 769 → 1 863` jetons) ?
Dans `@modelcontextprotocol/server-filesystem`, les blocs `description` (`1 503` jetons), `outputSchema` (`1 024` jetons), `annotations` (`437` jetons) et `title` (`71` jetons) totalisent `3 035` jetons — dépassant `inputSchema` (`2 259` jetons). `minify_tool_schema()` supprime ces métadonnées non liées aux arguments tout en préservant les contrats, retranchant `-67,7 %`, tandis que `mcp-diet` replie les 16 outils (y compris `read_file` déprécié à `302` jetons) à `387` jetons par tour (`-93,3 %`).

### 3. Comment le plafond `16KB` de `mcp-diet`, le Read-Guard `32KB` + correcteur `.claudeignore` de `token-autopsy` et `Terse` fonctionnent-ils ensemble ?
Ils couvrent des frontières complémentaires. **`mcp-diet`** impose une limite dure de `16KB` (`16 384 B`) sur les résultats `mcp_invoke` avec indications de pagination (`head`/`tail`/`depth`). **`token-autopsy`** diagnostique le gaspillage historique de rejeu (`--days 7`), corrige `.claudeignore`/`.cursorignore` et applique un hook Read-Guard à squelette AST de `32KB` sur les outils natifs de lecture de fichiers (`read`, `read_file`, `view_file`, `fileread`, `cat`). **`Terse`** compresse sans perte les charges JSON structurées (`directory_tree` ou `list_directory_with_sizes`) de `40 %–80 %+` sans troncature, sans compresser les fichiers texte bruts ni les blobs base64.

### 4. Quand vaut-il la peine de replier un serveur de `5 769` jetons à `387` jetons (`-93,3 %`) ?
Si `filesystem` est votre **seul** serveur MCP dans une session courte, économiser `5 382` jetons par tour peut être compensé par l'étape supplémentaire `mcp_discover` — privilégiez d'abord `token-autopsy` et l'hygiène `.claudeignore`. Dès que vous combinez `filesystem` avec des serveurs lourds (`github`, `sentry`, `docker`, `linear`) ou lancez souvent des sous-agents, tout replier derrière `mcp-diet` (`387` jetons par tour) ou `defer_loading` devient immédiatement rentable et ajoute le rail `16KB`.

---

## Benchmarks associés
- **Vue d'ensemble :** [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- **Benchmark de catégorie :** [Benchmark MCP Navigateur, Dev et Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks pairs :** [GitHub MCP (`48 589` jetons)](../tools/github.md) · [Docker MCP (`3 232` jetons)](../tools/docker.md) · [Chrome DevTools MCP (`9 165` jetons)](../tools/chrome-devtools.md)
- **Navigation :** [Index des benchmarks en français](../index.md)
