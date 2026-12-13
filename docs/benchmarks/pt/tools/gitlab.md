**Idiomas:** [English](../../en/tools/gitlab.md) | [简体中文](../../zh-CN/tools/gitlab.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Custo de Tokens do GitLab MCP: 14.601 Tokens em 40 Ferramentas Principais (e Por Que Toolsets Dinâmicos Expandem para 288)

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Toda alternativa abaixo é avaliada com justiça quanto a pontos fortes reais, limitações e links de repositório, sem omitir as restrições do próprio `hardfence` (somente `stdio`, Python `>=3.11`, sem Web GUI/HTTP/OAuth e teto de `16KB`), e todos os números locais podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

Os fluxos de trabalho no GitLab abrangem revisões de código em merge requests, threads de diff inline, depuração de pipelines CI/CD, triagem de issues, releases e wikis internos. Na superfície, o popular servidor MCP [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab) parece muito mais disciplinado do que integrações gigantes de 150 ferramentas: em sua configuração padrão, ele expõe **`40` ferramentas principais somando `14.601` tokens por turno** — exatamente no limite do teto de 40 ferramentas do Cursor.

Contudo, uma sonda local ao vivo do `@zereight/mcp-gitlab` revela duas sutilezas críticas escondidas atrás dessa linha de base. Primeiro, **`14.601` tokens/turno (`365` tokens por ferramenta)** ainda é pesado — puxado em `78,6%` por objetos `inputSchema` profundos como `create_merge_request_thread` (`1.713` tokens) — logo o esquema minificado reduz apenas `24,2%` (`11.068` tokens). Segundo, o `@zereight/mcp-gitlab` é controlado por flags de ambiente (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`) que expandem sua superfície **de `40` ferramentas até `288` ferramentas**, multiplicando o inchaço de contexto no Turno 1 salvo se dobrado atrás de um proxy de descoberta.

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** **`Medição local em estação`** (`local_measured`)
- **Referência de evidência:** Sonda `stdio` local (`mcp_probe.probe_server`): `GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sobre JSON UTF-8 compacto (idêntica nas 50 ferramentas desta matriz)
- **Ressalva de expansão de toolsets:** A medição de `40` ferramentas / `14.601` tokens reflete o perfil principal padrão do `@zereight/mcp-gitlab`. Ativar toolsets opcionais (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) expande o catálogo **até `288` ferramentas** em 23 categorias. Notavelmente, a própria descrição de `discover_tools` do servidor alerta explicitamente operadores contra definir `GITLAB_TOOLSETS=all` (`` `"(loads ~all schemas)"` ``).

| Métrica | Valor | Impacto de Engenharia |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **40** (padrão) | Fica exatamente no teto de `40` ferramentas do Cursor; expande até **288** com todos os toolsets ativos |
| **Peso bruto do esquema (`raw_tokens`)** | **14.601** tok/turno | `48.794` B de JSON compacto enviados na entrada no Turno 1 |
| **Média por ferramenta (`avg_tokens_per_tool`)** | **365** tok | Densidade por ferramenta maior que `github` (`308` tokens por ferramenta) |
| **Esquema minificado (`minified_tokens`)** | **11.068** tok/turno | Apenas **-24,2%** via `minify_tool_schema()` porque `78,6%` é `inputSchema` |
| **Peso no proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-97,3%** | `14.601 -> 387` tokens/turno (e economia ainda maior com toolsets opcionais) |
| **Tags de diagnóstico (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | Objetos de posicionamento de diff de profundidade 6 + potencial de expansão para 288 ferramentas |

Comparado à nossa estação de trabalho de referência de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 ferramentas, 99.331 tok/turno → 387 dobrado, `-99,6%`**), o perfil padrão de 40 ferramentas do GitLab (`14.601` tok) é menor que o `comfy-mcp` (`39` ferramentas ≈ `19.341` tok/turno) e cerca de `30%` do `github` (`158` ferramentas = `48.589` tok/turno) — até que pipelines CI/CD, wikis ou releases sejam ativados.

---

## Por Que o GitLab MCP Consome 14.601+ Tokens/Turno: Arquitetura e Custo em Duas Camadas

### Camada 1: Profundidade de `inputSchema` (`78,6%`) e Limites do `discover_tools` Nativo

Inspecionar o snapshot `tools/list` sondado do `@zereight/mcp-gitlab` mostra uma divisão clara entre suas 40 ferramentas padrão:

- **`inputSchema`: `11.480` tokens (`78,6%`)** — objetos de posicionamento de diff profundamente aninhados e consultas com múltiplos filtros.
- **`description`: `1.731` tokens (`11,9%`)** — orientação concisa por ferramenta (`~43` tokens por ferramenta).
- **`annotations`: `472` tokens (`3,2%`)** e **`name`: `209` tokens (`1,4%`)**, com zero `outputSchema`.

Curiosamente, o `@zereight/mcp-gitlab` traz duas metaferramentas integradas — `discover_tools` e `help` — cobrindo **23 categorias internas** (`core`, `merge_requests`, `issues`, `repositories`, `branches`, `projects`, `labels`, `ci`, `groups`, `pipelines`, `milestones`, `wiki`, `releases`, `tags`, `snippets`, `users`, `workitems`, `webhooks`, `search`, `variables`, `dependency_proxy`, `vulnerabilities`, `orbit`). Além disso, **todas as 40/40 ferramentas embutem um parâmetro `jmespath`** permitindo que o modelo peça projeção JSON no servidor sobre as respostas.

Por que ele ainda custa `14.601` tokens/turno de saída? Porque as 40 ferramentas principais permanecem registradas avidamente em `tools/list`, e `discover_tools` é um auxiliar dinâmico em nível de sessão em vez de um proxy que colapsa essas 40 definições principais para um microkernel de 387 tokens. No instante em que você ativa `USE_PIPELINE` ou `GITLAB_TOOLSETS=all` (`288` ferramentas), tanto o gasto de tokens quanto falhas de teto de ferramentas no Cursor/OpenAI disparam — e adicionar um único servidor irmão junto das `40` ferramentas padrão do GitLab empurra o Cursor além do seu limite de 40 ferramentas.

#### Top 5 Ferramentas Mais Pesadas no `@zereight/mcp-gitlab` (Perfil Padrão de 40 Ferramentas)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Fator Estrutural de Inchaço |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1.713** | **803** | Struct `position` aninhada em profundidade 6 (`base_sha`, `start_sha`, `head_sha`, `position_type`, `new_path`, `old_path`, `new_line`, `old_line` e coordenadas `line_range` multilinha de início/fim) |
| 2 | `list_issues` | **903** | **743** | Enum `order_by` de 10 valores, `issue_type` (`issue`, `incident`, `test_case`, `task`), `scope`, `state`, `sort`, além de 15+ parâmetros de filtro e `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | Filtros exaustivos de consulta MR (`reviewer_id`, `approved_by_usernames`, `my_reaction_emoji`, `wip`, etc.) e `jmespath` |
| 4 | `list_projects` | **518** | **472** | Opções de visibilidade, participação, estatísticas e predicados de busca |
| 5 | `update_issue` | **499** | **412** | Carga de mutação de issue multicampo (`state_event`, `labels`, `assignee_ids`, `milestone_id`, `due_date`) |

Assim como outros servidores do ciclo de desenvolvimento, o Prompt Caching de 5 minutos ajuda em idas e vindas rápidas, mas quebra sempre que um desenvolvedor aguarda um pipeline de CI do GitLab, troca de branch, dispara subagentes paralelos de revisão ou aciona compactação — forçando gravações repetidas de prefixo de `14.601` tokens (ou de `288` ferramentas).

### Camada 2: Inchaço de Carga `tools/call`, `jmespath`, Trilho `16KB` e `Terse`

Na **Camada 2**, os endpoints `list_merge_requests`, `get_merge_request_diffs`, `list_issues` e de trace de jobs de pipeline do GitLab podem retornar arrays JSON enormes lotados de metadados de autor, avatares de usuários, blocos de diff e logs de CI. O `@zereight/mcp-gitlab` inclui `jmespath` em 40/40 ferramentas justamente para mitigar isso — se o modelo lembrar de passar uma expressão JMESPath concisa (ex.: `[].{iid:iid,title:title,state:state}`). Quando o modelo omite `jmespath`, cargas sem filtro inflam o histórico da conversa a cada turno seguinte.

Aqui, **ferramentas de Camada 2 interagem de forma distinta**:
- **`hardfence mcp-diet`** impõe um **teto rígido de truncamento de `16KB` (`16.384 B`)** em todo resultado de `mcp_invoke` com dicas de paginação/filtragem, impedindo que uma chamada sem filtro de `get_merge_request_diffs` despeje 150KB no contexto.
- **`Terse`** comprime sem perdas arrays JSON estruturados (`list_issues`, `list_merge_requests`) em `40%–80%+` sem perder registros finais — sendo especialmente útil se o modelo pular `jmespath` e você precisar de listas completas de issues sem truncamento.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP no GitLab MCP

| Solução | Alvo Principal | Licença e Ref | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Limitações Reais |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs da Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API e Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à Anthropic API e Claude Code (sem Cursor, Codex CLI ou Antigravity); sem compressão de carga na Camada 2 |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compressão multinível + `--shrinkfit` (>20.000 chars) | **70%–97%** de redução inicial | Dependências nativas Rust/PyO3/napi-rs; sem autópsia offline de faturamento ou perícia de leituras não-MCP |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena TPA e SARIF | Alta redução BM25 (contorna tetos 40/128) | Daemon persistente + aprovação de quarentena adicionam sobrecarga operacional; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces com toggles por ferramenta e endpoints HTTP/SSE unificados | Depende da divisão manual de workspace | Exige Docker/Node.js + DB; sem dobramento BM25 automático por turno dentro de um workspace ativo; atrasos de manutenção apontados |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparente em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`, verificada ida-e-volta) + deltas | **59,1%** em cargas da GitHub API; **40%–80%+** em JSON verboso | **Não dobra esquemas da Camada 1** (`14.601` tokens principais — ou 288 ferramentas — permanecem na entrada salvo se empilhado com proxy de Camada 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Teto `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib Python `>=3.11` puro (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) via BM25 `<0,2ms` + `minify_tool_schema()` + teto `16KB` + `token-autopsy` | **97,3%** no padrão do GitLab (`14.601 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (não faz proxy de servidores GitLab MCP remotos/auto-hospedados HTTP/OAuth); exige **Python >=3.11**; **truncamento rígido em `16KB`** em vez de codificação JSON sem perdas |

### Realidade de Transporte e Implantação (`stdio` vs. GitLab MCP Auto-Hospedado Remoto)

Muitas instâncias corporativas do GitLab rodam atrás de VPCs privadas com endpoints MCP remotos via Streamable HTTP ou protegidos por OAuth em vez de subprocessos locais `npx -y @zereight/mcp-gitlab`. Como o `hardfence mcp-diet` é **somente `stdio` hoje**, ele não consegue encapsular diretamente um gateway GitLab MCP HTTP/OAuth remoto — nessa arquitetura, implante **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`** (se exclusivo para Claude). Por outro lado, para configurações locais `stdio` do `@zereight/mcp-gitlab` onde você deseja ferramentas de pipeline, wiki e vulnerabilidades acessíveis sem pagar `14.601+` tokens por turno, o `mcp-diet` dobra até mesmo toolsets expandidos para `387` tokens/turno com zero dependências externas.

---

## Autoauditoria CLI em 60 Segundos e Matriz de Decisão

Verifique seu peso real local do GitLab MCP — especialmente se você habilitou `USE_PIPELINE` ou `USE_GITLAB_WIKI` — antes de alterar proxies:

```bash
# 1. Medir o peso ao vivo de tools/list entre seus MCPs stdio configurados (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Auditar 7 dias de gasto histórico de sessão (imposto de esquema vs. replay de diff de MR / logs)
uvx hardfence autopsy --days 7
```

**Matriz Prática de Decisão para GitLab:**
1. **Perfil padrão de 40 ferramentas + apenas Claude Code:** Ative **`defer_loading: true`** da Anthropic ou mantenha `discover_tools` nativo do `@zereight/mcp-gitlab` ativo instruindo o agente a passar filtros `jmespath` em `list_issues` e `list_merge_requests`.
2. **`stdio` local multi-cliente (teto de `40` do `Cursor` + outros servidores MCP, ou modo `USE_PIPELINE` / `288` ferramentas):** Envolva `@zereight/mcp-gitlab` com **`hardfence mcp-diet`** (`14.601 -> 387` tok/turno, `-97,3%`) ou **`mcpproxy-go`**.
3. **GitLab MCP auto-hospedado remoto HTTP / OAuth:** Use **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`**.
4. **Despejos pesados sem filtro de listas de MRs/issues onde truncar prejudica:** Empilhe o **`Terse`** abaixo do seu proxy de Camada 1 junto a projeções `jmespath`.

---

## Perguntas Frequentes (FAQ)

### 1. Quantos tokens o `@zereight/mcp-gitlab` custa por padrão (`40` ferramentas = `14.601` tokens) vs. quando `USE_PIPELINE`, `USE_GITLAB_WIKI` ou `GITLAB_TOOLSETS=all` (`288` ferramentas) estão habilitados?
Em nossa sonda `stdio` local, o perfil principal padrão expõe **`40` ferramentas = `14.601` tokens brutos/turno** (`365` tokens por ferramenta; `11.068` minificadas). Contudo, o `@zereight/mcp-gitlab` usa flags de ambiente (`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`, etc.) em 23 categorias que expandem o catálogo **até `288` ferramentas**. Até a própria descrição de `discover_tools` do servidor adverte contra `GITLAB_TOOLSETS=all` porque carrega quase todos os esquemas de entrada, multiplicando a sobrecarga do Turno 1 muito além dos limites de ferramentas dos clientes.

### 2. O `@zereight/mcp-gitlab` já inclui `discover_tools` e `jmespath` — por que ainda colocar `mcp-diet` (`387` tokens), `mcp-compressor` ou `defer_loading` na frente dele?
Porque o `discover_tools` nativo do `@zereight/mcp-gitlab` é um ativador dinâmico em nível de sessão, não um microkernel de `tools/list`: todas as `40` ferramentas principais padrão — incluindo `create_merge_request_thread` (`1.713` tokens brutos) e `list_issues` (`903` tokens brutos) — ainda consomem **`14.601` tokens em absolutamente todo turno** de fábrica, não deixando folga alguma sob o limite de `40` ferramentas do Cursor se você montar qualquer segundo servidor MCP. Envolvê-lo no `mcp-diet` reduz a pegada inicial de `tools/list` para `387` tokens/turno (`-97,3%`), e `jmespath` continua disponível dentro de `mcp_invoke`.

### 3. Como implantação `stdio` vs. GitLab MCP remoto/OAuth afeta a escolha de ferramenta (`hardfence` vs. `mcp-compressor` / `mcpproxy-go`)?
O `hardfence` (`mcp-diet`) é somente `stdio` e requer Python `>=3.11`, sendo ideal para pipelines locais `npx -y @zereight/mcp-gitlab` onde zero dependências externas e auditoria offline com `token-autopsy` importam. Se sua organização conecta via Streamable HTTP remoto, SSE ou OAuth a um gateway GitLab MCP hospedado, o `hardfence` não consegue fazer proxy — escolha **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`** nesse caso.

### 4. Como a projeção `jmespath` interage com o `Terse` e o trilho de truncamento de `16KB` do `hardfence` em `list_merge_requests` e `get_merge_request_diffs`?
`jmespath` (embutido em todas as `40/40` ferramentas do GitLab) permite que o modelo peça ao GitLab MCP que retorne apenas campos selecionados antes da serialização. Quando o modelo omite `jmespath` ou solicita um diff enorme, o **`hardfence mcp-diet`** aplica um **teto rígido de truncamento de `16KB` (`16.384 B`)** com dicas de paginação/filtro para que um diff de MR massivo não estoure a transcrição. Se você prefere manter arrays JSON completos com vários registros compactos sem truncamento, o **`Terse`** comprime chaves JSON repetitivas sem perdas em `40%–80%+` e se empilha de forma limpa sob um proxy de Camada 1.

---

## Benchmarks Relacionados
- **Visão Geral Mestra:** [Tabela Mestra do Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de MCPs de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [GitHub MCP (`48.589` tok)](../tools/github.md) · [Jira MCP (`22.490` tok)](../tools/jira.md) · [Kubernetes MCP (`7.094` tok)](../tools/kubernetes.md)
- **Índice:** [Índice de Benchmarks em Português](../index.md)
