**Sprachen:** [English](../../en/tools/aws.md) | [简体中文](../../zh-CN/tools/aws.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) Token-Verbrauchs-Benchmark: Prompt-Handbuch-Bloat, Monorepo-Wildwuchs & Batch-CLI-Payloads

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet. `hardfence` ist heute strikt `stdio`-only (keine Web UI, kein Remote-Streamable-HTTP- oder OAuth-Proxy), erfordert Python `>=3.11` und erzwingt eine harte `16KB`-Antwortkürzung (`16.384` Bytes) statt verlustfreier JSON-Serialisierung. Alle Schema-Zahlen lassen sich offline via `uvx hardfence mcp-audit` prüfen.

> **Datenquelle — Öffentliche Repository-Schema-Extraktion (`public_repo_extracted`):** Anders als Live-Messungen auf der Workstation, die aktive Cloud-Zugangsdaten erfordern, wurden alle AWS-MCP-Token-Zahlen in diesem Benchmark direkt aus dem öffentlichen Upstream-Repository [`awslabs/mcp`](https://github.com/awslabs/mcp) bei Commit `6c9aade7988bd352dd7a77427e60efbc087e078a` (`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`) extrahiert und mit dem deterministischen Token-Schätzer von `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`) berechnet.

---

## Zusammenfassung & Benchmark-Snapshot

Auf den ersten Blick wirkt `aws-api-mcp-server` im Vergleich zu ausufernden Multi-Endpunkt-Cloud-MCP-Servern täuschend klein. Statt pro AWS-Dienst oder API-Aktion ein eigenes MCP-Tool zu registrieren, haben die AWS Labs die gesamte AWS-CLI-Oberfläche hinter **3 Meta-Tools** komprimiert (`suggest_aws_commands`, `call_aws` und `get_execution_plan`).

Dennoch verbrauchen diese **3 Tools `2.266` Roh-Tokens pro Runde** — im Schnitt **`755` Tokens pro Tool**, mehr als doppelt so dicht pro Tool wie [Azure MCP](../tools/azure.md) (`368` Tokens/Tool) und [Cloudflare MCP](../tools/cloudflare.md) (`320` Tokens/Tool). Noch aufschlussreicher: Eine deterministische Schema-Minimierung (`minify_tool_schema()`) streicht **85,4 %** dieses Gewichts (`2.266 → 331` Tokens) und beweist damit, dass fast die gesamte Vorab-Steuer von `aws-api-mcp-server` aus **Prompt-Engineering-Prosa** besteht und nicht aus Parameterkomplexität.

| Kennzahl | Messwert | Anmerkungen |
|---|---:|---|
| **Datenquelle** | `Öffentliche Repository-Schema-Extraktion` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **Exponierte Tools (`tools/list`)** | `3` | `suggest_aws_commands`, `call_aws`, `get_execution_plan` |
| **Rohe Vorab-Schema-Steuer** | `2.266` Tokens/Runde | Wird bei jedem Turn 1 & Cache-Miss neu injiziert |
| **Durchschnittliche Tokens / Tool** | `755` Tokens | Höchste Prosa-Dichte pro Tool unter den Cloud-MCPs |
| **Minimierte Schema-Tokens** | `331` Tokens | **`-85,4 %`** allein durch Entfernen von Prosa & Docstrings |
| **Gefaltete Proxy-Tokens (`hardfence mcp-diet`)** | `387` Tokens/Runde | Fester Mikrokernel `mcp_discover` + `mcp_invoke` (`-82,9 %`) |
| **Erkannte Bloat-Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas` | Wiederholte Deprecation-Banner + Inline-CLI-Handbücher |

Rechnen wir bei einem einzelnen Server ganz ehrlich: Wenn `aws-api-mcp-server` der **einzige** MCP-Server in Ihrer `.mcp.json` ist, senkt das Falten hinter `hardfence mcp-diet` den Bedarf von `2.266 → 387` Tokens/Runde (`-82,9 %`, spart `1.879` Tokens/Runde) — was tatsächlich `56` Tokens schwerer ist als reine Schema-Minimierung (`331` Tokens) und einen Discovery-Roundtrip hinzufügt. Das Falten von `aws` allein wird **nicht** isoliert zum Gamechanger — es zahlt sich aus, sobald `aws-api-mcp-server` in einem echten DevOps-Stack neben `aws-iac-mcp-server` (`8` Tools, `4.770` Roh-Tokens), [Kubernetes MCP](../tools/kubernetes.md) (`23` Standard-Tools, `7.094` Roh-Tokens), [Azure MCP](../tools/azure.md) (`133` Tools, `48.933` Roh-Tokens) und [Cloudflare MCP](../tools/cloudflare.md) (`172` Tools, `55.112` Roh-Tokens) sitzt. Auf unserer 5-Server-Workstation-Referenz (`193` Tools = `99.331` Tokens/Runde über `davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502` und `gbrain` `9`/`3.471`) hält `mcp-diet` den gesamten Vorab-Fußabdruck konstant bei **`387` Tokens/Runde (`-99,6 %`)**.

---

## Architektur, Deprecation-Hinweis & `top_heavy_tools`-Aufschlüsselung

Jedes einzelne von `aws-api-mcp-server` exponierte Tool ist im Folgenden exakt aufgeschlüsselt:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Minimierungs-Delta | Primärer Bloat-Mechanismus |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89,9 %` | `3.000`-chars-Prompt-Handbuch + `9` natürlichsprachliche Abfragebeispiele |
| `call_aws` | `907` | `152` | `-83,2 %` | `2.791`-chars-Syntaxleitfaden, Shell-Restriktionen & `anyOf`-Union-Typen |
| `get_execution_plan` | `424` | `85` | `-80,0 %` | `1.305`-chars-Workflow-Vorgabe + Deprecation-Header |
| **Gesamt (`3` Tools)** | **`2.266`** | **`331`** | **`-85,4 %`** | **Prompt-Prosa macht >85 % des Schema-Gewichts aus** |

Bei der direkten Prüfung des extrahierten `server.py`-Schemas stechen drei strukturelle Befunde hervor:

1. **Identische `DEPRECATION NOTICE` `3/3`-mal kopiert:** Jedes einzelne Tool (`suggest_aws_commands`, `call_aws` und `get_execution_plan`) beginnt mit exakt derselben 3-zeiligen `DEPRECATION NOTICE`, die davor warnt, dass `aws-api-mcp-server` das Entwicklungsende erreicht, und das LLM anweist, den Nutzer am Ende des Gesprächs mit einem Link zu `src/aws-api-mcp-server/MIGRATION.md` auf die Migration zum neueren vereinheitlichten AWS MCP Server hinzuweisen. Diese Textschablone über alle drei Tools zu wiederholen verschwendet in jeder Runde Tokens.
2. **Inline-Prompt-Handbücher getarnt als Beschreibungen:** `suggest_aws_commands` bettet `IMPORTANT`, `DO NOT use`, `Best practices for query formulation`, `CRITICAL: Query Granularity`, eine 4-stufige EC2/EBS-Zerlegung und **9 komplette Beispielabfragen** (`3.000` chars insgesamt) ein, obwohl sein `inputSchema` ein einzelner `query`-String (`maxLength: 2000`) ist. Ähnlich verbraucht `call_aws` `2.791` chars, um das Modell über Einzel- vs. Batch-Aufrufe, `--region *` und verbotene Shell-Operatoren (`|`, `grep`, `awk`, `>`, `$()`) zu belehren, während sein Schema `cli_command` in `anyOf[string, array<string>]` und `max_results` in `anyOf[integer, null]` verpackt.
3. **Monorepo-Wildwuchs innerhalb von `awslabs/mcp`:** Teams bleiben selten bei `aws-api-mcp-server`. Im selben `awslabs/mcp`-Monorepo liegen `aws-iac-mcp-server` (`8` Tools, **`4.770` Roh-Tokens**), `ccapi-mcp-server` (`14` Tools) und Dutzende dienstspezifische Server für IAM, EKS, S3, Lambda, CloudWatch und CDK. Schon das Einbinden von `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` stapelt unbemerkt `25` Tools und `>10.000` Tokens, noch bevor ein Kubernetes- oder Git-Server hinzukommt.

---

## Zweischicht-Kostenmechanik: Warum `aws-api-mcp-server` trotzdem Kontext verbrennt

### Schicht 1: Prompt-Cache-Kollaps & Monorepo-Stapelung
Weil `2.266` Tokens neben `55.112`-Token-Katalogen bescheiden wirken, übersehen Entwickler AWS in `.mcp.json` häufig. Schicht-1-Verschwendung verstärkt sich jedoch an zwei Stellen:
- **Multi-Server-Präfix-Sensitivität:** Das Hinzufügen oder Umschalten eines beliebigen `awslabs/mcp`-Service-Servers ordnet das kombinierte Tool-Listen-Präfix um oder verändert es und invalidiert Anthropic- oder OpenAI-Prompt-Caches über die gesamte Konversation hinweg.
- **5-Minuten-TTL-Ablauf während Terraform-/CloudFormation-Applies:** Infrastruktur-Workflows pausieren häufig, während Stacks konvergieren oder auf CI-Checks warten. Jede Pause über 5 Minuten lässt das gecachte Präfix ablaufen und verwandelt die nächste Statusabfrage in einen frischen Cache-Write über alle eingebundenen DevOps-Schemas.

### Schicht 2: `tools/call`-Payload-Schneeball (`--region *` & Batch-Fan-Out)
Die weitaus größere Gefahr in `aws-api-mcp-server` lauert in **Schicht 2 (`tools/call`)**. In `call_aws` weist die Beschreibung das Modell ausdrücklich an:
- `--region *` zu nutzen, um einen Befehl über **alle aktivierten AWS-Regionen** auszuführen, statt Region für Region abzufragen.
- Wann immer möglich **Arrays unabhängiger Befehle** im Batch-Modus an `cli_command` zu übergeben.

Dieses Design spart Roundtrips — erzeugt aber gewaltige Antwortbomben. Ein einziger ungefilterter `call_aws(cli_command="aws ec2 describe-instances --region *")`, ein IAM-Policy-Tree-Dump oder ein CloudWatch-Log-Tail emittiert leicht **20KB–100KB+ verschachteltes AWS-JSON** in einer einzigen Tool-Antwort. Einmal im Nachrichtenverlauf gelandet, wird diese Nutzlast in jeder Folgerunde bis zur Kontext-Kompaktierung wiederholt.

---

## 6-Lösungen-Vergleichsmatrix für Cloud- & DevOps-MCP-Stacks

Alle sechs aktiv gepflegten Lösungen zur MCP-Token-Reduktion adressieren AWS-Workflows unterschiedlich:

| Lösung | Primäres Ziel | Lizenz / Laufzeit | Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse für AWS-Teams |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Schicht 1: Schemas | Proprietär; Anthropic API / Claude Code (`0` Proxy-Prozesse) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Gebunden an Claude API / Claude Code; nicht nutzbar in Cursor, Codex CLI oder Antigravity; keine Schicht-2-JSON-Kompression |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Schicht 1: Schemas | Apache-2.0; Rust-Kern + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; abstimmbar `low/medium/high/max`; optional `--shrinkfit` (>20k chars) | **70 %–97 %** Vorab-Reduktion | Benötigt kompilierte native Binaries; keine Offline-Nicht-MCP-Sitzungskosten-Autopsie oder Cache-Kollaps-Forensik |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Schicht 1: Schemas + Sicherheit | MIT; kompiliertes Go-Binary + eingebettete Web UI | `stdio`, `streamable-http`, `sse` | Daemon-BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA-Quarantäne + SARIF | Hohe Vorab-BM25-Einsparung (umgeht 40/128-Limits) | Daemon-Lifecycle + Quarantäne-Freigaben erhöhen Gewicht; keine verlustfreie Schicht-2-JSON-Kompression |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Schicht 1: Server-Isolation | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Isolierte Namespaces/Workspaces mit Pro-Tool-Schaltern & Metadaten-Overrides | Abhängig von Workspace-Aufteilung | Schwerer Docker/DB-Stack; keine BM25-Faltung pro Runde im aktiven Workspace; Upstream nennt Wartungsverzögerungen |
| **[Terse](https://github.com/inth3shadows/terse)** | Schicht 2: Tool-Antworten | MIT; Python (`terse-mcp==0.52.2`) transparenter Proxy | `stdio` | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`) + Cross-Call-Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | **0 %** Schicht-1-Schema-Faltung; einmaliger Format-Primer-Overhead; muss mit Schicht-1-Falter gestapelt werden |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT; reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde), `<0,2ms` BM25, `minify_tool_schema()`, `16KB`-Kürzung + `token-autopsy` | **`99,6 %`** auf 5-Server-Basis (`99.331 → 387`); **`82,9 %`** auf `aws` allein | **Nur `stdio`** (keine Web UI, kein Streamable HTTP oder OAuth); erfordert Python `>=3.11`; harte `16KB`-Kürzung verwirft überzählige Zeilen |

### Wo jeder Wettbewerber auf AWS gewinnt (und verliert)
- **Wann `Terse` glänzt:** Da AWS-CLI-JSON (`Reservations`, `Instances`, `SecurityGroups`, `Tags`) identische Schlüssel hundertfach wiederholt, komprimiert `Terse` `call_aws`-Antworten um **40 %–80 %+**, ohne ein einziges ARN oder Tag zu verlieren — anders als `hardfence`s harte `16KB`-Kürzung, die hintere Instanzen abschneidet und `--query` oder Paginierung erfordert.
- **Wann `mcp-compressor` oder `mcpproxy-go` gewinnt:** Folgt Ihre AWS-Migration `MIGRATION.md` in Richtung Remote-Streamable-HTTP-/OAuth-Endpunkte oder kombiniert Dutzende Community-IaC-Server mit nicht vertrauenswürdigen Docstrings, lösen die HTTP/OAuth-Unterstützung von `mcp-compressor` bzw. die TPA-Quarantäne und `call_tool_destructive`-Klassifizierung von `mcpproxy-go` Probleme, die `stdio`-only `hardfence` nicht berühren kann.
- **Wann `hardfence` gewinnt:** Wenn Sie lokale `stdio`-AWS-, IaC-, Kubernetes- und Git-Server über Cursor, Claude Code und Codex CLI ohne PyPI-Drittabhängigkeiten betreiben, `mcp-diet` den gesamten Stack auf `387` Tokens/Runde glätten soll und `token-autopsy` prüfen soll, ob CLI-Ausgaben oder Cache-Abläufe Ihren Kostensprung verursacht haben.

---

## 60-Sekunden-CLI-Selbsttest & Szenario-Entscheidungsleitfaden

Messen Sie Ihren realen AWS- + DevOps-MCP-Fußabdruck offline in unter einer Minute (null Netzwerkaufrufe):

```bash
# 1. Turn-1-Schema-Steuer jedes konfigurierten stdio-MCP-Servers prüfen
uvx hardfence mcp-audit

# 2. 7 Tage realen Sitzungsverbrauch zuordnen (Schema vs. Schicht-2-Payloads vs. Cache-Misses)
uvx hardfence autopsy --days 7

# 3. Schwere Multi-Server-stdio-Stacks hinter dem 387-Token-Mikrokernel falten (reversibel)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Entscheidungsmatrix für AWS-Ingenieure
1. **Nur `aws-api-mcp-server` (`3` Tools) allein im Einsatz:** Direkt belassen, `--query`-JMESPath-Filter sowie `max_results` erzwingen und mit **Terse** einwickeln, falls `call_aws`-Ausgaben die Historie aufblähen.
2. **Betrieb von `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes/Cloudflare lokal über `stdio`:** Aktivieren Sie **`hardfence mcp-diet`** (oder **`mcp-compressor`**), um den gesamten Stack auf `~387` Tokens/Runde zusammenzufalten, und stapeln Sie **Terse** darunter für verlustfreie AWS-JSON-Payloads.
3. **Ausschließlich auf Claude Code standardisiert:** Nutzen Sie **Anthropic Tool Search (`defer_loading: true`)** ohne Proxy-Prozesse.
4. **Migration auf Remote-HTTP/OAuth-AWS-MCP-Endpunkte oder nicht auditierte Community-IaC-Server:** Wählen Sie **`mcp-compressor`** (`HTTP/OAuth + --shrinkfit`) oder **`mcpproxy-go`** (TPA-Quarantäne + Destructive-Tool-Gates).
5. **Trennung von AWS-Produktionsbetrieb und Frontend-Coding in einer GUI:** Nutzen Sie **MetaMCP**-Workspaces, damit AWS-Tools bei fachfremden Aufgaben nie laden.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum kommt `aws-api-mcp-server` auf durchschnittlich 755 Tokens pro Tool, obwohl es nur 3 Tools hat?
Über **85 %** seines `2.266`-Token-Fußabdrucks stammen aus Prompt-Engineering-Prosa innerhalb von `description`-Feldern: Alle `3` Tools wiederholen eine identische 3-zeilige `DEPRECATION NOTICE`, `suggest_aws_commands` bettet `9` natürlichsprachliche Abfragebeispiele und Granularitätsregeln (`3.000` chars) ein, und `call_aws` enthält Batch-/Shell-Einschränkungen (`2.791` chars). Der Lauf von `minify_tool_schema()` senkt den Server von `2.266` auf `331` Tokens (`-85,4 %`).

### 2. Lohnt sich das Falten von `aws-api-mcp-server` allein über einen Proxy?
Alleinstehend reduziert `hardfence mcp-diet` `aws-api-mcp-server` von `2.266 → 387` Tokens/Runde (`-82,9 %`, spart `1.879` Tokens/Runde) bei einem zusätzlichen Discovery-Aufruf (`387` ist etwas höher als `331` Tokens nach reiner Minimierung). Das Falten lohnt sich klar, sobald `aws-api-mcp-server` mit `aws-iac-mcp-server` (`4.770` Tokens), `ccapi-mcp-server` (`14` Tools), Kubernetes, Azure oder Cloudflare in einer `.mcp.json` gestapelt wird.

### 3. Was verursacht Schicht-2-Token-Explosionen in AWS-MCP-Workflows?
`call_aws` ermutigt ausdrücklich zu `--region *` (Multi-Region-Fan-Out) und Batch-Arrays von CLI-Befehlen. Ungefilterte `describe-*`- oder Log-Befehle über alle aktivierten Regionen liefern häufig `20KB–100KB+` AWS-JSON pro Runde, die über jede Folgerunde hinweg erneut abgespielt werden, sofern nicht per AWS-CLI-`--query` / `max_results` gefiltert, mit `Terse` verlustfrei komprimiert oder durch `mcp-diet` bei `16KB` gedeckelt wird.

### 4. Erhält `aws-api-mcp-server` noch aktive Feature-Updates?
Nein — jedes Tool-Schema im extrahierten Commit (`6c9aade7988bd352dd7a77427e60efbc087e078a`) beginnt mit `DEPRECATION NOTICE: The AWS API MCP server is entering end of development` und verweist Nutzer auf `src/aws-api-mcp-server/MIGRATION.md`, um auf den neueren AWS MCP Server zu migrieren.

---

## Verwandte Benchmarks
- [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Azure MCP (`Azure/azure-mcp`) Token-Benchmark](../tools/azure.md)
- [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) Token-Benchmark](../tools/cloudflare.md)
- [Kubernetes MCP (`containers/kubernetes-mcp-server`) Token-Benchmark](../tools/kubernetes.md)
