**Sprachen:** [English](../../en/tools/linear.md) | [简体中文](../../zh-CN/tools/linear.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Linear MCP Token-Verbrauchs-Benchmark: Warum 198 Tools 77.477 Tokens pro Runde verbrennen & wie man es um 99,5 % senkt

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Die direkte Anbindung eines KI-Coding-Agenten an Linear verwandelt Sprint-Triage, Issue-Zerlegung, Release-Tracking und die Pflege technischer Dokumentation in einen geschlossenen Workflow. Doch sobald Teams den beliebten Server `@tacticlaunch/mcp-linear` in Claude Code, Cursor, Codex CLI oder Antigravity einbinden, stoßen sie sofort auf zwei schmerzhafte Überraschungen: **Jede Gesprächsrunde beginnt mit `77.477` Tokens an statischem `tools/list`-Schema-Overhead**, und Clients mit strengen Tool-Obergrenzen — wie Cursors `40`-Tool-Limit und OpenAIs/VS Codes `128`-Funktionslimit — lehnen den Katalog ab oder schneiden ihn stillschweigend ab, noch bevor ein einziges Issue abgefragt wird.

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Lokale Workstation-Messung`** (`local_measured`)
- **Evidenz-Referenz:** Lokale `stdio`-Messung (`mcp_probe.probe_server`): `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (identisch über jeden Benchmark in dieser Matrix)
- **Hinweis zu Server-Varianten:** Die folgenden Messwerte erfassen `@tacticlaunch/mcp-linear` (`198` Tools). Leichtere oder gehostete Alternativen haben völlig andere Fußabdrücke: [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) exponiert lediglich `5` Kern-Issue-Tools, während Linears offizieller gehosteter MCP-Server über Remote-HTTP unter `https://mcp.linear.app/mcp` läuft.

| Kennzahl | Messwert | Anmerkungen |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **198** | Überschreitet Cursors 40-Tool-Limit (4,95x) und OpenAI/VS Codes 128-Tool-Limit (1,55x) |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **77.477** Tokens/Runde | `583.744` rohe UTF-8-JSON-Bytes werden in Runde 1 vor jeder Nutzereingabe gesendet |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **391** Tokens/Tool | Getrieben durch Antwort-Schemas statt durch Tool-Prosa |
| **Minimiertes Gewicht (`minified_tokens`)** | **29.473** Tokens/Runde | `-62,0 %` via `minify_tool_schema()`, belässt aber weiterhin `198` Tools in `tools/list` |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-99,5 %** | `77.477 -> 387` Tokens pro Runde |
| **Diagnose-Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Allein `outputSchema` macht `50,3 %` des Rohgewichts aus |

Um `77.477` Tokens pro Runde einzuordnen: Auf einer 5-Server-Kreativ-/Dev-Referenz-Workstation (`davinci-resolve` `37` Tools / `39.780` Tokens, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471`) summieren sich fünf ganze Server auf **193 Tools = 99.331 Tokens pro Runde** (`387` Tokens pro Runde gefaltet, `-99,6 %`). Allein das Einbinden von `@tacticlaunch/mcp-linear` verbraucht **78 % dieses gesamten Fünf-Server-Budgets** — und übersteigt einen eigenständigen `comfy-mcp`-Server (`39` Tools ≈ `19.341` Tokens pro Runde) um das `4-Fache`.

---

## Warum Linear 77.477 Tokens/Runde verbrennt: Zweischicht-Kostenaufschlüsselung

### Schicht 1: `tools/list`-Schema-Bloat & Metadaten-Duplikation

Die Inspektion der rohen `tools/list`-Nutzlast von `@tacticlaunch/mcp-linear` enthüllt einen ungewöhnlichen Übeltäter. Die meisten aufgeblähten MCP-Server leiden unter mehrseitigen Prompt-Engineering-Docstrings; bei `@tacticlaunch/mcp-linear` betragen alle Tool-Beschreibungen über `198` Tools hinweg zusammen nur **2.749 Tokens** (~`14` Tokens pro Tool). Die echte `77.477`-Token-Explosion speist sich aus drei strukturellen Quellen:

1. **`outputSchema` auf `198/198` Tools (`38.938` Tokens — `50,3 %` des Rohgewichts):** Jedes einzelne Tool deklariert ein ausführliches JSON-`outputSchema` mit verschachtelten Rückgabeobjekten, Statusfeldern und Zeitstempel-Wrappern, obwohl Standard-LLM-Tool-Calling-Schleifen primär `inputSchema` prüfen, um Argumente zu befüllen.
2. **`annotations` auf `198/198` Tools (`5.435` Tokens — `7,0 %` des Rohgewichts):** Jedes Tool wiederholt `readOnlyHint`-, `destructiveHint`-, `idempotentHint`- und `openWorldHint`-Blöcke. Zusammen fressen `outputSchema` + `annotations` **44.373 Tokens (`57,3 %`)**, noch bevor ein einziger Eingabeparameter definiert ist.
3. **Wildwuchs über `19+` Domänen & tiefe Filterbäume (`24+` Verwaltungsbereiche):** Der Katalog umfasst `Issue` (`33` Tools), `Project` (`18`), `Customer` (`14`), `Document` (`13`), `Initiative` (`13`), `Team` (`12`), `OAuth` (`10`, inklusive `linear_createManagedOAuthApplication` und Secret-Rotation-Endpunkten), `Cycle` (`7`), `Webhook` (`6`), `Roadmap` (`5`), `Release` / `ReleasePipeline` sowie `AuditEvents`. Die meisten Coding-Sessions berühren nur 4–6 Issue-/Kommentar-Tools, zahlen aber in jeder Runde für OAuth-App-Administration und Customer-Tier-CRUD.

#### Die 5 schwersten Tools in `@tacticlaunch/mcp-linear`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Primärer struktureller Treiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2.098** | **731** | `7.305`-Byte-Schema mit einem 7-fachen `dates`-Objekt (`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`), das jeweils `{after, before, on}`-Sub-Schemas wiederholt |
| 2 | `linear_updateDocument` | **1.134** | **455** | Vollständiger `outputSchema`-Spiegel + Multi-Feld-Dokument-Metadaten und Markdown-Body-Parameter |
| 3 | `linear_createManagedOAuthApplication` | **1.016** | **556** | Administrative OAuth-Scope-Arrays, Callback-URI-Validierung und ausführlicher Ausgabevertrag |
| 4 | `linear_createDocument` | **971** | **380** | Verschachtelte Projekt-/Initiativen-/Team-Verknüpfungsfelder plus vollständiges Dokument-`outputSchema` |
| 5 | `linear_getDocuments` | **920** | **301** | Paginierung, Filterprädikate und verschachteltes Dokumentlisten-`outputSchema` |

Warum tilgt **Prompt Caching** diese Kosten nicht? Zwar rabattiert Caching schnelle aufeinanderfolgende Runden, doch Engineering-Workflows brechen die 5-Minuten-Cache-TTL ständig: Branch-Wechsel, Warten auf CI-Läufe oder lokale Testsuiten, das Starten von Subagenten (jeder startet den `77.477`-Token-Präfix kalt) oder Kontext-Kompaktierung erzwingen immer wieder volle uncached Inputs oder Cache-Write-Gebühren. Schlimmer noch: `198` aktive Tool-Schemas verbleiben im Aufmerksamkeitsfenster des Modells, verwässern die Parameter-Genauigkeit und sprengen Client-Limits (`40` in Cursor, `128` in OpenAI/VS Code).

### Schicht 2: `tools/call`-Antwort-Schneeball

Sobald ein Agent Issues oder Dokumente abfragt, übernimmt **Schicht 2**. Unbegrenzte Aufrufe von `linear_searchIssues`, `linear_getIssues`, `linear_getProjectIssues` oder `linear_getDocuments` liefern reiche GraphQL-abgeleitete JSON-Arrays — komplett mit langen Markdown-Beschreibungen, verschachtelten Assignee-/Creator-Objekten, Status-Metadaten, Label-Arrays und Kommentarverläufen. Jede in das Nachrichtentranskript geschriebene Nutzlast wird **in jeder nachfolgenden Runde erneut abgespielt**, bis kompaktiert wird. Selbst eine bescheidene Triage-Sequenz aus drei Aufrufen (`searchIssues` -> `getIssueById` -> `getComments`) kann `15.000–40.000` Tokens an hartnäckigem Gesprächsverlauf anhäufen.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion

Die Wahl der passenden Gegenmaßnahme hängt von Ihrem MCP-Client-Mix, dem Transportweg (`stdio` vs. gehostetes HTTP) und davon ab, ob Schicht-1-Schemas oder Schicht-2-JSON-Payloads Ihre Rechnung dominieren:

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Serverseitig Anthropic API / Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Anbietergebunden an Anthropic API & Claude Code (kein Cursor, Codex CLI, Antigravity); keine Schicht-2-Antwortkompression |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade; abstimmbare Kompression + optional `--shrinkfit` (>20.000 chars) | **70 %–97 %** Vorab-Reduktion | Native Rust/PyO3/napi-rs-Binary-Abhängigkeiten; keine Offline-Nicht-MCP-Sitzungs-Autopsie oder Cache-Kollaps-Forensik |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + Tool Poisoning Attack (TPA)-Quarantäne & SARIF | Hohe Vorab-BM25-Reduktion (umgeht 40/128-Limits) | Permanenter Daemon + Quarantäne-Freigabe-Workflow erhöhen Betriebsgewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isoliert Server in Namespaces/Workspaces mit Pro-Tool-Schaltern & einheitlichen Endpunkten | Abhängig von manueller Aufteilung/Schaltern | Erfordert Docker/Node.js + DB; keine automatische BM25-Faltung pro Runde im Workspace; Upstream-README nennt Wartungsverzögerungen |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`, Round-Trip-verifiziert) + Cross-Call-Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **Faltet Schicht-1-Schemas nicht** (alle `198` Linear-Tools und `77.477` Tokens bleiben vorab geladen, sofern nicht mit Schicht-1-Falter gestapelt) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) per `<0,2ms` Okapi BM25 + `minify_tool_schema()` + `16KB`-Limit + `token-autopsy` | **99,5 %** auf Linear (`77.477 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (keine Web UI, kein Streamable HTTP oder OAuth-Proxy für `mcp.linear.app/mcp`); erfordert **Python >=3.11**; harte **`16KB` (`16.384 B`) Kürzung** statt verlustfreier Terse-Serialisierung |

### Wo Alternativen `hardfence` bei Linear übertreffen

Bleiben Sie pragmatisch bei Transport- und Funktionsgrenzen:
- Wenn sich Ihr Team mit Linears **offiziellem gehosteten HTTP-MCP (`https://mcp.linear.app/mcp`)** über OAuth statt lokalem `stdio` (`npx @tacticlaunch/mcp-linear`) verbindet, kann `hardfence` ihn heute nicht proxien, weil `mcp-diet` strikt `stdio`-only ist. Nutzen Sie **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** oder **Anthropic `defer_loading`** (falls nur Claude genutzt wird).
- Wenn Sie `@tacticlaunch/mcp-linear` über `stdio` behalten und schwere `linear_searchIssues`-Abfragen fahren, bei denen eine Kürzung bei `16KB` Endeinträge abschneiden würde, **stapeln Sie Terse unter einem Schicht-1-Falter** (`mcp-diet` oder `mcp-compressor`), damit wiederholte Issue-JSON-Schlüssel verlustfrei um `40 %–80 %+` komprimiert werden.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsleitfaden

Messen Sie Ihre Live-MCP-Konfiguration offline, bevor Sie etwas umstellen:

```bash
# 1. Nur-lesender Audit konfigurierter lokaler stdio-MCP-Server (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Sitzungsverbrauch der letzten 7 Tage zuordnen (Schema vs. Tool-Payloads vs. Cache-Abbrüche)
uvx hardfence autopsy --days 7
```

**Praktischer Linear-Entscheidungsleitfaden:**
1. **Nur einfaches Lesen/Erstellen/Kommentieren von Issues benötigt?** Erwägen Sie den Wechsel vom 198-Tool-Server `@tacticlaunch/mcp-linear` zum 5-Tool-Server `jerhadf/linear-mcp-server`, oder deaktivieren Sie ungenutzte Verwaltungsdomänen (OAuth/Customers/Initiatives) über **MetaMCP**-Pro-Tool-Schalter.
2. **Volle `198`-Tool-Oberfläche in Cursor oder OpenAI/VS Code (`40` / `128` Limits) benötigt?** Wickeln Sie `@tacticlaunch/mcp-linear` hinter **`hardfence mcp-diet`**, **`mcpproxy-go`** oder **`mcp-compressor`** ein, um `198` Tools (`77.477` Tokens) in `2` Discovery-/Invoke-Tools zusammenzufalten (`387` Tokens unter `mcp-diet`, `-99,5 %`).
3. **Einsatz von Linears gehostetem HTTP-/OAuth-Endpunkt (`mcp.linear.app/mcp`)?** Wählen Sie **`mcp-compressor`** oder **`mcpproxy-go`** (oder **`defer_loading: true`** in Claude Code).

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum trifft Linear MCP auf Cursors 40-Tool-Limit und OpenAIs 128-Funktionslimit?
`@tacticlaunch/mcp-linear` registriert `198` verschiedene Tools über `19+` Produktdomänen hinweg (von Issues und Cycles bis zu verwalteten OAuth-Anwendungen und Kundenbedarfen). Das übersteigt Cursors `40`-Tool-Grenze fast um das `5-Fache` und OpenAIs/VS Codes `128`-Funktionslimit um `70` Tools. Das Einwickeln des Servers in einen BM25-Lazy-Proxy (`hardfence mcp-diet`, `mcpproxy-go` oder `mcp-compressor`) präsentiert dem Client nur `2–5` Meta-Tools und umgeht diese harten Limits sauber.

### 2. Warum ist `outputSchema` für mehr als die Hälfte des Token-Gewichts von Linear MCP verantwortlich?
In unserer lokalen Messung von `@tacticlaunch/mcp-linear` enthalten alle `198/198` Tools vollständige JSON-`outputSchema`-Definitionen mit zusammen `38.938` Tokens (`50,3 %` der `77.477`-Token-Nutzlast) plus `5.435` Tokens `annotations` (`7,0 %`). Da Standard-MCP-Tool-Aufrufe Argumente nur gegen `inputSchema` validieren, entfernt das Bereinigen von `outputSchema` und `annotations` via `minify_tool_schema()` `62 %` (`77.477 -> 29.473`) — wobei das Falten aller `198` Tools hinter `mcp_discover` + `mcp_invoke` (`387` Tokens) weiterhin nötig bleibt, um die verbleibende `29k`-Steuer pro Runde zu tilgen.

### 3. Kosten `jerhadf/linear-mcp-server` oder `https://mcp.linear.app/mcp` ebenfalls 77.477 Tokens?
Nein. Der Wert von `77.477` Tokens gilt spezifisch für das lokal gemessene `@tacticlaunch/mcp-linear` (`198` Tools). `jerhadf/linear-mcp-server` exponiert nur `5` Kern-Tools, und Linears offizieller Server unter `https://mcp.linear.app/mcp` nutzt Remote-Streamable-HTTP mit einer schmaleren offiziellen Tool-Oberfläche. Führen Sie immer `uvx hardfence mcp-audit` auf Ihrer eigenen Konfiguration aus, um Ihre exakte Variante zu prüfen.

### 4. Kann ich `hardfence` mit Linears offiziellem gehosteten HTTP-MCP verwenden?
Heute nicht direkt. Der `mcp-diet`-Proxy von `hardfence` ist `stdio`-only und erfordert Python `>=3.11` mit lokalem Prozessstart (`npx -y @tacticlaunch/mcp-linear`). Für Remote-HTTP/OAuth-Endpunkte wie `https://mcp.linear.app/mcp` nutzen Sie Atlassian Labs `mcp-compressor`, `mcpproxy-go` oder Anthropics natives `defer_loading`.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [Jira MCP (`22.490` Tokens)](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
