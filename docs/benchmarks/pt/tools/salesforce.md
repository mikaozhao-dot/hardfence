# Benchmark de Tokens do Salesforce MCP (`@tsmztech/mcp-server-salesforce`): Auditoria de 7.351 Tokens/Rodada e Riscos de Payload SObject Corporativo

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [简体中文](../../zh-CN/tools/salesforce.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

Conectar um agente de IA ao Salesforce via `@tsmztech/mcp-server-salesforce` permite que engenheiros de RevOps e desenvolvedores Apex inspecionem objetos personalizados, executem consultas SOQL/SOSL, gerenciem campos personalizados e permissões, implantem gatilhos Apex e acompanhem logs de depuração diretamente pelo Claude Code, Cursor, Codex CLI ou Antigravity.

Com **15 ferramentas e 7.351 tokens brutos por rodada** (média de **490 tokens por ferramenta**), o Salesforce MCP ocupa uma faixa intermediária de peso na Camada 1 de esquema. No entanto, seu esquema combina tutoriais inline em JSON/SOQL com enums densos de DDL administrativo, e em organizações Salesforce corporativas reais seus payloads da **Camada 2 (`tools/call`)**—especialmente despejos `describe` com 300 a 800+ campos, buscas SOSL sem limite e logs brutos de depuração Apex—podem esgotar uma janela de contexto quase instantaneamente.

---

## Procedência da Auditoria e Métricas Principais

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | Sonda `stdio` `tools/list` ao vivo em estação local (`mcp_probe.probe_server`) |
| **Alvo upstream** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **Ferramentas expostas** | **15** | Metadados de SObject, SOQL/SOSL, DML, classes/gatilhos Apex e logs de depuração |
| **Custo bruto do esquema (Rodada 1)** | **7.351 tok/rodada** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Média de tokens / ferramenta** | **490 tok/ferramenta** | Dividida quase igualmente entre descrições de topo (`48,9%`) e `inputSchema` |
| **Custo do esquema minificado** | **3.685 tok/rodada** | `-49,9%` após remover exemplos JSON inline e docstrings longas |
| **Custo dobrado (`hardfence mcp-diet`)** | **387 tok/rodada** | **Redução de 94,7%** (microkernel `mcp_discover` + `mcp_invoke`) |
| **Classificação de inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | Descrições de topo = `3.593` tok; `15` enums (`72` valores); profundidade máxima `7` |

---

## Anatomia da Camada 1: Manuais SOQL/SOSL Inline e Enums DDL de 17 Valores

A sondagem do `@tsmztech/mcp-server-salesforce` revela uma taxa da Camada 1 em duas frentes nas suas 15 ferramentas (91 propriedades no total, com `annotations` presentes em 7 de 15 ferramentas):

1. **Exemplos JSON inline e tutoriais SOQL/SOSL (`3.593` tok = 48,9% do total):** Cinco ferramentas incorporam manuais de uso de vários parágrafos e exemplos de payload JSON diretamente dentro da `description` de topo: `salesforce_aggregate_query` (1.989 caracteres), `salesforce_manage_debug_logs` (1.471 caracteres com exemplos JSON), `salesforce_execute_anonymous` (1.263 caracteres), `salesforce_query_records` (1.121 caracteres) e `salesforce_search_all` (1.076 caracteres com exemplos JSON SOSL).
2. **Enums de DDL administrativo e árvores SOSL de profundidade 7 (`3.199` tok em `inputSchema`):** `salesforce_manage_field` (**799 tokens brutos / 673 tokens minificados**) empacota 20 propriedades incluindo um **enum `type` de campo Salesforce com 17 valores** (`Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail`, etc.) além de um enum `deleteConstraint`—portanto, o esquema minificado encolhe apenas `-15,8%`. Enquanto isso, `salesforce_search_all` atinge **profundidade JSON 7** (`objects.items.properties.fields.items.type`) com um enum `withClauses.type` de 7 valores.

### Top 5 Ferramentas Mais Pesadas em `@tsmztech/mcp-server-salesforce`

| Posição | Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | Tutorial SOQL `GROUP BY` / agregação de 1.989 caracteres e exemplos inline |
| 2 | `salesforce_search_all` | **836** | 406 | Exemplo JSON SOSL de 1.076 caracteres + esquema `objects`/`withClauses` de profundidade 7 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20 propriedades + enum DDL `type` Salesforce de **17 valores** + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | Descrição de 1.471 caracteres com exemplos JSON para usuário/nível/coleta de logs |
| 5 | `salesforce_query_records` | **536** | 214 | Guia de consulta SOQL de 1.121 caracteres e regras de `fields`/`whereClause`/`orderBy` |

O esquema minificado (`minify_tool_schema()`) corta `7.351 → 3.685` tokens (`-49,9%`) ao remover os tutoriais inline, enquanto a dobragem sob demanda via `hardfence mcp-diet` reduz o catálogo completo de 15 ferramentas para **387 tokens/rodada (`-94,7%`)**.

---

## Riscos da Camada 2: Explosões de SObject com 800 Campos, SOSL sem Limite e Logs Apex em Megabytes

Em orgs CRM de produção, a saída da **Camada 2 (`tools/call`)** do Salesforce MCP supera facilmente seu esquema de 7.351 tokens:

1. **Explosões de `describe` corporativo (`salesforce_describe_object`, `salesforce_search_objects`):** Objetos maduros do Salesforce como `Account`, `Opportunity` ou `Contact` costumam acumular **300–800+ campos personalizados**. Chamar `salesforce_describe_object` despeja todo o dicionário de metadados de campos—incluindo cada array de valores de picklist, flag de fórmula e nome de relacionamento—em uma única resposta JSON de dezenas de kilobytes.
2. **Ausência de `limit` em `salesforce_search_all` e logs de depuração Apex gigantes (`salesforce_manage_debug_logs`):** A inspeção do esquema sondado confirma que **`salesforce_search_all` não possui parâmetro `limit` no nível raiz**, e chamar `salesforce_manage_debug_logs` com `includeBody=true` retorna rastros brutos de execução Apex de vários megabytes diretamente no contexto do modelo.
3. **Arrays de registros SOQL sem projeção (`salesforce_query_records`):** Consultar arrays amplos de `fields` em centenas de registros de CRM injeta atributos JSON aninhados repetitivos que são reproduzidos a cada rodada seguinte.

### Regras Práticas de Higiene para Salesforce

- **Agregue antes de listar:** Execute `salesforce_aggregate_query` (`COUNT()`, `SUM()`, resumos agrupados) primeiro, e só então chame `salesforce_query_records` com projeção estrita de `fields` e um `limit` pequeno.
- **Mantenha `includeBody=false` inicialmente:** Liste os IDs de log de depuração com `salesforce_manage_debug_logs` usando `includeBody=false`, depois busque apenas o `logId` exato desejado sob uma barreira de truncamento de `16KB`.
- **Proteja `salesforce_describe_object`:** Espere saídas enormes em `Account`/`Opportunity` e confie no teto de resposta de `16KB` (ou na serialização estrutural do **Terse** para listas repetitivas de registros SOQL).

---

## Comparativo de 6 Soluções para Redução de Tokens MCP

Em uma pilha de engenharia multi-servidor (onde 5 servidores residentes totalizando **193 ferramentas = 99.331 tok/rodada** são dobrados para **387 tok/rodada**, `-99,6%`) ou em uma pilha dedicada de CRM + desenvolvimento, seis ferramentas reais oferecem compromissos distintos:

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Apenas Anthropic API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 proxies extras | Carregamento lento nativo sem proxy dentro do Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + teto opcional | Claude Code, Cursor, Codex, Antigravity | Redução inicial de 70%–97% | Núcleo Rust + CLI Python / TS / Rust | Suporta `stdio`, Streamable HTTP, OAuth e `--shrinkfit` (>20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Descoberta BM25 + quarentena contra Tool Poisoning Attack (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker + BD + Web GUI | Separação visual entre workspaces de Admin CRM e Programação |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ (59,1% na API do GitHub JSON) | Proxy transparente Python `terse-mcp` | Deduplicação sem perdas `__terse_table__` em arrays SOQL e listas de campos |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Camada 1 + teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **94,7%** no Salesforce (7.351 → **387** tok/rodada) | Pure Python 3.11+ stdlib, 0 deps externas | Dobragem BM25 `<0.2ms`, teto `16KB` para logs Apex/`describe`, autópsia offline de sessão |

### Detalhamento das Soluções e Limitações Honestas

1. **Anthropic Tool Search (`defer_loading`):** Adia ferramentas pesadas de DDL/Apex (`salesforce_manage_field`, `salesforce_write_apex`) até serem solicitadas no Claude Code (~85% de economia inicial). *Limitação:* Preso estritamente à API da Anthropic / Claude Code e deixa despejos `describe` de 800 campos sem compressão.
2. **Atlassian Labs `mcp-compressor`:** Remove os tutoriais inline de SOQL/SOSL do Salesforce de forma limpa e oferece encolhimento recuperável com `--shrinkfit` (>20.000 caracteres) quando `salesforce_describe_object` transborda. *Limitação:* Depende de binários nativos compilados e não possui autópsia offline de cobrança de sessão.
3. **`mcpproxy-go`:** Escolha sólida para equipes corporativas de RevOps que misturam Salesforce com MCPs da comunidade graças à **quarentena TPA** e verificações de segurança SARIF. *Limitação:* Sobrecarga de ciclo de vida do daemon e ausência de compressão JSON sem perdas na Camada 2 para linhas de consulta SOQL.
4. **MetaMCP:** Separa `"Salesforce Ops"` de `"Frontend/Backend Dev"` via namespaces em Web GUI para você nunca carregar 7.351 tokens de CRM enquanto escreve código não relacionado. *Limitação:* Exige Docker/Node.js + banco de dados e **não** dobra esquemas dentro de um workspace ativo.
5. **Terse:** Ataca diretamente a repetição na **Camada 2** do Salesforce—comprimindo centenas de objetos de campo idênticos em `salesforce_describe_object` ou registros em `salesforce_query_records` via `__terse_table__` sem perder um único nome de campo. *Limitação:* Não reduz por si só a taxa de esquema de 7.351 tokens na Rodada 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa as 15 ferramentas do Salesforce de **7.351 → 387 tokens/rodada (-94,7%)**, barra logs de depuração Apex com `includeBody=true` de vários megabytes ou despejos `describe` de 800 campos em `16KB` (`16.384` B), e identifica colapsos históricos de cache via `token-autopsy`. *Limitações honestas:* Apenas `stdio` hoje (sem Web UI e sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+**, e aplica um teto rígido de truncamento `>16KB` em vez de codificação sem perdas ao estilo Terse.

---

## Autoauditoria em 60 Segundos e Roteiro de Mitigação para Salesforce

```bash
# 1. Meça offline o custo de esquema do Salesforce + MCPs co-montados (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Verifique os últimos 7 dias em busca de bolas de neve de describe SObject ou logs de depuração Apex
uvx hardfence autopsy --days 7
```

- **Mantenha esquemas DDL administrativos fora da Rodada 1:** Envolva `@tsmztech/mcp-server-salesforce` com **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`defer_loading`**) para que `salesforce_manage_field` (`799` tok) e `salesforce_aggregate_query` (`899` tok) só sejam carregados quando necessários.
- **Domine orgs corporativas:** Sempre combine o teto `16KB` do `mcp-diet` com `salesforce_aggregate_query` primeiro, `includeBody=false` nos logs de depuração, e **Terse** se você executar exportações SOQL pesadas de múltiplas linhas.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `@tsmztech/mcp-server-salesforce` tem média de 490 tokens/ferramenta com apenas 15 ferramentas?
Quase metade (`3.593` de `7.351` tokens = `48,9%`) consiste em tutoriais inline de SOQL/SOSL e exemplos de uso em JSON embutidos nas descrições das ferramentas (`salesforce_aggregate_query` tem 1.989 caracteres sozinha), enquanto `inputSchema` (`3.199` tok) carrega árvores de busca de profundidade 7 e um enum `type` de campo Salesforce com 17 valores em `salesforce_manage_field`.

### 2. Por que `salesforce_describe_object` é tão perigoso em orgs Salesforce reais?
Objetos `Account`, `Opportunity` e `Contact` em produção frequentemente acumulam 300–800+ campos personalizados e longos arrays de picklist. Uma única chamada desprotegida de `salesforce_describe_object` retorna dezenas de kilobytes de metadados JSON que continuam sendo reproduzidos a cada rodada seguinte.

### 3. `salesforce_search_all` suporta paginação ou `limit`?
Não—a sondagem de seu `inputSchema` mostra que `salesforce_search_all` não tem parâmetro `limit` no nível raiz. Use `salesforce_query_records` (que suporta `limit` e projeção explícita de `fields`) sempre que precisar de resultados limitados, e mantenha uma barreira de truncamento de `16KB` ativa.

### 4. Devo empilhar `Terse` com `hardfence mcp-diet` para Salesforce?
Sim, se o seu fluxo inspeciona repetidamente grandes arrays de consulta SOQL (`salesforce_query_records`) ou metadados de campos personalizados entre `16KB` e `50KB`. O `mcp-diet` corta os esquemas da Rodada 1 em `94,7%` (`7.351 → 387` tok), enquanto o **Terse** deduplica sem perdas chaves repetidas de CRM nas saídas da Camada 2.

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks Pares de CRM e Operações: [HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
