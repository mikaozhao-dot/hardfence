**Sprachen:** [English](../../en/tools/docker.md) | [简体中文](../../zh-CN/tools/docker.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Docker MCP Token-Verbrauchs-Benchmark: 19 Tools, 3.232 Tokens pro Runde und warum Schicht-2-Log-Dumps stärker ins Gewicht fallen

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Im Vergleich zu ausufernden SaaS-Katalogen wie Linear (`77.477` Tokens) oder Jira (`22.490` Tokens) wirkt `ckreiling/mcp-server-docker` auf den ersten Blick trügerisch leichtgewichtig: **19 Tools mit insgesamt 3.232 Roh-Eingabe-Tokens pro Runde**. Warum sprengt Docker in echten DevOps-Sessions dennoch regelmäßig die Kontextfenster von Coding-Agenten?

Die Schema-Extraktion erzählt eine klare zweiteilige Geschichte. Erstens stammen **48,0 % des Vorab-Schema-Gewichts von Docker MCP aus drei kopierten Container-Pydantic-Schemas**, und reine Prosa-Minimierung kürzt fast nichts (`-2,5 %`). Zweitens spart das *isolierte* Falten von Docker zwar nur bescheidene `2.845` Tokens pro Runde (`-88,0 %`), doch **Schicht-2-Laufzeit-Dumps** (`fetch_container_logs` mit `tail="all"` und `list_containers(all=True)`) kippen in einem einzigen Aufruf routinemäßig Dutzende oder Hunderte Kilobyte an Logs und gestopptem Container-JSON in den Verlauf.

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Öffentliche Repository-Schema-Extraktion`** (`public_repo_extracted`)
- **Evidenz-Referenz:** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (Commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| Kennzahl | Messwert | Anmerkungen |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **19** | Deutlich unter Cursors 40-Tool- und OpenAI/VS Codes 128-Funktionslimit |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **3.232** Tokens/Runde | `23.868` rohe UTF-8-JSON-Bytes, extrahiert aus Pydantic-Tool-Modellen |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **170** Tokens/Tool | Verzerrt durch 3 schwere Container-Lifecycle-Tools (`495–544` Tokens je Tool) |
| **Minimiertes Gewicht (`minified_tokens`)** | **3.151** Tokens/Runde | Nur **`-2,5 %`** (`-81` Tokens) via `minify_tool_schema()` — kein Prosa-/Metadaten-Ballast zu entfernen |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-88,0 %** | `3.232 -> 387` Tokens/Runde (`2.845` Tokens Einsparung allein) |
| **Diagnose-Tags (`bloat_tags`)** | `Deep schemas` | Verschachtelte Pydantic-`anyOf[..., null]`-Blöcke in den Container-Erstellungs-Tools |

### Ehrliche Bewertung: Einzelbetrieb vs. Multi-Server-Stack

Man sollte bei der Größenordnung ganz ehrlich bleiben: Wenn `mcp-server-docker` der **einzige** MCP-Server in Ihrer Konfiguration ist, werden `3.232` Tokens pro Runde ein 200k-Kontextfenster in Runde 1 nicht sprengen — das Falten spart `2.845` Tokens/Runde (`-88,0 %`). Seine Schicht-1-Kosten werden erst relevant, wenn Docker in einem echten Engineering-Stack neben `kubernetes` (`7.094`), `github`, `linear` (`77.477`) oder `azure` (`48.933`) läuft — analog zu unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 Tools, 99.331 Tokens pro Runde -> 387 gefaltet, -99,6 %**, sowie optional `comfy-mcp` mit `39` Tools ≈ `19.341` Tokens pro Runde). Speziell bei Docker ist **Schicht-2-Ausgabesicherheit** mindestens genauso wichtig wie Schicht-1-Faltung.

---

## Warum Docker MCP sich so verhält: Zweischicht-Kostenaufschlüsselung

### Schicht 1: 48,0 % Schema-Gewicht in 3 kopierten Pydantic-Container-Tools

Die Inspektion der `19` aus `src/mcp_server_docker/server.py` extrahierten Schemas erklärt, warum `minify_tool_schema()` nur `-2,5 %` erreicht (`3.232 -> 3.151` Tokens):

1. **Null Framework-Metadaten-Rauschen:** Anders als FastMCP- oder TypeScript-SDK-Server, die `outputSchema`, `annotations` und `_meta` ausgeben, emittiert `ckreiling/mcp-server-docker` **`0/19` `outputSchema`**, **`0/19` `annotations`** und **`0/19` `_meta`**-Blöcke. Die gesamte Beschreibungsprosa über alle 19 Tools beträgt nur **`170` Tokens**.
2. **Drei duplizierte Pydantic-`anyOf`-Container-Schemas (`1.550 / 3.232 = 48,0 %`):** Knapp die Hälfte des gesamten Server-Token-Fußabdrucks stammt aus `recreate_container` (`544`), `run_container` (`511`) und `create_container` (`495`). Jedes Tool dupliziert exakt dieselben Pydantic-generierten optionalen Union-Wrapper (`anyOf: [{type: ...}, {type: "null"}]`) für `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes` und `labels`. Allein der `ports`-Parameter expandiert auf ein **4-stufig verschachteltes Schema** (`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`).
3. **Warum Minimierung hier scheitert:** Da es keine aufgeblähten Docstrings oder `outputSchema`-Blöcke zum Entfernen gibt, kann nur **Lazy Tool Folding** (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` oder `defer_loading`) diese `3.232` Tokens unter `400` drücken.

#### Die 5 schwersten Tools in `ckreiling/mcp-server-docker`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Strukturelle Ursache |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | Duplizierte Pydantic-Container-Config (`ports` 4-Ebenen-`anyOf`, `environment`, `volumes`, `labels`) + optionales `container_id` |
| 2 | `run_container` | **511** | **511** | Identisches tief verschachteltes `anyOf[..., null]`-Parameterschema; `0` Tokens durch Minimierung kürzbar |
| 3 | `create_container` | **495** | **495** | Identischer Container-Parameterbaum ohne Auto-Start; `0` Tokens durch Minimierung kürzbar |
| 4 | `list_images` | **208** | **177** | `filters`-`anyOf`-Objekt (`dangling`, `label`, `reference`) + `all`/`name`-Optionen |
| 5 | `create_network` | **162** | **162** | Nullfähige Pydantic-Felder `driver`, `internal`, `labels`, `options` |

### Schicht 2: `fetch_container_logs(tail="all")` & `list_containers(all=True)` als Kontextbomben

In Docker-Debugging-Schleifen ist **Schicht 2 (`tools/call`-Ausgabe)** der primäre Kostentreiber:
- **`fetch_container_logs`:** Standardwerte oder Aufrufe mit `tail="all"` (oder `tail=5000`) auf einem abstürzenden Microservice kippen massive Stacktraces, sich wiederholende Healthcheck-Zeilen und ANSI-Farbsequenzen direkt ins Prompt-Transkript.
- **`list_containers(all=True)` / `list_images(all=True)`:** Auf einer aktiven Workstation oder einem CI-Runner mit Dutzenden beendeten Containern und verwaisten Build-Layern injiziert die Rückgabe vollständiger unpaginierter Container-/Image-Metadatenobjekte sich wiederholende JSON-Schlüssel, die in jeder folgenden Debug-Runde erneut abgespielt werden.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Serverseitig Anthropic API / Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Anbietergebunden an Anthropic API & Claude Code; **kappt oder komprimiert keine `fetch_container_logs`-Schicht-2-Fluten** |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade + optional `--shrinkfit` (>20.000 chars) | **70 %–97 %** vorab; `--shrinkfit` deckelt >20k-Ausgaben | Native Rust/PyO3/napi-rs-Abhängigkeiten; keine Offline-Sitzungskosten-Autopsie oder Cache-Kollaps-Forensik |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA-Quarantäne & SARIF | Hohe Vorab-BM25-Reduktion in Multi-Server-Stacks | Permanenter Daemon + Quarantäne-Freigaben sind schwergewichtig für einen 19-Tool-Docker-Server; keine verlustfreie Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Isoliert Server in Namespaces/Workspaces mit Pro-Tool-Schaltern | Abhängig von manueller Workspace-Aufteilung | **Ironische Abhängigkeit:** MetaMCP benötigt selbst Docker + DB; keine BM25-Faltung pro Runde im Workspace; Upstream-README nennt Wartungsverzögerungen |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-API; **40 %–80 %+** auf wiederkehrenden JSON-Arrays | Ideal für `list_containers`-/`list_images`-JSON-Arrays, **weniger wirksam bei unstrukturiertem `fetch_container_logs`-Text**, lässt Schicht 1 unangetastet |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde), `<0,2ms` BM25 + `16KB` (`16.384 B`) Kürzungs-Leitplanke + `token-autopsy` | **88,0 %** auf Docker (`3.232 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (keine Web UI, kein `HTTP` oder OAuth); erfordert **Python >=3.11**; harte **`16KB`-Kürzung** kappt Endzeilen riesiger Logs/Listen statt verlustfreier Terse-Kodierung |

### Die richtige Schutzmaßnahme für Docker wählen

- Wenn Ihr Hauptproblem **unbegrenzter `fetch_container_logs`-Text** ist, verhindern die `16KB`-Grenze (`16.384`-Byte-Limit) von `hardfence mcp-diet` oder `mcp-compressor --shrinkfit` (>20k chars), dass ein einziger abgestürzter Container 150k Tokens in den Kontext kippt — während `defer_loading` und `MetaMCP` null Schicht-2-Ausgabeschutz bieten.
- Wenn Sie häufig **große strukturierte `list_containers`- oder `list_images`-Arrays** ohne Kürzung prüfen, stapeln Sie **Terse** unter `mcp-diet` oder `mcp-compressor`.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsleitfaden

Prüfen Sie Ihren Docker- + DevOps-MCP-Stack lokal in unter einer Minute:

```bash
# 1. Alle lokalen stdio-MCP-Schemas offline messen (Docker + K8s + GitHub usw.)
uvx hardfence mcp-audit

# 2. Prüfen, ob Container-Logs oder Schema-Cache-Misses Ihre letzten 7 Tage dominierten
uvx hardfence autopsy --days 7
```

**Praktische Docker-Empfehlungen:**
1. **Docker allein eingebunden?** Betreiben Sie kein Over-Engineering auf Schicht 1 — setzen Sie einfach `tail=100` (niemals `"all"`) bei `fetch_container_logs` und `all=False` bei `list_containers`, oder nutzen Sie `hardfence mcp-diet` gezielt wegen seiner `16KB`-Ausgabe-Leitplanke.
2. **Docker kombiniert mit `kubernetes`, `aws`, `linear` oder `github`?** Falten Sie den gesamten lokalen `stdio`-Stack hinter **`hardfence mcp-diet`** (`387` Tokens/Runde gesamt über alle Server) oder **`mcp-compressor`**.
3. **Verlustfreie Container-/Image-JSON-Arrays benötigt?** Stapeln Sie **Terse** unter Ihrem Schicht-1-Proxy.

---

## Häufig gestellte Fragen (FAQ)

### 1. Lohnt es sich, Docker MCP mit 3.232 Tokens pro Runde allein zu falten?
Alleinstehend spart das Falten von `ckreiling/mcp-server-docker` `2.845` Tokens pro Runde (`3.232 -> 387`, `-88,0 %`), was im Vergleich zu `linear` (`77.477`) oder `azure` (`48.933`) bescheiden wirkt. Das Falten von Docker wird in zwei Fällen richtig wertvoll: wenn Docker neben anderen schweren DevOps-MCPs (`kubernetes`, `aws`, `github`) läuft, und wenn die `16KB`-Antwortkürzungs-Leitplanke von `mcp-diet` `fetch_container_logs` absichern soll.

### 2. Warum hat `minify_tool_schema()` Docker MCP nur um 2,5 % reduziert (`3.232 -> 3.151`)?
Weil `ckreiling/mcp-server-docker` bereits minimale Beschreibungen (`170` Tokens insgesamt über `19` Tools) und null `outputSchema`/`annotations`/`_meta`-Blöcke besitzt. Fast die Hälfte seiner Tokens (`1.550 / 3.232 = 48,0 %`) steckt in strukturellen Pydantic-`anyOf[..., null]`-Definitionen, die über `recreate_container`, `run_container` und `create_container` wiederholt werden — welche eine Minimierung nicht sicher löschen kann, ohne die Validierung zu brechen.

### 3. Was ist die größte Schicht-2-Token-Falle bei Docker MCP?
`fetch_container_logs` mit `tail="all"` (oder hohen Zeilenzahlen) sowie `list_containers(all=True)` auf Hosts mit vielen beendeten Containern. Ein einziger verrauschter Stacktrace-Dump wird in jeder Folgerunde bis zur Kontext-Kompaktierung erneut abgespielt.

### 4. Wurden diese Docker-Zahlen an einem laufenden Docker-Daemon gemessen oder aus dem Quellcode extrahiert?
Es handelt sich um Metriken aus einer **Öffentlichen Repository-Schema-Extraktion (`public_repo_extracted`)**, direkt abgeleitet aus `ckreiling/mcp-server-docker` (`src/mcp_server_docker/server.py`, Commit `57a7df208fdc2362505835f670e53c66f3717c48`) mithilfe der deterministischen Formel `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [Kubernetes MCP (`7.094` Tokens)](../tools/kubernetes.md) · [AWS MCP (`2.266` Tokens)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
