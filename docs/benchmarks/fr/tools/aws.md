[English](../../en/tools/aws.md) | [简体中文](../../zh-CN/tools/aws.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark du coût en tokens d'AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) : inflation de manuels dans les prompts, étalement du monorepo et charges CLI par lots

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation** : Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licence open-source MIT ; PyPI `hardfence v1.1.3` ; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub. `hardfence` est strictement `stdio` uniquement aujourd'hui (pas de Web GUI, ni de Streamable HTTP distant ni de proxy OAuth), requiert Python `>=3.11` et applique un plafond strict de troncature des réponses à `16KB` (`16 384 B`) plutôt qu'une sérialisation JSON sans perte. Tous les comptages de schémas peuvent être audités hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Extraction de schéma de dépôt public (`public_repo_extracted`)** : Contrairement aux sondes locales nécessitant des identifiants cloud actifs, tous les comptages de tokens AWS MCP de ce benchmark ont été extraits directement du dépôt public amont [`awslabs/mcp`](https://github.com/awslabs/mcp) au commit `6c9aade7988bd352dd7a77427e60efbc087e078a` (`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`) et calculés avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Synthèse exécutive et aperçu du benchmark

À première vue, `aws-api-mcp-server` paraît trompeusement léger face aux serveurs MCP cloud tentaculaires. Au lieu d'enregistrer un outil MCP par service ou action API AWS, AWS Labs a condensé toute la surface de la CLI AWS derrière **3 méta-outils** (`suggest_aws_commands`, `call_aws` et `get_execution_plan`).

Pourtant, ces **3 outils consomment toujours `2 266` tokens bruts par tour** — soit une moyenne de **`755` tokens par outil**, plus du double de la densité par outil d'[Azure MCP](../tools/azure.md) (`368` tok/outil) et de [Cloudflare MCP](../tools/cloudflare.md) (`320` tok/outil). Plus révélateur encore : l'exécution de la minification déterministe (`minify_tool_schema()`) supprime **85,4 %** de ce poids (`2 266 → 331` tokens), démontrant que la quasi-totalité de la taxe initiale d'`aws-api-mcp-server` provient de **prose d'ingénierie de prompt**, et non de la complexité des paramètres.

| Indicateur | Valeur | Notes |
|---|---:|---|
| **Niveau de mesure** | `Extraction de schéma de dépôt public` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **Outils exposés (`tools/list`)** | `3` | `suggest_aws_commands`, `call_aws`, `get_execution_plan` |
| **Taxe brute de schéma initiale** | `2 266` tok/tour | Réinjectée à chaque tour 1 et chaque défaut de cache |
| **Moyenne de tokens / outil** | `755` tok | Densité de prose par outil la plus élevée parmi les MCP cloud |
| **Tokens de schéma minifié** | `331` tok | **`-85,4 %`** uniquement en retirant la prose et les docstrings |
| **Tokens repliés (`hardfence mcp-diet`)** | `387` tok/tour | Micronoyau fixe `mcp_discover` + `mcp_invoke` (`-82,9 %`) |
| **Étiquettes de gonflement détectées** | `Verbose prose`, `Deep schemas` | Bannières de dépréciation répétées + manuels CLI intégrés |

Soyons francs sur le calcul en serveur isolé : si `aws-api-mcp-server` est le **seul** serveur MCP de votre `.mcp.json`, le replier derrière `hardfence mcp-diet` fait passer l'empreinte de `2 266 → 387` tokens/tour (`-82,9 %`, économisant `1 879` tokens/tour), ce qui est en réalité `56` tokens plus lourd que la simple minification de schéma (`331` tokens) et ajoute un aller-retour de découverte. Replier `aws` seul n'est donc pas une transformation radicale — la rentabilité explose lorsque `aws-api-mcp-server` cohabite dans une pile DevOps réelle avec `aws-iac-mcp-server` (`8` outils, `4 770` tokens bruts), [Kubernetes MCP](../tools/kubernetes.md) (`23` outils par défaut, `7 094` tokens bruts), [Azure MCP](../tools/azure.md) (`133` outils, `48 933` tokens bruts) et [Cloudflare MCP](../tools/cloudflare.md) (`172` outils, `55 112` tokens bruts). Sur notre référence à 5 serveurs (`193` outils = `99 331` tok/tour entre `davinci-resolve` `37`/`39 780`, `libtv` `70`/`38 413`, `chrome-devtools` `33`/`9 165`, `editroom` `44`/`8 502` et `gbrain` `9`/`3 471`), `mcp-diet` maintient l'empreinte initiale totale à **`387` tokens/tour (`-99,6 %`)**.

---

## Architecture, avis de dépréciation et détail `top_heavy_tools`

Le coût exact en tokens de chacun des 3 outils exposés par `aws-api-mcp-server` est détaillé ci-dessous :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Écart de minification | Mécanisme principal de gonflement |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89,9 %` | Manuel de prompt de `3 000` chars + 9 exemples de requêtes en langage naturel |
| `call_aws` | `907` | `152` | `-83,2 %` | Guide de syntaxe de `2 791` chars, restrictions shell et types union `anyOf` |
| `get_execution_plan` | `424` | `85` | `-80,0 %` | Consignes de flux de travail de `1 305` chars + en-tête de dépréciation |
| **Total (`3` outils)** | **`2 266`** | **`331`** | **`-85,4 %`** | **La prose de prompt représente plus de 85 % du poids du schéma** |

Trois constats structurels ressortent de l'inspection directe du schéma `server.py` extrait :

1. **Avis `DEPRECATION NOTICE` identique copié `3/3` fois** : Chaque outil (`suggest_aws_commands`, `call_aws` et `get_execution_plan`) s'ouvre sur exactement les mêmes 3 lignes `DEPRECATION NOTICE` avertissant qu'`aws-api-mcp-server` entre en fin de développement et demandant au LLM d'en informer l'utilisateur en fin de conversation avec un lien vers `src/aws-api-mcp-server/MIGRATION.md` (recommandant la migration vers le nouveau serveur AWS MCP unifié). Répéter ce texte standard sur les trois outils gaspille des tokens à chaque tour.
2. **Manuels de prompt déguisés en descriptions** : `suggest_aws_commands` intègre `IMPORTANT`, `DO NOT use`, `Best practices for query formulation`, `CRITICAL: Query Granularity`, une décomposition EC2/EBS en 4 étapes et **9 requêtes d'exemple complètes** (`3 000` chars au total), alors que son `inputSchema` n'est qu'une simple chaîne `query` (`maxLength: 2000`). De même, `call_aws` consacre `2 791` chars à expliquer au modèle l'appel simple vs par lots, `--region *` et les opérateurs shell interdits (`|`, `grep`, `awk`, `>`, `$()`), tout en encapsulant `cli_command` dans `anyOf[string, array<string>]` et `max_results` dans `anyOf[integer, null]`.
3. **Étalement du monorepo `awslabs/mcp`** : Les équipes s'arrêtent rarement à `aws-api-mcp-server`. Dans le même monorepo `awslabs/mcp` se trouvent `aws-iac-mcp-server` (`8` outils, **`4 770` tokens bruts**), `ccapi-mcp-server` (`14` outils) et des dizaines de serveurs dédiés couvrant IAM, EKS, S3, Lambda, CloudWatch et CDK. Monter simplement `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` empile discrètement 25 outils et >10 000 tokens avant même d'ajouter Kubernetes ou Git.

---

## Mécanique des coûts en deux couches : pourquoi `aws-api-mcp-server` consomme quand même le contexte

### Couche 1 : effondrement du cache de prompt et empilement dans le monorepo
Comme `2 266` tokens paraissent modestes face à des catalogues de `55 112` tokens, les ingénieurs négligent souvent AWS dans `.mcp.json`. Pourtant, le gaspillage en Couche 1 s'amplifie à deux endroits :
- **Sensibilité du préfixe multi-serveurs** : Ajouter ou basculer n'importe quel serveur de service `awslabs/mcp` réordonne ou modifie le préfixe combiné de la liste d'outils, invalidant les caches de prompt Anthropic ou OpenAI sur toute la conversation.
- **Expiration TTL de 5 minutes lors des déploiements Terraform/CloudFormation** : Les flux d'infrastructure marquent souvent des pauses pendant la convergence des piles ou l'attente des contrôles CI. Tout délai supérieur à 5 minutes expire le préfixe en cache, transformant le contrôle d'état suivant en une réécriture complète du cache sur tous les schémas DevOps montés.

### Couche 2 : effet boule de neige des charges `tools/call` (`--region *` et fan-out par lots)
Le danger bien plus grand dans `aws-api-mcp-server` réside dans la **Couche 2 (`tools/call`)**. Dans `call_aws`, la description demande explicitement au modèle :
- D'utiliser `--region *` pour exécuter une commande sur **toutes les régions AWS activées** plutôt que de boucler région par région.
- De passer des **tableaux de commandes indépendantes** à `cli_command` en mode batch dès que possible.

Cette conception économise des allers-retours, mais crée d'énormes bombes de réponse. Un seul `call_aws(cli_command="aws ec2 describe-instances --region *")` non filtré, un vidage d'arborescence de politiques IAM ou une lecture de journaux CloudWatch produit facilement **20KB–100KB+ de JSON AWS imbriqué** en une seule réponse d'outil. Une fois écrite dans l'historique des messages, cette charge utile est rejouée à chaque tour suivant jusqu'au déclenchement de la compaction du contexte.

---

## Matrice comparative des 6 solutions pour les piles MCP Cloud et DevOps

Les six solutions de réduction des tokens MCP activement maintenues traitent différemment les flux AWS :

| Solution | Cible principale | Licence / Runtime | Protocoles | Mécanisme et interface | Économies vérifiées | Compromis honnêtes pour les équipes AWS |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Propriétaire ; API Anthropic / Claude Code (`0` processus proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à l'API Claude / Claude Code ; inutilisable dans Cursor, Codex CLI ou Antigravity ; aucune compression JSON Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; niveaux `low/medium/high/max` ; option `--shrinkfit` (>20k chars) | **70 %–97 %** de réduction initiale | Exige des binaires natifs compilés ; pas d'autopsie hors ligne de facturation de session ni de diagnostic d'effondrement du cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | MIT ; binaire Go compilé + Web UI intégrée | `stdio`, `streamable-http`, `sse` | BM25 par démon (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Fortes économies BM25 initiales (contourne 40/128) | Le cycle de vie du démon + validations de quarantaine alourdissent la configuration ; pas de compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | MIT ; Node.js + Docker Compose + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés avec bascules par outil et surcharges de métadonnées | Dépend du découpage par espace de travail | Pile Docker/BDD lourde ; pas de repliement BM25 par tour dans un espace actif ; le dépôt amont signale des délais de maintenance |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur API GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de repliement Couche 1 ; surcoût d'amorçage unique ; doit s'empiler sous un réducteur Couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit | MIT ; stdlib Python pur `>=3.11` (`0` dép. externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/tour), BM25 `<0.2ms`, `minify_tool_schema()`, troncature `16KB` + `token-autopsy` | **`99,6 %`** sur la référence 5 serveurs (`99 331 → 387`) ; **`82,9 %`** sur `aws` seul | **`stdio` uniquement** (pas de Web UI, ni Streamable HTTP, ni OAuth) ; requiert Python `>=3.11` ; la troncature stricte `16KB` coupe les lignes excédentaires |

### Où chaque concurrent gagne (et perd) sur AWS
- **Quand `Terse` brille** : Comme le JSON de la CLI AWS (`Reservations`, `Instances`, `SecurityGroups`, `Tags`) répète des clés identiques des centaines de fois, `Terse` compresse les réponses de `call_aws` de **40 %–80 %+** sans perdre un seul ARN ou tag — contrairement à la troncature stricte à `16KB` de `hardfence`, qui coupe les instances suivantes et oblige à utiliser `--query` ou la pagination.
- **Quand `mcp-compressor` ou `mcpproxy-go` l'emporte** : Si votre migration AWS suit `MIGRATION.md` vers des points d'accès distants Streamable HTTP / OAuth ou combine des dizaines de serveurs IaC communautaires aux docstrings non fiables, le support HTTP/OAuth de `mcp-compressor` ou la quarantaine TPA et la classification `call_tool_destructive` de `mcpproxy-go` résolvent des problèmes que `hardfence` (`stdio` uniquement) ne traite pas.
- **Quand `hardfence` l'emporte** : Lorsque vous exécutez des serveurs locaux `stdio` AWS, IaC, Kubernetes et Git entre Cursor, Claude Code et Codex CLI sans aucune dépendance PyPI tierce, que vous voulez que `mcp-diet` aplatisse toute la pile à `387` tokens/tour et que `token-autopsy` vérifie si les sorties CLI ou les expirations de cache ont causé votre pic de facture.

---

## Auto-audit CLI en 60 secondes et guide de décision par scénario

Mesurez votre empreinte réelle AWS + DevOps MCP hors ligne en moins d'une minute (zéro appel réseau) :

```bash
# 1. Inspecter la taxe de schéma au tour 1 de chaque serveur MCP stdio configuré
uvx hardfence mcp-audit

# 2. Attribuer les 7 derniers jours de consommation réelle (schémas vs charges Couche 2 vs défauts de cache)
uvx hardfence autopsy --days 7

# 3. Replier les piles stdio multi-serveurs lourdes derrière le micronoyau à 387 tokens (réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matrice de décision pour les ingénieurs AWS
1. **Utilisation d'`aws-api-mcp-server` (3 outils) uniquement** : Gardez-le en direct, imposez des filtres JMESPath `--query` et `max_results`, et encapsulez-le avec **Terse** si les sorties `call_aws` gonflent l'historique.
2. **Exécution locale d'`aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes/Cloudflare sur `stdio`** : Activez **`hardfence mcp-diet`** (ou **`mcp-compressor`**) pour réduire toute la pile à `387` tokens/tour, et empilez **Terse** en dessous pour des charges JSON AWS sans perte.
3. **Standardisation exclusive sur Claude Code** : Utilisez **Anthropic Tool Search (`defer_loading: true`)** avec zéro processus proxy.
4. **Migration vers des points de terminaison AWS MCP HTTP/OAuth distants ou des serveurs IaC tiers non audités** : Choisissez **`mcp-compressor`** (HTTP/OAuth + `--shrinkfit`) ou **`mcpproxy-go`** (quarantaine TPA + garde-fous destructifs).
5. **Séparation des opérations de production AWS du code frontend dans une interface graphique** : Utilisez les espaces de travail **MetaMCP** afin que les outils AWS ne se chargent jamais lors de tâches sans rapport.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `aws-api-mcp-server` atteint-il 755 tokens par outil en moyenne avec seulement 3 outils ?
Plus de **85 %** de son empreinte de `2 266` tokens provient de prose d'ingénierie de prompt intégrée dans les champs `description` : les 3 outils répètent un `DEPRECATION NOTICE` identique de 3 lignes, `suggest_aws_commands` intègre 9 exemples de requêtes en langage naturel et des règles de granularité (`3 000` chars), et `call_aws` inclut des restrictions de batch/shell (`2 791` chars). L'exécution de `minify_tool_schema()` réduit le serveur de `2 266` à `331` tokens (`-85,4 %`).

### 2. Replier `aws-api-mcp-server` seul justifie-t-il d'ajouter un proxy ?
Seul, `hardfence mcp-diet` réduit `aws-api-mcp-server` de `2 266 → 387` tokens/tour (`-82,9 %`), économisant `1 879` tokens/tour tout en ajoutant un appel de découverte (`387` reste légèrement supérieur aux `331` tokens d'une pure minification). Le repliement devient nettement rentable lorsqu'`aws-api-mcp-server` est empilé avec `aws-iac-mcp-server` (`4 770` tok), `ccapi-mcp-server` (`14` outils), Kubernetes, Azure ou Cloudflare dans un même `.mcp.json`.

### 3. Qu'est-ce qui provoque les explosions de tokens en Couche 2 dans les flux AWS MCP ?
`call_aws` encourage explicitement `--region *` (fan-out multi-régions) et les tableaux de commandes CLI par lots. Lancer des commandes `describe-*` ou de journaux sans filtre sur toutes les régions activées renvoie fréquemment 20KB–100KB+ de JSON AWS par tour, rejoués à chaque tour suivant sauf filtrage par `--query` / `max_results`, compression sans perte avec `Terse` ou plafonnement à `16KB` par `mcp-diet`.

### 4. `aws-api-mcp-server` reçoit-il encore de nouvelles fonctionnalités ?
Non — chaque schéma d'outil dans le commit extrait (`6c9aade7988bd352dd7a77427e60efbc087e078a`) s'ouvre par `DEPRECATION NOTICE: The AWS API MCP server is entering end of development` et oriente les utilisateurs vers `src/aws-api-mcp-server/MIGRATION.md` pour migrer vers le nouveau serveur AWS MCP.

---

## Benchmarks associés
- [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse des MCP Navigateur, Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark des tokens Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Benchmark des tokens Cloudflare MCP (`cloudflare/mcp-server-cloudflare`)](../tools/cloudflare.md)
- [Benchmark des tokens Kubernetes MCP (`containers/kubernetes-mcp-server`)](../tools/kubernetes.md)
