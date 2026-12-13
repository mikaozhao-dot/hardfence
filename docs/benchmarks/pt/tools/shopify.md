# Benchmark de Tokens do Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`): Como 5 Ferramentas Consomem 7.459 Tokens/Rodada e Como `learn_shopify_api` Gera 56,4% da Conta

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [简体中文](../../zh-CN/tools/shopify.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

A maioria dos desenvolvedores presume que o inchaço de tokens só acontece em servidores MCP corporativos com 50 a 150 ferramentas. `@shopify/dev-mcp@1.19.6` refuta essa suposição com **apenas 5 ferramentas**: em uma **Medição local em estação** direta, essas 5 ferramentas injetam **7.459 tokens por rodada** (`1.492` tokens por ferramenta em média—a **maior densidade por ferramenta de toda a Categoria 4**).

Dobrar o servidor por trás do `hardfence mcp-diet` colapsa a carga de esquema da Rodada 1 de `7.459` para **387 tokens/rodada** (**-94,8%**), enquanto o esquema minificado isoladamente (`minify_tool_schema()`) já reduz o volume em **76,4%** (`1.764` tokens), pois quase dois terços de todo o payload consistem em prosa de engenharia de prompt embutida nas descrições das ferramentas.

---

## Procedência da Medição e Resumo Quantitativo

| Métrica | Valor medido | Evidências e notas de metodologia |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | Captura `stdio` `tools/list` ao vivo via `mcp_probe.probe_server` |
| **Alvo da sondagem** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js` (`@shopify/dev-mcp@1.19.6`) | Fórmula determinística de tokens: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Ferramentas expostas** | `5` | `learn_shopify_api`, `validate`, `feedback`, `validate_theme`, `search_docs_chunks` |
| **Tokens brutos iniciais do esquema** | `7.459` tok/rodada | `4.808` `description` de topo (64,5%) + `2.475` `inputSchema` + chave `execution` |
| **Média de tokens / ferramenta** | `1.492` tok | Maior média de esquema por ferramenta entre todos os 16 servidores da Categoria 4 (Escritório/SaaS) |
| **Tokens do esquema minificado** | `1.764` tok/rodada | `-76,4%` ao remover prosa longa de manual (`learn_shopify_api`: `4.209 → 326`) |
| **Tokens dobrados (`mcp-diet`)** | **`387`** tok/rodada | **Redução de 94,8%** via microkernel `mcp_discover` + `mcp_invoke` |
| **Principais fatores de inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | Manual de integração de `13.488` caracteres + enums `api` duplicados de `22`/`23` valores |

---

## Por que 5 Ferramentas Shopify Consomem 7.459 Tokens Iniciais (Análise da Camada 1)

`@shopify/dev-mcp@1.19.6` exibe um antipadrão clássico de **"manual de prompt dentro do esquema"**. Em vez de contratos enxutos de ferramentas, ele trata o payload de `tools/list` como um prompt de sistema sempre carregado:

1. **Um manual monolítico de integração (`learn_shopify_api` = `4.209` tokens = 56,4% do servidor):** Mais da metade de toda a pegada do `@shopify/dev-mcp` vive dentro de uma única ferramenta. `learn_shopify_api` embute uma **`description` de topo de 13.488 caracteres (`3.694` tokens)** repleta de regras urgentes de fluxo (`🚨 MANDATORY FIRST STEP`), listas de seleção de API e um **enum `api` de 22 valores** (`flow`, `use-shopify-cli`, `ucp`, `admin`, `shopifyql`, `storefront-graphql`, `partner`, `customer`, entre outros). Como o esquema real de parâmetros é relativamente compacto, a versão minificada encolhe `learn_shopify_api` de `4.209` para **`326` tokens (-92,3%)**!
2. **Enums multi-API duplicados nas ferramentas de validação (`validate` e `feedback`):** `validate` (`1.167` tokens, profundidade de aninhamento `7`) repete um **enum `api` de 23 valores** ao lado de um enum `fileType` de 8 valores; `feedback` (`1.006` tokens) acrescenta um prompt de pontuação de capacidades de `1.866` caracteres além de 5 enums totalizando 19 valores.
3. **Dominância da prosa de topo (`64,5%`) + metadados `execution`:** Em todas as 5 ferramentas, strings `description` de topo consomem `4.808` de `7.459` tokens (`64,5%`), acompanhadas de `10` enums (`77` valores de enum no total) e chaves MCP `execution`.

### Todas as 5 Ferramentas em `@shopify/dev-mcp@1.19.6` Ranqueadas por Peso de Tokens

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de inchaço do esquema |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4.209` | `326` | Manual obrigatório de fluxo de `13.488` caracteres (`3.694` tok) + enum `api` de 22 valores |
| `validate` | `1.167` | `555` | Profundidade de aninhamento `7` + enum `api` duplicado de 23 valores + enum `fileType` de 8 valores |
| `feedback` | `1.006` | `417` | Instruções de placar de capacidades de `1.866` caracteres + 5 enums (19 valores) |
| `validate_theme` | `624` | `241` | Instruções de validação Liquid/JSON de tema + esquema aninhado de arquivos |
| `search_docs_chunks` | `453` | `225` | Orientações de busca por trechos + parâmetros `conversationId` / `max_num_results` |

Mesmo que você ache `7.459` tokens toleráveis em uma única requisição da Rodada 1, lembre-se de que `@shopify/dev-mcp` raramente é montado sozinho—workspaces de engenharia de e-commerce costumam montar [Stripe MCP](./stripe.md) (`6.357` tok), [WordPress MCP](./wordpress.md) (`10.384` tok) ou [n8n MCP](./n8n.md) (`13.530` tok) ao mesmo tempo, e qualquer expiração do TTL de 5 minutos do cache de prompt durante compilações locais do servidor de desenvolvimento Shopify CLI aciona a recobrança integral do prefixo sem cache.

---

## Risco de Custo da Camada 2: Trechos de Documentação e Diagnósticos de Validação

Assim que o agente começa a chamar as ferramentas Shopify Dev, o **crescimento de payload da Camada 2 (`tools/call`)** surge de dois fluxos:

- **Respostas amplas de `learn_shopify_api` e `search_docs_chunks`:** Chamar `learn_shopify_api` retorna especificações extensas das APIs GraphQL Admin/Storefront, referências Liquid e trechos de integração. Chamar `search_docs_chunks` com um `max_num_results` alto injeta múltiplos trechos longos de documentação Markdown no histórico de mensagens—trechos que permanecem no contexto e são reproduzidos a cada rodada seguinte de edição de código.
- **Despejos diagnósticos multi-arquivo de `validate` e `validate_theme`:** Passar grandes diretórios de tema ou documentos GraphQL com múltiplas operações produz arrays prolixos de avisos por arquivo e rastros de divergência de esquema.

### Mitigações Práticas de Camada 2 para Shopify Dev MCP

1. **Preserve `conversationId` entre chamadas:** Chame `learn_shopify_api` uma vez por `api` alvo (`admin`, `storefront-graphql`, `shopifyql`, etc.) e passe o `conversationId` retornado em vez de buscar repetidamente os guias completos de integração.
2. **Limite `search_docs_chunks` com `max_num_results: 3`–`5`:** Evite consultas amplas de múltiplos tópicos que puxam 10+ trechos para o contexto de uma vez.
3. **Valide subconjuntos restritos de arquivos:** Passe apenas os arquivos `.liquid` / `.graphql` modificados para `validate_theme` e `validate`, e confie na barreira de truncamento `>16KB` do `hardfence` (ou no **Terse** se estiver processando grandes relatórios estruturados de validação em JSON) para impedir que diagnósticos gigantes preencham a janela de contexto.

---

## Comparativo de 6 Ferramentas de Redução de Tokens MCP para Fluxos Shopify Dev

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Claude API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local extra para trabalho puro em temas/apps Shopify no Claude Code |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; CLI Python / TS / Rust | Níveis ajustáveis de compressão + recorte de resposta `--shrinkfit` (>20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Descoberta lenta BM25 + quarentena TPA ao combinar Shopify com MCPs da comunidade |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + Web GUI | Isola projetos `"Shopify Storefront"` de catálogos MCP de backend/ops não relacionados |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em JSON prolixo (59,1% GitHub API) | Proxy transparente Python `terse-mcp` | Comprime saídas grandes e repetitivas de validação JSON; **não** reduz sozinho a taxa de `7.459` na Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **94,8%** no Shopify (`7.459 → 387`); **99,6%** na base de 5 servidores (`193` ferramentas, `99.331 → 387`) | Pure Python 3.11+ stdlib, 0 deps externas | Proxy BM25 offline sem dependências (`mcp-diet`) + autópsia `token-autopsy` e teto `>16KB` |

### Limitações Arquiteturais Honestas do `hardfence` no Shopify

- **Exige `mcp_discover` antes de chamar `learn_shopify_api`:** Como `@shopify/dev-mcp` depende fortemente de seu manual de `13.488` caracteres dentro de `learn_shopify_api`, dobrar via `mcp-diet` oculta essas instruções até que o agente chame `mcp_discover`. Isso economiza **94,8%** (`7.459 → 387` tokens/rodada) em toda rodada não-Shopify e na inicialização a frio, ao custo de uma rodada leve de descoberta quando as consultas à API Shopify realmente começam.
- **Sem Web GUI, proxy HTTP ou serializador JSON sem perdas:** `hardfence mcp-diet` é exclusivo para `stdio`, exige Python `3.11+`, não possui Web UI nem transporte HTTP remoto, e trunca respostas `>16KB` em vez de aplicar serialização JSON sem perdas ao estilo **Terse**.

---

## Autoauditoria em 60 Segundos e Roteiro de Configuração

```bash
# 1. Confirme offline o peso exato da Rodada 1 do Shopify ao lado dos outros MCPs montados
uvx hardfence mcp-audit

# 2. Verifique transcrições de 7 dias para saber se esquemas da Camada 1 ou trechos de docs dominam o gasto
uvx hardfence autopsy --days 7
```

- **Co-montagem de ferramentas Shopify + Stripe + CMS:** Envolva `@shopify/dev-mcp` (`7.459` tok), [Stripe MCP](./stripe.md) (`6.357` tok) e [WordPress MCP](./wordpress.md) (`10.384` tok) com `hardfence mcp-diet` (ou **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) para que a pilha combinada de `24.200` tokens de e-commerce colapse para **387 tokens/rodada**.

---

## Perguntas Frequentes (FAQ)

### 1. Como um servidor MCP de apenas 5 ferramentas como `@shopify/dev-mcp` pode consumir 7.459 tokens?
Porque `64,5%` (`4.808` tokens) do payload `tools/list` do servidor consistem em prosa instrutiva—liderada por `learn_shopify_api` (`4.209` tokens), que embute um manual de integração de `13.488` caracteres e um enum `api` de 22 valores diretamente dentro da definição da ferramenta.

### 2. Por que o esquema minificado reduz `@shopify/dev-mcp` em 76,4% quando mal arranha servidores OpenAPI?
`minify_tool_schema()` remove tutoriais narrativos prolixos e descrições redundantes de propriedades preservando nomes e tipos estruturais de parâmetros. Como `learn_shopify_api` encolhe de `4.209` para `326` tokens (-92,3%) assim que a prosa é removida, `@shopify/dev-mcp` comprime fortemente—e dobrar via `mcp-diet` derruba o custo inicial total até `387` tokens/rodada (**-94,8%**).

### 3. Ocultar as instruções de `learn_shopify_api` atrás do `mcp-diet` prejudica a geração de código Shopify?
Não—assim que o agente executa `mcp_discover` para APIs Shopify, ele recupera o esquema minificado de forma limpa sob demanda. Enquanto isso, cada subagente, turno de chat ou sessão de código que *não* consulta ativamente APIs Shopify evita pagar a taxa inicial de `7.459` tokens.

### 4. Devo usar `hardfence` ou `Terse` para o Shopify Dev MCP?
Comece pela dobragem de Camada 1 (`hardfence mcp-diet`, `mcp-compressor` ou Anthropic `defer_loading`), porque **7.459 tokens iniciais em 5 ferramentas** é esmagadoramente um problema de prosa de esquema na Camada 1. Adicione **Terse** apenas se suas chamadas `validate` na Camada 2 retornarem repetidamente arrays maciços de diagnóstico JSON estruturado.

---

## Benchmarks Relacionados e Navegação

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Ferramentas Pares: [Stripe MCP](./stripe.md) | [WordPress MCP](./wordpress.md) | [n8n MCP](./n8n.md) | [Notion MCP](./notion.md)
