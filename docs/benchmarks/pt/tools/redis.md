# Redis MCP (`redis/mcp-redis`): Benchmark de Consumo de Tokens e Guia de Otimização

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [简体中文](../../zh-CN/tools/redis.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

O Redis parece enganosamente simples até você conectar um agente ao servidor oficial [`redis/mcp-redis`](https://github.com/redis/mcp-redis). Em vez de expor um repasse genérico `redis_command`, o `redis/mcp-redis` registra **54 ferramentas separadas por estrutura de dados e busca vetorial**—consumindo **`8.328` tokens brutos na Rodada 1** antes que uma única chave seja inspecionada.

Extrair as definições exatas de ferramentas em `src/tools/*.py` revela uma assinatura clássica de **inchaço guiado por docstrings**: **`57,2%` de todo o servidor (`4.767` de `8.328` tokens) é texto descritivo extenso em inglês dentro de blocos `description`**, contra apenas `2.566` tokens em `inputSchema`. Dobrar o `redis/mcp-redis` atrás do `hardfence mcp-diet` reduz a sobrecarga de esquema na Rodada 1 de **`8.328 → 387` tokens/rodada (redução de `95,4%`)**, adicionando ainda uma barreira de segurança `>16KB` contra despejos descontrolados de `hgetall`, `scan_all_keys` e vetores de *embedding*.

---

## Resumo do Benchmark e Fonte de Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Avaliado** | `Redis MCP (redis/mcp-redis)` | MCP oficial Python do Redis cobrindo 8 famílias de dados e busca (`src/tools/*.py`) |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído de [`redis/mcp-redis`](https://github.com/redis/mcp-redis) (`commit 31b33bf82fef14bdd7121c08f75832d0b8d003d6`) |
| **Ferramentas Expostas** | **54** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Busca Vetorial/Híbrida e Info |
| **Consumo Bruto (`tools/list`)** | **8.328 tok/rodada** | `4.767` tokens de descrição (`57,2%`) + `2.566` tokens de `inputSchema` (`154` em média por ferramenta) |
| **Esquema Minificado** | **4.262 tok/rodada** | `-48,8%` via `minify_tool_schema()` (queda acentuada ao remover seções `Args:` / `Returns:` em Python) |
| **Dobrado (`hardfence mcp-diet`)** | **387 tok/rodada** | **Redução de 95,4%** (microkernel fixo `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Texto prolixo` (`Verbose prose`), `Esquemas profundos` (`Deep schemas`), `Proliferação de ferramentas` (`Tool sprawl`) | Também ultrapassa o teto de 40 ferramentas do Cursor (`54 > 40`) quando montado diretamente |

---

## Análise da Camada 1: 54 Ferramentas por Estrutura e 57,2% de Texto em Docstrings

Como o `redis/mcp-redis` mapeia cada primitiva do Redis para sua própria ferramenta FastMCP tipada—Hashes (`hset`, `hget`, `hdel`, `hgetall`, `hexists`), JSON (`json_set`, `json_get`, `json_del`), Lists (`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`), Sets (`sadd`, `srem`, `smembers`), Sorted Sets (`zadd`, `zrange`, `zrem`), Streams (`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`), Pub/Sub (`publish`, `subscribe`, `psubscribe`) e Busca Vetorial/Híbrida do Redis 8—tanto a contagem de ferramentas (`54`) quanto a verbosidade das docstrings Python crescem rapidamente:

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | `440` desc / `62` `inputSchema` | Docstring de aviso com 440 tokens (`Args:`, `Returns:`, exemplos de paginação) sobre apenas 3 parâmetros simples (`pattern`, `count`, `cursor`) |
| `hybrid_search` | **518** | 173 | `360` desc / `132` `inputSchema` | Guia descritivo de 360 tokens + 6 parâmetros (`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`, `profundidade 6`) |
| `create_vector_index_hash` | **351** | 130 | `236` desc / `91` `inputSchema` | Docstring de 236 tokens + 5 parâmetros de configuração de índice (`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`) |
| `search_redis_documents` | **341** | 73 | `288` desc / `28` `inputSchema` | Texto de 288 tokens explicando sintaxe RediSearch em torno de uma única propriedade string `question` |
| `vector_search_hash` | **288** | 165 | `152` desc / `115` `inputSchema` | Consulta vetorial KNN (`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`, `profundidade 6`) |

Três conclusões técnicas se destacam:
1. **Violação do teto de 40 ferramentas no Cursor:** Com `54` ferramentas, montar o `redis/mcp-redis` diretamente já supera o limite de 40 ferramentas do Cursor antes mesmo de adicionar PostgreSQL, GitHub ou navegador.
2. **A minificação corta quase metade (`8.328 → 4.262`), o dobramento corta 95,4% (`8.328 → 387`):** Como `scan_keys` gasta `440` tokens em texto para um esquema de `62` tokens (`530 → 103` minificado), remover docstrings ajuda bastante—mas `4.262` tokens em `54` ferramentas ainda poluem a atenção e violam limites de ferramentas sem dobramento sob demanda.
3. **Sobreposição de vetores em alta dimensão:** Ferramentas como `hybrid_search` e `vector_search_hash` compartilham conjuntos quase idênticos de parâmetros, gerando competição desnecessária de atenção quando todas as `54` ferramentas ficam simultaneamente no prefixo de sistema.

---

## Análise da Camada 2: Varreduras de Keyspace, `hgetall` e Despejos de Vetores Float

Mesmo após comprimir a Camada 1, a **Camada 2 (respostas de `tools/call`)** no Redis pode esgotar a janela de contexto em uma única chamada mal parametrizada:

1. **`scan_all_keys` e `scan_keys` sem limites:** Chamar `scan_all_keys` com um `pattern` amplo (`*`) ou omitir prefixos estreitos em um cache com 50.000 chaves de sessão inunda o histórico com milhares de nomes de chaves.
2. **`hgetall`, `lrange`, `xrange` e `json_get`:** Ler um Redis Stream movimentado (`xrange`), um Hash completo de cache (`hgetall`) ou um documento RedisJSON aninhado (`json_get`) sem filtrar campos devolve megabytes de dados de sessão ou payloads de eventos.
3. **Matrizes brutas de *embeddings* float na busca vetorial:** Chamar `vector_search_hash` ou `hybrid_search` sem restringir explicitamente `return_fields` frequentemente retorna o próprio campo armazenado `vector_field`—despejando matrizes de ponto flutuante de 1.536 dimensões (`[0.012483, -0.049120, ...]`) para cada documento correspondido diretamente no contexto do LLM!

### Checklist Prático de Mitigação para Redis
- **Sempre passe `return_fields` em `vector_search_hash` / `hybrid_search`:** Exclua explicitamente a coluna do vetor de *embedding* e solicite apenas IDs e metadados textuais curtos.
- **Prefira `scan_keys` com cursor a `scan_all_keys`:** Use prefixos `pattern` estreitos (ex.: `session:user:*`) e valores pequenos de `count` (`20–50`).
- **Use `hget` e janelas delimitadas em `lrange` / `xrange`:** Evite `hgetall` em hashes largos de *feature store*; delimite `lrange` (`start=0, stop=20`) e contagens em `xrange`.
- **Mantenha ativo um disjuntor na Camada 2:** A barreira de truncamento `>16KB` do `hardfence mcp-diet` evita que despejos acidentais de keyspace ou *embeddings* arruínem a sessão; para matrizes grandes e repetitivas de hashes/streams abaixo de 50KB, empilhe o `Terse` para desduplicação sem perdas.

---

## Comparação de 6 Soluções de Redução de Tokens MCP para Pilhas Redis

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Execução e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API da Anthropic e Claude Code | ~85% de redução inicial no catálogo | Nativo (`defer_loading: true`), 0 processos extras | Zero proxy local em pilhas exclusivas de Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial (`--shrinkfit` >20 mil caracteres) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Remove com limpeza as docstrings Python verbosas de `redis/mcp-redis` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Busca BM25 sobre 54 ferramentas + quarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão de *workspaces* | Node.js + Docker Compose + banco de dados + Web GUI | Separa depuração de Redis/cache de *workspaces* de codificação |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; 40%–80%+ em listas estruturadas | Proxy `stdio` transparente em Python (`terse-mcp`) | Comprime JSON extenso de `xrange` / `json_get` / `client_list` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **95,4%** no `mcp-redis` (`8.328 → 387`); **99,6%** na pilha de 5 servidores com 193 ferramentas (`99.331 → 387`) | Python `3.11+` stdlib puro, 0 deps externas, 0 chamadas de rede | Dobra BM25 em `<0,2ms` + teto `16KB` + `token-autopsy` |

### Compromissos Arquiteturais Honestos
- **Anthropic `defer_loading` / Tool Search** remove ~85% do catálogo Redis de `8.328` tokens dentro do Claude Code / Messages API sem processos locais, porém é preso à Anthropic e não protege contra `scan_all_keys` ou despejos de vetores de *embedding*.
- **Atlassian `mcp-compressor`** brilha em servidores carregados de docstrings como o `redis/mcp-redis` (transformando `4.767` tokens de texto Python em fachadas compactas via `stdio` ou Streamable HTTP/OAuth remoto), embora exija pacotes compilados Rust/PyO3/napi-rs e não possua autópsia offline de consumo por sessão.
- **`mcpproxy-go`** elimina o limite de 40 ferramentas do Cursor sobre as 54 ferramentas do Redis enquanto adiciona quarentena contra *Tool Poisoning Attack* (TPA), ao custo de manter um daemon Go em segundo plano e uma Web UI.
- **MetaMCP** permite isolar o Redis em um *workspace* dedicado `"Infra-Debug"` no Docker/Node.js, embora dentro desse *workspace* todas as `54` ferramentas ainda carreguem por completo, salvo se combinadas com dobramento por rodada.
- **Terse** (`terse-mcp`) atua na Camada 2 (cargas JSON de `xrange`, `hgetall`, `client_list`), mantendo intactos todos os `8.328` tokens de esquema da Camada 1 salvo quando empilhado atrás de um compactador de Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** dobra todas as `54` ferramentas do Redis (junto a quaisquer outros MCPs de banco/dev montados) para `387` tokens/rodada (`95,4%` de redução) com zero dependências externas e zero chamadas de rede auditadas por AST. **Limitações honestas:** hoje o `hardfence` suporta apenas `stdio` (sem Web UI, sem proxy remoto Streamable HTTP/OAuth), exige Python `3.11+` e aplica uma barreira rígida de truncamento `>16KB` em vez de serialização estrutural sem perdas no estilo do Terse.

---

## Roteiro de Autoauditoria em 60 Segundos e Configuração

```bash
# 1. Verificar o peso exato na Camada 1 do seu Redis + MCPs acompanhantes offline
uvx hardfence mcp-audit

# 2. Analisar os últimos 7 dias de sessões em busca de cache misses ou despejos grandes na Camada 2
uvx hardfence autopsy --days 7
```

- **Sempre dobre o `redis/mcp-redis` na Camada 1:** Reduzir `54` ferramentas (`8.328` tok) para `387` tok (`95,4%`) mantém você com folga abaixo do teto de 40 ferramentas do Cursor e elimina o inchaço das docstrings.
- **Imponha `return_fields` e limites de cursor na Camada 2:** Combine a barreira `16KB` do `mcp-diet` com padrões estreitos em `scan_keys` e `return_fields` explícito em buscas vetoriais.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `redis/mcp-redis` usa 8.328 tokens se os comandos Redis são curtos?
Porque o `redis/mcp-redis` cria **54 ferramentas separadas** entre Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub e Busca Vetorial, e incorpora **`4.767` tokens (57,2%) de docstrings extensas em inglês** (só `scan_keys` carrega uma descrição de 440 tokens ao redor de um esquema de 62 tokens).

### 2. O `redis/mcp-redis` atinge o limite de 40 ferramentas do Cursor?
Sim. Com `54` ferramentas, o `redis/mcp-redis` ultrapassa o teto de 40 ferramentas do Cursor por conta própria. Envolvê-lo atrás do `hardfence mcp-diet` (ou `mcp-compressor` / `mcpproxy-go`) reduz a contagem visível para `2` meta-ferramentas (`387` tokens/rodada).

### 3. Por que `vector_search_hash` e `hybrid_search` podem explodir a Camada 2 tão rápido?
Se você omitir `return_fields`, o Redis devolve o campo bruto armazenado `vector_field`—centenas ou milhares de números em ponto flutuante por registro correspondido—além dos campos de texto. Sempre passe `return_fields` excluindo matrizes vetoriais.

### 4. Minificar o esquema é suficiente para o Redis MCP, ou ainda preciso dobrar?
A minificação corta o `redis/mcp-redis` quase pela metade (`8.328 → 4.262` tokens, `-48,8%`) ao remover docstrings, o que ajuda—mas ainda deixa todas as `54` ferramentas ativas. Dobrar (`8.328 → 387`, `95,4%`) economiza outros `3.875` tokens/rodada e mantém seu cliente abaixo do limite de contagem de ferramentas.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de Bancos de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark do PostgreSQL MCP](./postgresql.md)
- [Benchmark do MongoDB MCP](./mongodb.md)
- [Benchmark do Supabase MCP](./supabase.md)
