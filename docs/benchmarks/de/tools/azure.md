**Sprachen:** [English](../../en/tools/azure.md) | [简体中文](../../zh-CN/tools/azure.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Azure MCP (`Azure/azure-mcp`) Token-Verbrauchs-Benchmark: 133 Tools, 40,1 % Boilerplate-Wiederholung & Tool-Limit-Brüche

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet. `hardfence` ist heute strikt `stdio`-only (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy), erfordert Python `>=3.11` und erzwingt eine harte `16KB`-Antwortkürzung (`16.384` Bytes) statt verlustfreier JSON-Serialisierung. Alle Schema-Fußabdrücke lassen sich offline via `uvx hardfence mcp-audit` prüfen.

> **Datenquelle — Öffentliche Repository-Schema-Extraktion (`public_repo_extracted`):** Da der Live-Aufruf von Azure-MCP-Tools authentifizierte Azure-Abonnements erfordert, wurden alle Kennzahlen dieses Benchmarks direkt aus dem Upstream-Repository [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) bei Commit `54f04ab1ade20b4adc4955cffea0833788307596` (`areas/*/src/*/Commands/**/*Command.cs` + `*Setup.cs` + `*OptionDefinitions.cs`) extrahiert und mit dem deterministischen Token-Schätzer von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) berechnet.

---

## Zusammenfassung & Benchmark-Snapshot

Der Betrieb von [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) im Volloperationsmodus (`--mode all`, gestützt durch `CommandFactoryToolLoader`) exponiert **133 einzelne Tools über 32 Azure-Dienstbereiche** (`storage`, `keyvault`, `loadtesting`, `monitor`, `mysql`, `postgres`, `appconfig`, `kusto`, `deploy`, `servicebus`, `sql`, `workbooks`, `cosmos`, `foundry`, `redis`, `search` und weitere).

In Runde 1 injizieren diese **133 Tools `48.933` Roh-Tokens** in das Systempräfix — rund **`368` Tokens pro Tool**, also fast ein Viertel eines 200k-Token-Kontextfensters, noch bevor ein einziger Prompt verarbeitet wird. Schlimmer noch: `133` Tools **sprengen sofort Cursors 40-Tool-Limit, OpenAIs 128-Funktionslimit und VS Codes 128-Tool-Obergrenze** — weshalb Microsoft standardmäßig einen `namespace`-Modus (`ServerToolLoader`) ausliefert, der die Oberfläche auf ~32 Namespace-Router-Tools zusammenstaucht.

| Kennzahl | Messwert | Anmerkungen |
|---|---:|---|
| **Datenquelle** | `Öffentliche Repository-Schema-Extraktion` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **Exponierte Tools (`--mode all`)** | `133` | `32` Dienstbereiche (`namespace`-Modus sinkt auf ~32 Router) |
| **Rohe Vorab-Schema-Steuer** | `48.933` Tokens/Runde | Überschreitet 40-Tool- (Cursor) und 128-Tool-Limits (OpenAI / VS Code) |
| **Durchschnittliche Tokens / Tool** | `368` Tokens | Stark aufgebläht durch wiederholte Auth-/Subscription-Flags |
| **Minimierte Schema-Tokens** | `26.976` Tokens | `-44,9 %` durch Prosa-Bereinigung, belässt aber weiterhin `133` Tools |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens/Runde | Fester Mikrokernel `mcp_discover` + `mcp_invoke` (**`-99,2 %`**) |
| **Erkannte Bloat-Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `40,1 %` (`19.645` Tokens) entfallen auf 3 wiederholte gemeinsame Flags |

Um `48.933` Tokens in Workstation-Relation zu setzen: Auf unserer 5-Server-Referenztestumgebung (`davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502` und `gbrain` `9`/`3.471`) kamen **193 Tools auf `99.331` Tokens/Runde**, bevor sie auf **`387` Tokens/Runde (`-99,6 %`)** gefaltet wurden. Ein einziger Azure-MCP-Server im `--mode all` verbraucht bereits fast die Hälfte dieses gesamten 5-Server-Workstation-Budgets — und lässt null Spielraum, wenn er mit [Cloudflare MCP](../tools/cloudflare.md) (`55.112` Roh-Tokens), [Kubernetes MCP](../tools/kubernetes.md) (`7.094` Roh-Tokens) oder [AWS MCP](../tools/aws.md) (`2.266` Roh-Tokens) gekoppelt wird.

---

## Architektur, `namespace`-Modus-Vorbehalte & `top_heavy_tools`-Aufschlüsselung

Die fünf schwersten Tools in `Azure/azure-mcp` (`--mode all`) veranschaulichen zwei charakteristische Bloat-Muster — eingebettete JSON-in-String-Spezifikationen und ausführliche Observability-Abfrage-Schemas:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Minimierungs-Delta | Primärer Bloat-Mechanismus |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1.397` | `309` | `-77,9 %` | Bettet einen vollständigen rohen JSON-Schema-String in `state.description` ein |
| `azmcp_deploy_architecture_diagram_generate` | `1.188` | `582` | `-51,0 %` | Lange Workspace-Scan-Prompt-Anweisungen + reiche Topologie-Inputs |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42,4 %` | Multi-Parameter-Test-Config + gemeinsame Auth-/Subscription-Flags |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53,0 %` | KQL-Abfragehinweise + Ressourcen-/Workspace-Parameter + gemeinsame Flags |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25,6 %` | Dichtes Metrik-Filter-/Aggregations-Schema + wiederholte Options-Boilerplate |

Die Prüfung der extrahierten C#-Befehlsdefinitionen erklärt, warum `azure` `48.933` Tokens erreicht — und warum **Minimierung allein nicht ausreicht**:

1. **`40,1 %` (`19.645` Tokens) für die Wiederholung von 3 identischen Parametern:** Da jeder Befehl gemeinsame Azure-CLI-Optionsdefinitionen erbt, erscheint `resource-group` in **`132/133` Tools**, `auth-method` (`'credential'`, `'key'`, `'connectionString'`) in **`128/133` Tools** und `subscription` in **`115/133` Tools**. Allein diese drei identischen Property-Objekte verbrennen **`19.645` Tokens** über den Katalog hinweg.
2. **Schema-in-einem-String-Anti-Pattern:** In `azmcp_cloudarchitect_design` ist die Eigenschaft `state` als `"string"` typisiert, doch `state.description` bettet einen vollständigen mehrstufigen JSON-Schema-String ein (`architectureComponents`, `architectureTiers`, `requirements.explicit/implicit/assumed`, `confidenceFactors`). Das treibt ein einziges Tool auf `1.397` Roh-Tokens (`309` minimiert).
3. **`--mode all` vs. Standard-`namespace`-Modus:** Azure MCPs Standard-`ServerToolLoader` exponiert ~32 Namespace-Router-Tools gezielt, um unter VS Codes 128-Tool-Limit zu bleiben. Das löst den harten Client-Fehler, opfert jedoch flache Auffindbarkeit: Das Modell zahlt immer noch Vorab-Tokens für ~32 Router-Tools und muss eine zusätzliche Namespace-Indirektion durchlaufen, bevor es Blatt-Argumente sieht. Im Gegensatz dazu hält BM25-Lazy-Folding (`hardfence mcp-diet`) alle `133` Blatt-Operationen direkt durchsuchbar und nagelt die Vorab-Kosten auf **`387` Tokens/Runde (`-99,2 %`)** fest.
4. **Warum `minify_tool_schema()` allein zu kurz greift:** Minimierung reduziert `48.933 → 26.976` Tokens (`-44,9 %`). Obwohl hilfreich, bleiben `26.976` Tokens pro Runde massiv, und **alle `133` Tools verbleiben in `tools/list`**, sodass Cursor (`40`) und OpenAI/VS Code (`128`) den Server weiterhin ablehnen oder abschneiden.

---

## Zweischicht-Kostenmechanik: Schema-Wiederholung vs. Telemetrie-Payloads

### Schicht 1: Kaltstart-Limits & Cache-Kollaps
In Azure-Workflows scheitert Schicht 1 sowohl strukturell als auch finanziell:
- **Harte Fähigkeitsablehnung:** Clients mit 40- oder 128-Tool-Limits lehnen `--mode all` ab oder verwerfen stillschweigend Operationen aus `storage` (`15` Tools), `keyvault` (`10`), `monitor` (`8`), `loadtesting` (`8`), `mysql` (`8`) und `postgres` (`8`).
- **Ablauf der Prompt-Cache-TTL:** Das Provisionieren von Cosmos-DB-Konten, Ausführen von Azure-Load-Testing-Suiten oder Warten auf `azd`-Deployments überschreitet regelmäßig die 5-Minuten-Prompt-Cache-TTL. Nimmt die Session den Betrieb wieder auf, löst der volle `48.933`-Token-Katalog (oder `26.976` minimiert) einen frischen Cache-Write aus.

### Schicht 2: `tools/call`-Payload-Schneeball
Sobald der Agent Diagnose- oder Data-Plane-Tools aufruft, stellt Schicht 2 Schicht 1 schnell in den Schatten:
- **`azmcp_deploy_app_logs_get`:** Setzt standardmäßig **`limit: 200` Logzeilen** und warnt in seiner Schema-Beschreibung ausdrücklich davor, `limit` zu nutzen (`"to avoid the retrieved logs from reaching token limit."`).
- **`azmcp_monitor_resource_log_query` & `azmcp_monitor_metrics_query` & `azmcp_kusto_*`:** Unbegrenzte KQL-Abfragen und Zeitreihen-Metrik-Arrays emittieren pro Aufruf Dutzende Kilobyte verschachteltes Tabellen-JSON.
- **`azmcp_cosmos_database_container_item_query` & `azmcp_role_assignment_list`:** Das Auflisten breiter RBAC-Zuweisungen oder unprojizierter Cosmos-JSON-Dokumente injiziert ausführliche Metadaten-Arrays, die in jeder Folgerunde erneut abgespielt werden.

---

## 6-Lösungen-Vergleichsmatrix für Azure-MCP-Deployments

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse für Azure-Teams |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Schicht 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` lokale Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Gebunden an Claude API / Claude Code; löst weder Cursors 40-Tool- noch OpenAIs 128-Tool-Limit; keine Schicht-2-Kompression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Schicht 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; abstimmbare Kompression + optional `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Erfordert kompilierte native Binaries; keine Offline-Sitzungskosten-Autopsie oder Cache-Kollaps-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Schicht 1: Schemas + Sicherheit | MIT; kompiliertes Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe BM25-Einsparung (umgeht 40/128-Limits sauber) | Daemon-Lifecycle + Quarantäne-Freigaben erhöhen Betriebsgewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Schicht 1: Server-Isolation | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces + Pro-Tool-Schalter & Overrides | Abhängig von Workspace-Aufteilung | Benötigt Docker/DB; **keine BM25-Faltung pro Runde** in einem aktiven Azure-Workspace; Upstream nennt Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** | Schicht 2: Tool-Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **0 %** Schicht-1-Reduktion (belässt alle `133` Tools & `48.933` Tokens); muss hinter einem Schicht-1-Falter gestapelt werden |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT; reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde), `<0,2ms` BM25, `minify_tool_schema()`, `16KB`-Limit + `token-autopsy` | **`99,2 %`** auf Azure (`48.933 → 387`); **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`) | **Nur `stdio`** (keine Web UI, kein Streamable HTTP oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung verwirft überschüssige KQL-/Cosmos-Zeilen |

### Ehrliche Architektur-Empfehlung für Azure
- **Warum MetaMCP allein nicht reicht:** Das Auslagern von Azure in einen eigenen MetaMCP-Workspace verhindert zwar, dass Azure Ihr Frontend-Profil aufbläht — doch innerhalb dieses Azure-Workspaces laden alle `133` `--mode all`-Tools weiterhin voll (`48.933` Tokens), sofern nicht BM25-Faltung oder Azures `--mode namespace` dazukommen.
- **Wo `mcp-compressor` & `mcpproxy-go` `hardfence` schlagen:** Beide beherrschen Remote-Streamable-HTTP/SSE- und OAuth-Transporte sauber. Betreibt Ihre Organisation Azure MCP remote hinter Entra ID / OAuth statt lokal über `stdio` (`npx @azure/mcp`), oder verlangt TPA-Quarantäne und Read/Write/Destructive-Trennung (`call_tool_destructive`), nutzen Sie `mcp-compressor` oder `mcpproxy-go`.
- **Wo `hardfence` + `Terse` glänzen:** Für lokales `stdio`-`azure-mcp` neben Kubernetes-, AWS- oder Git-Servern faltet `hardfence mcp-diet` den `133`-Tool-Katalog von `48.933 → 387` Tokens/Runde (`-99,2 %`) und eliminiert Cursors `40`-Tool- sowie VS Codes `128`-Tool-Limit. Das Stapeln von `Terse` darunter komprimiert wiederkehrende KQL-, Cosmos- und RBAC-JSON-Arrays verlustfrei, wenn Sie sich keine `16KB`-Zeilenkürzung leisten können.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsmatrix

Prüfen Sie Ihren lokalen Azure- + Cloud-MCP-Stack offline in 60 Sekunden:

```bash
# 1. Tatsächliche Turn-1-Token-Last pro Server messen (null Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Prüfen, ob Turn-1-Schemas oder KQL-/Log-Payloads die Sitzungskosten treiben
uvx hardfence autopsy --days 7

# 3. 133-Tool-stdio-Kataloge auf 387 Tokens/Runde falten (vollständig reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungsmatrix
1. **Einsatz von Cursor (`40`-Tool-Limit) oder OpenAI/VS Code (`128`-Tool-Limit) mit `azure-mcp --mode all`:** Verpflichtende Schicht-1-Faltung via **`hardfence mcp-diet`**, **`mcpproxy-go`** oder **`mcp-compressor`** (oder wechseln Sie bei Azure auf `--mode namespace`, falls Sie null Proxy bevorzugen).
2. **Betrieb von Remote-HTTP/OAuth-Azure-MCP-Endpunkten:** Wählen Sie **`mcp-compressor`** oder **`mcpproxy-go`**.
3. **Abruf großer `azmcp_monitor_*`-, `azmcp_kusto_*`- oder `azmcp_cosmos_*`-JSON-Ergebnismengen:** Stapeln Sie **Terse** unter Ihrem Schicht-1-Falter, damit tabellarische Telemetrie verlustfrei um `40 %–80 %+` schrumpft.
4. **Ausschließlich Claude Code im Einsatz:** Aktivieren Sie **Anthropic Tool Search (`defer_loading: true`)**.
5. **Lokale `stdio`-DevOps-Stacks ohne externe Abhängigkeiten + Sitzungskosten-Diagnostik:** Nutzen Sie **`hardfence`** (`mcp-diet` + `token-autopsy`).

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum springt `Azure/azure-mcp` über 133 Tools auf 48.933 Tokens?
Im `--mode all` registriert `CommandFactoryToolLoader` `133` einzelne Operationen über `32` Azure-Dienste hinweg (`storage`, `keyvault`, `monitor`, `loadtesting`, `cosmos` usw.). Knapp **40,1 % (`19.645` Tokens)** entstehen allein durch die Wiederholung identischer Definitionen für `resource-group` (`132/133`), `auth-method` (`128/133`) und `subscription` (`115/133`), verschärft durch Tools wie `azmcp_cloudarchitect_design` (`1.397` Roh-Tokens), die einen kompletten rohen JSON-Schema-String in `state.description` einbetten.

### 2. Warum besitzt Azure MCP einen `namespace`-Modus, und wie schneidet er gegen Proxy-Faltung ab?
Azure MCPs Standard-`namespace`-Modus (`ServerToolLoader`) faltet `133` Operationen auf ~32 Namespace-Router-Tools zusammen, um VS Codes 128-Tool-Limit zu vermeiden. Allerdings verbrauchen ~32 Router-Tools weiterhin spürbar Vorab-Tokens und verstecken Blatt-Schemas hinter Router-Aufrufen, während BM25-Proxy-Faltung (`hardfence mcp-diet`) alle `133` Operationen in einem festen **`387`-Token**-Mikrokernel durchsuchbar hält (`-99,2 %`).

### 3. Warum behebt `minify_tool_schema()` Azure MCP nicht allein?
Minimierung kürzt `48.933 → 26.976` Tokens (`-44,9 %`), was ausführliche Prosa und den Schema-Bloat von `azmcp_cloudarchitect_design` (`1.397 → 309`) reduziert, aber **alle `133` Tools** in `tools/list` belässt. Sie überschreiten weiterhin Cursors 40-Tool- sowie OpenAIs/VS Codes 128-Tool-Limits und zahlen ~27k Tokens/Runde.

### 4. Welche Azure-MCP-Tools lösen die schlimmsten Schicht-2-Kontextexplosionen aus?
`azmcp_deploy_app_logs_get` (Standard `limit: 200` Logzeilen), `azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query`, `azmcp_kusto_*`, `azmcp_cosmos_database_container_item_query` und `azmcp_role_assignment_list`. Begrenzen Sie immer `limit`/Zeitbereiche, nutzen Sie `Terse` für verlustfreie tabellarische JSON-Kompression oder setzen Sie auf die `16KB`-Kürzungs-Leitplanke von `mcp-diet`.

---

## Verwandte Benchmarks
- [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP (`awslabs/mcp`) Token-Benchmark](../tools/aws.md)
- [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token-Benchmark](../tools/cloudflare.md)
- [Kubernetes MCP (`containers/kubernetes-mcp-server`) Token-Benchmark](../tools/kubernetes.md)
