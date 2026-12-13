# Home Assistant MCP Token-Benchmark (`homeassistant-ai/ha-mcp`): 87 Tools, 88.301 Tokens/Runde & 403 `anyOf`-Nullable-Blöcke

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [简体中文](../../zh-CN/tools/home-assistant.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtvergleich](../roundups/50-mcp-token-benchmark.md) | [Daten- & Office-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Alle nachstehenden Alternativen werden fair mit ihren realen Stärken, Einschränkungen und Repository-Links bewertet, und sämtliche lokalen Messwerte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren. Die wichtigsten Grenzen von `hardfence` vorab: aktuell ausschließlich `stdio`-Transport (keine Web UI, kein Remote-HTTP-/OAuth-Proxy), Python `>=3.11` erforderlich und harte `16KB`-Antwortkürzung statt verlustfreier Kompression.

`homeassistant-ai/ha-mcp` besitzt das **mit Abstand größte Schema in Kategorie 3 und Kategorie 4** – und belegt **Platz 2 über unseren gesamten 50-Tool-Benchmark**. In einer **Öffentlichen Repository-Schema-Extraktion** des Standardkatalogs (`ENABLE_TOOL_SEARCH=false`) registriert `ha-mcp` **87 Tools** mit insgesamt **88.301 Tokens pro Runde** (im Schnitt **1.015** Tokens pro Tool).

Allein dieser eine Server belegt **44 % eines üblichen 200.000-Token-Kontextfensters bereits in Runde 1**, noch bevor eine einzige Smart-Home-Entität abgefragt wurde – und übertrifft Cursors 40-Tool-Obergrenze um mehr als das Doppelte. Bemerkenswerterweise haben die Maintainer von `ha-mcp` dieses Volumen erkannt und einen nativen Modus `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) ergänzt; gleichzeitig drückt das Vorschalten von `hardfence mcp-diet` um `ha-mcp` (zusammen mit weiteren `stdio`-MCP-Servern) die gesamte Grundlast in Runde 1 auf **387 Tokens pro Runde** (**-99,6 %**).

---

## Datenquelle & quantitative Zusammenfassung

| Kennzahl | Extrahierter Wert | Beleg & Methodische Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Statische Extraktion des vollständigen FastMCP-Katalogs (Standard `ENABLE_TOOL_SEARCH=false`) |
| **Ziel-Repository** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp` (`commit 8a94fece772e99be34ad539462a459c8659f5d7e`, `src/ha_mcp/tools/*.py` + `server.py`) |
| **Bereitgestellte Tools** | `87` | Domänenübergreifende Automation, Backups, Logs, Apps, Integrationen & Entitätssteuerung |
| **Roh-Schema-Tokens am Start** | `88.301` Tokens/Runde | `38.960` Top-Level-`description` (44,1 %) + `46.645` `inputSchema` (52,8 %) |
| **Durchschnitt pro Tool** | `1.015` Tokens | Größtes Gesamt-Schema in Kategorie 3/4 (`88.301`) und Platz 2 unter allen 50 Benchmark-Tools |
| **Minimierte Schema-Tokens** | `30.336` Tokens/Runde | `-65,6 %` über `minify_tool_schema()`, doch `30.336` übertrifft immer noch ganze Tool-Stacks |
| **Gefaltete Tokens (`mcp-diet`)** | **`387`** Tokens/Runde | **99,6 % Reduktion** über den `mcp_discover` + `mcp_invoke` Mikro-Kernel |
| **Primäre Bloat-Treiber** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `403` Pydantic-`T \| None`-`anyOf`-Blöcke + monolithische Multi-Kilobyte-Docstrings |

---

## Warum `homeassistant-ai/ha-mcp` 88.301 Tokens erreicht (Ebene-1-Analyse)

Ein Blick in `src/ha_mcp/tools/*.py` zeigt drei sich verstärkende strukturelle Ursachen für die `88.301`-Token-Rechnung in Runde 1:

1. **Monolithische Multi-Modus-Docstrings (`38.960` Top-Level-Tokens = 44,1 %):** Statt kleine Aktionen in schlanke Einzeltools aufzuteilen, bündelt `ha-mcp` umfangreiche Aktionsmatrizen in einem einzigen Docstring. Allein `ha_manage_backup` erreicht **`4.208` Roh-Tokens** durch einen **10.176 Zeichen (`2.795` Tokens) langen Top-Level-Docstring**, der 3 Scopes × 9 Backup-Aktionen erklärt. Ebenso bettet `ha_config_set_helper` `4.136` Zeichen, `ha_set_integration` `4.018` Zeichen und `ha_search` `3.457` Zeichen in die oberste Beschreibung ein.
2. **403 FastMCP/Pydantic-`T | None`-Nullable-`anyOf`-Wrapper (`46.645` `inputSchema`-Tokens):** Über `635` Eigenschaften (`max depth 9`, `41` Enums mit insgesamt `154` Werten, `167` `default`-Werten) erzeugt Pythons `Optional[...]`-Typisierung **`411` `anyOf`-Blöcke – davon `403` als ausführlicher `anyOf: [..., {"type": "null"}]`-Boilerplate**. Gepaart mit riesigen Parameter-Docstrings (`ha_manage_app` trägt `8.670` Zeichen an Parameterbeschreibungen, `ha_get_logs` `7.367` Zeichen und `ha_get_integration` `5.811` Zeichen) senkt selbst **`minify_tool_schema()` `ha-mcp` nur auf `30.336` Tokens**.
3. **Natives `ENABLE_TOOL_SEARCH=true` vs. Server-übergreifende Faltung:** `ha-mcp` liefert ein zuschaltbares Flag `ENABLE_TOOL_SEARCH=true` (`/catalog/search`), um genau diesen 88.301-Token-Katalog abzufangen. Allerdings gilt `ENABLE_TOOL_SEARCH=true` nur innerhalb von `ha-mcp` – betreibt Ihr Smart-Home- oder Homelab-Agent zusätzlich GitHub, PostgreSQL, Obsidian oder Playwright, bündelt externes Falten (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` oder `defer_loading`) sämtliche Server hinter einer gemeinsamen Discovery-Schicht (`387` Tokens gesamt).

### Die 5 schwersten Tools in `homeassistant-ai/ha-mcp`

| Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer Schema-Bloat-Treiber |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4.208` | `1.021` | `10.176`-Zeichen-Docstring (`2.795` Tokens) für 3 Scopes × 9 Backup-Aktionen |
| `ha_manage_app` | `3.585` | `1.175` | Tiefe `9`, `30` Felder, `23` `anyOf`-Unions, `8.670` Zeichen Parameterprosa |
| `ha_get_logs` | `3.146` | `1.017` | `7.367` Zeichen Parameterprosa über System-/Core-/Supervisor-/Addon-Logs |
| `ha_get_integration` | `3.054` | `1.133` | `5.811` Zeichen Parameterbeschreibungen + Diagnose-Kürzungs-/Filterflags |
| `ha_set_integration` | `2.706` | `842` | `4.018`-Zeichen-Docstring + verschachtelte Integrations-Config-Flow-Argumente |

---

## Ebene-2-Kostenrisiko: 500–2.000 Entitätszustände & unbegrenzte Lese-Tools

Selbst wenn `ENABLE_TOOL_SEARCH=true` oder `mcp-diet` die Ebene 1 von `88.301` auf `387` Tokens drückt, kann **Ebene 2 (`tools/call`-Antwortexplosion)** ein Kontextfenster auf einer produktiven Home-Assistant-Instanz innerhalb von zwei Runden sprengen:

- **Riesige Entitätskataloge (`ha_get_overview`, `ha_get_state`, `ha_get_history`, `ha_get_logs`, `ha_get_automation_traces`):** Produktive Home-Assistant-Haushalte verwalten typischerweise **500 bis über 2.000 Entitäten** (Zigbee-Sensoren, Lampen, Stromzähler, Wetter-Entitäten, Mediaplayer). Ein Aufruf von `ha_get_overview`, ein ungefiltertes `ha_get_state` oder ein unbegrenztes `ha_get_history` / `ha_get_logs` injiziert Dutzende Kilobyte an Attributen, ISO-Zeitstempeln und Automations-Trace-Bäumen – und `ha_get_camera_image` / `ha_get_dashboard_screenshot` können zudem große Binär-/Bild-Payloads anhängen.
- **14 Lese-Tools ohne `limit`-/`offset`-Parameter:** Tools wie `ha_get_app`, `ha_config_get_automation`, `ha_config_get_dashboard`, `ha_config_get_script`, `ha_get_entity`, `ha_list_files`, `ha_config_get_yaml` und `ha_get_zone` enthalten keinerlei Paginierungsgrenzen in ihren Schemas und geben vollständige YAML-/JSON-Konfigurationen ungekürzt zurück.

### Praktische Ebene-2-Schutzmaßnahmen mit `ha-mcp` + Proxy-Kontrollen

1. **Konsequent die eingebauten Kompakt-/Summary-Flags von `ha-mcp` nutzen:** Übergeben Sie `ha_get_logs(source="system", compact=true, limit=20)`, `ha_get_history(summary=true, limit=50, fields=...)` und `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)` statt der vollständigen Standardausgaben.
2. **Vor dem Lesen von Entitäten eng suchen:** Nutzen Sie gezielte `ha_search`-Abfragen nach Domäne oder Bereich, statt in jeder Sitzungsrunde `ha_get_overview` abzurufen.
3. **`ENABLE_TOOL_SEARCH=true` aktivieren oder mit `mcp-diet` kapseln:** Betreiben Sie niemals die Standardkonfiguration `ENABLE_TOOL_SEARCH=false` direkt am LLM (`88.301` Tokens/Runde). Das Vorschalten von `hardfence mcp-diet` senkt Runde 1 auf **387 Tokens** (**-99,6 %**) und setzt eine harte `>16KB`-Kürzungsleitplanke gegen ausufernde `ha_get_history`- / `ha_get_logs`-Dumps (stapeln Sie **Terse** darunter, falls Sie komplette Entitätstabellen über `16KB` verlustfrei komprimieren müssen).

---

## 6 MCP-Token-Reduktionstools für Home-Assistant-Workflows im Vergleich

| Tool | Primäres Ziel | Client-Unterstützung | Gemessene / berichtete Einsparung | Laufzeit & Setup | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Ebene 1: Schemas | Nur Claude API & Claude Code | ~85 % Reduktion am Start | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Keine lokale Middleware bei reiner Claude-Code-Nutzung für HA-YAML/Automationen |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Ebene 1: Schemas | Jeder MCP-Client | 70 %–97 % Reduktion am Start | Rust-Kern; Python-/TS-/Rust-CLI + HTTP | Unterstützt sowohl lokales `stdio` als auch entfernte Streamable-HTTP-HA-Instanzen (`--shrinkfit` >20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Ebene 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Start-Reduktion per BM25 | Kompilierter lokaler Go-Daemon + Web UI | Umgeht Cursors 40-Tool-Grenze sauber + TPA-Sicherheit & Tool-Freigaben |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Ebene 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Schnitt | Node.js + Docker Compose + Web GUI | Trennt `"Smart Home Ops"` per GUI von Coding-Workspaces (im HA-Workspace bleiben ohne Faltung alle `88.301` Tokens aktiv) |
| **[Terse](https://github.com/inth3shadows/terse)** | Ebene 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ bei ausführlichem JSON (59,1 % GitHub-API) | Python `terse-mcp` als transparenter Proxy | Komprimiert repetitive 500-Entitäten-Status-/Verlaufsarrays; senkt die `88.301` Tokens auf Ebene 1 **nicht** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Ebene 1 + `>16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **99,6 %** bei HA (`88.301 → 387`); **99,6 %** bei 5-Server-Basis (`193` Tools, `99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Deps | Faltet 87 Tools (`88.301` Tokens) auf `387` Tokens + `>16KB`-Limit & Offline-`token-autopsy` |

### Ehrliche architektonische Kompromisse von `hardfence` bei Home Assistant

- **Nur lokales `stdio` (kein Remote-HTTP-/OAuth-Proxy und keine Web UI):** Viele Home-Assistant-Setups laufen auf einem entfernten NAS oder als Home-Assistant-Add-on über HTTP/SSE statt lokalem `stdio`. `hardfence mcp-diet` erfordert Python `3.11+` und umschließt ausschließlich lokale `stdio`-Befehle; für Remote-HTTP-/OAuth-Bridges nutzen Sie **Atlassian `mcp-compressor`**, **`mcpproxy-go`** oder das eingebaute **`ENABLE_TOOL_SEARCH=true` von `ha-mcp`**.
- **Harte `>16KB`-Kürzung statt verlustfreier Entitätsarrays:** `hardfence` schneidet Antworten über `16KB` mit Paginierungshinweisen ab, statt verlustfreie Deduplizierung à la **Terse** über große Zustandstabellen mit Hunderten Entitäten auszuführen.

---

## 60-Sekunden-Selbst-Audit & Konfigurations-Playbook

```bash
# 1. Prüfen, ob ha-mcp mit ENABLE_TOOL_SEARCH=false (88.301 Tokens/Runde) läuft
uvx hardfence mcp-audit

# 2. 7-Tage-Transkripte auf 88.301-Token-Kaltstarts oder übergroße Entitätsverläufe prüfen
uvx hardfence autopsy --days 7
```

- **Homelab-/Smart-Home- + Automations-Stack:** Die Kombination von `homeassistant-ai/ha-mcp` (`88.301` Tokens) mit [n8n MCP](./n8n.md) (`13.530` Tokens) oder [Obsidian MCP](./obsidian.md) (`2.714` Tokens) übersteigt `104.545` Roh-Tokens – hinter `mcp-diet` schrumpft der Start in Runde 1 auf **387 Tokens pro Runde**.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `homeassistant-ai/ha-mcp` 88.301 Tokens pro Runde?
Drei Faktoren summieren sich über seine `87` Tools: riesige Multi-Modus-Docstrings (`38.960` Tokens, angeführt von `ha_manage_backup` mit `4.208` Tokens und `10.176` Zeichen Beschreibung), `635` Eigenschaften über `46.645` `inputSchema`-Tokens sowie **`403` Pydantic-`T | None`-`anyOf`-Wrapper**, die FastMCP automatisch generiert.

### 2. Hat `ha-mcp` nicht bereits `ENABLE_TOOL_SEARCH=true`?
Ja – wenn Sie `ENABLE_TOOL_SEARCH=true` aktivieren, wechselt `ha-mcp` in den `/catalog/search`-Modus, um nicht alle `87` Schemas vorab auszugeben (da der Standard `ENABLE_TOOL_SEARCH=false` ganze `88.301` Tokens kostet). Die native Tool-Suche deckt jedoch nur `ha-mcp` ab; sobald Sie mehrere MCP-Server parallel betreiben, vereint `hardfence mcp-diet`, `mcp-compressor` oder `mcpproxy-go` alle Kataloge unter einem einzigen Discovery-Budget (`387` Tokens bei `mcp-diet`).

### 3. Reicht bloßes Schema-Minimieren bei `homeassistant-ai/ha-mcp` aus?
Nicht annähernd. `minify_tool_schema()` senkt `ha-mcp` zwar um `65,6 %` (`88.301 → 30.336` Tokens), aber `30.336` Tokens über `87` Tools sprengen weiterhin Cursors 40-Tool-Grenze und verschwenden bei jedem Kaltstart über dreißigtausend Tokens. Erst Lazy Folding (`387` Tokens, **-99,6 %**) löst das Problem vollständig.

### 4. Wie verhindere ich, dass `ha_get_state` und `ha_get_logs` den Ebene-2-Kontext überfluten?
Übergeben Sie `compact=true` und `limit=20` bei `ha_get_logs`, `summary=true` plus `fields` bei `ha_get_history`, setzen Sie vor dem Lesen einzelner Entitäten enge `ha_search`-Filter und aktivieren Sie eine `>16KB`-Kürzungsleitplanke (`hardfence mcp-diet`) oder verlustfreie JSON-Kompression (**Terse**).

---

## Verwandte Benchmarks & Navigation

- [Deutscher Benchmark-Index](../index.md)
- [50-MCP-Tools-Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Sammelbericht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Tools: [n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
