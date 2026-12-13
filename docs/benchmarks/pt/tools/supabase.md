# Benchmark de Tokens do Supabase MCP (`@supabase/mcp-server-supabase`): 7 Domínios, Tutorial de 562 Tokens e Imposto de 12,6% em Anotações

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [简体中文](../../zh-CN/tools/supabase.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

O servidor MCP oficial do Supabase (`@supabase/mcp-server-supabase@latest`) é muito mais do que um invólucro SQL para Postgres. A sondagem ao vivo do servidor `stdio` local revela **`37` ferramentas distribuídas por 7 domínios operacionais distintos**—Organizações/Projetos/Custos, Postgres SQL/Migrações, ClickHouse `query_logs`, GraphQL `search_docs`, Edge Functions, Ramificação de Banco de Dados estilo Git (Branching) e Notebooks Analíticos—consumindo **`10.500` tokens brutos no Turno 1**.

A inspeção do JSON `tools/list` sondado expõe **três fontes combinadas de inchaço de esquema na Camada 1**: um enorme construtor `oneOf` de notebooks multicélula (`create_notebook` com `1.414` tokens), docstrings instrucionais gigantes embutidos (`3.397` tokens no total, liderados pelo tutorial GraphQL de `562` tokens em `search_docs`) e **`1.319` tokens (`12,6%`) de metadados `annotations` do MCP** espalhados por todas as `37` ferramentas. Dobrar o `@supabase/mcp-server-supabase` com o `hardfence mcp-diet` reduz a sobrecarga do Turno 1 de **`10.500 → 387` tokens/turno (redução de `96,3%`)**, enquanto as flags de CLI `--features` e `--read-only` permitem podar domínios inteiros não utilizados direto na fonte.

---

## Resumo do Benchmark e Proveniência dos Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Alvo** | `Supabase MCP (@supabase/mcp-server-supabase)` | Servidor MCP oficial completo do Supabase com 7 domínios |
| **Fonte de dados** | **Medição local em estação** | Sonda `stdio` ao vivo: `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **Ferramentas Expostas** | **37** | Orgs/Projetos/Custos, Postgres SQL/Migrações, `query_logs`, `search_docs`, Edge Functions, Branching, Notebooks |
| **Pegada Bruta `tools/list`** | **10.500 tok/turno** | `3.397` tok de `description` + `4.967` tok de `inputSchema` + **`1.319` tok de `annotations` (12,6%)** (média de `284` tok/ferramenta) |
| **Pegada com Esquema Minificado** | **5.215 tok/turno** | `-50,3%` via `minify_tool_schema()` (remove `annotations` + tutoriais de GraphQL/notebook) |
| **Pegada Dobrada (`hardfence mcp-diet`)** | **387 tok/turno** | **Redução de 96,3%** (microkernel fixo `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | Combina ASTs `oneOf` de 1.414 tok para notebooks com tutoriais embutidos de 562 tok e 12,6% de `annotations` |

---

## Detalhamento da Camada 1: 3 Vetores Combinados em 7 Domínios Operacionais

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1.414** | 1.156 | `200` desc / `1.156` `inputSchema` | **40 propriedades**, **7 enums (18 valores)**, blocos `oneOf` multicélula SQL / Markdown / Gráfico (profundidade lógica `8` / JSON bruto `15`) |
| `query_logs` | **808** | 410 | `203` desc / `549` `inputSchema` | Documentação de esquema unificado de logs ClickHouse + parâmetros de timestamp/SQL |
| `run_notebook` | **712** | 185 | `479` desc / `176` `inputSchema` | Docstring instrucional de **479 tokens** regendo regras de execução multicélula |
| `search_docs` | **685** | 81 | `562` desc / `66` `inputSchema` | Tutorial de esquema GraphQL de **562 tokens** envolvendo uma única propriedade string `graphql_query` (queda de **`88,2%`** ao minificar!) |
| `deploy_edge_function` | **560** | 269 | `141` desc / `353` `inputSchema` | Esquema de envio multiarquivo `files[]`, `entrypoint_path`, `import_map_path` e `verify_jwt` (profundidade `6`) |

Três conclusões técnicas emergem da sonda local:
1. **`search_docs` e `run_notebook` representam inchaço extremo de prosa (`1.041` tokens apenas em duas descrições).** O `search_docs` encolhe de `685 → 81` tokens sob minificação porque `562` tokens correspondem a um tutorial inline de GraphQL.
2. **`create_notebook` é densidade pura de esquema (`1.414 → 1.156` tokens).** Mesmo após a minificação, sua matriz de células `oneOf` com 40 propriedades resiste à remoção—exatamente como os ASTs `oneOf` do [MongoDB MCP](./mongodb.md).
3. **`annotations` sozinho tributa cada turno em `1.319` tokens (`12,6%`).** Ao longo das `37` ferramentas, blocos `readOnlyHint`, `destructiveHint`, `idempotentHint` e `openWorldHint` consomem mais tokens do que todo o servidor [PostgreSQL MCP](./postgresql.md) (`1.286` tok)! Ao montar o Supabase junto com a linha de base de 5 servidores em estação de trabalho (`193` ferramentas = `99.331` → `387` tok/turno, redução de `99,6%`), a dobragem da Camada 1 torna-se indispensável.

---

## Detalhamento da Camada 2: Logs ClickHouse, Geração de `.d.ts` TypeScript e Blobs de Notebook

Mesmo depois de dobrar o catálogo de `37` ferramentas para `387` tokens, a **Camada 2 (respostas `tools/call`)** no Supabase pode inflar rapidamente o contexto:

1. **`query_logs` (Logs Unificados ClickHouse de Edge / Auth / Postgres):** Executar `query_logs` sem limites estreitos de `iso_timestamp_start` / `iso_timestamp_end` e um `LIMIT` SQL pequeno despeja enormes arrays JSON de cabeçalhos HTTP, user agents e metadados JWT de Auth.
2. **`generate_typescript_types`:** Retornar o arquivo completo de tipos `.d.ts` do banco de dados em um projeto Supabase de produção com 60 tabelas injeta dezenas de kilobytes de interfaces TypeScript geradas direto na transcrição do chat—e os reproduz em todo turno seguinte.
3. **`list_tables` (`verbose` + `schemas` amplos) e `run_notebook`:** Um `list_tables` sem filtros despeja definições completas de colunas/restrições entre `public`, `auth` e `storage`, enquanto `run_notebook` pode retornar até 50 saídas de célula em um único blob JSON.

### Checklist Prático de Mitigação para Supabase
- **Filtre domínios nativamente com `--features` e `--read-only`:** Se você apenas consulta Postgres e lê documentação, passe `--features database,docs --read-only` para que Branching, Edge Functions e Notebooks nem sequer sejam registrados.
- **Sempre limite o `query_logs`:** Passe janelas curtas de `iso_timestamp_start` / `iso_timestamp_end` e `LIMIT 20` dentro do SQL ClickHouse.
- **Filtre `list_tables` por `schemas: ["public"]`:** Evite despejar esquemas internos de `auth` e `storage`, salvo ao depurar gatilhos de RLS/autenticação.
- **Proteja a Camada 2 com truncamento em `16KB` ou `Terse`:** O `hardfence mcp-diet` trunca saídas `>16KB` com dicas de paginação (salvando sessões de inundações de `.d.ts` completos ou ClickHouse), enquanto o **Terse** comprime matrizes repetitivas de linhas de `query_logs` / `execute_sql` sem perdas.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP para Pilhas Supabase

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo (`defer_loading: true`), 0 processos extras | Zero processo adicional em fluxos Supabase exclusivos no Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial (`--shrinkfit` >20k caracteres) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Funciona tanto para `stdio` local quanto para o MCP HTTP remoto do Supabase |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Busca BM25 entre 37 ferramentas + quarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + DB de apoio + Web GUI | Isola `"Supabase Ops"` dos workspaces de frontend/design |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; 40%–80%+ em JSON tabular | Proxy transparente `stdio` em Python (`terse-mcp`) | Compressão sem perdas `__terse_table__` em `query_logs` e linhas SQL |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **96,3%** no Supabase (`10.500 → 387`); **99,6%** em 5 servidores (`99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas, 0 chamadas de rede | Dobragem BM25 `<0.2ms` + teto de `16KB` + `token-autopsy` |

### Contrapartidas Arquiteturais Honestas
- **Anthropic `defer_loading` / Tool Search** adia ferramentas secundárias do Supabase dentro do Claude Code / Messages API sem middleware local, mas não pode ser levado ao Cursor, Codex CLI ou Antigravity e não limita cargas de Camada 2 de `query_logs` / `generate_typescript_types`.
- **Atlassian `mcp-compressor`** comprime com limpeza a prosa de `search_docs` e `run_notebook` e suporta Streamable HTTP/OAuth remoto (útil ao conectar ao MCP HTTP hospedado do Supabase em vez de `stdio` local), ao custo de dependências compiladas Rust/PyO3 e ausência de perícia offline de faturamento de sessão.
- **`mcpproxy-go`** combina descoberta preguiçosa BM25 com quarentena contra Tool Poisoning Attack (TPA) entre servidores locais e HTTP, embora manter um daemon Go persistente seja mais pesado para desenvolvedores full-stack solo.
- **MetaMCP** mantém o Supabase isolado de forma organizada em um workspace Docker/Node.js `"Backend-DB"` para que tarefas de UI/texto paguem `0` tokens de Supabase, embora todas as `37` ferramentas carreguem antecipadamente dentro desse workspace se não houver dobragem por turno.
- **Terse** (`terse-mcp`) mira a Camada 2 (arrays de linhas de `query_logs` e `execute_sql`) via codificação `__terse_table__` sem perdas, deixando intocado o esquema `tools/list` de `10.500` tokens caso não esteja empilhado atrás de um dobrador de Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** dobra todas as `37` ferramentas do Supabase para `387` tokens/turno (redução de `96,3%`) com zero dependências externas e zero chamadas de rede verificadas por AST. **Limitações honestas:** o `hardfence` suporta apenas `stdio` hoje (sem Web GUI, sem proxy remoto Streamable HTTP ou OAuth para endpoints hospedados do Supabase), exige Python `3.11+` e aplica uma trava rígida de truncamento `>16KB` em vez de serialização estrutural sem perdas no estilo do Terse.

---

## Manual de Autoauditoria e Configuração em 60 Segundos

```bash
# 1. Medir offline seus esquemas ativos do Supabase + MCPs auxiliares (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Verificar se query_logs do ClickHouse ou prefixos de esquema dominam suas faturas
uvx hardfence autopsy --days 7
```

- **Pode + Dobre em conjunto:** Passe `--features database,docs` (ou o subconjunto necessário) no `@supabase/mcp-server-supabase` e dobre via `hardfence mcp-diet` (`387` tok/turno) ou `mcp-compressor` para que os esquemas restantes + `annotations` caiam até `96,3%`.
- **Proteja `query_logs` e `generate_typescript_types`:** Sempre restrinja `iso_timestamp_start`/`end` + `LIMIT` nos logs e conte com o teto de `16KB` do `mcp-diet` (ou **Terse**) para conjuntos de resultados largos.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `@supabase/mcp-server-supabase` consome 10.500 tokens—8× mais que o `postgres-mcp`?
Enquanto o [PostgreSQL MCP](./postgresql.md) (`1.286` tok) expõe `8` ferramentas focadas de DBA, o Supabase expõe **`37` ferramentas em 7 domínios operacionais**, incluindo um AST `create_notebook` de `1.414` tokens, `3.397` tokens de docstrings instrucionais (como o tutorial GraphQL de `562` tokens em `search_docs`) e `1.319` tokens (`12,6%`) de `annotations` MCP.

### 2. Posso reduzir os tokens do Supabase MCP sem instalar nenhum proxy?
Parcialmente. Passar as flags nativas do Supabase `--features` (ex.: `--features database,docs`) e `--read-only` remove domínios não utilizados como Notebooks, Branching e Edge Functions. Ainda assim, combinar as ferramentas restantes com o `hardfence mcp-diet` (`387` tok/turno) ou `defer_loading` elimina por completo a sobrecarga de `annotations` e `search_docs`.

### 3. O `mcp-diet` funciona com o endpoint MCP remoto hospedado do Supabase?
O `hardfence mcp-diet` atualmente suporta apenas transporte `stdio` (por exemplo, `npx -y @supabase/mcp-server-supabase`). Se você conecta a um endpoint remoto Streamable HTTP/OAuth em vez de `stdio` local, utilize o **Atlassian `mcp-compressor`** ou o **`mcpproxy-go`**.

### 4. Qual é a maior armadilha de tokens da Camada 2 no Supabase MCP?
Consultas `query_logs` no ClickHouse sem limites de `iso_timestamp_start`/`end` e `LIMIT`, além do `generate_typescript_types` despejando arquivos `.d.ts` inteiros de dezenas de tabelas diretamente no histórico da conversa.

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de Tokens do PostgreSQL MCP](./postgresql.md)
- [Benchmark de Tokens do Redis MCP](./redis.md)
- [Benchmark de Tokens do MongoDB MCP](./mongodb.md)
