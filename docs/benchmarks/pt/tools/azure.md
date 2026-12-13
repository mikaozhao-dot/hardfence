**Idiomas:** [English](../../en/tools/azure.md) | [简体中文](../../zh-CN/tools/azure.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Azure MCP (`Azure/azure-mcp`): 133 Ferramentas, 40,1% de Repetição de Boilerplate e Violação de Limites de Ferramentas

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links do GitHub. O `hardfence` é estritamente somente `stdio` hoje (sem Web GUI, Streamable HTTP remoto ou proxy OAuth), exige Python `>=3.11` e impõe um limite rígido de truncamento de respostas em `16KB` (`16.384` bytes) em vez de serialização JSON sem perdas. Todas as pegadas de esquema podem ser auditadas offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Extração de esquema de repositório público (`public_repo_extracted`):** Como a invocação ao vivo de ferramentas do Azure MCP exige assinaturas autenticadas do Azure, todas as métricas deste benchmark foram extraídas diretamente do repositório público upstream [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) no commit `54f04ab1ade20b4adc4955cffea0833788307596` (`areas/*/src/*/Commands/**/*Command.cs` + `*Setup.cs` + `*OptionDefinitions.cs`) e calculadas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

Rodar o [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) em modo de operação completo (`--mode all`, apoiado pelo `CommandFactoryToolLoader`) expõe **133 ferramentas individuais distribuídas por 32 áreas de serviço do Azure** (`storage`, `keyvault`, `loadtesting`, `monitor`, `mysql`, `postgres`, `appconfig`, `kusto`, `deploy`, `servicebus`, `sql`, `workbooks`, `cosmos`, `foundry`, `redis`, `search` e mais).

No Turno 1, essas **133 ferramentas injetam `48.933` tokens brutos** no prefixo do sistema — cerca de **`368` tokens por ferramenta**, ou quase um quarto de uma janela de contexto de 200k tokens antes que um único prompt seja processado. Pior ainda, `133` ferramentas **quebram imediatamente o limite de 40 ferramentas do Cursor, o limite de 128 funções da OpenAI e o teto de 128 ferramentas do VS Code**, motivo exato pelo qual a Microsoft distribui um modo padrão `namespace` (`ServerToolLoader`) que colapsa a superfície em ~32 ferramentas roteadoras de namespace.

| Métrica | Valor | Observações |
|---|---:|---|
| **Fonte de dados** | `Extração de esquema de repositório público` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **Ferramentas expostas (`--mode all`)** | `133` | `32` áreas de serviço (modo `namespace` cai para ~32 roteadores) |
| **Imposto bruto inicial (`raw_tokens`)** | `48.933` tok/turno | Excede os tetos de 40 (Cursor) e 128 ferramentas (OpenAI / VS Code) |
| **Média de tokens por ferramenta** | `368` tok | Fortemente inflada por flags repetidas de autenticação/assinatura |
| **Tokens de esquema minificado** | `26.976` tok | `-44,9%` ao remover prosa, mas ainda deixa 133 ferramentas |
| **Tokens do proxy dobrado (`hardfence mcp-diet`)** | `387` tok/turno | Microkernel fixo `mcp_discover` + `mcp_invoke` (**`-99,2%`**) |
| **Tags de inchaço detectadas** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `40,1%` (`19.645` tok) gastos repetindo 3 flags compartilhadas |

Para colocar `48.933` tokens em perspectiva de estação de trabalho: em nossa bancada de referência local de 5 servidores (`davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502` e `gbrain` `9`/`3.471`), **193 ferramentas totalizaram `99.331` tokens/turno** antes de dobrar para **`387` tokens/turno (`-99,6%`)**. Um único servidor Azure MCP em `--mode all` já consome quase metade de todo esse orçamento de 5 servidores — e deixa zero folga se pareado com [Cloudflare MCP](../tools/cloudflare.md) (`55.112` tokens brutos), [Kubernetes MCP](../tools/kubernetes.md) (`7.094` tokens brutos) ou [AWS MCP](../tools/aws.md) (`2.266` tokens brutos).

---

## Arquitetura, Ressalvas do Modo `namespace` e Detalhamento de `top_heavy_tools`

As cinco ferramentas mais pesadas dentro de `Azure/azure-mcp` (`--mode all`) ilustram dois padrões distintos de inchaço — especificações JSON-em-string embutidas e esquemas verbosos de consulta de observabilidade:

| Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Delta de Minificação | Principal Mecanismo de Inchaço |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1.397` | `309` | `-77,9%` | Embute uma string JSON Schema bruta inteira dentro de `state.description` |
| `azmcp_deploy_architecture_diagram_generate` | `1.188` | `582` | `-51,0%` | Longas instruções de prompt de varredura de workspace + entradas ricas de topologia |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42,4%` | Config de teste multi-parâmetro + flags compartilhadas de auth/assinatura |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53,0%` | Guia de consulta KQL + parâmetros de recurso/workspace + flags compartilhadas |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25,6%` | Esquema denso de filtro/agregação de métricas + boilerplate repetido de opções |

Inspecionar as definições de comando C# extraídas revela por que o `azure` atinge `48.933` tokens — e por que **a minificação sozinha não basta**:

1. **`40,1%` (`19.645` tokens) gastos repetindo 3 parâmetros idênticos:** Como cada comando herda definições compartilhadas de opções da Azure CLI, `resource-group` aparece em **`132/133` ferramentas**, `auth-method` (`'credential'`, `'key'`, `'connectionString'`) aparece em **`128/133` ferramentas** e `subscription` aparece em **`115/133` ferramentas**. Apenas esses três objetos de propriedade idênticos queimam **`19.645` tokens** pelo catálogo.
2. **Antipadrão Schema-Dentro-de-String:** Em `azmcp_cloudarchitect_design`, a propriedade `state` é tipada como `"string"`, mas `state.description` embute uma string JSON Schema completa multinível (`architectureComponents`, `architectureTiers`, `requirements.explicit/implicit/assumed`, `confidenceFactors`). Isso eleva uma única ferramenta a `1.397` tokens brutos (`309` minificado).
3. **`--mode all` vs. modo padrão `namespace`:** O `ServerToolLoader` padrão do Azure MCP expõe ~32 ferramentas roteadoras de namespace especificamente para permanecer abaixo do teto de 128 ferramentas do VS Code. Isso resolve o erro rígido de cliente, mas troca a descoberta plana: o modelo ainda paga tokens antecipados por ~32 ferramentas roteadoras e precisa atravessar uma etapa extra de indireção de namespace antes de descobrir argumentos folha. Em contraste, a dobragem preguiçosa via BM25 (`hardfence mcp-diet`) mantém todas as 133 operações folha diretamente pesquisáveis enquanto fixa o custo inicial em **`387` tokens/turno (`-99,2%`)**.
4. **Por que `minify_tool_schema()` sozinho não basta:** A minificação reduz `48.933 → 26.976` tokens (`-44,9%`). Embora útil, `26.976` tokens por turno ainda é massivo, e **todas as 133 ferramentas permanecem em `tools/list`**, o que significa que Cursor (`40`) e OpenAI/VS Code (`128`) ainda rejeitam ou truncam o servidor.

---

## Mecânica de Custo em Duas Camadas: Repetição de Esquema vs. Payloads de Telemetria

### Camada 1: Tetos de Partida Fria e Colapso de Cache
Em fluxos do Azure, a Camada 1 falha tanto estruturalmente quanto financeiramente:
- **Rejeição rígida de capacidade:** Clientes que impõem limites de 40 ou 128 ferramentas recusam `--mode all` ou descartam silenciosamente operações entre `storage` (15 ferramentas), `keyvault` (10), `monitor` (8), `loadtesting` (8), `mysql` (8) e `postgres` (8).
- **Invalidação do TTL de prompt-cache:** Provisionar contas Cosmos DB, executar suítes de Azure Load Testing ou aguardar implantações `azd` excede rotineiramente o TTL de 5 minutos do prompt cache. Quando a sessão retoma, o catálogo completo de `48.933` tokens (ou `26.976` minificado) dispara uma nova gravação de cache.

### Camada 2: Bola de Neve de Payload em `tools/call`
Assim que o agente invoca ferramentas de diagnóstico ou plano de dados, a Camada 2 rapidamente eclipsa a Camada 1:
- **`azmcp_deploy_app_logs_get`:** Padroniza **`limit: 200` linhas de log**, alertando explicitamente em sua descrição de esquema para usar `limit` `` `"to avoid the retrieved logs from reaching token limit."` ``
- **`azmcp_monitor_resource_log_query` & `azmcp_monitor_metrics_query` & `azmcp_kusto_*`:** Consultas KQL sem limite e arrays de métricas de séries temporais emitem dezenas de kilobytes de JSON tabular aninhado por chamada.
- **`azmcp_cosmos_database_container_item_query` & `azmcp_role_assignment_list`:** Listar atribuições amplas de RBAC ou documentos JSON do Cosmos sem projeção injeta arrays verbosos de metadados que são retransmitidos em todas as múltiplas rodadas seguintes.

---

## Matriz Comparativa de 6 Soluções para Implantações Azure MCP

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas para Equipes Azure |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; API Anthropic / Claude Code (`0` processos locais) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Claude / Claude Code; não resolve limites de 40 do Cursor ou 128 da OpenAI; sem compressão na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Exige binários nativos compilados; sem autópsia offline de faturamento de sessão não-MCP ou forense de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário Go compilado + Web UI embutida | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta economia BM25 (contorna limites 40/128 com folga) | Ciclo de vida do daemon + aprovações de quarentena adicionam peso operacional; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | MIT; Node.js + Docker Compose + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados + interruptores por ferramenta e sobrescritas | Depende da granularidade da divisão de workspace | Precisa de Docker/BD; **sem dobragem BM25 por turno** dentro de um workspace ativo do Azure; upstream relata atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | MIT; proxy transparente Python (`terse-mcp==0.52.2`) | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | **0%** de redução na Camada 1 (deixa todas as 133 ferramentas e 48.933 tok intactos); deve empilhar atrás de um dobrador de Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT; stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, limite `16KB` + `token-autopsy` | **`99,2%`** no Azure (`48.933 → 387`); **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`) | **Somente `stdio`** (sem Web GUI, Streamable HTTP ou OAuth); exige Python `>=3.11`; truncamento rígido em `16KB` descarta linhas excedentes de KQL/Cosmos |

### Orientação Arquitetural Honesta no Azure
- **Por que o MetaMCP sozinho não basta:** Separar o Azure em seu próprio workspace do MetaMCP impede que o Azure inche seu perfil frontend, mas dentro desse workspace do Azure todas as `133` ferramentas de `--mode all` ainda carregam integralmente (`48.933` tokens) a menos que sejam pareadas com dobragem BM25 ou `--mode namespace` do Azure.
- **Onde `mcp-compressor` e `mcpproxy-go` vencem o `hardfence`:** Ambos lidam com transportes remotos Streamable HTTP / SSE e OAuth de forma limpa. Se sua organização hospeda o Azure MCP remotamente atrás de Entra ID / OAuth em vez de `stdio` local (`npx @azure/mcp`), ou exige quarentena TPA e separação leitura/escrita/destrutiva (`call_tool_destructive`), use `mcp-compressor` ou `mcpproxy-go`.
- **Onde `hardfence` + `Terse` brilham:** Para `azure-mcp` local em `stdio` ao lado de servidores Kubernetes, AWS ou Git, o `hardfence mcp-diet` colapsa o catálogo de 133 ferramentas de `48.933 → 387` tokens/turno (`-99,2%`) e elimina os tetos de `40` ferramentas do Cursor e `128` do VS Code. Empilhar o `Terse` por baixo trata arrays JSON repetitivos de KQL, Cosmos e RBAC sem perdas quando você não pode aceitar o truncamento de linhas em `16KB`.

---

## Autoauditoria via CLI em 60 Segundos e Matriz de Decisão

Audite sua pilha MCP local de Azure + nuvem offline em 60 segundos:

```bash
# 1. Medir carga real de tokens no Turno 1 por servidor (zero chamadas de rede)
uvx hardfence mcp-audit

# 2. Verificar se esquemas do Turno 1 ou payloads KQL/log estão impulsionando o custo da sessão
uvx hardfence autopsy --days 7

# 3. Dobrar catálogos stdio de 133 ferramentas para 387 tokens/turno (totalmente reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matriz de Decisão
1. **Usando Cursor (teto de `40` ferramentas) ou OpenAI/VS Code (teto de `128` ferramentas) com `azure-mcp --mode all`:** Dobragem obrigatória na Camada 1 via **`hardfence mcp-diet`**, **`mcpproxy-go`** ou **`mcp-compressor`** (ou troque o Azure para `--mode namespace` se preferir zero proxy).
2. **Rodando endpoints remotos HTTP/OAuth do Azure MCP:** Escolha **`mcp-compressor`** ou **`mcpproxy-go`**.
3. **Puxando grandes conjuntos de resultados JSON de `azmcp_monitor_*`, `azmcp_kusto_*` ou `azmcp_cosmos_*`:** Empilhe **Terse** por baixo do seu dobrador de Camada 1 para que telemetria tabular comprima de 40%–80%+ sem perdas.
4. **Usando Claude Code exclusivamente:** Habilite **Anthropic Tool Search (`defer_loading: true`)**.
5. **Rodando pilhas DevOps `stdio` locais com zero dependências externas + diagnóstico de faturamento de sessão:** Use **`hardfence`** (`mcp-diet` + `token-autopsy`).

---

## Perguntas Frequentes (FAQ)

### 1. Por que `Azure/azure-mcp` salta para 48.933 tokens em 133 ferramentas?
Em `--mode all`, o `CommandFactoryToolLoader` registra 133 operações individuais em 32 serviços do Azure (`storage`, `keyvault`, `monitor`, `loadtesting`, `cosmos`, etc.). Quase **`40,1%` (`19.645` tokens)** vêm puramente da repetição idêntica das definições `resource-group` (`132/133`), `auth-method` (`128/133`) e `subscription` (`115/133`), agravado por ferramentas como `azmcp_cloudarchitect_design` (`1.397` tokens brutos) embutindo uma string JSON Schema bruta inteira dentro de `state.description`.

### 2. Por que o Azure MCP tem um modo `namespace`, e como ele se compara à dobragem por proxy?
O modo padrão `namespace` do Azure MCP (`ServerToolLoader`) colapsa 133 operações em ~32 ferramentas roteadoras de namespace especificamente para evitar o teto de 128 ferramentas do VS Code. Contudo, ~32 ferramentas roteadoras ainda consomem tokens iniciais relevantes e ocultam esquemas folha atrás de chamadas de roteador, enquanto a dobragem por proxy BM25 (`hardfence mcp-diet`) mantém todas as 133 operações pesquisáveis dentro de um microkernel fixo de **`387` tokens (`-99,2%`)**.

### 3. Por que `minify_tool_schema()` não resolve o Azure MCP por si só?
A minificação reduz `48.933 → 26.976` tokens (`-44,9%`), cortando prosa verbosa e o inchaço de esquema de `azmcp_cloudarchitect_design` (`1.397 → 309`), mas mantém **todas as 133 ferramentas** expostas em `tools/list`. Você continua excedendo os limites de 40 ferramentas do Cursor e 128 da OpenAI/VS Code e ainda paga ~27k tokens/turno.

### 4. Quais ferramentas do Azure MCP causam as piores explosões de contexto na Camada 2?
`azmcp_deploy_app_logs_get` (padroniza `limit: 200` linhas de log), `azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query`, `azmcp_kusto_*`, `azmcp_cosmos_database_container_item_query` e `azmcp_role_assignment_list`. Sempre delimite `limit`/intervalos de tempo, use `Terse` para compressão JSON tabular sem perdas ou imponha o trilho de truncamento de `16KB` do `mcp-diet`.

---

## Benchmarks Relacionados
- [Benchmark Master de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Tokens do AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Benchmark de Tokens do Cloudflare MCP (`cloudflare/mcp-server-cloudflare`)](../tools/cloudflare.md)
- [Benchmark de Tokens do Kubernetes MCP (`containers/kubernetes-mcp-server`)](../tools/kubernetes.md)
