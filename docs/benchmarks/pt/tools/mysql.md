# MySQL MCP (`benborla/mcp-server-mysql`): Benchmark de Consumo de Tokens e Análise Honesta de Sobrecusto Negativo

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [简体中文](../../zh-CN/tools/mysql.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

A maioria dos benchmarks de tokens MCP concentra-se em catálogos corporativos inchados com 50 ou 100 ferramentas. O [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) comprova exatamente a lição de engenharia oposta: **quando um servidor MCP de origem já é ultraminimalista, envolvê-lo isoladamente atrás de um proxy de dobramento de esquemas na verdade aumenta a sua conta de tokens.**

Extraído diretamente da definição no código-fonte (`index.ts` linhas 51–180), o `benborla/mcp-server-mysql` expõe **1 ferramenta** (`mysql_query`) consumindo apenas **`77` tokens brutos** por rodada. Como o `hardfence mcp-diet` expõe um microkernel fixo de `387` tokens (`mcp_discover` + `mcp_invoke`), dobrar o `mysql` isoladamente adiciona **`+310` tokens por rodada (redução de `-402,6%`)**. Engenharia honesta exige apontar explicitamente configurações de ROI negativo—e reservar o dobramento de esquemas para pacotes multi-servidor ou catálogos tipados mais ricos, como o `googleapis/mcp-toolbox` (`mysql.yaml`, 11 ferramentas).

---

## Resumo do Benchmark e Fonte de Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Avaliado** | `MySQL MCP (benborla/mcp-server-mysql)` | Executor SQL somente leitura de ferramenta única (`index.ts:51-180`) |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído de [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) (`commit b9c714e182422b9f18437242b80cf003adf1c7ea`) |
| **Ferramentas Expostas** | **1** | `mysql_query` (parâmetro string `sql`) |
| **Consumo Bruto (`tools/list`)** | **77 tok/rodada** | `22` tokens de descrição + `38` tokens de `inputSchema` (`77` em média por ferramenta) |
| **Esquema Minificado** | **77 tok/rodada** | `0%` de alteração (estrutura já minimalista) |
| **Dobrado Isolado (`hardfence mcp-diet`)** | **387 tok/rodada** | **-402,6% (`+310` tokens de sobrecusto se envolvido sozinho!)** |
| **Classificação de Inchaço** | `Compacto` (`Compact`) | Caso-limite de sobrecusto negativo no dobramento isolado; atenção aos resultados SQL na Camada 2 |

---

## Análise da Camada 1: Por Que o Dobramento Isolado Custa Mais Que a Exposição Direta

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | `22` desc / `38` `inputSchema` | Propriedade única obrigatória `sql` em string (`profundidade 3`, `1` prop, `0` enums) |

Todo proxy de dobramento de esquemas carrega um custo fixo de microkernel diferente de zero (`387` tokens no `mcp-diet`, e esquemas de encapsulamento comparáveis no `mcp-compressor` ou `mcpproxy-go`). Isso cria um ponto matemático rígido de equilíbrio:
- **Executando `benborla/mcp-server-mysql` sozinho:** A exposição direta de `mysql_query` custa `77` tokens/rodada; envolvê-lo isoladamente no `mcp-diet` custa `387` tokens/rodada—**uma perda líquida de `310` tokens (`-402,6%`)**, além de uma ida e volta extra de `mcp_discover` antes que o agente execute sua primeira consulta. **Nunca dobre um servidor de 1 ferramenta e `77` tokens por conta própria.**
- **Agrupando `mysql` dentro de uma pilha `.mcp.json` multi-servidor:** Quando você monta o `mysql` junto a servidores mais pesados—como [MongoDB MCP](./mongodb.md) (`34.827` tok), [Supabase MCP](./supabase.md) (`10.500` tok), [Redis MCP](./redis.md) (`8.328` tok) ou uma estação de trabalho de 5 servidores (`193` ferramentas = `99.331` → `387` tok/rodada, redução de `99,6%`)—o microkernel de `387` tokens já é amortizado pelos vizinhos pesados. Incluir `mysql_query` nesse índice BM25 compartilhado acrescenta **`0` token marginal na Camada 1**, economizando todos os `77` tokens nas rodadas que não usam MySQL.
- **Alternativa tipada de 11 ferramentas para MySQL:** Em contraste, o `googleapis/mcp-toolbox` distribui `mysql.yaml` com `11` ferramentas tipadas (`execute_sql`, `list_tables`, etc.), cujo custo de esquema na Camada 1 passa para quatro dígitos e torna positivo o dobramento em uma pilha mista de GCP e bancos de dados.

---

## Análise da Camada 2: Onde Servidores MySQL Minimalistas Ainda Queimam Contexto

Como o `benborla/mcp-server-mysql` canaliza *toda* inspeção de metadados e leitura de dados por meio de uma única ferramenta genérica `mysql_query` (sem parâmetros dedicados de `list_tables`, `describe_table` ou `limit` no esquema), **100% do desperdício real de tokens ocorre na Camada 2 (`tools/call`)**:

1. **Consultas `SELECT *` sem limite:** Sem um campo `limit` obrigatório no `inputSchema`, agentes executam rotineiramente `SELECT * FROM orders` ou `SELECT * FROM users` durante a depuração exploratória, despejando centenas de objetos JSON largos de linhas no histórico da conversa.
2. **Despejos ruidosos de `INFORMATION_SCHEMA.COLUMNS`:** Como não existe uma ferramenta compacta `describe_table` (ao contrário de `get_object_details` no [PostgreSQL MCP](./postgresql.md) ou `get_table_schema` no [SQLite MCP](./sqlite.md)), modelos frequentemente executam `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...`, trazendo dezenas de colunas de metadados (`PRIVILEGES`, `CHARACTER_SET_NAME`, `COLLATION_NAME`, `EXTRA`, `GENERATION_EXPRESSION`) para cada coluna do banco.
3. **Chaves JSON repetidas por linha:** Retornar 50 linhas do MySQL como uma matriz JSON de objetos repete cada nome de coluna 50 vezes em texto puro por todas as rodadas seguintes.

### Checklist Prático de Mitigação para MySQL
- **Projete colunas de `INFORMATION_SCHEMA` explicitamente:** Instrua os agentes (via `CLAUDE.md` / regras do projeto) a selecionar apenas `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY` em vez de `SELECT *` em `INFORMATION_SCHEMA.COLUMNS`.
- **Imponha `LIMIT` + projeção de colunas:** Exija listas explícitas de colunas e `LIMIT 20` (ou `COUNT(*)` antes) em chamadas exploratórias de `mysql_query`.
- **Mantenha guardrails na Camada 2 mesmo sem dobramento na Camada 1:** Se o `mysql` estiver em um pacote multi-servidor `mcp-diet`, a barreira de truncamento `>16KB` do `hardfence` impede que despejos acidentais de `SELECT *` contaminem a sessão; se você processa rotineiramente saídas grandes de múltiplas linhas abaixo de 50KB sem truncamento, empilhe o `Terse` (`__terse_table__`) para desduplicar chaves de coluna repetidas sem perdas.

---

## Comparação de 6 Soluções de Redução de Tokens MCP para Fluxos MySQL

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Execução e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API da Anthropic e Claude Code | ~85% em catálogos grandes (desnecessário isolado para 77 tok) | Nativo (`defer_loading: true`), 0 processos extras | Mantenha `mysql_query` carregada; adie servidores vizinhos mais pesados |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% em catálogos grandes (`--shrinkfit` >20 mil caracteres) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Ótimo para pacotes multi-servidor ou HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial em pilhas multi-servidor | Daemon Go compilado + Web UI | Quarentena TPA ao misturar MySQL com MCPs comunitários |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão de *workspaces* | Node.js + Docker Compose + banco de dados + Web GUI | Isola perfis MySQL de conjuntos pesados não relacionados |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; 40%–80%+ em matrizes de linhas | Proxy `stdio` transparente em Python (`terse-mcp`) | **Maior ROI isolado para `mysql_query`**, comprimindo matrizes largas de linhas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **-402,6% isolado** (`77 → 387`); **99,6%** no pacote de 5 servidores (`99.331 → 387`) | Python `3.11+` stdlib puro, 0 deps externas, 0 chamadas de rede | Auditoria honesta (`mcp-audit`) sinaliza micro-servidores + teto `16KB` |

### Compromissos Arquiteturais Honestos
- **Por Que o `Terse` Vence Isoladamente Aqui:** Como o `benborla/mcp-server-mysql` tem praticamente zero inchaço na Camada 1 (`77` tokens), o **Terse** (`terse-mcp`) é a única ferramenta da matriz que entrega economia positiva isolada em uma sessão pura de MySQL—desduplicando nomes de coluna repetidos nas linhas retornadas por `mysql_query` via `__terse_table__` sem adicionar uma fachada de 387 tokens na Camada 1.
- **Anthropic `defer_loading` / Tool Search** funciona melhor mantendo `mysql_query` *sem adiamento* enquanto adia servidores acompanhantes pesados, embora continue restrito ao Claude Code e à API da Anthropic.
- **Atlassian `mcp-compressor` e `mcpproxy-go`** compartilham a mesma física de equilíbrio do `mcp-diet` em servidor único: só agrupe o `mysql` atrás deles quando outros servidores `stdio` ou HTTP/OAuth pesados estiverem ativos.
- **MetaMCP** permite montar um *workspace* mínimo `"SQL-Only"` em Docker/Node.js para que agentes de código não carreguem servidores irrelevantes, embora adicione sobrecarga de infraestrutura Docker e banco de dados.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** fornece a verificação offline `mcp-audit` que alerta imediatamente quando um servidor é menor que `387` tokens. **Limitações honestas:** o `mcp-diet` suporta apenas `stdio` hoje (sem Web UI nem proxy remoto HTTP/OAuth), requer Python `3.11+`, adiciona `+310` tokens se envolvido sozinho ao redor do `mysql` e impõe um teto rígido de truncamento `>16KB` em vez de codificação tabular sem perdas no estilo do Terse.

---

## Roteiro de Autoauditoria em 60 Segundos e Configuração

Verifique se o seu servidor MySQL está isolado ou escondido dentro de um gargalo multi-servidor:

```bash
# 1. Inspecionar cada servidor MCP na sua configuração offline (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Verificar se respostas SELECT * na Camada 2 estão inflando suas sessões MySQL
uvx hardfence autopsy --days 7
```

- **Se `benborla/mcp-server-mysql` for o seu único MCP (`77` tokens):** deixe-o sem envoltório na Camada 1 e, opcionalmente, coloque o **Terse** (`terse-mcp`) à frente se você consulta grandes matrizes repetitivas de linhas.
- **Se `mysql` estiver montado junto a servidores pesados** (ex.: [Redis MCP](./redis.md), [MongoDB MCP](./mongodb.md) ou [BigQuery MCP](./bigquery.md)): inclua-o em um único pacote `hardfence mcp-diet` para pagar `387` tokens no total em vez de `Σ(todos os servidores) + 77`, ganhando ainda a proteção de truncamento `16KB` contra enchentes acidentais de `SELECT *`.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `hardfence mcp-diet` reporta `-402,6%` de redução de tokens em `benborla/mcp-server-mysql`?
Porque `benborla/mcp-server-mysql` expõe uma única ferramenta `mysql_query` custando apenas `77` tokens brutos, enquanto o microkernel `mcp_discover` + `mcp_invoke` do `mcp-diet` possui uma pegada fixa de `387` tokens. Envolver um servidor de `77` tokens isoladamente adiciona, portanto, `310` tokens (`-402,6%`). Você só obtém economia líquida quando o `mysql` compartilha esse microkernel de `387` tokens com servidores MCP mais pesados.

### 2. Todos os servidores MySQL MCP têm apenas ~77 tokens?
Não. `benborla/mcp-server-mysql` é intencionalmente um wrapper mínimo de ferramenta única. Outras implementações—como `mysql.yaml` de `googleapis/mcp-toolbox`—definem `11` ferramentas tipadas (`execute_sql`, `list_tables`, etc.), comportando-se de forma muito mais próxima ao [PostgreSQL MCP](./postgresql.md) (`1.286` tok) ou ao [BigQuery MCP](./bigquery.md) (`1.964` tok).

### 3. Qual ferramenta de redução de tokens realmente ajuda uma configuração isolada de `benborla/mcp-server-mysql`?
**Terse** (`inth3shadows/terse`), porque `100%` do inchaço em um servidor SQL de 1 ferramenta ocorre na Camada 2 (matrizes de linhas de `tools/call` e saídas de `INFORMATION_SCHEMA`), e não na Camada 1 (`tools/list`).

### 4. Como impedir que um agente despeje uma tabela MySQL inteira via `mysql_query`?
Exija `LIMIT` e projeção explícita de colunas nas instruções do agente, evite `SELECT *` em `INFORMATION_SCHEMA.COLUMNS` e use uma barreira de truncamento `>16KB` (`hardfence mcp-diet` dentro de um pacote multi-servidor) ou `mcp-compressor --shrinkfit` como disjuntor rígido.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de Bancos de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark do PostgreSQL MCP](./postgresql.md)
- [Benchmark do SQLite MCP](./sqlite.md)
- [Benchmark do BigQuery MCP](./bigquery.md)
