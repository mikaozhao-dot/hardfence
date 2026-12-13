[English](../../en/tools/unreal-engine.md) | [简体中文](../../zh-CN/tools/unreal-engine.md) | [Index des benchmarks](../index.md)

# Benchmark de jetons Unreal Engine MCP (`flopperam/unreal-engine-mcp`) : prose QA Blueprint, prolifération procédurale et pièges de vidage de graphe

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgation**: Je suis l'auteur de [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (open source sous licence MIT ; PyPI `hardfence v1.1.3` ; registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Les six outils de réduction de jetons ci-dessous sont évalués équitablement avec leurs points forts et leurs limites réelles, et toutes les mesures peuvent être auditées localement via `uvx hardfence mcp-audit`. Les limites propres à `hardfence` — transport uniquement `stdio`, aucune Web UI ni proxy HTTP/OAuth distant, exigence de Python `>=3.11` et troncature stricte des réponses à `16KB` (`16 384 B`) — sont documentées de façon transparente.

Avec **11 588 jetons bruts** répartis sur **43 outils** (**269 jetons par outil** en moyenne), [`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) paraît modeste face aux passerelles vidéo/NLE à 30k–40k jetons. Pourtant, l'examen de son schéma extrait révèle deux anti-modèles MCP très instructifs concentrés dans un seul serveur : **des listes de contrôle QA internes intégrées aux docstrings Blueprint** et **plus de 12 outils procéduraux mono-usage de construction de monde**, aggravés à l'exécution par des **vidages complets de graphes Blueprint**.

Lorsque la minification supprime la prose verbeuse, le schéma initial d'Unreal descend à **6 193 jetons (`53,4 %` conservés)** — mieux que les `67,9 %` d'Unity, mais toujours plus de six mille jetons payés à chaque tour 1 sans repliement paresseux (**387 jetons par tour**, **`-96,7 %`**).

---

## Périmètre de mesure et source des données

| Champ | Valeur vérifiée |
| :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** (`public_repo_extracted`) |
| **Référence de preuve (`evidence_ref`)** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) (commit `b1b495b7c396002108ecf5fed7853e5799be834c`, `Python/unreal_mcp_server_advanced.py`) |
| **Nombre d'outils exposés (`tool_count`)** | **43 outils** |
| **Jetons de schéma bruts (`raw_tokens`)** | **11 588 jetons par tour** (**269 jetons par outil** en moyenne) |
| **Schéma minifié (`minified_tokens`)** | **6 193 jetons** (`53,4 %` du brut ; `-46,6 %`) |
| **Replié (`hardfence mcp-diet`)** | **387 jetons par tour** (**`-96,7 %`** par rapport au brut) |
| **Étiquettes de diagnostic (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` |
| **Formule d'estimation de jetons** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Frontière de provenance** : Les métriques de `unreal-engine` relèvent d'une **Extraction de schéma de dépôt public** calculée de manière déterministe depuis `Python/unreal_mcp_server_advanced.py` au commit figé ci-dessus, et non d'une session active connectée à l'éditeur Unreal.

Sur un poste multi-outils — où notre référence à 5 serveurs (`davinci-resolve` : 37 / `39 780`, `libtv` : 70 / `38 413`, `chrome-devtools` : 33 / `9 165`, `editroom` : 44 / `8 502`, `gbrain` : 9 / `3 471`) consomme déjà **99 331 jetons par tour sur 193 outils** (`387` repliés, `-99,6 %`) et où `comfy-mcp` (`39` outils ≈ `19 341` jetons par tour ; `17 510` en télémétrie v0.10.0) dépasse 118k — les `11 588` jetons d'Unreal viennent alourdir un préfixe déjà saturé.

---

## Anatomie de couche 1 : deux défauts de schéma distincts dans un serveur de 43 outils

L'examen des 43 outils de `unreal-engine.json` montre une distribution très asymétrique où **trois outils de graphe Blueprint génèrent à eux seuls 4 374 des 11 588 jetons bruts (`37,7 %` de tout le serveur)** :

| Rang | Nom de l'outil | Jetons bruts | Jetons minifiés | Taux conservé | Facteur structurel de surcharge |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1 888** | **522** | `27,6 %` | Docstring de 4 823 chars incluant statuts QA (`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`) + 23 propriétés (`20 anyOf`) |
| 2 | `add_node` | **1 277** | **201** | `15,7 %` | Docstring de 3 771 chars cataloguant en ligne 23 types `K2Node` sur 6 catégories |
| 3 | `set_node_property` | **1 209** | **304** | `25,1 %` | Docstring de 3 157 chars couvrant actions sémantiques Phase 1–3 + 4 exemples de code + 14 propriétés (`10 anyOf`) |
| 4 | `create_suspension_bridge` | **548** | **296** | `54,0 %` | Docstring de 960 chars + 13 paramètres structurels (`span_length`, `cable_sag_ratio`, `dry_run`, etc.) |
| 5 | `create_aqueduct` | **529** | **277** | `52,4 %` | Docstring de 963 chars + 13 paramètres structurels (`arches`, `tiers`, `pier_width`, `dry_run`, etc.) |

### Défaut 1 : listes de contrôle QA et manuels `K2Node` dans les docstrings
Contrairement à `manage_physics` d'Unity, les trois principaux outils Blueprint d'Unreal sont gonflés par la prose. `set_blueprint_variable_properties` embarque **4 823 chars** de journaux QA (`✅ PASS`, `⚠️ NOT returned by get_variable_details()`, `❌ UNRESOLVED`, énumérations `/Script/...`) à chaque tour, tandis que `add_node` et `set_node_property` intègrent des catalogues `K2Node` et des exemples complets. La minification réduit ces trois outils de **4 374 à 1 027 jetons (`-76,5 %`)**, mais les 40 autres outils figent encore **6 193 jetons (`53,4 %`)** en contexte.

### Défaut 2 : prolifération d'outils procéduraux et reliquats historiques
Plus d'une douzaine d'outils sont des bâtisseurs géométriques mono-usage (`create_pyramid`, `create_wall`, `create_tower`, `create_staircase`, `construct_house`, `construct_mansion`, `create_arch`, `create_maze`, `create_town`, `create_castle_fortress`, `create_suspension_bridge` à `548`, `create_aqueduct` à `529`), accompagnés de reliquats comme `random_string` sur `get_actors_in_level`. Le repliement paresseux BM25 condense les 43 outils à **387 jetons par tour (`-96,7 %`)** jusqu'à ce qu'un outil précis soit demandé.

---

## Mécanique de coût en couche 2 : pièges de vidage de graphes Blueprint

À l'exécution, l'**inflation des réponses de couche 2 (`tools/call`)** dépasse la couche 1 :
- **`read_blueprint_content` (`322` jetons bruts)** : ses cinq indicateurs booléens (`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`) valent **`true` par défaut**, déversant tout le Blueprint sauf désactivation explicite.
- **`analyze_blueprint_graph` (`287` jetons bruts)** : `include_node_details`, `include_pin_connections` et `trace_execution_flow` ont tous **`default: true`**, inondant le contexte avec des tableaux de nœuds `K2Node` et de connexions de broches.
- **`get_blueprint_function_details` (`include_graph: true` par défaut) et `get_actors_in_level` non paginé** : renvoient un JSON répétitif lourd rejoué à chaque tour.

Associez un filtrage strict des indicateurs (`include_event_graph=false`) à la compression sans perte **Terse** (`40 %–80 %+` sur les tableaux répétitifs) ou au **plafond `16KB` (`16 384 B`) de `hardfence`**.

---

## Comparaison équitable : 6 solutions de réduction de jetons MCP pour Unreal Engine

| Solution | Couche principale | Clients et transports supportés | Gains / mécanisme | Compromis honnêtes et prérequis |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Couche 1 (`tools/list`) | Claude API et Claude Code uniquement | **~85 %** de réduction initiale via `defer_loading: true` | Enfermé dans l'écosystème Claude ; non portable vers Cursor/Codex/Antigravity ; zéro compression en couche 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Couche 1 + plafond optionnel | Tout client MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70 %–97 %** à l'initialisation via `get_tool_schema` + `invoke_tool` ; `--shrinkfit` (>20k chars) | Repose sur des binaires natifs Rust/PyO3/napi-rs ; pas d'autopsie hors ligne de facturation ou chute de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Couche 1 + sécurité | Tout client MCP (`stdio`, `streamable-http`, `sse`) | Découverte BM25 + quarantaine Tool Poisoning Attack (TPA) et SARIF | Démon Go + Web UI + validation de quarantaine alourdissent la mise en œuvre ; pas de compression JSON sans perte |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Couche 1 (isolation d'espace) | Tout client MCP (`stdio`, `streamable-http`, `sse`) | Isole UE5 MCP dans son propre Workspace via interface Web | Exige Docker/Node.js + base de données ; pas de repliement automatique par tour dans un espace actif ; maintenance ralentie |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Couche 2 (`tools/call`)** | Tout client MCP `stdio` (empilable) | **40 %–80 %+** de compression JSON sans perte (`__terse_dict__` / `__terse_table__` ; 59,1 % sur API GitHub) | **Ne replie pas les schémas de couche 1** ; les 11 588 jetons initiaux d'UE5 restent intacts sans proxy de couche 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(auteur)* | Couche 1 + plafond `16KB` + audit | Tout client MCP `stdio` | **`11 588 → 387` jetons par tour (`-96,7 %`)** via BM25 `<0.2ms` + rail `16KB` + autopsie hors ligne | **`stdio` uniquement** (sans Web UI, ni HTTP/OAuth distant) ; exige **Python >=3.11** ; troncature dure à `16KB` plutôt qu'une sérialisation sans perte à la Terse |

### Cas d'usage optimal de chaque outil dans le développement UE5

- **Sessions intensives de débogage Blueprint** : comme `read_blueprint_content` et `analyze_blueprint_graph` renvoient des tableaux répétitifs de nœuds et broches, **empiler `Terse` sous un proxy de couche 1 (`hardfence mcp-diet` ou `mcp-compressor`)** combine le repliement initial à `387` jetons et `40 %–80 %+` de compression sans perte des graphes Blueprint.
- **Configuration `stdio` autonome sans dépendance sur Cursor + Claude Code** : **`hardfence`** élimine `96,7 %` de la surcharge de couche 1 d'Unreal grâce à la bibliothèque standard Python `>=3.11` (`0` dépendance externe) tout en plafonnant les vidages d'acteurs/graphes à `16KB`.

---

## Auto-audit en 60 secondes et matrice de décision

```bash
# 1. Vérifier hors ligne l'empreinte de démarrage couche 1 d'Unreal Engine et des autres serveurs
uvx hardfence mcp-audit

# 2. Inspecter 7 jours de transcriptions pour séparer chutes de cache et vidages Blueprint
uvx hardfence autopsy --days 7
```

| Scénario Unreal Engine MCP | Configuration recommandée |
| :--- | :--- |
| Workflow UE5 sous Claude Code uniquement sans proxy local | **Anthropic `defer_loading: true`** (pensez à limiter les drapeaux `read_blueprint_content`) |
| `stdio` local multi-clients (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` jetons par tour + plafond `16KB` + `token-autopsy`) ou **`mcp-compressor`** |
| Inspections de grands graphes Blueprint UE5 et listes d'acteurs sans troncature | **Proxy couche 1 (`mcp-diet` / `mcp-compressor`) + `Terse`** |
| Passerelle d'équipe partagée avec HTTP/SSE distant ou MCP communautaires non vérifiés | **`Atlassian mcp-compressor`** (HTTP/OAuth) ou **`mcpproxy-go`** (quarantaine TPA) |

---

## Foire aux questions (FAQ)

### 1. Pourquoi trois outils Blueprint représentent-ils à eux seuls 37,7 % des jetons bruts de `unreal-engine-mcp` ?
`set_blueprint_variable_properties` (`1 888` bruts), `add_node` (`1 277` bruts) et `set_node_property` (`1 209` bruts) intègrent des listes QA de plusieurs milliers de chars (`✅ PASS`, `⚠️ NOT returned`), des catalogues `K2Node` et des exemples de code directement dans leurs descriptions — totalisant `4 374` des `11 588` jetons bruts.

### 2. Pourquoi `read_blueprint_content` fait-il exploser le contexte en cours de session même avec la couche 1 repliée ?
Parce que `include_event_graph`, `include_functions`, `include_variables`, `include_components` et `include_interfaces` valent tous `true` par défaut (et `analyze_blueprint_graph` active par défaut tous ses indicateurs de trace). Désactivez toujours les indicateurs inutiles ou associez **Terse** / le garde-fou `16KB` de `hardfence`.

### 3. Unreal Engine MCP est-il plus léger que Unity MCP et Blender MCP ?
En jetons de schéma bruts de couche 1, `unreal-engine` (**11 588** jetons, 43 outils) se situe entre [`blender`](../tools/blender.md) (**5 551** jetons, 26 outils) et [`unity`](../tools/unity.md) (**32 856** jetons, 50 outils). Après repliement par `hardfence mcp-diet`, tous trois convergent vers les mêmes **387 jetons par tour**.

### 4. `hardfence` exige-t-il de lancer Unreal Editor pendant `uvx hardfence mcp-audit` ?
Si votre serveur MCP encapsule un script Python autonome (`unreal_mcp_server_advanced.py`) qui enregistre ses outils avant de joindre le socket du plugin C++ Unreal, `mcp-audit` lit `tools/list` immédiatement. Si votre variante retarde l'enregistrement jusqu'à la réponse du socket éditeur, gardez Unreal Editor ouvert lors de l'audit.

---

## Benchmarks associés
- [Benchmark global de 50 outils MCP (tableau maître)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP Vidéo et Création](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de jetons Unity MCP](../tools/unity.md)
- [Benchmark de jetons Blender MCP](../tools/blender.md)
- [Benchmark de jetons After Effects MCP](../tools/after-effects.md)
- [Index des benchmarks en français](../index.md)
