# Redis MCP (`redis/mcp-redis`) Token-Verbrauch-Benchmark & Optimierungsleitfaden

> Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [简体中文](../../zh-CN/tools/redis.md) | [Deutscher Benchmark-Index](../index.md) | [50-MCP-Gesamtbenchmark](../roundups/50-mcp-token-benchmark.md) | [Datenbank- & Office-Übersicht](../roundups/data-office-mcp-token-benchmark.md)

> **Offenlegung:** Ich bin der Autor von `hardfence` (MIT-Open-Source, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Jede Alternative unten wird fair mit ihren realen Stärken, Kompromissen und GitHub-Links bewertet, und alle lokalen Benchmark-Zahlen lassen sich offline per CLI (`uvx hardfence mcp-audit`) reproduzieren.

Redis wirkt trügerisch simpel, bis man einen Agenten mit dem offiziellen Server [`redis/mcp-redis`](https://github.com/redis/mcp-redis) verbindet. Statt eines generischen `redis_command`-Durchreichers registriert `redis/mcp-redis` **54 separate Tools für Datenstrukturen und Vektorsuche** – und verbraucht bereits in **Runde 1 volle `8.328` Roh-Tokens**, bevor ein einziger Schlüssel gelesen wurde.

Die Extraktion der exakten Tool-Definitionen aus `src/tools/*.py` offenbart eine lehrbuchhafte **Docstring-getriebene Bloat-Signatur**: **`57,2 %` des gesamten Servers (`4.767` von `8.328` Tokens) sind ausführliche englische Prosa in `description`-Blöcken**, verglichen mit nur `2.566` Tokens im `inputSchema`. Das Falten von `redis/mcp-redis` hinter `hardfence mcp-diet` senkt den Runde-1-Schema-Overhead von **`8.328 → 387` Tokens/Runde (`95,4 %` Reduktion)** und ergänzt eine `>16KB`-Schutzgrenze (`16.384 B`) gegen ausufernde `hgetall`-, `scan_all_keys`- und Vektor-Embedding-Dumps.

---

## Benchmark-Überblick & Datenquelle

| Kennzahl | Wert | Hinweise |
| :--- | :--- | :--- |
| **Ziel-Server** | `Redis MCP (redis/mcp-redis)` | Offizieller Python-MCP von Redis für 8 Daten-/Suchfamilien (`src/tools/*.py`) |
| **Datenquelle** | **Öffentliche Repository-Schema-Extraktion** | Extrahiert aus [`redis/mcp-redis`](https://github.com/redis/mcp-redis) (`commit 31b33bf82fef14bdd7121c08f75832d0b8d003d6`) |
| **Bereitgestellte Tools** | **54** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Vector & Hybrid Search, Server Info |
| **Roh-`tools/list`-Footprint** | **8.328 Tok/Runde** | `4.767` Beschreibungs-Tokens (`57,2 %`) + `2.566` `inputSchema`-Tokens (`154` pro Tool) |
| **Bereinigtes Schema (`minify_tool_schema()`)** | **4.262 Tok/Runde** | `-48,8 %` via `minify_tool_schema()` (starker Rückgang durch Entfernen von Python-`Args:`/`Returns:`-Prosa) |
| **Gefaltet (`hardfence mcp-diet`)** | **387 Tok/Runde** | **95,4 % Reduktion** (`mcp_discover` + `mcp_invoke` fester Mikrokernel) |
| **Bloat-Klassifikation** | `Ausführliche Prosa`, `Tiefe Schemas`, `Tool-Wildwuchs` | Überschreitet bei direkter Einbindung zudem Cursors 40-Tool-Deckel (`54 > 40`) |

---

## Layer-1-Analyse: 54 Struktur-Tools & 57,2 % Docstring-Prosa

Weil `redis/mcp-redis` jedes Redis-Primitiv auf ein eigenes typisiertes FastMCP-Tool abbildet – Hashes (`hset`, `hget`, `hdel`, `hgetall`, `hexists`), JSON (`json_set`, `json_get`, `json_del`), Lists (`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`), Sets (`sadd`, `srem`, `smembers`), Sorted Sets (`zadd`, `zrange`, `zrem`), Streams (`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`), Pub/Sub (`publish`, `subscribe`, `psubscribe`) sowie Redis 8 Vector/Hybrid Search –, summieren sich Tool-Anzahl (`54`) und Python-Docstring-Länge rasant:

| Tool-Name | Roh-Tokens | Minimierte Tokens | Beschreibung / Schema-Aufteilung | Struktureller Treiber |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | `440` Beschr. / `62` `inputSchema` | 440-Token-Warndocstring (`Args:`, `Returns:`, Paginierungsbeispiele) über nur 3 einfachen Parametern (`pattern`, `count`, `cursor`) |
| `hybrid_search` | **518** | 173 | `360` Beschr. / `132` `inputSchema` | 360-Token-Prosa-Leitfaden + 6 Parameter (`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`, Tiefe `6`) |
| `create_vector_index_hash` | **351** | 130 | `236` Beschr. / `91` `inputSchema` | 236-Token-Docstring + 5 Index-Konfigurationsparameter (`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`) |
| `search_redis_documents` | **341** | 73 | `288` Beschr. / `28` `inputSchema` | 288-Token-Prosa zur RediSearch-Abfragesyntax rund um eine einzige `question`-String-Eigenschaft |
| `vector_search_hash` | **288** | 165 | `152` Beschr. / `115` `inputSchema` | Vektor-KNN-Abfrage (`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`, Tiefe `6`) |

Drei technische Erkenntnisse stechen hervor:
1. **Bruch von Cursors 40-Tool-Grenze:** Mit `54` Tools überschreitet das ungefaltete `redis/mcp-redis` Cursors 40-Tool-Limit bereits, bevor Sie PostgreSQL, GitHub oder Browser-Tools hinzufügen.
2. **Bereinigung halbiert beinahe (`8.328 → 4.262`), Faltung spart 95,4 % (`8.328 → 387`):** Da `scan_keys` volle `440` Tokens für Prosa rund um ein `62`-Token-Schema aufwendet (`530 → 103` nach `minify_tool_schema()`), hilft Docstring-Kürzung deutlich – doch `4.262` Tokens über `54` Tools belasten weiterhin die Aufmerksamkeit und sprengen Tool-Limits ohne verzögertes Nachladen.
3. **Hochdimensionale Vektor-Überschneidungen:** Tools wie `hybrid_search` und `vector_search_hash` teilen nahezu identische Parameter-Cluster, was unnötige Auswahlkonkurrenz auslöst, wenn alle `54` Tools gleichzeitig im System-Präfix stehen.

---

## Layer-2-Analyse: Keyspace-Scans, `hgetall` und Float-Vektor-Dumps

Selbst nach dem Falten von Layer 1 kann **Layer 2 (`tools/call`-Antworten)** bei Redis das Kontextfenster mit einem einzigen Fehlaufruf sprengen:

1. **`scan_all_keys` & unbegrenztes `scan_keys`:** Der Aufruf von `scan_all_keys` mit breitem `pattern` (`*`) oder fehlendem Präfix auf einem Cache mit 50.000 Session-Keys flutet den Verlauf mit Tausenden Key-Strings.
2. **`hgetall`, `lrange`, `xrange` und `json_get`:** Das Lesen eines stark frequentierten Redis Streams (`xrange`), eines großen Cache-Hashes (`hgetall`) oder eines verschachtelten RedisJSON-Dokuments (`json_get`) ohne Feldfilter liefert Megabytes an Session-Blobs oder Event-Payloads zurück.
3. **Rohe Float-Embedding-Arrays bei der Vektorsuche:** Ein Aufruf von `vector_search_hash` oder `hybrid_search` ohne explizites `return_fields` gibt oft das gespeicherte `vector_field` selbst zurück – und dumpt 1.536-dimensionale Gleitkomma-Arrays (`[0.012483, -0.049120, ...]`) für jeden Treffer direkt in den LLM-Kontext!

### Praktische Redis-Checkliste gegen Token-Bloat
- **Bei `vector_search_hash` / `hybrid_search` immer `return_fields` übergeben:** Schließen Sie die Embedding-Vektorspalte explizit aus und fordern Sie nur IDs sowie kurze Text-Metadaten an.
- **Cursor-basiertes `scan_keys` gegenüber `scan_all_keys` bevorzugen:** Verwenden Sie enge `pattern`-Präfixe (z. B. `session:user:*`) und kleine `count`-Werte (`20–50`).
- **Mit `hget` / begrenzten `lrange`-/`xrange`-Fenstern arbeiten:** Vermeiden Sie `hgetall` auf breiten Feature-Store-Hashes; begrenzen Sie `lrange` (`start=0, stop=20`) und `xrange`-Zähler.
- **Layer-2-Schutzschalter aktiv halten:** Die `>16KB`-Kappung (`16.384 B`) von `hardfence mcp-diet` stoppt versehentliche Keyspace- oder Embedding-Dumps zuverlässig; für große repetitive Hash-/Stream-Arrays unter 50KB empfiehlt sich zusätzlich `Terse` zur verlustfreien Deduplizierung.

---

## 6 MCP-Lösungen zur Token-Reduktion für Redis-Stacks im Vergleich

| Tool | Primärziel | Client-Unterstützung | Gemessene / belegte Einsparung | Laufzeit & Einrichtung | Besondere Stärke |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Layer 1: Schemas | Nur Claude API & Claude Code | ~85 % geringere Vorab-Schemas | Integriert (`defer_loading: true`), 0 Zusatzprozesse | Kein lokaler Proxy in reinen Claude-Stacks |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: Schemas | Jeder MCP-Client | 70 %–97 % vorab (`--shrinkfit` >20k Zeichen) | Rust-Kern; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Bereinigt ausführliche Python-Docstrings von `redis/mcp-redis` sauber |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: Schemas + Sicherheit | Jeder MCP-Client | Hohe Vorab-Reduktion per BM25 | Kompilierter Go-Daemon + Web UI | BM25-Suche über 54 Tools + TPA-Quarantäne |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: Server-Isolation | Jeder MCP-Client | Abhängig von Workspace-Aufteilung | Node.js + Docker Compose + Datenbank + Web GUI | Trennt Redis-/Cache-Debugging von Coding-Workspaces |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: Tool-Antworten | Jeder `stdio`-MCP-Client | 59,1 % auf GitHub-JSON; 40 %–80 %+ auf strukturierten Listen | Python (`terse-mcp`) transparenter `stdio`-Proxy | Komprimiert große `xrange`- / `json_get`- / `client_list`-JSONs |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(Autor)* | Layer 1 + `>16KB`-Cap + Audit | Jeder `stdio`-MCP-Client | **95,4 %** auf `mcp-redis` (`8.328 → 387`); **99,6 %** auf 193-Tool-5-Server-Stack (`99.331 → 387`) | Reine Python-3.11+-Stdlib, 0 externe Abh., 0 Netzwerkpakete | `<0,2 ms` BM25-Faltung + `16KB`-Dump-Cap + `token-autopsy` |

### Ehrliche architektonische Kompromisse
- **Anthropic `defer_loading` / Tool Search** entfernt rund 85 % des `8.328`-Token-Redis-Katalogs in Claude Code / der Messages API ohne lokale Prozesse, ist jedoch an Anthropic gebunden und schützt nicht vor `scan_all_keys`- oder Embedding-Vektor-Dumps.
- **Atlassian `mcp-compressor`** glänzt bei Docstring-lastigen Servern wie `redis/mcp-redis` (wandelt `4.767` Tokens Python-Prosa in kompakte Fassaden über `stdio` oder Remote Streamable HTTP/OAuth), benötigt aber kompilierte Rust-/PyO3-/napi-rs-Pakete und bietet keine Offline-Abrechnungs-Autopsie.
- **`mcpproxy-go`** beseitigt Cursors 40-Tool-Limit für die 54 Redis-Tools und ergänzt Tool-Poisoning-Attack-(TPA-)Quarantäne, erfordert dafür aber die Verwaltung eines Go-Daemons samt Web UI.
- **MetaMCP** erlaubt Teams, Redis in einen dedizierten `"Infra-Debug"`-Workspace unter Docker/Node.js auszulagern; innerhalb dieses Workspace laden dennoch alle `54` Tools voll, solange keine pro-Runde-Faltung ergänzt wird.
- **Terse** (`terse-mcp`) optimiert Layer 2 (`xrange`, `hgetall`, `client_list`-JSON-Payloads), lässt aber alle `8.328` Layer-1-Schema-Tokens unangetastet, falls es nicht unter einem Layer-1-Proxy läuft.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** faltet alle `54` Redis-Tools (samt mitlaufender DB-/Dev-MCPs) ohne externe Abhängigkeiten und mit AST-geprüft null Netzwerkpaketen auf `387` Tokens/Runde (`95,4 %` Reduktion). **Ehrliche Kompromisse:** `hardfence` unterstützt heute nur `stdio` (keine Web UI und kein Remote-Streamable-HTTP-/OAuth-Proxy), benötigt Python `>=3.11` und erzwingt eine harte `>16KB`-Antwortkappung (`16.384 B`) statt verlustfreier struktureller Serialisierung wie Terse.

---

## 60-Sekunden-Selbsttest & Konfigurations-Playbook

```bash
# 1. Exaktes Layer-1-Token-Gewicht Ihres Redis + Begleit-MCPs offline prüfen
uvx hardfence mcp-audit

# 2. Sitzungen der letzten 7 Tage auf Cache-Misses oder große Layer-2-Redis-Dumps prüfen
uvx hardfence autopsy --days 7
```

- **`redis/mcp-redis` auf Layer 1 immer falten:** Das Reduzieren von `54` Tools (`8.328` Tokens) auf `387` Tokens (`95,4 %`) hält Sie sicher unter Cursors 40-Tool-Deckel und beseitigt Docstring-Bloat.
- **`return_fields` und Cursor-Limits auf Layer 2 erzwingen:** Kombinieren Sie die `16KB`-Grenze von `mcp-diet` mit engen `scan_keys`-Mustern und expliziten `return_fields` bei Vektorsuchen.

---

## Häufig gestellte Fragen (FAQ)

### 1. Warum verbraucht `redis/mcp-redis` 8.328 Tokens, obwohl Redis-Befehle kurz sind?
Weil `redis/mcp-redis` **54 separate Tools** über Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub und Vector Search anlegt und **`4.767` Tokens (57,2 %) an ausführlichen Prosa-Docstrings** einbettet (`scan_keys` allein trägt eine 440-Token-Beschreibung über einem 62-Token-Schema).

### 2. Sprengt `redis/mcp-redis` Cursors 40-Tool-Limit?
Ja. Mit `54` Tools überschreitet `redis/mcp-redis` Cursors 40-Tool-Grenze schon im Alleingang. Hinter `hardfence mcp-diet` (oder `mcp-compressor` / `mcpproxy-go`) sinkt die sichtbare Tool-Anzahl für den Client auf `2` Meta-Tools (`387` Tokens/Runde).

### 3. Warum können `vector_search_hash` und `hybrid_search` den Layer-2-Kontext so schnell sprengen?
Lassen Sie `return_fields` weg, liefert Redis das gespeicherte `vector_field` roh zurück – Hunderte oder Tausende Gleitkommazahlen pro Treffer zusätzlich zu den Textfeldern. Übergeben Sie stets `return_fields` ohne die Vektor-Arrays.

### 4. Reicht Schema-Minifizierung bei Redis MCP aus, oder brauche ich trotzdem Faltung?
Bereinigung durch `minify_tool_schema()` halbiert `redis/mcp-redis` beinahe (`8.328 → 4.262` Tokens, `-48,8 %`) durch Entfernen der Docstrings – doch es bleiben weiterhin alle `54` Tools aktiv. Faltung (`8.328 → 387`, `95,4 %`) spart zusätzlich `3.875` Tokens/Runde und hält Ihren Client unter Tool-Anzahl-Limits.

---

## Verwandte Benchmarks
- [Benchmark zum Token-Verbrauch von 50 MCP-Servern (Gesamttabelle)](../roundups/50-mcp-token-benchmark.md)
- [Datenbank-, Wissens- & Office/SaaS-MCP-Token-Benchmark](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL-MCP-Token-Benchmark](./postgresql.md)
- [MongoDB-MCP-Token-Benchmark](./mongodb.md)
- [Supabase-MCP-Token-Benchmark](./supabase.md)
