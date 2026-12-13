# MongoDB MCP (`mongodb-js/mongodb-mcp-server`): Benchmark de Consumo de Tokens e Guia de Otimização

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [简体中文](../../zh-CN/tools/mongodb.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

Entre todos os 7 servidores MCP de banco de dados avaliados na Categoria 3, o oficial [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`mongodb-mcp-server@3.5.0`) está em outra ordem de grandeza. Seu catálogo completo registra **49 ferramentas** consumindo **`34.827` tokens brutos por rodada**—média de **`711` tokens por ferramenta**, mais de **4×** o peso por ferramenta do [PostgreSQL MCP](./postgresql.md) (`161` tok/ferramenta) ou do [Redis MCP](./redis.md) (`154` tok/ferramenta), e quase **18×** o servidor inteiro do [BigQuery MCP](./bigquery.md) (`1.964` tok).

Inspecionar o JSON Schema bruto serializado por `@modelcontextprotocol/server` explica por que o simples corte de docstrings mal faz diferença: **`91,0%` de todo o servidor (`31.700` de `34.827` tokens) reside dentro de `inputSchema`**, e não em `description`. Mesmo após executar `minify_tool_schema()`, o MongoDB ainda pesa **`16.233` tokens/rodada**—maior que pilhas inteiras de múltiplos servidores. Apenas a descoberta preguiçosa completa na Camada 1 via `hardfence mcp-diet` reduz o catálogo para **`387` tokens/rodada (redução de `98,9%`)**.

---

## Resumo do Benchmark e Fonte de Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Avaliado** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | Catálogo completo `AllTools` de `npm mongodb-mcp-server@3.5.0` via `McpServer.listTools()` |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído de [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server) (`commit e4e0374936e6a3f087a88993513828a758cb71f4`) |
| **Ferramentas Expostas** | **49** *(27 principais sem credenciais Atlas)* | MongoDB completo + Atlas + Atlas Local + Assistant (`49` > teto de `40` ferramentas do Cursor) |
| **Consumo Bruto (`tools/list`)** | **34.827 tok/rodada** | `2.228` tokens de descrição + **`31.700` tokens de `inputSchema` (91,0%)** (`711` em média por ferramenta) |
| **Esquema Minificado** | **16.233 tok/rodada** | `-53,4%` via `minify_tool_schema()`, porém ainda `>16k` tokens devido às ASTs `oneOf`/`anyOf` |
| **Dobrado (`hardfence mcp-diet`)** | **387 tok/rodada** | **Redução de 98,9%** (microkernel fixo `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Texto prolixo` (`Verbose prose`), `Esquemas profundos` (`Deep schemas`), `Enums redundantes` (`Redundant enums`) | Apenas a ferramenta `atlas-streams-build` consome `5.495` tokens |

Nota sobre configuração de execução: sem credenciais de API do Atlas, o `mongodb-mcp-server` registra `27` ferramentas principais do MongoDB por padrão; ativar os conjuntos completos Atlas + Atlas Local + Assistant eleva o catálogo para `49` ferramentas (`34.827` tokens) e rompe o limite de 40 ferramentas do Cursor.

---

## Análise da Camada 1: Megaferramentas Streams de 89 Propriedades e ASTs Profundas de Consulta

No `mongodb-mcp-server`, apenas seis ferramentas respondem por mais de **64% (`22.313` de `34.827` tokens)** de todo o catálogo:

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5.495** | 2.180 | `197` desc / `5.279` `inputSchema` | **89 propriedades aninhadas**, **15 enums (62 valores)**, 5 esquemas `anyOf` multi-nuvem (Kafka, Cluster, S3, Https, AWSKinesisDataStreams, Databricks OAuth) |
| `export` | **3.590** | 954 | `19` desc / `3.556` `inputSchema` | `oneOf` de `exportTarget` incorpora toda a AST de `find` + pipeline `aggregate` + `$vectorSearch` (profundidade JSON `21`, profundidade lógica `11`) |
| `explain` | **3.578** | 1.017 | `56` desc / `3.507` `inputSchema` | `oneOf` de `method` incorpora toda a AST de `find` + `aggregate` + `count` + `$vectorSearch` (`35` props, profundidade JSON `21`) |
| `atlas-streams-manage` | **3.440** | 1.820 | `107` desc / `3.314` `inputSchema` | **79 propriedades**, **11 enums (45 valores)**, 5 blocos `anyOf` para ciclo de vida, autoescalonamento, checkpoints e DLQ |
| `create-index` | **3.311** | 941 | `9` desc / `3.285` `inputSchema` | **27 propriedades**, `4` enums (`11` valores), ramos `oneOf` para índices clássicos vs. Atlas Search / Vector Search (`profundidade 14`) |
| `aggregate` | **2.899** | 595 | `13` desc / `2.869` `inputSchema` | `22` propriedades, uniões completas de estágios `$vectorSearch` + `$search` (`profundidade 14`) |

Inspecionar esses números expõe três fatos críticos para engenharia em produção:
1. **O Prompt Caching é frágil a `34.827` tokens:** Se você montar o MongoDB mesmo ao lado de uma pilha modesta de desenvolvimento (digamos [PostgreSQL MCP](./postgresql.md), [Redis MCP](./redis.md) e GitHub), qualquer expiração de TTL de 5 minutos, criação de subagente ou reconexão MCP dispara uma enorme perda de cache—e, em um catálogo de `49` ferramentas, a diluição de atenção torna alucinações de parâmetros muito mais prováveis em `aggregate` e `create-index`.
2. **A minificação sozinha não salva o MongoDB:** Mesmo com toda descrição redundante removida (`16.233` tokens minificados), as uniões Zod-para-JSON-Schema `oneOf`/`anyOf` do MongoDB continuam com quase metade do tamanho de toda a linha de base de 5 servidores de estação de trabalho (`193` ferramentas = `99.331` → `387` tok/rodada, redução de `99,6%`). O dobramento preguiçoso por rodada é obrigatório.
3. **Podar ferramentas ajuda mesmo antes de dobrar:** Se você nunca usa Atlas Streams ou provisionamento de clusters Atlas, desativar esses conjuntos reduz a superfície de `49` para `27` ferramentas principais antes de dobrar as ASTs restantes de `find`/`aggregate`/`explain` para `387` tokens.

---

## Análise da Camada 2: Documentos BSON Sem Projeção e Árvores `explain`

A flexibilidade *schemaless* do MongoDB cria armadilhas perigosas na **Camada 2 (`tools/call`)**, mesmo quando `responseBytesLimit` existe em vários esquemas:

1. **Documentos não projetados em `find` e `aggregate`:** Documentos MongoDB em produção frequentemente carregam matrizes embutidas, logs de auditoria, webhooks da Stripe ou vetores de *embedding*. Chamar `find` sem `projection` explícito e `limit` restrito devolve documentos EJSON de vários kilobytes para cada registro encontrado.
2. **Amostragem polimórfica em `collection-schema`:** Executar `collection-schema` com um `sampleSize` alto em coleções heterogêneas gera árvores aninhadas de tipos gigantescas cobrindo dezenas de subcampos opcionais.
3. **`explain` com estatísticas verbosas de execução:** Pedir a verbosidade `allPlansExecution` no `explain` retorna árvores completas do plano vencedor e dos planos candidatos rejeitados, limites de índice e estatísticas por estágio.
4. **Cargas acidentais de `export`:** Transmitir grandes exportações de consulta de volta pelo contexto do modelo em vez de arquivos delimitados ou limites `responseBytesLimit` estoura rapidamente `16KB–50KB`.

### Checklist Prático de Mitigação para MongoDB
- **Sempre passe `projection`, `limit` e `responseBytesLimit`:** Restrinja `find` e `aggregate` (`$project`, `$limit`) exatamente aos campos necessários.
- **Mantenha `sampleSize` baixo em `collection-schema`:** Faça amostras de `10–25` documentos primeiro antes de inspecionar registros atípicos.
- **Padronize `explain` em `queryPlanner` ou `executionStats`:** Reserve `allPlansExecution` apenas para regressões ativas na seleção de índices.
- **Use salvaguardas na Camada 2:** Mantenha ativa a barreira de truncamento `>16KB` do `hardfence mcp-diet` como teto rígido, ou empilhe o `Terse` ao iterar sobre matrizes repetitivas de documentos BSON.

---

## Comparação de 6 Soluções de Redução de Tokens MCP para Pilhas MongoDB

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Execução e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API da Anthropic e Claude Code | ~85% de redução inicial no catálogo | Nativo (`defer_loading: true`), 0 processos extras | Zero proxy local em ambientes exclusivos de Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial (`--shrinkfit` >20 mil caracteres) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Lida bem com ocultação de `inputSchema` Zod profundo + HTTP/OAuth remoto |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Contorna tetos de 40/128 ferramentas + quarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão de *workspaces* | Node.js + Docker Compose + banco de dados + Web GUI | Mantém o MongoDB de 34k tokens fora de *workspaces* sem banco |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; 40%–80%+ em matrizes JSON | Proxy `stdio` transparente em Python (`terse-mcp`) | Desduplica matrizes repetitivas BSON/EJSON sem perdas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **98,9%** no MongoDB (`34.827 → 387`); **99,6%** na pilha de 5 servidores (`99.331 → 387`) | Python `3.11+` stdlib puro, 0 deps externas, 0 chamadas de rede | Dobra BM25 em `<0,2ms` + truncamento `16KB` + `token-autopsy` |

### Compromissos Arquiteturais Honestos
- **Anthropic `defer_loading` / Tool Search** adia os `49` esquemas do MongoDB de forma limpa dentro do Claude Code e da API da Anthropic sem processos locais extras, mas não é portável para Cursor, Codex CLI ou Antigravity e deixa saídas de `find`/`aggregate` sem projeção sem compressão.
- **Atlassian `mcp-compressor`** colapsa a muralha de `31.700` tokens de `inputSchema` do `mongodb-mcp-server` atrás de `get_tool_schema` + `invoke_tool` tanto via `stdio` quanto via Streamable HTTP/OAuth, embora traga dependências compiladas Rust/PyO3/napi-rs e careça de autópsia offline de consumo por sessão.
- **`mcpproxy-go`** indexa todas as `49` ferramentas via BM25 enquanto contorna o teto de 40 ferramentas do Cursor e aplica quarentena de segurança TPA, ao custo de gerenciar um daemon Go persistente e uma Web UI.
- **MetaMCP** permite isolar o MongoDB em um *workspace* dedicado `"NoSQL-Ops"` em Docker/Node.js para que sessões diárias de código paguem `0` tokens de MongoDB—contudo, dentro desse *workspace* `"NoSQL-Ops"`, todos os `34.827` tokens ainda carregam no início salvo se combinados com dobramento por rodada.
- **Terse** (`terse-mcp`) brilha na Camada 2 quando `find` ou `aggregate` retornam matrizes homogêneas de documentos MongoDB (`__terse_table__`), mas não consegue reduzir sozinho a taxa de `34.827` tokens da Rodada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** corta o `mongodb-mcp-server` de `34.827` para `387` tokens/rodada (`98,9%` de redução) sem dependências externas e com zero chamadas de rede verificadas por AST. **Limitações honestas:** hoje o `hardfence` suporta apenas `stdio` (sem Web UI, sem proxy remoto Streamable HTTP ou OAuth), requer Python `3.11+` e aplica um teto rígido de truncamento `>16KB` em vez de serialização estrutural sem perdas ao estilo do Terse.

---

## Roteiro de Autoauditoria em 60 Segundos e Configuração

```bash
# 1. Medir se o MongoDB está rodando no modo principal de 27 ferramentas ou Atlas completo de 49 ferramentas
uvx hardfence mcp-audit

# 2. Verificar sessões históricas para falhas de prompt cache e picos de carga BSON na Camada 2
uvx hardfence autopsy --days 7
```

- **Dobramento obrigatório na Camada 1:** Nunca deixe `34.827` tokens (`49` ferramentas) expostos diretamente no `.mcp.json`; dobre via `hardfence mcp-diet` (`387` tok/rodada), `mcp-compressor`, `mcpproxy-go` ou `defer_loading` do Claude.
- **Desative conjuntos Atlas não utilizados + imponha projeções:** Remova o Atlas Streams se não utilizado e exija `projection` + `limit` + `responseBytesLimit` em toda chamada `find`/`aggregate`.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `mongodb-mcp-server` consome 34.827 tokens—muito maior que PostgreSQL ou Redis?
Ao contrário do [PostgreSQL MCP](./postgresql.md) (`1.286` tok) ou do [Redis MCP](./redis.md) (`8.328` tok, majoritariamente docstrings), o `mongodb-mcp-server` concentra **`31.700` tokens (91,0%) dentro de ASTs de `inputSchema` profundamente aninhadas**: só `atlas-streams-build` usa `5.495` tokens em `89` propriedades e `15` enums, enquanto `export` (`3.590` tok) e `explain` (`3.578` tok) embutem uniões completas de `find`/`aggregate`/`$vectorSearch` em ramos `oneOf`.

### 2. Apenas a minificação de esquema resolve o inchaço de tokens do MongoDB MCP?
Não. Mesmo depois que `minify_tool_schema()` remove espaços em branco e descrições, o MongoDB ainda consome **`16.233` tokens/rodada** (`49` ferramentas)—ainda ultrapassando o teto de 40 ferramentas do Cursor e consumindo ~42× mais tokens que o microkernel dobrado de `387` tokens do `hardfence mcp-diet`.

### 3. O `mongodb-mcp-server` sempre expõe 49 ferramentas?
`49` ferramentas (`34.827` tokens) é o catálogo completo `AllTools`, incluindo os módulos Atlas, Atlas Local e Assistant. Se você omitir credenciais de API do Atlas, `27` ferramentas principais do MongoDB são registradas por padrão—que ainda incluem esquemas pesados de `export`, `explain`, `create-index` e `aggregate` que se beneficiam fortemente do dobramento.

### 4. Como evitar que `find` e `aggregate` transbordem minha janela de contexto?
Sempre especifique `projection` (ou `$project`), `limit` e `responseBytesLimit` nas consultas, mantenha habilitada a barreira de truncamento de `16KB` do `hardfence mcp-diet` e empilhe o `Terse` se o fluxo exigir compressão sem perdas em grandes matrizes homogêneas de documentos.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de Bancos de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark do PostgreSQL MCP](./postgresql.md)
- [Benchmark do Redis MCP](./redis.md)
- [Benchmark do Supabase MCP](./supabase.md)
