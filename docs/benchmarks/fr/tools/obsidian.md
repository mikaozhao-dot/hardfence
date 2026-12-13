# Benchmark Token d'Obsidian MCP : 2 714 tokens bruts, gonflement en prose JsonLogic et garde-fous de coffre

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [简体中文](../../zh-CN/tools/obsidian.md) | [Index des benchmarks](../index.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

`mcp-obsidian` est le serveur de base de connaissances dédié le plus sobre de ce benchmark : **15 outils** totalisant **2 714 tokens/tour**, soit en moyenne seulement **181 tokens par outil**. Pourtant, son analyse interne révèle un anti-modèle MCP classique : près d'**un tiers (30,7 %)** de son schéma consiste en prose d'instruction, dont un unique tutoriel JsonLogic + `glob` dans la docstring qui propulse `obsidian_complex_search` à **575 tokens** avant que la minification ne le fasse tomber à **73**. Parallèlement, les extractions complètes de coffre font courir un risque de couche 2 bien supérieur au schéma du Tour 1 lui-même.

---

## Source des données et métriques de référence

| Indicateur | Valeur mesurée | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | `mcp_probe.probe_server` : `OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **Outils exposés** | **15** | Jeu complet `obsidian_*` de l'API REST locale |
| **Empreinte brute du schéma (Couche 1)** | **2 714 tokens / tour** | Moyenne de **181 tokens / outil** (serveur KB le plus léger testé) |
| **Schéma minifié (`minify_tool_schema()`)** | **1 789 tokens / tour** | Baisse de **-34,1 %** due principalement à la suppression des docstrings verbeuses |
| **Empreinte repliée (`mcp-diet`)** | **387 tokens / tour** | **Réduction de 85,7 %** en couche 1 (économise `2 327` tokens/tour) |
| **Étiquette principale de gonflement** | `Verbose prose` | `832` des `2 714` tokens (`30,7 %`) résident dans le texte `description` |

---

## Diagnostic de schéma couche 1 : pourquoi `obsidian_complex_search` chute de 87,3 % à la minification

Comparer `mcp-obsidian` à des adaptateurs OpenAPI lourds comme [Notion MCP](../tools/notion.md) (`23 921` tokens, 93,8 % dans `inputSchema`) montre pourquoi le gonflement de schéma varie radicalement d'un serveur de connaissances à l'autre :

- **La prose domine les outils les plus lourds :** Sur les 15 outils, `inputSchema` consomme `1 552` tokens (profondeur max 4, seulement 5 blocs d'énumération / 18 valeurs) sans aucun bruit d'enveloppe `outputSchema` ni `_meta`. En revanche, `832` tokens (**30,7 %**) vivent dans les chaînes `description`.
- **Le cas atypique `obsidian_complex_search` :** `obsidian_complex_search` représente **575 tokens bruts** (21,2 % de tout le serveur) uniquement parce que sa description intègre un manuel d'environ ~301 tokens expliquant les opérateurs JsonLogic `var`/`glob` avec exemples. Lorsque le minificateur de schéma de `hardfence` (`minify_tool_schema()`) supprime la prose non essentielle, `obsidian_complex_search` plonge de **575 → 73 tokens (-87,3 %)**.

### Top 5 des outils les plus lourds dans `mcp-obsidian`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | Longues instructions de syntaxe JsonLogic + `glob` dans `description` |
| `obsidian_patch_content` | **352** | 228 | Énumérations de ciblage titre/bloc/frontmatter et indicateurs d'opération |
| `obsidian_search_by_tag` | **215** | 111 | Explication de syntaxe de requête par tag + options de limite/format |
| `obsidian_put_content` | **200** | 118 | Sémantique d'écrasement de fichier et règles de normalisation de chemin en docstring |
| `obsidian_get_periodic_note` | **184** | 147 | Énumération de période (`daily`, `weekly`, `monthly`, `quarterly`, `yearly`) et métadonnées |

*(Les outils de lecture compacts comme `obsidian_list_files_in_vault` à `59` tokens et `obsidian_get_file_contents` à `89` tokens restent propres et légers.)*

---

## Risques de gonflement des réponses en couche 2 (`tools/call`)

Pour les utilisateurs d'Obsidian, **les réponses d'exécution en couche 2 sont le véritable tueur de contexte** — souvent de plusieurs ordres de grandeur supérieures aux `2 714` tokens du schéma au Tour 1 :

1. **Listes complètes de coffre sans borne (`obsidian_list_files_in_vault`) :** Les coffres personnels ou d'équipe contiennent couramment **2 000 à 10 000+ notes Markdown**, canevas Excalidraw et pièces jointes. Appeler `obsidian_list_files_in_vault` déverse tout le tableau des chemins de fichiers dans l'historique au Tour 2 et le rejoue à chaque tour suivant.
2. **Concaténation multi-notes (`obsidian_batch_get_file_contents`) :** Récupérer un lot de 10 à 20 notes concatène les corps Markdown complets avec le frontmatter YAML, les blocs base64/wikilink intégrés et les tableaux Dataview dans une seule charge utile de `30KB–100KB+`.

**Mesures pratiques d'atténuation en couche 2 :**
- Utilisez `obsidian_list_files_in_dir` ciblé sur un dossier spécifique (`dirpath`) au lieu de `obsidian_list_files_in_vault`.
- Vérifiez `obsidian_get_frontmatter` ou les extraits de `obsidian_simple_search` *avant* d'appeler `obsidian_batch_get_file_contents`.
- Appuyez-vous sur le garde-fou déterministe **`>16KB` de troncature** de `mcp-diet` afin qu'un listage complet accidentel du coffre ne fasse jamais planter votre fenêtre de contexte.

---

## Comparatif de 6 solutions de réduction de tokens MCP

Sur une pile de station de travail complète (où 5 serveurs totalisant **193 outils = 99 331 tok/tour** se replient à **387 tok/tour**, soit **-99,6 %**), six solutions réelles répondent à différents besoins :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local dans l'écosystème Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70–97 % de réduction initiale des schémas | Cœur Rust ; paquets Python / TS / Rust + CLI | Compression multi-niveaux + `--shrinkfit` (>20k chars) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon proxy Go local compilé + Web UI | Quarantaine TPA & contrôles SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace de travail | Passerelle Docker / Node.js + BDD + Web GUI | Sépare visuellement les serveurs PKM/écriture des piles de code |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40–80 %+ sur sorties JSON verbeuses | Proxy `stdio` transparent Python `terse-mcp` | Sérialisation structurelle sans perte sur tableaux JSON/recherche |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **85,7 %** sur Obsidian (`2 714 → 387` tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms` sans dép. + garde-fou `16KB` + `token-autopsy` |

### Compromis de déploiement avec `mcp-obsidian`

- **Anthropic Tool Search (`defer_loading`) :** Fonctionne sans couture si vous n'utilisez que Claude Code sur votre coffre, mais vous perdez la portabilité multi-clients vers Cursor ou Codex CLI et ne disposez d'aucun plafond `16KB` sur les listages géants de coffres.
- **Atlassian `mcp-compressor` :** Excellent choix multi-clients, et son indicateur `--shrinkfit` complète bien `mcp-obsidian` en interceptant les extractions de notes >20k chars (surtout si vous reliez aussi des serveurs HTTP distants).
- **`mcpproxy-go` :** Utile si `mcp-obsidian` côtoie un vaste catalogue `.mcp.json` non fiable nécessitant une quarantaine TPA, bien qu'un démon Go puisse sembler lourd pour un flux local léger sur coffre.
- **MetaMCP :** Moyen propre de désactiver un espace `"Obsidian Writing"` pendant le développement — mais à l'intérieur de cet espace, les `2 714` tokens restent chargés sans découverte paresseuse.
- **Terse :** Aide modérée sur le texte Markdown brut des notes (`obsidian_get_file_contents`), plus efficace sur les tableaux JSON structurés de `obsidian_simple_search` / `obsidian_list_files_in_vault` ; laisse intacts les `2 714` tokens de schéma en couche 1 s'il n'est pas empilé sous un outil de repliement.
- **`hardfence` (`mcp-diet` + `token-autopsy`) :** Replie `mcp-obsidian` (`2 714 → 387`, **85,7 %**) dans le micro-noyau partagé aux côtés de serveurs plus lourds et protège contre les listages incontrôlés de coffres via son garde-fou de troncature `>16KB`. **Compromis honnêtes :** `stdio` uniquement aujourd'hui (pas de Web UI ni de proxy HTTP/OAuth), requiert **Python 3.11+**, et tronque les réponses `>16KB` avec indications de pagination au lieu d'un encodage sans perte à la Terse.

---

## Auto-audit CLI en 60 secondes et plan d'action

Mesurez hors ligne le poids réel d'Obsidian + multi-serveurs au Tour 1 :

```bash
uvx hardfence mcp-audit
```

Vérifiez si vos sessions passées ont consommé davantage sur les schémas initiaux ou sur les relectures complètes de notes `obsidian_batch_get_file_contents` :

```bash
uvx hardfence autopsy --days 7
```

- **Vous exécutez `mcp-obsidian` seul ?** `2 714` tokens restent relativement légers ; privilégiez la discipline de couche 2 (ciblage `dirpath`, aperçus `obsidian_get_frontmatter` et plafonds `>16KB`).
- **Vous l'exécutez aux côtés de serveurs de code, navigateur ou montage vidéo ?** Repliez toute la pile `.mcp.json` avec `mcp-diet` (`387` tok/tour) ou `defer_loading` afin que les outils Obsidian inactifs coûtent zéro token marginal au Tour 1.

---

## Foire aux questions (FAQ)

### 1. À seulement 2 714 tokens, faut-il replier `mcp-obsidian` ?
Isolément, 2 714 tokens sont gérables comparés à [Notion MCP](../tools/notion.md) (`23 921` tokens) ou [Google Drive MCP](../tools/google-drive.md) (`42 764` tokens). Toutefois, la plupart des utilisateurs PKM gardent Obsidian monté avec des serveurs de code, de navigateur et de mémoire — le replier dans un proxy `mcp-diet` partagé à **387 tokens** supprime 100 % de son coût marginal au Tour 1 et ajoute un garde-fou vital à `16KB` contre les extractions géantes de coffre.

### 2. Pourquoi `obsidian_complex_search` passe-t-il de 575 à 73 tokens une fois minifié ?
La quasi-totalité de son empreinte provient d'une explication en prose d'environ ~301 tokens sur les opérateurs JsonLogic et `glob` dans `description`. Dès que `hardfence` (`minify_tool_schema()`) retire les exemples verbeux et raccourcit `description`, il ne reste que la signature structurelle compacte de 73 tokens.

### 3. Quel outil d'Obsidian MCP cause les pires pics de contexte en milieu de session ?
`obsidian_list_files_in_vault` sur les grands coffres (des milliers de chemins) et `obsidian_batch_get_file_contents` lors de l'extraction simultanée de dizaines de notes Markdown complètes. Cibler des sous-répertoires (`obsidian_list_files_in_dir`) et inspecter d'abord le frontmatter permet d'éviter ce piège.

### 4. Comment `mcp-obsidian` se compare-t-il à `gbrain` en efficacité de tokens ?
`mcp-obsidian` utilise moins de tokens au Tour 1 (`2 714` sur 15 outils contre `3 471` sur 9 outils pour [GBrain MCP](../tools/gbrain.md)), principalement parce qu'Obsidian transmet de simples chemins et du texte Markdown plutôt que des arborescences `parameters` d'entités et d'assertions profondément imbriquées (`85,4 %` de l'empreinte de GBrain).

---

## Benchmarks associés et navigation

- **Tableau maître phare :** [Benchmark réel de 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- **Synthèse de catégorie :** [Benchmark Token MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks pairs Connaissances :** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **Répertoire :** [Index des benchmarks](../index.md)
