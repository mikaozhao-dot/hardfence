[English](../../en/tools/figma.md) | [简体中文](../../zh-CN/tools/figma.md) | [Deutscher Benchmark-Index](../index.md)

# Figma MCP (`GLips/Figma-Context-MCP`) Token-Benchmark: Warum ein 1.141-Token-Schema auf Ebene 2 dennoch den Kontext sprengt

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Offenlegung:** Ich bin der Autor des MIT-Open-Source-Projekts `hardfence` (PyPI: `hardfence v1.1.3`; Official MCP Registry: `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Jede Lösung unten wird fair mit ihren realen Einschränkungen bewertet – einschließlich der Fälle, in denen `hardfence` allein nur geringen ROI bietet –, und alle lokalen Messwerte lassen sich offline über `uvx hardfence mcp-audit` reproduzieren.

Betrachtet man nur das Schema-Gewicht in Runde 1, wirkt [`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP) (`figma-developer-mcp`) wie der schlankste Kreativ-MCP-Server in unserem gesamten 50-Tool-Benchmark. Lokal über `stdio` gemessen, exponiert er lediglich **2 Tools** mit zusammen **1.141 Roh-Tokens pro Runde** (**570 Tokens pro Tool**).

Das führt direkt zu einer ehrlichen technischen Schlussfolgerung: **Wer Figma MCP allein betreibt, erzielt durch Ebene-1-Schema-Folding nur geringen ROI** – das Falten von `1.141 → 387` Tokens spart lediglich **754 Tokens pro Runde (`-66,1 %`)**, was den zusätzlichen `mcp_discover`-Round-Trip kaum aufwiegt. Figmas eigentlicher Kontext-Killer liegt fast vollständig auf **Ebene 2 (`tools/call`)**: unbegrenzte `get_figma_data`-Knotenbaum-Durchläufe und Instance-Override-Ketten, die Coding-Sitzungen mit Zehntausenden Tokens repetitiver JSON-Layout-Bäume fluten.

---

## Datenquelle & Messumfang

| Feld | Verifizierter Wert |
| :--- | :--- |
| **Datenquelle** | **Lokale Workstation-Messung** (`local_measured`) |
| **Evidenzreferenz** | Lokale `stdio`-Probe (`mcp_probe.probe_server`): `npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **Bereitgestellte Tool-Anzahl** | **2 Tools** |
| **Roh-Schema-Tokens / Runde** | **1.141 Tokens** (**570 Tokens pro Tool**) |
| **Minimierte Schema-Tokens** | **541 Tokens** (`47,4 %` vom Rohwert; `-52,6 %`) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tokens pro Runde** (**`-66,1 %`** ggü. Rohwert) |
| **Bloat-Diagnose-Tags** | `Deep schemas` |
| **Token-Schätzformel** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Abgrenzung der Datenquelle:** Im Gegensatz zu reinen Quellcode-Schätzungen handelt es sich bei den obigen `figma`-Werten um eine **Lokale Workstation-Messung**, direkt aus der Live-`tools/list`-JSON-RPC-Antwort von `figma-developer-mcp` unter macOS erfasst.

---

## Ebene-1-Aufschlüsselung: Eigenständige Bescheidenheit vs. Multi-Server-Stack-Ökonomie

Hier ist die vollständige Aufschlüsselung beider Tools aus dem gemessenen `figma.json`-Snapshot:

| Rang | Tool-Name | Roh-Tokens | Minimierte Tokens | Behalten % | Schema-Struktur & Hinweise |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45,5 %` | Verschachteltes `nodes[]`-Array-Objekt mit 8 Properties (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, `cropTransform`-2D-Matrix, `requiresImageDimensions`, `filenameSuffix`), Regex-Muster, `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52,1 %` | Nur 3 Parameter (`fileKey`, `nodeId`, `depth`); winzige Ebene-1-Fläche, massiver Ebene-2-Sprengradius |

### Wann sich Ebene-1-Folding für Figma lohnt – und wann nicht
- **Eigenständige Figma-Sitzung:** Das Falten von `1.141` auf `387` Tokens entfernt nur **754 Tokens pro Runde**. Bei einem 2-Tool-Server lohnt sich eine zusätzliche `mcp_discover`-Indirektion allein für 754 Tokens selten, außer das lokale Kontextbudget ist extrem knapp.
- **Multi-Server-Workstation-Stack:** Bei UI-Engineering oder Design-to-Engine-Übergaben läuft Figma selten allein. Auf unserer **5-Server-Basis** (`davinci-resolve`: 37 / `39.780`, `libtv`: 70 / `38.413`, `chrome-devtools`: 33 / `9.165`, `editroom`: 44 / `8.502`, `gbrain`: 9 / `3.471`) verbrauchen **193 Tools 99.331 Tokens pro Runde**, noch bevor `comfy-mcp` (`39` Tools ≈ `19.341` Tokens pro Runde; `17.510` in der `v0.10.0`-Live-Telemetrie) oder [`unity`](../tools/unity.md) (`32.856` Tokens) dazukommen. Innerhalb eines Multi-Server-`mcp-diet`-Proxys verursacht das Hinzufügen von Figma **0 marginale Ebene-1-Tokens**, da sich alle vorgelagerten Server denselben **387-Token**-Mikrokernel teilen (`-99,6 %` auf der 5-Server-Basis).

---

## Ebene-2-Anatomie: Der eigentliche Kontext-Killer in `get_figma_data`

Obwohl die Deklaration von `get_figma_data` nur **338 Roh-Tokens** kostet, enthält sein Schema zwei Design-Entscheidungen, die in Frontend-, Unity-UI-Toolkit- und After-Effects-Workflows regelmäßig **Ebene-2-Kontextexplosionen (`tools/call`)** auslösen:

1. **`depth` rät im eigenen Prompt aktiv von sich ab:**
   In `figma.json` lautet `get_figma_data.inputSchema.properties.depth.description` wörtlich:
   > ``"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."``
   Da das Schema das KI-Modell anweist, `depth` *nicht* zu übergeben, solange es nicht verlangt wird, löst ein Aufruf von `get_figma_data` auf einer mehrseitigen Figma-Seite oder einem dichten Designsystem eine **unbegrenzte rekursive Baumtraversierung** aus.
2. **Tief verschachtelte Instance-Override-Ketten (`nodeId`):**
   `nodeId` akzeptiert sowohl Standard-IDs (`1234:5678`) als auch durch Semikolon getrennte Instance-Override-Pfade (`I5666:180910;1:10515;1:10336`). Komplexe Designsystem-Frames voller verschachtelter Komponenteninstanzen, Auto-Layout-Regeln, Fills, Strokes, Typografie-Stile und Vektorgeometrie liefern riesige JSON-Bäume in einer einzigen `tools/call`-Antwort zurück – und jede folgende CSS-, React- oder Unity-UXML-Bearbeitungsrunde spielt diese gesamte Nutzlast im Verlauf erneut ab.

### Drei-Schritte-Mitigation für Figma-Design-to-Code-Workflows
1. **Spezifische URL-`nodeId` + flache `depth` übergeben:** Vermeiden Sie Aufrufe von `get_figma_data` nur mit `fileKey`. Extrahieren Sie `node-id=...` aus der URL, starten Sie mit `depth: 2` und laden Sie Blatt-Frames einzeln nach.
2. **Knotenbäume verlustfrei mit `Terse` komprimieren:** Da Figma-JSON Schlüssel wie `id`, `name`, `type`, `layout`, `fills`, `strokes`, `style`, `children` ständig wiederholt, reduziert **Terse** (`__terse_dict__` / `__terse_table__`) Payloads um **40 %–80 %+**, ohne Hex-Farben oder Abstände zu verlieren.
3. **Die `16KB`-Kappung (`16.384 B`) von `hardfence` als Schutzschalter nutzen:** Sie verhindert, dass versehentliche Ganzseiten-Dumps ein 200k-Fenster sprengen – mit dem ehrlichen Kompromiss, dass abgeschnittene Endknoten gezielte `nodeId`-Folgeabfragen erfordern statt verlustfrei erhalten zu bleiben.

---

## Fairer Vergleich: 6 MCP-Lösungen zur Token-Reduzierung für Figma-Workflows

| Lösung | Primäre Ebene | Client- & Transport-Support | Relevanz für Figma MCP | Ehrliche Einschränkungen & Anforderungen |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Ebene 1 (`tools/list`) | Nur Claude API & Claude Code | Nützlich nur in großen Multi-Server-Claude-Katalogen; **stoppt `get_figma_data`-Ebene-2-Dumps nicht** | Nur Anthropic; null Ebene-2-Antwortkomprimierung |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Ebene 1 + optional Limit | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`, OAuth) | Multi-Server-Ebene-1-Folding (`70 %–97 %`) + **optionales `--shrinkfit`** (>20k chars wiederherstellbar) | Setzt auf kompilierte Rust/PyO3/napi-rs-Binaries; keine Offline-`token-autopsy`-Diagnose |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Ebene 1 + Sicherheit | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`) | BM25-Aggregation + TPA-Sicherheitsquarantäne für Multi-Server-Design-/Dev-Stacks | Go-Daemon + Web UI für Solo-Figma-Nutzer schwergewichtig; keine verlustfreie Ebene-2-Komprimierung |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Ebene 1 (Workspace-Isolation) | Jeder MCP-Client (`stdio`, `streamable-http`, `sse`) | Hält Figma aus Backend-Workspaces fern; **verkleinert `get_figma_data`-JSON nicht** | Erfordert Docker/Node.js + DB; kein Runden-Folding oder Ebene-2-Komprimierung; Wartung verlangsamt |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Ebene 2 (`tools/call`)** | Jeder `stdio`-MCP-Client (stapelbar) | **Höchster Einzel-ROI für Figma**: verlustfreie **40 %–80 %+**-Komprimierung auf `get_figma_data`-Knotenbäumen | Faltet keine Ebene-1-Schemas (bei Figma allein mit 1.141 Tokens nebensächlich, im Multi-Server-Stack ohne Ebene-1-Folder spürbar) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(Autor)* | Ebene 1 + `16KB`-Limit + Audit | Jeder `stdio`-MCP-Client | `0` marginale Ebene-1-Steuer im Multi-Server-Stack (`387` Tokens pro Runde, `-66,1 %` allein) + **`16KB`-Schutzschalter** + Sitzungs-Autopsy | **Nur `stdio`** (keine Web UI/HTTP/OAuth); erfordert **Python `>=3.11`**; harte `16KB`-Kürzung schneidet Endknoten ab statt verlustfreier Terse-Komprimierung |

---

## 60-Sekunden-Selbsttest & Entscheidungsmatrix

```bash
# 1. Prüfen, ob Figma ein kleiner Ebene-1-Posten in einem größeren MCP-Stack ist
uvx hardfence mcp-audit

# 2. Prüfen, ob Ebene-2-Antworten von get_figma_data Ihren Token-Verbrauch treiben
uvx hardfence autopsy --days 7
```

| Ihr Figma-MCP-Workflow | Empfohlenes Tooling |
| :--- | :--- |
| **Figma MCP allein** (`1.141` Tokens) zur Umwandlung komplexer Frames in UI-Code | **Terse** (verlustfreie Ebene-2-Komprimierung) + striktes `nodeId`- / `depth`-Scoping |
| **Figma + schwerer Design-/Code-Stack** (`Chrome DevTools`, `Playwright`, `Unity`, `GitHub`) | **Ebene-1-Folder (`hardfence mcp-diet` / `mcp-compressor`) + `Terse`** gestapelt |
| **Abhängigkeitsfreie `stdio`-Sicherheitsleitplanke** gegen versehentliche Ganzdatei-Dumps | **`hardfence`** (`16KB`-Cap + `token-autopsy`-Forensik, reines Python `>=3.11`) |
| **Remote-HTTP-/SSE-Design-Gateway** mit wiederherstellbarer Kürzung | **`Atlassian mcp-compressor --shrinkfit`** |

---

## Häufig gestellte Fragen (FAQ)

### 1. Sollte ich `figma-developer-mcp` in `hardfence mcp-diet` einwickeln, wenn Figma mein einziger MCP-Server ist?
Allein für Ebene-1-Ersparnisse meist nicht. Das Falten von `1.141 → 387` spart nur `754` Tokens pro Runde und fügt beim ersten Zugriff einen `mcp_discover`-Schritt hinzu. Wickeln Sie Figma vor allem dann in `mcp-diet` ein, wenn es neben schweren Servern (wie `unity` `32.856` oder `chrome-devtools` `9.165`) läuft oder wenn Sie ausdrücklich die harte `16KB`-Sicherheitsgrenze wünschen.

### 2. Warum ist `download_figma_images` (`803` Tokens) auf Ebene 1 mehr als doppelt so schwer wie `get_figma_data` (`338` Tokens)?
`download_figma_images` deklariert ein verschachteltes `nodes[]`-Array-Schema mit 8 Properties (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, 2D-Matrix `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), Regex-Prüfregeln und `$schema`-Metadaten – während `get_figma_data` nur `fileKey`, `nodeId` und `depth` benötigt.

### 3. Warum sprengt `get_figma_data` dennoch mein Kontextfenster, wenn sein Schema nur 338 Tokens groß ist?
Weil das Schema das Modell warnt ``"Do NOT use [depth] unless explicitly requested"``, laden Agenten häufig komplette Frames oder tiefe Instance-Override-Ketten (`I5666:180910;1:10515;1:10336`) ohne Tiefenbegrenzung und schreiben riesige JSON-Bäume in den `tools/call`-Verlauf, die sich in jeder Coding-Runde wiederholen.

### 4. Sollte ich für Figma-Ebene-2-Antworten `Terse` oder `hardfence` nutzen?
Wenn **jeder verschachtelte Kindknoten** in einem großen Komponentenbaum **verlustfrei** erhalten bleiben muss, passt **Terse** auf Ebene 2 besser (`40 %–80 %+` verlustfreie strukturelle Komprimierung). Wenn Sie eine **absolute `16KB`-Sicherheitsgrenze (`16.384 B`)** plus Offline-`token-autopsy` über einen Multi-Server-`stdio`-Stack wünschen, nutzen Sie **`hardfence`** (oder kombinieren Sie beides).

---

## Verwandte Benchmarks
- [50 MCP-Tools im Token-Benchmark (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Video- & Kreativ-MCP-Token-Benchmark](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token-Benchmark](../tools/unity.md)
- [After Effects MCP Token-Benchmark](../tools/after-effects.md)
- [Blender MCP Token-Benchmark](../tools/blender.md)
- [Deutscher Benchmark-Index](../index.md)
