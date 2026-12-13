**Idiomas:** [English](../../en/tools/docker.md) | [简体中文](../../zh-CN/tools/docker.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Docker MCP: 19 Ferramentas, 3.232 Tokens/Turno e Por Que os Despejos de Log da Camada 2 Importam Mais

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links de repositório; o `hardfence` atualmente é somente `stdio` (sem Web UI, Streamable HTTP ou OAuth), exige Python `>=3.11` e aplica truncamento rígido de respostas em `16KB` (`16.384 B`). Todos os números locais de benchmark podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

Comparado a catálogos SaaS gigantescos como Linear (`77.477` tokens) ou Jira (`22.490` tokens), o `ckreiling/mcp-server-docker` parece enganosamente leve à primeira vista: **19 ferramentas totalizando 3.232 tokens brutos de entrada por turno**. Então por que o Docker ainda explode janelas de contexto de agentes de código em sessões reais de DevOps?

A extração do esquema conta uma história nítida em duas partes. Primeiro, **48,0% do peso inicial do esquema do Docker MCP vem de três esquemas Pydantic de contêiner copiados e colados**, e o esquema minificado de prosa não corta quase nada (`-2,5%`). Segundo, embora dobrar o Docker *sozinho* economize modestos `2.845` tokens/turno (`-88,0%`), **despejos em tempo de execução da Camada 2** (`fetch_container_logs` com `tail="all"` e `list_containers(all=True)`) rotineiramente injetam dezenas ou centenas de kilobytes de logs e JSON de contêineres parados em uma única chamada.

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** `Extração de esquema de repositório público` (`public_repo_extracted`)
- **Referência de evidência:** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| Métrica | Valor | Observações |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **19** | Bem abaixo dos tetos de 40 do Cursor e 128 funções da OpenAI/VS Code |
| **Peso bruto do esquema (`raw_tokens`)** | **3.232** tok/turno | `23.868` bytes JSON UTF-8 brutos extraídos dos modelos Pydantic das ferramentas |
| **Peso médio (`avg_tokens_per_tool`)** | **170** tok por ferramenta | Puxado para cima por 3 ferramentas pesadas de ciclo de vida de contêiner (`495–544` tok cada) |
| **Peso minificado (`minified_tokens`)** | **3.151** tok/turno | Apenas **`-2,5%`** (`-81` tok) via `minify_tool_schema()` — sem gordura de prosa/metadados para remover |
| **Peso do proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-88,0%** | `3.232 -> 387` tokens/turno (`2.845` tok economizados isoladamente) |
| **Tags de diagnóstico de inchaço (`bloat_tags`)** | `Deep schemas` | Blocos aninhados Pydantic `anyOf[..., null]` nas ferramentas de criação de contêiner |

### Avaliação Franca: Isolado vs. Multi-Servidor

Vale ser completamente honesto sobre a escala: se `mcp-server-docker` for o **único** servidor MCP que você roda, `3.232` tokens/turno não vão falir uma janela de contexto de 200k no Turno 1 — dobrá-lo economiza `2.845` tokens/turno (`-88,0%`). Seu custo na Camada 1 se torna relevante quando o Docker convive em uma pilha real de engenharia ao lado de `kubernetes` (`7.094`), `github`, `linear` (`77.477`) ou `azure` (`48.933`) — espelhando nossa estação de referência de 5 servidores (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 ferramentas, 99.331 tok/turno -> 387 dobrado, -99,6%**, com `comfy-mcp` opcional em `39` ferramentas ≈ `19.341` tok/turno). Para o Docker especificamente, **a segurança de saída da Camada 2** importa tanto quanto a dobragem da Camada 1.

---

## Por Que o Docker MCP Se Comporta Assim: Decomposição de Custo em Duas Camadas

### Camada 1: 48,0% do Peso do Esquema em 3 Ferramentas Pydantic de Contêiner Copiadas e Coladas

Inspecionar os 19 esquemas extraídos de `src/mcp_server_docker/server.py` explica por que `minify_tool_schema()` alcança apenas `-2,5%` (`3.232 -> 3.151` tokens):

1. **Zero ruído de metadados de framework:** Diferente de servidores FastMCP ou TypeScript SDK que emitem `outputSchema`, `annotations` e `_meta`, o `ckreiling/mcp-server-docker` emite **`0/19` `outputSchema`**, **`0/19` `annotations`** e **`0/19` `_meta`**. O total de prosa em descrições em todas as 19 ferramentas é de apenas **`170` tokens**.
2. **Três esquemas Pydantic `anyOf` duplicados de contêiner (`1.550 / 3.232 = 48,0%`):** Quase metade de toda a pegada de tokens do servidor vem de `recreate_container` (`544`), `run_container` (`511`) e `create_container` (`495`). Cada ferramenta duplica exatamente os mesmos wrappers opcionais de união gerados pelo Pydantic (`anyOf: [{type: ...}, {type: "null"}]`) para `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes` e `labels`. O parâmetro `ports` sozinho se expande para um **esquema aninhado de 4 níveis** (`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`).
3. **Por que a minificação falha aqui:** Como não há docstrings inchadas ou blocos `outputSchema` para remover, apenas a **dobragem preguiçosa de ferramentas** (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) consegue colapsar esses `3.232` tokens abaixo de `400`.

#### Top 5 Ferramentas Mais Pesadas em `ckreiling/mcp-server-docker`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Causa Estrutural |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | Configuração Pydantic de contêiner duplicada (`ports` `anyOf` de 4 níveis, `environment`, `volumes`, `labels`) + `container_id` opcional |
| 2 | `run_container` | **511** | **511** | Esquema de parâmetros `anyOf[..., null]` profundamente aninhado idêntico; `0` tokens removíveis por minificação |
| 3 | `create_container` | **495** | **495** | Árvore de parâmetros de contêiner idêntica sem auto-start; `0` tokens removíveis por minificação |
| 4 | `list_images` | **208** | **177** | Objeto `filters` `anyOf` (`dangling`, `label`, `reference`) + opções `all`/`name` |
| 5 | `create_network` | **162** | **162** | Campos Pydantic anuláveis `driver`, `internal`, `labels`, `options` |

### Camada 2: Bombas de Contexto `fetch_container_logs(tail="all")` e `list_containers(all=True)`

Em ciclos de depuração com Docker, **a Camada 2 (saída de `tools/call`) é o principal assassino de fatura**:
- **`fetch_container_logs`:** Padrões ou chamadas passando `tail="all"` (ou `tail=5000`) em um microsserviço falhando despejam stack traces massivos, linhas repetidas de healthcheck e sequências de cores ANSI diretamente na transcrição do prompt.
- **`list_containers(all=True)` / `list_images(all=True)`:** Em uma estação ativa ou runner de CI com dezenas de contêineres encerrados e camadas dangling de build, retornar objetos de metadados completos de contêineres/imagens sem paginação injeta chaves JSON repetitivas que são retransmitidas em todas as múltiplas rodadas de depuração seguintes.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP

| Solução | Alvo Principal | Licença e Referência | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic / Claude Code no servidor (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Preso à API Anthropic e Claude Code; **não limita nem comprime explosões de Camada 2 de `fetch_container_logs`** |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool` + `--shrinkfit` opcional (>20.000 chars) | **70%–97%** inicial; `--shrinkfit` trata saídas >20k | Dependências nativas Rust/PyO3/napi-rs; sem autópsia offline de faturamento de sessão ou forense de colapso de cache |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena TPA e SARIF | Alta redução BM25 inicial em pilhas multi-servidor | Daemon persistente + aprovações de quarentena adicionam peso para um servidor Docker local de 19 ferramentas; sem compressão JSON sem perdas na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Isola servidores em Namespaces/Workspaces com interruptores por ferramenta | Depende de divisão manual de workspace | **Dependência irônica:** o próprio MetaMCP exige Docker + BD; sem dobragem BM25 por turno dentro de um workspace; README upstream relata atrasos de manutenção |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** na API do GitHub; **40%–80%+** em arrays JSON repetitivos | Ideal para arrays JSON de `list_containers` / `list_images`, **menos eficaz em texto bruto não estruturado de `fetch_container_logs`**, e deixa a Camada 1 intacta |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0.2ms` + trilho de truncamento `16KB` (`16.384 B`) + `token-autopsy` | **88,0%** no Docker (`3.232 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (sem Web GUI, HTTP ou OAuth); exige **Python >=3.11**; **truncamento rígido em `16KB`** corta linhas finais de logs/listas gigantes em vez da codificação sem perdas do Terse |

### Escolhendo a Proteção Certa para o Docker

- Se sua principal dor for **texto irrestrito de `fetch_container_logs`**, o limite de `16KB` (`16.384` bytes) do `hardfence mcp-diet` ou `mcp-compressor --shrinkfit` (>20k chars) impede que um único contêiner com falha despeje 150k tokens no contexto — enquanto `defer_loading` e `MetaMCP` oferecem zero proteção de saída na Camada 2.
- Se você inspeciona com frequência **grandes arrays estruturados de `list_containers` ou `list_images`** sem truncamento, empilhe o **Terse** sob `mcp-diet` ou `mcp-compressor`.

---

## Autoauditoria via CLI em 60 Segundos e Guia de Decisão

Audite sua pilha MCP de Docker + DevOps localmente em menos de um minuto:

```bash
# 1. Medir todos os esquemas MCP stdio locais offline (Docker + K8s + GitHub + etc.)
uvx hardfence mcp-audit

# 2. Verificar se logs de contêineres ou cache misses de esquema impulsionaram os últimos 7 dias de gasto
uvx hardfence autopsy --days 7
```

**Recomendações Práticas para Docker:**
1. **Docker montado sozinho?** Não complique demais a Camada 1 — apenas defina `tail=100` (nunca `"all"`) em `fetch_container_logs` e `all=False` em `list_containers`, ou rode `hardfence mcp-diet` especificamente por seu trilho de saída de `16KB`.
2. **Docker empilhado com `kubernetes`, `aws`, `linear` ou `github`?** Dobre toda a pilha `stdio` local atrás do **`hardfence mcp-diet`** (`387` tok/turno no total entre todos os servidores) ou **`mcp-compressor`**.
3. **Precisa de arrays JSON de contêineres/imagens sem perdas?** Empilhe o **Terse** por baixo do seu proxy de Camada 1.

---

## Perguntas Frequentes (FAQ)

### 1. Vale a pena dobrar 3.232 tokens/turno do Docker MCP por conta própria?
Isoladamente, dobrar `ckreiling/mcp-server-docker` economiza `2.845` tokens/turno (`3.232 -> 387`, `-88,0%`), o que é modesto comparado a `linear` (`77.477`) ou `azure` (`48.933`). Dobrar o Docker passa a ter alto valor em dois casos: quando o Docker é montado ao lado de outros MCPs pesados de DevOps (`kubernetes`, `aws`, `github`), e quando você quer o trilho de truncamento de resposta de `16KB` do `mcp-diet` protegendo `fetch_container_logs`.

### 2. Por que `minify_tool_schema()` reduziu o Docker MCP em apenas 2,5% (`3.232 -> 3.151`)?
Porque `ckreiling/mcp-server-docker` já tem descrições mínimas (`170` tokens no total em 19 ferramentas) e zero blocos `outputSchema`/`annotations`/`_meta`. Quase metade de seus tokens (`1.550 / 3.232 = 48,0%`) vive dentro de definições estruturais Pydantic `anyOf[..., null]` repetidas entre `recreate_container`, `run_container` e `create_container`, que o esquema minificado não pode remover com segurança sem quebrar a validação.

### 3. Qual é a maior armadilha de tokens na Camada 2 no Docker MCP?
`fetch_container_logs` com `tail="all"` (ou grandes contagens de linhas) e `list_containers(all=True)` em hosts com muitos contêineres encerrados. Um único despejo ruidoso de stack trace é retransmitido em todas as múltiplas rodadas seguintes até a compactação de contexto.

### 4. Esses números do Docker foram medidos em um daemon Docker ativo ou extraídos do código-fonte?
São métricas de **Extração de esquema de repositório público (`public_repo_extracted`)** derivadas diretamente de `ckreiling/mcp-server-docker` (`src/mcp_server_docker/server.py`, commit `57a7df208fdc2362505835f670e53c66f3717c48`) usando a fórmula determinística `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Benchmarks Relacionados
- **Visão Geral Master:** [Tabela Master do Benchmark de Tokens de 50 MCPs](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [Kubernetes MCP (`7.094` tok)](../tools/kubernetes.md) · [AWS MCP (`2.266` tok)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
