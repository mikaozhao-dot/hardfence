[English](../../en/tools/kubernetes.md) | [简体中文](../../zh-CN/tools/kubernetes.md) | [Index des benchmarks](../index.md) | [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Synthèse Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)

# Benchmark du coût en tokens de Kubernetes MCP (`containers/kubernetes-mcp-server`) : 23 outils par défaut (7 094 tok/tour), toolsets optionnels et gonflement des objets API

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation** : Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licence open-source MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Chaque alternative ci-dessous est évaluée équitablement avec ses forces réelles, ses compromis et les liens vers ses dépôts ; `hardfence` ne prend actuellement en charge que `stdio` (pas de Web UI, pas de Streamable HTTP ni de proxy OAuth), exige Python `>=3.11` et applique un plafond strict de troncature à `16KB` (`16 384 B`) plutôt qu'une sérialisation JSON sans perte. Tous les chiffres locaux peuvent être reproduits hors ligne via `uvx hardfence mcp-audit`.

`containers/kubernetes-mcp-server` est un serveur MCP Go haute performance conçu pour inspecter des clusters, suivre les journaux de pods, consulter les métriques de ressources et appliquer des manifestes. Dans sa configuration par défaut (`["core", "config"]`), il enregistre **23 outils totalisant 7 094 tokens bruts en entrée par tour**. Activez toutefois ses ensembles d'outils optionnels (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`), et le catalogue ajoute **43+ outils supplémentaires (`66+` au total)** — dépassant immédiatement la limite de `40` outils de Cursor tout en injectant d'énormes vidages JSON de l'API Kubernetes (`managedFields`, `last-applied-configuration` et flux `pods_log` non bornés) dans l'historique de conversation.

---

## Source des données et résumé du benchmark

- **Source des données** : `Extraction de schéma de dépôt public` (`public_repo_extracted`)
- **Référence de preuve (`evidence_ref`)** : [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **Formule déterministe de calcul des tokens** : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Périmètre des toolsets** : Extraction des ensembles par défaut `["core", "config"]` (`23` outils selon `pkg/config/config.go`). L'activation des toolsets optionnels (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) ajoute `43+` outils supplémentaires.

| Indicateur | Valeur | Notes |
| :--- | ---: | :--- |
| **Outils exposés (`tool_count`)** | **23** | Défaut `["core", "config"]` ; grimpe à `66+` outils avec les toolsets optionnels |
| **Poids brut du schéma (`raw_tokens`)** | **7 094** tok/tour | `31 754 B` de JSON UTF-8 brut au tour 1 |
| **Poids moyen (`avg_tokens_per_tool`)** | **308** tok/outil | Tiré par la duplication des descriptions racine/propriété et des motifs regex |
| **Poids minifié (`minified_tokens`)** | **3 818** tok/tour | **`-46,2 %`** via `minify_tool_schema()` malgré zéro bloc `outputSchema` |
| **Poids replié (`folded_tokens`)** | **387** tok/tour | Micronoyau `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Réduction totale au tour 1 (`reduction_pct`)** | **-94,5 %** | `7 094 -> 387` tokens/tour (encore plus élevée avec les toolsets optionnels) |
| **Étiquettes de diagnostic (`bloat_tags`)** | `Verbose prose` | Duplication racine/propriété et répétition de blocs `fieldSelector`/`limit`/`continue` |

Dans une pile cloud/DevOps multi-serveurs — à l'image de notre banc de référence à 5 serveurs (`davinci-resolve` `37` / `39 780`, `libtv` `70` / `38 413`, `chrome-devtools` `33` / `9 165`, `editroom` `44` / `8 502`, `gbrain` `9` / `3 471` = **193 outils, 99 331 tok/tour -> 387 replié, -99,6 %**, ou `comfy-mcp` `39` outils ≈ `19 341` tok/tour) — Kubernetes (`7 094` tok par défaut, `~20k+` avec les toolsets optionnels) s'empile avec Docker, AWS, Azure et GitHub pour alourdir fortement le préfixe du tour 1.

---

## Pourquoi Kubernetes MCP consomme autant de contexte : analyse en deux couches

### Couche 1 : duplication racine/propriété et prose de pagination répétée

L'examen des `23` définitions d'outils Go extraites révèle une particularité nette. `containers/kubernetes-mcp-server` émet **`0/23` `outputSchema`**, **`0/23` `annotations`** et **`0/23` `_meta`** — et pourtant `minify_tool_schema()` réduit encore la taille de **46,2 % (`7 094 -> 3 818` tokens)**. Pourquoi ?

1. **Chaînes `description` et `pattern` regex dupliquées à la racine `inputSchema` (`depth=0`) et dans `properties.*` (`depth=1`)** : Dans des outils comme `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list` et `resources_list`, le générateur de schéma Go remonte la `description` et le `pattern` de validation (par exemple `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`) sur l'objet racine `inputSchema` *tout en* conservant exactement les mêmes chaînes dans `properties.*`.
2. **Documentation répétée pour `fieldSelector`, `limit` et `continue` (`1 273` tokens de description)** : Sept outils de liste ou de top (`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`) répètent des paragraphes identiques expliquant `limit` (`max_backend_response_bytes`), les jetons opaques `continue` et les liens `kubernetes.io/docs/.../field-selectors/`.
3. **Falaise des toolsets optionnels (`23 -> 66+` outils)** : Activer `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol` et `kcp` ajoute `43+` outils, faisant dépasser à `tools/list` la limite de `40` outils de Cursor et doublant voire triplant les tokens du tour 1.

#### Top 5 des outils les plus lourds dans `containers/kubernetes-mcp-server` (défaut `core` + `config`)

| Rang | Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur structurel |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | `pattern` dupliqué racine/propriété + prose `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` |
| 2 | `pods_top` | **545** | **278** | Regex et descriptions dupliquées racine/propriété + paramètres `all_namespaces`/`namespace`/`name`/`label_selector` |
| 3 | `pods_list_in_namespace` | **521** | **257** | Liste des champs supportés `fieldSelector` dupliquée + essais sur la pagination `limit`/`continue` |
| 4 | `pods_list` | **519** | **221** | Même répétition `fieldSelector`/`labelSelector`/`limit`/`continue` sur tous les namespaces |
| 5 | `events_list` | **477** | **220** | Description racine `namespace` dupliquée + liste de 11 champs `fieldSelector` + `limit`/`continue` |

### Couche 2 : `managedFields`, `last-applied-configuration` et vidages de journaux (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

La **Couche 2 (`tools/call`)** de Kubernetes MCP est particulièrement explosive lors du débogage en production :
- **Gonflement des objets API bruts** : `pods_list`, `pods_list_in_namespace`, `pods_get` et `resources_list` renvoient des ressources YAML/JSON Kubernetes brutes contenant `metadata.managedFields` (souvent plus long que toute la spécification du conteneur), `status.conditions` et d'immenses annotations `kubectl.kubernetes.io/last-applied-configuration`. Lister `50` pods dans un namespace actif injecte facilement `40 000–120 000+` tokens en une seule réponse.
- **Limites absentes et flux de journaux** : Le schéma lui-même avertit qu'omettre `limit` ou passer `limit: 0` tente de tout lister (`"fails if the response exceeds max_backend_response_bytes"`). Pour les journaux, `nodes_log` utilise `tailLines` (`Optional, 0 means all logs`), tandis que `pods_log` utilise `tail` (`Optional, default: 100`) — passer `nodes_log(tailLines=0)` ou une valeur excessive sur `pods_log(tail=...)` déverse des mégaoctets de sortie kubelet ou CrashLoopBackOff directement dans l'historique de conversation.

---

## Comparaison équitable : 6 solutions de réduction des tokens MCP

| Solution | Cible principale | Licence et référence | Runtime et protocoles | Mécanisme et interface | Économies vérifiées | Compromis honnêtes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Couche 1 : Schémas | Propriétaire ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic / Claude Code côté serveur (`0` proxy local) ; `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** de réduction initiale | Lié à l'écosystème Anthropic / Claude Code ; **ne bloque pas les vidages Couche 2 `pods_list` / `pods_log`** |
| **Atlassian Labs `mcp-compressor`** | Couche 1 : Schémas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Cœur Rust + PyO3 Python / napi-rs TS / CLI Rust ; `stdio`, `streamable-http`, `sse` | Façade `get_tool_schema` + `invoke_tool` + option `--shrinkfit` (>20 000 chars) | **70 %–97 %** initialement ; `--shrinkfit` borne les sorties >20k | Dépendances natives Rust/PyO3/napi-rs ; idéal pour un `kubernetes-mcp-server` distant sur HTTP ; aucune autopsie de session hors ligne |
| **`mcpproxy-go`** | Couche 1 : Schémas + Sécurité | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binaire Go compilé (+ Web UI / barre macOS) ; `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarantaine TPA et SARIF | Forte réduction initiale BM25 (contourne les plafonds 40/128) | Le cycle de vie du démon et les validations de quarantaine ajoutent du poids ; pas de compression JSON sans perte en Couche 2 |
| **MetaMCP** | Couche 1 : Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BDD + Web GUI ; `stdio`, `streamable-http`, `sse` | Isole les serveurs en Namespaces/Workspaces avec bascules par outil | Dépend du découpage manuel | Exige Docker/Node.js + BDD ; pas de repliement BM25 par tour dans un espace actif ; le README amont signale des délais de maintenance |
| **Terse** | Couche 2 : Réponses | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparent Python (`terse-mcp==0.52.2`) | Sérialisation structurelle sans perte (`__terse_dict__` + `__terse_table__`) + deltas inter-appels | **59,1 %** sur l'API GitHub ; **40 %–80 %+** sur du JSON répétitif | Excellent pour les tableaux JSON répétitifs `pods_list` / `events_list`, **ne replie pas les schémas de Couche 1**, et aide moins sur du texte brut `pods_log` |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(auteur)* | Couche 1 + Plafond `16KB` + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib Python pur `>=3.11` (`0` dépendance externe, `0` import réseau) ; `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/tour) via BM25 `<0.2ms` + `minify_tool_schema()` + plafond `16KB` + `token-autopsy` | **94,5 %** sur K8s (`7 094 -> 387`) ; **99,6 %** sur pile 5 serveurs (`99 331 -> 387`) | **`stdio` uniquement** (impossible de proxifier un `kubernetes-mcp-server` distant en HTTP/SSE dans le cluster) ; requiert **Python >=3.11** ; la **troncature stricte à `16KB`** coupe les longues listes/journaux au lieu d'un encodage sans perte Terse |

### Cluster HTTP distant vs `stdio` `kubeconfig` local

Comme `containers/kubernetes-mcp-server` peut s'exécuter soit **localement via `stdio`** (en lisant `~/.kube/config`), soit **à distance via Streamable HTTP/SSE** dans un cluster ou sur un bastion, choisissez en conséquence :
- **Mode `stdio` local** : `hardfence mcp-diet` replie `23` (ou `66+`) outils vers `387` tokens/tour (`-94,5 %`) et plafonne les débordements accidentels de `pods_list` / `pods_log` à `16KB`. Empilez **Terse** en dessous si vous avez besoin de grandes tables de pods sans perte.
- **Point de terminaison cluster HTTP/SSE distant** : `hardfence` ne gère actuellement que `stdio` ; utilisez **Atlassian Labs `mcp-compressor`** (avec `--shrinkfit` activé) ou **`mcpproxy-go`**.

---

## Auto-audit CLI en 60 secondes et guide de décision

```bash
# 1. Mesurer les schémas MCP stdio locaux hors ligne (vérifier si des toolsets K8s optionnels sont actifs)
uvx hardfence mcp-audit

# 2. Attribuer le gaspillage de tokens sur 7 jours (défauts de cache de schéma vs vidages pods_list / pods_log)
uvx hardfence autopsy --days 7
```

**Liste de contrôle des coûts Kubernetes :**
1. **Désactivez les toolsets optionnels inutilisés** sauf si vous avez activement besoin de `tekton`, `kcp`, `otelcol` ou `alertmanagement` — conserver `["core", "config"]` limite les schémas bruts à `23` outils (`7 094` tok) au lieu de `66+`.
2. **Imposez toujours `limit` (ex. `20–50`), `tail` sur `pods_log` (défaut `100` ; évitez les valeurs élevées) et `tailLines` sur `nodes_log` (ex. `100`, jamais `0`)** dans les instructions de l'agent afin que `pods_list`, `pods_log` et `nodes_log` ne vident pas tout l'état du cluster ni des mégaoctets de journaux.
3. **Repliez la Couche 1 + protégez la Couche 2** : utilisez **`hardfence mcp-diet`** (`387` tok/tour + rail `16KB`) pour les flux locaux `kubeconfig` sur `stdio`, **`mcp-compressor`** pour les points d'accès HTTP distants, et empilez **Terse** lorsque vous inspectez de grandes tables structurées sans perte.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `minify_tool_schema()` réduit-il Kubernetes MCP de 46,2 % (`7 094 -> 3 818`) alors qu'il n'a pas d'`outputSchema` ?
`containers/kubernetes-mcp-server` génère des chaînes `description` et des regex `pattern` en double à la fois au niveau racine `inputSchema` (`depth=0`) et à l'intérieur des `properties.*` (`depth=1`), tout en répétant la prose de pagination `fieldSelector`, `limit` et `continue` sur sept outils de liste/top. Supprimer cette duplication racine et condenser la prose retire `3 276` tokens (`-46,2 %`), tandis que le repliement BM25 ramène les `7 094` tokens à `387` (`-94,5 %`).

### 2. Combien d'outils `kubernetes-mcp-server` expose-t-il si les toolsets optionnels sont activés ?
La base de `23` outils (`7 094` tokens) ne couvre que les ensembles par défaut `["core", "config"]` (`pkg/config/config.go`). L'activation des ensembles optionnels (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) ajoute `43+` outils supplémentaires — dépassant `66` outils et franchissant la limite de `40` outils de Cursor.

### 3. Pourquoi `pods_list` et `resources_list` consomment-ils autant de tokens même après repliement du schéma ?
À cause du gonflement des réponses en Couche 2 : les objets de l'API Kubernetes incluent des annotations `metadata.managedFields`, `status.conditions` et `last-applied-configuration` très verbeuses. Passez toujours `limit` et des filtres `labelSelector`/`fieldSelector`, évitez `nodes_log(tailLines=0)` et les valeurs élevées de `pods_log(tail=...)` (défaut `100`), et utilisez un rail de troncature à `16KB` (`hardfence mcp-diet`) ou `--shrinkfit` (`mcp-compressor`) comme filet de sécurité.

### 4. `hardfence` peut-il proxifier un `kubernetes-mcp-server` déployé à distance en HTTP dans un cluster ?
Non. Le proxy `mcp-diet` de `hardfence` fonctionne strictement en `stdio` et requiert Python `>=3.11`. Il convient lorsque `kubernetes-mcp-server` tourne localement en `stdio`, tandis que les déploiements distants en Streamable HTTP ou SSE doivent utiliser `Atlassian Labs mcp-compressor` ou `mcpproxy-go`.

---

## Benchmarks associés
- [Benchmark maître des 50 MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse des MCP Navigateur, Dev & Cloud](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Docker MCP (`3 232` tok)](../tools/docker.md) · [AWS MCP (`2 266` tok)](../tools/aws.md) · [Azure MCP (`48 933` tok)](../tools/azure.md)
