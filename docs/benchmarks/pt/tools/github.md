**Idiomas:** [English](../../en/tools/github.md) | [简体中文](../../zh-CN/tools/github.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark MCP de GitHub: tamanho estimado do esquema, otimização e fontes verificáveis

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Toda alternativa abaixo é avaliada com justiça quanto a pontos fortes reais, limitações e links de repositório, sem omitir as restrições do próprio `hardfence` (somente `stdio`, Python `>=3.11`, sem Web GUI/HTTP/OAuth e teto de `16KB`), e todos os números locais podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

O GitHub costuma ser o primeiríssimo servidor Model Context Protocol (MCP) que uma equipe de engenharia conecta ao Claude Code, Cursor, Codex CLI ou Antigravity. Dar a um agente de codificação acesso direto a pull requests, code reviews, logs de workflow do Actions, issues, rulesets de repositório e alertas do Dependabot transforma trocas entre várias janelas em um único ciclo conversacional.

Os snapshots oficiais do GitHub MCP contêm 158 ferramentas únicas. O catálogo tools/list é estimado em 48.589 tokens de esquema, ou 35.342 após minificação (redução de 27,3%). Cerca de 80,2% provêm de inputSchema. Não é um custo medido por turno. [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** **`Extração de esquema de repositório público`** (`public_repo_extracted`)
- **Referência de evidência:** `https://github.com/github/github-mcp-server` (commit `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, excluindo 7 `*_output.snap`)
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` sobre JSON UTF-8 compacto (idêntica nas 50 ferramentas desta matriz)
- **Ressalva de snapshots e flags:** As `158` ferramentas únicas foram extraídas de `159` arquivos de snapshot em `pkg/github/__toolsnaps__/*.snap` (excluindo 7 snapshots de teste de esquema de saída `*_output.snap`). Uma ferramenta, `get_job_logs`, traz duas variantes mutuamente exclusivas por feature flag (`get_job_logs.snap` vs `get_job_logs_actions.snap`). A contagem em execução varia se você restringir servidores via `--toolsets`.

| Métrica | Valor | Impacto de Engenharia |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **158** | Ultrapassa o limite de `40` ferramentas do Cursor (`3,95x`) e o teto de `128` funções da OpenAI/VS Code (`1,23x`) |
| **Peso bruto do esquema (`raw_tokens`)** | **48.589** tok/turno | `162.821` B de JSON compacto injetados no contexto de sistema no Turno 1 |
| **Média por ferramenta (`avg_tokens_per_tool`)** | **308** tok | Média moderada por ferramenta mascarada pela amplitude extrema do catálogo |
| **Esquema minificado (`minified_tokens`)** | **35.342** tok/turno | Apenas **-27,3%** via `minify_tool_schema()`; `inputSchema` permanece massivo |
| **Peso no proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-99,2%** | `48.589 -> 387` tokens/turno |
| **Tags de diagnóstico (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80,2%` (`38.972` tok) residem nos parâmetros `inputSchema` |

Para contexto de estação de trabalho, nossa linha de base de referência de 5 servidores (`davinci-resolve` `37` ferramentas / `39.780` tok, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471`) soma **193 ferramentas = 99.331 tok/turno** (`387` tok/turno dobrado, `-99,6%`). O GitHub MCP sozinho consome quase metade (`48,9%`) de todo esse orçamento de cinco servidores — e `2,5x` a pegada de um servidor `comfy-mcp` isolado (`39` ferramentas ≈ `19.341` tok/turno).

---

## Por Que o GitHub MCP Consome 48.589 Tokens/Turno: Anatomia e Custo em Duas Camadas

### Camada 1: Densidade de Parâmetros em `tools/list` (`80,2%` `inputSchema`) e Tetos de Cliente

Diferente do `sentry` (onde `outputSchema` responde por `51,1%` da carga) ou do `filesystem` (onde descrições em prosa e metadados dominam), o `github/github-mcp-server` traz **zero tokens de `outputSchema` e zero tokens de `annotations`** em seus snapshots. Decompor seus `48.589` tokens brutos por chave JSON de topo expõe por que remover texto rende pouco aqui:

- **`inputSchema`: `38.972` tokens (`80,2%`)** em `158` ferramentas — filtros profundamente aninhados, despachantes polimórficos `method` e enums exaustivos da API REST/GraphQL do GitHub.
- **`description`: `6.542` tokens (`13,5%`)** — resumos concisos por ferramenta (`~41` tokens por ferramenta em média).
- **`name`: `951` tokens (`2,0%`)** — os `2.124` tokens restantes vêm da sobrecarga estrutural de invólucros JSON nas 158 entradas.

Como `80,2%` dos bytes vivem dentro das árvores de propriedades de `inputSchema`, gerar o esquema minificado removendo descrições e metadados derruba `48.589` tokens para `35.342` (`-27,3%`). Isso ainda deixa **158 ferramentas** e **35k+ tokens** em todo turno — rompendo imediatamente o **teto de 40 ferramentas do Cursor** e o **limite de 128 funções da OpenAI / VS Code**, forçando clientes a rejeitar o servidor ou descartar silenciosamente ferramentas no fim do catálogo.

O catálogo abrange pelo menos uma dúzia de frentes funcionais: GitHub Actions (`actions_*`, `get_job_logs`), Issues, Sub-issues e Artefatos/Dependências de Issue, Pull Requests e Threads de Revisão, Projects v2, Rulesets de Repositório, Custom Properties, Varreduras de Segurança Code/Secret/Dependabot e Avisos Globais, atribuição/revisão Copilot (`assign_copilot_to_issue`, `request_copilot_review`), Automações, Discussions, Gists e Notificações. Ainda assim, uma sessão típica de codificação invoca apenas 4–6 ferramentas de PR, issue ou Actions.

#### Top 5+1 Ferramentas Mais Pesadas em `github/github-mcp-server`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Fator Estrutural de Inchaço |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2.125** | **1.259** | `inputSchema` de profundidade 4 com enum polimórfico `method` de 10 valores (`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter` e `field_name` |
| 2 | `custom_properties_write` | **1.176** | **524** | Esquema `properties` aninhado em profundidade 6 cobrindo `enterprise`, `level`, `org`, `owner`, `properties` e `repo` |
| 3 | `issue_write` | **1.138** | **627** | Esquema de profundidade 3 multiplexando `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method` e `milestone` |
| 4 | `repository_ruleset_read` | **1.005** | **626** | Esquema de consulta multi-escopo (`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | Esquema de governança de regras em profundidade 3 (`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(notável)* | `actions_list` | **782** | **593** | Embute um **enum `event` de 32 valores** dentro de `workflow_runs_filter` (`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch`, etc.) mais um enum `method` de 4 valores |

O prompt caching não elimina esse imposto da Camada 1. Em sessões reais de engenharia, trocar de branch git, esperar mais de 5 minutos por um pipeline de CI ou suíte de testes (expirando TTLs padrão de cache de 5 minutos), disparar subagentes paralelos (cada um pagando uma carga fria de prefixo de `48.589` tokens) ou atingir a compactação de contexto dispara repetidamente leituras sem cache ou cobranças de gravação de cache — enquanto todas as 158 definições seguem diluindo a atenção na escolha de ferramentas.

### Camada 2: Bola de Neve de Respostas `tools/call` em Cargas do GitHub

Assim que o agente invoca uma ferramenta, a **Camada 2 (Inchaço de Resposta)** agrava o consumo. Chamar `pull_request_read` em um diff de PR com muitos arquivos, consultar `list_issues` ou `search_code` sem paginação restrita, ou puxar falhas brutas de CI via `get_job_logs` injeta dezenas de kilobytes de JSON repetitivo REST/GraphQL do GitHub (`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`) na transcrição. Cada turno seguinte reproduz essa carga até a compactação. Notavelmente, o **Terse** avaliou de forma independente cargas JSON da GitHub API e mediu uma **redução de `59,1%` em tokens** apenas deduplicando chaves e formatos de objetos repetidos — provando quanto ruído estrutural mora nas respostas da API do GitHub.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP no GitHub MCP

| Solução | Alvo Principal | Licença e Ref | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Limitações Reais |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs da Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API e Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à Anthropic API e Claude Code (não resolve o teto de 40 do Cursor ou Codex CLI); zero compressão de carga na Camada 2 |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compressão multinível + `--shrinkfit` (>20.000 chars) | **70%–97%** de redução inicial | Exige binários nativos compilados Rust/PyO3/napi-rs; sem autópsia offline de faturamento ou perícia de leituras não-MCP |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena TPA e SARIF | Alta redução BM25 (contorna tetos 40/128) | Daemon persistente + aprovação de quarentena adicionam sobrecarga; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces com toggles por ferramenta e endpoints unificados | Depende de divisão/toggles manuais | Exige Docker/Node.js + DB; sem dobramento BM25 automático por turno dentro de um workspace ativo; atrasos de manutenção apontados |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy `stdio` transparente em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`, verificada ida-e-volta) + deltas | **59,1%** em cargas da GitHub API; **40%–80%+** em JSON verboso | **Não dobra esquemas da Camada 1** — todas as 158 ferramentas (`48.589` tok) ainda carregam na entrada salvo se empilhado com um proxy de Camada 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Teto `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib Python `>=3.11` puro (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) via BM25 `<0,2ms` + `minify_tool_schema()` + teto `16KB` + `token-autopsy` | **99,2%** no GitHub (`48.589 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (não faz proxy de endpoints remotos HTTP/OAuth do GitHub Copilot MCP); exige **Python >=3.11**; **truncamento rígido em `16KB` (`16.384 B`)** em vez da codificação sem perdas do Terse |

### `--toolsets` no Upstream vs. Proxy de Dobramento vs. Empilhar `Terse`

O `github/github-mcp-server` suporta uma flag de CLI `--toolsets` (por exemplo, `--toolsets repos,issues,pull_requests`) que corta domínios ociosos como `projects`, `custom_properties` ou `security_advisories` na inicialização. Isso ajuda se seu fluxo for estático — mas até um recorte de 3 toolsets costuma deixar 45–60 ferramentas expostas (ainda rompendo o teto de 40 ferramentas do Cursor) e mantém esquemas pesados como `issue_write` (`1.138` tok).

Para configurações `stdio` locais (`docker run -i ghcr.io/github/github-mcp-server` ou binário `github-mcp-server stdio`), envolver o servidor no **`hardfence mcp-diet`** reduz todas as 158 ferramentas para `387` tokens/turno (`-99,2%`) e impõe um teto de `16KB` em despejos descontrolados de `get_job_logs`. Se você também puxa listas JSON grandes com vários itens via `list_issues` ou `pull_request_read` entre `16KB`–`50KB` onde cortar itens finais prejudica, **empilhe o Terse abaixo do `mcp-diet` (ou `mcp-compressor`)** para capturar tanto o dobramento de `-99,2%` na Camada 1 quanto a compressão de `59,1%` do Terse na Camada 2 sobre cargas da GitHub API. Por outro lado, se você conecta ao **endpoint MCP HTTP/OAuth remoto** do GitHub em vez de `stdio` local, use **Atlassian Labs `mcp-compressor`** ou **`mcpproxy-go`**, pois o `hardfence` não suporta transporte HTTP/OAuth hoje.

---

## Autoauditoria CLI em 60 Segundos e Matriz de Decisão

Meça sua pegada ativa do GitHub MCP offline antes de reescrever configurações:

```bash
# 1. Auditoria somente leitura dos servidores MCP stdio locais configurados (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Atribuir os últimos 7 dias de gasto de sessão (esquemas na Camada 1 vs. cargas na Camada 2 vs. quedas de cache)
uvx hardfence autopsy --days 7
```

**Manual de Decisão para o GitHub MCP:**
1. **Apenas Claude Code / Anthropic API:** Ative `defer_loading: true` para alívio de ~85% na Camada 1 sem middleware, e mantenha `--toolsets` restrito se você nunca toca em Projects ou Rulesets.
2. **Cursor (teto de `40` ferramentas) ou OpenAI/VS Code (teto de `128` ferramentas) em `stdio` local:** Envolva `github-mcp-server` com **`hardfence mcp-diet`** (`387` tok/turno, zero deps externas), **`mcpproxy-go`** (se também quiser quarentena TPA entre servidores de terceiros) ou **`mcp-compressor`**.
3. **Endpoint remoto HTTP / OAuth do GitHub MCP:** Escolha **`mcp-compressor`** ou **`mcpproxy-go`** (`hardfence` é somente `stdio`).
4. **Ciclos intensos de revisão de PR e triagem de issues:** Empilhe o **`Terse`** atrás do seu proxy de Camada 1 para encolher o JSON repetitivo de respostas REST/GraphQL do GitHub em `59,1%` sem truncamento.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `github/github-mcp-server` consome 48.589 tokens em 158 ferramentas, e por que o esquema minificado (`35.342` tokens) corta apenas 27,3%?
Porque `80,2%` (`38.972` tokens) da carga de esquema do GitHub MCP reside dentro dos parâmetros `inputSchema`, e não em descrições em prosa (`13,5%`) ou `outputSchema` (`0` tokens). Ferramentas como `projects_write` (`2.125` brutos / `1.259` minificada), `custom_properties_write` (`1.176` / `524`, profundidade 6) e `actions_list` (com enum `event` de 32 valores) mantêm quase todo o peso em bytes mesmo após remover espaços e docstrings. Dobrar a superfície `tools/list` via carregamento preguiçoso BM25 (`mcp-diet` → `387` tokens, `-99,2%`) ou `defer_loading` é indispensável para eliminar os `35.342` tokens restantes.

### 2. Flags `--toolsets` conseguem encolher o GitHub MCP sem proxy, e quando `mcp-diet` ou `mcp-compressor` ainda são necessários?
Sim — passar `--toolsets repos,issues,pull_requests` remove domínios ociosos como GitHub Projects v2, Rulesets e Dependabot. Contudo, `--toolsets` ainda expõe dezenas de esquemas na entrada em todo turno, frequentemente excede o limite de `40` ferramentas do Cursor ao combinar com 2–3 outros servidores MCP e exige edições manuais de configuração sempre que você precisa de logs do Actions ou avisos de Segurança. Um proxy BM25 (`mcp-diet`, `mcp-compressor` ou `mcpproxy-go`) mantém todas as `158` ferramentas pesquisáveis sob demanda enquanto trava o custo do Turno 1 em nível mínimo.

### 3. Como `hardfence` (`387` tokens, somente `stdio`) e `Terse` (`59,1%` de redução em cargas da GitHub API) se complementam?
Eles atuam em camadas ortogonais. O `hardfence mcp-diet` reduz o cabeçalho `tools/list` de `48.589` tokens para `387` tokens/turno (`-99,2%`) e aplica um trilho de segurança com truncamento em `16KB` (`16.384 B`) em despejos gigantes como `get_job_logs`. O `Terse` opera sobre respostas `tools/call` sem dobrar esquemas, deduplicando sem perdas chaves JSON repetidas do GitHub (`user`, `labels`, `html_url`) em `59,1%` nas cargas da GitHub API. Empilhar ambos corta o imposto inicial de esquema e freia o crescimento da transcrição no meio da sessão.

### 4. Por que 158 ferramentas do GitHub quebram os tetos de 40 ferramentas do Cursor e 128 funções da OpenAI, e quais proxies resolvem isso?
Clientes impõem limites rígidos sobre o número de declarações de ferramentas enviadas por requisição de inferência (`40` no Cursor, `128` na OpenAI / VS Code). Carregar `github/github-mcp-server` sozinho (`158` ferramentas) viola ambos os limites de imediato. Proxies que substituem o catálogo upstream por 2–5 metaferramentas de descoberta/invocação — incluindo `hardfence mcp-diet` (`mcp_discover` + `mcp_invoke`), Atlassian Labs `mcp-compressor` (`get_tool_schema` + `invoke_tool`) e `mcpproxy-go` (`retrieve_tools`, `describe_tool`, `call_tool_*`) — mantêm a contagem de ferramentas no cliente em um dígito preservando acesso a todas as `158` operações do GitHub.

---

## Benchmarks Relacionados
- **Visão Geral Mestra:** [Tabela Mestra do Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de MCPs de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [GitLab MCP (`14.601` tok)](../tools/gitlab.md) · [Sentry MCP (`90.743` tok)](../tools/sentry.md) · [Linear MCP (`77.477` tok)](../tools/linear.md)
- **Índice:** [Índice de Benchmarks em Português](../index.md)
