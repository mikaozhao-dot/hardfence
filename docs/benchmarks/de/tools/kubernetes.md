**Sprachen:** [English](../../en/tools/kubernetes.md) | [简体中文](../../zh-CN/tools/kubernetes.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Kubernetes MCP Token-Verbrauchs-Benchmark: 23 Standard-Tools (7.094 Tokens/Runde), optionale Toolsets und API-Objekt-Bloat

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

`containers/kubernetes-mcp-server` ist ein performanter Go-MCP-Server zur Cluster-Inspektion, zum Verfolgen von Pod-Logs, zur Prüfung von Ressourcenmetriken und zum Anwenden von Manifesten. In seiner Standardkonfiguration (`["core", "config"]`) registriert er **23 Tools mit insgesamt 7.094 Roh-Eingabe-Tokens pro Runde**. Aktiviert man jedoch die optionalen Toolsets (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`), fügt der Katalog **43+ weitere Tools hinzu (`66+` gesamt)** — überschreitet damit sofort Cursors `40`-Tool-Limit und injiziert zugleich riesige Kubernetes-API-JSON-Dumps (`managedFields`, `last-applied-configuration` und unbegrenzte `pods_log`-Streams) in den Gesprächsverlauf.

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Öffentliche Repository-Schema-Extraktion`** (`public_repo_extracted`)
- **Evidenz-Referenz:** [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (Commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Hinweis zum Toolset-Umfang:** Extrahiert wurden die standardmäßig aktivierten Toolsets `["core", "config"]` (`23` Tools laut `pkg/config/config.go`). Das Aktivieren optionaler Toolsets (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) ergänzt `43+` zusätzliche Tools.

| Kennzahl | Messwert | Anmerkungen |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **23** | Standard `["core", "config"]`; wächst mit optionalen Toolsets auf `66+` Tools |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **7.094** Tokens/Runde | `31.754` rohe UTF-8-JSON-Bytes in Runde 1 |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **308** Tokens/Tool | Getrieben durch duplizierte Root-/Property-Beschreibungen und Regex-Muster |
| **Minimiertes Gewicht (`minified_tokens`)** | **3.818** Tokens/Runde | **`-46,2 %`** via `minify_tool_schema()`, sogar ganz ohne `outputSchema`-Blöcke |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-94,5 %** | `7.094 -> 387` Tokens/Runde (noch stärker bei aktiven optionalen Toolsets) |
| **Diagnose-Tags (`bloat_tags`)** | `Verbose prose` | Root- + Property-Duplikation sowie wiederholte `fieldSelector`/`limit`/`continue`-Blöcke |

In einem Multi-Server-Cloud-/DevOps-Stack — ähnlich unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 Tools, 99.331 Tokens pro Runde -> 387 gefaltet, -99,6 %**, bzw. `comfy-mcp` `39` Tools ≈ `19.341` Tokens pro Runde) — kombiniert sich Kubernetes (`7.094` Tokens Standard, `~20k+` mit optionalen Toolsets) mit Docker, AWS, Azure und GitHub zu einem schweren Turn-1-Präfix.

---

## Warum Kubernetes MCP Kontext verbrennt: Zweischicht-Kostenaufschlüsselung

### Schicht 1: Root-/Property-Duplikation & wiederholte Paginierungs-Prosa

Die Prüfung der `23` extrahierten Go-Tool-Definitionen legt eine auffällige Schema-Eigenheit offen. `containers/kubernetes-mcp-server` emittiert **`0/23` `outputSchema`**, **`0/23` `annotations`** und **`0/23` `_meta`**-Blöcke — und trotzdem streicht `minify_tool_schema()` **`46,2 %` (`7.094 -> 3.818` Tokens)**. Warum?

1. **Doppelte `description`- und `pattern`-Regex-Strings auf `inputSchema`-Root (`depth=0`) und innerhalb von `properties.*` (`depth=1`):** Bei Tools wie `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list` und `resources_list` hebt der Go-Schema-Generator die `description` und das Validierungs-`pattern` einer Eigenschaft (z. B. `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`) auf das Root-`inputSchema`-Objekt *und* behält exakt dieselben Strings innerhalb von `properties.*` bei.
2. **Wiederholte `fieldSelector`-, `limit`- und `continue`-Aufsätze (`1.273` Beschreibungstokens):** Sieben Listen-/Top-Tools (`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`) wiederholen identische mehrsätzige Dokumentationen zu `limit` (`max_backend_response_bytes`), opaken `continue`-Paginierungs-Tokens und Links auf `kubernetes.io/docs/.../field-selectors/`.
3. **Klippe der optionalen Toolsets (`23 -> 66+` Tools):** Das Aktivieren von `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol` und `kcp` fügt `43+` Tools hinzu, drückt `tools/list` über Cursors `40`-Tool-Grenze und verdoppelt oder verdreifacht die Turn-1-Tokens.

#### Die 5 schwersten Tools in `containers/kubernetes-mcp-server` (Standard `core` + `config`)

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Struktureller Treiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | Dupliziertes Root-/Property-`pattern` + `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue`-Prosa |
| 2 | `pods_top` | **545** | **278** | Duplizierte Root-/Property-Regex & Beschreibungen + Parameter `all_namespaces`/`namespace`/`name`/`label_selector` |
| 3 | `pods_list_in_namespace` | **521** | **257** | Duplizierte `fieldSelector`-Liste unterstützter Felder + `limit`/`continue`-Paginierungstexte |
| 4 | `pods_list` | **519** | **221** | Dieselbe `fieldSelector`/`labelSelector`/`limit`/`continue`-Wiederholung über alle Namespaces |
| 5 | `events_list` | **477** | **220** | Duplizierte `namespace`-Root-Beschreibung + 11-Felder-`fieldSelector`-Liste + `limit`/`continue` |

### Schicht 2: `managedFields`, `last-applied-configuration` & Log-Dumps (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

Die **Schicht 2 (`tools/call`-Ausgabe)** von Kubernetes MCP ist beim Debugging von Produktiv-Clustern berüchtigt explosiv:
- **Aufgeblähte API-Objekte:** `pods_list`, `pods_list_in_namespace`, `pods_get` und `resources_list` liefern rohe Kubernetes-YAML/JSON-Ressourcen mit `metadata.managedFields` (oft länger als die gesamte Container-Spec), `status.conditions` und massiven `kubectl.kubernetes.io/last-applied-configuration`-Annotationen. Das Auflisten von `50` Pods in einem aktiven Namespace kippt leicht `40.000–120.000+` Tokens in eine einzige Antwort.
- **Unbegrenzte Limits und Log-Streams:** Das Schema selbst warnt davor, dass das Weglassen von `limit` oder das Setzen von `limit: 0` versucht, alles aufzulisten (`"fails if the response exceeds max_backend_response_bytes"`). Bei Logs verwendet `nodes_log` `tailLines` (`Optional, 0 means all logs`), während `pods_log` `tail` nutzt (`Optional, default: 100`) — übergibt man `nodes_log(tailLines=0)` oder einen übergroßen `pods_log(tail=...)`-Wert, landen Megabyte an Kubelet- oder CrashLoop-Ausgaben direkt im Gesprächsverlauf.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Serverseitig Anthropic API / Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Anbietergebunden an Anthropic API & Claude Code; **schützt nicht vor Schicht-2-`pods_list`-/`pods_log`-Dumps** |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade + optional `--shrinkfit` (>20.000 chars) | **70 %–97 %** vorab; `--shrinkfit` deckelt >20k-Ausgaben | Native Rust/PyO3/napi-rs-Abhängigkeiten; ideal, wenn `kubernetes-mcp-server` remote über HTTP läuft; keine Offline-Sitzungs-Autopsie |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA-Quarantäne & SARIF | Hohe Vorab-BM25-Reduktion (umgeht 40/128-Limits) | Daemon-Lifecycle + Quarantäne-Freigaben erhöhen Gewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isoliert Server in Namespaces/Workspaces mit Pro-Tool-Schaltern | Abhängig von manueller Aufteilung/Schaltern | Erfordert Docker/Node.js + DB; keine BM25-Faltung pro Runde im aktiven Workspace; Upstream-README nennt Wartungsverzögerungen |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-API; **40 %–80 %+** auf wiederkehrendem JSON | Hervorragend für wiederkehrende `pods_list`-/`events_list`-JSON-Arrays, **faltet Schicht-1-Schemas nicht**, hilft weniger bei unstrukturiertem `pods_log`-Text |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) per `<0,2ms` BM25 + `minify_tool_schema()` + `16KB`-Limit + `token-autopsy` | **94,5 %** auf K8s (`7.094 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (kann kein Remote-In-Cluster-HTTP/SSE-`kubernetes-mcp-server` proxien); erfordert **Python >=3.11**; harte **`16KB`-Kürzung** kappt lange Pod-Listen/Logs statt verlustfreier Terse-Kodierung |

### Remote-Cluster-HTTP vs. lokales `kubeconfig` `stdio`

Da `containers/kubernetes-mcp-server` sowohl **lokal über `stdio`** (mit Zugriff auf `~/.kube/config`) als auch **remote über Streamable HTTP/SSE** in einem Cluster oder auf einem Bastion-Host laufen kann, sollten Sie gezielt wählen:
- **Lokaler `stdio`-Modus:** `hardfence mcp-diet` faltet `23` (oder `66+`) Tools auf `387` Tokens pro Runde (`-94,5 %`) und deckelt versehentliche `pods_list`-/`pods_log`-Fluten bei `16KB`. Stapeln Sie **Terse** darunter, falls Sie verlustfreie große Pod-Tabellen brauchen.
- **Remote-HTTP/SSE-Cluster-Endpunkt:** `hardfence` ist heute `stdio`-only; nutzen Sie **Atlassian Labs `mcp-compressor`** (`--shrinkfit` aktiviert) oder **`mcpproxy-go`**.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsleitfaden

```bash
# 1. Lokale stdio-MCP-Schemas offline messen (prüfen, ob optionale K8s-Toolsets aktiv sind)
uvx hardfence mcp-audit

# 2. 7-Tage-Token-Verschwendung zuordnen (Schema-Cache-Misses vs. pods_list/pods_log-Dumps)
uvx hardfence autopsy --days 7
```

**Kubernetes-Kostenkontroll-Checkliste:**
1. **Ungenutzte optionale Toolsets deaktivieren**, sofern Sie nicht aktiv `tekton`, `kcp`, `otelcol` oder `alertmanagement` benötigen — bei `["core", "config"]` bleiben rohe Schemas auf `23` Tools (`7.094` Tokens) statt `66+` begrenzt.
2. **Erzwingen Sie immer `limit` (z. B. `20–50`), `pods_log` `tail` (Standard `100`; hohe `tail`-Werte meiden) und `nodes_log` `tailLines` (z. B. `100`, niemals `0`)** in Agenten-Anweisungen, damit `pods_list`, `pods_log` und `nodes_log` keinen kompletten Cluster-Zustand oder Multi-Megabyte-Log-Streams dumpen.
3. **Schicht 1 falten + Schicht 2 absichern:** Setzen Sie **`hardfence mcp-diet`** (`387` Tokens/Runde + `16KB`-Leitplanke) für lokale `stdio`-`kubeconfig`-Workflows ein, **`mcp-compressor`** für Remote-HTTP-Endpunkte, und stapeln Sie **Terse**, wenn Sie große strukturierte Cluster-Tabellen verlustfrei auswerten.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kürzt `minify_tool_schema()` Kubernetes MCP um 46,2 % (`7.094 -> 3.818`), obwohl es kein `outputSchema` gibt?
`containers/kubernetes-mcp-server` erzeugt doppelte `description`- und `pattern`-Regex-Strings sowohl auf Root-`inputSchema`-Ebene (`depth=0`) als auch innerhalb einzelner `properties.*` (`depth=1`), zusätzlich zu wiederholter `fieldSelector`-, `limit`- und `continue`-Paginierungs-Prosa über sieben Listen-/Top-Tools hinweg. Das Entfernen der Root-Duplikation und Straffen langer Prosa streicht `3.276` Tokens (`-46,2 %`), während BM25-Faltung die vollen `7.094` auf `387` senkt (`-94,5 %`).

### 2. Wie viele Tools exponiert `kubernetes-mcp-server`, wenn optionale Toolsets aktiviert sind?
Die Basislinie von `23` Tools (`7.094` Tokens) deckt nur die standardmäßigen Toolsets `["core", "config"]` ab (`pkg/config/config.go`). Das Einschalten optionaler Toolsets (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) fügt `43+` zusätzliche Tools hinzu — über `66` Tools hinaus und über Cursors `40`-Tool-Limit.

### 3. Warum verbrennen `pods_list` und `resources_list` selbst nach Schema-Faltung so viele Tokens?
Schicht-2-Antwort-Bloat: Kubernetes-API-Objekte enthalten ausführliche `metadata.managedFields`, `status.conditions` und `last-applied-configuration`-Annotationen. Übergeben Sie immer `limit` und `labelSelector`/`fieldSelector`-Filter, vermeiden Sie `nodes_log(tailLines=0)` sowie große `pods_log(tail=...)`-Werte (Standard `100`) und nutzen Sie eine `16KB`-Kürzungs-Leitplanke (`hardfence mcp-diet`) oder `--shrinkfit` (`mcp-compressor`) als Sicherheitsnetz.

### 4. Kann `hardfence` einen `kubernetes-mcp-server` proxien, der remote über HTTP in einem Cluster läuft?
Nein. Der `mcp-diet`-Proxy von `hardfence` ist strikt `stdio`-only und erfordert Python `>=3.11`. Er funktioniert, wenn `kubernetes-mcp-server` lokal über `stdio` läuft, während Remote-Streamable-HTTP- oder SSE-Deployments `Atlassian Labs mcp-compressor` oder `mcpproxy-go` nutzen sollten.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [Docker MCP (`3.232` Tokens)](../tools/docker.md) · [AWS MCP (`2.266` Tokens)](../tools/aws.md) · [Azure MCP (`48.933` Tokens)](../tools/azure.md)
