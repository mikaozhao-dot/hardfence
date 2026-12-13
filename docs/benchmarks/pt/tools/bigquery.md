# Benchmark de Tokens do BigQuery MCP (`googleapis/mcp-toolbox`): Camada 1 Compacta vs. Explosão de `RECORD`/`STRUCT` na Camada 2

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [简体中文](../../zh-CN/tools/bigquery.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

O servidor oficial do Google Cloud [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (configuração pré-construída `bigquery.yaml`) adota uma abordagem disciplinada no design do esquema da Camada 1. Ao longo de **`9` ferramentas analíticas e de catálogo**, sua pegada bruta de `tools/list` é de apenas **`1.964` tokens por turno**—com blocos de `description` de nível superior somando apenas **`144` tokens em todo o servidor**. Dobrar o BigQuery por trás do `hardfence mcp-diet` reduz a sobrecarga do Turno 1 em **`80,3%`** (`1.964 → 387` tokens/turno).

Contudo, qualquer engenheiro que já conectou um agente de IA a um data warehouse Google BigQuery em produção sabe que `1.964` tokens na Camada 1 raramente explicam o susto na fatura. **A Camada 2 (respostas `tools/call`) domina o consumo de tokens do BigQuery MCP**: uma única chamada `get_table_info` em uma tabela larga de eventos com campos aninhados `RECORD`/`STRUCT`, ou um despejo irrestrito de `list_table_ids` / `execute_sql`, injeta rotineiramente **10×–50×** mais tokens do que todo o catálogo da Camada 1.

---

## Resumo do Benchmark e Proveniência dos Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Alvo** | `BigQuery MCP (googleapis/mcp-toolbox)` | Conjunto pré-construído do BigQuery (`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`) |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído de [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox) (`commit a06773c5df4df550eec0bc52e43f3d336a70c5b5`) |
| **Ferramentas Expostas** | **9** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **Pegada Bruta `tools/list`** | **1.964 tok/turno** | `144` tokens de `description` + `1.660` tokens de `inputSchema` (média de `218` tok/ferramenta) |
| **Pegada com Esquema Minificado** | **1.529 tok/turno** | `-22,1%` via `minify_tool_schema()` (as descrições já são mínimas) |
| **Pegada Dobrada (`hardfence mcp-diet`)** | **387 tok/turno** | **Redução de 80,3%** (microkernel fixo `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Compacto (Compact)` | Esquemas enxutos na Camada 1; **a Camada 2 (metadados `RECORD`/`STRUCT` e linhas SQL) domina** |

---

## Detalhamento da Camada 1: Esquemas Compactos de BI e ML (`1.964` Tokens)

Diferentemente do [Redis MCP](./redis.md) (`57,2%` de prosa) ou do [MongoDB MCP](./mongodb.md) (`34.827` tokens em ASTs), o `googleapis/mcp-toolbox` mantém as descrições concisas (`144` tokens no total entre as 9 ferramentas) e concentra `84,5%` (`1.660` tokens) em parâmetros analíticos tipados no `inputSchema`:

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | `27` desc / `498` `inputSchema` | 6 propriedades multidimensionais de análise de contribuição do BigQuery ML (`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | `20` desc / `267` `inputSchema` | 8 propriedades de escopo no Dataplex/catálogo (`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize`, etc.) |
| `ask_data_insights` | **217** | 151 | `36` desc / `163` `inputSchema` | Prompt analítico conversacional + matriz `table_references` |
| `forecast` | **202** | 202 | `12` desc / `174` `inputSchema` | Propriedades de previsão de séries temporais no BigQuery ML (`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | `8` desc / `158` `inputSchema` | Filtros `project`, `dataset`, `limit` e `prefix` |

As outras quatro ferramentas—`list_dataset_ids` (`155` tok), `get_table_info` (`127` tok), `execute_sql` (`118` tok) e `get_dataset_info` (`112` tok)—são notavelmente leves. Vale notar um ponto prático: **dobrar o `bigquery` via `hardfence mcp-diet` corta `80,3%` (`1.964 → 387` tokens/turno)**, o que traz retorno imediato sempre que o BigQuery compartilha o `.mcp.json` com servidores de nuvem, navegador ou outros bancos de dados (para comparação, a pilha de 5 servidores residentes em estação de trabalho cai de `193` ferramentas e `99.331 → 387` tok/turno, `-99,6%`).

---

## Detalhamento da Camada 2: Por Que o Consumo de Tokens do BigQuery MCP Explode em Execução

Em data warehouses BigQuery, a **Camada 2 (respostas `tools/call`)** é o verdadeiro gargalo orçamentário:

1. **Esquemas de Tabela com `RECORD` / `STRUCT` Aninhados (`get_table_info`):** Tabelas corporativas no BigQuery (exportações de eventos do GA4, exportações de faturamento, logs de telemetria) definem frequentemente **100–400+ colunas com subcampos `RECORD` (`REPEATED` / `STRUCT`) aninhados**. Chamar `get_table_info` devolve a árvore completa de esquema JSON—nomes de colunas, campos aninhados, descrições, modos e metadados de particionamento—consumindo facilmente `15KB–80KB` por tabela.
2. **Conjuntos de Dados com Milhares de Tabelas (`list_table_ids` / `search_catalog`):** Invocar `list_table_ids` sem `limit` e `prefix` estritos (especialmente em tabelas fragmentadas `events_YYYYMMDD`) ou `search_catalog` sem um `pageSize` reduzido inunda o contexto com milhares de identificadores de tabelas.
3. **Conjuntos de Resultados Analíticos Largos (`execute_sql`):** Executar `execute_sql` sem `dry_run: true` antes—ou retornar agregações analíticas largas sem `LIMIT`—introduz tanto inchaço de tokens quanto risco de cobrança por bytes escaneados no BigQuery.

### Checklist Prático de Mitigação para BigQuery
- **Use `execute_sql(..., dry_run=true)` primeiro:** O BigQuery MCP expõe explicitamente o booleano `dry_run` em `execute_sql`. Valide a sintaxe SQL e os bytes estimados antes de executar a consulta real.
- **Consulte `INFORMATION_SCHEMA.COLUMNS` com `SELECT column_name, data_type` em vez de chamar `get_table_info` às cegas em megatabelas:** Filtre por prefixo ou colunas de nível superior quando precisar apenas de alguns campos aninhados.
- **Sempre passe `prefix` + `limit` em `list_table_ids` e `pageSize` em `search_catalog`:** Evite que tabelas particionadas por data `events_2026*` inundem o Turno 2.
- **Proteja as cargas da Camada 2:** Conte com a trava de truncamento em `>16KB` do `hardfence mcp-diet` como disjuntor de segurança e empilhe o **Terse** (`__terse_table__`) caso seu fluxo extraia tabelas analíticas com múltiplas linhas abaixo de 50KB que se beneficiem de deduplicação de chaves sem perdas.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP para Pilhas BigQuery

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% inicial em catálogos grandes | Nativo (`defer_loading: true`), 0 processos extras | Zero processo adicional para análises exclusivas no Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial (`--shrinkfit` >20k caracteres) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Excelente encaixe ao rodar `mcp-toolbox` sobre Streamable HTTP |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Suporta HTTP/SSE remoto + quarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + DB de apoio + Web GUI | Isola ferramentas de `"BI / Warehouse"` em um workspace dedicado |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; **40%–80%+ em linhas tabulares** | Proxy transparente `stdio` em Python (`terse-mcp`) | **Maior ROI na Camada 2 para JSON de `execute_sql` e `get_table_info`** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **80,3%** no BigQuery (`1.964 → 387`); **99,6%** em 5 servidores (`99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas, 0 chamadas de rede | Dobragem BM25 zero-dep + teto de `16KB` + `token-autopsy` |

### Contrapartidas Arquiteturais Honestas
- **Anthropic `defer_loading` / Tool Search** adia as ferramentas de ML/BI do BigQuery dentro do Claude Code sem proxy, embora seja exclusivo da Anthropic e não comprima respostas largas de `execute_sql` ou `get_table_info`.
- **Atlassian `mcp-compressor`** é particularmente atraente se você implanta o `googleapis/mcp-toolbox` como serviço remoto Streamable HTTP / OAuth (o `--shrinkfit` também corta respostas >20.000 caracteres), ao passo que adiciona dependências compiladas em Rust/PyO3 e não oferece perícia offline de faturamento de sessão.
- **`mcpproxy-go`** funciona tanto com implantações `stdio` quanto HTTP/SSE remotas do `mcp-toolbox`, com descoberta BM25 e quarentena TPA, ao custo de manter um daemon Go persistente.
- **MetaMCP** isola com clareza o BigQuery de workspaces de engenharia de software via Docker + Web GUI, embora dentro do workspace ativo não faça dobragem de esquemas nem comprima saídas SQL da Camada 2.
- **Terse** (`terse-mcp`) ataca a dor real do BigQuery (**Camada 2**)—deduplicando linhas analíticas repetitivas de `execute_sql` e matrizes aninhadas de `get_table_info` via `__terse_table__` sem perdas—enquanto deixa a Camada 1 intacta a menos que seja empilhado sob um dobrador de Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** dobra o `bigquery` junto com servidores `stdio` locais para `387` tokens/turno (redução de `80,3%`) e aplica um teto rígido de truncamento `>16KB`. **Limitações honestas:** o `hardfence` suporta apenas `stdio` atualmente (sem Web GUI, sem proxy remoto Streamable HTTP/OAuth para instâncias hospedadas do `mcp-toolbox`), exige Python `3.11+` e trunca saídas `>16KB` com dicas de paginação em vez de usar serialização estrutural sem perdas ao estilo do Terse.

---

## Manual de Autoauditoria e Configuração em 60 Segundos

```bash
# 1. Medir offline a pegada da Camada 1 do BigQuery + MCPs auxiliares (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Verificar se despejos da Camada 2 (execute_sql / get_table_info) dominam seu consumo
uvx hardfence autopsy --days 7
```

- **Se estiver executando o `mcp-toolbox` via `stdio` local:** Agrupe o BigQuery dentro do `hardfence mcp-diet` (`1.964 → 387` tok/turno, redução de `80,3%`) para obter dobragem na Camada 1 + trava de segurança de `>16KB`, e opcionalmente empilhe o **Terse** para compressão tabular sem perdas no `execute_sql`.
- **Se estiver conectando a um endpoint remoto Streamable HTTP do `mcp-toolbox`:** Considere o **Atlassian `mcp-compressor`** ou o **`mcpproxy-go`**, já que o `hardfence` atualmente suporta apenas transporte `stdio`.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o BigQuery MCP recebe a tag `Compacto (Compact)` com 1.964 tokens se as contas de data warehouse costumam ser altas?
Porque o `bigquery.yaml` do `googleapis/mcp-toolbox` mantém as strings de `description` em apenas `144` tokens ao longo de `9` ferramentas (`1.964` tokens brutos no total). O consumo massivo de tokens no BigQuery ocorre na **Camada 2 (`tools/call`)**, quando `get_table_info` despeja colunas aninhadas `RECORD`/`STRUCT` ou `execute_sql` devolve tabelas analíticas largas.

### 2. Qual é a única melhor prática SQL para economizar tokens no BigQuery MCP?
Passe `dry_run: true` em `execute_sql` antes de rodar consultas exploratórias, evite `SELECT *` em tabelas `RECORD` largas e consulte `INFORMATION_SCHEMA.COLUMNS` com filtros estreitos `WHERE table_name = ...` em vez de puxar árvores de 400 colunas via `get_table_info` sem necessidade.

### 3. O `mcp-diet` funciona se eu executar o `googleapis/mcp-toolbox` sobre Streamable HTTP remoto?
Não—o `hardfence mcp-diet` atualmente suporta apenas transporte `stdio`. Se a sua instância `mcp-toolbox` roda remotamente sobre Streamable HTTP ou OAuth, use **Atlassian `mcp-compressor`** ou **`mcpproxy-go`**, ou execute `mcp-toolbox --stdio` localmente por trás do `mcp-diet`.

### 4. Devo combinar um dobrador de Camada 1 com o `Terse` para análises no BigQuery?
Sim, se você retorna com frequência 20–100+ linhas de resultado uniformes de `execute_sql`. Empilhar o `Terse` (`__terse_table__`) na Camada 2 com um dobrador de Camada 1 (`mcp-diet` / `mcp-compressor`) resolve tanto o esquema de `1.964` tokens quanto as chaves repetitivas de linhas analíticas.

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark de Tokens do PostgreSQL MCP](./postgresql.md)
- [Benchmark de Tokens do MySQL MCP](./mysql.md)
- [Benchmark de Tokens do MongoDB MCP](./mongodb.md)
