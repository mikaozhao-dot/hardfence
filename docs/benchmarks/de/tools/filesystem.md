**Sprachen:** [English](../../en/tools/filesystem.md) | [简体中文](../../zh-CN/tools/filesystem.md) | Deutsch · **Navigation:** [Deutscher Benchmark-Index](../index.md) | [Dev- & Cloud-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md) | [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)

# Filesystem MCP Token-Verbrauchs-Benchmark: 5.769 Schema-Tokens (und warum Schicht-2-Datei-Replay Sessions trotzdem sprengt)

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des Open-Source-Projekts [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (MIT-Lizenz, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede nachfolgende Alternative wird fair mit ihren realen Stärken, Kompromissen und Repository-Links bewertet (`stdio`-only bei `hardfence`, `Python >=3.11` nötig, keine `Web UI`/kein `HTTP`, `16KB`-Limit), und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Auf den ersten Blick wirkt der offizielle Referenzserver [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) wie das Musterbeispiel für schlankes MCP-Design. In einer Live-`stdio`-Messung verbrauchen seine **`16` Tools `5.769` Tokens pro Runde (`361` Tokens pro Tool)** — weit weniger als `sentry` (`90.743` Tokens) oder `github` (`48.589` Tokens).

Dennoch offenbart `@modelcontextprotocol/server-filesystem` **zwei entscheidende Lehren**, die KI-Entwicklungsteams oft unvorbereitet treffen. Erstens sind in **Schicht 1 (`tools/list`)** mehr als die Hälfte dieser `5.769` Tokens gar keine Eingabeparameter: Prosabeschreibungen (`1.503` Tokens), `outputSchema` (`1.024` Tokens), `annotations` (`437` Tokens) und `title` (`71` Tokens) überwiegen gegenüber `inputSchema` (`2.259` Tokens), sodass deterministische Bereinigung (`minify_tool_schema()`) ganze **-67,7 %** auf `1.863` Tokens einspart — und `hardfence mcp-diet` alle `16` Tools auf **`387` Tokens (`-93,3 %`)** faltet. Zweitens ist `filesystem` der klassische **„Niedrige Schicht 1, explosive Schicht 2“**-Server: Ein einziger unachtsamer Aufruf von `read_text_file`, `read_media_file` oder ein ungefiltertes `directory_tree` injiziert Dutzende Kilobyte bis Megabyte an hartnäckiger Nutzlast, die in jeder Folgerunde erneut abgespielt wird.

---

## Datenquelle & Benchmark-Zusammenfassung

- **Datenquelle:** **`Lokale Workstation-Messung`** (`local_measured`)
- **Evidenz-Referenz:** Lokale `stdio`-Messung (`mcp_probe.probe_server`): `npx -y @modelcontextprotocol/server-filesystem /tmp`
- **Deterministische Token-Formel:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` auf kompaktem UTF-8-JSON (identisch für alle 50 Tools in dieser Matrix)
- **Hinweis zu Katalog-Altlasten:** Obwohl `@modelcontextprotocol/server-filesystem` nur `16` Tools registriert, behält es ein veraltetes Duplikat bei: `read_file` (`302` roh / `150` minimiert) trägt die Beschreibung `"Read the complete contents of a file as text. DEPRECATED: Use read_text_file instead."` parallel zu `read_text_file` (`401` roh / `157` minimiert).

| Kennzahl | Messwert | Technische Auswirkung |
| :--- | ---: | :--- |
| **Exponierte Tools (`tool_count`)** | **16** | Passt allein problemlos in die Limits von Cursor (`40`) und OpenAI (`128`) |
| **Rohes Schema-Gewicht (`raw_tokens`)** | **5.769** Tokens/Runde | `19.634` Bytes kompaktes JSON werden in Runde 1 gesendet, noch bevor eine Datei geöffnet wird |
| **Durchschnittsgewicht (`avg_tokens_per_tool`)** | **361** Tokens/Tool | Höherer Pro-Tool-Schnitt als `github` (`308`) durch Prosa + `outputSchema` |
| **Minimiertes Gewicht (`minified_tokens`)** | **1.863** Tokens/Runde | **-67,7 %** durch `minify_tool_schema()` — eine der höchsten Minimierungsquoten im Benchmark |
| **Gefaltetes Proxy-Gewicht (`folded_tokens`)** | **387** Tokens/Runde | `mcp_discover` + `mcp_invoke` Mikrokernel (`hardfence mcp-diet`) |
| **Gesamtreduktion Runde 1 (`reduction_pct`)** | **-93,3 %** | `5.769 -> 387` Tokens pro Runde |
| **Diagnose-Tags (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | Nicht-Eingabe-Metadaten (`3.035` Tokens) übersteigen `inputSchema` (`2.259` Tokens) |

Im Vergleich zu unserer 5-Server-Workstation-Referenz (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 Tools, 99.331 Tokens pro Runde → 387 gefaltet, `-99,6 %`**) macht `filesystem` lediglich `5,8 %` dieses Turn-1-Fußabdrucks aus (und weniger als ein Drittel von `comfy-mcp` mit `39` Tools ≈ `19.341` Tokens pro Runde). In Kombination mit schweren Coding-Servern wie `github` oder `sentry` hält das Einsparen der `5.769` Tokens von `filesystem` Multi-Server-Kaltstarts dennoch schlank — und sein Schicht-2-Schutz zählt ungleich stärker.

---

## Warum Filesystem MCP Sessions verbrennt: Metadaten-Gewicht vs. Schicht-2-Schneeball

### Schicht 1: Warum Schema-Minimierung `-67,7 %` streicht (`5.769 -> 1.863` Tokens)

Die Analyse der rohen `tools/list`-Nutzlast von `@modelcontextprotocol/server-filesystem` erklärt, warum der Schnitt von `361` Tokens pro Tool trügerisch hoch ausfällt:

- **`inputSchema`: `2.259` Tokens (`39,2 %`)** über `16` Tools — kompakte Argumentverträge (`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description`: `1.503` Tokens (`26,1 %`)** — mehrsätzige Verhaltensanweisungen und Deprecation-Hinweise (`~94` Tokens/Tool).
- **`outputSchema`: `1.024` Tokens (`17,8 %`)** — strukturierte Rückgabeverträge, die Tools wie `read_media_file` aufblähen, ohne beim Befüllen der Parameter zu helfen.
- **`annotations`: `437` Tokens (`7,6 %`)** + **`title`: `71` Tokens (`1,2 %`)** + **`name`: `68` Tokens (`1,2 %`)**.

Zusammengenommen summieren sich **`description` + `outputSchema` + `annotations` + `title` auf `3.035` Tokens (`52,6 %`)** — mehr als die gesamte `inputSchema`-Fläche (`2.259` Tokens). Genau deshalb erzielt `minify_tool_schema()` noch vor jeder BM25-Faltung eine **Reduktion um -67,7 % (`5.769 -> 1.863` Tokens)**, und `mcp-diet` drückt alle `16` Tools auf `387` Tokens pro Runde (`-93,3 %`).

#### Die 5 schwersten Tools in `@modelcontextprotocol/server-filesystem`

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Struktureller Bloat-Treiber |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | Tiefe-3-Schema (`path`, `edits`-Array aus `{oldText, newText}`, `dryRun`) verpackt in lange Verhaltensregeln + `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | Tiefe-2-Schema (`path`, `excludePatterns`, `depth`) + ausführlicher JSON-Ausgabevertrag |
| 3 | `search_files` | **499** | **170** | Tiefe-2-Glob-Suchparameter (`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | Allein `outputSchema` verbraucht **`229` Tokens (>51 %)** gegenüber nur `88` Tokens für `inputSchema`; liefert Base64-Bild/Audio-Blöcke |
| 5 | `read_text_file` | **401** | **157** | Argumente `path`, `head` und `tail` nebst `outputSchema` und Prosa-Hinweisen (koexistiert mit veraltetem `read_file` bei `302` / `150`) |

### Schicht 2: Der Kontext-Replay-Schneeball (`read_text_file`, `directory_tree`, `read_media_file`)

Bei `@modelcontextprotocol/server-filesystem` ist **Schicht 2 (`tools/call`-Antworten) der eigentliche Kosten- und Kontextfenster-Killer**:

1. **Unbegrenzte Dateilesevorgänge (`read_text_file`, `read_file`, `read_multiple_files`):** Der Aufruf von `read_text_file` ohne `head`/`tail` auf einer `package-lock.json`, `.map`-Sourcemap, gebündelten `.min.js` oder einem 4.000-Zeilen-Generat kippt zehntausende Tokens in das Transkript.
2. **Base64-Medien-Blobs (`read_media_file`):** Das Lesen einer Bild- oder Audiodatei liefert Base64-kodierte Binärblöcke direkt innerhalb der MCP-Tool-Ausgabe.
3. **Ungefilterte Verzeichnisbäume (`directory_tree`, `search_files`):** Das Weglassen von `excludePatterns` (wie `node_modules`, `.git`, `dist`) oder `depth` in einem Monorepo flutet den Kontext mit tausenden JSON-Baumknoten.

Anders als ein Terminal-Scrollback verbleibt jede `tools/call`-Ausgabe im Sitzungsverlauf und wird **in jeder nachfolgenden Runde erneut abgespielt** — was Gesamteingabekosten vervielfacht (Schneeball-Replay) und Sessions vorzeitig in Kompaktierung oder Prompt-Cache-Kollaps treibt.

Hier greifen **die zweiteilige Abwehr von `hardfence` + `Terse`** sauber ineinander:
- **`mcp-diet` (`16KB`-Antwort-Leitplanke):** Jede über `mcp_invoke` zurückgegebene MCP-Tool-Antwort wird bei **`16KB` (`16.384 B`)** gedeckelt und versieht abgeschnittene Ausgaben automatisch mit Kürzungs-Metadaten sowie Paginierungs-/Slicing-Hinweisen (`limit`, `page`, `cursor`, `offset` / `head` & `tail` / `depth`).
- **`token-autopsy` (`autopsy --days 7`, `--fix` und `32KB` Read-Guard):** Durchleuchtet historische Claude-Code-/Cursor-/Codex-Sitzungslogs nach Lese-Schneeball-Dateien (`lockfile`, `sourcemap`, `minified`, `large_file`), ergänzt `.claudeignore`/`.cursorignore` (`--fix`) und liefert einen deterministischen PreToolUse-`read_guard_hook` (`32KB` / `32.768 B` Schwellenwert, der `<500`-Token-AST-Symbol-Skelette bis `1.650` chars zurückgibt) für native Client-Lesetools (`read`, `read_file`, `view_file`, `fileread`, `cat`). Beachten Sie die exakte Grenze: Native Client-Reads und `read_file` treffen auf den `32KB`-AST-Read-Guard-Hook, während MCP-Aufrufe über `mcp__filesystem__read_text_file` oder `mcp_invoke` auf das `16KB`-Limit von `mcp-diet` sowie explizites `head`/`tail`/`depth`-Slicing setzen.
- **`Terse`:** Komprimiert strukturierte JSON-Ausgaben unterhalb der Grenze — etwa `directory_tree`- oder `list_directory_with_sizes`-Arrays — verlustfrei um `40 %–80 %+`, kann jedoch reine Rohtext-/Code-Dateien oder Base64-Medien-Blobs nicht verkleinern.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduktion für Filesystem MCP

| Lösung | Primäres Ziel | Lizenz & Referenz | Laufzeit & Transporte | Mechanismus & Schnittstelle | Verifizierte Einsparung | Ehrliche Kompromisse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Schicht 1: Schemas | Proprietär ([Anthropic Docs](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code (`0` lokaler Proxy); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85 %** Vorab-Reduktion | Nur Anthropic/Claude Code; **tut nichts gegen überlange Schicht-2-Datei- oder Baum-Lesevorgänge** |
| **Atlassian Labs `mcp-compressor`** | Schicht 1: Schemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust-Kern + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`-Fassade; mehrstufige Kompression + `--shrinkfit` (>20.000 chars) | **70 %–97 %** Vorab-Reduktion | Kompilierte native Bindings; bietet keine Offline-Session-Replay-Autopsie oder `.claudeignore`-Patching |
| **`mcpproxy-go`** | Schicht 1: Schemas + Sicherheit | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Kompiliertes Go-Single-Binary (+ Web UI / macOS-Tray); `stdio`, `streamable-http`, `sse` | Lokales BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA-Quarantäne & SARIF | Hohe BM25-Reduktion (umgeht 40/128-Limits) | Permanenter Daemon ist schwergewichtig, falls `filesystem` (`5.769` Tokens) Ihr Hauptserver ist; keine Schicht-2-JSON-Kompression |
| **MetaMCP** | Schicht 1: Isolation | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces mit Pro-Tool-Schaltern (z. B. Deaktivieren von veraltetem `read_file` oder `read_media_file`) | Abhängig von manuellen Schaltern/Aufteilungen | Erfordert Docker/Node.js + DB; keine BM25-Faltung pro Runde und keine Schicht-2-Dateilesekürzung |
| **Terse** | Schicht 2: Antworten | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python (`terse-mcp==0.52.2`) transparenter `stdio`-Proxy | Verlustfreie strukturelle Serialisierung (`__terse_dict__` + `__terse_table__`, Round-Trip-verifiziert) + Deltas | **59,1 %** auf GitHub-API-Payloads; **40 %–80 %+** auf ausführlichem JSON | Hilft bei strukturiertem `directory_tree`-/`list_directory_with_sizes`-JSON, **nicht** bei Rohtextdateien, Base64-Medien oder Schicht-1-Schemas |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(Autor)* | Schicht 1 + `16KB`-Limit + Audit | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Reines Python `>=3.11` stdlib (`0` externe Abhängigkeiten, `0` Netzwerk-Imports); `stdio` | `mcp_discover` + `mcp_invoke` (`387` Tokens/Runde) + `16KB`-Limit + `token-autopsy` + `32KB` Read-Guard & `.claudeignore`-Patcher | **93,3 %** auf Filesystem (`5.769 -> 387`); **99,6 %** auf 5-Server-Workstation (`99.331 -> 387`) | **Nur `stdio`** (keine Web UI oder `HTTP`/OAuth); erfordert **Python >=3.11**; harte **`16KB` (`16.384 B`) Kürzung** schneidet Endzeilen ab, sofern nicht über `head`/`tail` paginiert wird |

### Wann das isolierte Falten von `filesystem` übertrieben vs. unverzichtbar ist

Seien wir ehrlich zur Architektur: Wenn `@modelcontextprotocol/server-filesystem` (`16` Tools, `5.769` Tokens) der **einzige** MCP-Server in Ihrem Client ist — und Ihr Client Claude Code oder Cursor heißt, der ohnehin native Datei-Tools mitbringt — spart das Falten von `5.769` auf `387` Tokens zwar `5.382` Tokens pro Runde (`-93,3 %`), kostet dafür aber einen zusätzlichen `mcp_discover`-Roundtrip. In diesem Einzelserver-Fall bringen `token-autopsy` (`autopsy --days 7` + `.claudeignore` + `32KB` Read-Guard) und `--shrinkfit`-/`16KB`-Antwortlimits weitaus mehr Dollar-Einsparung als Schicht-1-Faltung allein. Sobald `filesystem` jedoch neben schweren Servern (`github`, `sentry`, `docker`, `linear`) läuft, beseitigt das Bündeln in `mcp-diet` sowohl dessen `5.769`-Token-Schema-Overhead als auch unkontrollierte Schicht-2-Lesevorgänge in einem Schritt.

---

## 60-Sekunden-CLI-Selbsttest & Entscheidungsmatrix

Prüfen Sie vor Konfigurationsänderungen, ob Ihr dateibezogener Token-Verbrauch aus `tools/list`-Schemas oder Schicht-2-Datei-Replay stammt:

```bash
# 1. Aktive stdio-MCP-Schemas messen (0 Netzwerkaufrufe)
uvx hardfence mcp-audit

# 2. Sitzungslogs der letzten 7 Tage auf Lockfile-/Sourcemap-/Large-File-Replay-Schneebälle scannen
uvx hardfence autopsy --days 7
```

**Praktischer Filesystem-Entscheidungsleitfaden:**
1. **Einsatz von Claude Code oder Cursor mit integrierten nativen Read/Edit-Tools:** Prüfen Sie, ob `@modelcontextprotocol/server-filesystem` überhaupt eingebunden sein muss; falls ja, starten Sie `uvx hardfence autopsy --days 7`, um übergroße `lockfile`/`sourcemap`/`large_file`-Reads aufzuspüren und `.claudeignore`/`.cursorignore` zu patchen.
2. **Betrieb von `filesystem` in einem Multi-Server-`stdio`-Stack (`github` + `sentry` + `filesystem`):** Falten Sie alle `stdio`-Server unter **`hardfence mcp-diet`** (`387` Tokens/Runde gesamt, `16KB`-Antwort-Sicherheitsleitplanke).
3. **Abruf riesiger Monorepo-`directory_tree`- oder `list_directory_with_sizes`-JSONs ohne Kürzung:** Kombinieren Sie **`Terse`** (verlustfreie JSON-Kompression) mit expliziten `depth`- und `excludePatterns`-Argumenten oder nutzen Sie **`mcp-compressor --shrinkfit`** für wiederherstellbare Ausgaben >20k chars.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum ist `@modelcontextprotocol/server-filesystem` mit 5.769 Tokens über 16 Tools (`387` gefaltet, `-93,3 %`) vergleichsweise klein und dennoch ein häufiger Kostentreiber?
Weil seine Hauptkosten in **Schicht 2 (`tools/call`-Antwort-Schneeball)** statt in Schicht 1 (`tools/list`) entstehen. Ein einziger ungesicherter `read_text_file`-Aufruf auf einer Lockfile oder einem generierten Bundle, ein `read_media_file`-Aufruf mit Base64-Blobs oder ein rekursives `directory_tree` ohne `excludePatterns` injiziert Dutzende KB bis MB in den Gesprächsverlauf, die in jeder Folgerunde erneut abgerechnet werden.

### 2. Warum spart Schema-Minimierung bei `filesystem` allein `-67,7 %` (`5.769 -> 1.863` Tokens)?
In `@modelcontextprotocol/server-filesystem` summieren sich Prosabeschreibungen (`1.503` Tokens), `outputSchema` (`1.024` Tokens), `annotations` (`437` Tokens) und `title` (`71` Tokens) auf `3.035` Tokens — und übersteigen damit `inputSchema` (`2.259` Tokens). `minify_tool_schema()` entfernt diese Nicht-Eingabe-Metadaten bei vollem Erhalt der Argumentverträge (`-67,7 %`), während `mcp-diet` alle `16` Tools (inklusive des veralteten `read_file` mit `302` Tokens) auf `387` Tokens (`-93,3 %`) faltet.

### 3. Wie arbeiten das `16KB`-Limit von `mcp-diet`, der `32KB` Read-Guard & `.claudeignore`-Patcher von `token-autopsy` und `Terse` zusammen?
Sie decken komplementäre Grenzen ab. **`mcp-diet`** setzt ein hartes `16KB`-Limit (`16.384 B`) auf `mcp_invoke`-Ergebnisse mit Paginierungshinweisen (`head`/`tail`/`depth`). **`token-autopsy`** diagnostiziert historische Replay-Verschwendung (`--days 7`), patcht `.claudeignore`/`.cursorignore` und wendet einen `32KB`-AST-Skelett-Read-Guard-Hook auf native Dateilese-Tools (`read`, `read_file`, `view_file`, `fileread`, `cat`) an. **`Terse`** komprimiert strukturierte JSON-Payloads (wie `directory_tree` oder `list_directory_with_sizes`) verlustfrei um `40 %–80 %+`, verkleinert aber keine Rohtextdateien oder Base64-Blobs.

### 4. Wann lohnt sich das Falten eines `5.769`-Token-Servers auf `387` Tokens (`-93,3 %`) gegenüber dem Verzicht?
Ist `filesystem` Ihr **einziger** MCP-Server in einer kurzen Session, kann der zusätzliche `mcp_discover`-Schritt die Ersparnis von `5.382` Tokens pro Runde aufwiegen — priorisieren Sie hier zuerst `token-autopsy` und `.claudeignore`-Hygiene. Sobald Sie `filesystem` mit schwereren Servern (`github`, `sentry`, `docker`, `linear`) kombinieren oder häufig Subagenten starten, zahlt sich das Falten hinter `mcp-diet` (`387` Tokens/Runde) oder `defer_loading` sofort aus und ergänzt die `16KB`-Sicherheitsleitplanke.

---

## Verwandte Benchmarks
- **Gesamtübersicht:** [50-MCP-Master-Benchmark](../roundups/50-mcp-token-benchmark.md)
- **Kategorie-Vergleich:** [Dev- & Cloud-Infra-MCP-Vergleich](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Verwandte Einzel-Tools:** [GitHub MCP (`48.589` Tokens)](../tools/github.md) · [Docker MCP (`3.232` Tokens)](../tools/docker.md) · [Chrome DevTools MCP (`9.165` Tokens)](../tools/chrome-devtools.md)
