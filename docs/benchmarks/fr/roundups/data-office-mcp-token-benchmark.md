[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [Index des benchmarks](../index.md)

# Benchmark de consommation de jetons MCP Bases de données, connaissances et Bureautique/SaaS (23 serveurs) : 703 outils, 329 366 jetons par tour et comparatif de 6 outils d'optimisation

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Les connecteurs de bases de données et les intégrations bureautiques/SaaS forment l'épine dorsale silencieuse des agents IA d'entreprise — et exposent la plus large **plage de densité en jetons** de tout l'écosystème Model Context Protocol. Sur les **23 serveurs des Catégories 3 et 4** audités dans notre [Benchmark général de 50 serveurs MCP](./50-mcp-token-benchmark.md), l'empreinte totale atteint **703 outils amont** et **329 366 jetons de schéma bruts par tour** (**169 619 jetons** minifiés) :

- **Catégorie 3 — Bases de données et entrepôts de données (7 serveurs) :** **166 outils**, **57 944 jetons bruts par tour** (**28 957 minifiés**), allant d'un wrapper [`mysql`](../tools/mysql.md) à 1 outil pesant `77` jetons jusqu'à [`mongodb`](../tools/mongodb.md) à `34 827` jetons.
- **Catégorie 4 — Bureautique, connaissances, SaaS et automatisation (16 serveurs) :** **537 outils**, **271 422 jetons bruts par tour** (**140 662 minifiés**), allant d'[`obsidian`](../tools/obsidian.md) (`2 714` jetons) et [`gbrain`](../tools/gbrain.md) (`9` outils, `3 471` jetons) jusqu'à [`home-assistant`](../tools/home-assistant.md) (`88 301` jetons) et [`google-drive`](../tools/google-drive.md) (`42 764` jetons).

Cet écart extrême — plus de **1 146×** entre le serveur le plus léger (`77` jetons) et le plus lourd (`88 301` jetons) de cette synthèse — prouve pourquoi l'optimisation empirique à l'aveugle échoue, et pourquoi mesurer le poids exact des schémas avant de déployer un proxy évite un enveloppement à ROI négatif.

> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP et Terse — est évaluée équitablement avec ses atouts vérifiés, ses compromis honnêtes et ses liens vers les dépôts ou documentations d'origine. Les propres limites de `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` plutôt qu'un ré-encodage JSON sans perte — sont documentées avec la même transparence, et toutes les mesures locales peuvent être reproduites hors ligne via `uvx hardfence mcp-audit`.

---

## Méthodologie et provenance des données

Tous les comptages sont calculés de façon déterministe avec `estimate_tokens()` de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Sur ces 23 serveurs :
- **12 serveurs (Mesure locale sur poste / `local_measured`)** ont été mesurés directement sur un poste macOS via des sondes `stdio` en direct (`mcp_probe.probe_server`) ou des caches de schémas MCP sur poste Antigravity (`2` serveurs de bases de données + `10` serveurs bureautique/SaaS ; chemins de répertoires locaux caviardés).
- **11 serveurs (Extraction de schéma de dépôt public / `public_repo_extracted`)** ont été extraits directement depuis des dépôts GitHub figés ou des paquets npm publiés (`5` serveurs de bases de données + `6` serveurs bureautique/SaaS).

Notez que [`gbrain`](../tools/gbrain.md) (`9` outils = `3 471` jetons par tour) fait également partie de la **référence verrouillée à 5 serveurs sur poste** (`davinci-resolve` 37/39 780, `libtv` 70/38 413, `chrome-devtools` 33/9 165, `editroom` 44/8 502, `gbrain` 9/3 471 → **`193` outils = `99 331` jetons par tour → `387` jetons par tour `-99,6 %`** ; plus `comfy-mcp` `39` outils ≈ `19 341` jetons par tour, avec télémétrie v0.10.0 en direct `17 510` jetons, portant la pile à `232` outils / `118 672` jetons par tour).

---

## Catégorie 3 : Benchmark MCP Bases de données et entrepôts de données (7 serveurs)

| Rang | Serveur (`slug`) | Source des données | Outils | Jetons bruts | Moy. par outil | Minifié | Replié | Réduction | Outils les plus lourds (jetons bruts) et notes de mode |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | Extraction de schéma de dépôt public | 49 | 34 827 | 711 | 16 233 | 387 | 98,9 % | `atlas-streams-build` (5 495) ; `export` (3 590) ; `explain` (3 578). *Catalogue complet de 49 outils ; 27 outils de base enregistrés sans identifiants Atlas.* |
| 2 | [`supabase`](../tools/supabase.md) | Mesure locale sur poste | 37 | 10 500 | 284 | 5 215 | 387 | 96,3 % | `create_notebook` (1 414) ; `query_logs` (808) ; `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | Extraction de schéma de dépôt public | 54 | 8 328 | 154 | 4 262 | 387 | 95,4 % | `scan_keys` (530) ; `hybrid_search` (518) ; `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | Extraction de schéma de dépôt public | 9 | 1 964 | 218 | 1 529 | 387 | 80,3 % | `analyze_contribution` (544) ; `search_catalog` (305) ; `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | Extraction de schéma de dépôt public | 8 | 1 286 | 161 | 899 | 387 | 69,9 % | `explain_query` (351) ; `analyze_db_health` (238) ; `get_top_queries` (159). *`crystaldba/postgres-mcp` ; le serveur archivé `@modelcontextprotocol/server-postgres` à 1 outil mesure 42 jetons.* |
| 6 | [`sqlite`](../tools/sqlite.md) | Mesure locale sur poste | 8 | 962 | 120 | 742 | 387 | 59,8 % | `update_records` (179) ; `read_records` (152) ; `delete_records` (135). *`jparkerweb/mcp-sqlite` ; l'officiel Python `mcp-server-sqlite==2025.4.25` échoue sous Python 3.14 / `mcp` 2.x.* |
| 7 | [`mysql`](../tools/mysql.md) | Extraction de schéma de dépôt public | 1 | 77 | 77 | 77 | 387 | **-402,6 %** | `mysql_query` (77). *Voir la mise en garde sur le seuil de rentabilité ci-dessous.* |
| **—** | **Sous-total Cat. 3** | **2 locaux / 5 dépôts** | **166** | **57 944** | **349** | **28 957** | **387 / proxy** | **—** | **`mongodb` représente à lui seul 60,1 % de tous les jetons de schémas base de données** |

### Mise en garde honnête de rentabilité : pourquoi `mysql` affiche `-402,6 %` en repli autonome

Observez attentivement la ligne `#7` ([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`) : il expose un unique outil `mysql_query` ne consommant que **77 jetons bruts**. Tout proxy à découverte paresseuse porte une empreinte micronoyau fixe (`387` jetons pour `mcp_discover` + `mcp_invoke` dans `hardfence mcp-diet`). Envelopper un serveur de 77 jetons derrière un proxy dédié de 387 jetons augmente le surcoût initial de **+310 jetons (`-402,6 %`)**.

Deux règles pratiques découlent de cette mesure :
1. **N'enveloppez jamais un serveur SQL mono-outil de manière autonome.** Laissez `benborla/mcp-server-mysql` (`77` jetons) ou le serveur Postgres archivé à 1 outil d'Anthropic (`42` jetons) sans proxy s'il est votre unique serveur — ou regroupez-le dans une **pile multiplexée multi-serveurs** où le proxy à `387` jetons est déjà amorti sur des serveurs plus lourds.
2. **Attention aux paquets SQL multi-outils :** À l'inverse, `mysql.yaml` de `googleapis/mcp-toolbox` définit **11 outils MySQL typés** (`execute_sql`, `list_tables`, etc.), et des plateformes complètes comme [`mongodb`](../tools/mongodb.md) (`34 827` jetons) ou [`supabase`](../tools/supabase.md) (`10 500` jetons) dépassent le seuil de rentabilité du proxy par un facteur de `27×–90×`.

---

## Catégorie 4 : Benchmark MCP Bureautique, connaissances, SaaS et automatisation (16 serveurs)

| Rang | Serveur (`slug`) | Source des données | Outils | Jetons bruts | Moy. par outil | Minifié | Replié | Réduction | Outils les plus lourds (jetons bruts) et notes de mode |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | Extraction de schéma de dépôt public | 87 | 88 301 | 1 015 | 30 336 | 387 | 99,6 % | `ha_manage_backup` (4 208) ; `ha_manage_app` (3 585) ; `ha_get_logs` (3 146). *Par défaut `ENABLE_TOOL_SEARCH=false` ; passer à `=true` active `/catalog/search` intégré.* |
| 2 | [`google-drive`](../tools/google-drive.md) | Extraction de schéma de dépôt public | 131 | 42 764 | 326 | 29 624 | 387 | 99,1 % | `applyParagraphStyle` (1 863) ; `formatGoogleDocParagraph` (1 793) ; `styleDocTable` (1 433). *Regroupe Drive, Docs, Sheets, Slides, Calendar et outils d'administration.* |
| 3 | [`notion`](../tools/notion.md) | Mesure locale sur poste | 24 | 23 921 | 997 | 22 030 | 387 | 98,4 % | `API-update-page-markdown` (1 794) ; `API-post-search` (1 459) ; `API-patch-page` (1 215) |
| 4 | [`gmail`](../tools/gmail.md) | Extraction de schéma de dépôt public | 14 | 14 167 | 1 012 | 3 890 | 387 | 97,3 % | `draft_gmail_message` (3 899) ; `send_gmail_message` (3 601) ; `get_gmail_message_content` (1 395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | Mesure locale sur poste | 19 | 14 153 | 745 | 6 190 | 387 | 97,3 % | `im_v1_chat_create` (2 299) ; `bitable_v1_appTable_create` (2 142) ; `im_v1_message_create` (1 262). *Préréglage par défaut 19 ; `-t preset.all` expose 100+ outils.* |
| 6 | [`confluence`](../tools/confluence.md) | Mesure locale sur poste | 35 | 13 784 | 394 | 6 345 | 387 | 97,2 % | `confluence_create_page` (844) ; `confluence_update_page` (818) ; `confluence_upload_attachment` (785). *`sooperset/mcp-atlassian` Confluence uniquement.* |
| 7 | [`n8n`](../tools/n8n.md) | Extraction de schéma de dépôt public | 29 | 13 530 | 467 | 8 989 | 387 | 97,1 % | `n8n_test_workflow` (995) ; `n8n_manage_datatable` (987) ; `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | Mesure locale sur poste | 21 | 11 753 | 560 | 5 037 | 387 | 96,7 % | `hubspot-search-objects` (1 252) ; `hubspot-create-property` (1 180) ; `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | Extraction de schéma de dépôt public | 73 | 10 384 | 142 | 8 623 | 387 | 96,3 % | `wp_create_post` (592) ; `wp_update_post` (581) ; `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73) vs l'officiel `WordPress/mcp-adapter` (3 méta-outils).* |
| 10 | [`shopify`](../tools/shopify.md) | Mesure locale sur poste | 5 | 7 459 | 1 492 | 1 764 | 387 | 94,8 % | `learn_shopify_api` (4 209) ; `validate` (1 167) ; `feedback` (1 006). *Moyenne par outil la plus élevée (1 492 jetons) des 50 serveurs.* |
| 11 | [`salesforce`](../tools/salesforce.md) | Mesure locale sur poste | 15 | 7 351 | 490 | 3 685 | 387 | 94,7 % | `salesforce_aggregate_query` (899) ; `salesforce_search_all` (836) ; `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | Mesure locale sur poste | 22 | 6 357 | 289 | 3 031 | 387 | 93,9 % | `create_coupon` (602) ; `update_subscription` (599) ; `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all` ; `0.3.x` a migré vers `mcp.stripe.com` hébergé.* |
| 13 | [`slack`](../tools/slack.md) | Extraction de schéma de dépôt public | 22 | 5 744 | 261 | 3 693 | 387 | 93,3 % | `conversations_search_messages` (821) ; `conversations_unreads` (414) ; `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | Mesure locale sur poste | 16 | 5 569 | 348 | 2 541 | 387 | 93,1 % | `list_records` (528) ; `describe_table` (471) ; `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | Mesure locale sur poste | 9 | 3 471 | 386 | 3 095 | 387 | 88,9 % | `remember` (736) ; `context_pack` (632) ; `recall` (613). *Membre de la référence poste 5 serveurs.* |
| 16 | [`obsidian`](../tools/obsidian.md) | Mesure locale sur poste | 15 | 2 714 | 181 | 1 789 | 387 | 85,7 % | `obsidian_complex_search` (575) ; `obsidian_patch_content` (352) ; `obsidian_search_by_tag` (215) |
| **—** | **Sous-total Cat. 4** | **10 locaux / 6 dépôts** | **537** | **271 422** | **505** | **140 662** | **387 / proxy** | **—** | **Cat. 3+4 cumulées = 23 serveurs, 703 outils, 329 366 jetons bruts (169 619 minifiés)** |

### Schémas clés des MCP Données et Bureautique

1. **Faible nombre d'outils ≠ faible facture de jetons :** [`shopify`](../tools/shopify.md) (`@shopify/dev-mcp`) n'enregistre que **5 outils**, mais brûle **7 459 jetons (`1 492` jetons par outil)** — tiré par `learn_shopify_api` (`4 209` jetons), la moyenne par outil la plus élevée des 50 serveurs. De même, [`gmail`](../tools/gmail.md) (`14` outils, `14 167` jetons) atteint une moyenne de `1 012` jetons par outil parce que `draft_gmail_message` (`3 899`) et `send_gmail_message` (`3 601`) embarquent de vastes blocs d'instructions HTML/MIME.
2. **Empileurs de suites contre serveurs spécialisés :** [`google-drive`](../tools/google-drive.md) (`piotr-agier/google-drive-mcp`) regroupe Drive, Docs, Sheets, Slides, Calendar et la gestion multi-comptes dans **131 outils (`42 764` jetons)** — franchissant les plafonds de 40 outils de Cursor et de 128 fonctions d'OpenAI. À l'opposé, [`wordpress`](../tools/wordpress.md) (`docdyhr/mcp-wordpress`, `73` outils, `10 384` jetons) contraste nettement avec l'officiel `WordPress/mcp-adapter`, qui évite le gonflement initial via 3 méta-outils de découverte.
3. **Le risque Couche 2 (`tools/call`) est extrême en SaaS et bases de données :** Interroger une collection MongoDB non filtrée, extraire une plage de 500 lignes Airtable/Google Sheet ou lire de longs fils Gmail/Slack/Confluence injecte d'immenses charges JSON ou HTML dans l'historique — rejouées à chaque tour suivant.

---

## Comparaison équitable de 6 solutions de réduction des jetons MCP

| Solution | Cible principale | Transports et clients | Économies vérifiées | Exécution / Licence | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | API gérée et Claude Code uniquement | **~85 %** initiaux ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Regex/BM25 côté serveur (`defer_loading: true`) (Propriétaire) | Verrouillé sur l'API Claude et Claude Code ; ne se transfère pas vers Cursor/Codex/Antigravity ; aucune compression des réponses Couche 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth ; tout client MCP | **70 %–97 %** de réduction initiale des schémas | Noyau Rust compilé + bindings Python (`mcp-compressor==0.40.3`) / TS (Apache-2.0) | Dépendances binaires natives compilées ; décisif pour les serveurs SaaS OAuth hébergés (`mcp.stripe.com`, Confluence Cloud), mais dépourvu d'autopsie hors ligne. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | `stdio`, `streamable-http`, `sse` ; tout client MCP | Forte réduction initiale BM25 ; contourne plafonds 40/128 | Démon Go compilé + Web UI + quarantaine TPA (MIT) | Démon + approbation de quarantaine ajoutent du poids pour des bases/notes personnelles simples ; aucune compression JSON sans perte Couche 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation par espace | `stdio`, `streamable-http`, `sse` ; tout client MCP | Dépend du découpage manuel | Docker Compose + Node.js + BDD + Web GUI (MIT) | Les outils d'un espace actif « Data & CRM » chargent toujours en entier ; empreinte Docker/BDD ; le README signale des délais de maintenance. |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Proxy transparent `stdio` | **59,1 %** sur charges GitHub ; **40 %–80 %+** tableaux JSON verbeux ; **22,6 %** coût résultats MCP (0,71 % facture session) | Python `terse-mcp==0.52.2` via `__terse_dict__` + `__terse_table__` sans perte (MIT) | Ne replie pas les schémas `tools/list` initiaux (`home-assistant` `88 301` ou `google-drive` `42 764` restent intacts seuls) ; ajoute un amorçage ; empiler avec Couche 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `16KB` + Forensique | `stdio` uniquement ; Claude Code, Cursor, Codex CLI, Antigravity | **99,6 %** sur pile 5 serveurs (`99 331 → 387`) ; **98,62 %** sur démo 93 outils (`28 050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` jetons par tour) + `token-autopsy` ; Python `>=3.11` stdlib pure, 0 dépendance, 0 réseau AST (MIT ; PyPI `hardfence v1.1.3`) | Uniquement `stdio` aujourd'hui (pas de Web UI, ni proxy HTTP/OAuth distant — ne peut pas relayer directement `mcp.stripe.com` hébergé) ; Python `>=3.11` ; troncature stricte à `16KB` (`16 384 B`). |

Liens documentaires : [Documentation Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Documentation Atlassian `mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) · [Documentation `mcpproxy-go`](https://docs.mcpproxy.app/) · [Documentation MetaMCP](https://docs.metamcp.com) · [Dépôt Terse](https://github.com/inth3shadows/terse) · [Dépôt `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Audit CLI en 60 secondes et matrice de décision

```bash
# 1. Mesurer hors ligne l'empreinte des schémas DB/Bureautique/SaaS actifs
uvx hardfence mcp-audit

# 2. Vérifier si le rejeu des schémas ou les requêtes DB/SaaS géantes dominent la facture sur 7 jours
uvx hardfence autopsy --days 7
```

- **Évitez le repli autonome sur les serveurs mono-outil `<400` jetons** comme [`mysql`](../tools/mysql.md) (`77` jetons) ou Postgres à 1 outil (`42` jetons) ; ne les repliez que s'ils sont multiplexés dans une pile multi-serveurs.
- **Choisissez Atlassian Labs `mcp-compressor`** lorsque votre pile Bureautique/SaaS repose sur des points d'accès **Streamable HTTP / OAuth** distants (comme Stripe `0.3.x` hébergé ou Atlassian Cloud).
- **Choisissez `mcpproxy-go`** pour agréger des bases locales et des serveurs SaaS tiers avec quarantaine TPA et vérifications SARIF.
- **Choisissez MetaMCP** lorsque les équipes ont besoin d'une isolation par espace gouvernée en Web GUI (`Finance & CRM` contre `Analytique lecture seule`) avec bascules par outil.
- **Empilez Terse sous un réducteur Couche 1** lorsque des requêtes SQL/MongoDB/Airtable/Sheets renvoient de grands tableaux répétitifs que vous devez compresser sans perte (`40 %–80 %+`) plutôt que tronquer à `16KB`.
- **Choisissez `hardfence` (`mcp-diet` + `token-autopsy`)** pour les piles `stdio` locales (`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`) nécessitant un repli à `387` jetons sans dépendance, un coupe-circuit de requêtes à `16KB` et une forensique de facturation hors ligne.

---

## Foire aux questions (FAQ)

### 1. À partir de quand un serveur MCP de base de données économise-t-il réellement des jetons derrière un proxy de repli ?
Uniquement lorsque son empreinte de schéma brute dépasse le coût du micronoyau du proxy (`387` jetons dans `hardfence mcp-diet`) ou lorsqu'il partage un même proxy avec d'autres serveurs. [`mongodb`](../tools/mongodb.md) (`34 827` → `387`, `-98,9 %`), [`supabase`](../tools/supabase.md) (`10 500` → `387`, `-96,3 %`) et [`redis`](../tools/redis.md) (`8 328` → `387`, `-95,4 %`) économisent massivement même seuls ; [`mysql`](../tools/mysql.md) (`77` jetons) perd des jetons (`-402,6 %`) s'il est replié isolément.

### 2. Comment réduire `home-assistant` (`88 301` jetons) ou `feishu-lark` (`14 153` → `100+` outils) sans proxy ?
Les deux exposent des options intégrées côté serveur : `ha-mcp` prend en charge `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) pour éviter de charger tous les `87` schémas au départ, tandis que `@larksuiteoapi/lark-mcp` utilise par défaut un préréglage de `19` outils sauf si vous passez `-t preset.all`. Utilisez un proxy de Couche 1 lors du montage simultané de plusieurs serveurs pour partager une surface unique de `387` jetons.

### 3. Pourquoi `notion` conserve-t-il 22 030 jetons même après minification structurelle ?
[`notion`](../tools/notion.md) (`@notionhq/notion-mcp-server`, `24` outils, `23 921` jetons bruts) tire l'essentiel de son poids d'arbres JSON Schema profondément imbriqués pour les blocs, propriétés et texte enrichi (`API-update-page-markdown` `1 794` bruts / `1 330` minifiés), et non d'une prose verbeuse — rendant la découverte paresseuse indispensable pour réaliser de vraies économies.

### 4. Qu'en est-il de la compatibilité de `@stripe/mcp` et `mcp-server-sqlite` ?
`@stripe/mcp@0.2.5 --tools=all` est la dernière version `stdio` locale (`22` outils, `6 357` jetons) ; `@stripe/mcp@0.3.x` a déplacé les définitions vers `https://mcp.stripe.com` hébergé (exigeant le support HTTP/OAuth comme `mcp-compressor` ou `mcpproxy-go`). Sur SQLite, `jparkerweb/mcp-sqlite` (`8` outils, `962` jetons) s'exécute proprement, alors que l'ancien paquet Python officiel `mcp-server-sqlite==2025.4.25` échoue sous Python 3.14 / `mcp` 2.x.

### 5. Où inspecter les benchmarks individuels des 23 outils des Catégories 3 et 4 ?
Cliquez sur n'importe quel slug dans les tableaux Bases de données ou Bureautique/SaaS ci-dessus — comme [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md) ou [`gbrain`](../tools/gbrain.md) — ou revenez au [Benchmark général de 50 serveurs MCP](./50-mcp-token-benchmark.md), au [Benchmark MCP Vidéo et création](./video-mcp-token-benchmark.md), au [Benchmark MCP Navigateur, Dev et Cloud](./dev-cloud-mcp-token-benchmark.md) et à l'[Index des benchmarks](../index.md).
