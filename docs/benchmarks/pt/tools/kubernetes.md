**Idiomas:** [English](../../en/tools/kubernetes.md) | [简体中文](../../zh-CN/tools/kubernetes.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Kubernetes MCP: 23 Ferramentas Padrão (7.094 Tok/Turno), Toolsets Opcionais e Inchaço de Objetos da API

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links de repositório; o `hardfence` atualmente é somente `stdio` (sem Web UI, Streamable HTTP ou OAuth), exige Python `>=3.11` e aplica truncamento rígido de respostas em `16KB` (`16.384 B`). Todos os números locais de benchmark podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

`containers/kubernetes-mcp-server` é um servidor MCP em Go de alto desempenho para inspecionar clusters, acompanhar logs de pods, verificar métricas de recursos e aplicar manifestos. Em sua configuração padrão (`["core", "config"]`), ele registra **23 ferramentas totalizando 7.094 tokens brutos de entrada por turno**. Contudo, habilite seus toolsets opcionais (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) e o catálogo adiciona **43+ ferramentas extras (`66+` no total)** — cruzando imediatamente o teto de `40` ferramentas do Cursor enquanto injeta despejos JSON massivos da API do Kubernetes (`managedFields`, `last-applied-configuration` e fluxos irrestritos de `pods_log`) no histórico da conversa.

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** `Extração de esquema de repositório público` (`public_repo_extracted`)
- **Referência de evidência:** [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **Nota sobre escopo de toolsets:** Extraídos os toolsets habilitados por padrão `["core", "config"]` (`23` ferramentas conforme `pkg/config/config.go`). Habilitar toolsets opcionais (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) adiciona `43+` ferramentas extras.

| Métrica | Valor | Observações |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **23** | Padrão `["core", "config"]`; expande para `66+` ferramentas com toolsets opcionais |
| **Peso bruto do esquema (`raw_tokens`)** | **7.094** tok/turno | `31.754` bytes JSON UTF-8 brutos no Turno 1 |
| **Peso médio (`avg_tokens_per_tool`)** | **308** tok por ferramenta | Impulsionado por descrições duplicadas na raiz/propriedades e padrões regex |
| **Peso minificado (`minified_tokens`)** | **3.818** tok/turno | **`-46,2%`** via `minify_tool_schema()` mesmo com zero blocos `outputSchema` |
| **Peso do proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-94,5%** | `7.094 -> 387` tokens/turno (ainda maior quando toolsets opcionais estão ativos) |
| **Tags de diagnóstico de inchaço (`bloat_tags`)** | `Verbose prose` | Duplicação raiz + propriedade e blocos repetidos de `fieldSelector`/`limit`/`continue` |

Em uma pilha multi-servidor de nuvem/DevOps — muito parecida com nossa referência de estação de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 ferramentas, 99.331 tok/turno -> 387 dobrado, -99,6%**, ou `comfy-mcp` `39` ferramentas ≈ `19.341` tok/turno) — o Kubernetes (`7.094` tok padrão, `~20k+` com toolsets opcionais) combina com Docker, AWS, Azure e GitHub formando um prefixo pesado no Turno 1.

---

## Por Que o Kubernetes MCP Consome Contexto: Decomposição de Custo em Duas Camadas

### Camada 1: Duplicação Raiz/Propriedade e Prosa Repetida de Paginação

Examinar as `23` definições de ferramentas Go extraídas revela uma peculiaridade clara de esquema. `containers/kubernetes-mcp-server` emite **`0/23` `outputSchema`**, **`0/23` `annotations`** e **`0/23` `_meta`** — ainda assim `minify_tool_schema()` corta **46,2% (`7.094 -> 3.818` tokens)**. Por quê?

1. **Strings duplicadas de `description` e `pattern` regex na raiz do `inputSchema` (`depth=0`) e dentro de `properties.*` (`depth=1`):** Em ferramentas como `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list` e `resources_list`, o gerador de esquemas Go eleva a `description` e o `pattern` de validação de uma propriedade (ex.: `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`) para o objeto raiz `inputSchema` *e* mantém exatamente as mesmas strings dentro de `properties.*`.
2. **Textos repetidos de `fieldSelector`, `limit` e `continue` (`1.273` tokens de descrição):** Sete ferramentas de listagem/top (`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`) repetem documentação idêntica de várias frases explicando `limit` (`max_backend_response_bytes`), tokens opacos de paginação `continue` e links `kubernetes.io/docs/.../field-selectors/`.
3. **Penhasco dos Toolsets Opcionais (`23 -> 66+` ferramentas):** Habilitar `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol` e `kcp` adiciona `43+` ferramentas, empurrando `tools/list` além do limite de `40` ferramentas do Cursor e dobrando ou triplicando os tokens do Turno 1.

#### Top 5 Ferramentas Mais Pesadas em `containers/kubernetes-mcp-server` (Padrão `core` + `config`)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Fator Estrutural |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | `pattern` duplicado na raiz/propriedade + prosa de `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` |
| 2 | `pods_top` | **545** | **278** | Regex e descrições duplicadas na raiz/propriedade + parâmetros `all_namespaces`/`namespace`/`name`/`label_selector` |
| 3 | `pods_list_in_namespace` | **521** | **257** | Lista duplicada de campos suportados em `fieldSelector` + textos de paginação `limit`/`continue` |
| 4 | `pods_list` | **519** | **221** | Mesma repetição de `fieldSelector`/`labelSelector`/`limit`/`continue` em todos os namespaces |
| 5 | `events_list` | **477** | **220** | Descrição duplicada de `namespace` na raiz + lista de 11 campos `fieldSelector` + `limit`/`continue` |

### Camada 2: `managedFields`, `last-applied-configuration` e Despejos de Logs (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

A **Camada 2 (saída de `tools/call`)** do Kubernetes MCP é notoriamente explosiva em depuração de clusters de produção:
- **Inchaço verboso de objetos da API:** `pods_list`, `pods_list_in_namespace`, `pods_get` e `resources_list` retornam recursos YAML/JSON brutos do Kubernetes contendo `metadata.managedFields` (muitas vezes maior que toda a spec do contêiner), `status.conditions` e enormes anotações `kubectl.kubernetes.io/last-applied-configuration`. Listar `50` pods em um namespace movimentado despeja facilmente `40.000–120.000+` tokens em uma única resposta.
- **Limites sem trava e fluxos de logs:** O próprio esquema alerta que omitir `limit` ou definir `limit: 0` tenta listar tudo (`` `"fails if the response exceeds max_backend_response_bytes"` ``). Para logs, `nodes_log` usa `tailLines` (opcional, `0` significa todos os logs), enquanto `pods_log` usa `tail` (opcional, padrão: `100`) — passar `nodes_log(tailLines=0)` ou um valor excessivo de `pods_log(tail=...)` pode despejar megabytes de saída de kubelet ou crashloop direto no histórico da conversa.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP

| Solução | Alvo Principal | Licença e Referência | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic / Claude Code no servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Anthropic e Claude Code; **não protege contra despejos de `pods_list` / `pods_log` na Camada 2** |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool` + `--shrinkfit` opcional (>20.000 chars) | **70%–97%** inicial; `--shrinkfit` limita saídas >20k | Dependências nativas Rust/PyO3/napi-rs; ideal se rodar `kubernetes-mcp-server` remotamente via HTTP; sem autópsia offline de sessão |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena TPA e SARIF | Alta redução BM25 inicial (contorna limites 40/128) | Ciclo de vida do daemon + aprovações de quarentena adicionam peso; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Isola servidores em Namespaces/Workspaces com interruptores por ferramenta | Depende de divisões/interruptores manuais | Exige Docker/Node.js + BD; sem dobragem BM25 por turno dentro de um workspace ativo; README upstream relata atrasos de manutenção |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** na API do GitHub; **40%–80%+** em JSON repetitivo | Excelente para arrays JSON repetitivos de `pods_list` / `events_list`, **não dobra esquemas da Camada 1**, e ajuda menos em texto não estruturado de `pods_log` |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) via BM25 `<0.2ms` + `minify_tool_schema()` + limite `16KB` + `token-autopsy` | **94,5%** no K8s (`7.094 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (não consegue fazer proxy de `kubernetes-mcp-server` remoto HTTP/SSE dentro do cluster); exige **Python >=3.11**; **truncamento rígido em `16KB`** corta listas longas de pods/logs em vez da codificação sem perdas do Terse |

### HTTP Remoto em Cluster vs. `stdio` Local com `kubeconfig`

Como `containers/kubernetes-mcp-server` pode rodar tanto **localmente sobre `stdio`** (lendo seu `~/.kube/config`) quanto **remotamente sobre Streamable HTTP/SSE** dentro de um cluster ou bastion host, escolha conforme o caso:
- **Modo `stdio` local:** `hardfence mcp-diet` dobra `23` (ou `66+`) ferramentas para `387` tokens/turno (`-94,5%`) e limita inundações acidentais de `pods_list` / `pods_log` a `16KB`. Empilhe **Terse** por baixo se precisar de grandes tabelas de pods sem perdas.
- **Endpoint remoto HTTP/SSE em cluster:** `hardfence` atualmente é somente `stdio`; use **Atlassian Labs `mcp-compressor`** (com `--shrinkfit` habilitado) ou **`mcpproxy-go`**.

---

## Autoauditoria via CLI em 60 Segundos e Guia de Decisão

```bash
# 1. Medir esquemas MCP stdio locais offline (verificar se toolsets opcionais de K8s estão ativados)
uvx hardfence mcp-audit

# 2. Atribuir desperdício de tokens de 7 dias (cache misses de esquema vs. despejos de pods_list / pods_log)
uvx hardfence autopsy --days 7
```

**Checklist de Controle de Custos para Kubernetes:**
1. **Desabilite toolsets opcionais não usados** a menos que você precise ativamente de `tekton`, `kcp`, `otelcol` ou `alertmanagement` — manter `["core", "config"]` limita esquemas brutos a `23` ferramentas (`7.094` tok) em vez de `66+`.
2. **Sempre imponha `limit` (ex.: `20–50`), `tail` em `pods_log` (padrão `100`; evite valores altos de `tail`) e `tailLines` em `nodes_log` (ex.: `100`, nunca `0`)** nas instruções do agente para que `pods_list`, `pods_log` e `nodes_log` não despejem o estado inteiro do cluster ou fluxos de logs de vários megabytes.
3. **Dobre a Camada 1 + Proteja a Camada 2:** Use **`hardfence mcp-diet`** (`387` tok/turno + trilho `16KB`) para fluxos locais `stdio` com `kubeconfig`, **`mcp-compressor`** para endpoints HTTP remotos, e empilhe **Terse** ao inspecionar grandes tabelas estruturadas de cluster sem perdas.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `minify_tool_schema()` reduz o Kubernetes MCP em 46,2% (`7.094 -> 3.818`) se ele não tem `outputSchema`?
`containers/kubernetes-mcp-server` gera strings duplicadas de `description` e regex `pattern` tanto no nível raiz de `inputSchema` (`depth=0`) quanto dentro de `properties.*` individuais (`depth=1`), além de prosa repetida de paginação `fieldSelector`, `limit` e `continue` em sete ferramentas de listagem/top. Remover duplicações na raiz e enxugar prosa longa economiza `3.276` tokens (`-46,2%`), enquanto a dobragem BM25 reduz os `7.094` inteiros para `387` (`-94,5%`).

### 2. Quantas ferramentas o `kubernetes-mcp-server` expõe se toolsets opcionais forem habilitados?
A linha de base de `23` ferramentas (`7.094` tokens) cobre apenas os toolsets padrão `["core", "config"]` (`pkg/config/config.go`). Habilitar toolsets opcionais (`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`) adiciona `43+` ferramentas extras — ultrapassando `66` ferramentas e quebrando o limite de `40` ferramentas do Cursor.

### 3. Por que `pods_list` e `resources_list` queimam tantos tokens mesmo após a dobragem de esquemas?
Inchaço de resposta na Camada 2: objetos da API do Kubernetes incluem `metadata.managedFields` verbosos, `status.conditions` e anotações `last-applied-configuration`. Passe sempre `limit` e filtros `labelSelector`/`fieldSelector`, evite `nodes_log(tailLines=0)` e valores grandes de `pods_log(tail=...)` (padrão `100`), e use um trilho de truncamento de `16KB` (`hardfence mcp-diet`) ou `--shrinkfit` (`mcp-compressor`) como rede de segurança.

### 4. O `hardfence` consegue fazer proxy de um `kubernetes-mcp-server` implantado remotamente via HTTP dentro de um cluster?
Não. O proxy `mcp-diet` do `hardfence` é estritamente somente `stdio` e exige Python `>=3.11`. Ele funciona quando o `kubernetes-mcp-server` roda localmente sobre `stdio`, enquanto implantações remotas Streamable HTTP ou SSE devem usar `Atlassian Labs mcp-compressor` ou `mcpproxy-go`.

---

## Benchmarks Relacionados
- **Visão Geral Master:** [Tabela Master do Benchmark de Tokens de 50 MCPs](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [Docker MCP (`3.232` tok)](../tools/docker.md) · [AWS MCP (`2.266` tok)](../tools/aws.md) · [Azure MCP (`48.933` tok)](../tools/azure.md)
