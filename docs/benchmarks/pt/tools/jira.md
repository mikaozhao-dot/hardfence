**Idiomas:** [English](../../en/tools/jira.md) | [简体中文](../../zh-CN/tools/jira.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Jira MCP: 63 Ferramentas, 22.490 Tokens/Turno e o Inchaço de Metadados do FastMCP

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links de repositório; o `hardfence` atualmente é somente `stdio` (sem Web UI, Streamable HTTP ou OAuth), exige Python `>=3.11` e aplica truncamento rígido de respostas em `16KB` (`16.384 B`). Todos os números locais de benchmark podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

O Jira está no centro do planejamento de sprints corporativos, rastreamento de incidentes e conformidade de releases — tornando o `sooperset/mcp-atlassian` um dos servidores MCP mais instalados em fluxos de engenharia. Contudo, sondar o `mcp-atlassian` com credenciais exclusivas do Jira revela um imposto silencioso no Turno 1: **63 ferramentas consumindo 22.490 tokens de entrada em cada turno** antes que uma única consulta JQL seja executada. Isso viola imediatamente o teto de `40` ferramentas do Cursor e, se você também fornecer credenciais do Confluence ao mesmo servidor, ele monta mais `35` ferramentas `confluence_*` (`13.784` tokens adicionais, empurrando o binário único para além de `36.200` tokens/turno).

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** `Medição local em estação` (`local_measured`)
- **Referência de evidência:** Sonda `stdio` local (`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Nota sobre variantes do servidor:** Medição do `sooperset/mcp-atlassian` com credenciais **somente do Jira** (`63` ferramentas `jira_*`). Habilitar credenciais do Confluence no mesmo processo `mcp-atlassian` adiciona `35` ferramentas `confluence_*` (`13.784` tokens brutos). Enquanto isso, o servidor Rovo MCP remoto oficial da Atlassian roda sobre Streamable HTTP remoto com OAuth em vez de `stdio` local.

| Métrica | Valor | Observações |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **63** | Excede o limite de 40 do Cursor (`1,58x`), embora abaixo do teto de 128 da OpenAI/VS Code |
| **Peso bruto do esquema (`raw_tokens`)** | **22.490** tok/turno | `112.762` bytes JSON UTF-8 brutos no Turno 1 |
| **Peso médio (`avg_tokens_per_tool`)** | **357** tok por ferramenta | Inflado por metadados wrapper do FastMCP e docstrings de múltiplos parágrafos |
| **Peso minificado (`minified_tokens`)** | **11.249** tok/turno | `-50,0%` via `minify_tool_schema()`, ainda deixando 63 ferramentas expostas |
| **Peso do proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-98,3%** | `22.490 -> 387` tokens/turno |
| **Tags de diagnóstico de inchaço (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | `>4.500` tokens de metadados FastMCP + `3.004` tokens de descrições |

Em comparação com nossa linha de base de referência de 5 servidores na estação (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 ferramentas, 99.331 tok/turno -> 387 dobrado, -99,6%**), o `mcp-atlassian` somente com Jira já excede um servidor completo local `comfy-mcp` (`39` ferramentas ≈ `19.341` tok/turno) mesmo antes de as ferramentas do Confluence serem ativadas.

---

## Por Que o Jira MCP Consome 22.490 Tokens/Turno: Decomposição de Custo em Duas Camadas

### Camada 1: Boilerplate do FastMCP, Docstrings RST e 16 Grupos de Toolsets

Ao contrário do `linear` — cujo inchaço vem esmagadoramente de `outputSchema` — o `sooperset/mcp-atlassian` divide seu peso de esquema de `22.490` tokens em três mecanismos distintos:

1. **Metadados de framework FastMCP (`>4.500` tokens em 63 ferramentas):** Como o `mcp-atlassian` é construído com FastMCP, quase toda ferramenta envia blocos repetitivos de framework:
   - `outputSchema` com `x-fastmcp-wrap-result: true` em **`61/63` ferramentas (`2.196` tokens)**
   - `_meta.fastmcp.tags` em **`63/63` ferramentas (`1.295` tokens)**
   - `annotations` (`readOnlyHint`, `destructiveHint`, etc.) em **`63/63` ferramentas (`1.006` tokens)**
   - strings `title` em **`63/63` ferramentas**
2. **Docstrings verbosas e manuais inline de sintaxe (`3.004` tokens de descrição):** As docstrings das ferramentas funcionam como mini guias do usuário do Jira. `jira_update_proforma_form_answers` embute uma docstring reStructuredText/Markdown de `1.854` caracteres contendo um payload Python de exemplo e um bloco `` `⚠️ KNOWN LIMITATION - DATETIME fields` `` — custando `829` tokens brutos (`167` minificado, uma queda de `80%` apenas cortando prosa). `jira_update_issue` (`4.286` bytes) inclui exemplos inline de wiki-markup (`{expand:Title}...{expand}`), `customfield_10014` e instruções de `attachments_base64` distribuídas por 12 parâmetros.
3. **16 superfícies administrativas `toolset:jira_*`:** O catálogo cobre `jira_issues` (`10` ferramentas), `jira_projects` (`10`), `jira_agile` (`8`), `jira_service_desk` (`6`), `jira_links` (`5`), `jira_forms` (`3`), `jira_watchers` (`3`), `jira_versions`, `jira_changelogs` e `jira_dev_info`. Mesmo se um agente apenas ler e transicionar tickets de sprint, todo turno carrega escritores de formulários ProForma e esquemas de filas do Jira Service Desk.

#### Top 5 Ferramentas Mais Pesadas em `sooperset/mcp-atlassian` (Somente Jira)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Principal Fator de Custo |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1.210** | **497** | Esquema de `4.286` bytes com 12 parâmetros (`fields`, `additional_fields`, `attachments`, prosa wiki `{expand}`) + wrapper FastMCP |
| 2 | `jira_get_issue` | **1.030** | **482** | Docstring de `501` chars + 10 parâmetros (`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | Docstring RST/Markdown de `1.854` chars com trecho Python inline e aviso de limitação de datetime (`-79,9%` minificado) |
| 4 | `jira_search` | **674** | **354** | Exemplos de sintaxe JQL, opções `fields`/`expand`/`projects_filter` e `outputSchema`/`_meta` do FastMCP |
| 5 | `jira_create_issue` | **646** | **312** | Esquema multi-campo de criação de issue, guia de campos personalizados e metadados FastMCP |

Fluxos com espera longa (rodar um build, checar status de CI ou aguardar uma revisão de PR por mais de 5 minutos) expiram os TTLs de prompt cache da Anthropic/OpenAI, transformando `22.490` tokens em cobranças repetidas de gravação de cache — enquanto usuários do Cursor batem imediatamente no muro de `40` ferramentas.

### Camada 2: Inchaço de Payloads JQL, ADF e `*all` em `tools/call`

A Camada 2 ataca assim que o agente chama `jira_search` ou `jira_get_issue`. Passar `fields="*all"` (ou omitir filtros de `fields`) retorna documentos JSON enormes do Jira recheados de árvores Atlassian Document Format (ADF), HTML renderizado, objetos completos de avatar/fuso horário de usuário, arrays de transições de workflow, temporizadores de SLA e dezenas de chaves `customfield_*`. Chamar `jira_batch_get_changelogs` ou puxar páginas de busca JQL sem filtro injeta `10.000–50.000+` tokens de JSON repetitivo que são retransmitidos em todas as múltiplas rodadas seguintes.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP

Note uma ironia importante do ecossistema aqui: a própria **Atlassian Labs** construiu o `mcp-compressor` especificamente para resolver conjuntos massivos de ferramentas Atlassian como Jira e Confluence. Veja como todas as seis ferramentas reais se comparam:

| Solução | Alvo Principal | Licença e Referência | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic / Claude Code no servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Anthropic e Claude Code (sem Cursor, Codex CLI, Antigravity); sem compressão de resposta na Camada 2 |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20.000 chars) | **70%–97%** de redução inicial | Dependências nativas Rust/PyO3/napi-rs; sem autópsia offline de faturamento de sessão não-MCP ou forense de colapso de prompt-cache |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena Tool Poisoning Attack (TPA) e SARIF | Alta redução BM25 inicial (contorna teto de 40 do Cursor) | Ciclo de vida do daemon + aprovações de quarentena adicionam peso de setup; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Isola servidores em Namespaces/Workspaces com interruptores por ferramenta e sobrescritas de metadados | Depende de divisões/interruptores manuais | Exige Docker/Node.js + BD; sem dobragem BM25 por turno dentro de um workspace ativo; README upstream relata atrasos de manutenção |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`, verificada ida e volta) + deltas entre chamadas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | **Não dobra esquemas da Camada 1** (todas as 63 ferramentas do Jira / `22.490` tok permanecem na entrada salvo se empilhado com um dobrador de Camada 1) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) via Okapi BM25 `<0.2ms` + `minify_tool_schema()` + limite `16KB` + `token-autopsy` | **98,3%** no Jira (`22.490 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (não consegue fazer proxy do endpoint remoto Rovo HTTP/OAuth da Atlassian); exige **Python >=3.11**; **truncamento rígido em `16KB`** em vez da serialização sem perdas do Terse |

### Nota Honesta de Transporte: `mcp-atlassian` Local vs. Atlassian Rovo MCP Remoto

- Se você roda o **`sooperset/mcp-atlassian` localmente sobre `stdio`** (`uvx mcp-atlassian`), o **`hardfence mcp-diet`** dobra todas as 63 ferramentas (ou 98 ferramentas com Confluence habilitado) para `387` tokens/turno (`-98,3%` somente no Jira) com zero dependências externas, e limita despejos descontrolados de JQL em `16KB`.
- Se sua organização padroniza o **Rovo MCP remoto oficial da Atlassian (`Streamable HTTP` + `OAuth`)**, o **`hardfence` não pode ficar na frente dele hoje** porque o `mcp-diet` é estritamente `stdio`. Nesse cenário, **Atlassian Labs `mcp-compressor`** (HTTP/OAuth nativo + `--shrinkfit`) ou **`mcpproxy-go`** é a ferramenta certa para o trabalho.

---

## Autoauditoria via CLI em 60 Segundos e Guia de Decisão

Execute uma auditoria local sem rede para medir sua pegada exata do `mcp-atlassian` (especialmente se credenciais do Confluence ou Bitbucket também estiverem carregadas):

```bash
# 1. Medir esquemas MCP stdio locais ativos offline
uvx hardfence mcp-audit

# 2. Inspecionar logs de sessão de 7 dias para cache-misses de esquema vs. respostas gigantes de JQL
uvx hardfence autopsy --days 7
```

**Checklist Acionável de Mitigação para Jira:**
1. **Delimite a Camada 1:** Configure `--enabled-tools` / `ENABLED_TOOLS` no `mcp-atlassian` se você nunca toca em Service Desk ou formulários ProForma, ou envolva o servidor inteiro em **`hardfence mcp-diet`**, **`mcp-compressor`** ou **`mcpproxy-go`** para que o Cursor enxergue `2–5` ferramentas em vez de `63`.
2. **Delimite a Camada 2 nos prompts e chamadas:** Instrua o agente a passar `fields` explícitos (ex.: `summary,status,assignee,priority`) em vez de `*all` em `jira_search` e `jira_get_issue`, e empilhe o **Terse** se puxar quadros grandes de sprint sem perdas.
3. **Rovo HTTP/OAuth Remoto:** Use **`Atlassian Labs mcp-compressor`** (com `--shrinkfit` habilitado) ou **`defer_loading: true`** (somente Claude).

---

## Perguntas Frequentes (FAQ)

### 1. Por que `sooperset/mcp-atlassian` consome 22.490 tokens quando o Jira precisa apenas de poucas operações de issue?
Nossa sonda local mediu `63` ferramentas `jira_*` abrangendo 16 grupos `toolset:jira_*` (sprints ágeis, filas do Service Desk, formulários ProForma, observadores, versões e changelogs). Mais de `4.500` tokens vêm puramente de metadados wrapper do FastMCP (`outputSchema` com `x-fastmcp-wrap-result`, `_meta.fastmcp.tags`, `annotations` e `title` em quase toda ferramenta), ao lado de `3.004` tokens de docstrings de múltiplos parágrafos como o guia RST de `1.854` caracteres de `jira_update_proforma_form_answers`.

### 2. Quanto maior o `mcp-atlassian` fica se o Confluence também estiver habilitado?
O valor de `22.490` tokens (`63` ferramentas) reflete apenas credenciais do Jira. Adicionar credenciais do Confluence ao mesmo processo `mcp-atlassian` expõe `35` ferramentas `confluence_*` adicionais (`13.784` tokens brutos), empurrando o servidor combinado para além de `98` ferramentas e `36.200+` tokens/turno antes da dobragem.

### 3. O `hardfence` funciona com o servidor remoto oficial Atlassian Rovo MCP?
Não. O proxy `mcp-diet` do `hardfence` é somente `stdio` e exige Python `>=3.11`, portanto funciona com `uvx mcp-atlassian` local (`stdio`), não com endpoints remotos Streamable HTTP + OAuth. Para o Rovo MCP remoto, use Atlassian Labs `mcp-compressor` ou `mcpproxy-go`, pois ambos suportam nativamente Streamable HTTP e OAuth.

### 4. Por que `jira_update_issue` sozinho custa 1.210 tokens?
`jira_update_issue` (`4.286` bytes brutos) combina 12 parâmetros (`issue_key`, `fields`, `additional_fields`, `attachments`, etc.), marcação Jira embutida e instruções de sintaxe JSON-string (`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`), além de metadados FastMCP `outputSchema`/`_meta`/`annotations`. O esquema minificado o reduz em `58,9%` (`1.210 -> 497`), enquanto a dobragem preguiçosa via proxy o remove inteiramente do contexto do Turno 1 até que uma atualização seja realmente necessária.

---

## Benchmarks Relacionados
- **Visão Geral Master:** [Tabela Master do Benchmark de Tokens de 50 MCPs](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [Linear MCP (`77.477` tok)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
