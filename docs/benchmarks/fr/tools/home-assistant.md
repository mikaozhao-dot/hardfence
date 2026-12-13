# Benchmark Token de Home Assistant MCP (`homeassistant-ai/ha-mcp`) : 87 outils, 88 301 tokens/tour et 403 blocs nullables `anyOf`

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [简体中文](../../zh-CN/tools/home-assistant.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens de dépôt ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

`homeassistant-ai/ha-mcp` est le **plus volumineux de toute la catégorie 3 et de la catégorie 4** — et le **2e plus grand serveur sur l'ensemble de notre benchmark de 50 outils**. Lors d'une **Extraction de schéma de dépôt public** de son catalogue par défaut (`ENABLE_TOOL_SEARCH=false`), `ha-mcp` enregistre **87 outils** totalisant **88 301 tokens par tour** (`1 015` tokens par outil en moyenne).

À lui seul, ce serveur consomme **44 % d'une fenêtre de contexte standard de 200k au Tour 1** avant même qu'une seule entité domotique ne soit interrogée — et dépasse de plus du double le plafond de 40 outils de Cursor. Fait notable, les mainteneurs de `ha-mcp` ont identifié cette empreinte et ajouté un mode natif `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) ; par ailleurs, envelopper `ha-mcp` (aux côtés de tout autre serveur MCP `stdio`) dans `hardfence mcp-diet` compresse toute l'empreinte initiale à **387 tokens/tour** (**-99,6 %**).

---

## Source des données et synthèse quantitative

| Indicateur | Valeur extraite | Preuves et notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Extraction de schéma de dépôt public** | Extraction statique du catalogue FastMCP complet (`ENABLE_TOOL_SEARCH=false` par défaut) |
| **Dépôt cible** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp` (`commit 8a94fece772e99be34ad539462a459c8659f5d7e`, `src/ha_mcp/tools/*.py` + `server.py`) |
| **Outils exposés** | `87` | Automatisation Home Assistant multi-domaines, sauvegardes, journaux, modules, intégrations et entités |
| **Tokens bruts du schéma initial** | `88 301` tok/tour | `38 960` `description` de premier niveau (44,1 %) + `46 645` `inputSchema` (52,8 %) |
| **Moyenne par outil** | `1 015` tok | Plus grand schéma total de la catégorie (`88,3k`) et #2 sur les 50 outils testés |
| **Schéma minifié (`minify_tool_schema()`)** | `30 336` tok/tour | `-65,6 %` via `minify_tool_schema()`, mais `30 336` reste plus lourd que la plupart des piles complètes |
| **Tokens repliés (`mcp-diet`)** | **`387`** tok/tour | **Réduction de 99,6 %** via le micro-noyau `mcp_discover` + `mcp_invoke` |
| **Facteurs principaux de gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `403` blocs Pydantic `T \| None` `anyOf` + docstrings monolithiques de plusieurs kilo-octets |

---

## Pourquoi `homeassistant-ai/ha-mcp` atteint 88 301 tokens (Analyse couche 1)

L'inspection de `src/ha_mcp/tools/*.py` révèle trois facteurs structurels cumulatifs derrière la facture de `88 301` tokens au Tour 1 :

1. **Docstrings multimodes monolithiques (`38 960` tokens de premier niveau = 44,1 %) :** Au lieu de séparer les petites actions en outils concis, `ha-mcp` regroupe de vastes matrices d'actions dans la docstring d'un seul outil. `ha_manage_backup` atteint à lui seul **`4 208` tokens bruts** à cause d'une **docstring de premier niveau de 10 176 chars (`2 795` tokens)** détaillant 3 portées × 9 actions de sauvegarde. De même, `ha_config_set_helper` intègre `4 136` chars, `ha_set_integration` intègre `4 018` chars et `ha_search` intègre `3 457` chars.
2. **403 enveloppes nullables FastMCP/Pydantic `T | None` `anyOf` (`46 645` tokens dans `inputSchema`) :** Sur `635` propriétés (`profondeur max 9`, `41` énumérations totalisant `154` valeurs, `167` valeurs `default`), le typage Python `Optional[...]` génère **`411` blocs `anyOf` — dont `403` sont du code redondant verbeux `anyOf: [..., {"type": "null"}]`** ! Associé à des descriptions de paramètres géantes (`ha_manage_app` embarque `8 670` chars de descriptions de paramètres ; `ha_get_logs` en embarque `7 367` ; `ha_get_integration` en embarque `5 811`), même la **minification ne descend `ha-mcp` qu'à `30 336` tokens**.
3. **`ENABLE_TOOL_SEARCH=true` natif vs repliement multi-serveurs :** `ha-mcp` embarque lui-même un indicateur optionnel `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) précisément pour atténuer ce catalogue de plus de 80k tokens. Toutefois, `ENABLE_TOOL_SEARCH=true` ne s'applique qu'à l'intérieur de `ha-mcp` — si votre agent domotique ou homelab monte aussi GitHub, PostgreSQL, Obsidian ou Playwright, un repliement externe (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) unifie chaque serveur derrière une unique couche de découverte (`387` tokens au total).

### Top 5 des outils les plus lourds dans `homeassistant-ai/ha-mcp`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal de gonflement du schéma |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4 208` | `1 021` | Docstring supérieure de `10 176` chars (`2 795` tok) couvrant 3 portées × 9 actions |
| `ha_manage_app` | `3 585` | `1 175` | Profondeur `9`, `30` props, `23` unions `anyOf`, `8 670` chars de doc paramètres |
| `ha_get_logs` | `3 146` | `1 017` | `7 367` chars de prose paramètres (journaux système/core/supervisor/addon) |
| `ha_get_integration` | `3 054` | `1 133` | `5 811` chars de doc paramètres + indicateurs de troncature/filtrage de diagnostic |
| `ha_set_integration` | `2 706` | `842` | Docstring supérieure de `4 018` chars + arguments imbriqués de flux d'intégration |

---

## Risque de coût en couche 2 : extractions de 500 à 2 000 états d'entités et lectures sans borne

Même avec `ENABLE_TOOL_SEARCH=true` ou `mcp-diet` réduisant la couche 1 de `88 301` à `387` tokens, les **explosions de charges utiles en couche 2 (`tools/call`)** peuvent saturer une fenêtre de contexte en deux tours sur une vraie instance Home Assistant :

- **Catalogues d'entités massifs (`ha_get_overview`, `ha_get_state`, `ha_get_history`, `ha_get_logs`, `ha_get_automation_traces`) :** Les foyers Home Assistant en production gèrent couramment **500 à 2 000+ entités** (capteurs Zigbee, éclairages, compteurs électriques, capteurs météo, lecteurs multimédias). Appeler `ha_get_overview`, un `ha_get_state` sans filtre ou un `ha_get_history` / `ha_get_logs` non borné injecte des dizaines de kilo-octets d'attributs d'entités, d'horodatages ISO et d'arbres de traces d'automatisation — et `ha_get_camera_image` / `ha_get_dashboard_screenshot` peuvent joindre de lourdes images binaires.
- **14 outils de lecture sans paramètres `limit`/`offset` :** Des outils incluant `ha_get_app`, `ha_config_get_automation`, `ha_config_get_dashboard`, `ha_config_get_script`, `ha_get_entity`, `ha_list_files`, `ha_config_get_yaml` et `ha_get_zone` n'exposent aucune limite de pagination dans leurs schémas, renvoyant mot pour mot les configurations YAML/JSON complètes.

### Mesures pratiques d'atténuation en couche 2 intégrées à `ha-mcp` + contrôles proxy

1. **Toujours passer les options compactes/résumé intégrées à `ha-mcp` :** Utilisez `ha_get_logs(source="system", compact=true, limit=20)`, `ha_get_history(summary=true, limit=50, fields=...)` et `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)` au lieu des extractions complètes par défaut.
2. **Rechercher étroitement avant de lire les entités :** Utilisez des requêtes `ha_search` ciblées par domaine/zone plutôt que de déverser `ha_get_overview` à chaque tour de session.
3. **Activer `ENABLE_TOOL_SEARCH=true` ou envelopper avec `mcp-diet` :** Ne laissez jamais le mode par défaut `ENABLE_TOOL_SEARCH=false` exposé directement à votre LLM (`88 301` tok/tour). Envelopper `ha-mcp` derrière `hardfence mcp-diet` abaisse le Tour 1 à **387 tokens** (**-99,6 %**) et impose un garde-fou strict de troncature `>16KB` contre les extractions incontrôlées `ha_get_history` / `ha_get_logs` (empilez **Terse** si vous devez conserver sans perte des tableaux complets d'états >16KB compressés).

---

## Comparatif de 6 outils de réduction de tokens MCP pour les flux Home Assistant

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Claude API & Claude Code uniquement | ~85 % de réduction initiale | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local sous Claude Code pour éditer YAML/automatisations HA |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % de réduction initiale | Cœur Rust ; CLI Python / TS / Rust + HTTP | Supporte `stdio` local et instances HA distantes Streamable HTTP (`--shrinkfit` >20k chars) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon local Go compilé + Web UI | Contourne proprement le plafond de 40 outils de Cursor + sécurité TPA & approbation |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace | Node.js + Docker Compose + Web GUI | Sépare `"Smart Home Ops"` des espaces de code via GUI (toujours `88k` dans l'espace HA sans repliement) |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ sur JSON verbeux (59,1 % API GitHub) | Proxy transparent Python `terse-mcp` | Compresse les tableaux JSON répétitifs de 500 entités ; ne réduit PAS la taxe couche 1 de `88 301` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **99,6 %** sur HA (`88 301 → 387`) ; **99,6 %** sur base 5 serveurs (`193` outils, `99 331 → 387`) | Python 3.11+ stdlib pur, 0 dépendance externe | Réduit 87 outils (`88,3k`) à `387` tok + plafond `>16KB` & autopsie `token-autopsy` hors ligne |

### Compromis architecturaux honnêtes pour `hardfence` avec Home Assistant

- **`stdio` local uniquement (pas de proxy HTTP/OAuth distant ni de Web UI) :** De nombreuses installations Home Assistant exécutent `ha-mcp` sur un NAS distant ou dans un module complémentaire Home Assistant via HTTP/SSE plutôt qu'en `stdio` local. `hardfence mcp-diet` exige Python `3.11+` et n'enveloppe que des commandes `stdio` locales ; pour des ponts HTTP/OAuth distants, utilisez **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **`ENABLE_TOOL_SEARCH=true`** intégré à `ha-mcp`.
- **Troncature stricte `>16KB` vs tableaux d'entités sans perte :** `hardfence` tronque les réponses dépassant `16KB` avec des indications de pagination au lieu d'effectuer une déduplication sans perte à la **Terse** sur de vastes tableaux de centaines d'entités.

---

## Auto-audit en 60 secondes et plan de configuration

```bash
# 1. Vérifier si ha-mcp tourne avec ENABLE_TOOL_SEARCH=false (88 301 tok/tour)
uvx hardfence mcp-audit

# 2. Contrôler les 7 derniers jours (taxe de démarrage à 88k ou historiques d'entités géants)
uvx hardfence autopsy --days 7
```

- **Pile Homelab / Domotique + Automatisation :** Combiner `homeassistant-ai/ha-mcp` (`88 301` tok) avec [n8n MCP](./n8n.md) (`13 530` tok) ou [Obsidian MCP](./obsidian.md) (`2 714` tok) dépasse `104 545` tokens bruts — les envelopper dans `mcp-diet` abaisse le Tour 1 à **387 tokens/tour**.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `homeassistant-ai/ha-mcp` consomme-t-il 88 301 tokens par tour ?
Trois facteurs se cumulent sur ses `87` outils : des docstrings multimodes massives (`38 960` tokens, menées par `ha_manage_backup` à `4 208` tokens avec une description de `10 176` chars), `635` propriétés réparties sur `46 645` tokens d'`inputSchema`, et **`403` enveloppes nullables Pydantic `T | None` `anyOf`** injectées par FastMCP.

### 2. `ha-mcp` ne propose-t-il pas déjà `ENABLE_TOOL_SEARCH=true` ?
Oui — lorsque vous définissez `ENABLE_TOOL_SEARCH=true`, `ha-mcp` bascule vers son mode `/catalog/search` pour éviter de déverser les `87` schémas dès le départ (car `ENABLE_TOOL_SEARCH=false` par défaut coûte `88 301` tokens). Cependant, la recherche native ne couvre que `ha-mcp` ; si vous utilisez plusieurs serveurs MCP ensemble, `hardfence mcp-diet`, `mcp-compressor` ou `mcpproxy-go` unifie tous les catalogues sous un seul budget de découverte (`387` tokens dans `mcp-diet`).

### 3. La minification de schéma seule suffit-elle pour `homeassistant-ai/ha-mcp` ?
Pas assez. La minification réduit `ha-mcp` de `65,6 %` (`88 301 → 30 336` tokens), mais `30 336` tokens sur `87` outils dépassent toujours le plafond de 40 outils de Cursor et gaspillent 30k tokens à chaque démarrage à froid. Le repliement paresseux (`387` tokens, **-99,6 %**) est nécessaire.

### 4. Comment empêcher `ha_get_state` et `ha_get_logs` de faire exploser le contexte en couche 2 ?
Passez `compact=true` et `limit=20` sur `ha_get_logs`, `summary=true` et `fields` sur `ha_get_history`, utilisez des filtres `ha_search` étroits avant de lire des entités individuelles, et appliquez un plafond de troncature `>16KB` (`hardfence mcp-diet`) ou une compression JSON sans perte (**Terse**).

---

## Benchmarks associés et navigation

- [Index des benchmarks (Français)](../index.md)
- [Tableau maître comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Outils pairs : [n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
