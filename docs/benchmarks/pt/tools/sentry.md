**Idiomas:** [English](../../en/tools/sentry.md) | [简体中文](../../zh-CN/tools/sentry.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Sentry MCP: Por Que 79 Ferramentas Consomem 90.743 Tokens/Turno (51,1% é `outputSchema`)

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links de repositório; o `hardfence` atualmente é somente `stdio` (sem Web UI, Streamable HTTP ou OAuth), exige Python `>=3.11` e aplica truncamento rígido de respostas em `16KB` (`16.384 B`). Todos os números locais de benchmark podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

Conectar o Sentry ao Claude Code, Cursor, Codex CLI ou Antigravity permite que um agente busque stacktraces de produção, spans de trace, regras de alerta e insights do Seer AI diretamente ao lado do seu repositório. Contudo, uma sonda `stdio` local ao vivo do [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp) revela um dos maiores choques de tokens de todo o benchmark de 50 ferramentas: **`79` ferramentas consomem `90.743` tokens em cada turno (`1.149` tokens por ferramenta em média)**.

Isso significa que **um único servidor Sentry MCP consome quase tantos tokens quanto toda uma estação de trabalho de produção com cinco servidores** (`193` ferramentas = `99.331` tok/turno entre `davinci-resolve`, `libtv`, `chrome-devtools`, `editroom` e `gbrain`), e supera o `comfy-mcp` (`39` ferramentas ≈ `19.341` tok/turno) em **`4,69x`**. Ainda mais surpreendente: **mais da metade dos `90.743` tokens do Sentry (`46.344` tokens, ou `51,1%`) vem de definições de tipo de retorno `outputSchema`** anexadas a 72 de suas 79 ferramentas — incluindo uma única ferramenta, `get_issue_details`, cujo `outputSchema` sozinho pesa **`4.837` tokens**.

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** `Medição local em estação` (`local_measured`)
- **Referência de evidência:** `Sonda stdio local (mcp_probe.probe_server): npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` em JSON UTF-8 compacto (idêntica para todas as 50 ferramentas desta matriz)
- **Nota sobre limite de cliente:** Com `79` ferramentas, o `@sentry/mcp-server` excede imediatamente o **limite de `40` ferramentas do Cursor (`1,98x`)** mesmo antes de qualquer servidor Git, filesystem ou de navegador ser adicionado.

| Métrica | Valor | Impacto de Engenharia |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **79** | Quase `2x` o teto de `40` ferramentas do Cursor por si só |
| **Peso bruto do esquema (`raw_tokens`)** | **90.743** tok/turno | `292.632` bytes JSON compactos (`~45%` de uma janela de contexto de 200k) no Turno 1 |
| **Peso médio (`avg_tokens_per_tool`)** | **1.149** tok por ferramenta | Mais denso por ferramenta que `davinci-resolve` (`1.075` tok por ferramenta) |
| **Peso minificado (`minified_tokens`)** | **29.804** tok/turno | **-67,2%** via `minify_tool_schema()` removendo `outputSchema` e metadados — ainda assim `29,8k` segue pesado demais |
| **Peso do proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-99,6%** | `90.743 -> 387` tokens/turno |
| **Tags de diagnóstico de inchaço (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `46.344` tok (`51,1%`) são `outputSchema` em 72/79 ferramentas |

Colocado ao lado de nossa linha de base de estação de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 ferramentas, 99.331 tok/turno → 387 dobrado, `-99,6%`**), o Sentry (`90.743` tok) atinge **91,4% de toda essa linha de base de cinco servidores** em um único servidor.

---

## Por Que o Sentry MCP Consome 90.743 Tokens/Turno: Explosão de `outputSchema` e Despejos na Camada 2

### Camada 1: `outputSchema` (`51,1%`) + Entradas de Regras e Monitores de Profundidade 6

Decompor os `90.743` tokens brutos do `@sentry/mcp-server` por chave JSON de nível superior revela a causa raiz exata:

- **`outputSchema`: `46.344` tokens (`51,1%`)** em **72 de 79 ferramentas** — espelhos JSON Schema exaustivos dos objetos de resposta da API do Sentry (`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests`, etc.).
- **`inputSchema`: `34.148` tokens (`37,6%`)** em `79` ferramentas — impulsionados fortemente por esquemas de profundidade 5/6 para regras de alerta, monitores de métricas e busca de traces.
- **`description`: `5.648` tokens (`6,2%`)** (`~71` tokens por ferramenta).
- **`annotations`: `1.710` tokens (`1,9%`)**, **`title`: `422` tokens**, **`name`: `408` tokens** e **`_meta`: `62` tokens** (em 2 ferramentas).

Como `minify_tool_schema()` remove `outputSchema`, `annotations`, `title`, `_meta` e metadados `$schema` enquanto mantém `100%` dos contratos de `inputSchema` intactos, o esquema minificado reduz o Sentry em **-67,2%** (`90.743 -> 29.804` tokens). Ainda assim, **`29.804` tokens em `79` ferramentas continuam consumindo ~15% de uma janela de 200k em cada turno** e seguem violando o teto de 40 ferramentas do Cursor. Apenas a dobragem preguiçosa via BM25 (`hardfence mcp-diet` → `387` tokens/turno, `-99,6%`) colapsa simultaneamente tanto o peso de `outputSchema` quanto o catálogo de `29,8k` de `inputSchema`.

#### Top 5+ Ferramentas Mais Pesadas em `@sentry/mcp-server`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Principal Fator Estrutural de Inchaço |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5.295** | **308** | **`outputSchema` sozinho tem `4.837` tokens (`91,3%`, `16.322` chars)** cobrindo 11 objetos aninhados de retorno (`issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`), enquanto `inputSchema` tem apenas `321` tokens |
| 2 | `get_alert_rule` | **2.966** | **279** | `outputSchema` = `2.513` tokens vs. `inputSchema` = `333` tokens |
| 3 | `get_issue_activity` | **2.304** | **257** | `outputSchema` = `1.957` tokens vs. `inputSchema` = `258` tokens |
| 4 | `get_agent_conversation_details` | **2.209** | **332** | `outputSchema` = `1.705` tokens vs. `inputSchema` = `345` tokens |
| 5 | `update_alert_rule` | **2.207** | **1.033** | **Inchaço duplo**: `inputSchema` de profundidade 6 (`1.241` tok: `triggers`, `actionFilters`, `addProjectSlugs`, etc.) **mais** `outputSchema` (`786` tok) |

Logo atrás das cinco primeiras ficam mais cinco ferramentas de `~2.000` tokens: `get_replay_details` (`2.084` brutos / `451` minificado), `search_traces` (`2.058` / `694`, profundidade 5), `create_alert_rule` (`2.003` / `809`, profundidade 6), `update_metric_monitor` (`1.977` / `954`, profundidade 6) e `create_metric_monitor` (`1.956` / `923`, profundidade 6). Em um ciclo normal de correção de bugs, esperar 6 minutos para reproduzir um erro localmente ou rodar testes novamente expira o TTL de 5 minutos do Prompt Cache — cobrando novamente `90.743` tokens no próximo prompt se a Camada 1 não estiver dobrada.

### Camada 2: Despejos JSON de Stacktrace, Breadcrumb, Trace e Replay

O Sentry é igualmente letal na **Camada 2 (respostas de `tools/call`)**. Inspecionar um erro real de produção via `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details` ou `get_profile_details` retorna stack frames profundamente aninhados, linhas de contexto de código-fonte, cabeçalhos de requisição, breadcrumbs e árvores de spans/Seer. Uma vez anexados à transcrição da conversa, esses despejos JSON de múltiplos kilobytes são retransmitidos em todas as múltiplas rodadas de edição de código até a compactação.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP no Sentry MCP

| Solução | Alvo Principal | Licença e Referência | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic e Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Anthropic e Claude Code (não ajuda o teto de 40 do Cursor ou Codex CLI); sem compressão de stacktrace na Camada 2 |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` (>20.000 chars) | **70%–97%** de redução inicial | Dependências nativas Rust/PyO3/napi-rs; sem autópsia offline de replay de sessão ou forense de colapso de cache |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena TPA e SARIF | Alta redução BM25 (contorna teto de 40 ferramentas) | Daemon persistente + fluxo de quarentena adicionam peso operacional; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces com interruptores por ferramenta (ex.: ocultar CRUD de monitores de alerta/métrica) | Depende de divisões/interruptores manuais | Exige Docker/Node.js + BD; sem dobragem BM25 automática por turno dentro de um workspace ativo; atrasos de manutenção notados |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`, verificada ida e volta) + deltas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | **Não dobra esquemas da Camada 1** — os `90.743` tokens do Sentry (`46.344` em `outputSchema`) ainda carregam na entrada salvo se empilhados sob um dobrador de Camada 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) via BM25 `<0.2ms` + `minify_tool_schema()` + limite `16KB` + `token-autopsy` | **99,6%** no Sentry (`90.743 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (não consegue fazer proxy do endpoint remoto HTTP/OAuth `mcp.sentry.dev/mcp` do Sentry); exige **Python >=3.11**; **truncamento rígido em `16KB` (`16.384 B`)** em vez de codificação JSON sem perdas |

### Sentry Remoto HTTP/OAuth (`mcp.sentry.dev`) vs. `stdio` Local (`@sentry/mcp-server`)

O Sentry oferece tanto um servidor `stdio` local (`npx -y @sentry/mcp-server --access-token=...`) quanto um servidor MCP remoto hospedado via HTTP/OAuth (`https://mcp.sentry.dev/mcp`). Como o `hardfence mcp-diet` é **somente `stdio` hoje** e não lida com Streamable HTTP ou fluxos OAuth, equipes que usam o endpoint remoto hospedado do Sentry devem usar **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`** (se usarem apenas Claude). Equipes rodando `@sentry/mcp-server` local em `stdio` obtêm `-99,6%` de compressão na Camada 1 (`90.743 -> 387` tokens/turno) e truncamento automático de `16KB` em despejos massivos de stacktrace/breadcrumb com o `hardfence mcp-diet` sem dependências externas — e podem empilhar o **Terse** por baixo caso queiram compressão sem perdas de arrays JSON repetitivos de trace/evento abaixo de `16KB`–`50KB`.

---

## Autoauditoria via CLI em 60 Segundos e Matriz de Decisão

Audite se o inchaço de `outputSchema` do Sentry ou os despejos de stacktrace da Camada 2 estão impulsionando seu gasto de tokens:

```bash
# 1. Medir esquemas MCP stdio ativos offline (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Atribuir o consumo dos últimos 7 dias de sessão (prefixo de esquema vs. replay de trace/stacktrace)
uvx hardfence autopsy --days 7
```

**Guia Prático de Decisão para Sentry:**
1. **Usando `stdio` local (`npx -y @sentry/mcp-server`) entre Cursor / Claude Code / Codex / Antigravity?** Envolva-o no **`hardfence mcp-diet`** (`90.743 -> 387` tok/turno, `-99,6%`) para eliminar todos os `46.344` tokens de `outputSchema`, contornar o teto de `40` ferramentas do Cursor e limitar despejos descontrolados de trace a `16KB`.
2. **Usando o MCP remoto HTTP/OAuth hospedado do Sentry (`mcp.sentry.dev`)?** Implante **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`** (ou `defer_loading: true` da Anthropic no Claude Code).
3. **Investigando traces longos de múltiplos spans ou listas de eventos onde o truncamento em `16KB` corta frames necessários?** Empilhe **`Terse`** atrás do seu proxy de Camada 1, ou use `mcp-compressor --shrinkfit` para respostas recuperáveis >20.000 chars.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `@sentry/mcp-server` consome 90.743 tokens em apenas 79 ferramentas (`1.149` em média por ferramenta — quase igualando uma estação inteira de 5 servidores)?
Em nossa sonda `stdio` ao vivo, **`46.344` tokens (`51,1%`) da pegada de `90.743` tokens do Sentry vêm de definições `outputSchema`** presentes em `72` de `79` ferramentas. Por exemplo, `get_issue_details` sozinho pesa **`5.295` tokens brutos**, dos quais **`4.837` tokens (`91,3%`) são seu `outputSchema`** cobrindo 11 objetos aninhados de retorno (`issue`, `event`, `seer`, `replays`, `suspectCommit`, etc.), comparado a apenas `321` tokens para `inputSchema`.

### 2. Por que `minify_tool_schema()` reduz o Sentry de `90.743` para `29.804` tokens (`-67,2%`), e por que `29.804` ainda é alto demais?
`minify_tool_schema()` remove `outputSchema`, `annotations` (`1.710` tok), `title` (`422` tok), `_meta` e metadados redundantes enquanto preserva `100%` do `inputSchema`. Isso economiza `60.939` tokens imediatamente — contudo `29.804` tokens de parâmetros `inputSchema` de profundidade 5/6 distribuídos em `79` ferramentas (`update_alert_rule` com `1.033` tok minificado, `update_metric_monitor` com `954` tok minificado) ainda queimam ~15% de uma janela de 200k por turno e violam o teto de 40 ferramentas do Cursor. Dobrar em `mcp_discover` + `mcp_invoke` (`387` tokens, `-99,6%`) elimina ambas as camadas de inchaço do Turno 1.

### 3. Como evitar que stacktraces, breadcrumbs, traces e replays do Sentry explodam o contexto da Camada 2?
Primeiro, evite chamadas irrestritas a `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details` e `get_replay_details` sem filtros ou limites rígidos. Segundo, envolva o Sentry `stdio` atrás do **`hardfence mcp-diet`** (impondo um teto rígido de `16KB` / `16.384 B` com dicas de paginação), **`mcp-compressor --shrinkfit`** (truncamento recuperável >20k chars), ou empilhe **`Terse`** para comprimir sem perdas arrays JSON repetitivos de spans/frames em `40%–80%+`.

### 4. Quando uma equipe deve escolher `mcp-compressor` / `mcpproxy-go` vs. `hardfence mcp-diet` para o Sentry MCP?
Escolha **`hardfence mcp-diet`** ao rodar `@sentry/mcp-server` localmente via `stdio` com Python `>=3.11` e desejar zero dependências externas, dobragem fixa de `387` tokens (`-99,6%`) e diagnóstico offline de faturamento do `token-autopsy`. Escolha **`mcp-compressor`** ou **`mcpproxy-go`** ao conectar ao endpoint MCP remoto HTTP/OAuth hospedado do Sentry (`mcp.sentry.dev`), já que o `hardfence` atualmente é somente `stdio`.

---

## Benchmarks Relacionados
- **Visão Geral Master:** [Tabela Master do Benchmark de Tokens de 50 MCPs](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [GitHub MCP (`48.589` tok)](../tools/github.md) · [Cloudflare MCP (`55.112` tok)](../tools/cloudflare.md) · [Linear MCP (`77.477` tok)](../tools/linear.md)
