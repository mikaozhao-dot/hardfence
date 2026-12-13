# Benchmark Token de Slack MCP (`korotovsky/slack-mcp-server`) : Audit de schéma à 5 744 tokens/tour et comparatif de 6 outils d'optimisation

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [简体中文](../../zh-CN/tools/slack.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Connecter directement un agent de développement ou d'exploitation à Slack via `korotovsky/slack-mcp-server` transforme l'historique des discussions en contexte technique interrogeable : trier les fils d'incidents, vérifier les mentions non lues sur les canaux, résoudre les identifiants d'utilisateurs et publier des mises à jour de statut sans quitter Claude Code, Cursor, Codex CLI ou Antigravity.

Avec **5 744 tokens bruts par tour** répartis sur **22 outils**, Slack MCP paraît modeste face à des serveurs IDE ou domotiques dépassant 40 000 tokens. Pourtant, lorsqu'il est associé à Jira, GitHub, Chrome DevTools ou à des connecteurs CRM, ces 5 744 tokens de schéma initiaux s'accumulent à chaque démarrage à froid et à chaque expiration du cache de prompt — et ses charges utiles de **couche 2 (`tools/call`)** issues de la recherche de messages ou des pièces jointes peuvent saturer une fenêtre de contexte en trois appels.

---

## Source des données et métriques clés

| Indicateur | Valeur | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait des définitions sources sans jetons d'espace de travail Slack actifs |
| **Cible en amont** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524` (`pkg/server/server.go`) |
| **Outils exposés** | **22** | Canaux, conversations, réactions, groupes d'utilisateurs, éléments enregistrés, pièces jointes |
| **Coût brut du schéma (Tour 1)** | **5 744 tok/tour** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Moyenne par outil** | **261 tok/outil** | Tirée par la prose au niveau des paramètres plutôt que par une imbrication JSON profonde |
| **Schéma minifié (`minify_tool_schema()`)** | **3 693 tok/tour** | `-35,7 %` grâce à la réduction hiérarchique des descriptions |
| **Coût replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 93,3 %** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose` | `inputSchema` consomme `4 224` tokens (`73,5 %` du total) |

---

## Anatomie couche 1 : pourquoi `korotovsky/slack-mcp-server` coûte 5 744 tokens

Contrairement aux serveurs MCP générés depuis OpenAPI qui explosent via une imbrication JSON à 15 niveaux ou des dizaines de listes d'énumérations, `korotovsky/slack-mcp-server` ne comporte **aucune énumération (`enum`)**, **aucune union `anyOf`**, **aucune annotation MCP (`annotations`)**, et une profondeur maximale d'`inputSchema` de seulement **3** sur **78 propriétés au total** (avec 24 valeurs `default`).

Le coût de couche 1 de Slack MCP provient presque exclusivement d'une **prose d'instruction intégrée aux paramètres dans `inputSchema`** :

- Les champs `description` de premier niveau totalisent **1 110 tokens** (~50 tokens par outil), ce qui reste raisonnablement concis.
- Les descriptions de paramètres dans `inputSchema` font grimper le bloc de schéma à **4 224 tokens (73,5 % de l'ensemble du serveur)**.
- À lui seul, l'outil `conversations_search_messages` embarque **1 920 chars de texte descriptif de schéma** répartis sur 12 paramètres de filtrage (`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor` et `limit`), expliquant au modèle les préfixes de canaux (`#general`), la résolution des messages privés et la syntaxe de date `YYYY-MM-DD` directement dans le schéma.

### Top 5 des outils les plus lourds dans `korotovsky/slack-mcp-server`

| Rang | Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 propriétés de recherche/filtrage avec 1 920 chars d'exemples de syntaxe |
| 2 | `conversations_unreads` | **414** | 257 | Filtres d'agrégation multicanal (`include_messages`, `max_channels`, `max_messages_per_channel`) |
| 3 | `conversations_add_message` | **402** | 234 | Ciblage de canal/fil, `payload` et règles Markdown/texte de `content_type` |
| 4 | `conversations_replies` | **390** | 246 | Horodatage de fil `thread_ts`, `cursor` et sémantique de pagination par plage |
| 5 | `channels_list` | **371** | 198 | Format de chaîne séparée par virgules `channel_types` et règles de tri/curseur |

On observe que la minification seule (`minify_tool_schema()`) réduit l'empreinte de `5 744 → 3 693` tokens (`-35,7 %`) en compactant les descriptions de paramètres, tandis que le repliement paresseux derrière `hardfence mcp-diet` abaisse l'empreinte persistante au Tour 1 à **387 tokens/tour (`-93,3 %`)**.

---

## Risques de couche 2 : où Slack consomme réellement le contexte en cours de session

Même si 5 744 tokens restent gérables isolément, les conversations Slack génèrent un fort **gonflement des réponses de couche 2 (`tools/call`)**, car les journaux de discussion sont verbeux, répétitifs et souvent non bornés :

1. **Balayages des non-lus multicanaux (`conversations_unreads`) :** Lorsque `include_messages` est activé avec des valeurs généreuses de `max_channels` et `max_messages_per_channel` sur un espace de travail actif, un seul appel renvoie des tableaux imbriqués d'objets de messages répétant `user_id`, `username`, `channel`, `ts`, `thread_ts` et les métadonnées Block Kit.
2. **Extractions massives de fils et d'historiques (`conversations_search_messages`, `conversations_history`, `conversations_replies`) :** Les canaux d'incidents et les robots d'alerte CI émettent de longues pièces jointes JSON, des traces d'appels et des réponses de plusieurs paragraphes. Chaque sortie `tools/call` reste dans la transcription et est rejouée à chaque tour suivant jusqu'à la compaction.
3. **Récupérations de pièces jointes sans limite (`attachment_get_data`) :** L'inspection du schéma extrait montre que `attachment_get_data` n'expose **aucun paramètre de pagination ou de limite d'octets/taille** dans son `inputSchema` — ce qui signifie qu'un gros fichier journal téléversé ou un extrait CSV récupéré par identifiant de pièce jointe peut déverser des dizaines de kilo-octets directement dans le contexte du modèle.

### Règles pratiques d'hygiène pour Slack

- **Cibler étroitement les recherches :** Combinez toujours `filter_in_channel`, `filter_date_after` et un petit `limit` (par exemple `10` à `20`) sur `conversations_search_messages` et `conversations_history`, en paginant via `cursor` uniquement lorsque nécessaire.
- **Borner `conversations_unreads` :** Conservez `include_messages=false` pour le triage initial, ou passez des bornes strictes pour `max_channels` et `max_messages_per_channel`.
- **Protéger la lecture des pièces jointes :** Évitez les appels aveugles à `attachment_get_data` sans connaître la taille du fichier, et imposez un plafond de réponse à `16KB` via un garde-fou proxy ou un sérialiseur de couche 2.

---

## Comparatif de 6 solutions de réduction de tokens MCP

Que Slack MCP soit monté aux côtés de serveurs d'ingénierie lourds (sur une base de station de travail à 5 serveurs totalisant **193 outils = 99 331 tok/tour**, le repliement réduit les schémas initiaux à **387 tok/tour**, soit une baisse de **99,6 %**) ou associé à des ponts CRM et bureautiques, six outils réels résolvent différentes couches du problème :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré côté serveur (`defer_loading: true`), 0 proxy | Zéro processus local supplémentaire et stabilité native du préfixe de cache |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + plafond optionnel | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % de réduction initiale des schémas | Cœur Rust + CLI Python / TS / Rust | Prend en charge `stdio`, Streamable HTTP, SSE, OAuth et `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon local Go compilé + Web UI | Quarantaine contre les attaques par empoisonnement d'outils (TPA) et analyse SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage en espaces de travail | Node.js + Docker + BDD + Web GUI | Séparation visuelle des espaces de travail (ex. Comms vs BDD de production) |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ (59,1 % sur JSON API GitHub) | Proxy transparent Python `terse-mcp` | Compression sans perte `__terse_dict__`/`__terse_table__` pour les tableaux de messages |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Couche 1 + Plafond `16KB` + Audit | Tout client MCP `stdio` | **93,3 %** sur Slack (5 744 → **387** tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms`, plafond de réponse `16KB` et autopsie de session hors ligne |

### Analyse détaillée et compromis honnêtes

1. **Anthropic Tool Search (`defer_loading`) :** Marque les outils MCP non essentiels avec `defer_loading: true` afin que Claude charge les schémas de recherche Slack ou de groupes d'utilisateurs à la demande. *Compromis :* Verrouillé sur l'API Anthropic et Claude Code ; ne fonctionne ni dans Cursor, ni dans Codex CLI, ni dans Antigravity, et ne compresse pas les tableaux de messages Slack en couche 2.
2. **Atlassian Labs `mcp-compressor` :** Enveloppe `korotovsky/slack-mcp-server` derrière `get_tool_schema` + `invoke_tool` avec compression réglable et récupération `--shrinkfit` optionnelle lorsque `conversations_search_messages` dépasse 20 000 chars. *Compromis :* Dépendances natives compilées Rust/PyO3/napi-rs et absence d'autopsie hors ligne de la facturation des sessions.
3. **`mcpproxy-go` :** Exécute un démon Go avec découverte BM25 et **quarantaine TPA** — utile si vous associez Slack à des serveurs MCP communautaires non fiables où l'injection de messages ou de docstrings est un risque. *Compromis :* Cycle de vie d'un démon plus lourd pour les développeurs solos et pas de compaction JSON sans perte en couche 2.
4. **MetaMCP :** Permet aux équipes d'isoler `"Comms & Support"` (Slack, Gmail, HubSpot) de `"Code & Infra"` via des espaces de noms Web GUI. *Compromis :* Exige Docker/Node.js + conteneurs de base de données et n'effectue **aucun** repliement BM25 automatique par tour à l'intérieur d'un espace de travail actif.
5. **Terse :** Cible directement la douleur de **couche 2** de Slack — en dédupliquant sans perte les clés répétées `channel`, `user`, `ts` et `text` dans les charges utiles JSON de `conversations_search_messages` et `conversations_replies` via `__terse_table__`. *Compromis :* Laisse intacts les 5 744 tokens de schéma de couche 1 s'il n'est pas empilé derrière un outil de repliement de couche 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`) :** Compresse les 22 outils de Slack de **5 744 → 387 tokens/tour (-93,3 %)** via BM25 en bibliothèque standard Python pure (`<0.2ms`), plafonne les extractions incontrôlées `attachment_get_data` ou de messages non lus à `16KB` (`16 384` octets) avec des indications de pagination, et diagnostique les effondrements de cache historiques via `token-autopsy`. *Compromis honnêtes :* `stdio` uniquement aujourd'hui (pas de Web UI ni de proxy Streamable HTTP ou OAuth distant), nécessite **Python 3.11+**, et applique un plafond strict de troncature `>16KB` plutôt qu'une sérialisation structurelle sans perte à la manière de Terse.

---

## Auto-audit en 60 secondes et plan d'atténuation Slack

Mesurez votre empreinte MCP réelle avant d'ajouter un intergiciel :

```bash
# 1. Inspecter le poids initial des schémas tools/list sur tous les serveurs stdio locaux (hors ligne)
uvx hardfence mcp-audit

# 2. Analyser les 7 derniers jours de transcriptions d'agents (effondrements de cache vs réponses géantes)
uvx hardfence autopsy --days 7
```

- **Si Slack est votre unique serveur MCP** (`5 744` tok/tour) et que votre consommation provient surtout des extractions répétées de fils multicanaux, commencez avec **Terse** associé à des paramètres stricts `limit` et `filter_date_after`.
- **Si Slack cohabite avec Notion, HubSpot, Salesforce ou Chrome DevTools**, repliez l'ensemble de la pile derrière **`hardfence mcp-diet`** (ou **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**), et maintenez la troncature `16KB` active afin qu'un seul appel `attachment_get_data` ne fasse jamais exploser votre session.

---

## Foire aux questions (FAQ)

### 1. Vaut-il la peine de replier 5 744 tokens pour Slack MCP seul ?
Si Slack est le seul serveur monté dans une courte discussion de 5 tours, 5 744 tokens restent modestes. Dans des piles multi-serveurs — par exemple aux côtés de [Feishu / Lark MCP](./feishu-lark.md) (`14 153` tok), [Gmail MCP](./gmail.md) (`14 167` tok) ou [HubSpot MCP](./hubspot.md) (`11 753` tok) — le repliement de Slack dans le micro-noyau partagé `mcp-diet` à `387` tokens supprime 5 357 tokens de surcharge de préfixe permanente par tour avec une latence de recherche BM25 `<0.2ms`.

### 2. Pourquoi `conversations_search_messages` atteint-il 821 tokens sans aucune énumération ?
Parce que `korotovsky/slack-mcp-server` intègre 1 920 chars d'exemples de syntaxe en ligne dans ses 12 propriétés de filtrage (`filter_in_channel`, `filter_date_during`, `filter_users_with`, etc.). La minification hiérarchique le ramène de `821` à `464` tokens, tandis que le repliement paresseux le masque jusqu'à ce que l'agent interroge réellement Slack.

### 3. Pourquoi `attachment_get_data` présente-t-il un risque d'explosion du contexte ?
Le schéma extrait pour `attachment_get_data` ne contient aucun paramètre `limit`, `offset` ou `max_bytes`. L'appeler sur un gros journal de débogage ou un export téléversé injecte la charge utile brute directement dans l'historique des messages, où elle est rejouée à chaque tour suivant.

### 4. Peut-on combiner `hardfence mcp-diet` avec `Terse` pour Slack ?
Oui. Envelopper `korotovsky/slack-mcp-server` avec `Terse` sous `mcp-diet` (ou `mcp-compressor`) réduit les schémas de couche 1 à `387` tokens/tour tout en compressant sans perte les tableaux JSON répétitifs de `conversations_history` et `conversations_replies` sous la barre des `16KB`.

---

## Benchmarks associés

- [Accueil des benchmarks](../index.md)
- [Tableau comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pairs Communication et CRM : [Feishu / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
