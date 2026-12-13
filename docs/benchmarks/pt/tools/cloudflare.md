**Idiomas:** [English](../../en/tools/cloudflare.md) | [简体中文](../../zh-CN/tools/cloudflare.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Cloudflare MCP (`cloudflare/mcp-server-cloudflare`): 172 Ferramentas, Inchaço Estrutural e Evolução para o Code Mode

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links do GitHub. O `hardfence` é estritamente somente `stdio` hoje (sem Web GUI, Streamable HTTP remoto ou proxy OAuth), exige Python `>=3.11` e impõe um limite rígido de truncamento de respostas em `16KB` (`16.384` bytes) em vez de serialização JSON sem perdas. Todas as pegadas de esquema podem ser auditadas offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Extração de esquema de repositório público (`public_repo_extracted`):** Como workers ao vivo do Cloudflare MCP exigem tokens de conta e sessões remotas OAuth, todas as métricas deste benchmark foram extraídas diretamente do repositório público upstream [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) no commit `a21972e219289337731a066befb5c66886b9ce7b` (`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`) e calculadas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

Agregada entre todos os workers de domínio em [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare), a suíte completa da Cloudflare expõe **172 ferramentas** cobrindo Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL e URL Scanner.

Esse **catálogo de 172 ferramentas consome `55.112` tokens brutos por turno** (uma média de **`320` tokens por ferramenta**) — excedendo tanto o **teto de 40 ferramentas do Cursor (`4,3×`)** quanto o **limite de 128 ferramentas da OpenAI/VS Code (`1,34×`)**. Crucialmente, o inchaço da Cloudflare **não** é causado principalmente por docstrings prolixas: `get_http_data` tem apenas uma descrição de **29 caracteres**, mas consome **`1.496` tokens brutos** por causa de esquemas de arrays profundamente aninhados, **584 itens de enum** no catálogo (até `47` entradas em um único enum) e metadados de esquema duplicados gerados pelo Zod.

| Métrica | Valor | Observações |
|---|---:|---|
| **Fonte de dados** | `Extração de esquema de repositório público` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **Ferramentas expostas (`tools/list`)** | `172` | Agregado de todos os apps de workers de domínio + ferramentas compartilhadas |
| **Imposto bruto inicial (`raw_tokens`)** | `55.112` tok/turno | Quebra tetos de 40 (Cursor) e 128 ferramentas (OpenAI / VS Code) |
| **Média de tokens por ferramenta** | `320` tok | Impulsionada por arrays aninhados, 584 itens de enum e descrições raiz duplicadas |
| **Tokens de esquema minificado** | `30.560` tok | `-44,5%`, mas ainda deixa 172 ferramentas e >30k tok/turno |
| **Tokens do proxy dobrado (`hardfence mcp-diet`)** | `387` tok/turno | Microkernel fixo `mcp_discover` + `mcp_invoke` (**`-99,3%`**) |
| **Tags de inchaço detectadas** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Até descrições de 29 chars chegam a ~1.500 tokens |

Para contexto de estação de trabalho, nossa bancada de referência local de 5 servidores (`davinci-resolve` `37`/`39.780`, `libtv` `70`/`38.413`, `chrome-devtools` `33`/`9.165`, `editroom` `44`/`8.502`, `gbrain` `9`/`3.471`) totalizou **`193` ferramentas = `99.331` tokens/turno** antes de dobrar para **`387` tokens/turno (`-99,6%`)**. A suíte completa `cloudflare/mcp-server-cloudflare` sozinha custa mais da metade dessa pilha de 5 servidores — e notavelmente a própria Cloudflare reconheceu esse muro de escala ao lançar um servidor mais novo [`cloudflare/mcp`](https://github.com/cloudflare/mcp) que colapsa o acesso à API em uma **fachada Code Mode de 2 ferramentas**.

---

## Arquitetura, Contexto do Code Mode e Detalhamento de `top_heavy_tools`

As cinco ferramentas mais pesadas em `cloudflare/mcp-server-cloudflare` mostram por que descrições curtas não garantem mais esquemas leves:

| Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Delta de Minificação | Comprimento da Descrição | Principal Mecanismo de Inchaço |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1.997` | `745` | `-62,7%` | `1.597` chars | Exemplos de consulta JSON estilo ClickHouse + esquema `query` profundo |
| `get_bots_data` | `1.506` | `694` | `-53,9%` | `148` chars | 13 arrays de filtro aninhados (`bot*`, `asn`, `dimension`) + enums longos |
| `get_http_data` | `1.496` | `558` | `-62,7%` | **`29` chars** | Árvore profunda de parâmetros array/objeto + listas enum em 9 propriedades |
| `get_netflows_data` | `1.477` | `503` | `-65,9%` | `151` chars | 11 parâmetros Radar aninhados (`product`, `normalization`, `dimension`, etc.) |
| `observability_keys` | `1.385` | `486` | `-64,9%` | `344` chars | Objeto aninhado `keysQuery` + definições enum de filtro/keyset |

Inspecionar os esquemas TypeScript/Zod extraídos revela quatro drivers concretos de inchaço:

1. **Inchaço Estrutural de Esquema Sem Prosa Verbosa:** `get_http_data` prova que resumos concisos de ferramentas não economizam tokens quando árvores de parâmetros são profundas. Com apenas `29` caracteres de descrição, suas 9 propriedades de array e enum (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`) inflam a definição para `1.496` tokens brutos (`558` minificado). Ao longo do catálogo, enums contribuem com **`584` itens de enum** (com comprimento máximo de **`47`** em um único enum), e endpoints Radar copiam repetidamente descrições idênticas de parâmetros posicionais em 17–34 ferramentas.
2. **46 Strings `inputSchema.description` Duplicadas na Raiz:** Em **46 de 172 ferramentas** (como `auditlogs_by_account_id`, `search` e `ai_search`), o `inputSchema.description` na raiz duplica literalmente a descrição da última propriedade (por exemplo, `` `"Pagination cursor for fetching the next set of results."` `` ou `` `"Query to search for. Can be a URL, a title, or a snippet."` ``), pagando duas vezes por texto idêntico dentro do mesmo objeto JSON.
3. **Limites Rígidos de Ferramentas e Teto da Minificação:** Executar `minify_tool_schema()` corta `55.112 → 30.560` tokens (`-44,5%`), mas ainda deixa **172 ferramentas** em `tools/list` e **>30.500 tokens/turno** em cada Turno 1. Nem o Cursor (`40` ferramentas) nem OpenAI/VS Code (`128` ferramentas) conseguem registrar a suíte inteira sem divisão sem um proxy de descoberta, divisão por worker ou o servidor mais recente Code Mode de 2 ferramentas da Cloudflare.
4. **Por que `cloudflare/mcp` Migrou para o Code Mode de 2 Ferramentas:** A arquitetura mais nova `cloudflare/mcp` da Cloudflare converge para exatamente a mesma percepção da dobragem por proxy na Camada 1: expor uma superfície mínima fixa de ferramentas (`search` + `execute` no Code Mode, análoga a `mcp_discover` + `mcp_invoke` com `387` tokens/turno) em vez de despejar 172 esquemas de endpoints em todo prefixo de prompt.

---

## Mecânica de Custo em Duas Camadas: Enums Radar vs. Payloads HAR e HTML

### Camada 1: Proliferação Multi-Worker e Multiplicadores de Cache Miss
Equipes normalmente pareiam workers da Cloudflare com [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md) ou [Docker MCP](../tools/docker.md). Mesmo montando apenas um subconjunto de apps de `cloudflare/mcp-server-cloudflare` (Workers + Browser Rendering + Radar + Audit Logs), você cruza rapidamente 40+ ferramentas e 15k–30k tokens. Qualquer pausa de 5 minutos aguardando um build de Workers, propagação DNS ou crawl do Browser Rendering expira o prompt cache — cobrando novamente o bloco inicial completo de esquemas no turno seguinte.

### Camada 2: Bola de Neve de Payload em `tools/call` (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
Assim que um agente chama ferramentas de observabilidade ou navegador da Cloudflare, a Camada 2 explode o contexto muito mais rápido que a Camada 1:
- **Browser Rendering e URL Scanner:** `get_url_html_content`, `get_url_markdown`, `get_url_snapshot` e `get_url_scan_har` podem despejar árvores DOM inteiras, ativos base64 ou traços completos HTTP Archive (HAR) — excedendo facilmente dezenas ou centenas de kilobytes em uma única chamada.
- **Audit Logs e Worker Logs:** `auditlogs_by_account_id` aceita `limit` de até **`1000`** registros por chamada, enquanto `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs` e `get_post` retornam grandes arrays JSON de logs, scripts empacotados de workers ou payloads HTML completos que são retransmitidos em todas as múltiplas rodadas até a compactação.

---

## Matriz Comparativa de 6 Soluções para Fluxos Cloudflare MCP

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas para Equipes Cloudflare |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; API Anthropic / Claude Code (`0` processos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Claude / Claude Code; não resolve limites de 40 do Cursor ou 128 da OpenAI; sem compressão na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Exige binário nativo Rust/PyO3/napi-rs; sem autópsia offline de faturamento de sessão não-MCP ou forense de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário Go compilado + Web UI embutida | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta redução BM25 (contorna limites 40/128 com folga) | Fluxo de daemon + quarentena adiciona peso operacional; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | MIT; Node.js + Docker Compose + BD + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados + interruptores por ferramenta e sobrescritas de metadados | Depende da granularidade da divisão manual de workers | Precisa de Docker/BD; **sem dobragem BM25 por turno** dentro de um workspace Cloudflare; upstream relata atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | MIT; proxy transparente Python (`terse-mcp==0.52.2`) | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | **0%** de redução na Camada 1 (todas as 172 ferramentas e 55.112 tok permanecem na entrada); deve empilhar atrás de um dobrador de Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT; stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms`, `minify_tool_schema()`, truncamento `16KB` + `token-autopsy` | **`99,3%`** no Cloudflare (`55.112 → 387`); **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`) | **Somente `stdio`** (não consegue envolver diretamente endpoints remotos OAuth/Streamable HTTP da Cloudflare); Python `>=3.11`; truncamento rígido em `16KB` |

### Nota Crucial de Transporte: Cloudflare OAuth Remoto vs. `stdio` Local
Muitos apps Cloudflare MCP rodam como **workers remotos Streamable HTTP / SSE com OAuth** (`mcp-remote` ou URLs remotas diretas). Essa distinção define diretamente qual otimizador funciona:
- **Ressalva do `hardfence` (somente `stdio`):** Como o `hardfence` suporta apenas servidores `stdio` locais (entradas `"command"` no `.mcp.json`), ele funciona perfeitamente se você iniciar servidores `stdio` locais ou fizer ponte via subprocessos `mcp-remote`, **mas não consegue terminar nativamente Streamable HTTP remoto nem lidar com fluxos OAuth**.
- **Onde `mcp-compressor` e `mcpproxy-go` vencem:** Ambos suportam **`streamable-http` e `sse`** nativamente (`mcp-compressor` também trata OAuth diretamente), tornando-os a escolha certa para endpoints Cloudflare MCP hospedados — enquanto `--shrinkfit` (>20k chars) do `mcp-compressor` ou `Terse` ajuda a domar saídas gigantes de HAR/log.

---

## Autoauditoria via CLI em 60 Segundos e Matriz de Decisão

Verifique seu `.mcp.json` local ou configuração do Cursor/Claude offline em 60 segundos:

```bash
# 1. Medir tokens de esquema no Turno 1 em todo servidor MCP stdio configurado
uvx hardfence mcp-audit

# 2. Verificar sessões históricas para colapsos de prompt-cache vs. despejos gigantes de resposta
uvx hardfence autopsy --days 7

# 3. Dobrar catálogos stdio locais atrás de um microkernel fixo de 387 tokens (reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Matriz de Decisão para Equipes Cloudflare
1. **Conectando diretamente ao servidor mais recente Code Mode `cloudflare/mcp` da Cloudflare:** Você já recebe uma fachada de 2 ferramentas; foque em delimitar consultas e manter saídas da Camada 2 sob controle.
2. **Conectando a workers Cloudflare remotos Streamable HTTP / OAuth (`cloudflare/mcp-server-cloudflare`):** Use **Atlassian `mcp-compressor`** (HTTP + OAuth + `--shrinkfit`) ou **`mcpproxy-go`** (HTTP/SSE + quarentena TPA + contorno do teto 40/128).
3. **Rodando pilhas locais `stdio` de Cloudflare + Docker + AWS entre Cursor / Claude / Codex:** Use **`hardfence mcp-diet`** (`55.112 → 387` tok/turno, `-99,3%`) mais `token-autopsy` para detectar colapsos de cache e payloads gigantes de `get_url_*` / `auditlogs`.
4. **Puxando grandes JSONs tabulares de observabilidade/auditoria (`query_worker_observability`, `auditlogs_by_account_id`):** Empilhe **Terse** por baixo do seu dobrador de Camada 1 para compressão sem perdas de 40%–80%+ nas respostas.
5. **Usando Claude Code exclusivamente:** Habilite **Anthropic Tool Search (`defer_loading: true`)** com zero processos extras.

---

## Perguntas Frequentes (FAQ)

### 1. Como `get_http_data` pode custar 1.496 tokens quando sua descrição tem apenas 29 caracteres?
Porque o custo de tokens em `cloudflare/mcp-server-cloudflare` vem da **estrutura do esquema, não da prosa**. `get_http_data` define 9 parâmetros profundamente aninhados de array/enum (`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`), contribuindo para os `584` itens enum do catálogo (até `47` valores por enum) e custando `1.496` tokens brutos (`558` minificado).

### 2. Por que `minify_tool_schema()` reduziu apenas 44,5% (`55.112 → 30.560`) no Cloudflare?
A minificação remove descrições verbosas (como o guia de `1.597` chars de `query_worker_observability`) e limpa os `46` campos `inputSchema.description` duplicados na raiz, mas preserva estruturas aninhadas de parâmetros, valores enum e todas as **172 entradas de ferramentas** — deixando >30k tokens/turno e ainda quebrando os limites de `40` ferramentas do Cursor e `128` funções da OpenAI/VS Code.

### 3. O `hardfence` consegue fazer proxy dos workers remotos OAuth MCP da Cloudflare?
Não diretamente sobre HTTP/OAuth — o `hardfence mcp-diet` é estritamente somente **`stdio`** hoje. Se você se conecta aos workers hospedados da Cloudflare via Streamable HTTP/SSE com OAuth (sem envolvê-los em uma ponte `stdio` local como `mcp-remote`), escolha **`mcp-compressor`** ou **`mcpproxy-go`**.

### 4. Quais ferramentas do Cloudflare MCP explodem o contexto da Camada 2 mais rápido?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id` (até `limit: 1000`), `query_worker_observability`, `workers_get_worker_code` e `workers_builds_get_build_logs`. Mantenha `limit` apertado, prefira Markdown a HTML/HAR bruto sempre que possível, e imponha `--shrinkfit`, `Terse` ou o teto de resposta de `16KB` do `mcp-diet`.

---

## Benchmarks Relacionados
- [Benchmark Master de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Tokens do AWS MCP (`awslabs/mcp`)](../tools/aws.md)
- [Benchmark de Tokens do Azure MCP (`Azure/azure-mcp`)](../tools/azure.md)
- [Benchmark de Tokens do Docker MCP (`ckreiling/mcp-server-docker`)](../tools/docker.md)
