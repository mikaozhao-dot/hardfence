[English](../../en/tools/azure.md) | [简体中文](../../zh-CN/tools/azure.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark du coût en tokens d'Azure MCP (`Azure/azure-mcp`) : 133 outils, 40,1 % de texte standard répété et dépassement des plafonds clients

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation** : Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licence open-source MIT ; PyPI `hardfence v1.1.3` ; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et ses liens GitHub. `hardfence` est strictement `stdio` uniquement aujourd'hui (pas de Web GUI, ni de Streamable HTTP distant ni de proxy OAuth), requiert Python `>=3.11` et applique un plafond strict de troncature des réponses à `16KB` (`16 384 B`) plutôt qu'une sérialisation JSON sans perte. Toutes les empreintes de schémas peuvent être auditées hors ligne via `uvx hardfence mcp-audit`.

> **Source des données — Extraction de schéma de dépôt public (`public_repo_extracted`)** : Comme l'invocation en direct d'Azure MCP exige des abonnements Azure authentifiés, toutes les métriques de ce benchmark ont été extraites directement du dépôt amont [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) au commit `54f04ab1ade20b4adc4955cffea0833788307596` (`areas/*/src/*/Commands/**/*Command.cs` + `*Setup.cs` + `*OptionDefinitions.cs`) et calculées avec l'estimateur déterministe de `hardfence` : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Synthèse exécutive et aperçu du benchmark

Lancer [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) en mode opérationnel complet (`--mode all`, piloté par `CommandFactoryToolLoader`) expose **133 outils individuels répartis sur 32 domaines de services Azure** (`storage`, `keyvault`, `loadtesting`, `monitor`, `mysql`, `postgres`, `appconfig`, `kusto`, `deploy`, `servicebus`, `sql`, `workbooks`, `cosmos`, `foundry`, `redis`, `search`, et plus encore).

Au tour 1, ces **133 outils injectent `48 933` tokens bruts** dans le préfixe système — soit environ **`368` tokens par outil**, ou près d'un quart d'une fenêtre de contexte de 200k tokens avant même qu'un seul prompt ne soit traité. Pire encore, `133` outils **franchit immédiatement la limite de 40 outils de Cursor, la limite de 128 fonctions d'OpenAI et le plafond de 128 outils de VS Code**, ce qui explique précisément pourquoi Microsoft livre un mode `namespace` par défaut (`ServerToolLoader`) qui réduit la surface à ~32 outils routeurs d'espaces de noms.

| Indicateur | Valeur | Notes |
|---|---:|---|
| **Niveau de mesure** | `Extraction de schéma de dépôt public` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **Outils exposés (`--mode all`)** | `133` | `32` domaines de services (le mode `namespace` descend à ~32 routeurs) |
| **Taxe brute de schéma initiale** | `48 933` tok/tour | Dépasse les plafonds de 40 outils (Cursor) et 128 outils (OpenAI / VS Code) |
| **Moyenne de tokens / outil** | `368` tok | Fortement gonflée par les options répétées d'authentification et d'abonnement |
| **Tokens de schéma minifié** | `26 976` tok | `-44,9 %` après suppression de la prose, mais conserve toujours 133 outils |
| **Tokens repliés (`hardfence mcp-diet`)** | `387` tok/tour | Micronoyau fixe `mcp_discover` + `mcp_invoke` (**`-99,2 %`**) |
| **Étiquettes de gonflement détectées** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `40,1 %` (`19 645` tok) consacrés à répéter 3 options partagées |

Pour situer ces `48 933` tokens à l'échelle d'un poste de travail : sur notre banc de référence à 5 serveurs (`davinci-resolve` `37`/`39 780`, `libtv` `70`/`38 413`, `chrome-devtools` `33`/`9 165`, `editroom` `44`/`8 502` et `gbrain` `9`/`3 471`), **193 outils totalisaient `99 331` tokens/tour** avant repliement à **`387` tokens/tour (`-99,6 %`)**. Un seul serveur Azure MCP en `--mode all` consomme déjà près de la moitié de tout ce budget à 5 serveurs — et ne laisse aucune marge s'il est associé à [Cloudflare MCP](../tools/cloudflare.md) (`55 112` tokens bruts), [Kubernetes MCP](../tools/kubernetes.md) (`7 094` tokens bruts) ou [AWS MCP](../tools/aws.md) (`2 266` tokens bruts).

---

## Architecture, limites du mode `namespace` et détail `top_heavy_tools`

Les cinq outils les plus lourds d'`Azure/azure-mcp` (`--mode all`) illustrent deux schémas de gonflement distincts — des spécifications JSON intégrées dans des chaînes et des schémas de requêtes d'observabilité verbeux :

| Nom de l'outil | Tokens bruts | Tokens minifiés | Écart de minification | Mécanisme principal de gonflement |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1 397` | `309` | `-77,9 %` | Intègre une chaîne JSON Schema brute complète dans `state.description` |
| `azmcp_deploy_architecture_diagram_generate` | `1 188` | `582` | `-51,0 %` | Longues instructions de balayage d'espace de travail + riches entrées topologiques |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42,4 %` | Configuration de test multi-paramètres + options partagées auth/abonnement |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53,0 %` | Guide de requête KQL + paramètres ressource/workspace + options partagées |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25,6 %` | Schéma dense de filtres/agrégation de métriques + texte standard d'options répété |

L'inspection des définitions de commandes C# extraites explique pourquoi `azure` atteint `48 933` tokens — et pourquoi **la minification seule ne suffit pas** :

1. **`40,1 %` (`19 645` tokens) consacrés à répéter 3 paramètres identiques** : Comme chaque commande hérite des définitions d'options communes d'Azure CLI, `resource-group` apparaît dans **`132/133` outils**, `auth-method` (`'credential'`, `'key'`, `'connectionString'`) apparaît dans **`128/133` outils** et `subscription` apparaît dans **`115/133` outils**. Ces trois objets de propriétés identiques consomment à eux seuls **`19 645` tokens** dans le catalogue.
2. **Anti-modèle du schéma dans une chaîne** : Dans `azmcp_cloudarchitect_design`, la propriété `state` est typée `"string"`, mais `state.description` embarque une chaîne JSON Schema multi-niveaux complète (`architectureComponents`, `architectureTiers`, `requirements.explicit/implicit/assumed`, `confidenceFactors`). Cela pousse un seul outil à `1 397` tokens bruts (`309` minifiés).
3. **`--mode all` vs mode `namespace` par défaut** : Le `ServerToolLoader` par défaut d'Azure MCP expose ~32 outils routeurs d'espaces de noms spécifiquement pour rester sous le plafond de 128 outils de VS Code. Cela résout l'erreur client bloquante, mais sacrifie la découvrabilité directe : le modèle paie toujours des tokens initiaux pour ~32 routeurs et doit franchir une étape d'indirection supplémentaire avant de découvrir les arguments feuilles. À l'inverse, le repliement paresseux BM25 (`hardfence mcp-diet`) garde les 133 opérations feuilles directement interrogeables tout en fixant le coût initial à **`387` tokens/tour (`-99,2 %`)**.
4. **Pourquoi `minify_tool_schema()` seul reste insuffisant** : La minification réduit `48 933 → 26 976` tokens (`-44,9 %`). Bien qu'utile, `26 976` tokens par tour restent massifs, et **les 133 outils demeurent dans `tools/list`**, ce qui signifie que Cursor (`40`) et OpenAI/VS Code (`128`) continuent de rejeter ou tronquer le serveur.

---

## Mécanique des coûts en deux couches : répétition de schémas vs charges de télémétrie

### Couche 1 : plafonds de démarrage à froid et effondrement du cache
Dans les flux Azure, la Couche 1 échoue à la fois structurellement et financièrement :
- **Rejet dur de capacité** : Les clients imposant des limites de 40 ou 128 outils refusent `--mode all` ou suppriment silencieusement des opérations dans `storage` (15 outils), `keyvault` (10), `monitor` (8), `loadtesting` (8), `mysql` (8) et `postgres` (8).
- **Invalidation TTL du cache de prompt** : Provisionner des comptes Cosmos DB, exécuter des suites Azure Load Testing ou attendre des déploiements `azd` dépasse couramment le TTL de 5 minutes du cache de prompt. À la reprise de la session, tout le catalogue de `48 933` tokens (ou `26 976` minifiés) déclenche une nouvelle écriture en cache.

### Couche 2 : effet boule de neige des charges `tools/call`
Dès que l'agent invoque des outils de diagnostic ou de plan de données, la Couche 2 éclipse rapidement la Couche 1 :
- **`azmcp_deploy_app_logs_get`** : Par défaut **`limit: 200` lignes de journaux**, avertissant explicitement dans la description de son schéma d'utiliser `limit` pour éviter que les journaux récupérés n'atteignent la limite de tokens.
- **`azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query` et `azmcp_kusto_*`** : Les requêtes KQL non bornées et les tableaux de métriques temporelles émettent des dizaines de kilo-octets de JSON tabulaire imbriqué par appel.
- **`azmcp_cosmos_database_container_item_query` et `azmcp_role_assignment_list`** : Lister de vastes attributions RBAC ou des documents JSON Cosmos sans projection injecte des tableaux de métadonnées verbeux qui sont rejoués à chaque tour suivant.

---

## Matrice comparative des 6 solutions pour les déploiements Azure MCP

| Solution | Cible principale | Licence / Runtime | Protocoles | Mécanisme et interface | Économies vérifiées | Compromis honnêtes pour les équipes Azure |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 : Schémas | Propriétaire ; API Anthropic / Claude Code (`0` processus local) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à l'API Claude / Claude Code ; ne corrige pas les plafonds Cursor 40 ou OpenAI 128 ; pas de compression Couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Apache-2.0 ; cœur Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` ; compression réglable + option `--shrinkfit` (>20k chars) | **70 %–97 %** de réduction initiale | Exige des binaires natifs compilés ; pas d'autopsie hors ligne de facturation de session ni de diagnostic d'effondrement du cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | MIT ; binaire Go compilé + Web UI intégrée | `stdio`, `streamable-http`, `sse` | BM25 par démon (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarantaine TPA + SARIF | Fortes économies BM25 (contourne proprement les plafonds 40/128) | Le cycle de vie du démon + validations de quarantaine alourdissent l'exploitation ; pas de compression JSON sans perte Couche 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation de serveurs | MIT ; Node.js + Docker Compose + BDD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolés + bascules par outil et surcharges | Dépend du découpage par espace de travail | Nécessite Docker/BDD ; **pas de repliement BM25 par tour** dans un espace Azure actif ; le dépôt amont signale des délais de maintenance |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | MIT ; proxy transparent Python (`terse-mcp==0.52.2`) | `stdio` | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur API GitHub ; **40 %–80 %+** sur JSON verbeux | **0 %** de réduction Couche 1 (laisse les 133 outils et 48 933 tok intacts) ; doit s'empiler derrière un réducteur Couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit | MIT ; stdlib Python pur `>=3.11` (`0` dép. externe, `0` import réseau) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/tour), BM25 `<0.2ms`, `minify_tool_schema()`, plafond `16KB` + `token-autopsy` | **`99,2 %`** sur Azure (`48 933 → 387`) ; **`99,6 %`** sur la référence 5 serveurs (`99 331 → 387`) | **`stdio` uniquement** (pas de Web UI, Streamable HTTP ou OAuth) ; requiert Python `>=3.11` ; la troncature stricte `16KB` coupe les lignes KQL/Cosmos excédentaires |

### Conseils d'architecture honnêtes sur Azure
- **Pourquoi MetaMCP seul ne suffit pas** : Isoler Azure dans son propre espace de travail MetaMCP empêche Azure d'alourdir votre profil frontend, mais à l'intérieur de cet espace Azure les `133` outils `--mode all` se chargent toujours intégralement (`48 933` tokens) sauf s'il est associé à un repliement BM25 ou au `--mode namespace` d'Azure.
- **Où `mcp-compressor` et `mcpproxy-go` battent `hardfence`** : Tous deux gèrent proprement les protocoles distants Streamable HTTP / SSE et OAuth. Si votre organisation héberge Azure MCP à distance derrière Entra ID / OAuth plutôt qu'en `stdio` local (`npx @azure/mcp`), ou exige une quarantaine TPA et une séparation lecture/écriture/destruction (`call_tool_destructive`), utilisez `mcp-compressor` ou `mcpproxy-go`.
- **Où `hardfence` + `Terse` excelle** : Pour un `azure-mcp` local en `stdio` aux côtés de serveurs Kubernetes, AWS ou Git, `hardfence mcp-diet` réduit le catalogue de 133 outils de `48 933 → 387` tokens/tour (`-99,2 %`) et élimine les plafonds de `40` outils de Cursor et `128` outils de VS Code. Empiler `Terse` en dessous traite sans perte les tableaux JSON répétitifs KQL, Cosmos et RBAC lorsque vous ne pouvez pas vous permettre une troncature de lignes à `16KB`.

---

## Auto-audit CLI en 60 secondes et matrice de décision

Auditez votre pile locale Azure + cloud MCP hors ligne en 60 secondes :

```bash
# 1. Mesurer la charge réelle de tokens au tour 1 par serveur (zéro appel réseau)
uvx hardfence mcp-audit

# 2. Vérifier si les schémas du tour 1 ou les charges KQL/journaux tirent le coût de session
uvx hardfence autopsy --days 7

# 3. Replier les catalogues stdio de 133 outils à 387 tokens/tour (entièrement réversible)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matrice de décision
1. **Utilisation de Cursor (plafond `40` outils) ou OpenAI/VS Code (plafond `128` outils) avec `azure-mcp --mode all`** : Repliement Couche 1 obligatoire via **`hardfence mcp-diet`**, **`mcpproxy-go`** ou **`mcp-compressor`** (ou passez Azure en `--mode namespace` si vous préférez zéro proxy).
2. **Exécution de points d'accès Azure MCP distants HTTP/OAuth** : Choisissez **`mcp-compressor`** ou **`mcpproxy-go`**.
3. **Extraction de grands jeux de résultats JSON `azmcp_monitor_*`, `azmcp_kusto_*` ou `azmcp_cosmos_*`** : Empilez **Terse** sous votre réducteur Couche 1 pour compresser sans perte la télémétrie tabulaire de 40 %–80 %+.
4. **Utilisation exclusive de Claude Code** : Activez **Anthropic Tool Search (`defer_loading: true`)**.
5. **Piles DevOps locales en `stdio` sans dépendances externes + diagnostics de facturation de session** : Utilisez **`hardfence`** (`mcp-diet` + `token-autopsy`).

---

## Foire aux questions (FAQ)

### 1. Pourquoi `Azure/azure-mcp` grimpe-t-il à 48 933 tokens sur 133 outils ?
En `--mode all`, `CommandFactoryToolLoader` enregistre 133 opérations individuelles sur 32 services Azure (`storage`, `keyvault`, `monitor`, `loadtesting`, `cosmos`, etc.). Près de **40,1 % (`19 645` tokens)** provient uniquement de la répétition de définitions identiques `resource-group` (`132/133`), `auth-method` (`128/133`) et `subscription` (`115/133`), aggravée par des outils comme `azmcp_cloudarchitect_design` (`1 397` tokens bruts) qui intègrent une chaîne JSON Schema brute complète dans `state.description`.

### 2. Pourquoi Azure MCP possède-t-il un mode `namespace`, et comment se compare-t-il au repliement par proxy ?
Le mode `namespace` par défaut d'Azure MCP (`ServerToolLoader`) regroupe 133 opérations en ~32 outils routeurs d'espaces de noms spécifiquement pour éviter le plafond de 128 outils de VS Code. Cependant, ~32 routeurs consomment encore des tokens initiaux notables et masquent les schémas feuilles derrière des appels de routeur, tandis que le repliement par proxy BM25 (`hardfence mcp-diet`) garde les 133 opérations interrogeables dans un micronoyau fixe de **`387` tokens** (`-99,2 %`).

### 3. `minify_tool_schema()` suffit-il à corriger Azure MCP à lui seul ?
La minification ramène `48 933 → 26 976` tokens (`-44,9 %`), ce qui élague la prose verbeuse et le gonflement de schéma d'`azmcp_cloudarchitect_design` (`1 397 → 309`), mais laisse **les 133 outils** exposés dans `tools/list`. Vous dépassez toujours les limites de 40 outils de Cursor et 128 d'OpenAI/VS Code et continuez à payer ~27k tokens/tour.

### 4. Quels outils Azure MCP causent les pires explosions de contexte en Couche 2 ?
`azmcp_deploy_app_logs_get` (par défaut `limit: 200` lignes de journaux), `azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query`, `azmcp_kusto_*`, `azmcp_cosmos_database_container_item_query` et `azmcp_role_assignment_list`. Bornez toujours `limit` et les plages temporelles, utilisez `Terse` pour une compression JSON tabulaire sans perte, ou imposez le rail de troncature `16KB` de `mcp-diet`.

---

## Benchmarks associés
- [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse des MCP Navigateur, Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark des tokens AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Benchmark des tokens Cloudflare MCP (`cloudflare/mcp-server-cloudflare`)](../tools/cloudflare.md)
- [Benchmark des tokens Kubernetes MCP (`containers/kubernetes-mcp-server`)](../tools/kubernetes.md)
