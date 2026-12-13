**Idiomas:** [English](../../en/tools/aws.md) | [简体中文](../../zh-CN/tools/aws.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`): Inchaço de Manuais de Prompt, Monorepo e Payloads em Lote da CLI

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links do GitHub. O `hardfence` é estritamente somente `stdio` hoje (sem Web GUI, Streamable HTTP remoto ou proxy OAuth), exige Python `>=3.11` e aplica um limite rígido de truncamento de respostas de `16KB` (`16.384` bytes) em vez de serialização JSON sem perdas. Todas as contagens de esquema podem ser auditadas offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Extração de esquema de repositório público (`public_repo_extracted`):** Como a invocação ao vivo de ferramentas MCP da AWS exige credenciais ativas da nuvem, todas as contagens de tokens do AWS MCP neste benchmark foram extraídas diretamente do repositório público upstream [`awslabs/mcp`](https://github.com/awslabs/mcp) no commit `6c9aade7988bd352dd7a77427e60efbc087e078a` (`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`) e medidas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

À primeira vista, o `aws-api-mcp-server` parece enganosamente pequeno comparado a servidores MCP de nuvem gigantescos com múltiplos endpoints. Em vez de registrar uma ferramenta MCP por serviço ou ação de API da AWS, a AWS Labs comprimiu toda a superfície da AWS CLI atrás de **3 meta-ferramentas** (`suggest_aws_commands`, `call_aws` e `get_execution_plan`).

Ainda assim, essas **3 ferramentas consomem `2.266` tokens brutos por turno** — uma média de **`755` tokens por ferramenta**, mais que o dobro da densidade por ferramenta do [Azure MCP](../tools/azure.md) (`368` tok por ferramenta) e do [Cloudflare MCP](../tools/cloudflare.md) (`320` tok por ferramenta). Ainda mais revelador: executar o esquema minificado determinístico (`minify_tool_schema()`) remove **85,4%** desse peso (`2.266 → 331` tokens), provando que quase todo o imposto inicial do `aws-api-mcp-server` é **prosa de engenharia de prompt**, e não complexidade de parâmetros.

| Métrica | Valor | Observações |
|---|---:|---|
| **Fonte de dados** | `Extração de esquema de repositório público` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **Ferramentas expostas (`tools/list`)** | `3` | `suggest_aws_commands`, `call_aws`, `get_execution_plan` |
| **Imposto bruto inicial (`raw_tokens`)** | `2.266` tok/turno | Reinjetado em todo Turno 1 e cache miss |
| **Média de tokens por ferramenta** | `755` tok | Maior densidade de prosa por ferramenta entre os MCPs de Nuvem |
| **Tokens de esquema minificado** | `331` tok | **`-85,4%`** apenas com remoção de prosa e docstrings |
| **Tokens do proxy dobrado (`hardfence mcp-diet`)** | `387` tok/turno | Microkernel fixo `mcp_discover` + `mcp_invoke` (`-82,9%`) |
| **Tags de inchaço detectadas** | `Verbose prose`, `Deep schemas` | Avisos repetidos de descontinuação + manuais inline da CLI |

Sejamos francos sobre a matemática de servidor único aqui: se `aws-api-mcp-server` for o **único** servidor MCP em seu `.mcp.json`, dobrá-lo atrás do `hardfence mcp-diet` reduz `2.266 → 387` tokens/turno (`-82,9%`, economizando `1.879` tokens/turno), o que na verdade é `56` tokens mais pesado que a minificação pura de esquema (`331` tokens) e adiciona uma ida e volta de descoberta. Dobrar o `aws` **não** se torna transformador isoladamente — ele compensa quando o `aws-api-mcp-server` está dentro de uma pilha DevOps real ao lado do `aws-iac-mcp-server` (`8` ferramentas, `4.770` tokens brutos), [Kubernetes MCP](../tools/kubernetes.md) (`23` ferramentas padrão, `7.094` tokens brutos), [Azure MCP](../tools/azure.md) (`133` ferramentas, `48.933` tokens brutos) e [Cloudflare MCP](../tools/cloudflare.md) (`172` ferramentas, `55.112` tokens brutos). Em nossa linha de base de referência de 5 servidores na estação (`193` ferramentas = `99.331` tok/turno entre `davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502` e `gbrain` `9`/`3.471`), o `mcp-diet` mantém a pegada inicial total estável em **`387` tokens/turno (`-99,6%`)**.

---

## Arquitetura, Aviso de Descontinuação e Detalhamento de `top_heavy_tools`

Cada ferramenta exposta pelo `aws-api-mcp-server` tem seu custo exato de tokens detalhado abaixo:

| Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Delta de Minificação | Principal Mecanismo de Inchaço |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89,9%` | Manual de prompt de `3.000` chars + 9 exemplos de consultas em linguagem natural |
| `call_aws` | `907` | `152` | `-83,2%` | Guia de sintaxe de `2.791` chars, restrições de shell e tipos união `anyOf` |
| `get_execution_plan` | `424` | `85` | `-80,0%` | Mandato de fluxo de `1.305` chars + cabeçalho de descontinuação |
| **Total (`3` ferramentas)** | **`2.266`** | **`331`** | **`-85,4%`** | **Prosa de prompt responde por >85% do peso do esquema** |

Três achados estruturais se destacam ao inspecionar diretamente o esquema extraído de `server.py`:

1. **`DEPRECATION NOTICE` idêntico copiado 3/3 vezes:** Cada ferramenta (`suggest_aws_commands`, `call_aws` e `get_execution_plan`) começa com exatamente o mesmo aviso de 3 linhas `DEPRECATION NOTICE` informando que o `aws-api-mcp-server` está entrando em fim de desenvolvimento e instruindo o LLM a notificar o usuário ao final da conversa com um link para `src/aws-api-mcp-server/MIGRATION.md` (recomendando migração para o novo AWS MCP Server unificado). Repetir esse boilerplate nas três ferramentas desperdiça tokens em todas as múltiplas rodadas.
2. **Manuais de prompt inline disfarçados de descrições:** `suggest_aws_commands` embute `IMPORTANT`, `DO NOT use`, `Best practices for query formulation`, `CRITICAL: Query Granularity`, um passo a passo de decomposição EC2/EBS em 4 etapas e **9 exemplos completos de consulta** (`3.000` caracteres no total), embora seu `inputSchema` seja uma única string `query` (`maxLength: 2000`). Da mesma forma, `call_aws` gasta `2.791` caracteres instruindo o modelo sobre invocação única vs. em lote, `--region *` e operadores de shell proibidos (`|`, `grep`, `awk`, `>`, `$()`), enquanto seu esquema envolve `cli_command` em `anyOf[string, array<string>]` e `max_results` em `anyOf[integer, null]`.
3. **Proliferação de monorepo dentro de `awslabs/mcp`:** Equipes raramente param no `aws-api-mcp-server`. Dentro do mesmo monorepo `awslabs/mcp` ficam `aws-iac-mcp-server` (`8` ferramentas, **`4.770` tokens brutos**), `ccapi-mcp-server` (`14` ferramentas) e dezenas de servidores específicos por serviço cobrindo IAM, EKS, S3, Lambda, CloudWatch e CDK. Montar apenas `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` empilha silenciosamente 25 ferramentas e >10.000 tokens antes de qualquer servidor Kubernetes ou Git ser adicionado.

---

## Mecânica de Custo em Duas Camadas: Por Que o `aws-api-mcp-server` Ainda Consome Contexto

### Camada 1: Colapso de Prompt-Cache e Empilhamento no Monorepo
Como `2.266` tokens parece modesto perto de catálogos de `55.112` tokens, engenheiros frequentemente ignoram a AWS no `.mcp.json`. Porém, o desperdício na Camada 1 se multiplica em dois pontos:
- **Sensibilidade de prefixo multi-servidor:** Adicionar ou alternar qualquer servidor de serviço de `awslabs/mcp` reordena ou altera o prefixo combinado da lista de ferramentas, invalidando caches de prompt da Anthropic ou OpenAI por toda a conversa.
- **Expiração de TTL de 5 minutos durante execuções de Terraform/CloudFormation:** Fluxos de infraestrutura pausam frequentemente enquanto pilhas convergem ou aguardam checagens de CI. Qualquer intervalo além de 5 minutos expira o prefixo em cache, transformando a próxima verificação de status em uma nova gravação de cache sobre todos os esquemas DevOps montados.

### Camada 2: Bola de Neve de Payload em `tools/call` (`--region *` e Fan-Out em Lote)
O perigo muito maior no `aws-api-mcp-server` vive na **Camada 2 (`tools/call`)**. Em `call_aws`, a descrição instrui explicitamente o modelo a:
- Usar `--region *` para rodar um comando em **todas as regiões AWS habilitadas** em vez de iterar região por região.
- Passar **arrays de comandos independentes** para `cli_command` em modo lote sempre que possível.

Esse design economiza idas e voltas — mas cria bombas massivas de resposta. Uma chamada `call_aws(cli_command="aws ec2 describe-instances --region *")` sem filtro, um despejo de árvore de políticas IAM ou um tail de logs do CloudWatch emite facilmente **20KB–100KB+ de JSON aninhado da AWS** em uma única resposta de ferramenta. Uma vez gravado no histórico de mensagens, esse payload é retransmitido em todas as múltiplas rodadas seguintes até a compactação de contexto disparar.

---

## Matriz Comparativa de 6 Soluções para Pilhas MCP de Nuvem e DevOps

Todas as seis soluções ativamente mantidas de redução de tokens MCP lidam com fluxos AWS de maneiras distintas:

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas para Equipes AWS |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; API Anthropic / Claude Code (`0` processos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Claude / Claude Code; inutilizável no Cursor, Codex CLI ou Antigravity; sem compressão JSON na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; ajustável `low/medium/high/max`; `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Exige binários nativos compilados; sem autópsia offline de faturamento de sessão não-MCP ou forense de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário Go compilado + Web UI embutida | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta economia BM25 inicial (contorna limites 40/128) | Ciclo de vida do daemon + aprovações de quarentena adicionam peso; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | MIT; Node.js + Docker Compose + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados com interruptores por ferramenta e sobrescritas de metadados | Depende da granularidade da divisão de workspace | Pilha pesada de Docker/BD; sem dobragem BM25 por turno dentro de um workspace ativo; upstream relata atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | MIT; proxy transparente Python (`terse-mcp==0.52.2`) | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | **0%** de dobragem de esquema na Camada 1; sobrecarga única de primer de formato; precisa empilhar com um dobrador de Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT; stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, truncamento `16KB` + `token-autopsy` | **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`); **`82,9%`** no `aws` isolado | **Somente `stdio`** (sem Web GUI, Streamable HTTP ou OAuth); exige Python `>=3.11`; truncamento rígido em `16KB` descarta linhas excedentes |

### Onde Cada Concorrente Vence (e Perde) na AWS
- **Quando o `Terse` brilha:** Como o JSON da AWS CLI (`Reservations`, `Instances`, `SecurityGroups`, `Tags`) repete chaves idênticas centenas de vezes, o `Terse` comprime respostas de `call_aws` em **40%–80%+** sem perder um único ARN ou tag — ao contrário do truncamento rígido de `16KB` do `hardfence`, que corta instâncias finais e exige `--query` ou paginação.
- **Quando `mcp-compressor` ou `mcpproxy-go` vencem:** Se sua migração na AWS segue `MIGRATION.md` rumo a endpoints remotos Streamable HTTP / OAuth ou combina dezenas de servidores IaC comunitários com docstrings não confiáveis, o suporte HTTP/OAuth do `mcp-compressor` ou a quarentena TPA e classificação `call_tool_destructive` do `mcpproxy-go` resolvem problemas que o `hardfence` somente `stdio` não toca.
- **Quando o `hardfence` vence:** Quando você roda servidores `stdio` locais de AWS, IaC, Kubernetes e Git entre Cursor, Claude Code e Codex CLI sem dependências PyPI de terceiros, quer o `mcp-diet` para achatar toda a pilha em `387` tokens/turno e quer o `token-autopsy` para confirmar se saídas da CLI ou expirações de cache causaram seu pico de fatura.

---

## Autoauditoria via CLI em 60 Segundos e Guia de Decisão por Cenário

Meça sua pegada real de AWS + DevOps MCP offline em menos de um minuto (zero chamadas de rede):

```bash
# 1. Inspecionar o imposto de esquema no Turno 1 de todo servidor MCP stdio configurado
uvx hardfence mcp-audit

# 2. Atribuir os últimos 7 dias de gasto real da sessão (esquema vs. payloads Camada 2 vs. cache misses)
uvx hardfence autopsy --days 7

# 3. Dobrar pilhas stdio multi-servidor pesadas atrás do microkernel de 387 tokens (reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matriz de Decisão para Engenheiros AWS
1. **Rodando apenas `aws-api-mcp-server` (3 ferramentas) sozinho:** Mantenha direto, imponha filtros JMESPath `--query` e `max_results`, e envolva com **Terse** se saídas de `call_aws` incharem o histórico.
2. **Rodando `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes/Cloudflare localmente via `stdio`:** Habilite **`hardfence mcp-diet`** (ou **`mcp-compressor`**) para colapsar toda a pilha em ~387 tokens/turno, e empilhe **Terse** por baixo para payloads JSON da AWS sem perdas.
3. **Padronizado exclusivamente no Claude Code:** Use **Anthropic Tool Search (`defer_loading: true`)** com zero processos proxy.
4. **Migrando para endpoints AWS MCP remotos HTTP/OAuth ou servidores IaC de terceiros não auditados:** Escolha **`mcp-compressor`** (HTTP/OAuth + `--shrinkfit`) ou **`mcpproxy-go`** (quarentena TPA + portões de ferramentas destrutivas).
5. **Separando operações de produção AWS da codificação frontend em uma GUI:** Use workspaces do **MetaMCP** para que ferramentas AWS nunca carreguem durante tarefas sem relação.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `aws-api-mcp-server` tem média de 755 tokens por ferramenta quando possui apenas 3 ferramentas?
Mais de **85%** de sua pegada de `2.266` tokens vem de prosa de engenharia de prompt embutida dentro dos campos `description`: todas as 3 ferramentas repetem um `DEPRECATION NOTICE` idêntico de 3 linhas, `suggest_aws_commands` embute 9 exemplos de consultas em linguagem natural e regras de granularidade (`3.000` chars), e `call_aws` embute restrições de lote/shell (`2.791` chars). Executar `minify_tool_schema()` reduz o servidor de `2.266` para `331` tokens (`-85,4%`).

### 2. Vale a pena adicionar um proxy para dobrar apenas o `aws-api-mcp-server`?
Sozinho, o `hardfence mcp-diet` reduz `aws-api-mcp-server` de `2.266 → 387` tokens/turno (`-82,9%`), economizando `1.879` tokens/turno enquanto adiciona uma chamada de descoberta (`387` é ligeiramente maior que os `331` tokens da minificação pura). Dobrar passa a compensar claramente quando `aws-api-mcp-server` é empilhado com `aws-iac-mcp-server` (`4.770` tok), `ccapi-mcp-server` (`14` ferramentas), Kubernetes, Azure ou Cloudflare em um único `.mcp.json`.

### 3. O que causa explosões de tokens na Camada 2 em fluxos AWS MCP?
`call_aws` incentiva explicitamente `--region *` (fan-out multirregião) e arrays em lote de comandos CLI. Rodar comandos `describe-*` ou de logs sem filtro por todas as regiões habilitadas retorna frequentemente 20KB–100KB+ de JSON da AWS por turno, que é retransmitido em todas as múltiplas rodadas seguintes a menos que seja filtrado com `--query` / `max_results` da AWS CLI, comprimido sem perdas com `Terse` ou limitado a `16KB` pelo `mcp-diet`.

### 4. O `aws-api-mcp-server` ainda recebe atualizações ativas de recursos?
Não — cada esquema de ferramenta no commit extraído (`6c9aade7988bd352dd7a77427e60efbc087e078a`) abre com `` `DEPRECATION NOTICE: The AWS API MCP server is entering end of development` `` e direciona usuários para `src/aws-api-mcp-server/MIGRATION.md` para migrar para o novo AWS MCP Server.

---

## Benchmarks Relacionados
- [Benchmark Master de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Tokens do Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Benchmark de Tokens do Cloudflare MCP (`cloudflare/mcp-server-cloudflare`)](../tools/cloudflare.md)
- [Benchmark de Tokens do Kubernetes MCP (`containers/kubernetes-mcp-server`)](../tools/kubernetes.md)
