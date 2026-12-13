# PostgreSQL MCP (`crystaldba/postgres-mcp`): Benchmark de Consumo de Tokens e Guia de Otimização

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [简体中文](../../zh-CN/tools/postgresql.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

Conectar o Claude Code, Cursor, Codex CLI ou Antigravity ao PostgreSQL por meio do [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) transforma um assistente de programação por IA em um verdadeiro parceiro de diagnóstico de banco de dados, em vez de um gerador de SQL às cegas. Em vez de adivinhar se uma migração provocará um *sequential scan*, o agente consegue inspecionar definições de esquema, avaliar cobertura de índices com índices hipotéticos do HypoPG, consultar gargalos em `pg_stat_statements` e executar `EXPLAIN (ANALYZE, BUFFERS)` diretamente dentro do ciclo do IDE.

Ao contrário de servidores MCP inchados de SaaS ou painéis de nuvem, o `crystaldba/postgres-mcp` mantém sua superfície inicial de esquema surpreendentemente disciplinada (`1.286` tokens brutos distribuídos em `8` ferramentas). O verdadeiro ponto de atenção nos fluxos com PostgreSQL está em **onde** a fatura de tokens realmente recai: dobrar `1.286` tokens para `387` tokens/rodada via `hardfence mcp-diet` economiza `69,9%` na Camada 1 quando montado em conjunto com outros servidores, mas os **planos de execução na Camada 2 (`tools/call`), textos SQL longos de `pg_stat_statements` e listagens amplas de catálogo** podem eclipsar silenciosamente todo o custo do esquema inicial em apenas duas rodadas.

---

## Resumo do Benchmark e Fonte de Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Avaliado** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | MCP de diagnóstico e ajuste de índices (`src/postgres_mcp/server.py`) |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído de [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`) |
| **Ferramentas Expostas** | **8** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **Consumo Bruto (`tools/list`)** | **1.286 tok/rodada** | `311` tokens de descrição + `825` tokens de `inputSchema` (`161` em média por ferramenta) |
| **Esquema Minificado** | **899 tok/rodada** | `-30,1%` via `minify_tool_schema()` (removendo principalmente texto longo de `analyze_db_health` e `explain_query`) |
| **Dobrado (`hardfence mcp-diet`)** | **387 tok/rodada** | **Redução de 69,9%** (microkernel fixo `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Compacto` (`Compact`) | Catálogo enxuto na Camada 1; risco principal está no inchaço JSON diagnóstico da Camada 2 |

Para efeito de comparação arquitetural, o servidor arquivado de ferramenta única da Anthropic `@modelcontextprotocol/server-postgres` (contendo apenas `query`) consome somente `42` tokens brutos—custo inicial mínimo, porém totalmente desprovido de análise de índices, simulações com HypoPG ou inspeção de `pg_stat_statements`.

---

## Análise da Camada 1: Por Que o `postgres-mcp` É Compacto, Mas Não Trivial

Com `1.286` tokens em `8` ferramentas (`161` tokens por ferramenta), o `crystaldba/postgres-mcp` evita a proliferação de ferramentas e as explosões de centenas de propriedades OpenAPI vistas em servidores como o [MongoDB MCP](./mongodb.md) (`34.827` tokens) ou o [Supabase MCP](./supabase.md) (`10.500` tokens). Ainda assim, o peso do esquema concentra-se fortemente em duas ferramentas voltadas a DBA:

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | `34` desc / `300` `inputSchema` | `sql`, booleano `analyze` e matriz aninhada `hypothetical_indexes` (tabela/colunas/método) para HypoPG |
| `analyze_db_health` | **238** | 60 | `177` desc / `40` `inputSchema` | Docstring de 177 tokens listando tipos de checagem (`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`) |
| `get_top_queries` | **159** | 133 | `29` desc / `112` `inputSchema` | Parâmetros `sort_by` e `limit` direcionados a `pg_stat_statements` |
| `analyze_query_indexes` | **152** | 152 | `19` desc / `113` `inputSchema` | Matriz `queries` (profundidade 4), `max_index_size_mb` e enum binário `method` (`dta`, `llm`) |
| `get_object_details` | **132** | 132 | `14` desc / `99` `inputSchema` | Parâmetros `schema_name`, `object_name` e `object_type` |
| `analyze_workload_indexes` | **116** | 116 | `22` desc / `74` `inputSchema` | Consultor global de índices (`max_index_size_mb`, enum de 2 valores `method`) |
| `list_objects` | **100** | 100 | `7` desc / `76` `inputSchema` | Filtro por `schema_name` e `object_type` |
| `list_schemas` | **38** | 38 | `9` desc / `11` `inputSchema` | Enumerador de esquemas sem argumentos |

Dois padrões de engenharia ficam evidentes nos dados:
1. **`explain_query` e `analyze_db_health` respondem por 45,8% do servidor (`589` de `1.286` tokens).** `analyze_db_health` comprime facilmente (`238 → 60` tokens) porque `74%` do seu peso vem de uma lista extensa em `description`, e não do JSON Schema estrutural. Já `explain_query` carrega `300` tokens de esquema aninhado `hypothetical_indexes` (profundidade 4) para permitir que o modelo simule índices B-tree/GIN via HypoPG sem executar `CREATE INDEX`.
2. **Economia isolada versus pilha multi-servidor.** Rodar o `crystaldba/postgres-mcp` totalmente isolado a `1.286` tokens é barato o bastante para que a dobra individual economize apenas `899` tokens/rodada (`1.286 → 387`). Contudo, fluxos reais raramente montam o Postgres sozinho: combine o `postgres-mcp` com [Redis MCP](./redis.md) (`8.328` tokens), [Supabase MCP](./supabase.md) (`10.500` tokens) ou a pilha padrão de 5 servidores residentes (`193` ferramentas = `99.331` → `387` tok/rodada, redução de `99,6%`), e dobrar o pacote inteiro elimina esses `1.286` tokens adicionais de cada inicialização fria ou expiração de cache.

---

## Análise da Camada 2: Onde Sessões com PostgreSQL MCP Realmente Queimam Tokens

Assim que o agente começa a depurar uma consulta lenta, a **Camada 2 (respostas de `tools/call`)** torna-se o principal motor de custo:

1. **Árvores aninhadas de `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`:** Chamar `explain_query` com `analyze: true` em consultas analíticas com múltiplos *joins* devolve nós JSON profundamente aninhados (`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, cláusulas `Filter`). Um plano de 15 nós produz rotineiramente `6KB–25KB` de JSON que passa a ser reenviado em cada rodada seguinte.
2. **Retornos sem truncamento de `pg_stat_statements` (`get_top_queries`):** ORMs de produção (Prisma, Drizzle, SQLAlchemy, Hibernate) geram instruções `SELECT` de vários kilobytes com mais de 80 colunas projetadas e listas enormes `IN ($1, $2, ...)`. Buscar as 10–20 principais consultas via `get_top_queries` sem restringir `limit` inunda o histórico da conversa com SQL bruto e contadores de I/O.
3. **Catálogos corporativos extensos (`list_objects` / `get_object_details`):** Executar `list_objects` em um esquema `public` legado com mais de 300 tabelas/views, ou inspecionar uma tabela de eventos desnormalizada de 90 colunas com 18 índices parciais e chaves estrangeiras via `get_object_details`, injeta dicionários JSON densos e repetitivos no contexto.

### Checklist Prático de Mitigação para PostgreSQL
- **Limite `get_top_queries`:** Mantenha `limit` entre `3` e `5` em vez de `20+`, ordenando intencionalmente por `total_time` ou `mean_time`.
- **Teste índices HypoPG antes de ativar `analyze: true`:** Execute `explain_query` com `analyze: false` primeiro em consultas caras para inspecionar estimativas do planejador com segurança antes de pagar tempo de execução e telemetria detalhada de `Buffers`.
- **Filtre `list_objects` por `schema_name` e `object_type`:** Nunca despeje o esquema `public` inteiro sem filtros ao depurar apenas uma partição ou *materialized view*.
- **Proteja saídas grandes na camada de transporte:** Conte com a barreira de truncamento `>16KB` do `hardfence mcp-diet` (com dicas de paginação) ou empilhe o `Terse` ao iterar sobre múltiplas árvores JSON de plano de execução.

---

## Comparação de 6 Soluções de Redução de Tokens MCP para Pilhas PostgreSQL

Quando o PostgreSQL roda ao lado de servidores MCP pesados de desenvolvimento, nuvem ou SaaS, seis soluções reais endereçam custos de Camada 1 e Camada 2 com compromissos distintos:

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Execução e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API da Anthropic e Claude Code | ~85% de redução inicial no catálogo | Nativo (`defer_loading: true`), 0 processos extras | Zero configuração de proxy local dentro do ecossistema Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% de redução inicial no esquema | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Compressão ajustável + `--shrinkfit` (>20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Quarentena contra *Tool Poisoning Attack* (TPA) e SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão de *workspaces* | Node.js + Docker Compose + banco de dados + Web GUI | Isola *workspaces* de banco de dados de ferramentas não relacionadas |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; 40%–80%+ em listas tabulares | Proxy `stdio` transparente em Python (`terse-mcp`) | Compressão `__terse_table__` sem perdas em linhas SQL e catálogos largos |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **69,9%** no `postgres-mcp` (`1.286 → 387`); **99,6%** na pilha de 5 servidores (`99.331 → 387`) | Python `3.11+` stdlib puro, 0 deps externas, 0 chamadas de rede | Dobra BM25 em `<0,2ms` + forense de cache via `token-autopsy` |

### Compromissos Arquiteturais Honestos
- **Anthropic `defer_loading` / Tool Search** preserva nativamente os limites de *prompt cache* dentro do Claude Code e da Messages API sem subprocessos extras, sendo muito prático para equipes exclusivas de Claude. Contudo, não é portável para Cursor, Codex CLI ou Antigravity e não encolhe payloads da Camada 2 de `EXPLAIN` ou `pg_stat_statements`.
- **Atlassian `mcp-compressor`** suporta tanto `stdio` quanto gateways remotos Streamable HTTP/OAuth (`crates/mcp-compressor-core`), além de redução opcional `--shrinkfit` acima de 20.000 caracteres. Exige binários nativos compilados em Rust/PyO3/napi-rs e não inclui autópsia offline de faturamento por sessão.
- **`mcpproxy-go`** combina descoberta BM25 com quarentena contra *Tool Poisoning Attack* (TPA) e varredura SARIF opcional—valioso ao misturar `postgres-mcp` com MCPs comunitários não auditados, embora manter um daemon Go e Web UI adicione peso para uso individual local com Postgres.
- **MetaMCP** destaca-se no isolamento visual por *Workspaces* (mantendo servidores de banco de produção separados de ferramentas de frontend/design via Web GUI), mas exige Docker + Node.js + banco de suporte e não dobra esquemas automaticamente por rodada dentro de um *workspace* ativo.
- **Terse** (`terse-mcp`) atua estritamente na Camada 2 por meio da serialização sem perdas `__terse_dict__` / `__terse_table__`—altamente eficaz quando `get_top_queries` ou `list_objects` retornam objetos de linha repetitivos, mantendo intocados os esquemas `tools/list` da Camada 1 salvo quando empilhado sob um compactador de Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** dobra o `postgres-mcp` e quaisquer outros servidores `stdio` montados juntos para um microkernel fixo de `387` tokens (`mcp_discover` + `mcp_invoke`), sem dependências externas e com zero chamadas de rede verificadas por AST. **Limitações honestas:** hoje o `hardfence` suporta apenas `stdio` (sem Web UI nem proxy remoto Streamable HTTP ou OAuth), requer Python `3.11+` e aplica uma barreira rígida de truncamento `>16KB` com dicas de paginação em vez de serialização estrutural sem perdas no estilo do Terse.

---

## Roteiro de Autoauditoria em 60 Segundos e Configuração

Antes de ajustar proxies, verifique quanto do seu custo em sessões PostgreSQL vem de esquemas `tools/list` iniciais versus planos de consulta `tools/call`:

```bash
# 1. Medir esquemas stdio MCP ativos offline (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Atribuir o gasto dos últimos 7 dias de sessão (prefixo de esquema vs. respostas da Camada 2)
uvx hardfence autopsy --days 7
```

- **Se o `postgres-mcp` for o único servidor montado (`1.286` tokens):** a dobra isolada economiza `899` tokens/rodada—opcional, a menos que você execute centenas de subagentes curtos. Concentre-se em restringir `limit` no `get_top_queries` e aplicar proteção `>16KB` / Terse na Camada 2.
- **Se o `postgres-mcp` estiver montado junto a servidores pesados** (como [MongoDB MCP](./mongodb.md), [Redis MCP](./redis.md), [Supabase MCP](./supabase.md) ou pilhas de navegador/desenvolvimento): envolva todo o `.mcp.json` com `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) para amortizar as `8` ferramentas de diagnóstico do PostgreSQL dentro do microkernel compartilhado de `387` tokens.

---

## Perguntas Frequentes (FAQ)

### 1. Vale a pena dobrar o `crystaldba/postgres-mcp` com `mcp-diet` se ele custa apenas 1.286 tokens?
Isoladamente, dobrar `1.286 → 387` tokens economiza `69,9%` (`899` tokens/rodada), o que é modesto perto de servidores de dezenas de milhares de tokens. Na prática, engenheiros raramente rodam o PostgreSQL sozinho—incluir o `postgres-mcp` em um `.mcp.json` multi-servidor via `hardfence mcp-diet` permite compartilhar o mesmo microkernel de `387` tokens com Redis, MongoDB, Supabase ou ferramentas de desenvolvimento com custo marginal de Camada 1 praticamente zero.

### 2. Por que `explain_query` (351 tokens) é maior que as outras ferramentas do PostgreSQL?
`explain_query` dedica `300` dos seus `351` tokens ao `inputSchema`, definindo especificamente a matriz `hypothetical_indexes` (`table`, `columns`, tipo de índice `using`) exigida pela extensão HypoPG do PostgreSQL para que os agentes simulem o impacto de índices antes de criar índices reais.

### 3. Como o `crystaldba/postgres-mcp` se compara ao antigo `@modelcontextprotocol/server-postgres` da Anthropic?
O arquivado `@modelcontextprotocol/server-postgres` expunha apenas uma ferramenta `query` (`42` tokens brutos), obrigando o modelo a escrever consultas manuais em `pg_catalog` e `EXPLAIN`. O `crystaldba/postgres-mcp` troca `1.286` tokens por `8` ferramentas estruturadas de DBA (`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`), elevando a confiabilidade diagnóstica enquanto continua compacto para dobrar.

### 4. O que realmente provoca explosões de tokens em sessões de PostgreSQL MCP?
Resultados de Camada 2 (`tools/call`): árvores de execução `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` sem truncamento, longas consultas SQL de ORM vindas de `pg_stat_statements` via `get_top_queries` e despejos de `list_objects` / `get_object_details` em esquemas com centenas de tabelas ou colunas.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de Bancos de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark do MySQL MCP](./mysql.md)
- [Benchmark do SQLite MCP](./sqlite.md)
- [Benchmark do Supabase MCP](./supabase.md)
