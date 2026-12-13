# Benchmark de Tokens do n8n MCP (`czlonkowski/n8n-mcp`): Esquemas de Grafo de Workflow, 46 Enums e Redução de 13.530 Tokens em 97,1%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [简体中文](../../zh-CN/tools/n8n.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

Automatizar criação de workflows, descoberta de nós, busca de templates e depuração de execuções via `czlonkowski/n8n-mcp` transforma um assistente de programação por IA em um orquestrador n8n capaz—mas modelar grafos direcionados de nós dentro de JSON Schema cobra uma taxa estrutural pesada. Em uma **Extração de esquema de repositório público** de `n8n-mcp@2.106.0`, **29 ferramentas** consomem **13.530 tokens por rodada** (`467` tokens por ferramenta em média) antes mesmo de um único workflow ser inspecionado.

Como **75,2%** (`10.179` tokens) desse esquema ficam dentro de árvores aninhadas de `inputSchema` e `46` enums em vez de prosa descartável, o esquema minificado isoladamente (`minify_tool_schema()`) reduz a conta em apenas **33,6%** (`13.530` → `8.989` tokens). Dobrar `czlonkowski/n8n-mcp` por trás do `hardfence mcp-diet` comprime a pegada permanente da Rodada 1 para **387 tokens/rodada** (**-97,1%**).

---

## Procedência da Medição e Resumo Quantitativo

| Métrica | Valor extraído | Evidências e notas de metodologia |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extração estática de repositório público e artefatos de build npm |
| **Repositório alvo** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp` (`commit 12fa823e7c5053fb3d739394ac2cb81400688846`, `n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`) |
| **Ferramentas expostas** | `29` | Descoberta combinada de catálogo de nós, busca de templates, tabelas de dados e gerenciador de workflow |
| **Tokens brutos iniciais do esquema** | `13.530` tok/rodada | `2.800` `description` de topo + `10.179` `inputSchema` (75,2%) em `236` propriedades |
| **Média de tokens / ferramenta** | `467` tok | Impulsionada por ASTs de grafo de workflow e `46` enums (`213` valores de enum no total) |
| **Tokens do esquema minificado** | `8.989` tok/rodada | Apenas `-33,6%` via `minify_tool_schema()` pois enums estruturais e grafos dominam |
| **Tokens dobrados (`mcp-diet`)** | **`387`** tok/rodada | **Redução de 97,1%** via microkernel `mcp_discover` + `mcp_invoke` |
| **Principais fatores de inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | Esquemas `nodes[]`/`connections{}` de profundidade 7 + enum de 13 ações de datatable |

---

## Por que `czlonkowski/n8n-mcp` Consome 13.530 Tokens Iniciais (Análise da Camada 1)

A inspeção de `dist/mcp/tools.js` e `tools-n8n-manager.js` mostra por que esquemas de automação do n8n resistem ao corte ingênuo de texto:

1. **Esquemas de grafo de workflow e datatable (`Esquemas profundos`, `10.179` tokens de `inputSchema`):**
   - `n8n_create_workflow` (`845` tokens brutos / `646` tokens minificados) atinge **profundidade JSON `7`** com **33 propriedades** definindo `nodes[]`, `connections{}` e enums de `settings` de execução do workflow.
   - `n8n_manage_datatable` (`987` brutos / `708` minificados) também atinge **profundidade `7`**, empacotando `21` propriedades, enums de colunas tipadas e um **enum `action` de 13 ações** (`createTable`, `listTables`, `getTable`, `updateTable`, `deleteTable`, `getRows`, `insertRows`, `updateRows`, `upsertRows`, `deleteRows` e mais).
   - `n8n_test_workflow` (`995` brutos / `561` minificados) adiciona `16` propriedades e `4` enums (`14` valores) para simulações de gatilhos webhook, chat e formulário.
2. **46 enums totalizando 213 valores (`Enums redundantes`):** Até ferramentas de busca somente-leitura são pesadas em enums—`search_templates` (`792` tokens) embute `4` enums somando **27 valores** (`searchMode`, `fields`, `task`, `complexity`), enquanto `n8n_workflow_versions` (`846` tokens) embute uma descrição de `981` caracteres com 6 modos (`list`, `get`, `rollback`, `delete`, `prune`, `diff`).
3. **Por que o esquema minificado para em -33,6%:** Remover descrições narrativas reduz `13.530 → 8.989` tokens, deixando quase `9.000` tokens de estrutura inevitável de grafos e listas de enums. Apenas a dobragem sob demanda (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) derruba a sobrecarga da Rodada 1 abaixo de `400` tokens.

### Top 5 Ferramentas Mais Pesadas em `czlonkowski/n8n-mcp`

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de inchaço do esquema |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16` propriedades + `4` enums de gatilho/modo (`14` valores) |
| `n8n_manage_datatable` | `987` | `708` | Profundidade `7`, `21` propriedades, **enum de 13 ações** + definições de colunas tipadas |
| `n8n_workflow_versions` | `846` | `452` | Descrição de `981` caracteres com 6 modos (`list`/`get`/`rollback`/`delete`/`prune`/`diff`) |
| `n8n_create_workflow` | `845` | `646` | Grafo de workflow de profundidade `7` (`nodes[]`, `connections{}`, enums `settings` em `33` props) |
| `search_templates` | `792` | `592` | `4` enums totalizando `27` valores (`searchMode`, `fields`, `task`, `complexity`) |

---

## Risco de Custo da Camada 2: Despejos de Grafo de Nós de 20–80KB e Rastros de Execução

Para agentes n8n, a **Camada 2 (payloads de resposta `tools/call`)** costuma ser um multiplicador de tokens ainda maior do que a Camada 1:

- **Grafos completos sem filtro de workflows e templates (`n8n_get_workflow`, `get_template`):** Nem `n8n_get_workflow` nem `get_template` fornecem parâmetros de projeção `limit` ou `fields` em seu esquema. Buscar um único workflow de produção de 30 nós ou template da comunidade retorna o **grafo JSON inteiro de nós**—`parameters` de cada nó, referências de credenciais, Markdown de notas adesivas, coordenadas de tela e `typeVersions`—gerando rotineiramente **20KB–80KB de JSON** em uma chamada, que depois é reproduzido em toda rodada de edição seguinte.
- **Payloads ilimitados de execução e metadados de nós (`n8n_executions`, `get_node`, `n8n_manage_datatable`):** Chamar `n8n_executions` sem tetos estritos de itens pode retornar o JSON completo de entrada/saída por nó de execuções falhas; `get_node` despeja catálogos enormes de propriedades a menos que `detail` e `maxPropertyResults` sejam restringidos; `n8n_manage_datatable(action="getRows")` pode despejar grandes arrays de linhas de datatable.

### Mitigações Práticas de Camada 2 para n8n MCP

1. **Prefira atualizações incrementais por diff (`n8n_update_partial_workflow`):** Leia um workflow com moderação e aplique operações de patch direcionadas com `n8n_update_partial_workflow` em vez de buscar e reescrever repetidamente grafos JSON completos de workflow.
2. **Imponha limites estritos em diagnósticos e tabelas:** Passe `limit`, `itemsLimit` e `errorItemsLimit` em `n8n_executions`; restrinja `detail` e `maxPropertyResults` em `get_node`; passe `fields` restrito + `limit` em `search_templates`; e use `returnType="id"` ou `"count"` com `limit`/`cursor` em `n8n_manage_datatable`.
3. **Proteja transcrições com truncamento `16KB` ou **Terse**:** Envolver `czlonkowski/n8n-mcp` por trás do `hardfence mcp-diet` derruba a Rodada 1 para `387` tokens (`-97,1%`) e aciona um truncamento determinístico de segurança `>16KB` caso chegue um despejo inesperado de `n8n_get_workflow`; se você inspeciona frequentemente datatables multi-linha ou arrays de execução intactos, empilhe **Terse** para compressão estrutural sem perdas.

---

## Comparativo de 6 Ferramentas de Redução de Tokens MCP para Fluxos n8n

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Claude API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local extra para construção pura de workflows no Claude Code |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; CLI Python / TS / Rust + HTTP | Forte opção ao conectar endpoints MCP n8n HTTP remotos (`--shrinkfit` >20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Descoberta lenta BM25 + quarentena TPA ao combinar n8n com MCPs da comunidade |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + Web GUI | Isola `"Automation Ops"` de workspaces de código via GUI (ainda consome `13,5k` dentro do workspace) |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em JSON prolixo (59,1% GitHub API) | Proxy transparente Python `terse-mcp` | Deduplica arrays JSON repetitivos de `n8n_executions` e `n8n_manage_datatable` sem perdas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **97,1%** no n8n (`13.530 → 387`); **99,6%** na base de 5 servidores (`193` ferramentas, `99.331 → 387`) | Pure Python 3.11+ stdlib, 0 deps externas | Colapsa `13.530` tok (`29` ferramentas) para `387` tok + teto `>16KB` e `token-autopsy` offline |

### Limitações Arquiteturais Honestas do `hardfence` no n8n

- **Apenas `stdio` local (sem Web GUI ou proxy HTTP remoto):** O `hardfence mcp-diet` exige Python `3.11+` e mira servidores `stdio` locais (`npx -y n8n-mcp`); se seu servidor MCP n8n roda remotamente atrás de autenticação Streamable HTTP / SSE, use **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **MetaMCP**.
- **Truncamento `>16KB` pode fatiar JSON grande de workflow:** Se o seu fluxo legitimamente precisa de um grafo de nós `n8n_get_workflow` de 40KB no contexto, a barreira rígida de truncamento `16KB` do `hardfence` irá cortá-lo com uma dica—nesse cenário, combine um dobrador de Camada 1 com **Terse** ou busque sub-workflows direcionados / `n8n_update_partial_workflow`.

---

## Autoauditoria em 60 Segundos e Roteiro de Configuração

```bash
# 1. Meça offline o n8n-mcp ao lado de seus servidores de CRM, CMS e banco de dados
uvx hardfence mcp-audit

# 2. Verifique transcrições de 7 dias em busca de replays de grafos n8n_get_workflow de 20-80KB
uvx hardfence autopsy --days 7
```

- **Pilha de automação entre sistemas:** Montar `czlonkowski/n8n-mcp` (`13.530` tok) junto com [Home Assistant MCP](./home-assistant.md) (`88.301` tok), [HubSpot MCP](./hubspot.md) (`11.753` tok) e [Stripe MCP](./stripe.md) (`6.357` tok) totaliza **`119.941` tokens brutos** em `159` ferramentas—dobrar toda a pilha por trás do `mcp-diet` corta os esquemas da Rodada 1 para **387 tokens/rodada**.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `czlonkowski/n8n-mcp` consome 13.530 tokens com apenas 29 ferramentas?
Porque **75,2%** (`10.179` tokens) vivem dentro de grafos profundamente aninhados de workflow/datatable no `inputSchema` (`nodes[]`, `connections{}` até profundidade `7`) e **`46` enums totalizando `213` valores** em ferramentas como `n8n_test_workflow`, `n8n_manage_datatable` e `n8n_create_workflow`.

### 2. Por que remover as descrições das ferramentas não resolve o custo de esquema do `n8n-mcp`?
Mesmo após remover a prosa narrativa, `minify_tool_schema()` ainda deixa **`8.989` tokens** (-33,6%) de esquemas estruturais de grafo JSON e listas de enums. Dobrar por trás do `mcp-diet` (`387` tokens, **-97,1%**) remove completamente esses esquemas não utilizados da Rodada 1.

### 3. Por que `n8n_get_workflow` causa picos gigantes de tokens no meio da sessão?
`n8n_get_workflow` e `get_template` não possuem parâmetros `fields` ou `limit` em seus esquemas—buscar um workflow multi-ramo despeja todo o JSON de grafo de nós de `20KB–80KB` no contexto, que então é reenviado a cada rodada seguinte. Prefira `n8n_update_partial_workflow` para edições.

### 4. Qual combinação de ferramentas funciona melhor se eu edito workflows n8n grandes e inspeciono logs de execução?
Dobre a Camada 1 com `hardfence mcp-diet`, **Atlassian `mcp-compressor`** ou Anthropic `defer_loading` para eliminar a taxa de inicialização a frio de `13.530` tokens, e passe limites estritos `limit` / `itemsLimit` / `detail` (ou empilhe **Terse** por cima) ao consultar execuções ou datatables.

---

## Benchmarks Relacionados e Navegação

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Ferramentas Pares: [Home Assistant MCP](./home-assistant.md) | [HubSpot MCP](./hubspot.md) | [Stripe MCP](./stripe.md) | [Shopify Dev MCP](./shopify.md)
