**Sprachen:** [English](../../en/tools/cloudflare.md) | [简体中文](../../zh-CN/tools/cloudflare.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token-Verbrauchs-Benchmark: 172 Tools, Schema-getriebener Bloat & Code-Mode-Evolution

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet. `hardfence` ist heute strikt `stdio`-only (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy), erfordert Python `>=3.11` und erzwingt eine harte `16KB`-Antwortkürzung (`16.384` Bytes) statt verlustfreier JSON-Serialisierung. Alle Schema-Fußabdrücke lassen sich offline via `uvx hardfence mcp-audit` prüfen.

> **Datenquelle — Öffentliche Repository-Schema-Extraktion (`public_repo_extracted`):** Da Live-Cloudflare-MCP-Worker Konto-Tokens und Remote-OAuth-Sessions erfordern, wurden alle Kennzahlen dieses Benchmarks direkt aus dem Upstream-Repository [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) bei Commit `a21972e219289337731a066befb5c66886b9ce7b` (`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`) extrahiert und mit dem deterministischen Token-Schätzer von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) berechnet.

---

## Zusammenfassung & Benchmark-Snapshot

Aggregiert über alle Domain-Worker in [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) exponiert die gesamte Cloudflare-Suite **172 Tools** für Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL und URL Scanner.

Dieser **172-Tool-Katalog verbrennt `55.112` Roh-Tokens pro Runde** (im Schnitt **`320` Tokens pro Tool**) — und überschreitet sowohl **Cursors 40-Tool-Limit (4,3×)** als auch **OpenAIs/VS Codes 128-Tool-Obergrenze (1,34×)**. Entscheidend ist: Cloudflares Bloat entsteht **nicht** primär durch geschwätzige Docstrings: `get_http_data` hat nur eine **29 chars kurze** Beschreibung und verbraucht dennoch **`1.496` Roh-Tokens** wegen tief verschachtelter Array-Schemas, **584 Enum-Einträgen** über den Katalog hinweg (bis zu `47` Werte in einem einzelnen Enum) und duplizierter Zod-generierter Schema-Metadaten.

| Kennzahl | Messwert | Anmerkungen |
|---|---:|---|
| **Datenquelle** | `Öffentliche Repository-Schema-Extraktion` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **Exponierte Tools (`tools/list`)** | `172` | Aggregiert über alle Domain-Worker-Apps + Shared-Tools |
| **Rohe Vorab-Schema-Steuer** | `55.112` Tokens/Runde | Bricht 40-Tool- (Cursor) und 128-Tool-Limits (OpenAI / VS Code) |
| **Durchschnittliche Tokens / Tool** | `320` Tokens | Getrieben durch verschachtelte Arrays, `584` Enum-Items & duplizierte Root-Beschreibungen |
| **Minimierte Schema-Tokens** | `30.560` Tokens | `-44,5 %`, belässt aber weiterhin `172` Tools & >30k Tokens/Runde |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens/Runde | Fester Mikrokernel `mcp_discover` + `mcp_invoke` (**`-99,3 %`**) |
| **Erkannte Bloat-Tags (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Selbst 29-chars-Beschreibungen erreichen ~1.500 Tokens |

Zur Workstation-Einordnung: Unsere 5-Server-Referenztestumgebung (`davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502`, `gbrain` `9`/`3.471`) summierte sich auf **`193` Tools = `99.331` Tokens/Runde**, bevor sie auf **`387` Tokens/Runde (`-99,6 %`)** gefaltet wurde. Die vollständige `cloudflare/mcp-server-cloudflare`-Suite allein kostet mehr als die Hälfte dieses 5-Server-Stacks — und bemerkenswerterweise hat Cloudflare selbst diese Skalierungswand anerkannt, indem es ein neueres Repository [`cloudflare/mcp`](https://github.com/cloudflare/mcp) eingeführt hat, das API-Zugriffe in eine **2-Tool-Code-Mode-Fassade** faltet.

---

## Architektur, Code-Mode-Kontext & `top_heavy_tools`-Aufschlüsselung

Die fünf schwersten Tools in `cloudflare/mcp-server-cloudflare` zeigen, warum kurze Beschreibungen keine leichtgewichtigen Schemas mehr garantieren:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Minimierungs-Delta | Beschreibungslänge | Primärer Bloat-Mechanismus |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1.997` | `745` | `-62,7 %` | `1.597` chars | ClickHouse-ähnliche JSON-Query-Beispiele + tiefes `query`-Schema |
| `get_bots_data` | `1.506` | `694` | `-53,9 %` | `148` chars | `13` verschachtelte Filter-Arrays (`bot*`, `asn`, `dimension`) + große Enums |
| `get_http_data` | `1.496` | `558` | `-62,7 %` | **`29` chars** | Tiefer Array-/Objekt-Parameterbaum + Enum-Listen über `9` Properties |
| `get_netflows_data` | `1.477` | `503` | `-65,9 %` | `151` chars | `11` verschachtelte Radar-Parameter (`product`, `normalization`, `dimension` usw.) |
| `observability_keys` | `1.385` | `486` | `-64,9 %` | `344` chars | Verschachteltes `keysQuery`-Objekt + Filter-/Keyset-Enum-Definitionen |

Die Inspektion der extrahierten TypeScript/Zod-Schemas fördert vier konkrete Bloat-Treiber zutage:

1. **Struktureller Schema-Bloat ohne ausführliche Prosa:** `get_http_data` beweist, dass knappe Tool-Zusammenfassungen keine Tokens sparen, sobald Parameterbäume tief werden. Mit nur einer `29`-chars-Beschreibung blähen seine `9` Array-und-Enum-Eigenschaften (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`) die Definition auf `1.496` Roh-Tokens (`558` minimiert) auf. Über den Katalog hinweg tragen Enums **`584` Enum-Einträge** bei (mit einer maximalen Länge von **`47`** in einem Enum), und Radar-Endpunkte kopieren identische Positions-Parameterbeschreibungen über 17–34 Tools hinweg.
2. **`46` duplizierte Root-`inputSchema.description`-Strings:** In **`46` von `172` Tools** (etwa `auditlogs_by_account_id`, `search` und `ai_search`) dupliziert das Root-`inputSchema.description` wortgleich die Beschreibung der letzten Eigenschaft (z. B. `"Pagination cursor for fetching the next set of results."` oder `"Query to search for. Can be a URL, a title, or a snippet."`) und zahlt damit doppelt für identischen Text im selben JSON-Objekt.
3. **Harte Tool-Anzahl-Limits & Grenzen der Minimierung:** `minify_tool_schema()` senkt zwar `55.112 → 30.560` Tokens (`-44,5 %`), belässt aber weiterhin **`172` Tools** in `tools/list` und **`>30.500` Tokens/Runde** in jeder ersten Runde. Weder Cursor (`40` Tools) noch OpenAI/VS Code (`128` Tools) können die ungeteilte Suite ohne Discovery-Proxy, Worker-Aufteilung oder Cloudflares neueren 2-Tool-Code-Mode-Server überhaupt registrieren.
4. **Warum `cloudflare/mcp` zum 2-Tool-Code-Mode gewechselt ist:** Cloudflares neuere `cloudflare/mcp`-Architektur kommt zu exakt derselben Erkenntnis wie Schicht-1-Proxy-Folding: Statt 172 Endpunkt-Schemas in jedes Prompt-Präfix zu kippen, wird eine winzige feste Tool-Oberfläche exponiert (`search` + `execute` im Code Mode, analog zu `mcp_discover` + `mcp_invoke` bei `387` Tokens/Runde).

---

## Zweischicht-Kostenmechanik: Radar-Enums vs. HAR- & HTML-Payloads

### Schicht 1: Multi-Worker-Wildwuchs & Cache-Miss-Multiplikatoren
Teams kombinieren Cloudflare-Worker typischerweise mit [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md) oder [Docker MCP](../tools/docker.md). Selbst wenn Sie nur eine Teilmenge der `cloudflare/mcp-server-cloudflare`-Apps einbinden (Workers + Browser Rendering + Radar + Audit Logs), überschreiten Sie rasch 40+ Tools und 15k–30k Tokens. Jede 5-minütige Pause beim Warten auf einen Workers-Build, eine DNS-Propagierung oder einen Browser-Rendering-Crawl lässt den Prompt-Cache ablaufen — und berechnet in der nächsten Runde erneut den vollen Vorab-Schema-Block.

### Schicht 2: `tools/call`-Payload-Schneeball (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
Sobald ein Agent Cloudflares Observability- oder Browser-Tools aufruft, sprengt Schicht 2 den Kontext deutlich schneller als Schicht 1:
- **Browser Rendering & URL Scanner:** `get_url_html_content`, `get_url_markdown`, `get_url_snapshot` und `get_url_scan_har` können ganze DOM-Bäume, Base64-Assets oder vollständige HTTP-Archive-(HAR-)Traces ausgeben — und überschreiten in einem Aufruf mühelos Dutzende oder Hunderte Kilobyte.
- **Audit Logs & Worker Logs:** `auditlogs_by_account_id` akzeptiert `limit` bis zu **`1000`** Datensätzen pro Aufruf, während `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs` und `get_post` große JSON-Log-Arrays, gebündelte Worker-Skripte oder vollständige HTML-Payloads zurückgeben, die bis zur Kompaktierung in jeder Runde wiederholt werden.

---

## 6-Lösungen-Vergleichsmatrix für Cloudflare-MCP-Workflows

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse für Cloudflare-Teams |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Schicht 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` Proxy-Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Gebunden an Claude API / Claude Code; löst weder Cursors 40er- noch OpenAIs 128er-Limit; keine Schicht-2-Kompression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Schicht 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; abstimmbare Kompression + optional `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Benötigt natives Rust/PyO3/napi-rs-Binary; keine Offline-Sitzungskosten-Autopsie oder Cache-Kollaps-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Schicht 1: Schemas + Sicherheit | MIT; kompiliertes Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe BM25-Reduktion (umgeht 40/128-Limits sauber) | Daemon + Quarantäne-Workflow erhöhen Betriebsgewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Schicht 1: Server-Isolation | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces + Pro-Tool-Schalter & Metadaten-Overrides | Abhängig von manueller Worker-Aufteilung | Benötigt Docker/DB; **keine BM25-Faltung pro Runde** in einem Cloudflare-Workspace; Upstream nennt Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** | Schicht 2: Tool-Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **0 %** Schicht-1-Reduktion (alle `172` Tools & `55.112` Tokens bleiben vorab geladen); muss hinter einem Schicht-1-Falter gestapelt werden |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT; reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde), `<0,2ms` BM25, `minify_tool_schema()`, `16KB`-Kürzung + `token-autopsy` | **`99,3 %`** auf Cloudflare (`55.112 → 387`); **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`) | **Nur `stdio`** (kann Cloudflares Remote-OAuth/Streamable-HTTP-Endpunkte nicht direkt einwickeln); Python `>=3.11`; harte `16KB`-Kürzung |

### Wichtiger Transport-Hinweis: Remote-Cloudflare-OAuth vs. lokales `stdio`
Viele Cloudflare-MCP-Apps laufen als **Remote-Streamable-HTTP-/SSE-Worker mit OAuth** (`mcp-remote` oder direkte Remote-URLs). Dieser Unterschied bestimmt unmittelbar, welcher Optimierer funktioniert:
- **`hardfence` (`stdio`-only) Einschränkung:** Da `hardfence` ausschließlich lokale `stdio`-Server unterstützt (`"command"`-Einträge in `.mcp.json`), arbeitet es sauber, wenn Sie lokale `stdio`-Server starten oder über `mcp-remote`-Subprozesse brücken, **kann aber Remote-Streamable-HTTP nicht nativ terminieren oder OAuth-Flows abwickeln**.
- **Wo `mcp-compressor` & `mcpproxy-go` gewinnen:** Beide unterstützen **`streamable-http` und `sse`** nativ (`mcp-compressor` handhabt auch OAuth direkt), womit sie für gehostete Cloudflare-MCP-Endpunkte passen — während `--shrinkfit` (>20k chars) von `mcp-compressor` oder `Terse` übergroße HAR-/Log-Ausgaben bändigt.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsmatrix

Prüfen Sie Ihre lokale `.mcp.json`- oder Cursor-/Claude-Konfiguration offline in 60 Sekunden:

```bash
# 1. Turn-1-Schema-Tokens über jeden konfigurierten stdio-MCP-Server messen
uvx hardfence mcp-audit

# 2. Historische Sessions auf Prompt-Cache-Kollapse vs. riesige Antwort-Dumps prüfen
uvx hardfence autopsy --days 7

# 3. Lokale stdio-Kataloge hinter einem festen 387-Token-Mikrokernel falten (reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungsmatrix für Cloudflare-Teams
1. **Direkte Verbindung zu Cloudflares neuerem `cloudflare/mcp`-Code-Mode-Server:** Sie erhalten bereits eine 2-Tool-Fassade; konzentrieren Sie sich auf eingegrenzte Abfragen und gedeckelte Schicht-2-Ausgaben.
2. **Verbindung zu Remote-Streamable-HTTP/OAuth-Cloudflare-Workern (`cloudflare/mcp-server-cloudflare`):** Nutzen Sie **Atlassian `mcp-compressor`** (`HTTP + OAuth + --shrinkfit`) oder **`mcpproxy-go`** (`HTTP/SSE + TPA-Quarantäne + 40/128-Limit-Umgehung`).
3. **Betrieb lokaler `stdio`-Cloudflare- + Docker- + AWS-Stacks über Cursor / Claude / Codex:** Nutzen Sie **`hardfence mcp-diet`** (`55.112 → 387` Tokens/Runde, `-99,3 %`) plus `token-autopsy` zur Aufdeckung von Cache-Kollapsen und übergroßen `get_url_*`-/`auditlogs`-Payloads.
4. **Abruf großer tabellarischer Observability-/Audit-JSONs (`query_worker_observability`, `auditlogs_by_account_id`):** Stapeln Sie **Terse** unter Ihrem Schicht-1-Falter für verlustfreie `40 %–80 %+`-Antwortkompression.
5. **Ausschließlich Claude Code im Einsatz:** Aktivieren Sie **Anthropic Tool Search (`defer_loading: true`)** ohne zusätzliche Prozesse.

---

## Häufig gestellte Fragen (FAQ)

### 1. Wie kann `get_http_data` 1.496 Tokens kosten, wenn seine Beschreibung nur 29 Zeichen lang ist?
Weil Token-Kosten in `cloudflare/mcp-server-cloudflare` aus **Schema-Struktur und nicht aus Prosa** entstehen. `get_http_data` definiert `9` tief verschachtelte Array-/Enum-Parameter (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`), trägt zu den `584` Enum-Einträgen des Katalogs bei (bis zu `47` Werte pro Enum) und kostet `1.496` Roh-Tokens (`558` minimiert).

### 2. Warum sparte `minify_tool_schema()` bei Cloudflare nur 44,5 % (`55.112 → 30.560`)?
Die Minimierung entfernt ausführliche Beschreibungen (wie den `1.597`-chars-Leitfaden von `query_worker_observability`) und bereinigt die `46` duplizierten Root-`inputSchema.description`-Felder, bewahrt aber verschachtelte Parameterstrukturen, Enum-Werte und alle **`172` Tool-Einträge** — womit `>30k` Tokens/Runde verbleiben und weiterhin Cursors `40`-Tool- sowie OpenAIs `128`-Funktionslimit gesprengt werden.

### 3. Kann `hardfence` Cloudflares Remote-OAuth-MCP-Worker proxien?
Nicht direkt über HTTP/OAuth — `hardfence mcp-diet` ist heute strikt **`stdio`-only**. Wenn Sie sich über Streamable HTTP/SSE mit OAuth (ohne lokalen `stdio`-Bridge wie `mcp-remote`) mit Cloudflares gehosteten Workern verbinden, wählen Sie **`mcp-compressor`** oder **`mcpproxy-go`**.

### 4. Welche Cloudflare-MCP-Tools blähen den Schicht-2-Kontext am schnellsten auf?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id` (bis `limit: 1000`), `query_worker_observability`, `workers_get_worker_code` und `workers_builds_get_build_logs`. Halten Sie `limit` eng, bevorzugen Sie Markdown gegenüber rohem HTML/HAR, wo möglich, und erzwingen Sie `--shrinkfit`, `Terse` oder das `16KB`-Antwortlimit von `mcp-diet`.

---

## Verwandte Benchmarks
- [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP (`awslabs/mcp`) Token-Benchmark](../tools/aws.md)
- [Azure MCP (`Azure/azure-mcp`) Token-Benchmark](../tools/azure.md)
- [Docker MCP (`ckreiling/mcp-server-docker`) Token-Benchmark](../tools/docker.md)
