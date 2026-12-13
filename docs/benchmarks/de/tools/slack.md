# Slack MCP (`korotovsky/slack-mcp-server`) Token-Benchmark: 5.744 Tokens pro Runde & 6 Optimierungstools im Vergleich

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [简体中文](../../zh-CN/tools/slack.md) | [Deutscher Benchmark-Index](../index.md) | [50-Tool-Gesamttabelle](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Werte lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Die direkte Anbindung eines Coding- oder Operations-Agenten an Slack über `korotovsky/slack-mcp-server` verwandelt den Chat-Verlauf in abfragbaren Engineering-Kontext: Incident-Threads sichten, ungelesene Erwähnungen kanalübergreifend prüfen, Benutzer-IDs auflösen und Status-Updates posten, ohne Claude Code, Cursor, Codex CLI oder Antigravity zu verlassen.

Mit **5.744 rohen Tokens pro Runde** über **22 Tools** wirkt Slack MCP neben 40k-Token-IDE- oder Smart-Home-Servern moderat. Kombiniert man es jedoch mit Jira, GitHub, Chrome DevTools oder CRM-Konnektoren, summieren sich diese 5.744 Vorab-Schema-Tokens dennoch bei jedem Kaltstart und Cache-Miss – und die **Layer-2-Nutzlasten (`tools/call`)** aus Nachrichtensuchen und Anhängen können ein Kontextfenster innerhalb von drei Aufrufen sprengen.

---

## Datenquelle & Basismetriken

| Metrik | Wert | Hinweise |
| :--- | :--- | :--- |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Aus Quelldefinitionen extrahiert, ohne aktive Slack-Workspace-Tokens |
| **Upstream-Ziel** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524` (`pkg/server/server.go`) |
| **Exponierte Tools** | **22** | Kanäle, Konversationen, Reaktionen, Benutzergruppen, gespeicherte Elemente, Anhänge |
| **Rohe Schema-Kosten (Runde 1)** | **5.744 Tokens pro Runde** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Durchschnitt Tokens pro Tool** | **261 Tokens pro Tool** | Getrieben durch Erklärtext auf Parameterebene statt tiefer JSON-Verschachtelung |
| **Minimierte Schema-Kosten** | **3.693 Tokens pro Runde** | `-35,7 %` durch tiefengestaffelte Beschreibungskürzung |
| **Gefaltete Kosten (`hardfence mcp-diet`)** | **387 Tokens pro Runde** | **93,3 % Reduktion** (`mcp_discover` + `mcp_invoke`-Mikrokernel) |
| **Bloat-Klassifikation** | `Verbose prose` | `inputSchema` beansprucht `4.224` Tokens (`73,5 %` des Gesamtwerts) |

---

## Layer-1-Anatomie: Warum `korotovsky/slack-mcp-server` 5.744 Tokens kostet

Im Gegensatz zu OpenAPI-generierten Enterprise-MCP-Servern, die durch 15-stufige JSON-Verschachtelung oder Dutzende Enum-Listen explodieren, besitzt `korotovsky/slack-mcp-server` **null Enums**, **null `anyOf`-Unions**, **null MCP-`annotations`** und eine maximale `inputSchema`-Tiefe von lediglich **3** über **78 Eigenschaften** hinweg (mit 24 `default`-Werten).

Stattdessen stammen die Layer-1-Kosten von Slack MCP fast vollständig aus **Anweisungstexten auf Parameterebene innerhalb von `inputSchema`**:

- Oberste Tool-`description`-Felder summieren sich auf **1.110 Tokens** (~50 Tokens pro Tool) und fallen damit vergleichsweise knapp aus.
- Parameterbeschreibungen innerhalb von `inputSchema` treiben den Schema-Block auf **4.224 Tokens (73,5 % des gesamten Servers)**.
- Ein einziges Tool, `conversations_search_messages`, bettet **1.920 Zeichen Schema-Beschreibungstext** über 12 Filterparameter ein (`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor` und `limit`) und erklärt Kanalpräfixe (`#general`), DM-Auflösung sowie das `YYYY-MM-DD`-Datumsformat inline.

### Die 5 schwersten Tools in `korotovsky/slack-mcp-server`

| Rang | Tool-Name | Rohe Tokens | Minimierte Tokens | Primärer Schema-Treiber |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 Such-/Filter-Properties mit 1.920 Zeichen Syntaxbeispielen |
| 2 | `conversations_unreads` | **414** | 257 | Kanalübergreifende Aggregationsfilter (`include_messages`, `max_channels`, `max_messages_per_channel`) |
| 3 | `conversations_add_message` | **402** | 234 | Kanal-/Thread-Adressierung, `payload` und Markdown-/Text-Regeln für `content_type` |
| 4 | `conversations_replies` | **390** | 246 | Thread-Zeitstempel `thread_ts`, `cursor` und Bereichs-Paginierungssemantik |
| 5 | `channels_list` | **371** | 198 | Kommagetrenntes Format für `channel_types` sowie Sortier-/Cursor-Regeln |

Während reine Schema-Minimierung lediglich `5.744 → 3.693` Tokens (`-35,7 %`) einspart, indem Parameterbeschreibungen gekürzt werden, senkt das verzögerte Falten hinter `hardfence mcp-diet` den dauerhaften Turn-1-Fußabdruck auf **387 Tokens pro Runde (-93,3 %)**.

---

## Layer-2-Risiken: Wo Slack mitten in der Sitzung wirklich Kontext verbrennt

Obwohl 5.744 Tokens isoliert beherrschbar wirken, erzeugen Slack-Konversationen erheblichen **Layer-2-Antwort-Bloat (`tools/call`)**, weil Chat-Protokolle wortreich, repetitiv und oft unbegrenzt sind:

1. **Kanalübergreifende Ungelesen-Abfragen (`conversations_unreads`):** Ist `include_messages` in einem aktiven Firmen-Workspace zusammen mit großzügigen Werten für `max_channels` und `max_messages_per_channel` aktiviert, liefert ein einziger Aufruf verschachtelte Arrays voller Nachrichtenobjekte mit wiederholten `user_id`-, `username`-, `channel`-, `ts`-, `thread_ts`- und Block-Kit-Metadaten.
2. **Thread- und Verlaufs-Dumps (`conversations_search_messages`, `conversations_history`, `conversations_replies`):** Incident-Kanäle und CI-Alarm-Bots erzeugen lange JSON-Anhänge, Stack-Traces und mehrteilige Antworten. Jede `tools/call`-Ausgabe bleibt im Transkript und wird bis zur Komprimierung in jeder Folgerunde mitbezahlt.
3. **Unbegrenzte Anhangsabrufe (`attachment_get_data`):** Die Prüfung des extrahierten Schemas zeigt, dass `attachment_get_data` **keinerlei Paginierungs- oder Byte-/Größenlimit-Parameter** in seinem `inputSchema` bereitstellt – eine große hochgeladene Logdatei oder ein CSV-Auszug per Anhangs-ID kann somit Dutzende Kilobyte direkt in den Modellkontext kippen.

### Praxisregeln für saubere Slack-Nutzung

- **Suchen eng eingrenzen:** Kombinieren Sie bei `conversations_search_messages` und `conversations_history` immer `filter_in_channel`, `filter_date_after` und ein kleines `limit` (z. B. `10`–`20`), und blättern Sie nur bei Bedarf über `cursor` weiter.
- **`conversations_unreads` deckeln:** Belassen Sie `include_messages=false` für die erste Triage oder setzen Sie strikte Grenzen für `max_channels` und `max_messages_per_channel`.
- **Anhangs-Lesezugriffe absichern:** Vermeiden Sie blinde Aufrufe von `attachment_get_data` ohne Kenntnis der Dateigröße und erzwingen Sie eine `16KB`-Antwortgrenze über eine Proxy-Schranke oder einen Layer-2-Serialisierer.

---

## 6 MCP-Lösungen zur Token-Reduzierung im Vergleich

Ob Slack MCP zusammen mit schweren Engineering-Servern läuft (in einer 5-Server-Workstation-Basis mit **193 Tools = 99.331 Tokens pro Runde** reduziert das Falten die Vorab-Schemas auf **387 Tokens pro Runde**, eine Einsparung von **99,6 %**) oder mit CRM-/Workspace-Brücken gekoppelt wird – sechs reale Lösungen greifen an unterschiedlichen Schichten an:

| Lösung | Primäres Ziel | Client-Unterstützung | Gemessene / dokumentierte Ersparnis | Laufzeit & Einrichtung | Herausragende Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: Schemas | Nur Anthropic API & Claude Code | ~85 % geringerer Vorab-Schema-Bedarf | Serverseitig integriert (`defer_loading: true`), 0 Proxys | Keine zusätzlichen lokalen Prozesse & stabile Prompt-Cache-Präfixe |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas + optionales Limit | Claude Code, Cursor, Codex, Antigravity | 70 %–97 % weniger Vorab-Schemas | Rust-Kern + Python- / TS- / Rust-CLI | Unterstützt `stdio`, Streamable HTTP, SSE, OAuth und `--shrinkfit` (>20k Zeichen) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion via BM25 | Kompilierter Go-Daemon + Web UI | Tool-Poisoning-Quarantäne (TPA) & SARIF-Sicherheitsscans |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig vom Workspace-Zuschnitt | Node.js + Docker + DB + Web GUI | Visuelle Workspace-Trennung (z. B. Kommunikation vs. Produktions-DB) |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 40 %–80 %+ (59,1 % auf GitHub-API-JSON) | Transparenter Python-`terse-mcp`-Proxy | Verlustfreie `__terse_dict__`-/`__terse_table__`-Kompression für Nachrichten-Arrays |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Layer 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | **93,3 %** bei Slack (`5.744 → 387` Tokens pro Runde) | Reines Python 3.11+ Stdlib, 0 externe Abhängigkeiten | `<0.2ms` BM25-Faltung, `16KB`-Antwortschranke & Offline-Sitzungsforensik |

### Lösungsanalyse & ehrliche Kompromisse

1. **Anthropic Tool Search (`defer_loading`):** Markiert nicht-zentrale MCP-Tools mit `defer_loading: true`, sodass Claude Such- oder Benutzergruppen-Schemas bei Bedarf nachlädt. *Kompromiss:* An Anthropic API und Claude Code gebunden; lässt sich nicht auf Cursor, Codex CLI oder Antigravity übertragen und komprimiert keine Layer-2-Slack-Nachrichten-Arrays.
2. **Atlassian Labs `mcp-compressor`:** Kapselt `korotovsky/slack-mcp-server` hinter `get_tool_schema` + `invoke_tool` mit anpassbarer Kompression und optionaler `--shrinkfit`-Wiederherstellung, sobald `conversations_search_messages` 20.000 Zeichen überschreitet. *Kompromiss:* Kompilierte native Rust-/PyO3-/napi-rs-Abhängigkeit und keine Offline-Sitzungskosten-Forensik.
3. **`mcpproxy-go`:** Betreibt einen Go-Daemon mit BM25-Suche plus **TPA-Quarantäne** – sinnvoll, wenn Slack neben nicht geprüften Community-MCP-Servern läuft, bei denen Nachrichten- oder Docstring-Injection ein Risiko darstellt. *Kompromiss:* Schwererer Daemon-Lebenszyklus für Einzelentwickler und keine verlustfreie Layer-2-JSON-Verdichtung.
4. **MetaMCP:** Ermöglicht Teams die Trennung von „Comms & Support“ (Slack, Gmail, HubSpot) und „Code & Infra“ über Web-GUI-Namespaces. *Kompromiss:* Erfordert Docker/Node.js + Datenbank-Container und führt innerhalb eines aktiven Workspace **keine** automatische BM25-Faltung pro Runde aus.
5. **Terse:** Zielt direkt auf Slacks **Layer-2**-Schmerzpunkt – es dedupliziert wiederholte `channel`-, `user`-, `ts`- und `text`-Schlüssel in JSON-Nutzlasten von `conversations_search_messages` und `conversations_replies` per `__terse_table__`, ohne ein einziges Zeichen zu verlieren. *Kompromiss:* Belässt alle 5.744 Layer-1-Schema-Tokens intakt, sofern es nicht hinter einem Layer-1-Falter gestapelt wird.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Komprimiert Slacks 22 Tools von **5.744 → 387 Tokens pro Runde (-93,3 %)** per reiner Python-Stdlib-BM25-Suche (`<0.2ms`), begrenzt ausufernde `attachment_get_data`- oder Ungelesen-Dumps bei `16KB` (`16.384` Bytes) mit Paginierungshinweisen und diagnostiziert historische Cache-Zusammenbrüche via `token-autopsy`. *Ehrliche Kompromisse:* Derzeit nur `stdio` (keine Web UI und kein entfernter Streamable-HTTP- oder OAuth-Proxy), setzt **Python 3.11+** voraus und erzwingt eine harte `>16KB`-Kürzungsobergrenze statt verlustfreier Strukturserialisierung wie Terse.

---

## 60-Sekunden-Selbst-Audit & Slack-Playbook

Messen Sie Ihren realen MCP-Fußabdruck, bevor Sie Middleware einführen:

```bash
# 1. Vorab-Schema-Gewicht von tools/list über alle lokalen stdio-Server messen (offline)
uvx hardfence mcp-audit

# 2. Letzte 7 Tage der Agent-Transkripte auf Cache-Zusammenbrüche vs. riesige Tool-Antworten prüfen
uvx hardfence autopsy --days 7
```

- **Wenn Slack Ihr einziger MCP-Server ist** (`5.744` Tokens pro Runde) und Ihr Hauptverbrauch durch wiederholte Mehrkanal-Thread-Dumps entsteht, starten Sie mit **Terse** plus strikten `limit`-/`filter_date_after`-Parametern.
- **Wenn Slack neben Notion, HubSpot, Salesforce oder Chrome DevTools läuft**, falten Sie den gesamten Stack hinter **`hardfence mcp-diet`** (oder **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) und lassen Sie die `16KB`-Kürzung aktiv, damit kein einzelner `attachment_get_data`-Aufruf Ihre Sitzung sprengt.

---

## Häufig gestellte Fragen (FAQ)

### 1. Lohnt sich das Falten für 5.744 Tokens bei Slack MCP allein?
Wenn Slack der einzige Server in einem kurzen 5-Runden-Chat ist, bleiben 5.744 Tokens überschaubar. In Multi-Server-Stacks – beispielsweise neben [Feishu / Lark](./feishu-lark.md) (`14.153` Tokens), [Gmail](./gmail.md) (`14.167` Tokens) oder [HubSpot](./hubspot.md) (`11.753` Tokens) – entfernt das Falten von Slack in den gemeinsamen `387`-Token-Mikrokernel von `mcp-diet` dauerhaft 5.357 Tokens Präfix-Overhead pro Runde bei `<0.2ms` BM25-Suchlatenz.

### 2. Warum erreicht `conversations_search_messages` 821 Tokens ganz ohne Enums?
Weil `korotovsky/slack-mcp-server` 1.920 Zeichen Inline-Syntaxbeispiele in seine 12 Filter-Properties (`filter_in_channel`, `filter_date_during`, `filter_users_with` usw.) einbettet. Tiefengestaffelte Minimierung kürzt dies von `821` auf `464` Tokens, während verzögerte Faltung das Schema verbirgt, bis der Agent tatsächlich Slack durchsucht.

### 3. Warum birgt `attachment_get_data` ein Kontext-Explosionsrisiko?
Das extrahierte Schema von `attachment_get_data` enthält keinen Parameter `limit`, `offset` oder `max_bytes`. Der Aufruf für ein großes hochgeladenes Debug-Log oder einen Export schreibt die rohe Nutzlast direkt in das Nachrichtentranskript, wo sie in jeder weiteren Runde erneut übertragen wird.

### 4. Kann ich `hardfence mcp-diet` mit `Terse` für Slack kombinieren?
Ja. Wenn Sie `korotovsky/slack-mcp-server` unterhalb von `mcp-diet` (oder `mcp-compressor`) mit `Terse` umhüllen, sinken die Layer-1-Schemas auf `387` Tokens pro Runde, während repetitive `conversations_history`- und `conversations_replies`-JSON-Arrays unter `16KB` verlustfrei komprimiert werden.

---

## Verwandte Benchmarks

- [Benchmark-Startseite](../index.md)
- [50 MCP-Tools Benchmark-Gesamttabelle](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Übersicht](../roundups/data-office-mcp-token-benchmark.md)
- Verwandte Kommunikations- & CRM-Benchmarks: [Feishu / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
