# Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) Token-Benchmark: 14.153 Tokens pro Runde & 18-stufige OpenAPI-Schema-Analyse

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [简体中文](../../zh-CN/tools/feishu-lark.md) | [Deutscher Benchmark-Index](../index.md) | [50-Tool-Gesamttabelle](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Werte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

ByteDances offizieller Server `@larksuiteoapi/lark-mcp` verbindet KI-Coding- und Operations-Agenten direkt mit Feishu-/Lark-Gruppenchats, Bitable (mehrdimensionalen Tabellen), Docs, Wiki-Knoten, Kontakten sowie Drive-Berechtigungen. Er ist ein Standardbaustein in zweisprachigen Engineering- und Ops-Workflows über Claude Code, Cursor, Codex CLI und Antigravity hinweg.

Da `@larksuiteoapi/lark-mcp` ein kuratiertes **19-Tool-Standardpreset** ausliefert, halten viele Teams die Kontextkosten für gering. Eine direkte lokale `stdio`-Messung des laufenden Servers zeigt ein anderes Bild: Selbst das schlanke **19-Tool-Preset** verbraucht **14.153 Tokens pro Runde** (durchschnittlich **745 Tokens pro Tool**), getrieben durch **18-stufig verschachtelte** OpenAPI-`inputSchema`-Bäume. Das Aktivieren des vollständigen OpenAPI-Katalogs über `-t preset.all` sprengt die Marke von **100+ Tools** und über ~75.000 Tokens pro Runde.

---

## Datenquelle & Basismetriken

| Metrik | Wert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** | Live-`stdio`-`tools/list`-Messung (`mcp_probe.probe_server`) |
| **Upstream-Ziel** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **Exponierte Tools** | **19** *(Standard-Preset)* | Wächst unter `-t preset.all` / eigenen OpenAPI-Flags auf **100+ Tools** |
| **Rohe Schema-Kosten (Runde 1)** | **14.153 Tokens pro Runde** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Durchschnitt Tokens pro Tool** | **745 Tokens pro Tool** | Höchste Schema-Dichte unter den IM-/Workspace-Servern dieser Serie |
| **Minimierte Schema-Kosten** | **6.190 Tokens pro Runde** | `-56,3 %` nach tiefengestaffelter Beschreibungs- & Metadaten-Kürzung |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens pro Runde** | **97,3 % Reduktion** (`mcp_discover` + `mcp_invoke`-Mikrokernel) |
| **Bloat-Klassifikation** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema` allein = `12.830` Tokens (**90,7 %** des Gesamtwerts) |

---

## Layer-1-Anatomie: 18-stufige OpenAPI-Bäume & Enum-Matrizen

Die Inspektion des erfassten 19-Tool-Schemas erklärt, warum `@larksuiteoapi/lark-mcp` im Schnitt 745 Tokens pro Tool belegt, während die obersten `description`-Felder lediglich **701 Tokens** umfassen:

1. **Extreme Dominanz von `inputSchema` (`12.830` von `14.153` Tokens = 90,7 %):** Nahezu jeder Endpunkt bildet den verschachtelten `path` + `params` + `data`-Umschlag der Feishu-OpenAPI ab. Über 19 Tools hinweg packt `inputSchema` **209 Properties**, **31 Enums (135 Enum-Werte)** sowie einen zusätzlichen Metadatenschlüssel `execution` (`Metadata noise`).
2. **JSON-Verschachtelungstiefe 18 (`bitable_v1_appTable_create`):** Mit **2.142 rohen Tokens** verschachtelt `bitable_v1_appTable_create` 43 Properties und 4.152 Zeichen Schema-Beschreibungen bis in Tiefe 18 (`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`).
3. **Enum- und Berechtigungsmatrix-Explosion:** `im_v1_chat_create` (**2.299 rohe Tokens**) bündelt 30 Properties, 9 Enums (19 Werte) und 5.630 Zeichen an verschachtelter Parameterdokumentation; `drive_v1_permissionMember_create` (**1.055 Tokens**) kodiert 5 Enums mit insgesamt 30 Werten (`8` `member_type`-Varianten, `7` `type`-Varianten und Rollen-Enums).
4. **Die `-t preset.all`-Falle:** Während das 19-Tool-Standardpreset bereits 14.153 Tokens pro Runde kostet, schaltet `-t preset.all` über 100 OpenAPI-Endpunkte frei und sprengt sowohl Cursors 40-Tool-Obergrenze als auch ~75k+ Tokens pro Runde.

### Die 5 schwersten Tools in `@larksuiteoapi/lark-mcp` (19-Tool-Preset)

| Rang | Tool-Name | Rohe Tokens | Minimierte Tokens | Primärer Schema-Treiber |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2.299** | 853 | 30 Properties, 9 Enums (19 Werte) und 5.630 Zeichen verschachtelte Parameter-Docs |
| 2 | `bitable_v1_appTable_create` | **2.142** | 782 | **Tiefe-18**-Bitable-Feld-/Auto-Serial-Baum (43 Properties, 4.152 Beschreibungszeichen) |
| 3 | `im_v1_message_create` | **1.262** | 271 | Lange Nachrichten-/Card-Nutzlastregeln innerhalb von `inputSchema` |
| 4 | `bitable_v1_appTableRecord_search` | **1.087** | 561 | **Tiefe-11**-Filter-AST mit 12-Operator-Enum und Sortierbedingungen |
| 5 | `drive_v1_permissionMember_create` | **1.055** | 494 | 5 Berechtigungs-/Mitglieder-Enums (insgesamt 30 Enum-Werte) |

Selbst nachdem aggressive Schema-Minimierung `14.153 → 6.190` Tokens (`-56,3 %`) abträgt, verbrennt der verbleibende OpenAPI-AST immer noch über 6.000 Tokens pro Runde. Das Falten hinter `hardfence mcp-diet` drückt sowohl das 19-Tool-Preset als auch 100+ `-t preset.all`-Konfigurationen auf **387 Tokens pro Runde (-97,3 %)**.

---

## Layer-2-Risiken: Verschachtelte Paginierung & 500-Zeilen-Bitable-Dumps

`@larksuiteoapi/lark-mcp` birgt auch subtile **Layer-2-Bloat-Fallen (`tools/call`)**:

1. **Versteckte Paginierungsparameter (`params.page_size` statt Top-Level-`limit`):** Keines der 10 Lese-/List-Tools bietet Top-Level-Felder wie `limit` oder `page`. Stattdessen steckt die Paginierung tief in `params` oder `data` (`page_size`, `page_token`), und `bitable_v1_appTableRecord_search` erlaubt bis zu **500 Zeilen pro Abfrage**. Ein Aufruf ohne explizite kleine `page_size` und `field_names`-Projektion liefert riesige JSON-Arrays voller Rich-Text-, Personen- und Anhangsobjekte.
2. **Vollständige Dokument- und Chatverlaufs-Dumps:** `docx_v1_document_rawContent` liefert den gesamten Rohtext und die Struktur eines Feishu-Dokuments in einer einzigen Antwort, während `im_v1_message_list` dichte Mehrbenutzer-Karten und Thread-Nutzlasten zurückgibt, die in jeder Folgerunde erneut übertragen werden.

### Praxisregeln für saubere Feishu-/Lark-Nutzung

- **Bitable-Projektionen eng binden:** Geben Sie bei `bitable_v1_appTableRecord_search` stets `params.page_size` (z. B. `20`–`50`) und `data.field_names` sowie enge `filter`-Bedingungen an.
- **Nachrichten und Wiki-Suchen paginieren:** Übergeben Sie `im_v1_message_list` explizite `page_size`- sowie `start_time`-/`end_time`-Fenster, statt ganze Gruppenverläufe zu scannen.
- **Rohe Dokumentabrufe deckeln:** Sichern Sie `docx_v1_document_rawContent` hinter einer `16KB`-Antwortkürzung, damit mehrtausendwörtige Spezifikationen den aktiven Kontext nicht fluten.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

Sowohl auf schweren Workstations (wo ein 5-Server-Stack mit **193 Tools = 99.331 Tokens pro Runde** auf **387 Tokens pro Runde**, **-99,6 %**, gefaltet wird) als auch in zweisprachigen Lark-/Feishu-Setups greifen sechs reale Lösungen Layer 1 und Layer 2 unterschiedlich an:

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / dokumentierte Ersparnis | Laufzeit & Einrichtung | Herausragende Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Nur Anthropic API & Claude Code | ~85 % geringerer Vorab-Schema-Bedarf | Integriert (`defer_loading: true`), 0 Zusatzproxys | Keine lokale Proxy-Einrichtung innerhalb von Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + optionales Limit | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % weniger Vorab-Schemas | Rust-Kern + Python- / TS- / Rust-CLI | Unterstützt `stdio`, Streamable HTTP, OAuth und `--shrinkfit` (>20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion via BM25 | Kompilierter Go-Daemon + Web UI | Umgeht 40/128-Tool-Limits mit TPA-Quarantäne & SARIF-Prüfungen |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Zuschnitt | Node.js + Docker + DB + Web GUI | Klare visuelle Trennung zwischen Lark Ops und Coding-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ (59,1 % auf GitHub-API-JSON) | Transparenter Python-`terse-mcp`-Proxy | Verlustfreie `__terse_table__`-Serialisierung für 500-Zeilen-Bitable-JSON |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **97,3 %** auf Lark-Preset (`14.153 → 387` Tokens pro Runde) | Reines Python 3.11+ Stdlib, 0 externe Abhängigkeiten | `<0.2ms` BM25-Faltung über 19 oder 100+ OpenAPI-Tools + `16KB`-Limit |

### Lösungsanalyse & ehrliche Kompromisse

1. **Anthropic Tool Search (`defer_loading`):** Lässt Claude Code `bitable_*`- und `drive_*`-Schemas bei Bedarf nachladen und spart ~85 % Vorab-Overhead. *Kompromiss:* Ausschließlich an Claude / Anthropic API gebunden; funktioniert nicht in Cursor oder Codex CLI und belässt `docx_v1_document_rawContent`-Antworten unkomprimiert.
2. **Atlassian Labs `mcp-compressor`:** Hervorragende Wahl, wenn Sie `@larksuiteoapi/lark-mcp` über Streamable HTTP bereitstellen oder `--shrinkfit` (>20k Zeichen) für große Bitable-Abfragen brauchen. *Kompromiss:* Basiert auf kompilierten nativen Bindings und bietet keine Offline-Sitzungskosten-Forensik.
3. **`mcpproxy-go`:** Unverzichtbar, wenn Sie einen zentralen Go-Daemon mit **TPA-Quarantäne** und BM25-Abruf über 100+ `-t preset.all`-Endpunkte hinweg wünschen. *Kompromiss:* Daemon-Betrieb und Quarantäne-Freigaben bedeuten Zusatzaufwand für Einzelnutzer, und Layer-2-Bitable-JSON-Schlüssel werden nicht dedupliziert.
4. **MetaMCP:** Trennt „Feishu Ops“ von „Backend Dev“ über Web-GUI-Namespaces. *Kompromiss:* Erfordert Docker/Node.js + Datenbank und führt innerhalb eines aktiven Lark-Workspace **keine** BM25-Faltung pro Runde durch (alle 14.153 Preset-Tokens werden weiterhin gemeinsam geladen).
5. **Terse:** Idealer **Layer-2**-Begleiter, wenn `bitable_v1_appTableRecord_search` oder `im_v1_message_list` gleichförmige JSON-Objekt-Arrays zurückgibt – es komprimiert Schlüssel und Strukturen verlustfrei über `__terse_table__`. *Kompromiss:* Belässt alle 14.153 Layer-1-Tokens unangetastet, solange kein Layer-1-Falter vorgeschaltet ist.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Faltet `@larksuiteoapi/lark-mcp` von **14.153 → 387 Tokens pro Runde (-97,3 %)** – und hält exakt dieselbe **387-Token-Obergrenze** selbst bei aktiviertem `-t preset.all` (100+ Tools) –, während es eine `16KB`-Antwortschranke (`16.384` B) und Offline-`token-autopsy`-Diagnose erzwingt. *Ehrliche Kompromisse:* Derzeit nur `stdio` (keine Web UI, kein entfernter Streamable-HTTP- oder OAuth-Proxy), erfordert **Python 3.11+** und kürzt Antworten über `16KB` hart mit Paginierungshinweisen statt verlustfreier Kodierung wie Terse.

---

## 60-Sekunden-Selbst-Audit & Feishu-/Lark-Playbook

Prüfen Sie Ihre lokale Konfiguration offline, bevor Sie Presets umstellen:

```bash
# 1. Reales Turn-1-Schema-Gewicht über lark-mcp und parallel montierte Server messen
uvx hardfence mcp-audit

# 2. Verbrauch der letzten 7 Tage zuordnen (Schema-Cache-Misses vs. Bitable-/Doc-Dumps)
uvx hardfence autopsy --days 7
```

- **Wenn Sie volle `-t preset.all`-Funktionalität (100+ Tools) wünschen, ohne Cursors 40-Tool-Grenze zu sprengen oder ~75k+ Tokens pro Runde zu verbrennen:** Betreiben Sie `@larksuiteoapi/lark-mcp` hinter **`hardfence mcp-diet`** (oder **`mcp-compressor`** / **`mcpproxy-go`**), sodass nur **387 Tokens** resident bleiben.
- **Wenn Sie wiederholt große Bitable-Tabellen abfragen:** Schalten Sie **Terse** unter `mcp-diet` und übergeben Sie explizit `params.page_size` + `data.field_names`.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kostet selbst das 19-Tool-Preset von Feishu / Lark 14.153 Tokens pro Runde?
Weil 90,7 % (`12.830` Tokens) in OpenAPI-generierten `inputSchema`-Bäumen stecken – darunter 18-fach verschachtelte Bitable-Feld-Builder (`bitable_v1_appTable_create` mit `2.142` Tokens), 31 Enums (135 Werte) und `im_v1_chat_create` (`2.299` Tokens). Selbst nach Minimierung bleiben `6.190` Tokens übrig, weshalb verzögerte Faltung deutlich wirksamer ist.

### 2. Was passiert, wenn ich `-t preset.all` bei `@larksuiteoapi/lark-mcp` aktiviere?
Das Aktivieren von `-t preset.all` legt über 100 Feishu-OpenAPI-Endpunkte offen, sprengt Cursors 40-Tool-Limit und erreicht ~75.000+ Tokens pro Runde, sofern kein BM25-Faltungs-Proxy (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) oder Anthropic `defer_loading` vorgeschaltet ist.

### 3. Warum tauchen bei Feishu-Lese-Tools keine Top-Level-`limit`-Filter auf?
In `@larksuiteoapi/lark-mcp` sind Paginierungsparameter (`page_size`, `page_token`) in den Objekten `params` oder `data` verschachtelt statt auf oberster Argumentebene. Agenten, die diese Verschachtelung übersehen, können bei einem einzigen Aufruf von `bitable_v1_appTableRecord_search` versehentlich bis zu 500 Bitable-Datensätze abrufen.

### 4. Wie geht `hardfence` mit großen Dumps von `docx_v1_document_rawContent` um?
`hardfence mcp-diet` erzwingt eine deterministische `16KB`-Antwortkürzung (`16.384` Bytes) mit Paginierungshinweisen und verhindert so, dass mehr-megabyte-große Dokument- oder Chat-Dumps nachfolgende Gesprächsrunden dauerhaft aufblähen.

---

## Verwandte Benchmarks

- [Benchmark-Startseite](../index.md)
- [50 MCP-Tools Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Übersicht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Kommunikations- & Workspace-Benchmarks: [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
