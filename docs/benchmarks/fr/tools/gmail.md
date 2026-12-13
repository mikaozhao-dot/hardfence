# Benchmark Token de Gmail MCP (`taylorwilsdon/google_workspace_mcp`) : Audit à 14 167 tokens/tour et analyse Pydantic `anyOf`

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [简体中文](../../zh-CN/tools/gmail.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens GitHub ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Intégrer Gmail dans un flux de travail d'IA via `taylorwilsdon/google_workspace_mcp` (`gmail/*.py`) offre à Claude Code, Cursor, Codex CLI ou Antigravity un accès direct à la recherche dans la boîte de réception, à la récupération de messages et de fils, à l'inspection par lots, à la création de brouillons, à l'envoi d'e-mails, aux pièces jointes, aux libellés et aux filtres.

Même isolé à ses seuls **14 outils Gmail** (sans monter Calendar, Docs ou Drive de la même suite), le module Gmail brûle **14 167 tokens par tour** — soit une moyenne de **1 012 tokens par outil**. Fait marquant, **52,9 % de ce budget total** provient de deux outils de rédaction seulement, chargés de manuels docstring de plusieurs pages et de code redondant Pydantic nullable `anyOf`.

---

## Source des données et métriques clés

| Indicateur | Valeur | Notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** | Extrait directement des définitions Python FastMCP du dépôt |
| **Cible en amont** | `taylorwilsdon/google_workspace_mcp` | Commit `519111dd6ab9e25c210827065185b0485f84ca4d` (`gmail/*.py`) |
| **Outils exposés** | **14** | Sous-ensemble Gmail de `google_workspace_mcp` (recherche, lecture, lots, rédaction, libellés, filtres) |
| **Coût brut du schéma (Tour 1)** | **14 167 tok/tour** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Moyenne par outil** | **1 012 tok/outil** | Moyenne par outil la plus élevée parmi les 5 outils Comms & CRM audités ici |
| **Schéma minifié (`minify_tool_schema()`)** | **3 890 tok/tour** | `-72,5 %` immédiatement en supprimant les docstrings massives et le bruit `anyOf` |
| **Coût replié (`hardfence mcp-diet`)** | **387 tok/tour** | **Réduction de 97,3 %** (micro-noyau `mcp_discover` + `mcp_invoke`) |
| **Classification du gonflement** | `Verbose prose`, `Deep schemas` | Descriptions supérieures = `8 401` tok (`59,3 %`) ; `50` blocs `anyOf` (`44` nullables `T \| None`) |

---

## Anatomie couche 1 : docstrings de rédaction à 7 500 tokens et 44 unions nullables `anyOf`

L'inspection des schémas JSON extraits de `gmail/*.py` met en évidence deux mécanismes cumulatifs en couche 1 qui propulsent un serveur de 14 outils au-delà de 14k tokens :

1. **Concentration des docstrings sur deux outils (`59,3 %` de part de `description` de premier niveau) :** Les chaînes `description` de premier niveau consomment **8 401 tokens sur 14 167 (59,3 %)**, tandis qu'`inputSchema` occupe **5 247 tokens** sur 112 propriétés et 13 énumérations (37 valeurs). À eux seuls, deux outils — `draft_gmail_message` (**3 899 tokens bruts**, description de **7 667 chars**) et `send_gmail_message` (**3 601 tokens bruts**, description de **7 442 chars**) — représentent **7 500 tokens (52,9 % de tout le serveur)** en intégrant directement dans leurs docstrings des règles complètes de formatage HTML, de gestion de signature, d'en-têtes de réponse et d'exemples d'utilisation.
2. **Inflation de schéma Pydantic `T | None` `anyOf` :** Sur les 14 outils, FastMCP/Pydantic émet **50 blocs d'union `anyOf`**, dont **44 sont de simples enveloppes nullables `Optional[T]` (`T | None`)** (`anyOf: [..., {"type": "null"}]`). `draft_gmail_message` contient à lui seul **17 blocs `anyOf`** et `send_gmail_message` en contient **13**, portant l'imbrication du schéma à une **profondeur de 5 à 7**.

### Top 5 des outils les plus lourds dans `taylorwilsdon/google_workspace_mcp` (`gmail/`)

| Rang | Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal du schéma |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3 899** | 1 004 | Manuel docstring de 7 667 chars + 17 blocs nullables Pydantic `anyOf` |
| 2 | `send_gmail_message` | **3 601** | 796 | Manuel docstring de 7 442 chars + 13 blocs nullables Pydantic `anyOf` |
| 3 | `get_gmail_message_content` | **1 395** | 347 | Guide verbeux d'extraction corps HTML vs texte brut & paramètres de format |
| 4 | `get_gmail_thread_content` | **721** | 211 | Options de mise en forme de fil et docstrings des paramètres |
| 5 | `manage_gmail_label` | **668** | 259 | Énumérations d'actions de libellé (`create`/`update`/`delete`), visibilité et docs |

Comme la prose domine `gmail/`, la minification seule (`minify_tool_schema()`) fait chuter le serveur de **14 167 → 3 890 tokens (`-72,5 %`)**, et le repliement paresseux derrière `hardfence mcp-diet` le compresse jusqu'à **387 tokens/tour (`-97,3 %`)**.

---

## Risques de couche 2 : cascades de réponses HTML et points de terminaison par lots non bornés

Une fois que l'agent commence à lire votre boîte de réception, la **couche 2 (`tools/call`)** éclipse rapidement le coût de 14k tokens du schéma en couche 1 :

1. **Cascades HTML par lots et par fils (`get_gmail_messages_content_batch`, `get_gmail_threads_content_batch`, `get_gmail_thread_content`) :** Récupérer des fils ou des lots de messages avec `body_format="html"` ou `"raw"` renvoie les en-têtes MIME complets, les blocs `<style>` en ligne des newsletters, le balisage de suivi marketing et les chaînes de réponses citées imbriquées répétées à travers chaque message du fil.
2. **Absence de bornes sur les pièces jointes et listes de métadonnées (`get_gmail_attachment_content`, `list_gmail_labels`, `list_gmail_filters`) :** Aucun de ces trois outils ne définit de limites `page_size` ou `format` dans son `inputSchema`, et `get_gmail_attachment_content` peut injecter d'énormes pièces jointes décodées ou en base64 directement dans l'historique de session.

### Règles pratiques d'hygiène pour Gmail

- **Privilégier d'abord le texte et les métadonnées :** Appelez `get_gmail_message_content` avec `format="metadata"` ou `body_format="text"` avant de demander du HTML ou du MIME brut.
- **Éviter les balayages aveugles `*_batch` :** Paginez `search_gmail_messages` avec de petites valeurs `page_size` et inspectez des messages individuels de façon sélective au lieu de déverser des fils de 20 messages en un seul appel par lot.
- **Encadrer la lecture des pièces jointes :** Ne récupérez jamais de grosses pièces jointes sans condition ; maintenez actif un plafond de troncature des réponses à `16KB`.

---

## Comparatif de 6 solutions de réduction de tokens MCP

Sur une pile complète de station de travail (où 5 serveurs résidents totalisant **193 outils = 99 331 tok/tour** se replient à **387 tok/tour**, soit **-99,6 %**) ou dans une configuration e-mail + CRM automatisée, six solutions réelles traitent différemment la surcharge de schéma et de charge utile de Gmail :

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Anthropic API & Claude Code uniquement | ~85 % de réduction initiale des schémas | Intégré (`defer_loading: true`), 0 proxy supplémentaire | Zéro processus proxy local dans Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + plafond optionnel | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % de réduction initiale des schémas | Cœur Rust + CLI Python / TS / Rust | Supporte `stdio`, Streamable HTTP, OAuth et `--shrinkfit` (>20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon Go compilé + Web UI | Découverte paresseuse BM25 + quarantaine TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace de travail | Node.js + Docker + BDD + Web GUI | Isolation visuelle des espaces (ex. Email Ops vs Dev) |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ (59,1 % sur JSON API GitHub) | Proxy transparent Python `terse-mcp` | Sérialisation sans perte `__terse_dict__`/`__terse_table__` pour listes de messages |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Couche 1 + Plafond `16KB` + Audit | Tout client MCP `stdio` | **97,3 %** sur Gmail (14 167 → **387** tok/tour) | Python 3.11+ stdlib pur, 0 dépendance externe | Repliement BM25 `<0.2ms`, plafond `16KB` pièces jointes/fils et autopsie hors ligne |

### Analyse détaillée et compromis honnêtes

1. **Anthropic Tool Search (`defer_loading`) :** Diffère `draft_gmail_message` et `send_gmail_message` dans Claude Code (~85 % d'économie initiale). *Compromis :* Verrouillé sur l'API Anthropic / Claude Code ; ne protège ni Cursor ni Codex CLI et ne plafonne pas les extractions de fils HTML.
2. **Atlassian Labs `mcp-compressor` :** Supprime proprement les docstrings verbeuses selon le niveau de compression et propose `--shrinkfit` (>20 000 chars) pour récupérer les réponses `get_gmail_thread_content` trop volumineuses. *Compromis :* Exige des paquets natifs compilés Rust/PyO3/napi-rs et ne fournit aucune autopsie historique de facturation.
3. **`mcpproxy-go` :** Pertinent lorsque Gmail cohabite avec des serveurs tiers non fiables grâce à sa **quarantaine TPA** qui signale les descriptions modifiées et impose une validation. *Compromis :* Gestion plus lourde d'un démon Go et absence de compression JSON sans perte en couche 2.
4. **MetaMCP :** Permet d'isoler `"Inbox & CRM"` de `"Code"` via des espaces de noms Web GUI. *Compromis :* Nécessite Docker/Node.js + base de données et charge toujours les 14 167 tokens Gmail au départ dès que l'espace `"Inbox & CRM"` est actif.
5. **Terse :** Compresse sans perte les champs structurés répétitifs dans les réponses Gmail par lots et les listes de libellés. *Compromis :* Laisse les 7 500 tokens de docstrings de rédaction chargés au Tour 1 sauf s'il est associé à un repliement de couche 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`) :** Replie les 14 outils Gmail de **14 167 → 387 tokens/tour (-97,3 %)**, bloque les fils HTML incontrôlés ou les charges `get_gmail_attachment_content` à `16KB` (`16 384` octets) et permet d'inspecter hors ligne les pics historiques de défauts de cache via `token-autopsy`. *Compromis honnêtes :* `stdio` uniquement aujourd'hui (pas de Web UI ni de proxy Streamable HTTP ou OAuth distant), nécessite **Python 3.11+**, et applique une troncature stricte `>16KB` plutôt qu'un encodage sans perte à la Terse.

---

## Auto-audit en 60 secondes et plan d'atténuation Gmail

```bash
# 1. Mesurer hors ligne le coût des schémas Gmail + MCP co-montés
uvx hardfence mcp-audit

# 2. Vérifier si les fils HTML ou les défauts de cache dominent vos 7 derniers jours
uvx hardfence autopsy --days 7
```

- **Retirer la taxe de rédaction du Tour 1 :** Repliez `taylorwilsdon/google_workspace_mcp` derrière **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`defer_loading`**) afin que `draft_gmail_message` (`3 899` tok) et `send_gmail_message` (`3 601` tok) ne soient récupérés que lors d'une rédaction ou d'un envoi réel.
- **Stopper le gonflement des fils en couche 2 :** Imposez `body_format="text"`, évitez les appels `*_batch` sur de longs fils de newsletters et activez le garde-fou de réponse `16KB`.

---

## Foire aux questions (FAQ)

### 1. Pourquoi deux outils Gmail consomment-ils à eux seuls 52,9 % des tokens du serveur ?
`draft_gmail_message` (`3 899` tok) et `send_gmail_message` (`3 601` tok) embarquent des manuels d'instructions de plus de 7 400–7 600 chars dans leurs docstrings ainsi que 30 enveloppes nullables Pydantic `anyOf: [..., {"type": "null"}]` cumulées. Ensemble, ils représentent `7 500` des `14 167` tokens bruts du serveur.

### 2. Pourquoi la minification réduit-elle Gmail de 72,5 % alors qu'elle entame à peine certains serveurs OpenAPI ?
Parce que `59,3 %` (`8 401` tok) de Gmail MCP sont constitués de prose de premier niveau et que `44` de ses `50` unions `anyOf` sont des enveloppes nullables redondantes `T | None` — deux éléments que la minification de schéma `hardfence` élimine proprement (`14 167 → 3 890` tok). Le repliement paresseux (`mcp-diet`) complète la baisse jusqu'à `387` tokens/tour (`-97,3 %`).

### 3. Ce chiffre de 14 167 tokens inclut-il Google Drive, Docs et Calendar de `google_workspace_mcp` ?
Non — `14 167` tokens couvre uniquement les **14 outils Gmail** (`gmail/*.py`) dans `taylorwilsdon/google_workspace_mcp`. Activer la suite multi-services complète de Google Workspace multiplie encore davantage le coût initial des schémas, rendant le repliement paresseux encore plus critique.

### 4. Comment empêcher `get_gmail_thread_content` de saturer ma fenêtre de contexte ?
Passez `body_format="text"` au lieu de `"html"` ou `"raw"`, inspectez d'abord des messages individuels via `get_gmail_message_content(format="metadata")`, et exécutez le serveur derrière la troncature `16KB` de `mcp-diet` (ou `--shrinkfit` d'Atlassian).

---

## Benchmarks associés

- [Accueil des benchmarks](../index.md)
- [Tableau comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks pairs Communication et Espace de travail : [Slack MCP](./slack.md) | [Feishu / Lark MCP](./feishu-lark.md) | [Google Drive MCP](./google-drive.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md)
