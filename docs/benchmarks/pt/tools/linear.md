**Idiomas:** [English](../../en/tools/linear.md) | [简体中文](../../zh-CN/tools/linear.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Linear MCP: Por Que 198 Ferramentas Consomem 77.477 Tokens/Turno e Como Reduzir em 99,5%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links de repositório; o `hardfence` atualmente é somente `stdio` (sem Web UI, Streamable HTTP ou OAuth), exige Python `>=3.11` e aplica truncamento rígido de respostas em `16KB` (`16.384 B`). Todos os números locais de benchmark podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

Conectar um agente de codificação de IA diretamente ao Linear transforma triagem de sprints, decomposição de issues, acompanhamento de releases e atualizações de documentação de engenharia em um fluxo contínuo. No entanto, quando equipes conectam o popular servidor `@tacticlaunch/mcp-linear` ao Claude Code, Cursor, Codex CLI ou Antigravity, elas imediatamente enfrentam duas surpresas dolorosas: **todo turno de conversa começa com 77.477 tokens de sobrecarga estática de esquema em `tools/list`**, e clientes com tetos rígidos de contagem de ferramentas — como o limite de 40 ferramentas do Cursor e o limite de 128 funções da OpenAI/VS Code — rejeitam ou truncam silenciosamente o catálogo antes mesmo de uma única issue ser consultada.

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** `Medição local em estação` (`local_measured`)
- **Referência de evidência:** Sonda `stdio` local (`mcp_probe.probe_server`): `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (idêntica em todos os benchmarks desta matriz)
- **Nota sobre variantes do servidor:** As medições abaixo cobrem o `@tacticlaunch/mcp-linear` (`198` ferramentas). Alternativas mais leves ou hospedadas têm pegadas bem diferentes: [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server) expõe apenas `5` ferramentas centrais de issues, enquanto o MCP oficial hospedado do Linear roda sobre HTTP remoto em `https://mcp.linear.app/mcp`.

| Métrica | Valor | Observações |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **198** | Excede o limite de 40 do Cursor (`4,95x`) e o de 128 da OpenAI/VS Code (`1,55x`) |
| **Peso bruto do esquema (`raw_tokens`)** | **77.477** tok/turno | `583.744` bytes JSON UTF-8 brutos enviados no Turno 1 antes da entrada do usuário |
| **Peso médio (`avg_tokens_per_tool`)** | **391** tok por ferramenta | Impulsionado por esquemas de resposta em vez de prosa nas ferramentas |
| **Peso minificado (`minified_tokens`)** | **29.473** tok/turno | `-62,0%` via `minify_tool_schema()`, ainda deixando 198 ferramentas em `tools/list` |
| **Peso do proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-99,5%** | `77.477 -> 387` tokens/turno |
| **Tags de diagnóstico de inchaço (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `outputSchema` sozinho responde por `50,3%` do peso bruto |

Para colocar `77.477` tokens/turno em perspectiva: em uma estação de referência de 5 servidores criativos/dev (`davinci-resolve` `37` ferramentas / `39.780` tok, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471`), cinco servidores inteiros somam **193 ferramentas = 99.331 tok/turno** (`387` tok/turno dobrado, `-99,6%`). Montar apenas `@tacticlaunch/mcp-linear` consome **78% de todo esse orçamento de cinco servidores** — e supera um servidor `comfy-mcp` isolado (`39` ferramentas ≈ `19.341` tok/turno) em `4x`.

---

## Por Que o Linear Consome 77.477 Tokens/Turno: Decomposição de Custo em Duas Camadas

### Camada 1: Inchaço de Esquema em `tools/list` e Duplicação de Metadados

Inspecionar o payload bruto de `tools/list` do `@tacticlaunch/mcp-linear` revela um culpado incomum. A maioria dos servidores MCP inchados sofre de docstrings longas de engenharia de prompt; no `@tacticlaunch/mcp-linear`, as descrições das ferramentas somam apenas **2.749 tokens** em todas as 198 ferramentas (~14 tokens por ferramenta). A verdadeira explosão de `77.477` tokens vem de três fontes estruturais:

1. **`outputSchema` em 198/198 ferramentas (`38.938` tokens — `50,3%` do peso bruto):** Cada ferramenta declara um `outputSchema` JSON verboso descrevendo objetos de retorno aninhados, campos de status e wrappers de timestamp, mesmo que loops padrão de chamada de ferramentas em LLMs inspecionem principalmente `inputSchema` para preencher argumentos.
2. **`annotations` em 198/198 ferramentas (`5.435` tokens — `7,0%` do peso bruto):** Cada ferramenta repete blocos `readOnlyHint`, `destructiveHint`, `idempotentHint` e `openWorldHint`. Combinados, `outputSchema` + `annotations` consomem **44.373 tokens (`57,3%`)** antes que qualquer parâmetro de entrada seja definido.
3. **Proliferação em 19+ domínios e árvores profundas de filtros (`24`+ superfícies administrativas):** O catálogo abrange `Issue` (`33` ferramentas), `Project` (`18`), `Customer` (`14`), `Document` (`13`), `Initiative` (`13`), `Team` (`12`), `OAuth` (`10`, incluindo `linear_createManagedOAuthApplication` e endpoints de rotação de segredos), `Cycle` (`7`), `Webhook` (`6`), `Roadmap` (`5`), `Release` / `ReleasePipeline` e `AuditEvents`. A maioria das sessões de código toca 4–6 ferramentas de issue/comentário, mas todo turno paga pela administração de aplicativos OAuth e CRUD de clientes.

#### Top 5 Ferramentas Mais Pesadas em `@tacticlaunch/mcp-linear`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Principal Fator Estrutural |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2.098** | **731** | Esquema de `7.305` bytes embutindo um objeto `dates` de 7 vias (`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`), cada um repetindo sub-esquemas `{after, before, on}` |
| 2 | `linear_updateDocument` | **1.134** | **455** | Espelho completo de `outputSchema` + metadados multi-campo de documento e parâmetros de corpo Markdown |
| 3 | `linear_createManagedOAuthApplication` | **1.016** | **556** | Arrays administrativos de escopo OAuth, validação de URI de callback e contrato verboso de saída |
| 4 | `linear_createDocument` | **971** | **380** | Campos aninhados de vínculo projeto/iniciativa/equipe mais `outputSchema` completo de documento |
| 5 | `linear_getDocuments` | **920** | **301** | Paginação, predicados de filtro e `outputSchema` aninhado de lista de documentos |

Por que o **Prompt Caching** do provedor não apaga esse custo? Embora o cache dê desconto em turnos consecutivos rápidos, fluxos de engenharia quebram repetidamente o TTL de cache de 5 minutos: trocar de branch, esperar execuções de CI ou suítes de testes locais, iniciar subagentes (cada um inicializando a frio o prefixo de `77.477` tokens) ou atingir compactação de contexto forçam cobranças integrais de entrada sem cache ou de gravação de cache. Pior, `198` esquemas de ferramentas ativos permanecem dentro da janela de atenção do modelo, diluindo a precisão de parâmetros e quebrando limites de cliente (`40` no Cursor, `128` na OpenAI/VS Code).

### Camada 2: Bola de Neve de Resposta de `tools/call`

Assim que um agente consulta issues ou documentos, a **Camada 2** assume o controle. Chamadas irrestritas a `linear_searchIssues`, `linear_getIssues`, `linear_getProjectIssues` ou `linear_getDocuments` retornam arrays JSON ricos derivados de GraphQL — completos com descrições integrais em Markdown, objetos aninhados de responsável/criador, metadados de estado, arrays de labels e históricos de comentários. Cada payload anexado à transcrição de mensagens é **retransmitido em todas as múltiplas rodadas seguintes** até a compactação. Mesmo uma sequência modesta de três chamadas de triagem (`searchIssues` -> `getIssueById` -> `getComments`) pode adicionar `15.000–40.000` tokens de histórico persistente à conversa.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP

Escolher a mitigação certa depende da sua combinação de clientes MCP, transporte (`stdio` vs. HTTP hospedado) e se esquemas da Camada 1 ou payloads JSON da Camada 2 dominam sua fatura:

| Solução | Alvo Principal | Licença e Referência | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic / Claude Code no servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Anthropic e Claude Code (sem Cursor, Codex CLI, Antigravity); sem compressão de resposta na Camada 2 |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20.000 chars) | **70%–97%** de redução inicial | Dependências binárias nativas Rust/PyO3/napi-rs; sem autópsia offline de faturamento de sessão não-MCP ou forense de colapso de cache |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena Tool Poisoning Attack (TPA) e SARIF | Alta redução BM25 inicial (contorna limites 40/128) | Daemon persistente + fluxo de aprovação de quarentena adicionam peso operacional; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Isola servidores em Namespaces/Workspaces com interruptores por ferramenta e endpoints unificados | Depende de divisões/interruptores manuais | Exige Docker/Node.js + BD; sem dobragem BM25 automática por turno dentro de um workspace; README upstream relata atrasos de manutenção |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`, verificada ida e volta) + deltas entre chamadas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | **Não dobra esquemas da Camada 1** (todas as 198 ferramentas do Linear e `77.477` tokens permanecem na entrada salvo se empilhado com um dobrador de Camada 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) via Okapi BM25 `<0.2ms` + `minify_tool_schema()` + limite `16KB` + `token-autopsy` | **99,5%** no Linear (`77.477 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (sem Web GUI, Streamable HTTP ou proxy OAuth para `mcp.linear.app/mcp`); exige **Python >=3.11**; **truncamento rígido em `16KB` (`16.384 B`)** em vez da serialização sem perdas do Terse |

### Onde Alternativas Superam o `hardfence` no Linear

Seja pragmático sobre fronteiras de transporte e capacidade:
- Se sua equipe se conecta ao **HTTP MCP oficial hospedado do Linear (`https://mcp.linear.app/mcp`)** com OAuth em vez de `stdio` local (`npx @tacticlaunch/mcp-linear`), o `hardfence` não consegue fazer proxy hoje porque o `mcp-diet` é estritamente `stdio`. Use **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`** (se usar apenas Claude).
- Se você mantém `@tacticlaunch/mcp-linear` em `stdio` e executa consultas pesadas em `linear_searchIssues` onde truncar em `16KB` cortaria issues do final, **empilhe o Terse por baixo de um dobrador de Camada 1** (`mcp-diet` ou `mcp-compressor`) para que chaves JSON repetidas de issues sejam comprimidas sem perdas em `40%–80%+`.

---

## Autoauditoria via CLI em 60 Segundos e Guia de Decisão

Meça sua configuração MCP ativa offline antes de alterar qualquer coisa:

```bash
# 1. Auditoria somente leitura de servidores MCP stdio locais configurados (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Atribuir os últimos 7 dias de consumo da sessão (esquema vs. payloads de ferramentas vs. quedas de cache)
uvx hardfence autopsy --days 7
```

**Guia Prático de Decisão para Linear:**
1. **Precisa apenas ler/criar/comentar issues básicas?** Considere trocar o servidor `@tacticlaunch/mcp-linear` de 198 ferramentas pelo `jerhadf/linear-mcp-server` de 5 ferramentas, ou desabilitar domínios administrativos sem uso (OAuth/Customers/Initiatives) via interruptores por ferramenta do **MetaMCP**.
2. **Precisa da superfície completa de 198 ferramentas dentro do Cursor ou OpenAI/VS Code (limites `40` / `128`)?** Envolva `@tacticlaunch/mcp-linear` atrás do **`hardfence mcp-diet`**, **`mcpproxy-go`** ou **`mcp-compressor`** para colapsar `198` ferramentas (`77.477` tok) em `2–5` ferramentas de descoberta/invocação (`387` tok no `mcp-diet`, `-99,5%`).
3. **Usando o endpoint remoto HTTP/OAuth do Linear (`mcp.linear.app/mcp`)?** Escolha **`mcp-compressor`** ou **`mcpproxy-go`** (ou **`defer_loading: true`** no Claude Code).

---

## Perguntas Frequentes (FAQ)

### 1. Por que o Linear MCP atinge o limite de 40 ferramentas do Cursor e o limite de 128 funções da OpenAI?
`@tacticlaunch/mcp-linear` registra `198` ferramentas distintas em `19+` domínios de produto (de issues e ciclos até aplicativos OAuth gerenciados e demandas de clientes). Isso excede o teto de `40` ferramentas do Cursor em quase `5x` e o limite de `128` funções da OpenAI/VS Code em `70` ferramentas. Envolver o servidor em um proxy preguiçoso BM25 (`hardfence mcp-diet`, `mcpproxy-go` ou `mcp-compressor`) apresenta apenas `2–5` meta-ferramentas ao cliente, contornando esses limites rígidos de forma limpa.

### 2. Por que `outputSchema` é responsável por mais da metade do peso de tokens do Linear MCP?
Em nossa sonda local do `@tacticlaunch/mcp-linear`, todas as `198/198` ferramentas incluem definições completas de `outputSchema` em JSON totalizando `38.938` tokens (`50,3%` do payload de `77.477` tokens), mais `5.435` tokens de `annotations` (`7,0%`). Como a invocação padrão de ferramentas MCP valida argumentos apenas contra `inputSchema`, remover `outputSchema` e `annotations` via `minify_tool_schema()` economiza `62%` (`77.477 -> 29.473`) — embora dobrar todas as `198` ferramentas atrás de `mcp_discover` + `mcp_invoke` (`387` tokens) ainda seja necessário para eliminar o imposto restante de `29k` por turno.

### 3. O `jerhadf/linear-mcp-server` ou `https://mcp.linear.app/mcp` também custam 77.477 tokens?
Não. O número de `77.477` tokens se aplica especificamente ao `@tacticlaunch/mcp-linear` (`198` ferramentas) sondado localmente. `jerhadf/linear-mcp-server` expõe apenas `5` ferramentas centrais, e o servidor oficial do Linear em `https://mcp.linear.app/mcp` usa Streamable HTTP remoto com uma superfície de ferramentas oficial mais enxuta. Execute sempre `uvx hardfence mcp-audit` em sua própria configuração para verificar sua variante exata.

### 4. Posso usar o `hardfence` com o HTTP MCP oficial hospedado do Linear?
Não diretamente hoje. O proxy `mcp-diet` do `hardfence` é somente `stdio` e exige Python `>=3.11` com inicialização de processo local (`npx -y @tacticlaunch/mcp-linear`). Para endpoints remotos HTTP/OAuth como `https://mcp.linear.app/mcp`, use Atlassian Labs `mcp-compressor`, `mcpproxy-go` ou `defer_loading` nativo da Anthropic.

---

## Benchmarks Relacionados
- **Visão Geral Master:** [Tabela Master do Benchmark de Tokens de 50 MCPs](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [Jira MCP (`22.490` tok)](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
