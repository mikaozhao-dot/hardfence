# Benchmark Token de Stripe MCP (`@stripe/mcp@0.2.5`) : Pourquoi 22 outils de paiement coûtent 6 357 tokens/tour et comment les réduire de 93,9 %

> Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [简体中文](../../zh-CN/tools/stripe.md) | [Index des benchmarks](../index.md) | [Tableau comparatif des 50 outils](../roundups/50-mcp-token-benchmark.md) | [Synthèse Données et Bureautique](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgation**: Je suis l'auteur de `hardfence` (open-source sous licence MIT, PyPI `hardfence v1.1.3`, registre officiel MCP `io.github.mikaozhao-dot/hardfence`). Chaque solution concurrente présentée ci-dessous est évaluée de façon impartiale avec ses atouts réels, ses compromis et ses liens de dépôt ; nos propres limites (transport `stdio` uniquement, `Python >=3.11`, troncature stricte au-delà de `16KB`, sans Web UI ni proxy HTTP distant) sont exposées en toute transparence, et tous les chiffres locaux sont reproductibles hors ligne via CLI (`uvx hardfence mcp-audit`).

Connecter directement un agent de code ou d'exploitation financière à Stripe via le Model Context Protocol (MCP) rend immédiates la recherche client, la vérification de factures, la mise à jour d'abonnements et la gestion des litiges — jusqu'à ce que l'on inspecte le poids du prompt au Tour 1. Lors d'une **Mesure locale sur poste** directe de `@stripe/mcp@0.2.5 --tools=all`, le serveur injecte **6 357 tokens par tour** sur **22 outils** (`289` tokens par outil en moyenne) avant même l'envoi du premier message utilisateur. Repliée derrière `hardfence mcp-diet`, cette empreinte initiale tombe à **387 tokens/tour** (**-93,9 %**).

Point crucial : `@stripe/mcp@0.2.5` est aussi la **dernière version locale `stdio`** de la branche `@stripe/mcp` : à partir de `@stripe/mcp@0.3.x`, Stripe a déplacé les définitions d'outils côté serveur vers son point de terminaison hébergé distant (`https://mcp.stripe.com`), ce qui modifie à la fois les choix de transport et les proxys d'optimisation capables de l'envelopper.

---

## Source des données et synthèse quantitative

| Indicateur | Valeur mesurée | Preuves et notes méthodologiques |
| :--- | :--- | :--- |
| **Source des données** | **Mesure locale sur poste** | Capture `tools/list` en direct via `stdio` avec `mcp_probe.probe_server` |
| **Commande de sonde** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | Formule déterministe de tokens : `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Outils exposés** | `22` | Catalogue complet `--tools=all` dans la dernière version locale `stdio` (`0.2.5`) |
| **Tokens bruts du schéma initial** | `6 357` tok/tour | `1 796` `description` de premier niveau + `2 970` `inputSchema` + `1 591` `annotations`/`execution` |
| **Moyenne par outil** | `289` tok | Supérieure aux API légères classiques en raison de la prose répétée et des métadonnées |
| **Schéma minifié (`minify_tool_schema()`)** | `3 031` tok/tour | `-52,3 %` par la seule suppression de prose et métadonnées |
| **Tokens repliés (`mcp-diet`)** | **`387`** tok/tour | **Réduction de 93,9 %** via le micro-noyau `mcp_discover` + `mcp_invoke` |
| **Facteurs principaux de gonflement** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Duplication des arguments dans la docstring + clés universelles `annotations` & `execution` |

---

## Pourquoi Stripe MCP consomme 6 357 tokens d'entrée (Analyse couche 1)

Contrairement aux enveloppes OpenAPI générées depuis REST qui déversent plus de 100 points de terminaison bruts, `@stripe/mcp@0.2.5` n'enregistre que `22` outils de facturation et de documentation sélectionnés. Pourtant, son schéma brut atteint encore `6 357` tokens (`289` tok/outil) à cause de trois mécanismes distincts en couche 1 :

1. **Duplication argument par argument des docstrings (`1 796` tokens de description de premier niveau) :** Les définitions TypeScript de Stripe énumèrent manuellement les paramètres en liste à puces dans la `description` de premier niveau de l'outil (par exemple, `It takes several arguments:` suivi de `- name (str): ...`), puis répètent exactement les mêmes explications dans `inputSchema.properties[*].description`. Sur `create_coupon`, la prose supérieure consomme 665 chars aux côtés de 643 chars de descriptions de propriétés. `update_subscription` embarque 885 chars rien que dans sa description supérieure.
2. **Surcharge de métadonnées hors `description` et `inputSchema` (`1 591` tokens = 25,0 %) :** Chacun des `22` outils porte à la fois des `annotations` MCP (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) et un bloc `execution`. Ensemble, ces deux clés de métadonnées hors paramètres ajoutent `1 591` tokens — soit un quart de toute la taxe au Tour 1 du serveur.
3. **Schémas d'abonnement imbriqués et énumérations d'état (`Deep schemas`, `Redundant enums`) :** `update_subscription` atteint la profondeur d'imbrication JSON `6` (`items.items.properties.id.type`) et embarque une énumération `proration_behavior` à 4 valeurs ; `list_subscriptions` intègre une énumération `status` à 8 valeurs ; et `search_stripe_documentation` embarque une énumération de catégories à 8 valeurs.

### Top 5 des outils les plus lourds dans `@stripe/mcp@0.2.5`

| Nom de l'outil | Tokens bruts | Tokens minifiés | Facteur principal de gonflement du schéma |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | Prose d'arguments dupliquée (`665` + `643` chars) + validation remise/devise |
| `update_subscription` | `599` | `239` | Docstring supérieure de `885` chars + tableau `items` profondeur 6 + enum `proration_behavior` |
| `update_dispute` | `570` | `268` | Docstring supérieure de `683` chars + paramètres de preuves + `annotations` |
| `list_subscriptions` | `366` | `201` | Énumération `status` d'abonnement à 8 valeurs + descriptions de filtres `customer`/`price` |
| `list_disputes` | `323` | `159` | Prose curseur/limite de pagination + métadonnées de filtre `charge`/`payment_intent` |

Parce que `2 970` tokens résident dans `inputSchema` tandis que `3 387` tokens se trouvent dans des docstrings dupliquées et des métadonnées `annotations`/`execution`, le minificateur sans perte de `hardfence` (`minify_tool_schema()`) réduit `@stripe/mcp` de **52,3 %** (`6 357` → `3 031` tokens) avant même toute découverte paresseuse. Le repliement derrière `mcp-diet` abaisse l'empreinte permanente au Tour 1 à **387 tokens/tour** (**-93,9 %**), et maintient ce plafond fixe à `387` tokens même lorsqu'il est co-monté avec des serveurs CRM ou d'automatisation lourds comme [HubSpot MCP](./hubspot.md) ou [n8n MCP](./n8n.md).

---

## Risque de coût en couche 2 : effet boule de neige des objets Stripe dans `tools/call`

Même si `6 357` tokens de schéma en couche 1 restent modestes face à des serveurs monolithiques comme [Home Assistant MCP](./home-assistant.md) (`88 301` tokens), le **gonflement des réponses en couche 2 (`tools/call`)** alourdit rapidement les sessions de facturation :

- **Objets JSON Stripe profondément imbriqués (`list_invoices`, `list_payment_intents`, `list_subscriptions`, `list_customers`, `list_disputes`) :** Les charges utiles de l'API Stripe sont notoirement larges et imbriquées. Chaque objet facture inclut les blocs `lines.data[]`, `payment_settings`, `automatic_tax`, `status_transitions`, `customer_address` et `metadata`. Demander ne serait-ce que `limit: 10` sur `list_invoices` ou `list_payment_intents` renvoie régulièrement **16KB à 40KB+** de JSON répétitif, ensuite rejoué à chaque tour dans l'historique de conversation.
- **Recherche documentaire sans borne (`search_stripe_documentation`) :** L'outil de consultation de la documentation n'expose **aucun paramètre `limit`** dans son `inputSchema` — des requêtes larges (`"Stripe webhook signature verification"` ou `"Subscription proration"`) peuvent donc injecter plusieurs blocs de documentation de plusieurs kilo-octets directement dans la transcription.
- **Expirations TTL du cache de prompt :** Lors du débogage de facturation ou de support, les ingénieurs font souvent des pauses de 5 minutes et plus pour inspecter le tableau de bord Stripe ou tester des webhooks en local, invalidant les caches de prompt fournisseur et refacturant en plein tout le préfixe `tools/list` et le JSON `tools/call` rejoué.

### Mesures pratiques d'atténuation en couche 2 pour Stripe MCP

1. **Resserrer `limit` et préfiltrer par identifiant :** Passez toujours `limit: 5` à `limit: 10` sur `list_invoices`, `list_payment_intents` et `list_subscriptions`, et filtrez par `customer`, `payment_intent` ou `status` avant de lister.
2. **Contraindre les requêtes documentaires :** Gardez les chaînes `question` de `search_stripe_documentation` étroites et ciblées sur un seul objet API ou code d'erreur.
3. **Plafonner ou compresser structurellement les listes en masse :** Associez le repliement de couche 1 au garde-fou déterministe de troncature `>16KB` de `hardfence` (empêchant les extractions accidentelles de 50 factures) ou empilez **Terse** lors de l'audit de listes tabulaires d'objets Stripe où la conservation sans perte de chaque ligne de facturation importe.
4. **Tenir compte du transport v0.2.5 vs v0.3.x :** Si vous figez `@stripe/mcp@0.2.5 --tools=all` (ou `--tools=invoices.read,customers.read`) en `stdio` local, tout proxy `stdio` (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, `Terse`) fonctionne directement. Si vous migrez vers l'endpoint hébergé `https://mcp.stripe.com` (`@stripe/mcp@0.3.x`+), il faut un proxy compatible HTTP/OAuth (`mcp-compressor`, `mcpproxy-go`, `MetaMCP`) ou `defer_loading` natif d'Anthropic.

---

## Comparatif de 6 outils de réduction de tokens MCP pour les flux Stripe

| Outil | Cible principale | Clients supportés | Économies mesurées / rapportées | Exécution et installation | Point fort distinctif |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Couche 1 : Schémas | Claude API & Claude Code uniquement | ~85 % de réduction initiale | Intégré (`defer_loading: true`), 0 processus en plus | Zéro intergiciel local ; fonctionne proprement avec `https://mcp.stripe.com` dans Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Couche 1 : Schémas | Tout client MCP | 70 %–97 % de réduction initiale | Cœur Rust ; CLI Python / TS / Rust + OAuth/HTTP | Relie `@stripe/mcp@0.2.5` (`stdio`) et `https://mcp.stripe.com` hébergé (`HTTP` + OAuth) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Couche 1 : Schémas + Sécurité | Tout client MCP | Forte réduction initiale via BM25 | Démon local Go compilé + Web UI | Quarantaine TPA & contrôles SARIF lorsqu'on mêle MCP de paiement et MCP tiers |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Couche 1 : Isolation des serveurs | Tout client MCP | Dépend du découpage d'espace | Node.js + Docker Compose + Web GUI | Isole les espaces `"Billing Ops"` des espaces de code quotidiens sans éditer de JSON |
| **[Terse](https://github.com/inth3shadows/terse)** | Couche 2 : Réponses d'outils | Tout client MCP `stdio` | 40 %–80 %+ sur JSON verbeux (59,1 % API GitHub) | Proxy transparent Python `terse-mcp` | Déduplication sans perte `__terse_table__` / `__terse_dict__` sur tableaux `list_invoices` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(auteur)* | Couche 1 + plafond `>16KB` + Audit | Tout client MCP `stdio` | **93,9 %** sur Stripe (`6 357 → 387`) ; **99,6 %** sur base 5 serveurs (`193` outils, `99 331 → 387`) | Python 3.11+ stdlib pur, 0 dépendance externe | Proxy BM25 hors ligne sans dépendance (`mcp-diet`) + autopsie `token-autopsy` & plafond `>16KB` |

### Compromis architecturaux honnêtes pour `hardfence` avec Stripe

- **`stdio` local uniquement (`@stripe/mcp@0.2.5` ou ponts `stdio` locaux) :** `hardfence mcp-diet` ne fournit ni Web UI ni proxy Streamable HTTP / OAuth distant pour le service hébergé `https://mcp.stripe.com` (`0.3.x`). Si votre équipe exige OAuth distant sur Streamable HTTP, utilisez plutôt **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`**.
- **Exécution Python `3.11+` et troncature stricte `16KB` :** Exige Python `3.11+` localement et applique un plafond de réponse strict `>16KB` avec indications de pagination plutôt qu'une sérialisation JSON structurelle sans perte à la **Terse**. Pour des flux devant extraire intacts des tableaux `list_invoices` multi-pages, empilez **Terse** ou resserrez `limit`.

---

## Auto-audit en 60 secondes et plan de configuration

Vérifiez si le schéma de `6 357` tokens de Stripe ou des factures volumineuses de couche 2 expliquent votre consommation avant de choisir un intergiciel :

```bash
# 1. Mesurer le poids exact du schéma au Tour 1 dans votre config MCP locale (hors ligne, 0 appel réseau)
uvx hardfence mcp-audit

# 2. Inspecter les 7 derniers jours (effondrements de cache prompt & grosses réponses d'outils)
uvx hardfence autopsy --days 7
```

- **Lorsque Stripe tourne seul en `@stripe/mcp@0.2.5` :** Réduire `--tools=all` (`22` outils, `6 357` tok) aux seuls droits en lecture seule ou replier via `mcp-diet` ramène la surcharge du Tour 1 à **387 tokens**.
- **Lorsque Stripe est co-monté avec des serveurs e-commerce et CRM :** Regroupez `@stripe/mcp@0.2.5`, [Shopify Dev MCP](./shopify.md) (`7 459` tok) et [HubSpot MCP](./hubspot.md) (`11 753` tok) derrière une seule enveloppe `mcp-diet` afin que le pool combiné de `25 569` tokens s'effondre à **387 tokens/tour**.

---

## Foire aux questions (FAQ)

### 1. Pourquoi `@stripe/mcp@0.2.5` consomme-t-il 6 357 tokens pour seulement 22 outils ?
Deux motifs évitables gonflent sa charge `tools/list` : chaque outil répète la documentation de ses paramètres à la fois dans la `description` de premier niveau et dans `inputSchema.properties[*].description` (`1 796` + `2 970` tokens), et les `22` outils attachent tous des blocs `annotations` et `execution` (`1 591` tokens de métadonnées pures).

### 2. Qu'est-ce qui a changé entre `@stripe/mcp@0.2.5` et `@stripe/mcp@0.3.x` ?
`@stripe/mcp@0.2.5` est la dernière version locale `stdio` embarquant les schémas d'outils (`22` outils sous `--tools=all`). Dans `@stripe/mcp@0.3.x`, Stripe a déplacé les définitions d'outils côté serveur vers l'endpoint distant hébergé `https://mcp.stripe.com` ; les proxys `stdio` locaux comme `hardfence mcp-diet` s'appliquent donc aux installations figées en `@stripe/mcp@0.2.5`, tandis que les connexions OAuth distantes conviennent à Atlassian `mcp-compressor`, `mcpproxy-go` ou Anthropic `defer_loading`.

### 3. Replier `@stripe/mcp` derrière `mcp-diet` fait-il économiser si je n'utilise que Stripe ?
Oui — sur `@stripe/mcp@0.2.5 --tools=all`, le repliement réduit le coût du schéma au Tour 1 de `6 357` tokens à `387` tokens (**-93,9 %**). Les économies deviennent encore plus fortes dès que Stripe partage un profil `.mcp.json` avec des serveurs comme [Shopify Dev MCP](./shopify.md) ou [WordPress MCP](./wordpress.md), où le micro-noyau à `387` tokens est amorti sur l'ensemble des serveurs montés.

### 4. Pourquoi `list_invoices` et `list_payment_intents` font-ils encore grimper le contexte après le repliement des schémas ?
Parce que le repliement de couche 1 ne supprime que les schémas initiaux `tools/list`. Un seul appel `list_invoices` renvoyant 10 à 20 objets facture complets injecte des JSON profondément imbriqués (`lines.data`, `tax`, `payment_method_details`) dans l'historique de conversation, où ils sont rejoués à chaque tour suivant. Passez `limit: 5`, filtrez par `customer` et associez le garde-fou `16KB` de `hardfence` ou la compression sans perte **Terse**.

---

## Benchmarks associés et navigation

- [Index des benchmarks (Français)](../index.md)
- [Tableau maître comparatif des 50 outils MCP](../roundups/50-mcp-token-benchmark.md)
- [Synthèse MCP Bases de données, Connaissances et Bureautique/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Outils pairs : [Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
